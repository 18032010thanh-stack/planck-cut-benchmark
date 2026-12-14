"""Bounded clean-state repair of mirrored E46 caliper face winding.

The source's physical-right calipers have inward triangle winding opposite
their supplied outward corner normals.  The existing native wheel repair
already handles the separate spinning wheel mesh; its stationary caliper
siblings were omitted.  Native source/normal guards precede any mutation.
No position, material, UV, transform, light, or camera correction is made.
"""
from pathlib import Path
import hashlib
import json
import math
import struct


SCHEMA = 'V01_CLEAN_CALIPER_WINDING_R12_01'
ASSET_PATH = Path(__file__).resolve().parents[1]/'assets/road-bmw-m3-e46.glb'
ASSET_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
SOURCE_MATERIAL = 'Car_Paint_-_All_Colors_-_Calipers.001'
OPPOSED_DOT_LIMIT = -.25
# H36 actual four-wheel receipts show re-encoded custom-normal error up to
# .007571627 vector length.  This bounded .008 allowance is quantization,
# not permission to replace supplied normals by smooth/face normals.
NORMAL_VECTOR_LIMIT = .008
SOURCE_POSITION_LIMIT_M = 1e-6
OBJECT_RECORD_KEY = 'r12_clean_caliper_winding_json'
SOURCES = {
    'front_left': ('Object_98/Brake Caliper.000_48/Empty_54/GLTF_SceneRootNode/root/Sketchfab_model', 446, 792, 0),
    'front_right': ('Object_116/Brake Caliper.001_57/Empty.001_63/GLTF_SceneRootNode/root/Sketchfab_model', 443, 786, 777),
    'rear_left': ('Object_219/Brake Caliper.002_107/GLTF_SceneRootNode/root/Sketchfab_model', 443, 786, 0),
    'rear_right': ('Object_236/Brake Caliper.003_115/GLTF_SceneRootNode/root/Sketchfab_model', 437, 774, 766),
}


def _sha_points(points):
    return hashlib.sha256(b''.join(struct.pack('<3f', *p) for p in points)).hexdigest()


def _source_contracts():
    """Pure, stride-aware read of only the four hash-locked source islands."""
    raw = ASSET_PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ASSET_SHA256:
        raise RuntimeError('Caliper correction requires the exact reviewed E46 source GLB')
    magic, version, total = struct.unpack_from('<4sII', raw)
    if magic != b'glTF' or version != 2 or total != len(raw):
        raise RuntimeError('Unexpected caliper source GLB container')
    chunks = {}; offset = 12
    while offset < len(raw):
        length, kind = struct.unpack_from('<II', raw, offset); offset += 8
        if kind in chunks or offset+length > len(raw):
            raise RuntimeError('Invalid or repeated GLB chunk')
        chunks[kind] = raw[offset:offset+length]; offset += length
    document = json.loads(chunks[0x4E4F534A])
    binary = chunks[0x004E4942]

    def accessor(index):
        record = document['accessors'][index]
        if record.get('sparse') or record.get('normalized'):
            raise RuntimeError('Caliper source accessor contract changed')
        view = document['bufferViews'][record['bufferView']]
        if view.get('buffer', 0) != 0:
            raise RuntimeError('Caliper source requires its one embedded GLB buffer')
        dimensions = {'SCALAR':1, 'VEC3':3}[record['type']]
        code = {5123:'H', 5125:'I', 5126:'f'}[record['componentType']]
        size = struct.calcsize('<'+code*dimensions)
        stride = view.get('byteStride', size)
        start = view.get('byteOffset', 0)+record.get('byteOffset', 0)
        if stride < size or start+stride*(record['count']-1)+size > len(binary):
            raise RuntimeError('Caliper source accessor exceeds its buffer')
        return [struct.unpack_from('<'+code*dimensions, binary, start+i*stride)
                for i in range(record['count'])]

    result = {}
    for physical, (source_part, vertex_count, face_count, opposed_count) in SOURCES.items():
        nodes = [node for node in document['nodes']
                 if node.get('extras', {}).get('sourcePart') == source_part]
        if len(nodes) != 1:
            raise RuntimeError('Caliper source island is missing or duplicated: '+physical)
        node = nodes[0]
        if any(key in node for key in ('matrix', 'translation', 'rotation', 'scale')):
            raise RuntimeError('Caliper mesh-local source transform changed')
        primitives = document['meshes'][node['mesh']]['primitives']
        if len(primitives) != 1:
            raise RuntimeError('Caliper source material islands changed')
        primitive = primitives[0]
        if (primitive.get('mode', 4) != 4 or
                document['materials'][primitive['material']]['name'] != SOURCE_MATERIAL or
                set(primitive['attributes']) != {'POSITION', 'NORMAL'}):
            raise RuntimeError('Caliper source geometry/material/UV schema changed')
        convert = lambda p:(p[0], -p[2], p[1])
        positions = tuple(convert(p) for p in accessor(primitive['attributes']['POSITION']))
        normals = tuple(convert(p) for p in accessor(primitive['attributes']['NORMAL']))
        indices = [row[0] for row in accessor(primitive['indices'])]
        faces = tuple(tuple(indices[i:i+3]) for i in range(0, len(indices), 3))
        if len(positions) != vertex_count or len(faces) != face_count or len(normals) != vertex_count:
            raise RuntimeError('Caliper source vertex/triangle count changed: '+physical)
        keys = tuple(tuple(sorted(face)) for face in faces)
        if len(set(keys)) != face_count or any(len(set(face)) != 3 for face in faces):
            raise RuntimeError('Caliper source contains unreviewed duplicate/degenerate index triangles')
        result[physical] = {'source_part':source_part, 'positions':positions, 'normals':normals,
                            'faces':faces, 'face_keys':keys,
                            'expected_source_opposed_faces':opposed_count,
                            'position_sha256':_sha_points(positions)}
    return result


