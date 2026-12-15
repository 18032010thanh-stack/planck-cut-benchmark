"""Continuous S23 car/camera reconstruction from source pixel observations.

This is a native-image candidate. A smooth, grounded world path and a low-order
camera replace inconsistent independently fitted rigid snapshots. No reference
image is read by the renderer; source measurements are numeric observations.
All positions are metres, time is the absolute zero-based 24 FPS source clock.
"""
from functools import lru_cache
import math

VERSION = 'V01_S23_R15_COHERENT_SOURCE_REGISTRATION_CANDIDATE'
from .departure_source_registration_r15 import correction as _registration_correction, RECORD_SHA256 as SOURCE_REGISTRATION_R15_SHA256, VEHICLE_TRANSLATION_SHARE
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
E46_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
START_FRAME = 500
END_FRAME = 533
FPS = 24
DURATION_SECONDS = (END_FRAME-START_FRAME)/FPS
INITIAL_TRAVEL_METRES = 0.7963064981154147
INHERITED_SPIN_REFERENCE_RADIUS_METRES = .3208
PATH_CONTROL_POINTS = ((-0.3391181894328405, -0.72),
 (-0.9297056012442233, -2.0644781359977933),
 (0.3763747918094953, -2.6976273606415955),
 (0.49235507267941897, -13.000026145983872),
 (-9.318438611470752, -10.675540776831307),
 (-5.999016830658804, -15.924022985254577),
 (-5.70047931423488, -19.824446219252284),
 (-3.4085340755443068, -24.084957159493168))
YAW_CONTROL_POINTS = (-0.07370755902800194,
 -0.28583001794566965,
 0.3123153802777497,
 -3.113288459417903,
 -0.24510359765696849,
 0.4225836984687852,
 0.12781861582402612,
 0.643321390320363)
CAMERA_PARAMETERS = (2.1013221794366466,
 5.269759696653008,
 2.378233900254792,
 -0.009557277244759611,
 45.265356251891525,
 0.05113284863912821,
 0.0322810494736618,
 -0.0420808750744349,
 -0.2345233835491538,
 -0.001482909418630261,
 0.1373981837330247)
FIT_RECORD_SHA256 = '79a3bcde0a51ba5f531857d652bc9373aaffdd2ac5ccd67a4693cdeb71a9cc49'
BASELINE_R13_FROZEN_DENSE_BOUNDS = {'sampling_step_frame': 0.001,
 'speed_m_per_s_peak': {'value': 24.6291460048441, 'frame_zero_based': 533.0},
 'acceleration_m_per_s2_peak': {'value': 45.00461794501742, 'frame_zero_based': 505.079},
 'tangential_acceleration_m_per_s2_min_max': [-31.413234266799304, 43.697800505695284],
 'normal_acceleration_m_per_s2_min_max': [-29.003915365316082, 44.50450315441073],
 'body_longitudinal_acceleration_m_per_s2_min_max': [-18.861978928141298, 44.87757590429418],
 'body_lateral_acceleration_m_per_s2_min_max': [-19.845482622621823, 44.67141171292269],
 'yaw_rate_abs_rad_per_s_peak': {'value': 2.7876469402177686, 'frame_zero_based': 521.46},
 'yaw_acceleration_abs_rad_per_s2_peak': {'value': 17.999999999960878, 'frame_zero_based': 533.0},
 'conservative_contact_patch_world_x_m_min_max': [-6.724249014236287, 0.7392330270986447],
 'patch_right_edge_clearance_to_curb_x1_05_m': 0.31076697290135535,
 'ground_z_m': 0.0,
 'contact_test_scope': 'Planar X footprint only; native ray/support and tire geometry still required',
 'wheel_no_slip_pass': False,
 'ordinary_road_physics_pass': False,
 'production_motion_pass': False,
 'production_visual_pass': False}


