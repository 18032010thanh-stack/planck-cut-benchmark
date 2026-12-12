import json,numpy as np
from pathlib import Path
from scipy.optimize import least_squares
ROOT=Path('/workspace/scratch/2a63329d9da4');OUT=ROOT/'project/V1/evidence/exterior_r22'
raw=json.loads((OUT/'SCENE_LANDMARKS.json').read_text())['423']['actors']

def rotation(rx,rz):
 cx,sx=np.cos(rx),np.sin(rx);cz,sz=np.cos(rz),np.sin(rz)
 return np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]])@np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])
def state(v):
 cx,cy,cz,tx,tz,lens,fy,fx=v;C=np.array([cx,cy,cz]);target=np.array([tx,fy,tz]);fw=target-C;fw/=np.linalg.norm(fw);right=np.cross(fw,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,fw)
 def project(P):
  p=P-C;z=p@fw
  return np.stack([.5+(p@right)*lens/(20.25*z),.5-(p@up)*lens/(36*z)],1)
 actors={}
 for name,row in raw.items():
  coef=.25 if name.startswith('HERO') else .45;back=-fw;pitch=-np.arctan2(back[2],np.hypot(*back[:2]))*coef;yaw=np.arctan2(back[0],-back[1]);R=rotation(pitch,yaw)
  pos=np.array(row['root_location']);pos[1]=fy if name.startswith('FRIEND') else pos[1]
  if name.startswith('FRIEND'):pos[0]=fx
  mats={}
  for key in ['head_points','all_points']:
   P=np.array(row[key])*np.array(row['root_scale']);P=P@R.T+pos;screen=project(P)
   mats[key]={'min':screen.min(0).tolist(),'max':screen.max(0).tolist(),'mean':((screen.min(0)+screen.max(0))/2).tolist()}
  actors[name]=mats
 def curb(y):
  a,b=project(np.array([[35,y,.02],[60,y,.02]]));slope=(b[1]-a[1])/(b[0]-a[0]);return {'y_at_friend':float(a[1]+(.565-a[0])*slope),'slope':float(slope)}
 return {'camera':C.tolist(),'target':target.tolist(),'lens':lens,'friend_y':fy,'friend_x':fx,'actors':actors,'far_curb':curb(-3.5),'near_curb':curb(2.4)}
def objective(v):
 s=state(v);f=s['actors']['FRIEND_AT_DOOR'];h=s['actors']['HERO_AT_DOOR_BACK'];fh=f['head_points'];hh=h['head_points'];whole=f['all_points']
 return np.array([
  (fh['mean'][0]-.565)*7,(fh['min'][1]-.415)*7,(fh['max'][1]-.505)*5,
  (fh['max'][0]-fh['min'][0]-.125)*3,(whole['max'][1]-.705)*7,
  (hh['max'][0]-.26)*4,(hh['min'][1]-.465)*5,(hh['max'][1]-.59)*2,
  (s['far_curb']['y_at_friend']-.31)*3,(s['near_curb']['y_at_friend']-.53)*1.5,
  (s['near_curb']['slope']-.28)*1.7,
 ])
initials=[[48.75,5.4,4.5,48.6,1.3,20,3.0,48.2],[48.6,5.4,4.6,48.2,1.3,20,3.15,47.8],[48.0,5.4,4.5,48.0,1.2,21,3.15,47.6],[47.3,5.4,4.3,48.2,1.2,22,3.0,48.0]]
bounds=([44.5,4.8,3.2,46.5,.5,17,2.65,46.8],[49.8,5.55,6.2,50.0,2.1,42,3.65,48.8])
fits=[least_squares(objective,initial,bounds=bounds,max_nfev=500,ftol=1e-11,xtol=1e-11,gtol=1e-11) for initial in initials]
fit=min(fits,key=lambda fit:np.linalg.norm(objective(fit.x)))
s=state(fit.x);s['parameters']=fit.x.tolist();s['objective_residuals']=objective(fit.x).tolist();s['scope']='Camera and S15-only friend root Y. All body scales/control proportions retained; hero full-head bounds can be partly occluded by door.'
(OUT/'S15_CAMERA_FIT.json').write_text(json.dumps(s,indent=2)+'\n');print(json.dumps(s,indent=2))
