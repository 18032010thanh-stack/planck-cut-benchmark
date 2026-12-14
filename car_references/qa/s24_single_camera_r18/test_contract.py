"""Pure source/native-receipt checks; no Blender and no candidate images."""
from pathlib import Path
import ast
import copy
import hashlib
import json
import math
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'car_references/infra'))
from car_references.video01 import s24_camera_basis_r18 as basis
from car_references.video01 import s24_single_camera_r18 as native
from car_references.video01 import reaction_context_refinement as old_camera
from car_references.video01 import departure_trajectory_r13 as s23
from car_references.infra.s24_single_camera_diagnostic_r18 import FLAG,validate_request
from car_references.infra.render_job import DRIVER
from car_references.infra import assemble_motion,assemble_video
from plan import make_plan,validate_request as full_validate

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def reject(fn):
    try:fn()
    except (ValueError,RuntimeError,TypeError,KeyError):return
    raise AssertionError('Expected fail-closed rejection')

checks=[];pins=native.provenance();checks.append('all_basis_context_previous_guard_dependency_pins_exact')
request=json.loads((ROOT/'car_references/qa/stage2_20261214/AP_INACTIVE_REQUEST.json').read_text())
for key in list(request):
    if key.endswith('_diagnostic_frames'):request.pop(key)
frames=[534,546,558,571,573,576,598,599,602,606,614,622]
request.update(frames=frames,stage='env_canary',save_blend=True)
request[FLAG]=frames
request['character_method_diagnostic_frames']=[534,546,558,573,576,622]
request['chunks']=[{'frames':[f],'timeout_minutes':25,'frame_reservation_seconds':[400]}for f in frames]
assert validate_request(request) and full_validate(request)
checks.append('planned_AQ_12_frames_and_six_method_frames_admitted')
for label,key,value in [
    ('motion','stage','env_motion'),('final','stage','final'),('unsaved','save_blend',False),
    ('bool',FLAG,[True]),('float',FLAG,[534.]),('string',FLAG,['534']),('empty',FLAG,[]),
    ('duplicate',FLAG,[534,534]),('unsorted',FLAG,[546,534]),('before_shot',FLAG,[533]),
    ('after_shot',FLAG,[623]),('unrequested',FLAG,[540]),('audit','audit_mode',True),
    ('override','native_shot_overrides',{'534':24}),('actors','character_activation',{'enabled':True}),
    ('probe','component_probe_frames',[534]),('old_camera','s24_metric_camera_diagnostic_frames',[606]),
    ('old_flight','s24_front_flight_diagnostic_frames',[598]),
    ('old_shell','s24_front_shell_diagnostic_frames',[598]),('method_outside_subset','character_method_diagnostic_frames',[571]),
]:
    q=copy.deepcopy(request);q[key]=value;reject(lambda q=q:validate_request(q));checks.append('reject_'+label)
q=copy.deepcopy(request);q['s24_front_bridge_diagnostic_frames']=[598,599,602,606,614,622]
assert validate_request(q);checks.append('explicit_new_front_bridge_composition_admitted')
for f in (116,309,534,546,558,573,576,622):
    q=copy.deepcopy(request);q.pop(FLAG);q['frames']=[f];q['character_method_diagnostic_frames']=[f]
    q['chunks']=[{'frames':[f],'timeout_minutes':25,'frame_reservation_seconds':[400]}];full_validate(q)
checks.append('exact_method_allowlist_extended_without_actor_production_activation')
poses=[basis.camera_pose(float(f))for f in np.linspace(534,622,353)]
assert len({p['location']for p in poses})==len({p['target']for p in poses})==1
for p in poses:
    old=old_camera.camera_pose(p['frame_zero_based'])
    for key in ('lens','roll','shift_x','shift_y','sensor_fit','sensor_height','focus'):assert p[key]==old[key]