def _parameter(frame):
    frame = float(frame)
    if not START_FRAME <= frame <= END_FRAME:
        raise ValueError('R13 departure is scoped to source F500--533')
    return (frame-START_FRAME)/(END_FRAME-START_FRAME)


def _bezier(values, u):
    values = list(values)
    while len(values)>1:
        values = [(1-u)*a+u*b for a,b in zip(values,values[1:])]
    return values[0]


def _derivative_controls(values):
    n = len(values)-1
    return tuple(n*(b-a)for a,b in zip(values,values[1:]))


def _path(u, derivative=0):
    out=[]
    for dimension in (0,1):
        values=tuple(p[dimension]for p in PATH_CONTROL_POINTS)
        for _ in range(derivative):
            values=_derivative_controls(values)
        out.append(_bezier(values,u)/DURATION_SECONDS**derivative)
    correction=_registration_correction(START_FRAME+u*(END_FRAME-START_FRAME),derivative)
    return tuple(v+VEHICLE_TRANSLATION_SHARE*correction[i]for i,v in enumerate(out))


def _yaw(u, derivative=0):
    values=YAW_CONTROL_POINTS
    for _ in range(derivative):
        values=_derivative_controls(values)
    return (_bezier(values,u)/DURATION_SECONDS**derivative
            +_registration_correction(START_FRAME+u*(END_FRAME-START_FRAME),derivative)[2])


_GAUSS_X=(-.9602898564975363,-.7966664774136267,-.5255324099163290,-.1834346424956498,
           .1834346424956498,.5255324099163290,.7966664774136267,.9602898564975363)
_GAUSS_W=(.1012285362903763,.2223810344533745,.3137066458778873,.3626837833783620,
           .3626837833783620,.3137066458778873,.2223810344533745,.1012285362903763)
_ARC_SEGMENTS=256


def _integral(a,b):
    if b<=a:
        return 0.
    centre=(a+b)/2;half=(b-a)/2
    return half*DURATION_SECONDS*sum(w*math.hypot(*_path(centre+half*x,1))
                                    for x,w in zip(_GAUSS_X,_GAUSS_W))


@lru_cache(maxsize=1)
def _arc_prefix():
    values=[0.]
    for i in range(_ARC_SEGMENTS):
        values.append(values[-1]+_integral(i/_ARC_SEGMENTS,(i+1)/_ARC_SEGMENTS))
    return tuple(values)


def path_distance_metres(frame):
    """True path integral with immutable absolute-time quadrature segments.

    Later frame requests append no alternative resampling of older motion.
    The one final partial quadrature interval depends only on this timestamp.
    """
    u=_parameter(frame);index=min(_ARC_SEGMENTS,int(u*_ARC_SEGMENTS))
    total=_arc_prefix()[index]
    if index<_ARC_SEGMENTS:
        total+=_integral(index/_ARC_SEGMENTS,u)
    return total


def vehicle_state(frame):
    _parameter(frame)
    state=kinematic_state(frame)
    travelled=INITIAL_TRAVEL_METRES+path_distance_metres(frame)
    return {**state,'schema':VERSION,'distance_m':travelled,
            'wheel_spin':travelled/INHERITED_SPIN_REFERENCE_RADIUS_METRES,
            'spin_basis':'root-arc construction fallback; apply per-wheel hub-tangent motion after build',
            'intentional_drift':True,'wheel_no_slip_pass':False,'ordinary_road_physics_pass':False,'ground_z_m':0.,
            'motion_model':'one C2 world path; independent smooth body yaw; same-clock camera and arc integral',
            'scope_status':'CANDIDATE_REQUIRES_NATIVE_IMAGE_AND_CONTIGUOUS_MOTION_QA',
            'motion_pass':False,'visual_pass':False}


def pose_at_frame(frame):
    u=_parameter(frame);position=_path(u)
    return (position[0],position[1],0.),_yaw(u),INITIAL_TRAVEL_METRES+path_distance_metres(frame)


