"""S22/S23 per-wheel rotation from each original hub's longitudinal motion.

The root path, angular motion and steering come from departure_trajectory_r13.
Lateral drift is reported separately and is never mislabelled as wheel roll.
No source asset radius, pivot, mesh, normal, material or ground is modified.
"""
from functools import lru_cache
import math
from . import departure_trajectory_r13 as motion

VERSION='V01_S22_S23_R13_HUB_TANGENT_ROLL_01'
WHEELS={
 'front_left':(.7402719259262085,-1.4547739028930664,.3208164572715759),
 'front_right':(-.7258506417274475,-1.4835588932037354,.3220483660697937),
 'rear_left':(.7378740310668945,1.2492440938949585,.32033199071884155),
 'rear_right':(-.740881621837616,1.249243974685669,.32033199071884155),
}
_NAMES=tuple(WHEELS)
_START=494.
_END=533.
_STEP=.125
_SEGMENTS=int((_END-_START)/_STEP)


def _frame(frame):
    if isinstance(frame,bool):raise ValueError('Wheel frame must be a number')
    frame=float(frame)
    if not math.isfinite(frame) or not 475.<=frame<=_END:
        raise ValueError('R13 wheel motion is scoped to F475--533')
    return frame


def hub_state(frame,name):
    frame=_frame(frame)
    if name not in WHEELS:raise ValueError('Unknown native wheel: '+str(name))
    state=motion.kinematic_state(frame);yaw=state['yaw'];yaw_rate=state['yaw_rate_rad_per_s']
    cs,sn=math.cos(yaw),math.sin(yaw);px,py,pz=WHEELS[name]
    rx,ry=cs*px-sn*py,sn*px+cs*py
    vx=state['velocity_world_m_per_s'][0]-yaw_rate*ry
    vy=state['velocity_world_m_per_s'][1]+yaw_rate*rx
    steer=state['steer'] if name.startswith('front') else 0.
    angle=yaw+steer
    forward=vx*math.sin(angle)-vy*math.cos(angle)
    lateral=vx*math.cos(angle)+vy*math.sin(angle)
    slip=math.atan2(lateral,forward) if math.hypot(vx,vy)>1e-10 else 0.
    return {'hub_world_m':(state['location'][0]+rx,state['location'][1]+ry,pz),
            'hub_velocity_world_m_per_s':(vx,vy,0.),'steer_rad':steer,
            'rolling_axis_world':(math.sin(angle),-math.cos(angle),0.),
            'longitudinal_m_per_s':forward,'lateral_m_per_s':lateral,
            'slip_angle_rad':slip,'wheel_no_slip_pass':False}


@lru_cache(maxsize=4096)
def _rates(frame):
    state=motion.kinematic_state(frame);yaw=state['yaw'];yr=state['yaw_rate_rad_per_s']
    cs,sn=math.cos(yaw),math.sin(yaw);vx,vy=state['velocity_world_m_per_s'][:2]
    rates=[]
    for name in _NAMES:
        px,py,_=WHEELS[name];rx,ry=cs*px-sn*py,sn*px+cs*py
        angle=yaw+(state['steer'] if name.startswith('front') else 0.)
        rates.append((vx-yr*ry)*math.sin(angle)-(vy+yr*rx)*math.cos(angle))
    return tuple(rates)


def _gauss_integral(a,b):
    if b<=a:return (0.,)*4
    centre=(a+b)/2;half=(b-a)/2;values=[0.]*4
    for x,w in zip(motion._GAUSS_X,motion._GAUSS_W):
        rates=_rates(centre+half*x)
        for i,rate in enumerate(rates):values[i]+=w*rate
    return tuple(v*half/motion.FPS for v in values)


def _integral(a,b,depth=0):
    # A clipped steering angle is continuous but has slope corners. Refine
    # quadrature inside the immutable segment, never change prior segments.
    coarse=_gauss_integral(a,b);mid=(a+b)/2
    left=_gauss_integral(a,mid);right=_gauss_integral(mid,b)
    fine=tuple(x+y for x,y in zip(left,right))
    if depth>=10 or max(abs(x-y)for x,y in zip(fine,coarse))<1e-12:
        return fine
    left=_integral(a,mid,depth+1);right=_integral(mid,b,depth+1)
    return tuple(x+y for x,y in zip(left,right))


@lru_cache(maxsize=1)
def _prefix():
    rows=[(0.,)*4]
    for i in range(_SEGMENTS):
        interval=_integral(_START+i*_STEP,_START+(i+1)*_STEP)
        rows.append(tuple(a+b for a,b in zip(rows[-1],interval)))
    return tuple(rows)


def wheel_distances(frame):
    """Signed longitudinal hub travel with immutable absolute-frame segments."""
    frame=_frame(frame)
    if frame<=_START:return dict.fromkeys(_NAMES,0.)
    index=min(_SEGMENTS,int((frame-_START)/_STEP))
    remainder=_integral(_START+index*_STEP,frame) if index<_SEGMENTS else (0.,)*4
    return dict(zip(_NAMES,(a+b for a,b in zip(_prefix()[index],remainder))))


def wheel_motion_state(frame):
    frame=_frame(frame);distances=wheel_distances(frame);rows={}
    for name in _NAMES:
        hub=hub_state(frame,name);radius=WHEELS[name][2]
        rows[name]={**hub,'distance_m':distances[name],
                    'spin_rad':distances[name]/radius,'native_reference_radius_m':radius}
    return {'revision':VERSION,'frame_zero_based':frame,'wheels':rows,
            'basis':'Integral of actual hub velocity projected onto its steered rolling axis',
            'lateral_drift_excluded_from_roll':True,'wheel_no_slip_pass':False,
            'driven_wheel_overspeed_inferred':False,'visual_pass':False,'motion_pass':False}


def apply_wheel_motion(vehicle,frame):
    """Call once after build_vehicle, before smoke/contact native diagnostics."""
    import bpy
    from mathutils import Vector
    from .vehicle import refresh_vehicle_diagnostics
    frame=_frame(frame)
    if vehicle.get('source_sha256')!=motion.E46_SHA256:
        raise RuntimeError('R13 wheel motion requires the locked original E46')
    if set(vehicle.get('wheels',{}))!=set(WHEELS):
        raise RuntimeError('R13 wheel motion requires all four native wheel assemblies')
    root=vehicle['root']
    if any(abs(float(v)-1.)>1e-8 for v in root.scale):
        raise RuntimeError('R13 wheel motion requires the native unit root scale')
    bpy.context.view_layer.update();inverse=root.matrix_world.inverted()
    report=wheel_motion_state(frame)
    for name,assembly in vehicle['wheels'].items():
        pivot=inverse@assembly['steer'].matrix_world.translation
        if (pivot-Vector(WHEELS[name])).length>1e-4:
            raise RuntimeError('R13 native wheel pivot changed: '+name)
        radius=float(assembly['radius'])
        if not .319<=radius<=.323:
            raise RuntimeError('R13 native wheel radius changed: '+name)
        row=report['wheels'][name]
        assembly['spin'].rotation_euler.x=row['distance_m']/radius
        assembly['steer'].rotation_euler.z=row['steer_rad']
        row['applied_radius_m']=radius
        row['applied_spin_rad']=row['distance_m']/radius
    refresh_vehicle_diagnostics(vehicle)
    report['geometry_and_native_pivots_preserved']=True
    return report
