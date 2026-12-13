"""Reversible Washington-palm refinement derived from the locked CC0 kit.

Call ``refine_pwa_geometry(root, objects)`` on the new instances returned by
the PWA branch of common.palm, after its object matrices are established.
Only those objects' mesh datablocks are replaced.  Original kit meshes,
trunk geometry, atlas images, material nodes and root transforms stay intact.
The authored density/curvature is a candidate for the real F270/F309 views.
"""
import hashlib
import json
import math
from pathlib import Path
import struct

import bpy
from mathutils import Vector


KIT_SHA256 = '28175de1f330404e3c1875267f4685839d467badb1ae859f569a5a89947638df'
VERSION = 'PWA_SOURCE_FAN_CUP_V1'
RECIPE = {
    'version': VERSION,
    'fan_blade_width_multiplier': 2.05,
    'fan_centerline_horizontal_multiplier': .90,
    'fan_cup_fraction_of_half_width': .18,
    'fan_original_islands': 30,
    'fan_added_islands': 15,
    'skirt_width_multiplier': 1.35,
    'skirt_cup_fraction_of_half_width': .12,
    'skirt_original_islands': 18,
    'skirt_added_islands': 18,
    'transverse_columns': 7,
    'uv_rule': 'Piecewise-linear interpolation of every original UV layer between each source row left/centre/right vertex',
    'source_atlas_material_and_trunk': 'Unmodified',
    'vertical_bounds': 'Original per-mesh bounds; no change to the palm-root transform',
    'status': 'CANDIDATE_PENDING_F270_F309_GITHUB_CAMERA_QA',
}


def _add(a, b): return tuple(a[i] + b[i] for i in range(3))
def _sub(a, b): return tuple(a[i] - b[i] for i in range(3))
def _mul(a, k): return tuple(v * k for v in a)
def _dot(a, b): return sum(a[i] * b[i] for i in range(3))
def _cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def _unit(a):
    length = math.sqrt(_dot(a, a))
    if length < 1e-10: raise ValueError('Degenerate source palm direction')
    return _mul(a, 1 / length)
def _mean(values): return tuple(sum(v[i] for v in values) / len(values) for i in range(3))
def _smooth(t):
    t = max(0.0, min(1.0, t))
    return t*t*(3-2*t)


def _mesh_signature(mesh):
    digest = hashlib.sha256()
    for vertex in mesh.vertices:
        digest.update(struct.pack('<3f', *vertex.co))
    for polygon in mesh.polygons:
        digest.update(struct.pack('<II', len(polygon.vertices), polygon.material_index))
        digest.update(struct.pack('<' + 'I'*len(polygon.vertices), *polygon.vertices))
    for layer in mesh.uv_layers:
        digest.update(layer.name.encode() + b'\0')
        for uv in layer.data:
            digest.update(struct.pack('<2f', *uv.uv))
    return digest.hexdigest()


