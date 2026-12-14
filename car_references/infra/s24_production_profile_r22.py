"""Fresh ordinary S24 candidate using the proven diagnostic geometry cores.

This profile admits new ordinary native frames for continuous review. It does
not promote old diagnostic pixels, accept unresolved source holdouts, enable
actors without their independent gate, or assert recovered physical forces.
Native construction and verification remain GitHub Blender only. Admission
can be imported by a standalone Python planner without Blender or NumPy.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

try:
    from . import s24_execution_mode_r22 as execution
except ImportError:
    import s24_execution_mode_r22 as execution

SCHEMA = 'V01_S24_SHARED_CORE_ORDINARY_CONTINUOUS_CANDIDATE_R22'
DECLARATION = execution.PROFILE_KEY
ROOT = Path(__file__).resolve().parents[2]
SOURCE_FILES = (
    'car_references/infra/s24_execution_mode_r22.py',
    'car_references/infra/s24_production_profile_r22.py',
    'car_references/infra/front_bridge_diagnostic_r19.py',
    'car_references/infra/foreground_wheel_bridge_diagnostic_r19.py',
    'car_references/video01/s24_single_camera_r18.py',
    'car_references/video01/s24_camera_basis_r18.py',
    'car_references/video01/s24_metric_camera_r17.py',
    'car_references/video01/reaction_context_refinement.py',
    'car_references/video01/reaction_world_details.py',
    'car_references/video01/s24_atmosphere_r19.py',
    'car_references/video01/data/s24_shallow_haze_r19.json',
    'car_references/video01/crash_preimpact_smoke.py',
    'car_references/video01/crash_atmosphere_refinement.py',
    'car_references/video01/impact_dust_tail_r15.py',
    'car_references/video01/s24_other_debris_r19.py',
    'car_references/video01/s24_rigid_registration_r23.py',
    'car_references/video01/crash_debris.py',
    'car_references/video01/door_rail_fracture_r20.py',
    'car_references/video01/door_fragments_r18.py',
    'car_references/video01/front_contact_bridge_r19.py',
    'car_references/video01/foreground_wheel_bridge_r19.py',
    'car_references/video01/foreground_wheel_contact_r16.py',
    'car_references/video01/tire_surface_r15.py',
)


def enabled_for(request, frame, transition=None, shot_override=None):
    return execution.enabled_for(request, frame, transition, shot_override)


def source_identity():
    return {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in SOURCE_FILES}


def _modules():
    # Deliberately lazy: the standalone planner never imports the native tree.
    from car_references.video01 import s24_single_camera_r18 as camera
    from car_references.video01 import s24_atmosphere_r19 as atmosphere
    from car_references.video01 import s24_other_debris_r19 as other
    from car_references.infra import front_bridge_diagnostic_r19 as front
    from car_references.infra import foreground_wheel_bridge_diagnostic_r19 as wheel
    return camera, atmosphere, other, front, wheel


def apply(scene, result, frame, request):
    if not enabled_for(request, frame):
        raise RuntimeError('An explicit diagnostic/probe cannot run the ordinary S24 profile')
    execution.producer()
    sources = source_identity()
    camera, atmosphere, other, front, wheel = _modules()
    # Camera.begin checks fresh world identity before any helper mutates it.
    camera.apply_production(scene, result, frame, request=request)
    atmosphere.apply_production(scene, result, frame)
    other.apply_production(scene, result, frame)
    if frame >= 587:
        front.apply_production(scene, result, frame)
    if frame >= 592:
        wheel.apply_production(scene, result, frame)
    bound = execution.require(scene, frame, execution.ORDINARY)
    if ([row['stage'] for row in bound['completed_stages']] != execution.expected_stages(frame)
            or source_identity() != sources or scene.get(DECLARATION)
            or scene.get('pose_diagnostic_only') or result.get('pose_diagnostic_only')
            or result.get('actor_content_included') or result.get('character_method_canary')):
        raise RuntimeError('Ordinary S24 shared-core construction is incomplete, stale or acquired diagnostic/actor state')
    state = {
        'schema': SCHEMA, 'frame_zero_based': frame,
        'execution_mode': execution.ORDINARY,
        'execution_identity_sha256': bound['identity_sha256'],
        'native_producer': bound['identity']['producer'],
        'request_payload_sha256': execution.sha(request),
        'source_files_sha256': sources, 'completed_native_stages': bound['completed_stages'],
        'profile_status': 'ORDINARY_CANDIDATE_NEW_NATIVE_PIXELS_CONTINUOUS_REVIEW_REQUIRED',
        'fresh_native_scene_and_core_execution': True,
        'historical_diagnostic_pixels_reused_or_relabelled': False,
        'geometry_camera_trajectory_and_native_tolerances_changed_by_mode': False,
        'retained_math_contracts_are_historical_candidate_provenance': True,
        'licensed_foreground_scale_changed': False,
        'shared_S23_city_ground_changed': False,
        'original_R17_context_numeric_FAIL_retained': True,
        'wheel_source_silhouette_holdout_and_initial592_airborne_unconfirmed': True,
        'door_fragment_identity_and_motion_requires_continuous_review': True,
        'pose_diagnostic_only': False, 'ordinary_candidate_render_allowed': True,
        'source_visual_pass': False, 'native_visual_pass': False,
        'native_motion_pass': False, 'force_simulation_pass': False,
        'environment_gate_pass': False, 'final_video_pass': False,
        'whole_video_QA_rounds': 0,
    }
    state['state_sha256'] = execution.sha(state)
    scene[DECLARATION] = json.dumps(state, sort_keys=True, separators=(',', ':'), allow_nan=False)
    result['s24_production_profile_r22'] = state
    result['pose_diagnostic_only'] = False
    result['quality_pass'] = False
    result['status'] = 'ORDINARY_S24_CONTINUOUS_CANDIDATE_PENDING_ACTUAL_REVIEW'
    scene['quality_gate'] = 'ORDINARY_S24_IMAGE_CONTACT_AND_COMPLETE_SEQUENCE_REVIEW_PENDING'
    return state


def _native_receipts(scene, frame, actual_save_reopen):
    camera, atmosphere, other, front, wheel = _modules()
    receipts = {
        'camera': camera.verify_scene(scene, required=True, mode=execution.ORDINARY),
        'atmosphere': atmosphere.verify_scene(scene, required=True, mode=execution.ORDINARY),
        'other_debris': other.verify_scene(scene, required=True, mode=execution.ORDINARY),
    }
    if frame >= 587:
        receipts['front'] = front.verify_scene(scene, frame, mode=execution.ORDINARY,
                                               actual_save_reopen=actual_save_reopen)
    if frame >= 592:
        receipts['wheel'] = wheel.verify_scene(scene, frame, mode=execution.ORDINARY,
                                               actual_save_reopen=actual_save_reopen)
    return receipts


def _stable_native_witness(receipts):
    """Bind all verified native state without treating phase labels as geometry.

