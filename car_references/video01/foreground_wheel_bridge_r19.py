"""Bounded dissipative wheel bridge in the single S24 camera's world basis.

One analytic path joins the source-constrained592 position to the unchanged
606..622 route. Original tire/rim geometry and radius remain exact. Vertical
motion replays gravity on actual evaluated ground, with angular velocity
held during free flight. Initial support592 is inferred, not recovered.
This is a diagnostic contact/appearance candidate, not a crash-force solve.
"""
from __future__ import annotations
from functools import lru_cache
from pathlib import Path
import hashlib,json,math

SCHEMA='V01_S24_FOREGROUND_WHEEL_DECELERATING_BRIDGE_R19'
DECLARATION='foreground_wheel_bridge_r19_json'
DATA_PATH=Path(__file__).with_name('data')/'foreground_wheel_bridge_r19.json'
DATA_SHA256='c851842fdea060ae6e11b041c368fc7c47dfdea4614c8b80a4cf6ec8e2a2cc24'
START,JOIN,END,FPS=592.,606.,622.,24.
GRAVITY=9.81
SUBSTEPS=64
CLEARANCE=25.e-6
GEOMETRY_PIN='034e07eb5f270d9f8854467fd2dadfe2c4e749bc11565442c716db8f0a9ad1de'
BASIS_PIN='ed1ad4fb548a7f2a3274d0405e3445c77c3b97853cd7d04eedab18cacc9271cf'
LATE_PIN='c54dd6793d966708c3cb2845f4486e570d27be913502504b71063109926c00a1'
SURFACE_PIN='88e808e87a04d4e19a5d0753f2e3cec564084ead9c4202daee276b7c2443261d'
TIRE_PIN='8a9e1c7c9dec95ba7caa6e0e9324c7f86f8630b33499d6a415a1b999b5b1364b'

