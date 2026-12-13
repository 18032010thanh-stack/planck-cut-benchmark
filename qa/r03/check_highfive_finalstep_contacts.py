from pathlib import Path
import json,math,hashlib
root=Path(__file__).resolve().parents[2];p=root/'qa/r03/highfive_finalstep_shutter.json';j=json.loads(p.read_text());polys=j['polygons599']
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def crossing(a,b,c,d):
 return cross(a,b,c)*cross(a,b,d)<-1e-9 and cross(c,d,a)*cross(c,d,b)<-1e-9
def selfx(poly):
 n=len(poly);out=[]
 for i,(a,b) in enumerate(zip(poly,poly[1:]+poly[:1])):
  if math.dist(a,b)<1e-8:continue
  for k in range(i+2,n):
   if i==0 and k==n-1:continue
   c,d=poly[k],poly[(k+1)%n]
   if crossing(a,b,c,d):out.append([i,k])
 return out
def inside(x,y,poly):
 result=False
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:result=not result
 return result
bad={name:selfx(poly) for name,poly in polys.items()};bad={k:v for k,v in bad.items() if v}
def byend(s):return next(v for k,v in polys.items() if k.endswith(s+' fill'))
palm=byend('contact clasp palm');hero=byend('final599 contact bent sleeve');friend=byend('final599 contact bent far forearm')
areas={}
for name,part in [('hero_wrist_to_palm',hero),('friend_wrist_to_palm',friend)]:
 lo=[max(min(q[i] for q in part),min(q[i] for q in palm)) for i in (0,1)];hi=[min(max(q[i] for q in part),max(q[i] for q in palm)) for i in (0,1)]
 count=0
 for ix in range(max(0,math.ceil((hi[0]-lo[0])/.2))):
  for iy in range(max(0,math.ceil((hi[1]-lo[1])/.2))):
   x,y=lo[0]+(ix+.5)*.2,lo[1]+(iy+.5)*.2
   if inside(x,y,part) and inside(x,y,palm):count+=1
 areas[name]=round(count*.04,3)
print('POLYGON_SELF_INTERSECTIONS',bad);print('PALM_OVERLAP_AREA_PX2',areas)
receipt={'status':'PASS' if not bad and all(v>1 for v in areas.values()) else 'FAIL','sampled_fill_count':len(polys),'sampling_per_cubic_segment':16,'self_intersections':bad,'contact_overlap_area_canvas_px2':areas,'contact_area_sampling_step_px':.2,'source_sha256':{str(q.relative_to(root)):hashlib.sha256(q.read_bytes()).hexdigest() for q in [root/'V2/foundation/art_v3/motion.py',root/'V2/foundation/art_v3/highfive_final_step.py']},'limitations':'Native geometry only; no local render; actual599 visual validation pending. Single primary sole per actor is calibrated to floor; farther shoe depth is authored perspective.'}
(root/'qa/r03/highfive_finalstep_contacts.json').write_text(json.dumps(receipt,indent=2)+'\n');assert receipt['status']=='PASS'
