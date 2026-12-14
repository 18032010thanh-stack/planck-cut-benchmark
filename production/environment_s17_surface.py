"""S17 measured concrete foreground and weathered native shutter material.

The source shows an uninterrupted concrete apron, without painted curbs or
road stripes. The revised joint camera exposed those inherited extras. Extend
the existing slab, retaining its building edge and actor support, and remove
only the unmatched curb decoration from this shot. No camera or actor change.
The shutter uses procedural material coordinates attached to its real control;
no image-space mask, reference texture, or emissive paint is involved.
"""
import math

VERSION = 's17-apron-weathered-shutter-01-candidate'


def prepare_s17_surface(scene, scene_id):
    if scene_id != 'S17':
        return None
    if scene.get('master_s17_surface') == VERSION:
        return {'version': VERSION, 'idempotent': True}
    import bpy
    apron = scene.objects.get('V2 front sidewalk')
    control = scene.objects.get('V2 rolling shutter control')
    original = bpy.data.materials.get('V2 matte charcoal shutter')
    assert apron and apron.type == 'MESH' and control and original
    assert not (apron.animation_data and apron.animation_data.action and len(apron.animation_data.action.fcurves))
    assert abs(apron.location.y + 8.75) < 1e-5
    world_vertices = [apron.matrix_world @ v.co for v in apron.data.vertices]
    old_far = min(v.y for v in world_vertices)
    old_near = max(v.y for v in world_vertices)
    assert abs(old_far + 17.5) < 1e-5 and abs(old_near) < 1e-5
    curb = [o for o in scene.objects if o.name == 'V2 road curb'
            or o.name.startswith('V2 faded red curb segment')
            or o.name.startswith('V2 double yellow road marking')]
    assert len(curb) == 15 and all(not (o.animation_data and o.animation_data.action and len(o.animation_data.action.fcurves)) for o in curb)
    targets = [o for o in control.children if o.type == 'MESH'
               and any(m == original for m in o.data.materials)]
    assert len(targets) == 89
    # The building-side edge stays at world Y=0, top surface at world Z=0.
    apron.data = apron.data.copy()
    apron.data.name = 'Master.S17.ExtendedExistingConcreteApron'
    inverse = apron.matrix_world.inverted()
    for v in apron.data.vertices:
        world = apron.matrix_world @ v.co
        if abs(world.y - old_far) < 1e-5:
            world.y = -27.
            v.co = inverse @ world
    apron.data.update()
    for obj in curb:
        obj.hide_render = True
    material = original.copy()
    material.name = 'Master.S17.WeatheredCharcoalSteel'
    n = material.node_tree.nodes; links = material.node_tree.links
    p = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
    p.inputs['Roughness'].default_value = .58
    p.inputs['Metallic'].default_value = .32
    tex = n.new('ShaderNodeTexCoord'); tex.object = control
    tex.name = 'Master.S17.MovingShutterCoordinates'
    mapping = n.new('ShaderNodeVectorMath'); mapping.operation = 'MULTIPLY'
    mapping.inputs[1].default_value = (.45, 3., 35.)
    links.new(tex.outputs['Object'], mapping.inputs[0])
    noise = n.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 3.
    noise.inputs['Detail'].default_value = 2.
    noise.inputs['Roughness'].default_value = .6
    links.new(mapping.outputs['Vector'], noise.inputs['Vector'])
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = .30
    ramp.color_ramp.elements[0].color = (.035, .036, .035, 1.)
    ramp.color_ramp.elements[1].position = .70
    ramp.color_ramp.elements[1].color = (.22, .225, .22, 1.)
    links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], p.inputs['Base Color'])
    xyz = n.new('ShaderNodeSeparateXYZ'); links.new(tex.outputs['Object'], xyz.inputs[0])
    period = n.new('ShaderNodeMath'); period.operation = 'MULTIPLY'
    period.inputs[1].default_value = 2. * math.pi / .054
    links.new(xyz.outputs['Z'], period.inputs[0])
    wave = n.new('ShaderNodeMath'); wave.operation = 'SINE'
    links.new(period.outputs[0], wave.inputs[0])
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .35
    bump.inputs['Distance'].default_value = .0015
    links.new(wave.outputs[0], bump.inputs['Height'])
    existing = next((l.from_socket for l in links if l.to_node == p and l.to_socket == p.inputs['Normal']), None)
    if existing:
        links.new(existing, bump.inputs['Normal'])
    links.new(bump.outputs['Normal'], p.inputs['Normal'])
    for obj in targets:
        for i, mat in enumerate(obj.data.materials):
            if mat == original:
                obj.data.materials[i] = material
    scene['master_s17_surface'] = VERSION
    return {'version': VERSION, 'frames': [446, 475],
            'extended_existing_slab_to_world_y_m': -27.,
            'hidden_unmatched_decoration': sorted(o.name for o in curb),
            'shutter_material_objects': len(targets),
            'preserved': 'Camera, fixed2Dactor, cars, shutter lift, building-edge slab and sole support.',
            'source_patch_luma_F461_p10_p50_p90': [45.1, 67.1, 92.1],
            'previous_native_patch_luma_F461_p10_p50_p90': [40.5, 41.6, 43.5],
            'unseen_apron_extent_and_material_parameters': 'bounded physical inference; native gate required',
            'visual_gate': 'REQUIRES_NATIVE_F0461_F0475'}
