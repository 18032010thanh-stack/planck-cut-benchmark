#!/usr/bin/env python3
"""Pure AST/dictionary proof for the R12 Scene-ID lifecycle correction.

Does not import bpy, construct a Blender scene, or render.  Native retry remains
required.  Execute from any working directory; output is beside this file.
"""
import ast
import copy
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
QA = ROOT / 'car_references/qa'
VIDEO = ROOT / 'car_references/video01'
BASE_COMMIT = '2bdba962b6d4a4cebf8ea3bae96b6f06f2c6823f'
BASELINE_FLAGS = {'production_stage', 'no_reference_pixels_in_materials'}
REGISTRY = '_FRAME_OWNED_SCENE_ID_PROPERTIES'
RESET = '_reset_frame_owned_scene_state'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(node):
    return ast.dump(node, include_attributes=False)


def parse(path):
    return ast.parse(path.read_text(), filename=str(path))


def function(tree, name):
    found = [node for node in ast.walk(tree)
             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name]
    assert len(found) == 1, (name, len(found))
    return found[0]


def calls(node, name):
    return [item for item in ast.walk(node) if isinstance(item, ast.Call)
            and ast.unparse(item.func) == name]


def scene_writes(tree, source):
    """Collect actual source assignments, including the render-driver string."""
    records = []
    for node in ast.walk(tree):
        targets = node.targets if isinstance(node, ast.Assign) else (
            [node.target] if isinstance(node, (ast.AnnAssign, ast.AugAssign)) else [])
        for target in targets:
            if (isinstance(target, ast.Subscript)
                    and ast.unparse(target.value) in ('scene', 'bpy.context.scene')):
                assert isinstance(target.slice, ast.Constant) and isinstance(target.slice.value, str), (
                    'New dynamic Scene ID-property writer needs explicit ownership review', source, node.lineno)
                records.append({'key': target.slice.value, 'source': source, 'line': node.lineno})
    return records


def compile_guard(statement):
    """Run the original membership guard against a mapping, without Blender."""
    wrapper = ast.FunctionDef(
        name='guard', args=ast.arguments(posonlyargs=[], args=[ast.arg(arg='scene')],
                                         kwonlyargs=[], kw_defaults=[], defaults=[]),
        body=[copy.deepcopy(statement)], decorator_list=[])
    namespace = {}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[wrapper], type_ignores=[])),
                 '<actual-scene-guard>', 'exec'), namespace)
    return namespace['guard']


def raises_runtime(call):
    try:
        call()
    except RuntimeError as error:
        return str(error)
    raise AssertionError('The original in-frame producer guard was weakened or not executed')


