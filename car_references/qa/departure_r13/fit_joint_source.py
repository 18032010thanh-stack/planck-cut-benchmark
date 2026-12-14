"""Source-only joint camera/trajectory fit; does not execute Blender."""
from pathlib import Path
import sys,json,math,time,argparse
import numpy as np
from scipy.optimize import least_squares, minimize
from scipy.spatial import ConvexHull

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'car_references/qa'))
import native_s23_rigid_projection as P
QA=ROOT/'car_references/qa'
DATA=json.loads((QA/'V01_R12_S23_VERIFIED_LANDMARK_DATASET.json').read_text())
SUP=json.loads((QA/'V01_R12_S23_METRIC_SOURCE_SUPPLEMENT.json').read_text())
OBS={int(f):r['observations']for f,r in DATA['frames'].items()}
STATIC=DATA['frozen_camera_evidence']['static_tracks']
STATIC_NAMES=list(STATIC)
STATIC_FRAMES=np.arange(500.,534.)
STATIC_TARGET=np.array([[STATIC[n][str(int(f))]['xy']for n in STATIC_NAMES]for f in STATIC_FRAMES])
STATIC_SEED=STATIC_TARGET[15]
START=np.array([0.,-.72]);T=33/24
TRAIN=np.array([504.,508.,512.,515.,518.,522.,526.,533.])
PHYS=np.linspace(500.,533.,133)
ROOF=next(p['vertices']for p in P.PARTS if p['material']=='Car_Paint_-_All_Colors')
ROOF=ROOF[ROOF[:,2]>1.18]
TIRE=next(p['vertices']for p in P.PARTS if p['wheel']=='rear_left'and p['material']=='tire-low')
PIVOT=np.array(P.PIVOTS['rear_left']);TIRE=P.NATIVE.rotate_x(TIRE-PIVOT,.72/.3208)+PIVOT
CONTOUR=np.array(SUP['F500_rear_tire_visible_lower_contour']['points_px'])
MIRROR_PAINT=next(p['vertices']for p in P.PARTS if p['material']=='Car_Paint_-_All_Colors')
MIRROR_PAINT=MIRROR_PAINT[(MIRROR_PAINT[:,0]>.82)&(MIRROR_PAINT[:,1]>-.95)&(MIRROR_PAINT[:,1]<-.35)&(MIRROR_PAINT[:,2]>.8)]
MIRROR=(MIRROR_PAINT.min(0)+MIRROR_PAINT.max(0))/2
THETA=math.atan2(-17.45,-6.85)
BASE_PITCH=math.atan2(-1.2,math.hypot(6.85,17.45))
LIMIT=45.
DEG=7

def bernstein(u,n):
 u=np.asarray(u)
 return np.array([math.comb(n,i)*u**i*(1-u)**(n-i)for i in range(n+1)]).T

def unpack(q):
 # XY degree-seven controls, yaw degree-seven controls, c515 xyz/pitch/lens/pan/tilt/travelxy/zoom/heading, 4 log static depths
 xy=np.vstack([[q[-1],START[1]],np.array(q[:2*DEG]).reshape(DEG,2)])
 yaw=np.array(q[2*DEG:3*DEG+1])
 return xy,yaw,q[3*DEG+1:3*DEG+12],np.exp(q[3*DEG+12:3*DEG+16])

def states(q,frames):
 frames=np.atleast_1d(frames);u=(frames-500)/33;xy,yaw,c,depth=unpack(q)
 pos=bernstein(u,DEG)@xy
 vel=(bernstein(u,DEG-1)@(DEG*np.diff(xy,axis=0)))/T
 acc=(bernstein(u,DEG-2)@(DEG*(DEG-1)*np.diff(xy,n=2,axis=0)))/T**2
 ya=bernstein(u,DEG)@yaw
 yr=bernstein(u,DEG-1)@(DEG*np.diff(yaw))/T
 yac=bernstein(u,DEG-2)@(DEG*(DEG-1)*np.diff(yaw,n=2))/T**2
 lc=np.cos(ya);ls=np.sin(ya)
 lvx=vel[:,0]*lc+vel[:,1]*ls;lvy=-vel[:,0]*ls+vel[:,1]*lc
 fronty=(P.PIVOTS['front_left'][1]+P.PIVOTS['front_right'][1])/2
 steer=np.clip(np.arctan2(lvx-yr*fronty,-lvy),-.55,.55)
 return pos,vel,acc,ya,yr,yac,steer

