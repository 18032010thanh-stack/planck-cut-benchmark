"""S04 entry: reuse observed pose families inside the actual licensed cabin.

The source artwork is unchanged. An entering silhouette starts behind the
native seat, then moves in front of its near edge at the observed raised-knee
pose. Named palm/finger candidates bind to real seat/door mesh intersections.
No source-image mask, camera-facing car patch, or hidden cabin is introduced.
This module records construction evidence, never perceptual acceptance.
"""
from __future__ import annotations

import hashlib
import json


def build_passenger_entry(scene, context):
    import bpy
    from mathutils import Matrix, Vector
    from car_references.video02.art.v02_passenger_approach_entry_r01 import get_pose_spec
    import native_curve_geometry_r01 as native

    frame = context['frame']
    if type(frame) is not int or not 83 <= frame <= 101 or context['shot']['id'] != 'V02_S04':
        raise ValueError('S04 native entry is restricted to observed frames 83 through 101')
    spec = get_pose_spec('V02_S04', frame)
    if spec is None or not spec['paths_and_markers_already_include_placement']:
        raise ValueError('Missing source-bound, once-placed S04 artwork')
    if (scene.view_settings.view_transform, scene.view_settings.look,
            scene.view_settings.exposure, scene.view_settings.gamma) != ('Standard', 'None', 0., 1.):
        raise ValueError('S04 artwork requires the existing native Standard palette')
    camera = scene.camera
    bpy.context.view_layer.update()
    inverse_camera = camera.matrix_world.inverted()
    corners = camera.data.view_frame(scene=scene)
    xmin, xmax = min(v.x / -v.z for v in corners), max(v.x / -v.z for v in corners)
    ymin, ymax = min(v.y / -v.z for v in corners), max(v.y / -v.z for v in corners)
    origin = camera.matrix_world.translation.copy()
    depsgraph = bpy.context.evaluated_depsgraph_get()

    def local(canvas, depth):
        return Vector(((xmin + (xmax - xmin) * canvas[0] / 540.) * depth,
                       (ymax - (ymax - ymin) * canvas[1] / 960.) * depth, -depth))

    def hits(canvas, objects):
        direction = (camera.matrix_world.to_3x3() @ local(canvas, 1.)).normalized()
        found = []
        for obj in objects:
            if obj.hide_render:
                continue
            evaluated = obj.evaluated_get(depsgraph)
            inverse = evaluated.matrix_world.inverted()
            valid, point, normal, face = evaluated.ray_cast(
                inverse @ origin, (inverse.to_3x3() @ direction).normalized())
            if not valid:
                continue
            world = evaluated.matrix_world @ point
            polygon = evaluated.data.polygons[face]
            material = (evaluated.data.materials[polygon.material_index]
                        if polygon.material_index < len(evaluated.data.materials) else None)
            depth = -(inverse_camera @ world).z
            if depth <= camera.data.clip_start:
                continue
            found.append({'object': obj.name, 'polygon': int(face),
                          'asset_id': obj.get('v02_asset_id'),
                          'material': material.name if material else None,
                          'canvas': list(canvas), 'point_world_m': list(world),
                          'camera_depth_m': depth,
                          'ray_distance_m': (world - origin).length})
        return sorted(found, key=lambda row: row['ray_distance_m'])

    seat = bpy.data.objects.get('V02 passenger Recaro seat')
    if seat is None:
        raise ValueError('Observed entry requires the licensed passenger bucket seat')
    seat_meshes = [obj for obj in seat.children_recursive
                   if obj.type == 'MESH' and not obj.hide_render]
    if not seat_meshes or any(obj.get('v02_asset_id') != 'recaro_seat' for obj in seat_meshes):
        raise ValueError('The passenger seat is not the declared native licensed asset')
    cabin_meshes = [obj for obj in scene.objects if obj.type == 'MESH'
                    and obj.get('v02_asset_id') == 'mark_ii_jzx100' and not obj.hide_render]
    if not cabin_meshes:
        raise ValueError('The actual licensed cabin/roof/door meshes are missing')
    original_geometry = {obj.name: {'matrix': [list(row) for row in obj.matrix_world],
                                   'vertices': len(obj.data.vertices), 'hidden': obj.hide_render}
                         for obj in seat_meshes + cabin_meshes}
    seat_depths = [-(inverse_camera @ (obj.matrix_world @ vertex.co)).z
                   for obj in seat_meshes for vertex in obj.data.vertices]
    positive_depths = sorted(depth for depth in seat_depths if depth > .07)
    if len(positive_depths) != len(seat_depths) or not positive_depths:
        raise ValueError('The entry camera crosses its required native seat')
    entering_behind_seat = frame <= 89
    # The two plane families follow the actual source pose cut at F90. This
    # is explicit layered 2D support, not a claim of recovered hidden anatomy.
    if entering_behind_seat:
        depth = positive_depths[-1] + .025
    else:
        depth = positive_depths[0] - .025
    if not .07 < depth < 4.:
        raise ValueError('The native entry drawing support plane is outside the cabin')
    native.PALETTE = dict(spec['palette'])
    drawing = native.Drawing(scene, 'V02 observed passenger entry', depth, frame)
    drawing.unit = (ymax - ymin) * depth / 960.
    drawing.root.matrix_world = camera.matrix_world @ Matrix.Translation(
        Vector(((xmin + xmax) * depth / 2., (ymin + ymax) * depth / 2., -depth)))
    drawing.root['source_video_sha256'] = spec['source_sha256']
    drawing.root['native_entry_pose_family'] = spec['reference_frame']
    rows = spec['factory']()
    for row in rows:
        pivot = spec['head_pivot'] if row['group'] in ('head', 'face') else spec['body_pivot']
        start = len(drawing.layers)
        drawing.shape(row['name'], row['path'], row['color'], row['layer'], row['group'],
                      pivot, outline=row['outline_width'], stroke=row['stroke'])
        for obj in drawing.layers[start:]:
            obj.location.z = row['layer'] * .00001 + (.000002 if obj['shape_role'] == 'ink stroke' else 0.)
            obj['v02_actor_part'] = row['group']
            obj['v02_native_actor_candidate'] = True
            if hasattr(obj, 'visible_transmission'):
                obj.visible_transmission = True
    bpy.context.view_layer.update()

    groups_at_depth = {}
    contacts, unresolved = [], []
    for name, canvas in spec['contact_landmarks_canvas'].items():
        if name in ('seat_side_palm_candidate', 'door_edge_index_candidate',
                    'door_edge_middle_candidate', 'door_trim_finger_candidate'):
            candidates = seat_meshes if name == 'seat_side_palm_candidate' else cabin_meshes
            found = hits(canvas, candidates)
            if not found:
                unresolved.append({'landmark': name, 'canvas': canvas,
                                   'reason': 'Observed pressure point misses the actual native surface'})
                continue
            contacts.append({'landmark': name, **found[0]})
            group = spec['contact_groups'][name]
            target = found[0]['camera_depth_m'] - .0015
            groups_at_depth[group] = min(target, groups_at_depth.get(group, target))
    # Preserve the wrist silhouette with the hand; no arm path is rescaled in
    # image coordinates and no car surface is moved to manufacture a hit.
    for arm, hand in [('outer_arm', 'outer_hand'), ('inner_arm', 'inner_hand')]:
        if hand in groups_at_depth:
            groups_at_depth[arm] = groups_at_depth[hand]
    for name, target in groups_at_depth.items():
        if not .07 < target < 4.:
            raise ValueError('Entry hand support crossed the actual cabin camera')
        group = drawing.groups.get(name)
        if group is None:
            raise ValueError('Observed contact group absent from its native drawing: ' + name)
        ratio = target / depth
        group.location.x *= ratio
        group.location.y *= ratio
        group.location.z = depth - target
        group.scale = (ratio, ratio, ratio)
    bpy.context.view_layer.update()
    hip = spec['contact_landmarks_canvas'].get('hip_support_candidate')
    hip_hits = hits(hip, seat_meshes) if hip else []
    for obj in seat_meshes + cabin_meshes:
        actual = {'matrix': [list(row) for row in obj.matrix_world],
                  'vertices': len(obj.data.vertices), 'hidden': obj.hide_render}
        if actual != original_geometry[obj.name]:
            raise ValueError('Entry integration unexpectedly changed its native seat or cabin')
    receipt = {
        'schema': 'CAR_V02_PASSENGER_ENTRY_NATIVE_R02', 'frame': frame,
        'source_sha256': spec['source_sha256'], 'drawing_id': spec['drawing_id'],
        'artwork_sha256': hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
        'native_curve_objects': len(drawing.layers), 'native_body_depth_m': depth,
        'native_seat_depth_bounds_m': [positive_depths[0], positive_depths[-1]],
        'entering_body_behind_actual_seat': entering_behind_seat,
        'native_surface_contacts': contacts, 'unresolved_surface_contacts': unresolved,
        'native_hip_ray_witnesses': hip_hits[:1],
        'hip_support_is_seated_contact': False,
        'contact_group_depths_m': groups_at_depth,
        'source_exposure': spec['source_exposure_hold'],
        'source_projection_preserved': True,
        'source_art_paths_changed': False, 'native_car_or_seat_hidden_or_moved': False,
        'physical_support_is_layered_inference': True, 'full_hidden_anatomy_claimed': False,
        'native_visual_pass': False, 'native_motion_pass': False,
        'whole_hand_collision_pass': False, 'final_pass': False,
        'source_images_in_scene': False,
        'remaining_gate': 'Actual native image/contact/roof/seat occlusion and dense S04 clip review',
    }
    scene['v02_native_actor_receipt_json'] = json.dumps(receipt, sort_keys=True)
    return receipt
