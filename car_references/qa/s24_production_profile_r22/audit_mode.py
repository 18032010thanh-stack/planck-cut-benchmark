"""Offline authority/entry tests and exact retained-geometry source audit.

Mock scene dictionaries exercise admission only. No native scene, render,
save/reopen or visual/physical acceptance is fabricated by this audit.
"""
from __future__ import annotations
import ast
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
BASE = 'dbbeb1624ede4ccc9b23631e39d9f794c0421655'
sys.path.insert(0, str(ROOT))
from car_references.infra import s24_execution_mode_r22 as mode
from car_references.infra import s24_production_profile_r22 as profile
from car_references.infra import front_bridge_diagnostic_r19 as front
from car_references.infra import foreground_wheel_bridge_diagnostic_r19 as wheel


def old(path):
    return subprocess.check_output(['git', 'show', BASE+':'+path], cwd=ROOT, text=True)


def function(source, name):
    return next(node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name == name)


def canonical(node):
    return ast.dump(node, include_attributes=False)


def retained_region(before, after, start, stop, normalize_witness=False):
    a = before[before.index(start):before.index(stop, before.index(start))]
    b = after[after.index(start):after.index(stop, after.index(start))]
    if normalize_witness:
        b = b.replace('_witness(scene, frame,mode)', '_witness(scene, frame)')
    if a != b:
        raise AssertionError('Native geometry/contact source region changed: '+start)
    return hashlib.sha256(a.encode()).hexdigest()


def geometry_audit():
    functions = {
        'car_references/video01/s24_single_camera_r18.py': (
            'provenance', '_ground', '_object_state', '_footprint', '_hardware_support', '_rebuild_hardware'),
        'car_references/video01/s24_atmosphere_r19.py': (
            'verify_sources', 'preimpact_state', 'upper_near_state', '_native_witness',
            '_rebase_density_coordinates', '_add_upper_near_density'),
        'car_references/video01/s24_other_debris_r19.py': (
            'vertical_bridge', '_back_country_band', '_support_vertices', 'required_support_translation',
            '_font_states', '_clearance'),
        'car_references/infra/front_bridge_diagnostic_r19.py': ('_guard_module', 'validate_request_scope'),
        'car_references/infra/foreground_wheel_bridge_diagnostic_r19.py': (
            'validate_request_scope', '_native_context', '_expected', '_contact', 'verify_witness'),
    }
    exact = []
    for path, names in functions.items():
        before = old(path); after = (ROOT/path).read_text()
        for name in names:
            a = canonical(function(before, name)); b = canonical(function(after, name))
            if a != b:
                raise AssertionError('Retained native function changed: '+path+':'+name)
            exact.append({'path': path, 'function': name, 'ast_sha256': hashlib.sha256(a.encode()).hexdigest()})
    regions = []
    for path, start, stop, normalized in (
        ('car_references/video01/s24_single_camera_r18.py',
         '    import bpy\n    from mathutils import Matrix,Vector\n    bpy.context.view_layer.update();camera',
         "    result['camera'] = ", False),
        ('car_references/video01/s24_atmosphere_r19.py',
         '    settings = _scene_settings(scene, scene.camera)', '    receipt = {', False),
        ('car_references/video01/s24_other_debris_r19.py',
         '    from .door_rail_fracture_r20 import prepare_canary as prepare_rail', '    state = {', False),
        ('car_references/infra/front_bridge_diagnostic_r19.py',
         "    expected = candidate.evaluate_pose(frame, diagnostic_only=True)", "    return {'schema':", False),
        ('car_references/infra/front_bridge_diagnostic_r19.py',
         '    guard = _guard_module()\n    piece = scene.objects.get', "    for row in result.get('interactions', []):", True),
        ('car_references/infra/foreground_wheel_bridge_diagnostic_r19.py',
         '    piece, anchor, root, meshes, points, states, ground = _native_context(scene)', "    return {'schema':", False),
        ('car_references/infra/foreground_wheel_bridge_diagnostic_r19.py',
         '    piece, anchor, root, meshes, points, before, ground = _native_context(scene)',
         "    for interaction in result.get('interactions', []):", True),
    ):
        digest = retained_region(old(path), (ROOT/path).read_text(), start, stop, normalized)
        regions.append({'path':path,'start':start,'region_sha256':digest,
                        'only_added_mode_argument_to_witness':normalized})
    math_files = (
        'car_references/video01/s24_camera_basis_r18.py',
        'car_references/video01/s24_metric_camera_r17.py',
        'car_references/video01/front_contact_bridge_r19.py',
        'car_references/video01/foreground_wheel_bridge_r19.py',
        'car_references/video01/foreground_wheel_contact_r16.py',
        'car_references/video01/tire_surface_r15.py',
        'car_references/video01/door_rail_fracture_r20.py',
        'car_references/video01/door_fragments_r18.py',
        'car_references/video01/crash_debris.py',
        'car_references/video01/crash_preimpact_smoke.py',
        'car_references/video01/crash_atmosphere_refinement.py',
        'car_references/video01/data/s24_shallow_haze_r19.json',
    )
    unchanged = {}
    for path in math_files:
        original = old(path).encode(); current = (ROOT/path).read_bytes()
        if original != current:
            raise AssertionError('Underlying geometry/trajectory/field source changed: '+path)
        unchanged[path] = hashlib.sha256(current).hexdigest()
    return {'baseline_actual_AY_commit':BASE,'exact_AST_functions':exact,
            'exact_geometry_and_contact_regions':regions,'unchanged_math_and_data_files':unchanged}


