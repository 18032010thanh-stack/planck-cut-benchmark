"""Bounded clean-car rear privacy-glass candidate, pending native review.

F500's source rear glass is visibly darker than the actual H2 result. The
existing .88/.92/.95 transmission describes almost clear glass. This tests
moderate absorbing rear glazing, not an exposure or reflection adjustment.
The RGB coefficients are an explicitly inferred optical prior, not a
recovered material measurement. Native F329 and F500 must decide its use.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

PROFILE = 'V01_R13_REAR_PRIVACY_GLASS_TRANSMISSION_CANDIDATE'
SOURCE_PART = 'Object_129/glass-side-front_64/GLTF_SceneRootNode/root/Sketchfab_model'
SOURCE_TINT = (.88, .92, .95, 1.)
CANDIDATE_TINT = (.25, .30, .34, 1.)
EXPECTED = {'rear_windscreen': (53, 68), 'driver_quarter': (26, 32),
            'passenger_quarter': (28, 32)}


def rear_components(points, edges):
    """Select complete connected source islands in car-local metres."""
    adjacent = [set() for _ in points]
    for a, b in edges:
        adjacent[a].add(b)
        adjacent[b].add(a)
    seen, selected = set(), {}
    for start in range(len(points)):
        if start in seen:
            continue
        stack, component = [start], []
        seen.add(start)
        while stack:
            vertex = stack.pop()
            component.append(vertex)
            for other in adjacent[vertex] - seen:
                seen.add(other)
                stack.append(other)
        lo = [min(points[v][k] for v in component) for k in range(3)]
        hi = [max(points[v][k] for v in component) for k in range(3)]
        role = None
        if (lo[0] < -.60 and hi[0] > .60 and 1.0 < lo[1] < 1.10
                and 1.70 < hi[1] < 1.80 and 1.0 < lo[2] < 1.10
                and 1.29 < hi[2] < 1.32):
            role = 'rear_windscreen'
        elif (.45 < lo[1] < .48 and 1.27 < hi[1] < 1.31
              and .91 < lo[2] < .95 and 1.29 < hi[2] < 1.32):
            if .53 < lo[0] < .56 and .75 < hi[0] < .78:
                role = 'driver_quarter'
            elif -.78 < lo[0] < -.75 and -.56 < hi[0] < -.53:
                role = 'passenger_quarter'
        if role:
            if role in selected or len(component) != EXPECTED[role][0]:
                raise RuntimeError('Rear glazing source component is ambiguous: ' + role)
            selected[role] = {'vertices': set(component), 'bounds': [lo, hi]}
    if set(selected) != set(EXPECTED):
        raise RuntimeError('The three original rear glazing islands were not found')
    return selected


def refine_rear_glass(vehicle):
    """Change only transmission of 132 original clean rear-glass faces."""
    root = vehicle['root']
    if root.get('vehicle_state') != 'clean':
        return {'applied': False, 'profile': PROFILE, 'reason': 'CLEAN_STATE_ONLY'}
    helper_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if root.get('rear_glass_tint_r13_json'):
        previous = json.loads(root['rear_glass_tint_r13_json'])
        if previous.get('profile') != PROFILE or previous.get('helper_sha256') != helper_sha:
            raise RuntimeError('A different rear-glass candidate requires a fresh scene')
        return previous
    objects = [obj for obj in vehicle['objects'] if obj.type == 'MESH'
               and obj.get('sourcePart') == SOURCE_PART]
    if len(objects) != 1:
        raise RuntimeError('Original glazing owner is missing or ambiguous')
    obj = objects[0]
    mesh = obj.data
    if (len(mesh.vertices), len(mesh.polygons)) != (392, 569):
        raise RuntimeError('Unexpected glazing topology after the retained open driver window')
    matrix = root.matrix_world.inverted() @ obj.matrix_world
    points = [tuple(matrix @ vertex.co) for vertex in mesh.vertices]
    selected = rear_components(points, [tuple(edge.vertices) for edge in mesh.edges])
    original_slots = [face.material_index for face in mesh.polygons]
    coordinates = [tuple(vertex.co) for vertex in mesh.vertices]
    topology = [tuple(face.vertices) for face in mesh.polygons]
    normals = [tuple(normal.vector) for normal in mesh.corner_normals]
    uv = [[tuple(row.uv) for row in layer.data] for layer in mesh.uv_layers]
    faces, rows = [], []
    for role, component in selected.items():
        indices = [face.index for face in mesh.polygons
                   if set(face.vertices).issubset(component['vertices'])]
        if len(indices) != EXPECTED[role][1]:
            raise RuntimeError('Rear-glass face partition changed: ' + role)
        faces.extend(indices)
        rows.append({'role': role, 'vertices': len(component['vertices']),
                     'faces': len(indices), 'bounds_car_local': component['bounds']})
    source_slots = {original_slots[index] for index in faces}
    if len(source_slots) != 1 or len(faces) != 132:
        raise RuntimeError('Rear glazing no longer shares one original optical material')
    material = mesh.materials[next(iter(source_slots))]
    if material.get('v01_source_material', material.name) != 'Glass_ext-tinted':
        raise RuntimeError('Rear glazing has an unexpected source material')
    if material.get('thin_sheet_front_ior') != 1.45:
        raise RuntimeError('Retained symmetric thin-sheet model is required')
    transparent = [node for node in material.node_tree.nodes if node.type == 'BSDF_TRANSPARENT']
    if len(transparent) != 1 or transparent[0].inputs['Color'].is_linked:
        raise RuntimeError('Expected one unlinked transmission colour')
    actual = tuple(transparent[0].inputs['Color'].default_value)
    if max(abs(a-b) for a,b in zip(actual, SOURCE_TINT)) > 2e-6:
        raise RuntimeError('Original glass transmission changed before this candidate')
    replacement = material.copy()
    replacement.name = 'V01_R13_REAR_PRIVACY_GLASS'
    if replacement.node_tree is material.node_tree:
        raise RuntimeError('Rear-glass copy shares the original node graph')
    target = next(node for node in replacement.node_tree.nodes if node.type == 'BSDF_TRANSPARENT')
    target.inputs['Color'].default_value = CANDIDATE_TINT
    replacement['vehicle_component'] = 'clean_rear_privacy_glass'
    replacement['rear_glass_profile'] = PROFILE
    replacement['optical_tint_is_inferred_not_measured'] = True
    slot = len(mesh.materials)
    mesh.materials.append(replacement)
    for index in faces:
        mesh.polygons[index].material_index = slot
    chosen = set(faces)
    if (coordinates != [tuple(vertex.co) for vertex in mesh.vertices]
            or topology != [tuple(face.vertices) for face in mesh.polygons]
            or normals != [tuple(normal.vector) for normal in mesh.corner_normals]
            or uv != [[tuple(row.uv) for row in layer.data] for layer in mesh.uv_layers]
            or any(face.material_index != original_slots[face.index]
                   for face in mesh.polygons if face.index not in chosen)):
        raise RuntimeError('Rear-glass material assignment altered protected geometry or faces')
    result = {'applied': True, 'profile': PROFILE, 'helper_sha256': helper_sha,
              'source_owner': SOURCE_PART, 'components': rows, 'reassigned_faces': 132,
              'transmission_before': SOURCE_TINT, 'transmission_candidate': CANDIDATE_TINT,
              'fresnel_reflection_roughness_and_backface_compensation_unchanged': True,
              'front_windscreen_passenger_window_open_driver_window_and_lamps_unchanged': True,
              'positions_topology_normals_uv_and_unselected_materials_unchanged': True,
              'light_camera_exposure_changed': False,
              'source_observation': 'F500 rear glazing substantially darker than actual H2',
              'numeric_tint_is_inferred_optical_prior': True,
              'native_review_frames': [329, 500], 'visual_pass': False, 'motion_pass': False}
    root['rear_glass_tint_r13_json'] = json.dumps(result, sort_keys=True)
    vehicle.setdefault('diagnostics', {})['rear_glass_tint_r13'] = result
    return result
