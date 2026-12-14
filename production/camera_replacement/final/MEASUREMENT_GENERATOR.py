"""One revised native-state audit, replaying baseline only where its state differs.

No render or quality approval. Run with Blender's --python, followed by -- and
REPO ASSETS OUTPUT BASELINE_COMMIT EXPECTED_FRAME_SCOPE_JSON. Final request and
worker source bindings are added separately after dispatch metadata is settled.
"""
import ast
import copy
import difflib
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import types


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def payload(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def git_bytes(repo, commit, name):
    return subprocess.check_output(['git', 'show', commit+':'+name], cwd=repo)


def without_function(raw, name):
    module=ast.parse(raw)
    module.body=[n for n in module.body
                 if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) or n.name!=name]
    return ast.dump(module, include_attributes=False)


def preserved_motion_state(state, roles):
    """Retain everything except camera and the declared hero translation/spin.

    The unchanged hierarchy propagates the root translation to wheels and cabin
    controls. Control local transforms, all visibility, the queue, smoke and
    render settings remain in this exact comparison.
    """
    result=copy.deepcopy(state);result.pop('camera')
    root=result['objects'][roles['hero_root']]
    for field in ('matrix_world','matrix_basis'):
        root[field+'_lane_x']=root[field][3]
        root.pop(field)
    for name in roles['hero_wheels']:
        obj=result['objects'][name]
        obj.pop('matrix_world')
        obj['basis_translation']=[obj['matrix_basis'][i] for i in (3,7,11)]
        obj.pop('matrix_basis')
    for name in roles['hero_controls']:
        result['objects'][name].pop('matrix_world')
    return result


def validated_motion_pose(ctx):
    """Check the unchanged road-following root law and derived wheel spin."""
    from uphill.scene import road_z
    hero=ctx['cars']['hero'];y=float(hero.location.y)
    root={'location':list(hero.location),'rotation':list(hero.rotation_euler),'scale':list(hero.scale)}
    expected_pitch=-math.atan(.16) if y>=-18 else 0.
    if abs(root['location'][0]+1.7)>1e-5 or abs(root['location'][2]-road_z(y))>1e-5:
        raise ValueError('Declared launch root must stay on its original lane/road surface')
    if abs(root['rotation'][0]-expected_pitch)>1e-6 or root['rotation'][1:]!=[0.,0.]:
        raise ValueError('Declared launch rotation must follow the unchanged road pitch')
    wheels={}
    for wheel in ctx['cars']['hero_wheels']:
        base=list(wheel.get('base_rotation',[0.,0.,0.]))
        rotation=list(wheel.rotation_euler)
        if abs(rotation[0]-(base[0]+(14.-y)/.32))>5e-5 or any(abs(rotation[i]-base[i])>1e-6 for i in (1,2)):
            raise ValueError('Wheel change is not the original derived X-axis spin')
        wheels[wheel.name]={'scale':list(wheel.scale),'rotation_yz':rotation[1:],'spin_x':rotation[0]}
    return {'root':root,'wheels':wheels}


