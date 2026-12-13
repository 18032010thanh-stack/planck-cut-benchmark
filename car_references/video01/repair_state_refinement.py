"""S12 stripped wheel well and unloaded brake assembly; native GitHub build.

F234/236/238 show a low, stationary rotor while the detached wheel moves in
front; F240-246 progressively occlude it. The broad light vertical structure
is a formed inner body panel, not a large shock absorber. Its exact hidden
construction is inferred. The licensed source already supplies a wheel-well
shell, coil/shock, rotor and caliper; retain/adapt those in this state only.

No camera, exterior panel position, detached tire/rim or wheel path is changed.
This is a candidate requiring actual F234/F236/F242 image and motion checks.
"""

import hashlib
import json
import math
import struct
from pathlib import Path


SOURCE_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
PARTS = {
    'body': 'Object_12/door_4/GLTF_SceneRootNode/root/Sketchfab_model',
    'lining': 'Object_10/internals-wheel-bg_3/GLTF_SceneRootNode/root/Sketchfab_model',
    'shock': 'Object_93/shock-absorber_46/GLTF_SceneRootNode/root/Sketchfab_model',
    'caliper': 'Object_116/Brake Caliper.001_57/Empty.001_63/GLTF_SceneRootNode/root/Sketchfab_model',
}
# F234 native observation (524,1084), with C's unchanged camera and actual
# near disc plane X=-.755. Depth is source-geometry constrained, not recovered
# uniquely from an image. +/-4px gives approximately +/-6mm in Y/Z.
ROTOR_FRONT_CENTER = (-.755, -1.603838614, .145458416)
ROTOR_RADIUS = .108
HUB_RADIUS = .037
SOURCE_FRAMES = (234, 236, 238, 240, 242, 244, 246)
SCHEMA = 'V01_S12_REPAIR_STATE_REFINEMENT_V1'


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _geometry_hash(obj):
    blob = bytearray()
    for vertex in obj.data.vertices:
        blob.extend(struct.pack('<3f', *vertex.co))
    for polygon in obj.data.polygons:
        blob.extend(struct.pack('<I', len(polygon.vertices)))
        blob.extend(struct.pack('<'+'I'*len(polygon.vertices), *polygon.vertices))
    return _sha(blob)


def _matrix_values(obj):
    return tuple(float(v) for row in obj.matrix_world for v in row)


def _source_name(material):
    return material.get('v01_source_material', material.name)


def _one_source(vehicle, role):
    matches = [obj for obj in vehicle['objects'] if obj.type == 'MESH'
               and obj.get('sourcePart') == PARTS[role]]
    if role == 'body':
        # Derived headliner copies retain the original sourcePart extras.
        matches = [obj for obj in matches if any(mat and
                   _source_name(mat) == 'Car_Paint_-_All_Colors'
                   for mat in obj.data.materials)]
    if len(matches) != 1:
        raise RuntimeError('S12 requires one actual source '+role+': '+
                           repr([obj.name for obj in matches]))
    return matches[0]


def _material(name, base, metallic, roughness, root=None, worn=False):
    import bpy
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*base, 1.)
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Coat Weight'].default_value = 0.
    material.diffuse_color = (*base, 1.)
    material['derivation'] = 'Authored S12 worn metal; no image or reference texture'
    if worn:
        nodes, links = material.node_tree.nodes, material.node_tree.links
        coordinates = nodes.new('ShaderNodeTexCoord')
        coordinates.object = root
        broad = nodes.new('ShaderNodeTexNoise')
        broad.inputs['Scale'].default_value = 7.
        broad.inputs['Detail'].default_value = 2.
        broad.inputs['Roughness'].default_value = .65
        links.new(coordinates.outputs['Object'], broad.inputs['Vector'])
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = .24
        ramp.color_ramp.elements[0].color = (*(value*.36 for value in base), 1.)
        ramp.color_ramp.elements[1].position = .72
        ramp.color_ramp.elements[1].color = (*base, 1.)
        links.new(broad.outputs['Fac'], ramp.inputs['Fac'])
        links.new(ramp.outputs['Color'], shader.inputs['Base Color'])
        fine = nodes.new('ShaderNodeTexNoise')
        fine.inputs['Scale'].default_value = 145.
        fine.inputs['Detail'].default_value = 2.
        links.new(coordinates.outputs['Object'], fine.inputs['Vector'])
        bump = nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .20
        bump.inputs['Distance'].default_value = .00065
        links.new(fine.outputs['Fac'], bump.inputs['Height'])
        links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    return material


