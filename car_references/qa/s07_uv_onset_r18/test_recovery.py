"""Actual-driver admission and independent geometry checks; never renders."""
from pathlib import Path
import ast
import copy
import hashlib
import json
import math
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from car_references.infra.render_job import DRIVER
from car_references.infra.s07_uv_onset_diagnostic_r18 import recipe
from car_references.infra import phone_road_uv_onset_r18 as uv
from car_references.video01 import sunset_early_transition_r19 as early
from car_references.video01 import sunset_joint_camera_r14 as camera
from car_references.video01 import sunset_joint_field_r14 as field

checks=[]
def reject(call):
    try:call()
    except (ValueError,RuntimeError,TypeError,KeyError):return
    raise AssertionError('Expected fail closed')

proof=early.cover_proof()
assert proof['rotation_distance_upper_bound_rad']+proof['float_allowance_rad']<proof['retained_plateau_radians']
checks.append('pinned_actual_R14_F143_shutter_analytic_whole_image_cover')
data,_=field.load_profile(); minimum=1.;count=0
tx=18./camera.LENS_MM*9./16.;ty=18./camera.LENS_MM
for step in range(33):
    t=142.825+.35*step/32
    _,fw,rt,up=camera.camera_basis(t)
    for yi in range(9):
        for xi in range(9):
            x,y=-tx+2*tx*xi/8,-ty+2*ty*yi/8
            ray=[fw[i]+x*rt[i]+y*up[i] for i in range(3)]
            weight=field.angular_weight(ray,data);minimum=min(minimum,weight);count+=1
assert minimum==1.
checks.append('2673_independent_actual_shutter_rays_inside_unchanged_plateau')

tree=ast.parse(DRIVER)
loop=next(n for n in tree.body if isinstance(n,ast.For) and ast.unparse(n.target)=='(frame_index, frame)')
branch=next(n for n in loop.body if isinstance(n,ast.If) and isinstance(n.test,ast.Name) and n.test.id=='recipe')
code=compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(branch)],type_ignores=[])),'<actual_native_transition_branch>','exec')
def trace(frame,declared=None):
    calls=[];declared=recipe(frame) if declared is None else declared
    initial='V01_S07' if frame<144 else 'V01_S08'
    def build(at,shot_override=None):
        calls.append(('build',at,shot_override))
        if at==141:raise AssertionError('F141 must never request any alternate/rebuilt scene')
        return object(),{'shot_id':('V01_S%02d'%shot_override if shot_override else initial)}
    def render(scene,result,at,path,declared,override=None):
        calls.append(('render',at,result['shot_id'],override));return {'shot':result['shot_id']}
    scope={'recipe':declared,'frame':frame,'result':{'shot_id':initial},'scene':object(),
           'request':{'s07_uv_onset_diagnostic_frames':[frame]},'output':Path('/no_images_written'),
           'png':Path('/no_images_written/final.png'),'build_native_scene':build,
           'render_native_scene':render,'crossfade_recipe':lambda *args:declared,
           'composite_crossfade':lambda *args:{'components':sorted(args[2])}}
    exec(code,scope)
    return calls,scope
calls,scope=trace(141)
assert calls==[('render',141,'V01_S07',None)] and len(scope['native_records'])==1
checks.append('actual_driver_F141_calls_exactly_one_outgoing_render_no_S08_build')
for f in (143,145,147,149,151):
    calls,scope=trace(f)
    assert len([x for x in calls if x[0]=='render'])==2
    assert {x[2] for x in calls if x[0]=='render'}=={'V01_S07','V01_S08'}
checks.append('actual_driver_remaining_canaries_keep_two_same_absolute_frame_components')
bad=recipe(143);bad['zero_alpha_outgoing_identity']=True;reject(lambda:trace(143,bad))
bad=recipe(141);bad['native_component_shots']=['V01_S07','V01_S08'];reject(lambda:trace(141,bad))
checks.append('actual_driver_rejects_false_zero_alpha_or_extra_incoming_contract')

path=next((ROOT.parent/'evidence/AL/F144_F147').glob('car-receipts-*/frame_records.json'))
record=json.loads(path.read_text())[0];components=record['transition']['components']
fixture=copy.deepcopy(components[0])
for key in ('frame_zero_based','blender_frame'):fixture[key]=141
fixture['native_transition_semantics']['frame_zero_based']=141
uv._identity_component([fixture],141)
reject(lambda:uv._identity_component([fixture,fixture],141))
reject(lambda:uv._identity_component([fixture],143))
bad=copy.deepcopy(fixture);bad['source']['plan_id']='';reject(lambda:uv._identity_component([bad],141))
checks.append('synthetic_record_admission_singleton_only_and_producer_fields_remain_strict')
bad=copy.deepcopy(components)
for c in bad:
    c['frame_zero_based']=143;c['blender_frame']=143;c['native_transition_semantics']['frame_zero_based']=143
reject(lambda:uv._pair(bad,143))
checks.append('incoming143_without_actual_camera_static_reopen_witness_is_rejected')

source=Path(early.__file__).read_text();module=ast.parse(source)
assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='frame_set'for n in ast.walk(module))
checks.append('static_construction_never_advances_scene_or_vehicle_time')
for frame in (141,142,144,True,143.5):reject(lambda frame=frame:early._declared(None,frame))
checks.append('static_cohort_rejects_every_non143_or_noninteger_frame_before_scene_access')
assert "early_s08_before != early_s08_after" in DRIVER
checks.append('driver_actual_save_reopen_compares_explicit_early_camera_world_witness')

files=[Path(early.__file__),ROOT/'car_references/infra/phone_road_uv_onset_r18.py',
       ROOT/'car_references/infra/s07_uv_onset_diagnostic_r18.py',
       ROOT/'car_references/video01/environment.py',ROOT/'car_references/infra/render_job.py',Path(__file__)]
out={'schema':'S07_UV_R19_RECOVERY_PURE_PREFLIGHT','checks':checks,'check_count':len(checks),
     'cover_proof':proof,'independent_ray_count':count,'minimum_angular_plateau_weight':minimum,
     'synthetic_metadata_fixture_is_not_native_image_evidence':True,
     'source_hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in files},
     'old_AP_failure_retained':True,'prior_AP_late147149151_not_rerendered':True,
     'local_Blender_or_image_finishing':False,'native_recovery_pass':False,
     'source_motion_pass':False,'ordinary_activation':False}
dest=Path(__file__).with_name('RECOVERY_PURE_PREFLIGHT.json');dest.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'checks':len(checks),'rays':count,'minimum_weight':minimum,'rotation_bound_deg':math.degrees(proof['rotation_distance_upper_bound_rad'])}))
