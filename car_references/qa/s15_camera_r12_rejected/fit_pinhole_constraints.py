import numpy as np,json,math
from pathlib import Path
from scipy.optimize import least_squares
D=json.load(open('/workspace/scratch/59542b6d7087/evidence/campus_camera_r12/DIAGNOSTIC_PROJECTION_FAMILY.json'));P=np.array(list(D['pins'].values()));O=np.array(D['observed_candidate']);W=np.array([7,7,7,7,4,5,6,4,12])
def basis(q):
 C=q[:3];az,pitch,roll=q[3:6];F=np.array([math.cos(pitch)*math.cos(az),math.cos(pitch)*math.sin(az),math.sin(pitch)]);R=np.array([math.sin(az),-math.cos(az),0]);U=np.cross(R,F)
 return C,R*math.cos(roll)+U*math.sin(roll),U*math.cos(roll)-R*math.sin(roll),F
def project(P,q):
 C,R,U,F=basis(q);d=np.array(P)-C;z=d@F;f=1920*q[6]/36;return np.c_[540+f*(d@R)/z,960+1920*q[7]-f*(d@U)/z]
def vp(q):
 C,R,U,F=basis(q);f=1920*q[6]/36;return np.array([540+f*R[2]/F[2],960+1920*q[7]-f*U[2]/F[2]])
rows=[]
for lens in [14,16,18,20,22]:
 for roll in [0,.04,.08,.12,.16,.2]:
  for pmin in [-.2,.2,.4]:
   # q=[cx,cy,cz,az,pitch,roll,lens,shift]
   def expand(x):return np.r_[x[:5],roll,lens,x[5]]
   ini=np.array([1.6,-5.2,1.4,1.9,max(.355,pmin+.001),-.19]);lo=[.1,-12,.8,1.3,pmin,-.6];hi=[6,-2,3,2.7,.9,.5]
   def fun(x):
    q=expand(x);return np.r_[((project(P,q)-O)/W[:,None]).ravel(),(x[2]-1.5)/2]
   sol=least_squares(fun,ini,bounds=(lo,hi),max_nfev=250)
   q=expand(sol.x);err=project(P,q)-O;v=vp(q);pole_dx=(900-580)*(v[0]-534)/(v[1]-580);left_dx=(943-485)*(v[0]-176)/(v[1]-485)
   rows.append({'lens':lens,'roll':roll,'pitch_min':pmin,'q':q.tolist(),'cost':sol.cost,'rms':float(np.sqrt(np.mean(err**2))),'front_rms':float(np.sqrt(np.mean(err[4:]**2))),'glass_rms':float(np.sqrt(np.mean(err[:4]**2))),'vp':v.tolist(),'pole_dx_320px':pole_dx,'left_dx_458px':left_dx,'residuals':err.tolist()})
rows.sort(key=lambda r:r['cost'])
Path('/workspace/scratch/59542b6d7087/evidence/campus_camera_r12/DIAGNOSTIC_PINHOLE_PHYSICAL_GRID.json').write_text(json.dumps({'rows':rows},indent=2))
print('best overall')
for r in rows[:8]:print({k:(round(v,3)if isinstance(v,float)else v)for k,v in r.items()if k not in ('q','residuals')},'q',np.round(r['q'],4))
print('pitch>=.4')
for r in sorted([r for r in rows if r['pitch_min']==.4],key=lambda r:r['cost'])[:5]:print({k:(round(v,3)if isinstance(v,float)else v)for k,v in r.items()if k not in ('q','residuals')},'q',np.round(r['q'],4))
