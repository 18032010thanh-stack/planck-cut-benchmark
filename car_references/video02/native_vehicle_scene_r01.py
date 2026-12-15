"""Shared native vehicle roots for exterior and tracking cabin shots.

Every configured pose transforms the imported licensed hierarchy and its real
cabin/wheel objects. A following camera is parented to that same root. Actor
construction runs afterwards, against the resulting native seat and glass.
"""
from __future__ import annotations
import json
import math
import re
from native_vehicle_action_r01 import sample_scalar, parent_preserving_world, new_empty, linear_keys

MARK_II_PREFIXES = ('V02 front ', 'V02 rear ', 'V02 pink side skirt',
    'V02 dashboard ', 'V02 center console', 'V02 center stereo', 'V02 equalizer bar ',
    'V02 stereo knob', 'V02 vent ', 'V02 integrated instrument hood',
    'V02 analog dial', 'V02 gauge tick', 'V02 authored gauge numeral',
    'V02 native needle', 'V02 needle pivot', 'V02 steering ',
    'V02 shifter stalk', 'V02 shift knob', 'V02 pedal')


def sample_pose(keys, frame):
    if not keys or any(len(row) != 3 or len(row[1]) != 3 for row in keys):
        raise ValueError('Vehicle pose keys must contain frame, location and yaw')
    if [row[0] for row in keys] != sorted(set(row[0] for row in keys)):
        raise ValueError('Vehicle pose keys must be ordered and unique')
    location = [sample_scalar([(r[0], r[1][axis]) for r in keys], frame) for axis in range(3)]
    yaw = sample_scalar([(r[0], r[2]) for r in keys], frame)
    return location, yaw


