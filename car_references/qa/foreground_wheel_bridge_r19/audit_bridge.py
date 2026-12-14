"""Meaningful source-asset/convergence/admission checks; never runs Blender."""
from pathlib import Path
import ast
import copy
import hashlib
import json
import math
import sys
import tempfile
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'car_references/infra'))
from car_references.qa.debris_r13 import audit_same_door_rigid_r13 as asset
from car_references.video01 import foreground_wheel_bridge_r19 as candidate
from car_references.video01 import s24_camera_basis_r18 as basis
from car_references.video01 import s24_metric_camera_r17 as retained
from car_references.infra.foreground_wheel_bridge_diagnostic_r19 import validate_request_scope, REQUEST_KEY
from car_references.infra.plan import validate_request
from car_references.infra import render_job
import assemble_motion
import assemble_video

HERE = Path(__file__).resolve().parent
started = time.monotonic()
profile = candidate.load_profile()
asset_path = ROOT.parent/'coordination/road-bmw-m3-e46.glb'
assert hashlib.sha256(asset_path.read_bytes()).hexdigest() == asset.ASSET_SHA
parts, _ = asset.load_parts(asset_path)
part = next(part for part in parts if part['node'] == 'rear-right-spin' and part['material'] == 'tire-low')
points = part['vertices'][np.unique(part['faces'])].copy()
points -= (points.min(0)+points.max(0))*.5
# The original native wheel includes the adapted rim. Its preserved center is
# independently observed in the R15 tread receipt, not optimized here.
points[:, 0] -= .005559802055358887


def height(x):
    x = np.asarray(x)
    return np.where(x >= 1.05, .14, np.where(x >= .785, .007, 0.))


def projected(state):
    world = candidate.rotate_points(points, state['rotation_xyz_radians'][0], state['rotation_xyz_radians'][2])
    world += state['world_center_m']
    camera = basis.source_camera.camera_basis(state['frame'])
    relative = world-np.asarray(basis.NEW_CAMERA)
    right, up, forward = (np.asarray(basis.rigid_vector(camera[name])) for name in ('right', 'up', 'forward'))
    depth = relative@forward
    assert np.all(depth > 0)
    uv = np.c_[540+camera['focal_pixels']*(relative@right)/depth,
               960-camera['focal_pixels']*(relative@up)/depth]
    return np.r_[uv.min(0), uv.max(0)], world


frames = {}
for frame in (592, 594, 598, 599, 602, 606, 614, 622):
    state = candidate.replay(frame, points, height)
    box, world = projected(state)
    assert np.min(world[:, 2]-height(world[:, 0])) >= -1e-10
    row = {'physics': state, 'original_tire_bbox1080': box.tolist(),
           'pure_tire_minimum_ground_gap_m': float(np.min(world[:, 2]-height(world[:, 0]))),
           'tire_width_height1080': (box[2:]-box[:2]).tolist()}
    observed = profile['source_observations_bbox1080'].get(str(frame))
    if observed is not None:
        observed = np.asarray(observed)
        error = box-observed
        uncertainty = np.asarray(profile['manual_source_uncertainty_px1080'])
        row.update(source_bbox1080=observed.tolist(), edge_residual1080=error.tolist(),
                   source_width_height1080=(observed[2:]-observed[:2]).tolist(),
                   center_residual1080=((box[:2]+box[2:]-observed[:2]-observed[2:])/2.).tolist(),
                   maximum_manual_sigma=float(np.max(np.abs(error)/uncertainty)),
                   source_silhouette_gate='FAIL_RETAINED' if np.any(np.abs(error)>uncertainty) else 'WITHIN_MANUAL_STILL_BOUNDS_ONLY')
    frames[str(frame)] = row

convergence = {}
for frame in (592, 598, 599, 602, 606, 622):
    coarse = frames[str(frame)]['physics']
    fine = candidate.replay(frame, points, height, substeps=128)
    dz = abs(coarse['world_center_m'][2]-fine['world_center_m'][2])
    dspin = abs(coarse['rotation_xyz_radians'][0]-fine['rotation_xyz_radians'][0])
    convergence[str(frame)] = {'center_z_difference_m': dz, 'spin_difference_rad': dspin}
    assert dz < .0005 and dspin < .001
for frame in (622, 598, 592, 606):
    assert candidate.replay(frame, points, height) == frames[str(frame)]['physics']

