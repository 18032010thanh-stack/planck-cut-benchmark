"""Freeze one explicitly requested dual-method render workload for GitHub Actions."""
import hashlib,json,os,re,sys
from pathlib import Path
from reuse_policy import scene_dependencies,quality,freeze_approvals
from scope_policy import validate_production_scope,validate_scope_source_bindings

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for c in iter(lambda:f.read(1048576),b''):h.update(c)
 return h.hexdigest()

p=Path(sys.argv[1] if len(sys.argv)>1 else 'infra/render_request.json')
r=json.loads(p.read_text())
assert r.get('authorized') is True, 'This request is not authorized.'
assert re.fullmatch(r'[A-Za-z0-9_.-]+',r['request_id'])
assert r['stage'] in ('probe','preview','final')
assert set(r['variants'])<= {'V1','V2'} and len(r['variants'])>0
for key in ['total_frames','fps','width','height','samples','chunk_frames','max_parallel']:
 assert isinstance(r[key],int) and r[key]>0,key
assert r['max_parallel']<=20, 'Project cap follows the reviewed standard-runner concurrency ceiling; actual allocation remains scheduler-controlled.'
r.setdefault('render_timeout_minutes',180)
assert type(r['render_timeout_minutes']) is int and 1<=r['render_timeout_minutes']<=180, 'Render timeout must be an integer from1 through180 minutes.'
scope_decision=validate_production_scope(r)
if r['stage']=='final':
 gate=json.loads(Path(r['quality_gate_path']).read_text())
 for variant in r['variants']:
  assert gate[variant]['graphics']=='PASS' and gate[variant]['motion']=='PASS' and gate[variant]['full_preview']=='PASS',f'{variant} needs actual visual and motion review.'
 assert r.get('quality_gate_evidence'), 'Final needs evidence references.'
frames=r.get('frames')
if r['stage']=='probe' or r.get('production_partition'):
 assert isinstance(frames,list) and frames and all(isinstance(f,int) and 1<=f<=r['total_frames'] for f in frames)
 frames=sorted(set(frames))
else:
 frames=list(range(1,r['total_frames']+1))
source={}
for base in ['V1','V2','shared','infra']:
 if Path(base).exists():
  for f in sorted(Path(base).rglob('*')):
   if f.is_file() and not any(x in f.parts for x in ['__pycache__','outputs','cache','artifacts']):
    if f.suffix in ('.py','.json','.sh','.txt','.npz','.cjs','.mjs','.wasm','.blend','.fbx','.glb','.gltf','.obj','.mtl','.png','.jpg','.jpeg','.wav','.mp3','.m4a','.ogg','.ttf','.zip') and f.stat().st_size<200_000_000:source[str(f)]=sha(f)
source_id=hashlib.sha256(json.dumps(source,sort_keys=True).encode()).hexdigest()
variant_source_ids={};variant_dependency_hashes={}
for variant in r['variants']:
 dependency=scene_dependencies(source,r,variant);variant_dependency_hashes[variant]=dependency
 variant_source_ids[variant]=hashlib.sha256(json.dumps({'files':dependency,'quality':quality(r,variant)},sort_keys=True).encode()).hexdigest()
validate_scope_source_bindings(scope_decision,variant_source_ids)
approved_reuse=freeze_approvals(r,source,variant_source_ids,dependency_hashes=variant_dependency_hashes)
assert type(r.get('auxiliary_render',False)) is bool
assert type(r.get('save_blend_once',False)) is bool
assert type(r.get('chunk_by_shot',False)) is bool
shot_ranges=[]
if r.get('chunk_by_shot'):
 shot_ranges=json.loads(Path('shared/reference_spec.json').read_text())['shots']
 covered=[f for shot in shot_ranges for f in range(shot['start'],shot['end']+1)]
 assert covered==list(range(1,r['total_frames']+1)), 'Shot schedule must cover the timeline exactly once and in order'
jobs=[]
for variant in r['variants']:
 chunk=r['chunk_frames'] if r['stage']!='probe' else max(1,r.get('probe_frames_per_job',len(frames)))
 reused={f for approval in approved_reuse if approval['variant']==variant for f in approval['frames']}
 assert reused<=set(frames), 'Reuse approvals must belong to this request timeline'
 selected_frames=r.get('render_frames',{}).get(variant,[f for f in frames if f not in reused])
 assert selected_frames and all(type(f) is int and f in frames for f in selected_frames)
 selected_frames=sorted(set(selected_frames))
 assert not reused.intersection(selected_frames), 'A frame cannot be both newly rendered and selectively reused'
 if shot_ranges:
  groups=[[f for f in selected_frames if shot['start']<=f<=shot['end']] for shot in shot_ranges]
  groups=[group for group in groups if group]
 else:groups=[selected_frames]
 batches=[group[i:i+chunk] for group in groups for i in range(0,len(group),chunk)]
 assert [f for batch in batches for f in batch]==selected_frames, 'Chunk planning changed frame coverage or order'
 for i,selected in enumerate(batches):
  jobs.append({'id':f'{variant}-{i:03d}','variant':variant,'frames':selected,'start':selected[0],'end':selected[-1],
               'auxiliary':bool(r.get('auxiliary_render',False) and 155 in selected),
               'save_scene':bool(r.get('save_blend_once',False) and i==0)})
priority=r.get('priority_frames',[])
assert isinstance(priority,list) and all(type(f) is int and 1<=f<=r['total_frames'] for f in priority)
def job_order(job):
 matching=[i for i,f in enumerate(priority) if f in job['frames']]
 return (min(matching) if matching else len(priority)+int(job['id'].rsplit('-',1)[1]),job['variant'])
jobs.sort(key=job_order)
plan={'request':r,'source_hashes':source,'source_id':source_id,'variant_source_ids':variant_source_ids,
      'dependency_schema':2,'variant_dependency_hashes':variant_dependency_hashes,'approved_reuse':approved_reuse,
      'jobs':jobs,'active_scope_decision':scope_decision,'git_sha':os.environ.get('GITHUB_SHA'),'run_id':os.environ.get('GITHUB_RUN_ID'),
      'run_attempt':os.environ.get('GITHUB_RUN_ATTEMPT')}
Path('render_plan.json').write_text(json.dumps(plan,indent=2))
output={'matrix':json.dumps({'include':[{'id':j['id'],'variant':j['variant']} for j in jobs]},separators=(',',':')),'variants':json.dumps(r['variants'],separators=(',',':')),'parallel':r['max_parallel'],'render_timeout_minutes':r['render_timeout_minutes'],'stage':r['stage'],'request_id':r['request_id']}
output['dependency_profile']=r.get('dependency_profile','legacy_dual_v2')
output['production_partition']='true' if r.get('production_partition') else 'false'
output['plan_artifact_name']='dreamhouse-plan-'+os.environ.get('GITHUB_RUN_ID','local')+'-'+os.environ.get('GITHUB_RUN_ATTEMPT','0')
if output['dependency_profile']=='foundation_v3':
 from foundation_v3 import asset_cache_key
 output['assets_cache_key']=asset_cache_key()
else:output['assets_cache_key']='legacy-per-variant-key'
if os.environ.get('GITHUB_OUTPUT'):
 with open(os.environ['GITHUB_OUTPUT'],'a') as f:
  for k,v in output.items():f.write(f'{k}={v}\n')
print(json.dumps({'request_id':r['request_id'],'stage':r['stage'],'jobs':len(jobs),'variants':r['variants'],'frames_per_variant':len(frames),'source_id':source_id},indent=2))
