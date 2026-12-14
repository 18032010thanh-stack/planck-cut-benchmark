"""Verify the launch-history correction against the actual R13C source.

Pure numerical evidence only. No Blender, reference raster, render or visual
acceptance is produced. Run from the repository with Python and NumPy.
"""
from pathlib import Path
import hashlib
import json
import math
import subprocess
import sys
import types
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from car_references.video01 import departure_trajectory_r13 as motion
from car_references.video01 import departure_wheel_motion_r13 as wheels
from car_references.video01 import departure_smoke_refinement as history
from car_references.video01 import departure_smoke_eddies as eddies
from car_references.video01 import departure_smoke_vdb as volume
from car_references.video01 import departure_contact_history as contact

BASELINE = '40329f3cf9b72c92e68cf6056b5bc34881186468'


def old_source(relative):
    return subprocess.check_output(['git', 'show', BASELINE+':'+relative], cwd=ROOT)


def baseline_module(name):
    module = types.ModuleType('baseline_'+name)
    source = old_source('car_references/video01/'+name+'.py')
    exec(compile(source, 'R13C/'+name+'.py', 'exec'), module.__dict__)
    return module


old_motion = baseline_module('departure_trajectory_r13')
old_history = baseline_module('departure_smoke_refinement')
old_eddies = baseline_module('departure_smoke_eddies')
checks = {}
frames = [500, 501, 515, 522, 530, 533]
histories = {f: history.departure_smoke_state(f, motion.pose_at_phase) for f in frames}
fields = {f: volume.field_state_from_history(histories[f]) for f in frames}

# Native car/camera trajectory and complete road-deposit geometry must be
# exactly unchanged at/after F500. This catches accidental curve refitting.
checks['S23_kinematics_exactly_equal_to_R13C'] = all(
    motion.kinematic_state(f) == old_motion.kinematic_state(f)
    and motion.pose_at_frame(f) == old_motion.pose_at_frame(f)
    and motion.camera_basis(f) == old_motion.camera_basis(f)
    and all(motion.camera_pose(f)[key] == old_motion.camera_pose(f)[key]
            for key in ('location', 'target', 'lens', 'roll', 'shift_y', 'focus'))
    for f in np.linspace(500., 533., 265))
checks['S22_kinematics_exactly_equal_to_R13C'] = all(
    motion.kinematic_state(f) == old_motion.kinematic_state(f)
    and motion.launch_distance_metres(f) == old_motion.launch_distance_metres(f)
    for f in np.linspace(475., 500., 201))
checks['all_S23_deposit_vertices_UVs_contact_samples_unchanged'] = all(
    contact.deposit_geometry(f, motion.pose_at_frame)
    == contact.deposit_geometry(f, old_motion.pose_at_frame) for f in frames)

first = histories[500]
checks['launch_samples_495_to_499_present_without_new_releases'] = (
    first['emission_birth_frames'] == [494.72, 495., 496., 497., 498., 499., 500.])
max_contact_error = 0.
for f in frames:
    state = histories[f]
    for index, birth in enumerate(state['emission_birth_frames']):
        rigid = motion.kinematic_state(birth)
        cs, sn = math.cos(rigid['yaw']), math.sin(rigid['yaw'])
        for lane, local in enumerate(history.REAR_TIRE_CONTACTS):
            x, y, z = local
            expected = (rigid['location'][0]+cs*x-sn*y,
                        rigid['location'][1]+sn*x+cs*y, rigid['location'][2]+z)
            observed = state['emission_tire_tracks_world_m'][lane][index]
            max_contact_error = max(max_contact_error, math.dist(expected, observed))
checks['all_birth_contacts_follow_same_launch_and_departure_rigid_path'] = max_contact_error < 1e-12
checks['absolute_emission_history_prefix_is_immutable'] = all(
    later['emission_birth_frames'][:len(first['emission_birth_frames'])] == first['emission_birth_frames']
    and all(later['emission_tire_tracks_world_m'][lane][:len(first['emission_birth_frames'])]
            == first['emission_tire_tracks_world_m'][lane] for lane in range(2))
    for later in histories.values())

release_details = {}
schedule_equal = True
frozen_births = {}
stable_births = True
unchanged_later_eddy_births = True
no_future_velocity = True
for f in frames:
    before = old_eddies.release_eddies(old_history.departure_smoke_state(f, old_motion.pose_at_phase))
    after = fields[f]['eddies']
    schedule_equal &= [(e['id'], e['birth_frame']) for e in before] == [
        (e['id'], e['birth_frame']) for e in after]
    release_details[str(f)] = {'eddy_count': len(after), 'grid_shape_xyz': fields[f]['shape_xyz']}
    for old, new in zip(before, after):
        identity = {key: new[key] for key in ('birth_frame', 'birth_world_m', 'tangent_xy',
                                            'lateral_xy', 'birth_speed_m_per_s', 'phase')}
        if new['id'] in frozen_births:
            stable_births &= identity == frozen_births[new['id']]
        frozen_births[new['id']] = identity
        a, b = new['birth_velocity_sample_frames']
        no_future_velocity &= a <= b == new['birth_frame']
        if new['birth_frame'] >= 501.65:
            unchanged_later_eddy_births &= all(old[key] == new[key] for key in identity)
