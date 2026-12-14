"""Pure numeric D181 sky-field audit and native AOV exposure-to-change map.

No Blender call, render or reference-video pixels. The previous primary
Nishita evaluator is reused. It is not a replacement for native transport.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np

from car_references.qa.clean_reflection_r12 import angular_environment_audit as A
from car_references.video01 import sunset_shared_radiance_r13 as C


def gate(directions):
    t = np.clip((directions[:, 2]-C.HORIZON_Z[0])/(C.HORIZON_Z[1]-C.HORIZON_Z[0]), 0., 1.)
    return t*t*(3.-2.*t)


def fields(directions, physics, cloud, coeff, xyz):
    """Actual D graph units, then the new upper-field connection."""
    nodes = {n['name']: n for n in physics['world']['graph']['nodes']}
    sun = next(o for o in physics['objects'] if o['name'] == 'Directional sunlight')
    sun_direction = A.unit(np.array(sun['matrix'])[:3, 2])
    original = nodes['S08 physical Nishita aligned to actual SUN']['properties']
    reduced = nodes['R12 coherent reflection same-sun lower-aerosol atmosphere']['properties']
    strength = A.inputs(nodes['Low sunset sky lighting'])['Strength']
    # Duplicate input labels are unsuitable dictionary keys. The gain is the
    # unlinked second scalar socket, recorded by its stable identifier.
    gain = next(row[2] for row in nodes[
        'R12 coherent reflection one neutral upper-sky irradiance gain']['inputs'] if row[0] == 'Value_001')
    assert abs(strength-.4) < 2e-6 and abs(gain-1.1335137233835768) < 2e-6
    assert original['dust_density'] > 2.39 and reduced['dust_density'] == 1.
    assert not original['sun_disc'] and not reduced['sun_disc']
    sky_old = A.nishita_radiance(directions, sun_direction, original, coeff, xyz)*strength
    sky_reduced = A.nishita_radiance(directions, sun_direction, reduced, coeff, xyz)*strength
    visible, coverage = A.camera_cloud_field(181, directions, physics, cloud)
    h = gate(directions)[:, None]
    current = sky_old*(1.-h)+sky_reduced*(.5+coverage[:, None])*gain*h
    candidate = current*(1.-h)+visible*h
    assert np.isfinite(current).all() and np.isfinite(candidate).all()
    assert np.min(current) >= 0 and np.min(candidate) >= 0
    return current, candidate, visible


def directional_irradiance(field, directions, omega, normals):
    result = {}
    for name, normal in normals.items():
        rgb = (field*np.maximum(directions@normal, 0.)[:, None]).sum(0)*omega
        result[name] = {'RGB': rgb.tolist(), 'Y': float(rgb@A.LUMA)}
    return result


def native_risk(analysis_path, decoded, physics):
    analysis = A.load(analysis_path)
    assert analysis['frame'] == 181
    verified, data = {}, {}
    names = ('position_xyz', 'normal_xyz', 'paint_coverage', 'combined_pre_compositor',
             'diffuse_color', 'diffuse_direct', 'diffuse_indirect', 'glossy_color',
             'glossy_direct', 'glossy_indirect', 'transmission_color', 'transmission_direct',
             'transmission_indirect', 'lightgroup_world', 'lightgroup_sun', 'lightgroup_other',
             'environment_camera_background')
    for name in names:
        path = decoded/(name+'.f32')
        verified[name] = A.sha(path)
        assert verified[name] == analysis['decode_records'][name]['decoded_sha256']
        planes = np.memmap(path, dtype='<f4', mode='r', shape=(4, 1280, 720))
        data[name] = np.moveaxis(planes[[2, 0, 1]], 0, -1).astype(np.float64)
    pos, normal = data['position_xyz'], data['normal_xyz']
    root = next(o for o in physics['objects'] if o['name'] == 'V01_R12_BODY_NORMAL_REFERENCE_ONLY')
    matrix = np.array(root['matrix'])
    local = (pos-matrix[:3, 3])@matrix[:3, :3]
    local_normal = normal@matrix[:3, :3]
    paint = data['paint_coverage'].mean(-1) >= .99
    geometry = (np.linalg.norm(normal, axis=-1) > .5)&(data['environment_camera_background'].max(-1) < 1e-6)
    diffuse = data['diffuse_color']*(data['diffuse_direct']+data['diffuse_indirect'])
    glossy = data['glossy_color']*(data['glossy_direct']+data['glossy_indirect'])
    transmission = data['transmission_color']*(data['transmission_direct']+data['transmission_indirect'])
    bsdf_y = (diffuse+glossy+transmission)@A.LUMA
    diffuse_fraction = (diffuse@A.LUMA)/np.maximum(bsdf_y, 1e-12)
    transmission_fraction = (transmission@A.LUMA)/np.maximum(bsdf_y, 1e-12)
    regions = {
        'ground_geometric_proxy': geometry&(normal[..., 2] > .95)&(np.abs(pos[..., 2]) < .08),
        'paint_side_panel_proxy': geometry&paint&(np.abs(local[..., 0]) > .65)
            &(local[..., 1] > -.35)&(local[..., 1] < 1.1)&(local[..., 2] > .35)
            &(local[..., 2] < .95)&(np.abs(local_normal[..., 0]) > .6),
        'paint_front_panel_proxy': geometry&paint&(local[..., 1] < -1.5)&(local_normal[..., 1] < -.6),
        'car_transmissive_first_surface_proxy': geometry&(np.abs(local[..., 0]) < 1.)
            &(local[..., 1] > -1.)&(local[..., 1] < 1.5)&(local[..., 2] > .5)
            &(local[..., 2] < 1.5)&(transmission_fraction > .3),
        'diffuse_dominant_nonpaint_geometry': geometry&~paint&(diffuse_fraction > .8),
    }
    energy = {'World': data['lightgroup_world']@A.LUMA,
              'SUN': data['lightgroup_sun']@A.LUMA,
              'other': data['lightgroup_other']@A.LUMA}
    total = sum(energy.values())
    rows = {}
    for name, mask in regions.items():
        denominator = float(total[mask].sum())
        sums = {k: float(v[mask].sum()) for k, v in energy.items()}
        bsdf_total = float(bsdf_y[mask].sum())
        rows[name] = {'pixels': int(mask.sum()),
                      'native_lightgroup_energy_fraction': {k: v/denominator for k, v in sums.items()} if denominator else {},
                      'native_BSDF_energy_fraction': {k: float((v@A.LUMA)[mask].sum())/bsdf_total
                          for k, v in [('diffuse', diffuse), ('glossy', glossy), ('transmission', transmission)]} if bsdf_total else {},
                      'native_combined_Y': A.stats((data['combined_pre_compositor']@A.LUMA)[mask]),
                      'native_World_fraction_pixelwise': A.stats(energy['World'][mask]/np.maximum(total[mask], 1e-12))}
    return {'actual_analysis_sha256': A.sha(analysis_path), 'decoded_cache_hashes_verified': verified,
            'regions': rows,
            'region_semantics': {
                'ground': 'Actual normal Z>.95 and |world position Z|<.08; may include paint/markings, excludes distant nonzero-height ground.',
                'side_panel': 'Paint coverage >=.99, |car X|>.65, car Y(-.35,1.1), car Z(.35,.95), |normal car X|>.6; not an object-ID door segmentation.',
                'front_panel': 'Paint coverage >=.99, car Y<-1.5, normal car Y<-.6; geometric proxy only.',
                'transmissive': 'Inside car bounds, native transmission fraction>.3; first surface, not isolated interior receivers.',
                'diffuse_nonpaint': 'Nonpaint first-hit geometry with reconstructed diffuse share>.8.'},
            'limits': ['World/SUN and BSDF families are separate marginal decompositions; their fractions must not be multiplied.',
                       'Old AOVs identify exposure to changed lighting, not a prediction of candidate pixel brightness.',
                       'Cabin bounce lighting and transmission cannot be isolated with these passes; native inspection remains mandatory.']}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--physics', type=Path, required=True)
    p.add_argument('--analysis', type=Path, required=True)
    p.add_argument('--decoded', type=Path, required=True)
    p.add_argument('--cloud-hdr', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    repo = Path(__file__).resolve().parents[3]
    base = repo/'car_references/qa/clean_reflection_r12'
    primary = base/'upstream/sky_nishita.cpp'
    reader_path = repo/'car_references/qa/probes/audit_lookout_sky_numeric.py'
    assert A.sha(args.cloud_hdr) == A.CLOUD_SHA and A.sha(primary) == A.NISHITA_SHA
    spec = importlib.util.spec_from_file_location('existing_hdr_reader', reader_path)
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    cloud = reader.read_hdr(args.cloud_hdr)
    physics = A.load(args.physics)
    assert physics['frame'] == [181, 0.]
    xyz = np.array(A.load(base/'ANGULAR_ENVIRONMENT_NUMERIC.json')['xyz_matrix'])
    coeff = A.parse_spectral_constants(primary)
    root = next(o for o in physics['objects'] if o['name'] == 'V01_R12_BODY_NORMAL_REFERENCE_ONLY')
    car_basis = np.array(root['matrix'])[:3, :3]
    normals = {'up': np.array([0, 0, 1]), 'east': np.array([1, 0, 0]),
               'west': np.array([-1, 0, 0]), 'north': np.array([0, 1, 0]),
               'south': np.array([0, -1, 0]), 'driver_side': car_basis[:, 0],
               'passenger_side': -car_basis[:, 0], 'front': -car_basis[:, 1],
               'rear': car_basis[:, 1]}
    rows = []
    for nz, na in ((48, 192), (96, 384)):
        directions, omega = A.hemisphere(nz, na)
        current, candidate, visible = fields(directions, physics, cloud, coeff, xyz)
        before = directional_irradiance(current, directions, omega, normals)
        after = directional_irradiance(candidate, directions, omega, normals)
        upper = directions[:, 2] >= C.HORIZON_Z[1]
        rows.append({'grid_uniform_z_azimuth': [nz, na], 'solid_angle_per_sample': omega,
                     'current_D_upper_hemisphere_irradiance': before,
                     'candidate_upper_hemisphere_irradiance': after,
                     'Y_fraction_change': {k: after[k]['Y']/before[k]['Y']-1. for k in normals},
                     'RGB_ratio': {k: (np.array(after[k]['RGB'])/before[k]['RGB']).tolist() for k in normals},
                     'sampled_pointwise_Y_ratio': A.stats((candidate@A.LUMA)/(current@A.LUMA)),
                     'upper_field_vs_camera_max_abs_RGB': float(np.abs(candidate[upper]-visible[upper]).max())})
        print(json.dumps({'grid': [nz, na], 'Y_fraction_change': rows[-1]['Y_fraction_change']}), flush=True)
    report = {'schema': 'V01_R13_SHARED_SKY_ENERGY_AND_NATIVE_RISK_R01',
              'status': 'ANALYTIC_CANDIDATE_NATIVE_VISUAL_AND_MOTION_PENDING',
              'actual_run_id': 49224353182, 'actual_source_commit': '5868b5f35edd556f4e98f82bd76e2453ed03632f',
              'script_sha256': A.sha(__file__), 'candidate_sha256': A.sha(C.__file__),
              'physics_sha256': A.sha(args.physics), 'cloud_HDR_sha256': A.sha(args.cloud_hdr),
              'primary_Nishita_sha256': A.sha(primary), 'angular_evaluator_sha256': A.sha(A.__file__),
              'RGBE_reader_sha256': A.sha(reader_path), 'frame_scope': list(C.FRAME_RANGE),
              'parameters': {'radiance_gain': C.RADIANCE_GAIN, 'horizon_z_smoothstep': list(C.HORIZON_Z),
                             'SUN_paint_camera_exposure_changes': False},
              'convergence': rows,
              'fine_vs_coarse_Y_relative_change': {k: rows[0]['candidate_upper_hemisphere_irradiance'][k]['Y']/
                  rows[1]['candidate_upper_hemisphere_irradiance'][k]['Y']-1. for k in normals},
              'native_old_AOV_risk': native_risk(args.analysis, args.decoded, physics),
              'limits': ['Upper-hemisphere quadrature is unoccluded; lower-hemisphere radiance is unchanged and omitted from directional totals.',
                         'Primary-equation float64 Nishita differs from native LUT/float32 sampling; it is not an actual physical ENV-pass measurement.',
                         'The camera field was independently checked at same world directions against actual native ENV, recorded in D181_SAME_DIRECTION_WORLD_COHERENCE.json.',
                         'No neutral irradiance gain or exposure compensation is applied. Reduced upper light is a deliberate consequence to inspect, not hidden.',
                         'Ideal rays and unoccluded irradiance do not predict a rough paint pixel or scene indirect transport.',
                         'The 48/192 and 96/384 grids check numerical resolution, not render quality or source similarity.'],
              'reference_pixels_used': False, 'Blender_executed': False, 'render_calls': 0,
              'visual_pass': False, 'motion_pass': False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
