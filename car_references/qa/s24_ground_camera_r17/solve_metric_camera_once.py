"""One pure fixed-ground calibration; never invokes Blender or edits production."""
from pathlib import Path
import json,hashlib,math
import numpy as np
from scipy.optimize import least_squares
from car_references.qa.debris_r13 import audit_same_door_rigid_r13 as asset
from car_references.video01 import reaction_context_refinement as camera
from car_references.video01.foreground_wheel_contact_r16 import rotate_points
HERE=Path(__file__).resolve().parent;BASE=Path('/workspace/scratch/92a2104432fa')
OBS_CURB={592:[(127,1050),(107,1100),(86,1150),(65,1200),(44,1250)],606:[(126,1050),(105,1100),(85,1150),(64,1200),(44,1250)],622:[(125,1050),(104,1100),(84,1150),(63,1200),(43,1250)]}
OBS_TIRE={606:[110,762,164,866],622:[153,717,189,789]}
HOLDOUT_TIRE={614:[135,736,178,820]}
A=[];B=[]
for f,obs in OBS_CURB.items():
 for point in obs:
  r=camera.pixel_ray(np.array(point)*1.5,f);A.append([r[1],r[2]]);B.append(r[0])
linear=np.linalg.lstsq(A,B,rcond=None);tan_alpha,u=linear[0];alpha=math.atan(tan_alpha);k=u*math.cos(alpha);c,s=math.cos(alpha),math.sin(alpha);RZ=np.array([[c,-s,0],[s,c,0],[0,0,1.]])
parts,_=asset.load_parts(BASE/'coordination/road-bmw-m3-e46.glb');part=next(p for p in parts if p['node']=='rear-right-spin' and p['material']=='tire-low');v=part['vertices'][np.unique(part['faces'])].copy();v-=(v.min(0)+v.max(0))*.5;v[:,0]-=.005559802055358887
radius=.320331991;spin606=-18.6507625579834

def cam(H,frame):
 old=camera.camera_basis(frame);return {'origin':np.array([1.05+k*(H-.14),old['origin'][1],H]),'right':RZ@old['right'],'up':RZ@old['up'],'forward':RZ@old['forward'],'focal_pixels':old['focal_pixels']}

def state(frame,params):
 H,x0,y0,x1,y1=params;start=np.array([x0,y0]);end=np.array([x1,y1]);phase=(frame-606)/16;xy=start+(end-start)*phase;delta=end-start;heading=math.atan2(-delta[0],delta[1]);spin=spin606-float(np.linalg.norm(delta))*phase/radius
 rel=rotate_points(v,spin,heading);X=rel[:,0]+xy[0];surface=np.where(X>=1.05,.14,np.where(X>=.785,.007,0.));z=float(np.max(surface-rel[:,2]));world=rel+np.r_[xy,z]
 basis=cam(H,frame);p=world-basis['origin'];depth=p@basis['forward'];pp=np.c_[540+basis['focal_pixels']*(p@basis['right'])/depth,960-basis['focal_pixels']*(p@basis['up'])/depth]
 return {'world_center_m':np.r_[xy,z],'heading_rad':heading,'spin_rad':spin,'bbox1080':np.r_[pp.min(0),pp.max(0)],'lowest_tire_world_z_m':float(world[:,2].min()),'max_tire_x_m':float(X.max()),'minimum_clearance_m':float(np.min(world[:,2]-surface)),'speed_m_s':float(np.linalg.norm(delta))*24/16,'camera':basis}