checks['release_IDs_birth_times_counts_exactly_equal_to_R13C'] = bool(schedule_equal)
checks['birth_geometry_tangent_speed_and_phase_immutable_across_rebuilds'] = bool(stable_births)
checks['velocity_queries_never_use_future_F500_for_preroll'] = bool(no_future_velocity)
checks['births_from_501_65_keep_R13C_geometry_velocity_phase'] = bool(unchanged_later_eddy_births)
checks['global_gain_schedule_and_maturity_constants_unchanged'] = (
    volume.DENSITY_GAIN == 3.2 and volume.VOXEL_SIZE_M == .040
    and eddies.RELEASE_INTERVAL_FRAMES == old_eddies.RELEASE_INTERVAL_FRAMES
    and eddies.MAX_EDDIES_PER_TRACK == old_eddies.MAX_EDDIES_PER_TRACK
    and eddies.UNDILUTED_AGE_SECONDS == old_eddies.UNDILUTED_AGE_SECONDS)
protected = ['departure_smoke_vdb.py', 'departure_contact_history.py', 'departure_wheel_motion_r13.py']
protected_hashes = {}
for filename in protected:
    relative = 'car_references/video01/'+filename
    current = (ROOT/relative).read_bytes()
    protected_hashes[filename] = hashlib.sha256(current).hexdigest()
    checks[filename+'_byte_identical_to_R13C_native_guards'] = current == old_source(relative)

slip = {}
times = np.linspace(history.PREROLL_FRAME, 500., 529)
for name in wheels.WHEELS:
    rows = [wheels.hub_state(f, name) for f in times]
    lateral = np.asarray([r['lateral_m_per_s'] for r in rows])
    rolling = np.asarray([r['longitudinal_m_per_s'] for r in rows])
    angles = np.degrees([r['slip_angle_rad'] for r in rows])
    moving = angles[rolling > 1.]
    slip[name] = {
        'peak_abs_lateral_speed_m_per_s': float(np.abs(lateral).max()),
        'integrated_abs_lateral_slide_m': float(np.trapz(np.abs(lateral), times/24.)),
        'slip_deg_range_when_longitudinal_speed_above_1_m_per_s': [float(moving.min()), float(moving.max())],
        'lateral_speed_at_500_m_per_s': float(lateral[-1]),
    }

old_first = old_history.departure_smoke_state(500, old_motion.pose_at_phase)
pre_roll_displacement = [math.dist(first['emission_tire_tracks_world_m'][lane][0],
                                   old_first['emission_tire_tracks_world_m'][lane][0])
                         for lane in range(2)]
report = {
    'schema': 'V01_R13_CAUSAL_LAUNCH_HISTORY_CORRECTION_01',
    'baseline_actual_native_run': {'run_id': 49223444001, 'attempt': 1, 'commit': BASELINE,
                                   'plan_sha256': 'aaacc029445bc745f2352efb22fdc68d4ad1b72bd66780568a83f2511342888f'},
    'scope': 'Pure numerical regression and static native-receipt review; no new Blender execution/render',
    'checks': {key: bool(value) for key, value in checks.items()},
    'all_numeric_checks_pass': all(checks.values()),
    'launch_contact_max_error_m': max_contact_error,
    'old_clamp_error_at_preroll_birth_m_per_rear_lane': pre_roll_displacement,
    'first_finite_seed_velocity_basis': 'Zero-speed bootstrap: no earlier sample is fabricated; actual hub speed at F494.72 is small. All subsequent releases use past intervals from the continuous launch.',
    'source_vehicle_launch_speed_at_first_birth_m_per_s': motion.kinematic_state(history.PREROLL_FRAME)['speed_m_per_s'],
    'field_release_details': release_details,
    'F500_eddy_births': fields[500]['eddies'],
    'front_smoke_assessment': {'pre_roll_frames': [history.PREROLL_FRAME, 500.], 'wheel_slip': slip,
        'decision': 'No front emitter added. Near/front_left accumulated lateral slide is only about 1.43 cm versus 23.03 cm at each rear. This rig does not justify dense front burnout; a future small scrub/dust hypothesis needs source-motion/contact evidence and a fixed smoke budget.'},
    'protected_native_file_sha256': protected_hashes,
    'modified_code_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (
        ROOT/'car_references/video01/departure_trajectory_r13.py',
        ROOT/'car_references/video01/departure_smoke_refinement.py',
        ROOT/'car_references/video01/departure_smoke_eddies.py')},
    'next_motion_request': {'first_frame': 492, 'last_frame': 536, 'frame_count': 45,
        'fps': 24, 'duration_seconds': 45/24, 'resolution': [720, 1280], 'samples': 32,
        'static_pose_opt_out': False, 'status': 'DIAGNOSTIC_NOT_VISUAL_OR_PHYSICAL_ACCEPTANCE'},
    'ordinary_road_physics_pass': False, 'wheel_no_slip_pass': False,
    'production_motion_pass': False, 'production_visual_pass': False,
}
(HERE/'PREROLL_HISTORY_PROOF.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps({'all_numeric_checks_pass': report['all_numeric_checks_pass'],
                  'checks': report['checks'], 'clamp_error_m': pre_roll_displacement,
                  'front_slip_m': slip['front_left']['integrated_abs_lateral_slide_m']}, indent=2))
if not report['all_numeric_checks_pass']:
    raise SystemExit(1)
