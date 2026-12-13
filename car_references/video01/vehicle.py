"""Reference-specific E46 preparation, evaluated only by Blender on GitHub.

Asset: BMW M3 E46 by Márcio Meireles / MMC Works, CC BY 4.0.
The source GLB and its pinned download are recorded in the project manifest.
No viewer extraction, reference-image textures, or substitute vehicle is used.

Convention: metres, +Z up, nose -Y, driver's physical left side +X.
glTF +Z front/+Y up converts to this convention on Blender glTF import.
The upstream wheel node names call +X "right"; aliases below use physical sides.
All anchors are model-local and must pass the scene interaction canaries.
"""
from pathlib import Path
import hashlib
import json
import math
import re
import struct

import bpy
import bmesh
from mathutils import Vector


ASSET_PATH = Path(__file__).resolve().parents[1] / "assets" / "road-bmw-m3-e46.glb"
ASSET_SHA256 = "8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e"
SOURCE_URL = "https://sketchfab.com/3d-models/bmw-m3-e46-f1b00ff37d504629b10031da32bc7497"
AUTHOR = "Márcio Meireles / MMC Works"


def _empty(name, parent=None, location=(0, 0, 0), size=0.08):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = size
    obj.parent = parent
    obj.location = location
    obj.hide_render = True
    return obj


def _principled(mat):
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    node = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if node is None:
        node = nodes.new('ShaderNodeBsdfPrincipled')
        out = next((n for n in nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if out is None:
            out = nodes.new('ShaderNodeOutputMaterial')
        mat.node_tree.links.new(node.outputs['BSDF'], out.inputs['Surface'])
    return node


def _set(mat, socket, value, unlink=True):
    shader = _principled(mat)
    target = shader.inputs.get(socket)
    if target is not None:
        if unlink:
            for link in list(target.links):
                mat.node_tree.links.remove(link)
        target.default_value = value


def _source_material_name(mat):
    return mat.get('v01_source_material', mat.name)


def _tag_source_materials(materials, glb_bytes):
    """Keep provenance independent of Blender suffixes and later rim copies."""
    size = struct.unpack_from('<I', glb_bytes, 12)[0]
    gltf = json.loads(glb_bytes[20:20 + size])
    names = sorted((m['name'] for m in gltf['materials']), key=len, reverse=True)
    for mat in materials:
        if mat.get('v01_source_material'):
            continue
        for name in names:
            if mat.name == name or re.fullmatch(re.escape(name) + r'\.\d+', mat.name):
                mat['v01_source_material'] = name
                break
        else:
            raise RuntimeError('Unmapped E46 material: ' + mat.name)


def _position_hash(mesh):
    return hashlib.sha256(b''.join(struct.pack('<3f', *v.co)
                                  for v in mesh.vertices)).hexdigest()


def _repair_wheel_winding(obj):
    """Correct mirrored source faces that contradict their supplied normals.

    Raw GLB audit: native front-left rim 99.57%, disc/hub 100% reversed;
    native front-right rim is aligned. This is not a color/lighting repair.
    Keep source positions, source corner normals and source material regions.
    """
    mesh = obj.data
    mesh.update()
    normals = [Vector(n.vector) for n in mesh.corner_normals]
    original_faces = [tuple(p.vertices) for p in mesh.polygons]
    normal_by_corner = {(p.index, mesh.loops[li].vertex_index): normals[li].copy()
                        for p in mesh.polygons for li in p.loop_indices}
    flip = []
    for poly in mesh.polygons:
        avg = sum((normals[li] for li in poly.loop_indices), Vector())
        if avg.length > 1e-8 and avg.normalized().dot(poly.normal) < -0.25:
            flip.append(poly.index)
    before = _position_hash(mesh)
    if flip:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.faces.ensure_lookup_table()
        bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in flip])
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        if len(mesh.polygons) != len(original_faces):
            raise RuntimeError('Wheel winding repair changed polygon count')
        restored = [None] * len(mesh.loops)
        for poly in mesh.polygons:
            if set(poly.vertices) != set(original_faces[poly.index]):
                raise RuntimeError('Wheel winding repair reordered source faces')
            for li in poly.loop_indices:
                restored[li] = normal_by_corner[(poly.index, mesh.loops[li].vertex_index)]
        mesh.normals_split_custom_set(restored)
        mesh.update()
    if before != _position_hash(mesh):
        raise RuntimeError('Wheel winding repair moved source vertices')
    after_normals = [Vector(n.vector) for n in mesh.corner_normals]
    bad_after = 0
    normal_error = 0.0
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            expected = normal_by_corner[(poly.index, mesh.loops[li].vertex_index)]
            normal_error = max(normal_error, (after_normals[li] - expected).length)
        avg = sum((after_normals[li] for li in poly.loop_indices), Vector())
        if avg.length > 1e-8 and avg.normalized().dot(poly.normal) < -0.25:
            bad_after += 1
    return {'mesh': obj.name, 'faces': len(mesh.polygons), 'flipped_faces': len(flip),
            'opposed_faces_after': bad_after, 'source_positions_unchanged': True,
            'position_sha256': before, 'has_custom_normals': mesh.has_custom_normals,
            'source_corner_normal_max_vector_error': normal_error}


