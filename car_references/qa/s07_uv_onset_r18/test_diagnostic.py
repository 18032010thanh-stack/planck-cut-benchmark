"""Pure meaningful gates/projection checks. No Blender or image finishing."""
from pathlib import Path
import ast
import copy
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import types
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'car_references/infra'))
from car_references.infra import phone_road_uv_onset_r18 as uv
from car_references.infra.s07_uv_onset_diagnostic_r18 import FLAG,CANARY_FRAMES,recipe,warp_weight,validate_request
from car_references.infra import assemble_motion,assemble_video
from car_references.infra.render_job import DRIVER
from plan import make_plan,validate_request as validate_full

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

checks=[]
def check(name, function):
    function()
    checks.append(name)

def rejects(function):
    try:
        function()
    except (ValueError,RuntimeError,TypeError,KeyError):
        return
    raise AssertionError('Expected fail-closed rejection')

request_path=ROOT/'car_references/qa/stage2_20261214/AP_INACTIVE_REQUEST.json'
request=json.loads(request_path.read_text())
assert validate_request(request) and validate_full(request)
plan=make_plan(request_path)
assert len(plan['jobs'])==5 and len(plan['request']['frames'])==13
assert plan['asset_count']==37
assert min(j['timeout_minutes']*60-sum(j['frame_reservation_seconds']) for j in plan['jobs'])>=600
checks.append('AP_full_planner_13_frames_5_jobs_37_assets_headroom')
for name,key,value in [
    ('ordinary_stage','stage','env_motion'),('final_stage','stage','final'),
    ('unsaved','save_blend',False),('unsupported_frame',FLAG,[142]),
    ('bool_frame',FLAG,[True]),('duplicate_frames',FLAG,[141,141]),
    ('unsorted_frames',FLAG,[143,141]),('string_frame',FLAG,['141']),
    ('empty_frames',FLAG,[]),('nonlist_frames',FLAG,'141'),
    ('native_override','native_shot_overrides',{'141':7}),
    ('audit_override','audit_mode',True),('actors','character_activation',{'enabled':True}),
    ('old_operator_collision','s07_semantic_transition_frames',[145]),
    ('method_collision','character_method_diagnostic_frames',[141]),
    ('probe_collision','component_probe_frames',[143]),
    ('other_diagnostic_collision','s24_front_shell_diagnostic_frames',[147]),
    ('missing_requested_frame','frames',[x for x in request['frames']if x!=141]),
]:
    q=copy.deepcopy(request);q[key]=value
    check('reject_'+name,lambda q=q:rejects(lambda:validate_request(q)))
for f in (116,309,534,622):
    q=copy.deepcopy(request);q.pop(FLAG);q['frames']=[f];q['character_method_diagnostic_frames']=[f]
    q['chunks']=[{'frames':[f],'timeout_minutes':25,'frame_reservation_seconds':[400]}]
    validate_full(q)
checks.append('method_allowed_set_116_309_534_622_retains_research_stage')

def builder_prefix(source):
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='build_scene')
    keep=[]
    for stmt in fn.body:
        if isinstance(stmt,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='scene'for t in stmt.targets):
            break
        keep.append(copy.deepcopy(stmt))
    keep.append(ast.parse("return {k:locals_copy[k] for k in ('shot','start','end','environment','state','u','raw_progress')}").body[0])
    keep.insert(-1,ast.parse('locals_copy=locals()').body[0])
    fn=copy.deepcopy(fn);fn.body=keep
    names={'SHOT_ROWS','FRAME_COUNT','PHONE_ROAD_BLEND_WEIGHTS','BLACK_FRAMES'}
    constants=[copy.deepcopy(n)for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id in names for t in n.targets)]
    helper=[copy.deepcopy(n)for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in ('_shot','_clamp')]
    module=ast.fix_missing_locations(ast.Module(body=constants+helper+[fn],type_ignores=[]));ns={};exec(compile(module,'<pure_builder_prefix>','exec'),ns);return ns['build_scene']

environment=ROOT/'car_references/video01/environment.py'
old_environment=subprocess.check_output(['git','show','HEAD:car_references/video01/environment.py'],cwd=ROOT,text=True)
old_builder=builder_prefix(old_environment);new_builder=builder_prefix(environment.read_text())
for f in range(623):
    assert new_builder(f)==old_builder(f)
for f in range(144,152):
    for shot in (7,8):assert new_builder(f,shot_override=shot)==old_builder(f,shot_override=shot)
checks.append('all623_ordinary_scene_routing_and_progress_identical_to_published_head')
for f in (141,143):
    for shot in (7,8):
        rejects(lambda f=f,shot=shot:new_builder(f,shot_override=shot))
        if f == 141 and shot == 8:
            rejects(lambda:new_builder(141,shot_override=8,s07_uv_onset_diagnostic=True))
        else:
            result=new_builder(f,shot_override=shot,s07_uv_onset_diagnostic=True)
            assert result['shot']==shot
