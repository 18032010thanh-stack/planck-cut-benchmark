"""Inactive smoked / etched rear lamp-cover candidate for the clean E46.

The source reference at32,329 and500 shows a smoked lower lens and a subdued
upper diffuser. The previous clear/red thin sheets expose the source asset's
strongly red lower internals and discrete upper reflector grid. This bounded
optical hypothesis changes the already separated rear-cover materials only.
It adds no lamp emission, texture, geometry or source-video pixels.
"""
import json

VERSION = 'V01_R13_REAR_SMOKED_ETCHED_COVERS_01'
LOWER_NEUTRAL_TRANSMISSION = (.45, .45, .45, 1.)
UPPER_SCATTER_FRACTION = .65
UPPER_SCATTER_COLOR = (.95, .97, .98, 1.)
UPPER_REFLECTION_ROUGHNESS = .16


def refine_rear_lamp_surfaces(vehicle):
    """Opt in after the existing licensed-source rear covers are constructed."""
    root = vehicle['root']
    if root.get('vehicle_state') != 'clean':
        raise RuntimeError('Rear lamp surface candidate is clean-only')
    if root.get('rear_lamp_surface_r13'):
        raise RuntimeError('Rear lamp surface candidate must be applied once')
    records = vehicle['diagnostics'].get('clean_rear_lamp_lenses', {}).get('roles', [])
    if {row['role'] for row in records} != {'clear', 'red'}:
        raise RuntimeError('The original separated rear covers are required')
    materials = {}
    for role, expected_faces, tint in (
            ('clear', 402, (.965, .98, .995, 1.)),
            ('red', 364, (.85, .07, .03, 1.))):
        row = next(r for r in records if r['role'] == role)
        objects = [o for o in vehicle['objects'] if o.type == 'MESH'
                   and o.get('sourcePart') == row['source_part']]
        if len(objects) != 1:
            raise RuntimeError('Rear cover owner missing or ambiguous')
        obj = objects[0]
        slots = [(i, m) for i, m in enumerate(obj.data.materials) if m
                 and m.get('vehicle_component') == 'rear_' + role + '_lamp_cover']
        if len(slots) != 1:
            raise RuntimeError('Rear optical cover material is not unique')
        slot, mat = slots[0]
        faces = [p.index for p in obj.data.polygons if p.material_index == slot]
        if len(faces) != expected_faces or faces != row['selected_face_ids']:
            raise RuntimeError('Rear cover face partition differs from the retained source')
        nt = mat.node_tree
        transparent = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfTransparent']
        reflection = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled']
        mixes = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeMixShader']
        if len(transparent) != 1 or len(reflection) != 1 or len(mixes) != 1:
            raise RuntimeError('Unexpected incoming rear thin-sheet optical graph')
        trans, refl, mix = transparent[0], reflection[0], mixes[0]
        if max(abs(a-b) for a, b in zip(trans.inputs['Color'].default_value, tint)) > 1e-6:
            raise RuntimeError('Incoming rear transmission differs from the reviewed baseline')
        if (abs(float(refl.inputs['Roughness'].default_value)-.055) > 1e-6
                or not any(l.from_node == trans and l.to_node == mix and l.to_socket == mix.inputs[1]
                           for l in nt.links)):
            raise RuntimeError('Incoming rear Fresnel/transmission connection changed')
        materials[role] = (mat, trans, refl, mix, faces)
    # All ownership and baseline guards run before the first material edit.
    lower, lower_trans, _, _, lower_faces = materials['red']
    lower_trans.inputs['Color'].default_value = LOWER_NEUTRAL_TRANSMISSION
    upper, upper_trans, upper_refl, upper_mix, upper_faces = materials['clear']
    nt = upper.node_tree
    diffuse_trans = nt.nodes.new('ShaderNodeBsdfTranslucent')
    diffuse_trans.name = 'R13 etched rear diffuser'
    diffuse_trans.inputs['Color'].default_value = UPPER_SCATTER_COLOR
    scatter = nt.nodes.new('ShaderNodeMixShader')
    scatter.name = 'R13 rear clear plus diffuse transmission'
    scatter.inputs[0].default_value = UPPER_SCATTER_FRACTION
    nt.links.new(upper_trans.outputs[0], scatter.inputs[1])
    nt.links.new(diffuse_trans.outputs[0], scatter.inputs[2])
    nt.links.new(scatter.outputs[0], upper_mix.inputs[1])
    upper_refl.inputs['Roughness'].default_value = UPPER_REFLECTION_ROUGHNESS
    for mat in (lower, upper):
        mat['rear_cover_surface_revision'] = VERSION
        mat['source_license'] = 'CC-BY-4.0'
        mat['source_author'] = 'Márcio Meireles / MMC Works'
    result = {
        'revision': VERSION, 'status': 'OPTICAL_CANDIDATE_NATIVE_REVIEW_PENDING',
        'source_evidence_frames': [32, 329, 500],
        'lower_neutral_transmission': list(LOWER_NEUTRAL_TRANSMISSION),
        'upper_diffuse_transmission_fraction': UPPER_SCATTER_FRACTION,
        'upper_diffuse_transmission_color': list(UPPER_SCATTER_COLOR),
        'upper_reflection_roughness': UPPER_REFLECTION_ROUGHNESS,
        'changed_clear_faces': len(upper_faces), 'changed_lower_faces': len(lower_faces),
        'dimensions_and_optical_coefficients_are_inferred': True,
        'original_geometry_uv_normals_face_assignments_preserved': True,
        'existing_front_and_back_fresnel_ior_preserved': True,
        'lower_reflection_roughness_preserved': True,
        'interior_lamp_geometry_and_materials_preserved': True,
        'emission_added': False, 'reference_pixels_used': False,
        'visual_pass': False, 'motion_pass': False,
    }
    root['rear_lamp_surface_r13'] = json.dumps(result, sort_keys=True)
    vehicle['diagnostics']['rear_lamp_surface_r13'] = result
    return result
