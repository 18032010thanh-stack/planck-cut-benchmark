"""One revised native-state audit, replaying baseline only where its state differs.

No render or quality approval. Run with Blender's --python, followed by -- and
REPO ASSETS OUTPUT BASELINE_COMMIT EXPECTED_FRAME_SCOPE_JSON. Final request and
worker source bindings are added separately after dispatch metadata is settled.
"""
import ast
import difflib
import hashlib
import json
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


def main():
    repo_arg,assets_arg,out_arg,baseline_commit,scope_arg=sys.argv[sys.argv.index('--')+1:]
    repo,assets,out=map(Path,(repo_arg,assets_arg,out_arg))
    repo=repo.resolve();out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    expected=json.loads(Path(scope_arg).read_text())
    if sorted(set(expected))!=expected or any(type(f) is not int or not 1<=f<=454 for f in expected):
        raise ValueError('Scope must be sorted, unique integer film positions')
    if baseline_commit!='ded5aa7f4ed2be0068571355abf961dcfb0b6ff0' or expected!=list(range(336,371)):
        raise ValueError('E09 requires the exact E08 source and F336-370 camera-only scope')
    baseline_raw=git_bytes(repo,baseline_commit,'uphill/native_equivalence_manifest.json')
    baseline_audit=json.loads(baseline_raw)
    baseline_scene=git_bytes(repo,baseline_commit,'uphill/scene.py')
    revised_scene=(repo/'uphill/scene.py').read_bytes()
    if without_function(baseline_scene,'evaluate')!=without_function(revised_scene,'evaluate'):
        raise ValueError('The scene constructors, imports or other non-evaluator code changed')
    baseline_eq=git_bytes(repo,baseline_commit,'uphill/native_equivalence.py')
    revised_eq=(repo/'uphill/native_equivalence.py').read_bytes()
    if revised_eq!=baseline_eq:
        raise ValueError('E09 must preserve all native-state/request-guard source bytes')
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
                raise ValueError('E09 forbids every non-camera state change: '+str(frame))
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
        'motion_correction':{'allowed_frames':[], 'changed_frames':[], 'roles':motion_roles,
                             'method':'Exact non-camera state equality at every changed frame',
                             'reason':'E09 is camera-only; no motion, actor, control, smoke or geometry exception'},
        'static_basis':{'unchanged_source_paths':[n for n in baseline_audit['source_hashes']
                          if n not in {'uphill/scene.py','uphill/native_equivalence.py'}],
                        'camera_patch_sha256':sha(patch.encode()),'non_camera_changes':bool(motion_frames),
                        'construction_basis':'Identical scene AST outside evaluate and identical geometry/material/asset source closure; one shared constructed scene for both evaluators.',
                        'native_state_semantics':'Identical native_equivalence.py bytes, including request-loading guard'},
        'frames':rows,
    }
    (out/'CAMERA_SCOPE_MEASUREMENTS.json').write_text(json.dumps(measurement,indent=2)+'\n')
    print(json.dumps({'measured_frames':454,'replacement_frames':len(changed),'motion_changed_frames':motion_frames,
                      'unchanged_native_frames':454-len(changed),'visual_approval':False}),flush=True)


if __name__=='__main__':
    main()
