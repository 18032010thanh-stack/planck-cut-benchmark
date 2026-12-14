"""Read-only angular-support / road-AOV analysis; no production mutation."""
from pathlib import Path
import argparse
import copy
import hashlib
import importlib.util
import json
import math
import sys

import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument('--workspace', type=Path, required=True)
parser.add_argument('--repository', type=Path)
parser.add_argument('--output', type=Path, required=True)
ARGS = parser.parse_args()
ROOT = ARGS.workspace
REPO = ARGS.repository or ROOT/'planck-cut-benchmark'
sys.path.insert(0, str(REPO))
from car_references.qa.clean_reflection_r12 import angular_environment_audit as A
from car_references.qa.shared_sky_r13.audit_energy_and_native_risk import fields, gate, directional_irradiance
from car_references.video01 import sunset_camera_r13 as CAMERA

OUT = ROOT/'research/clean_reflection_r13'
BASE = ROOT/'evidence/r13d/car-receipts-49224353182-1-v01-001-000181-000181/paint_components/F000181'
PHYSICS_PATH = BASE/'production_scene_fingerprint_payload.json'
PHYSICS = A.load(PHYSICS_PATH)
assert A.sha(PHYSICS_PATH) == '2699c93e4ff54d89f054ad825ea469532dfde24fb05a864e40308e0cb39be79d'
COLOUR_PATH = REPO/'car_references/qa/V01_S08_SKY_COLOR_REPAIR.json'
COLOUR = A.load(COLOUR_PATH)


def smoothstep(value):
    t = np.clip(value, 0., 1.)
    return t*t*(3.-2.*t)


def direction_at_pixel(frame, xy):
    _, forward, right, up = map(np.array, CAMERA.camera_basis(frame))
    focal = 1920*CAMERA.LENS_MM/36
    return A.unit(forward+right*(xy[0]-540)/focal+up*(960-xy[1])/focal)


def frustum_planes(frame):
    _, forward, right, up = map(np.array, CAMERA.camera_basis(frame))
    ty = 18./CAMERA.LENS_MM
    tx = ty*9/16
    return A.unit(np.array([forward*tx+right, forward*tx-right,
                           forward*ty+up, forward*ty-up]))


def union_margin(directions, frames):
    result = np.full(len(directions), -np.pi/2)
    for frame in frames:
        minimum = (directions@frustum_planes(float(frame)).T).min(1)
        result = np.maximum(result, np.arcsin(np.clip(minimum, -1., 1.)))
    return result


