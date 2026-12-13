from pathlib import Path
import numpy as np,json,math
from scipy.optimize import least_squares
PINS={'glass_top_far':(-.501097,-.2255,1.279437),'glass_top_near':(.501097,-.2255,1.279437),'glass_bottom_far':(-.700367,-.854767,.884190),'glass_bottom_near':(.709979,-.844496,.884628),'near_ring_inner':(.43555618,-1.98662252,.63658249),'near_ring_outer':(.58715671,-1.90783494,.63213345),'far_ring_outer':(-.58744849,-1.90733133,.63223564),'near_fog':(.63207491,-2.05668203,.34189561),'far_fog':(-.63103257,-2.05714910,.34023855)}
P=np.array(list(PINS.values()));O=np.array([[388,908],[569,908],[291,980],[581,986],[384,1142],[450,1144],[130,1088],[459,1274],[119,1185]],float)
W=np.array([6,6,6,6,4,5,5,4,10],float)
def basis(q):
 C=q[:3];az,pitch,roll=q[3:6];F=np.array([math.cos(pitch)*math.cos(az),math.cos(pitch)*math.sin(az),math.sin(pitch)]);R=np.array([math.sin(az),-math.cos(az),0]);U=np.cross(R,F)
 return C,R*math.cos(roll)+U*math.sin(roll),U*math.cos(roll)-R*math.sin(roll),F

def project(P,q):
 C,R,U,F=basis(q);d=np.array(P)-C;x=d@R;y=d@U;z=d@F;rad=np.hypot(x,y);theta=np.arctan2(rad,z);k=q[8];rr=np.tan(k*theta)/k if k>1e-7 else theta;ff=1920*q[6]/36
 return np.c_[540+ff*rr*x/np.maximum(rad,1e-12),960+1920*q[7]-ff*rr*y/np.maximum(rad,1e-12)]
def ray(pixel,q):
 C,R,U,F=basis(q);f=1920*q[6]/36;u=(pixel[0]-540)/f;v=(960+1920*q[7]-pixel[1])/f;r=math.hypot(u,v);k=q[8];theta=math.atan(r*k)/k if k>1e-7 else r
 return F*math.cos(theta)+(R*u+U*v)*(math.sin(theta)/max(r,1e-12))
C=np.array([1.5943166,-5.1914272,1.2266039]);F=np.array([-.3166186,.8825061,.3477581]);I=np.r_[C,math.atan2(F[1],F[0]),math.asin(F[2]),.20031958,18.,-.1909,1.]
lo=np.array([.2,-12,.8,1.3,-.5,-.05,10,-.45,.1]);hi=np.array([5.5,-2,3,2.7,.8,.5,45,.35,1.])
rows=[]
for mode in ['car_only','car_world_vertical','car_pole']:
 for kval in [.2,.5,1.]:
  ini=I.copy();ini[8]=kval
  def fun(q):
   err=((project(P,q)-O)/W[:,None]).ravel().tolist()
   if mode=='car_world_vertical':
    vv=ray([15,943],q);t=(.14-q[2])/(vv[2] if abs(vv[2])>1e-5 else -1e-5);base=q[:3]+t*vv;top=base+[0,0,6.5];v=project([top],q)[0]-[176,485]
    err.extend(v/15);err.append(max(0,-t)/2)
   if mode in ('car_world_vertical','car_pole'):
    v=ray([534,580],q);p=q[:3]+v*30;uv=project([p,p+[0,0,-6]],q);slope=(uv[1,0]-uv[0,0])/(uv[1,1]-uv[0,1]);err.append((slope-.003)/.02)
   err.extend([(q[2]-1.7)/2,(q[6]-18)/30,(q[8]-1)/1.5])
   return err
  sol=least_squares(fun,ini,bounds=(lo,hi),max_nfev=1000,ftol=1e-11,xtol=1e-11,gtol=1e-11)
  row={'mode':mode,'start_k':kval,'q':sol.x.tolist(),'cost':sol.cost,'residual_pixels':(project(P,sol.x)-O).tolist()};rows.append(row)
  print(mode,kval,'q',np.round(sol.x,4),'rms',np.sqrt(np.mean(np.array(row['residual_pixels'])**2)),'cost',sol.cost)
  print(np.round(row['residual_pixels'],1).tolist())
Path('/workspace/scratch/59542b6d7087/evidence/campus_camera_r12/DIAGNOSTIC_PROJECTION_FAMILY.json').write_text(json.dumps({'pins':PINS,'observed_candidate':O.tolist(),'observation_note':'Unverified near/far fog/halos; lens-family feasibility diagnostic only','rows':rows},indent=2))
