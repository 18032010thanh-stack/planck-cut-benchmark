"""Bounded clean E46 front trim correction, pending native R12 canaries.

The painted strips immediately below the headlamps and the washer covers
are separate source islands. They were excluded from the earlier hood,
fender, bumper and door repairs. Their supplied normals deviate from their
actual faces by roughly 54--61 degrees at the 95th percentile. This helper
repairs those four islands only; their geometry and every contact triangle
remain unchanged. Intake shape and splitter geometry are separate pending
work, not disguised here by roughness, light, camera or body deformation.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


SCHEMA = 'V01_R12_CLEAN_FRONT_TRIM_NORMALS_V1'
STATUS = 'CANDIDATE_PENDING_NATIVE_F52_F69_F258_F290_AND_MOTION_QA'
SOURCE_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
BOUND_TOLERANCE_M = 0.0001
ENCODING_VECTOR_TOLERANCE = 0.001
PARTS = (
    {'label': 'driver_under_headlamp_painted_strip', 'vertices': 153, 'triangles': 306,
     'bounds': ((0.2800307273864746, -2.117041826248169, 0.5224259495735168),
                (0.7723730206489563, -1.8686349391937256, 0.5878447890281677))},
    {'label': 'passenger_under_headlamp_painted_strip', 'vertices': 97, 'triangles': 194,
     'bounds': ((-0.772191047668457, -2.1170175075531006, 0.5220416784286499),
                (-0.2806980311870575, -1.8691637516021729, 0.5887514352798462))},
    {'label': 'driver_headlamp_washer_cover', 'vertices': 31, 'triangles': 58,
     'bounds': ((0.45593956112861633, -2.0764174461364746, 0.5337538719177246),
                (0.5507407188415527, -2.0329980850219727, 0.5771151185035706))},
    {'label': 'passenger_headlamp_washer_cover', 'vertices': 19, 'triangles': 34,
     'bounds': ((-0.5497867465019226, -2.076408863067627, 0.5337609052658081),
                (-0.45635315775871277, -2.032956838607788, 0.5776200890541077))},
)


def select_parts(car_points, edges, polygons):
    """Select all four exact source islands without depending on import IDs."""
    adjacent = [set() for _ in car_points]
    for a, b in edges:
        adjacent[a].add(b)
        adjacent[b].add(a)
    seen, result = set(), {}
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
        possible = [part for part in PARTS if len(ids) == part['vertices']]
        if not possible:
            continue
        bounds = [[min(car_points[i][axis] for i in ids) for axis in range(3)],
                  [max(car_points[i][axis] for i in ids) for axis in range(3)]]
        for signature in possible:
            error = max(abs(bounds[end][axis] - signature['bounds'][end][axis])
                        for end in range(2) for axis in range(3))
            if error > BOUND_TOLERANCE_M:
                continue
            selected = set(ids)
            faces = [i for i, face in enumerate(polygons) if face and face[0] in selected]
            if (len(faces) != signature['triangles'] or
                    any(len(polygons[i]) != 3 or not set(polygons[i]) <= selected for i in faces)):
                raise RuntimeError('Clean front trim differs from the locked source topology')
            label = signature['label']
            if label in result:
                raise RuntimeError('Duplicate clean front trim source-island match')
            result[label] = {'label': label, 'vertices': sorted(ids), 'faces': faces,
                             'bounds_car_m': bounds, 'source_bound_max_error_m': error}
    if set(result) != {part['label'] for part in PARTS}:
        raise RuntimeError('Cannot isolate all four original clean front trim islands')
    return [result[part['label']] for part in PARTS]


def refine_clean_front_fascia(vehicle):
    """Apply the normals-only trim candidate after the native vehicle build.

    This may run after the existing clean-door helper. All unselected normal
    targets, including that accepted dependency's targets, are preserved.
    """
    root = vehicle['root']
    state = root.get('vehicle_state')
    if state != 'clean':
        return {'schema': SCHEMA, 'state': state, 'status': 'SKIPPED_NON_CLEAN',
                'vehicle_mutated': False}
    if vehicle.get('source_sha256') != SOURCE_SHA256:
        raise RuntimeError('Clean front trim refinement requires the locked E46 source')
    module_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    diagnostics = vehicle.setdefault('diagnostics', {})
    existing = diagnostics.get('clean_front_fascia')
    if existing:
        if existing.get('module_sha256') != module_sha:
            raise RuntimeError('Rebuild before applying a different clean front trim revision')
        return existing

    import numpy as np
    from .body_normal_refinement import _mesh_fingerprints, _select_source_body
    from .vehicle import _connected_crease_corner_normals

    obj, source_selection = _select_source_body(vehicle['objects'])
    mesh = obj.data
    mesh.update()
    to_car = root.matrix_world.inverted() @ obj.matrix_world
    car_points = [tuple(to_car @ vertex.co) for vertex in mesh.vertices]
    polygons = [tuple(poly.vertices) for poly in mesh.polygons]
    parts = select_parts(car_points, [tuple(edge.vertices) for edge in mesh.edges], polygons)
    before_fingerprints = _mesh_fingerprints(mesh)
    before_matrix = tuple(float(value) for row in obj.matrix_world for value in row)
    normal_before = np.array([normal.vector[:] for normal in mesh.corner_normals], dtype=float)
    targets = normal_before.copy()
    sharp_before = [bool(edge.use_edge_sharp) for edge in mesh.edges]
    selected_loops, selected_edges, records = set(), set(), []

    for part in parts:
        ids = part['vertices']
        lookup = {source_id: i for i, source_id in enumerate(ids)}
        local_faces = [tuple(lookup[i] for i in polygons[fi]) for fi in part['faces']]
        repaired, record = _connected_crease_corner_normals(
            [tuple(mesh.vertices[i].co) for i in ids], local_faces, crease_degrees=35.)
        loops, before_dots = [], []
        for fi, values in zip(part['faces'], repaired):
            poly = mesh.polygons[fi]
            if not poly.use_smooth:
                raise RuntimeError('Original front trim no longer uses its expected smooth shading')
            face_normal = np.array(poly.normal[:], dtype=float)
            for li, direction in zip(poly.loop_indices, values):
                before_dots.append(float(normal_before[li] @ face_normal))
                targets[li] = direction
                loops.append(li)
                selected_edges.add(mesh.loops[li].edge_index)
        selected_loops.update(loops)
        record.update({'label': part['label'], 'vertices': len(ids),
                       'bounds_car_m': part['bounds_car_m'],
                       'source_bound_max_error_m': part['source_bound_max_error_m'],
                       'native_face_ids': part['faces'], 'native_loop_count': len(loops),
                       'input_opposed_corners': sum(value < 0 for value in before_dots),
                       'input_corner_face_angle_p95_degrees': float(np.percentile(
                           np.degrees(np.arccos(np.clip(before_dots, -1, 1))), 95))})
        records.append((record, loops))

    selected = sorted(selected_loops)
    rest = sorted(set(range(len(mesh.loops))) - selected_loops)
    if len(selected) != 1776 or sum(len(part['vertices']) for part in parts) != 300:
        raise RuntimeError('Clean front trim scope differs from the audited 300 vertices / 1776 loops')
    unchanged_target_hash = hashlib.sha256(normal_before[rest].astype('<f4').tobytes()).hexdigest()
    if unchanged_target_hash != hashlib.sha256(targets[rest].astype('<f4').tobytes()).hexdigest():
        raise RuntimeError('Front trim candidate changed an unrelated normal target')
    mesh.normals_split_custom_set(targets.tolist())
    mesh.update()
    normal_after = np.array([normal.vector[:] for normal in mesh.corner_normals], dtype=float)
    if before_fingerprints != _mesh_fingerprints(mesh):
        raise RuntimeError('Front trim normals changed geometry, topology, UV, material or smooth flags')
    if before_matrix != tuple(float(value) for row in obj.matrix_world for value in row):
        raise RuntimeError('Front trim refinement changed a source object transform')
    unaffected_error = float(np.max(np.linalg.norm(normal_after[rest] - normal_before[rest], axis=1)))
    if unaffected_error > ENCODING_VECTOR_TOLERANCE:
        raise RuntimeError('Native custom-normal encoding changed an unrelated panel excessively')
    changed_sharp = [i for i, edge in enumerate(mesh.edges) if bool(edge.use_edge_sharp) != sharp_before[i]]
    if any(i not in selected_edges for i in changed_sharp):
        raise RuntimeError('Front trim encoding changed an unrelated edge shading flag')
    for record, loops in records:
        record['native_encoding_max_vector_error'] = float(np.max(
            np.linalg.norm(normal_after[loops] - targets[loops], axis=1)))
        dots = [float(normal_after[li] @ np.array(mesh.polygons[fi].normal[:]))
                for fi in record['native_face_ids'] for li in mesh.polygons[fi].loop_indices]
        record['native_opposed_corners'] = sum(value < -.001 for value in dots)
        if record['native_opposed_corners']:
            raise RuntimeError('Encoded front trim corner normal opposes its actual source face')

    proof = {'schema': SCHEMA, 'status': STATUS, 'state': state,
             'module_sha256': module_sha, 'source_sha256': SOURCE_SHA256,
             'source_authorship': 'BMW M3 E46 by Marcio Meireles / MMC Works, CC-BY-4.0',
             'source_object_selection': source_selection, 'native_object': obj.name,
             'selected_vertices': 300, 'selected_triangles': 592, 'selected_loops': len(selected),
             'parts': [record for record, _ in records], 'preserved_fingerprints': before_fingerprints,
             'geometry_topology_uv_material_assignments_smooth_flags_unchanged': True,
             'object_transform_unchanged': True, 'hidden_faces': 0, 'replaced_faces': 0,
             'moved_vertices': 0, 'native_contact_triangles_preserved': True,
             'unselected_normal_targets_sha256': unchanged_target_hash,
             'unselected_native_encoding_max_vector_error': unaffected_error,
             'unselected_native_encoding_limit': ENCODING_VECTOR_TOLERANCE,
             'selected_edge_shading_flags_changed': len(changed_sharp),
             'normal_sha256_before': hashlib.sha256(normal_before.astype('<f4').tobytes()).hexdigest(),
             'normal_sha256_after': hashlib.sha256(normal_after.astype('<f4').tobytes()).hexdigest(),
             'visual_pass': False, 'motion_pass': False,
             'limits': ['Intake shape and splitter remain separate geometry candidates',
                        'Existing hood, fender, bumper, door, roof, wheel and glass targets are preserved',
                        'Native canaries and real-speed motion remain required']}
    diagnostics['clean_front_fascia'] = proof
    root['vehicle_diagnostics_json'] = json.dumps(diagnostics, sort_keys=True, allow_nan=False)
    return proof