def pose_at_phase(phase):
    """Same world path for S22 pre-roll and S23 history consumers.

    Phase zero is F500. Negative phases must follow the actual C2 launch;
    holding them at F500 incorrectly deposits older smoke at a future pose.
    The historical endpoint-clamp contract remains bounded by F475--533.
    """
    phase=float(phase)
    if not math.isfinite(phase):
        raise ValueError('Departure history phase must be finite')
    frame=max(LAUNCH_START_FRAME,min(END_FRAME,
              START_FRAME+(END_FRAME-START_FRAME)*phase))
    if frame<START_FRAME:
        state=launch_state(frame)
        return state['location'],state['yaw'],state['distance_m']
    return pose_at_frame(frame)


def camera_basis(frame):
    _parameter(frame);c=CAMERA_PARAMETERS;d=(float(frame)-515.)/33.
    yaw=math.atan2(-17.45,-6.85)+c[10]+c[5]*d
    pitch=math.atan2(-1.2,math.hypot(6.85,17.45))+c[3]+c[6]*d
    forward=(math.cos(pitch)*math.cos(yaw),math.cos(pitch)*math.sin(yaw),math.sin(pitch))
    right=(math.sin(yaw),-math.cos(yaw),0.)
    up=(-math.sin(pitch)*math.cos(yaw),-math.sin(pitch)*math.sin(yaw),math.cos(pitch))
    return right,up,forward


def camera_pose(frame):
    _parameter(frame);c=CAMERA_PARAMETERS;d=(float(frame)-515.)/33.
    correction=_registration_correction(frame)
    camera_offset=tuple(-(1.-VEHICLE_TRANSLATION_SHARE)*correction[i] if i<2 else 0. for i in range(3))
    location=(c[0]+c[7]*d+camera_offset[0],c[1]+c[8]*d+camera_offset[1],c[2]);forward=camera_basis(frame)[2]
    return {'location':location,'target':tuple(location[i]+10*forward[i]for i in range(3)),
            'lens':c[4]*(1+c[9]*d),'roll':0.,'shift_y':0.,'focus':None,
            'sensor_fit':'VERTICAL','sensor_height_mm':36.,
            'diagnostics':{'schema':VERSION,'frame_zero_based':float(frame),
                'fixed_height':True,'linear_camera_translation':False,'camera_offset_world_m':camera_offset,
                'camera_translation_model':'base linear plus compactC2source registration',
                'source_observation_fit_record_sha256':FIT_RECORD_SHA256,
                'source_vehicle_registration_r15_sha256':SOURCE_REGISTRATION_R15_SHA256,
                'camera_not_recovered_author_values':True,
                'status':'JOINT_CAMERA_PATH_CANDIDATE_NOT_VISUAL_PASS'}}


def project_world(frame,point):
    camera=camera_pose(frame);axes=camera_basis(frame)
    q=tuple(float(point[i])-camera['location'][i]for i in range(3))
    x,y,z=(sum(a*b for a,b in zip(q,axis))for axis in axes)
    if z<=0:
        raise ValueError('S23 projection witness lies behind camera')
    focal=1920*camera['lens']/36
    return 540+focal*x/z,960-focal*y/z,z


def pixel_ray(frame,pixel):
    camera=camera_pose(frame);right,up,forward=camera_basis(frame);f=1920*camera['lens']/36
    x,y=(float(pixel[0])-540)/f,(960-float(pixel[1]))/f
    return camera['location'],tuple(forward[i]+right[i]*x+up[i]*y for i in range(3))