def native_road_aovs():
    decoded = ROOT/'evidence/r13d/components181_analysis/decoded_linear_gbrapf32le'
    analysis = A.load(ROOT/'evidence/r13d/components181_analysis/NATIVE_COMPONENT_ANALYSIS.json')
    names = ('position_xyz', 'normal_xyz', 'paint_coverage', 'diffuse_color',
             'diffuse_direct', 'diffuse_indirect', 'glossy_color',
             'glossy_direct', 'glossy_indirect', 'lightgroup_world',
             'lightgroup_sun', 'lightgroup_other', 'combined_pre_compositor')
    data, hashes = {}, {}
    for name in names:
        p = decoded/(name+'.f32'); hashes[name] = A.sha(p)
        assert hashes[name] == analysis['decode_records'][name]['decoded_sha256']
        planes = np.memmap(p, dtype='<f4', mode='r', shape=(4, 1280, 720))
        data[name] = np.moveaxis(planes[[2, 0, 1]], 0, -1).astype(np.float64)
    pos, normal = data['position_xyz'], data['normal_xyz']
    mask = (np.abs(pos[..., 2]) < .001)&(normal[..., 2] > .95)&(data['paint_coverage'].mean(-1) < .001)
    # This isolates the zero-height deck, excluding elevated paint/walkway.
    diffuse = data['diffuse_color']*(data['diffuse_direct']+data['diffuse_indirect'])
    glossy = data['glossy_color']*(data['glossy_direct']+data['glossy_indirect'])
    parts = {'diffuse': diffuse@A.LUMA, 'glossy': glossy@A.LUMA}
    light = {k: data['lightgroup_'+k]@A.LUMA for k in ('world', 'sun', 'other')}
    camera = np.array(PHYSICS['camera']['matrix'])[:3, 3]
    view = A.unit(camera-pos)
    n_dot_v = np.sum(A.unit(normal)*view, axis=-1)
    material = PHYSICS['materials']['S08 worn warm roadway']['graph']
    nodes = {n['name']: n for n in material['nodes']}
    principled = {r[0]: r[2] for r in nodes['Principled BSDF']['inputs']}
    ramp = nodes['Color Ramp']['color_ramp']['elements']
    rough = {r[0]: r[2] for r in nodes['Map Range']['inputs']}
    dcol = data['diffuse_color'][mask]
    return {
        'frame': 181, 'run_id': 49224353182, 'pixels': int(mask.sum()),
        'region': '|Position.worldZ|<.001, Normal.Z>.95, nonpaint; zero-height road-deck proxy, not object-ID mask',
        'material_graph_sha256': hashlib.sha256(json.dumps(material, sort_keys=True).encode()).hexdigest(),
        'base_ramp_linear_RGB': ramp, 'ramp_endpoint_Y': [float(np.array(r[1][:3])@A.LUMA) for r in ramp],
        'roughness_remap': [rough['To Min'], rough['To Max']],
        'principled': {k: principled[k] for k in ('Metallic', 'IOR', 'Specular IOR Level', 'Coat Weight')},
        'native_diffuse_color_RGB_median': np.median(dcol, axis=0).tolist(),
        'native_diffuse_color_Y': A.stats(dcol@A.LUMA),
        'native_combined_linear_Y': A.stats((data['combined_pre_compositor']@A.LUMA)[mask]),
        'native_normal_view_angle_degrees': A.stats(np.degrees(np.arccos(np.clip(n_dot_v[mask], -1, 1)))),
        'BSDF_energy_fraction': {k: float(v[mask].sum()/sum(p[mask].sum() for p in parts.values())) for k, v in parts.items()},
        'lightgroup_energy_fraction': {k: float(v[mask].sum()/sum(p[mask].sum() for p in light.values())) for k, v in light.items()},
        'decoded_AOV_sha256': hashes,
        'limits': ['DiffuseColor is an actual native BSDF color pass, not a recovered reference material.',
                   'Source RGB cannot uniquely separate illumination, albedo, shading, specular or display transform.',
                   'BSDF and lightgroup fractions are separate marginal decompositions; do not multiply them.',
                   'Albedo/roughness must stay fixed for the pending G causal test.']
    }