def camera(q,frames):
 frames=np.atleast_1d(frames);c=unpack(q)[2];d=(frames-515)/33
 locations=np.repeat(np.array(c[:3])[None,:],len(frames),axis=0)
 locations[:,:2]+=d[:,None]*np.array(c[7:9])
 yaw=THETA+c[10]+c[5]*d;pitch=BASE_PITCH+c[3]+c[6]*d
 forward=np.c_[np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)]
 right=np.c_[np.sin(yaw),-np.cos(yaw),np.zeros(len(d))]
 up=np.c_[-np.sin(pitch)*np.cos(yaw),-np.sin(pitch)*np.sin(yaw),np.cos(pitch)]
 return locations,np.stack([right,up,forward],axis=1),c[4]*(1+c[9]*d)

def project(q,points,frame):
 c,b,f=camera(q,[frame]);v=(np.asarray(points)-c[0])@b[0].T
 return np.c_[540+1920*f[0]/36*v[:,0]/v[:,2],960-1920*f[0]/36*v[:,1]/v[:,2]]

def static_errors(q):
 c,b,f=camera(q,[515]);d=unpack(q)[3]
 rays=np.c_[(STATIC_SEED[:,0]-540)/(1920*f[0]/36),(960-STATIC_SEED[:,1])/(1920*f[0]/36),np.ones(4)]
 points=c[0]+(rays@b[0])*d[:,None]
 allc,allb,allf=camera(q,STATIC_FRAMES)
 v=np.einsum('fpi,fji->fpj',points[None,:,:]-allc[:,None,:],allb)
 uv=np.stack([540+1920*allf[:,None]/36*v[:,:,0]/v[:,:,2],960-1920*allf[:,None]/36*v[:,:,1]/v[:,:,2]],axis=-1)
 return uv-STATIC_TARGET

def state(q,f):
 pos,v,a,y,yr,yac,st=states(q,[f])
 return {'position':np.r_[pos[0],0.],'yaw':y[0],'steer':st[0]}

def silhouette_error(q):
 s=state(q,500);p=project(q,P.rotate(TIRE,s['yaw'])+s['position'],500)
 h=p[ConvexHull(p).vertices];a=h;b=np.roll(h,-1,axis=0);d=b-a
 delta=CONTOUR[:,None,:]-a[None,:,:]
 t=np.clip(np.sum(delta*d[None,:,:],axis=2)/np.sum(d*d,axis=1)[None,:],0,1)
 close=a[None,:,:]+t[:,:,None]*d[None,:,:]
 return np.linalg.norm(CONTOUR[:,None,:]-close,axis=2).min(axis=1)

def pixel_residual(q):
 out=list((static_errors(q)/1.5).ravel())
 for f in TRAIN:
  s=state(q,f);pins=P.world_pins(s)
  for n,r in OBS.get(int(f),{}).items():
   if n.endswith(('_cap','_ground')):
    e=(project(q,[pins[n]],f)[0]-r['pixel'])/r['measurement_bound_px']
    if f in (512,518)and n.startswith('front'):out.append(e[0])
    else:out.extend(e)
   elif n.startswith('window_')and f<=522:
    out.extend((project(q,[pins[n]],f)[0]-r['pixel'])/r['measurement_bound_px']*.15)
 for f in (500,522):
  s=state(q,f);roof=project(q,P.rotate(ROOF,s['yaw'])+s['position'],f)
  row=SUP['roof_upper_envelope'][str(f)]
  out.append((roof[:,1].min()-row['source_y_px'])/row['manual_bound_px'])
 out.extend(silhouette_error(q)/7)
 # Independently observed mirror centre from actual U F500 same-frame review;
 # broad bound recognizes geometry/centroid identification differences.
 s=state(q,500);mirror=project(q,[P.rotate(MIRROR,s['yaw'])+s['position']],500)[0]
 out.extend((mirror-[492.,1239.])/12.)
 # Source F500 visible right edge of curb, read at native resolution.
 # A single world line parallel to the street, not a per-frame 2D mask.
 curb=project(q,[[1.05,-40.,.14],[1.05,0.,.14]],500)
 line=np.cross(np.r_[curb[0],1.],np.r_[curb[1],1.]);line/=np.linalg.norm(line[:2])
 for x,y in ((267.,1470.),(391.,1700.),(494.,1910.)):
  out.append(np.dot(line,[x,y,1.])/(12.*math.sqrt(3.)))
 return np.array(out)

def constraint_values(q,frames=PHYS):
 p,v,a,y,yr,yac,steer=states(q,frames)
 vals=[]
 vals.extend((LIMIT-np.linalg.norm(a,axis=1))/LIMIT)
 vals.extend((32.-np.linalg.norm(v,axis=1))/32.)
 vals.extend((-v[:,1]-.5)/10.)
 vals.extend((5.-np.abs(yr))/5.)
 vals.extend((18.-np.abs(yac))/18.)
 # Conservative, rigid native tire contact patches. No extension of road/curb.
 cs,sn=np.cos(y),np.sin(y)
 for name,pivot in P.PIVOTS.items():
  st=steer if name.startswith('front')else np.zeros(len(y))
  for dx,dy in ((-.117,-.04),(-.117,.04),(.117,-.04),(.117,.04)):
   x=pivot[0]+dx*np.cos(st)-dy*np.sin(st);yy=pivot[1]+dx*np.sin(st)+dy*np.cos(st)
   wx=p[:,0]+cs*x-sn*yy
   vals.extend((1.045-wx))
   vals.extend((wx+17.045))
 return np.array(vals)