def main():
    repo_arg,assets_arg,out_arg,baseline_commit,scope_arg=sys.argv[sys.argv.index('--')+1:]
    repo,assets,out=map(Path,(repo_arg,assets_arg,out_arg))
    repo=repo.resolve();out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    expected=json.loads(Path(scope_arg).read_text())
    if sorted(set(expected))!=expected or any(type(f) is not int or not 1<=f<=454 for f in expected):
        raise ValueError('Scope must be sorted, unique integer film positions')
    baseline_raw=git_bytes(repo,baseline_commit,'uphill/native_equivalence_manifest.json')
    baseline_audit=json.loads(baseline_raw)
    baseline_scene=git_bytes(repo,baseline_commit,'uphill/scene.py')
    revised_scene=(repo/'uphill/scene.py').read_bytes()
    if without_function(baseline_scene,'evaluate')!=without_function(revised_scene,'evaluate'):
        raise ValueError('The scene constructors, imports or other non-evaluator code changed')
    baseline_eq=git_bytes(repo,baseline_commit,'uphill/native_equivalence.py')
    revised_eq=(repo/'uphill/native_equivalence.py').read_bytes()
    if without_function(baseline_eq,'load_equivalence')!=without_function(revised_eq,'load_equivalence'):
        raise ValueError('Native-state semantics changed; a camera-only proof is insufficient')
    for name,digest in baseline_audit['source_hashes'].items():
        if sha(git_bytes(repo,baseline_commit,name))!=digest:
            raise ValueError('Baseline audit does not bind the original source: '+name)
        if name not in {'uphill/scene.py','uphill/native_equivalence.py'}:
            if sha((repo/name).read_bytes())!=digest:
                raise ValueError('Unexpected measured source change: '+name)
    # Finishing bytes and fonts matter when reusing finished, rather than raw, PNGs.
    unchanged=['uphill/finish.py','uphill/audio_cues.json','fonts/Lilita.ttf','fonts/Montserrat.ttf']
    for name in unchanged:
        if git_bytes(repo,baseline_commit,name)!=(repo/name).read_bytes():
            raise ValueError('Finished-picture dependency changed: '+name)
    stable={p.relative_to(repo).as_posix():sha(p.read_bytes())
            for p in sorted((repo/'uphill').iterdir())
            if p.suffix in {'.py','.mjs','.txt'} or p.name in {'asset_manifest.json','audio_cues.json','REFERENCE_CONTRACT.json'}}
    fonts={name:sha((repo/name).read_bytes()) for name in unchanged if name.startswith('fonts/')}
    patch=''.join(difflib.unified_diff(baseline_scene.decode().splitlines(True),
                                     revised_scene.decode().splitlines(True),
                                     fromfile='a/uphill/scene.py',tofile='b/uphill/scene.py'))
    (out/'camera_patch.diff').write_text(patch)
    sys.path.insert(0,str(repo))
    import bpy
    from uphill import scene,audit_equivalence
    from uphill.native_equivalence import native_state
    baseline_module=types.ModuleType('uphill._camera_scope_baseline')
    baseline_module.__package__='uphill'
    exec(compile(baseline_scene,'baseline/uphill/scene.py','exec'),baseline_module.__dict__)
    revised_evaluate=scene.evaluate
    rows=[];changed=[];motion_frames=[];motion_roles=None

    def measured_evaluate(ctx,frame,key=False):
        nonlocal motion_roles
        if key:
            raise ValueError('Scope measurement does not bake or animate the scene')
        result=revised_evaluate(ctx,frame)
        if motion_roles is None:
            controls=ctx['cabin']
            motion_roles={'hero_root':ctx['cars']['hero'].name,
                'hero_wheels':[o.name for o in ctx['cars']['hero_wheels']],
                'hero_controls':[o.name for o in [controls['steering'],controls['gear'],*controls['pedals'].values()]]}
        current=native_state(ctx)
        current_pose=validated_motion_pose(ctx) if 380<=frame<=396 else None
        current_sha=sha(payload(current))
        representative=str(baseline_audit['frame_to_representative'][str(frame)])
        baseline_sha=baseline_audit['state_sha256_by_representative'][representative]
        non_camera={k:v for k,v in current.items() if k!='camera'}
        non_camera_sha=sha(payload(non_camera))
        row=dict(frame=frame,baseline_native_sha256=baseline_sha,
                 revised_native_sha256=current_sha,revised_non_camera_sha256=non_camera_sha)
        if current_sha==baseline_sha:
            row['baseline_non_camera_basis']='DERIVED_FROM_EQUAL_FULL_STATE_SHA'
        else:
            changed.append(frame)
            if frame not in expected:
                raise ValueError('Native state changed outside declared camera scope: '+str(frame))
            baseline_module.evaluate(ctx,frame)
            old=native_state(ctx)
            if sha(payload(old))!=baseline_sha:
                raise ValueError('Replayed baseline does not reproduce its pinned audit: '+str(frame))
            old_non_camera_sha=sha(payload({k:v for k,v in old.items() if k!='camera'}))
            if old_non_camera_sha!=non_camera_sha:
                if not 380<=frame<=396:
                    raise ValueError('Motion changed outside the observed launch correction: '+str(frame))
                old_kept=sha(payload(preserved_motion_state(old,motion_roles)))
                new_kept=sha(payload(preserved_motion_state(current,motion_roles)))
                old_pose=validated_motion_pose(ctx)
                if old_pose['root']['scale']!=current_pose['root']['scale'] or any(
                    old_pose['wheels'][n]['scale']!=current_pose['wheels'][n]['scale'] or
                    old_pose['wheels'][n]['rotation_yz']!=current_pose['wheels'][n]['rotation_yz']
                    for n in motion_roles['hero_wheels']):
                    raise ValueError('Root/wheel scale or wheel orientation changed outside derived spin')
                if old_kept!=new_kept:
                    raise ValueError('An undeclared owner/effect/local control changed: '+str(frame))
                motion_frames.append(frame)
                row.update(declared_motion_change=True,
                    baseline_motion_pose=old_pose,revised_motion_pose=current_pose,
                    baseline_preserved_state_sha256=old_kept,revised_preserved_state_sha256=new_kept,
                    baseline_hero_translation=[old['objects'][motion_roles['hero_root']]['matrix_world'][i] for i in (3,7,11)],
                    revised_hero_translation=[current['objects'][motion_roles['hero_root']]['matrix_world'][i] for i in (3,7,11)])
            row.update(baseline_non_camera_basis='REPLAYED_BASELINE',
                       baseline_non_camera_sha256=old_non_camera_sha)
            revised_evaluate(ctx,frame)
            if sha(payload(native_state(ctx)))!=current_sha:
                raise ValueError('Revised state is not reproducible after baseline replay')
        rows.append(row)
        return result

    old_argv=sys.argv[:]
    scene.evaluate=measured_evaluate
    try:
        sys.argv=[str(repo/'uphill/audit_equivalence.py'),'--',str(repo),str(assets),str(out)]
        audit_equivalence.main()
    finally:
        scene.evaluate=revised_evaluate
        sys.argv=old_argv
    if [r['frame'] for r in rows]!=list(range(1,455)) or changed!=expected:
        raise ValueError('Actual camera differences do not equal the exact declared replacement scope')
    for name,digest in {**stable,**fonts}.items():
        if sha((repo/name).read_bytes())!=digest:
            raise ValueError('Measured source changed during scope verification: '+name)
    measurement={
        'schema':'uphill.camera-scope-measurements/v1','status':'MEASURED_PENDING_DISPATCH_BINDING',
        'visual_status':'PENDING_ACTUAL_FILM_REVIEW',
        'baseline_source_commit':baseline_commit,
        'measurement_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip(),
        'baseline_audit_sha256':sha(baseline_raw),
        'baseline_audit_source_commit':baseline_audit['source_commit'],
        'baseline_audit_source_hashes':baseline_audit['source_hashes'],
        'revised_audit_sha256':sha((out/'native_equivalence_manifest.json').read_bytes()),
        'replacement_frames':expected,
        'comparison':{'method':'pinned baseline audit + one revised454 replay; baseline replay only for changed-native frames',
                      'generator_sha256':sha(Path(__file__).read_bytes()),'blender_version':bpy.app.version_string},
        'measurement_source_hashes':stable,'measurement_font_hashes':fonts,
        'motion_correction':{'allowed_frames':list(range(380,397)),
                             'changed_frames':motion_frames,'roles':motion_roles,
                             'method':'Exact preserved-state comparison plus explicit lane, road-height/pitch and wheel-spin law checks; root/wheel scale, wheel YZ rotations and all local controls/visibility/queue/smoke/settings unchanged.',
                             'reason':'Source holds the close rear through F396, then abruptly departs at F397. Original motion departed before the impact.'},
        'static_basis':{'unchanged_source_paths':[n for n in baseline_audit['source_hashes']
                          if n not in {'uphill/scene.py','uphill/native_equivalence.py'}],
                        'camera_patch_sha256':sha(patch.encode()),'non_camera_changes':bool(motion_frames),
                        'construction_basis':'Identical scene AST outside evaluate and identical geometry/material/asset source closure; one shared constructed scene for both evaluators.',
                        'native_state_semantics':'Identical module AST outside request-loading guard'},
        'frames':rows,
    }
    (out/'CAMERA_SCOPE_MEASUREMENTS.json').write_text(json.dumps(measurement,indent=2)+'\n')
    print(json.dumps({'measured_frames':454,'replacement_frames':len(changed),'motion_changed_frames':motion_frames,
                      'unchanged_native_frames':454-len(changed),'visual_approval':False}),flush=True)


if __name__=='__main__':
    main()
