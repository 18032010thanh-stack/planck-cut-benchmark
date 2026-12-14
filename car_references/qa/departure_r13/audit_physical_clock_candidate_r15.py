"""Differential/field/continuity proofs for the inactive shared-clock candidate.

Pure numerical execution only. No optimizer, Blender or image rendering.
"""
from pathlib import Path
import ast
import copy
import hashlib
import json
import math
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from car_references.video01 import departure_physical_clock_r15 as C
from car_references.video01 import departure_physical_smoke_r15 as S


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rotate(points, yaw):
    co, si = math.cos(yaw), math.sin(yaw)
    return np.asarray(points) @ np.array([[co, si], [-si, co]])


def sat(a, b):
    edges = np.r_[np.roll(a, -1, axis=0)-a, np.roll(b, -1, axis=0)-b]
    axes = np.c_[-edges[:, 1], edges[:, 0]]
    axes /= np.linalg.norm(axes, axis=1)[:, None]
    x, y = a @ axes.T, b @ axes.T
    return float(np.maximum(y.min(0)-x.max(0), x.min(0)-y.max(0)).max())


def main():
    foundation_path = HERE / 'CONTOUR_POSE_SCENE_SINGLE_SOLVE_R15.json'
    foundation = json.loads(foundation_path.read_text())
    if sha(foundation_path) != '695d1e2e7068a60fb037303280b67650587a7e47baca8420915adfa9f1b0f910':
        raise RuntimeError('Frozen R15 footprint source changed')
    manifest = json.loads((HERE / 'R15_CONTOUR_SCENE_FROZEN_FILES.json').read_text())
    changed = [r['path'] for r in manifest['files'] if sha(ROOT/r['path']) != r['sha256']]
    if changed:
        raise RuntimeError('Frozen R15 files changed: ' + ', '.join(changed))
    output_frames = np.linspace(500, 533, 133)
    unchanged = {'ego_position_m': 0., 'ego_yaw_rad': 0., 'camera_location_m': 0.,
                 'camera_target_m': 0., 'traffic_position_m': 0., 'wheel_distance_m': 0.}
    for frame in output_frames:
        f = float(frame)
        a, b = C.vehicle_state(f), C.FIT.vehicle_state(f)
        unchanged['ego_position_m'] = max(unchanged['ego_position_m'], math.dist(a['location'], b['location']))
        unchanged['ego_yaw_rad'] = max(unchanged['ego_yaw_rad'], abs(a['yaw']-b['yaw']))
        a, b = C.camera_state(f), C.FIT.camera_state(f)
        unchanged['camera_location_m'] = max(unchanged['camera_location_m'], math.dist(a['location'], b['location']))
        unchanged['camera_target_m'] = max(unchanged['camera_target_m'], math.dist(a['target'], b['target']))
        for kind in ('van', 'yaris'):
            a, b = C.traffic_state(kind, f), C.FIT.traffic_state(kind, f)
            unchanged['traffic_position_m'] = max(unchanged['traffic_position_m'], math.dist(a['location_m'], b['location_m']))
    for frame in (500, 512, 515, 525, 533):
        for name in C.FIT.WIDE.candidate_pivots():
            a = C.wheel_distance(C.physical_time(frame), name)
            b = C.FIT.wheel_distance_from500(frame, name)
            unchanged['wheel_distance_m'] = max(unchanged['wheel_distance_m'], abs(a-b))

    # Derivatives are checked against positions differentiated in physical time.
    derivative_errors = {'hero_velocity_m_s': 0., 'hero_acceleration_m_s2': 0.,
                         'camera_velocity_m_s': 0., 'camera_target_velocity_m_s': 0.,
                         'traffic_velocity_m_s': 0., 'wheel_tangent_velocity_m_s': 0.}
    h = 1e-5
    for tau in (-.50, -.30, -.05, .10, .8, 1.7, 2.8, 3.3):
        a, b, m = C.vehicle_at_time(tau-h), C.vehicle_at_time(tau+h), C.vehicle_at_time(tau)
        numeric = (np.array(b['location'])-a['location'])/(2*h)
        derivative_errors['hero_velocity_m_s'] = max(derivative_errors['hero_velocity_m_s'], float(np.linalg.norm(numeric-m['velocity_world_m_per_s'])))
        numeric = (np.array(b['velocity_world_m_per_s'])-a['velocity_world_m_per_s'])/(2*h)
        derivative_errors['hero_acceleration_m_s2'] = max(derivative_errors['hero_acceleration_m_s2'], float(np.linalg.norm(numeric-m['acceleration_world_m_per_s2'])))
        a, b, m = C.camera_at_time(tau-h), C.camera_at_time(tau+h), C.camera_at_time(tau)
        for position, velocity, key in (('location', 'velocity_world_m_per_s', 'camera_velocity_m_s'),
                                        ('target', 'target_velocity_world_m_per_s', 'camera_target_velocity_m_s')):
            numeric = (np.array(b[position])-a[position])/(2*h)
            derivative_errors[key] = max(derivative_errors[key], float(np.linalg.norm(numeric-m[velocity])))
        for kind in ('van', 'yaris'):
            a, b, m = C.traffic_at_time(kind, tau-h), C.traffic_at_time(kind, tau+h), C.traffic_at_time(kind, tau)
            numeric = (np.array(b['location_m'])-a['location_m'])/(2*h)
            derivative_errors['traffic_velocity_m_s'] = max(derivative_errors['traffic_velocity_m_s'], float(np.linalg.norm(numeric-m['velocity_world_m_per_s'])))
        for name in C.FIT.WIDE.candidate_pivots():
            numeric = (C.wheel_distance(tau+h, name, C.HISTORY_START)-C.wheel_distance(tau-h, name, C.HISTORY_START))/(2*h)
            derivative_errors['wheel_tangent_velocity_m_s'] = max(derivative_errors['wheel_tangent_velocity_m_s'],
                abs(numeric-C.wheel_at_time(tau, name)['longitudinal_m_per_s']))

    latent_times = np.linspace(C.HISTORY_START, 0, 1001)
    latent = [C.vehicle_at_time(float(t)) for t in latent_times]
    start, end = latent[0], latent[-1]
    forward_speeds = [s['velocity_world_m_per_s'][0]*math.sin(s['yaw'])-s['velocity_world_m_per_s'][1]*math.cos(s['yaw']) for s in latent]
    steer_rows = [[C.wheel_at_time(float(t), name)['steer_rad'] for t in latent_times]
                  for name in ('front_left', 'front_right')]
    pre_roll = {'duration_physical_s': C.HISTORY_DURATION, 'sampler_start_coordinate_not_source_S22_frame': C.history_coordinate(C.HISTORY_START),
                'method': 'Cubic physical velocity Hermite with v/a zero at rest and frozen R15 v/a at500; analytic quartic position; same construction for yaw rate',
                'start_location_m': start['location'], 'start_yaw_rad': start['yaw'],
                'start_speed_m_s': start['speed_m_per_s'], 'start_acceleration_m_s2': start['acceleration_m_per_s2'],
                'end_state': end, 'peak_sampled_acceleration_m_s2': max(s['acceleration_m_per_s2'] for s in latent),
                'peak_sampled_speed_m_s': max(s['speed_m_per_s'] for s in latent),
                'minimum_body_forward_velocity_m_s': min(forward_speeds),
                'yaw_rate_range_rad_s': [min(s['yaw_rate_rad_per_s'] for s in latent), max(s['yaw_rate_rad_per_s'] for s in latent)],
                'peak_abs_yaw_acceleration_rad_s2': max(abs(s['yaw_acceleration_rad_per_s2']) for s in latent),
                'front_steer_max_abs_rad': max(abs(x) for r in steer_rows for x in r),
                'front_steer_max_sampled_rate_rad_s': max(float(np.max(np.abs(np.diff(r)/(latent_times[1]-latent_times[0])))) for r in steer_rows),
                'C2_match_at500_algebraic': True, 'same_world_clock_for_all_four_actors': True,
                'S22_physical_continuity_claimed': False,
                'seed_emission_is_authored_not_a_calibrated_slip_power_or_thermal_model': True}

    # Reuse the exact licensed-asset full-height convex footprints from R15.
    base = foundation['footprint_checks']['frames'][0]['footprints_xy_m']
    hulls = {}
    for kind in ('ego', 'van', 'yaris'):
        st = C.vehicle_state(500) if kind == 'ego' else C.traffic_state(kind, 500)
        pos = st['location'] if kind == 'ego' else st['location_m']
        yaw = st['yaw'] if kind == 'ego' else st['yaw_radians']
        hulls[kind] = rotate(np.asarray(base[kind])-np.array(pos[:2]), -yaw)
    footprint_rows = []
    for tau in np.r_[np.linspace(C.HISTORY_START, 0, 101), [C.physical_time(float(f)) for f in output_frames[1:]]]:
        polys = {}
        for kind in ('ego', 'van', 'yaris'):
            st = C.vehicle_at_time(float(tau)) if kind == 'ego' else C.traffic_at_time(kind, float(tau))
            pos = st['location'] if kind == 'ego' else st['location_m']
            yaw = st['yaw'] if kind == 'ego' else st['yaw_radians']
            polys[kind] = rotate(hulls[kind], yaw)+np.array(pos[:2])
        gaps = {a+'_'+b: sat(polys[a], polys[b]) for a, b in (('ego', 'van'), ('ego', 'yaris'), ('van', 'yaris'))}
        footprint_rows.append({'physical_time_s': float(tau), 'sampler_coordinate': C.history_coordinate(float(tau)), 'gaps_m': gaps})
    minimum = min(footprint_rows, key=lambda r: min(r['gaps_m'].values()))

    # Independent unit-recipe parity with the unchanged legacy scalar recipe.
    births = [494.72] + list(range(495, 516))
    tracks = [[[side*.7+.1*(b-500), 1-.2*(b-500), 0.] for b in births] for side in (1, -1)]
    old = S.RECIPE.release_eddies({'frame': 515, 'birth_frames': births, 'tire_tracks_world_m': tracks})
    parity = 0.
    for eddy in old:
        event = {'id': eddy['id'], 'lane': eddy['lane'], 'release_id': int(eddy['id'].rsplit('_', 1)[1]),
                 'age_physical_seconds': eddy['age_seconds'], 'birth_sampler_coordinate': eddy['birth_frame'],
                 'birth_physical_seconds': -eddy['age_seconds'], 'birth_world_m': eddy['birth_world_m'],
                 'tangent_xy': eddy['tangent_xy'], 'birth_speed_m_per_s': eddy['birth_speed_m_per_s'],
                 'velocity_sample_physical_seconds': [0., 1.]}
        other = S._eddy_from_event(event)
        for key in ('center_world_m', 'radii_m', 'amplitude', 'phase', 'volume_dilution_factor', 'optical_mass_proxy_m3'):
            parity = max(parity, float(np.max(np.abs(np.asarray(other[key])-np.asarray(eddy[key])))))

    fields, field_states = [], {}
    for f in (500, 515, 530):
        state = S.field_state_from_history(S.history_state(f))
        density, proof = S.bake_density(state)
        positive = np.argwhere(density > 0)
        ids = positive[np.linspace(0, len(positive)-1, 24, dtype=int)]
        points = np.asarray(state['grid_origin_world_m'])+ids*state['voxel_size_m']
        values = S.density_at_points(points, state)
        actual = density[tuple(ids.T)]
        proof['analytic_vs_baked_sample_max_error'] = float(np.max(np.abs(values-actual)))
        proof['selected_ages_s'] = {e['id']: e['age_seconds'] for e in state['eddies'][:4]}
        fields.append(proof)
        field_states[f] = state
    post500 = S.field_state_from_history(S.history_state(515, False))
    _, post500_proof = S.bake_density(post500)

    # History cohorts are immutable across output-frame rebuilds.
    early = {e['id']: e for e in field_states[500]['events']}
    later = {e['id']: e for e in field_states[530]['events']}
    immutable = all(all(early[key][field] == later[key][field]
                        for field in ('birth_world_m', 'birth_physical_seconds', 'birth_speed_m_per_s', 'tangent_xy'))
                    for key in early)
    negative = {}
    def rejected(label, fn):
        try:
            fn()
        except (RuntimeError, ValueError):
            negative[label] = True
        else:
            negative[label] = False
    rejected('actual_output_frame499_not_mislabelled_as_S23', lambda: C.vehicle_state(499))
    rejected('latent_before_declared_rest_scope', lambda: C.vehicle_at_time(-.56))
    history = S.history_state(515)
    wrong = copy.deepcopy(history); wrong['physical_time_seconds'] /= C.FACTOR; wrong['history_sha256'] = S.history_identity(wrong)
    rejected('screen_age_disguised_as_physical_time', lambda: S.validate_history(wrong))
    wrong_birth = copy.deepcopy(history); wrong_birth['events'][0]['age_physical_seconds'] /= C.FACTOR
    wrong_birth['history_sha256'] = S.history_identity(wrong_birth)
    rejected('one_old_clock_birth_age', lambda: S.validate_history(wrong_birth))
    wrong_eddy = copy.deepcopy(field_states[515]); wrong_eddy['eddies'][0]['center_world_m'][0] += 1
    wrong_eddy['eddy_sha256'] = C._digest(wrong_eddy['eddies'])
    rejected('eddy_geometry_detached_from_clock_bound_history', lambda: S.density_at_points([[0, 0, .2]], wrong_eddy))
    wrong_grid = copy.deepcopy(field_states[515]); wrong_grid['grid_origin_world_m'][0] += .04
    rejected('grid_domain_mutation', lambda: S.density_at_points([[0, 0, .2]], wrong_grid))
    rejected('post500_only_F500_empty_control_keeps_guard', lambda: S.bake_density(S.field_state_from_history(S.history_state(500, False))))

    deposits = C.deposit_history(515)
    deposit_age_error = max(abs(row['age_physical_seconds']-(C.physical_time(515)-C.physical_time(row['birth_output_frame'])))
                            for track in deposits['tracks'].values() for row in track)
    ordinary = {name: sha(ROOT/'car_references/video01'/name) for name in
                ('departure_smoke_eddies.py', 'departure_smoke_vdb.py', 'departure_contact_history.py', 'departure_trajectory_r13.py')}
    visible_states = [C.vehicle_at_time(float(t)) for t in
                      sorted(set(np.linspace(0, C.END_TIME, 1057).tolist()+[C.END_TIME*u for u in (.2, .4, .6, .8)]))]
    physical_metrics = {'screen_elapsed500_533_s': 33/24, 'physical_elapsed500_533_s': C.END_TIME,
        'hero_speed_range_m_s': [min(s['speed_m_per_s'] for s in visible_states), max(s['speed_m_per_s'] for s in visible_states)],
        'exact_cubic_peak_acceleration_m_s2': max(C.vehicle_at_time(C.END_TIME*u)['acceleration_m_per_s2'] for u in (0,.2,.4,.6,.8,1)),
        'exact_cubic_peak_abs_yaw_acceleration_rad_s2': max(abs(C.vehicle_at_time(C.END_TIME*u)['yaw_acceleration_rad_per_s2']) for u in (0,.2,.4,.6,.8,1)),
        'van_speed_m_s': C.traffic_state('van', 500)['speed_m_per_s'],
        'yaris_speed_m_s': C.traffic_state('yaris', 500)['speed_m_per_s'],
        'camera_speed_m_s': float(np.linalg.norm(C.camera_state(500)['velocity_world_m_per_s'])),
        'ordinary_road_physics_pass': False}
    checks = {'unchanged_spatial_and_wheel_samples': max(unchanged.values()) < 1e-10,
              'physical_differential_checks': max(derivative_errors.values()) < 2e-6,
              'latent_launch_from_rest_without_reverse': start['speed_m_per_s'] == 0 and min(forward_speeds) >= -1e-12,
              'latent_launch_peak_acceleration_below7_m_s2': pre_roll['peak_sampled_acceleration_m_s2'] < 7,
              'conditional_footprints_separated': min(min(r['gaps_m'].values()) for r in footprint_rows) > 0,
              'unchanged_scalar_eddy_recipe': parity < 1e-12,
              'immutable_births_across_frames': immutable, 'physical_deposit_ages': deposit_age_error == 0,
              'analytic_and_baked_fields_match': max(r['analytic_vs_baked_sample_max_error'] for r in fields) < 1e-5,
              'negative_contract_checks': all(negative.values()), 'frozen_R15_files_preserved': not changed}
    report = {'schema': 'R15_SHARED_PHYSICAL_CLOCK_IMPLEMENTED_CANDIDATE_PROOF_01',
        'status': 'PURE_CANDIDATE_PASS_NATIVE_AND_VISUAL_PENDING' if all(checks.values()) else 'PURE_CANDIDATE_FAILED',
        'clock_contract': C.CLOCK_SPEC, 'clock_contract_sha256': C.CLOCK_SHA256,
        'contact_contract_sha256': C.CONTACT_SHA256, 'smoke_recipe_contract_sha256': S.RECIPE_CONTRACT_SHA256,
        'candidate_files': {name: sha(ROOT/'car_references/video01'/name) for name in
                            ('departure_physical_clock_r15.py', 'departure_physical_smoke_r15.py')},
        'audit_script_sha256': sha(__file__), 'frozen_R15_result_sha256': sha(foundation_path),
        'old_ordinary_modules_sha256': ordinary, 'checks': checks,
        'output_spatial_invariance_max_errors': unchanged, 'physical_derivative_max_errors': derivative_errors,
        'visible_physical_metrics': physical_metrics,
        'inferred_latent_preroll': pre_roll, 'conditional_footprints': {'source': 'Frozen R15 full-height licensed-asset convex hulls; same metric scale',
            'minimum': minimum, 'sample_count': len(footprint_rows),
            'minimum_latent_gap_m': min(min(r['gaps_m'].values()) for r in footprint_rows if r['physical_time_s'] < 0),
            'world_road_support_or_source_registration_proven': False},
        'scalar_recipe_parity_max_error': parity, 'actual_numeric_field_bakes': fields,
        'QA_post500_only_frame515_bake': post500_proof, 'negative_contract_checks': negative,
        'deposit_age_max_error_s': deposit_age_error,
        'existing_S22_van_conflict_is_not_resolved': {'conditional_position_disagreement_m': 18.028284839287853,
            'same_constant_path_cross_track_component_m': 4.29054066633096,
            'basis': 'Old camera-dependent S22 van pose versus R15 extrapolation; neither is independent measured world truth',
            'timegap_or_identity_switch_installed': False},
        'source_editor_clock_recovered': False, 'source_output_fps_changed': False, 'source_audio_changed': False,
        'ordinary_path_hooks_added': False, 'native_VDB_conversion_or_Blender_run': False,
        'optimizer_calls': 0, 'motion_pass': False, 'ordinary_road_physics_pass': False, 'visual_pass': False,
        'required_next_evidence': 'R15 replacement static shape review first; then a separately gated native clock/contact/VDB/reopen diagnostic and contiguous exact24fps comparison'}
    (HERE/'PHYSICAL_CLOCK_CANDIDATE_R15_PROOF.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k: report[k] for k in ('status', 'checks', 'output_spatial_invariance_max_errors',
           'physical_derivative_max_errors', 'conditional_footprints', 'scalar_recipe_parity_max_error')}, indent=2))
    if not all(checks.values()):
        raise RuntimeError('Physical clock candidate checks failed; retained report')


if __name__ == '__main__':
    main()