# Source F490--494 is stationary; first visible translation is F495. A hard
# camera cut at F500 is observed, so no camera interpolation crosses that cut.
LAUNCH_START_FRAME = 475.
LAUNCH_ONSET_FRAME = 494.
LAUNCH_END_FRAME = 500.
LAUNCH_DURATION_SECONDS = (LAUNCH_END_FRAME-LAUNCH_ONSET_FRAME)/FPS
LAUNCH_POSITION_CONTROL_POINTS = ((0.0, 0.0),
 (0.0, 0.0),
 (0.0, 0.0),
 (0.0, 0.0),
 (-0.061659368448036794, -0.1489621644624554),
 (-0.061659368448036794, -0.2075838543031498),
 (-0.23173866001258908, -0.475549429818583),
 (-0.3391181894328405, -0.72))
LAUNCH_YAW_CONTROL_POINTS = (0.0, 0.0, 0.0, 0.0, 0.0, 0.03021359486407845, -0.03513983922478963, -0.07370755902800194)
LAUNCH_CAMERA_LOCATION = (1.846161,-.139956,1.509239)
LAUNCH_CAMERA_TARGET = (-1.145080,.089120,1.055866)
LAUNCH_CAMERA_LENS_MM = 20.279802
LAUNCH_CAMERA_SHIFT_Y = -.09197365


def _launch_parameter(frame):
    if isinstance(frame,bool):
        raise ValueError('Launch frame must be a number, not bool')
    frame=float(frame)
    if not math.isfinite(frame) or not LAUNCH_START_FRAME<=frame<=LAUNCH_END_FRAME:
        raise ValueError('R13 launch is scoped to F475--500')
    return max(0.,(frame-LAUNCH_ONSET_FRAME)/(LAUNCH_END_FRAME-LAUNCH_ONSET_FRAME))


def _launch_path(u,derivative=0):
    out=[]
    for dimension in (0,1):
        values=tuple(p[dimension]for p in LAUNCH_POSITION_CONTROL_POINTS)
        for _ in range(derivative):values=_derivative_controls(values)
        out.append(_bezier(values,u)/LAUNCH_DURATION_SECONDS**derivative)
    return tuple(out)


def _launch_yaw(u,derivative=0):
    values=LAUNCH_YAW_CONTROL_POINTS
    for _ in range(derivative):values=_derivative_controls(values)
    return _bezier(values,u)/LAUNCH_DURATION_SECONDS**derivative


def kinematic_state(frame):
    """Cheap derivative API for integrating individual hub paths, F475--533."""
    frame=float(frame)
    if frame<500.:
        u=_launch_parameter(frame)
        position=_launch_path(u);velocity=_launch_path(u,1);acceleration=_launch_path(u,2)
        yaw=_launch_yaw(u);yaw_rate=_launch_yaw(u,1);yaw_acceleration=_launch_yaw(u,2)
    else:
        u=_parameter(frame)
        position=_path(u);velocity=_path(u,1);acceleration=_path(u,2)
        yaw=_yaw(u);yaw_rate=_yaw(u,1);yaw_acceleration=_yaw(u,2)
    cs,sn=math.cos(yaw),math.sin(yaw)
    local_x=velocity[0]*cs+velocity[1]*sn
    local_y=-velocity[0]*sn+velocity[1]*cs
    front_axle_y=(-1.4547739028930664-1.4835588932037354)/2
    front_lateral=local_x-yaw_rate*front_axle_y
    steering=max(-.55,min(.55,math.atan2(front_lateral,-local_y))) if math.hypot(*velocity)>1e-10 else 0.
    if frame<496.:
        blend=max(0.,min(1.,(frame-LAUNCH_ONSET_FRAME)/2.))
        steering*=blend**3*(10-15*blend+6*blend*blend)
    return {'frame_zero_based':frame,'location':(position[0],position[1],0.),'yaw':yaw,
            'velocity_world_m_per_s':(velocity[0],velocity[1],0.),
            'acceleration_world_m_per_s2':(acceleration[0],acceleration[1],0.),
            'speed_m_per_s':math.hypot(*velocity),'acceleration_m_per_s2':math.hypot(*acceleration),
            'yaw_rate_rad_per_s':yaw_rate,'yaw_acceleration_rad_per_s2':yaw_acceleration,'steer':steering}