def _assign_faces(obj, faces, material):
    slot = len(obj.data.materials)
    obj.data.materials.append(material)
    for index in faces:
        obj.data.polygons[index].material_index = slot


def _car_points(obj, root):
    matrix = root.matrix_world.inverted() @ obj.matrix_world
    return matrix, [matrix @ vertex.co for vertex in obj.data.vertices]


def _recompute_selected_normals(obj, selected_faces):
    import numpy as np
    from .vehicle import _connected_crease_corner_normals
    mesh = obj.data
    mesh.update()
    before = np.array([value.vector[:] for value in mesh.corner_normals])
    targets = before.copy()
    faces = [mesh.polygons[index] for index in selected_faces]
    ids = sorted({index for face in faces for index in face.vertices})
    inverse = {index: number for number, index in enumerate(ids)}
    local_faces = [tuple(inverse[index] for index in face.vertices) for face in faces]
    values, proof = _connected_crease_corner_normals(
        [tuple(mesh.vertices[index].co) for index in ids], local_faces, 35.)
    selected_loops = set()
    for face, normals in zip(faces, values):
        for loop, normal in zip(face.loop_indices, normals):
            targets[loop] = normal
            selected_loops.add(loop)
    rest = sorted(set(range(len(mesh.loops))) - selected_loops)
    mesh.normals_split_custom_set(targets.tolist())
    mesh.update()
    after = np.array([value.vector[:] for value in mesh.corner_normals])
    error = float(np.max(np.linalg.norm(after[rest]-before[rest], axis=1))) if rest else 0.
    if error > .001:
        raise RuntimeError('S12 normal encoding changed another suspension component')
    proof['unselected_native_normal_max_vector_error'] = error
    return proof


def _refine_fixed_brake(rotor, caliper, root, metal, dark):
    """Adapt only the already-separated fixed rotor/hub, not the rolling wheel."""
    import numpy as np
    from mathutils import Vector
    mesh = rotor.data
    if (len(mesh.vertices), len(mesh.polygons)) != (2209, 2395):
        raise RuntimeError('S12 retained passenger brake topology differs from source')
    matrix, points = _car_points(rotor, root)
    inverse = matrix.inverted()
    slots = {index: _source_name(material) for index, material in enumerate(mesh.materials)
             if material}
    disc_faces = [poly for poly in mesh.polygons if slots[poly.material_index] == 'Brake_Disc']
    hub_faces = [poly for poly in mesh.polygons if slots[poly.material_index] == 'Brake_Hub']
    disc_ids = {index for face in disc_faces for index in face.vertices}
    hub_ids = {index for face in hub_faces for index in face.vertices}
    if len(disc_faces) != 874 or len(hub_faces) != 431 or disc_ids & hub_ids:
        raise RuntimeError('S12 brake material islands differ from licensed source')
    centre = Vector((min(points[i].x for i in disc_ids),
                     (min(points[i].y for i in disc_ids)+max(points[i].y for i in disc_ids))/2,
                     (min(points[i].z for i in disc_ids)+max(points[i].z for i in disc_ids))/2))
    radius = max(math.hypot(points[i].y-centre.y, points[i].z-centre.z) for i in disc_ids)
    hub_radius = max(math.hypot(points[i].y-centre.y, points[i].z-centre.z) for i in hub_ids)
    hub_x = (min(points[i].x for i in hub_ids), max(points[i].x for i in hub_ids))
    target = Vector(ROTOR_FRONT_CENTER)
    before = _geometry_hash(rotor)
    for index, point in enumerate(points):
        scale = HUB_RADIUS/hub_radius if index in hub_ids else ROTOR_RADIUS/radius
        q = target + Vector((point.x-centre.x, (point.y-centre.y)*scale,
                             (point.z-centre.z)*scale))
        if index in hub_ids:
            q.x = target.x-.008 + (point.x-hub_x[0])/(hub_x[1]-hub_x[0])*.007
        mesh.vertices[index].co = inverse @ q
    mesh.update()
    _assign_faces(rotor, [poly.index for poly in mesh.polygons
                         if poly.index not in {face.index for face in hub_faces}], metal)
    _assign_faces(rotor, [face.index for face in hub_faces], dark)
    rotor_normals = _recompute_selected_normals(rotor, list(range(len(mesh.polygons))))
    caliper_matrix, caliper_points = _car_points(caliper, root)
    caliper_inverse = caliper_matrix.inverted()
    if (len(caliper.data.vertices), len(caliper.data.polygons)) != (443, 786):
        raise RuntimeError('S12 near caliper is not the locked source component')
    caliper_before = _geometry_hash(caliper)
    scale = ROTOR_RADIUS/radius
    for vertex, point in zip(caliper.data.vertices, caliper_points):
        q = target + Vector(((point.x-centre.x)*scale,
                             (point.y-centre.y)*scale, (point.z-centre.z)*scale))
        vertex.co = caliper_inverse @ q
    caliper.data.update()
    _assign_faces(caliper, list(range(len(caliper.data.polygons))), metal)
    caliper_normals = _recompute_selected_normals(caliper, list(range(len(caliper.data.polygons))))
    after_points = np.array([tuple(matrix @ vertex.co) for vertex in mesh.vertices])
    if float(after_points[:, 2].min()) < .015:
        raise RuntimeError('S12 fixed brake assembly intersects the garage floor')
    return {'source_rotor_front_center_car_m': list(centre),
            'candidate_rotor_front_center_car_m': list(target),
            'source_rotor_radius_m': radius, 'candidate_rotor_radius_m': ROTOR_RADIUS,
            'source_hub_radius_m': hub_radius, 'candidate_hub_radius_m': HUB_RADIUS,
            'candidate_hub_axial_thickness_m': .007,
            'rotor_geometry_sha256_before': before, 'rotor_geometry_sha256_after': _geometry_hash(rotor),
            'caliper_geometry_sha256_before': caliper_before,
            'caliper_geometry_sha256_after': _geometry_hash(caliper),
            'rotor_normals': rotor_normals, 'caliper_normals': caliper_normals,
            'fixed_brake_bounds_car_m': [after_points.min(0).tolist(), after_points.max(0).tolist()],
            'source_faces_retained': True, 'topology_unchanged': True,
            'depth_fit_status': 'Source disc plane retained; source image Y/Z fitted, approximately6mm uncertainty'}


