"""Inactive R15 scene candidate,500..533 only; no production caller.

Plain Python evaluator for the one frozen changed-contour solve. All frames
share the same C2 hero curve, camera model and constant-velocity traffic.
Outside this interval fail explicitly: no pre500 clamp, hidden clock shift,
road substitution or interpolation of independently fitted frame poses.
"""
from __future__ import annotations
from functools import lru_cache
from pathlib import Path
import bisect
import hashlib
import json
import math

from . import widebody_rear_derivative_r13 as WIDE

VERSION='V01_R15_CONTOUR_COMMON_CLOCK_NATIVE_DIAGNOSTIC_01'
CANDIDATE_FILE='car_references/qa/departure_r13/CONTOUR_SCENE_CANDIDATE_R15.json'
CANDIDATE_SHA256='f35ce07f42472812fbb5bb3c5521b76f0a13871b14094727daebe355dfdfca57'
PIVOT_CONTRACT_SHA256='1015207f7574604ce77a53c8d2c13b570017bbe7882163a36d4a97a528144a5e'
THETA=math.atan2(-17.45,-6.85)
BASE_PITCH=math.atan2(-1.2,math.hypot(6.85,17.45))
FRAME_START=500.
FRAME_END=533.
DURATION_S=33/24

@lru_cache(maxsize=1)
def candidate_data():
    path=Path(__file__).resolve().parents[2]/CANDIDATE_FILE
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=CANDIDATE_SHA256:
        raise RuntimeError('Frozen R15 candidate payload does not match evaluator')
    data=json.loads(raw)
    if (data.get('schema')!='V01_R15_LOADABLE_SCENE_CANDIDATE_01'
        or data.get('pivot_contract_sha256')!=PIVOT_CONTRACT_SHA256
        or WIDE.pivot_contract_sha256()!=PIVOT_CONTRACT_SHA256
        or data.get('active_in_production')is not False):
        raise RuntimeError('R15 candidate scope/pivot provenance changed')
    return data

def _frame(value):
    if isinstance(value,bool):raise ValueError('Frame must be finite numeric')
    value=float(value)
    if not math.isfinite(value)or not FRAME_START<=value<=FRAME_END:
        raise ValueError('R15 candidate is explicitly scoped500..533; S22 bridge is not implemented')
    return value

def _evaluate(knots,points,degree,u):
    n=len(points)-1
    k=n if u>=knots[n+1]else max(degree,min(n,bisect.bisect_right(knots,u)-1))
    d=[list(points[k-degree+j])for j in range(degree+1)]
    for r in range(1,degree+1):
        for j in range(degree,r-1,-1):
            i=j+k-degree;den=knots[j+1+k-r]-knots[i]
            alpha=0. if den==0. else(u-knots[i])/den
            d[j]=[(1-alpha)*a+alpha*b for a,b in zip(d[j-1],d[j])]
    return tuple(d[degree])

def _curve(points,u,derivative=0):
    knots=list(candidate_data()['knots_normalized']);degree=3
    p=[tuple(x)for x in points]
    for _ in range(derivative):
        p=[tuple(degree*(b-a)/(knots[i+degree+1]-knots[i+1])for a,b in zip(p[i],p[i+1]))for i in range(len(p)-1)]
        knots=knots[1:-1];degree-=1
    return tuple(x/DURATION_S**derivative for x in _evaluate(knots,p,degree,u))

def _rotate(point,yaw):
    c,s=math.cos(yaw),math.sin(yaw);x,y,z=point
    return(c*x-s*y,s*x+c*y,z)

def vehicle_state(frame):
    frame=_frame(frame);u=(frame-500)/33;d=candidate_data()
    xy=d['hero_xy_control_points_m'];yc=[(v,)for v in d['hero_yaw_control_points_rad']]
    pos=(*_curve(xy,u),0.);vel=(*_curve(xy,u,1),0.);acc=(*_curve(xy,u,2),0.)
    yaw=_curve(yc,u)[0];rate=_curve(yc,u,1)[0];angular_acc=_curve(yc,u,2)[0]
    return {'schema':VERSION,'frame_zero_based':frame,'location':pos,'yaw':yaw,
        'velocity_world_m_per_s':vel,'acceleration_world_m_per_s2':acc,
        'speed_m_per_s':math.hypot(*vel[:2]),'acceleration_m_per_s2':math.hypot(*acc[:2]),
        'yaw_rate_rad_per_s':rate,'yaw_acceleration_rad_per_s2':angular_acc,
        'ground_z_m':0.,'motion_model':'one cubic C2 world spline and one cubic C2 body-yaw spline',
        'scope_frames':[500,533],'S22_bridge_implemented':False,
        'camera_only_activation_allowed':False,'ordinary_road_physics_pass':False,
        'wheel_no_slip_pass':False,'motion_pass':False,'visual_pass':False,
        'joint_fit_source_sha256':d['single_solve_result_sha256']}

def camera_state(frame):
    frame=_frame(frame);c=candidate_data()['camera_parameters'];t=(frame-515)/33
    loc=(c[0]+t*c[7],c[1]+t*c[8],c[2]);yaw=THETA+c[9]+c[5]*t;pitch=BASE_PITCH+c[3]+c[6]*t
    forward=(math.cos(pitch)*math.cos(yaw),math.cos(pitch)*math.sin(yaw),math.sin(pitch))
    target=tuple(a+10*b for a,b in zip(loc,forward))
    return {'location':loc,'target':target,'lens':c[4],'roll':0.,'shift_y':0.,'focus':None,
        'sensor_fit':'VERTICAL','sensor_height_mm':36.,'diagnostics':{'schema':VERSION,
        'candidate_sha256':CANDIDATE_SHA256,'camera_not_recovered_author_values':True,'visual_pass':False}}

