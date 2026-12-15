"""Host checks of native split inputs, explicit scope and final finishing chain.

This verifier consumes the existing production gate identity; it cannot create
a gate, relabel a method diagnostic, or infer any visual/motion acceptance.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import struct
import zlib

SCHEMA = 'CAR_CHARACTER_NATIVE_DISPLAY_SPLIT_R01'
KINDS = ['ENVIRONMENT_AGX_ACTOR_CAMERA_INVISIBLE', 'ACTOR_STANDARD_NATIVE_OPAQUE_HOLDOUTS']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def png_info(path, *, width, height, bits, channels):
    """Strict PNG CRC and scanline check; 16-bit support is scoped to passes."""
    data = Path(path).read_bytes()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('Bad native PNG signature')
    offset, compressed, header = 8, [], None
    ended = False
    while offset + 12 <= len(data):
        length = struct.unpack_from('>I', data, offset)[0]
        kind = data[offset+4:offset+8]
        payload = data[offset+8:offset+8+length]
        if offset+12+length > len(data):
            raise ValueError('Truncated PNG')
        crc = struct.unpack_from('>I', data, offset+8+length)[0]
        if zlib.crc32(kind+payload) & 0xffffffff != crc:
            raise ValueError('Native PNG CRC differs')
        if kind == b'IHDR':
            header = struct.unpack('>IIBBBBB', payload)
        elif kind == b'IDAT':
            compressed.append(payload)
        offset += 12+length
        if kind == b'IEND':
            ended = True
            break
    if not ended or offset != len(data) or header != (width, height, bits, 6 if channels == 4 else 2, 0, 0, 0):
        raise ValueError('Native PNG profile/end marker differs')
    raw = zlib.decompress(b''.join(compressed))
    stride = width*channels*(bits//8)+1
    if len(raw) != stride*height or any(raw[row*stride] > 4 for row in range(height)):
        raise ValueError('Native PNG scanline decoding failed')
    return {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data),
            'width': width, 'height': height, 'bits': bits, 'channels': channels}


def evidence_path(receipt_dir, relative, frame):
    path = Path(relative)
    prefix = ('receipts', 'display_split', 'F%06d' % frame)
    if path.is_absolute() or '..' in path.parts or path.parts[:3] != prefix:
        raise ValueError('Native split path leaves its exact frame evidence directory')
    root = Path(receipt_dir).resolve()
    resolved = root.joinpath(*path.parts[1:]).resolve()
    if not resolved.is_relative_to(root/'display_split'/('F%06d' % frame)):
        raise ValueError('Native split evidence resolves outside its frame directory')
    return resolved


def verify_pass_files(split, receipt_dir, *, frame, width, height, scope, activation, module_sha256, helper_sha256=None):
    if (204 <= frame <= 217 or 475 <= frame <= 489) and scope == 'VERIFIED_GATE_PRODUCTION_ACTOR':
        from car_references.characters.display_alpha_verification_r01 import verify
        return verify(split, receipt_dir, frame=frame, width=width, height=height,
                      scope=scope, activation=activation, module_sha256=module_sha256,
                      helper_sha256=helper_sha256)
    if split.get('native_optical_method') or helper_sha256 is not None:
        raise ValueError('Native scalar-alpha layers leaked outside explicit S10/S22 scope')
    from car_references.characters.display_split_r01 import PRODUCTION_SCOPE
    production = scope == PRODUCTION_SCOPE
    if (split.get('schema') != SCHEMA or split.get('frame') != frame or split.get('scope') != scope
            or split.get('pose_diagnostic_only') is not (not production)
            or split.get('production_actors') is not production
            or split.get('consumed_environment_activation') != activation
            or split.get('execution_environment') != 'GITHUB_ACTIONS_BLENDER'):
        raise ValueError('Wrong native split frame/method/production identity')
    for key in ('visual_pass', 'motion_pass', 'contact_pass', 'environment_gate_pass', 'final_video_pass', 'transmission_supported'):
        if split.get(key) is not False:
            raise ValueError('Native split cannot grant a visual/production/transmission pass')
    if (split.get('native_scene_renders') != 2 or split.get('runtime_state_restored_exactly') is not True
            or split.get('original_saved_scene_preserved') is not True
            or split.get('actor_non_camera_ray_flags_preserved') is not True
            or split.get('camera_geometry_dof_motion_unchanged') is not True
            or split.get('foreground_unsupported_materials_rejected') is not True
            or split.get('reference_pixels_or_ai_generated_images_used') is not False
            or split.get('alpha_representation') != 'PNG_UNASSOCIATED_STRAIGHT_CHANNELS'
            or split.get('composition_space') != 'DISPLAY_LINEAR_SRGB_STANDARD_OVER'):
        raise ValueError('Native split count, state or alpha contract differs')
    passes = split.get('passes', [])
    if len(passes) != 2 or [row.get('kind') for row in passes] != KINDS:
        raise ValueError('Both independently rendered native passes are required')
    checked = []
    for row in passes:
        path = evidence_path(receipt_dir, row['file'], frame)
        info = png_info(path, width=width, height=height, bits=16, channels=4)
        if info['sha256'] != row.get('sha256') or info['bytes'] != row.get('bytes'):
            raise ValueError('Actual native pass bytes differ from runtime receipt')
        if not isinstance(row.get('render_seconds'), (int, float)) or not math.isfinite(row['render_seconds']) or row['render_seconds'] <= 0:
            raise ValueError('Missing native pass render duration')
        checked.append({'file': row['file'], **info, 'render_seconds': row['render_seconds']})
    if (not isinstance(split.get('render_seconds'), (int, float)) or not math.isfinite(split['render_seconds'])
            or abs(sum(row['render_seconds'] for row in passes)-split['render_seconds']) > .000002):
        raise ValueError('Both native render times are not counted exactly once')
    preflight_path = evidence_path(receipt_dir, split['occlusion_preflight_file'], frame)
    preflight = read(preflight_path)
    if (sha(preflight_path) != split['occlusion_preflight_sha256']
            or preflight.get('schema') != 'CAR_NATIVE_DISPLAY_SPLIT_OCCLUSION_PROOF_R01'
            or preflight.get('frame') != frame or preflight.get('transmission_supported') is not False
            or preflight.get('status') != 'ALL_UNSUPPORTED_SURFACES_PROVED_OUTSIDE_OR_BEHIND_ACTOR'
            or preflight.get('unsupported_materials') != split.get('unsupported_background_materials')
            or not preflight.get('actor_envelopes')
            or (module_sha256 is not None and preflight.get('module_sha256') != module_sha256)):
        raise ValueError('Native occlusion preflight identity/hash/status differs')
    static = preflight['static_projection']
    if static['camera_type'] not in {'PERSP', 'ORTHO'} or static['dof'] or static['motion_blur']:
        raise ValueError('Native occlusion proof claims an unadmitted projection')
    for row in preflight['unsupported_materials']:
        proof = row['proof']
        if (row['could_occlude_actor'] is not False or proof['proven_no_foreground_overlap'] is not True
                or proof['unresolved_triangles'] != 0 or proof['first_unresolved_triangles']
                or proof['screen_margin'] != .01 or proof['depth_margin'] != 1e-5
                or sum(proof['separation_counts'].values()) != proof['selected_triangles']):
            raise ValueError('Native occlusion proof has unresolved or missing triangles')
        refined = proof['separation_counts'].get('SEPARATED_FROM_EVERY_ACTOR_CONTROL_ENVELOPE', 0)
        if refined and (proof.get('refined_actor_count') != len(preflight['actor_envelopes'])
                or sum(proof.get('refined_pair_separation_counts', {}).values()) != refined * len(preflight['actor_envelopes'])):
            raise ValueError('Refined occlusion proof omits an actor/triangle pair')
    before = read(evidence_path(receipt_dir, split['state_before_file'], frame))
    after = read(evidence_path(receipt_dir, split['state_after_file'], frame))
    if (before != after or canonical(before) != split.get('state_before_sha256')
            or canonical(after) != split.get('state_after_sha256')):
        raise ValueError('Native state or before/after fingerprints differ')
    if any(row.get('type') == 'MESH' and not row.get('polygon_material_indices_sha256') for row in before['objects']):
        raise ValueError('Native mesh face-material assignment is not fingerprinted')
    if before['frame'] != frame or before['render']['resolution'] != [width, height, 100]:
        raise ValueError('Native state frame/dimensions differ')
    composite_path = evidence_path(receipt_dir, split['retained_composite_file'], frame)
    composite = png_info(composite_path, width=width, height=height, bits=8, channels=3)
    if (composite['sha256'] != split.get('retained_composite_sha256')
            or composite['sha256'] != split.get('composite_sha256')
            or composite['bytes'] != split.get('retained_composite_bytes')):
        raise ValueError('Retained native composite is missing or differs before finishing')
    local_receipt = read(evidence_path(receipt_dir, 'receipts/display_split/F%06d/receipt.json' % frame, frame))
    if local_receipt != split:
        raise ValueError('Independent native split receipt differs from the frame record')
    return {'passes': checked, 'native_scene_renders': 2, 'render_seconds': split['render_seconds'],
            'state_restored_exactly': True, 'state_sha256': canonical(before),
            'occlusion_preflight_sha256': sha(preflight_path), 'occlusion_preflight_checked': True,
            'retained_composite': {'file': split['retained_composite_file'], **composite}}


def expected_scope(plan, frame):
    """The request/gate controls scope; a runtime declaration cannot opt in."""
    from car_references.characters.display_split_r01 import (
        FRAMES, SHOTS, PRODUCTION_SHOTS, METHOD_SCOPE, PRODUCTION_SCOPE, production_activation)
    request = plan['request']
    activation = plan.get('character_activation')
    if activation:
        if frame not in PRODUCTION_SHOTS:
            return None
        from car_references.infra.character_activation import ACTOR_STAGES
        production_activation(activation)
        if request.get('stage') not in ACTOR_STAGES or request.get('character_method_diagnostic_frames'):
            raise ValueError('Production split cannot consume a method/environment request')
        declared = request.get('character_activation') or {}
        if (declared != {'mode': activation['mode'], 'gate_file': activation['environment_gate_file'],
                         'gate_id': activation['environment_gate_id']}
                or plan['source_hashes'].get(activation['environment_gate_file']) != activation['environment_gate_sha256']):
            raise ValueError('Production split gate is not the exact request/source-bound acceptance file')
        return PRODUCTION_SCOPE, PRODUCTION_SHOTS[frame], activation
    if frame in FRAMES and frame in request.get('character_method_diagnostic_frames', []):
        if request.get('stage') != 'env_canary':
            raise ValueError('Method split must remain an env_canary diagnostic')
        return METHOD_SCOPE, SHOTS[frame], None
    return None


def _safe_scene_path(directory, filename):
    if not isinstance(filename, str) or Path(filename).name != filename or not filename.endswith('.blend'):
        raise ValueError('Saved native scene name is not an exact Blender snapshot basename')
    root = Path(directory).resolve()
    path = (root / filename).resolve()
    if not path.is_relative_to(root):
        raise ValueError('Saved native scene leaves its snapshot directory')
    return path


def verify_mall_finishing(record, plan, frame, native_sha256):
    """Bind the existing native mall grade before the fade/title chain.

    This checks the original source recipe and its input/output hashes. It
    does not regenerate pixels, change a producer receipt, or accept quality.
    An older producer with another recipe needs its exact source copy.
    """
    from car_references.video01 import mall_appearance_refinement as mall
    appearance = (record.get('builder_metadata') or {}).get('mall_appearance_refinement') or {}
    finish = record.get('mall_display_finishing')
    shot = mall.shot_for_frame(frame)
    if shot is None:
        if appearance.get('applied') or finish is not None:
            raise ValueError('Mall finishing leaked outside its original source frame scope')
        return native_sha256, None
    module = 'car_references/video01/mall_appearance_refinement.py'
    source_sha = plan['source_hashes'].get(module)
    recipe = mall.finishing_recipe(frame)
    request = plan['request']
    if (not source_sha or sha(mall.__file__) != source_sha
            or appearance.get('applied') is not True or appearance.get('frame') != frame
            or appearance.get('shot') != shot or appearance.get('module_sha256') != source_sha
            or appearance.get('display_finishing_recipe') != recipe
            or appearance.get('display_finishing_applied_in_scene') is not False
            or not isinstance(finish, dict) or finish.get('applied') is not True
            or finish.get('module_sha256') != source_sha
            or any(finish.get(k) != v for k, v in recipe.items())
            or finish.get('pass_role') != 'main_beauty'
            or (finish.get('width'), finish.get('height'), finish.get('mode')) !=
               (request['width'], request['height'], 'RGB')
            or finish.get('input_sha256') != native_sha256
            or not isinstance(finish.get('output_sha256'), str)
            or len(finish['output_sha256']) != 64
            or any(c not in '0123456789abcdef' for c in finish['output_sha256'])
            or finish.get('alpha_sha256_before') is not None
            or finish.get('alpha_sha256_after') is not None
            or finish.get('idempotent_existing_output') is not False
            or finish.get('status') != 'DISPLAY_FINISH_APPLIED_NATIVE_AND_MOTION_QA_PENDING'):
        raise ValueError('Native mall finishing source/frame/recipe/hash contract differs')
    values = finish.get('transmission_range', [])
    minimum = finish.get('film_only_min_transmission')
    if (len(values) != 2 or any(not isinstance(v, (int, float)) or not math.isfinite(v) for v in values)
            or not 0 < values[0] <= values[1] <= 1
            or not isinstance(minimum, (int, float)) or not math.isfinite(minimum) or not 0 < minimum <= 1):
        raise ValueError('Native mall finishing exceeded its bounded transmission recipe')
    return finish['output_sha256'], {'module_sha256': source_sha, 'recipe_sha256': canonical(recipe),
        'input_sha256': native_sha256, 'output_sha256': finish['output_sha256'],
        'source_bound_recipe_checked': True, 'pixel_regeneration_claimed': False}


def verify_record(record, *, receipt_dir, plan, frame, final_png, run_id, run_attempt,
                  scene_dir=None, runner_scene_files=None):
    """Check evidence only. A failed job remains failed after an individual check."""
    from car_references.characters.display_split_r01 import STANDARD, PRODUCTION_SCOPE
    expected = expected_scope(plan, frame)
    metadata = record.get('builder_metadata') or {}
    declaration = metadata.get('character_display_split')
    split = record.get('character_display_split_native')
    if expected is None:
        if declaration is not None or split is not None or metadata.get('character_display_split_native') is not None:
            raise ValueError('Native split leaked outside its independently admitted scope')
        return None
    if not isinstance(declaration, dict) or not isinstance(split, dict):
        raise ValueError('An eligible split frame lacks either its builder declaration or completed native passes')
    scope, shot, activation = expected
    production = scope == PRODUCTION_SCOPE
    request = plan['request']
    if request.get('save_blend') is not True or record.get('transition') or record.get('source', {}).get('shot_override') is not None:
        raise ValueError('Split frame is not a standalone actual saved/reopened native scene')
    payload = dict(plan)
    if payload.pop('plan_id') != canonical(payload):
        raise ValueError('Immutable native plan identity differs')
    module = 'car_references/characters/display_split_r01.py'
    if (declaration.get('schema') != SCHEMA or declaration.get('frame') != frame or declaration.get('shot_id') != shot
            or declaration.get('scope') != scope or declaration.get('pose_diagnostic_only') is not (not production)
            or declaration.get('production_actors') is not production or declaration.get('consumed_environment_activation') != activation
            or declaration.get('module_sha256') != plan['source_hashes'].get(module)
            or declaration.get('temporary_build_view_restored') is not True
            or declaration.get('original_palette_targets_unchanged') is not True or declaration.get('actor_view') != STANDARD
            or declaration.get('environment_gate_pass') is not False or declaration.get('final_video_pass') is not False
            or declaration.get('transmission_supported') is not (production and (204 <= frame <= 217 or 475 <= frame <= 489))
            or declaration.get('full_sequence_pass') is not False):
        raise ValueError('Native split source/view/activation declaration differs from its immutable plan')
    if (record.get('frame_zero_based') != frame or record.get('blender_frame') != frame or record.get('shot') != shot
            or (record.get('width'), record.get('height'), record.get('samples'), record.get('engine'), record.get('device')) !=
               (request['width'], request['height'], request['samples'], 'CYCLES', 'CPU')):
        raise ValueError('Native split frame/shot/sample profile differs')
    source = record['source']
    for key, value in {'plan_id': plan['plan_id'], 'git_sha': plan['git_sha'], 'run_id': run_id,
                       'run_attempt': run_attempt, 'builder_module': plan['builder_module']}.items():
        if str(source.get(key)) != str(value):
            raise ValueError('Native split belongs to a different original frame/run/source: ' + key)
    if production:
        from car_references.infra.character_activation import verify_frame_actor_record
        actor_record = verify_frame_actor_record(metadata.get('character_production'), activation, frame)
    else:
        if metadata.get('character_production') or metadata.get('character_activation') or metadata.get('pose_diagnostic_only') is not True:
            raise ValueError('Method split was relabelled as actor production')
        actor_record = metadata.get('character_method_canary') or {}
    actors = actor_record.get('actors')
    palette = declaration.get('native_palette_roundtrips')
    if not actors or not palette or len(actors) != len(palette):
        raise ValueError('Native split omitted an actor palette receipt')
    for actor, bound in zip(actors, palette):
        calibration = actor['display_palette_calibration']
        expected_view = {k: STANDARD[k] for k in ('view_transform', 'look', 'exposure', 'gamma', 'display_device')}
        if (bound.get('actor_id') != actor.get('actor_id') or bound.get('signature') != calibration.get('signature')
                or bound.get('colors') != calibration.get('colors') or not bound.get('colors')
                or bound.get('maximum_permitted_channel_error_8bit') != .75
                or calibration.get('maximum_permitted_channel_error_8bit') != .75
                or calibration.get('view') != expected_view or calibration.get('all_roles_within_numeric_tolerance') is not True
                or any(not math.isfinite(row['max_channel_error_8bit']) or row['max_channel_error_8bit'] > .75
                       for row in bound['colors'].values())):
            raise ValueError('Original Standard palette/target/tolerance binding failed')
    if split != metadata.get('character_display_split_native'):
        raise ValueError('Native split receipt aliases differ')
    helper_sha256 = None
    if production and (204 <= frame <= 217 or 475 <= frame <= 489):
        helper = 'car_references/characters/display_alpha_layers_r01.py'
        helper_sha256 = plan['source_hashes'].get(helper)
        method = ('S10_NATIVE_UNREFRACTED_THIN_SHEET_THREE_PASS_R02' if 204 <= frame <= 217
                  else 'S22_NATIVE_UNREFRACTED_THIN_SHEET_THREE_PASS_R03')
        if (not helper_sha256 or declaration.get('native_optical_method') != method
                or declaration.get('native_alpha_layer_helper_sha256') != helper_sha256
                or split.get('native_alpha_layer_helper_sha256') != helper_sha256):
            raise ValueError('S10/S22 native alpha helper is not bound to its immutable source plan')
    elif declaration.get('native_optical_method') or declaration.get('native_alpha_layer_helper_sha256'):
        raise ValueError('Native alpha declaration leaked outside explicit S10/S22 scope')
    checked = verify_pass_files(split, receipt_dir, frame=frame, width=request['width'], height=request['height'],
        scope=scope, activation=activation, module_sha256=declaration['module_sha256'], helper_sha256=helper_sha256)
    before = read(evidence_path(receipt_dir, split['state_before_file'], frame))
    if (before['view'] != declaration['environment_view'] or before['view']['view_transform'] != 'AgX'
            or before['render']['samples'] != request['samples'] or before['render']['engine'] != 'CYCLES'
            or before['render']['device'] != 'CPU' or not declaration.get('actor_objects')
            or len(set(declaration['actor_objects'])) != len(declaration['actor_objects'])
            or not set(declaration['actor_objects']).issubset({row['name'] for row in before['objects']})):
        raise ValueError('Actual native state no longer matches its original view/actor/sample declaration')
    if (not isinstance(record.get('render_seconds'), (int, float)) or not math.isfinite(record['render_seconds'])
            or abs(record['render_seconds']-split['render_seconds']) > .000501):
        raise ValueError('Final frame timing omits or duplicates a native pass')
    snapshot = record.get('scene_snapshot') or {}
    if (snapshot.get('status') not in {'PACKED_REOPENED_FRAME_SCENE_NOT_FULL_ANIMATION_PROOF',
            'PACKED_AND_BUNDLED_REOPENED_FRAME_SCENE_NOT_FULL_ANIMATION_PROOF'}
            or snapshot.get('file') != split.get('original_saved_scene')
            or snapshot.get('sha256') != split.get('original_saved_scene_sha256')):
        raise ValueError('Native split lacks the matching original saved/reopened scene')
    if scene_dir is not None:
        saved = _safe_scene_path(scene_dir, snapshot['file'])
        if sha(saved) != snapshot['sha256']:
            raise ValueError('Original saved/reopened native scene bytes changed')
        scene_scope = 'ORIGINAL_SAVED_SCENE_BYTES_VERIFIED'
    elif not runner_scene_files or not any(row['file'] == snapshot['file'] and row['sha256'] == snapshot['sha256'] for row in runner_scene_files):
        raise ValueError('Downloaded evidence lacks the original runner snapshot hash')
    else:
        scene_scope = 'ORIGINAL_RUNNER_HASH_VERIFIED_NO_LOCAL_SCENE_DOWNLOAD'
    pre_fade_sha, mall_check = verify_mall_finishing(record, plan, frame, split['composite_sha256'])
    fade, title = record.get('display_fade_finishing') or {}, record.get('title_overlay') or {}
    if (split['composite_sha256'] != record.get('native_main_beauty_sha256')
            or fade.get('input_sha256') != pre_fade_sha
            or fade.get('alpha') != float(metadata.get('display_fade_factor', 1.))
            or fade.get('output_sha256') != title.get('raw_beauty_sha256')):
        raise ValueError('Native composite/fade/title hash chain differs')
    caption = record.get('caption_overlay')
    if caption is not None:
        if (not production or caption.get('frame_zero_based') != frame or caption.get('stage') != request['stage']
                or caption.get('input_sha256') != title.get('final_png_sha256')
                or caption.get('final_png_sha256') != record.get('sha256')):
            raise ValueError('Title/dialogue/final hash chain differs')
    elif title.get('final_png_sha256') != record.get('sha256'):
        raise ValueError('Final PNG differs after title without a declared dialogue finishing step')
    final = png_info(final_png, width=request['width'], height=request['height'], bits=8, channels=3)
    if final['sha256'] != record.get('sha256') or final['bytes'] != record.get('bytes'):
        raise ValueError('Actual final PNG differs from its complete native finishing chain')
    return {'schema': 'CAR_NATIVE_DISPLAY_SPLIT_HOST_CHECK_R01', 'frame_zero_based': frame, 'scope': scope,
        'source_plan_id': plan['plan_id'], 'source_git_sha': plan['git_sha'], 'source_run_id': str(run_id),
        'source_run_attempt': str(run_attempt), 'source_module_sha256': declaration['module_sha256'],
        'environment_gate_id_consumed': activation['environment_gate_id'] if production else None,
        'native_passes': checked, 'original_scene_check_scope': scene_scope,
        'finishing_hash_chain_verified': True, 'mall_finishing_step': mall_check,
        'dialogue_step_present': caption is not None,
        'final_png_sha256': final['sha256'], 'pixel_recomposition_claimed': False,
        'native_image_visual_pass': False, 'motion_contact_pass': False, 'final_video_pass': False,
        'status': 'NATIVE_SPLIT_FILES_AND_FINISHING_CHAIN_VERIFIED_NOT_QUALITY_PASS'}


def verify_artifacts(record, output, *, plan, frame, run_id, run_attempt):
    output = Path(output)
    return verify_record(record, receipt_dir=output/'receipts', plan=plan, frame=frame,
        final_png=output/'frames'/('frame_%06d.png' % frame), run_id=run_id, run_attempt=run_attempt,
        scene_dir=output/'scenes')


def verify_downloaded(receipt_dir, plan_path, final_png, frame, scene_dir=None):
    """Same check for selected downloaded artifacts, retaining the original job label."""
    receipt_dir = Path(receipt_dir)
    plan, job = read(plan_path), read(receipt_dir/'job_receipt.json')
    records = [row for row in read(receipt_dir/'frame_records.json') if row.get('frame_zero_based') == frame]
    if (len(records) != 1 or job.get('plan_id') != plan['plan_id'] or job.get('git_sha') != plan['git_sha']
            or frame not in job.get('expected_frames', [])):
        raise ValueError('Downloaded split lacks its exact original frame/job/plan')
    result = verify_record(records[0], receipt_dir=receipt_dir, plan=plan, frame=frame, final_png=final_png,
        run_id=job['run_id'], run_attempt=job['run_attempt'], scene_dir=scene_dir,
        runner_scene_files=job.get('scene_files'))
    if result is None:
        raise ValueError('Requested downloaded frame is outside split scope')
    result.update(original_job_status_preserved=job['status'], entire_job_success_claimed=False)
    return result


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipts', required=True)
    parser.add_argument('--plan', required=True)
    parser.add_argument('--final-png', required=True)
    parser.add_argument('--frame', type=int, required=True)
    parser.add_argument('--scene-dir')
    parser.add_argument('--report', required=True)
    args = parser.parse_args()
    result = verify_downloaded(args.receipts, args.plan, args.final_png, args.frame, args.scene_dir)
    Path(args.report).write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))

