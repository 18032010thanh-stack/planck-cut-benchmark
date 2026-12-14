"""S09 optical zoom and tiny sensor shift, anchored to the actual H F195 view.

Full-resolution fixed background/car landmarks support one coherent image
scale, with no resolved depth-dependent parallax. A physical focal-length
change plus vertical sensor shift reproduces that projective motion while
the camera position, orientation, car, world and lighting remain stationary.
This does not claim the source author used an optical rather than edit zoom.

Apply AFTER the frozen38mm S09 open-lot context builder, before final camera
receipt/title handling. The context geometry is fixed at the same F195 fit.
Do not alter the context guard, source geometry, L appearance or title layer
to make this helper run. Native title is independently overlaid by the driver.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path


VERSION = 'V01_S09_FIXED_POSE_OPTICAL_ZOOM_R12'
FRAME_RANGE = (188, 200)
ANCHOR_FRAME = 195
BASE_LOCATION = (3.992, -6.973, 1.463)
BASE_TARGET = (.205, -1.122, .508)
BASE_LENS_MM = 38.
SENSOR_HEIGHT_MM = 36.
NATIVE_SIZE = (1080, 1920)
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
H_COMMIT = '32db8c57e7504fdb5ba210d3fb77ad794262f3d9'
H_RUN_ID = '49174104829'

# Robust two-parameter fit to204 background/car observations at192--200.
# Whole landmarks and whole frames were withheld independently. No random
# per-frame camera offsets or roll are introduced to chase subpixel noise.
RELATIVE_SCALE_PER_FRAME = .0034055944242314903
VERTICAL_NATIVE_PIXELS_PER_FRAME = -.9594757701939277

_H_MATRIX_WORLD = (
    .8395008, -.0737634, .5383283, 3.9920001,
    .5433584, .1139660, -.8317291, -6.973,
    0., .9907425, .1357545, 1.4630001,
    0., 0., 0., 1.,
)


def _frame(frame):
    if isinstance(frame, bool):
        raise ValueError('S09 frame must be numeric, not boolean')
    frame = float(frame)
    if not math.isfinite(frame) or not FRAME_RANGE[0] <= frame <= FRAME_RANGE[1]:
        raise ValueError('S09 camera motion exists only at F188--200')
    return frame


def camera_pose(frame):
    """Absolute-frame optical pose; F195 returns the frozen baseline exactly.

    Fractional frames interpolate the measured continuous motion. World pose
    and roll remain unchanged. Positive Blender vertical shift moves the
    projected image downward with the retained vertical36mm gate.
    """
    frame = _frame(frame)
    elapsed = frame-ANCHOR_FRAME
    scale = 1.+RELATIVE_SCALE_PER_FRAME*elapsed
    return {
        'location': BASE_LOCATION, 'target': BASE_TARGET,
        'lens': BASE_LENS_MM*scale, 'roll': 0., 'shift_x': 0.,
        'shift_y': 0. if elapsed == 0. else VERTICAL_NATIVE_PIXELS_PER_FRAME*elapsed/NATIVE_SIZE[1],
        'focus': None, 'sensor_fit': 'VERTICAL', 'sensor_height': SENSOR_HEIGHT_MM,
        'frame_zero_based': frame, 'relative_scale': scale,
        'schema': VERSION, 'anchor_frame': ANCHOR_FRAME,
        'status': 'NUMERIC_CANDIDATE_PENDING_NATIVE_188_195_200_AND_24FPS_SEQUENCE',
    }


def _dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def _unit(vector):
    length = math.sqrt(_dot(vector, vector))
    return tuple(value/length for value in vector)


def camera_basis(frame=ANCHOR_FRAME):
    pose = camera_pose(frame)
    forward = _unit(tuple(t-c for t, c in zip(BASE_TARGET, BASE_LOCATION)))
    right = _unit(_cross(forward, (0., 0., 1.)))
    up = _cross(right, forward)
    return {'origin': BASE_LOCATION, 'forward': forward, 'right': right, 'up': up,
            'focal_pixels': NATIVE_SIZE[1]*pose['lens']/SENSOR_HEIGHT_MM,
            'principal_pixels': (540., 960.+NATIVE_SIZE[1]*pose['shift_y']),
            'image_size': NATIVE_SIZE}


def project_native(point, frame=ANCHOR_FRAME):
    """Pure world-to1080x1920 projection for QA; no image transformation."""
    basis = camera_basis(frame)
    delta = tuple(p-o for p, o in zip(point, basis['origin']))
    depth = _dot(delta, basis['forward'])
    if depth <= 0:
        raise ValueError('S09 point is behind the camera')
    cx, cy = basis['principal_pixels']
    focal = basis['focal_pixels']
    return (cx+focal*_dot(delta, basis['right'])/depth,
            cy-focal*_dot(delta, basis['up'])/depth, depth)


def camera_contract(frame):
    pose = camera_pose(frame)
    return {
        'schema': VERSION, 'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'frame_zero_based': pose['frame_zero_based'], 'anchor_frame': ANCHOR_FRAME,
        'source_reference_sha256': REFERENCE_SHA256, 'baseline_H_commit': H_COMMIT, 'baseline_H_run_id': H_RUN_ID,
        'pose': pose, 'world_camera_position_and_rotation_static': True,
        'relative_scale_per_frame': RELATIVE_SCALE_PER_FRAME,
        'vertical_native_pixels_per_frame': VERTICAL_NATIVE_PIXELS_PER_FRAME,
        'sensor_shift_mm': SENSOR_HEIGHT_MM*pose['shift_y'],
        'fit_observations': 204, 'component_rms_native_pixels': .1516744661096096,
        'withheld_landmark_rms_native_pixels': .133472730979439,
        'withheld_frame_rms_native_pixels': .1456591405548672,
        'world_objects_or_materials_modified': False, 'image_warp_or_reference_pixels': False,
        'motion_pass': False, 'visual_pass': False,
        'limits': [
            'Source image zoom does not uniquely identify the author optical/edit setup.',
            'No supported dolly, independent object animation, or coherent nonrigid deformation is added.',
            'L appearance owns the moving photographic bands; this module adds no film grain or finishing.',
            'The native188/195/200 canaries and all13 source frames at24FPS remain mandatory.',
            'F201 is the existing black/title cut and is outside this helper.',
        ],
    }


def apply_camera_motion(camera, frame):
    """Native hook after S09 fixed-world context, changing lens/shift only.

    Outside scope returns before importing Blender. Protected pose and camera
    fields are checked against the actual H baseline. This hook does not
    create objects, reparent geometry, change scene lights, or render.
    """
    if isinstance(frame, bool) or not math.isfinite(float(frame)):
        raise ValueError('Invalid S09 frame')
    if not FRAME_RANGE[0] <= float(frame) <= FRAME_RANGE[1]:
        return {'schema': VERSION, 'applied': False, 'reason': 'OUTSIDE_F188_F200'}
    import bpy
    pose = camera_pose(frame)
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    matrix_before = tuple(float(v) for row in camera.matrix_world for v in row)
    if camera != scene.camera or camera.data.type != 'PERSP':
        raise RuntimeError('S09 optical motion requires the active perspective camera')
    if max(abs(a-b) for a, b in zip(matrix_before, _H_MATRIX_WORLD)) > 2.e-6:
        raise RuntimeError('S09 optical motion expects the frozen H world camera pose')
    if (abs(camera.data.lens-BASE_LENS_MM) > 1.e-6 or
            abs(camera.data.shift_x)+abs(camera.data.shift_y) > 1.e-7 or
            camera.data.sensor_fit != 'VERTICAL' or
            abs(camera.data.sensor_height-SENSOR_HEIGHT_MM) > 1.e-6):
        raise RuntimeError('Apply S09 optical motion once, after the original38mm context guard')
    protected = (camera.data.type, camera.data.sensor_fit, camera.data.sensor_height,
                 camera.data.shift_x, camera.data.clip_start, camera.data.clip_end,
                 camera.data.dof.use_dof, camera.data.dof.focus_distance,
                 camera.data.dof.aperture_fstop)
    before = {'lens': float(camera.data.lens), 'shift_y': float(camera.data.shift_y),
              'matrix_world': list(matrix_before)}
    if float(frame) != ANCHOR_FRAME:
        camera.data.lens = pose['lens']
        camera.data.shift_y = pose['shift_y']
    bpy.context.view_layer.update()
    if tuple(float(v) for row in camera.matrix_world for v in row) != matrix_before:
        raise RuntimeError('S09 optical motion unexpectedly changed camera world pose')
    after_protected = (camera.data.type, camera.data.sensor_fit, camera.data.sensor_height,
                       camera.data.shift_x, camera.data.clip_start, camera.data.clip_end,
                       camera.data.dof.use_dof, camera.data.dof.focus_distance,
                       camera.data.dof.aperture_fstop)
    if protected != after_protected:
        raise RuntimeError('S09 optical motion changed a protected camera parameter')
    if abs(camera.data.lens-pose['lens']) > 3.e-6 or abs(camera.data.shift_y-pose['shift_y']) > 2.e-9:
        raise RuntimeError('S09 native camera readback differs from the optical contract')
    if float(frame) == ANCHOR_FRAME and (camera.data.lens != before['lens'] or camera.data.shift_y != before['shift_y']):
        raise RuntimeError('S09 F195 anchor changed')
    result = camera_contract(frame)
    result.update({'applied': True, 'native_before': before,
                   'native_after': {'lens': float(camera.data.lens), 'shift_y': float(camera.data.shift_y),
                                    'matrix_world': list(matrix_before)},
                   'native_camera_position_rotation_clip_DOF_sensor_unchanged': True,
                   'native_lens_and_shift_only': True})
    return result
