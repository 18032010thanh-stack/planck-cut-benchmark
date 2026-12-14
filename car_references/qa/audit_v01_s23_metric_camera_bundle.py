"""Reproduce the source-only joint-lens bundle. No Blender or rendering.

Historical fit profile only: it does not supply a production path. Use the
published native optics snapshots to test model/camera biases first. The
PCHIP motion connecting independently fitted points has been rejected.
"""
from pathlib import Path
import sys,json,math
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull
import types
import native_s23_rigid_projection as P
QA=Path(__file__).resolve().parent
DATA=json.loads((QA/'V01_R12_S23_VERIFIED_LANDMARK_DATASET.json').read_text())
SUPPLEMENT=json.loads((QA/'V01_R12_S23_METRIC_SOURCE_SUPPLEMENT.json').read_text())
FRAMES=(508,512,515,518,522)
OBS={int(f):r['observations']for f,r in DATA['frames'].items()}
TIRE=next(p['vertices']for p in P.PARTS if p['wheel']=='rear_left'and p['material']=='tire-low')
PIVOT=np.array(P.PIVOTS['rear_left'])
TIRE=P.NATIVE.rotate_x(TIRE-PIVOT,.72/.3208)+PIVOT+[0,-.72,0]
E=types.SimpleNamespace(DATA=DATA,TRAIN_FULL=(508,515,522),
    REAR_CONTOUR=np.array(SUPPLEMENT['F500_rear_tire_visible_lower_contour']['points_px'],float))
ROOF=next(p['vertices']for p in P.PARTS if p['material']=='Car_Paint_-_All_Colors')
ROOF=ROOF[ROOF[:,2]>1.18]
SOURCE_ROOF={500:(1120.,6.),508:(1008.,6.),512:(964.,7.),515:(946.,8.),518:(931.,6.),522:(926.,4.)}
STATIC=E.DATA['frozen_camera_evidence']['static_tracks']
STATIC_NAMES=list(STATIC);STATIC_FRAMES=np.arange(500,534)
STATIC_TARGET=np.array([[STATIC[n][str(f)]['xy']for n in STATIC_NAMES]for f in STATIC_FRAMES])
STATIC_SEEDS=np.array([STATIC[n]['515']['xy']for n in STATIC_NAMES])
C515,B515=P.camera(515);THETA=math.atan2(B515[1,2],B515[0,2]);PITCH=math.asin(B515[2,2])
BASE_DEPTHS=np.array([45.86262686,37.78525153,40.20930852,37.57449398])
CAMERA_TRAVEL=1.1

def camera(frame,v):
 dx,dy,height,pitch_offset,lens,yaw_rate,pitch_rate=v[:7];d=(frame-515)/33
 c=np.array([2.65+dx,3.45+dy-CAMERA_TRAVEL*d,height]);theta=THETA+yaw_rate*d;pitch=PITCH+pitch_offset+pitch_rate*d
 forward=np.array([math.cos(pitch)*math.cos(theta),math.cos(pitch)*math.sin(theta),math.sin(pitch)])
 right=np.cross(forward,[0.,0.,1.]);right/=np.linalg.norm(right);up=np.cross(right,forward)
 return c,np.stack((right,up,forward),axis=1)

def project(points,frame,v):
 c,b=camera(frame,v);q=(np.asarray(points)-c)@b;f=1920*v[4]/36
 return np.c_[540+f*q[:,0]/q[:,2],960-f*q[:,1]/q[:,2]]

def native_hull(v):
 p=project(TIRE,500,v);return p[ConvexHull(p).vertices]

def silhouette_error(v):
 p=native_hull(v);a=p;b=np.roll(p,-1,axis=0);d=b-a
 delta=E.REAR_CONTOUR[:,None,:]-a[None,:,:]
 t=np.clip(np.sum(delta*d[None,:,:],axis=2)/np.sum(d*d,axis=1)[None,:],0,1)
 close=a[None,:,:]+t[:,:,None]*d[None,:,:]
 return np.linalg.norm(E.REAR_CONTOUR[:,None,:]-close,axis=2).min(axis=1)

def state(frame,v):
 if frame==500:return P.baseline(500)
 if frame in FRAMES:
  i=FRAMES.index(frame);a=v[7+3*i:10+3*i]
 else:
  keys=[(500,(0.,-.72,0.))]+[(f,tuple(v[7+3*i:10+3*i]))for i,f in enumerate(FRAMES)]
  a=P.NAMESPACE['sample_street_motion'](keys,frame)
 return dict(P.baseline(frame),position=np.r_[a[:2],0],yaw=float(a[2]))

def static_points(v):
 c,b=camera(515,v);f=1920*v[4]/36
 rays=np.c_[(STATIC_SEEDS[:,0]-540)/f,(960-STATIC_SEEDS[:,1])/f,np.ones(4)]
 return c+(rays@b.T)*np.exp(v[-4:])[:,None]

def static_errors(v):
 points=static_points(v)
 return np.array([project(points,frame,v)for frame in STATIC_FRAMES])-STATIC_TARGET

