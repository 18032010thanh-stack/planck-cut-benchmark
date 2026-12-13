"""Rigid S13 pose and tire history from the complete F249--F261 source turn.

No camera, source vertex, material, reference texture or simulation is changed.
The front optics constrain translation/yaw jointly; original source axle
locations and physically bounded countersteer constrain the motion inference.
These are candidate world parameters, not recovered author values or a pass.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

REVISION = 'V01_S13_RIGID_POSE_TIRE_HISTORY_R12A'
FRAME_RANGE = (249., 261.)
CAMERA_LOCATION = (10.2, 1., .22)
CAMERA_TARGET = (.2, 0., .83)
CAMERA_LENS_MM = 35.
ASSET_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'

# Fixed 35mm camera, original unit-scale E46; jointly fitted source fog/halo
# centres with sparse wheel-centre X checks and temporal regularization.
# Row: absolute frame, root X m, root Y m, yaw Z radians. Ground stays Z=0.
POSE_KEYS = (
    (249., .038449061, 1.975689940, -.008332374),
    (252., .113994036, 1.266258180, .610891842),
    (255., .501024160, .529978750, 1.107384180),
    (258., .951975208, -.149688725, 1.552072835),
    (261., 1.195267727, -.641983891, 1.980644906),
)

WHEELS = {
    'front_left': (.7402719259262085, -1.4547739028930664, .3208164572715759),
    'front_right': (-.7258506417274475, -1.4835588932037354, .3220483660697937),
    'rear_left': (.7378740310668945, 1.2492440938949585, .32033199071884155),
    'rear_right': (-.740881621837616, 1.249243974685669, .32033199071884155),
}
EMITTER_HEIGHT_M = .025


def _frame(value):
    if isinstance(value, bool):
        raise ValueError('S13 frame must be a finite number, not bool')
    value = float(value)
    if not math.isfinite(value) or not FRAME_RANGE[0] <= value <= FRAME_RANGE[1]:
        raise ValueError('S13 rigid motion is defined only for F249--F261')
    return value


def _slopes(values):
    """Fritsch--Carlson/PCHIP derivatives; no SciPy runtime dependency."""
    x = [row[0] for row in POSE_KEYS]
    h = [b-a for a, b in zip(x, x[1:])]
    d = [(b-a)/step for a, b, step in zip(values, values[1:], h)]
    result = [0.] * len(values)
    for i in range(1, len(values)-1):
        if d[i-1]*d[i] > 0:
            w1, w2 = 2*h[i]+h[i-1], h[i]+2*h[i-1]
            result[i] = (w1+w2)/(w1/d[i-1]+w2/d[i])
    for i, first, second, ha, hb in ((0,d[0],d[1],h[0],h[1]),
                                    (-1,d[-1],d[-2],h[-1],h[-2])):
        slope = ((2*ha+hb)*first-ha*second)/(ha+hb)
        if slope*first <= 0:
            slope = 0.
        elif first*second < 0 and abs(slope) > 3*abs(first):
            slope = 3*first
        result[i] = slope
    return result


_DERIVATIVES = tuple(_slopes([row[column] for row in POSE_KEYS]) for column in (1,2,3))


def _pose_and_derivative(frame):
    frame = _frame(frame)
    index = min(len(POSE_KEYS)-2, next((i for i in range(len(POSE_KEYS)-1)
        if frame <= POSE_KEYS[i+1][0]), len(POSE_KEYS)-2))
    a, b = POSE_KEYS[index:index+2]
    h = b[0]-a[0]; t = (frame-a[0])/h
    values, derivatives = [], []
    for column, slopes in zip((1,2,3), _DERIVATIVES):
        ya, yb, ma, mb = a[column], b[column], slopes[index], slopes[index+1]
        values.append((2*t**3-3*t*t+1)*ya+(t**3-2*t*t+t)*h*ma
                      +(-2*t**3+3*t*t)*yb+(t**3-t*t)*h*mb)
        derivatives.append(((6*t*t-6*t)*ya+(-6*t*t+6*t)*yb)/h
                           +(3*t*t-4*t+1)*ma+(3*t*t-2*t)*mb)
    return tuple(values), tuple(derivatives)


def _steer(frame):
    pose, velocity = _pose_and_derivative(frame)
    direction = math.atan2(velocity[0], -velocity[1])
    slip = (direction-pose[2]+math.pi)%math.tau-math.pi
    # The short drift uses partial countersteer, bounded to about25 degrees.
    # Exact source steering cannot be recovered through tire blur and smoke.
    return max(-.44, min(.18, .55*slip))


def world_point(frame, car_point):
    pose, _ = _pose_and_derivative(frame)
    x, y, z = car_point; c, s = math.cos(pose[2]), math.sin(pose[2])
    return (pose[0]+c*x-s*y, pose[1]+s*x+c*y, z)


def _wheel_rolling_rate(frame, name):
    pose, velocity = _pose_and_derivative(frame)
    px, py, _ = WHEELS[name]; yaw = pose[2]; c, s = math.cos(yaw), math.sin(yaw)
    # The actual pivot velocity includes the body's angular velocity. Dot it
    # onto the steered rolling direction; lateral skid is not false wheel roll.
    vx = velocity[0]+velocity[2]*(-s*px-c*py)
    vy = velocity[1]+velocity[2]*( c*px-s*py)
    angle = yaw+(_steer(frame) if name.startswith('front') else 0.)
    return vx*math.sin(angle)-vy*math.cos(angle)


def _wheel_distance(frame, name):
    frame = _frame(frame)
    if frame == 249.:
        return 0.
    # Deterministic Simpson quadrature, independent of preceding render frames.
    count = 96; step = (frame-249.)/count
    total = _wheel_rolling_rate(249., name)+_wheel_rolling_rate(frame, name)
    total += sum((4 if i%2 else 2)*_wheel_rolling_rate(249.+step*i, name)
                 for i in range(1,count))
    return total*step/3.


def motion_state(frame):
    frame = _frame(frame); pose, velocity = _pose_and_derivative(frame)
    progress = (frame-249.)/12.
    spin = sum(_wheel_distance(frame, name)/WHEELS[name][2]
               for name in ('front_left','front_right'))/2.
    return {'frame':frame, 'position':(pose[0],pose[1],0.), 'yaw':pose[2],
            'wheel_spin':spin, 'steer':_steer(frame),
            'velocity_world_m_per_s':(velocity[0]*24,velocity[1]*24,0.),
            'yaw_rate_rad_per_s':velocity[2]*24, 'progress':progress,
            'revision':REVISION, 'visual_pass':False, 'motion_pass':False}


def vehicle_state(progress):
    """Drop-in return shape for environment._bridge_vehicle_state(progress)."""
    progress = float(progress)
    if not math.isfinite(progress):
        raise ValueError('S13 progress must be finite')
    state = motion_state(249.+12.*max(0.,min(1.,progress)))
    return state['position'], state['yaw'], state['wheel_spin'], state['steer']


def rear_tire_emitters(progress):
    frame = 249.+12.*max(0.,min(1.,float(progress)))
    return {side:world_point(frame,(*WHEELS[wheel][:2],EMITTER_HEIGHT_M))
            for side,wheel in (('driver_rear','rear_left'),('passenger_rear','rear_right'))}


def front_tire_emitter(progress):
    """Thin source-observed near-front sliding-contact wisp; actual tire XY."""
    frame = 249.+12.*max(0.,min(1.,float(progress)))
    return world_point(frame,(*WHEELS['front_left'][:2],EMITTER_HEIGHT_M))


def motion_receipt(frame):
    return {**motion_state(frame),
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'reference_frames':list(range(249,262)), 'pose_keys':[list(row) for row in POSE_KEYS],
        'camera_preserved':{'location':CAMERA_LOCATION,'target':CAMERA_TARGET,'lens_mm':35.},
        'source_mesh_scale_and_ground_preserved':True,
        'observed_basis':'All13 source frames at24fps; fog/halo centres with uncertainty and sparse wheel X checks',
        'source_asset_sha256':ASSET_SHA256,'reference_sha256':REFERENCE_SHA256,
        'remaining_limit':'Source/asset front-wheel to fog spacing and fog height differ; no geometry deformation was used to erase this residual',
        'canary_frames':[253,256,258], 'required_motion_frames':[249,261],
        'status':'CANDIDATE_PENDING_GITHUB_SAME_FRAME_AND_CONTINUOUS_QA'}


def apply_wheel_motion(vehicle, frame):
    """Keep original pivots/geometry; front rolling, driven rear tire slip."""
    import bpy
    from mathutils import Vector
    from .vehicle import refresh_vehicle_diagnostics
    frame = _frame(frame); state = motion_state(frame)
    if vehicle.get('source_sha256') != ASSET_SHA256:
        raise RuntimeError('S13 motion requires the locked E46 source')
    root = vehicle['root']; bpy.context.view_layer.update()
    inverse = root.matrix_world.inverted(); rows = {}
    for name, assembly in vehicle['wheels'].items():
        pivot = inverse@assembly['steer'].matrix_world.translation
        if (pivot-Vector(WHEELS[name])).length > 1e-4:
            raise RuntimeError('S13 original wheel pivot changed')
        if name.startswith('front'):
            distance = _wheel_distance(frame,name)
            angle = distance/float(assembly['radius'])
            steer = state['steer']
            basis = 'Actual pivot velocity projected onto steered rolling axis; lateral slip separate'
        else:
            # Preserve the earlier rear15rad/shot burnout speed hypothesis;
            # unlike the old shared spin, it no longer drives the front wheels.
            angle = 15.*state['progress']; steer = 0.
            distance = angle*float(assembly['radius'])
            basis = 'Driven rear burnout inference, not a no-slip rolling claim'
        assembly['spin'].rotation_euler.x = angle
        assembly['steer'].rotation_euler.z = steer
        rows[name] = {'spin_radians':angle,'steer_radians':steer,
                      'circumferential_distance_m':distance,'basis':basis,
                      'original_pivot_car_m':WHEELS[name]}
    refresh_vehicle_diagnostics(vehicle)
    return {'revision':REVISION,'frame':frame,'wheels':rows,
            'geometry_and_original_pivots_unchanged':True,
            'steering_inference':'Bounded partial countersteer; source tire blur leaves exact angle unresolved',
            'visual_pass':False,'motion_pass':False}
