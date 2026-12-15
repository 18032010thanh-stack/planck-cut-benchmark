"""Build every requested native actor state without rendering scene beauty.

This deliberately emits a separate QA schema, no production frames and no
assembly receipts. Existing production builders and contact/palette guards
run unchanged on genuine GitHub runners. Failed states do not hide later
independent failures. Known unresolved intervals are explicitly deferred.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'car_references/infra'))
REQUEST = ROOT / 'car_references/actor_preflight_request.json'
WORKFLOW = ROOT / '.github/workflows/car-references-actor-preflight.yml'
SCHEMA = 'CAR_NATIVE_ACTOR_BUILD_PREFLIGHT_V1_NOT_ASSEMBLY_EVIDENCE'


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')
    os.replace(temporary, path)


def require_runner():
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Native actor preflight requires genuine GitHub execution')


def make_preflight_plan():
    require_runner()
    from car_references.infra.plan import validate_request, make_jobs, sha256
    request = validate_request(json.loads(REQUEST.read_text()))
    if request.get('preflight_only') is not True or request['stage'] != 'actor_motion':
        raise ValueError('Only the explicitly declared build-only request is accepted')
    expected = {'include': [{'id': j['id'], 'timeout_minutes': j['timeout_minutes']}
                            for j in make_jobs(request)]}
    declared = os.environ['CAR_PREFLIGHT_MATRIX_JSON']
    if (sha256(REQUEST) != os.environ['CAR_PREFLIGHT_REQUEST_SHA256']
            or json.loads(declared) != expected):
        raise ValueError('Preflight workflow and source request differ')
    workflow = WORKFLOW.read_text()
    if workflow.count("      matrix: ${{ fromJSON('" + declared + "') }}") != 1:
        raise ValueError('Actual workflow does not contain the bound matrix')
    actual = {'id': os.environ['CAR_JOB_ID'],
              'timeout_minutes': int(os.environ['CAR_MATRIX_TIMEOUT'])}
    if actual not in expected['include']:
        raise ValueError('Current runner job is outside the planned partition')
    deferred = request['deferred_frames_by_reason']
    flat = [f for frames in deferred.values() for f in frames]
    if len(flat) != len(set(flat)) or sorted(flat + request['frames']) != list(range(623)):
        raise ValueError('Attempted and deferred frames must partition the source timeline')
    subprocess.run([sys.executable, str(ROOT/'car_references/infra/plan.py'),
                    '--request', str(REQUEST.relative_to(ROOT))], cwd=ROOT, check=True)
    plan = json.loads((ROOT/'car_render_plan.json').read_text())
    if plan['request_path'] != str(REQUEST.relative_to(ROOT)) or plan['jobs'] != make_jobs(request):
        raise ValueError('Generated plan changed the explicit preflight coverage')
    write(ROOT/'car_actor_preflight/plan_binding.json', {
        'schema': SCHEMA, 'plan_id': plan['plan_id'], 'git_sha': plan['git_sha'],
        'workflow_sha256': hashlib.sha256(workflow.encode()).hexdigest(),
        'selected_job': actual, 'run_id': os.environ['GITHUB_RUN_ID'],
        'assembly_eligible': False, 'scene_beauty_rendered': False,
    })


def native_worker(config_path):
    require_runner()
    import bpy
    from car_references.video01 import environment
    from car_references.infra.character_activation import load_verified_activation, verify_frame_actor_record
    from car_references.characters.production_r03 import build_actors
    from car_references.infra import s24_production_profile_r22 as s24
    from car_references.infra.phone_road_transition_r21 import recipe as uv_recipe
    config = json.loads(Path(config_path).read_text())
    plan = json.loads((ROOT/'car_render_plan.json').read_text())
    request, job = plan['request'], config['job']
    activation = load_verified_activation(ROOT, request)
    if activation != plan['character_activation'] or plan['plan_id'] != config['plan_id']:
        raise ValueError('Preflight source or environment acceptance changed')
    output = ROOT/'car_actor_preflight'
    # Native volume sidecars use the same explicit scene-directory contract
    # as the render driver. Build-only scenes and their sidecars share this
    # owned directory, so the actual save/reopen check resolves identical
    # relative resources without claiming a packed-scene delivery.
    output.mkdir(parents=True, exist_ok=True)
    os.environ['CAR_NATIVE_SCENE_DIR'] = str(output.resolve())
    for frame in job['frames']:
        if time.time() + 45 > config['deadline_epoch']:
            print('CAR_PREFLIGHT_DEADLINE ' + str(frame), flush=True)
            break
        started = time.monotonic()
        record = {'schema': SCHEMA, 'frame': frame, 'plan_id': plan['plan_id'],
                  'git_sha': plan['git_sha'], 'run_id': os.environ['GITHUB_RUN_ID'],
                  'blender_version': bpy.app.version_string,
                  'assembly_eligible': False, 'scene_beauty_rendered': False,
                  'visual_pass': False, 'motion_pass': False, 'final_pass': False,
                  'components': [], 'status': 'BUILD_PENDING'}
        try:
            # The accepted opening transition has two actual same-frame shot
            # components. No frozen endpoint or single-component proxy is used.
            recipe = uv_recipe(frame) if 142 <= frame <= 151 else None
            overrides = [recipe['from_shot_override'], recipe['to_shot_override']] if recipe else [None]
            record['transition_recipe'] = recipe
            for override in overrides:
                bpy.ops.wm.read_factory_settings(use_empty=True)
                kw = {} if override is None else {'shot_override': override}
                result = environment.build_scene(frame, request['width'], request['height'], request['samples'], **kw)
                if not isinstance(result, dict):
                    raise TypeError('Native environment must return its actual scene and source state')
                scene = result.get('scene', bpy.context.scene)
                if scene != bpy.context.scene or scene.frame_current != frame:
                    raise ValueError('Actual native scene/frame mismatch')
                scene.render.engine = 'CYCLES'
                scene.cycles.device = 'CPU'
                scene.cycles.samples = request['samples']
                scene.render.threads_mode = 'FIXED'
                scene.render.threads = request['threads']
                scene.render.resolution_x = request['width']
                scene.render.resolution_y = request['height']
                scene.render.resolution_percentage = 100
                if any('art_actor_id' in ob or 'art_film_state' in ob for ob in scene.objects):
                    raise ValueError('Pre-existing actor leakage into native environment')
                if s24.enabled_for(request, frame, transition=recipe, shot_override=override):
                    s24.apply(scene, result, frame, request)
                bpy.context.view_layer.update()
                result['character_activation'] = dict(activation)
                from car_references.characters import display_split_r01 as split
                split_preflight = None
                if frame in split.PRODUCTION_FRAMES:
                    actor_record = split.build_production_under_standard(scene, result, frame, build_actors)
                    declaration = json.loads(scene[split.PROPERTY])
                    actors = [scene.objects[name] for name in declaration['actor_objects']]
                    environment_objects = [obj for obj in scene.objects
                        if obj not in actors and obj.type in split.RENDERABLE and not obj.hide_render]
                    (output/'split_preflight').mkdir(parents=True, exist_ok=True)
                    if frame in split.SCALAR_ALPHA_FRAMES:
                        from car_references.characters import display_alpha_layers_r01 as alpha
                        _, split_preflight = alpha.preflight(scene, actors, environment_objects, split,
                            output/'split_preflight'/f'{frame:06d}.json')
                    else:
                        _, split_preflight = split.transmission_preflight(scene, actors, environment_objects,
                            output/'split_preflight'/f'{frame:06d}.json')
                else:
                    actor_record = build_actors(scene, result, frame)
                verify_frame_actor_record(actor_record, activation, frame)
                actor_record = json.loads(json.dumps(actor_record, allow_nan=False))
                # The shared ordinary S24 contract requires a saved request.
                # Honor that declaration for every component rather than
                # pretending that a build-only record is a saved scene.
                snapshot = output/'current_native_preflight.blend'
                scene.render.filepath = str(output/'NO_BEAUTY_RENDER_REQUESTED.png')
                bpy.ops.wm.save_as_mainfile(filepath=str(snapshot), check_existing=False)
                saved_hash = hashlib.sha256(snapshot.read_bytes()).hexdigest()
                saved_bytes = snapshot.stat().st_size
                bpy.ops.wm.open_mainfile(filepath=str(snapshot))
                scene = bpy.context.scene
                reopened_actor = json.loads(scene['character_production_json'])
                verify_frame_actor_record(reopened_actor, activation, frame)
                if reopened_actor != actor_record or scene.frame_current != frame:
                    raise ValueError('Actual saved/reopened actor state changed')
                record['components'].append({'shot_override': override,
                                             'shot_id': result['shot_id'],
                                             'native_actor_build': actor_record,
                                             'native_display_split_preflight': split_preflight,
                                             'actual_save_reopen': True,
                                             'temporary_native_scene_sha256': saved_hash,
                                             'temporary_native_scene_bytes': saved_bytes,
                                             'packed_scene_delivery_claim': False})
                # This preflight publishes compact evidence, not hundreds of
                # unrendered scenes. Only these exact owned temporary files
                # are removed after actual reopening and receipt comparison.
                snapshot.unlink()
                backup = snapshot.with_suffix('.blend1')
                if backup.exists():
                    backup.unlink()
            record['status'] = 'ALL_NATIVE_ACTOR_COMPONENTS_BUILT_VISUAL_QA_PENDING'
        except Exception as exc:
            record['status'] = 'NATIVE_BUILD_FAILED'
            record['error'] = {'type': type(exc).__name__, 'message': str(exc),
                               'traceback': traceback.format_exc()}
        finally:
            record['seconds'] = round(time.monotonic() - started, 6)
            write(output/'frames'/f'{frame:06d}.json', record)
            print('CAR_PREFLIGHT_FRAME ' + json.dumps({k: record[k] for k in ('frame','status','seconds')}), flush=True)


def run_job(job_id):
    require_runner()
    from car_references.infra.render_job import verify_plan, job_render_deadline, run_with_deadline
    plan = json.loads((ROOT/'car_render_plan.json').read_text())
    verify_plan(plan)
    if plan['request'].get('preflight_only') is not True:
        raise ValueError('A render request cannot be silently treated as build-only')
    job = next(j for j in plan['jobs'] if j['id'] == job_id)
    deadline = job_render_deadline(job, plan['request'])
    output = ROOT/'car_actor_preflight'
    config = {'plan_id': plan['plan_id'], 'job': job,
              'deadline_epoch': deadline['render_deadline_epoch']}
    write(output/'worker_config.json', config)
    command = ['blender', '--background', '--disable-autoexec', '--threads', str(plan['request']['threads']),
               '--python-exit-code', '1', '--python', str(Path(__file__).resolve()), '--',
               '--blender-worker', str(output/'worker_config.json')]
    error, code = None, None
    try:
        code = run_with_deadline(command, output/'blender.log', deadline['render_deadline_epoch'])
    except Exception as exc:
        error = str(exc)
    records = []
    for frame in job['frames']:
        path = output/'frames'/f'{frame:06d}.json'
        if path.exists():
            record = json.loads(path.read_text())
            if record['frame'] != frame or record['plan_id'] != plan['plan_id'] or record['assembly_eligible'] is not False:
                raise ValueError('Preflight record identity mismatch')
            records.append(record)
    passed = [r['frame'] for r in records if r['status'] == 'ALL_NATIVE_ACTOR_COMPONENTS_BUILT_VISUAL_QA_PENDING']
    failed = [r['frame'] for r in records if r['status'] == 'NATIVE_BUILD_FAILED']
    missing = sorted(set(job['frames']) - {r['frame'] for r in records})
    summary = {'schema': SCHEMA, 'job_id': job_id, 'plan_id': plan['plan_id'], 'git_sha': plan['git_sha'],
               'run_id': os.environ['GITHUB_RUN_ID'], 'expected_frames': job['frames'],
               'native_build_passed': passed, 'native_build_failed': failed, 'missing_frames': missing,
               'blender_exit_code': code, 'runner_error': error, 'deadline': deadline,
               'assembly_eligible': False, 'scene_beauty_rendered': False, 'full_video_qa_rounds': 0,
               'status': 'BUILD_PREFLIGHT_COMPLETE' if code == 0 and not failed and not missing else 'BUILD_PREFLIGHT_HAS_ERRORS'}
    write(output/'job_summary.json', summary)
    print(json.dumps(summary))
    return 0 if summary['status'] == 'BUILD_PREFLIGHT_COMPLETE' else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan-only', action='store_true')
    parser.add_argument('--job')
    parser.add_argument('--blender-worker')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    if args.plan_only:
        make_preflight_plan()
    elif args.blender_worker:
        native_worker(args.blender_worker)
    elif args.job:
        raise SystemExit(run_job(args.job))
    else:
        parser.error('Choose --plan-only, --job or --blender-worker')
