"""Numeric contract for the bounded common sky; no Blender, render or image authoring.

The licensed HDR is read only to evaluate the existing cloud field. Original
video pixels are not loaded. Native G Position/Normal passes are diagnostic
witnesses and never enter the production helper or its data.
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import math
from pathlib import Path
import sys

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from car_references.qa.clean_reflection_r12 import angular_environment_audit as A
from car_references.qa.shared_sky_r13.audit_energy_and_native_risk import (
    fields, directional_irradiance)
from car_references.qa.clean_paint_r12 import analyze_native_components as NATIVE
from car_references.video01 import sunset_camera_r13 as CAMERA
from car_references.video01 import sunset_observed_field_r13 as C


def smoothstep(x):
    value = np.clip(x, 0., 1.)
    return value * value * (3. - 2. * value)


def frozen_signed_dot(directions, data, dtype=np.float64):
    # Emulates the shader's NORMALIZE, DOT, MIN and MAX; every plane is frozen.
    d = np.asarray(directions, dtype=dtype)
    d = d / np.sqrt(np.sum(d * d, axis=1))[:, None]
    union = np.full(len(d), -1., dtype=dtype)
    for frustum in data['frusta']:
        planes = np.asarray(frustum['planes'], dtype=dtype)
        dots = np.sum(d[:, None, :] * planes[None, :, :], axis=2)
        union = np.maximum(union, dots.min(axis=1))
    return union, d


def shader_weight(directions, data, dtype=np.float64):
    union, d = frozen_signed_dot(directions, data, dtype)
    inset = dtype(C.INSET_DOT)
    angle = np.arcsin(np.clip(union - inset, dtype(-1.), dtype(1.)))
    support = smoothstep(angle / dtype(math.radians(C.FEATHER_DEGREES)))
    horizon = smoothstep(d[:, 2] / dtype(C.HORIZON_Z[1]))
    return support * horizon


def dense_union_margin(directions):
    ty = 18. / CAMERA.LENS_MM
    tx = ty * 9. / 16.
    margin = np.full(len(directions), -1.)
    for frame in np.arange(144., 185.0001, .25):
        _, fw, right, up = map(np.array, CAMERA.camera_basis(float(frame)))
        planes = A.unit(np.array([fw * tx + right, fw * tx - right,
                                  fw * ty + up, fw * ty - up]))
        margin = np.maximum(margin, (directions @ planes.T).min(1))
    return np.arcsin(np.clip(margin, -1., 1.))


def boundary_witnesses(data):
    points, inward = [], []
    for frustum in data['frusta']:
        _, fw, _, _ = map(np.array, CAMERA.camera_basis(frustum['frame']))
        planes = np.array(frustum['planes'])
        for plane in planes:
            center = A.unit(fw - (fw @ plane) * plane)
            tangent = A.unit(np.cross(plane, center))
            angles = np.linspace(-.65, .65, 401)
            edge = center[None, :] * np.cos(angles[:, None]) + tangent[None, :] * np.sin(angles[:, None])
            own = (edge @ planes.T).min(1)
            union, _ = frozen_signed_dot(edge, data)
            select = (own >= -1e-12) & (union <= 1e-12)
            points.extend(edge[select]); inward.extend(np.tile(plane, (int(select.sum()), 1)))
    return np.array(points), np.array(inward)


def native_G_hood_witnesses(workspace):
    base = workspace / 'evidence/r13g/car-replay-receipts-49232110720-1-v01-000-000181-000181/paint_components/F000181'
    output = workspace / 'evidence/r13g/components181_analysis'
    analysis = A.load(output / 'NATIVE_COMPONENT_ANALYSIS.json')
    assert analysis['native_probe_sha256'] == NATIVE.PROBE_SHA
    physics = A.load(base / 'production_scene_fingerprint_payload.json')
    hood = A.load(base / 'native_hood_normals_and_contact.json')
    passes = {}
    for name in ('position_xyz', 'normal_xyz', 'paint_coverage', 'combined_pre_compositor'):
        path = output / 'decoded_linear_gbrapf32le' / (name + '.f32')
        assert A.sha(path) == analysis['decode_records'][name]['decoded_sha256']
        passes[name] = np.memmap(path, mode='r', dtype='<f4', shape=(4, 1280, 720))
    core, _ = NATIVE.validate_masks(passes)
    positions, normals = NATIVE.rgb(passes['position_xyz']), NATIVE.rgb(passes['normal_xyz'])
    mask, _, metadata = NATIVE.hood_membership(positions, core, hood)
    camera = np.array(physics['camera']['matrix'])[:3, 3]
    normal = A.unit(normals[mask].astype(float))
    view = A.unit(camera - positions[mask])
    reflected = A.unit(2. * np.sum(normal * view, axis=1)[:, None] * normal - view)
    return reflected, {
        'run_id': 49232110720, 'frame': 181,
        'analysis_sha256': A.sha(output / 'NATIVE_COMPONENT_ANALYSIS.json'),
        'physics_sha256': A.sha(base / 'production_scene_fingerprint_payload.json'),
        'mask': metadata,
        'limits': 'Actual G has F camera/geometry; Position is first-sample and Normal is sample-averaged under motion blur. Ideal reflection is not a rough-BSDF transport prediction.'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = C.load_frozen_data()
    assert A.sha(REPO / 'car_references/video01/sunset_shared_radiance_r13.py') == '67e06fd9a7ad278e4a730c4f9211cf4db71f97f4444fe71fd3d61798b2ab90a7'
    observations = REPO / 'car_references/qa/V01_S08_SKY_COLOR_REPAIR.json'
    assert A.sha(observations) == data['source_colour_observations_sha256']
    original = A.load(observations)
    for category in ('clear', 'cloud'):
        assert [a['scene_linear_RGB'] for a in data['anchors'] if a['category'] == category] == [a['scene_linear'] for a in original['observations'][category]]
    anchor_directions = np.array([a['world_direction'] for a in data['anchors']])
    anchor_weights = shader_weight(anchor_directions, data)
    anchor_float32 = shader_weight(anchor_directions, data, np.float32)
    assert np.all(anchor_weights == 1.) and np.all(anchor_float32 == 1.)

    d, omega = A.hemisphere(192, 768)
    dense = dense_union_margin(d)
    signed, _ = frozen_signed_dot(d, data)
    selected = signed >= 0.
    dense_inside = dense >= 0.
    weights = shader_weight(d, data)
    weights32 = shader_weight(d, data, np.float32)
    full_weight = smoothstep(dense / math.radians(C.FEATHER_DEGREES)) * smoothstep(d[:, 2] / .1)
    assert not np.any(selected & ~dense_inside)
    assert np.all(weights[~selected] == 0.) and np.all(weights32[~dense_inside] == 0.)
    # All data points, grid samples and true outer-boundary witnesses share
    # the same Python/shader function. No frame or ray-family selector exists.
    boundary, inward = boundary_witnesses(data)
    assert len(boundary) > 0
    offsets = [1e-3, 1e-4, 1e-5, 1e-6]
    continuity = []
    for epsilon in offsets:
        outer = A.unit(boundary - epsilon * inward)
        inner = A.unit(boundary + epsilon * inward)
        outside = shader_weight(outer, data)
        outside32 = shader_weight(outer, data, np.float32)
        inside = shader_weight(inner, data)
        assert np.all(outside == 0.) and np.all(outside32 == 0.)
        continuity.append({'direction_offset_norm': epsilon,
                           'outside_weight_max_float64': float(outside.max()),
                           'outside_weight_max_float32': float(outside32.max()),
                           'inside_weight_max': float(inside.max())})
    rng = np.random.default_rng(1308)
    random = A.unit(rng.normal(size=(12000, 3)))
    vectors = np.vstack([random, anchor_directions, boundary])
    scalar = np.array([C.support_weight(row, data) for row in vectors])
    vectorized = shader_weight(vectors, data)
    scalar_error = float(np.max(np.abs(scalar - vectorized)))
    assert scalar_error < 1e-12
    assert np.all(shader_weight(random[random[:, 2] <= 0], data) == 0.)

    physics_path = args.workspace / 'evidence/r13d/car-receipts-49224353182-1-v01-001-000181-000181/paint_components/F000181/production_scene_fingerprint_payload.json'
    assert A.sha(physics_path) == '2699c93e4ff54d89f054ad825ea469532dfde24fb05a864e40308e0cb39be79d'
    physics = A.load(physics_path)
    adjusted = copy.deepcopy(physics)
    nodes = {n['name']: n for n in adjusted['world']['graph']['nodes']}
    for category, name in (('clear', 'S08 observed clear teal atmosphere'),
                           ('cloud', 'S08 observed warm cloud illumination')):
        nodes[name]['color_ramp']['elements'] = [[z, [*rgb, 1.]] for z, rgb in data['palettes'][category]]
    primary = REPO / 'car_references/qa/clean_reflection_r12/upstream/sky_nishita.cpp'
    assert A.sha(primary) == A.NISHITA_SHA
    coefficients = A.parse_spectral_constants(primary)
    xyz = np.array(A.load(REPO / 'car_references/qa/clean_reflection_r12/ANGULAR_ENVIRONMENT_NUMERIC.json')['xyz_matrix'])
    hdr_path = args.workspace / 'research/clean_reflection_r13/cloud_layers_2k.hdr'
    assert A.sha(hdr_path) == A.CLOUD_SHA
    reader_path = REPO / 'car_references/qa/probes/audit_lookout_sky_numeric.py'
    spec = importlib.util.spec_from_file_location('existing_licensed_HDR_reader', reader_path)
    reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(reader)
    cloud = reader.read_hdr(hdr_path)
    root = next(o for o in physics['objects'] if o['name'] == 'V01_R12_BODY_NORMAL_REFERENCE_ONLY')
    basis = np.array(root['matrix'])[:3, :3]
    normals = {'up': np.array([0., 0., 1.]), 'front': -basis[:, 1],
               'rear': basis[:, 1], 'driver_side': basis[:, 0], 'passenger_side': -basis[:, 0]}
    irradiance_rows = []
    for nz, na in ((48, 192), (96, 384)):
        directions, solid = A.hemisphere(nz, na)
        prior, rejected_g, _ = fields(directions, physics, cloud, coefficients, xyz)
        colour, _ = A.camera_cloud_field(181, directions, adjusted, cloud)
        weight = shader_weight(directions, data)
        # This is algebraically the production MIX, with exact prior at w=0.
        field = prior * (1. - weight[:, None]) + colour * weight[:, None]
        outside = weight == 0.
        assert np.array_equal(field[outside], prior[outside])
        assert np.isfinite(field).all() and (field >= 0.).all()
        values = {k: directional_irradiance(v, directions, solid, normals)
                  for k, v in (('prior_D', prior), ('rejected_all_upper_G', rejected_g), ('bounded_candidate', field))}
        irradiance_rows.append({'grid': [nz, na], 'irradiance': values,
            'candidate_Y_fraction_change_vs_prior': {k: values['bounded_candidate'][k]['Y'] / values['prior_D'][k]['Y'] - 1. for k in normals},
            'outside_support_max_RGB_delta': float(np.abs(field[outside] - prior[outside]).max())})

    old = np.load(args.workspace / 'research/clean_reflection_r13/private_native_hood_world_directions.npz')
    actual_rays, actual_metadata = native_G_hood_witnesses(args.workspace)
    witnesses = {}
    for name, rays in (('old_D_pale_region_original_camera', old['rays']),
                       ('old_D_pale_region_F_camera_reprojection', old['new_rays']),
                       ('actual_G_full_native_hood_core_F_camera', actual_rays)):
        signed, _ = frozen_signed_dot(rays, data)
        weight = shader_weight(rays, data)
        witnesses[name] = {'count': len(rays), 'inside_five_frusta': int(np.count_nonzero(signed >= 0.)),
            'plateau_weight_one': int(np.count_nonzero(weight == 1.)), 'zero_weight_prior_preserved': int(np.count_nonzero(weight == 0.)),
            'weight': A.stats(weight), 'elevation_degrees': A.stats(np.degrees(np.arcsin(np.clip(rays[:, 2], -1., 1.))))}
    fine, coarse = irradiance_rows[1], irradiance_rows[0]
    report = {
        'schema': 'V01_R13_OBSERVED_BOUNDED_COMMON_SKY_NUMERIC_AUDIT_R01',
        'status': 'NUMERIC_CONTRACT_PASS_NATIVE_CANARY_REQUIRED',
        'helper_sha256': A.sha(C.__file__), 'data_sha256': A.sha(C.DATA_PATH),
        'audit_sha256': A.sha(__file__), 'camera_helper_sha256': A.sha(CAMERA.__file__),
        'source_colour_observations_sha256': A.sha(observations),
        'actual_D_physics_sha256': A.sha(physics_path), 'licensed_cloud_HDR_sha256': A.sha(hdr_path),
        'primary_Nishita_sha256': A.sha(primary), 'angular_evaluator_sha256': A.sha(A.__file__),
        'palette': {'measured_RGB_count': 10, 'RGB_values_unchanged': True,
            'calibration_frame': 166, 'anchors': data['anchors'],
            'float64_and_float32_anchor_support_weights': [anchor_weights.tolist(), anchor_float32.tolist()],
            'feather_selection': data['feather_selection']},
        'fixed_support': {'frames': list(C.SUPPORT_FRAMES), 'inward_feather_degrees': C.FEATHER_DEGREES,
            'inset_dot': C.INSET_DOT, 'support_grid': [192, 768],
            'five_frusta_solid_angle_sr': float(selected.sum() * omega),
            'dense_165_frusta_solid_angle_sr': float(dense_inside.sum() * omega),
            'omitted_dense_union_solid_angle_sr': float(np.count_nonzero(dense_inside & ~selected) * omega),
            'outside_dense_union_samples': int(np.count_nonzero(selected & ~dense_inside)),
            'max_dense_minus_five_feather_weight': float((full_weight - weights).max()),
            'mean_dense_minus_five_feather_weight': float((full_weight - weights).mean()),
            'inference': 'Inscribed union of five key frusta; no support reaches outside the full quarter-frame union. Tiny omitted corner directions use the unchanged prior.',
            'frustum_is_upper_bound_not_direct_sky_mask': True},
        'numeric_parity': {'scalar_vs_vectorized_max_weight_error': scalar_error,
            'float64_vs_float32_max_grid_weight_error': float(np.abs(weights - weights32).max()),
            'float32_weight_positive_outside_dense_union': int(np.count_nonzero(weights32[~dense_inside] > 0.)),
            'conservative_dot_inset': '2e-6 exceeds accumulated float32 unit-vector/dot rounding; additionally checked on full grid and true outer-boundary witnesses.',
            'outer_boundary_witness_count': len(boundary), 'boundary_continuity': continuity,
            'lower_hemisphere_correction_is_zero': True,
            'shader_runtime_parity_status': 'NOT_EXECUTED_NATIVE_CANARY_REQUIRED'},
        'upper_unoccluded_irradiance': irradiance_rows,
        'fine_vs_coarse_candidate_Y_relative': {k: coarse['irradiance']['bounded_candidate'][k]['Y'] / fine['irradiance']['bounded_candidate'][k]['Y'] - 1. for k in normals},
        'hood_direction_witnesses': witnesses, 'actual_G_hood_provenance': actual_metadata,
        'same_field_all_ray_families': True, 'outside_support_prior_exact_algebraically': True,
        'production_hook_changed': False, 'G_helper_changed': False,
        'SUN_paint_road_camera_exposure_changed': False,
        'source_raster_pixels_used': False, 'Blender_executed': False, 'render_calls': 0,
        'limits': [
            'Support and palette are static world-direction hypotheses, not a reconstructed original HDR.',
            'Only ten sparse F166 colours are observed; cloud mixture, interpolation and unobserved transition directions remain inferred.',
            'All ten palette directions have weight one, but licensed cloud coverage/detail means the final mixed radiance is not a promise of exact source display RGB.',
            'Three-degree feather has zero first derivative at its boundaries; min/max support and linear palettes are continuous with interior gradient seams.',
            'Native float32 nodes, background unit conversion and graph runtime must still be verified by GitHub render receipts.',
            'Unoccluded upper irradiance omits retained lower world, occlusion and interreflection; it is not predicted pixel brightness.',
            'Camera/background transition to the prior near outer angular support may be visible and must be inspected.',
            'Actual G hood normal/position ideal rays are diagnostic, not BRDF samples or a lighting solution.',
            'Road was already too dark before G; preserving most prior irradiance alone cannot establish road acceptance.'],
        'visual_pass': False, 'motion_pass': False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(json.dumps({'status': report['status'], 'support': report['fixed_support'],
                      'parity': report['numeric_parity'], 'fine_Y_fraction_change': fine['candidate_Y_fraction_change_vs_prior'],
                      'hood': witnesses}, indent=2))


if __name__ == '__main__':
    main()
