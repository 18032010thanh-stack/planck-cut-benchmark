"""Inactive S08 joint trajectory from static multi-view and car observations.

Camera controls follow observed times, while all car positions come from one
rear-axle no-slip path. F166 camera/root pose and fixed world authoring remain
exact. Metric geometry, lens, source uncertainty and ground contact are not
changed. Native 156/166/176/181 and continuous motion remain open gates.
"""
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import math

from . import sunset_camera_r13 as BASE
from . import location_sunset_context as CONTEXT

VERSION = 'V01_S08_R14_JOINT_OBSERVED_TEMPORAL_TRAJECTORY_V1'
DATA_PATH = Path(__file__).with_name('data') / 'sunset_joint_camera_r14.json'
DATA_SHA256 = '2c4177880cc5a2b861909b758c5c3ea7ec9de954c3d39d1aab26f1c8eae9a94b'
LENS_MM = BASE.LENS_MM
SENSOR_HEIGHT_MM = 36.
AUTHORING_FRAME = 166.
FRAME_RANGE = (143, 185)
ROAD_YAW = BASE.ROAD_YAW
ROAD_LATERAL_M = BASE.ROAD_LATERAL_M
# Positive half of 12-point Gauss-Legendre integration, evaluated symmetrically.
_GAUSS = ((.1252334085114689, .2491470458134028),
          (.3678314989981802, .2334925365383548),
          (.5873179542866175, .2031674267230659),
          (.7699026741943047, .1600783285433462),
          (.9041172563704749, .1069393259953184),
          (.9815606342467192, .04717533638651183))


@lru_cache(maxsize=1)
def load_profile():
    raw = DATA_PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DATA_SHA256:
        raise RuntimeError('Joint S08 trajectory profile changed without re-audit')
    data = json.loads(raw)
    repo = Path(__file__).resolve().parents[2]
    for relative, expected in data['preserved_module_sha256'].items():
        if hashlib.sha256((repo/relative).read_bytes()).hexdigest() != expected:
            raise RuntimeError('Joint S08 dependency changed: '+relative)
    if (data['schema'] != VERSION or data['source_pixels_used_for_production']
            or data['world_follows_camera'] or data['car_root_scale_or_mesh_changed']
            or data['source_uncertainty_relaxed']
            or data['lens_mm'] != LENS_MM or data['sensor_height_mm'] != SENSOR_HEIGHT_MM
            or tuple(data['rear_center_car_m']) != CONTEXT.S08_REAR_CENTER
            or tuple(map(tuple, data['front_centers_car_m'])) != CONTEXT.S08_FRONT_CENTERS
            or data['road_yaw_rad'] != ROAD_YAW or data['road_lateral_m'] != ROAD_LATERAL_M):
        raise RuntimeError('Joint S08 lost its metric/static-world contract')
    old = BASE.sunset_road_state(AUTHORING_FRAME)
    offset = next(value for frame,value in data['camera_offset_keys'] if frame == AUTHORING_FRAME)
    if (tuple(data['car_anchor_position_m']) != old[0] or data['car_anchor_yaw_rad'] != old[1]
            or data['wheel_spin_at_anchor_rad'] != old[2]
            or tuple(a+b for a,b in zip(data['car_anchor_position_m'],offset[:3])) != old[4]
            or offset[3:] != list(BASE.CAMERA_KEYS[2][1][3:])):
        raise RuntimeError('F166 root/camera authoring anchor changed')
    return data


def _finite_frame(frame):
    frame = float(frame)
    if not math.isfinite(frame) or not 142.825 <= frame <= 185.175:
        raise ValueError('Joint S08 requires its declared transition/shutter scope')
    return frame


def _rotate(point, yaw):
    c,s = math.cos(yaw),math.sin(yaw)
    return (c*point[0]-s*point[1],s*point[0]+c*point[1],point[2])


def _derivative(keys, frame):
    h = [b[0]-a[0] for a,b in zip(keys,keys[1:])]
    delta = [(b[1]-a[1])/dt for a,b,dt in zip(keys,keys[1:],h)]
    slopes = [delta[0]]
    for i in range(1,len(keys)-1):
        if delta[i-1]*delta[i] <= 0:
            slopes.append(0.)
        else:
            w1,w2 = 2*h[i]+h[i-1],h[i]+2*h[i-1]
            slopes.append((w1+w2)/(w1/delta[i-1]+w2/delta[i]))
    slopes.append(delta[-1])
    index = next((i for i,(a,b) in enumerate(zip(keys,keys[1:]))
                  if a[0] <= frame <= b[0]), None)
    if index is None:
        raise ValueError('Uncovered joint S08 derivative frame')
    i = index; a,b = keys[i],keys[i+1]; t = (frame-a[0])/h[i]
    return ((6*t*t-6*t)*a[1] + (3*t*t-4*t+1)*h[i]*slopes[i]
            + (-6*t*t+6*t)*b[1] + (3*t*t-2*t)*h[i]*slopes[i+1])/h[i]


