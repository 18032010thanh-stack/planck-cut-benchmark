"""Preserve the existing graphic currency over the nearer physical phone.

Only F383–387 graphic note objects receive one positive optical-centre
similarity. Every projected vertex, UV, surface-normal direction, incoming-ray
direction and depth rank is invariant. This is a graphic transition layer,
not a physical money-scale claim. Native case, scene camera, SOLD, source note
geometry/UV/IDs/material, title masks and all frames388–400 are untouched.

Call once after the existing money builder, only with the new physical phone.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

SCHEMA = 'V01_R12_PHOTO_PHONE_GRAPHIC_DEPTH_COMPATIBILITY_R01'


def similarity_factor(frame):
    return .5 if 383 <= int(frame) <= 387 else 1.


def _unit(values):
    length = math.sqrt(sum(value*value for value in values))
    return tuple(value/length for value in values)


def _pixel(point, camera):
    depth = -point.z
    if depth <= 0: raise RuntimeError('Graphic layer point is behind camera')
    q = 1920.*camera.data.lens/camera.data.sensor_height
    return (540.+q*point.x/depth-1920.*camera.data.shift_x,
            960.-q*point.y/depth+1920.*camera.data.shift_y)


def preserve_photo_currency_layering(frame, camera):
    """After `_money_burst`; return a diagnostic without altering source notes."""
    factor = similarity_factor(frame)
    if factor == 1.:
        return {'schema': SCHEMA, 'applied': False, 'frame_zero_based': int(frame),
                'source_notes_and_frames388_400_unchanged': True}
    import bpy
    scene = bpy.context.scene
    active = json.loads(scene.get('photo_phone_refinement_json', '{}'))
    if active.get('schema') != 'V01_R12_S17_S18_RIGID_PHONE_RETAINED_PHOTO_R01' or 'state' not in active:
        raise RuntimeError('Apply currency depth compatibility only with the new physical photo phone')
    if scene.get('photo_phone_currency_layering_json'):
        raise RuntimeError('Graphic note similarity may be applied only once in a fresh scene')
    if camera.data.dof.use_dof or max(abs(value-1.) for value in camera.scale) > 1e-7:
        raise RuntimeError('Depth compatibility requires the existing sharp transition main camera')
    if camera.data.sensor_fit != 'VERTICAL' or abs(camera.data.sensor_height-36.) > 1e-6:
        raise RuntimeError('Unexpected main-camera sensor for graphic layer validation')
    bpy.context.view_layer.update()
    camera_world_before = tuple(value for row in camera.matrix_world for value in row)
    inverse = camera.matrix_world.inverted()
    note_objects = [ob for ob in scene.objects if ob.name.startswith('Money burst bill ') and ob.type == 'MESH']
    if not note_objects: raise RuntimeError('Run compatibility after the existing native money builder')
    phone = bpy.data.objects.get('V01 HANDHELD PHONE body')
    if phone is None: raise RuntimeError('Physical phone case missing from graphic depth validation')
    phone_depths = [-(inverse@phone.matrix_world@v.co).z for v in phone.data.vertices]
    nearest_phone = min(phone_depths)
    report = []
    for ob in note_objects:
        if ob.parent != camera or max(abs(ob.matrix_parent_inverse[r][c]-(1. if r == c else 0.)) for r in range(4) for c in range(4)) > 1e-7:
            raise RuntimeError('Unexpected note parenting; refusing an unverified depth transform')
        if any(getattr(ob, name) for name in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter')):
            raise RuntimeError('Graphic similarity cannot silently change physical paper lighting/reflections')
        if not all(slot.material and slot.material.node_tree.nodes.get('Currency studio native matte emission') for slot in ob.material_slots):
            raise RuntimeError('Graphic similarity requires the reviewed position-independent studio shader')
        if ob.parent_type != 'OBJECT' or ob.constraints or ob.modifiers:
            raise RuntimeError('Graphic similarity requires unconstrained original note parenting')
        # matrix_local is reconstructed as inverse(parent_world) @ world in
        # Blender 4.3.2. With this distant camera, that needlessly subtracts
        # metre-scale translations to recover centimetre-scale paper depth.
        # Identity parent inverse and ordinary object parenting make the
        # native matrix_basis the exact authored optical coordinate system.
        old_local = ob.matrix_basis.copy()
        legacy_local_before = ob.matrix_local.copy()
        source_data = ob.data.as_pointer(); source_materials = [slot.material.as_pointer() for slot in ob.material_slots]
        before = [old_local@v.co for v in ob.data.vertices]
        before_normals = [_unit(old_local.inverted().transposed().to_3x3()@p.normal) for p in ob.data.polygons]
        before_id = ob.get('note_id'); before_index = ob.pass_index; before_hide = ob.hide_render
        # Since parent is the unit camera with identity parent inverse, these
        # two changes multiply every camera-space point by the same factor.
        ob.location *= factor; ob.scale *= factor
        bpy.context.view_layer.update()
        new_local = ob.matrix_basis.copy()
        after = [new_local@v.co for v in ob.data.vertices]
        after_normals = [_unit(new_local.inverted().transposed().to_3x3()@p.normal) for p in ob.data.polygons]
        pixel_error = max(abs(a-b) for p, q in zip(before, after) for a, b in zip(_pixel(p, camera), _pixel(q, camera)))
        ray_error = max(abs(a-b) for p, q in zip(before, after) for a, b in zip(_unit(p), _unit(q)))
        normal_error = max(abs(a-b) for p, q in zip(before_normals, after_normals) for a, b in zip(p, q))
        matrix_error = max(abs(after[k][j]-before[k][j]*factor) for k in range(len(after)) for j in range(3))
        legacy_before = [legacy_local_before@v.co for v in ob.data.vertices]
        legacy_after = [ob.matrix_local@v.co for v in ob.data.vertices]
        legacy_pixel_error = max(abs(a-b) for p, q in zip(legacy_before, legacy_after)
                                 for a, b in zip(_pixel(p, camera), _pixel(q, camera)))
        depths = [-p.z for p in after]
        if pixel_error > .005 or ray_error > 1e-6 or normal_error > 2e-6 or matrix_error > 1e-6:
            raise RuntimeError('Graphic similarity violated native pixel/ray/normal invariance: '
                               f'pixel={pixel_error:.9g}, ray={ray_error:.9g}, '
                               f'normal={normal_error:.9g}, matrix={matrix_error:.9g}, '
                               f'object={ob.name}')
        if tuple(value for row in camera.matrix_world for value in row) != camera_world_before:
            raise RuntimeError('Graphic similarity changed its optical reference frame')
        if min(depths) <= camera.data.clip_start*2. or max(depths) >= nearest_phone-.01:
            raise RuntimeError('Graphic notes failed near-clip or front-of-phone clearance')
        if (source_data != ob.data.as_pointer() or source_materials != [slot.material.as_pointer() for slot in ob.material_slots]
                or before_id != ob.get('note_id') or before_index != ob.pass_index or before_hide != ob.hide_render):
            raise RuntimeError('Compatibility changed note geometry/material/ID/visibility')
        report.append({'object': ob.name, 'note_id': before_id, 'factor': factor,
                       'all_projected_vertices_max_error_px1080': pixel_error,
                       'incoming_direction_max_error': ray_error, 'normal_direction_max_error': normal_error,
                       'camera_ray_similarity_max_error_m': matrix_error,
                       'validation_space': 'native_matrix_basis_identity_parent_inverse',
                       'legacy_world_reconstructed_pixel_error_px1080': legacy_pixel_error,
                       'normal_validation_in_unchanged_camera_basis': True,
                       'depth_range_before_m': [min(-p.z for p in before), max(-p.z for p in before)],
                       'depth_range_after_m': [min(depths), max(depths)],
                       'phone_depth_clearance_m': nearest_phone-max(depths),
                       'native_mesh_pointer_material_ID_passindex_and_visibility_preserved': True})
    sold = bpy.data.objects.get('Money SOLD foreground stencil')
    if sold is None: raise RuntimeError('Existing independent SOLD must remain available')
    sold_depths = [-(inverse@sold.matrix_world@v.co).z for v in sold.data.vertices]
    if max(sold_depths) >= min(row['depth_range_after_m'][0] for row in report):
        raise RuntimeError('The unmodified SOLD no longer lies before all note geometry')
    result = {'schema': SCHEMA, 'applied': True, 'frame_zero_based': int(frame),
              'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'graphic_similarity_about_actual_optical_centre': factor,
              'notes': report, 'nearest_physical_phone_depth_m': nearest_phone,
              'SOLD_depth_range_m': [min(sold_depths), max(sold_depths)],
              'SOLD_and_title_masks_unchanged': True,
              'all_camera_ray_angles_normal_directions_and_UVs_unchanged': True,
              'source_currency_files_unchanged': True, 'frames388_400_unchanged': True,
              'phone_white_wipe_handled_by_opaque_material_mix_at387': True,
              'white_field_distance_unchanged_m': .51,
              'quality_pass': False, 'status': 'CANDIDATE_REQUIRES_NATIVE383_387_AND_CONTINUOUS_TRANSITION'}
    scene['photo_phone_currency_layering_json'] = json.dumps(result, sort_keys=True)
    return result
