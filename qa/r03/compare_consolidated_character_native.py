"""Compare actual build-only character evidence; never render or forge a frame.

The complete23-shot pass was frozen before the later12–14 eye/brow addition.
An exact fresh S02 build replaces only that shot's rows; its source delta is
declared explicitly. Character Bible metadata is embedded but not executed.
"""
import argparse,ast,hashlib,json
from pathlib import Path

p=argparse.ArgumentParser();p.add_argument('--directory',required=True);p.add_argument('--output',required=True);a=p.parse_args()
r=Path(a.directory)
names=['baseline_combined_native.json','proposal_combined_native.json','baseline_s02_entry_native.json','proposal_s02_entry_native.json']
docs=[json.loads((r/n).read_text())for n in names];b,p,be,pe=docs
assert len(b['shots'])==len(p['shots'])==23
assert [s['shot']for s in be['shots']]==[s['shot']for s in pe['shots']]==['S02']
assert b['source_sha256']==be['source_sha256']
late_delta=[n for n in p['source_sha256']if p['source_sha256'][n]!=pe['source_sha256'][n]]
assert set(late_delta)=={'V2/foundation/art_v3/terminal_actions.py','V2/foundation/art_v3/character_bible.json'}
assert b['state_table']==p['state_table']==be['state_table']==pe['state_table']
def rows(doc,entry):
    shots=[s for s in doc['shots']if s['shot']!='S02']+entry['shots']
    return {(s['shot'],x['frame'],x['subframe']):x for s in shots for x in s['samples']}
B=rows(b,be);P=rows(p,pe);assert B.keys()==P.keys()
scope=set(pe['expected_correction_union'])
changes=[k for k in B if B[k]['visual_geometry_sha256']!=P[k]['visual_geometry_sha256']]
outside_center=[k for k in changes if k[1]not in scope and k[2]==0]
outside_subframe=[k for k in changes if k[1]not in scope and k[2]!=0]
assert not outside_center
assert all(not B[k]['motion_blur_enabled']and not P[k]['motion_blur_enabled']for k in outside_subframe)
camera_changes=[k for k in B if B[k]['camera_sha256']!=P[k]['camera_sha256']]
active_root_changes=[k for k in B if B[k]['active_root_sha256']!=P[k]['active_root_sha256']]
outside_active_roots=[k for k in active_root_changes if k[1]not in scope and k[2]==0]
cache=[s['shot']for s,t in zip(b['shots'],p['shots'])if s['cache_order']!=t['cache_order']]
assert not camera_changes and not outside_active_roots and not cache
blur_by_shot={shot:sorted({x['motion_blur_enabled']for k,x in B.items()if k[0]==shot})for shot in sorted({k[0]for k in B})}
# Reuse the established geometric sampling functions without executing that
# historical command-line script's own comparison or rewriting its evidence.
old=Path(__file__).with_name('compare_terminal_native.py').read_text();tree=ast.parse(old)
functions=ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in {'polygon','cross','intersects'}],type_ignores=[])
import re
ns={'re':re};exec(compile(functions,'existing topology functions','exec'),ns)
prefixes=('S01 terminal','S02 terminal','S03 terminal','S04 cheek','S04 lowered','S04 authored mouth','S06 late','S06 cup','S06 low cup','AB floorwork','AB tub rim','AB floor crouch')
fills={}
for row in P.values():
    for layer in row.get('layers',[]):
        if layer['role']=='flat authored fill'and layer['label'].startswith(prefixes):fills[(layer['label'],layer['source_path'])]=layer
checks=[]
for(label,path),layer in fills.items():
    v=ns['polygon'](path);n=len(v);hits=[]
    for i in range(n):
        for j in range(i+1,n):
            if j==i+1 or(i==0 and j==n-1):continue
            if ns['intersects'](v[i],v[(i+1)%n],v[j],v[(j+1)%n]):hits.append([i,j])
    area=abs(sum(v[i][0]*v[(i+1)%n][1]-v[(i+1)%n][0]*v[i][1]for i in range(n))/2)
    checks.append({'label':label,'area':area,'positive_area':area>1e-6,'strict_self_intersections':hits})
assert all(c['positive_area']and not c['strict_self_intersections']for c in checks),[c for c in checks if not c['positive_area']or c['strict_self_intersections']]
out={'schema':1,'status':'NATIVE_CHARACTER_SCOPE_AND_TOPOLOGY_PASS_REQUIRES_GITHUB_VISUAL_QA','rendered':False,'input_sha256':{n:hashlib.sha256((r/n).read_bytes()).hexdigest()for n in names},'composition':'Complete23-shot baseline/proposal plus fresh exactS02 baseline/proposal after bounded12–14 addition; no unseen synthetic image or interpolated frame','all_shots':23,'integer_frames':599,'evaluated_samples':len(B),'expected_character_scope':sorted(scope),'changed_integer_frames':sorted({k[1]for k in changes if k[2]==0}),'outside_scope_integer_changes':outside_center,'outside_scope_subframe_changes':outside_subframe,'motion_blur_enabled_by_shot':blur_by_shot,'subframe_qualification':'Every disclosed outside-scope off-center difference is in an actual shot with motion blur disabled. Those off-center states do not contribute to its center-only beauty; they are not claimed identical. All outside-scope samples in motion-blurred shots remain identical. Re-enable blur only after a new source-bound reuse assessment.','camera_changes':camera_changes,'active_root_changes':active_root_changes,'outside_scope_active_root_changes':outside_active_roots,'state_cache_order_changes':cache,'state_table_unchanged':True,'late_source_delta':late_delta,'late_source_delta_scope':{'terminal_actions.py':'Only S02entry12–14 lids/brows, preserving all mouth/head geometry and the existing33–35phase','character_bible.json':'Registry metadata only; included in SOURCE_SNAPSHOT, never imported or executed by scene construction'},'final_embedded_source_sha256':pe['source_sha256'],'new_fill_topology':checks,'limitations':['Geometry/material/visibility/camera hashes and sampled paths are native build evidence, not a visual approval.','S12 contact/occlusion comes from the separate combined environment report with real prop meshes.','Final root integration has separate camera/environment patches and requires its own exact source closure/reuse binding.']}
output=Path(a.output);output.write_text(json.dumps(out,indent=2)+'\n')
samples={'schema':1,'inputs':out['input_sha256'],'baseline_source':b['source_sha256'],'full_proposal_source_before_lateS02':p['source_sha256'],'final_source':pe['source_sha256'],'rows':[{'shot':k[0],'frame':k[1],'subframe':k[2],'baseline':{n:v for n,v in B[k].items()if n!='layers'},'proposal':{n:v for n,v in P[k].items()if n!='layers'}}for k in sorted(B)]}
output.with_name('consolidated_character_native_samples.json').write_text(json.dumps(samples,indent=2)+'\n')
print(json.dumps({k:out[k]for k in ['status','integer_frames','evaluated_samples','changed_integer_frames','outside_scope_integer_changes','outside_scope_subframe_changes']}));print('checked_new_fills',len(checks))
