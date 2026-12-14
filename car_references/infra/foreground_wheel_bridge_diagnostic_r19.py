"""GitHub-only native proof of the bounded foreground-wheel bridge.

The original licensed mesh, tread, radius and child transforms are immutable.
The full evaluated tire and rim are ray-tested against existing native ground.
One native core supports explicit canaries and fresh ordinary candidates.
Its contact evidence never establishes source motion or recovered forces.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
from pathlib import Path

SCHEMA = 'V01_S24_FOREGROUND_WHEEL_R19_NATIVE_DIAGNOSTIC'
REQUEST_KEY = 's24_foreground_wheel_bridge_diagnostic_frames'
CAMERA_REQUEST_KEY = 's24_single_camera_diagnostic_frames'
PROPERTY = 'foreground_wheel_bridge_r19_json'
PIECE = 'V01_CRASH_wheel_foreground'
ANCHOR = 'V01_CRASH_ANCHOR_wheel_foreground'
MESH = 'V01_CRASH_wheel_foreground_source'
ASSET_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
MATRIX_LIMIT = 2e-6
PROFILE_LIMIT = 2e-5
COMPATIBLE = {REQUEST_KEY, CAMERA_REQUEST_KEY,
              's24_front_bridge_diagnostic_frames', 'character_method_diagnostic_frames'}


def _candidate():
    # Keep the standalone request planner independent of native-package and
    # numerical imports. Native code checks the declaration when it runs.
    from car_references.video01 import foreground_wheel_bridge_r19
    if foreground_wheel_bridge_r19.DECLARATION != PROPERTY:
        raise RuntimeError('Wheel R19 native declaration differs from its lightweight gate')
    return foreground_wheel_bridge_r19


def validate_request_scope(request):
    frames = request.get(REQUEST_KEY)
    if (not isinstance(frames, list) or not frames
            or any(type(frame) is not int or not 592 <= frame <= 622 for frame in frames)
            or frames != sorted(set(frames))
            or request.get('stage') != 'env_canary' or request.get('save_blend') is not True
            or not set(frames).issubset(request.get('frames', []))
            or not set(frames).issubset(request.get(CAMERA_REQUEST_KEY, []))
            or request.get('character_activation') or request.get('audit_mode')
            or request.get('native_shot_overrides')
            or set(frames).intersection(request.get('component_probe_frames', []))
            or any(set(frames).intersection(request.get(key, [])) for key in request
                   if key.endswith('_diagnostic_frames') and key not in COMPATIBLE)
            or not set(frames).intersection(request.get('character_method_diagnostic_frames', [])).issubset({622})):
        raise ValueError('Wheel R19 requires saved integer592..622 single-camera canaries, with only compatible front/622 method diagnostics')
    return {'schema': SCHEMA, 'frames': list(frames), 'diagnostic_only': True,
            'ordinary_final_use_allowed': False, 'force_simulation_pass': False}


def _runtime(frame):
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Wheel R19 native execution is restricted to GitHub Blender')
    if type(frame) is not int or not 592 <= frame <= 622:
        raise ValueError('Wheel R19 native scope is integer592..622 canaries')
    _candidate().load_profile()


def _matrix(obj):
    return [list(row) for row in obj.matrix_world]


def _native_context(scene):
    """Use authored child matrices, never an inverse of the posed wheel root."""
    import bpy
    import numpy as np
    from car_references.video01 import foreground_wheel_contact_r16 as surface
    from car_references.video01 import s24_metric_camera_r17 as retained
    candidate = _candidate()

    piece = scene.objects.get(PIECE)
    anchor = scene.objects.get(ANCHOR)
    root = scene.objects.get('V01_CRASH_DEBRIS_ROOT')
    if (piece is None or anchor is None or root is None or piece.parent != root or anchor.parent != root
            or piece.parent_type != 'OBJECT' or anchor.parent_type != 'OBJECT'
            or piece.constraints or anchor.constraints or piece.animation_data or anchor.animation_data
            or max(abs(float(x)-1.) for x in piece.scale) > 1e-8):
        raise RuntimeError('Wheel R19 lost the original unit-scale unconstrained piece/anchor ownership')
    meshes = [obj for obj in piece.children_recursive if obj.type == 'MESH']
    if (len(meshes) != 1 or meshes[0].name != MESH
            or meshes[0].parent != piece or len(piece.children_recursive) != 1
            or meshes[0].hide_render or meshes[0].modifiers or meshes[0].animation_data
            or meshes[0].get('asset_source_sha256') != ASSET_SHA256):
        raise RuntimeError('Wheel R19 requires the one unchanged visible licensed tire/rim mesh')
    bpy.context.view_layer.update()
    states = retained._mesh_states(meshes)
    if states[MESH]['geometry_uv_normals_slots_sha256'] != candidate.GEOMETRY_PIN:
        raise RuntimeError('Wheel R19 original geometry/UV/normals/slots signature changed')
    obj = meshes[0]
    local = obj.matrix_parent_inverse @ obj.matrix_basis
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        points = np.asarray([tuple(local @ vertex.co) for vertex in mesh.vertices], dtype=np.float64)
    finally:
        evaluated.to_mesh_clear()
    if points.shape != (12670, 3) or not np.isfinite(points).all():
        raise RuntimeError('Wheel R19 must retain all12670 evaluated rim and tire vertices')
    ground = surface._surface_context(scene)
    # The reused profile proof sampled Y<=8.70. Extend it through the exact
    # new route and every local shoulder at all six independently requested times.
    maximum_error = ground['profile_max_error_m']
    x_min, x_max = .30, .93
    for x in np.linspace(x_min, x_max, 29):
        for frame in (592, 598, 602, 606, 614, 622):
            y = candidate.path_at(frame)[0][1]
            for offset in (-.34, 0., .34):
                height, _ = ground['ray'](float(x), y+offset)
                maximum_error = max(maximum_error, abs(height-float(ground['height'](x))))
    if maximum_error > PROFILE_LIMIT:
        raise RuntimeError('Wheel R19 actual ground is not the declared full-route extruded profile')
    ground['full_route_profile_max_error_m'] = maximum_error
    return piece, anchor, root, meshes, points, states, ground


def _expected(points, ground, frame):
    import numpy as np
    candidate = _candidate()
    unique = np.unique(points, axis=0)
    state = candidate.replay(frame, unique, ground['height'])
    state['all_evaluated_vertex_count'] = len(points)
    state['exact_unique_local_vertex_count'] = len(unique)
    state['stable_local_vertices_sha256'] = hashlib.sha256(points.astype('<f8').tobytes()).hexdigest()
    return state


def _contact(scene, piece, ground, expected, frame):
    from car_references.video01 import s24_metric_camera_r17 as retained
    candidate = _candidate()
    points = retained._world_vertices(scene, piece)
    if len(points) != 12670:
        raise RuntimeError('Wheel R19 contact did not observe every original evaluated vertex')
    gaps, surfaces = [], set()
    for point in points:
        height, owner = ground['ray'](point.x, point.y)
        gaps.append(float(point.z-height))
        surfaces.add(owner)
    minimum = min(gaps)
    expected_gap = candidate.CLEARANCE + expected['clearance_above_contact_m']
    if (not all(math.isfinite(gap) for gap in gaps) or minimum < -2e-6
            or abs(minimum-expected_gap) > PROFILE_LIMIT):
        raise RuntimeError('Wheel R19 evaluated native geometry penetrates or differs from actual support replay')
    if surfaces - {'Sale road continuous surface', 'Sale near concrete gutter'}:
        raise RuntimeError('Wheel R19 unexpectedly uses the old curb/sidewalk support')
    late_proof = retained._wheel_contact(scene, piece, ground) if frame >= 606 else None
    index = min(range(len(points)), key=gaps.__getitem__)
    return {'evaluated_vertex_count': len(points), 'minimum_surface_gap_m': minimum,
            'minimum_gap_vertex_index': index, 'minimum_gap_world_m': list(points[index]),
            'maximum_wheel_world_x_m': max(float(point.x) for point in points),
            'minimum_geometry_world_z_m': min(float(point.z) for point in points),
            'penetrating_vertex_count_over_2um': sum(gap < -2e-6 for gap in gaps),
            'expected_replay_clearance_m': expected_gap, 'support_surface_names': sorted(surfaces),
            'unchanged_late_R17_contact_guard': late_proof,
            'contact_candidate': True, 'source_motion_pass': False, 'shadow_contact_visual_pass': False}


def _witness(scene, frame, mode=None):
    from mathutils import Euler, Matrix
    from car_references.video01 import s24_single_camera_r18 as camera
    from car_references.video01 import s24_metric_camera_r17 as retained
    _runtime(frame)
    from . import s24_execution_mode_r22 as execution
    bound = execution.require(scene,frame,mode)
    mode = bound['identity']['execution_mode']
    candidate = _candidate()
    camera_receipt = camera.verify_scene(scene, required=True,mode=mode)
    if camera_receipt.get('frame_zero_based') != frame:
        raise RuntimeError('Wheel R19 camera receipt is from another frame')
    piece, anchor, root, meshes, points, states, ground = _native_context(scene)
    expected = _expected(points, ground, frame)
    target = Matrix.Translation(expected['world_center_m']) @ Euler(expected['rotation_xyz_radians'], 'XYZ').to_matrix().to_4x4()
    if (retained._matrix_error(_matrix(piece), [list(row) for row in target]) > MATRIX_LIMIT
            or max(abs(float(a)-b) for a, b in zip(anchor.matrix_world.translation, expected['world_center_m'])) > MATRIX_LIMIT):
        raise RuntimeError('Wheel R19 root/semantic anchor differs from its deterministic replay')
    return {'schema': execution.schema(SCHEMA,mode), 'frame_zero_based': frame,
            'execution_mode':mode,
            'profile_sha256': candidate.DATA_SHA256,
            'single_camera_state_sha256': camera_receipt['state_sha256'],
            'actual_camera': retained._camera_state(scene.camera),
            'piece_matrix_world': _matrix(piece), 'anchor_matrix_world': _matrix(anchor),
            'native_meshes': states, 'physics': expected,
            'native_ground_sha256': ground['sha256'],
            'full_route_profile_max_error_m': ground['full_route_profile_max_error_m'],
            'actual_native_contact': _contact(scene, piece, ground, expected, frame),
            'ordinary_final_use_allowed': False, 'force_simulation_pass': False}


def _apply(scene, result, frame, mode):
    from . import s24_execution_mode_r22 as execution
    _runtime(frame)
    execution.require(scene,frame,mode)
    candidate = _candidate()
    import bpy
    from mathutils import Euler, Matrix
    from car_references.video01 import s24_single_camera_r18 as camera
    from car_references.video01 import s24_metric_camera_r17 as retained
    from car_references.video01.interaction_registry import build_interaction_registry

    diagnostics = result.get('crash_debris')
    if (result.get('shot_id') != 'V01_S24' or result.get('frame') != frame
            or not result.get('s24_single_camera_r18') or not scene.get(camera.DECLARATION)
            or result.get('actor_content_included') or result.get('character_method_canary')
            or result.get('s24_metric_camera_r17')
            or not isinstance(diagnostics, dict) or diagnostics.get('frame') != frame):
        raise RuntimeError('Wheel R19 requires same-frame single-camera environment before actor')
    piece, anchor, root, meshes, points, before, ground = _native_context(scene)
    if piece.get(PROPERTY) or piece.get('foreground_wheel_contact_r16_json'):
        raise RuntimeError('Wheel R19 cannot be applied twice or mixed with the earlier wheel experiment')
    owned = {piece, anchor, *piece.children_recursive}
    protected = {obj.name: _matrix(obj) for obj in scene.objects if obj not in owned}
    roster = {obj.name for obj in scene.objects}
    prior = copy.deepcopy(diagnostics['pieces']['wheel_foreground'])
    expected = _expected(points, ground, frame)
    target = Matrix.Translation(expected['world_center_m']) @ Euler(expected['rotation_xyz_radians'], 'XYZ').to_matrix().to_4x4()
    parent_basis = piece.parent.matrix_world @ piece.matrix_parent_inverse
    local = parent_basis.inverted() @ target
    location, quaternion, scale = local.decompose()
    if max(abs(float(value)-1.) for value in scale) > MATRIX_LIMIT:
        raise RuntimeError('Wheel R19 parent basis would rescale the original licensed wheel')
    piece.rotation_mode = 'QUATERNION'
    piece.rotation_quaternion = quaternion
    piece.location = location
    piece.scale = (1., 1., 1.)
    bpy.context.view_layer.update()
    anchor_parent = anchor.parent.matrix_world @ anchor.matrix_parent_inverse
    anchor.location = anchor_parent.inverted() @ piece.matrix_world.translation
    bpy.context.view_layer.update()
    mesh_guard = retained._require_mesh_states(before, retained._mesh_states(meshes), 'r19_wheel_parent_motion')
    if (roster != {obj.name for obj in scene.objects}
            or any(_matrix(scene.objects[name]) != matrix for name, matrix in protected.items())):
        raise RuntimeError('Wheel R19 changed an unowned object transform, surface, front, camera or roster')
    witness = _witness(scene, frame,mode)
    row = diagnostics['pieces']['wheel_foreground']
    for key in ('height_guard_adjustment', 'ground_world_z', 'minimum_surface_clearance',
                'required_center_world_z', 'hidden_landing_inferred'):
        row.pop(key, None)
    row.update(position=list(piece.location), rotation_xyz_radians=list(piece.rotation_quaternion.to_euler('XYZ')),
               minimum_geometry_world_z=witness['actual_native_contact']['minimum_geometry_world_z_m'],
               support_surface='actual native road/gutter BVH; R19 gravity replay, exact R17 late route',
               foreground_wheel_bridge_r19=expected,
               minimum_surface_clearance=witness['actual_native_contact']['minimum_surface_gap_m'],
               required_center_world_z=expected['required_center_z_m'])
    root['debris_diagnostics_json'] = json.dumps(diagnostics, sort_keys=True)
    for interaction in result.get('interactions', []):
        if interaction.get('object_id') == anchor.name:
            interaction.update(matrix_world=_matrix(anchor), matrix_local=[list(row) for row in anchor.matrix_local],
                               world_position=list(anchor.matrix_world.translation),
                               status=('R19_WHEEL_ACTUAL_SUPPORT_DIAGNOSTIC_REVIEW_REQUIRED' if mode == execution.DIAGNOSTIC
                                       else 'R22_ORDINARY_WHEEL_CANDIDATE_MOTION_REVIEW_PENDING'))
    result['pose_diagnostic_only'] = mode == execution.DIAGNOSTIC
    result['quality_pass'] = False
    result['status'] = ('R19_WHEEL_BRIDGE_NATIVE_DIAGNOSTIC_REVIEW_REQUIRED' if mode == execution.DIAGNOSTIC
                        else 'R22_ORDINARY_WHEEL_CONTINUOUS_CANDIDATE_REVIEW_REQUIRED')
    result['interaction_registry'] = build_interaction_registry(result, scene)
    result['interaction_registry']['pose_diagnostic_only'] = mode == execution.DIAGNOSTIC
    scene['interaction_manifest'] = json.dumps(result['interactions'], sort_keys=True)
    scene['interaction_registry_manifest'] = json.dumps(result['interaction_registry'], sort_keys=True)
    if mode == execution.DIAGNOSTIC:
        scene['pose_diagnostic_only'] = True
    scene['quality_gate'] = ('R19_FOREGROUND_WHEEL_NOT_ORDINARY_ENVIRONMENT_OR_FINAL' if mode == execution.DIAGNOSTIC
                            else 'R22_ORDINARY_WHEEL_IMAGE_AND_CONTINUOUS_MOTION_PENDING')
    proof = {'schema': execution.schema(SCHEMA,mode), 'frame_zero_based': frame, 'prior_wheel': prior,
             **execution.state_fields(scene,frame,mode),
             'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             'native_witness': witness, 'mesh_preservation': mesh_guard,
             'unowned_transforms_preserved': len(protected),
             'pose_diagnostic_only': mode == execution.DIAGNOSTIC, 'ordinary_final_use_allowed': False,
             'old_linear_early_holdout_FAIL_retained': True,
             'source_silhouette_holdout_gate': 'OPEN_REVIEW_REQUIRED_NOT_PROMOTED',
             'initial592_airborne_confirmed': False, 'force_simulation_pass': False,
             'native_visual_pass': False, 'native_motion_pass': False, 'full_video_qa_rounds': 0}
    proof['state_sha256'] = candidate._sha(proof)
    piece[PROPERTY] = json.dumps(proof, sort_keys=True, allow_nan=False)
    execution.complete(scene,frame,mode,'wheel',proof['state_sha256'])
    result['s24_foreground_wheel_bridge_native_diagnostic' if mode == execution.DIAGNOSTIC
           else 's24_foreground_wheel_bridge_native_production'] = proof
    return proof


def verify_witness(expected, observed, phase):
    """Pure comparison; only independently proven local-matrix rounding varies."""
    from car_references.video01 import s24_metric_camera_r17 as retained
    mesh_guard = retained._require_mesh_states(expected['native_meshes'], observed['native_meshes'], phase)
    normalized = copy.deepcopy(observed)
    for name, state in normalized['native_meshes'].items():
        state['derived_transform']['matrix_local'] = copy.deepcopy(
            expected['native_meshes'][name]['derived_transform']['matrix_local'])
    if normalized != expected:
        raise RuntimeError('Wheel R19 actual mesh/material, camera, pose, physics or BVH contact witness changed')
    return normalized, mesh_guard


def apply_diagnostic(scene, result, frame):
    from .s24_execution_mode_r22 import DIAGNOSTIC
    return _apply(scene,result,frame,DIAGNOSTIC)


def apply_production(scene, result, frame):
    from .s24_execution_mode_r22 import ORDINARY
    return _apply(scene,result,frame,ORDINARY)


def verify_scene(scene, frame, *, actual_save_reopen=False, mode=None):
    from . import s24_execution_mode_r22 as execution
    _runtime(frame)
    execution.require(scene,frame,mode)
    candidate = _candidate()
    piece = scene.objects.get(PIECE)
    if piece is None or not piece.get(PROPERTY):
        raise RuntimeError('Wheel R19 saved scene lost its bound native declaration')
    proof = json.loads(piece[PROPERTY])
    digest = proof.pop('state_sha256', None)
    if (not digest or candidate._sha(proof) != digest
            or proof.get('module_sha256') != hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
            or proof.get('frame_zero_based') != frame
            or proof.get('ordinary_final_use_allowed') is not False
            or proof.get('force_simulation_pass') is not False):
        raise RuntimeError('Wheel R19 serialized proof is stale or changed its authority')
    mode = execution.verify_state(scene,frame,proof,digest,'wheel',SCHEMA,mode)
    if proof.get('pose_diagnostic_only') is not (mode == execution.DIAGNOSTIC):
        raise RuntimeError('Wheel R19 proof changed its pre-bound diagnostic exclusion')
    now = _witness(scene, frame,mode)
    # The retained guard already proved exact authored/data fields and both
    # native transform equations within2e-6. Preserve every observed delta in
    # the receipt; normalize only that admitted derived matrix_local field.
    # World matrices, camera, physics and every actual BVH sample remain exact.
    normalized, mesh_guard = verify_witness(
        proof['native_witness'], now,
        'r19_wheel_actual_reopen' if actual_save_reopen else 'r19_wheel_before_save')
    return {'schema': execution.schema(SCHEMA,mode), 'frame_zero_based': frame, 'state_sha256': digest,
            'execution_mode':mode,
            'actual_native_save_reopen_performed': actual_save_reopen is True,
            'native_witness_sha256': candidate._sha(normalized),
            'native_observed_witness_sha256': candidate._sha(now),
            'proven_derived_local_matrix_guard': mesh_guard,
            'native_geometry_material_camera_ground_pose_equal': True,
            'actual_native_contact': now['actual_native_contact'],
            'old_linear_early_holdout_FAIL_retained': True,
            'ordinary_final_use_allowed': False, 'force_simulation_pass': False,
            'native_visual_pass': False, 'native_motion_pass': False}