initial=np.array([1.65,.64,5.7,.40,10.0]);lower=[1.30,-.25,3.,-.8,8.];upper=[1.85,1.1,10.,1.1,18.]
declaration={'schema':'S24_FIXED_GROUND_CAMERA_METRIC_ONE_SOLVE','source_video_sha256':camera.REFERENCE_SHA256,'curb_source_observations_720':OBS_CURB,'curb_manual_uncertainty_px720':6,'curb_edge_world_hypothesis':'existing outer crown X1.05,Z.14; road and all buildings fixed','camera_y_fixed_m':camera.ANCHOR_CAMERA_LOCATION[1],'lens_and_pitch_fixed':True,'curb_plane_linear_solve_unknowns':['tan(camera_yaw_change)','curb_plane_ratio/cos(yaw)'],'tire_training_boxes720':OBS_TIRE,'tire_heldout_boxes720':HOLDOUT_TIRE,'frame592_ground_contact_not_assumed':True,'tire_asset_sha256':asset.ASSET_SHA,'tire_radius_m':radius,'unknowns':['camera_height','wheel606X','wheel606Y','wheel622X','wheel622Y'],'late_motion_model':'one straight constant-velocity606..622 path, heading from path, original metric tire, spin from distance/radius','max_nfev':96,'initial':initial.tolist(),'bounds':[lower,upper],'production_activated':False,'no_local_Blender':True}
dec=HERE/'PREDECLARED_METRIC_CAMERA_SOLVE.json';resultpath=HERE/'METRIC_CAMERA_SOLVE_RESULT.json';assert not dec.exists()and not resultpath.exists();dec.write_text(json.dumps(declaration,indent=2)+'\n')
def residual(p):
 result=[]
 for f,box in OBS_TIRE.items():
  q=state(f,p);result.extend((q['bbox1080']-np.array(box)*1.5)/[6.,8.,6.,8.]);result.append(max(0,q['max_tire_x_m']-1.04)*1000)
 return result
fit=least_squares(residual,initial,bounds=(lower,upper),max_nfev=96,ftol=1e-9,xtol=1e-9,gtol=1e-9,diff_step=1e-5)
rows={}
for f in (606,610,614,618,622):
 q=state(f,fit.x);q={a:({k:v.tolist()if isinstance(v,np.ndarray)else v for k,v in b.items()}if isinstance(b,dict)else b.tolist()if isinstance(b,np.ndarray)else b)for a,b in q.items()}
 if f in OBS_TIRE|HOLDOUT_TIRE:q['source_bbox_residual1080']=(np.array(q['bbox1080'])-np.array((OBS_TIRE|HOLDOUT_TIRE)[f])*1.5).tolist()
 rows[str(f)]=q
curb_residuals=[]
for f,obs in OBS_CURB.items():
 basis=camera.camera_basis(f);F=basis['focal_pixels']/1.5
 for x,y in obs:
  r=camera.pixel_ray((540,y*1.5),f);pred=360+F*(tan_alpha*r[1]+u*r[2]);curb_residuals.append({'frame':f,'y720':y,'x_source720':x,'x_model720':pred,'residual720':pred-x})
H=float(fit.x[0]);origin=cam(H,606)['origin'];result={'schema':'S24_FIXED_GROUND_METRIC_CAMERA_NUMERIC_CANDIDATE','status':'DIAGNOSTIC_NOT_ACTIVE_REQUIRES_CONTEXT_AND_ACTOR_SUPPORT','declaration_sha256':hashlib.sha256(dec.read_bytes()).hexdigest(),'linear_curb_yaw_rad':alpha,'linear_curb_yaw_deg':math.degrees(alpha),'linear_curb_ratio_k':float(k),'linear_singular_values':linear[3].tolist(),'curb_residuals':curb_residuals,'solution':fit.x.tolist(),'nfev':fit.nfev,'success':bool(fit.success),'cost':fit.cost,'camera_location_m':origin.tolist(),'camera_translation_from_old_m':(origin-np.array(camera.ANCHOR_CAMERA_LOCATION)).tolist(),'late_tire_frames':rows,'source_actor_stand_z_m':.14,'source_motion_pass':False,'native_visual_pass':False,'production_activated':False,'limits':['Curb source height semantics remain conditional; choosing outer toeZ0 instead changes cameraX but not the observed image-line fit.','Metric tire width/profile and hazy manual silhouette boundaries limit camera-height precision.','The fit uses pure source tire vertices, not the full evaluated adapted rim; native contact and source-context overlays remain required.','This calibrates a late straight rolling interval; early592 and actor/cash ground support are held out, not silently constrained.','No source image is used in production.']}
resultpath.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'solution':result['solution'],'camera_translation':result['camera_translation_from_old_m'],'camera_yaw_deg':result['linear_curb_yaw_deg'],'cost':fit.cost,'nfev':fit.nfev,'614_holdout':rows['614'],'606':rows['606'],'622':rows['622']},indent=2))