checks.append('single_static_camera_full_shot_including_fractional_times_unchanged_optics')
matrix=np.asarray(basis.rigid_matrix());rot=matrix[:3,:3]
assert np.max(abs(rot.T@rot-np.eye(3)))<1e-15 and abs(np.linalg.det(rot)-1.)<1e-15
assert basis.rigid_vector((0,0,-9.81))==(0.,0.,-9.81)
checks.append('licensed_rigid_scale_exact1_and_gravity_preserved')
points=[(-.78,28.7,4.11),(4.27,18.6,3.52),(.84,28,7.26),(2.1,5.2,1.4)]
errors=[]
def project_new(point,frame):
    b=old_camera.camera_basis(frame);d=np.array(point)-np.array(basis.NEW_CAMERA)
    fw,rt,up=[rot@np.asarray(b[k])for k in ('forward','right','up')]
    z=float(d@fw);return np.array([540+b['focal_pixels']*float(d@rt)/z,960-b['focal_pixels']*float(d@up)/z])
for f in range(534,623):
    for point in points:
        expected=np.array(old_camera.project_native(point,f)[:2]);actual=project_new(basis.rigid_point(point),f)
        errors.append(float(np.linalg.norm(actual-expected)))
assert max(errors)<2e-12
checks.append('all89_frame_rigid_projection_preservation_independent_camera_basis')
for t in np.linspace(-1,1,101):
    h=1e-4;p=lambda x:np.array([1+x+.4*x*x,4+2*x-.3*x*x,2+3*x-4.905*x*x])
    numerical=(np.array(basis.rigid_point(p(t+h)))-np.array(basis.rigid_point(p(t-h))))/(2*h)
    assert np.max(abs(numerical-np.array(basis.rigid_vector((1+.8*t,2-.6*t,3-9.81*t)))))<2e-11
checks.append('rigid_flight_velocity_continuity_without_scale_or_new_force')
for bad in (True,533.9,622.1,float('nan')):reject(lambda bad=bad:basis.camera_pose(bad))
reject(lambda:basis.rigid_point((1,2,float('nan'))));reject(lambda:basis.rigid_world_matrix(np.ones((4,4))))
checks.append('nonfinite_scope_and_nonaffine_mapping_rejected')
reject(lambda:native.apply_canary(None,None,534));checks.append('native_application_rejects_local_runtime')

# The preserved failure evidence must remain a failure, independently of new proof.
old_holdout=ROOT/'car_references/qa/s24_ground_camera_r17/CONTEXT_AND_SUPPORT_HOLDOUT.json'
assert sha(old_holdout)=='aacd3854b2cb56deb733a84e1bbadc3ca9dc064ec31836b5d93c3476d5ecf353'
checks.append('original_context_numeric_FAIL_record_unchanged')
driver=ast.parse(DRIVER);render=next(n for n in ast.walk(driver)if isinstance(n,ast.FunctionDef)and n.name=='render_native_scene')
calls={}
for node in ast.walk(render):
    if isinstance(node,ast.Call)and isinstance(node.func,ast.Name):calls.setdefault(node.func.id,[]).append(node.lineno)
assert min(calls['apply_single_camera'])<min(calls['apply_method_canary'])
assert len(calls['verify_single_camera'])>=2
checks.append('actual_driver_camera_before_actor_and_both_native_reopen_checks')
statements=[];started=False
for node in render.body:
    if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='snapshot_key'for t in node.targets):started=True
    if started:
        if isinstance(node,ast.If)and "request['save_blend']" in ast.unparse(node.test):break
        statements.append(copy.deepcopy(node))
code=compile(ast.fix_missing_locations(ast.Module(body=statements,type_ignores=[])),'<actual_driver_snapshot>','exec')
keys=[]
for f in frames:
    scope={'metadata':{'character_method_canary':{}}if f in request['character_method_diagnostic_frames']else{},
           'metric_r17':False,'single_r18':True,'request':request,'shot':'V01_S24','frame':f}
    exec(code,scope);keys.append(scope['snapshot_key'])
