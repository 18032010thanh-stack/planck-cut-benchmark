from pathlib import Path
import json,math,numpy as np
from scipy.optimize import least_squares
H=Path('/workspace/scratch/3b41a2ea166a/research/video1/s15_camera_audit');obs=json.load(open(H/'SOURCE_ANCHOR_TRACKS_279_285_290.json'))
PINS={'glass_top_far':(-.501097,-.2255,1.279437),'glass_top_near':(.501097,-.2255,1.279437),'glass_bottom_far':(-.700367,-.854767,.884190),'glass_bottom_near':(.709979,-.844496,.884628),'near_ring_inner':(.43555618,-1.98662252,.63658249),'near_ring_outer':(.58715671,-1.90783494,.63213345),'far_ring_outer':(-.58744849,-1.90733133,.63223564)}
P=np.array(list(PINS.values()));O=np.array([obs[k]['290']['pixel'] for k in PINS],float)
# Temporarily use inherited track centres to isolate model/camera feasibility, not new measurement proof.
# Lens, shifts, camera parameterization identical to native helper.
def basis(q):
 C=q[:3];az,pitch,roll=q[3:6];F=np.array([math.cos(pitch)*math.cos(az),math.cos(pitch)*math.sin(az),math.sin(pitch)]);R=np.array([math.sin(az),-math.cos(az),0]);U=np.cross(R,F)
 return C,R*math.cos(roll)+U*math.sin(roll),U*math.cos(roll)-R*math.sin(roll),F
def project(P,q):
 C,R,U,F=basis(q);d=np.array(P)-C;z=d@F;ff=1920*q[6]/36
 return np.c_[540+ff*(d@R)/z,960+1920*q[7]-ff*(d@U)/z]
C=np.array([1.5943166,-5.1914272,1.2266039]);F=np.array([-.3166186,.8825061,.3477581]);I=np.r_[C,math.atan2(F[1],F[0]),math.asin(F[2]),.20031958,18.,-.1909]
lo=np.array([-1,-18,.6,1.2,-.6,-.1,10,-.8]);hi=np.array([8,-2,3.3,2.8,.9,.6,65,.8])
rows=[]
for mode in ['original_tracks','ring_centre_offset_candidate']:
 OO=O.copy()
 if mode!='original_tracks':OO[4:]+=[[1,6],[9,5],[-3,9]]
 for name,lens_fixed,weight in [('free',False,np.array([1,1,1,1,1,1,1])),('lens18',True,np.ones(7)),('front_priority',False,np.array([.6,.6,.6,.6,1,1,1]))]:
  def fun(q):
   vals=((project(P,q)-OO)*weight[:,None]/5).ravel().tolist()
   if lens_fixed:vals+=[(q[6]-18)/.00001]
   # Very weak regularization; prioritize physical real-scale 3D evidence.
   vals.extend([(q[0]-I[0])/10,(q[1]-I[1])/10,(q[2]-1.7)/2,(q[5]-.2)/1])
   return vals
  sol=least_squares(fun,I,bounds=(lo,hi),max_nfev=1000,ftol=1e-11,xtol=1e-11,gtol=1e-11)
  row={'mode':mode,'name':name,'q':sol.x.tolist(),'cost':sol.cost,'resid':(project(P,sol.x)-OO).tolist(),'baseline_resid':(project(P,I)-OO).tolist(),'projected':project(P,sol.x).tolist(),'obs':OO.tolist()};rows.append(row)
  print(mode,name,'q',np.round(sol.x,5),'resid',np.round(row['resid'],1),'RMS',np.sqrt(np.mean(np.array(row['resid'])**2)))
Path('/workspace/scratch/59542b6d7087/evidence/campus_camera_r12/DIAGNOSTIC_CAR_PINS_ONLY.json').write_text(json.dumps({'pins':PINS,'baseline':I.tolist(),'rows':rows},indent=2))
