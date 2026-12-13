"""Reversible Washington-palm refinement derived from the locked CC0 kit.

Call ``refine_pwa_geometry(root, objects)`` on the new instances returned by
the PWA branch of common.palm, after its object matrices are established.
Only those objects' mesh datablocks are replaced.  Original kit meshes,
trunk geometry, atlas images, material nodes and root transforms stay intact.
The articulated fronds are a candidate for the real F69/F270/F309/F329/F483
views.  The previous widened, duplicated crown failed the actual R06 views.
"""
import hashlib
import json
import math
from pathlib import Path
import struct

import bpy
from mathutils import Vector


KIT_SHA256 = '28175de1f330404e3c1875267f4685839d467badb1ae859f569a5a89947638df'
VERSION = 'PWA_ARTICULATED_FAN_SKIRT_V2'
RECIPE = {
    'version': VERSION,
    'replaces': 'PWA_SOURCE_FAN_CUP_V1',
    'previous_actual_qa': 'R06 F309/F329 VISUAL_FAIL: repeated flat saucer layers and disconnected skirt',
    'root_cause': 'Whole-frond length was mistaken for fan-blade length; widening already broad blades and duplicating unchanged horizontal planes amplified the wrong silhouette.',
    'fan_blade_width_multiplier_range': [1.04, 1.16],
    'fan_centerline_horizontal_multiplier': .84,
    'fan_articulation': 'Keep each original attachment; bend the broad blade down after the narrow petiole, with native radial folds and unequal drooping edges.',
    'fan_hinge_source_row_fraction': 1/3,
    'fan_blade_bend_degrees_range': [35., 53.],
    'fan_original_islands': 30,
    'fan_added_islands': 0,
    'original_top_spear_preserved': True,
    'skirt_width_multiplier': 1.16,
    'skirt_petiole_length_fraction': .10,
    'skirt_articulation': 'Compress only the long narrow petiole segment, then bow the dead fan outward and taper its hanging tip toward the trunk.',
    'skirt_original_islands': 18,
    'skirt_added_islands': 0,
    'longitudinal_rows': 13,
    'transverse_columns': 17,
    'uv_rule': 'Piecewise-linear interpolation of every original UV layer; every original row and left/centre/right UV sample is retained',
    'source_atlas_material_and_trunk': 'Unmodified',
    'vertical_bounds': 'Original overall tree height retained by the original spear; articulated green tips may overlap the dead skirt. No per-vertex height clipping.',
    'status': 'CANDIDATE_PENDING_F69_F270_F309_F329_F483_GITHUB_CAMERA_QA',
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


def _rotate(vector, axis, radians):
    c, s = math.cos(radians), math.sin(radians)
    return _add(_add(_mul(vector, c), _mul(_cross(axis, vector), s)),
                _mul(axis, _dot(axis, vector)*(1-c)))


def _row_at(rows, fraction):
    fraction = max(0., min(1., fraction))*(len(rows)-1)
    i = min(len(rows)-2, int(fraction)); t = fraction-i
    return {'co': [_add(_mul(a, 1-t), _mul(b, t)) for a, b in zip(rows[i]['co'], rows[i+1]['co'])],
            'uv': {name: [tuple(a[j]*(1-t)+b[j]*t for j in range(2))
                          for a, b in zip(rows[i]['uv'][name], rows[i+1]['uv'][name])]
                   for name in rows[i]['uv']}}


def _card_geometry(island, role, z_bounds, axis_xy, island_index=0, is_spear=False):
    """Articulate source-textured anatomy without moving petiole attachments.

    This is pure geometry/UV arithmetic.  It does not create new leaf images,
    choose a camera-facing orientation, or clamp broad fans to flat Z planes.
    """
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
    direction = _sub(centres[-1], petiole)
    frond_length = math.sqrt(_dot(direction, direction))
    radial = _unit((direction[0], direction[1], 0.))
    bend_axis = _cross((0., 0., 1.), radial)
    hinge_fraction = 1/3
    hinge = _mean(_row_at(rows, hinge_fraction)['co'])
    # The highest source fan is the emerging spear. Its coordinates preserve
    # the established tree top without flattening any other frond tip.
    keep_spear = role == 'foliage' and is_spear
    elevation = math.degrees(math.atan2(direction[2], math.hypot(*direction[:2])))
    bend = math.radians(35.+18.*math.exp(-((elevation-20.)/35.)**2))
    width_factor = 1.10+.06*math.sin(island_index*2.399963)
    source_normal = island['normal']
    rows_count, columns_count = 13, 17
    vertices, uvs = [], {name: [] for name in rows[0]['uv']}
    for row_index in range(rows_count):
        t = row_index/(rows_count-1)
        row = _row_at(rows, t)
        source_centre = _mean(row['co'])
        blade = max(0., min(1., (t-hinge_fraction)/(1-hinge_fraction)))
        angle = bend*_smooth(blade)
        if role == 'foliage':
            relative = _sub(source_centre, petiole)
            hinge_relative = _sub(hinge, petiole)
            compressed = (relative[0]*.84, relative[1]*.84, relative[2])
            hinge_compressed = (hinge_relative[0]*.84, hinge_relative[1]*.84, hinge_relative[2])
            centre = _add(petiole, _add(hinge_compressed,
                          _rotate(_sub(compressed, hinge_compressed), bend_axis, angle)))
            multiplier = 1+(width_factor-1)*_smooth(blade/.35)
            normal = _rotate(source_normal, bend_axis, angle)
        else:
            # The original dead-frond image has a narrow petiole in its first
            # third. Shortening that part of the geometry brings its broad
            # fan up to the crown, rather than leaving a naked stem gap.
            distance_fraction = .10*t/hinge_fraction if t<=hinge_fraction else .10+.90*blade
            centre = _mean(_row_at(rows, distance_fraction)['co'])
            root_radius = math.hypot(petiole[0]-axis_xy[0], petiole[1]-axis_xy[1])
            crown_spread = .58*(.92+.08*math.sin(island_index*2.399963))
            radius = root_radius+crown_spread*math.sin(math.pi*t)**.80+.12*t
            trunk_radial = _unit((petiole[0]-axis_xy[0], petiole[1]-axis_xy[1], 0.))
            centre = (axis_xy[0]+trunk_radial[0]*radius,
                      axis_xy[1]+trunk_radial[1]*radius, centre[2])
            multiplier = (1+.16*_smooth(t/.25))*(1-.38*_smooth((t-.65)/.35))
            normal = source_normal
        half_width = .5*math.sqrt(_dot(_sub(row['co'][2], row['co'][0]), _sub(row['co'][2], row['co'][0])))
        for column in range(columns_count):
            s = 2*column/(columns_count-1)-1
            segment = 0 if s <= 0 else 1
            blend = s+1 if s <= 0 else s
            source = tuple(row['co'][segment][i]*(1-blend) + row['co'][segment+1][i]*blend for i in range(3))
            offset = _sub(source, source_centre)
            if role == 'foliage':offset = _rotate(offset, bend_axis, angle)
            point = _add(centre, _mul(offset, multiplier))
            if role == 'foliage':
                fold = .10*half_width*math.sin(s*math.pi*4)*math.sin(math.pi*blade)
                point = _add(point, _mul(normal, fold))
                # Unequal outer wings sag into the skirt. Texture alpha still
                # supplies the source fan's real serrated outline and holes.
                sag = .075*frond_length*blade**2*abs(s)**1.5*(1+.20*math.sin(island_index*1.71+s*4.3))
                point = _add(point, (0.,0.,-sag))
            else:
                fold = .075*half_width*math.sin(s*math.pi*4)*math.sin(math.pi*t)
                point = _add(point, _mul(normal, fold))
            if keep_spear or row_index==0:point=source
            vertices.append(point)
            for name, values in row['uv'].items():
                uvs[name].append(tuple(values[segment][i]*(1-blend)+values[segment+1][i]*blend for i in range(2)))
    faces = []
    reverse = False
    for row_index in range(rows_count-1):
        for column in range(columns_count-1):
            a = row_index*columns_count+column
            face = (a, a+1, a+1+columns_count, a+columns_count)
            if not faces:
                normal = _cross(_sub(vertices[face[1]], vertices[face[0]]),
                                _sub(vertices[face[2]], vertices[face[0]]))
                reference = island['normal']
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
    plan = list(range(len(islands)))
    spear_index = max(plan, key=lambda i: max(v[2] for row in islands[i]['rows'] for v in row['co']))
    vertices, faces, face_materials = [], [], []
    uvs = {layer.name: [] for layer in source.uv_layers}
    for island_index in plan:
        island = islands[island_index]
        co, polygons, layer_values = _card_geometry(island, role, z_bounds, axis_xy, island_index,
                                                   is_spear=role=='foliage' and island_index==spear_index)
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
    if role=='foliage' and abs(after_z[1]-z_bounds[1])>1e-4:
        raise RuntimeError('PWA articulation changed the established spear/tree top')
    if role=='skirt' and max(abs(after_z[i]-z_bounds[i]) for i in range(2))>1e-4:
        raise RuntimeError('PWA skirt articulation changed an established vertical bound')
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
             'reference_frames_for_qa': [69, 270, 309, 329, 483], 'reference_pixels_used': False}
    palm_root['pwa_geometry_recipe'] = VERSION
    palm_root['pwa_geometry_diagnostics_json'] = json.dumps(proof, sort_keys=True, allow_nan=False)
    return proof