def _refine_lining(lining, root, material):
    matrix, points = _car_points(lining, root)
    mesh = lining.data
    if (len(mesh.vertices), len(mesh.polygons)) != (384, 483):
        raise RuntimeError('S12 original wheel-well shell topology differs')
    adjacent = [set() for _ in points]
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacent[a].add(b)
        adjacent[b].add(a)
    visited, selected = set(), set()
    for first in range(len(points)):
        if first in visited:
            continue
        stack, component = [first], []
        visited.add(first)
        while stack:
            index = stack.pop()
            component.append(index)
            for other in adjacent[index]:
                if other not in visited:
                    visited.add(other)
                    stack.append(other)
        if all(-.86 < points[i].x < -.48 and -1.89 < points[i].y < -1.04
               and .14 < points[i].z < .73 for i in component):
            selected.update(component)
    faces = [poly.index for poly in mesh.polygons if set(poly.vertices) <= selected]
    if (len(selected), len(faces)) != (43, 21):
        raise RuntimeError('S12 front passenger wheel-well isolation differs from source')
    before = _geometry_hash(lining)
    _assign_faces(lining, faces, material)
    if before != _geometry_hash(lining):
        raise RuntimeError('S12 lining recolour changed original geometry')
    return {'selected_vertices': len(selected), 'selected_faces': len(faces),
            'source_geometry_sha256_unchanged': before,
            'other_wheel_well_material_assignments_unchanged': True}


