"""Pure, fixed S24 camera-basis bridge; no Blender or image operation.

Licensed airborne parts use rigid_point/rigid_vector/rigid_rotation_xyz or
rigid_world_matrix. Their scale is exactly one. The constant rigid map
preserves projected trajectories and their derivatives under the new camera,
but raises the old ground plane by 0.076323m. It is not a contact solution.
Grounded authored seller/cash use their separately declared uniform metric
similarity. Common city ground is never transformed by this module.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

from . import reaction_context_refinement as source_camera

SCHEMA = 'V01_S24_FIXED_RIGID_CAMERA_BASIS_R18'
FRAME_RANGE = (534.,622.)
OLD_CAMERA = (2.1,-3.55,1.59)
NEW_CAMERA = (1.6886206854676145,-3.55,1.6663231436284245)
YAW_DELTA = -0.02795070336291134
SOURCE_CAMERA_SHA256 = 'd2668b8567f77440d8b246f778d1dac396dbbed97d6fd75df83be4490caca647'
SELLER_PLANE_Z = .14
SELLER_SIMILARITY = (NEW_CAMERA[2]-SELLER_PLANE_Z)/(OLD_CAMERA[2]-SELLER_PLANE_Z)


def verify_source():
    actual = hashlib.sha256(Path(source_camera.__file__).read_bytes()).hexdigest()
    if actual != SOURCE_CAMERA_SHA256:
        raise RuntimeError('R18 shared camera basis requires the frozen measured S24 optics')
    return {'reaction_context_refinement.py':actual}


def _frame(frame):
    if isinstance(frame,bool):
        raise ValueError('R18 S24 camera frame must be a finite reference time')
    frame = float(frame)
    if not math.isfinite(frame) or not FRAME_RANGE[0] <= frame <= FRAME_RANGE[1]:
        raise ValueError('R18 single camera is scoped to continuous F534..622')
    return frame


def _vector(value):
    value = tuple(float(x) for x in value)
    if len(value) != 3 or not all(math.isfinite(x) for x in value):
        raise ValueError('R18 mapping requires a finite three-vector')
    return value


def rigid_vector(vector):
    """Rotate velocity/acceleration/normal; constant map has no time derivative."""
    x,y,z = _vector(vector)
    c,s = math.cos(YAW_DELTA),math.sin(YAW_DELTA)
    return (c*x-s*y,s*x+c*y,z)


def rigid_point(point):
    """Map an old-world point with scale exactly1; ground is not preserved."""
    p = _vector(point)
    v = rigid_vector(tuple(a-b for a,b in zip(p,OLD_CAMERA)))
    return tuple(a+b for a,b in zip(NEW_CAMERA,v))


def rigid_rotation_xyz(rotation_xyz):
    """Exact unwrapped Blender XYZ Euler map, with no 2pi branch wrapping.

    Rz(delta) @ Rz(z) @ Ry(y) @ Rx(x) = Rz(z+delta) @ Ry(y) @ Rx(x).
    Consequently Euler rates and second derivatives remain continuous.
    """
    x,y,z = _vector(rotation_xyz)
    return (x,y,z+YAW_DELTA)


def rigid_matrix():
    c,s = math.cos(YAW_DELTA),math.sin(YAW_DELTA)
    t = rigid_point((0.,0.,0.))
    return ((c,-s,0.,t[0]),(s,c,0.,t[1]),(0.,0.,1.,t[2]),(0.,0.,0.,1.))


def rigid_world_matrix(world_matrix):
    """Left-compose a native4x4 world matrix; preserve object metric scale."""
    m = tuple(tuple(float(v) for v in row) for row in world_matrix)
    if (len(m) != 4 or any(len(row) != 4 for row in m)
            or any(not math.isfinite(v) for row in m for v in row)
            or m[3] != (0.,0.,0.,1.)):
        raise ValueError('R18 mapping requires a finite affine4x4 world matrix')
    t = rigid_matrix()
    return tuple(tuple(sum(t[i][k]*m[k][j] for k in range(4))
                       for j in range(4)) for i in range(4))


def grounded_similarity_matrix(plane_z):
    """Declared inferred-context/2D support map; never use for licensed debris.

    It preserves this horizontal support plane and image projection, but
    changes metric scale. Callers must retain the scale in their receipt and
    check the actual ground under the transformed footprint independently.
    """
    plane_z = float(plane_z)
    if not math.isfinite(plane_z) or not -.1 <= plane_z <= .5:
        raise ValueError('R18 inferred support plane is outside declared scene use')
    scale = (NEW_CAMERA[2]-plane_z)/(OLD_CAMERA[2]-plane_z)
    c,s = math.cos(YAW_DELTA),math.sin(YAW_DELTA)
    rotated_old = rigid_vector(OLD_CAMERA)
    t = tuple(a-scale*b for a,b in zip(NEW_CAMERA,rotated_old))
    return ((scale*c,-scale*s,0.,t[0]),(scale*s,scale*c,0.,t[1]),
            (0.,0.,scale,t[2]),(0.,0.,0.,1.))


def camera_pose(frame):
    """One static pose for all89 frames; only inherited focal length varies."""
    frame = _frame(frame)
    old = source_camera.camera_pose(frame)
    return {**old,'location':NEW_CAMERA,'target':rigid_point(old['target']),
            'revision':SCHEMA,'status':'DIAGNOSTIC_NOT_ORDINARY_OR_ACCEPTED_MOTION',
            'static_pose_for_full_shot':True,'inherited_lens_track_unchanged':True,
            'image_shift_added':False}


def contract(frame):
    pose = camera_pose(frame)
    return {'schema':SCHEMA,'frame_zero_based':float(frame),'pose':pose,
            'old_camera':OLD_CAMERA,'new_camera':NEW_CAMERA,'yaw_delta_radians':YAW_DELTA,
            'rigid_world_matrix':rigid_matrix(),'licensed_debris_scale':1.,
            'rigid_gravity_vector':rigid_vector((0.,0.,-9.81)),
            'rigid_old_ground_elevation_m':NEW_CAMERA[2]-OLD_CAMERA[2],
            'seller_metric_scale':SELLER_SIMILARITY,
            'seller_metric_scale_change_percent':100.*(SELLER_SIMILARITY-1.),
            'source_projection_preservation_is_not_ground_contact_proof':True,
            'original_R17_context_holdout_status':'FAIL_BACKGROUND_CONTEXT_STILL_SHIFTS_DO_NOT_PROMOTE',
            'ordinary_activation':False,'visual_pass':False,'motion_pass':False}
