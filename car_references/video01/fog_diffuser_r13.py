"""Clean E46 fog assembly: an inferred luminous inner diffuser.

The current clear native cover exposes the coarse bulb/reflector facets in
actual I258/I273/I356. Source lamps instead have a broad warm luminous core.
This model keeps the clear outer sheet and places an equivalent Lambertian
output surface1.5mm behind it, derived from the licensed cover triangles.
It replaces the tiny bulb's emission instead of adding a second emitter.
The internal construction and radiance are inferences, not recovered data.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

SCHEMA = 'V01_CLEAN_FOG_INNER_DIFFUSER_R13'
INSET_Y_M = .0015
EMISSION_COLOR = (1., .80, .24, 1.)
EMISSION_STRENGTH = 2.5


def build_fog_inner_diffuser(vehicle):
    root = vehicle['root']
    if root.get('vehicle_state') != 'clean':
        return {'schema': SCHEMA, 'status': 'SKIPPED_NON_CLEAN', 'vehicle_mutated': False}
    if root.get('fog_inner_diffuser_r13'):
        raise RuntimeError('Build the fog inner diffuser once per native vehicle')
    from .clean_front_optical_refinement import (
        SOURCE_SHA256, SOURCE_AUTHOR, SOURCE_URL, source_role_inventory,
        _mesh_invariant, _node_graph_signature,
    )
    if vehicle.get('source_sha256') != SOURCE_SHA256:
        raise RuntimeError('Fog diffuser requires the locked licensed E46 source')
    prior = vehicle['diagnostics'].get('clean_front_optical_refinement')
    if not prior or prior.get('native_guard_status') != 'PASSED_IN_THIS_NATIVE_BUILD':
        raise RuntimeError('Build and verify the original clean optical surfaces first')
    import bpy
    bpy.context.view_layer.update()
    cover_source = next(s for s in source_role_inventory() if s['role'] == 'fog_cover')
    covers = [ob for ob in vehicle['objects'] if ob.type == 'MESH'
              and cover_source['source_token'] in ob.get('sourcePart', '')]
    if len(covers) != 1:
        raise RuntimeError('Missing or ambiguous licensed fog-cover owner')
    cover = covers[0]
    if (len(cover.data.vertices), len(cover.data.polygons)) != (71, 109):
        raise RuntimeError('Fog-cover topology differs from the reviewed native source')
    to_car = root.matrix_world.inverted() @ cover.matrix_world
    actual = [tuple(to_car @ vertex.co) for vertex in cover.data.vertices]
    if max(math.dist(a, b) for a,b in zip(actual, cover_source['points'])) > .000025:
        raise RuntimeError('Fog-cover geometry moved before the inner diffuser was built')
    if any(tuple(p.vertices) != t for p,t in zip(cover.data.polygons, cover_source['triangles'])):
        raise RuntimeError('Fog-cover triangle identity changed')
    cover_materials = {cover.data.materials[p.material_index] for p in cover.data.polygons}
    if len(cover_materials) != 1 or next(iter(cover_materials)).get('vehicle_component') != 'fog_cover':
        raise RuntimeError('The retained clear cover material is not uniquely owned')
    bulbs = {m for ob in vehicle['objects'] if ob.type == 'MESH'
             for m in ob.data.materials if m and m.get('vehicle_component') == 'fog_bulb'}
    if len(bulbs) != 1:
        raise RuntimeError('The former tiny fog emitter is not uniquely owned')
    bulb = next(iter(bulbs))
    principals = [n for n in bulb.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled']
    if len(principals) != 1:
        raise RuntimeError('Unexpected existing tiny-bulb shader')
    emission = principals[0].inputs['Emission Strength']
    if emission.is_linked or abs(float(emission.default_value)-5.) > 1e-7:
        raise RuntimeError('Tiny-bulb emission differs from the actual I baseline')
    native_before = _mesh_invariant(cover.data)
    cover_graphs = {_node_graph_signature(m.node_tree) for m in cover_materials}
    transforms = [(ob, tuple(float(v) for row in ob.matrix_world for v in row))
                  for ob in vehicle['objects']]

    from .vehicle import _set, refresh_vehicle_diagnostics
    mesh = bpy.data.meshes.new('V01 licensed fog inner diffuser mesh')
    points = [(x, y+INSET_Y_M, z) for x,y,z in actual]
    mesh.from_pydata(points, [], cover_source['triangles']); mesh.update()
    material = bpy.data.materials.new('V01 R13 warm fog inner diffuser output')
    material.use_nodes = True
    _set(material, 'Base Color', (.45, .32, .08, 1.), unlink=True)
    _set(material, 'Metallic', 0., unlink=True)
    _set(material, 'Roughness', .38, unlink=True)
    _set(material, 'Transmission Weight', 0., unlink=True)
    _set(material, 'Alpha', 1., unlink=True)
    _set(material, 'Emission Color', EMISSION_COLOR, unlink=True)
    _set(material, 'Emission Strength', EMISSION_STRENGTH, unlink=True)
    material['vehicle_component'] = 'fog_inner_diffuser_equivalent_output'
    obj = bpy.data.objects.new('V01 R13 licensed fog inner diffuser', mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = root
    obj.location = (0., 0., 0.); obj.rotation_euler = (0., 0., 0.); obj.scale = (1., 1., 1.)
    mesh.materials.append(material)
    for datablock in (obj, mesh, material):
        datablock['source_license'] = 'CC-BY-4.0'
        datablock['source_author'] = SOURCE_AUTHOR
        datablock['source_url'] = SOURCE_URL
        datablock['source_asset_sha256'] = SOURCE_SHA256
        datablock['derivation'] = SCHEMA
    obj['object_id'] = 'e46_fog_inner_diffuser_r13'
    obj['sourcePart'] = 'R13_EQUIVALENT_FOG_INNER_DIFFUSER_DERIVATIVE'
    obj['derivation_source_part'] = cover.get('sourcePart', '')
    # One effective emitter: the former tiny bulb stays as native non-emitting
    # geometry behind the opaque output surface. No frame-driven light change.
    emission.default_value = 0.
    vehicle['objects'].append(obj)
    bpy.context.view_layer.update()
    if (_mesh_invariant(cover.data) != native_before
            or {_node_graph_signature(m.node_tree) for m in cover_materials} != cover_graphs):
        raise RuntimeError('Inner diffuser changed the original clear cover')
    if any(tuple(float(v) for row in ob.matrix_world for v in row) != matrix for ob,matrix in transforms):
        raise RuntimeError('Inner diffuser changed an existing vehicle transform')
    prior['fog_bulb_radiance_snapshot_status'] = 'HISTORICAL_BEFORE_R13_EQUIVALENT_INNER_DIFFUSER'
    prior['effective_fog_emitter_superseded_by'] = SCHEMA
    root['clean_front_optical_refinement_json'] = json.dumps(prior, sort_keys=True)
    record = {
        'schema': SCHEMA, 'status': 'CANDIDATE_PENDING_ACTUAL_NATIVE_APERTURE_AND_NIGHT_REVIEW',
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'source_asset_sha256': SOURCE_SHA256, 'source_author': SOURCE_AUTHOR,
        'source_url': SOURCE_URL, 'source_license': 'CC-BY-4.0',
        'source_cover_vertices_faces': [71, 109], 'inner_diffuser_vertices_faces': [71, 109],
        'inset_in_car_positive_y_m': INSET_Y_M,
        'emission_color': list(EMISSION_COLOR), 'emission_strength': EMISSION_STRENGTH,
        'emission_basis': 'Retained earlier warm aperture recipe; new physically located inner output surface',
        'tiny_original_bulb_emission_before_after': [5., 0.],
        'internal_diffuser_construction_and_radiance_inferred': True,
        'outer_clear_cover_geometry_uv_normals_and_material_preserved': True,
        'original_vehicle_transforms_preserved': True, 'main_camera_and_lights_unchanged': True,
        'headlamps_halos_reflectors_and_body_paint_unchanged': True,
        'new_mesh_objects': 1, 'new_point_or_area_lights': 0,
        'reference_pixels_used': False, 'frame_or_camera_driven_parameters': False,
        'visual_pass': False, 'motion_pass': False,
    }
    root['fog_inner_diffuser_r13'] = json.dumps(record, sort_keys=True)
    vehicle['diagnostics']['fog_inner_diffuser_r13'] = record
    refresh_vehicle_diagnostics(vehicle)
    return record
