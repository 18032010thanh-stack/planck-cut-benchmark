"""Inactive rigid front bridge against the original S24 support plane.

This is source-keyed constrained animation, not a recovered force simulation.
The rejected R04 quintic air-to-contact correction is never used after598.
All geometry, scale, source-keyed XY/rotation and stable end pose are retained.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from . import front_shell_contact_r04 as old
from . import s24_camera_basis_r18 as basis

SCHEMA = 'V01_S24_FRONT_TRUE_SURFACE_BRIDGE_R19_DIAGNOSTIC'
PAYLOAD_SHA256 = '56de9a4bf8b30c9845df45fd4893181aa65685a5791cc5121e8d9fa913544359'
OLD_HELPER_SHA256 = '17d3c4cc80829f210e37c7e29d45fa2eda00770ff54bbeeec75a4d123ab02668'
OLD_PAYLOAD_SHA256 = '3d3b6c86f40fa4f55b284d516f7d890a452eb029cfc5b44cc7514eb9320a4dfe'
BASIS_SHA256 = 'ed1ad4fb548a7f2a3274d0405e3445c77c3b97853cd7d04eedab18cacc9271cf'
GEOMETRY_SHA256 = 'ea2064f549a937be7777f7b729fae96f30ac47ed45ce499bb978ae9156ff1113'
PAYLOAD_PATH = Path(__file__).with_name('data') / 'front_bridge_r19.json'
_CACHE = None


def provenance():
    result = basis.verify_source()
    for module, pin in ((old, OLD_HELPER_SHA256), (basis, BASIS_SHA256)):
        actual = hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()
        if actual != pin:
            raise RuntimeError('R19 frozen dependency changed: ' + Path(module.__file__).name)
        result[Path(module.__file__).name] = actual
    if old.PAYLOAD_SHA256 != OLD_PAYLOAD_SHA256:
        raise RuntimeError('R19 inherited source-keyed curve changed')
    old.payload()
    return result


def payload():
    global _CACHE
    if _CACHE is None:
        provenance()
        raw = PAYLOAD_PATH.read_bytes()
        if hashlib.sha256(raw).hexdigest() != PAYLOAD_SHA256:
            raise RuntimeError('R19 exact licensed geometry/event payload changed')
        _CACHE = json.loads(raw)
        if (_CACHE['old_payload_sha256'] != OLD_PAYLOAD_SHA256
                or _CACHE['camera_basis_sha256'] != BASIS_SHA256
                or _CACHE['diagnostic_only'] is not True
                or _CACHE['force_simulation_pass'] is not False
                or _CACHE['ordinary_activation'] is not False
                or _CACHE['actual_geometry_counts'] != [3331, 6105]):
            raise RuntimeError('R19 candidate cannot become accepted motion by metadata')
    return _CACHE


def _frame(frame):
    if isinstance(frame, bool):
        raise ValueError('R19 requires finite reference-frame time')
    f = float(frame)
    if not math.isfinite(f) or not 587. <= f <= 622.:
        raise ValueError('R19 reference scope is587..622')
    return f


def _source_xy_rotation(frame):
    """Read only retained spline coordinates, never the rejected Z bridge."""
    p = old.payload()
    t = min(frame, 606.)
    c = old._bspline(t, p['center_controls_world_m'], p['knots_frames'])
    rv = old._bspline(t, p['rotation_chart_controls_rad'], p['knots_frames'])
    rotation = old._matmul(p['rotation_chart_origin_matrix'], old._rotation(rv))
    yaw = [list(row[:3]) for row in basis.rigid_matrix()[:3]]
    return list(basis.rigid_point(c)), old._matmul(yaw, rotation)


def evaluate_pose(frame, *, diagnostic_only):
    if diagnostic_only is not True:
        raise ValueError('R19 true-contact candidate remains diagnostic only')
    f = _frame(frame)
    p = payload()
    c, rotation = _source_xy_rotation(f)
    support_vectors = [old._mv(rotation, point)
                       for point in p['hull_vertices_relative_COM_car_m']]
    minimum_relative_z = min(point[2] for point in support_vectors)
    contact_frame = p['first_contact_frame_inferred']
    contact_active = f >= contact_frame
    if f <= 598.:
        # Raw cubic center is exactly R04 before its rejected correction starts.
        mode = 'FROZEN_R04_FLIGHT_WITH_SHARED_RIGID_BASIS'
    elif not contact_active:
        seconds = (f - 598.) / p['source_clock_fps']
        c[2] = (p['start_COM_world_m'][2]
                + p['start_velocity_world_m_s'][2] * seconds
                - .5 * p['gravity_m_s2'] * seconds * seconds)
        mode = 'FREE_VERTICAL_CONTINUATION_BEFORE_TRUE_MESH_CONTACT'
    else:
        c[2] = p['existing_support_z_m'] - minimum_relative_z
        mode = 'SOURCE_KEYED_RIGID_ROTATION_ON_TRUE_MESH_SUPPORT'
        if f >= 606.:
            mode = 'STABLE_ORIGINAL_THREE_VERTEX_SUPPORT_HOLD'
    minimum_z = c[2] + minimum_relative_z
    if minimum_z < p['existing_support_z_m'] - 1e-10:
        raise RuntimeError('R19 candidate penetrates the original support plane')
    contacts = []
    if contact_active:
        for index, point in enumerate(support_vectors):
            if abs(point[2] - minimum_relative_z) <= 1e-8:
                world = [a + b for a, b in zip(c, point)]
                xmin, xmax, ymin, ymax = p['existing_support_XY_bounds_m']
                if not xmin <= world[0] <= xmax or not ymin <= world[1] <= ymax:
                    raise RuntimeError('R19 true support left the original slab footprint')
                contacts.append({'combined_geometry_vertex_index':
                                 p['hull_combined_vertex_indices'][index],
                                 'vertex_relative_COM_car_m':
                                 p['hull_vertices_relative_COM_car_m'][index],
                                 'contact_world_m': world})
    offset = old._mv(rotation, [a - b for a, b in zip(
        p['original_animation_pivot_car_m'], p['COM_car_m'])])
    pivot = [a + b for a, b in zip(c, offset)]
    matrix = [list(row) + [pivot[index]] for index, row in enumerate(rotation)]
    matrix.append([0., 0., 0., 1.])
    return {
        'schema': SCHEMA, 'frame_zero_based': f, 'mode': mode,
        'COM_world_m': c, 'rotation_matrix': rotation,
        'piece_world_matrix': matrix, 'geometry_scale': [1., 1., 1.],
        'minimum_geometry_world_z_m': minimum_z,
        'minimum_gap_m': minimum_z - p['existing_support_z_m'],
        'contact_active': contact_active, 'contacts': contacts,
        'first_contact_frame_inferred': contact_frame,
        'stable_source_hold_from_frame': 606.,
        'support_object': p['existing_support_object'],
        'support_plane_moved': False,
        'candidate_sha256': PAYLOAD_SHA256,
        'source_curve_sha256': OLD_PAYLOAD_SHA256,
        'camera_basis_sha256': BASIS_SHA256,
        'rejected_R04_air_quintic_used': False,
        'source_keyed_XY_rotation_retained': True,
        'force_simulation_pass': False,
        'contact_force_or_friction_solution_claimed': False,
        'diagnostic_only': True, 'quality_pass': False,
        'ordinary_final_use_allowed': False,
        'native_visual_pass': False, 'native_contact_pass': False,
        'native_motion_pass': False,
    }
