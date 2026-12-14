"""Native-only rear damper ownership split; no source-normal re-encoding.

The licensed source shock mesh contains all four disconnected dampers. Keep
that mesh unchanged and show each source face exactly once through three
Mask partitions. Only the two rear object transforms receive the existing
affine mount maps. This leaves front positions and custom normals untouched.
No production caller exists here; the rear derivative opt-in owns activation.
"""
from array import array
import hashlib
import json
import math
import struct

VERSION = 'V01_R13_REAR_DAMPER_NATIVE_PARTITION_02'
RECEIPT_KEY = 'rear_damper_partition_r02_json'
POINT_ID = 'r13_damper_source_vertex'
CORNER_ID = 'r13_damper_source_corner'
NORMAL_TOLERANCE = 1e-4  # Original R01 threshold, unchanged.
POSITION_TOLERANCE = 1e-5
ROLES = ('front_pair', 'rear_left', 'rear_right')


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _mesh_hashes(mesh):
    mesh.update()
    return {
        'positions': _hash(b''.join(struct.pack('<3f', *v.co) for v in mesh.vertices)),
        'topology': _hash(b''.join(struct.pack('<I', loop.vertex_index) for loop in mesh.loops)),
        'face_sizes': _hash(b''.join(struct.pack('<I', len(p.vertices)) for p in mesh.polygons)),
        'corner_normals': _hash(b''.join(struct.pack('<3f', *n.vector) for n in mesh.corner_normals)),
        'uvs': _hash(b''.join(struct.pack('<2f', *v.uv) for layer in mesh.uv_layers for v in layer.data)),
        'material_indices': _hash(b''.join(struct.pack('<I', p.material_index) for p in mesh.polygons)),
        'smooth_faces': _hash(bytes(p.use_smooth for p in mesh.polygons)),
        'sharp_edges': _hash(bytes(e.use_edge_sharp for e in mesh.edges)),
        'material_slots': [m.name_full if m else None for m in mesh.materials],
    }


def _matrix_values(matrix):
    return [[float(v) for v in row] for row in matrix]


def partition_source_faces(positions_in_root, faces):
    """Pure closed ownership proof, also used by the native verifier."""
    roles = {'rear_left': set(), 'rear_right': set()}
    for i, p in enumerate(positions_in_root):
        if p[1] > .8 and p[0] > .4:
            roles['rear_left'].add(i)
        elif p[1] > .8 and p[0] < -.4:
            roles['rear_right'].add(i)
    roles['front_pair'] = set(range(len(positions_in_root))) - set.union(*roles.values())
    if {k: len(v) for k, v in roles.items()} != {'front_pair': 2372, 'rear_left': 1186, 'rear_right': 1186}:
        raise RuntimeError('Native damper source partition vertex counts changed')
    face_ids = {k: [] for k in ROLES}
    for i, face in enumerate(faces):
        owners = [role for role in ROLES if set(face) <= roles[role]]
        if len(owners) != 1:
            raise RuntimeError('Damper ownership cut crosses a source face')
        face_ids[owners[0]].append(i)
    if any(not face_ids[k] for k in ROLES) or sum(map(len, face_ids.values())) != len(faces):
        raise RuntimeError('Damper ownership has missing or duplicate source faces')
    return roles, face_ids