def _sha(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

@lru_cache(maxsize=1)
def load_profile():
    raw=DATA_PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DATA_SHA256:raise RuntimeError('Wheel bridge profile changed')
    from . import s24_camera_basis_r18 as basis,s24_metric_camera_r17 as late
    from . import foreground_wheel_contact_r16 as surface,tire_surface_r15 as tire
    for module,pin in ((basis,BASIS_PIN),(late,LATE_PIN),(surface,SURFACE_PIN),(tire,TIRE_PIN)):
        if hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()!=pin:
            raise RuntimeError('Wheel bridge lost its retained camera or late route dependency')
    data=json.loads(raw)
    if (data['schema']!=SCHEMA or data['original_radius_m']!=late.WHEEL_RADIUS_M
            or data['spin606_radians']!=late.WHEEL_SPIN_606
            or tuple(data['late606_world_xy_m'])!=late.WHEEL_XY_606
            or tuple(data['late622_world_xy_m'])!=late.WHEEL_XY_622
            or data['ordinary_activation']is not False):raise RuntimeError('Wheel bridge changed retained metric identity')
    return data

def _frame(frame):
    if isinstance(frame,bool) or not isinstance(frame,(int,float)) or not math.isfinite(frame) or not START<=frame<=END:
        raise ValueError('Wheel bridge is restricted to finite592..622 reference times')
    return float(frame)

def path_at(frame):
    frame=_frame(frame);d=load_profile()
    p=d['late606_world_xy_m'];v=[(b-a)/16. for a,b in zip(p,d['late622_world_xy_m'])]
    if frame>=JOIN:return tuple(a+(frame-JOIN)*b for a,b in zip(p,v)),tuple(v),(0.,0.)
    t=(frame-START)/(JOIN-START);offset=d['position_offset592_from_late_line_m'];h=JOIN-START
    xy=tuple(a+(frame-JOIN)*b+delta*(1-t)**3 for a,b,delta in zip(p,v,offset))
    velocity=tuple(b-3*delta*(1-t)**2/h for b,delta in zip(v,offset))
    acceleration=tuple(6*delta*(1-t)/(h*h) for delta in offset)
    return xy,velocity,acceleration

def heading_at(frame):
    _,v,_=path_at(frame);return math.atan2(-v[0],v[1])

def arc_length(a,b):
    """Fixed twelve-point quadrature; no image or parameter optimization."""
    import numpy as np
    if b<a:return -arc_length(b,a)
    nodes,weights=np.polynomial.legendre.leggauss(12)
    half=(b-a)/2.;middle=(b+a)/2.
    return half*sum(float(w)*math.hypot(*path_at(middle+half*float(n))[1])for n,w in zip(nodes,weights))

def rotate_points(points,spin,heading):
    import numpy as np
    cx,sx=math.cos(spin),math.sin(spin);cz,sz=math.cos(heading),math.sin(heading)
    y=points[:,1]*cx-points[:,2]*sx
    return np.column_stack((points[:,0]*cz-y*sz,points[:,0]*sz+y*cz,points[:,1]*sx+points[:,2]*cx))

def _simulate(frame,points,surface,initial_spin,substeps):
    import numpy as np
    data=load_profile();radius=data['original_radius_m'];frame=min(float(frame),JOIN)
    xy,v,_=path_at(START);spin=float(initial_spin);heading=heading_at(START)
    rotated=rotate_points(points,spin,heading)
    required=float(np.max(surface(rotated[:,0]+xy[0])-rotated[:,2]))+CLEARANCE
    z=required;vz=0.;omega=-math.hypot(*v)*FPS/radius;contact=True
    events=[];air_start=None;air_max=0.;prior=START
    count=int(math.floor((frame-START)*substeps+1.e-9))
    grid=[START+i/substeps for i in range(1,count+1)]
    if frame>START and(not grid or abs(grid[-1]-frame)>1.e-10):grid.append(frame)
    for at in grid:
        dt=(at-prior)/FPS;xy,v,_=path_at(at);heading=heading_at(at)
        if contact:
            spin-=arc_length(prior,at)/radius
            omega=-math.hypot(*v)*FPS/radius
        else:spin+=omega*dt
        rotated=rotate_points(points,spin,heading)
        required=float(np.max(surface(rotated[:,0]+xy[0])-rotated[:,2]))+CLEARANCE
        trial=z+vz*dt-.5*GRAVITY*dt*dt;trial_vz=vz-GRAVITY*dt
        if trial<=required:
            if air_start is not None:
                events.append({'release_after_frame':air_start,'contact_frame':at,
                               'maximum_clearance_m':air_max,'vertical_impact_speed_m_s':-trial_vz})
                air_start=None;air_max=0.
            z=required;vz=0.;contact=True
        else:
            z=trial;vz=trial_vz;contact=False
            if z-required>.002:
                if air_start is None:air_start=prior
                air_max=max(air_max,z-required)
        prior=at
    if air_start is not None:events.append({'release_after_frame':air_start,'contact_frame':None,'maximum_clearance_m':air_max})
    return {'frame':frame,'world_center_m':[xy[0],xy[1],z],
            'rotation_xyz_radians':[spin,0.,heading],
            'vertical_velocity_m_s':vz,'required_center_z_m':required,
            'clearance_above_contact_m':z-required,'supported':contact,
            'angular_velocity_rad_s':omega,'gravity_events_over_2mm':events}

def solve_initial_spin(points,surface,substeps=SUBSTEPS):
    """Numeric phase boundary condition; it never fits an image or changes XY."""
    target=load_profile()['spin606_radians'];initial=target+arc_length(START,JOIN)/load_profile()['original_radius_m']
    trace=[]
    for iteration in range(8):
        state=_simulate(JOIN,points,surface,initial,substeps)
        error=state['rotation_xyz_radians'][0]-target
        trace.append({'iteration':iteration,'phase_residual606_rad':error})
        if abs(error)<=1.e-7:return initial,state,trace
        initial-=error
    raise RuntimeError('Wheel bridge airborne/rolling phase boundary did not converge')

def replay(frame,points,surface,substeps=SUBSTEPS):
    frame=_frame(frame)
    initial,join,trace=solve_initial_spin(points,surface,substeps)
    # A tiny projection is numerical collision tolerance; never bridge a real
    # airborne endpoint by forcing the late proven contact pose.
    if join['clearance_above_contact_m']>2.e-5 or abs(join['vertical_velocity_m_s'])>.02:
        raise RuntimeError('Wheel bridge has not settled before the retained F606 route')
    if frame<JOIN:state=_simulate(frame,points,surface,initial,substeps)
    else:
        import numpy as np
        from .s24_metric_camera_r17 import late_wheel_pose
        pose=late_wheel_pose(frame);xy=pose['world_xy_m'];rotation=pose['rotation_xyz_radians']
        rotated=rotate_points(points,rotation[0],rotation[2])
        required=float(np.max(surface(rotated[:,0]+xy[0])-rotated[:,2]))+CLEARANCE
        state={'frame':frame,'world_center_m':[xy[0],xy[1],required],
               'rotation_xyz_radians':rotation,'vertical_velocity_m_s':0.,'required_center_z_m':required,
               'clearance_above_contact_m':0.,'supported':True,
               'angular_velocity_rad_s':-pose['speed_m_s']/load_profile()['original_radius_m'],
               'gravity_events_over_2mm':join['gravity_events_over_2mm']}
    state.update({'initial_spin_rad':initial,'phase_boundary_trace':trace,
                  'numerical_contact_projection_at606_m':join['clearance_above_contact_m'],
                  'substeps_per_frame':substeps,'initial592_support_is_inferred':True,
                  'constant_angular_velocity_while_unsupported':True,'force_simulation_pass':False})
    return state