grid = np.linspace(592, 622, 3001)
velocities = np.asarray([candidate.path_at(float(frame))[1] for frame in grid])*24
accelerations = np.asarray([candidate.path_at(float(frame))[2] for frame in grid])*24**2
speeds = np.linalg.norm(velocities, axis=1)
power_per_kg = np.sum(velocities*accelerations, axis=1)
assert np.all(velocities[:, 0] < 0) and np.all(velocities[:, 1] > 0)
assert np.max(np.diff(speeds)) <= 1e-12 and np.max(power_per_kg) <= 1e-12
assert np.max(np.linalg.norm(accelerations, axis=1)) < 3.
left = candidate.path_at(606-1e-5)
join = candidate.path_at(606)
assert max(abs(a-b) for a, b in zip(left[1], join[1])) < 1e-10
assert max(abs(a) for a in left[2]) < 1e-8
assert abs(candidate.heading_at(606-1e-5)-candidate.heading_at(606)) < 1e-9
for frame in (606, 614, 622):
    state = frames[str(frame)]['physics']; late = retained.late_wheel_pose(frame)
    assert state['world_center_m'][:2] == late['world_xy_m']
    assert state['rotation_xyz_radians'] == late['rotation_xyz_radians']
    assert state['vertical_velocity_m_s'] == 0.
    assert state['angular_velocity_rad_s'] == -late['speed_m_s']/retained.WHEEL_RADIUS_M
assert frames['606']['physics']['numerical_contact_projection_at606_m'] <= 2e-5

base = {'request_id': 'wheel_r19_pure_gate', 'stage': 'env_canary',
        'frames': [592, 598, 599, 602, 606, 614, 622],
        REQUEST_KEY: [592, 598, 599, 602, 606, 614, 622],
        's24_single_camera_diagnostic_frames': [592, 598, 599, 602, 606, 614, 622],
        's24_front_bridge_diagnostic_frames': [598, 599, 602, 606, 614, 622],
        'character_method_diagnostic_frames': [622],
        'save_blend': True, 'width': 720, 'height': 1280, 'samples': 32,
        'max_parallel': 4, 'threads': 4, 'chunk_size': 2, 'render_timeout_minutes': 45}
validate_request(base)
negatives = []
for stage in ('env_motion', 'env_full', 'actor_canary', 'actor_motion', 'final'):
    negatives.append(('stage_'+stage, {'stage': stage}))
for value in (False, None, 1):
    negatives.append(('save_'+str(value), {'save_blend': value}))
for value in ([], [591], [623], [True], [592.0], [592, 592], [606, 592], '592'):
    negatives.append(('frames_'+str(value), {REQUEST_KEY: value}))
negatives += [('missing_camera', {'s24_single_camera_diagnostic_frames': []}),
              ('partial_camera', {'s24_single_camera_diagnostic_frames': [606]}),
              ('absent_frame', {'frames': [606, 622]}),
              ('actor_activation', {'character_activation': {'anything': True}}),
              ('audit_mode', {'audit_mode': True}),
              ('override', {'native_shot_overrides': {'592': 'V01_S23'}}),
              ('component_probe', {'component_probe_frames': [592]}),
              ('method_early', {'character_method_diagnostic_frames': [598]})]
for key in ('s24_metric_camera_diagnostic_frames', 's24_front_flight_diagnostic_frames',
            's24_front_shell_diagnostic_frames', 's23_pose_diagnostic_frames',
            's23_joint_diagnostic_frames', 's23_ground_diagnostic_frames',
            's23_physical_clock_diagnostic_frames', 's07_uv_onset_diagnostic_frames',
            'unrecognized_pose_diagnostic_frames'):
    negatives.append((key, {key: [598]}))
rejections = []
for name, patch in negatives:
    request = copy.deepcopy(base); request.update(patch)
    try:
        validate_request_scope(request)
    except (ValueError, TypeError):
        rejections.append(name)
    else:
        raise AssertionError('Wheel gate wrongly accepted '+name)
for value in (591, 623, True, float('nan'), float('inf'), '606'):
    try:
        candidate.path_at(value)
    except ValueError:
        rejections.append('pure_time_'+str(value))
    else:
        raise AssertionError('Pure path wrongly accepted '+str(value))

