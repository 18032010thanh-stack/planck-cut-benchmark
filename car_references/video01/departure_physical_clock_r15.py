"""Inactive common physical clock for the unchanged R15 spatial candidate.

One output second depicts 2.5 inferred physical seconds. This is an authored
inference, not recovered source-editor timing. The source output stays 24fps.
All negative physical times are latent S23 history, NOT observed S22 frames.
No ordinary environment caller or native render hook is installed here.
"""
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import math

from . import departure_contour_candidate_r15 as FIT

VERSION = 'V01_R15_COMMON_PHYSICAL_CLOCK_CANDIDATE_01'
FPS = 24.0
FACTOR = 2.5
START_FRAME = 500.0
END_FRAME = 533.0
END_TIME = FACTOR * (END_FRAME - START_FRAME) / FPS
HISTORY_DURATION = 0.55
HISTORY_START = -HISTORY_DURATION
FIT_SOURCE_SHA256 = '2d02ed7d42268cdb074ee8bd1d70935246c23823e6585ac2fda66d70c5325470'
CONTACT_RECIPE = {
    'rear_left': {'source_contact_x_m': .7307307720184326, 'outset_m': .12,
                  'tread_width_m': .232835054397583},
    'rear_right': {'source_contact_x_m': -.7343448102474213, 'outset_m': -.12,
                   'tread_width_m': .23283499479293823},
}
CLOCK_SPEC = {
    'schema': VERSION, 'physical_seconds_per_output_second': FACTOR,
    'ratio': [5, 2], 'output_fps': FPS, 'output_origin_frame': START_FRAME,
    'physical_origin_seconds': 0.0, 'output_scope_frames': [START_FRAME, END_FRAME],
    'physical_scope_seconds': [HISTORY_START, END_TIME],
    'physical_map': 'tau=2.5*(output_frame-500)/24',
    'negative_tau_scope': 'Inferred latent S23 world history, not observed S22 chronology',
    'source_editor_clock_recovered': False, 'S22_physical_continuity_proven': False,
    'source_output_video_or_audio_retimed': False,
}


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


CLOCK_SHA256 = _digest(CLOCK_SPEC)
CONTACT_SHA256 = _digest({'recipe': CONTACT_RECIPE, 'pivots': FIT.PIVOT_CONTRACT_SHA256})


@lru_cache(maxsize=1)
def _foundation():
    if hashlib.sha256(Path(FIT.__file__).read_bytes()).hexdigest() != FIT_SOURCE_SHA256:
        raise RuntimeError('Physical clock requires the exact frozen R15 evaluator')
    data = FIT.candidate_data()
    boundary = FIT.vehicle_state(500)
    return data, boundary


def _finite(value, low, high, label):
    if isinstance(value, bool):
        raise ValueError(label + ' requires a finite numeric value')
    value = float(value)
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(label + ' is outside its declared scope')
    return value


def physical_time(output_frame):
    frame = _finite(output_frame, START_FRAME, END_FRAME, 'R15 output frame')
    return FACTOR * (frame - START_FRAME) / FPS


def output_frame(tau):
    tau = _finite(tau, 0.0, END_TIME, 'R15 visible physical time')
    if tau == END_TIME:
        return END_FRAME
    return START_FRAME + FPS * tau / FACTOR


def history_coordinate(tau):
    """Sampler label only; values below500 are not source S22 frame claims."""
    tau = _finite(tau, HISTORY_START, END_TIME, 'R15 physical history')
    return START_FRAME + FPS * tau / FACTOR


