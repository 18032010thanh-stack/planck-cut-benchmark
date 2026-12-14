"""S24 F587--598 semantic flight review; never ordinary or final footage.

The W stills already prove the frozen R04 geometry/pose/camera binding at
592, 593 and 596. This separate gate permits twelve contiguous diagnostic
frames to inspect the intervening visible flight. It does not alter the R04
evaluator, extend that evaluator's production authority, or evaluate its
failed 598--599 contact bridge. Source-frame time is retained unchanged.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
from pathlib import Path

SCHEMA = 'V01_S24_FRONT_FLIGHT_R18_DIAGNOSTIC_587_598'
REQUEST_KEY = 's24_front_flight_diagnostic_frames'
FRAMES = tuple(range(587, 599))
PROPERTY = 'r18_front_flight_native_json'
HELPER_SHA256 = '17d3c4cc80829f210e37c7e29d45fa2eda00770ff54bbeeec75a4d123ab02668'
PAYLOAD_SHA256 = '3d3b6c86f40fa4f55b284d516f7d890a452eb029cfc5b44cc7514eb9320a4dfe'
GEOMETRY_SHA256 = 'ea2064f549a937be7777f7b729fae96f30ac47ed45ce499bb978ae9156ff1113'


def validate_request_scope(request):
    """Pure request gate; the twelve frames may share a batch with other shots."""
    frames = request.get(REQUEST_KEY)
    if (not isinstance(frames, list) or frames != list(FRAMES)
            or any(type(f) is not int for f in frames)
            or request.get('stage') != 'env_canary'
            or request.get('save_blend') is not True
            or not set(frames).issubset(request.get('frames', []))
            or request.get('audit_mode') or request.get('native_shot_overrides')
            or set(frames).intersection(request.get('component_probe_frames', []))
            or any(set(frames).intersection(request.get(key, [])) for key in request
                   if key.endswith('_diagnostic_frames') and key != REQUEST_KEY)):
        raise ValueError('R18 requires all twelve saved env_canary frames587..598, without same-frame diagnostic or production substitution')
    return {'schema': SCHEMA, 'frames': list(FRAMES), 'diagnostic_only': True,
            'ordinary_and_final_assembly_allowed': False,
            'late_contact_bridge_included': False, 'physical_motion_pass': False}


def validate_frame(frame):
    if type(frame) is not int or frame not in FRAMES:
        raise ValueError('R18 is restricted to integer diagnostic frames587..598; contact/landing is excluded')


def _source():
    from car_references.video01 import front_shell_contact_r04 as candidate
    if hashlib.sha256(Path(candidate.__file__).read_bytes()).hexdigest() != HELPER_SHA256:
        raise RuntimeError('R18 requires the exact W native-proven R04 helper')
    if candidate.PAYLOAD_SHA256 != PAYLOAD_SHA256:
        raise RuntimeError('R18 cannot substitute a different trajectory payload')
    candidate.payload()
    return candidate


def evaluate_pose(frame):
    """Pure selection of the unchanged pre-contact pose; no new fit or clock."""
    validate_frame(frame)
    pose = _source().evaluate_pose(frame, diagnostic_only=True)
    if pose['contact_active'] or pose['physical_motion_pass'] or not pose['diagnostic_only']:
        raise RuntimeError('R18 selected an unsupported contact or accepted-motion state')
    return pose


def _matrix(obj):
    return [float(v) for row in obj.matrix_world for v in row]


def _mesh_state(meshes, include_world=False):
    from car_references.video01.tire_surface_r15 import geometry_signature, material_signature
    result = {}
    for obj in sorted(meshes, key=lambda item: item.name):
        if obj.type != 'MESH' or obj.constraints or obj.parent_type != 'OBJECT':
            raise RuntimeError('R18 requires the original unconstrained mesh children')
        slots = []
        for slot in obj.material_slots:
            mat = slot.material
            if mat is None:
                slots.append(None)
            elif mat.use_nodes:
                slots.append({'name': mat.name, 'shader_sha256': material_signature(mat)})
            else:
                raise RuntimeError('R18 source material lost its native node graph')
        record = {'geometry_uv_normals_slots_sha256': geometry_signature(obj.data),
                  'vertices': len(obj.data.vertices), 'faces': len(obj.data.polygons),
                  'materials': slots, 'parent': obj.parent.name if obj.parent else None,
                  'matrix_basis': [list(row) for row in obj.matrix_basis],
                  'matrix_parent_inverse': [list(row) for row in obj.matrix_parent_inverse],
                  'asset_source_sha256': obj.get('asset_source_sha256'),
                  'hide_render': bool(obj.hide_render)}
        if include_world:
            record['matrix_world'] = _matrix(obj)
        result[obj.name] = record
    return result


def _witness(scene, frame):
    """Inspect the real evaluated pose and exact source mesh; never render locally."""
    import bpy
    from mathutils import Matrix, Vector
    validate_frame(frame)
    candidate = _source()
    expected = evaluate_pose(frame)
    piece = scene.objects.get('V01_CRASH_front_assembly')
    if piece is None or not piece.get('front_shell_contact_r04_json'):
        raise RuntimeError('R18 actual front assembly/candidate declaration is missing')
    receipt = json.loads(piece['front_shell_contact_r04_json'])
    if (receipt.get('candidate_sha256') != PAYLOAD_SHA256
            or receipt.get('frame_zero_based') != float(frame)
            or receipt.get('physical_motion_pass') is not False
            or receipt.get('diagnostic_only') is not True
            or receipt.get('contact_active') is not False):
        raise RuntimeError('R18 rigid-pose scope or provenance changed')
    bpy.context.view_layer.update()
    meshes = sorted([o for o in piece.children if o.type == 'MESH'], key=lambda o: o.name)
    if ((sum(len(o.data.vertices) for o in meshes), sum(len(o.data.polygons) for o in meshes))
            != (3331, 6105) or candidate._geometry_hash(meshes) != GEOMETRY_SHA256):
        raise RuntimeError('R18 differs from the exact native W hood/kidney geometry')
    if (piece.location-Vector(expected['location_local_m'])).length > 2e-6:
        raise RuntimeError('R18 translation differs from the frozen semantic pose')
    rotation = Matrix(expected['rotation_matrix'])
    actual = piece.rotation_quaternion.to_matrix()
    if max(abs(actual[i][j]-rotation[i][j]) for i in range(3) for j in range(3)) > 2e-6:
        raise RuntimeError('R18 orientation differs from the frozen semantic pose')
    if max(abs(float(v)-1.) for v in piece.scale) > 1e-8:
        raise RuntimeError('R18 cannot resize the licensed fragment')
    world = [obj.matrix_world @ v.co for obj in meshes for v in obj.data.vertices]
    minimum = min(float(v.z) for v in world)
    if not math.isfinite(minimum) or minimum < .13999:
        raise RuntimeError('R18 airborne shell penetrated the existing sidewalk')
    camera = scene.camera
    return {'frame_zero_based': frame, 'candidate_payload_sha256': PAYLOAD_SHA256,
            'candidate_helper_sha256': HELPER_SHA256, 'piece_matrix_world': _matrix(piece),
            'native_meshes': _mesh_state(meshes, include_world=True),
            'minimum_geometry_world_z_m': minimum,
            'camera_matrix_world': _matrix(camera), 'camera_lens_mm': float(camera.data.lens),
            'camera_sensor_shift': [camera.data.sensor_fit, float(camera.data.sensor_height),
                                    float(camera.data.shift_x), float(camera.data.shift_y)],
            'late_contact_bridge_included': False, 'physical_motion_pass': False,
            'ordinary_and_final_assembly_allowed': False}


def apply_diagnostic(scene, result, frame):
    """Explicit env_canary route after ordinary environment, before beauty."""
    validate_frame(frame)
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('R18 native work is restricted to GitHub Blender')
    if (result.get('shot_id') != 'V01_S24' or result.get('frame') != frame
            or result.get('pose_diagnostic_only') or result.get('actor_content_included')
            or result.get('character_activation') or scene.get('pose_diagnostic_only')):
        raise RuntimeError('R18 requires a fresh ordinary S24 base, then explicit diagnostic exclusion')
    import bpy
    from car_references.video01.crash_debris import _front_plate_ray_evidence
    from car_references.video01.interaction_registry import build_interaction_registry
    candidate = _source()
    piece = scene.objects.get('V01_CRASH_front_assembly')
    anchor = scene.objects.get('V01_CRASH_ANCHOR_front_assembly')
    root = scene.objects.get('V01_CRASH_DEBRIS_ROOT')
    diagnostics = result.get('crash_debris')
    if (piece is None or anchor is None or root is None or piece.get(PROPERTY)
            or not isinstance(diagnostics, dict) or diagnostics.get('frame') != frame):
        raise RuntimeError('R18 source ownership/debris metadata is missing or stale')
    meshes = [o for o in piece.children if o.type == 'MESH']
    bpy.context.view_layer.update()
    before_meshes = _mesh_state(meshes)
    owned = {piece, *piece.children_recursive, anchor}
    protected = {o.name: _matrix(o) for o in scene.objects if o not in owned}
    roster = {o.name for o in scene.objects}
    prior = copy.deepcopy(diagnostics['pieces']['front_assembly'])
    applied = candidate.apply_front_shell_candidate(scene, piece, frame,
                                                     diagnostic_only=True, diagnostics=diagnostics)
    if applied['contact_active']:
        raise RuntimeError('R18 may not invoke the rejected late contact bridge')
    if before_meshes != _mesh_state(meshes):
        raise RuntimeError('R18 rigid pose changed original geometry, UVs, normals, shaders or child transforms')
    if frame == 598:
        plate = scene.objects.get('V01_CRASH_plate')
        if plate is None:
            raise RuntimeError('R18 lost the independent plate at the end holdout')
        diagnostics['front_plate_occlusion'] = _front_plate_ray_evidence(piece, plate, scene.camera)
    root['debris_diagnostics_json'] = json.dumps(diagnostics, sort_keys=True)
    bpy.context.view_layer.update()
    if (roster != {o.name for o in scene.objects}
            or any(_matrix(scene.objects[name]) != state for name, state in protected.items())):
        raise RuntimeError('R18 changed unowned world, camera, another fragment, or object roster')
    for row in result.get('interactions', []):
        if row.get('object_id') == anchor.name:
            row.update(matrix_world=[list(v) for v in anchor.matrix_world],
                       matrix_local=[list(v) for v in anchor.matrix_local],
                       world_position=list(anchor.matrix_world.translation),
                       status='R18_FLIGHT_DIAGNOSTIC_NOT_ACCEPTED_PRODUCTION')
    result['pose_diagnostic_only'] = True
    result['quality_pass'] = False
    result['status'] = 'R18_FRONT_FLIGHT_DIAGNOSTIC_NATIVE_MOTION_REVIEW_REQUIRED'
    result['interaction_registry'] = build_interaction_registry(result, scene)
    result['interaction_registry']['pose_diagnostic_only'] = True
    scene['interaction_manifest'] = json.dumps(result['interactions'], sort_keys=True)
    scene['interaction_registry_manifest'] = json.dumps(result['interaction_registry'], sort_keys=True)
    scene['pose_diagnostic_only'] = True
    scene['quality_gate'] = 'R18_DIAGNOSTIC_FLIGHT_NOT_ORDINARY_ENVIRONMENT_OR_FINAL'
    proof = {'schema': SCHEMA, 'prior_front': prior, 'applied_candidate': applied,
             'native_witness': _witness(scene, frame),
             'unowned_transforms_preserved': len(protected), 'unchanged_mesh_materials': True,
             'frame_range': [587, 598], 'source_timing_fps': 24,
             'late_contact_bridge_included': False, 'pose_diagnostic_only': True,
             'ordinary_and_final_assembly_allowed': False, 'physical_motion_pass': False,
             'native_visual_pass': False, 'native_motion_pass': False, 'full_video_qa_rounds': 0}
    piece[PROPERTY] = json.dumps(proof, sort_keys=True)
    result['s24_front_flight_native_diagnostic'] = proof
    return proof


def verify_scene(scene, frame, *, actual_save_reopen=False):
    """Retain honest per-chunk save/reopen status; all frames get a native witness."""
    validate_frame(frame)
    piece = scene.objects.get('V01_CRASH_front_assembly')
    if piece is None or not piece.get(PROPERTY) or scene.get('pose_diagnostic_only') is not True:
        raise RuntimeError('R18 scene lost its diagnostic exclusion or witness')
    proof = json.loads(piece[PROPERTY])
    if (proof.get('schema') != SCHEMA or proof.get('ordinary_and_final_assembly_allowed') is not False
            or proof.get('physical_motion_pass') is not False or proof.get('late_contact_bridge_included') is not False):
        raise RuntimeError('R18 cannot become accepted production by serialization')
    now = _witness(scene, frame)
    if now != proof['native_witness']:
        raise RuntimeError('R18 native geometry, materials, pose or camera changed after its witness')
    return {'schema': SCHEMA, 'frame_zero_based': frame,
            'actual_native_save_reopen_performed': actual_save_reopen is True,
            'native_pose_mesh_material_camera_witness_equal': True,
            'late_contact_bridge_included': False, 'pose_diagnostic_only': True,
            'ordinary_and_final_assembly_allowed': False, 'physical_motion_pass': False,
            'native_visual_pass': False, 'native_motion_pass': False, 'full_video_qa_rounds': 0}