def residual(q):
 main=pixel_residual(q)
 hard=np.minimum(constraint_values(q),0)*100.
 # Limited camera translation and zoom are physical reconstruction priors.
 # They are not source feature measurements.
 c=unpack(q)[2];priors=np.array([c[7]/4,c[8]/4,c[9]/.08])*.3
 return np.r_[main,hard,priors]

def initial():
 return np.array(json.loads(Path(__file__).with_name('CANDIDATE_SOURCE_FIT.json').read_text())['numeric_fit']['params'])


def bounds():
 lo=np.r_[np.tile([-24.,-65.],DEG),[-.25],np.full(DEG,-3.5),[.5,.5,1.1,-.08,24.,.02,.005,-5.,-5.,-.15,-.3],np.full(4,math.log(8.))]
 hi=np.r_[np.tile([3.,2.],DEG),[.25],np.full(DEG,3.5),[5.5,8.,3.6,.08,60.,.14,.12,5.,5.,.15,.3],np.full(4,math.log(150.))]
 return np.r_[lo,-.8],np.r_[hi,.25]

def result_report(q,status):
 p,v,a,y,yr,yac,steer=states(q,np.linspace(500,533,2113));rows=[]
 for f in (500,504,508,512,515,518,522,526,530,533):
  s=state(q,f);pins=P.world_pins(s);features={}
  for n,r in OBS.get(f,{}).items():
   pred=project(q,[pins[n]],f)[0];features[n]={'source':r['pixel'],'predicted':pred.tolist(),'error':(pred-r['pixel']).tolist(),'bound':r['measurement_bound_px']}
  roof=project(q,P.rotate(ROOF,s['yaw'])+s['position'],f)[:,1].min()
  rows.append({'frame':f,'position':s['position'].tolist(),'yaw':float(s['yaw']),'steer':float(s['steer']),'roof_y':float(roof),'roof_error':float(roof-SUP['roof_upper_envelope'][str(f)]['source_y_px'])if str(f)in SUP['roof_upper_envelope']else None,'features':features})
 return {'status':status,'params':q.tolist(),'acceleration_limit':LIMIT,'peak_speed':float(np.linalg.norm(v,axis=1).max()),'peak_accel':float(np.linalg.norm(a,axis=1).max()),'peak_yaw_rate':float(np.abs(yr).max()),'peak_yaw_acc':float(np.abs(yac).max()),'min_constraint':float(constraint_values(q,np.linspace(500,533,2113)).min()),'static_rms':float(np.sqrt(np.mean(static_errors(q)**2))),'silhouette_errors':silhouette_error(q).tolist(),'pixel_rms_weighted':float(np.sqrt(np.mean(pixel_residual(q)**2))),'camera_params':unpack(q)[2].tolist(),'rows':rows}

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--initial');parser.add_argument('--limit',type=float,default=45.);parser.add_argument('--steps',type=int,default=120);parser.add_argument('--output',required=True);parser.add_argument('--constrained',action='store_true');args=parser.parse_args();LIMIT=args.limit
 q=np.array(json.loads(Path(args.initial).read_text())['params'])if args.initial else initial();
 if len(q)!=38:raise ValueError('R13 candidate requires 38 parameters')
 lo,hi=bounds();q=np.clip(q,lo+1e-6,hi-1e-6)
 start=time.time()
 if args.constrained:
  out=minimize(lambda q:float(pixel_residual(q)@pixel_residual(q)),q,method='SLSQP',bounds=list(zip(lo,hi)),constraints=[{'type':'ineq','fun':constraint_values}],options={'maxiter':args.steps,'ftol':1e-8,'disp':False})
 else:
  out=least_squares(residual,q,bounds=(lo,hi),max_nfev=args.steps,ftol=2e-7,xtol=2e-7,gtol=1e-6,x_scale='jac')
 report=result_report(out.x,str(out.message));report['seconds']=time.time()-start;Path(args.output).write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({k:v for k,v in report.items()if k not in ('params','rows')},indent=2),flush=True)
 for row in report['rows']:
  print(row['frame'],'roof',row['roof_error'],{n:r['error']for n,r in row['features'].items()if n.endswith(('_cap','_ground'))},flush=True)
