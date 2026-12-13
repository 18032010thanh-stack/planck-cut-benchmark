"""Exact S06 incremental native check against the previously frozen art patch."""
import ast,hashlib,json,re
from pathlib import Path

r=Path('/workspace/scratch/231011631f2a/r03_terminal_draft')
paths=[r/'baseline_s06_incremental_native.json',r/'proposal_s06_incremental_native.json']
b,p=[json.loads(x.read_text())for x in paths]
assert [x['shot']for x in b['shots']]==[x['shot']for x in p['shots']]==['S06']
assert b['state_table']==p['state_table']
assert b['shots'][0]['cache_order']==p['shots'][0]['cache_order']
delta=[n for n in b['source_sha256']if b['source_sha256'][n]!=p['source_sha256'][n]]
assert set(delta)=={'V2/foundation/art_v3/terminal_actions.py','V2/foundation/art_v3/character_bible.json'}
B={(x['frame'],x['subframe']):x for x in b['shots'][0]['samples']}
P={(x['frame'],x['subframe']):x for x in p['shots'][0]['samples']}
assert B.keys()==P.keys()
scope=set(range(86,89))|set(range(90,93))|set(range(95,98))|set(range(104,108))
changes=[k for k in B if B[k]['visual_geometry_sha256']!=P[k]['visual_geometry_sha256']]
outside=[k for k in changes if k[0]not in scope]
assert sorted(k[0]for k in changes if k[1]==0)==sorted(scope)
assert all(k[1]!=0 and not B[k]['motion_blur_enabled']and not P[k]['motion_blur_enabled']for k in outside)
assert all(B[k]['camera_sha256']==P[k]['camera_sha256']for k in B)
active_root_changes=[k for k in B if B[k]['active_root_sha256']!=P[k]['active_root_sha256']]
assert all(k[1]!=0 and not B[k]['motion_blur_enabled']and not P[k]['motion_blur_enabled']for k in active_root_changes)
tree=ast.parse(Path(__file__).with_name('compare_terminal_native.py').read_text())
fns=ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in {'polygon','cross','intersects'}],type_ignores=[])
ns={'re':re};exec(compile(fns,'existing topology functions','exec'),ns)
fills={(x['label'],x['source_path']):x for row in P.values()for x in row.get('layers',[])if x['role']=='flat authored fill'and x['label'].startswith(('S06 entry','S06 observed blink'))}
checks=[]
for(label,path),layer in fills.items():
 v=ns['polygon'](path);n=len(v);hits=[]
 for i in range(n):
  for j in range(i+1,n):
   if j==i+1 or(i==0 and j==n-1):continue
   if ns['intersects'](v[i],v[(i+1)%n],v[j],v[(j+1)%n]):hits.append([i,j])
 area=abs(sum(v[i][0]*v[(i+1)%n][1]-v[(i+1)%n][0]*v[i][1]for i in range(n))/2)
 checks.append({'label':label,'area':area,'strict_self_intersections':hits})
assert all(x['area']>0 and not x['strict_self_intersections']for x in checks)
stable_layers=[]
for f in [86,87,88,89,90,95,104,105,106,107,108,112,113,117]:
 old={x['label']+'|'+x['role']:x for x in B[(f,0)].get('layers',[])}
 new={x['label']+'|'+x['role']:x for x in P[(f,0)].get('layers',[])}
 for n in old.keys()&new.keys():
  assert old[n]==new[n],(f,n)
  stable_layers.append([f,n])
hem=next(x for x in P[(86,0)]['layers']if x['label']=='S06 entry continuous long hoodie'and x['role']=='flat authored fill')
trousers=next(x for x in P[(86,0)]['layers']if x['label']=='S06 entry trousers below curved hem'and x['role']=='flat authored fill')
assert hem['screen_bbox540'][3]>950 and trousers['screen_bbox540'][3]>960
out={'schema':1,'status':'S06_INCREMENT_NATIVE_PASS_PENDING_GITHUB_VISUAL_QA','rendered':False,'parent_patch_sha256':'135f429f682449b2a6f4fe5bee735e80859c4c7017bc6f4ec864fef9cd49ad8b','increment_patch':'r03_terminal_draft/s06_complete_phase_increment.patch','increment_patch_sha256':hashlib.sha256((r/'s06_complete_phase_increment.patch').read_bytes()).hexdigest(),'inputs':{str(x):hashlib.sha256(x.read_bytes()).hexdigest()for x in paths},'source_delta':delta,'final_embedded_source_sha256':p['source_sha256'],'evaluated_samples':len(B),'changed_integer_frames':sorted(scope),'outside_scope_integer_changes':[],'outside_scope_subframe_changes':outside,'actual_S06_motion_blur':False,'subframe_qualification':'Disclosed off-center boundary changes do not contribute to this motion-blur-disabled shot. No claim of identical off-center states. Re-enable blur only with a new reuse assessment.','camera_changes':[],'active_root_changes':active_root_changes,'active_root_center_changes':[],'state_table_unchanged':True,'state_cache_order_unchanged':True,'shared_visible_layer_records_exact':len(stable_layers),'new_fill_topology':checks,'hem_bbox540':hem['screen_bbox540'],'trousers_bbox540':trousers['screen_bbox540'],'reference_timeline':{'86':'closed eye cross arms','87-88':'open weighted eyes low brows cross arms','89':'shrug grin','90-92':'shrug closed mouth','93-112':'shrug grin','104-105':'closed-eye blink','113-114':'new mild-view narrow grin/cupped hands','115-117':'new mild-view closed mouth/lower cups'},'limitations':['No local rendering performed. Native topology and bounds are not a visual pass.','The source has narrower tooth exposures95–98/104–112; the accepted existing grin drawing is retained as the same class, per scoped correction.','The small original palm rise89–92 differs from the reference held gesture; recorded residual, unchanged in this patch.','Only terminal_actions S06 conditional code and Bible registry changed; earlier full23-shot native evidence remains applicable to all other shot-specific code paths.']}
dest=Path(__file__).with_name('s06_incremental_native_report.json');dest.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:out[k]for k in ['status','changed_integer_frames','outside_scope_subframe_changes','shared_visible_layer_records_exact','hem_bbox540','trousers_bbox540']}))
