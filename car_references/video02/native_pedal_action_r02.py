"""S06 release / rev / press action using recovered, independent native art.

The source supplies three editable shoe masters and their held exposures.
The pedal is real cabin geometry; its position and hinge angle are a bounded
footwell inference. Ray witnesses are reported separately from visual contact
acceptance. No hidden ankle, heel-floor contact, or source raster is invented.
"""
from __future__ import annotations
import hashlib
import json
import math


def _interpolate(frame, keys):
    if frame <= keys[0][0]:
        return keys[0][1]
    for (fa, va), (fb, vb) in zip(keys, keys[1:]):
        if frame <= fb:
            return va + (vb - va) * ((frame - fa) / (fb - fa))
    return keys[-1][1]


def build_pedal_action(scene, context):
    import bpy
    from mathutils import Vector, Matrix
    from bpy_extras.object_utils import world_to_camera_view
    from car_references.video02.art.v02_driver_pedal_r01 import get_pose_spec
    import native_curve_geometry_r01 as native
    from canary_geometry import _in_plane, line, cylinder, material

    frame = context['frame']
    if context['shot']['id'] != 'V02_S06' or type(frame) is not int or not 127 <= frame <= 149:
        raise ValueError('Native pedal action is restricted to S06 F127–149')
    spec = get_pose_spec('V02_S06', frame)
    if spec['paths_and_markers_already_placed_once'] is not True:
        raise ValueError('Expected the frozen, once-placed source shoe artwork')
    if (scene.view_settings.view_transform, scene.view_settings.look,
            scene.view_settings.exposure, scene.view_settings.gamma) != ('Standard', 'None', 0., 1.):
        raise ValueError('Native shoe colors require Standard / None / 0 / 1')
    camera = scene.camera
    bpy.context.view_layer.update()
    corners = camera.data.view_frame(scene=scene)
    xmin, xmax = min(p.x / -p.z for p in corners), max(p.x / -p.z for p in corners)
    ymin, ymax = min(p.y / -p.z for p in corners), max(p.y / -p.z for p in corners)
    origin = camera.matrix_world.translation.copy()

    def local(canvas, depth):
        return Vector(((xmin + (xmax - xmin) * canvas[0] / 540) * depth,
                       (ymin + (ymax - ymin) * (1 - canvas[1] / 960)) * depth, -depth))

    # Source intent: stationary speedometer; tachometer rises with the first
    # press, returns as the foot releases, then starts another rise. These are
    # sparse observed action keys, not an alleged recovered engine simulation.
    speed_angle = 225.
    tach_angle = _interpolate(frame, [(127, 142.), (130, 91.), (133, 53.),
                                     (138, 2.), (141, 32.), (144, 83.),
                                     (146, 111.), (148, 108.), (149, 91.)])
    needles = [o for o in scene.objects if o.name.startswith('V02 native needle')]
    if len(needles) != 2:
        raise ValueError('The existing native analog cluster must contain exactly two needles')
    needles.sort(key=lambda o: sum(p.co.x for p in o.data.splines[0].points) / 2)
    needle_receipts = []
    for obj, dx, angle_deg in zip(needles, [-.16, .12], [speed_angle, tach_angle]):
        center = _in_plane((.36, .698, 1.015), dx, 0)
        angle = math.radians(angle_deg)
        points = [_in_plane(center, 0, 0, .013),
                  _in_plane(center, .069 * math.cos(angle), .069 * math.sin(angle), .013)]
        for point, value in zip(obj.data.splines[0].points, points):
            point.co = (*value, 1.)
        needle_receipts.append({'object': obj.name, 'angle_degrees': angle_deg,
                                'native_curve_points': [list(v) for v in points]})

    pedals = [o for o in scene.objects if o.name.startswith('V02 pedal') and o.type == 'MESH']
    if len(pedals) != 3:
        raise ValueError('Expected the three existing, actual native cabin pedal meshes')
    accelerator = max(pedals, key=lambda o: o.location.x)
    old_center = list(accelerator.location)
    # The generic cabin was composed for the driver portrait. Its accelerator
    # is registered once to this close footwell view, retaining a proper solid
    # rubber face and physical hinge. The two other native pedals remain.
    hinge = Vector((.565, .762, .431))
    hinge_angle = -25. if spec['reference_frame'] == 127 else -13.
    rotation = Matrix.Rotation(math.radians(hinge_angle), 4, 'X')
    center = hinge + rotation.to_3x3() @ Vector((0., -.016, -.095))
    accelerator.location = center
    accelerator.rotation_euler = (math.radians(hinge_angle), 0., 0.)
    # The candidate face is 13.5 cm by 19 cm, not an invisible collision plane.
    # Explicit local scale avoids Blender.dimensions using a stale rotated
    # world bounding box when building different held exposures.
    accelerator.scale = (.135 / .067, 1., .19 / .12)
    accelerator['v02_actual_pedal_surface'] = True
    accelerator['v02_registration_inferred_from_visible_forefoot'] = True
    steel = material('V02 pedal hinge steel', (.08, .09, .10), metallic=.65, roughness=.45)
    hinge_mesh = cylinder('V02 accelerator hinge', hinge, .011, .126, steel, axis=(1, 0, 0), vertices=24)
    hinge_arm = line('V02 accelerator hinge arm', [hinge, center], .008, steel)
    bpy.context.view_layer.update()

    def ray_hit(canvas):
        ray = (camera.matrix_world.to_3x3() @ local(canvas, 1.)).normalized()
        evaluated = accelerator.evaluated_get(bpy.context.evaluated_depsgraph_get())
        inv = evaluated.matrix_world.inverted()
        hit, p, normal, face = evaluated.ray_cast(inv @ origin, (inv.to_3x3() @ ray).normalized())
        if not hit:
            return None
        world = evaluated.matrix_world @ p
        return {'object': accelerator.name, 'polygon': int(face), 'world_m': list(world),
                'camera_depth_m': -(camera.matrix_world.inverted() @ world).z,
                'actual_native_mesh': True}

    contacts, unresolved = [], []
    for label, canvas in spec['contact_landmarks_canvas'].items():
        hit = ray_hit(canvas)
        if hit:
            contacts.append({'landmark': label, 'canvas': canvas, **hit})
        else:
            unresolved.append({'landmark': label, 'canvas': canvas,
                               'reason': 'Ray misses the registered physical accelerator; review required'})
    depth = min((r['camera_depth_m'] for r in contacts), default=1.01) - .0015
    if not .65 < depth < 1.6:
        raise ValueError('Shoe support is outside the native right-hand footwell')
    native.PALETTE = dict(spec['palette'])
    drawing = native.Drawing(scene, 'V02 pedal shoe', depth, frame)
    drawing.unit = (ymax - ymin) * depth / 960
    drawing.root.matrix_world = camera.matrix_world @ Matrix.Translation(
        Vector(((xmin + xmax) * depth / 2, (ymin + ymax) * depth / 2, -depth)))
    drawing.root['source_video_sha256'] = spec['source_sha256']
    rows = spec['factory']()
    for row in rows:
        before = len(drawing.layers)
        drawing.shape(row['name'], row['path'], row['color'], row['layer'], row['group'],
                      spec['body_pivot'], outline=row['outline_width'], stroke=row['stroke'])
        for obj in drawing.layers[before:]:
            obj.location.z = row['layer'] * .00001 + (.000002 if obj['shape_role'] == 'ink stroke' else 0.)
            obj['v02_actor_part'] = row['group']
            obj['v02_native_actor_candidate'] = True
    # Resolve the actual visible sole/floor intersection without changing
    # source projection or hiding the native floor. A similarity about the
    # camera moves the complete pedal + shoe assembly together. Its amount is
    # derived from the actual evaluated native sole, never a guessed offset.
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    visible_points = []
    for obj in drawing.layers:
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            for vertex in mesh.vertices:
                world = evaluated.matrix_world @ vertex.co
                uv = world_to_camera_view(scene, camera, world)
                if 0 <= uv.x <= 1 and 0 <= uv.y <= 1 and uv.z > 0:
                    visible_points.append(world)
        finally:
            evaluated.to_mesh_clear()
    if not visible_points:
        raise ValueError('No actual native sole/foot geometry inside this source crop')
    lowest = min(visible_points, key=lambda p:p.z)
    floor_z = .299
    target_z = floor_z + .0015
    ratio = min(1., (origin.z-target_z)/(origin.z-lowest.z))
    if not .75 <= ratio <= 1.:
        raise ValueError('Bounded pedal contact registration exceeded its physical inference range')
    similarity = Matrix.Translation(origin) @ Matrix.Scale(ratio,4) @ Matrix.Translation(-origin)
    for obj in [accelerator, hinge_mesh, hinge_arm, drawing.root]:
        obj.matrix_world = similarity @ obj.matrix_world
    center = similarity @ center
    hinge = similarity @ hinge
    depth *= ratio
    bpy.context.view_layer.update()
    contacts, unresolved = [], []
    for label, canvas in spec['contact_landmarks_canvas'].items():
        hit = ray_hit(canvas)
        if not hit:
            raise ValueError('Actual forefoot lost physical accelerator contact after floor clearance: '+label)
        contacts.append({'landmark':label,'canvas':canvas,**hit})
    clearance = {'repair':'CAMERA_SIMILARITY_OF_COMPLETE_NATIVE_PEDAL_AND_SHOE',
                 'scale_about_actual_camera':ratio,'native_floor_z_m':floor_z,
                 'lowest_visible_native_sole_before_m':list(lowest),
                 'lowest_visible_native_sole_after_m':list(similarity@lowest),
                 'minimum_floor_clearance_m':(similarity@lowest).z-floor_z,
                 'native_floor_hidden_or_reshaped':False,
                 'source_2d_projection_changed':False,
                 'full_physical_heel_support_claimed':False}
    receipt = {'schema': 'V02_S06_NATIVE_PEDAL_ACTION_R02', 'frame': frame,
               'source_sha256': spec['source_sha256'], 'drawing_id': spec['drawing_id'],
               'reference_master_frame': spec['reference_frame'],
               'artwork_sha256': hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
               'native_curve_objects': len(drawing.layers), 'native_shoe_depth_m': depth,
               'gauge_action': needle_receipts, 'actual_accelerator': accelerator.name,
               'accelerator_old_center_m': old_center, 'accelerator_center_m': list(center),
               'accelerator_hinge_m': list(hinge), 'hinge_angle_degrees': hinge_angle,
               'visible_sole_floor_clearance_registration': clearance,
               'native_surface_contacts': contacts, 'unresolved_surface_contacts': unresolved,
               'source_projection_preserved': True, 'source_art_paths_changed': False,
               'native_dashboard_or_wheel_hidden': False, 'source_images_in_scene': False,
               'physical_support_is_layered_inference': True, 'full_hidden_anatomy_claimed': False,
               'heel_floor_contact_claimed': False, 'native_contact_pass': False,
               'native_visual_pass': False, 'native_motion_pass': False, 'final_pass': False,
               'remaining_gate': 'Native image, pedal occlusion, and full23frame rev/press motion review'}
    scene['v02_native_pedal_receipt_json'] = json.dumps(receipt, sort_keys=True)
    scene['v02_native_actor_receipt_json'] = json.dumps(receipt, sort_keys=True)
    return receipt