def _repair_visible_panel_normals(obj):
    """Crease-limited normal correction on the actual hood/front-fender islands.

    Adapted from the verified V2 corner-normal method. The E46 normals are not
    flat: its reduced hood has a 46-degree 90th-percentile face/normal mismatch,
    with reflected triangular patches visible in F101. Limit the correction
    to those three observed panels, with no geometry, UV or silhouette changes.
    """
    import numpy as np
    mesh = obj.data
    mesh.update()
    normals = np.array([n.vector[:] for n in mesh.corner_normals], dtype=float)
    normal_hash_before = hashlib.sha256(normals.astype(np.float32).tobytes()).hexdigest()
    uv_hash_before = hashlib.sha256(b''.join(
        np.array([value.uv[:] for value in layer.data], dtype=np.float32).tobytes()
        for layer in mesh.uv_layers)).hexdigest()
    positions = np.array([v.co[:] for v in mesh.vertices], dtype=float)
    adjacency = [set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacency[a].add(b)
        adjacency[b].add(a)
    selected, seen, panels = {}, set(), []
    for start in range(len(mesh.vertices)):
        if start in seen:
            continue
        stack, component = [start], []
        seen.add(start)
        while stack:
            vi = stack.pop()
            component.append(vi)
            for other in adjacency[vi]:
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        if len(component) < 200:
            continue
        world = [obj.matrix_world @ mesh.vertices[vi].co for vi in component]
        lo = [min(p[k] for p in world) for k in range(3)]
        hi = [max(p[k] for p in world) for k in range(3)]
        hood = (lo[0] < -0.6 and hi[0] > 0.6 and lo[1] < -2.1
                and -1.0 < hi[1] < -0.7 and lo[2] > 0.49 and hi[2] < 1.03)
        fender = ((lo[0] > 0.65 or hi[0] < -0.65) and lo[1] < -1.85
                  and -0.85 < hi[1] < -0.65 and 0.20 < lo[2] < 0.35
                  and 0.80 < hi[2] < 0.95)
        if hood or fender:
            panel_id = len(panels)
            for vi in component:
                selected[vi] = panel_id
            panels.append({'kind': 'hood' if hood else 'front_fender',
                           'vertices': len(component), 'bounds': [lo, hi]})
    before = _position_hash(mesh)
    topology_before = hashlib.sha256(b''.join(struct.pack('<I', loop.vertex_index)
                                              for loop in mesh.loops)).hexdigest()
    groups, corner_faces, corner_weights = {}, {}, {}
    cosine = math.cos(math.radians(35))
    modified_faces = 0
    for poly in mesh.polygons:
        ids = list(poly.loop_indices)
        vertices = [mesh.loops[li].vertex_index for li in ids]
        if not vertices or vertices[0] not in selected:
            continue
        panel_id = selected[vertices[0]]
        modified_faces += 1
        poly.use_smooth = True
        for k, li in enumerate(ids):
            vi = vertices[k]
            point = positions[vi]
            a = positions[vertices[k - 1]] - point
            b = positions[vertices[(k + 1) % len(vertices)]] - point
            denom = np.linalg.norm(a) * np.linalg.norm(b)
            weight = math.acos(float(np.clip(np.dot(a, b) / denom, -1, 1))) if denom > 1e-16 else 0
            groups.setdefault((panel_id, *np.round(point, 6)), []).append(li)
            corner_faces[li] = np.array(poly.normal[:], dtype=float)
            corner_weights[li] = weight
    for ids in groups.values():
        face_normals = np.array([corner_faces[li] for li in ids])
        weights = np.array([corner_weights[li] for li in ids])
        for li in ids:
            allowed = face_normals @ corner_faces[li] >= cosine
            direction = np.sum(face_normals[allowed] * weights[allowed, None], axis=0)
            length = np.linalg.norm(direction)
            normals[li] = direction / length if length > 1e-12 else corner_faces[li]
    if modified_faces:
        mesh.normals_split_custom_set(normals.tolist())
        mesh.update()
    topology_after = hashlib.sha256(b''.join(struct.pack('<I', loop.vertex_index)
                                             for loop in mesh.loops)).hexdigest()
    uv_hash_after = hashlib.sha256(b''.join(
        np.array([value.uv[:] for value in layer.data], dtype=np.float32).tobytes()
        for layer in mesh.uv_layers)).hexdigest()
    if (before != _position_hash(mesh) or topology_before != topology_after
            or uv_hash_before != uv_hash_after):
        raise RuntimeError('Panel normal correction changed geometry/topology/UV')
    normal_hash_after = hashlib.sha256(np.array(
        [n.vector[:] for n in mesh.corner_normals], dtype=np.float32).tobytes()).hexdigest()
    return {'mesh': obj.name, 'panels': panels, 'modified_faces': modified_faces,
            'crease_degrees': 35, 'geometry_topology_uv_unchanged': True,
            'position_sha256': before, 'topology_sha256': topology_before,
            'uv_sha256': uv_hash_before, 'normal_sha256_before': normal_hash_before,
            'normal_sha256_after': normal_hash_after}


def _thin_glass(mat, tint=(0.88, 0.92, 0.95, 1)):
    """Parallel thin-sheet approximation; avoid single-surface lens refraction."""
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    transparent = nodes.new('ShaderNodeBsdfTransparent')
    transparent.inputs['Color'].default_value = tint
    reflection = nodes.new('ShaderNodeBsdfPrincipled')
    reflection.inputs['Base Color'].default_value = (0.96, 0.98, 1.0, 1)
    reflection.inputs['Metallic'].default_value = 1.0
    reflection.inputs['Roughness'].default_value = 0.055
    fresnel = nodes.new('ShaderNodeFresnel')
    fresnel.inputs['IOR'].default_value = 1.45
    mix = nodes.new('ShaderNodeMixShader')
    links.new(fresnel.outputs['Fac'], mix.inputs[0])
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(reflection.outputs['BSDF'], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs['Surface'])
    mat['optical_model'] = 'Fresnel reflection plus unrefracted transmission through source thin sheet'


def _separate_headlamp_lens(obj):
    source = next((m for m in obj.data.materials if m and
                   _source_material_name(m) == 'Glass_ext-tinted'), None)
    if source is None:
        return 0
    lens = source.copy()
    lens.name = 'V01_CLEAR_HEADLAMP_SHEET'
    lens['vehicle_component'] = 'headlamp_cover'
    _thin_glass(lens, (0.985, 0.99, 1.0, 1))
    index = len(obj.data.materials)
    obj.data.materials.append(lens)
    count = 0
    for poly in obj.data.polygons:
        center = obj.matrix_world @ poly.center
        if center.z < 0.80 and center.y < -1.75:
            poly.material_index = index
            count += 1
    return count


def _add_source_roof_lining(source, root):
    """Opaque cabin lining derived only from the original curved roof island.

    R02 F410's exterior viewpoint exposed the windscreen; it did not prove a
    transparent body. GLB audit separately confirms no broad interior lining.
    This derived surface stays below/inside the existing roof, with one small
    front header visible in the reference. Exterior source geometry is intact.
    """
    mesh = source.data
    source_hash_before = _position_hash(mesh)
    adjacency = [set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacency[a].add(b)
        adjacency[b].add(a)
    roof, seen = set(), set()
    for start in range(len(mesh.vertices)):
        if start in seen:
            continue
        stack, component = [start], []
        seen.add(start)
        while stack:
            vi = stack.pop()
            component.append(vi)
            for other in adjacency[vi]:
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        points = [source.matrix_world @ mesh.vertices[vi].co for vi in component]
        lo = [min(p[k] for p in points) for k in range(3)]
        hi = [max(p[k] for p in points) for k in range(3)]
        if (len(component)>100 and lo[0]<-.45 and hi[0]>.45
                and lo[1]<-.20 and hi[1]>.90 and lo[2]>1.24 and hi[2]<1.40):
            roof.update(component)
    if not roof:
        raise RuntimeError('Cannot identify original E46 roof for interior lining')
    lining = source.copy()
    lining.data = mesh.copy()
    lining.name = 'V01_E46_DERIVED_ROOF_LINING'
    bpy.context.scene.collection.objects.link(lining)
    bm = bmesh.new()
    bm.from_mesh(lining.data)
    remove = [vert for vert in bm.verts if vert.index not in roof]
    bmesh.ops.delete(bm,geom=remove,context='VERTS')
    bm.to_mesh(lining.data)
    bm.free()
    lining.data.transform(source.matrix_world)
    for vertex in lining.data.vertices:
        vertex.co.x *= .96
        vertex.co.z -= .032
    lining.data.update()
    lining.parent = root
    lining.matrix_parent_inverse.identity()
    lining.matrix_basis.identity()
    mat = bpy.data.materials.new('V01_OPAQUE_CHARCOAL_HEADLINER')
    _set(mat,'Base Color',(.055,.052,.048,1))
    _set(mat,'Metallic',0)
    _set(mat,'Roughness',.92)
    _set(mat,'Specular IOR Level',.14)
    _set(mat,'Coat Weight',0)
    _set(mat,'Transmission Weight',0)
    _set(mat,'Alpha',1)
    mat.use_backface_culling = False
    lining.data.materials.clear()
    lining.data.materials.append(mat)
    for poly in lining.data.polygons:
        poly.material_index = 0
    lining['asset_source'] = SOURCE_URL
    lining['asset_author'] = AUTHOR
    lining['asset_license'] = 'CC-BY-4.0'
    lining['derivation'] = 'Original roof island inset 32mm, width reduced 4%, opaque matte cabin material; outer body unchanged'

    # Small rounded front header beneath the source roof's leading edge.
    sx, sy, sz = .49,.075,.028
    header_mesh = bpy.data.meshes.new('V01_INTERIOR_FRONT_HEADER_MESH')
    header_mesh.from_pydata([(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),
                             (-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)],[],
                            [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                             (2,3,7,6),(3,0,4,7)])
    header_mesh.materials.append(mat)
    header_mesh.update()
    header = bpy.data.objects.new('V01_INTERIOR_FRONT_HEADER',header_mesh)
    bpy.context.scene.collection.objects.link(header)
    header.parent = root
    header.location = (0,-.195,1.252)
    bevel = header.modifiers.new('Padded header edge','BEVEL')
    bevel.width = .019
    bevel.segments = 3
    header['derivation'] = 'Authored visible padded header inside original roof envelope; no exterior replacement'
    points = [v.co for v in lining.data.vertices]
    if source_hash_before != _position_hash(source.data):
        raise RuntimeError('Derived roof lining changed original exterior geometry')
    record = {'source_roof_vertices':len(roof),'lining_vertices':len(lining.data.vertices),
              'lining_faces':len(lining.data.polygons),'lining_position_sha256':_position_hash(lining.data),
              'lining_car_local_bounds':[[min(p[k] for p in points) for k in range(3)],
                                         [max(p[k] for p in points) for k in range(3)]],
              'source_roof_position_sha256_unchanged':source_hash_before,
              'header_car_local_center':list(header.location),
              'opacity':1.0,'transmission':0.0,
              'status':'DERIVED_INTERIOR_PENDING_CORRECTED_CAMERA_QA'}
    return [lining,header],record


def _paint(mat, state):
    _set(mat, 'Base Color', (0.62, 0.006, 0.008, 1), unlink=True)
    _set(mat, 'Metallic', 0.36)
    _set(mat, 'Roughness', 0.18)
    _set(mat, 'Coat Weight', 0.48)
    _set(mat, 'Coat Roughness', 0.12)
    if state == 'clean':
        return
    if state == 'repair':
        # S12 is bare silver bodywork, not the red damaged state in S11.
        _set(mat, 'Base Color', (0.46, 0.45, 0.40, 1), unlink=True)
        _set(mat, 'Metallic', 0.82)
        _set(mat, 'Roughness', 0.39)
        _set(mat, 'Coat Weight', 0.05)
        return
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    tex = nodes.new('ShaderNodeTexCoord')
    grain = nodes.new('ShaderNodeTexNoise')
    grain.name = 'Authored road dirt coverage'
    grain.inputs['Scale'].default_value = 11.0
    grain.inputs['Detail'].default_value = 5.0
    grain.inputs['Roughness'].default_value = 0.8
    links.new(tex.outputs['Object'], grain.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.name = 'Reference dirty paint state'
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (0.53, 0.008, 0.006, 1)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (0.68, 0.61, 0.45, 1)
    fine = nodes.new('ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value = 125
    fine.inputs['Detail'].default_value = 2
    links.new(tex.outputs['Object'], fine.inputs['Vector'])
    coverage = nodes.new('ShaderNodeMixRGB')
    coverage.blend_type = 'MIX'
    coverage.inputs[0].default_value = 0.57
    links.new(grain.outputs['Fac'], coverage.inputs[1])
    links.new(fine.outputs['Fac'], coverage.inputs[2])
    links.new(coverage.outputs[0], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], _principled(mat).inputs['Base Color'])
    _set(mat, 'Metallic', 0.08)
    _set(mat, 'Roughness', 0.72)
    _set(mat, 'Coat Weight', 0.06)
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.25
    bump.inputs['Distance'].default_value = 0.003
    links.new(fine.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], _principled(mat).inputs['Normal'])


def _open_driver_window(obj):
    """Remove the original front-side glass island; retain windscreen/quarter.

    Component bounds come from the GLB triangle topology, not a screen-space
    cutout. Full windshield spans both signs of X and is therefore excluded.
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    seen, remove = set(), []
    for start in bm.verts:
        if start in seen:
            continue
        stack, component = [start], []
        seen.add(start)
        while stack:
            vert = stack.pop()
            component.append(vert)
            for edge in vert.link_edges:
                other = edge.other_vert(vert)
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        points = [obj.matrix_world @ v.co for v in component]
        lo = [min(p[k] for p in points) for k in range(3)]
        hi = [max(p[k] for p in points) for k in range(3)]
        if (lo[0] > 0.45 and hi[0] < 0.82 and lo[1] > -0.87
                and hi[1] < 0.65 and lo[2] > 0.84):
            remove.extend(component)
    if remove:
        bmesh.ops.delete(bm, geom=remove, context='VERTS')
        bm.to_mesh(obj.data)
        obj.data.update()
    bm.free()
    obj['driver_window_removed_vertices'] = len(remove)
    if not remove:
        raise RuntimeError('Could not identify the original driver-side glass island')


def _damage_painted_body(obj):
    """Move actual panel islands: raised hood seam and hanging front bumper.

    S10 shows intact headlamp glass and a black separation beneath it. These
    edits use the existing hood/bumper geometry; they do not replace the lamp
    with a texture or deform the entire body. The camera canary must validate
    the amount of panel displacement against F211.
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    inv = obj.matrix_world.inverted()
    affected, seen = 0, set()
    for start in bm.verts:
        if start in seen:
            continue
        stack, component = [start], []
        seen.add(start)
        while stack:
            vert = stack.pop()
            component.append(vert)
            for edge in vert.link_edges:
                other = edge.other_vert(vert)
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        points = [obj.matrix_world @ v.co for v in component]
        lo = [min(p[k] for p in points) for k in range(3)]
        hi = [max(p[k] for p in points) for k in range(3)]
        is_hood = (len(component) > 300 and lo[0] < -0.6 and hi[0] > 0.6
                   and lo[1] < -2.1 and -1.0 < hi[1] < -0.7
                   and lo[2] > 0.49 and 0.85 < hi[2] < 1.02)
        is_bumper = (len(component) > 300 and lo[1] < -2.15
                     and hi[1] < -1.7 and hi[2] < 0.56)
        if not (is_hood or is_bumper):
            continue
        for vert in component:
            world = obj.matrix_world @ vert.co
            x, y, z = world
            passenger_weight = max(0, min(1, (0.25 - x) / 1.0))
            front_weight = max(0, min(1, (-y - 0.9) / 1.15))
            if is_hood:
                world.z += 0.085 * passenger_weight * front_weight
                world.y += 0.018 * passenger_weight * front_weight
            else:
                world.z -= 0.095 * passenger_weight
                world.y -= 0.075 * passenger_weight
                world.x -= 0.035 * passenger_weight
                if z > 0.43:
                    world.z -= (0.018 * math.sin(x * 37.0)
                                + 0.011 * math.sin(x * 67.0)) * passenger_weight
            vert.co = inv @ world
            affected += 1
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    obj['dirty_state_displaced_panel_vertices'] = affected
    if not affected:
        raise RuntimeError('Could not identify the original hood/bumper islands')


def _keep_material_faces(obj, indices):
    """Retain requested source material faces and discard orphan vertices."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    remove = [face for face in bm.faces if face.material_index not in indices]
    if remove:
        bmesh.ops.delete(bm, geom=remove, context='FACES')
    loose = [vert for vert in bm.verts if not vert.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def _repair_open_doorway(objects, side):
    """Expose the visible S12 aperture using the original removable panels.

    Evidence: F237/F245 show the near-side open doorway and exposed sill.
    Inference: the door is removed in the stripped-body repair state; its leaf
    is outside the reference crop, so an off-camera opening angle is unknown.
    The unmodified licensed GLB remains pristine.
    """
    removed = 0
    sign = -1 if side == 'right' else 1
    for obj in objects:
        if obj.type != 'MESH':
            continue
        source = obj.get('sourcePart', '')
        is_panels = '/door_' in source or '/glass-side-front_' in source
        is_interior = '/door-interior_' in source
        if not (is_panels or is_interior):
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        if is_panels:
            seen, remove = set(), []
            for start in bm.verts:
                if start in seen:
                    continue
                stack, component = [start], []
                seen.add(start)
                while stack:
                    vert = stack.pop()
                    component.append(vert)
                    for edge in vert.link_edges:
                        other = edge.other_vert(vert)
                        if other not in seen:
                            seen.add(other)
                            stack.append(other)
                points = [obj.matrix_world @ v.co for v in component]
                lo = [min(p[k] for p in points) for k in range(3)]
                hi = [max(p[k] for p in points) for k in range(3)]
                side_min = min(sign * p.x for p in points)
                if (side_min > 0.50 and lo[1] > -0.87 and hi[1] < 0.65
                        and lo[2] > 0.25 and hi[2] < 1.33):
                    remove.extend(component)
            if remove:
                removed += len(remove)
                bmesh.ops.delete(bm, geom=remove, context='VERTS')
        else:
            # The rough source interior joins front/rear side trim. Remove
            # only the front-door faces, preserving the seat and rear trim.
            remove = []
            for face in bm.faces:
                points = [obj.matrix_world @ v.co for v in face.verts]
                center = sum(points, Vector()) / len(points)
                if (min(sign * p.x for p in points) > 0.60
                        and -0.86 < center.y < 0.52 and center.z < 0.95):
                    remove.append(face)
            if remove:
                bmesh.ops.delete(bm, geom=remove, context='FACES')
                loose = [vert for vert in bm.verts if not vert.link_faces]
                if loose:
                    bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
    if not removed:
        raise RuntimeError('Could not identify the near-side door panel islands')
    return removed


def _remove_repair_wheel(wheel, root, side):
    """Detach only the tire/rim; keep the source rotor/hub fitted to the car."""
    rolling = {i for i, slot in enumerate(wheel.material_slots)
               if slot.material and (slot.material.name.startswith('tire-low')
                                      or slot.material.get('vehicle_component') == 'rim')}
    fixed = set(range(len(wheel.material_slots))) - rolling
    if not rolling or not fixed:
        raise RuntimeError('E46 wheel needs distinct tire/rim and rotor materials')
    detached = wheel.copy()
    detached.data = wheel.data.copy()
    detached.name = 'V01_REPAIR_DETACHED_WHEEL'
    bpy.context.scene.collection.objects.link(detached)
    detached.parent = root
    detached.matrix_parent_inverse.identity()
    detached.location = (-1.10 if side == 'right' else 1.10, -1.12, 0.320332)
    detached.rotation_euler = (0, 0, 0)
    detached['asset_license'] = 'CC-BY-4.0'
    detached['asset_author'] = AUTHOR
    detached['rolling_axis'] = 'local X; wheel stays upright on ground'
    _keep_material_faces(detached, rolling)
    _keep_material_faces(wheel, fixed)
    wheel['repair_tire_and_rim_removed'] = True
    wheel['retained_components'] = 'source brake disc and hub'
    return detached


def _repair_support(root, side):
    """Small visible support under the near sill in S12, not a shop invention."""
    mesh = bpy.data.meshes.new('V01_SILL_SUPPORT_MESH')
    sx, sy, sz = 0.075, 0.12, 0.075
    mesh.from_pydata([(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),
                      (-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)], [],
                     [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                      (2,3,7,6),(3,0,4,7)])
    mesh.update()
    obj = bpy.data.objects.new('V01_SILL_SUPPORT', mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = root
    obj.location = (-0.70 if side == 'right' else 0.70, -0.65, sz)
    mat = bpy.data.materials.new('V01_SUPPORT_CONCRETE')
    _set(mat, 'Base Color', (0.25, 0.24, 0.20, 1))
    _set(mat, 'Roughness', 0.86)
    mesh.materials.append(mat)
    return obj


def _clean_splitter(root):
    """The visible thin front lip and two stays in clean-car F101."""
    carbon = bpy.data.materials.new('V01_AUTHORED_SPLITTER_GRAPHITE')
    _set(carbon, 'Base Color', (0.012, 0.014, 0.017, 1))
    _set(carbon, 'Metallic', 0.24)
    _set(carbon, 'Roughness', 0.34)
    steel = bpy.data.materials.new('V01_AUTHORED_SPLITTER_STAYS')
    _set(steel, 'Base Color', (0.22, 0.24, 0.27, 1))
    _set(steel, 'Metallic', 0.85)
    _set(steel, 'Roughness', 0.22)
    outline = [(-.86,-1.98),(-.91,-2.12),(-.83,-2.28),(-.61,-2.32),
               (0,-2.34),(.61,-2.32),(.83,-2.28),(.91,-2.12),(.86,-1.98),
               (.70,-2.08),(.55,-2.15),(-.55,-2.15),(-.70,-2.08)]
    n = len(outline)
    vertices = [(x,y,z) for z in (.128,.150) for x,y in outline]
    faces = [tuple(reversed(range(n))), tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh = bpy.data.meshes.new('V01_AUTHORED_SPLITTER_MESH')
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    lip = bpy.data.objects.new('V01_AUTHORED_FRONT_SPLITTER', mesh)
    bpy.context.scene.collection.objects.link(lip)
    lip.parent = root
    mesh.materials.append(carbon)
    bevel = lip.modifiers.new('Small lip edge radius', 'BEVEL')
    bevel.width = .003
    bevel.segments = 2
    objects = [lip]
    for side in (-1,1):
        a, b = Vector((side*.43,-2.12,.43)), Vector((side*.47,-2.32,.150))
        axis = (b-a).normalized()
        tangent = axis.cross(Vector((0,0,1))).normalized()
        bitangent = axis.cross(tangent).normalized()
        vertices = [tuple(center + .005 * (math.cos(k*math.tau/12)*tangent
                                          + math.sin(k*math.tau/12)*bitangent))
                    for center in (a,b) for k in range(12)]
        faces = [tuple(reversed(range(12))), tuple(range(12,24))]
        faces += [(k,(k+1)%12,(k+1)%12+12,k+12) for k in range(12)]
        mesh = bpy.data.meshes.new('V01_AUTHORED_SPLITTER_STAY_MESH')
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        rod = bpy.data.objects.new('V01_AUTHORED_SPLITTER_STAY_' + str(side), mesh)
        bpy.context.scene.collection.objects.link(rod)
        rod.parent = root
        mesh.materials.append(steel)
        for poly in mesh.polygons:
            poly.use_smooth = len(poly.vertices) == 4
        objects.append(rod)
    for obj in objects:
        obj['derivation'] = 'Authored visible clean-car front lip/stays from F101; original body unchanged'
    return objects


def _material_diagnostic(mat):
    node = _principled(mat)
    values = {}
    for name in ('Base Color','Metallic','Roughness','Coat Weight','Emission Strength'):
        socket = node.inputs.get(name)
        if socket is not None:
            value = socket.default_value
            values[name] = {'value': float(value) if isinstance(value, (float,int)) else list(value),
                            'linked': bool(socket.is_linked)}
    return {'name': mat.name, 'source_material': _source_material_name(mat),
            'component': mat.get('vehicle_component'), 'principled': values}


def _mesh_diagnostic(obj, root):
    inverse = root.matrix_world.inverted()
    matrix = inverse @ obj.matrix_world
    points = [matrix @ Vector(p) for p in obj.bound_box]
    counts = [0] * len(obj.material_slots)
    for poly in obj.data.polygons:
        counts[poly.material_index] += 1
    material_records = []
    for index, slot in enumerate(obj.material_slots):
        if slot.material:
            row = _material_diagnostic(slot.material)
            row['slot'] = index
            row['faces'] = counts[index]
            material_records.append(row)
    return {'name': obj.name, 'vertices': len(obj.data.vertices),
            'faces': len(obj.data.polygons), 'has_custom_normals': obj.data.has_custom_normals,
            'local_matrix': [list(row) for row in matrix],
            'local_bounds': [[min(p[k] for p in points) for k in range(3)],
                             [max(p[k] for p in points) for k in range(3)]],
            'materials': material_records}


def refresh_vehicle_diagnostics(vehicle):
    """JSON-safe actual imported data for the GitHub receipt, after animation."""
    bpy.context.view_layer.update()
    root = vehicle['root']
    inverse = root.matrix_world.inverted()
    diagnostics = vehicle['diagnostics']
    diagnostics['wheels'] = {}
    for name, assembly in vehicle['wheels'].items():
        spin, steer = assembly['spin'], assembly['steer']
        row = _mesh_diagnostic(spin, root)
        row['native_spin_name'] = spin.name
        row['native_steer_name'] = steer.name
        row['spin_axis_car_local'] = list(((inverse @ spin.matrix_world).to_3x3()
                                          @ Vector((1,0,0))).normalized())
        row['steer_axis_car_local'] = list(((inverse @ steer.matrix_world).to_3x3()
                                           @ Vector((0,0,1))).normalized())
        row['steer_pivot_car_local'] = list(inverse @ steer.matrix_world.translation)
        diagnostics['wheels'][name] = row
    detached = vehicle.get('detached_wheel')
    diagnostics['detached_wheel'] = _mesh_diagnostic(detached, root) if detached else None
    root['vehicle_diagnostics_json'] = json.dumps(diagnostics, sort_keys=True)
    return diagnostics


def _world_bounds(objects):
    points = [obj.matrix_world @ Vector(corner)
              for obj in objects if obj.type == 'MESH'
              for corner in obj.bound_box]
    return ([min(v[k] for v in points) for k in range(3)],
            [max(v[k] for v in points) for k in range(3)])


def build_vehicle(location=(0, 0, 0), yaw=0, state='clean',
                  wheel_spin=0, steer=0, repair_side='right'):
    """Import/adapt the licensed model and return root, wheels and anchors.

    yaw, wheel_spin and steer are radians. The actual render and acceptance of
    all three states belong to GitHub canaries; construction is not ASSET_READY.
    """
    if state == 'bare_metal':
        state = 'repair'
    if state not in {'clean', 'dirty', 'repair'}:
        raise ValueError('Vehicle state must be clean, dirty, repair, or bare_metal')
    if repair_side not in {'left', 'right'}:
        raise ValueError('Repair side must be physical left or right')
    if not ASSET_PATH.is_file():
        raise FileNotFoundError(f'Prepare the pinned E46 asset: {ASSET_PATH}')
    source_bytes = ASSET_PATH.read_bytes()
    digest = hashlib.sha256(source_bytes).hexdigest()
    if digest != ASSET_SHA256:
        raise ValueError('E46 source checksum mismatch; refusing substituted asset')
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSET_PATH))
    imported = list(set(bpy.data.objects) - before)
    if not imported:
        raise RuntimeError('E46 glTF import returned no objects')
    root = _empty('V01_E46_ROOT')
    root['asset_title'] = 'BMW M3 E46'
    root['asset_author'] = AUTHOR
    root['asset_license'] = 'CC-BY-4.0'
    root['asset_source'] = SOURCE_URL
    root['asset_source_sha256'] = digest
    root['asset_status'] = 'IMPORTED_PENDING_CAMERA_QA'
    root['vehicle_state'] = state
    root['axes'] = 'metres; nose=-Y; up=+Z; driver=+X'
    for obj in imported:
        if obj.parent not in imported:
            matrix = obj.matrix_world.copy()
            obj.parent = root
            obj.matrix_world = matrix
        obj['asset_license'] = 'CC-BY-4.0'
        obj['asset_author'] = AUTHOR
    bpy.context.view_layer.update()
    lo, hi = _world_bounds(imported)
    length = hi[1] - lo[1]
    if not 4.40 < length < 4.58 or not 1.30 < hi[2] - lo[2] < 1.45:
        raise RuntimeError(f'Unexpected E46 import bounds: {lo}, {hi}')
    root['measured_dimensions_m'] = [hi[k] - lo[k] for k in range(3)]
    # Maintain original scale/silhouette, including 1.901m mirror width.
    floor_correction = -lo[2]
    nodes_by_source_name = {}
    for obj in imported:
        stem = obj.name.split('.')[0]
        if '-steer' in obj.name or '-spin' in obj.name:
            stem = obj.name.split('.')[0]
        nodes_by_source_name[stem] = obj
    materials = {mat for obj in imported if obj.type == 'MESH'
                 for mat in obj.data.materials if mat}
    _tag_source_materials(materials, source_bytes)
    diagnostics = {'schema': 'E46_CANARY_R02', 'state': state,
                   'source_sha256': digest, 'wheel_winding': [],
                   'panel_normals': [], 'headlamp_cover_faces': 0,
                   'interior_lining': [],
                   'motion_status': 'AXES_REPORTED_PENDING_ACTUAL_MOTION_QA'}
    for mat in materials:
        name = _source_material_name(mat)
        if name.startswith('Car_Paint_-_All_Colors') and 'Calipers' not in name:
            _paint(mat, state)
        elif 'Calipers' in name:
            _set(mat, 'Base Color', (0.63, 0.34, 0.008, 1), unlink=True)
            _set(mat, 'Metallic', 0.45)
            _set(mat, 'Roughness', 0.30)
        elif name == 'Glass_ext-tinted':
            _thin_glass(mat)
        elif name.startswith('Leather_BK') or name.startswith('Momo_leather'):
            _set(mat, 'Base Color', (0.018, 0.021, 0.024, 1), unlink=True)
            _set(mat, 'Metallic', 0)
            _set(mat, 'Roughness', 0.65)
        elif name.startswith('tire-low'):
            _set(mat, 'Base Color', (0.014, 0.016, 0.018, 1))
            _set(mat, 'Roughness', 0.78)
        elif name == 'Glass_-_Clear':
            _set(mat, 'Base Color', (0.35, 0.30, 0.15, 1))
            _set(mat, 'Emission Color', (1.0, 0.73, 0.22, 1))
            _set(mat, 'Emission Strength', 3.5 if state == 'clean' else 0)
            _set(mat, 'Transmission Weight', 0)
        elif name == 'Headlamp_bulb':
            _set(mat, 'Base Color', (0.12, 0.13, 0.14, 1))
            _set(mat, 'Roughness', 0.20)
            _set(mat, 'Emission Strength', 0)
        elif name == 'Glass-clear':
            _set(mat, 'Emission Color', (1.0, 0.76, 0.32, 1))
            _set(mat, 'Emission Strength', 3.0 if state == 'clean' else 0)
    interior_additions = []
    for obj in imported:
        if obj.type != 'MESH':
            continue
        source = obj.get('sourcePart', '')
        if '/glass-side-front_' in source:
            _open_driver_window(obj)
            diagnostics['headlamp_cover_faces'] += _separate_headlamp_lens(obj)
        if any(m and _source_material_name(m) == 'Car_Paint_-_All_Colors'
               for m in obj.data.materials):
            diagnostics['panel_normals'].append(_repair_visible_panel_normals(obj))
            if state == 'dirty':
                _damage_painted_body(obj)
            additions,lining_record = _add_source_roof_lining(obj,root)
            interior_additions.extend(additions)
            diagnostics['interior_lining'].append(lining_record)
    imported.extend(interior_additions)
    wheels = {}
    for physical, native in [('front_left', 'front-right'),
                             ('front_right', 'front-left'),
                             ('rear_left', 'rear-right'),
                             ('rear_right', 'rear-left')]:
        spin_obj = nodes_by_source_name.get(native + '-spin')
        steer_obj = nodes_by_source_name.get(native + '-steer')
        if spin_obj is None or steer_obj is None:
            raise RuntimeError(f'Missing native E46 wheel assembly: {native}')
        diagnostics['wheel_winding'].append(_repair_wheel_winding(spin_obj))
        wheels[physical] = {'spin': spin_obj, 'steer': steer_obj,
                            'radius': float(spin_obj.get('radiusMeters', 0.320332))}
        spin_obj.rotation_mode = 'XYZ'
        steer_obj.rotation_mode = 'XYZ'
        spin_obj.rotation_euler.x = float(wheel_spin)
        steer_obj.rotation_euler.z = float(steer) if physical.startswith('front') else 0
        # Recolour rim slots only; retain the original brake/tire materials.
        for slot in spin_obj.material_slots:
            if slot.material and _source_material_name(slot.material) == 'Alu_ext':
                rim = slot.material.copy()
                rim.name = f'V01_{physical}_{state}_rim'
                rim['vehicle_component'] = 'rim'
                rim_color = ((0.49, 0.47, 0.39, 1) if state in {'dirty', 'repair'}
                             else (0.035, 0.039, 0.045, 1))
                _set(rim, 'Base Color', rim_color, unlink=True)
                _set(rim, 'Metallic', 0.64)
                _set(rim, 'Roughness', 0.34)
                _set(rim, 'Coat Weight', 0.10)
                _set(rim, 'Coat Roughness', 0.22)
                slot.material = rim
    bpy.context.view_layer.update()
    anchor_positions = {
        'seat_driver': (0.345, 0.10, 0.48),
        'seat_passenger': (-0.345, 0.10, 0.48),
        'driver_eye': (0.345, -0.015, 1.075),
        'steering_center': (0.345, -0.4425, 0.882),
        'hand_left': (0.505, -0.452, 0.945),
        'hand_right': (0.185, -0.452, 0.945),
        'door_window_driver': (0.748, -0.05, 0.94),
        'hood': (0.0, -1.53, 0.84),
    }
    for physical, assembly in wheels.items():
        point = root.matrix_world.inverted() @ assembly['steer'].matrix_world.translation
        anchor_positions[physical.replace('front_', 'front_wheel_').replace('rear_', 'rear_wheel_')] = tuple(point)
    anchors = {}
    for name, pos in anchor_positions.items():
        anchors[name] = _empty('V01_ANCHOR_' + name, root, pos)
        anchors[name]['object_id'] = name
        anchors[name]['coordinate_space'] = 'V01_E46_ROOT'
        anchors[name]['status'] = 'MODEL_LOCAL_PENDING_INTERACTION_QA'
    detached = None
    support = None
    if state == 'clean':
        imported.extend(_clean_splitter(root))
    # S11 (dirty) retains all wheels. S12 (bare metal) shows the passenger-front
    # wheel removed, then rolled upright toward the empty arch by the owner.
    if state == 'repair':
        root['repair_doorway_removed_vertices'] = _repair_open_doorway(imported, repair_side)
        root['repair_doorway_evidence'] = 'Open aperture observed F237/F245; removed door inferred'
        wheel = wheels['front_' + repair_side]['spin']
        detached = _remove_repair_wheel(wheel, root, repair_side)
        support = _repair_support(root, repair_side)
        imported.extend([detached, support])
        anchors['detached_wheel_top'] = _empty('V01_ANCHOR_detached_wheel_top', root,
            (detached.location.x, detached.location.y, detached.location.z + 0.320332))
        anchors['detached_wheel_top']['coordinate_space'] = 'V01_E46_ROOT'
        anchors['detached_wheel_top']['note'] = 'Update with set_detached_wheel_motion; remains above rolling wheel'
    root.location = (location[0], location[1], location[2] + floor_correction)
    root.rotation_euler.z = yaw
    bpy.context.view_layer.update()
    vehicle = {'root': root, 'wheels': wheels, 'anchors': anchors,
               'objects': imported, 'source_sha256': digest,
               'detached_wheel': detached, 'sill_support': support,
               'diagnostics': diagnostics}
    refresh_vehicle_diagnostics(vehicle)
    return vehicle


def set_vehicle_motion(vehicle, wheel_spin=0, steer=0):
    """Deterministically set rigid wheel animation for a source frame."""
    for physical, assembly in vehicle['wheels'].items():
        assembly['spin'].rotation_euler.x = float(wheel_spin)
        assembly['steer'].rotation_euler.z = float(steer) if physical.startswith('front') else 0
    refresh_vehicle_diagnostics(vehicle)


def set_detached_wheel_motion(vehicle, location=None, wheel_spin=0, yaw=0):
    """Roll the S12 wheel while keeping the hand-contact locator at its top."""
    wheel = vehicle.get('detached_wheel')
    if wheel is None:
        raise ValueError('Detached wheel animation requires the repair state')
    if location is not None:
        wheel.location = location
    wheel.rotation_euler = (float(wheel_spin), 0, float(yaw))
    top = vehicle['anchors']['detached_wheel_top']
    top.location = (wheel.location.x, wheel.location.y, wheel.location.z + 0.320332)
    refresh_vehicle_diagnostics(vehicle)