Wheel verification first proves immutable authored data, both transform
equations and every admitted derived-local roundoff entry within the existing
2e-6 bound. Its canonical witness preserves exact world/contact/physics data.
The complete observed proof is returned separately without erasing entries.
"""
    stable = {name: receipts[name] for name in ('camera', 'atmosphere', 'other_debris')}
    if 'front' in receipts:
        stable['front'] = {name: receipts['front'][name] for name in (
            'state_sha256', 'native_witness_sha256',
            'native_pose_mesh_material_camera_surface_witness_equal',
            'actual_native_surface_contact_count', 'front_plate_native_rays_at_verification')}
    if 'wheel' in receipts:
        stable['wheel'] = {name: receipts['wheel'][name] for name in (
            'state_sha256', 'native_witness_sha256',
            'native_geometry_material_camera_ground_pose_equal',
            'actual_native_contact', 'old_linear_early_holdout_FAIL_retained')}
    return stable


def verify_scene(scene, frame, actual_save_reopen=False):
    bound = execution.require(scene, frame, execution.ORDINARY)
    raw = scene.get(DECLARATION)
    if not raw:
        raise RuntimeError('Ordinary S24 saved scene has no completed fresh profile')
    state = json.loads(raw); digest = state.pop('state_sha256', None)
    if (digest != execution.sha(state) or state.get('schema') != SCHEMA
            or state.get('frame_zero_based') != frame
            or state.get('execution_mode') != execution.ORDINARY
            or state.get('execution_identity_sha256') != bound['identity_sha256']
            or state.get('native_producer') != execution.producer()
            or state.get('source_files_sha256') != source_identity()
            or state.get('completed_native_stages') != bound['completed_stages']
            or [row['stage'] for row in bound['completed_stages']] != execution.expected_stages(frame)
            or state.get('historical_diagnostic_pixels_reused_or_relabelled') is not False
            or state.get('pose_diagnostic_only') is not False
            or state.get('ordinary_candidate_render_allowed') is not True
            or any(state.get(key) is not False for key in (
                'source_visual_pass', 'native_visual_pass', 'native_motion_pass',
                'force_simulation_pass', 'environment_gate_pass', 'final_video_pass'))):
        raise RuntimeError('Ordinary S24 source, execution chain, geometry proof or quality authority changed')
    receipts = _native_receipts(scene, frame, actual_save_reopen is True)
    digests = {row['stage']: row['state_sha256'] for row in bound['completed_stages']}
    if (list(receipts) != execution.expected_stages(frame)
            or any(proof.get('execution_mode') != execution.ORDINARY
                   or proof.get('state_sha256') != digests[name] for name, proof in receipts.items())):
        raise RuntimeError('Ordinary S24 component native proof differs from its bound ordered construction')
    stable = _stable_native_witness(receipts)
    return {
        'schema': SCHEMA, 'execution_mode': execution.ORDINARY, 'frame_zero_based': frame,
        'state_sha256': digest, 'native_witness_sha256': execution.sha(stable),
        'actual_native_save_reopen_performed': actual_save_reopen is True,
        'component_native_receipts': receipts,
        'stable_verified_native_witness': stable,
        'source_provenance_and_ordered_native_stages_verified': True,
        'native_geometry_camera_material_ground_and_contact_checked': True,
        'pose_diagnostic_only': False, 'ordinary_candidate_render_allowed': True,
        'native_visual_pass': False, 'native_motion_pass': False,
        'environment_gate_pass': False, 'final_video_pass': False,
    }
