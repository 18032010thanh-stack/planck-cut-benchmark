from pathlib import Path
import json,math,numpy as np
from scipy.optimize import least_squares
H=Path('/workspace/scratch/3b41a2ea166a/research/video1/s15_camera_audit');obs=json.load(open(H/'SOURCE_ANCHOR_TRACKS_279_285_290.json'));frames=(279,285,290)
PINS={'glass_top_far':(-.501097,-.2255,1.279437),'glass_top_near':(.501097,-.2255,1.279437),'glass_bottom_far':(-.700367,-.854767,.884190),'glass_bottom_near':(.709979,-.844496,.884628),'near_ring_inner':(.43555618,-1.98662252,.63658249),'near_ring_outer':(.58715671,-1.90783494,.63213345),'far_ring_outer':(-.58744849,-1.90733133,.63223564)}
WORLD={'left_corner_roof':6.64,'left_corner_base':.14,'right_tower_roof':43,'center_roof_right':10.28,'utility_crossarm':12}
P=np.array(list(PINS.values()));O={f:np.array([obs[k][str(f)]['pixel'] for k in PINS],float)for f in frames}
# Exact inherited tracking deltas; centre corrections are provisional source measurements, same offset at all frames.
for f in frames:O[f][4:]+=[[1,6],[9,5],[-3,9]]
C=np.array([1.6206,-5.1583,1.238]);F=np.array([-.1804,-.3868,3.0857])-C;F/=np.linalg.norm(F);I=np.r_[C,math.atan2(F[1],F[0]),math.asin(F[2]),.1994];V=np.array([-.0052566858,-.0066254295,-.0022792349,-.0032896784,.0015197022,.0001839164])
def basis(q):
 C=q[:3];az,pitch,roll=q[3:6];F=np.array([math.cos(pitch)*math.cos(az),math.cos(pitch)*math.sin(az),math.sin(pitch)]);R=np.array([math.sin(az),-math.cos(az),0]);U=np.cross(R,F)
 return C,R*math.cos(roll)+U*math.sin(roll),U*math.cos(roll)-R*math.sin(roll),F
def project(P,q,lens,shift):
 C,R,U,F=basis(q);d=np.array(P)-C;z=d@F;ff=1920*lens/36
 return np.c_[540+ff*(d@R)/z,960+1920*shift-ff*(d@U)/z]
def at_height(px,h,q,lens,shift):
 C,R,U,F=basis(q);ff=1920*lens/36;ray=F+R*(px[0]-540)/ff+U*(960+1920*shift-px[1])/ff;t=(h-C[2])/ray[2]
 return C+ray*t,t
rows=[]
for mode in ['lens_fixed18','lens_bounded14_28','lens_fixed16']:
 x0=np.r_[I,V,18,-.1909]
 lo=np.r_[[.1,-10,.8,1.3,.10,-.05],[-.04,-.04,-.015,-.015,-.01,-.003],[14,-.5]]
 hi=np.r_[[5,-2,2.6,2.7,.8,.3],[.04,.04,.015,.015,.01,.003],[28,.15]]
 if mode=='lens_fixed18':lo[-2]=17.999999;hi[-2]=18.000001
 if mode=='lens_fixed16':lo[-2]=15.999999;hi[-2]=16.000001;x0[-2]=16
 def fun(x):
  base,vel,lens,shift=x[:6],x[6:12],x[12],x[13];out=[];world=[]
  for k,h in WORLD.items():
   pp,t=at_height(obs[k]['285']['pixel'],h,base,lens,shift);world.append(pp);out.append(max(0,-t))
  for f in frames:
   q=base+(f-285)*vel;out.extend(((project(P,q,lens,shift)-O[f])/np.array([7,7,7,7,5,5,6])[:,None]).ravel())
   wp=project(world,q,lens,shift);wo=np.array([obs[k][str(f)]['pixel']for k in WORLD]);out.extend(((wp-wo)/4).ravel())
  # Physical pole expected nearly vertical around source centre x550; do not use curved tower silhouette as Z line.
  pp,t=at_height([550,568],12,base,lens,shift);yy=project([pp,pp+[0,0,-4]],base,lens,shift);slope=(yy[1,0]-yy[0,0])/(yy[1,1]-yy[0,1]);out.append(slope/.025)
  # Real scale, level car and broad practical camera-height prior.
  out.extend([(base[2]-1.5)/.6,(lens-18)/8,(vel[2])/.01]);return np.array(out)
 sol=least_squares(fun,x0,bounds=(lo,hi),max_nfev=700,ftol=1e-10,xtol=1e-10,gtol=1e-10);x=sol.x
 world={k:at_height(obs[k]['285']['pixel'],h,x[:6],x[12],x[13])[0].tolist() for k,h in WORLD.items()}
 row={'mode':mode,'q':x[:6].tolist(),'velocity':x[6:12].tolist(),'lens':x[12],'shift':x[13],'cost':sol.cost,'world':world,'records':[]}
 for f in frames:
  q=x[:6]+(f-285)*x[6:12];err=project(P,q,x[12],x[13])-O[f];wp=project(list(world.values()),q,x[12],x[13]);wo=np.array([obs[k][str(f)]['pixel'] for k in WORLD]);row['records'].append({'frame':f,'car_residual':err.tolist(),'world_residual':(wp-wo).tolist()})
 rows.append(row);print(mode,'q',np.round(x[:6],4),'vel',np.round(x[6:12],6),'lensshift',x[12:],'cost',sol.cost);print('carF285resid',np.round(row['records'][1]['car_residual'],1));print('world',world)
Path('/workspace/scratch/59542b6d7087/evidence/campus_camera_r12/JOINT_CAMERA_WORLD_MOTION_CANDIDATES.json').write_text(json.dumps({'pins':PINS,'observations':{f:O[f].tolist()for f in frames},'world_height_hypotheses':WORLD,'rows':rows},indent=2))