def _refine_source_shock(shock, root, material):
    """Keep the licensed near shock, extended below its fixed upper mounting."""
    import numpy as np
    matrix, points = _car_points(shock, root)
    inverse = matrix.inverted()
    mesh = shock.data
    if (len(mesh.vertices), len(mesh.polygons)) != (4744, 6784):
        raise RuntimeError('S12 source shock topology differs')
    selected = {i for i, p in enumerate(points) if p.x < -.4 and p.y < -1.}
    faces = [poly.index for poly in mesh.polygons if set(poly.vertices) <= selected]
    if (len(selected), len(faces)) != (1186, 1696):
        raise RuntimeError('S12 passenger-front shock isolation differs')
    if any(set(poly.vertices) & selected and not set(poly.vertices) <= selected for poly in mesh.polygons):
        raise RuntimeError('S12 shock selection crosses a connected source component')
    untouched = [i for i in range(len(points)) if i not in selected]
    outside_before = [tuple(mesh.vertices[i].co) for i in untouched]
    low = min(points[i].z for i in selected)
    high = max(points[i].z for i in selected)
    centre_y = (min(points[i].y for i in selected)+max(points[i].y for i in selected))/2
    scale = (high-ROTOR_FRONT_CENTER[2])/(high-low)
    before = _geometry_hash(shock)
    for i in selected:
        q = points[i].copy()
        q.y += ROTOR_FRONT_CENTER[1]+.015-centre_y
        q.z = high+(q.z-high)*scale
        mesh.vertices[i].co = inverse @ q
    mesh.update()
    if outside_before != [tuple(mesh.vertices[i].co) for i in untouched]:
        raise RuntimeError('S12 extension changed another source shock')
    _assign_faces(shock, faces, material)
    normals = _recompute_selected_normals(shock, faces)
    final = np.array([tuple(matrix @ mesh.vertices[i].co) for i in selected])
    return {'selected_vertices': len(selected), 'selected_faces': len(faces),
            'source_upper_z_unchanged': high, 'extension_scale_z': scale,
            'other_three_shocks_positions_unchanged': True,
            'before_sha256': before, 'after_sha256': _geometry_hash(shock),
            'selected_bounds_car_m': [final.min(0).tolist(), final.max(0).tolist()],
            'normal_proof': normals}


def _add_visible_structure(root, worn, brake_metal, dark):
    import bpy
    from mathutils import Vector
    objects = []

    def finish(obj, name, material):
        obj.name = name
        obj.parent = root
        obj.matrix_parent_inverse.identity()
        obj.data.materials.append(material)
        obj['reference_frames'] = list(SOURCE_FRAMES)
        obj['derivation'] = 'Authored visible S12 formed inner panel / low suspension connection; fixed car coordinates'
        obj['status'] = 'CANDIDATE_PENDING_NATIVE_F234_F236_F242'
        objects.append(obj)
        return obj

    def box(name, center, size, material, bevel=.008):
        bpy.ops.mesh.primitive_cube_add(size=1.)
        obj = bpy.context.object
        obj.location = center
        # Bake dimensions into vertices; no shared source mesh is touched.
        for vertex in obj.data.vertices:
            vertex.co.x *= size[0]
            vertex.co.y *= size[1]
            vertex.co.z *= size[2]
        finish(obj, name, material)
        edge = obj.modifiers.new('Small formed edge', 'BEVEL')
        edge.width = bevel
        edge.segments = 2
        return obj

    def tube(name, points, radius, material):
        curve = bpy.data.curves.new(name+' geometry', 'CURVE')
        curve.dimensions = '3D'
        curve.resolution_u = 1
        curve.bevel_depth = radius
        curve.bevel_resolution = 2
        curve.use_fill_caps = True
        spline = curve.splines.new('POLY')
        spline.points.add(len(points)-1)
        for target, point in zip(spline.points, points):
            target.co = (*point, 1.)
        obj = bpy.data.objects.new(name, curve)
        bpy.context.scene.collection.objects.link(obj)
        return finish(obj, name, material)

    # A closed thin formed channel occupies a real position inside the source
    # arch. Its broad web shields the inboard coil just as the reference's
    # stamped housing does; it is not a camera-facing texture/card.
    profile = [(-.495, -.115), (-.495, -.085), (-.558, -.050),
               (-.595, -.030), (-.595, .030), (-.558, .050),
               (-.495, .085), (-.495, .115)]
    outline = profile+[(x+.003, y) for x, y in reversed(profile)]
    signed_area = sum(a[0]*b[1]-b[0]*a[1]
                      for a, b in zip(outline, outline[1:]+outline[:1]))
    if signed_area < 0:
        outline.reverse()
    verts = [(x, -1.57+y, z) for z in (.235, .710) for x, y in outline]
    n = len(outline)
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces += [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
    mesh = bpy.data.meshes.new('V01_S12_FORMED_INNER_TOWER_GEOMETRY')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new('V01_S12_FORMED_INNER_TOWER', mesh)
    bpy.context.scene.collection.objects.link(obj)
    finish(obj, obj.name, worn)
    box('V01_S12_INNER_CROSS_MEMBER', (-.535, -1.51, .365), (.08, .79, .10), worn, .012)
    hx, hy, hz = ROTOR_FRONT_CENTER
    # The source Brake_Disc is annular: after scaling its inner radius is
    # .0712m. A small flat brake hat joins the adapted hub to that actual ring;
    # shrinking the oversized dome alone would leave an impossible open gap.
    count = 64
    hat_vertices = [(hx+depth, hy+radius*math.cos(2*math.pi*i/count),
                     hz+radius*math.sin(2*math.pi*i/count))
                    for depth in (0., .009) for radius in (.031, .080)
                    for i in range(count)]
    hat_faces = []
    for i in range(count):
        nxt = (i+1)%count
        hat_faces.extend([(i, nxt, count+nxt, count+i),
                          (2*count+i, 3*count+i, 3*count+nxt, 2*count+nxt),
                          (count+i, count+nxt, 3*count+nxt, 3*count+i),
                          (i, 2*count+i, 2*count+nxt, nxt)])
    hat_mesh = bpy.data.meshes.new('V01_S12_FLAT_BRAKE_HAT_GEOMETRY')
    hat_mesh.from_pydata(hat_vertices, [], hat_faces)
    hat_mesh.update()
    hat = bpy.data.objects.new('V01_S12_FLAT_BRAKE_HAT', hat_mesh)
    bpy.context.scene.collection.objects.link(hat)
    finish(hat, hat.name, brake_metal)
    hat['attachment'] = 'Flat native hub flange overlaps source disc inner edge by approximately9mm'
    for i in range(5):
        angle = 2*math.pi*i/5+.21
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.0045, depth=.003)
        seat = bpy.context.object
        seat.location = (hx+.0015, hy+.055*math.cos(angle), hz+.055*math.sin(angle))
        seat.rotation_euler.y = math.pi/2
        finish(seat, 'V01_S12_DARK_LUG_RECESS_%02d'%i, dark)
    tube('V01_S12_LOW_UPRIGHT', [(-.66, hy+.005, .205), (-.66, hy+.005, .410)], .019, dark)
    tube('V01_S12_VISIBLE_REAR_FORK', [(-.66, hy+.12, .390), (-.66, hy+.12, .348),
          (-.67, hy+.02, .285)], .009, dark)
    tube('V01_S12_VISIBLE_FRONT_FORK', [(-.66, hy-.12, .425), (-.66, hy-.12, .355),
          (-.67, hy-.015, .285)], .009, dark)
    box('V01_S12_LOW_KNUCKLE_CONNECTION', (-.674, hy, .205), (.065, .075, .09), dark, .009)
    tube('V01_S12_REAR_LOWER_LINK', [(-.55, hy+.43, .195), (-.66, hy+.03, .205)], .009, dark)
    tube('V01_S12_FRONT_LOWER_LINK', [(-.52, hy-.28, .235), (-.66, hy-.02, .205)], .009, dark)
    return objects


