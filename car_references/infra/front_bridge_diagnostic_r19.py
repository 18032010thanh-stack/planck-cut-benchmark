"""Explicit native canary for one S24 camera plus the true front support.

No native execution outside GitHub. Explicit diagnostics and separately
bound fresh ordinary candidates share this native geometry core. Source
XY/rotation remains authored animation, never a force-simulation claim.
Only the front root and its semantic anchor move.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
from pathlib import Path

SCHEMA = 'V01_S24_FRONT_BRIDGE_R19_NATIVE_DIAGNOSTIC'
REQUEST_KEY = 's24_front_bridge_diagnostic_frames'
CAMERA_REQUEST_KEY = 's24_single_camera_diagnostic_frames'
PROPERTY = 'r19_front_bridge_native_json'
FLIGHT_GUARD_SHA256 = '1e76ac12a69df84c3106e020ad5e3d35e19346c116869f0909d25f901c1c5e8e'


def _candidate():
    # Standalone direct_plan/plan run with only infra on sys.path. Admission
    # is pure and must not import the native package before Blender starts.
    from car_references.video01 import front_contact_bridge_r19
    return front_contact_bridge_r19


def validate_request_scope(request):
    frames = request.get(REQUEST_KEY)
    if (not isinstance(frames, list) or not frames
            or any(type(f) is not int or not 587 <= f <= 622 for f in frames)
            or len(set(frames)) != len(frames)
            or frames != sorted(frames)
            or request.get('stage') != 'env_canary'
            or request.get('save_blend') is not True
            or not set(frames).issubset(request.get('frames', []))
            or not set(frames).issubset(request.get(CAMERA_REQUEST_KEY, []))
            or request.get('audit_mode') or request.get('native_shot_overrides')
            or set(frames).intersection(request.get('component_probe_frames', []))
            or any(set(frames).intersection(request.get(key, [])) for key in request
                   if key.endswith('_diagnostic_frames')
                   and key not in (REQUEST_KEY, CAMERA_REQUEST_KEY,
                                   's24_foreground_wheel_bridge_diagnostic_frames',
                                   'character_method_diagnostic_frames'))):
        raise ValueError('R19 requires saved env_canary frames587..622 paired with the single-camera diagnostic, without another same-frame pose diagnostic')
    return {'schema': SCHEMA, 'frames': list(frames), 'diagnostic_only': True,
            'required_camera_key': CAMERA_REQUEST_KEY,
            'ordinary_final_use_allowed': False, 'force_simulation_pass': False}


def _frame(frame):
    if type(frame) is not int or not 587 <= frame <= 622:
        raise ValueError('R19 native scope is integer canary frames587..622')
    return frame


def _runtime():
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('R19 native work is restricted to GitHub Blender')


def _guard_module():
    from . import front_flight_diagnostic_r18 as flight
    if hashlib.sha256(Path(flight.__file__).read_bytes()).hexdigest() != FLIGHT_GUARD_SHA256:
        raise RuntimeError('R19 source geometry/material guard changed')
    _candidate().provenance()
    return flight


def _matrix(obj):
    return [list(row) for row in obj.matrix_world]


def _witness(scene, frame, mode=None):
    """Actual licensed vertices plus a ray into the unchanged existing slab."""
    import bpy
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree
    from car_references.video01 import s24_single_camera_r18 as camera_helper
    from car_references.video01.tire_surface_r15 import geometry_signature

    _runtime(); _frame(frame)
    from . import s24_execution_mode_r22 as execution
    bound = execution.require(scene,frame,mode)
    mode = bound['identity']['execution_mode']
    candidate = _candidate()
    guard = _guard_module()
    camera_receipt = camera_helper.verify_scene(scene, required=True,mode=mode)
    if camera_receipt.get('frame_zero_based') != frame:
        raise RuntimeError('R19 single-camera declaration is from another frame')
    expected = candidate.evaluate_pose(frame, diagnostic_only=True)
    p = candidate.payload()
    piece = scene.objects.get('V01_CRASH_front_assembly')
    if (piece is None or piece.parent is None
            or piece.parent.name != 'V01_CRASH_DEBRIS_ROOT'
            or piece.constraints or piece.parent_type != 'OBJECT'):
        raise RuntimeError('R19 original unconstrained front ownership is missing')
    bpy.context.view_layer.update()
    if max(abs(piece.matrix_world[i][j] - expected['piece_world_matrix'][i][j])
           for i in range(4) for j in range(4)) > 2e-6:
        raise RuntimeError('R19 native front differs from its fixed mapped pose')
    if max(abs(float(value) - 1.) for value in piece.scale) > 1e-8:
        raise RuntimeError('R19 cannot resize licensed front geometry')
    pivot = list(piece.get('original_source_center', []))
    if (len(pivot) != 3 or max(abs(a - b) for a, b in zip(
            pivot, p['original_animation_pivot_car_m'])) > 1e-7):
        raise RuntimeError('R19 original source animation pivot changed')
    meshes = sorted([obj for obj in piece.children if obj.type == 'MESH'],
                    key=lambda obj: obj.name)
    if ((sum(len(obj.data.vertices) for obj in meshes),
         sum(len(obj.data.polygons) for obj in meshes)) != (3331, 6105)
            or candidate.old._geometry_hash(meshes) != candidate.GEOMETRY_SHA256
            or any(obj.get('asset_source_sha256') != p['asset_sha256'] for obj in meshes)):
        raise RuntimeError('R19 native front is not the exact licensed hood/kidney geometry')
    world = [(obj.name, v.index, obj.matrix_world @ v.co)
             for obj in meshes for v in obj.data.vertices]
    minimum = min(float(point.z) for _, _, point in world)
    if (not math.isfinite(minimum) or minimum < .13999
            or abs(minimum - expected['minimum_geometry_world_z_m']) > 2e-6):
        raise RuntimeError('R19 actual whole-mesh clearance differs from the source geometry proof')
    slab = scene.objects.get(p['existing_support_object'])
    if slab is None or slab.type != 'MESH' or slab.hide_render:
        raise RuntimeError('R19 unchanged native sidewalk is missing')
    surface = {'object': slab.name, 'matrix_world': _matrix(slab),
               'geometry_uv_normals_slots_sha256': geometry_signature(slab.data)}
    contacts = []
    if expected['contact_active']:
        deps = bpy.context.evaluated_depsgraph_get()
        tree = BVHTree.FromObject(slab, deps)
        inv = slab.matrix_world.inverted()
        for contact in expected['contacts']:
            target = Vector(contact['contact_world_m'])
            name, vertex_index, actual = min(world, key=lambda row: (row[2] - target).length)
            error = float((actual - target).length)
            if error > 2e-6:
                raise RuntimeError('R19 contact is not an actual unchanged licensed vertex')
            start = inv @ (actual + Vector((0., 0., 2.)))
            direction = (inv.to_3x3() @ Vector((0., 0., -1.))).normalized()
            hit, normal, polygon, _ = tree.ray_cast(start, direction, 4.)
            if hit is None:
                raise RuntimeError('R19 support vertex lies outside the actual native slab')
            hit_world = slab.matrix_world @ hit
            normal_world = (inv.transposed().to_3x3() @ normal).normalized()
            gap = float((actual - hit_world).dot(normal_world))
            if (abs(gap) > 2e-5 or normal_world.z < .9999
                    or abs(hit_world.z - p['existing_support_z_m']) > 2e-6):
                raise RuntimeError('R19 actual native surface gap/normal differs from the unchanged slab')
            contacts.append({'mesh': name, 'native_vertex_index': vertex_index,
                             'combined_source_vertex_index': contact['combined_geometry_vertex_index'],
                             'actual_vertex_world_m': list(actual), 'source_vertex_error_m': error,
                             'actual_support_polygon': polygon, 'hit_world_m': list(hit_world),
                             'normal_world': list(normal_world), 'gap_m': gap})
        if not contacts:
            raise RuntimeError('R19 active support has no native vertex evidence')
    if frame >= 606 and (len(contacts) != 3
                         or min(p['stable_support_barycentrics']) <= 0.):
        raise RuntimeError('R19 stable end pose lost its original three-vertex support')
    return {'schema': execution.schema(SCHEMA,mode), 'frame_zero_based': frame,
            'execution_mode':mode,'retained_pose_is_historical_math_contract':True,
            'candidate_payload_sha256': candidate.PAYLOAD_SHA256,
            'candidate_mode': expected['mode'],
            'piece_matrix_world': _matrix(piece),
            'native_meshes': guard._mesh_state(meshes, include_world=True),
            'minimum_geometry_world_z_m': minimum,
            'contact_active': expected['contact_active'],
            'actual_native_surface_contacts': contacts,
            'existing_surface': surface,
            'camera_matrix_world': _matrix(scene.camera),
            'camera_lens_mm': float(scene.camera.data.lens),
            'single_camera_state_sha256': camera_receipt['state_sha256'],
            'force_simulation_pass': False, 'ordinary_final_use_allowed': False}


def _apply(scene, result, frame, mode):
    from . import s24_execution_mode_r22 as execution
    _runtime(); _frame(frame)
    execution.require(scene,frame,mode)
    candidate = _candidate()
    from mathutils import Matrix
    import bpy
    from car_references.video01 import s24_single_camera_r18 as camera_helper
    from car_references.video01.interaction_registry import build_interaction_registry
    if (result.get('shot_id') != 'V01_S24' or result.get('frame') != frame
            or not scene.get(camera_helper.DECLARATION)
            or not result.get('s24_single_camera_r18')
            or result.get('actor_content_included') or result.get('character_method_canary')
            or result.get('s24_front_flight_native_diagnostic')
            or result.get('s24_front_shell_native_diagnostic')):
        raise RuntimeError('R19 requires the same-frame single-camera candidate before actor, without an old front diagnostic')
    camera_helper.verify_scene(scene, required=True,mode=mode)
    guard = _guard_module()
    piece = scene.objects.get('V01_CRASH_front_assembly')
    anchor = scene.objects.get('V01_CRASH_ANCHOR_front_assembly')
    root = scene.objects.get('V01_CRASH_DEBRIS_ROOT')
    diagnostics = result.get('crash_debris')
    if (piece is None or anchor is None or root is None or piece.get(PROPERTY)
            or piece.parent != root or anchor.parent != root
            or not isinstance(diagnostics, dict) or diagnostics.get('frame') != frame):
        raise RuntimeError('R19 source ownership or crash metadata is missing/stale')
    bpy.context.view_layer.update()
    meshes = [obj for obj in piece.children if obj.type == 'MESH']
    before = guard._mesh_state(meshes)
    owned = {piece, *piece.children_recursive, anchor}
    protected = {obj.name: _matrix(obj) for obj in scene.objects if obj not in owned}
    roster = {obj.name for obj in scene.objects}
    prior = copy.deepcopy(diagnostics['pieces']['front_assembly'])
    pose = candidate.evaluate_pose(frame, diagnostic_only=True)
    # Parent-relative transform follows from the unchanged parent inverse.
    # No camera, root, mesh, child transform or common surface is translated.
    if max(abs(float(value) - 1.) for value in piece.scale) > 1e-8:
        raise RuntimeError('R19 inherited front metric scale is not one')
    parent_basis = piece.parent.matrix_world @ piece.matrix_parent_inverse
    local = parent_basis.inverted() @ Matrix(pose['piece_world_matrix'])
    location, quaternion, scale = local.decompose()
    if max(abs(float(value) - 1.) for value in scale) > 2e-6:
        raise RuntimeError('R19 parent basis would require changing licensed metric scale')
    piece.rotation_mode = 'QUATERNION'
    piece.rotation_quaternion = quaternion
    piece.location = location
    # Assign authored unit scale directly; do not inherit float32 matrix
    # decomposition roundoff as a new metric scale on the licensed assembly.
    piece.scale = (1., 1., 1.)
    bpy.context.view_layer.update()
    anchor_parent = anchor.parent.matrix_world @ anchor.matrix_parent_inverse
    anchor.location = anchor_parent.inverted() @ piece.matrix_world.translation
    bpy.context.view_layer.update()
    if before != guard._mesh_state(meshes):
        raise RuntimeError('R19 changed original geometry/UV/normals/materials or authored mesh transforms')
    if (roster != {obj.name for obj in scene.objects}
            or any(_matrix(scene.objects[name]) != matrix for name, matrix in protected.items())):
        raise RuntimeError('R19 changed an unowned transform, camera or object roster')
    witness = _witness(scene, frame,mode)
    diagnostics['pieces']['front_assembly'].update(
        position=list(piece.location), rotation_xyz_radians=list(piece.rotation_quaternion.to_euler('XYZ')),
        minimum_geometry_world_z=witness['minimum_geometry_world_z_m'],
        support_surface='unchanged native Sale sidewalk slab; R19 original-vertex contact',
        front_bridge_r19=pose)
    diagnostics['front_plate_occlusion'] = {
        'status': 'REMEASURE_AFTER_ALL_S24_DEBRIS_BRIDGES',
        'prior_base_occlusion_invalidated_by_front_bridge': True}
    root['debris_diagnostics_json'] = json.dumps(diagnostics, sort_keys=True)
    for row in result.get('interactions', []):
        if row.get('object_id') == anchor.name:
            row.update(matrix_world=_matrix(anchor), matrix_local=[list(v) for v in anchor.matrix_local],
                       world_position=list(anchor.matrix_world.translation),
                       status=('R19_TRUE_SUPPORT_DIAGNOSTIC_NOT_ACCEPTED_PRODUCTION' if mode == execution.DIAGNOSTIC
                               else 'R22_ORDINARY_FRONT_CANDIDATE_ACTUAL_MOTION_REVIEW_PENDING'))
    result['pose_diagnostic_only'] = mode == execution.DIAGNOSTIC
    result['quality_pass'] = False
    result['status'] = ('R19_FRONT_TRUE_SURFACE_NATIVE_DIAGNOSTIC_REVIEW_REQUIRED' if mode == execution.DIAGNOSTIC
                        else 'R22_ORDINARY_FRONT_CONTINUOUS_CANDIDATE_REVIEW_REQUIRED')
    result['interaction_registry'] = build_interaction_registry(result, scene)
    result['interaction_registry']['pose_diagnostic_only'] = mode == execution.DIAGNOSTIC
    scene['interaction_manifest'] = json.dumps(result['interactions'], sort_keys=True)
    scene['interaction_registry_manifest'] = json.dumps(result['interaction_registry'], sort_keys=True)
    if mode == execution.DIAGNOSTIC:
        scene['pose_diagnostic_only'] = True
    scene['quality_gate'] = ('R19_FRONT_BRIDGE_NOT_ORDINARY_ENVIRONMENT_OR_FINAL' if mode == execution.DIAGNOSTIC
                            else 'R22_ORDINARY_FRONT_IMAGE_AND_CONTINUOUS_MOTION_PENDING')
    proof = {'schema': execution.schema(SCHEMA,mode), 'prior_front': prior, 'applied_candidate': pose,
             'frame_zero_based':frame,**execution.state_fields(scene,frame,mode),
             'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             'retained_applied_candidate_is_historical_math_contract':True,
             'native_witness': witness, 'unowned_transforms_preserved': len(protected),
             'unchanged_mesh_materials': True, 'pose_diagnostic_only': mode == execution.DIAGNOSTIC,
             'ordinary_final_use_allowed': False, 'force_simulation_pass': False,
             'native_visual_pass': False, 'native_motion_pass': False, 'full_video_qa_rounds': 0}
    proof['state_sha256'] = execution.sha(proof)
    piece[PROPERTY] = json.dumps(proof, sort_keys=True)
    execution.complete(scene,frame,mode,'front',proof['state_sha256'])
    result['s24_front_bridge_native_diagnostic' if mode == execution.DIAGNOSTIC
           else 's24_front_bridge_native_production'] = proof
    return proof


def apply_diagnostic(scene, result, frame):
    from .s24_execution_mode_r22 import DIAGNOSTIC
    return _apply(scene,result,frame,DIAGNOSTIC)


def apply_production(scene, result, frame):
    from .s24_execution_mode_r22 import ORDINARY
    return _apply(scene,result,frame,ORDINARY)


def verify_scene(scene, frame, *, actual_save_reopen=False, mode=None):
    from . import s24_execution_mode_r22 as execution
    _runtime(); _frame(frame)
    execution.require(scene,frame,mode)
    piece = scene.objects.get('V01_CRASH_front_assembly')
    if piece is None or not piece.get(PROPERTY):
        raise RuntimeError('R19 saved scene lost its bound native front witness')
    proof = json.loads(piece[PROPERTY]); digest = proof.pop('state_sha256',None)
    if (digest != execution.sha(proof) or proof.get('frame_zero_based') != frame
            or proof.get('module_sha256') != hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
            or proof.get('ordinary_final_use_allowed') is not False
            or proof.get('force_simulation_pass') is not False):
        raise RuntimeError('R19 saved front identity/source/authority changed')
    mode = execution.verify_state(scene,frame,proof,digest,'front',SCHEMA,mode)
    if proof.get('pose_diagnostic_only') is not (mode == execution.DIAGNOSTIC):
        raise RuntimeError('R19 front proof changed its pre-bound diagnostic exclusion')
    now = _witness(scene, frame,mode)
    if now != proof['native_witness']:
        raise RuntimeError('R19 actual pose/geometry/material/camera/support changed after its native witness')
    from car_references.video01.crash_debris import _front_plate_ray_evidence
    plate = scene.objects.get('V01_CRASH_plate')
    if plate is None:
        raise RuntimeError('R19 lost the independent original plate')
    return {'schema': execution.schema(SCHEMA,mode), 'frame_zero_based': frame,
            'execution_mode':mode,'state_sha256':digest,
            'native_witness_sha256':execution.sha(now),
            'actual_native_save_reopen_performed': actual_save_reopen is True,
            'native_pose_mesh_material_camera_surface_witness_equal': True,
            'actual_native_surface_contact_count': len(now['actual_native_surface_contacts']),
            'front_plate_native_rays_at_verification': _front_plate_ray_evidence(piece, plate, scene.camera),
            'pose_diagnostic_only': mode == execution.DIAGNOSTIC, 'ordinary_final_use_allowed': False,
            'force_simulation_pass': False, 'native_visual_pass': False,
            'native_motion_pass': False, 'full_video_qa_rounds': 0}
