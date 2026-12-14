"""S19 camera candidate from the licensed wheel, gear and overhead geometry.

The R13 F401 / W F410 native camera looks almost along the wheel rim plane.
Its unchanged 24mm view also misses the source's slow perspective expansion.
This module changes only the rigid camera: the genuine steering assembly,
gear lever, seat, glazing, lining and housing are not moved or deformed.

The F401 seed jointly uses visible source rim contours, the gear head and
the fixed housing envelope. A single slow dolly along the optical axis is
supported by F401--410 differential motion; F418/F422 are projection
checks, not rendered acceptance. Housing shape, the lower occluded rim,
character contacts, native optics and connected motion remain OPEN.

Integration: use camera_pose(frame) only in S19 (F393--422), preserving the
car root, world and all other shot cameras. S21 needs its own evidence.
No bpy is imported here and no local Blender execution is required.
"""
from __future__ import annotations

import math


REVISION = 'V01_R13_S19_JOINT_CAMERA_OPTICAL_DOLLY_01'
STATUS = 'CANDIDATE_PENDING_GITHUB_F401_F410_F422_AND_CONNECTED_S19_QA'
FRAME_RANGE = (393, 422)
SEED_FRAME = 401
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
E46_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'

BASELINE_LOCATION = (-.48, -.50, 1.09)
BASELINE_TARGET = (.36, -.23, 1.00)
BASELINE_LENS_MM = 24.

# A joint rigid-camera fit; these are camera coordinates, not relocated
# steering/contact anchors. The authored housing is only a soft envelope
# constraint and is not asserted to reproduce the source housing shape.
LOCATION_401 = (-0.5748722314357014, -0.567404589558148, 1.0049882380246062)
AZIMUTH = 0.3662098633989299
PITCH = 0.0105422503604437
ROLL = -0.06345269921990994
LENS_MM = 27.49967343693762

# Free XYZ translation fitted to source401->410 was (27.716,10.223,.012)mm.
# Its departure from a single optical-axis dolly is only .484mm. Keep the
# simpler physical motion: fixed lens/angles, no independent zoom or orbit.
DOLLY_M_PER_NINE_FRAMES = 0.029537072804312215


def _frame(frame):
    frame = float(frame)
    if not math.isfinite(frame) or not FRAME_RANGE[0] <= frame <= FRAME_RANGE[1]:
        raise ValueError('S19 cabin camera is scoped to F393--422')
    return frame


def camera_pose(frame):
    """Pure absolute-frame/subframe pose using the native vertical36mm gate."""
    frame = _frame(frame)
    forward = (math.cos(PITCH) * math.cos(AZIMUTH),
               math.cos(PITCH) * math.sin(AZIMUTH), math.sin(PITCH))
    travel = DOLLY_M_PER_NINE_FRAMES * (frame - SEED_FRAME) / 9.
    location = tuple(LOCATION_401[i] + forward[i] * travel for i in range(3))
    return {
        'location': location,
        'target': tuple(location[i] + forward[i] for i in range(3)),
        'lens': LENS_MM, 'roll': ROLL,
        'shift_x': 0., 'shift_y': 0., 'focus': None,
        'sensor_fit': 'VERTICAL', 'sensor_height': 36.,
        'frame_zero_based': frame, 'shot_id': 19,
        'revision': REVISION, 'status': STATUS,
        'dolly_distance_from_F401_m': travel,
        'constant_optical_axis_speed_m_s': DOLLY_M_PER_NINE_FRAMES * 24. / 9.,
        'source_calibration_frames': (401, 410),
        'source_projection_check_frames': (418, 422),
        'F393_F400_motion': 'short constant-velocity extrapolation through the existing wipe',
        'geometry_lights_world_contacts_unchanged': True,
        'visual_pass': False, 'motion_pass': False,
    }


def baseline_pose(frame):
    """The observed R13 native camera, retained for an exact comparison."""
    return {
        'location': BASELINE_LOCATION, 'target': BASELINE_TARGET,
        'lens': BASELINE_LENS_MM, 'roll': 0., 'shift_x': 0., 'shift_y': 0.,
        'focus': None, 'sensor_fit': 'VERTICAL', 'sensor_height': 36.,
        'frame_zero_based': _frame(frame), 'shot_id': 19,
        'status': 'ACTUAL_R13_CAMERA_BASELINE_NOT_ACCEPTED',
    }

