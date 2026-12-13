import ast,sys,math,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(HERE.parent/'r05_vehicle_qa'));import audit_front_components as a
v,n,t=a.load(4);part=next(c for c in a.components(v,t) if c['vertices']==553 and c['lo'][1]<-2.15 and c['hi'][1]<-1.7);faces=t[part['face_indices']];loc=np.array([0.,-6.3,1.3]);forward=np.array([-.08,0,1.05])-loc;forward/=np.linalg.norm(forward);right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,forward);focal=1920*43/36
result={}
for label,path in [('R06',HERE/'vehicle_before_r07_front.py'),('CANDIDATE',ROOT/'production/car_references/video01/vehicle.py')]:
 node=next(x for x in ast.parse(path.read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='_clean_intake_position');ns={};exec(compile(ast.Module(body=[node],type_ignores=[]),'pose','exec'),ns);fn=ns[node.name];vertices=np.array([fn(p) for p in v]);tri=vertices[faces];e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];rows=[]
 for y in range(1270,1510):
  d=forward+right*(570-540)/focal-up*(y-960)/focal;d/=np.linalg.norm(d);h=np.cross(d,e2);det=(e1*h).sum(1);ok=np.abs(det)>1e-10;inv=np.zeros_like(det);inv[ok]=1/det[ok];s=loc-tri[:,0];u=inv*(s*h).sum(1);q=np.cross(s,e1);w=inv*(q@d);distance=inv*(e2*q).sum(1);ok&=(u>=0)&(w>=0)&(u+w<=1)&(distance>0)
  rows.append((y,not bool(ok.any())))
 spans=[];start=None
 for y,open_ in rows:
  if open_ and start is None:start=y
  if not open_ and start is not None:spans.append((start,y-1));start=None
 if start is not None:spans.append((start,rows[-1][0]))
 result[label]=spans
print(json.dumps(result));(HERE/'R06B_FRONT_APERTURE_RAY_INTERVALS.json').write_text(json.dumps({'camera_pixel_x':570,'no_blender_render':True,'missed_bumper_paint_pixel_intervals':result},indent=2)+'\n')