def _state(mesh):
    """Native before/after state; every normal stays tied to its same corner."""
    mesh.update()
    return {
        'position_sha256':_sha_points(tuple(vertex.co) for vertex in mesh.vertices),
        'faces':tuple(tuple(poly.vertices) for poly in mesh.polygons),
        'materials':tuple(mesh.materials),
        'material_indices':tuple(poly.material_index for poly in mesh.polygons),
        'smooth':tuple(poly.use_smooth for poly in mesh.polygons),
        'uv':tuple((layer.name, tuple(tuple(value.uv) for value in layer.data)) for layer in mesh.uv_layers),
        'normals':{(poly.index, mesh.loops[li].vertex_index):tuple(mesh.corner_normals[li].vector)
                   for poly in mesh.polygons for li in poly.loop_indices},
        'has_custom_normals':bool(mesh.has_custom_normals),
    }


def _opposed(mesh):
    from mathutils import Vector
    result = []
    for poly in mesh.polygons:
        average = sum((Vector(mesh.corner_normals[li].vector) for li in poly.loop_indices), Vector())
        if average.length > 1e-8 and average.normalized().dot(poly.normal) < OPPOSED_DOT_LIMIT:
            result.append(poly.index)
    return result


def _same_cycle(actual, expected):
    return any(actual == expected[i:]+expected[:i] for i in range(3))


def _edge_winding(faces):
    edges = {}
    for face in faces:
        for a, b in zip(face, face[1:]+face[:1]):
            edges.setdefault(tuple(sorted((a,b))), []).append(a < b)
    return {'boundary_edges':int(sum(len(values)==1 for values in edges.values())),
            'two_face_edges':int(sum(len(values)==2 for values in edges.values())),
            'nonmanifold_edges':int(sum(len(values)>2 for values in edges.values())),
            'same_direction_two_face_edges':int(sum(len(values)==2 and values[0]==values[1]
                                                     for values in edges.values()))}


def _signed_volume(positions, faces):
    value = 0.
    for a, b, c in faces:
        x,y,z = positions[a]; u,v,w = positions[b]; r,s,t = positions[c]
        value += x*(v*t-w*s)+y*(w*r-u*t)+z*(u*s-v*r)
    return value/6.


def _reverse_coherent_native_shell(obj, before):
    """Reuse the verified bmesh/corner correspondence mechanism, whole shell.

    The original per-face dot threshold misses 9/8 nearly tangent faces on
    these mirrored shells and introduces 25/24 inconsistent shared edges.
    Selection must therefore follow the proven coherent source orientation.
    """
    import bmesh
    mesh = obj.data
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh); bm.faces.ensure_lookup_table()
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    if len(mesh.polygons) != len(before['faces']):
        raise RuntimeError('Caliper reversal changed the source polygon count')
    restored = [None]*len(mesh.loops)
    for poly in mesh.polygons:
        if set(poly.vertices) != set(before['faces'][poly.index]):
            raise RuntimeError('Caliper reversal reordered source faces')
        for li in poly.loop_indices:
            restored[li] = before['normals'][(poly.index, mesh.loops[li].vertex_index)]
    mesh.normals_split_custom_set(restored)
    mesh.update()


