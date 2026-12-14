"""One-factor clean-paint candidate after actual Q/Y light-pass diagnosis.

Q/Y show that the remaining pale hood is dominated by WORLD/glossy energy.
The component pass does not separate base and coat. This is therefore a
testable coating hypothesis, not a recovered original shader or visual pass.
Only Coat Weight changes; the retained world improvement, red pigment,
metallic level, roughness, normals, camera and source geometry remain fixed.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

PROFILE = 'V01_R13_CLEAN_COAT_WEIGHT_012'
BASELINE = {'Base Color': (.62, .006, .008, 1.), 'Metallic': .36,
            'Roughness': .18, 'Coat Weight': .48, 'Coat Roughness': .12}
CANDIDATE = {**BASELINE, 'Coat Weight': .12}


def _values(value):
    try:
        return tuple(float(x) for x in value)
    except TypeError:
        return (float(value),)


def refine_clean_coat(vehicle):
    root = vehicle['root']
    if root.get('vehicle_state') != 'clean':
        return {'applied': False, 'reason': 'CLEAN_STATE_ONLY', 'profile': PROFILE}
    previous = root.get('clean_coat_refinement_json')
    if previous:
        result = json.loads(previous)
        if result.get('profile') != PROFILE:
            raise RuntimeError('A different coating candidate already exists')
        return result
    replacements = {}
    rows = []
    for obj in vehicle.get('objects', ()):
        if obj.type != 'MESH':
            continue
        for index, slot in enumerate(obj.material_slots):
            material = slot.material
            if not material or material.get('v01_source_material', material.name) != 'Car_Paint_-_All_Colors':
                continue
            if material.get('vehicle_component') == 'mirror_housing':
                continue
            if material not in replacements:
                shaders = [n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
                if len(shaders) != 1:
                    raise RuntimeError('Clean coating requires the one retained Principled shader')
                for key, expected in BASELINE.items():
                    socket = shaders[0].inputs.get(key)
                    if socket is None or socket.is_linked:
                        raise RuntimeError('Clean-coat baseline input is missing or linked: '+key)
                    actual, target = _values(socket.default_value), _values(expected)
                    if len(actual) != len(target) or max(abs(a-b) for a,b in zip(actual,target)) > 2e-6:
                        raise RuntimeError('Clean-coat baseline differs at '+key)
                replacement = material.copy()
                replacement.name = 'V01_R13_RED_COAT_'+str(len(replacements))
                shader = next(n for n in replacement.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
                shader.inputs['Coat Weight'].default_value = CANDIDATE['Coat Weight']
                replacement['clean_coat_profile'] = PROFILE
                replacement['clean_coat_helper_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
                replacements[material] = replacement
            slot.link = 'OBJECT'
            slot.material = replacements[material]
            rows.append({'object': obj.name, 'slot': index, 'source_material': material.name,
                         'replacement_material': slot.material.name})
    if not rows:
        raise RuntimeError('No clean painted body found for the coating hypothesis')
    result = {'applied': True, 'profile': PROFILE, 'parameters_before': BASELINE,
              'parameters_after': CANDIDATE, 'slots': rows,
              'only_changed_shader_input': 'Coat Weight',
              'world_sun_camera_geometry_normals_uv_changed': False,
              'hypothesis': 'Reduce the neutral coating lobe; separate base/coat energy is not measured',
              'risk_frames': [52,181,290], 'visual_pass': False, 'motion_pass': False}
    root['clean_coat_refinement_json'] = json.dumps(result, sort_keys=True)
    vehicle.setdefault('diagnostics', {})['clean_coat_refinement'] = result
    return result
