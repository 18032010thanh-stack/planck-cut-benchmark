#!/usr/bin/env python3
"""GitHub Blender construction audit. Never invokes a beauty/auxiliary render.

The regular immutable render pipeline remains separate. These receipts only
establish that specified native builders and evaluated geometry guards execute;
they cannot be assembled as frames or promoted to visual/motion acceptance.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(data, indent=2)+'\n')
    temporary.replace(path)


def main():
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Native Blender construction audit is GitHub Actions only')
    import bpy
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root))
    plan = json.loads((root/'car_render_plan.json').read_text())
    request = plan['request']
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
    if commit != plan['git_sha'] or commit != os.environ['GITHUB_SHA']:
        raise RuntimeError('Native audit checkout/plan/source mismatch')
    if request.get('audit_mode') != 'BUILD_NATIVE_GEOMETRY_ONLY_NO_RENDER':
        raise RuntimeError('Explicit construction-only request required')
    frames = request['frames']
    recovery = request.get('recovery_of')
    expected_frames = [52, 226, 300, 356, 383, 387, 390]
    scoped_q_recovery = request.get('request_id') == 'v01_r12q_native_api_corner_basis_recovery'
    scoped_s07_audit = request.get('request_id') == 'v01_r12s_native_rigid_s07_contacts'
    scoped_t_recovery = request.get('request_id') == 'v01_r12t1_native_sky_recovery_and_dirty_normal_diagnostic'
    scoped_v_normal = request.get('request_id') == 'v01_r12v_native_dirty_fan_entry_and_actual_reopen'
    scoped_t_audit = scoped_v_normal or scoped_t_recovery or request.get('request_id') == 'v01_r12t_native_dirty_material_winding_and_lookout_sky'
    scoped_w_fx_recovery = request.get('request_id') == 'v01_r12w_native_currency_gate_and_json_recovery'
    scoped_y_state_recovery = request.get('request_id') == 'v01_r12y_native_world_receipt_and_body_owner_recovery'
    scoped_x_radiance = scoped_y_state_recovery or request.get('request_id') == 'v01_r12x_native_front_reflection_and_coastal_radiance'
    scoped_u_audit = scoped_w_fx_recovery or request.get('request_id') == 'v01_r12u_native_return_camera_currency_and_cabin'
    diagnostic_extension = scoped_x_radiance or scoped_q_recovery or request.get('request_id') == 'v01_r12p_scoped_native_recovery_and_component_api'
    if scoped_y_state_recovery:
        retained_hashes = {
            36:'3038e90b1685735bfaef8d1f5be0bacc4d46c03bc1b91dc32b4b19c4cde1601d',
            52:'7fb50c17aa31037ae797667e13931aa5a15a3fc32d7b37afe2990692159c4f63',
            147:'400e5a7d0bb8126ac5dbf01de6d9b0c4bca38a3fcf99990503ce777185dd3315',
            181:'3b34835ee28826f926d727e3c980e47532d864b92c273fcca115026270cfacc9',
            300:'7ab290296bad33ddedaa85eea4aad2bd051b284b265ee057cd5f4facc9cd5d67',
            309:'eb3a5c9f5f260e8c2a2ffa8fd0058c92b0d99f7ba2ec395949c2faf9b0d5c881',
            316:'e30e1915a982c60b5e5075914259df4aa9f386fb109ca6cf27a426a68e2cfc1f',
            329:'95140a53308a29c7f9e51f727934551cace57c6d79f1d6ad1a2f20a546ee6501',
        }
        if (not recovery or recovery.get('run_id') != 49196065624
                or recovery.get('git_sha') != 'b761819129471fa6d19b6461cc47e81db743ad63'
                or recovery.get('retained_verified_frames') != list(retained_hashes)
                or request.get('component_probe_frames') != [181,290]
                or request.get('native_shot_overrides') or request.get('s23_pose_diagnostic_frames')
                or request.get('save_blend')):
            raise RuntimeError('Y must preserve all eight X successes and recover only state/owner failures')
        import gzip
        for retained_frame, digest in retained_hashes.items():
            retained = root/f'car_references/qa/native_r12x/car_native_audit/receipts/native_F{retained_frame:06d}.json.gz'
            if hashlib.sha256(gzip.decompress(retained.read_bytes())).hexdigest() != digest:
                raise RuntimeError('Retained X native receipt changed')
        # F181 establishes the world receipt that must clear before F195;
        # F290 repeats the component API after dirty state, then F343 clears it.
        expected_frames = [181,195,290,343]
    elif scoped_x_radiance:
        if (recovery or request.get('component_probe_frames') != [181,290]
                or request.get('native_shot_overrides') != {'147':7}
                or request.get('s23_pose_diagnostic_frames') or request.get('save_blend')):
            raise RuntimeError('X construction requires the reviewed optical/radiance scopes and outgoing S07 holdout')
        expected_frames = [36,52,147,181,195,290,300,309,316,329,343]
    elif scoped_w_fx_recovery:
        if (request.get('component_probe_frames') or request.get('native_shot_overrides')
                or request.get('s23_pose_diagnostic_frames') or not recovery
                or recovery.get('run_id') != 49193019438
                or recovery.get('git_sha') != 'd72aa1185fa60848e5827e0f866268893887559b'
                or recovery.get('retained_verified_frames') != [343,356,382,410,456,466]):
            raise RuntimeError('W currency recovery must retain all six independent U successes')
        import gzip
        retained_hashes = {
            343:'a7880c166a21e2698ec20e432a02d7c3e31a516f1eaa7646139a667bd9c195d0',
            356:'bdbc77e4f45c023b70e38e2e7ca74ca6b8321116a5a9a0aed1dc57e914e3916d',
            382:'4819de289c7ed946f9545a70be091d6010ac533b6455d41bbe13890f759a28d3',
            410:'68df0f273fae01894885de369ccfe42e6d979be71eaaf3ca1ebd4d25658f1f12',
            456:'2a520f8eda46e3f1136b45db29bbace55db815d5bbc871a435d9d1080701c35f',
            466:'5db9c28b3f28e3dd86d62d4a273b416a69420a67fefe2a3ab22b32d0222f2d20',
        }
        for retained_frame, digest in retained_hashes.items():
            retained = root/f'car_references/qa/native_r12u/car_native_audit/receipts/native_F{retained_frame:06d}.json.gz'
            if hashlib.sha256(gzip.decompress(retained.read_bytes())).hexdigest() != digest:
                raise RuntimeError('Retained U native receipt changed')
        expected_frames = [383,387,390,392,393,394,400,401,402]
    elif scoped_v_normal:
        if (request.get('component_probe_frames') or request.get('native_shot_overrides')
                or request.get('s23_pose_diagnostic_frames') or not request.get('save_blend')
                or request.get('dirty_normal_diagnostic_frames') != [195]
                or not recovery or recovery.get('run_id') != 49191807288
                or recovery.get('git_sha') != '2083f2e887ac00355a13bfebb597da5dbfb1fdb6'
                or recovery.get('deferred_identical_dirty_scopes') != [210, 226]):
            raise RuntimeError('V normal recovery requires one diagnosed F195 and actual save/reopen')
        expected_frames = [195]
    elif scoped_u_audit:
        if (recovery or request.get('component_probe_frames') or request.get('native_shot_overrides')
                or request.get('s23_pose_diagnostic_frames')):
            raise RuntimeError('U construction is restricted to its new return-camera, currency and cabin scopes')
        expected_frames = [343,356,382,383,387,390,392,393,394,400,401,402,410,456,466]
    elif scoped_t_audit:
        if request.get('component_probe_frames') or request.get('native_shot_overrides') != {'147': 7}:
            raise RuntimeError('T construction audit requires only its explicit sky/dirty and outgoing S07 scopes')
        if scoped_t_recovery:
            if (not recovery or recovery.get('run_id') != 49190226146 or
                    recovery.get('git_sha') != '6d8041965f586ec9c5ceda1cf4f99d1b8d0a5356' or
                    recovery.get('retained_verified_frames') != [233] or
                    request.get('dirty_normal_diagnostic_frames') != [195] or
                    request.get('deferred_identical_dirty_scopes') != [210, 226]):
                raise RuntimeError('T1 must retain T233 and diagnose one unchanged dirty mesh before repeating other views')
            import gzip
            retained = root/'car_references/qa/native_r12t/car_native_audit/receipts/native_F000233.json.gz'
            if hashlib.sha256(gzip.decompress(retained.read_bytes())).hexdigest() != '570e7040ee67977b24dc387ad1291c9fa9da950276ce5fade57d934d5173dcfc':
                raise RuntimeError('Retained T233 actual receipt changed')
            expected_frames = [0, 32, 52, 82, 114, 137, 147, 195, 242, 343, 387, 392]
        else:
            if recovery:
                raise RuntimeError('Original T request must not claim recovery')
            expected_frames = [0, 32, 52, 82, 114, 137, 147, 195, 210, 226, 233, 343, 387, 392]
    elif scoped_s07_audit:
        if (recovery or request.get('component_probe_frames') or
                request.get('native_shot_overrides') != {'147': 7}):
            raise RuntimeError('S07 construction audit requires its exact same-frame outgoing component scope')
        expected_frames = [125, 129, 135, 141, 147]
    elif scoped_q_recovery:
        if (not recovery or recovery.get('run_id') != 49181784361 or
                recovery.get('git_sha') != '0f3496150b9dc6b2373583ce7a4549d316720b63' or
                request.get('component_probe_frames') != [181, 290] or
                recovery.get('retained_verified_frames') != [300, 356, 390]):
            raise RuntimeError('Q audit must preserve exact P successes and declare failed API/corner/basis scopes')
        retained_hashes = {
            300: '2ad58e983d9d04e5e01fac5d9d5d46d13cb07dcc15a17c39564cf83e26ffd9f5',
            356: '6c4a68a59d5fe7d0611ce66938253699516467b0cd8b0ed3286030c456c145c1',
            390: '873cb43e7a2d53faf73d0374949a32898860650faf71bb619b804cb158aaefc2',
        }
        for retained_frame, digest in retained_hashes.items():
            retained = root/f'car_references/qa/native_r12p/native_F{retained_frame:06d}.json'
            if hashlib.sha256(retained.read_bytes()).hexdigest() != digest:
                raise RuntimeError('Previously verified P native receipt differs')
        expected_frames = [36, 181, 290, 383, 387]
    elif diagnostic_extension:
        if (not recovery or recovery.get('run_id') != 49180468859 or
                recovery.get('git_sha') != '2bdba962b6d4a4cebf8ea3bae96b6f06f2c6823f' or
                recovery.get('retained_verified_frames') != [52] or
                request.get('component_probe_frames') != [181, 290] or
                request.get('cloud_layer_probe_frames') != [300] or
                request.get('scene_state_recovery_sequence') != [356, 383, 387, 390]):
            raise RuntimeError('P audit must preserve the reviewed front and explicitly declare each independent probe')
        retained = root/'car_references/qa/native_r12o/native_F000052.json'
        if hashlib.sha256(retained.read_bytes()).hexdigest() != recovery['retained_receipt_sha256']:
            raise RuntimeError('Previously verified clean-front receipt differs')
        expected_frames = [181, 290, 300, 356, 383, 387, 390]
    elif recovery:
        if (recovery.get('run_id') != 49179572027 or
                recovery.get('git_sha') != '5e785d2a340ce1cf43d8c8ca0ad35e1bee049e1c' or
                recovery.get('retained_verified_frames') != [226]):
            raise RuntimeError('Native recovery must identify its exact preserved independent scope')
        retained = root/'car_references/qa/native_r12n/native_F000226.json'
        if hashlib.sha256(retained.read_bytes()).hexdigest() != recovery['retained_receipt_sha256']:
            raise RuntimeError('Previously verified garage receipt differs')
        expected_frames = [52, 300, 356, 383, 387, 390]
    if frames != expected_frames:
        raise RuntimeError('This audit request must match the reviewed failed/blocked native scopes')
    for name, digest in plan['source_hashes'].items():
        if hashlib.sha256((root/name).read_bytes()).hexdigest() != digest:
            raise RuntimeError('Audited source changed after planning: '+name)
    from car_references.video01.environment import build_scene
    output = root/'car_native_audit/receipts'
    summary = {'schema': 'V01_NATIVE_CONSTRUCTION_AUDIT_03',
               'git_sha': commit, 'run_id': os.environ['GITHUB_RUN_ID'],
               'run_attempt': os.environ['GITHUB_RUN_ATTEMPT'], 'plan_id': plan['plan_id'],
               'blender_version': bpy.app.version_string,
               'request_id': request['request_id'], 'recovery_of': recovery,
               'frames': [], 'beauty_render_count': 0, 'auxiliary_render_count': 0,
               'saved_scene_reopen_checked': False, 'visual_pass': False,
               'motion_pass': False, 'environment_pass': False,
               'status': 'IN_PROGRESS_BUILD_ONLY'}
    write_json(output/'native_audit_summary.json', summary)
    failed_front = False
    for frame in frames:
        row = {'frame': frame, 'status': 'NOT_BUILT'}
        if failed_front and not scoped_t_audit and frame not in ({195,226} if scoped_x_radiance else {226}):
            row.update(status='BLOCKED_BY_SHARED_CLEAN_FRONT_BUILD_FAILURE',
                       detail='First native clean-car construction failed; retain independent garage audit and avoid repeating the same failed dependency.')
            summary['frames'].append(row)
            write_json(output/'native_audit_summary.json', summary)
            continue
        started = time.monotonic()
        try:
            arguments = {'shot_override': 7} if (scoped_s07_audit or scoped_t_audit or scoped_x_radiance) and frame == 147 else {}
            receipt = build_scene(frame, request['width'], request['height'], request['samples'], **arguments)
            scene = bpy.context.scene
            if scene.frame_current != frame or receipt['frame'] != frame:
                raise RuntimeError('Native construction frame mismatch')
            if receipt.get('characters_included') or scene.get('characters_included'):
                raise RuntimeError('Construction audit must preserve environment-only phase')
            if scoped_x_radiance:
                optics = receipt.get('clean_front_optical_refinement')
                if frame == 195:
                    if optics:
                        raise RuntimeError('X clean optical material refinement leaked into protected dirty state')
                    from car_references.infra.dirty_winding_persistence import verify_scene
                    receipt['X_protected_dirty_persistence'] = verify_scene(scene, required=True)
                else:
                    required = ('native_positions_topology_uv_normals_unchanged',
                        'existing_material_graphs_unchanged', 'body_paint_mesh_and_assignments_unchanged',
                        'object_transforms_camera_sun_and_world_unchanged',
                        'thin_sheet_fresnel_inventory_updated', 'legacy_optical_material_snapshot_marked_historical')
                    if (not optics or optics.get('native_guard_status') != 'PASSED_IN_THIS_NATIVE_BUILD'
                            or optics.get('new_objects') != 0 or optics.get('new_lights') != 0
                            or optics.get('new_materials') != 3
                            or sum(r['selected_native_face_count'] for r in optics.get('roles', [])) != 722
                            or not all(optics.get(k) for k in required)):
                        raise RuntimeError('X native optical material scope/preservation guards did not execute')
                reflection = receipt.get('clean_reflection_environment')
                if frame in (181,290):
                    if (not reflection or not reflection.get('applied') or reflection.get('mode') != 'coherent'
                            or not reflection.get('SUN_geometry_materials_camera_compositor_exposure_preserved')
                            or not reflection.get('all_non_camera_rays_share_one_environment')
                            or reflection.get('glossy_only_routing')
                            or reflection.get('camera_branch_sha256_before') != reflection.get('camera_branch_sha256_after')
                            or reflection.get('new_images_objects_materials_lights') != 0
                            or len(reflection.get('replaced_existing_links', [])) != 1):
                        raise RuntimeError('X coherent physical reflection field lost its protected camera/SUN/material contract')
                elif reflection or scene.world.get('clean_reflection_environment_diagnostics_json'):
                    raise RuntimeError('X reflection field leaked into another actual component shot')
                coastal = receipt.get('coastal_radiance_refinement')
                if frame in (300,309,316,329):
                    if (not coastal or not coastal.get('camera_ray_only')
                            or not coastal.get('physical_lighting_camera_geometry_unchanged')
                            or not coastal.get('field_coordinates_support_advection_opacity_unchanged')
                            or coastal.get('new_images_or_reference_pixels')
                            or coastal.get('glare_threshold_unchanged') != 10.
                            or coastal.get('radiance_bound', {}).get('camera_value_upper', 11.) >= 9.99
                            or json.loads(json.dumps(coastal)) != json.loads(scene.get('coastal_radiance_refinement_json','{}'))):
                        raise RuntimeError('X coastal RGB/halo gate or original resource/state contract failed')
                    if frame == 329:
                        if coastal.get('applied') or not coastal.get('protected_exact_legacy_radiance') or coastal.get('added_nodes') != 0:
                            raise RuntimeError('X protected late coastal frame changed its original camera graph')
                    elif not coastal.get('applied') or not coastal.get('all_other_existing_world_links_exact'):
                        raise RuntimeError('X coastal RGB/halo changed an unrelated pre-existing link')
                    from car_references.infra.generated_image_resources import inspect_generated_image_resources
                    receipt['X_coastal_build_only_resources'] = inspect_generated_image_resources(
                        expected_names=coastal['expected_native_generated_images'])
                elif coastal or scene.get('coastal_radiance_refinement_json'):
                    raise RuntimeError('X coastal frame-owned state leaked into an unrelated scene')
                if frame == 147 and receipt.get('shot_id') != 'V01_S07':
                    raise RuntimeError('X outgoing-phone holdout did not use its actual component shot')
            if scoped_u_audit:
                from car_references.video01 import currency_optical_layer as fx
                if 343 <= frame <= 392:
                    from car_references.video01.photo_return_camera_motion import camera_pose
                    optical = receipt.get('photo_return_optical_camera') or {}
                    if (optical.get('pose') != camera_pose(frame)
                            or abs(scene.camera.data.lens-camera_pose(frame)['lens']) > 1e-5):
                        raise RuntimeError('U return optical camera did not build its exact same-frame lens/pose')
                    if 354 <= frame <= 387:
                        phone = receipt.get('handheld_phone', {}).get('S17_S18_rigid_photo_phone', {})
                        if (not phone.get('optical_retarget') or not phone.get('native_main_camera_contract')
                                or set(phone.get('native_contacts', {})) != {'phone_hold','phone_shutter'}):
                            raise RuntimeError('U rigid return phone has no actual retarget/contact proof')
                    elif receipt.get('handheld_phone') or scene.get('auxiliary_camera'):
                        raise RuntimeError('U return phone survived outside its visible source interval')
                if 383 <= frame <= 402:
                    declaration = receipt.get('currency_optical_layer') or {}
                    if (declaration.get('schema') != fx.SCHEMA
                            or declaration.get('frame_zero_based') != frame
                            or declaration.get('producer') != fx.producer_identity()
                            or declaration != json.loads(scene.get(fx.DECLARATION, '{}'))
                            or declaration.get('source_geometry_UV_material_graphs_unchanged') is not True
                            or declaration.get('shared_phone_depth_check_replaced_by_separate_optical_layer') is not True
                            or declaration.get('source_optics') != fx.source_optics(frame)
                            or scene.camera.name == declaration.get('FX_camera_name')
                            or receipt.get('photo_phone_currency_layering')
                            or scene.get(fx.CAPTURE_PROPERTY) or scene.get(fx.COMPOSITE_PROPERTY)):
                        raise RuntimeError('U currency construction lost independent native optics or performed a capture')
                    if scoped_w_fx_recovery:
                        gate = declaration.get('native_gate_contract') or {}
                        if (not gate.get('exact_source_mesh_hash_guard_retained')
                                or len(gate.get('native_gate', [])) != 4
                                or any(a>b for a,b in zip(gate.get('absolute_errors', []),
                                       gate.get('analytic_error_limits_4_binary32_ULP', [])))):
                            raise RuntimeError('W currency native gate proof is absent or exceeded its optical roundoff bound')
                    if frame <= 400:
                        if (declaration.get('enabled') is not True
                                or declaration.get('main_beauty_ready') is not False
                                or declaration.get('requires_native_FX_capture') is not True
                                or not declaration.get('native_note_records')):
                            raise RuntimeError('U active currency requires an unrendered native FX capture')
                        if set(declaration['notes']) != set(json.loads(scene.get('title_occluder_objects','[]'))):
                            raise RuntimeError('U title occluders do not identify exactly the native note meshes')
                    elif (declaration.get('enabled') or declaration.get('notes') or declaration.get('SOLD')
                            or declaration.get('main_beauty_ready') is not True
                            or scene.get('title_occluder_objects')):
                        raise RuntimeError('U currency/occluder state persisted into the clear tail')
                elif any(scene.get(k) for k in (fx.DECLARATION, fx.CAPTURE_PROPERTY, fx.COMPOSITE_PROPERTY)):
                    raise RuntimeError('U currency frame-owned state leaked into an unrelated scene')
                if frame in (393,394,400,401,402,410,456,466):
                    housing = receipt.get('cabin_housing_visibility') or {}
                    if (not housing.get('applied')
                            or housing.get('protected_geometry_sha256_before') != housing.get('protected_geometry_sha256_after')
                            or not housing.get('original_geometry_topology_UV_material_slots_unchanged')
                            or not housing.get('camera_lights_world_lining_trim_seat_wheel_contacts_unchanged')
                            or not housing.get('existing_materials_reused_without_node_edits')
                            or not housing.get('native_recess_visibility')
                            or not housing.get('native_support_attachments')):
                        raise RuntimeError('U fixed cabin housing native visibility/attachment guards did not execute')
            if scoped_s07_audit or (scoped_t_audit and frame in (137, 147)):
                phone = receipt.get('handheld_phone', {}).get('S07_rigid_listing_phone', {})
                contacts = phone.get('native_surface_contacts', {})
                if (receipt.get('shot_id') != 'V01_S07' or
                        set(contacts) != {'phone_hold', 'phone_shutter', 'phone_bottom_support'} or
                        not phone.get('main_camera_world_matrix_unchanged') or
                        not phone.get('all_phone_UI_under_one_root') or
                        not phone.get('metric_applied_only_by_shared_owner')):
                    raise RuntimeError('Native S07 rigid-body/contact/camera guards did not execute')
                registry = receipt['interaction_registry']
                if registry['missing_required_anchor_ids'] or registry['occlusion']['missing_required_surface_groups']:
                    raise RuntimeError('S07 registry has missing active native bindings')
                if any(obj.name.startswith(('Phone body', 'Phone live camera screen')) for obj in scene.objects):
                    raise RuntimeError('Legacy S07 phone geometry survived replacement')
                if (not scene.get('auxiliary_camera') or not scene.get('auxiliary_image') or
                        phone['capture']['capture_parent'] is not None or
                        phone['capture']['same_absolute_frame_required'] != frame):
                    raise RuntimeError('S07 independent same-frame capture registration is missing')
            if scoped_t_audit:
                sky = receipt.get('lookout_camera_sky')
                if frame in (82, 114):
                    if (not sky or sky.get('status') != 'PROTECTED_EXACT_NO_OP' or
                            sky.get('added_nodes') != 0 or sky.get('generated_images') or
                            scene.get('lookout_sky_refinement_json')):
                        raise RuntimeError('Protected S04/S06 sky changed or retained a stale scene property')
                elif frame in (195, 210, 226, 233, 242):
                    if sky or scene.get('lookout_sky_refinement_json'):
                        raise RuntimeError('Lookout sky leaked into an unrelated dirty/garage scene')
                else:
                    if (not sky or not sky.get('physical_scene_exactly_preserved') or
                            sky.get('physical_scene_before_sha256') != sky.get('physical_scene_after_sha256') or
                            not sky.get('camera_ray_only') or not sky.get('world_fixed_field') or
                            sky.get('frame_animation') or sky.get('source_video_pixels')):
                        raise RuntimeError('Native lookout camera-only field/preservation guards did not execute')
                    names = sky.get('expected_native_generated_images', [])
                    if len(names) != 1 or names != sky.get('generated_images'):
                        raise RuntimeError('Exactly one native persistent lookout field must be registered')
                    from car_references.infra.generated_image_resources import inspect_generated_image_resources
                    receipt['lookout_sky_build_only_resources'] = inspect_generated_image_resources(expected_names=names)
                material = receipt.get('dirty_state_material_refinement', {})
                winding = receipt.get('dirty_kidney_winding_refinement', {})
                if frame in (195, 210, 226):
                    if (not material.get('applied') or material.get('state') != 'dirty' or
                            len(material.get('paint', [])) != 1 or len(material.get('optics', [])) != 8 or
                            not material.get('positions_topology_uv_normals_transforms_unchanged') or
                            not material.get('existing_visibility_flags_unchanged') or
                            material.get('reference_pixels_used') or material.get('clean_repair_world_camera_exposure_changed')):
                        raise RuntimeError('Native dirty-only material/ownership guards did not execute')
                    if (not winding.get('applied') or winding.get('state') != 'dirty' or
                            winding.get('reversed_shells') != 10 or winding.get('reversed_triangles') != 2418 or
                            winding.get('unselected_triangles_preserved') != 13706 or
                            winding.get('native_validated_triangles') != 16124 or
                            winding.get('positive_shells_preserved') != 10 or len(winding.get('shells', [])) != 20 or
                            not winding.get('complete_unique_source_triangle_binding', {}).get('complete_unique_membership_and_original_orientation') or
                            not winding.get('all_material_refs_indices_and_smooth_flags_unchanged') or
                            not winding.get('all_transforms_and_hide_flags_unchanged') or
                            winding.get('native_corner_normal_max_vector_error', 1.) > .008 or
                            winding.get('native_source_attachment_position_max_error_m', 1.) > 1e-6 or
                            winding.get('diagnostic_threshold_unchanged') != -.25 or
                            winding.get('reference_pixels_used') or winding.get('visual_pass')):
                        raise RuntimeError('Native dirty coherent-shell winding/corner-preservation guards did not execute')
                elif material or winding:
                    raise RuntimeError('Dirty material/winding candidate was applied outside its dirty state')
                if scoped_v_normal:
                    permutation = winding.get('face_record_permutation') or {}
                    post = winding.get('post_source_triangle_binding') or {}
                    if (winding.get('revision') != 'V01_R12_DIRTY_KIDNEY_COHERENT_WINDING_R02_FAN_ENTRY'
                            or winding.get('normal_vector_limit') != .008
                            or winding.get('sharp_edge_count') != 0
                            or not winding.get('sharp_edges_unchanged')
                            or permutation.get('changed_first_incidence_source_vertices') != [11642]
                            or [r.get('raw_source_face') for r in permutation.get('swapped_source_faces', [])] != [9243,9244]
                            or permutation.get('target_normals_modified') is not False
                            or permutation.get('new_sharp_edges') is not False
                            or post.get('raw_to_native_index_mapping_sha256') != permutation.get('raw_to_native_after_sha256')
                            or not post.get('complete_unique_source_triangle_membership')
                            or not post.get('selected_reversed_other_cycles_exact')
                            or winding.get('preceding_material_receipt_phase') != 'BEFORE_WINDING_AND_FACE_RECORD_PERMUTATION'):
                        raise RuntimeError('V normal recovery lost its exact source-identity/preservation contract')
                    from car_references.infra.dirty_winding_persistence import verify_scene
                    before_reopen = verify_scene(scene, required=True)
                    target_blend = root/'car_native_audit/scenes/V01_F000195_DIRTY_FAN_ENTRY.blend'
                    target_blend.parent.mkdir(parents=True, exist_ok=True)
                    bpy.ops.file.pack_all()
                    bpy.ops.wm.save_as_mainfile(filepath=str(target_blend), compress=True, relative_remap=False)
                    blend_sha = hashlib.sha256(target_blend.read_bytes()).hexdigest()
                    bpy.ops.wm.open_mainfile(filepath=str(target_blend), load_ui=False, use_scripts=False)
                    scene = bpy.context.scene
                    if scene.frame_current != frame:
                        raise RuntimeError('V native frame changed after actual saved-scene reopen')
                    after_reopen = verify_scene(scene, required=True)
                    if before_reopen != after_reopen:
                        raise RuntimeError('V dirty winding persistence proof changed on actual reopen')
                    receipt['dirty_winding_actual_save_reopen'] = {
                        'actual_native_save_reopen_performed': True,
                        'blend_file': str(target_blend.relative_to(root/'car_native_audit')),
                        'blend_sha256': blend_sha, 'blend_bytes': target_blend.stat().st_size,
                        'before': before_reopen, 'after': after_reopen,
                        'beauty_or_auxiliary_renders': 0, 'visual_pass': False,
                    }
                    summary['saved_scene_reopen_checked'] = True
                if frame == 392 and (receipt.get('handheld_phone') or scene.get('auxiliary_camera')):
                    raise RuntimeError('Phone/capture or stale state survived the white return transition')
            if frame == 52 or (scoped_q_recovery and frame in (181, 290)):
                front = receipt.get('front_intake_geometry', {})
                if (not front.get('all_original_source_mesh_data_preserved') or
                        not front.get('body_evaluated_preservation') or
                        not front.get('grille_evaluated_preservation') or
                        not front.get('component_normal_records')):
                    raise RuntimeError('Actual clean-front evaluated-mesh and normal guards did not execute')
            if scoped_q_recovery and frame == 36:
                calipers = receipt.get('clean_caliper_winding', {})
                if (not calipers.get('all_four_native_calipers_checked') or
                        len(calipers.get('calipers', [])) != 4 or
                        calipers.get('material_or_light_values_changed') or
                        not calipers.get('positions_and_projection_unchanged')):
                    raise RuntimeError('Actual original clean-caliper winding guards did not execute')
            if frame == 226 and not receipt.get('garage_support_guides', {}).get('applied'):
                raise RuntimeError('Actual garage support native guard did not execute')
            if diagnostic_extension and frame in (181, 290):
                from car_references.qa.clean_paint_r12.native_component_probe import (
                    prepare_clean_paint_component_probe,
                    cancel_clean_paint_component_probe,
                )
                probe = prepare_clean_paint_component_probe(frame, root/'car_native_audit/component_api')
                probe_receipt = cancel_clean_paint_component_probe(probe)
                if (not probe_receipt.get('applied') or
                        not probe_receipt.get('temporary_diagnostics_restored') or
                        probe_receipt.get('render_capture_completed')):
                    raise RuntimeError('Native component API probe must restore state without rendering')
                receipt['component_probe_build_only'] = probe_receipt
                if frame == 181 and not receipt.get('sunset_physical_sky_alignment', {}).get('applied'):
                    raise RuntimeError('S08 physical sky alignment did not execute before the component probe')
            if frame == 300:
                glare = receipt.get('coastal_atmosphere', {}).get('glare_isolation', {})
                if (not glare.get('applied') or not glare.get('scene_local_only') or
                        glare['threshold_after'] <= glare['radiance_bound']['camera_sky_value_upper']):
                    raise RuntimeError('Actual S16 radiance/glare isolation guard did not execute')
                if diagnostic_extension:
                    from car_references.infra.generated_image_resources import inspect_generated_image_resources
                    atmosphere = receipt['coastal_atmosphere']
                    names = atmosphere.get('expected_native_generated_images')
                    if names != ['S16 analytic cirrus optical depth 4K R12', 'S16 licensed lower cloud field R12']:
                        raise RuntimeError('Both reviewed persistent native cloud fields are required')
                    resources = inspect_generated_image_resources(expected_names=names)
                    receipt['layered_cloud_build_only_resources'] = resources
            if frame in (356, 383, 387):
                photo = receipt.get('handheld_phone', {}).get('S17_S18_rigid_photo_phone', {})
                if set(photo.get('native_contacts', {})) != {'phone_hold', 'phone_shutter'}:
                    raise RuntimeError('Actual rigid-phone native surface bindings absent')
                registry = receipt['interaction_registry']
                if registry['missing_required_anchor_ids'] or registry['occlusion']['missing_required_surface_groups']:
                    raise RuntimeError('Rigid phone registry has missing active bindings')
            if not scoped_u_audit and frame in (383, 387) and not receipt.get('photo_phone_currency_layering', {}).get('applied'):
                raise RuntimeError('Actual paper/phone depth compatibility guard did not execute')
            if frame == 390 and (receipt.get('handheld_phone') or scene.get('auxiliary_camera')):
                raise RuntimeError('Physical photo phone must be absent after387')
            if frame == 390:
                pair = {int(obj['note_id']): obj for obj in scene.objects
                        if obj.get('note_id') in (2, 16)}
                if set(pair) != {2, 16}:
                    raise RuntimeError('Both native full rectangular currency sheets must exist')
                for note_id, obj in pair.items():
                    if (len(obj.data.vertices) != 637 or len(obj.data.polygons) != 576 or
                            obj.get('persistent_paper_profile') != 'hero2_front_wave' or
                            len(obj.data.uv_layers) != 1):
                        raise RuntimeError('Native currency pair geometry/profile differs: '+str(note_id))
            provenance = {'git_sha': commit, 'run_id': os.environ['GITHUB_RUN_ID'],
                          'run_attempt': os.environ['GITHUB_RUN_ATTEMPT'],
                          'plan_id': plan['plan_id'], 'frame': frame,
                          'rendered_pixels_exist': False, 'mode': request['audit_mode']}
            record = {'source': provenance, 'builder_metadata': receipt,
                      'native_object_count': len(scene.objects),
                      'native_dependency_graph_evaluated': True,
                      'status': 'CONSTRUCTION_GUARDS_EXECUTED_NOT_VISUAL_OR_MOTION_PASS'}
            bpy.context.view_layer.update()
            bpy.context.evaluated_depsgraph_get()
            target = output/f'native_F{frame:06d}.json'
            write_json(target, record)
            row.update(status=record['status'], receipt=target.name,
                       receipt_sha256=hashlib.sha256(target.read_bytes()).hexdigest())
        except Exception as error:
            row.update(status='NATIVE_CONSTRUCTION_FAILED', error=str(error),
                       traceback=traceback.format_exc(limit=8))
            if frame == 52:
                failed_front = True
        row['wall_seconds'] = round(time.monotonic()-started, 3)
        summary['frames'].append(row)
        write_json(output/'native_audit_summary.json', summary)
        print('CAR_NATIVE_AUDIT', frame, row['status'], row['wall_seconds'], flush=True)
    failures = [row for row in summary['frames'] if row['status'] != 'CONSTRUCTION_GUARDS_EXECUTED_NOT_VISUAL_OR_MOTION_PASS']
    summary['status'] = 'FAILED_OR_BLOCKED' if failures else 'ALL_CONSTRUCTION_GUARDS_EXECUTED_NOT_VISUAL_OR_MOTION_PASS'
    write_json(output/'native_audit_summary.json', summary)
    if failures:
        raise RuntimeError('Native structure audit has failed or blocked scopes; inspect preserved receipts')


if __name__ == '__main__':
    main()