def prepare_vehicle_scene(scene, context):
    import bpy
    frame = context['frame']
    config = context['layout']['native_vehicle_scene']
    if scene.get('v02_native_vehicle_scene_prepared_r01'):
        raise ValueError('Vehicle roots must be prepared only once')
    records, roots = [], {}
    for item in config['vehicles']:
        role = item['role']
        if role in roots:
            raise ValueError('Vehicle roles must be unique within a shot')
        anchor = bpy.data.objects.get(item['anchor'])
        if anchor is None:
            raise ValueError('Missing configured actual vehicle: ' + item['anchor'])
        meshes = [o for o in anchor.children_recursive if o.type == 'MESH']
        if not meshes or any(o.get('v02_asset_id') != item['asset_id'] for o in meshes):
            raise ValueError('Native vehicle asset identity differs from its explicit role')
        pivot = item.get('pivot_m', [0.,0.,0.])
        root = new_empty(scene, 'V02 native ' + role + ' vehicle motion', pivot)
        roots[role] = root
        attachments = [anchor]
        for name in item.get('attached_instances', []):
            obj = bpy.data.objects.get(name)
            if obj is None:
                raise ValueError('Configured vehicle attachment is missing: ' + name)
            attachments.append(obj)
        seat_changes = []
        if item.get('seat_color_override'):
            for instance in attachments[1:]:
                seat_meshes = [o for o in instance.children_recursive if o.type=='MESH' and o.get('v02_asset_id')=='recaro_seat']
                if not seat_meshes:
                    continue
                found = set()
                for mesh in seat_meshes:
                    for material in mesh.data.materials:
                        if material is None:
                            continue
                        base = re.sub(r'\.\d{3}$','',material.name)
                        if base not in item['seat_color_override']:
                            continue
                        node = material.node_tree.nodes.get('Principled BSDF') if material.use_nodes else None
                        if node is None or node.inputs['Base Color'].is_linked:
                            raise ValueError('Seat override must preserve any actual linked texture')
                        color = item['seat_color_override'][base]
                        node.inputs['Base Color'].default_value = color
                        node.inputs['Roughness'].default_value = .45
                        found.add(base)
                        seat_changes.append({'instance':instance.name,'actual_material':material.name,'base_material':base,'color':color})
                if found != set(item['seat_color_override']):
                    raise ValueError('Recaro color override must name its actual imported materials')
        if item.get('mark_ii_adaptations'):
            if item['asset_id'] != 'mark_ii_jzx100':
                raise ValueError('MarkII native adapters cannot attach to a different car')
            attachments += [o for o in scene.objects if o.name.startswith(MARK_II_PREFIXES)]
        for obj in dict.fromkeys(attachments):
            parent_preserving_world(obj, root)
        hubs = []
        if item.get('mark_ii_adaptations'):
            for side in [-1, 1]:
                for axle, y in [('front', 1.43), ('rear', -1.265)]:
                    label = f'V02 {axle} {side}'
                    center = (side * .83, y, .324)
                    steering = new_empty(scene, f'V02 {role} {axle} {side} steering axis', center)
                    parent_preserving_world(steering, root)
                    spin = new_empty(scene, f'V02 {role} {axle} {side} rotating axis', center)
                    parent_preserving_world(spin, steering)
                    wheel_parts = [o for o in attachments if o.name.startswith(label + ' ')]
                    for obj in wheel_parts:
                        parent_preserving_world(obj, steering if ' caliper' in obj.name else spin)
                    if not wheel_parts:
                        raise ValueError('Native wheel family missing for its actual hub')
                    for at in [frame - 1, frame, frame + 1]:
                        spin.rotation_euler.x = math.radians(sample_scalar(item.get('wheel_spin_keys', [[frame, 0]]), at))
                        spin.keyframe_insert(data_path='rotation_euler', index=0, frame=at)
                        steering.rotation_euler.z = math.radians(sample_scalar(item.get('front_steer_keys', [[frame, 0]]), at)) if axle == 'front' else 0
                        steering.keyframe_insert(data_path='rotation_euler', index=2, frame=at)
                    linear_keys(spin); linear_keys(steering)
                    hubs.append({'axle': axle, 'side': side, 'hub_before_vehicle_motion_m': list(center),
                                 'native_components': len(wheel_parts), 'caliper_does_not_spin': True})
        for at in [frame - 1, frame, frame + 1]:
            location, yaw = sample_pose(item['pose_keys'], at)
            root.location = [location[axis]+pivot[axis] for axis in range(3)]
            root.rotation_euler.x = math.radians(sample_scalar(item.get('pitch_keys', [[frame,0]]),at))
            root.rotation_euler.y = math.radians(sample_scalar(item.get('roll_keys', [[frame,0]]),at))
            root.rotation_euler.z = math.radians(yaw)
            root.keyframe_insert(data_path='location', frame=at)
            root.keyframe_insert(data_path='rotation_euler', frame=at)
        linear_keys(root)
        records.append({'role': role, 'asset_id': item['asset_id'], 'anchor': anchor.name,
                        'actual_licensed_meshes': len(meshes), 'physical_pivot_m': list(pivot), 'attached_root_objects': [o.name for o in dict.fromkeys(attachments)],
                        'pose': {'location_m': sample_pose(item['pose_keys'], frame)[0], 'yaw_degrees': sample_pose(item['pose_keys'], frame)[1]},
                        'native_wheel_hubs': hubs, 'actual_seat_palette_overrides': seat_changes, 'source_pose_is_authored_reconstruction': True})
    follow = config.get('camera_follows_role')
    if follow:
        if follow not in roots:
            raise ValueError('Following camera references an absent native vehicle role')
        # Camera coordinates in a following layout are in the canonical car
        # frame. Parent with an identity inverse before evaluating the pose.
        from mathutils import Matrix
        camera = scene.camera
        canonical = camera.matrix_world.copy()
        camera.parent = roots[follow]
        camera.matrix_parent_inverse = Matrix.Identity(4)
        follow_config = next(item for item in config['vehicles'] if item['role']==follow)
        from mathutils import Vector
        camera.matrix_basis = Matrix.Translation(-Vector(follow_config.get('pivot_m',[0.,0.,0.]))) @ canonical
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    scene.render.use_motion_blur = bool(config.get('motion_blur', True))
    scene.render.motion_blur_shutter = float(config.get('shutter_frames', .25))
    receipt = {'schema': 'CAR_V02_NATIVE_VEHICLE_SCENE_R01', 'frame': frame,
               'shot_id': context['shot']['id'], 'source_sha256': context['request']['source_sha256'],
               'vehicles': records, 'camera_follows_role': follow,
               'native_subframe_keys': [frame - 1, frame, frame + 1],
               'source_images_in_scene': False, 'native_visual_pass': False,
               'native_motion_pass': False, 'final_pass': False}
    scene['v02_native_action_receipt_json'] = json.dumps(receipt, sort_keys=True)
    scene['v02_native_vehicle_scene_prepared_r01'] = True
    return receipt
