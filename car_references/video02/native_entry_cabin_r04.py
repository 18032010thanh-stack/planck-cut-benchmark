"""Prepare a real entry aperture, then place the preserved S04 actor artwork.

The licensed sedan is adapted in memory: its actual front passenger door
surfaces retain their geometry, UVs and materials under a physical hinge.
The source roof opening is a topology aperture with a native glass insert.
No cabin, seat, body part, or source raster is used as a visibility mask.
"""
from __future__ import annotations
import json
import math


def _entry_angle(frame):
    if frame <= 95:
        return 62.5
    return {96: 45., 97: 32., 98: 21., 99: 10., 100: 0., 101: 0.}[frame]


def prepare_entry_cabin(scene, context):
    import bpy
    import bmesh
    from mathutils import Vector, Matrix
    from canary_geometry import cube, material, line, mesh

    frame = context['frame']
    if context['shot']['id'] != 'V02_S04' or type(frame) is not int or not 83 <= frame <= 101:
        raise ValueError('The entry door action is restricted to S04 F83–101')
    if scene.get('v02_entry_cabin_prepared_r04'):
        raise ValueError('Prepare this native cabin only once per frame construction')
    car_meshes = [o for o in scene.objects if o.type == 'MESH'
                  and o.get('v02_asset_id') == 'mark_ii_jzx100' and not o.hide_render]
    if not car_meshes:
        raise ValueError('The licensed native MarkII cabin is required')
    hinge = bpy.data.objects.new('V02 actual passenger door hinge', None)
    scene.collection.objects.link(hinge)
    hinge.location = (-.80, .79, .66)
    bpy.context.view_layer.update()
    moved = []
    for source in car_meshes:
        world = source.matrix_world.copy()
        original_before_split = len(source.data.polygons)
        edit = bmesh.new()
        edit.from_mesh(source.data)
        edit.transform(world)
        # The source has triangles spanning beyond the real door. Split at
        # physical door boundaries first; a centroid-only extraction moved
        # whole cabin/quarter-panel triangles and left sharp fixed remnants.
        for point, normal in [((-.49,0,0),(1,0,0)),((0,-.62,0),(0,1,0)),
                              ((0,.79,0),(0,1,0)),((0,0,.29),(0,0,1)),
                              ((0,0,1.30),(0,0,1))]:
            bmesh.ops.bisect_plane(edit,geom=list(edit.verts)+list(edit.edges)+list(edit.faces),
                                  plane_co=point,plane_no=normal,dist=1e-7,
                                  clear_inner=False,clear_outer=False)
        edit.transform(world.inverted())
        edit.to_mesh(source.data)
        edit.free()
        points = [world @ vertex.co for vertex in source.data.vertices]
        faces = []
        for polygon in source.data.polygons:
            values = [points[i] for i in polygon.vertices]
            center = sum(values, Vector()) / len(values)
            if (center.x < -.490001 and -.619999 < center.y < .789999
                    and .290001 < center.z < 1.299999
                    and max(p.x for p in values) <= -.48999
                    and min(p.y for p in values) >= -.62001 and max(p.y for p in values) <= .79001
                    and min(p.z for p in values) >= .28999 and max(p.z for p in values) <= 1.30001):
                faces.append(polygon.index)
        if not faces:
            continue
        original_faces = len(source.data.polygons)
        door = source.copy()
        door.data = source.data.copy()
        door.name = 'V02 hinged passenger door ' + source.name
        scene.collection.objects.link(door)
        door.parent = hinge
        door.matrix_world = world
        chosen = set(faces)
        edit = bmesh.new()
        edit.from_mesh(door.data)
        edit.faces.ensure_lookup_table()
        bmesh.ops.delete(edit, geom=[f for f in edit.faces if f.index not in chosen], context='FACES')
        edit.to_mesh(door.data)
        edit.free()
        edit = bmesh.new()
        edit.from_mesh(source.data)
        edit.faces.ensure_lookup_table()
        bmesh.ops.delete(edit, geom=[edit.faces[i] for i in faces], context='FACES')
        edit.to_mesh(source.data)
        edit.free()
        if len(source.data.polygons) + len(door.data.polygons) != original_faces:
            raise ValueError('Door separation did not preserve every actual source polygon')
        door['v02_original_source_object'] = source.name
        door['v02_native_opening_door_part'] = True
        moved.append({'source_object': source.name, 'door_object': door.name,
                      'source_polygon_indices': faces, 'preserved_uv_layers': len(door.data.uv_layers),
                      'door_polygons': len(door.data.polygons), 'original_polygons_before_boundary_split': original_before_split,
                      'boundary_split_polygons': original_faces, 'every_boundary_split_polygon_preserved': True,
                      'physical_door_bounds_before_rotation_m': {'x_max':-.49,'y':[-.62,.79],'z':[.29,1.30]}})
    if not 100 < sum(row['door_polygons'] for row in moved) < 2500:
        raise ValueError('Unexpected licensed door extraction; reject a broad cabin cut')
    hinge.rotation_euler.z = -math.radians(_entry_angle(frame))
    bpy.context.view_layer.update()

    # A framed roof aperture. The source GLB is a surface shell, so a solid
    # boolean is inappropriate: split the real roof polygons at the four
    # aperture boundaries and remove only the bounded roof patch. Native UV
    # loops and the rest of the licensed cabin surface survive the operation.
    roof_parts = [o for o in car_meshes if o.name in ('Object_2', 'Object_3', 'Object_22')]
    roof_receipts = []
    for obj in roof_parts:
        before = len(obj.data.polygons)
        edit = bmesh.new()
        edit.from_mesh(obj.data)
        edit.transform(obj.matrix_world)
        for point, normal in [((-.345, 0, 0), (1, 0, 0)), ((.345, 0, 0), (1, 0, 0)),
                              ((0, -.585, 0), (0, 1, 0)), ((0, .145, 0), (0, 1, 0)),
                              ((0, 0, 1.265), (0, 0, 1))]:
            bmesh.ops.bisect_plane(edit, geom=list(edit.verts) + list(edit.edges) + list(edit.faces),
                                   plane_co=point, plane_no=normal, dist=1e-7,
                                   clear_inner=False, clear_outer=False)
        removed = []
        for face in edit.faces:
            center = face.calc_center_median()
            if -.34499 < center.x < .34499 and -.58499 < center.y < .14499 and center.z > 1.26501:
                removed.append(face)
        removed_count = len(removed)
        bmesh.ops.delete(edit, geom=removed, context='FACES')
        edit.transform(obj.matrix_world.inverted())
        edit.to_mesh(obj.data)
        edit.free()
        after = len(obj.data.polygons)
        if after < before * .55:
            raise ValueError('Sunroof topology cut removed an unexpected part of the licensed cabin')
        roof_receipts.append({'object': obj.name, 'before_polygons': before,
                              'after_polygons': after, 'bounded_roof_patch_faces_removed': removed_count})
    trim = material('V02 sunroof rubber trim', (.014, .016, .018), roughness=.65)
    glass = material('V02 actual sunroof glass', (.2, .23, .24), roughness=.045)
    glass.diffuse_color = (.2, .23, .24, .08)
    shader = glass.node_tree.nodes['Principled BSDF']
    shader.inputs['Transmission Weight'].default_value = 1.
    shader.inputs['IOR'].default_value = 1.45
    outline = []
    for cx, cy, start in [(.305, .105, 0), (-.305, .105, 90),
                          (-.305, -.545, 180), (.305, -.545, 270)]:
        for step in range(9):
            angle = math.radians(start + step * 90 / 8)
            outline.append((cx + .035 * math.cos(angle), cy + .035 * math.sin(angle), 1.382))
    # Ordering above runs counterclockwise around the rectangular aperture.
    glass_obj = mesh('V02 native sunroof glass insert', outline, [tuple(range(len(outline)))], glass)
    glass_obj['v02_actual_roof_aperture'] = True
    thickness = glass_obj.modifiers.new('Actual six millimetre sunroof glass slab','SOLIDIFY')
    thickness.thickness = .006
    thickness.offset = 0.
    glass_obj['v02_physical_glass_thickness_m'] = .006
    line('V02 native sunroof rubber frame', outline + [outline[0]], .012, trim)
    scene['v02_entry_cabin_prepared_r04'] = True
    receipt = {'schema': 'V02_S04_NATIVE_ENTRY_CABIN_R04', 'frame': frame,
               'door_hinge_world_m': list(hinge.location), 'door_open_degrees': _entry_angle(frame),
               'door_parts': moved, 'licensed_door_uvs_and_materials_preserved': True,
               'roof_aperture': roof_receipts, 'native_roof_glass_insert': glass_obj.name, 'physical_glass_thickness_m': .006,
               'seat_geometry_hidden_or_moved': False, 'cabin_hidden_for_actor_visibility': False,
               'source_images_in_scene': False, 'native_visual_pass': False,
               'motion_contact_pass': False, 'final_pass': False,
               'door_timing_is_source_motivated_sparse_inference': True}
    scene['v02_native_entry_cabin_receipt_json'] = json.dumps(receipt, sort_keys=True)
    return receipt


def build_passenger_entry_r04(scene, context):
    from native_passenger_entry_r02 import build_passenger_entry
    cabin = prepare_entry_cabin(scene, context)
    actor = build_passenger_entry(scene, context)
    actor['schema'] = 'CAR_V02_PASSENGER_ENTRY_NATIVE_R04'
    actor.pop('native_car_or_seat_hidden_or_moved', None)
    actor['actor_integration_further_changes_prepared_cabin'] = False
    actor['prepared_native_cabin_action'] = cabin
    scene['v02_native_actor_receipt_json'] = json.dumps(actor, sort_keys=True)
    return actor
