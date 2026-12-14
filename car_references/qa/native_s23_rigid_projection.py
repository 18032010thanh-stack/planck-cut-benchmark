"""Pure fixed-camera / original-E46 landmark projection; no Blender import."""
from pathlib import Path
import ast
import importlib.util
import math
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
NAMESPACE={'math':math}


def _selected_pure(path,names,constants=()):
    tree=ast.parse(path.read_text());rows=[]
    for n in tree.body:
        if isinstance(n,ast.FunctionDef)and n.name in names:rows.append(n)
        elif isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id in constants for t in n.targets):rows.append(n)
    exec(compile(ast.Module(body=rows,type_ignores=[]),str(path),'exec'),NAMESPACE)


_selected_pure(ROOT/'car_references/video01/location_city.py',{'sample_street_motion','sampled_path_distance'})
_selected_pure(ROOT/'car_references/video01/environment.py',
               {'_clamp','_add','_departure_pose','_departure_camera','_departure_steering'}, {'DEPARTURE_POSE_KEYS'})
spec=importlib.util.spec_from_file_location('native_e46_s02',ROOT/'car_references/qa/audit_v01_s02_physical_numeric.py')
NATIVE=importlib.util.module_from_spec(spec);spec.loader.exec_module(NATIVE)
rotate=NATIVE.rotate_z
PIVOTS=NATIVE.M.WHEEL_PIVOTS
PARTS,RADII=NATIVE.native_parts()
WINDOW=next(r['vertices']for r in PARTS if r['material']=='Window_Border')
if len(WINDOW)!=686:raise RuntimeError('Original native rear-window topology changed')
WINDOW_IDS={'window_top_plus':647,'window_top_minus':684,'window_bottom_plus':638,'window_bottom_minus':677}
PINS={
 'plate_center':np.array([0.,2.157,.754]),
 'plate_plus':np.array([.26,2.157,.754]),
 'plate_minus':np.array([-.26,2.157,.754]),
 **{name:WINDOW[index]for name,index in WINDOW_IDS.items()},
}


def baseline(frame):
    u=(frame-500)/33;p,yaw,travel=NAMESPACE['_departure_pose'](u)
    return {'position':np.array(p),'yaw':yaw,'travel':travel,'steer':NAMESPACE['_departure_steering'](u,yaw)}


def camera(frame):
    p,t=NAMESPACE['_departure_camera']((frame-500)/33);p,t=np.array(p),np.array(t)
    forward=t-p;forward/=np.linalg.norm(forward);right=np.cross(forward,[0.,0.,1.]);right/=np.linalg.norm(right)
    up=np.cross(right,forward);return p,np.stack((right,up,forward),axis=1)


def project(points,frame):
    p,b=camera(frame);c=(np.asarray(points)-p)@b
    return np.c_[540+(1920*32/36)*c[:,0]/c[:,2],960-(1920*32/36)*c[:,1]/c[:,2]]


def world_pins(state):
    points=dict(PINS)
    for name,pivot in PIVOTS.items():
        outward=1 if name.endswith('_left')else -1;steer=state.get('steer',0.)if name.startswith('front')else 0.
        # Actual vehicle.py authored retained-wheel cap front plane. A cap
        # centre is distinguished from the axle pivot and ground witness.
        points[name+'_cap']=np.array(pivot)+rotate([outward*.1025,0.,0.],steer)
        points[name+'_ground']=np.array(pivot)*[1,1,0]
    names=list(points);xyz=rotate(np.array([points[n]for n in names]),state['yaw'])+state['position']
    return dict(zip(names,xyz))


def pins(frame,state=None):
    points=world_pins(state or baseline(frame));names=list(points)
    return dict(zip(names,project([points[n]for n in names],frame))),points


def body(frame,state=None):
    state=state or baseline(frame)
    xyz=np.concatenate([p['vertices']for p in PARTS if p['wheel']is None])
    return project(rotate(xyz,state['yaw'])+state['position'],frame)


def path_state(keys,frame):
    x,y,yaw=NAMESPACE['sample_street_motion'](keys,frame);a=max(500.,frame-.033);b=min(533.,frame+.033)
    before=NAMESPACE['sample_street_motion'](keys,a);after=NAMESPACE['sample_street_motion'](keys,b)
    heading=math.atan2(after[0]-before[0],-(after[1]-before[1]));steer=(heading-yaw+math.pi)%math.tau-math.pi
    return {'position':np.array([x,y,0.]),'yaw':yaw,'steer':max(-.48,min(.48,steer)),
            'travel':.72+NAMESPACE['sampled_path_distance'](keys,frame)}
