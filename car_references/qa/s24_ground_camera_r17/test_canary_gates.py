"""Pure negative gates: unaccepted R17 states cannot become production footage.

No Blender, render process, image synthesis, FFmpeg, or network is executed.
The generated driver is parsed and only pre-import rejection paths are called.
"""
from __future__ import annotations

import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'car_references/infra'))
from car_references.infra.plan import validate_request
from car_references.infra.render_job import DRIVER
from car_references.infra import assemble_video, assemble_motion
from car_references.video01.s24_metric_camera_r17 import verify_provenance

BASE = {'request_id': 's24_r17_gate_test', 'stage': 'env_canary',
        'frames': [606, 614, 622], 's24_metric_camera_diagnostic_frames': [606, 614, 622],
        'width': 720, 'height': 1280, 'samples': 32, 'max_parallel': 2,
        'save_blend': True, 'chunk_size': 2,
        'chunks': [{'frames': [606, 614], 'timeout_minutes': 40,
                    'frame_reservation_seconds': [300, 300]},
                   {'frames': [622], 'timeout_minutes': 40,
                    'frame_reservation_seconds': [300]}]}


def rejects(call, text=None, error=ValueError):
    try:
        call()
    except error as exc:
        if text is not None and text not in str(exc):
            raise AssertionError('Wrong rejection path: '+str(exc)) from exc
    else:
        raise AssertionError('Unaccepted R17 content escaped its explicit gate')


def identity(plan):
    plan = deepcopy(plan)
    plan['plan_id'] = hashlib.sha256(json.dumps(plan, sort_keys=True,
        separators=(',', ':')).encode()).hexdigest()
    return plan


