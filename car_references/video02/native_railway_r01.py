"""Source-observed railway approach and crossing, built from licensed native meshes.

The locomotive and coaches stay editable 3D hierarchies. Route distance, train
speed, track layout and hidden geography are authored physical inferences.
No reference pixels, billboard scenery or generated imagery enter this scene.
"""
from __future__ import annotations
import hashlib
import json
import math


def _mesh_descendants(anchor):
    return [o for o in anchor.children_recursive if o.type == 'MESH']


def _ground_actual_asset(scene, name, ground_z):
    import bpy
    from mathutils import Vector
    anchor = bpy.data.objects[name]
    helper_shapes = {bone.custom_shape for ob in anchor.children_recursive if ob.type == 'ARMATURE'
                     for bone in ob.pose.bones if bone.custom_shape is not None}
    meshes = [o for o in _mesh_descendants(anchor) if o not in helper_shapes]
    if not meshes:
        raise ValueError('Rail vehicle has no physical imported meshes')
    bpy.context.view_layer.update()
    low = min((o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices)
    delta = ground_z - low
    anchor.location.z += delta
    for helper in helper_shapes:
        helper.hide_render = True
    bpy.context.view_layer.update()
    return {'anchor': name, 'physical_meshes': len(meshes), 'verified_armature_custom_shapes': sorted(o.name for o in helper_shapes),
            'actual_lowest_vertex_before_m': low, 'vertical_grounding_delta_m': delta, 'target_railhead_m': ground_z}


def _repaint_emd(scene, anchor, coordinate):
    import bpy
    changed = []
    for obj in _mesh_descendants(anchor):
        for material in obj.data.materials:
            if material is None or material.name in changed or not material.use_nodes:
                continue
            if 'Train_MAT_INST' not in material.name:
                continue
            nodes, links = material.node_tree.nodes, material.node_tree.links
            principled = nodes.get('Principled BSDF')
            if principled is None or not principled.inputs['Base Color'].links:
                raise ValueError('EMD repaint requires its actual linked original color texture')
            original = principled.inputs['Base Color'].links[0].from_socket
            luminance = nodes.new('ShaderNodeRGBToBW'); links.new(original, luminance.inputs[0])
            dark = nodes.new('ShaderNodeMixRGB'); dark.blend_type = 'MULTIPLY'; dark.inputs[0].default_value = 1
            dark.inputs[2].default_value = (.105, .112, .12, 1); links.new(luminance.outputs[0], dark.inputs[1])
            tex = nodes.new('ShaderNodeTexCoord'); tex.object = coordinate
            sep = nodes.new('ShaderNodeSeparateXYZ'); links.new(tex.outputs['Object'], sep.inputs[0])
            def band(lo, hi):
                a = nodes.new('ShaderNodeMath'); a.operation = 'GREATER_THAN'; a.inputs[1].default_value = lo
                b = nodes.new('ShaderNodeMath'); b.operation = 'LESS_THAN'; b.inputs[1].default_value = hi
                c = nodes.new('ShaderNodeMath'); c.operation = 'MULTIPLY'
                links.new(sep.outputs['Z'], a.inputs[0]); links.new(sep.outputs['Z'], b.inputs[0])
                links.new(a.outputs[0], c.inputs[0]); links.new(b.outputs[0], c.inputs[1]); return c.outputs[0]
            orange1, orange2, red = band(1.65, 1.89), band(2.10, 2.34), band(1.37, 1.48)
            both = nodes.new('ShaderNodeMath'); both.operation = 'MAXIMUM'; links.new(orange1, both.inputs[0]); links.new(orange2, both.inputs[1])
            mix = nodes.new('ShaderNodeMixRGB'); links.new(both.outputs[0], mix.inputs[0]); links.new(dark.outputs[0], mix.inputs[1]); mix.inputs[2].default_value = (.95, .37, .018, 1)
            low = nodes.new('ShaderNodeMixRGB'); links.new(red, low.inputs[0]); links.new(mix.outputs[0], low.inputs[1]); low.inputs[2].default_value = (.48, .025, .009, 1)
            links.new(low.outputs[0], principled.inputs['Base Color'])
            principled.inputs['Roughness'].default_value = .48
            changed.append(material.name)
    if not changed:
        raise ValueError('Actual EMD body material names differ from the inspected asset')
    return {'original_texture_detail_retained_as_luminance': True, 'body_materials': changed,
            'native_orange_height_bands_m': [[1.65, 1.89], [2.10, 2.34]], 'native_red_band_m': [1.37, 1.48],
            'glass_lights_running_gear_materials_preserved': True}


def prepare_railway(scene, context):
    import bpy
    from mathutils import Matrix
    from canary_geometry import material, mesh
    from native_mesh_construction_r01 import cube, cylinder
    from native_route_world_r01 import clone_native_instance
    cfg = context['layout']['native_railway']; rows = []; grounding = []
    rail_x = float(cfg.get('rail_x_m', 0)); rail_z = float(cfg.get('railhead_z_m', .18))
    if cfg.get('tracks'):
        y0, y1 = cfg['track_y_range_m']
        bpy.context.view_layer.update()
        track_meshes = _mesh_descendants(bpy.data.objects['V02 rail prototype'])
        rail_z = max((o.matrix_world @ v.co).z for o in track_meshes for v in o.data.vertices)
        for index, y in enumerate(range(int(y0), int(y1) + 1, 10)):
            if index == 0:
                continue
            rows.append(clone_native_instance(scene, context, 'V02 rail prototype', 'V02 native rail segment %03d' % index,
                                             [rail_x, y, cfg.get('track_origin_z_m', 0)], 0, 1))
    if cfg.get('crossing'):
        asphalt = material('V02 crossing asphalt', (.11, .105, .095), roughness=.9)
        cube('V02 actual crossing road', (0, 0, .018), (440, 12, .035), asphalt)
        for yy in [-.08, .08]:
            cube('V02 crossing center stripe', (0, yy, .04), (440, .05, .004), material('V02 crossing yellow', (.78, .53, .04), roughness=.8))
        # Actual rail heads remain above the thin asphalt crossing approach.
        cube('V02 native crossing infill', (rail_x, 0, rail_z / 2), (3.2, 12, rail_z), asphalt)
    if cfg.get('train'):
        train = bpy.data.objects['V02 source EMD locomotive']
        grounding.append(_ground_actual_asset(scene, train.name, rail_z))
        coach = bpy.data.objects['V02 source passenger coach']
        grounding.append(_ground_actual_asset(scene, coach.name, rail_z))
        for index in range(1, cfg.get('coach_count', 4)):
            rows.append(clone_native_instance(scene, context, coach.name, 'V02 native passenger coach %02d' % index,
                                             [0, -22.4 - index * 27.4, 0], 0, 1))
        coord = bpy.data.objects.new('V02 EMD metric stripe coordinates', None); scene.collection.objects.link(coord)
        coord.matrix_world = Matrix.Identity(4)
        repaint = _repaint_emd(scene, train, coord)
    else:
        repaint = None
    if cfg.get('industrial_yard'):
        steel = material('V02 native pumpjack dark steel', (.025, .028, .03), metallic=.55, roughness=.52)
        for index, y in enumerate([55, 135]):
            x = rail_x - 35
            for side in [-1, 1]:
                leg = cube('V02 inferred pumpjack support', (x + side * 1.2, y, 2.1), (.25, .35, 4.6), steel)
                leg.rotation_euler.y = side * .18
            beam = cube('V02 native pumpjack walking beam', (x, y, 4.25), (7.5, .6, .55), steel)
            beam.rotation_euler.y = -.10 + .05 * math.sin((context['frame'] - 636) / 25 + index)
            cylinder('V02 native pumpjack counterweight', (x - 2.6, y, 2.0), .7, .35, steel, axis=(0, 1, 0))
            cube('V02 native pumpjack polished rod', (x + 3.2, y, 2.1), (.04, .04, 3.9), steel)
    bpy.context.view_layer.update()
    receipt = {'schema': 'V02_NATIVE_RAILWAY_PREPARATION_R01', 'frame': context['frame'], 'shot_id': context['shot']['id'],
               'licensed_native_instances': rows, 'actual_railhead_z_m': rail_z, 'actual_vehicle_grounding': grounding, 'emd_repaint': repaint,
               'source_images_in_scene': False, 'native_visual_pass': False, 'native_motion_pass': False, 'final_pass': False}
    scene['v02_native_railway_receipt_json'] = json.dumps(receipt, sort_keys=True)
    return receipt


def _rear_passenger(scene, context):
    import bpy
    from mathutils import Matrix, Vector
    import native_curve_geometry_r01 as native
    from native_vehicle_action_r01 import parent_preserving_world
    from car_references.video02.art.artwork_r01 import shape
    camera = scene.camera; root = bpy.data.objects['V02 native hero vehicle motion']
    center = root.matrix_world @ Vector((-.43, -.24, 1.20))
    depth = -(camera.matrix_world.inverted() @ center).z
    native.PALETTE = {'ink': '110C08', 'hair': '362012', 'hair_light': '4B2C19', 'skin': 'E9AC8E', 'hood': 'E12400', 'hood_shadow': '9F1900'}
    drawing = native.Drawing(scene, 'V02 source-visible rear passenger head', depth, context['frame']); drawing.unit = .00225
    rotation = camera.matrix_world.to_quaternion().to_matrix().to_4x4()
    drawing.root.matrix_world = Matrix.Translation(center) @ rotation
    rows = [shape('Rear red hood glimpse', 'M 230 527 Q 267 513 304 527 L 319 563 L 220 563 Z', 'hood', 1, 'hood', 1.4),
            shape('Observed back of passenger neck', 'M 253 512 L 282 511 L 285 531 L 265 542 L 249 529 Z', 'skin', 3, 'head', 1),
            shape('Rear passenger dark hair silhouette', 'M 232 476 L 233 438 L 249 424 L 283 424 L 304 443 L 303 483 L 293 510 L 270 520 L 247 508 Z', 'hair', 5, 'head', 2.1),
            shape('Rear passenger hair facet', 'M 234 443 L 249 429 L 259 431 L 253 484 L 240 494 Z', 'hair_light', 6, 'head')]
    for row in rows:
        before = len(drawing.layers)
        drawing.shape(row['name'], row['path'], row['color'], row['layer'], row['group'], (270, 480), outline=row['outline_width'])
        for obj in drawing.layers[before:]:
            obj['v02_native_actor_candidate'] = True
            if hasattr(obj, 'visible_transmission'): obj.visible_transmission = True
    parent_preserving_world(drawing.root, root)
    return {'role': 'passenger_red_hoodie', 'schema': 'V02_SOURCE_VISIBLE_REAR_PASSENGER_R01', 'frame': context['frame'],
            'source_sha256': context['request']['source_sha256'], 'drawing_id': 'S29_REAR_HEAD_AND_HOOD_NATIVE_R01',
            'artwork_sha256': hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
            'native_curve_objects': len(drawing.layers), 'source_images_in_scene': False,
            'partial_source_visibility': 'Back of hair and upper red hood only; no hidden face, hand or foot contact asserted',
            'native_seat_anchor': 'V02 passenger Recaro seat', 'native_visual_pass': False, 'native_motion_pass': False, 'final_pass': False}


def finish_railway(scene, context):
    import bpy
    from mathutils import Vector
    from native_vehicle_action_r01 import linear_keys
    from native_vehicle_scene_r01 import sample_pose
    cfg = context['layout']['native_railway']; frame = context['frame']
    if cfg.get('crossing') and bpy.data.objects.get('V02 native hero vehicle motion'):
        hero = bpy.data.objects['V02 native hero vehicle motion']
        vehicle = next(v for v in context['layout']['native_vehicle_scene']['vehicles'] if v['role'] == 'hero')
        rail_z = json.loads(scene['v02_native_railway_receipt_json'])['actual_railhead_z_m']
        for at in [frame - 1, frame, frame + 1]:
            loc, yaw = sample_pose(vehicle['pose_keys'], at)
            distance = abs(loc[0] - cfg.get('rail_x_m', 0))
            bump = max(0, 1 - distance / 3.2)
            hero.location.z = .035 + max(0, rail_z - .035) * bump
            hero.keyframe_insert(data_path='location', index=2, frame=at)
        linear_keys(hero); scene.frame_set(frame); bpy.context.view_layer.update()
    if cfg.get('camera_travel_keys'):
        camera = scene.camera; target_offset = Vector(cfg['camera_target_offset_m'])
        for at in [frame - 1, frame, frame + 1]:
            loc, yaw = sample_pose(cfg['camera_travel_keys'], at)
            camera.location = loc; camera.rotation_euler = target_offset.to_track_quat('-Z', 'Y').to_euler()
            camera.keyframe_insert(data_path='location', frame=at)
        linear_keys(camera); scene.frame_set(frame); bpy.context.view_layer.update()
    actors = [_rear_passenger(scene, context)] if context['shot']['id'] == 'V02_S29' else []
    if actors:
        receipt = {'schema': 'CAR_V02_COMPOSITE_ACTORS_R01', 'frame': frame, 'source_sha256': context['request']['source_sha256'],
                   'required_roles': context['shot']['roles'], 'constructed_roles': [a['role'] for a in actors], 'actors': actors,
                   'source_images_in_scene': False, 'native_visual_pass': False, 'native_motion_pass': False, 'final_pass': False}
        scene['v02_native_actor_receipt_json'] = json.dumps(receipt, sort_keys=True)
    if cfg.get('caption'):
        from native_cabin_text_r01 import build_cabin_text
        result = build_cabin_text(scene, context, {'id': 'S26_SOURCE_LOOKING_GOOD', 'dialogue_ja': 'いい感じ〜', 'dialogue_en': 'Looking good!'})
        scene['v02_native_railway_caption_json'] = json.dumps(result, sort_keys=True)
    scene['v02_scene_status'] = 'NATIVE_RAILWAY_AND_CROSSING_CANDIDATE_UNREVIEWED'
