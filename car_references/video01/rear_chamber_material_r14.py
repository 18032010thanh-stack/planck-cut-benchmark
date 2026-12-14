"""Inactive source-material restoration for the S329 lower lamp chambers.

S329's new continuous backing hides the licensed red internal surfaces with a
much darker, newly authored .28-red absorber. Reuse the locked asset's passive
rough red chamber material on that same backing. The smoked exterior sheet,
two pale band extents, geometry, ribs, illumination and emission are unchanged.
This is a bounded material hypothesis, not recovery of source-video chemistry.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

SCHEMA = 'V01_R14_REAR_CHAMBER_SOURCE_RED_MATERIAL_01'
SOURCE_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
PRIOR_SCHEMA = 'V01_R13_REAR_PASSIVE_CHAMBER_DIFFUSERS_01'
PRIOR_MODULE_SHA256 = '9e389a94d4cb3af7c417ee4f77bf81b99959ca7ee85a9f3ae5c60f4879de402c'
DONOR_PART = 'Object_264/tail-light-frame_130/GLTF_SceneRootNode/root/Sketchfab_model'
DONOR_MATERIAL = 'Glass_-_Red_-_Rough_0.4'
INSERT_ID = 'e46_rear_passive_chamber_inserts_r13'
ROOT_KEY = 'rear_chamber_material_r14'


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _same(value, expected, tolerance=1e-6):
    if isinstance(expected, (float, int)):
        return abs(float(value)-expected) <= tolerance
    return len(value) == len(expected) and all(abs(float(a)-b) <= tolerance
                                               for a, b in zip(value, expected))


def _passive_principled(material, expected):
    """Require the direct, untextured, nonemissive source surface graph."""
    if material is None or not material.use_nodes:
        raise RuntimeError('Rear backing requires a native node material')
    nt = material.node_tree
    shaders = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled']
    outputs = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial']
    if len(nt.nodes) != 2 or len(shaders) != 1 or len(outputs) != 1 or len(nt.links) != 1:
        raise RuntimeError('Rear donor/backing is no longer a direct passive Principled graph')
    shader, output = shaders[0], outputs[0]
    link = next(iter(nt.links))
    if (link.from_node != shader or link.from_socket != shader.outputs['BSDF']
            or link.to_node != output or link.to_socket != output.inputs['Surface']
            or not output.is_active_output or shader.mute or output.mute):
        raise RuntimeError('Rear passive material output connection changed')
    contract = {'Metallic': 0., 'Alpha': 1., 'Emission Strength': 0.,
                'Transmission Weight': 0., 'Coat Weight': 0., **expected}
    for name, value in contract.items():
        socket = shader.inputs.get(name)
        if socket is None or socket.is_linked or not _same(socket.default_value, value):
            raise RuntimeError('Rear passive material input changed: '+name)
    if any(socket.is_linked for socket in shader.inputs):
        raise RuntimeError('Unexpected texture or normal drive on the source red donor')
    return contract


def refine_rear_chamber_material(vehicle):
    """Opt in immediately after the unchanged S329 chamber builder."""
    import bpy
    from . import rear_lamp_diffusers_r13 as prior_module
    from .clean_front_optical_refinement import (
        _mesh_invariant, _node_graph_signature, _object_state, _scene_optical_state,
    )
    from .vehicle import _source_material_name, refresh_vehicle_diagnostics

    root = vehicle['root']
    if root.get('vehicle_state') != 'clean':
        raise RuntimeError('The source-red chamber candidate is clean-car only')
    if root.get(ROOT_KEY) or vehicle.get('source_sha256') != SOURCE_SHA256:
        raise RuntimeError('Rear material restoration requires one locked clean vehicle')
    prior = vehicle['diagnostics'].get('rear_chamber_diffusers_r13', {})
    if (prior.get('schema') != PRIOR_SCHEMA
            or prior.get('module_sha256') != PRIOR_MODULE_SHA256
            or _sha(prior_module.__file__) != PRIOR_MODULE_SHA256
            or prior.get('derived_triangles') != {
                'outer_clear': 263, 'inner_white_extension': 79, 'red_lower': 168}
            or prior.get('inset_m_inferred') != .0012
            or prior.get('inner_white_bottom_m_inferred') != .772
            or prior.get('outer_red_top_m_inferred') != .816):
        raise RuntimeError('Rear material restoration requires the exact actual S329 chamber construction')
    inserts = [ob for ob in vehicle['objects'] if ob.get('object_id') == INSERT_ID]
    donors = [ob for ob in vehicle['objects'] if ob.get('sourcePart') == DONOR_PART]
    if len(inserts) != 1 or len(donors) != 1:
        raise RuntimeError('Rear insert or licensed red frame ownership is ambiguous')
    insert, donor = inserts[0], donors[0]
    if (insert.type != 'MESH' or insert.parent is not root
            or len(insert.data.vertices) != 1438 or len(insert.data.polygons) != 510
            or len(insert.data.materials) != 2
            or donor.type != 'MESH' or len(donor.data.vertices) != 177
            or len(donor.data.polygons) != 294 or len(donor.data.materials) != 1):
        raise RuntimeError('Rear material owner topology changed')
    slots = [polygon.material_index for polygon in insert.data.polygons]
    if slots.count(0) != 342 or slots.count(1) != 168 or set(slots) != {0, 1}:
        raise RuntimeError('Rear white/lower backing partition changed')
    old, source = insert.data.materials[1], donor.data.materials[0]
    if (old.name != 'V01 R13 passive red rear chamber diffuser'
            or _source_material_name(source) != DONOR_MATERIAL
            or any(p.material_index != 0 for p in donor.data.polygons)):
        raise RuntimeError('Rear lower backing or source red material identity changed')
    old_contract = _passive_principled(old, {
        'Base Color': (.28, .018, .012, 1.), 'Roughness': .32})
    source_contract = _passive_principled(source, {
        'Base Color': (1., .0027362, 0., 1.), 'Roughness': .4})

    # Guard all originals before the one slot-pointer mutation. No graph,
    # shared donor material, face assignment, position or normal is edited.
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    objects_before, optics_before = _object_state(scene), _scene_optical_state(scene)
    geometry_before = _mesh_invariant(insert.data)
    source_geometry_before = _mesh_invariant(donor.data)
    graphs_before = {mat: _node_graph_signature(mat.node_tree) for mat in bpy.data.materials}
    slots_before = {ob: (tuple(ob.data.materials),
                        tuple(p.material_index for p in ob.data.polygons))
                    for ob in vehicle['objects'] if ob.type == 'MESH'}
    insert.data.materials[1] = source
    bpy.context.view_layer.update()
    if (_object_state(scene) != objects_before or _scene_optical_state(scene) != optics_before
            or _mesh_invariant(insert.data) != geometry_before
            or _mesh_invariant(donor.data) != source_geometry_before):
        raise RuntimeError('Rear lower material replacement changed geometry, objects or scene optics')
    if set(bpy.data.materials) != set(graphs_before) or any(
            _node_graph_signature(mat.node_tree) != digest for mat, digest in graphs_before.items()):
        raise RuntimeError('Rear lower material replacement edited an existing material graph')
    for ob, (materials, assignments) in slots_before.items():
        expected = (materials[0], source) if ob is insert else materials
        if (tuple(ob.data.materials) != expected
                or tuple(p.material_index for p in ob.data.polygons) != assignments):
            raise RuntimeError('Rear material replacement changed another slot or face assignment')
    receipt = {
        'schema': SCHEMA, 'status': 'CANDIDATE_REQUIRES_NATIVE_F329_AND_F32',
        'module_sha256': _sha(__file__), 'source_asset_sha256': SOURCE_SHA256,
        'source_author': 'Márcio Meireles / MMC Works', 'source_license': 'CC-BY-4.0',
        'source_url': 'https://sketchfab.com/3d-models/bmw-m3-e46-f1b00ff37d504629b10031da32bc7497',
        'prior_chamber_module_sha256': PRIOR_MODULE_SHA256,
        'source_donor_part': DONOR_PART, 'source_donor_material': DONOR_MATERIAL,
        'source_native_material_name': source.name,
        'source_native_material_graph_sha256': graphs_before[source],
        'old_backing_graph_sha256': graphs_before[old],
        'old_backing_contract': old_contract, 'retained_source_red_contract': source_contract,
        'reassigned_material_slot': 1, 'affected_existing_triangles': 168,
        'same_native_source_material_reused_without_graph_copy_or_edit': True,
        'insert_geometry_uv_normals_sha': geometry_before,
        'white_regions_ribs_extents_outer_covers_and_source_internals_unchanged': True,
        'camera_world_lights_paint_and_all_object_transforms_unchanged': True,
        'existing_material_graphs_unchanged': True,
        'new_materials': 0, 'new_meshes': 0, 'new_lights': 0,
        'emission_added': False, 'reference_pixels_used': False,
        'numeric_source_material_reuse_is_an_inferred_equivalent_part': True,
        'white_rib_and_blue_gray_surface_appearance_still_open': True,
        'visual_pass': False, 'motion_pass': False,
    }
    root[ROOT_KEY] = json.dumps(receipt, sort_keys=True)
    vehicle['diagnostics'][ROOT_KEY] = receipt
    refresh_vehicle_diagnostics(vehicle)
    return receipt
