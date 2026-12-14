"""Fixed-position42mm S23 optics hypothesis; no production path is supplied.

Only F500--533. This camera is an isolated candidate for native verification.
The associated independent rigid snapshots are QA-only: their PCHIP motion
was rejected for excessive acceleration. Do not infer physics/FX approval
from this camera or from a successful diagnostic frame.
"""
import math

VERSION='V01_R12_S23_FIXED42_CAMERA_OPTICS_DIAGNOSTIC_01'
LOCATION=(2.922841637,4.816365241,2.295037526)
LENS_MM=42.
SENSOR_HEIGHT_MM=36.
YAW_AT_F515=math.atan2(-17.45,-6.85)
PITCH_AT_F515=math.atan2(-1.2,math.hypot(6.85,17.45))+.000886997426
YAW_DRIFT=.056310371599
PITCH_DRIFT=.034168752780


def camera_basis(frame):
    if not 500<=float(frame)<=533:
        raise ValueError('S23 camera scope is F500--533 only')
    d=(float(frame)-515.)/33.
    yaw=YAW_AT_F515+YAW_DRIFT*d;pitch=PITCH_AT_F515+PITCH_DRIFT*d
    forward=(math.cos(pitch)*math.cos(yaw),math.cos(pitch)*math.sin(yaw),math.sin(pitch))
    right=(math.sin(yaw),-math.cos(yaw),0.)
    up=(-math.sin(pitch)*math.cos(yaw),-math.sin(pitch)*math.sin(yaw),math.cos(pitch))
    return right,up,forward


def camera_pose(frame):
    _,_,forward=camera_basis(frame)
    return {'location':LOCATION,'target':tuple(LOCATION[i]+10*forward[i]for i in range(3)),
            'lens':LENS_MM,'roll':0.,'shift_y':0.,'focus':None,
            'sensor_fit':'VERTICAL','sensor_height_mm':SENSOR_HEIGHT_MM,
            'diagnostics':{'schema':VERSION,'frame_zero_based':float(frame),
                'fixed_world_position':True,'fixed_focal_length':True,
                'angular_drift_radians':[YAW_DRIFT,PITCH_DRIFT],
                'camera_translation_m':0.,'motion_model_approved':False,
                'status':'OPTICS_DIAGNOSTIC_ONLY_PENDING_NATIVE','quality_pass':False}}


def pixel_ray(frame,pixel):
    right,up,forward=camera_basis(frame);f=1920*LENS_MM/SENSOR_HEIGHT_MM
    x,y=(float(pixel[0])-540)/f,(960-float(pixel[1]))/f
    return LOCATION,tuple(forward[i]+right[i]*x+up[i]*y for i in range(3))


def project_world(frame,point):
    right,up,forward=camera_basis(frame);q=tuple(float(point[i])-LOCATION[i]for i in range(3))
    x,y,z=(sum(a*b for a,b in zip(q,axis))for axis in (right,up,forward))
    if z<=0:raise ValueError('S23 witness is behind camera')
    f=1920*LENS_MM/SENSOR_HEIGHT_MM
    return 540+f*x/z,960-f*y/z,z