for f in (139,140,142,144,146,148,150,152,534):
    rejects(lambda f=f:new_builder(f,s07_uv_onset_diagnostic=True))
checks.append('early_overrides_require_explicit_six_frame_diagnostic_flag')

driver=ast.parse(DRIVER)
fn=copy.deepcopy(next(n for n in ast.walk(driver) if isinstance(n,ast.FunctionDef)and n.name=='crossfade_recipe'))
ns={'request':request,'record_json':lambda x:json.loads(json.dumps(x))}
exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'<actual_driver_recipe>','exec'),ns)
for f in CANARY_FRAMES:
    result={'transition_recipe':recipe(f),'pose_diagnostic_only':True,'s07_uv_onset_diagnostic':{'enabled':True}}
    assert ns['crossfade_recipe'](result,f)==recipe(f)
    bad=copy.deepcopy(result);bad['pose_diagnostic_only']=False
    rejects(lambda bad=bad,f=f:ns['crossfade_recipe'](bad,f))
checks.append('actual_driver_requires_explicit_diagnostic_recipe_and_flag')
snapshot_fn=next(n for n in ast.walk(driver) if isinstance(n,ast.FunctionDef)and n.name=='render_native_scene')
snapshot_statements=[];started=False
for stmt in snapshot_fn.body:
    if isinstance(stmt,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='snapshot_key'for t in stmt.targets):started=True
    if started:
        if isinstance(stmt,ast.If)and "request['save_blend']" in ast.unparse(stmt.test):break
        snapshot_statements.append(copy.deepcopy(stmt))
snapshot_code=compile(ast.fix_missing_locations(ast.Module(body=snapshot_statements,type_ignores=[])),'<actual_snapshot_key>','exec')
keys=[]
for f in CANARY_FRAMES:
    for shot in recipe(f)['native_component_shots']:
        scope={'metadata':{},'metric_r17':False,'single_r18':False,'shot':shot,'frame':f,'request':request};exec(snapshot_code,scope);keys.append(scope['snapshot_key'])
assert len(set(keys))==11 and all('__uv_onset_r18__f'in x for x in keys)
checks.append('eleven_actual_frame_and_shot_snapshot_keys_unique_zero141_omits_incoming')

with tempfile.TemporaryDirectory()as tmp:
    p=Path(tmp)/'plan.json';p.write_text(json.dumps(plan))
    rejects(lambda:assemble_video.load_plan(p))
    rejects(lambda:assemble_motion.inputs(p,[],Path(tmp),141,141))
checks.append('both_actual_assemblers_reject_diagnostic_plan')
rejects(lambda:uv.finish(None,None,[],141,None))
checks.append('local_image_finishing_rejected_before_image_access')
uv._check_pins();checks.append('unchanged_R14_TPS_and_capture_source_pins')

evidence=ROOT.parent/'evidence/AL';projection=[];component=None
for chunk in ('F144_F147','F148_F151'):
    path=next((evidence/chunk).glob('car-receipts-*/frame_records.json'))
    for row in json.loads(path.read_text()):
        components=row['transition']['components'];observations,points=uv._pair(components,row['frame_zero_based'])
        c=components[0];inverse,sides,proof=uv.uv_projection(observations[0],c['builder_metadata']['handheld_phone'])
        projection.append({'frame':row['frame_zero_based'],'max_error_px1080':proof['landmark_max_error_px1080'],'condition':proof['condition'],'observation_sha256':proof['source_observation_sha256']})
        component=c
checks.append('all8_actual_AL_native_projection_observations_pass_without_pixels')
for field in ('plan_id','git_sha','run_id','run_attempt'):
    for value in (None,'',False):
        bad=copy.deepcopy(components)
        for c in bad:c['source'][field]=value
        rejects(lambda bad=bad:uv._pair(bad,row['frame_zero_based']))
checks.append('reject_jointly_missing_empty_or_boolean_producer_fields')
for value in (None,'', 'same-but-not-a-sha256'):
    bad=copy.deepcopy(components)
    for c in bad:
        for field in ('scene_state_sha256_before','scene_state_sha256_after'):
            c['native_transition_semantics'][field]=value
    rejects(lambda bad=bad:uv._pair(bad,row['frame_zero_based']))
    rejects(lambda bad=bad:uv.uv_projection(bad[0]['native_transition_semantics'],bad[0]['builder_metadata']['handheld_phone']))