def fit(fixed_lens=None,window_weight=.25,initial_vector=None):
 initial=np.r_[[0.,0.,2.3,.015,32.,.0646,.0475],
               np.concatenate([np.r_[P.baseline(f)['position'][:2],P.baseline(f)['yaw']]for f in FRAMES]),np.log(BASE_DEPTHS)]
 if initial_vector is not None:initial=np.array(initial_vector)
 lower=np.r_[[-2,-3,1.2,-.06,24,.025,.015],initial[7:-4]+np.tile([-8,-18,-1.1],len(FRAMES)),np.full(4,np.log(8))]
 upper=np.r_[[2,3,3.8,.06,50,.12,.10],initial[7:-4]+np.tile([8,18,1.1],len(FRAMES)),np.full(4,np.log(2000))]
 if fixed_lens is not None:initial[4]=fixed_lens;lower[4]=fixed_lens-1e-9;upper[4]=fixed_lens+1e-9
 if CAMERA_TRAVEL==0:
  lower[-4:]=initial[-4:]-1e-10;upper[-4:]=initial[-4:]+1e-10
 def errors(v):
  out=list((static_errors(v)/1.).ravel())
  for f in FRAMES:
   model=state(f,v);pins=P.world_pins(model)
   for n,r in OBS[f].items():
    e=(project([pins[n]],f,v)[0]-r['pixel'])/r['measurement_bound_px']
    if n.endswith('_cap')or n.endswith('_ground'):
     if f not in E.TRAIN_FULL and n.startswith('front'):out.append(e[0])
     else:out.extend(e)
    elif n.startswith('window_')and window_weight:out.extend(e*window_weight)
  # Early504 source window observations remain secondary, with no extra
  # independent pose key. They inspect interpolation from fixed500 to508.
  if window_weight:
   model=state(504,v);pins=P.world_pins(model)
   for n,r in OBS[504].items():
    if n.startswith('window_'):out.extend((project([pins[n]],504,v)[0]-r['pixel'])/r['measurement_bound_px']*window_weight)
  out.extend(silhouette_error(v)/7)
  h=native_hull(v);out.append(max(0.,h[:,1].min()-1542)/7)
  for f in (500,522):
   s=state(f,v);q=project(P.rotate(ROOF,s['yaw'])+s['position'],f,v);y,sigma=SOURCE_ROOF[f]
   out.append((q[:,1].min()-y)/sigma)
  return out
 result=least_squares(errors,initial,bounds=(lower,upper),max_nfev=300,ftol=1e-9,xtol=1e-9,gtol=1e-9)
 v=result.x;rows=[];hold=[]
 for f in (500,504)+FRAMES:
  model=state(f,v);pins=P.world_pins(model);features={}
  for n,r in OBS.get(f,{}).items():
   uv=project([pins[n]],f,v)[0];features[n]={'source':r['pixel'],'predicted':uv.tolist(),'error':(uv-r['pixel']).tolist()}
   if f in (512,518)and n.startswith('front')and(n.endswith('_cap')or n.endswith('_ground')):hold.append(float(uv[1]-r['pixel'][1]))
  q=project(P.rotate(ROOF,model['yaw'])+model['position'],f,v);roof_y=float(q[:,1].min());rows.append({'frame':f,'pose':np.r_[model['position'][:2],model['yaw']].tolist(),'roof_y':roof_y,'roof_error_px':roof_y-SOURCE_ROOF[f][0]if f in SOURCE_ROOF else None,'features':features})
 sv=np.linalg.svd(result.jac,compute_uv=False)
 free=[i for i in range(len(v)) if not(fixed_lens is not None and i==4) and not(CAMERA_TRAVEL==0 and i>=len(v)-4)]
 free_sv=np.linalg.svd(result.jac[:,free],compute_uv=False)
 return {'fixed_lens':fixed_lens,'camera_travel_m':CAMERA_TRAVEL,'window_block_weight':window_weight,'camera_parameters':v[:7].tolist(),'vector':v.tolist(),
         'camera_parameter_names':['delta_x','delta_y','height','pitch_offset','lens_mm','yaw_rate_per33frames','pitch_rate_per33frames'],
         'weighted_rms':float(np.sqrt(np.mean(np.asarray(result.fun)**2))),'sum_squared_weighted_residual':float(np.sum(np.asarray(result.fun)**2)),
         'static_component_rms_px':float(np.sqrt(np.mean(static_errors(v)**2))),
         'fixed_static_points_world':static_points(v).tolist(),'static_depths_m':np.exp(v[-4:]).tolist(),
         'holdout_front_y_errors_px':hold,'silhouette_errors_px':silhouette_error(v).tolist(),
         'rank':int(np.linalg.matrix_rank(result.jac)),'singular_values':sv.tolist(),'condition':float(sv[0]/sv[-1]),
         'free_parameter_columns':free,'free_parameter_rank':int(np.linalg.matrix_rank(result.jac[:,free])),
         'free_parameter_singular_values':free_sv.tolist(),'free_parameter_condition_mixed_units':float(free_sv[0]/free_sv[-1]),
         'active':result.active_mask.tolist(),'rows':rows,'nfev':result.nfev}

if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--lens',type=float,default=42.)
 parser.add_argument('--camera-travel',type=float,default=0.)
 parser.add_argument('--window-weight',type=float,default=.25)
 parser.add_argument('--output',type=Path,required=True)
 args=parser.parse_args();CAMERA_TRAVEL=args.camera_travel
 result=fit(args.lens,args.window_weight)
 result['no_motion_model_approval']=True
 args.output.write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({k:v for k,v in result.items()if k not in ('rows','vector','singular_values','fixed_static_points_world','static_depths_m')},indent=2))
