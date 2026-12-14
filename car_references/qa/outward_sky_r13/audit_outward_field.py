"""One common outward sky field: pure angular/energy checks, no rendering.

Source raster pixels are never loaded. The existing licensed HDR and exact
native K181 Position/Normal passes are read-only diagnostic inputs.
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
from car_references.qa.clean_paint_r12 import analyze_native_components as NATIVE
from car_references.qa.observed_sky_r13.audit_bounded_field import frozen_signed_dot, shader_weight as k_weight
from car_references.qa.shared_sky_r13.audit_energy_and_native_risk import fields, directional_irradiance
from car_references.video01 import sunset_outward_field_r13 as C
from car_references.video01 import sunset_observed_field_r13 as BASE
from car_references.video01 import sunset_camera_r13 as CAMERA


def smoothstep(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3.-2.*x)


def angular_margin(directions, data, dtype=np.float64):
    union, normalized = frozen_signed_dot(directions, data, dtype)
    return np.arcsin(np.clip(union-dtype(BASE.INSET_DOT), dtype(-1.), dtype(1.))), normalized


def weights(directions, data, dtype=np.float64):
    margin, d = angular_margin(directions, data, dtype)
    lo = dtype(-math.radians(C.PLATEAU_PADDING_DEGREES+C.OUTWARD_APRON_DEGREES))
    hi = dtype(-math.radians(C.PLATEAU_PADDING_DEGREES))
    angular = smoothstep((margin-lo)/(hi-lo))
    horizon = smoothstep(d[:, 2]/dtype(BASE.HORIZON_Z[1]))
    return angular*horizon, angular, margin


def exact_monotone_derivative_proof():
    rows = []
    for channel, name in zip(CAMERA._CHANNELS[3:], ('heading', 'pitch', 'roll')):
        h = np.diff([f for f, v in channel])
        delta = np.diff([v for f, v in channel])/h
        slopes = [delta[0]]
        for i in range(1, len(channel)-1):
            if delta[i-1]*delta[i] <= 0.:
                slopes.append(0.)
            else:
                w1, w2 = 2*h[i]+h[i-1], h[i]+2*h[i-1]
                slopes.append((w1+w2)/(w1/delta[i-1]+w2/delta[i]))
        slopes.append(delta[-1])
        for i, (left, right) in enumerate(zip(channel, channel[1:])):
            a = 2*left[1]-2*right[1]+h[i]*(slopes[i]+slopes[i+1])
            b = -3*left[1]+3*right[1]-h[i]*(2*slopes[i]+slopes[i+1])
            c = h[i]*slopes[i]
            probes = [0., 1.]
            if abs(a) > 1e-16 and 0. < -b/(3*a) < 1.:
                probes.append(-b/(3*a))
            signed = np.sign(delta[i])*np.array([3*a*t*t+2*b*t+c for t in probes])/h[i]
            assert signed.min() >= -1e-14
            # Independent polynomial identity check against the pinned sampler.
            error = max(abs(((a*t+b)*t+c)*t+left[1]-CAMERA._baseline._sample(
                channel, left[0]+t*h[i])) for t in (.125, .375, .625, .875))
            assert error < 1e-14
            rows.append({'channel': name, 'frames': [left[0], right[0]],
                'signed_derivative_min_rad_per_frame': float(signed.min()),
                'signed_derivative_max_rad_per_frame': float(signed.max()),
                'polynomial_sampler_error_max': error})
    return rows


def full_border_proof(data, profile):
    # Pixel-edge endpoints, plus every native pixel-centre position on each
    # physical image edge. No sparse corner-only coverage assertion.
    x = np.r_[-1., 2*(np.arange(720)+.5)/720-1., 1.]
    y = np.r_[-1., 2*(np.arange(1280)+.5)/1280-1., 1.]
    xy = np.vstack([np.c_[x, -np.ones_like(x)], np.c_[x, np.ones_like(x)],
                    np.c_[-np.ones_like(y), y], np.c_[np.ones_like(y), y]])
    lo, hi = profile['camera_frame_range_with_native_shutter']
    frames = sorted(set(np.r_[np.arange(lo, hi, .125), hi, BASE.SUPPORT_FRAMES].tolist()))
    minimum = [1., 1.]; min_margin = 1.; failures = [0, 0]; total = 0
    max_difference = 0.; horizon_partial = 0; key_rows = []
    for frame in frames:
        _, fw, right, up = map(np.array, CAMERA.camera_basis(frame))
        ty = 18./CAMERA.LENS_MM; tx = ty*9./16.
        d = A.unit(fw+xy[:, :1]*tx*right+xy[:, 1:]*ty*up)
        w, aw, margin = weights(d, data)
        w32, aw32, _ = weights(d, data, np.float32)
        total += len(d); horizon_partial += int(np.count_nonzero(w < 1.))
        for i, value in enumerate((aw, aw32)):
            minimum[i] = min(minimum[i], float(value.min()))
            failures[i] += int(np.count_nonzero(value != 1.))
        min_margin = min(min_margin, float(margin.min()))
        max_difference = max(max_difference, float(np.abs(w-w32).max()))
        if frame in BASE.SUPPORT_FRAMES:
            key_rows.append({'frame': frame, 'angular_plateau_all_borders': bool(np.all(aw == 1.)),
                'minimum_margin_degrees': float(np.degrees(margin.min())),
                'unchanged_lower_world_horizon_partial_count': int(np.count_nonzero(w < 1.))})
    assert failures == [0, 0]
    return {'native_gate': [720, 1280], 'border_directions_per_frame': len(xy),
        'frames_checked': len(frames), 'continuous_range_including_shutter': [lo, hi],
        'sampling_step_frames': .125, 'direction_checks': total,
        'float64_float32_nonplateau_border_counts': failures,
        'float64_float32_min_angular_weight': minimum,
        'minimum_signed_margin_degrees': math.degrees(min_margin),
        'total_weight_float64_float32_max_difference': max_difference,
        'unchanged_lower_world_horizon_partial_count': horizon_partial,
        'key_frame_rows': key_rows,
        'continuous_proof': 'Pinned monotone Hermite Euler channels bound rotation to one frozen endpoint by half the L1 orientation change. Every image ray is thereby inside the1.20degree padded plateau for continuous time, not just sampled borders.',
        'angular_plateau_is_distinct_from_retained_lower_world_horizon': True}


def native_K_hood_witnesses(workspace):
    base = workspace/'evidence/r13k/car-receipts-49236129621-1-v01-002-000181-000181/paint_components/F000181'
    output = workspace/'research/observed_sky_r13/k181_actual'
    path = output/'NATIVE_COMPONENT_ANALYSIS.json'
    analysis = A.load(path)
    assert analysis['frame'] == 181
    assert analysis['native_probe_sha256'] == '3e2c51c8762f9e9fca93014fe8280516f360f8ede025dfd8dfb97f4d4f4902f9'
    assert 181 in NATIVE.CAPTURE_PRODUCERS[analysis['native_probe_sha256']]
    physics = A.load(base/'production_scene_fingerprint_payload.json')
    hood = A.load(base/'native_hood_normals_and_contact.json')
    passes = {}
    decoded_hashes = {}
    for name in ('position_xyz', 'normal_xyz', 'paint_coverage', 'combined_pre_compositor'):
        p = output/'decoded_linear_gbrapf32le'/(name+'.f32')
        decoded_hashes[name] = A.sha(p)
        assert decoded_hashes[name] == analysis['decode_records'][name]['decoded_sha256']
        passes[name] = np.memmap(p, mode='r', dtype='<f4', shape=(4, 1280, 720))
    core, _ = NATIVE.validate_masks(passes)
    positions, normals = NATIVE.rgb(passes['position_xyz']), NATIVE.rgb(passes['normal_xyz'])
    mask, _, membership = NATIVE.hood_membership(positions, core, hood)
    normal = A.unit(normals[mask].astype(float))
    view = A.unit(np.array(physics['camera']['matrix'])[:3, 3]-positions[mask])
    reflected = A.unit(2.*np.sum(normal*view, axis=1)[:, None]*normal-view)
    assert len(reflected) == 5436
    return reflected, {'run_id': 49236129621, 'frame': 181,
        'source_commit': '947b0721642c9a1c419a65a53c230f2a27ae153a',
        'native_producer_sha256': analysis['native_probe_sha256'],
        'analysis_sha256': A.sha(path), 'physics_sha256': A.sha(base/'production_scene_fingerprint_payload.json'),
        'hood_geometry_sha256': A.sha(base/'native_hood_normals_and_contact.json'),
        'decoded_hashes_verified': decoded_hashes, 'membership': membership,
        'limits': 'Actual native first-sample Position and sample-averaged Normal. Ideal reflected directions are diagnostic; they do not predict rough BRDF transport or final beauty.'}


def main():
    p = argparse.ArgumentParser(); p.add_argument('--workspace', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True); args = p.parse_args()
    profile, data = C.load_profile()
    derivative = exact_monotone_derivative_proof()
    border = full_border_proof(data, profile)
    anchors = np.array([a['world_direction'] for a in data['anchors']])
    observations = REPO/'car_references/qa/V01_S08_SKY_COLOR_REPAIR.json'
    assert A.sha(observations) == data['source_colour_observations_sha256']
    original = A.load(observations)
    for category in ('clear', 'cloud'):
        assert [a['scene_linear_RGB'] for a in data['anchors'] if a['category'] == category] == [a['scene_linear'] for a in original['observations'][category]]
    anchor_w = weights(anchors, data)[0]; anchor_w32 = weights(anchors, data, np.float32)[0]
    assert np.all(anchor_w == 1.) and np.all(anchor_w32 == 1.)
    rng = np.random.default_rng(1326)
    random = A.unit(rng.normal(size=(12000, 3)))
    directions, solid = A.hemisphere(192, 768)
    all_weight, all_angular, margins = weights(directions, data)
    original_signed_dot, _ = frozen_signed_dot(directions, data)
    all_weight32, _, _ = weights(directions, data, np.float32)
    scalar = np.array([C.support_weight(row, data) for row in random])
    vectorized = weights(random, data)[0]
    scalar_error = float(np.abs(scalar-vectorized).max()); assert scalar_error < 1e-12
    assert np.all(weights(random[random[:, 2] <= 0.], data)[0] == 0.)
    far = margins <= -math.radians(4.2)
    assert np.all(all_weight[far] == 0.)
    # Both exact smoothstep endpoints are C1. Support min/max is continuous;
    # its interior derivative seams are not claimed globally C1.
    endpoint_rows = []
    for eps in (1e-3, 1e-4, 1e-5, 1e-6):
        t = eps/math.radians(C.OUTWARD_APRON_DEGREES)
        endpoint_rows.append({'angle_offset_rad': eps,
            'lower_boundary_inside_weight': float(smoothstep(t)),
            'upper_boundary_inside_one_minus_weight': float(1.-smoothstep(1.-t))})
    native_rays, native_provenance = native_K_hood_witnesses(args.workspace)
    hood_w, hood_a, hood_m = weights(native_rays, data)
    old_w = k_weight(native_rays, data)
    witnesses = {'count': len(native_rays),
        'K_full_weight_one': int(np.count_nonzero(old_w == 1.)),
        'candidate_angular_plateau_count': int(np.count_nonzero(hood_a == 1.)),
        'candidate_full_weight_one': int(np.count_nonzero(hood_w == 1.)),
        'candidate_far_prior_count': int(np.count_nonzero(hood_w == 0.)),
        'candidate_weight': A.stats(hood_w), 'K_weight': A.stats(old_w),
        'ideal_reflection_elevation_degrees': A.stats(np.degrees(np.arcsin(np.clip(native_rays[:, 2], -1., 1.))))}

    physics_path = args.workspace/'evidence/r13d/car-receipts-49224353182-1-v01-001-000181-000181/paint_components/F000181/production_scene_fingerprint_payload.json'
    assert A.sha(physics_path) == '2699c93e4ff54d89f054ad825ea469532dfde24fb05a864e40308e0cb39be79d'
    physics = A.load(physics_path); adjusted = copy.deepcopy(physics)
    nodes = {n['name']: n for n in adjusted['world']['graph']['nodes']}
    for category, name in (('clear', 'S08 observed clear teal atmosphere'), ('cloud', 'S08 observed warm cloud illumination')):
        nodes[name]['color_ramp']['elements'] = [[z, [*rgb, 1.]] for z, rgb in data['palettes'][category]]
    primary = REPO/'car_references/qa/clean_reflection_r12/upstream/sky_nishita.cpp'
    assert A.sha(primary) == A.NISHITA_SHA
    coefficients = A.parse_spectral_constants(primary)
    xyz = np.array(A.load(REPO/'car_references/qa/clean_reflection_r12/ANGULAR_ENVIRONMENT_NUMERIC.json')['xyz_matrix'])
    hdr_path = args.workspace/'research/clean_reflection_r13/cloud_layers_2k.hdr'
    assert A.sha(hdr_path) == A.CLOUD_SHA
    reader_path = REPO/'car_references/qa/probes/audit_lookout_sky_numeric.py'
    spec = importlib.util.spec_from_file_location('existing_licensed_HDR_reader', reader_path)
    reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(reader)
    cloud = reader.read_hdr(hdr_path)
    root = next(o for o in physics['objects'] if o['name'] == 'V01_R12_BODY_NORMAL_REFERENCE_ONLY')
    basis = np.array(root['matrix'])[:3, :3]
    normals = {'up': np.array([0., 0., 1.]), 'front': -basis[:, 1], 'rear': basis[:, 1],
               'driver_side': basis[:, 0], 'passenger_side': -basis[:, 0]}
    energy = []
    for nz, na in ((48, 192), (96, 384)):
        rays, omega = A.hemisphere(nz, na)
        prior, _, _ = fields(rays, physics, cloud, coefficients, xyz)
        colour, _ = A.camera_cloud_field(181, rays, adjusted, cloud)
        w = weights(rays, data)[0]; kw = k_weight(rays, data)
        candidate = prior*(1.-w[:, None])+colour*w[:, None]
        old = prior*(1.-kw[:, None])+colour*kw[:, None]
        assert np.array_equal(candidate[w == 0.], prior[w == 0.])
        assert np.isfinite(candidate).all() and (candidate >= 0.).all()
        values = {name: directional_irradiance(field, rays, omega, normals)
                  for name, field in (('prior_D', prior), ('K_inward', old), ('outward_candidate', candidate))}
        energy.append({'grid': [nz, na], 'irradiance': values,
            'candidate_Y_fraction_change_vs_prior': {n: values['outward_candidate'][n]['Y']/values['prior_D'][n]['Y']-1. for n in normals},
            'candidate_Y_fraction_change_vs_K': {n: values['outward_candidate'][n]['Y']/values['K_inward'][n]['Y']-1. for n in normals},
            'outside_apron_max_RGB_delta': float(np.abs(candidate[w == 0.]-prior[w == 0.]).max())})
    fine, coarse = energy[1], energy[0]
    report = {'schema': 'V01_R13_S08_OUTWARD_APRON_NUMERIC_PREFLIGHT_R01',
        'status': 'PURE_CONTRACT_PASS_NATIVE_EDGE_HOOD_ROAD_AND_MOTION_REVIEW_PENDING',
        'helper_sha256': A.sha(C.__file__), 'profile_sha256': A.sha(C.DATA_PATH),
        'audit_sha256': A.sha(__file__), 'base_K_helper_sha256': A.sha(BASE.__file__),
        'camera_helper_sha256': A.sha(CAMERA.__file__), 'source_colour_observations_sha256': A.sha(observations),
        'original_D_physics_sha256': A.sha(physics_path), 'licensed_cloud_HDR_sha256': A.sha(hdr_path),
        'primary_Nishita_sha256': A.sha(primary), 'angular_evaluator_sha256': A.sha(A.__file__),
        'continuous_cover': {'profile': profile, 'monotone_derivative_identity': derivative},
        'full_image_border': border,
        'ten_RGB_observations_unchanged': True, 'anchor_float64_float32_full_weights': [anchor_w.tolist(), anchor_w32.tolist()],
        'support_upper_hemisphere': {'grid': [192, 768],
            'original_five_frusta_solid_angle_sr': float(np.count_nonzero(original_signed_dot >= 0.)*solid),
            'padded_angular_plateau_solid_angle_sr': float(np.count_nonzero(all_angular == 1.)*solid),
            'nonzero_apron_and_plateau_solid_angle_sr': float(np.count_nonzero(all_angular > 0.)*solid),
            'far_prior_solid_angle_sr': float(np.count_nonzero(far)*solid),
            'extra_plateau_and_apron_are_inferred': True,
            'far_prior_signed_margin_degrees': -4.2,
            'prior_exact_immediately_outside_observed_union': False},
        'parity_and_continuity': {'scalar_vectorized_max_error': scalar_error,
            'float64_float32_upper_grid_max_error': float(np.abs(all_weight-all_weight32).max()),
            'smoothstep_endpoint_limits': endpoint_rows,
            'lower_hemisphere_weight_exact_zero': True,
            'fixed_field_no_time_or_ray_family_selector': True,
            'native_shader_execution': False},
        'actual_K181_ideal_hood_reflection_witnesses': witnesses, 'native_K181_provenance': native_provenance,
        'upper_unoccluded_irradiance': energy,
        'coarse_fine_candidate_Y_relative': {n: coarse['irradiance']['outward_candidate'][n]['Y']/fine['irradiance']['outward_candidate'][n]['Y']-1. for n in normals},
        'RGB_gain_SUN_paint_road_camera_exposure_changed': False, 'production_hook_changed': False,
        'source_raster_loaded': False, 'Blender_executed': False, 'render_calls': 0,
        'visual_pass': False, 'motion_pass': False,
        'limits': ['Ten colours are sparse observations, not a reconstructed source HDR.',
            'Padded plateau and outward apron include inferred unobserved directions; outside4.2degree signed plane-margin support the prior is exact.',
            'The continuous geometric cover is conservative; image borders are additionally sampled across shutter time in float64/float32.',
            'The retained worldZ0..0.1 horizon blend is independent of the angular plateau. Sky/ground horizon inspection remains required.',
            'Analytic upper irradiance omits lower hemisphere, occlusion and interreflection; it is not predicted road/hood pixel brightness.',
            'New common angular radiance changes physical illumination; no energy normalization or exposure compensation is applied.',
            'Native graph construction, borders, source colour, road darkness and motion remain unaccepted until actual GitHub canaries.']}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    print(json.dumps({'status': report['status'], 'borders': border,
        'support': report['support_upper_hemisphere'], 'hood': witnesses,
        'energy_change_vs_prior': fine['candidate_Y_fraction_change_vs_prior'],
        'energy_change_vs_K': fine['candidate_Y_fraction_change_vs_K']}, indent=2), flush=True)


if __name__ == '__main__':
    main()