def main():
    anchors = []
    adjusted = copy.deepcopy(PHYSICS)
    nodes = {n['name']: n for n in adjusted['world']['graph']['nodes']}
    for category, node_name in (('clear', 'S08 observed clear teal atmosphere'),
                                ('cloud', 'S08 observed warm cloud illumination')):
        new_rows = []
        for row in COLOUR['observations'][category]:
            d = direction_at_pixel(166, row['xy'])
            anchors.append({
                'category': category, 'source_xy': row['xy'],
                'old_world_z': row['world_z'], 'new_world_direction': d.tolist(),
                'new_world_z': float(d[2]), 'old_elevation_degrees': float(np.degrees(np.arcsin(row['world_z']))),
                'new_elevation_degrees': float(np.degrees(np.arcsin(d[2]))),
                'new_azimuth_degrees': float(np.degrees(np.arctan2(d[1], d[0]))),
                'scene_linear_RGB_unchanged': row['scene_linear'],
                'observed_display_RGB': row['target_rgb_255']
            })
            new_rows.append([float(d[2]), [*row['scene_linear'], 1.]])
        new_rows.sort(key=lambda r: r[0])
        nodes[node_name]['color_ramp']['elements'] = [[0., new_rows[0][1]], *new_rows, [1., new_rows[-1][1]]]

    primary = REPO/'car_references/qa/clean_reflection_r12/upstream/sky_nishita.cpp'
    assert A.sha(primary) == A.NISHITA_SHA
    coeff = A.parse_spectral_constants(primary)
    xyz = np.array(A.load(REPO/'car_references/qa/clean_reflection_r12/ANGULAR_ENVIRONMENT_NUMERIC.json')['xyz_matrix'])
    reader_path = REPO/'car_references/qa/probes/audit_lookout_sky_numeric.py'
    spec = importlib.util.spec_from_file_location('read_hdr_existing', reader_path)
    reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(reader)
    cloud_path = OUT/'cloud_layers_2k.hdr'
    assert A.sha(cloud_path) == A.CLOUD_SHA
    cloud = reader.read_hdr(cloud_path)

    directions, omega = A.hemisphere(96, 384)
    current, full_g, old_camera = fields(directions, PHYSICS, cloud, coeff, xyz)
    new_camera, _ = A.camera_cloud_field(181, directions, adjusted, cloud)
    frame_samples = np.arange(144., 185.0001, .25)
    margin = union_margin(directions, frame_samples)
    inside = margin >= 0.
    # Pure counterfactual only: inward feather means exactly zero correction
    # outside the fixed union. No camera-following runtime selection.
    support = smoothstep(margin/np.radians(5.))
    h = gate(directions)
    weight = support*h
    bounded_old = current+(old_camera-current)*weight[:, None]
    bounded_reanchored = current+(new_camera-current)*weight[:, None]
    root = next(o for o in PHYSICS['objects'] if o['name'] == 'V01_R12_BODY_NORMAL_REFERENCE_ONLY')
    basis = np.array(root['matrix'])[:3, :3]
    normals = {'up': np.array([0., 0., 1.]), 'front': -basis[:, 1],
               'rear': basis[:, 1], 'driver_side': basis[:, 0], 'passenger_side': -basis[:, 0]}
    irradiances = {name: directional_irradiance(field, directions, omega, normals)
                  for name, field in (('current_D', current), ('G_full_upper_old_palette', full_g),
                                      ('bounded_old_palette_diagnostic', bounded_old),
                                      ('bounded_reanchored_palette_diagnostic', bounded_reanchored))}
    y_before = (current@A.LUMA)*directions[:, 2]*omega
    y_g = (full_g@A.LUMA)*directions[:, 2]*omega
    delta = y_g-y_before
    plateau = max(row['old_world_z'] for row in anchors)
    bins = [0., math.degrees(math.asin(plateau)), 35., 45., 60., 90.]
    elev = np.degrees(np.arcsin(directions[:, 2]))
    energy_regions = []
    for lo, hi in zip(bins[:-1], bins[1:]):
        m = (elev >= lo)&(elev < hi)
        energy_regions.append({'elevation_degrees': [lo, hi],
            'prior_up_Y': float(y_before[m].sum()), 'G_up_Y': float(y_g[m].sum()),
            'G_minus_prior_up_Y': float(delta[m].sum()),
            'outside_view_union_solid_angle_sr': float(np.count_nonzero(m&~inside)*omega)})
    hood = np.load(OUT/'private_native_hood_world_directions.npz')
    hood_rows = {}
    for key in ('rays', 'new_rays'):
        rays = hood[key]
        hm = union_margin(rays, frame_samples)
        hood_rows[key] = {
            'count': len(rays), 'inside_fixed_F_camera_view_union': int(np.count_nonzero(hm >= 0.)),
            'inward_five_degree_weight': A.stats(smoothstep(hm/np.radians(5.))),
            'elevation_degrees': A.stats(np.degrees(np.arcsin(rays[:, 2]))),
            'azimuth_degrees': A.stats(np.degrees(np.arctan2(rays[:, 1], rays[:, 0])))
        }
    view_elev = elev[inside]
    view_az = np.degrees(np.arctan2(directions[inside, 1], directions[inside, 0]))
    report = {
        'schema': 'V01_R13_READONLY_OBSERVED_SKY_SUPPORT_AND_ROAD_SEPARATION_R01',
        'status': 'NUMERIC_METHOD_PREPARATION_ONLY_PENDING_ACTUAL_G',
        'production_mutated': False, 'Blender_executed': False, 'render_calls': 0,
        'script_sha256': A.sha(__file__), 'native_D_physics_sha256': A.sha(PHYSICS_PATH),
        'source_colour_observation_sha256': A.sha(COLOUR_PATH), 'F_camera_helper_sha256': A.sha(CAMERA.__file__),
        'cloud_HDR_sha256': A.sha(cloud_path),
        'colour_anchors': anchors,
        'angular_support': {
            'construction': 'Union of fixed F-camera angular frusta for frames144..185 sampled every.25frame; world-space directions only, fixed for every output frame and ray family',
            'is_observed_colour_ground_truth': False,
            'observational_limit': 'Geometric FOV union is an upper bound: source title, actors and architecture occlude some directions. Only ten F166 sparse colour samples directly constrain the reanchored palettes. Other values inside union are inferred.',
            'hemisphere_grid': [96, 384], 'inside_union_solid_angle_sr': float(inside.sum()*omega),
            'inside_upper_hemisphere_fraction': float(inside.mean()),
            'inside_elevation_min_max_degrees': [float(view_elev.min()), float(view_elev.max())],
            'inside_azimuth_min_max_degrees': [float(view_az.min()), float(view_az.max())],
            'inward_feather_degrees': 5., 'feather_is_inferred_not_measured': True,
            'outside_union_weight_max': float(weight[~inside].max()),
            'outside_union_physical_prior_max_RGB_delta': float(np.abs(bounded_reanchored[~inside]-current[~inside]).max()),
            'prior_up_irradiance_fraction_from_outside_union': float(y_before[~inside].sum()/y_before.sum()),
            'G_signed_up_loss_fraction_from_outside_union': float(delta[~inside].sum()/delta.sum()),
            'G_signed_up_loss_fraction_above_old_last_colour_knot': float(delta[directions[:, 2] > plateau].sum()/delta.sum()),
            'lower_hemisphere': 'Not integrated; original lower-world field and smooth horizon transition retained'},
        'unoccluded_upper_hemisphere_irradiance': irradiances,
        'Y_fraction_change_vs_current_D': {name: {k: value[k]['Y']/irradiances['current_D'][k]['Y']-1. for k in normals}
                                         for name, value in irradiances.items() if name != 'current_D'},
        'G_up_energy_by_elevation': energy_regions,
        'old_D_hood_witness_directions': hood_rows,
        'native_road_material_and_AOVs': native_road_aovs(),
        'proposed_common_field': 'L(d)=P(d)+w(d)*(C_reanchored(d)-P(d)), same d/function for camera, diffuse, glossy, transmission and indirect rays. w is frozen world-angular support; no per-material, per-pixel, per-frame or per-ray-family gain.',
        'limits': [
            'The diagnostic is not implemented in production and has not been rendered.',
            'The old native hood footprint is re-evaluated with the F camera; it is not actual F181 coverage.',
            'Five-degree inward feather is a declared bounded hypothesis, not a radiance fit.',
            'The palette interpolation and licensed cloud coverage do not establish recovered physical HDR.',
            'Ten colour points came through an inverse-display hypothesis; saturated points have nonzero colour-roundtrip error.',
            'Native LUT/float32, geometry occlusion, indirect transport and rough reflection are not predicted by this unoccluded quadrature.',
            'Do not change road albedo/roughness, SUN, gain or exposure while awaiting the causal G result.'],
        'visual_pass': False, 'motion_pass': False}
    path = ARGS.output
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    print(json.dumps({'output': str(path), 'support': report['angular_support'],
                      'Y_fraction_change': report['Y_fraction_change_vs_current_D'],
                      'road': {k: report['native_road_material_and_AOVs'][k] for k in
                               ('pixels', 'native_diffuse_color_RGB_median', 'native_diffuse_color_Y',
                                'BSDF_energy_fraction', 'lightgroup_energy_fraction')}}, indent=2), flush=True)


if __name__ == '__main__':
    main()