def _rotation(point, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return (c * point[0] - s * point[1], s * point[0] + c * point[1], point[2])


def _history_boundary():
    _, b = _foundation()
    v = tuple(x / FACTOR for x in b['velocity_world_m_per_s'])
    a = tuple(x / FACTOR**2 for x in b['acceleration_world_m_per_s2'])
    return b, v, a, b['yaw_rate_rad_per_s'] / FACTOR, b['yaw_acceleration_rad_per_s2'] / FACTOR**2


def vehicle_at_time(tau):
    tau = _finite(tau, HISTORY_START, END_TIME, 'R15 physical history')
    _foundation()
    inferred = tau < 0
    if not inferred:
        old = FIT.vehicle_state(output_frame(tau))
        pos, yaw = tuple(old['location']), old['yaw']
        v = tuple(x / FACTOR for x in old['velocity_world_m_per_s'])
        a = tuple(x / FACTOR**2 for x in old['acceleration_world_m_per_s2'])
        rate, angular_acc = old['yaw_rate_rad_per_s'] / FACTOR, old['yaw_acceleration_rad_per_s2'] / FACTOR**2
    else:
        b, v0, a0, w0, aa0 = _history_boundary()
        t = HISTORY_DURATION
        s = (tau + t) / t
        h, g = 3*s*s - 2*s**3, s**3 - s*s
        dh, dg = (6*s - 6*s*s) / t, (3*s*s - 2*s) / t
        ih, ig = s**3 - .5*s**4, .25*s**4 - s**3 / 3
        pos = tuple(p - t*(.5*vv - t*av/12) + t*(vv*ih + t*av*ig)
                    for p, vv, av in zip(b['location'], v0, a0))
        v = tuple(vv*h + t*av*g for vv, av in zip(v0, a0))
        a = tuple(vv*dh + t*av*dg for vv, av in zip(v0, a0))
        yaw = b['yaw'] - t*(.5*w0 - t*aa0/12) + t*(w0*ih + t*aa0*ig)
        rate, angular_acc = w0*h + t*aa0*g, w0*dh + t*aa0*dg
    return {'schema': VERSION, 'physical_time_seconds': tau,
            'output_frame_zero_based': None if inferred else output_frame(tau),
            'history_sampler_coordinate': history_coordinate(tau),
            'clock_contract_sha256': CLOCK_SHA256, 'source_pose_sha256': FIT.CANDIDATE_SHA256,
            'location': pos, 'yaw': yaw, 'velocity_world_m_per_s': v,
            'acceleration_world_m_per_s2': a, 'speed_m_per_s': math.hypot(*v[:2]),
            'acceleration_m_per_s2': math.hypot(*a[:2]),
            'yaw_rate_rad_per_s': rate, 'yaw_acceleration_rad_per_s2': angular_acc,
            'inferred_latent_S23_history': inferred, 'S22_physical_continuity_proven': False,
            'ordinary_road_physics_pass': False, 'wheel_no_slip_pass': False,
            'motion_pass': False, 'visual_pass': False}


def vehicle_state(frame):
    return vehicle_at_time(physical_time(frame))


def camera_at_time(tau):
    tau = _finite(tau, HISTORY_START, END_TIME, 'R15 camera physical history')
    d, _ = _foundation()
    c = d['camera_parameters']
    u = (history_coordinate(tau) - 515) / 33
    du = FPS / (33 * FACTOR)
    loc = (c[0] + u*c[7], c[1] + u*c[8], c[2])
    yaw, pitch = FIT.THETA + c[9] + c[5]*u, FIT.BASE_PITCH + c[3] + c[6]*u
    w, p = c[5]*du, c[6]*du
    cp, sp, cy, sy = math.cos(pitch), math.sin(pitch), math.cos(yaw), math.sin(yaw)
    forward = (cp*cy, cp*sy, sp)
    df = (-sp*p*cy - cp*sy*w, -sp*p*sy + cp*cy*w, cp*p)
    velocity = (c[7]*du, c[8]*du, 0.)
    return {'schema': VERSION, 'physical_time_seconds': tau, 'clock_contract_sha256': CLOCK_SHA256,
            'location': loc, 'target': tuple(a + 10*b for a, b in zip(loc, forward)),
            'lens': c[4], 'sensor_fit': 'VERTICAL', 'sensor_height_mm': 36., 'roll': 0., 'shift_y': 0.,
            'velocity_world_m_per_s': velocity, 'acceleration_world_m_per_s2': (0., 0., 0.),
            'yaw': yaw, 'pitch': pitch, 'yaw_rate_rad_per_s': w, 'pitch_rate_rad_per_s': p,
            'forward_derivative_per_s': df,
            'target_velocity_world_m_per_s': tuple(a + 10*b for a, b in zip(velocity, df)),
            'lens_rate_mm_per_s': 0., 'inferred_latent_S23_history': tau < 0,
            'camera_author_values_recovered': False, 'visual_pass': False}


def camera_state(frame):
    return camera_at_time(physical_time(frame))


def traffic_at_time(kind, tau):
    tau = _finite(tau, HISTORY_START, END_TIME, 'R15 traffic physical history')
    d, _ = _foundation()
    if kind not in ('van', 'yaris'):
        raise ValueError('Unknown R15 fixed-scale traffic asset')
    x, y, speed, yaw = d['traffic_parameters'][kind]
    velocity = (speed*math.sin(yaw)/FACTOR, -speed*math.cos(yaw)/FACTOR, 0.)
    elapsed = tau - physical_time(515)
    return {'schema': VERSION, 'kind': kind, 'physical_time_seconds': tau,
            'clock_contract_sha256': CLOCK_SHA256, 'location_m': (x + elapsed*velocity[0], y + elapsed*velocity[1], 0.),
            'yaw_radians': yaw, 'velocity_world_m_per_s': velocity, 'speed_m_per_s': speed/FACTOR,
            'acceleration_world_m_per_s2': (0., 0., 0.), 'asset_scale': d['traffic_fixed_scale'][kind],
            'yaw_rate_rad_per_s': 0., 'same_physical_clock_as_hero': True,
            'inferred_latent_S23_history': tau < 0, 'S22_presence_or_identity_continuity_proven': False,
            'motion_pass': False, 'visual_pass': False}


def traffic_state(kind, frame):
    return traffic_at_time(kind, physical_time(frame))


def wheel_at_time(tau, name):
    state = vehicle_at_time(tau)
    pivot = FIT.WIDE.candidate_pivots().get(name)
    if pivot is None:
        raise ValueError('Unknown physical R15 wheel')
    off = _rotation(pivot, state['yaw'])
    vrot = _rotation((-pivot[1]*state['yaw_rate_rad_per_s'], pivot[0]*state['yaw_rate_rad_per_s'], 0.), state['yaw'])
    v = tuple(a + b for a, b in zip(state['velocity_world_m_per_s'], vrot))
    local = _rotation(v, -state['yaw'])
    if math.hypot(*local[:2]) < 1e-10 and tau <= HISTORY_START + 1e-8:
        # Explicit stationary pre-steer equal to the analytic launch limit.
        _, vb, ab, wb, aab = _history_boundary()
        leading = tuple(3*a - HISTORY_DURATION*b for a, b in zip(vb, ab))
        omega = 3*wb - HISTORY_DURATION*aab
        rotational = _rotation((-pivot[1]*omega, pivot[0]*omega, 0.), state['yaw'])
        local = _rotation(tuple(a + b for a, b in zip(leading, rotational)), -state['yaw'])
    steer = max(-.6, min(.6, math.atan2(local[0], -local[1]))) if name.startswith('front') else 0.
    angle = state['yaw'] + steer
    roll, across = (math.sin(angle), -math.cos(angle), 0.), (math.cos(angle), math.sin(angle), 0.)
    longitudinal = sum(a*b for a, b in zip(v, roll))
    lateral = sum(a*b for a, b in zip(v, across))
    return {'physical_time_seconds': tau, 'clock_contract_sha256': CLOCK_SHA256,
            'hub_world_m': tuple(a + b for a, b in zip(state['location'], off)),
            'hub_velocity_world_m_per_s': v, 'native_pivot_car_m': pivot,
            'rolling_axis_world': roll, 'steer_rad': steer,
            'longitudinal_m_per_s': longitudinal, 'lateral_m_per_s': lateral,
            'spin_rate_rad_per_s': longitudinal/pivot[2],
            'slip_angle_rad': math.atan2(lateral, longitudinal), 'wheel_no_slip_pass': False}


def wheel_distance(tau, name, origin_time=0.0):
    tau = _finite(tau, HISTORY_START, END_TIME, 'Wheel physical time')
    origin_time = _finite(origin_time, HISTORY_START, END_TIME, 'Wheel phase origin')
    d, _ = _foundation()
    if tau < origin_time:
        return -wheel_distance(origin_time, name, tau)
    breaks = [origin_time] + [t for t in [0.] + [END_TIME*u for u in (.2, .4, .6, .8)] if origin_time < t < tau] + [tau]
    result = 0.0
    for a, b in zip(breaks, breaks[1:]):
        centre, half = (a+b)/2, (b-a)/2
        result += half * sum(w*wheel_at_time(centre + half*x, name)['longitudinal_m_per_s']
                             for x, w in zip(d['integration_gauss_nodes'], d['integration_gauss_weights']))
    return result


def wheel_motion_state(frame):
    tau = physical_time(frame)
    wheels = {}
    for name, pivot in FIT.WIDE.candidate_pivots().items():
        row = wheel_at_time(tau, name)
        distance = wheel_distance(tau, name)
        row.update(distance_from500_m=distance, spin_from500_rad=distance/pivot[2],
                   distance_from_latent_rest_m=wheel_distance(tau, name, HISTORY_START),
                   phase_anchor_required_at500=True)
        wheels[name] = row
    return {'schema': VERSION, 'clock_contract_sha256': CLOCK_SHA256, 'wheels': wheels,
            'phase_before_cut_is_inferred_S23_only': True, 'wheel_no_slip_pass': False}


def rear_contact_at_time(tau, name):
    if name not in CONTACT_RECIPE:
        raise ValueError('Rear physical contact required')
    state = vehicle_at_time(tau)
    recipe, pivot = CONTACT_RECIPE[name], FIT.WIDE.candidate_pivots()[name]
    local = (recipe['source_contact_x_m'] + recipe['outset_m'], pivot[1], 0.)
    off = _rotation(local, state['yaw'])
    rotational = _rotation((-local[1]*state['yaw_rate_rad_per_s'], local[0]*state['yaw_rate_rad_per_s'], 0.), state['yaw'])
    velocity = tuple(a+b for a, b in zip(state['velocity_world_m_per_s'], rotational))
    point = tuple(a+b for a, b in zip(state['location'], off))
    body_velocity = _rotation(velocity, -state['yaw'])
    return {'clock_contract_sha256': CLOCK_SHA256, 'contact_contract_sha256': CONTACT_SHA256,
            'physical_time_seconds': tau, 'wheel': name, 'car_local_m': local,
            'world_m': point, 'velocity_world_m_per_s': velocity,
            'longitudinal_m_per_s': -body_velocity[1], 'lateral_m_per_s': body_velocity[0],
            'slip_angle_rad': math.atan2(body_velocity[0], -body_velocity[1]),
            'tread_width_m': recipe['tread_width_m'], 'native_road_support_verified': False}


def deposit_history(frame):
    """Physical birth/age and metric ribbons; native road/wheel guards remain required."""
    tau = physical_time(frame)
    count = int(math.floor((float(frame)-START_FRAME)*8 + 1e-9))
    samples = [START_FRAME + i/8 for i in range(count+1)]
    if samples[-1] != float(frame):
        samples.append(float(frame))
    tracks = {}
    for name in CONTACT_RECIPE:
        rows, distance, previous = [], 0., None
        for sample in samples:
            birth = physical_time(sample)
            contact = rear_contact_at_time(birth, name)
            if previous is not None:
                distance += math.dist(contact['world_m'], previous)
            previous = contact['world_m']
            rows.append(dict(contact, birth_output_frame=sample, birth_physical_seconds=birth,
                             age_physical_seconds=tau-birth, persistent_path_distance_m=distance))
        tracks[name] = rows
    return {'schema': VERSION, 'clock_contract_sha256': CLOCK_SHA256,
            'contact_contract_sha256': CONTACT_SHA256, 'tracks': tracks,
            'material_age_fade_model': 'NONE; preserve existing persistent rubber assumption',
            'native_original_pivot_guard_may_not_be_bypassed': True,
            'native_support_and_tread_binding_pending': True, 'motion_pass': False}