def apply_native_damper_partition(shock, root, damper_maps):
    """Build three complete source partitions, then verify actual evaluated meshes.

    Source geometry/normal data is never written. Added integer provenance
    attributes and vertex groups survive the native Mask operation and bind
    every evaluated corner back to the original mesh. The exact affine map is
    stored in matrix_parent_inverse, avoiding TRS decomposition of its shear.
    """
    import bpy
    from mathutils import Matrix, Vector
    if root.get(RECEIPT_KEY):
        raise RuntimeError('Native damper partition must be applied exactly once')
    mesh = shock.data
    if shock.modifiers or mesh.shape_keys or mesh.users != 1:
        raise RuntimeError('Damper partition requires its unmodified sole native mesh owner')
    if mesh.attributes.get(POINT_ID) or mesh.attributes.get(CORNER_ID):
        raise RuntimeError('Damper source provenance attributes already exist')
    if (len(mesh.vertices), len(mesh.polygons), len(mesh.loops)) != (4744, 6784, 20352):
        raise RuntimeError('Native damper source topology changed')
    bpy.context.view_layer.update()
    source_matrix = root.matrix_world.inverted() @ shock.matrix_world
    source_points = [source_matrix @ v.co for v in mesh.vertices]
    faces = [tuple(p.vertices) for p in mesh.polygons]
    roles, face_ids = partition_source_faces(source_points, faces)
    before = _mesh_hashes(mesh)
    incoming_world = shock.matrix_world.copy()
    group_names = {role: 'R13 damper source ' + role for role in ROLES}
    if any(shock.vertex_groups.get(name) for name in group_names.values()):
        raise RuntimeError('Damper partition vertex group name already exists')

    # First mutation: provenance/membership only, never positions or normals.
    for name, domain, count in ((POINT_ID, 'POINT', len(mesh.vertices)),
                                (CORNER_ID, 'CORNER', len(mesh.loops))):
        attr = mesh.attributes.new(name=name, type='INT', domain=domain)
        attr.data.foreach_set('value', array('i', range(count)))
    for role in ROLES:
        group = shock.vertex_groups.new(name=group_names[role])
        group.add(sorted(roles[role]), 1.0, 'REPLACE')
    pieces = {'front_pair': shock}
    additions = []
    collection = shock.users_collection[0] if shock.users_collection else bpy.context.scene.collection
    for role in ('rear_left', 'rear_right'):
        ob = shock.copy()
        ob.name = 'V01 R13 ' + role + ' damper source partition'
        collection.objects.link(ob)
        ob.parent = root
        transform = Matrix(damper_maps[role]['linear_root_map']).to_4x4()
        transform.translation = Vector(damper_maps[role]['translation_root_map'])
        ob.matrix_parent_inverse = transform @ source_matrix
        ob.matrix_basis = Matrix.Identity(4)
        pieces[role] = ob
        additions.append(ob)
    expected_matrices = {}
    for role, ob in pieces.items():
        modifier = ob.modifiers.new(name='R13 complete source damper ownership', type='MASK')
        modifier.mode = 'VERTEX_GROUP'
        modifier.vertex_group = group_names[role]
        modifier.invert_vertex_group = False
        modifier.use_smooth = False
        modifier.threshold = .5
        modifier.show_viewport = True
        modifier.show_render = True
        ob['rear_damper_partition_role'] = role
        ob['rear_damper_partition_revision'] = VERSION
        if role == 'front_pair':
            expected = source_matrix
        else:
            transform = Matrix(damper_maps[role]['linear_root_map']).to_4x4()
            transform.translation = Vector(damper_maps[role]['translation_root_map'])
            expected = transform @ source_matrix
        expected_matrices[role] = _matrix_values(expected)
    bpy.context.view_layer.update()
    if max(abs(a - b) for row_a, row_b in zip(shock.matrix_world, incoming_world)
           for a, b in zip(row_a, row_b)) > POSITION_TOLERANCE:
        raise RuntimeError('Damper partition changed front object transform')
    if _mesh_hashes(mesh) != before:
        raise RuntimeError('Damper partition mutated original source geometry/UV/material/normal data')
    receipt = {
        'schema': VERSION, 'source_part': shock.get('sourcePart'),
        'source_mesh_name': mesh.name_full, 'source_mesh_hashes': before,
        'source_matrix_in_root': _matrix_values(source_matrix),
        'objects': {role: ob.name for role, ob in pieces.items()},
        'parents': {role: ob.parent.name if ob.parent else None for role, ob in pieces.items()},
        'group_names': group_names, 'expected_matrices_in_root': expected_matrices,
        'vertex_counts': {role: len(roles[role]) for role in ROLES},
        'face_counts': {role: len(face_ids[role]) for role in ROLES},
        'source_vertex_count': len(mesh.vertices), 'source_face_count': len(mesh.polygons),
        'source_corner_count': len(mesh.loops),
        'source_faces_covered_exactly_once': True,
        'normal_vector_tolerance_unchanged': NORMAL_TOLERANCE,
        'positions_normals_uvs_topology_material_slots_unchanged': True,
        'front_object_transform_unchanged': True,
        'rear_map_method': 'Exact existing affine mount map as object transform; no source-normal setter',
        'source_normals_reencoded': False, 'native_visual_pass': False,
    }
    root[RECEIPT_KEY] = json.dumps(receipt, sort_keys=True)
    proof = verify_native_damper_partition(root)
    receipt['build_evaluated_proof'] = proof
    root[RECEIPT_KEY] = json.dumps(receipt, sort_keys=True)
    return receipt, additions