# Check the actual emitted Blender program, not just surrounding source text.
ast.parse(render_job.DRIVER)
assert render_job.DRIVER.index('apply_single_camera(scene, result, frame)') < render_job.DRIVER.index('apply_other_debris(scene, result, frame)')
assert render_job.DRIVER.index('apply_diagnostic(scene, result, frame)') < render_job.DRIVER.index('apply_wheel_bridge(scene, result, frame)')
assert render_job.DRIVER.index('apply_wheel_bridge(scene, result, frame)') < render_job.DRIVER.index('apply_method_canary(scene, result, frame)')
assert render_job.DRIVER.index('wheel_r19_before = verify_wheel_bridge') < render_job.DRIVER.index('bpy.ops.wm.save_as_mainfile')
assert render_job.DRIVER.index('bpy.ops.wm.open_mainfile') < render_job.DRIVER.index('wheel_r19_after = verify_wheel_bridge')
assert "snapshot_key += '__foreground_wheel_bridge_r19'" in render_job.DRIVER
with tempfile.TemporaryDirectory() as temporary:
    # Strip the camera/front flags: each assembler must reject wheel itself.
    request = copy.deepcopy(base)
    for key in ('s24_single_camera_diagnostic_frames', 's24_front_bridge_diagnostic_frames', 'character_method_diagnostic_frames'):
        request.pop(key)
    identity = {'request': request, 'git_sha': '0'*40, 'jobs': []}
    identity['plan_id'] = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    path = Path(temporary)/'plan.json'; path.write_text(json.dumps(identity))
    for label, function in (
            ('whole_video', lambda: assemble_video.load_plan(path)),
            ('motion', lambda: assemble_motion.inputs(path, [], Path(temporary), 592, 592))):
        try:
            function()
        except ValueError as error:
            assert 'wheel' in str(error).lower(), str(error)
            rejections.append('assembler_'+label)
        else:
            raise AssertionError(label+' allowed the diagnostic')

result = {'schema': 'S24_WHEEL_R19_PURE_PREFLIGHT',
          'status': 'PURE_CANDIDATE_READY_FOR_GITHUB_NATIVE_GEOMETRY_AND_APPEARANCE_REVIEW',
          'helper_sha256': hashlib.sha256(Path(candidate.__file__).read_bytes()).hexdigest(),
          'profile_sha256': candidate.DATA_SHA256, 'asset_sha256': asset.ASSET_SHA,
          'source_video_sha256': profile['source_video_sha256'],
          'original_tire_vertices_checked': len(points), 'native_all12670_geometry_test_pending': True,
          'local_Blender_used': False, 'no_second_pixel_fit': True,
          'source_initial592_airborne_confirmed': False, 'source_initial592_support_inferred': True,
          'path_C2_at606': True, 'heading_C1_at606': True, 'late606622_xy_and_spin_literal_exact': True,
          'rolling_spin_boundary606_exact': True, 'angular_velocity_constant_during_free_flight': True,
          'speed_start_end_m_s': [float(speeds[0]), float(speeds[-1])],
          'speed_monotonically_decreasing': True,
          'peak_xy_acceleration_m_s2': float(np.max(np.linalg.norm(accelerations, axis=1))),
          'maximum_horizontal_power_per_kg': float(np.max(power_per_kg)),
          'convergence64_vs128': convergence, 'frame_order_independent': True,
          'frames': frames, 'negative_rejections': rejections, 'negative_count': len(rejections),
          'actual_driver_apply_save_reopen_order_verified': True,
          'source_silhouette_holdout_gate': 'OPEN_FAIL_RETAINED_NATIVE_REVIEW_REQUIRED',
          'force_simulation_pass': False, 'native_visual_pass': False, 'native_motion_pass': False,
          'ordinary_final_use_allowed': False, 'full_video_qa_rounds': 0,
          'elapsed_seconds': time.monotonic()-started,
          'limits': ['This pure preflight uses original tire vertices and a conservative ground profile. The native helper independently uses all12670 tire/rim evaluated vertices and actual BVH surfaces.',
                     'Initial592 support is inferred from a hazy source; no earlier crash-force or landing history is claimed.',
                     'Manual still silhouettes are observations with recorded uncertainty, not permission to resize geometry or alter camera. Existing holdout failure is retained.']}
(HERE/'CANDIDATE_PURE_PREFLIGHT.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps({'status': result['status'], 'elapsed_seconds': result['elapsed_seconds'],
                  'negative_count': len(rejections), 'convergence': convergence,
                  'frame598': frames['598'], 'late606': frames['606']['physics']}, indent=2))
