"""Compare native build signatures and sample authored fill topology; never render."""
import argparse, hashlib, json, math, re
from pathlib import Path

ap=argparse.ArgumentParser();ap.add_argument('--baseline',required=True);ap.add_argument('--proposal',required=True);ap.add_argument('--output',required=True);a=ap.parse_args()
b=json.loads(Path(a.baseline).read_text());p=json.loads(Path(a.proposal).read_text())
assert len(b['shots'])==len(p['shots'])==23
B={(s['shot'],x['frame'],x['subframe']):x for s in b['shots'] for x in s['samples']}
P={(s['shot'],x['frame'],x['subframe']):x for s in p['shots'] for x in s['samples']}
assert B.keys()==P.keys();scope=set(p['expected_correction_union'])
changed=[list(k) for k in B if B[k]['visual_geometry_sha256']!=P[k]['visual_geometry_sha256']]
outside=[k for k in changed if k[1] not in scope]
roots=[list(k)for k in B if B[k]['root_sha256']!=P[k]['root_sha256']]
cameras=[list(k)for k in B if B[k]['camera_sha256']!=P[k]['camera_sha256']]
cache=[s['shot']for s,t in zip(b['shots'],p['shots']) if s['cache_order']!=t['cache_order']]
assert not outside and not roots and not cameras and not cache
assert b['state_table']==p['state_table']

def polygon(path):
    ts=re.findall(r'[MLCZmlcz]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?',path or'');v=[];i=0;at=(0,0);start=None
    while i<len(ts):
        op=ts[i];i+=1
        if op in ('M','L'):
            at=(float(ts[i]),float(ts[i+1]));i+=2;v.append(at);start=at if op=='M'else start
        elif op=='C':
            q=[(float(ts[i+j]),float(ts[i+j+1]))for j in (0,2,4)];i+=6
            for n in range(1,25):
                t=n/24;u=1-t;v.append(tuple(u**3*at[k]+3*u*u*t*q[0][k]+3*u*t*t*q[1][k]+t**3*q[2][k]for k in(0,1)))
            at=q[2]
        elif op=='Z':
            if v and v[-1]==v[0]:v.pop()
        else:raise AssertionError(op)
    return v

def cross(a,b,c):return(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def intersects(a,b,c,d):return cross(a,b,c)*cross(a,b,d)<-1e-12 and cross(c,d,a)*cross(c,d,b)<-1e-12
fills={}
for s in p['shots']:
 for x in s['samples']:
  for l in x.get('layers',[]):
   if l['label'].startswith(('S01 terminal','S02 terminal','S03 terminal','S04 cheek','S04 lowered','S04 authored mouth')) and l['role']=='flat authored fill':
    fills[(l['label'],l['source_path'])]=l
checks=[]
for (label,path),layer in fills.items():
 v=polygon(path);n=len(v);hits=[]
 for i in range(n):
  for j in range(i+1,n):
   if j==i+1 or(i==0 and j==n-1):continue
   if intersects(v[i],v[(i+1)%n],v[j],v[(j+1)%n]):hits.append([i,j])
 area=abs(sum(v[i][0]*v[(i+1)%n][1]-v[(i+1)%n][0]*v[i][1]for i in range(n))/2)
 checks.append({'label':label,'sample_count':n,'area_canvas_units_squared':area,'strict_self_intersections':hits,'positive_area':area>1e-6})
assert all(not c['strict_self_intersections'] and c['positive_area'] for c in checks),[(c['label'],c['strict_self_intersections'])for c in checks if c['strict_self_intersections']or not c['positive_area']]
visibility={}
for key,x in P.items():
 if key[1]in(9,10,11,12,32,33,35,36,52,53,54,55,56,67,68,69)and key[2]==0:
  visibility[str(key[1])]=[l['label']for l in x.get('layers',[])if l['role']=='flat authored fill'and l['label'].startswith(('S01 terminal','S02 terminal','S03 terminal','S04 cheek','S04 lowered','S04 authored mouth'))]
out={'schema':1,'status':'NATIVE_SCOPE_AND_SAMPLED_TOPOLOGY_PASS_NOT_VISUAL_APPROVAL','rendered':False,'baseline_file_sha256':hashlib.sha256(Path(a.baseline).read_bytes()).hexdigest(),'proposal_file_sha256':hashlib.sha256(Path(a.proposal).read_bytes()).hexdigest(),'shots':23,'integer_frames':599,'total_evaluated_samples':len(B),'expected_scope_frames':sorted(scope),'changed_integer_frames':sorted({k[1]for k in changed if k[2]==0}),'changed_all_samples':changed,'outside_scope_changes':outside,'root_transform_changes':roots,'camera_changes':cameras,'state_cache_order_changes':cache,'state_table_unchanged':True,'outside_scope_and_shutter_samples_unchanged':len(B)-len(changed),'new_fill_topology':checks,'phase_visibility_at_integer_frames':visibility,'limitation':'Native world-curve/material/visibility signatures and sampled fill geometry only. No local render. Visual/source likeness, new stroke joins and actual shading must be reviewed in GitHub production output.'}
Path(a.output).write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:out[k]for k in ('status','shots','integer_frames','total_evaluated_samples','changed_integer_frames','outside_scope_and_shutter_samples_unchanged')}));print('new_fill_count',len(checks))
