"""Native vehicle motion shared by the V02 exterior action families.

The first dispatched family is S08. A real licensed rim, its native tyre and
rotor rotate about the measured hub; the caliper remains fixed to the car.
The car translates a small observed distance while actual volume smoke grows.
No optical-flow frame generation, image plane, or raster wheel blur is used.
"""
from __future__ import annotations
import json
import math


def sample_scalar(keys, frame):
    if frame <= keys[0][0]:
        return float(keys[0][1])
    if frame >= keys[-1][0]:
        return float(keys[-1][1])
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f0 <= frame <= f1:
            t = (frame - f0) / (f1 - f0)
            return v0 + (v1 - v0) * t
    raise ValueError('Uncovered native action sample')


def parent_preserving_world(obj, parent):
    matrix = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_world = matrix


def new_empty(scene, name, location=(0, 0, 0)):
    import bpy
    node = bpy.data.objects.new(name, None)
    scene.collection.objects.link(node)
    node.location = location
    bpy.context.view_layer.update()
    return node


def linear_keys(obj):
    action = obj.animation_data.action if obj.animation_data else None
    if action:
        for curve in action.fcurves:
            for point in curve.keyframe_points:
                point.interpolation = 'LINEAR'


def build_vehicle_action(scene, context):
    import bpy
    frame = context['frame']
    if context['shot']['id'] != 'V02_S08' or not 175 <= frame <= 193:
        raise ValueError('R01 wheel action currently covers only S08 F175–193')
    car = bpy.data.objects.get('V02 pink sedan')
    rim = bpy.data.objects.get('V02 licensed rear wheel')
    if car is None or rim is None:
        raise ValueError('Actual licensed car and detailed rear rim are required')
    car_meshes = [o for o in car.children_recursive if o.type == 'MESH']
    rim_meshes = [o for o in rim.children_recursive if o.type == 'MESH']
    if not car_meshes or any(o.get('v02_asset_id') != 'mark_ii_jzx100' for o in car_meshes):
        raise ValueError('Vehicle motion cannot use a substitute car plane')
    if not rim_meshes or any(o.get('v02_asset_id') != 'work_emotion_rim' for o in rim_meshes):
        raise ValueError('Wheel motion must use the declared licensed rim meshes')
    root = new_empty(scene, 'V02 physical pink sedan action root')
    parent_preserving_world(car, root)
    adapted = [o for o in scene.objects if o.name.startswith(('V02 front ', 'V02 rear ', 'V02 pink side skirt'))]
    for obj in adapted:
        parent_preserving_world(obj, root)
    parent_preserving_world(rim, root)
    label = 'V02 rear -1'
    hub = (-.83, -1.265, .324)
    wheel = new_empty(scene, 'V02 native rear spinning hub', hub)
    parent_preserving_world(wheel, root)
    rotating = [rim]
    for suffix in [' tire', ' brake rotor'] + [f' rotor bore {i}' for i in range(20)]:
        obj = bpy.data.objects.get(label + suffix)
        if obj is None:
            raise ValueError('Actual native rotating wheel component missing: ' + suffix)
        rotating.append(obj)
    for obj in rotating:
        parent_preserving_world(obj, wheel)
    caliper = bpy.data.objects.get(label + ' caliper')
    if caliper is None or caliper.parent is not root:
        raise ValueError('The brake caliper must remain fixed to the car')
    # The source's aliased spokes establish increasing spin, not a recoverable
    # unique angular velocity. These continuous keys are explicit reconstruction.
    spin_keys = [(174, 0), (175, 0), (177, 20), (180, 120), (184, 330),
                 (188, 620), (191, 890), (193, 1110), (194, 1230)]
    move_keys = [(174, 0), (175, 0), (180, .006), (184, .022),
                 (188, .047), (193, .082), (194, .090)]
    for at in (frame - 1, frame, frame + 1):
        wheel.rotation_euler.x = math.radians(sample_scalar(spin_keys, at))
        wheel.keyframe_insert(data_path='rotation_euler', index=0, frame=at)
        root.location.y = sample_scalar(move_keys, at)
        root.keyframe_insert(data_path='location', index=1, frame=at)
    linear_keys(wheel)
    linear_keys(root)
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = .25
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    tyre = bpy.data.objects[label + ' tire']
    bottom = min((tyre.matrix_world @ v.co).z for v in tyre.data.vertices)
    if abs(bottom) > .012:
        raise ValueError('The native spinning tyre lost its actual ground tangent')
    receipt = {'schema': 'CAR_V02_NATIVE_VEHICLE_ACTION_R01', 'shot_id': 'V02_S08',
               'frame': frame, 'source_sha256': context['request']['source_sha256'],
               'car_root': root.name, 'actual_licensed_car_meshes': len(car_meshes),
               'actual_licensed_rim_meshes': len(rim_meshes), 'rotating_objects': [o.name for o in rotating],
               'caliper_fixed_to_car': True, 'wheel_hub_before_car_motion_m': list(hub),
               'wheel_degrees': sample_scalar(spin_keys, frame),
               'forward_distance_m': sample_scalar(move_keys, frame), 'actual_tyre_bottom_z_m': bottom,
               'angular_velocity_is_reconstruction_from_aliased_source': True,
               'native_transform_keys_for_shutter': [frame - 1, frame, frame + 1],
               'actual_motion_blur': True, 'motion_blur_shutter_frames': .25,
               'source_images_in_scene': False, 'native_visual_pass': False,
               'native_motion_pass': False, 'final_pass': False}
    scene['v02_native_action_receipt_json'] = json.dumps(receipt, sort_keys=True)
    return receipt
