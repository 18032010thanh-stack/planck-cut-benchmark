"""Read-only contract evaluation for one inferred common R15 clock factor.

No optimizer, Blender call, runtime hook, animation edit or history bake.
Frozen R15 spatial evaluations are used unchanged. This report cannot approve
motion, bridge S22, or substitute for a clock-aware native history builder.
"""
from pathlib import Path
import hashlib
import json
import math
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from car_references.video01 import departure_contour_candidate_r15 as R15
from car_references.video01 import departure_trajectory_r13 as OLD

K = 2.5
FPS = 24.0
SPEC = {
    'schema': 'R15_COMMON_EDITORIAL_CLOCK_READONLY_CONTRACT_01',
    'physical_seconds_per_output_second': K,
    'ratio_numerator': 5, 'ratio_denominator': 2,
    'output_fps': FPS, 'origin_frame': 500.0, 'origin_physical_seconds': 0.0,
    'scope_frames': [500.0, 533.0],
    'map': 'tau = 2.5 * (frame - 500) / 24',
    'inverse': 'frame = 500 + 24 * tau / 2.5',
    'origin': 'Explicit authored physical inference; source editor clock not recovered',
    'runtime_applied': False, 'pre500_clock_or_path_supplied': False,
    'hidden_time_gap_seconds': 0.0,
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def tau(frame):
    if isinstance(frame, bool) or not math.isfinite(float(frame)) or not 500 <= float(frame) <= 533:
        raise ValueError('Contract has no pre500 or post533 clock/path implementation')
    return K * (float(frame) - 500) / FPS


def physical_age(current, birth):
    if birth > current:
        raise ValueError('Future birth')
    return tau(current) - tau(birth)


def main():
    manifest_path = HERE / 'R15_CONTOUR_SCENE_FROZEN_FILES.json'
    manifest = json.loads(manifest_path.read_text())
    failures = [row['path'] for row in manifest['files'] if sha(ROOT / row['path']) != row['sha256']]
    if failures:
        raise RuntimeError('Frozen R15 input changed: ' + ', '.join(failures))
    old_proof = json.loads((HERE / 'CLOCK_SCALE_READONLY_R15.json').read_text())
    frames = sorted(set(np.linspace(500, 533, 1057).tolist() + [500 + 33 * u for u in (.2, .4, .6, .8)]))
    states = [R15.vehicle_state(f) for f in frames]
    speed = np.array([s['speed_m_per_s'] for s in states])
    a = np.array([s['acceleration_world_m_per_s2'][:2] for s in states])
    yaw = np.array([s['yaw'] for s in states])
    long_a = a[:, 0] * np.sin(yaw) - a[:, 1] * np.cos(yaw)
    lat_a = a[:, 0] * np.cos(yaw) + a[:, 1] * np.sin(yaw)
    knots = [500 + 33 * u for u in (0, .2, .4, .6, .8, 1)]
    exact = [R15.vehicle_state(f) for f in knots]
    peak = max(exact, key=lambda s: s['acceleration_m_per_s2'])

    # Same wheel hub tangent integral evaluated in physical time. No new path.
    wheel_checks = []
    d = R15.candidate_data()
    for frame in (500, 512, 515, 525, 533):
        breaks = [500.] + [f for f in knots[1:-1] if f < frame] + [float(frame)]
        for name in R15.WIDE.candidate_pivots():
            distance = 0.0
            for lo, hi in zip(breaks, breaks[1:]):
                centre, half = (lo + hi) / 2, (hi - lo) / 2
                distance += half * K / FPS * sum(
                    w * R15.wheel_instant_state(centre + half * x, name)['longitudinal_m_per_s'] / K
                    for x, w in zip(d['integration_gauss_nodes'], d['integration_gauss_weights']))
            expected = R15.wheel_distance_from500(frame, name)
            wheel_checks.append({'frame': frame, 'wheel': name,
                                 'physical_integral_distance_m': distance,
                                 'frozen_distance_m': expected, 'error_m': abs(distance - expected)})

    c = d['camera_parameters']
    camera_v = np.array([c[7], c[8], 0.]) * FPS / 33 / K
    old500, new500 = OLD.launch_state(500), R15.vehicle_state(500)
    v0 = np.array(old500['velocity_world_m_per_s']) / K
    v1 = np.array(new500['velocity_world_m_per_s']) / K
    a0 = np.array(old500['acceleration_world_m_per_s2']) / K**2
    a1 = np.array(new500['acceleration_world_m_per_s2']) / K**2
    van500 = R15.traffic_state('van', 500)
    pv = np.array(van500['location_m'])
    vv = np.array(van500['velocity_world_m_per_s'])
    old_van475 = np.array([-8.3, 3.791302, 0.])
    van475_same_factor = pv - vv * 25 / FPS
    van475_piecewise = pv - vv / K * 25 / FPS
    discrepancy = old_van475 - van475_same_factor
    direction = vv / np.linalg.norm(vv)
    along = float(discrepancy @ direction)
    across = float(np.linalg.norm(discrepancy - along * direction))

    ages = [{'current_frame': f, 'birth_frame': b, 'old_screen_age_s': (f - b) / FPS,
             'physical_age_s': physical_age(f, b),
             'expired_with_unchanged_2p2_physical_second_lifetime': physical_age(f, b) >= 2.2}
            for f, b in ((515, 500), (522, 500), (533, 500), (515, 503.3), (533, 525))]
    cadence = []
    for f in (500, 515, 522, 533):
        counts = []
        for lane in range(2):
            births = [500 + .55 * lane + i * 1.65 for i in range(24)
                      if 500 + .55 * lane + i * 1.65 <= f]
            counts.append({'lane': lane, 'released_post500': len(births),
                           'retained_old_age': sum((f - b) / FPS < 2.2 for b in births),
                           'retained_physical_age': sum(physical_age(f, b) < 2.2 for b in births)})
        cadence.append({'frame': f, 'counts_include_zero_age_events_not_opacity_test': counts})

    # A closed post500 example shows a real emitter-speed and advection change.
    birth, previous, current, wheel = 503.3, 502.55, 515, 'rear_left'
    pa = np.array(R15.wheel_instant_state(previous, wheel)['ground_contact_m'])
    pb = np.array(R15.wheel_instant_state(birth, wheel)['ground_contact_m'])
    dt_screen, dt_physical = (birth - previous) / FPS, tau(birth) - tau(previous)
    example_age = physical_age(current, birth)
    emitter = {'wheel': wheel, 'birth_frame': birth, 'previous_frame': previous,
               'birth_world_m': pb.tolist(), 'screen_dt_s': dt_screen, 'physical_dt_s': dt_physical,
               'screen_contact_speed_m_s': float(np.linalg.norm(pb - pa) / dt_screen),
               'physical_contact_speed_m_s': float(np.linalg.norm(pb - pa) / dt_physical),
               'current_frame': current, 'physical_age_s': example_age,
               'wind_displacement_xy_m_at_existing_physical_wind': [.13 * example_age, -.035 * example_age],
               'uses_R15_widened_hub_ground_projection_not_old_R13_contact': True,
               'actual_native_tread_patch_and_road_contact_verified': False,
               'no_density_or_VDB_baked': True}

    negative = {}
    for label, args in [('pre500_missing_history', (500, 494.72)),
                        ('future_birth', (515, 516)), ('out_of_scope_current', (534, 500))]:
        try:
            physical_age(*args)
        except ValueError:
            negative[label] = True
        else:
            negative[label] = False
    spec_hash = digest(SPEC)
    history_example = {'clock_contract_sha256': spec_hash, 'current_frame': 515,
                       'current_physical_seconds': tau(515), 'birth_frame': birth,
                       'birth_physical_seconds': tau(birth), 'birth_world_m': pb.tolist(),
                       'pivot_contract_sha256': R15.PIVOT_CONTRACT_SHA256,
                       'candidate_sha256': R15.CANDIDATE_SHA256}
    altered = dict(history_example, clock_contract_sha256=digest(dict(SPEC, physical_seconds_per_output_second=1.0)))

    inputs = ['departure_contour_candidate_r15.py', 'departure_trajectory_r13.py',
              'departure_smoke_refinement.py', 'departure_smoke_eddies.py',
              'departure_smoke_vdb.py', 'departure_contact_history.py']
    report = {
        'schema': 'R15_COMMON_EDITORIAL_CLOCK_CONTRACT_AUDIT_01',
        'status': 'READONLY_NUMERIC_CONTRACT; NOT_APPLIED; Q_SHAPE_REVIEW_REQUIRED',
        'clock_contract': SPEC, 'clock_contract_sha256': spec_hash,
        'frozen_R15_manifest_sha256': sha(manifest_path),
        'frozen_R15_files_verified': len(manifest['files']),
        'input_sha256': {f'car_references/video01/{p}': sha(ROOT / 'car_references/video01' / p) for p in inputs},
        'prior_clock_report_sha256': sha(HERE / 'CLOCK_SCALE_READONLY_R15.json'),
        'independent_S22_witness_sha256': sha(HERE / 'VAN_S22_INDEPENDENT_READONLY_POINTS.json'),
        'source_video_sha256': 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92',
        'audit_script_sha256': sha(__file__),
        'physical_metrics_conditional_on_frozen_metric_geometry': {
            'elapsed500_533_s': tau(533), 'distance500_533_m': old_proof['r15_path_length_m'],
            'hero_speed_range_m_s': [float(speed.min() / K), float(speed.max() / K)],
            'hero_speed_range_km_h': [float(speed.min() * 3.6 / K), float(speed.max() * 3.6 / K)],
            'exact_peak_acceleration_m_s2': peak['acceleration_m_per_s2'] / K**2,
            'exact_peak_acceleration_frame': peak['frame_zero_based'],
            'endpoint_only_acceleration_lower_bound_m_s2': old_proof['maximum_endpoint_lower_bound_R15_m_s2'] / K**2,
            'sampled_peak_body_longitudinal_acceleration_m_s2': float(np.abs(long_a).max() / K**2),
            'sampled_peak_body_lateral_acceleration_m_s2': float(np.abs(lat_a).max() / K**2),
            'exact_peak_yaw_acceleration_rad_s2': max(abs(s['yaw_acceleration_rad_per_s2']) for s in exact) / K**2,
            'sampled_peak_yaw_rate_rad_s': max(abs(s['yaw_rate_rad_per_s']) for s in states) / K,
            'traffic_speed_m_s': {kind: R15.traffic_state(kind, 515)['speed_m_per_s'] / K for kind in ('van', 'yaris')},
            'camera_velocity_m_s': camera_v.tolist(), 'camera_speed_m_s': float(np.linalg.norm(camera_v)),
            'camera_yaw_rate_rad_s': c[5] * FPS / 33 / K,
            'camera_pitch_rate_rad_s': c[6] * FPS / 33 / K,
            'camera_lens_mm_constant': c[4],
            'ordinary_road_physics_pass': False,
        },
        'spatial_invariants_from_existing_frozen_report': old_proof['spatial_invariants'],
        'wheel_integral_checks': wheel_checks,
        'maximum_wheel_integral_error_m': max(row['error_m'] for row in wheel_checks),
        'wheel_phase_before500_supplied': False, 'wheel_no_slip_pass': False,
        'physical_history_effects': {
            'proposed_initial_schedule_policy': 'Retain authored release frames and stable IDs; map each birth through the common clock. This is an explicit event schedule inference, not recovered source events.',
            'old_interval_output_frames': 1.65, 'new_same_schedule_physical_interval_s': K * 1.65 / FPS,
            'old_interval_as_physical_seconds_would_be': 1.65 / FPS,
            'same_physical_cadence_alternative_output_frames': 1.65 / K,
            'alternative_is_not_selected': True,
            'birth500_expiry_frame_with_existing_2p2_s_lifetime': 500 + 2.2 * FPS / K,
            'age_examples': ages, 'release_count_effect': cadence, 'emitter_example': emitter,
            'pre500_seed_extension_illustration_only': {'birth_frame': 494.72,
                'age_at500_if_same_factor_were_valid_s': K * (500 - 494.72) / FPS,
                'history_not_available_in_R15': True},
            'existing_production_VDB_reuse_allowed': False,
            'density_gain_lifetime_or_cadence_compensation_applied': False,
            'deposit_geometry_is_spatial_but_current_stock_pivot_guard_not_compatible_with_widened_R15': True,
            'current_deposit_material_has_no_age_fade_model': True,
        },
        'required_new_history_identity_fields': ['clock_contract_sha256', 'current_physical_seconds',
            'birth_physical_seconds', 'birth_frames', 'tire_tracks_world_m',
            'actual_contact_pivot_contract_sha256', 'source_candidate_sha256', 'emitter_schedule_recipe_sha256'],
        'illustrative_history_binding': {'payload': history_example, 'sha256': digest(history_example),
            'clock_change_changes_identity': digest(history_example) != digest(altered),
            'not_a_native_history_receipt': True},
        'negative_scope_checks': negative,
        'S22_boundary_conditional_comparison': {
            'old_R13_and_R15_root_position500_error_m': math.dist(old500['location'], new500['location']),
            'yaw_jump_radians': new500['yaw'] - old500['yaw'],
            'yaw_jump_degrees': math.degrees(new500['yaw'] - old500['yaw']),
            'old_physical_velocity_if_same_factor_m_s': v0.tolist(),
            'R15_physical_velocity_m_s': v1.tolist(), 'velocity_jump_norm_m_s': float(np.linalg.norm(v1 - v0)),
            'acceleration_jump_norm_m_s2': float(np.linalg.norm(a1 - a0)),
            'yaw_rate_jump_rad_s': (new500['yaw_rate_rad_per_s'] - old500['yaw_rate_rad_per_s']) / K,
            'position_match_does_not_prove_registered_city_world': True,
            'S22_bridge_pass': False,
        },
        'van_S22_counterexample_not_measured_world_truth': {
            'old_camera_dependent_van475_m': old_van475.tolist(),
            'R15_van500_m': pv.tolist(), 'same_factor_constant_path_extrapolated475_m': van475_same_factor.tolist(),
            'same_factor_position_disagreement_m': float(np.linalg.norm(discrepancy)),
            'piecewise_k1_before500_and_k2p5_after500_constant_physical_velocity_extrapolated475_m': van475_piecewise.tolist(),
            'piecewise_position_disagreement_m': float(np.linalg.norm(van475_piecewise - old_van475)),
            'old_pose_offset_along_R15_direction_m': along, 'old_pose_offset_across_R15_direction_m': across,
            'hypothetical_added_elapsed_aligning_only_along_component_s': -along / (np.linalg.norm(vv) / K),
            'timegap_alone_cannot_remove_across_component': True,
            'no_timegap_or_van_identity_change_applied_or_observed': True,
        },
        'observed_cut_evidence': {
            'hard_camera_cut_frames': [499, 500],
            'view_before': 'Close side cabin / driver / same red modified coupe',
            'view_after': 'Wide rear departure / same apparent coupe and driver; white van visible',
            'van_visible_at499': False,
            'elapsed_physical_time_or_vehicle_identity_switch_measured': False,
            'independent475_479_contacts': 'Occluded; window-corner image displacement is not metric velocity',
            'cut_board_private_only': 'research/SOURCE_CUT_499_500.jpg',
            'playback24fps_proves_editorial_physical_factor': False,
            'audio_retimed': False,
        },
        'runtime_changes': [], 'optimizer_calls': 0, 'native_render_calls': 0,
        'motion_pass': False, 'visual_pass': False, 'ready_for_production_activation': False,
    }
    if max(row['error_m'] for row in wheel_checks) > 1e-10 or not all(negative.values()):
        raise RuntimeError('Read-only clock invariant or scope test failed')
    (HERE / 'COMMON_EDITORIAL_CLOCK_CONTRACT_R15.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('clock_contract_sha256', 'physical_metrics_conditional_on_frozen_metric_geometry',
        'maximum_wheel_integral_error_m', 'negative_scope_checks', 'S22_boundary_conditional_comparison',
        'van_S22_counterexample_not_measured_world_truth')}, indent=2))


if __name__ == '__main__':
    main()