def main():
    environment = VIDEO / 'environment.py'
    tree = parse(environment)
    registry_node = next(node for node in tree.body if isinstance(node, ast.Assign)
                         and any(isinstance(t, ast.Name) and t.id == REGISTRY for t in node.targets))
    reset_node = function(tree, RESET)
    namespace = {}
    exec(compile(ast.Module(body=[copy.deepcopy(registry_node), copy.deepcopy(reset_node)],
                            type_ignores=[]), str(environment), 'exec'), namespace)
    registry, reset = namespace[REGISTRY], namespace[RESET]
    assert len(registry) == 92
    assert not registry & BASELINE_FLAGS

    writes = []
    for path in sorted(VIDEO.glob('*.py')):
        writes.extend(scene_writes(parse(path), str(path.relative_to(ROOT))))
    infra = ROOT / 'car_references/infra/render_job.py'
    driver_sources = [node.value for node in ast.walk(parse(infra))
                      if isinstance(node, ast.Constant) and isinstance(node.value, str)
                      and 'def build_native_scene(' in node.value]
    assert len(driver_sources) == 1
    driver = ast.parse(driver_sources[0])
    writes.extend(scene_writes(driver, 'car_references/infra/render_job.py::BLENDER_DRIVER'))
    assigned = {item['key'] for item in writes}
    assert assigned == registry | BASELINE_FLAGS, {
        'uncovered': sorted(assigned-registry-BASELINE_FLAGS),
        'unassigned_registry_keys': sorted(registry-assigned)}

    # Restore the previous module AST by deleting ONLY the explicit registry,
    # reset helper, and its single build-entry call.  All other code must match.
    before = subprocess.check_output(['git', 'show', BASE_COMMIT+':car_references/video01/environment.py'],
                                     cwd=ROOT, text=True)
    stripped = copy.deepcopy(tree)
    stripped.body = [node for node in stripped.body if not (
        isinstance(node, ast.FunctionDef) and node.name == RESET) and not (
        isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == REGISTRY
                                            for t in node.targets))]
    build = function(stripped, 'build_scene')
    reset_statements = [node for node in build.body if isinstance(node, ast.Expr)
                        and isinstance(node.value, ast.Call) and ast.unparse(node.value.func) == RESET]
    assert len(reset_statements) == 1 and len(calls(tree, RESET)) == 1
    position = build.body.index(reset_statements[0])
    assert len(calls(build.body[position-1], 'common.clear_scene')) == 1
    assert ast.unparse(reset_statements[0].value.args[0]) == 'scene'
    build.body.remove(reset_statements[0])
    assert dump(stripped) == dump(ast.parse(before)), 'An unrelated production AST changed'
    attributes = [node for node in ast.walk(reset_node) if isinstance(node, ast.Attribute)]
    assert all(isinstance(node.value, ast.Name) and node.value.id == 'scene'
               and node.attr == 'keys' for node in attributes), 'Reset must not touch RNA or object/data attributes'

    unchanged = {}
    for name in ('photo_phone_refinement.py', 'photo_phone_transition_layers.py',
                 'physical_phone.py', 'common.py'):
        relative = 'car_references/video01/'+name
        original = subprocess.check_output(['git', 'show', BASE_COMMIT+':'+relative], cwd=ROOT)
        assert original == (ROOT/relative).read_bytes(), 'Guard/phone/clear-scene source changed: '+name
        unchanged[relative] = sha(ROOT/relative)

    phone = function(parse(VIDEO/'photo_phone_refinement.py'), '_prepare_retained_capture')
    aux_statement = next(node for node in phone.body if isinstance(node, ast.If))
    assert 'do not stack auxiliary captures' in ast.unparse(aux_statement)
    auxiliary_guard = compile_guard(aux_statement)
    layering = function(parse(VIDEO/'photo_phone_transition_layers.py'), 'preserve_photo_currency_layering')
    layer_statement = next(node for node in layering.body if isinstance(node, ast.If)
                           and "scene.get('photo_phone_currency_layering_json')" == ast.unparse(node.test))
    layering_guard = compile_guard(layer_statement)

    caller = object()
    seed = {key: 'STALE:'+key for key in registry}
    seed.update(production_stage='VIDEO01_ENVIRONMENT_CANDIDATE',
                no_reference_pixels_in_materials=True,
                external_caller_annotation=caller, unowned_json='preserved')
    removed = reset(seed)
    assert set(removed) == registry and len(seed) == 4
    assert seed['external_caller_annotation'] is caller
    assert seed['unowned_json'] == 'preserved'
    assert seed['production_stage'] == 'VIDEO01_ENVIRONMENT_CANDIDATE'
    assert seed['no_reference_pixels_in_materials'] is True
    assert reset(seed) == (), 'Reset must be idempotent'

    # Replay the actual failure order and subsequent same-frame producers.
    # These are ID-property dictionaries, not mocked claims about native meshes.
    fixture = {'production_stage':'VIDEO01_ENVIRONMENT_CANDIDATE',
               'no_reference_pixels_in_materials':True, 'external_caller_annotation':caller}
    replay = []
    for frame in (52, 300, 356, 383, 387, 390, 69, 356, 383, 390):
        removed = reset(fixture)
        auxiliary_guard(fixture); layering_guard(fixture)
        fixture.update(reference_frame=frame, shot_id='fixture', characters_included=False)
        if frame == 300:
            fixture['coastal_atmosphere_diagnostics_json'] = 'F300_ONLY'
        visible = frame in (356, 383, 387)
        if visible:
            fixture.update(auxiliary_camera='CURRENT_'+str(frame), auxiliary_image='CURRENT_'+str(frame),
                           auxiliary_exclude_prefixes='[]', photo_phone_capture_mode='RETAINED',
                           photo_phone_native_capture_required=True, photo_phone_refinement_json='CURRENT')
            duplicate = raises_runtime(lambda: auxiliary_guard(fixture))
            assert duplicate == 'Replace the old S17/S18 phone builder; do not stack auxiliary captures'
        if frame in (383, 387):
            fixture['photo_phone_currency_layering_json'] = 'CURRENT_'+str(frame)
            raises_runtime(lambda: layering_guard(fixture))
        if frame == 390:
            assert not fixture.get('auxiliary_camera') and not fixture.get('photo_phone_currency_layering_json')
        assert frame == 300 or 'coastal_atmosphere_diagnostics_json' not in fixture
        assert fixture['external_caller_annotation'] is caller
        replay.append({'frame':frame, 'removed_previous_keys':list(removed),
                       'current_capture_present':visible,
                       'same_frame_duplicate_capture_still_rejected':visible,
                       'same_frame_duplicate_layering_still_rejected':frame in (383,387)})

    # Incomplete builds can leave any prefix of producer writes; all are owned.
    failed = {'auxiliary_camera':'PARTIAL_F383', 'photo_phone_refinement_json':'PARTIAL',
              'photo_phone_currency_layering_json':'PARTIAL', 'transition_component_shot_override':7,
              'external_caller_annotation':caller}
    recovered = reset(failed)
    auxiliary_guard(failed); layering_guard(failed)
    assert failed == {'external_caller_annotation':caller} and len(recovered) == 4

    production_build = function(driver, 'build_native_scene')
    factory_calls = calls(production_build, 'bpy.ops.wm.read_factory_settings')
    assert len(factory_calls) == 1
    production_source_build = calls(production_build, 'module.build_scene')
    assert len(production_source_build) == 1 and factory_calls[0].lineno < production_source_build[0].lineno
    audit_path = ROOT/'car_references/infra/native_structure_audit.py'
    native_audit = parse(audit_path)
    assert calls(native_audit, 'build_scene') and not calls(native_audit, 'bpy.ops.wm.read_factory_settings')

    evidence = QA/'native_r12o/native_audit_summary.json'
    native = json.loads(evidence.read_text())
    assert native['git_sha'] == BASE_COMMIT and native['run_id'] == '49180468859'
    errors = {row['frame']:row.get('error') for row in native['frames'] if 'error' in row}
    assert errors == {383:'Replace the old S17/S18 phone builder; do not stack auxiliary captures',
                      387:'Replace the old S17/S18 phone builder; do not stack auxiliary captures',
                      390:'Physical photo phone must be absent after387'}
    report = {
        'schema':'V01_SCENE_STATE_LIFECYCLE_PURE_AUDIT_R12_01',
        'status':'PURE_STATIC_AND_MAPPING_PROOF_PASSED_NATIVE_RETRY_PENDING',
        'baseline_commit':BASE_COMMIT,
        'root_cause':'Object/compositor deletion retained frame-owned Scene ID properties between direct build_scene calls.',
        'environment_sha256':sha(environment), 'audit_script_sha256':sha(Path(__file__)),
        'registry_key_count':len(registry), 'source_written_key_count':len(assigned),
        'common_flags_reassigned_and_preserved':sorted(BASELINE_FLAGS),
        'coverage_exact':True, 'writer_records':writes,
        'metadata_only_reset_AST_verified':True, 'unknown_caller_metadata_identity_preserved':True,
        'reset_after_object_cleanup_before_frame_construction':True,
        'environment_AST_unchanged_except_registry_helper_entry_call':True,
        'unchanged_production_files':unchanged,
        'actual_original_auxiliary_and_layering_guards_executed_against_mappings':True,
        'in_frame_duplicate_producers_still_rejected':True,
        'idempotent':True, 'partial_failed_build_recovered':list(recovered), 'sequence_replay':replay,
        'production_factory_reset_precedes_each_build':True,
        'native_audit_reuses_scene_in_same_process':True,
        'production_render_loop_sha256':sha(infra), 'native_audit_loop_sha256':sha(audit_path),
        'evidence':{'summary':str(evidence.relative_to(ROOT)), 'sha256':sha(evidence),
                    'run_id':native['run_id'],'plan_id':native['plan_id'],
                    'native_errors':errors},
        'Blender_executed_locally':False, 'render_count':0,
        'native_scene_state_after_fix_verified':False,
        'saved_scene_reopen_checked':False, 'visual_pass':False, 'motion_pass':False,
        'native_retry_required':[356,383,387,390],
    }
    output = QA/'V01_R12_SCENE_STATE_LIFECYCLE_AUDIT.json'
    output.write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    print(json.dumps({'status':report['status'],'environment_sha256':sha(environment),
                      'owned_keys':len(registry),'replayed_frames':len(replay),
                      'output':str(output)}, indent=2))


if __name__ == '__main__':
    main()