def _source_islands(mesh, matrix):
    """Extract each connected source card without changing its mesh or UVs."""
    parent = list(range(len(mesh.vertices)))
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for edge in mesh.edges:
        parent[root(edge.vertices[1])] = root(edge.vertices[0])
    groups = {}
    for i in range(len(parent)): groups.setdefault(root(i), []).append(i)
    positions = [tuple(matrix @ vertex.co) for vertex in mesh.vertices]
    layer_uvs = {}
    for layer in mesh.uv_layers:
        uv = {}
        for loop in mesh.loops:
            value = tuple(layer.data[loop.index].uv)
            previous = uv.get(loop.vertex_index)
            if previous and max(abs(previous[i]-value[i]) for i in range(2)) > 1e-6:
                raise RuntimeError('Source palm card has an unexpected UV seam within one vertex')
            uv[loop.vertex_index] = value
        layer_uvs[layer.name] = uv
    if not layer_uvs:
        raise RuntimeError('Source PWA foliage must retain its atlas UV layer')
    active_name = mesh.uv_layers.active.name
    polygons = {}
    for polygon in mesh.polygons:
        polygons.setdefault(root(polygon.vertices[0]), []).append(polygon)
    result = []
    for group, ids in sorted(groups.items(), key=lambda item: min(item[1])):
        row_map = {}
        for i in ids:
            row_map.setdefault(round(layer_uvs[active_name][i][1], 6), []).append(i)
        rows = []
        for _, row in sorted(row_map.items()):
            row.sort(key=lambda i: layer_uvs[active_name][i][0])
            if len(row) != 3:
                raise RuntimeError('Expected the kit palm cards to have three source vertices per UV row')
            rows.append({'co': [positions[i] for i in row],
                         'uv': {name: [uv[i] for i in row] for name, uv in layer_uvs.items()}})
        faces = polygons[group]
        if len({p.material_index for p in faces}) != 1:
            raise RuntimeError('One PWA source card unexpectedly spans several materials')
        normal = (0.0, 0.0, 0.0)
        for p in faces:
            a, b, c = (positions[i] for i in p.vertices[:3])
            normal = _add(normal, _cross(_sub(b, a), _sub(c, a)))
        result.append({'rows': rows, 'normal': _unit(normal), 'material_index': faces[0].material_index})
    return result, active_name


def _card_geometry(island, role, z_bounds, axis_xy, copy_number=0):
    """Pure source-card widening/cupping; original UV sample positions survive."""
    rows = list(island['rows'])
    if role == 'foliage':
        # The actual kit petiole is the narrower endpoint. This is independent
        # of glTF's V flip on import and the frond's world-facing direction.
        widths = [math.sqrt(_dot(_sub(row['co'][2], row['co'][0]),
                                _sub(row['co'][2], row['co'][0]))) for row in (rows[0], rows[-1])]
        if widths[0] > widths[1]: rows.reverse()
    elif _mean(rows[0]['co'])[2] < _mean(rows[-1]['co'])[2]:
        rows.reverse()
    centres = [_mean(row['co']) for row in rows]
    petiole = centres[0]
    vertices, uvs = [], {name: [] for name in rows[0]['uv']}
    for row_index, row in enumerate(rows):
        t = row_index / (len(rows)-1)
        centre = centres[row_index]
        tangent = _unit(_sub(centres[min(row_index+1, len(rows)-1)], centres[max(0, row_index-1)]))
        lateral = _unit(_sub(row['co'][2], row['co'][0]))
        normal = _unit(_cross(lateral, tangent))
        if _dot(normal, island['normal']) < 0: normal = _mul(normal, -1)
        blade = _smooth((t-.32)/.30) if role == 'foliage' else _smooth(t/.25)
        multiplier = 1 + ((2.05 if role == 'foliage' else 1.35)-1)*blade
        if role == 'foliage':
            relative = _sub(centre, petiole)
            centre = _add(petiole, (relative[0]*.90, relative[1]*.90, relative[2]))
        half_width = .5*math.sqrt(_dot(_sub(row['co'][2], row['co'][0]), _sub(row['co'][2], row['co'][0])))
        for column in range(7):
            s = column/3 - 1
            segment = 0 if s <= 0 else 1
            blend = s+1 if s <= 0 else s
            source = tuple(row['co'][segment][i]*(1-blend) + row['co'][segment+1][i]*blend for i in range(3))
            offset = _sub(source, centres[row_index])
            point = _add(centre, _mul(offset, multiplier))
            cup = (.18 if role == 'foliage' else .12)*half_width*multiplier*s*s*blade*math.sin(math.pi*t)
            point = _add(point, _mul(normal, cup))
            if copy_number:
                # Fill existing gaps with a second, shorter layered frond.
                # The rotation is around the native trunk axis, not camera.
                angle = .31 if role == 'foliage' else math.radians(10)
                x, y = point[0]-axis_xy[0], point[1]-axis_xy[1]
                point = (axis_xy[0]+math.cos(angle)*x-math.sin(angle)*y,
                         axis_xy[1]+math.sin(angle)*x+math.cos(angle)*y,
                         petiole[2]+(point[2]-petiole[2])*(.94 if role == 'foliage' else .92))
            # Widening must not change the established native tree height.
            point = (point[0], point[1], min(z_bounds[1], max(z_bounds[0], point[2])))
            vertices.append(point)
            for name, values in row['uv'].items():
                uvs[name].append(tuple(values[segment][i]*(1-blend)+values[segment+1][i]*blend for i in range(2)))
    faces = []
    reverse = False
    for row_index in range(len(rows)-1):
        for column in range(6):
            a = row_index*7+column
            face = (a, a+1, a+8, a+7)
            if not faces:
                normal = _cross(_sub(vertices[face[1]], vertices[face[0]]),
                                _sub(vertices[face[2]], vertices[face[0]]))
                # A copied frond rotates the reference front normal too.
                reference = island['normal']
                if copy_number:
                    angle = .31 if role == 'foliage' else math.radians(10)
                    reference = (math.cos(angle)*reference[0]-math.sin(angle)*reference[1],
                                 math.sin(angle)*reference[0]+math.cos(angle)*reference[1], reference[2])
                reverse = _dot(normal, reference) < 0
            faces.append(tuple(reversed(face)) if reverse else face)
    return vertices, faces, uvs


