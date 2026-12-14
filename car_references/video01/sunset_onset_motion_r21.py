"""One-frame analytic extension for the observed F142 transition onset.

The reviewed R14 camera/car trajectory is returned unchanged from142.825
onwards. Before that boundary, its endpoint yaw rate, acceleration and camera
offset derivatives continue for at most one frame. The rear axle still
follows its heading, and wheel phase follows the same travelled distance.
This inferred extension is a production candidate pending native sequence QA.
"""
from __future__ import annotations

import math

from . import sunset_joint_camera_r14 as retained

SCHEMA = 'V01_S08_F142_ANALYTIC_ONSET_EXTENSION_R21'
ANCHOR_FRAME = 142.825
FIRST_FRAME = 141.825
LENS_MM = retained.LENS_MM


def _frame(frame):
    value = float(frame)
    if isinstance(frame, bool) or not math.isfinite(value) or not FIRST_FRAME <= value <= 185.175:
        raise ValueError('S08 onset extension requires its explicit142..185 shutter interval')
    return value


def _state(frame):
    frame = _frame(frame)
    if frame >= ANCHOR_FRAME:
        return retained._physical_state(frame)
    data = retained.load_profile()
    position0,yaw0,spin0,_,speed0,rate0,distance0,_ = retained._physical_state(ANCHOR_FRAME)
    seconds = (frame-ANCHOR_FRAME)/24.
    acceleration = data['rear_acceleration_m_s2']
    yaw = yaw0+rate0*seconds
    speed = speed0+acceleration*seconds
    displacement = [0.,0.]
    # Fixed Gauss rule is inherited from the retained physical trajectory.
    half,mid = seconds/2.,seconds/2.
    for node,weight in retained._GAUSS:
        for side in (-1.,1.):
            t = mid+half*side*node
            heading = yaw0+rate0*t
            distance = half*weight*(speed0+acceleration*t)
            displacement[0] += distance*math.sin(heading)
            displacement[1] -= distance*math.cos(heading)
    rear = data['rear_center_car_m']
    old_offset,new_offset = retained._rotate(rear,yaw0),retained._rotate(rear,yaw)
    position = tuple(position0[i]+old_offset[i]-new_offset[i]
                     +(displacement[i] if i < 2 else 0.) for i in range(3))
    travelled = speed0*seconds+.5*acceleration*seconds*seconds
    spin = spin0+travelled/data['wheel_radius_m']
    angles = tuple(math.atan2(-rate0*(point[1]-rear[1]),speed-rate0*(point[0]-rear[0]))
                   for point in data['front_centers_car_m'])
    if speed <= 0:
        raise RuntimeError('S08 onset extension lost forward travel')
    return position,yaw,spin,sum(angles)/len(angles),speed,rate0,distance0+travelled,angles


def camera_offsets(frame):
    frame = _frame(frame)
    keys = retained.load_profile()['camera_offset_keys']
    scalar = [[(f,value[i]) for f,value in keys] for i in range(6)]
    if frame >= ANCHOR_FRAME:
        return [retained.CONTEXT._sample(values,frame) for values in scalar]
    return [values[0][1]+retained._derivative(values,ANCHOR_FRAME)*(frame-ANCHOR_FRAME)
            for values in scalar]


def sunset_road_state(frame, camera_drift=True):
    frame = _frame(frame)
    if frame >= ANCHOR_FRAME:
        return retained.sunset_road_state(frame,camera_drift=camera_drift)
    position,yaw,spin,steer,*_ = _state(frame)
    x,y,z,heading,pitch,roll = camera_offsets(frame)
    if not camera_drift:
        heading,pitch,roll = next(v[3:] for f,v in retained.load_profile()['camera_offset_keys']
                                 if f == retained.AUTHORING_FRAME)
    location = tuple(a+b for a,b in zip(position,(x,y,z)))
    forward = (math.cos(pitch)*math.cos(heading),math.cos(pitch)*math.sin(heading),math.sin(pitch))
    target = tuple(a+8.*b for a,b in zip(location,forward))
    return position,yaw,spin,steer,location,target,roll


def camera_basis(frame, camera_drift=True):
    if _frame(frame) >= ANCHOR_FRAME:
        return retained.camera_basis(frame,camera_drift=camera_drift)
    *_,location,target,roll = sunset_road_state(frame,camera_drift)
    forward = retained.BASE._unit(tuple(b-a for a,b in zip(location,target)))
    right = retained.BASE._unit(retained.BASE._cross(forward,(0.,0.,1.)))
    up = retained.BASE._cross(right,forward)
    c,s = math.cos(roll),math.sin(roll)
    return location,forward,tuple(r*c+u*s for r,u in zip(right,up)),tuple(u*c-r*s for r,u in zip(right,up))


def calibration_receipt(frame):
    return {'schema':SCHEMA,'frame':_frame(frame),
            'retained_trajectory':retained.calibration_receipt(),
            'retained_exact_from_frame':ANCHOR_FRAME,'extension_first_shutter_frame':FIRST_FRAME,
            'extension_basis':'Endpoint yaw rate, rear acceleration and camera offset first derivatives',
            'reference_pixels_used':False,'native_visual_pass':False,'motion_pass':False}
