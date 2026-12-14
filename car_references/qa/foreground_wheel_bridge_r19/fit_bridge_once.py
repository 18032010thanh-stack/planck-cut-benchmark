"""One bounded pure metric fit; licensed GLB vertices, no local Blender."""
from pathlib import Path
import hashlib,json,math,sys
import numpy as np
from scipy.optimize import least_squares
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from car_references.qa.debris_r13 import audit_same_door_rigid_r13 as asset
from car_references.video01 import s24_metric_camera_r17 as late
from car_references.video01 import s24_camera_basis_r18 as basis
from car_references.video01.foreground_wheel_contact_r16 import rotate_points
HERE=Path(__file__).resolve().parent
TRAIN={592:[49.5,1266.,186.,1512.],594:[75.,1243.5,201.,1471.5]}
HOLDOUT={598:[114.,1201.5,219.,1396.5],602:[144.,1168.5,231.,1341.],606:[165.,1143.,246.,1299.]}
SIGMA=np.array([6.,8.,6.,8.])
INITIAL=[.7281683215602518,2.919068272084937,-.009386686487554877,.20394235274585072]
LOWER=[.52,2.4,-.025,.16];UPPER=[.90,3.2,.025,.31]
END=np.asarray(late.WHEEL_XY_606);VEL=(np.asarray(late.WHEEL_XY_622)-END)/16.
nodes,weights=np.polynomial.legendre.leggauss(12)

def route(frame,p):
    if frame>=606:
        return END+(frame-606)*VEL,VEL.copy()
    h=14.;t=(frame-592)/h;p0=np.asarray(p[:2]);v0=np.asarray(p[2:]);d=END-p0
    c1=v0*h;c3=10*d-6*c1-4*VEL*h;c4=-15*d+8*c1+7*VEL*h;c5=6*d-3*c1-3*VEL*h
    return p0+c1*t+c3*t**3+c4*t**4+c5*t**5,(c1+3*c3*t*t+4*c4*t**3+5*c5*t**4)/h
def arc(frame,p):
    lo,hi=frame,606.;mid=(lo+hi)*.5;half=(hi-lo)*.5
    return half*sum(w*np.linalg.norm(route(mid+half*n,p)[1])for n,w in zip(nodes,weights))
parts,_=asset.load_parts(ROOT.parent/'coordination/road-bmw-m3-e46.glb')
part=next(p for p in parts if p['node']=='rear-right-spin'and p['material']=='tire-low')
vertices=part['vertices'][np.unique(part['faces'])].copy();vertices-=(vertices.min(0)+vertices.max(0))*.5;vertices[:,0]-=.005559802055358887
def surface(x):return np.where(x>=1.05,.14,np.where(x>=.785,.007,0.))
def observation(frame,p):
    xy,v=route(frame,p);spin=late.WHEEL_SPIN_606+arc(frame,p)/late.WHEEL_RADIUS_M
    heading=math.atan2(-v[0],v[1]);r=rotate_points(vertices,spin,heading)
    z=float(np.max(surface(r[:,0]+xy[0])-r[:,2]))+late.CONTACT_CLEARANCE_M
    world=r+np.r_[xy,z];c=basis.source_camera.camera_basis(frame)
    origin=np.asarray(basis.NEW_CAMERA);right=np.asarray(basis.rigid_vector(c['right']));up=np.asarray(basis.rigid_vector(c['up']));forward=np.asarray(basis.rigid_vector(c['forward']))
    rel=world-origin;depth=rel@forward
    uv=np.c_[540+c['focal_pixels']*(rel@right)/depth,960-c['focal_pixels']*(rel@up)/depth]
    return {'world_center_m':np.r_[xy,z].tolist(),'bbox1080':np.r_[uv.min(0),uv.max(0)].tolist(),
            'heading_rad':heading,'spin_rad':spin,'max_tire_x_m':float(world[:,0].max()),'speed_m_s':float(np.linalg.norm(v)*24)}

declaration={'schema':'S24_WHEEL_R19_ONE_BOUNDED_METRIC_BRIDGE_FIT','source_video_sha256':asset.camera.REFERENCE_SHA256,
 'training_source_boxes1080':TRAIN,'heldout_source_boxes1080':HOLDOUT,'sigma_px':SIGMA.tolist(),
 'unknowns':['X592_m','Y592_m','dX_dframe592','dY_dframe592'],'initial':INITIAL,'bounds':[LOWER,UPPER],
 'max_nfev':96,'metric_radius_m':late.WHEEL_RADIUS_M,'asset_sha256':asset.ASSET_SHA,
 'late606622_exact_and_unfitted':True,'one_C2_quintic592606_zero_endpoint_acceleration':True,
 'heading_from_route_tangent':True,'spin_from_arc_length_and_exact606_phase':True,
 'initial592_support_hypothesis':'Dense brown haze does not resolve a distinct separated shadow; initial support is inferred, not a measured source landing. Actual continuous comparison remains required.',
 'initial592_airborne_confirmed':False,'proxy':'Original tire-only GLB; runtime must use every evaluated native rim+tire vertex and actual ground BVH',
 'camera_basis_module_sha256':hashlib.sha256(Path(basis.__file__).read_bytes()).hexdigest(),
 'late_module_sha256':hashlib.sha256(Path(late.__file__).read_bytes()).hexdigest(),
 'old20px_linear_early_FAIL_retained':True,'force_simulation_pass':False,'ordinary_activation':False}
dec=HERE/'PREDECLARED_FIT.json';dest=HERE/'FIT_RESULT.json'
if dec.exists()or dest.exists():raise RuntimeError('The single bounded bridge fit already exists; do not silently repeat')
dec.write_text(json.dumps(declaration,indent=2)+'\n')
def residual(p):return np.concatenate([(np.asarray(observation(f,p)['bbox1080'])-box)/SIGMA for f,box in TRAIN.items()])
fit=least_squares(residual,INITIAL,bounds=(LOWER,UPPER),max_nfev=96,ftol=1e-9,xtol=1e-9,gtol=1e-9,diff_step=1e-5)
rows={}
for f,box in (TRAIN|HOLDOUT).items():
    row=observation(f,fit.x);row['source_box1080']=box;row['residual1080']=(np.asarray(row['bbox1080'])-box).tolist();row['fitted']=f in TRAIN;rows[str(f)]=row
grid=np.linspace(592,606,1401);vel=np.asarray([route(f,fit.x)[1]for f in grid])*24;acc=np.gradient(vel,.01/24,axis=0)
out={'schema':'S24_WHEEL_R19_BOUNDED_PURE_FIT_RESULT','parameters':fit.x.tolist(),'nfev':fit.nfev,'success':bool(fit.success),'cost':float(fit.cost),
 'declaration_sha256':hashlib.sha256(dec.read_bytes()).hexdigest(),'frames':rows,
 'speed_min_max_m_s':[float(np.linalg.norm(vel,axis=1).min()),float(np.linalg.norm(vel,axis=1).max())],
 'peak_xy_acceleration_m_s2':float(np.linalg.norm(acc,axis=1).max()),'all_positive_Y_velocity':bool(np.all(vel[:,1]>0)),
 'native_geometry_contact_pass':False,'native_visual_pass':False,'source_motion_pass':False,'force_simulation_pass':False}
dest.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
