"""Geometry tests only; they cannot establish aesthetic quality or actual contact visibility."""
import json,time
from pathlib import Path
from solve import *
out=Path('motion-proof');out.mkdir(exist_ok=True)
cases=[('canonical',(0,0,0),1.55,0,1),('held_out_mirror',(-2.38,12.15,0),1.43,.08,-1),('held_out_low',(1.485,5.216,.12),1.38,.13,1)]
report=[]
for name,origin,shaft,low,d in cases:
 t=time.perf_counter()
 poses=[sample(i/100,origin,shaft,low,d) for i in range(101)]
 m={k:max(metrics(p)[k] for p in poses) for k in metrics(poses[0])}
 drift=max(length(sub(a,b)) for p in poses for a,b in zip(p['feet'],poses[0]['feet']))
 assert all(v<1e-7 for v in m.values()),m
 assert drift<1e-7
 assert all(abs(poses[0]['joints'][k][i]-poses[-1]['joints'][k][i])<1e-7 for k in poses[0]['joints'] for i in range(3))
 report.append(dict(case=name,phases=len(poses),max_foot_drift_m=drift,**m,solver_ms=round((time.perf_counter()-t)*1000,3)))
 (out/(name+'.json')).write_text(json.dumps(poses,indent=1))
try:solve_joint((0,0,0),(2,0,0),.333,.318,(0,0,1))
except ValueError:pass
else:raise AssertionError('unreachable target accepted')
try:sample(.5,shaft_length=3)
except ValueError:pass
else:raise AssertionError('out-of-envelope tool accepted')
# Source-derived baseline: five known stale records, reconstruct old top from first grip and brush.
old=[]
for scene,frames in [('S12',[263]),('S13',[352,353,357,358])]:
 rows=json.loads(Path('stage/data',scene+'.json').read_text())
 for r in rows:
  if r['frame'] not in frames:continue
  tip=tuple(r['brush']);g0,g1=map(tuple,r['contact'])
  top=mul(sub(g0,mul(tip,.223)),1/.777)
  bottom=add(tip,(0,0,.055))
  old.append(dict(scene=scene,frame=r['frame'],old_max_axis_error_mm=1000*max(axis_distance(g,bottom,top) for g in (g0,g1))))
assert len(old)==5
index=[]
for file in sorted(Path('stage/data').glob('S*.json')):
 rows=json.loads(file.read_text())
 for r in rows:
  index.append(dict(scene=file.stem,frame=r['frame'],action=r.get('action'),target=r.get('target'),support=r.get('support'),source_commit=DB['source_commit'],status='UNREVIEWED_R5_EXAMPLE'))
(out/'R5_example_index.json').write_text(json.dumps(index,indent=1))
result=dict(status='GEOMETRY_PASS_NOT_VISUAL_PASS',candidate_templates=1,phase_checks=sum(r['phases'] for r in report),cases=report,source_examples_indexed=len(index),baseline_five_stale_records=old,negative_tests=2,limitations='Not a render speed or quality benchmark. R5 examples remain candidates; world constraints only, not visible contour or collision verification.')
(out/'receipt.json').write_text(json.dumps(result,indent=2))
print('MOTION_MASTER_RECEIPT '+json.dumps(result),flush=True)