def _refine_mesh(obj, palm_root, role, axis_xy):
    source = obj.data
    before_hash = _mesh_signature(source)
    to_root = palm_root.matrix_world.inverted() @ obj.matrix_world
    from_root = to_root.inverted()
    original = [tuple(to_root @ v.co) for v in source.vertices]
    z_bounds = (min(v[2] for v in original), max(v[2] for v in original))
    islands, active_uv = _source_islands(source, to_root)
    expected = 30 if role == 'foliage' else 18
    if len(islands) != expected:
        raise RuntimeError(f'Locked PWA {role} expected {expected} islands, found {len(islands)}')
    additions = (list(range(18)) if role == 'skirt' else
                 [3+round(i*23/14) for i in range(15)])
    plan = [(i, 0) for i in range(len(islands))] + [(i, 1) for i in additions]
    vertices, faces, face_materials = [], [], []
    uvs = {layer.name: [] for layer in source.uv_layers}
    for island_index, copy_number in plan:
        island = islands[island_index]
        co, polygons, layer_values = _card_geometry(island, role, z_bounds, axis_xy, copy_number)
        offset = len(vertices)
        vertices.extend(tuple(from_root @ Vector(v)) for v in co)
        faces.extend(tuple(index+offset for index in face) for face in polygons)
        face_materials.extend([island['material_index']]*len(polygons))
        for name in uvs: uvs[name].extend(layer_values[name])
    mesh = bpy.data.meshes.new(source.name+'__'+VERSION)
    mesh.from_pydata(vertices, [], faces)
    for material in source.materials: mesh.materials.append(material)
    for polygon, material_index in zip(mesh.polygons, face_materials):
        polygon.material_index = material_index; polygon.use_smooth = True
    for name, values in uvs.items():
        layer = mesh.uv_layers.new(name=name)
        for loop in mesh.loops: layer.data[loop.index].uv = values[loop.vertex_index]
    mesh.uv_layers.active_index = list(uvs).index(active_uv)
    mesh.update()
    obj.data = mesh
    if _mesh_signature(source) != before_hash:
        raise RuntimeError('Original PWA mesh changed during a derived-only operation')
    after = [tuple(to_root @ v.co) for v in mesh.vertices]
    after_z = [min(v[2] for v in after), max(v[2] for v in after)]
    if max(abs(after_z[i]-z_bounds[i]) for i in range(2)) > 1e-4:
        raise RuntimeError('PWA refinement changed an established vertical bound')
    return {'role': role, 'object': obj.name, 'source_mesh': source.name,
            'source_geometry_uv_sha256': before_hash, 'derived_geometry_uv_sha256': _mesh_signature(mesh),
            'source_islands': len(islands), 'derived_islands': len(plan),
            'source_vertices': len(source.vertices), 'derived_vertices': len(mesh.vertices),
            'source_triangles': sum(len(p.vertices)-2 for p in source.polygons),
            'derived_triangles': sum(len(p.vertices)-2 for p in mesh.polygons),
            'source_z_bounds': list(z_bounds), 'derived_z_bounds': after_z,
            'uv_layers': list(uvs), 'original_mesh_unchanged': True,
            'material_datablocks_shared_unchanged': [m.name for m in source.materials],
            'derived_normals': 'Recomputed from curved geometry; original normals remain on source mesh'}