def verify_native_damper_partition(root):
    """Read-only actual evaluation; call again after saved-scene reopen."""
    import bpy
    from mathutils import Matrix, Vector
    raw = root.get(RECEIPT_KEY)
    if not isinstance(raw, str):
        raise RuntimeError('Missing native damper partition receipt')
    receipt = json.loads(raw)
    if receipt.get('schema') != VERSION or receipt.get('normal_vector_tolerance_unchanged') != NORMAL_TOLERANCE:
        raise RuntimeError('Changed native damper partition schema/normal threshold')
    pieces = {role: bpy.data.objects.get(receipt['objects'][role]) for role in ROLES}
    if any(ob is None or ob.type != 'MESH' for ob in pieces.values()):
        raise RuntimeError('Native damper partition object missing')
    mesh = pieces['front_pair'].data
    if any(ob.data is not mesh for ob in pieces.values()) or _mesh_hashes(mesh) != receipt['source_mesh_hashes']:
        raise RuntimeError('Native damper partitions changed their shared source mesh')
    point_attr, corner_attr = mesh.attributes.get(POINT_ID), mesh.attributes.get(CORNER_ID)
    if (point_attr is None or corner_attr is None or point_attr.domain != 'POINT' or corner_attr.domain != 'CORNER'
        or point_attr.data_type != 'INT' or corner_attr.data_type != 'INT'
        or [x.value for x in point_attr.data] != list(range(len(mesh.vertices)))
        or [x.value for x in corner_attr.data] != list(range(len(mesh.loops)))):
        raise RuntimeError('Native source damper provenance IDs changed')
    matrix = Matrix(receipt['source_matrix_in_root'])
    roles, face_ids = partition_source_faces([matrix @ v.co for v in mesh.vertices],
                                           [tuple(p.vertices) for p in mesh.polygons])
    original_normals = [Vector(n.vector) for n in mesh.corner_normals]
    corner_face = {li: p.index for p in mesh.polygons for li in p.loop_indices}
    bpy.context.view_layer.update()
    inverse = root.matrix_world.inverted()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    records = {}
    all_corners = []
    for role, ob in pieces.items():
        if ob.get('rear_damper_partition_role') != role or ob.get('sourcePart') != receipt['source_part']:
            raise RuntimeError('Native damper partition semantic ownership changed')
        if (ob.parent.name if ob.parent else None) != receipt['parents'][role] or (role != 'front_pair' and ob.parent is not root):
            raise RuntimeError('Native damper partition parenting changed')
        if len(ob.modifiers) != 1:
            raise RuntimeError('Native damper partition must have exactly its source Mask')
        modifier = ob.modifiers[0]
        if (modifier.type != 'MASK' or modifier.mode != 'VERTEX_GROUP'
            or modifier.vertex_group != receipt['group_names'][role]
            or modifier.invert_vertex_group or modifier.use_smooth
            or modifier.threshold != .5 or not modifier.show_render or not modifier.show_viewport):
            raise RuntimeError('Native damper Mask settings changed')
        group = ob.vertex_groups.get(receipt['group_names'][role])
        if group is None:
            raise RuntimeError('Native damper source group missing')
        members = {v.index for v in mesh.vertices for g in v.groups if g.group == group.index and g.weight == 1.0}
        if members != roles[role]:
            raise RuntimeError('Native damper source group is not its complete source partition')
        actual_matrix = inverse @ ob.matrix_world
        expected_matrix = Matrix(receipt['expected_matrices_in_root'][role])
        matrix_error = max(abs(a - b) for aa, bb in zip(actual_matrix, expected_matrix) for a, b in zip(aa, bb))
        if matrix_error > POSITION_TOLERANCE:
            raise RuntimeError('Native damper affine transform changed: ' + role)
        evaluated = ob.evaluated_get(depsgraph)
        evaluated_mesh = evaluated.to_mesh(preserve_all_data_layers=True, depsgraph=depsgraph)
        try:
            points = evaluated_mesh.attributes.get(POINT_ID)
            corners = evaluated_mesh.attributes.get(CORNER_ID)
            if points is None or corners is None:
                raise RuntimeError('Native Mask dropped damper source provenance')
            point_ids = [v.value for v in points.data]
            corner_ids = [v.value for v in corners.data]
            expected_corners = {li for fi in face_ids[role] for li in mesh.polygons[fi].loop_indices}
            if (len(set(point_ids)) != len(point_ids) or set(point_ids) != roles[role]
                or len(set(corner_ids)) != len(corner_ids) or set(corner_ids) != expected_corners):
                raise RuntimeError('Native Mask has missing/duplicate/out-of-partition geometry: ' + role)
            for p in evaluated_mesh.polygons:
                original = tuple(corner_ids[li] for li in p.loop_indices)
                source_face = mesh.polygons[corner_face[original[0]]]
                if (original != tuple(source_face.loop_indices) or p.material_index != source_face.material_index
                    or p.use_smooth != source_face.use_smooth):
                    raise RuntimeError('Native Mask changed damper source winding/material/smooth ownership')
            if [layer.name for layer in evaluated_mesh.uv_layers] != [layer.name for layer in mesh.uv_layers]:
                raise RuntimeError('Native Mask changed damper UV layers')
            uv_error = 0.0
            for source_uv, evaluated_uv in zip(mesh.uv_layers, evaluated_mesh.uv_layers):
                uv_error = max(uv_error, max((evaluated_uv.data[li].uv - source_uv.data[source_li].uv).length
                                             for li, source_li in enumerate(corner_ids)))
            if uv_error != 0.0:
                raise RuntimeError('Native Mask changed damper evaluated source UV values: ' + role + ' error=' + str(uv_error))
            position_error = max((v.co - mesh.vertices[point_ids[v.index]].co).length for v in evaluated_mesh.vertices)
            rows = []
            for li, normal in enumerate(evaluated_mesh.corner_normals):
                source_li = corner_ids[li]
                error = (Vector(normal.vector) - original_normals[source_li]).length
                rows.append((float(error), li, source_li))
            worst = sorted(rows, reverse=True)[:5]
            normal_error = worst[0][0] if worst else 0.0
            if position_error > POSITION_TOLERANCE or normal_error > NORMAL_TOLERANCE:
                diagnostic = {'schema': VERSION, 'role': role, 'position_max_error_m': position_error,
                    'normal_max_vector_error': normal_error, 'normal_threshold': NORMAL_TOLERANCE,
                    'worst_loops': [{'error': e, 'evaluated_loop': li, 'source_loop': si,
                                     'before': list(original_normals[si]),
                                     'after': list(evaluated_mesh.corner_normals[li].vector)} for e, li, si in worst]}
                print('R13_DAMPER_PARTITION_FAILURE ' + json.dumps(diagnostic, sort_keys=True), flush=True)
                raise RuntimeError('Native damper evaluated geometry/normal preservation failed: ' + json.dumps(diagnostic, sort_keys=True))
            all_corners.extend(corner_ids)
            records[role] = {'object_name': ob.name, 'vertices': len(point_ids),
                'polygons': len(evaluated_mesh.polygons), 'corners': len(corner_ids),
                'source_corner_ids_sha256': _hash(b''.join(struct.pack('<I', i) for i in corner_ids)),
                'position_max_error_m': float(position_error), 'normal_max_vector_error': normal_error,
                'uv_max_error': float(uv_error), 'source_smooth_flags_unchanged': True,
                'matrix_max_error': float(matrix_error), 'source_faces_covered_once': True}
        finally:
            evaluated.to_mesh_clear()
    if len(all_corners) != len(mesh.loops) or set(all_corners) != set(range(len(mesh.loops))):
        raise RuntimeError('Native damper combined partitions lost or duplicated source corners')
    return {'schema': VERSION, 'verification': 'ACTUAL_EVALUATED_NATIVE_MASK_PARTITIONS',
            'source_data_hashes_match': True, 'source_faces_covered_exactly_once': True,
            'front_normal_max_vector_error': records['front_pair']['normal_max_vector_error'],
            'normal_vector_tolerance_unchanged': NORMAL_TOLERANCE, 'partitions': records,
            'native_visual_pass': False}