def _launch_arc_interval(a,b):
    if b<=a:return 0.
    centre=(a+b)/2;half=(b-a)/2
    return half*LAUNCH_DURATION_SECONDS*sum(w*math.hypot(*_launch_path(centre+half*x,1))
                                           for x,w in zip(_GAUSS_X,_GAUSS_W))


@lru_cache(maxsize=1)
def _launch_arc_prefix():
    values=[0.]
    for i in range(64):values.append(values[-1]+_launch_arc_interval(i/64,(i+1)/64))
    return tuple(values)


def launch_distance_metres(frame):
    u=_launch_parameter(frame);i=min(64,int(u*64));total=_launch_arc_prefix()[i]
    return total+(_launch_arc_interval(i/64,u) if i<64 else 0.)


def launch_camera_pose(frame):
    _launch_parameter(frame)
    if float(frame)==500.:
        return {**camera_pose(frame),'source_hard_cut_at_500':True}
    return {'location':LAUNCH_CAMERA_LOCATION,'target':LAUNCH_CAMERA_TARGET,
            'lens':LAUNCH_CAMERA_LENS_MM,'roll':0.,'shift_y':LAUNCH_CAMERA_SHIFT_Y,
            'focus':None,'sensor_fit':'VERTICAL','sensor_height_mm':36.,
            'source_hard_cut_at_500':True,'camera_static_through_499':True,
            'status':'SOURCE_ONSET_CANDIDATE_REQUIRES_NATIVE_CUT_WINDOW_QA'}


def launch_state(frame):
    """Grounded C2 source-onset bridge, plus the correct S22 camera context.

    F475--494 is stationary. F494--500 matches S23 p/v/a and yaw/yaw-rate/
    yaw-acceleration exactly. The camera cuts at F500 as in the source.
    """
    _launch_parameter(frame);state=kinematic_state(frame);distance=launch_distance_metres(frame)
    return {**state,'schema':VERSION,'distance_m':distance,
            'wheel_spin':distance/INHERITED_SPIN_REFERENCE_RADIUS_METRES,
            'camera':launch_camera_pose(frame),'source_first_moving_frame':495,
            'stationary_through_frame':494,'ground_z_m':0.,
            'spin_basis':'root-arc construction fallback; apply per-wheel hub-tangent motion after build',
            'position_C2_at_494_and_500':True,'yaw_C2_at_494_and_500':True,
            'camera_C2_across_cut':False,'source_camera_cut':True,
            'no_reverse_translation_basis':'Every XY derivative Bezier control is nonpositive; nose-forward Y is monotone',
            'ordinary_road_physics_pass':False,'wheel_no_slip_pass':False,
            'visual_pass':False,'motion_pass':False}


# Recomputed current-path bounds; the retained R13 baseline is named separately.
FROZEN_DENSE_BOUNDS = {'sampling_step_frame': 0.001, 'speed_m_per_s_peak': {'value': 24.62914600393292, 'frame_zero_based': 532.9999999992197}, 'acceleration_m_per_s2_peak': {'value': 160.73029026397512, 'frame_zero_based': 501.3139999999689}, 'yaw_rate_abs_rad_per_s_peak': {'value': 3.2488578116939326, 'frame_zero_based': 509.29699999978016}, 'yaw_acceleration_abs_rad_per_s2_peak': {'value': 155.6881876234343, 'frame_zero_based': 502.14199999994935}, 'delta_xyz_min_max': [[-1.1102230246251565e-16, 0.41985159490760915], [0.0, 0.5130473333871166], [-0.01060680498614149, 0.08394987220388382]], 'ground_z_m': 0.0, 'wheel_no_slip_pass': False, 'ordinary_road_physics_pass': False, 'production_motion_pass': False, 'production_visual_pass': False}
