"""REJECTED S23 metric PCHIP reconstruction; QA provenance only.

This is an isolated, unapproved visual candidate. Canonical E46 dimensions,
wheel pivots, ground Z0 and the F500 pose/phase are unchanged. The camera
position and focal length are constant; one continuous pan/tilt follows the
observed static background drift. No reference imagery or per-frame scale.

The wheel-led bundle supersedes the rejected window-led trajectory. Late
F533 yaw remains an explicit inherited prior; F530 and early roof holdouts
remain open. Context registration is a separate, fixed-world proposal.
Call the SAME ``departure_pose`` for the car and smoke birth history, and
``pose_at_frame`` for persistent tire deposits. No other shot may call the
camera API. Native GitHub checks and real-speed image QA are still required.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path


VERSION = 'REJECTED_S23_PCHIP_ACCELERATION_178_M_PER_S2'
START_FRAME = 500.
END_FRAME = 533.
FPS = 24.
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
SOURCE_ASSET_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
LANDMARK_DATASET_SHA256 = 'cfb4acacb89a890ff149e2c6c6e12c40577e260cc606fe2f6a66e324923b4ba0'
CAMERA_LOCATION = (2.922841637, 4.816365241, 2.295037526)
LENS_MM = 42.
SENSOR_HEIGHT_MM = 36.
CAMERA_YAW_AT_F515 = math.atan2(-17.45, -6.85)
CAMERA_PITCH_AT_F515 = math.atan2(-1.2, math.hypot(6.85, 17.45)) + .000886997426
CAMERA_YAW_DRIFT_RADIANS = .056310371599
CAMERA_PITCH_DRIFT_RADIANS = .034168752780
INITIAL_TRAVEL_M = .72
LEGACY_SPIN_RADIUS_M = .3208
MAX_INFERRED_STEER_RADIANS = .48
ARC_SAMPLES_PER_FRAME = 8

# Metres/radians, rigid XY + yaw. There is no Z/scale/mesh degree of freedom.
# F504 is interpolation, not another free fit. F530 is an independent holdout.
# F526 uses two visible hub witnesses. F533 uses one visible hub and the
# inherited yaw1.1074rad prior; that final pose is not fully identified.
POSE_KEYS = (
    (500., (0., -.72, 0.)),
    (508., (-1.017774529762, -3.908495429105, -.688037265415)),
    (512., (-2.525498610974, -6.950050249288, -.922463864482)),
    (515., (-4.356866559479, -9.568953363097, -1.064884777676)),
    (518., (-6.536277034595, -11.897882262729, -.902769780610)),
    (522., (-8.849253290008, -15.926059915270, -.317351944096)),
    (526., (-9.443418784016, -20.907849968362, .096414668857)),
    (533., (-7.714061317677, -29.164938333264, 1.1074)),
)


def _clamp(value, low, high):
    return max(low, min(high, float(value)))


def _slope(index, axis):
    # S22 ends stationary at the F500 anchor. A zero initial derivative is
    # an explicit continuity prior, not an independently measured frame.
    if index == 0:
        return 0.
    if index == len(POSE_KEYS)-1:
        a, b = POSE_KEYS[-2:]
        return (b[1][axis]-a[1][axis])/(b[0]-a[0])
    a, b, c = POSE_KEYS[index-1:index+2]
    before, after = b[0]-a[0], c[0]-b[0]
    left, right = (b[1][axis]-a[1][axis])/before, (c[1][axis]-b[1][axis])/after
    if left*right <= 0.:
        return 0.
    w1, w2 = 2.*after+before, after+2.*before
    return (w1+w2)/(w1/left+w2/right)


def _segment(frame):
    frame = _clamp(frame, START_FRAME, END_FRAME)
    index = min(len(POSE_KEYS)-2, next((i for i in range(len(POSE_KEYS)-1)
                if POSE_KEYS[i][0] <= frame <= POSE_KEYS[i+1][0]), len(POSE_KEYS)-2))
    a, b = POSE_KEYS[index:index+2]
    return index, a, b, (frame-a[0])/(b[0]-a[0])


def sample_pose(frame, derivative=0):
    """Grounded shape-preserving cubic; derivative units are per frame."""
    if derivative not in (0, 1, 2):
        raise ValueError('Only position, velocity or acceleration are supported')
    index, a, b, u = _segment(frame)
    duration = b[0]-a[0]
    result = []
    for axis in range(3):
        m0, m1 = _slope(index, axis), _slope(index+1, axis)
        if derivative == 0:
            value = ((2*u**3-3*u*u+1)*a[1][axis] + (u**3-2*u*u+u)*duration*m0
                     + (-2*u**3+3*u*u)*b[1][axis] + (u**3-u*u)*duration*m1)
        elif derivative == 1:
            value = ((6*u*u-6*u)*a[1][axis] + (3*u*u-4*u+1)*duration*m0
                     + (-6*u*u+6*u)*b[1][axis] + (3*u*u-2*u)*duration*m1)/duration
        else:
            value = ((12*u-6)*a[1][axis] + (6*u-4)*duration*m0
                     + (-12*u+6)*b[1][axis] + (6*u-2)*duration*m1)/(duration*duration)
        result.append(value)
    return tuple(result)


def _arc_prefix():
    # Absolute fixed time lattice: a prior spin/travel sample never changes
    # when the requested output frame advances. Unlike the retired distance
    # helper, this integrates the curved XY path, not the sparse key polyline.
    count = round((END_FRAME-START_FRAME)*ARC_SAMPLES_PER_FRAME)
    points = [sample_pose(START_FRAME+i/ARC_SAMPLES_PER_FRAME)[:2] for i in range(count+1)]
    distances = [INITIAL_TRAVEL_M]
    for a, b in zip(points, points[1:]):
        distances.append(distances[-1]+math.dist(a, b))
    return tuple(points), tuple(distances)


_ARC_POINTS, _ARC_DISTANCE = _arc_prefix()


def pose_at_frame(frame):
    """Absolute-frame callback: (world position, yaw, accumulated path travel)."""
    frame = _clamp(frame, START_FRAME, END_FRAME)
    x, y, yaw = sample_pose(frame)
    index = min(len(_ARC_DISTANCE)-1, int(math.floor((frame-START_FRAME)*ARC_SAMPLES_PER_FRAME+1.e-10)))
    travel = _ARC_DISTANCE[index]+math.dist(_ARC_POINTS[index], (x, y))
    return (x, y, 0.), yaw, travel


def departure_pose(progress):
    """Compatible phase callback shared by car and all S23 emitter history."""
    return pose_at_frame(START_FRAME+(END_FRAME-START_FRAME)*_clamp(progress, 0., 1.))


def steering_at_frame(frame):
    """Preserved bounded countersteer convention; no no-slip claim in drift."""
    vx, vy, _ = sample_pose(frame, derivative=1)
    yaw = sample_pose(frame)[2]
    if math.hypot(vx, vy) < 1.e-10:
        return 0.
    heading = math.atan2(vx, -vy)
    difference = (heading-yaw+math.pi) % math.tau-math.pi
    return _clamp(difference, -MAX_INFERRED_STEER_RADIANS, MAX_INFERRED_STEER_RADIANS)


def departure_steering(progress, yaw=None):
    """Drop-in steering API; optional legacy yaw is checked, never refitted."""
    frame = START_FRAME+(END_FRAME-START_FRAME)*_clamp(progress, 0., 1.)
    if yaw is not None and abs(yaw-sample_pose(frame)[2]) > 1.e-7:
        raise ValueError('S23 steering and vehicle must use the same rigid pose')
    return steering_at_frame(frame)


def camera_basis(frame):
    """World right/up/forward, portrait gate. Only S23 is valid."""
    if not START_FRAME <= float(frame) <= END_FRAME:
        raise ValueError('S23 camera scope is F500--533 only')
    d = (float(frame)-515.)/(END_FRAME-START_FRAME)
    yaw = CAMERA_YAW_AT_F515+CAMERA_YAW_DRIFT_RADIANS*d
    pitch = CAMERA_PITCH_AT_F515+CAMERA_PITCH_DRIFT_RADIANS*d
    forward = (math.cos(pitch)*math.cos(yaw), math.cos(pitch)*math.sin(yaw), math.sin(pitch))
    right = (math.sin(yaw), -math.cos(yaw), 0.)
    up = (-math.sin(pitch)*math.cos(yaw), -math.sin(pitch)*math.sin(yaw), math.cos(pitch))
    return right, up, forward


def camera_pose(frame):
    right, up, forward = camera_basis(frame)
    return {'location':CAMERA_LOCATION,
            'target':tuple(CAMERA_LOCATION[i]+10.*forward[i] for i in range(3)),
            'lens':LENS_MM, 'roll':0., 'shift_y':0., 'focus':None,
            'sensor_fit':'VERTICAL', 'sensor_height_mm':SENSOR_HEIGHT_MM,
            'diagnostics':{'schema':VERSION, 'frame_zero_based':float(frame),
                'fixed_world_position':True, 'fixed_focal_length':True,
                'camera_translation_m':0., 'angular_drift_radians':[CAMERA_YAW_DRIFT_RADIANS,CAMERA_PITCH_DRIFT_RADIANS],
                'status':'REJECTED_MOTION_DO_NOT_INTEGRATE', 'quality_pass':False}}


def pixel_ray(frame, pixel):
    """Unnormalised world ray; pixel coordinates refer to native1080x1920."""
    right, up, forward = camera_basis(frame)
    f = 1920.*LENS_MM/SENSOR_HEIGHT_MM
    x, y = (float(pixel[0])-540.)/f, (960.-float(pixel[1]))/f
    return CAMERA_LOCATION, tuple(forward[i]+right[i]*x+up[i]*y for i in range(3))


def project_world(frame, point):
    """Native1080 pixel and signed optical depth, no clipping or warp."""
    right, up, forward = camera_basis(frame)
    q = tuple(float(point[i])-CAMERA_LOCATION[i] for i in range(3))
    x, y, z = (sum(a*b for a,b in zip(q, axis)) for axis in (right,up,forward))
    if z <= 0.:
        raise ValueError('World witness lies behind the S23 camera')
    f = 1920.*LENS_MM/SENSOR_HEIGHT_MM
    return (540.+f*x/z, 960.-f*y/z, z)


def motion_contract(frame):
    position, yaw, travel = pose_at_frame(frame)
    velocity = tuple(v*FPS for v in sample_pose(frame, derivative=1))
    return {'schema':VERSION, 'frame_zero_based':float(frame),
            'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'reference_sha256':REFERENCE_SHA256, 'source_asset_sha256':SOURCE_ASSET_SHA256,
            'position_world_m':position, 'yaw_radians':yaw, 'travel_m':travel,
            'translation_velocity_world_m_per_s':velocity[:2], 'yaw_rate_radians_per_s':velocity[2],
            'legacy_common_spin_radians':travel/LEGACY_SPIN_RADIUS_M,
            'steer_radians':steering_at_frame(frame), 'native_vehicle_scale':(1.,1.,1.),
            'ground_z_m':0., 'reference_frame_range':[500,533],
            'same_callback_required_for':['main_car','smoke_births','rear_emitters','persistent_tire_deposits'],
            'late_yaw_prior':{'frame':533,'radians':1.1074,'measured':False},
            'start_velocity_zero_prior':True,
            'open_holdouts':['roof_F508','roof_F512','late_F530_position_and_shape',
                             'front_wheel_spin_vs_longitudinal_velocity','full_speed_acceleration'],
            'context_world_registration_required':True, 'quality_pass':False,
            'status':'REJECTED_MOTION_DO_NOT_INTEGRATE'}
