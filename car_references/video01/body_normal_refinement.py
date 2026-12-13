"""Bounded clean E46 door shading repair; no geometric body alteration.

The F0 GitHub render shows a bright triangle aligned with source door face 18.
Its rolled-seam corner normal is 31.78 degrees from that broad outer face.
The connected crease-fan candidate reduces this corner to 1.59 degrees while
retaining the source crease. F438 is a second real-view check, not evidence
for changing the other body panels. Roof-wide recomputation was rejected.

The source is BMW M3 E46 by Marcio Meireles / MMC Works, CC-BY-4.0; attribution
and the locked source file remain in the project asset manifest. This helper
derives corner normals for its two original door islands only. It must run
after build_vehicle(), and needs GitHub F0/F438 image verification.
"""

import hashlib
import json
import struct
from pathlib import Path


SOURCE_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
SOURCE_PART = 'Object_12/door_4/GLTF_SceneRootNode/root/Sketchfab_model'
SOURCE_MESH_INDEX = 4
SOURCE_BODY_TOPOLOGY = (5889, 8117, 24351)  # vertices, triangles, corners
SCHEMA = 'V01_CLEAN_DOOR_NORMAL_REFINEMENT_V1'
BOUND_TOLERANCE_M = 0.0001
MAX_UNSELECTED_ENCODING_VECTOR_ERROR = 0.001
DOOR_SIGNATURES = (
    {
        'label': 'driver_door', 'vertices': 161, 'triangles': 231,
        'bounds': (
            (0.7515288591384888, -0.8398758769035339, 0.28503134846687317),
            (0.8657156825065613, 0.4960888624191284, 0.9266464710235596),
        ),
    },
    {
        'label': 'passenger_door', 'vertices': 182, 'triangles': 229,
        'bounds': (
            (-0.8657849431037903, -0.8400766253471375, 0.2853488028049469),
            (-0.7515287399291992, 0.4961434602737427, 0.9252496957778931),
        ),
    },
)


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _select_source_body(objects):
    """Disambiguate the original body from copies retaining its glTF extras.

    _add_source_roof_lining uses Object.copy(), which retains sourcePart while
    reducing the mesh to an inset roof island. Match the locked mesh-4 topology
    as well as its exact source tag; never choose by mutable Blender name.
    """
    tagged = [obj for obj in objects
              if obj.type == 'MESH' and obj.get('sourcePart') == SOURCE_PART]
    candidates, evidence = [], []
    for obj in tagged:
        mesh = obj.data
        counts = (len(mesh.vertices), len(mesh.polygons), len(mesh.loops))
        matches = (counts == SOURCE_BODY_TOPOLOGY and
                   all(len(poly.vertices) == 3 for poly in mesh.polygons))
        evidence.append({'object': obj.name, 'mesh': mesh.name,
                         'topology_counts': list(counts),
                         'matches_original_body_topology': matches,
                         'derivation': obj.get('derivation')})
        if matches:
            candidates.append(obj)
    if len(candidates) != 1:
        raise RuntimeError('Expected one original E46 paintbody with locked '
                           'mesh-4 topology: ' + json.dumps(evidence, sort_keys=True))
    return candidates[0], {
        'source_mesh_index': SOURCE_MESH_INDEX,
        'expected_topology_counts': list(SOURCE_BODY_TOPOLOGY),
        'same_source_tag_candidates': evidence,
        'original_body_matches': len(candidates),
    }


def _door_islands(car_points, edges, polygon_vertices):
    """Select exact connected source islands without relying on import IDs."""
    adjacent = [set() for _ in car_points]
    for a, b in edges:
        adjacent[a].add(b)
        adjacent[b].add(a)
    seen, matches = set(), {}
    for start in range(len(car_points)):
        if start in seen:
            continue
        stack, ids = [start], []
        seen.add(start)
        while stack:
            index = stack.pop()
            ids.append(index)
            for other in adjacent[index]:
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        possible = [row for row in DOOR_SIGNATURES if len(ids) == row['vertices']]
        if not possible:
            continue
        bounds = [[min(car_points[i][axis] for i in ids) for axis in range(3)],
                  [max(car_points[i][axis] for i in ids) for axis in range(3)]]
        for signature in possible:
            error = max(abs(bounds[end][axis] - signature['bounds'][end][axis])
                        for end in range(2) for axis in range(3))
            if error > BOUND_TOLERANCE_M:
                continue
            vertices = set(ids)
            faces = [i for i, face in enumerate(polygon_vertices)
                     if face and face[0] in vertices]
            if (len(faces) != signature['triangles'] or
                    any(len(polygon_vertices[i]) != 3 or
                        not set(polygon_vertices[i]) <= vertices for i in faces)):
                raise RuntimeError('Audited E46 door topology differs from the locked source')
            label = signature['label']
            if label in matches:
                raise RuntimeError('More than one mesh island matches the same source door')
            matches[label] = {
                'label': label, 'vertices': sorted(ids), 'faces': faces,
                'bounds_car_m': bounds, 'source_bound_max_error_m': error,
            }
    if set(matches) != {row['label'] for row in DOOR_SIGNATURES}:
        raise RuntimeError('Could not isolate both exact original clean E46 door panels')
    return [matches[row['label']] for row in DOOR_SIGNATURES]