def refine_repair_state(vehicle):
    """Apply once after build_vehicle; may precede/follow S12 wheel motion.

    Return {'anchors': ..., 'diagnostics': ...}. Other vehicle states are exact
    no-ops. The caller must merge the repair-hub anchor into interaction data.
    """
    import bpy
    root = vehicle['root']
    if root.get('vehicle_state') != 'repair':
        return {'anchors': {}, 'diagnostics': {'schema': SCHEMA, 'status': 'SKIPPED_NON_REPAIR'}}
    if vehicle.get('source_sha256') != SOURCE_SHA256:
        raise RuntimeError('S12 refinement requires the locked licensed E46')
    if vehicle['detached_wheel'] is None:
        raise RuntimeError('S12 refinement requires the actual removed wheel')
    if 'repair_state_refinement' in vehicle['diagnostics']:
        raise RuntimeError('Rebuild before applying S12 repair-state refinement twice')
    bpy.context.view_layer.update()
    wheel = vehicle['detached_wheel']
    wheel_before = (_geometry_hash(wheel), _matrix_values(wheel),
                    tuple(material.name for material in wheel.data.materials if material))
    camera = bpy.context.scene.camera
    camera_before = (_matrix_values(camera), camera.data.lens, camera.data.shift_y) if camera else None
    parts = {role: _one_source(vehicle, role) for role in PARTS}
    rotor = vehicle['wheels']['front_right']['spin']
    if not rotor.get('repair_tire_and_rim_removed'):
        raise RuntimeError('S12 helper cannot alter an intact tire/wheel')
    preserved_body = _geometry_hash(parts['body'])
    other_wheels = {name: _geometry_hash(value['spin']) for name, value in vehicle['wheels'].items()
                    if name != 'front_right'}
    body_material = _material('V01_S12_STRIPPED_WORN_BODY', (.39, .38, .345), .48, .68, root, True)
    inner_material = _material('V01_S12_WORN_INNER_METAL', (.34, .335, .30), .30, .82, root, True)
    brake_material = _material('V01_S12_USED_ROTOR_CALIPER', (.115, .12, .12), .55, .78)
    dark = _material('V01_S12_DARK_UNLOADED_SUSPENSION', (.043, .045, .044), .32, .75)
    paint_slots = {i for i, mat in enumerate(parts['body'].data.materials)
                   if mat and _source_name(mat) == 'Car_Paint_-_All_Colors'}
    paint_faces = [poly.index for poly in parts['body'].data.polygons if poly.material_index in paint_slots]
    if not paint_faces:
        raise RuntimeError('S12 original painted body faces are missing')
    _assign_faces(parts['body'], paint_faces, body_material)
    lining_proof = _refine_lining(parts['lining'], root, inner_material)
    brake_proof = _refine_fixed_brake(rotor, parts['caliper'], root, brake_material, dark)
    shock_proof = _refine_source_shock(parts['shock'], root, dark)
    additions = _add_visible_structure(root, inner_material, brake_material, dark)
    vehicle['objects'].extend(additions)
    anchor = bpy.data.objects.new('V01_S12_REPAIR_HUB_CENTER', None)
    bpy.context.scene.collection.objects.link(anchor)
    anchor.parent = root
    anchor.location = ROTOR_FRONT_CENTER
    anchor.hide_render = True
    anchor['object_id'] = 'wheel_hub'
    anchor['coordinate_space'] = 'V01_E46_ROOT'
    anchor['reference_frame_start'] = 234
    anchor['reference_frame_end'] = 246
    anchor['status'] = 'F234_SOURCE_DEPTH_CONSTRAINED_CANDIDATE_NOT_COMPLETED_MOUNTING'
    bpy.context.view_layer.update()
    wheel_after = (_geometry_hash(wheel), _matrix_values(wheel),
                   tuple(material.name for material in wheel.data.materials if material))
    if wheel_before != wheel_after:
        raise RuntimeError('S12 state refinement altered the detached wheel or its placement')
    if preserved_body != _geometry_hash(parts['body']):
        raise RuntimeError('S12 state refinement altered the exterior body geometry')
    if other_wheels != {name: _geometry_hash(vehicle['wheels'][name]['spin']) for name in other_wheels}:
        raise RuntimeError('S12 state refinement altered another wheel')
    if camera and camera_before != (_matrix_values(camera), camera.data.lens, camera.data.shift_y):
        raise RuntimeError('S12 state refinement changed the camera')
    proof = {'schema': SCHEMA, 'status': 'CANDIDATE_PENDING_NATIVE_F234_F236_F242_AND_MOTION',
             'module_sha256': _sha(Path(__file__).read_bytes()), 'source_sha256': SOURCE_SHA256,
             'source_authorship': 'BMW M3 E46 by Marcio Meireles / MMC Works, CC-BY-4.0',
             'reference_frames': list(SOURCE_FRAMES), 'lining': lining_proof,
             'fixed_brake': brake_proof, 'source_shock': shock_proof,
             'body_material_faces_changed': len(paint_faces),
             'native_visible_structure': [obj.name for obj in additions],
             'outer_body_geometry_unchanged': True, 'other_three_wheels_geometry_unchanged': True,
             'detached_wheel_geometry_materials_transform_unchanged': True, 'camera_unchanged': True,
             'wheel_path_and_contact_helper_unchanged': True,
             'construction_inference': 'Inner formed channel, low fork and links follow visible silhouettes; hidden chassis details are not claimed recovered.',
             'repair_hub_anchor_car_m': list(ROTOR_FRONT_CENTER)}
    vehicle['diagnostics']['repair_state_refinement'] = proof
    from .vehicle import refresh_vehicle_diagnostics
    refresh_vehicle_diagnostics(vehicle)
    root['vehicle_diagnostics_json'] = json.dumps(vehicle['diagnostics'], sort_keys=True)
    return {'anchors': {'wheel_hub': anchor}, 'diagnostics': proof}