def main():
    verify_provenance()
    assert validate_request(BASE)['s24_metric_camera_diagnostic_frames'] == [606, 614, 622]
    with_actor = deepcopy(BASE)
    with_actor['character_method_diagnostic_frames'] = [622]
    assert validate_request(with_actor)['character_method_diagnostic_frames'] == [622]
    mutations = [
        {'stage': stage} for stage in ('env_motion', 'env_full', 'actor_canary', 'actor_motion', 'final')]
    mutations += [{'save_blend': False}, {'audit_mode': True},
        {'native_shot_overrides': {'606': 24}}, {'frames': [606, 614]},
        {'s24_metric_camera_diagnostic_frames': []},
        {'s24_metric_camera_diagnostic_frames': None},
        {'s24_metric_camera_diagnostic_frames': '606'},
        {'s24_metric_camera_diagnostic_frames': [True]},
        {'s24_metric_camera_diagnostic_frames': [606.]},
        {'s24_metric_camera_diagnostic_frames': [605]},
        {'s24_metric_camera_diagnostic_frames': [622, 606]},
        {'s24_metric_camera_diagnostic_frames': [606, 606]},
        {'s24_front_shell_diagnostic_frames': [606]},
        {'character_method_diagnostic_frames': [606]},
        {'component_probe_frames': [606]}]
    for mutation in mutations:
        request = deepcopy(BASE)
        request.update(mutation)
        rejects(lambda: validate_request(request))
    ordinary = {k: deepcopy(v) for k, v in BASE.items() if k != 's24_metric_camera_diagnostic_frames'}
    ordinary['stage'] = 'env_motion'
    assert 's24_metric_camera_diagnostic_frames' not in validate_request(ordinary)

    tree = ast.parse(DRIVER)
    native = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                  and node.name == 'render_native_scene')
    calls = {name: min(n.lineno for n in ast.walk(native) if isinstance(n, ast.Call)
                      and isinstance(n.func, ast.Name) and n.func.id == name)
             for name in ('apply_metric_r17', 'build_actors', 'apply_method_canary')}
    assert calls['apply_metric_r17'] < calls['build_actors'] < calls['apply_method_canary']
    assert "snapshot_key += '__metric_camera_r17__f%06d' % frame" in DRIVER
    assert "metric_r17_before = verify_metric_r17(scene, required=True)" in DRIVER
    assert "metric_r17_after = verify_metric_r17(scene, required=True)" in DRIVER
    assert "Every R17 research frame requires its own actual packed/reopened scene" in DRIVER
    # Compile only this function. Invalid requests stop before any bpy import.
    isolated = ast.Module(body=[native], type_ignores=[])
    code = compile(ast.fix_missing_locations(isolated), '<R17 driver rejection path>', 'exec')
    runtime_rejections = 0
    for mutation, config_mutation, args in [
            ({'stage': 'env_motion'}, {}, {}),
            ({'save_blend': False}, {}, {}),
            ({'audit_mode': True}, {}, {}),
            ({}, {'builder_module': 'other.environment'}, {}),
            ({}, {'character_activation': {'unexpected': True}}, {}),
            ({}, {}, {'transition': {'type': 'crossfade'}}),
            ({}, {}, {'shot_override': 24}),
            ({'s24_front_shell_diagnostic_frames': [606]}, {}, {})]:
        request = deepcopy(BASE)
        request.update(mutation)
        config = {'builder_module': 'car_references.video01.environment'}
        config.update(config_mutation)
        namespace = {'time': SimpleNamespace(monotonic=lambda: 0.), 'request': request, 'config': config}
        exec(code, namespace)
        rejects(lambda: namespace['render_native_scene']({}, {'shot_id': 'V01_S24'}, 606, None, **args),
                'R17 absolute-camera research', RuntimeError)
        runtime_rejections += 1
    namespace = {'time': SimpleNamespace(monotonic=lambda: 0.), 'request': ordinary, 'config': {}}
    exec(code, namespace)
    rejects(lambda: namespace['render_native_scene']({'s24_metric_camera_r17_json': '{}'}, {}, 606, None),
            'R17 research must not leak', RuntimeError)
    runtime_rejections += 1

    assembly_rejections = 0
    with tempfile.TemporaryDirectory(prefix='r17_gate_') as scratch:
        directory = Path(scratch)
        path = directory/'plan.json'
        flagged = identity({'request': BASE, 'git_sha': 'a'*40, 'jobs': []})
        path.write_text(json.dumps(flagged))
        rejects(lambda: assemble_video.load_plan(path), 'R17 metric camera research')
        rejects(lambda: assemble_motion.inputs(path, [], directory, 606, 606), 'R17 metric camera research')
        assembly_rejections += 2
        # Even if a plan flag/pose flag is stripped, native metadata is barred.
        request = deepcopy(ordinary)
        request['frames'] = [606]
        plan = identity({'request': request, 'git_sha': 'a'*40,
                         'jobs': [{'id': 'research', 'frames': [606]}]})
        path.write_text(json.dumps(plan))
        for marker in ({'s24_metric_camera_r17': {}},
                       {'builder_metadata': {'s24_metric_camera_r17': {}}}):
            receipt = {'plan_id': plan['plan_id'], 'git_sha': plan['git_sha'],
                'request_id': request['request_id'], 'id': 'research',
                'expected_frames': [606], 'status': 'TECHNICAL_PASS',
                'run_id': '123', 'run_attempt': 1, 'missing_frames': [],
                'frames': [{'frame_zero_based': 606, **marker}]}
            receipt_path = directory/'job_receipt.json'
            receipt_path.write_text(json.dumps(receipt))
            rejects(lambda: assemble_video.verify_inputs(plan, [receipt_path], directory),
                    'R17 metric camera research metadata')
            rejects(lambda: assemble_motion.inputs(path, [receipt_path], directory, 606, 606),
                    'R17 metric camera research metadata')
            assembly_rejections += 2
    result = {'schema': 'S24_R17_PURE_DIAGNOSTIC_GATE_CHECKS',
        'valid_canary_and_method622_requests': True,
        'ordinary_without_flag_unchanged': True,
        'invalid_requests_rejected': len(mutations),
        'pre_import_driver_rejections': runtime_rejections,
        'assembly_rejections': assembly_rejections,
        'hook_before_actor': True, 'per_frame_snapshot_and_actual_reopen_guard': True,
        'native_execution': False, 'visual_pass': False, 'motion_pass': False,
        'context_gate': 'OPEN'}
    print(json.dumps(result, indent=2))
    return result


if __name__ == '__main__':
    main()