def traffic_state(kind,frame):
    frame=_frame(frame);d=candidate_data()
    if kind not in('van','yaris'):raise ValueError('Unknown candidate traffic asset')
    x,y,speed,yaw=d['traffic_parameters'][kind];vel=(speed*math.sin(yaw),-speed*math.cos(yaw),0.);t=(frame-515)/24
    return {'schema':VERSION,'frame_zero_based':frame,'kind':kind,
        'location_m':(x+t*vel[0],y+t*vel[1],0.),'yaw_radians':yaw,
        'velocity_world_m_per_s':vel,'speed_m_per_s':speed,
        'acceleration_world_m_per_s2':(0.,0.,0.),'yaw_rate_rad_per_s':0.,
        'asset_scale':d['traffic_fixed_scale'][kind],'common_clock_origin_frame':515,
        'same_world_clock_as_hero':True,'source_fit_scope':[500,533],
        'pre500_source_presence_verified':False,'motion_pass':False,'visual_pass':False}

def wheel_instant_state(frame,name):
    s=vehicle_state(frame);p=WIDE.candidate_pivots().get(name)
    if p is None:raise ValueError('Unknown physical wheel')
    off=_rotate(p,s['yaw']);hub=tuple(a+b for a,b in zip(s['location'],off))
    vrot=_rotate((-p[1]*s['yaw_rate_rad_per_s'],p[0]*s['yaw_rate_rad_per_s'],0.),s['yaw'])
    velocity=tuple(a+b for a,b in zip(s['velocity_world_m_per_s'],vrot));local=_rotate(velocity,-s['yaw'])
    steer=max(-.6,min(.6,math.atan2(local[0],-local[1])))if name.startswith('front')else 0.
    theta=s['yaw']+steer;roll=(math.sin(theta),-math.cos(theta),0.);across=(math.cos(theta),math.sin(theta),0.)
    longitudinal=sum(a*b for a,b in zip(velocity,roll));lateral=sum(a*b for a,b in zip(velocity,across))
    return {'hub_world_m':hub,'hub_velocity_world_m_per_s':velocity,'steer_rad':steer,
        'rolling_axis_world':roll,'longitudinal_m_per_s':longitudinal,'lateral_m_per_s':lateral,
        'slip_angle_rad':math.atan2(lateral,longitudinal),'wheel_no_slip_pass':False,
        'native_candidate_pivot_m':p,'ground_contact_m':(*hub[:2],0.)}

def wheel_distance_from500(frame,name):
    """Signed wheel-tangent integral over the same path, including rear offset.

    Distance is relative to500 only. A native caller must bind the initial
    phase explicitly and separately solve/validate pre500 continuity.
    """
    frame=_frame(frame);d=candidate_data();nodes=d['integration_gauss_nodes'];weights=d['integration_gauss_weights']
    breaks=[500.]+[500+33*u for u in(.2,.4,.6,.8)if 500+33*u<frame]+[frame]
    result=0.
    for a,b in zip(breaks,breaks[1:]):
        centre=(a+b)/2;half=(b-a)/2
        result+=half/24*sum(w*wheel_instant_state(centre+half*x,name)['longitudinal_m_per_s']for x,w in zip(nodes,weights))
    return result

def wheel_motion_state(frame):
    frame=_frame(frame);states={}
    for name,p in WIDE.candidate_pivots().items():
        s=wheel_instant_state(frame,name);distance=wheel_distance_from500(frame,name)
        s.update(distance_from500_m=distance,spin_from500_rad=distance/p[2],
            reference_radius_m=p[2],phase_origin_frame=500,phase_before500_implemented=False)
        states[name]=s
    return {'schema':VERSION,'wheels':states,'pivot_contract_sha256':PIVOT_CONTRACT_SHA256,
        'basis':'Integral of actual widened hub velocity projected onto that wheel rolling axis',
        'all_wheels_share_hero_world_path':True,'rear_widening_included_in_hub_velocity':True,
        'lateral_drift_excluded_from_roll':True,'wheel_no_slip_pass':False,'motion_pass':False}

def derivative_joint_contract():
    d=candidate_data()
    return {'schema':'V01_R13_REAR_TRACK_JOINT_CANDIDATE',
        'pivot_contract_sha256':PIVOT_CONTRACT_SHA256,'rear_delta_per_side_m':.12,
        'fixed_across_frames':True,'camera_and_ego_refit':True,
        'joint_fit_source_sha256':d['single_solve_result_sha256'],
        'native_diagnostic_only':True,'scope_frames':[500,533],
        'visual_pass':False,'motion_pass':False}


def vehicle_build_state(frame):
    """Construction values, followed by the guarded derivative/wheel apply.

    The phase is explicitly relative to500. This is never a substitute for
    the per-wheel native binding or a claim about pre500 continuity.
    """
    s=vehicle_state(frame);w=wheel_motion_state(frame)['wheels']
    s.update(steer=.5*(w['front_left']['steer_rad']+w['front_right']['steer_rad']),
        distance_m=.5*(w['rear_left']['distance_from500_m']+w['rear_right']['distance_from500_m']),
        wheel_spin=.5*(w['rear_left']['spin_from500_rad']+w['rear_right']['spin_from500_rad']),
        spin_basis='Construction fallback relative to500 only; apply each native widened hub tangent integral after build',
        intentional_drift=True,requires_new_native_wheel_and_contact_guard=True)
    return s

camera_pose=camera_state
