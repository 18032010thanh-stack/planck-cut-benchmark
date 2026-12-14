"""Isolate base dielectric reflectance after the actual R13B coat canary.

The retained same-pixel F181 comparison measures a 17.56% decrease in median
pre-glare Y after coat .48 -> .12, but only 5.30% in the encoded final PNG.
The pale region still has 96.62% glossy energy. That pass aggregates base,
metal and coat; it does not identify their separate energy contributions.

This candidate holds the R13B coat at .12 and changes only Specular IOR Level
from .5 to .25 relative to R13B. It tests the neutral base-dielectric lobe,
leaving metallic .36, pigment, roughness, world, normals and geometry fixed.
Blender 4.3.2 scales dielectric F0 by 2*level: .04 -> .02 at IOR1.5. The
result remains a nonzero Fresnel BSDF, not an eliminated specular lobe.
The equivalent effective IOR is a diagnostic coefficient, not a recovered
paint chemistry or an accepted appearance. Native F52/F181/F290 must decide.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

PROFILE = 'V01_R13C_CLEAN_PAINT_BASE_IOR_LEVEL_025'
BASELINE = {'Base Color': (.62, .006, .008, 1.), 'Metallic': .36,
            'Roughness': .18, 'IOR': 1.5, 'Specular IOR Level': .5,
            'Specular Tint': (1., 1., 1., 1.), 'Coat Weight': .48,
            'Coat Roughness': .12, 'Coat IOR': 1.5,
            'Coat Tint': (1., 1., 1., 1.)}
PREVIOUS_CANDIDATE = {**BASELINE, 'Coat Weight': .12}
CANDIDATE = {**PREVIOUS_CANDIDATE, 'Specular IOR Level': .25}


def _values(value):
    try:
        return tuple(float(x) for x in value)
    except TypeError:
        return (float(value),)


def refine_clean_coat(vehicle):
    """Keep the integration API; the receipt identifies the full paint profile."""
    root = vehicle['root']
    if root.get('vehicle_state') != 'clean':
        return {'applied': False, 'reason': 'CLEAN_STATE_ONLY',
                'profile': PROFILE, 'paint_profile': PROFILE}
    helper_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    previous = root.get('clean_coat_refinement_json')
    if previous:
        result = json.loads(previous)
        if result.get('profile') != PROFILE or result.get('helper_sha256') != helper_sha:
            raise RuntimeError('A different clean-paint candidate already exists; rebuild the scene')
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
                    raise RuntimeError('Clean paint requires the one retained Principled shader')
                for key, expected in BASELINE.items():
                    socket = shaders[0].inputs.get(key)
                    if socket is None or socket.is_linked:
                        raise RuntimeError('Clean-paint baseline input is missing or linked: '+key)
                    actual, target = _values(socket.default_value), _values(expected)
                    if len(actual) != len(target) or max(abs(a-b) for a,b in zip(actual,target)) > 2e-6:
                        raise RuntimeError('Clean-paint baseline differs at '+key)
                replacement = material.copy()
                replacement.name = 'V01_R13C_RED_PAINT_IOR025_'+str(len(replacements))
                if replacement.node_tree is material.node_tree:
                    raise RuntimeError('Clean-paint copy shares the original node graph')
                shader = next(n for n in replacement.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
                # Retain the already measured R13B coat change. The single
                # new factor relative to R13B is the base dielectric level.
                shader.inputs['Coat Weight'].default_value = CANDIDATE['Coat Weight']
                shader.inputs['Specular IOR Level'].default_value = CANDIDATE['Specular IOR Level']
                replacement['clean_paint_profile'] = PROFILE
                replacement['clean_paint_helper_sha256'] = helper_sha
                replacements[material] = replacement
            slot.link = 'OBJECT'
            slot.material = replacements[material]
            rows.append({'object': obj.name, 'slot': index, 'source_material': material.name,
                         'replacement_material': slot.material.name})
    if not rows:
        raise RuntimeError('No clean painted body found for the dielectric hypothesis')
    f0 = ((BASELINE['IOR'] - 1.) / (BASELINE['IOR'] + 1.)) ** 2
    adjusted_f0 = f0 * 2. * CANDIDATE['Specular IOR Level']
    effective_ior = (1. + adjusted_f0 ** .5) / (1. - adjusted_f0 ** .5)
    result = {'applied': True, 'schema': 'V01_CLEAN_PAINT_BRDF_CANDIDATE_R13C',
              'profile': PROFILE, 'paint_profile': PROFILE, 'helper_sha256': helper_sha,
              'parameters_before': BASELINE, 'previous_candidate_parameters': PREVIOUS_CANDIDATE,
              'parameters_after': CANDIDATE, 'slots': rows,
              'only_new_shader_input_since_R13B': 'Specular IOR Level',
              'retained_previous_shader_input': {'Coat Weight': .12},
              'changed_inputs_from_imported_baseline': ['Coat Weight', 'Specular IOR Level'],
              'base_dielectric_normal_incidence_F0_before_after': [f0, adjusted_f0],
              'effective_base_ior_diagnostic_only': effective_ior,
              'nonzero_dielectric_and_metallic_specular_retained': True,
              'world_sun_camera_geometry_normals_uv_changed': False,
              'hypothesis': 'Test neutral base-dielectric reflection after measured coat reduction; separate base/metal/coat energy is not measured',
              'reference_paint_chemistry_recovered': False,
              'risk_frames': [52,181,290], 'visual_pass': False, 'motion_pass': False}
    root['clean_coat_refinement_json'] = json.dumps(result, sort_keys=True)
    vehicle.setdefault('diagnostics', {})['clean_coat_refinement'] = result
    return result