def main():
    negative = []
    def reject(name, call):
        try:
            call()
        except (ValueError, RuntimeError, KeyError):
            negative.append(name)
        else:
            raise AssertionError('Fail-closed mode guard accepted '+name)
    request = {'request_id':'OFFLINE_SCOPE_FIXTURE_NOT_NATIVE_EVIDENCE','stage':'env_motion',
               'frame_count':623,'frames':list(range(534,623)),'save_blend':True}
    assert all(profile.enabled_for(request, f) for f in range(534,623))
    assert not profile.enabled_for(request,533) and not profile.enabled_for(request,623)
    for key, value in [('stage','unknown'),('save_blend',False),('frame_count',622),
                       ('frames',[534,534]),('frames',[535]),('frames',[534.0]),
                       ('fps',30),('audit_mode','probe'),('native_shot_overrides',{'534':24})]:
        wrong = copy.deepcopy(request);wrong[key] = value
        reject('request_'+key+'_'+str(value),lambda wrong=wrong:profile.enabled_for(wrong,534))
    reject('boolean_frame',lambda:profile.enabled_for(request,True))
    reject('float_frame',lambda:profile.enabled_for(request,534.0))
    reject('transition',lambda:profile.enabled_for(request,534,transition={}))
    reject('shot_override',lambda:profile.enabled_for(request,534,shot_override=24))
    for flag in ('s24_single_camera_diagnostic_frames','character_method_diagnostic_frames','component_probe_frames'):
        chosen = copy.deepcopy(request);chosen[flag] = [534]
        assert profile.enabled_for(chosen,534) is False
        assert profile.enabled_for(chosen,535) is True
    malformed = copy.deepcopy(request);malformed['s24_single_camera_diagnostic_frames'] = [False]
    reject('malformed_diagnostic',lambda:profile.enabled_for(malformed,534))
    diagnostic = {'stage':'env_canary','save_blend':True,'frames':[592],
                  's24_single_camera_diagnostic_frames':[592],
                  's24_front_bridge_diagnostic_frames':[592],
                  's24_foreground_wheel_bridge_diagnostic_frames':[592]}
    front.validate_request_scope(diagnostic);wheel.validate_request_scope(diagnostic)
    for wrapper in (front,wheel):
        wrong = copy.deepcopy(diagnostic);wrong['stage'] = 'env_motion'
        reject(wrapper.__name__+'_diagnostic_cannot_admit_motion',lambda wrapper=wrapper,wrong=wrong:wrapper.validate_request_scope(wrong))

    saved = dict(os.environ)
    try:
        os.environ.update(GITHUB_ACTIONS='true',GITHUB_SHA='a'*40,GITHUB_RUN_ID='123',GITHUB_RUN_ATTEMPT='1')
        def fresh(frame=592):
            return ({'shot_id':'V01_S24','reference_frame':frame,'characters_included':False},
                    {'shot_id':'V01_S24','frame':frame,'characters_included':False})
        for side, key, value in (
            ('scene','pose_diagnostic_only',True),('result','pose_diagnostic_only',True),
            ('scene',mode.KEY,'old'),('scene',mode.PROFILE_KEY,'old'),
            ('scene','s24_single_camera_r18_json','old'),('scene','s24_metric_camera_r17_json','old'),
            ('scene','s24_atmosphere_r19','old'),('scene','s24_other_debris_r19_json','old'),
            ('result','actor_content_included',True),('result','characters_included',True),
            ('scene','characters_included',True),('scene','actor_content_included',True),
            ('scene','character_method_canary_json','old'),('scene','character_production_json','old'),
            ('result','character_activation',{'enabled':True}),('result','character_method_canary',{'enabled':True}),
            ('result','transition_component',{'shot_override':8}),('scene','transition_component_shot_override',8),
            ('result','native_shot_override',24),('result','shot_override',24),
            ('result','shot_id','V01_S23'),('result','frame',591),
            ('scene','shot_id','V01_S23'),('scene','reference_frame',591),
            ('result','s24_front_bridge_native_diagnostic',{'schema':'OLD_DIAGNOSTIC'}),
        ):
            scene,result = fresh();(scene if side=='scene' else result)[key] = value
            reject('fresh_'+side+'_'+key,lambda scene=scene,result=result:mode.begin(scene,result,592,mode.ORDINARY,request))
        for env in ('GITHUB_ACTIONS','GITHUB_SHA','GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT'):
            value=os.environ.pop(env)
            scene,result=fresh()
            reject('producer_missing_'+env,lambda:mode.begin(scene,result,592,mode.ORDINARY,request))
            os.environ[env]=value
        for frame in (534,586,587,591,592,622):
            scene,result=fresh(frame);mode.begin(scene,result,frame,mode.ORDINARY,request)
            reject('order_other_before_camera_'+str(frame),lambda:mode.complete(scene,frame,mode.ORDINARY,'other_debris','0'*64))
            for stage in mode.expected_stages(frame):
                state={'schema':mode.schema('FIXTURE_DIAGNOSTIC',mode.ORDINARY),
                       **mode.state_fields(scene,frame,mode.ORDINARY)}
                digest=mode.sha(state)
                mode.complete(scene,frame,mode.ORDINARY,stage,digest)
                mode.verify_state(scene,frame,state,digest,stage,'FIXTURE_DIAGNOSTIC',mode.ORDINARY)
            reject('duplicate_camera_'+str(frame),lambda:mode.complete(scene,frame,mode.ORDINARY,'camera','0'*64))
            reject('cross_frame_'+str(frame),lambda:mode.require(scene,535 if frame!=535 else 536,mode.ORDINARY))
            scene['pose_diagnostic_only']=True
            reject('ordinary_cannot_become_diagnostic_'+str(frame),lambda:mode.require(scene,frame,mode.ORDINARY))
        scene,result=fresh();mode.begin(scene,result,592,mode.DIAGNOSTIC)
        reject('diagnostic_must_mark_exclusion',lambda:mode.require(scene,592,mode.DIAGNOSTIC))
        scene['pose_diagnostic_only']=True
        mode.complete(scene,592,mode.DIAGNOSTIC,'camera','0'*64)
        reject('cannot_call_ordinary_on_diagnostic',lambda:mode.require(scene,592,mode.ORDINARY))
        del scene['pose_diagnostic_only']
        reject('cannot_strip_diagnostic_flag',lambda:mode.require(scene,592,mode.DIAGNOSTIC))
        scene,result=fresh();mode.begin(scene,result,592,mode.ORDINARY,request)
        raw=json.loads(scene[mode.KEY]);raw['identity']['frame_zero_based']=593
        scene[mode.KEY]=json.dumps(raw)
        reject('tampered_immutable_mode',lambda:mode.require(scene,592,mode.ORDINARY))
    finally:
        os.environ.clear();os.environ.update(saved)

    env=dict(os.environ);env.pop('PYTHONPATH',None)
    script="import sys;sys.path.insert(0,'car_references/infra');import s24_production_profile_r22;assert 'bpy' not in sys.modules and 'numpy' not in sys.modules;print('PURE_ENTRY_OK')"
    result=subprocess.run([sys.executable,'-s','-c',script],cwd=ROOT,env=env,text=True,capture_output=True)
    assert result.returncode==0 and result.stdout.strip()=='PURE_ENTRY_OK',result.stderr
    geometry=geometry_audit()
    report={'schema':'V01_S24_ORDINARY_SHARED_CORE_R22_OFFLINE_PREFLIGHT',
            'status':'PURE_SCOPE_AUTHORITY_AND_RETAINED_GEOMETRY_PASS_NATIVE89_PENDING',
            'negative_count':len(negative),'rejected_cases':negative,
            'all89_integer_frames_admitted_for_saved_ordinary_review':True,
            'explicit_same_frame_diagnostics_remain_separate':True,
            'standalone_PYTHONPATH_unset_entry_without_Blender_or_NumPy':True,
            'geometry_preservation':geometry,'source_files_sha256':profile.source_identity(),
            'native_scene_built_locally':False,'actual_save_reopen_performed':False,
            'actual89_frame_ordinary_candidate_rendered':False,
            'native_visual_pass':False,'native_motion_pass':False,
            'environment_gate_pass':False,'final_video_pass':False}
    (HERE/'PREFLIGHT.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'negative_count':len(negative),
                      'exact_AST_functions':len(geometry['exact_AST_functions']),
                      'exact_regions':len(geometry['exact_geometry_and_contact_regions']),
                      'unchanged_math_files':len(geometry['unchanged_math_and_data_files'])}))


if __name__=='__main__':
    main()
