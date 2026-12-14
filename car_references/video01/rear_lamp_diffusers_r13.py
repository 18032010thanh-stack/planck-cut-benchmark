"""Licensed rear-lamp insert derivative, inferred from the actual Q329 review.

The source shows broad pale upper chambers, including the trunk lamp, rather
than the licensed model's exposed circular reflector grid and small central
reverse insert. Keep its housings and outer sheets, add recessed passive
diffuser surfaces, and give the inner upper chamber neutral transmission.
No emission, reference image, camera-dependent material, or body edit.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

SCHEMA = 'V01_R13_REAR_PASSIVE_CHAMBER_DIFFUSERS_01'
INSET_M = .0012
INNER_WHITE_BOTTOM_M = .772
OUTER_RED_TOP_M = .816


def connected_regions(triangles):
    parents = {}
    def find(i):
        parents.setdefault(i, i)
        if parents[i] != i:
            parents[i] = find(parents[i])
        return parents[i]
    for triangle in triangles:
        for i in triangle[1:]:
            parents[find(i)] = find(triangle[0])
    groups = {}
    for fi, triangle in enumerate(triangles):
        groups.setdefault(find(triangle[0]), []).append(fi)
    return list(groups.values())


def clip_height(polygon, height, keep_above):
    """Clip source triangles on a physical car-space chamber boundary."""
    out = []
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        ia = (a[2] >= height) if keep_above else (a[2] <= height)
        ib = (b[2] >= height) if keep_above else (b[2] <= height)
        if ia:
            out.append(a)
        if ia != ib:
            t = (height-a[2])/(b[2]-a[2])
            out.append(tuple(a[k]+t*(b[k]-a[k]) for k in range(3)))
    return out


def build_rear_chamber_diffusers(vehicle):
    import bpy
    from mathutils import Vector
    from .clean_front_optical_refinement import _mesh_invariant, SOURCE_SHA256, SOURCE_AUTHOR, SOURCE_URL
    from .vehicle import _set, refresh_vehicle_diagnostics
    root = vehicle['root']
    if root.get('vehicle_state') != 'clean':
        return {'schema': SCHEMA, 'status': 'SKIPPED_NON_CLEAN'}
    if root.get('rear_chamber_diffusers_r13') or vehicle.get('source_sha256') != SOURCE_SHA256:
        raise RuntimeError('Rear chamber derivative requires one untouched locked clean source')
    prior = vehicle['diagnostics'].get('rear_lamp_surface_r13')
    if not prior or prior.get('revision') != 'V01_R13_REAR_SMOKED_ETCHED_COVERS_01':
        raise RuntimeError('Build the actual Q rear optical baseline before its chamber derivative')
    roles = vehicle['diagnostics']['clean_rear_lamp_lenses']['roles']
    bpy.context.view_layer.update()
    sources = {}
    for role, expected in (('clear', 402), ('red', 364)):
        record = next(r for r in roles if r['role'] == role)
        candidates = [ob for ob in vehicle['objects'] if ob.type == 'MESH'
                      and ob.get('sourcePart') == record['source_part']]
        if len(candidates) != 1 or len(record['selected_face_ids']) != expected:
            raise RuntimeError('Rear diffuser source ownership changed: ' + role)
        ob = candidates[0]
        matrix = root.matrix_world.inverted() @ ob.matrix_world
        points = [tuple(matrix @ vertex.co) for vertex in ob.data.vertices]
        selected = [ob.data.polygons[i] for i in record['selected_face_ids']]
        triangles = [tuple(p.vertices) for p in selected]
        if any(len(t) != 3 for t in triangles):
            raise RuntimeError('Rear diffuser requires the original native source triangles')
        sources[role] = (ob, points, selected, triangles, _mesh_invariant(ob.data))

    red, red_points, red_polys, red_triangles, _ = sources['red']
    groups = connected_regions(red_triangles)
    if sorted(len({i for fi in fs for i in red_triangles[fi]}) for fs in groups) != [52, 54, 56, 57]:
        raise RuntimeError('Rear lamp source chamber connectivity changed')
    inner_faces = set()
    inner_groups = 0
    for faces in groups:
        ids = {i for fi in faces for i in red_triangles[fi]}
        if min(abs(red_points[i][0]) for i in ids) < .40:
            inner_faces.update(faces)
            inner_groups += 1
    if inner_groups != 2:
        raise RuntimeError('Expected the two source trunk-lamp chambers')

    vertices, faces, slots = [], [], []
    counts = {'outer_clear': 0, 'inner_white_extension': 0, 'red_lower': 0}
    def append_surface(poly, slot, kind):
        if len(poly) < 3:
            return
        # Only outward-facing source sheets receive an inner backing. Source
        # rims and rear faces remain untouched; no duplicate source shell.
        normal = (Vector(poly[1])-Vector(poly[0])).cross(Vector(poly[2])-Vector(poly[0]))
        if normal.length < 1e-10 or normal.normalized().y <= .075:
            return
        start = len(vertices)
        vertices.extend((x, y-INSET_M, z) for x, y, z in poly)
        for j in range(1, len(poly)-1):
            tri = (start, start+j, start+j+1)
            if (Vector(vertices[tri[1]])-Vector(vertices[tri[0]])).cross(
                    Vector(vertices[tri[2]])-Vector(vertices[tri[0]])).length < 1e-10:
                continue
            faces.append(tri); slots.append(slot); counts[kind] += 1
    for role, (_, points, _, triangles, _) in sources.items():
        for fi, triangle in enumerate(triangles):
            poly = [points[i] for i in triangle]
            if role == 'clear':
                append_surface(poly, 0, 'outer_clear')
            elif fi in inner_faces:
                append_surface(clip_height(poly, INNER_WHITE_BOTTOM_M, True), 0, 'inner_white_extension')
                append_surface(clip_height(poly, INNER_WHITE_BOTTOM_M, False), 1, 'red_lower')
            else:
                append_surface(clip_height(poly, OUTER_RED_TOP_M, False), 1, 'red_lower')
    if not all(counts.values()):
        raise RuntimeError('Rear diffuser lost one of its three visible source-derived regions')

    white = bpy.data.materials.new('V01 R13 passive pale rear chamber diffuser')
    white.use_nodes = True
    _set(white, 'Base Color', (.62, .64, .66, 1.), unlink=True)
    _set(white, 'Metallic', 0., unlink=True)
    _set(white, 'Roughness', .38, unlink=True)
    # Fine molded horizontal ribs, in metres and attached to the car. Their
    # scale/relief are inferred; no per-frame brightness correction is used.
    nt = white.node_tree; nodes = nt.nodes; links = nt.links
    tex = nodes.new('ShaderNodeTexCoord'); tex.object = root
    sep = nodes.new('ShaderNodeSeparateXYZ'); links.new(tex.outputs['Object'], sep.inputs[0])
    phase = nodes.new('ShaderNodeMath'); phase.operation = 'MULTIPLY'; phase.inputs[1].default_value = 2*math.pi/.018
    wave = nodes.new('ShaderNodeMath'); wave.operation = 'SINE'
    links.new(sep.outputs['Z'], phase.inputs[0]); links.new(phase.outputs[0], wave.inputs[0])
    bump = nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .35; bump.inputs['Distance'].default_value = .00025
    links.new(wave.outputs[0], bump.inputs['Height'])
    bsdf = next(n for n in nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    red_back = bpy.data.materials.new('V01 R13 passive red rear chamber diffuser')
    red_back.use_nodes = True
    _set(red_back, 'Base Color', (.28, .018, .012, 1.), unlink=True)
    _set(red_back, 'Metallic', 0., unlink=True)
    _set(red_back, 'Roughness', .32, unlink=True)

    # Reuse the retained red cover but give its upper INNER chamber clear
    # transmission. The original small clear insert remains in place.
    old_slots = {p.material_index for p in red_polys}
    if len(old_slots) != 1:
        raise RuntimeError('Red rear cover material ownership is not unique')
    inner_glass = red.data.materials[next(iter(old_slots))].copy()
    inner_glass.name = 'V01 R13 trunk rear bicolour optical cover'
    nt = inner_glass.node_tree
    trans = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfTransparent']
    if len(trans) != 1 or trans[0].inputs['Color'].is_linked:
        raise RuntimeError('Unexpected incoming smoked rear transmission graph')
    tex = nt.nodes.new('ShaderNodeTexCoord'); tex.object = root
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tex.outputs['Object'], sep.inputs[0])
    above = nt.nodes.new('ShaderNodeMath'); above.operation = 'GREATER_THAN'; above.inputs[1].default_value = INNER_WHITE_BOTTOM_M
    nt.links.new(sep.outputs['Z'], above.inputs[0])
    tint = nt.nodes.new('ShaderNodeMixRGB'); tint.blend_type = 'MIX'
    tint.inputs[1].default_value = tuple(trans[0].inputs['Color'].default_value)
    tint.inputs[2].default_value = (.965, .98, .995, 1.)
    nt.links.new(above.outputs[0], tint.inputs[0]); nt.links.new(tint.outputs[0], trans[0].inputs['Color'])
    new_slot = len(red.data.materials); red.data.materials.append(inner_glass)
    for fi in inner_faces:
        red_polys[fi].material_index = new_slot

    mesh = bpy.data.meshes.new('V01 R13 licensed rear chamber diffuser mesh')
    mesh.from_pydata(vertices, [], faces); mesh.update()
    mesh.materials.append(white); mesh.materials.append(red_back)
    for poly, slot in zip(mesh.polygons, slots):
        poly.material_index = slot
    obj = bpy.data.objects.new('V01 R13 passive rear lamp chamber inserts', mesh)
    bpy.context.scene.collection.objects.link(obj); obj.parent = root
    obj['object_id'] = 'e46_rear_passive_chamber_inserts_r13'
    obj['sourcePart'] = 'R13_EQUIVALENT_REAR_CHAMBER_DIFFUSER_DERIVATIVE'
    for data in (obj, mesh, white, red_back, inner_glass):
        data['source_license'] = 'CC-BY-4.0'; data['source_author'] = SOURCE_AUTHOR
        data['source_url'] = SOURCE_URL; data['source_asset_sha256'] = SOURCE_SHA256
        data['derivation'] = SCHEMA
    vehicle['objects'].append(obj)
    for role, (original, _, _, _, before) in sources.items():
        if _mesh_invariant(original.data) != before:
            raise RuntimeError('Rear chamber inserts changed original cover shape, UV or normals: ' + role)
    result = {
        'schema': SCHEMA, 'status': 'CANDIDATE_PENDING_ACTUAL_NATIVE_REAR_VIEWS',
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'source_asset_sha256': SOURCE_SHA256, 'source_license': 'CC-BY-4.0',
        'inset_m_inferred': INSET_M, 'inner_white_bottom_m_inferred': INNER_WHITE_BOTTOM_M,
        'outer_red_top_m_inferred': OUTER_RED_TOP_M,
        'derived_triangles': counts, 'vertices': len(vertices), 'triangles': len(faces),
        'inner_cover_faces_with_bicolour_transmission': len(inner_faces),
        'original_cover_geometry_uv_normals_unchanged': True,
        'body_housings_wheels_front_lamps_cameras_world_unchanged': True,
        'new_emission_or_light': False, 'reference_pixels_used': False,
        'construction_materials_and_ribbing_inferred': True,
        'visual_pass': False, 'motion_pass': False,
    }
    prior['chamber_appearance_superseded_by'] = SCHEMA
    root['rear_lamp_surface_r13'] = json.dumps(prior, sort_keys=True)
    root['rear_chamber_diffusers_r13'] = json.dumps(result, sort_keys=True)
    vehicle['diagnostics']['rear_chamber_diffusers_r13'] = result
    refresh_vehicle_diagnostics(vehicle)
    return result
