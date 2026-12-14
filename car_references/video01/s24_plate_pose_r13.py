"""Bounded rigid plate flight candidate, with exact reuse from F590 onward.

The historical plate faces the wrong way at F574--582. Independent planar
fits also produce implausible depth reversals; a fixed metric plate and
one early translation prior are retained instead. A fixed world basis
describes its continuous tumble. It is not a camera-facing card, texture
warp, image-size scale, force simulation, or quality/physical-contact pass.

Call plate_pose_override(frame, baseline_plate_poses=POSES['plate']) after
the original _pose_at and before assigning piece.rotation_euler. Convert
the returned location and Euler radians to native Vector/Euler. At F590+
the return value is None, so the original floor/contact path runs exactly.
No bpy import or local Blender execution is needed to evaluate this helper.
"""
from __future__ import annotations

import ast
import functools
import hashlib
import json
import math
from pathlib import Path


REVISION = 'V01_R13_S24_CONTINUOUS_RIGID_PLATE_AXIS_PHASE_01'
DATA_SHA256 = '77451679a7d64191ce5d86a0df962f31069e0e89f502f6ebf87bdd61360ae659'
DATA_PATH = Path(__file__).parent / 'data' / 's24_plate_pose_r13.json'


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


@functools.lru_cache(maxsize=1)
def load_frozen_data():
    raw = DATA_PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DATA_SHA256:
        raise RuntimeError('S24 plate pose candidate data changed without a reviewed pin')
    data = json.loads(raw)
    folder = Path(__file__).parent
    camera_hash = hashlib.sha256((folder / 'reaction_context_refinement.py').read_bytes()).hexdigest()
    if camera_hash != data['camera_module_sha256']:
        raise RuntimeError('S24 plate candidate requires the measured fixed-pose camera contract')
    source = (folder / 'crash_debris.py').read_text(encoding='utf-8')
    tree = ast.parse(source)
    function = next(node for node in tree.body
                    if isinstance(node, ast.FunctionDef) and node.name == '_make_plate')
    body_hash = hashlib.sha256(ast.get_source_segment(source, function).encode()).hexdigest()
    if body_hash != data['baseline_make_plate_source_sha256']:
        raise RuntimeError('S24 original plate geometry/font/material construction changed')
    if data['plate_width_height_m'] != [.53, .115] or data['uniform_scale'] != 1.0:
        raise RuntimeError('S24 plate metric dimensions and scale must remain original')
    return data


def _poly(coefficients, offset):
    return tuple(((coefficients[0][axis] * offset + coefficients[1][axis]) * offset
                  + coefficients[2][axis]) * offset + coefficients[3][axis]
                 for axis in range(3))


def _poly_derivative(coefficients, offset):
    return tuple((3. * coefficients[0][axis] * offset
                  + 2. * coefficients[1][axis]) * offset + coefficients[2][axis]
                 for axis in range(3))


def _axis_angles(frame, data):
    rotation = data['rotation']
    knots = rotation['axis_knots']
    coefficients = rotation['axis_cubic_coefficients']
    anchor = max(float(knots[0]), min(float(knots[-1]), frame))
    segment = next((i for i in range(len(knots) - 1) if anchor <= knots[i + 1]), len(knots) - 2)
    part = tuple(coefficients[power][segment] for power in range(4))
    offset = anchor - knots[segment]
    value = _poly(part, offset)
    derivative = _poly_derivative(part, offset)
    return tuple(value[i] + (frame - anchor) * derivative[i] for i in range(3))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def _rigid_matrix(angles, basis):
    azimuth, elevation, twist = angles
    ca, sa = math.cos(azimuth), math.sin(azimuth)
    ce, se = math.cos(elevation), math.sin(elevation)
    long_axis = (ce * ca, ce * sa, se)
    tangent = (-sa, ca, 0.)
    binormal = _cross(long_axis, tangent)
    short_axis = tuple(math.cos(twist) * tangent[i] + math.sin(twist) * binormal[i]
                       for i in range(3))
    normal = _cross(long_axis, short_axis)
    columns = (long_axis, short_axis, normal)
    return tuple(tuple(sum(basis[row][k] * columns[column][k] for k in range(3))
                       for column in range(3)) for row in range(3))


def _euler_xyz(matrix):
    # Native Euler('XYZ') = Rz @ Ry @ Rx. Only representation wraps;
    # the evaluated rigid matrix is continuous at every reference subframe.
    pitch = math.asin(max(-1., min(1., -matrix[2][0])))
    if abs(math.cos(pitch)) > 1e-10:
        return (math.atan2(matrix[2][1], matrix[2][2]), pitch,
                math.atan2(matrix[1][0], matrix[0][0]))
    return (math.atan2(-matrix[1][2], matrix[1][1]), pitch, 0.)


def plate_pose_override(frame, *, baseline_plate_poses,
                        origin_world=(2.1,3.2,.14), yaw=0.):
    """Pure override or None; all fields use the existing crash local space."""
    frame = float(frame)
    if not math.isfinite(frame):
        raise ValueError('S24 plate reference frame must be finite')
    if not 568. <= frame < 590.:
        return None
    data = load_frozen_data()
    if (len(origin_world) != 3 or
            any(abs(float(origin_world[i])-data['origin_world_m'][i]) > 1e-10 for i in range(3)) or
            abs(float(yaw)) > 1e-10):
        raise RuntimeError('S24 plate candidate requires the unchanged crash root origin and yaw')
    pose_hash = hashlib.sha256(_canonical(baseline_plate_poses).encode()).hexdigest()
    if pose_hash != data['baseline_plate_poses_sha256']:
        raise RuntimeError('S24 plate baseline poses changed; re-evaluate the exact late-path join')
    if frame <= 582.:
        translation = data['translation']
        seconds = (frame - translation['reference_frame']) / translation['fps']
        location = tuple(translation['position_local_m'][i]
                         + seconds * translation['velocity_m_per_second'][i] for i in range(3))
        angles = _axis_angles(frame, data)
    else:
        bridge = data['bridge']
        offset = frame - bridge['start_frame']
        location = _poly(bridge['position_cubic_coefficients'], offset)
        angles = _poly(bridge['axis_cubic_coefficients'], offset)
    matrix = _rigid_matrix(angles, data['fixed_world_basis_rows'])
    return {
        'location_local_m': location,
        'rotation_euler_xyz_radians': _euler_xyz(matrix),
        'rotation_matrix_local': matrix,
        'revision': REVISION,
        'status': data['status'],
        'frame_zero_based': frame,
        'unit_scale': 1.0,
        'metric_width_height_m': (.53, .115),
        'native_geometry_font_material_unchanged': True,
        'original_poses_from_590_unchanged': True,
        'bridge_inference_active': frame > 582.,
        'force_simulation': False,
        'physical_contact_pass': False,
        'visual_pass': False,
        'motion_pass': False,
    }