def refine_clean_caliper_normals(vehicle):
    """Return native receipt; clean state only, no scene custom-property writes.

    Root integration: call once after build_vehicle returns, then place the
    result in the frame receipt.  Do not call this on a new guessed primitive.
    Already-aligned imported geometry is recorded and left unmodified.
    """
    if vehicle['root'].get('vehicle_state') != 'clean':
        return {'schema':SCHEMA, 'applied':False, 'reason':'CLEAN_STATE_ONLY'}
    import numpy as np
    from .vehicle import _source_material_name
    contracts = _source_contracts()
    candidates = [obj for obj in vehicle['objects'] if obj.type == 'MESH'
                  and obj.get('transportPart') == 'wheel-caliper']
    if len(candidates) != 4 or len({obj.data.as_pointer() for obj in candidates}) != 4:
        raise RuntimeError('Expected four distinct original native caliper meshes')
    by_source = {obj.get('sourcePart'):obj for obj in candidates}
    if set(by_source) != {row['source_part'] for row in contracts.values()}:
        raise RuntimeError('Native caliper source identity set changed')
    records = []
    # Validate all four before mutating any of them.
    prepared = []
    for physical, source in contracts.items():
        obj = by_source[source['source_part']]; mesh = obj.data
        if obj.get(OBJECT_RECORD_KEY):
            raise RuntimeError('Caliper winding correction may run only once in a fresh frame')
        before = _state(mesh)
        points = np.array([tuple(vertex.co) for vertex in mesh.vertices], dtype=float)
        expected = np.array(source['positions'], dtype=float)
        if (len(points) != len(expected) or len(mesh.polygons) != len(source['faces'])
                or len(mesh.loops) != 3*len(source['faces']) or len(mesh.uv_layers)
                or not before['has_custom_normals']):
            raise RuntimeError('Imported caliper topology/UV/normal contract changed: '+physical)
        if (not np.isfinite(points).all() or
                not all(math.isfinite(value) for normal in before['normals'].values() for value in normal)):
            raise RuntimeError('Caliper geometry/normals contain nonfinite values: '+physical)
        position_error = float(np.max(np.abs(points-expected)))
        if position_error > SOURCE_POSITION_LIMIT_M:
            raise RuntimeError('Native caliper positions do not match source: '+physical)
        if set(tuple(sorted(face)) for face in before['faces']) != set(source['face_keys']):
            raise RuntimeError('Imported caliper face correspondence changed: '+physical)
        source_faces = {tuple(sorted(face)):face for face in source['faces']}
        orientation = set()
        for face in before['faces']:
            original = source_faces[tuple(sorted(face))]
            if _same_cycle(face, original):
                orientation.add(1)
            elif _same_cycle(face, original[::-1]):
                orientation.add(-1)
            else:
                raise RuntimeError('Native caliper triangle orientation cannot be mapped to source')
        source_is_mirrored = physical.endswith('right')
        if len(orientation) != 1 or (not source_is_mirrored and orientation != {1}):
            raise RuntimeError('Caliper shell has an unreviewed mixed/global orientation: '+physical)
        reverse_shell = source_is_mirrored and orientation == {1}
        edge_before = _edge_winding(before['faces'])
        if edge_before['same_direction_two_face_edges'] or edge_before['nonmanifold_edges']:
            raise RuntimeError('Native caliper shell orientation is not coherent: '+physical)
        if (len(mesh.materials) != 1 or _source_material_name(mesh.materials[0]) != SOURCE_MATERIAL
                or any(index != 0 for index in before['material_indices'])):
            raise RuntimeError('Caliper material binding differs from reviewed source: '+physical)
        source_normal_error = max(math.dist(normal, source['normals'][vertex])
                                  for (_, vertex), normal in before['normals'].items())
        if source_normal_error > NORMAL_VECTOR_LIMIT:
            raise RuntimeError('Native supplied caliper normals differ from source: '+physical)
        opposed = _opposed(mesh)
        expected_opposed = source['expected_source_opposed_faces'] if reverse_shell else 0
        if len(opposed) != expected_opposed:
            raise RuntimeError('Native caliper orientation differs from source or an already-aligned import: '+physical)
        transform = tuple(value for row in obj.matrix_world for value in row)
        prepared.append((physical, obj, source, before, opposed, position_error, source_normal_error,
                         transform, reverse_shell, edge_before))
    for physical, obj, source, before, opposed, position_error, source_normal_error, transform, reverse_shell, edge_before in prepared:
        if reverse_shell:
            _reverse_coherent_native_shell(obj, before)
        after = _state(obj.data)
        if any(before[key] != after[key] for key in
               ('position_sha256', 'materials', 'material_indices', 'smooth', 'uv', 'has_custom_normals')):
            raise RuntimeError('Caliper winding changed a protected attribute: '+physical)
        selected = set(range(len(before['faces']))) if reverse_shell else set()
        for index, (old, new) in enumerate(zip(before['faces'], after['faces'])):
            expected = old[::-1] if index in selected else old
            if not _same_cycle(new, expected):
                raise RuntimeError('Caliper repair changed more than selected face orientation: '+physical)
        if set(before['normals']) != set(after['normals']):
            raise RuntimeError('Caliper corner identity changed: '+physical)
        edge_after = _edge_winding(after['faces'])
        if edge_before != edge_after:
            raise RuntimeError('Caliper correction changed shell edge topology/orientation coherence: '+physical)
        positions = tuple(tuple(vertex.co) for vertex in obj.data.vertices)
        volume_before = _signed_volume(positions, before['faces'])
        volume_after = _signed_volume(positions, after['faces'])
        if volume_after <= 0 or abs(abs(volume_before)-volume_after) > 1e-10:
            raise RuntimeError('Caliper shell reversal did not preserve its oriented volume magnitude: '+physical)
        normal_error = max(math.dist(value, after['normals'][key])
                           for key, value in before['normals'].items())
        if (not all(math.isfinite(value) for normal in after['normals'].values() for value in normal)
                or not math.isfinite(normal_error) or normal_error > NORMAL_VECTOR_LIMIT or _opposed(obj.data)
                or transform != tuple(value for row in obj.matrix_world for value in row)):
            raise RuntimeError('Caliper supplied normals were not preserved/aligned: '+physical)
        record = {
            'physical_side':physical, 'object':obj.name, 'source_part':source['source_part'],
            'vertices':len(obj.data.vertices), 'triangles':len(obj.data.polygons),
            'source_position_sha256':source['position_sha256'],
            'native_position_sha256_unchanged':before['position_sha256'],
            'native_source_position_max_abs_error_m':position_error,
            'native_source_corner_normal_max_vector_error_before':source_normal_error,
            'opposed_faces_before':len(opposed), 'opposed_faces_after':0,
            'flipped_face_indices':sorted(selected),
            'whole_source_mirrored_shell_reversed':reverse_shell,
            'shell_edge_audit_before':edge_before, 'shell_edge_audit_after':edge_after,
            'signed_volume_m3_before':volume_before, 'signed_volume_m3_after':volume_after,
            'normal_corner_correspondence_preserved':True,
            'normal_corner_max_vector_error':normal_error,
            'normal_quantization_vector_limit':NORMAL_VECTOR_LIMIT,
            'only_selected_triangle_winding_changed':True,
            'positions_UV_materials_smooth_flags_custom_normal_flag_unchanged':True,
            'native_import_already_aligned_no_mutation':not reverse_shell,
            'normal_restoration_method':'Verified wheel bmesh reverse/corner-identity restoration mechanism; source-coherent whole-shell selection',
        }
        obj[OBJECT_RECORD_KEY] = json.dumps(record, sort_keys=True)
        records.append(record)
    return {
        'schema':SCHEMA, 'applied':any(row['opposed_faces_before'] for row in records),
        'source_sha256':ASSET_SHA256,
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'state':'clean', 'calipers':records,
        'all_four_native_calipers_checked':True,
        'new_materials_created':0, 'material_or_light_values_changed':False,
        'positions_and_projection_unchanged':True,
        'visual_pass':False, 'motion_pass':False,
        'status':'NATIVE_CONSTRUCTION_CHECKED_VISUAL_AND_MOTION_QA_PENDING',
    }