@lru_cache(maxsize=256)
def _physical_state(frame):
    frame = _finite_frame(frame); data = load_profile(); keys = data['yaw_keys']
    yaw = CONTEXT._sample(keys,frame)
    start,stop = sorted((frame,AUTHORING_FRAME)); sign = 1. if frame >= AUTHORING_FRAME else -1.
    cuts = [start]+[f for f,_ in keys if start < f < stop]+[stop]
    displacement = [0.,0.]
    for left,right in zip(cuts,cuts[1:]):
        half,mid = (right-left)/2.,(right+left)/2.
        for node,weight in _GAUSS:
            for side in (-1.,1.):
                sample = mid+half*side*node
                angle = CONTEXT._sample(keys,sample)
                speed = data['rear_speed_at_anchor_m_s']+data['rear_acceleration_m_s2']*(sample-AUTHORING_FRAME)/24.
                distance = sign*half*weight*speed/24.
                displacement[0] += distance*math.sin(angle)
                displacement[1] -= distance*math.cos(angle)
    rear = data['rear_center_car_m']
    anchor_offset = _rotate(rear,data['car_anchor_yaw_rad'])
    offset = _rotate(rear,yaw)
    position = tuple(data['car_anchor_position_m'][i]+anchor_offset[i]-offset[i]
                     +(displacement[i] if i < 2 else 0.) for i in range(3))
    seconds = (frame-AUTHORING_FRAME)/24.
    speed = data['rear_speed_at_anchor_m_s']+data['rear_acceleration_m_s2']*seconds
    distance = data['rear_speed_at_anchor_m_s']*seconds+.5*data['rear_acceleration_m_s2']*seconds*seconds
    rate = _derivative(keys,frame)*24.
    if speed <= 0:
        raise RuntimeError('Joint S08 lost forward travel')
    angles = tuple(math.atan2(-rate*(point[1]-rear[1]),speed-rate*(point[0]-rear[0]))
                   for point in data['front_centers_car_m'])
    spin = data['wheel_spin_at_anchor_rad']+distance/data['wheel_radius_m']
    return position,yaw,spin,sum(angles)/2.,speed,rate,distance,angles


def physical_wheel_state(frame):
    position,yaw,spin,steer,speed,rate,distance,angles = _physical_state(float(frame))
    return {'front_steer_radians':angles,'mean_steer_radians':steer,
            'rear_speed_m_per_s':speed,'yaw_rate_rad_per_s':rate,
            'rear_path_curvature_per_m':rate/speed,
            'rear_distance_from_F166_m':distance,'wheel_spin_radians':spin,
            'wheel_phase_retained_at_F166':True,
            'wheelbase_m':sum(CONTEXT.S08_REAR_CENTER[1]-p[1] for p in CONTEXT.S08_FRONT_CENTERS)/2.}


def sunset_road_state(frame, camera_drift=True):
    frame = _finite_frame(frame); data = load_profile()
    position,yaw,spin,steer,*_ = _physical_state(frame)
    values = [CONTEXT._sample([(f,value[i]) for f,value in data['camera_offset_keys']],frame)
              for i in range(6)]
    x,y,z,heading,pitch,roll = values
    if not camera_drift:
        heading,pitch,roll = next(v[3:] for f,v in data['camera_offset_keys'] if f == AUTHORING_FRAME)
    location = tuple(a+b for a,b in zip(position,(x,y,z)))
    forward = (math.cos(pitch)*math.cos(heading),math.cos(pitch)*math.sin(heading),math.sin(pitch))
    target = tuple(a+8.*b for a,b in zip(location,forward))
    return position,yaw,spin,steer,location,target,roll


def camera_basis(frame=AUTHORING_FRAME, camera_drift=True):
    *_,location,target,roll = sunset_road_state(frame,camera_drift)
    forward = BASE._unit(tuple(b-a for a,b in zip(location,target)))
    right = BASE._unit(BASE._cross(forward,(0.,0.,1.))); up = BASE._cross(right,forward)
    c,s = math.cos(roll),math.sin(roll)
    return location,forward,tuple(r*c+u*s for r,u in zip(right,up)),tuple(u*c-r*s for r,u in zip(right,up))


def project_world(point, frame=AUTHORING_FRAME, camera_drift=True):
    location,forward,right,up = camera_basis(frame,camera_drift)
    delta = tuple(a-b for a,b in zip(point,location)); depth = BASE._dot(delta,forward)
    if depth <= 1e-9:
        raise ValueError('S08 point is behind the joint camera')
    focal = 1920.*LENS_MM/SENSOR_HEIGHT_MM
    return 540.+focal*BASE._dot(delta,right)/depth,960.-focal*BASE._dot(delta,up)/depth


# These authoring operations are exact because F166 and the road frame stay
# unchanged. Keeping the existing world builder on BASE is also supported.
road_to_world = BASE.road_to_world
world_to_road = BASE.world_to_road
world_root_pose = BASE.world_root_pose
pixel_at_height = BASE.pixel_at_height


def calibration_receipt():
    data = load_profile()
    return {'schema':VERSION,'status':data['status'],
            'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'profile_sha256':DATA_SHA256,'lens_mm':LENS_MM,'sensor_height_mm':SENSOR_HEIGHT_MM,
            'camera_keys':data['camera_offset_keys'],'yaw_keys':data['yaw_keys'],
            'rear_speed_at_F166_m_s':data['rear_speed_at_anchor_m_s'],
            'rear_acceleration_m_s2':data['rear_acceleration_m_s2'],
            'car_positions_from_one_integrated_no_slip_rear_path':True,
            'F166_root_pose_camera_and_wheel_spin_phase_preserved':True,
            'front_steer_recomputed_from_same_new_path':True,
            'fixed_world_F166_authoring_preserved':True,'world_follows_camera':False,
            'car_metric_geometry_contact_scale_preserved':True,
            'unchanged_bank_profile_sha256':data['preserved_module_sha256']['car_references/video01/data/sunset_left_bank_r13.json'],
            'required_native_canaries':data['required_native_canaries'],
            'required_contiguous_motion_scope':data['required_contiguous_motion_scope'],
            'source_uncertainty_relaxed':False,'reference_raster_or_AI_used':False,
            'visual_pass':False,'motion_pass':False,'limits':data['limits']}