assert len(set(keys))==12 and all('__single_camera_r18__f'in k for k in keys)
checks.append('all12_actual_driver_snapshot_keys_unique')
with tempfile.TemporaryDirectory(dir=Path(__file__).parent)as tmp:
    path=Path(tmp)/'request.json';path.write_text(json.dumps(request));plan=make_plan(path)
    pp=Path(tmp)/'plan.json';pp.write_text(json.dumps(plan))
    reject(lambda:assemble_video.load_plan(pp));reject(lambda:assemble_motion.inputs(pp,[],Path(tmp),534,534))
checks.append('actual_assemblers_fail_closed_for_single_camera_plan')

rows=json.loads(next((ROOT.parent/'evidence/AN/F606_F622').glob('car-receipts-*/frame_records.json')).read_text())
actual=[]
for row in rows:
    state=row['builder_metadata']['s24_metric_camera_r17'];copy_state=copy.deepcopy(state);stored=copy_state.pop('state_sha256')
    assert native._sha(copy_state)==stored
    guard=state['mesh_preservation_receipt'];assert guard['immutable_fields_exact']and guard['native_transform_equations_pass']and not guard['failures']
    persist=row['builder_metadata']['s24_metric_camera_r17_persistence'];assert persist['actual_native_save_reopen_performed']and persist['before']==persist['after']
    contact=state['wheel']['evaluated_contact'];assert contact['evaluated_vertex_count']==12670 and contact['penetrating_vertex_count_over_2mm']==0
    matrix_errors=[]
    for value in state['preserved_meshes'].values():
        a=value['authored_transform'];d=value['derived_transform']
        expected=np.array(d['parent_world'])@np.array(a['matrix_parent_inverse'])@np.array(a['matrix_basis'])
        matrix_errors.append(float(np.max(abs(expected-np.array(d['matrix_world'])))))
    assert max(matrix_errors)<2e-6
    actual.append({'frame':row['frame_zero_based'],'PNG_sha256':row['sha256'],'state_sha256':stored,
                  'native_contact':contact,'max_independent_world_equation_error':max(matrix_errors),
                  'max_local_roundoff':max(v['maximum_matrix_local_delta']for v in guard['mesh_checks'].values()),
                  'seller_cash_scale_change_percent':state['seller_cash']['metric_scale_change_percent'],
                  'context_status':state['context_holdout_status'],'actual_reopen':True})
checks.append('AN_three_native_camera_contact_preservation_receipts_independently_rechecked')
paths=[Path(basis.__file__),Path(native.__file__),ROOT/'car_references/infra/s24_single_camera_diagnostic_r18.py',
       ROOT/'car_references/infra/plan.py',ROOT/'car_references/infra/render_job.py',
       ROOT/'car_references/infra/assemble_motion.py',ROOT/'car_references/infra/assemble_video.py',
       ROOT/'car_references/video01/environment.py']
report={'schema':'S24_SINGLE_CAMERA_R18_PURE_CONTRACT_AND_PRIOR_NATIVE_PROOF',
        'status':'PURE_PASS_NEW_HARDWARE_NATIVE_CANARY_PENDING','checks':checks,'check_count':len(checks),
        'new_native_hardware_executed':False,'native_visual_pass':False,'motion_pass':False,
        'local_Blender_or_candidate_image_render':False,'max_rigid_projection_error_px1080':max(errors),
        'frozen_dependency_pins':pins,'source_sha256':{str(p.relative_to(ROOT)):sha(p)for p in paths},
        'AN_original_R17_actual_proof':actual,'original_context_numeric_FAIL_retained':True,
        'hardware_foundation_runtime_gate':'Actual evaluated closed plinths must contain their actual native ground interfaces; mast plinth rebuilt using current support rays, no shared surface moved.'}
out=Path(__file__).with_name('PURE_PREFLIGHT.json');out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'report':str(out),'checks':len(checks),'max_projection_error':max(errors)}))