def _mesh_fingerprints(mesh):
    """Hash preserved data independently of the intentionally changed normals."""
    position = b''.join(struct.pack('<3f', *v.co) for v in mesh.vertices)
    topology = bytearray(struct.pack('<4I', len(mesh.vertices), len(mesh.edges),
                                     len(mesh.loops), len(mesh.polygons)))
    for edge in mesh.edges:
        topology.extend(struct.pack('<2I', *edge.vertices))
    for loop in mesh.loops:
        topology.extend(struct.pack('<2I', loop.vertex_index, loop.edge_index))
    for poly in mesh.polygons:
        topology.extend(struct.pack('<2I', poly.loop_start, poly.loop_total))
    uv = bytearray()
    uv.extend(struct.pack('<i', mesh.uv_layers.active_index))
    for layer in mesh.uv_layers:
        name = layer.name.encode('utf-8')
        uv.extend(struct.pack('<I', len(name)))
        uv.extend(name)
        uv.extend(struct.pack('<?', layer.active_render))
        for value in layer.data:
            uv.extend(struct.pack('<2f', *value.uv))
    materials = {
        'slots': [(mat.name, int(mat.as_pointer())) if mat else None
                  for mat in mesh.materials],
        'polygon_indices': [poly.material_index for poly in mesh.polygons],
    }
    return {
        'position_sha256': _sha256(position),
        'topology_sha256': _sha256(topology),
        'uv_sha256': _sha256(uv),
        'material_slots_and_assignments_sha256': _sha256(
            json.dumps(materials, sort_keys=True).encode('utf-8')),
        'polygon_smoothing_sha256': _sha256(bytes(
            int(poly.use_smooth) for poly in mesh.polygons)),
    }