checks.append('reject_jointly_absent_or_malformed_native_state_hashes_in_pair_and_projection')
source=uv._producer(component)
with patch.dict(uv.os.environ,{'GITHUB_SHA':source['git_sha'],'GITHUB_RUN_ID':str(source['run_id']),'GITHUB_RUN_ATTEMPT':str(source['run_attempt'])}):
    uv._current_producer(source)
    bad=copy.deepcopy(source);bad['run_attempt']=str(int(source['run_attempt'])+1)
    rejects(lambda:uv._current_producer(bad))
checks.append('actual_run_attempt_bound_to_GitHub_environment')
obs=component['native_transition_semantics'];phone=component['builder_metadata']['handheld_phone']
for label,mutate in [
    ('nonfinite_camera',lambda o:o['main_camera']['world_matrix'][0].__setitem__(0,float('nan'))),
    ('plane_residual',lambda o:o['screen_mapping'].__setitem__('all_loop_max_residual_m',3.e-6)),
    ('changed_camera',lambda o:o['main_camera']['world_matrix'][0].__setitem__(3,o['main_camera']['world_matrix'][0][3]+.01)),
    ('source_mask',lambda o:o['screen_mapping'].__setitem__('reference_bounds_or_source_pixels_used',True)),
    ('changed_native_state',lambda o:o.__setitem__('scene_state_sha256_after','different')),
]:
    bad=copy.deepcopy(obs);mutate(bad);rejects(lambda bad=bad:uv.uv_projection(bad,phone));checks.append('reject_'+label)

inverse,sides,proof=uv.uv_projection(obs,phone);h=np.linalg.inv(inverse)
u,q=np.meshgrid(np.linspace(-.25,1.25,61),np.linspace(-.25,1.25,61));coords=np.stack((u,1.-q),axis=-1)
xy=np.concatenate((coords,np.ones(coords.shape[:-1]+(1,))),axis=-1)@h.T;xy=xy[...,:2]/xy[...,2,None]
def baseline_at(weight):
    p=uv.base.SPATIAL_PROFILE
    r2=((xy[...,0]-p['centre_uv'][0])/p['radius_uv'][0])**2+((xy[...,1]-p['centre_uv'][1])/p['radius_uv'][1])**2
    delay=p['delay_floor']+p['central_delay']*np.exp(-r2)+p['lower_delay']*xy[...,1]
    a=uv._smooth((weight-delay)/p['transition_width'])*uv._smooth(weight/p['onset_weight'])
    finish=uv._smooth((weight-.92)/.08);return a*(1.-finish)+finish
previous=np.zeros(u.shape);worst=0.
for f in np.linspace(139,152,261):
    value=uv.uv_alpha(baseline_at(warp_weight(float(f))),coords,float(f),sides)
    worst=min(worst,float((value-previous).min()));assert worst>=-1.e-12
    assert np.isfinite(value).all() and 0.<=value.min()<=value.max()<=1.
    previous=value
assert np.array_equal(previous,np.ones_like(previous))
assert np.array_equal(uv.uv_alpha(np.ones_like(previous),coords,141,sides),np.zeros_like(previous))
checks.append('continuous_261_time_61x61_UV_grid_finite_convex_monotone_exact_endpoints')
expected={144:.10,145:.24,146:.43,147:.64,148:.80,149:.90,150:.96,151:.99}
assert all(warp_weight(f)==w for f,w in expected.items())
checks.append('all8_existing_TPS_integer_weights_unchanged')

out={'schema':'S07_UV_ONSET_R18_PURE_PREFLIGHT','status':'PASS_PURE_GATES_NATIVE_IMAGES_PENDING',
     'checks':checks,'check_count':len(checks),'local_Blender_or_image_finishing':False,
     'actual_geometry_receipts_used_without_opening_images':projection,
     'max_native_reprojection_error_px1080':max(x['max_error_px1080']for x in projection),
     'UV_grid_minimum_temporal_delta':worst,
     'AP_request_sha256':sha(request_path),'AP_frames':len(plan['request']['frames']),'AP_jobs':len(plan['jobs']),
     'source_sha256':{str(p.relative_to(ROOT)):sha(p)for p in [
         ROOT/'car_references/infra/s07_uv_onset_diagnostic_r18.py',
         ROOT/'car_references/infra/phone_road_uv_onset_r18.py',
         ROOT/'car_references/infra/plan.py',ROOT/'car_references/infra/render_job.py',
         ROOT/'car_references/video01/environment.py',ROOT/'car_references/infra/assemble_motion.py',
         ROOT/'car_references/infra/assemble_video.py']},
     'visual_pass':False,'motion_pass':False,'ordinary_activation':False}
path=Path(__file__).with_name('PURE_PREFLIGHT.json');path.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'report':str(path),'checks':len(checks),'max_reprojection_px1080':out['max_native_reprojection_error_px1080'],'AP_jobs':len(plan['jobs'])}))