def refine_pwa_geometry(palm_root, objects=None):
    """Refine fresh kit PWA instance meshes and return JSON-safe evidence."""
    if palm_root.get('pwa_geometry_recipe') == VERSION:
        return json.loads(palm_root['pwa_geometry_diagnostics_json'])
    path = Path(__file__).resolve().parents[1] / 'assets/nature-palm-kit.glb'
    if hashlib.sha256(path.read_bytes()).hexdigest() != KIT_SHA256:
        raise RuntimeError('PWA geometry adapter requires the locked source kit')
    objects = list(palm_root.children if objects is None else objects)
    foliage = [obj for obj in objects if obj.type == 'MESH' and obj.name.startswith('PWA_Foliage')]
    skirts = [obj for obj in objects if obj.type == 'MESH' and obj.name.startswith('PWA_Skirt')]
    trunks = [obj for obj in objects if obj.type == 'MESH' and obj.name.startswith('PWA_Trunk')]
    if len(foliage) != 1 or len(skirts) != 1 or len(trunks) != 1:
        raise RuntimeError('PWA adapter needs the instance foliage, skirt and trunk together')
    if any(obj.parent != palm_root for obj in foliage+skirts+trunks):
        raise RuntimeError('PWA adapter requires directly parented new instance objects')
    bpy.context.view_layer.update()
    before_transform = [float(v) for row in palm_root.matrix_world for v in row]
    inverse = palm_root.matrix_world.inverted()
    trunk_points = [tuple(inverse @ trunks[0].matrix_world @ v.co) for v in trunks[0].data.vertices]
    trunk_top = max(v[2] for v in trunk_points)
    top_ring = [v for v in trunk_points if v[2] >= trunk_top*.9]
    axis_xy = _mean(top_ring)[:2]
    trunk_hash = _mesh_signature(trunks[0].data)
    changes = [_refine_mesh(foliage[0], palm_root, 'foliage', axis_xy),
               _refine_mesh(skirts[0], palm_root, 'skirt', axis_xy)]
    if before_transform != [float(v) for row in palm_root.matrix_world for v in row]:
        raise RuntimeError('PWA adapter altered the palm-root transform')
    if trunk_hash != _mesh_signature(trunks[0].data):
        raise RuntimeError('PWA adapter altered the original trunk')
    proof = {'schema': VERSION, 'status': RECIPE['status'], 'recipe': RECIPE,
             'source_kit_sha256': KIT_SHA256,
             'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             'palm_root': palm_root.name, 'root_matrix_unchanged': before_transform,
             'native_trunk_axis_xy': list(axis_xy), 'trunk_geometry_uv_sha256': trunk_hash,
             'trunk_unchanged': True, 'parts': changes,
             'reference_frames_for_qa': [270, 309], 'reference_pixels_used': False}
    palm_root['pwa_geometry_recipe'] = VERSION
    palm_root['pwa_geometry_diagnostics_json'] = json.dumps(proof, sort_keys=True, allow_nan=False)
    return proof