def refine_clean_door_normals(vehicle):
    """Repair only the two clean source door islands and return native proof.

    Dirty and repair vehicles are exact no-ops. The input vehicle dictionary
    receives ``diagnostics['clean_door_normal_refinement']`` for a clean car;
    its root's existing diagnostic JSON is refreshed. This does not declare an
    asset or a visual pass. Native F0/F438 must still be inspected.
    """
    root = vehicle['root']
    state = root.get('vehicle_state')
    if state != 'clean':
        return {'schema': SCHEMA, 'state': state, 'status': 'SKIPPED_NON_CLEAN',
                'vehicle_mutated': False}
    if vehicle.get('source_sha256') != SOURCE_SHA256:
        raise RuntimeError('Door normal refinement requires the locked E46 source')
    module_sha = _sha256(Path(__file__).read_bytes())
    diagnostics = vehicle.setdefault('diagnostics', {})
    existing = diagnostics.get('clean_door_normal_refinement')
    if existing:
        if existing.get('module_sha256') != module_sha:
            raise RuntimeError('Rebuild the vehicle before applying another door-normal revision')
        return existing
    obj, source_selection = _select_source_body(vehicle['objects'])

    import numpy as np
    from .vehicle import _connected_crease_corner_normals

    mesh = obj.data
    mesh.update()
    car_matrix = root.matrix_world.inverted() @ obj.matrix_world
    car_points = [tuple(car_matrix @ v.co) for v in mesh.vertices]
    polygons = [tuple(poly.vertices) for poly in mesh.polygons]
    islands = _door_islands(car_points, [tuple(e.vertices) for e in mesh.edges], polygons)
    fingerprint_before = _mesh_fingerprints(mesh)
    matrix_before = tuple(value for row in obj.matrix_world for value in row)
    normal_before = np.array([n.vector[:] for n in mesh.corner_normals], dtype=float)
    normal_targets = normal_before.copy()
    edge_sharp_before = [bool(e.use_edge_sharp) for e in mesh.edges]
    selected_loops, selected_edges, selected_vertices = set(), set(), set()
    panel_records = []

    for island in islands:
        ids = island['vertices']
        inverse_ids = {value: index for index, value in enumerate(ids)}
        local_faces = [tuple(inverse_ids[i] for i in polygons[fi]) for fi in island['faces']]
        target_normals, record = _connected_crease_corner_normals(
            [tuple(mesh.vertices[i].co) for i in ids], local_faces, crease_degrees=35.)
        loops = []
        for fi, values in zip(island['faces'], target_normals):
            poly = mesh.polygons[fi]
            if not poly.use_smooth:
                raise RuntimeError('Original door no longer uses its expected smooth shading')
            for li, value in zip(poly.loop_indices, values):
                normal_targets[li] = value
                loops.append(li)
                selected_edges.add(mesh.loops[li].edge_index)
        selected_loops.update(loops)
        selected_vertices.update(ids)
        record.update({
            'label': island['label'], 'vertices': len(ids),
            'bounds_car_m': island['bounds_car_m'],
            'source_bound_max_error_m': island['source_bound_max_error_m'],
            'native_face_ids': island['faces'], 'native_loop_count': len(loops),
        })
        panel_records.append((record, loops))

    rest = sorted(set(range(len(mesh.loops))) - selected_loops)
    selected = sorted(selected_loops)
    unchanged_target_hash = _sha256(normal_before[rest].astype('<f4').tobytes())
    if unchanged_target_hash != _sha256(normal_targets[rest].astype('<f4').tobytes()):
        raise RuntimeError('Door refinement changed another panel normal target')
    mesh.normals_split_custom_set(normal_targets.tolist())
    mesh.update()
    normal_after = np.array([n.vector[:] for n in mesh.corner_normals], dtype=float)
    fingerprint_after = _mesh_fingerprints(mesh)
    if fingerprint_before != fingerprint_after:
        raise RuntimeError('Door normals changed geometry, topology, UV, materials or smooth flags')
    if tuple(value for row in obj.matrix_world for value in row) != matrix_before:
        raise RuntimeError('Door normal refinement changed the source object transform')
    unaffected_error = float(np.max(np.linalg.norm(
        normal_after[rest] - normal_before[rest], axis=1))) if rest else 0.
    if unaffected_error > MAX_UNSELECTED_ENCODING_VECTOR_ERROR:
        raise RuntimeError('Native custom-normal encoding changed an unrelated panel excessively')
    changed_sharp = [i for i, edge in enumerate(mesh.edges)
                     if bool(edge.use_edge_sharp) != edge_sharp_before[i]]
    if any(i not in selected_edges for i in changed_sharp):
        raise RuntimeError('Door normal encoding changed an unrelated edge shading flag')
    for record, loops in panel_records:
        record['native_encoding_max_vector_error'] = float(np.max(np.linalg.norm(
            normal_after[loops] - normal_targets[loops], axis=1)))
        dots = []
        for fi in record['native_face_ids']:
            poly = mesh.polygons[fi]
            for li in poly.loop_indices:
                dots.append(float(normal_after[li] @ np.array(poly.normal)))
        record['native_opposed_corners'] = sum(value < -0.001 for value in dots)
        if record['native_opposed_corners']:
            raise RuntimeError('Encoded door corner normal opposes the source face')

    proof = {
        'schema': SCHEMA, 'status': 'CANDIDATE_PENDING_NATIVE_F0_F438_VISUAL_QA',
        'state': state, 'module_sha256': module_sha,
        'source_sha256': SOURCE_SHA256, 'source_part': SOURCE_PART,
        'source_object_selection': source_selection,
        'native_object': obj.name, 'native_mesh': mesh.name,
        'diagnosis': 'car_references/qa/V01_R06B_DOOR_NORMAL_DIAGNOSIS.json',
        'source_authorship': 'BMW M3 E46 by Marcio Meireles / MMC Works, CC-BY-4.0',
        'derivation': 'Connected crease-fan normal correction on the two original door islands',
        'selected_vertices': len(selected_vertices), 'selected_loops': len(selected),
        'panels': [record for record, _ in panel_records],
        'preserved_fingerprints': fingerprint_before,
        'geometry_topology_uv_material_assignments_smooth_flags_unchanged': True,
        'object_transform_unchanged': True,
        'unselected_normal_targets_sha256': unchanged_target_hash,
        'unselected_normal_targets_unchanged': True,
        'unselected_native_encoding_max_vector_error': unaffected_error,
        'unselected_native_encoding_limit': MAX_UNSELECTED_ENCODING_VECTOR_ERROR,
        'door_edge_shading_flags_changed': len(changed_sharp),
        'unselected_edge_shading_flags_unchanged': True,
        'normal_sha256_before': _sha256(normal_before.astype('<f4').tobytes()),
        'normal_sha256_after': _sha256(normal_after.astype('<f4').tobytes()),
        'limits': [
            'Native normal encoding may introduce the measured small numerical error outside the doors.',
            'No roof, hood, fender, rear-quarter, bumper, wheel or glass target is recomputed.',
            'Geometry statistics alone do not establish a visual pass.',
        ],
    }
    diagnostics['clean_door_normal_refinement'] = proof
    root['vehicle_diagnostics_json'] = json.dumps(diagnostics, sort_keys=True)
    return proof
