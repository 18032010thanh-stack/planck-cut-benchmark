"""Bounded physical material candidate for the licensed gear knob only.

Actual D181 records Object_192 bound to Plastic_int_matt with active Principled
Metallic=1 and Roughness=1. The source GLB omits both glTF factors, whose
defaults are 1. Source cabin crops show a black cap with small glints and a
weaker broad reflection band. They do not recover a numerical roughness.

This candidate clones only that object slot, sets a nonmetallic surface and
uses inferred roughness .35. Pigment, IOR, geometry, lights and camera remain
unchanged. It adds no shift markings. Native F401/F410/F422 must decide the
appearance; the original material and every other object slot are preserved.
There is deliberately no production hook in this isolated module.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


REVISION = 'V01_R13_GEAR_ONLY_DIELECTRIC_SATIN_R01'
SOURCE_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
SOURCE_PART = 'Object_192/gear-knob_94/GLTF_SceneRootNode/root/Sketchfab_model'
SOURCE_MATERIAL = 'Plastic_int_matt'
BASELINE = {
    'Base Color': (.004892702214419842, .004892702214419842,
                   .004892702214419842, 1.),
    'Metallic': 1., 'Roughness': 1., 'IOR': 1.5,
    'Specular IOR Level': .5, 'Coat Weight': 0.,
    'Transmission Weight': 0., 'Alpha': 1.,
}
CANDIDATE = {**BASELINE, 'Metallic': 0., 'Roughness': .35}
RECEIPT_PROPERTY = 'gear_material_r13_json'


def _value(value):
    if isinstance(value, (str, bool, int, float)):
        return value
    return [float(x) for x in value]


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True,
                                    separators=(',', ':'),
                                    allow_nan=False).encode()).hexdigest()


def _principled(material):
    if not material.use_nodes or material.node_tree is None:
        raise RuntimeError('Gear material must retain its native node graph')
    nodes = material.node_tree.nodes
    shaders = [node for node in nodes if node.type == 'BSDF_PRINCIPLED']
    outputs = [node for node in nodes
               if node.type == 'OUTPUT_MATERIAL' and node.is_active_output]
    if len(nodes) != 2 or len(shaders) != 1 or len(outputs) != 1:
        raise RuntimeError('Gear baseline must be the retained two-node graph')
    links = list(material.node_tree.links)
    if (len(links) != 1 or links[0].from_node != shaders[0]
            or links[0].to_node != outputs[0]
            or links[0].from_socket.name != 'BSDF'
            or links[0].to_socket.name != 'Surface'):
        raise RuntimeError('Gear baseline must connect Principled directly to Surface')
    return shaders[0]


def _inputs(shader):
    return {socket.name: {'linked': bool(socket.is_linked),
                          'value': _value(socket.default_value)}
            for socket in shader.inputs if hasattr(socket, 'default_value')}


def _check_inputs(shader, expected):
    for name, value in expected.items():
        socket = shader.inputs.get(name)
        if socket is None or socket.is_linked:
            raise RuntimeError('Gear input missing or linked: ' + name)
        actual = _value(socket.default_value)
        actual = actual if isinstance(actual, list) else [actual]
        target = list(value) if isinstance(value, (tuple, list)) else [value]
        if (len(actual) != len(target)
                or max(abs(float(a) - float(b)) for a, b in zip(actual, target)) > 2e-6):
            raise RuntimeError('Gear native material contract differs at ' + name)


def _geometry_state(obj):
    mesh = obj.data
    return {
        'data_name': mesh.name,
        'matrix_world': [list(row) for row in obj.matrix_world],
        'vertices': [[list(vertex.co), list(vertex.normal)]
                     for vertex in mesh.vertices],
        'polygons': [[list(polygon.vertices), int(polygon.material_index),
                      bool(polygon.use_smooth)] for polygon in mesh.polygons],
        'UV': [[layer.name, [list(item.uv) for item in layer.data]]
               for layer in mesh.uv_layers],
        'data_materials': [material.as_pointer() if material else None
                           for material in mesh.materials],
    }


def _other_bindings(objects, target):
    # Pointer identities are compared within one native process only. They
    # are not published as a cross-run material/content hash.
    return [(obj.name, index, slot.link,
             slot.material.as_pointer() if slot.material else None)
            for obj in objects if obj.type == 'MESH' and obj != target
            for index, slot in enumerate(obj.material_slots)]


def refine_gear_knob_material(vehicle):
    """Clone the one genuine gear slot; raise on a changed import contract."""
    root = vehicle['root']
    if (vehicle.get('source_sha256') != SOURCE_SHA256
            or root.get('asset_source_sha256') != SOURCE_SHA256):
        raise RuntimeError('Gear candidate requires the locked E46 source asset')
    objects = vehicle.get('objects', ())
    targets = [obj for obj in objects if obj.type == 'MESH'
               and obj.get('sourcePart') == SOURCE_PART
               and obj.name.split('.')[0] == 'Object_192']
    if len(targets) != 1:
        raise RuntimeError('Gear candidate requires exactly one native Object_192')
    obj = targets[0]
    if len(obj.material_slots) != 1 or obj.material_slots[0].material is None:
        raise RuntimeError('The native gear must retain its one material slot')
    slot = obj.material_slots[0]
    material = slot.material
    helper_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    previous = root.get(RECEIPT_PROPERTY)
    if previous:
        receipt = json.loads(previous)
        if (receipt.get('revision') != REVISION
                or receipt.get('helper_sha256') != helper_sha
                or material.get('gear_material_r13_revision') != REVISION
                or material.get('gear_material_r13_helper_sha256') != helper_sha):
            raise RuntimeError('A different gear candidate exists; rebuild the scene')
        _check_inputs(_principled(material), CANDIDATE)
        return receipt
    if material.get('v01_source_material', material.name) != SOURCE_MATERIAL:
        raise RuntimeError('Object_192 no longer uses native Plastic_int_matt')
    shader = _principled(material)
    _check_inputs(shader, BASELINE)
    before_inputs = _inputs(shader)
    before_geometry = _geometry_state(obj)
    before_bindings = _other_bindings(objects, obj)

    replacement = material.copy()
    replacement.name = 'V01_R13_GEAR_BLACK_DIELECTRIC_R035'
    if replacement.node_tree is material.node_tree:
        raise RuntimeError('Gear material copy unexpectedly shares its graph')
    replacement_shader = _principled(replacement)
    if _inputs(replacement_shader) != before_inputs:
        raise RuntimeError('Gear copied graph differs before the candidate change')
    replacement_shader.inputs['Metallic'].default_value = CANDIDATE['Metallic']
    replacement_shader.inputs['Roughness'].default_value = CANDIDATE['Roughness']
    _check_inputs(replacement_shader, CANDIDATE)
    after_inputs = _inputs(replacement_shader)
    changed = sorted(name for name in before_inputs
                     if before_inputs[name] != after_inputs[name])
    if changed != ['Metallic', 'Roughness']:
        raise RuntimeError('The gear candidate changed an unexpected shader input')
    replacement['gear_material_r13_revision'] = REVISION
    replacement['gear_material_r13_helper_sha256'] = helper_sha
    replacement['roughness_status'] = 'INFERRED_035_NOT_SOURCE_MEASURED'
    slot.link = 'OBJECT'
    slot.material = replacement

    if _inputs(shader) != before_inputs:
        raise RuntimeError('Original gear material was modified')
    if _geometry_state(obj) != before_geometry:
        raise RuntimeError('Gear geometry, normals, UV, transform or mesh slots changed')
    if _other_bindings(objects, obj) != before_bindings:
        raise RuntimeError('A non-gear material binding changed')
    # Exclude process-local pointer identities from the persistent mesh hash.
    stable_geometry = {key: value for key, value in before_geometry.items()
                       if key != 'data_materials'}
    receipt = {
        'schema': 'V01_R13_GEAR_ONLY_MATERIAL_CANDIDATE',
        'revision': REVISION, 'helper_sha256': helper_sha, 'applied': True,
        'source_asset_sha256': SOURCE_SHA256, 'object': obj.name,
        'sourcePart': SOURCE_PART, 'material_slot': 0,
        'original_material': material.name,
        'replacement_material': replacement.name,
        'parameters_before': BASELINE, 'parameters_after': CANDIDATE,
        'changed_shader_inputs': changed,
        'roughness_status': 'INFERRED_035_NOT_SOURCE_MEASURED',
        'runtime_baseline_active_shader_verified': True,
        'source_material_graph_unchanged': True,
        'geometry_normals_uv_transform_and_mesh_slots_unchanged': True,
        'gear_geometry_state_sha256': _hash(stable_geometry),
        'non_gear_slot_bindings_unchanged': True,
        'non_gear_slots_checked': len(before_bindings),
        'camera_lights_world_changed': False,
        'new_texture_or_shift_markings_added': False,
        'native_risk_frames': [401, 410, 422],
        'visual_pass': False, 'motion_pass': False,
        'remaining_details': ['source shift markings', 'cap silhouette/faceting',
                              'local highlight and connected visibility'],
    }
    root[RECEIPT_PROPERTY] = json.dumps(receipt, sort_keys=True)
    vehicle.setdefault('diagnostics', {})['gear_material_r13'] = receipt
    return receipt
