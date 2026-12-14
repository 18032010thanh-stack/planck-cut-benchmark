"""S08-only dielectric paint/clearcoat candidate after the actual AC light test.

The broad reflected fill improves the front slightly but does not remove the
bronze hood. The retained R13C profile has metallic0.36 and coat0.12 after two
earlier brightness experiments. This candidate tests a conventional pigmented
dielectric base with a neutral clearcoat under the now-current world lighting.
It is an appearance hypothesis, not recovered source paint chemistry.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

PROFILE = 'V01_S08_DIELECTRIC_BASE_CLEARCOAT_R15'
EXPECTED_PROFILE = 'V01_R13C_CLEAN_PAINT_BASE_IOR_LEVEL_025'
BEFORE = {'Metallic':0.36,'Roughness':0.18,'Specular IOR Level':0.25,
          'Coat Weight':0.12,'Coat Roughness':0.12}
AFTER = {'Metallic':0.0,'Roughness':0.22,'Specular IOR Level':0.5,
         'Coat Weight':0.65,'Coat Roughness':0.12}


def refine_sunset_paint_layer(vehicle, frame):
    if type(frame) is not int or not 144 <= frame <= 185:
        raise ValueError('Paint-layer candidate is restricted to S08')
    root = vehicle['root']
    if root.get('vehicle_state') != 'clean' or root.get('sunset_paint_layer_r15_json'):
        raise RuntimeError('Expected a fresh clean car with its preserved R13C paint')
    import bpy
    bpy.context.view_layer.update()
    before = {obj.name:(obj.data.as_pointer() if obj.data else None,
        tuple(v for row in obj.matrix_world for v in row)) for obj in vehicle.get('objects',())}
    replacements, rows = {}, []
    for obj in vehicle.get('objects',()):
        if obj.type != 'MESH':
            continue
        for index, slot in enumerate(obj.material_slots):
            material = slot.material
            if not material or material.get('clean_paint_profile') != EXPECTED_PROFILE:
                continue
            if material not in replacements:
                shaders = [node for node in material.node_tree.nodes if node.type=='BSDF_PRINCIPLED']
                if len(shaders) != 1:
                    raise RuntimeError('Expected one inherited Principled paint shader')
                for key,value in BEFORE.items():
                    socket = shaders[0].inputs.get(key)
                    if socket is None or socket.is_linked or abs(socket.default_value-value)>2e-6:
                        raise RuntimeError('Unexpected inherited paint value at '+key)
                derivative = material.copy()
                derivative.name = 'V01 S08 dielectric red with neutral clearcoat'
                shader = next(node for node in derivative.node_tree.nodes if node.type=='BSDF_PRINCIPLED')
                for key,value in AFTER.items():
                    shader.inputs[key].default_value = value
                derivative['clean_paint_profile'] = PROFILE
                derivative['source_profile'] = EXPECTED_PROFILE
                derivative['appearance_pass'] = False
                replacements[material] = derivative
            slot.link = 'OBJECT'
            slot.material = replacements[material]
            rows.append({'object':obj.name,'slot':index,'source':material.name,'replacement':slot.material.name})
    if not rows:
        raise RuntimeError('No inherited R13C clean body paint was found')
    for obj in vehicle.get('objects',()):
        actual = (obj.data.as_pointer() if obj.data else None,
                  tuple(v for row in obj.matrix_world for v in row))
        if actual != before[obj.name]:
            raise RuntimeError('Paint-layer candidate altered vehicle geometry or transform')
    result = {'schema':PROFILE,'frame':frame,'parameters_before':BEFORE,'parameters_after':AFTER,
        'applied':True,'slots':rows,'new_materials':len(replacements),
        'source_material_graphs_preserved':True,'base_pigment_ior_tint_normals_uv_unchanged':True,
        'camera_world_lights_road_geometry_and_motion_unchanged':True,
        'source_rig_or_paint_chemistry_recovered':False,
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'visual_pass':False,'motion_pass':False}
    root['sunset_paint_layer_r15_json'] = json.dumps(result,sort_keys=True)
    vehicle.setdefault('diagnostics',{})['sunset_paint_layer_r15'] = result
    return result
