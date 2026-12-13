"""Native macro tabletop recovered from the supplied opening reference.

The scene controller owns the camera, warm wall/background, lights and bokeh.
This module supplies a finite tabletop with procedural wood, so the background
is visible above the rear edge.  No image textures or camera footage are used.

The rear edge is calibrated to the R03 watermelon opening camera-only fit in
analysis/opening_camera_R03.json, with the tabletop surface at Z=-1.08.
"""

import bpy
import json
import math
from pathlib import Path
from common import mesh


def _node(material, kind, name):
    node = material.node_tree.nodes.new(kind)
    node.name = name
    node.label = name
    return node


def _link(material, a, output, b, input_):
    material.node_tree.links.new(a.outputs[output], b.inputs[input_])


def _ramp(material, name, points):
    node = _node(material, 'ShaderNodeValToRGB', name)
    ramp = node.color_ramp
    ramp.interpolation = 'EASE'
    for element in list(ramp.elements)[2:]:
        ramp.elements.remove(element)
    for i, (position, color) in enumerate(points):
        element = ramp.elements[i] if i < 2 else ramp.elements.new(position)
        element.position = position
        element.color = color
    return node


def make_wood_material(film='watermelon', vertices=None):
    """Fine honey-brown grain along world Y, with an optical detail envelope.

    Grain period is about 0.049 scene units: at the opening fruit's depth this
    projects to roughly 7--9 pixels at 1080x1920.  The old texture was about
    two pixels and ran in the orthogonal direction.  A camera-depth envelope
    reduces only grain contrast/bump away from the in-focus tabletop region;
    it never blurs the fruit or adds a postprocess to the HUD.
    """
    watermelon = film == 'watermelon'
    material = bpy.data.materials.new('MACRO_Honey_Wood_Reference_Grain_' + film)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = .39
    bsdf.inputs['IOR'].default_value = 1.46
    bsdf.inputs['Coat Weight'].default_value = .16
    bsdf.inputs['Coat Roughness'].default_value = .31
    bsdf.inputs['Base Color'].default_value = (.285, .122, .044, 1)

    coordinates = _node(material, 'ShaderNodeTexCoord', 'Tabletop native coordinates')
    separate = _node(material, 'ShaderNodeSeparateXYZ', 'Wood grain axes')
    _link(material, coordinates, 'Object', separate, 'Vector')

    # A small diagonal adjustment gives the source's shallow up-right grain.
    diagonal = _node(material, 'ShaderNodeMath', 'Grain longitudinal drift')
    diagonal.operation = 'MULTIPLY'
    diagonal.inputs[1].default_value = .035
    _link(material, separate, 'Y', diagonal, 0)
    across = _node(material, 'ShaderNodeMath', 'Across wood fibers')
    across.operation = 'SUBTRACT'
    _link(material, separate, 'X', across, 0)
    _link(material, diagonal, 0, across, 1)
    combine = _node(material, 'ShaderNodeCombineXYZ', 'Grain coordinate system')
    _link(material, across, 0, combine, 'X')
    _link(material, separate, 'Y', combine, 'Y')
    _link(material, separate, 'Z', combine, 'Z')

    wave = _node(material, 'ShaderNodeTexWave', 'Parallel wood fibers 7 to 9 pixels')
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'X'
    wave.wave_profile = 'SIN'
    wave.inputs['Scale'].default_value = 6.4
    wave.inputs['Distortion'].default_value = .34
    wave.inputs['Detail'].default_value = 2
    wave.inputs['Detail Scale'].default_value = .42
    wave.inputs['Detail Roughness'].default_value = .52
    _link(material, combine, 'Vector', wave, 'Vector')
    fiber = _ramp(material, 'Narrow brown fibers in warm wood', [
        (.03, (.090, .029, .0075, 1)),
        (.17, (.142, .050, .013, 1)),
        (.38, (.297, .124, .042, 1)),
        (.88, (.357, .165, .065, 1)),
    ])
    _link(material, wave, 'Fac', fiber, 'Fac')

    # A blurred wooden fiber retains a broad smooth tonal band. Merely mixing
    # the old sharp fibers with a flat color left crisp dark lines in closeups.
    broad_fiber = _ramp(material, 'Broad optically softened wood fiber', [
        (0.0, (.135, .046, .012, 1)),
        (1.0, (.340, .153, .058, 1)),
    ])
    _link(material, wave, 'Fac', broad_fiber, 'Fac')
    soft_fiber = _node(material, 'ShaderNodeMixRGB', 'SOURCE_WOOD_SOFTNESS')
    soft_fiber.inputs[0].default_value = 0.0
    _link(material, fiber, 'Color', soft_fiber, 1)
    _link(material, broad_fiber, 'Color', soft_fiber, 2)

    slow = _node(material, 'ShaderNodeVectorMath', 'Long subtle wood variation')
    slow.operation = 'MULTIPLY'
    slow.inputs[1].default_value = (.36, .035, .2)
    _link(material, coordinates, 'Object', slow, 0)
    noise = _node(material, 'ShaderNodeTexNoise', 'Broad soft wood tone')
    noise.inputs['Scale'].default_value = 2.0
    noise.inputs['Detail'].default_value = 2
    noise.inputs['Roughness'].default_value = .55
    _link(material, slow, 'Vector', noise, 'Vector')
    cloud = _ramp(material, 'Honey tint variation', [
        (.14, (.76, .72, .68, 1)),
        (.84, (1.0, .98, .94, 1)),
    ])
    _link(material, noise, 'Fac', cloud, 'Fac')
    tint = _node(material, 'ShaderNodeMixRGB', 'Subtle elongated wood tint')
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = .55
    _link(material, soft_fiber, 'Color', tint, 1)
    _link(material, cloud, 'Color', tint, 2)
    focused_color = tint.outputs['Color']
    if watermelon:
        # Actual R03 opening: near-table fine contrast sigma22.93 vs14.97
        # in the source. Compress toward a lighter, less orange honey tone.
        contrast = _node(material, 'ShaderNodeMixRGB', 'R04 measured wood contrast')
        contrast.inputs[0].default_value = .65
        contrast.inputs[1].default_value = (.36, .23, .16, 1)
        material.node_tree.links.new(focused_color, contrast.inputs[2])
        focused_color = contrast.outputs[0]
    else:
        # Source S60 wood is brighter and less orange, with stronger in-focus
        # grain than R03. Preserve contrast instead of using the W compression.
        tint_gain = _node(material, 'ShaderNodeMixRGB', 'R04 strawberry honey color')
        tint_gain.blend_type = 'MULTIPLY'; tint_gain.inputs[0].default_value = 1.0
        material.node_tree.links.new(focused_color, tint_gain.inputs[1])
        tint_gain.inputs[2].default_value = (1.10, 1.55, 2.25, 1)
        focused_color = tint_gain.outputs[0]

    camera = _node(material, 'ShaderNodeCameraData', 'Macro depth of field envelope')
    distance = _node(material, 'ShaderNodeMath', 'Distance from macro focus plane')
    distance.operation = 'SUBTRACT'
    distance.inputs[1].default_value = 9.45 if watermelon else 8.3
    _link(material, camera, 'View Z Depth', distance, 0)
    absolute = _node(material, 'ShaderNodeMath', 'Absolute defocus distance')
    absolute.operation = 'ABSOLUTE'
    _link(material, distance, 0, absolute, 0)
    blur = _node(material, 'ShaderNodeMapRange', 'Grain fades smoothly out of focus')
    blur.clamp = True
    blur.interpolation_type = 'SMOOTHSTEP'
    blur.inputs['From Min'].default_value = .25 if watermelon else .20
    blur.inputs['From Max'].default_value = 1.4 if watermelon else 1.7
    blur.inputs['To Min'].default_value = 1.0
    blur.inputs['To Max'].default_value = .005
    _link(material, absolute, 0, blur, 'Value')
    detail_weight = blur.outputs['Result']
    if not watermelon:
        # S60 has pronounced foreground fibers, but its middle distance is
        # blurred. Use different near/far envelopes around the same focus.
        foreground = _node(material, 'ShaderNodeMapRange', 'Strawberry foreground detail envelope')
        foreground.clamp = True; foreground.interpolation_type = 'SMOOTHSTEP'
        foreground.inputs['From Min'].default_value = .30
        foreground.inputs['From Max'].default_value = 3.0
        foreground.inputs['To Min'].default_value = 1.0
        foreground.inputs['To Max'].default_value = .20
        _link(material, absolute, 0, foreground, 'Value')
        near = _node(material, 'ShaderNodeMath', 'Foreground of focus plane')
        near.operation = 'LESS_THAN'; near.inputs[1].default_value = 0.0
        _link(material, distance, 0, near, 0)
        difference = _node(material, 'ShaderNodeMath', 'Near versus far fiber detail')
        difference.operation = 'SUBTRACT'
        _link(material, foreground, 'Result', difference, 0)
        _link(material, blur, 'Result', difference, 1)
        selected = _node(material, 'ShaderNodeMath', 'Selected foreground fiber detail')
        selected.operation = 'MULTIPLY'
        _link(material, difference, 0, selected, 0); _link(material, near, 0, selected, 1)
        combined = _node(material, 'ShaderNodeMath', 'Strawberry optical fiber detail')
        combined.operation = 'ADD'
        _link(material, blur, 'Result', combined, 0); _link(material, selected, 0, combined, 1)
        detail_weight = combined.outputs[0]
    detail_scale = _node(material, 'ShaderNodeMath', 'SOURCE_WOOD_DETAIL_WEIGHT')
    detail_scale.operation = 'MULTIPLY'; detail_scale.use_clamp=True
    detail_scale.inputs[1].default_value=1.0
    material.node_tree.links.new(detail_weight, detail_scale.inputs[0])
    detail_weight=detail_scale.outputs[0]
    softened = _node(material, 'ShaderNodeMixRGB', 'Optical wood detail blend')
    softened.blend_type = 'MIX'
    softened.inputs[1].default_value = (.252, .104, .039, 1) if watermelon else (.32, .13, .038, 1)
    material.node_tree.links.new(detail_weight, softened.inputs[0])
    material.node_tree.links.new(focused_color, softened.inputs[2])
    calibrated = _node(material, 'ShaderNodeMixRGB', 'SOURCE_WOOD_COLOR_GAIN')
    calibrated.blend_type='MULTIPLY'; calibrated.inputs[0].default_value=1.0
    calibrated.inputs[2].default_value=(1,1,1,1)
    _link(material, softened, 'Color', calibrated, 1)
    _link(material, calibrated, 'Color', bsdf, 'Base Color')

    height = _node(material, 'ShaderNodeMath', 'In-focus fiber relief only')
    height.operation = 'MULTIPLY'
    _link(material, wave, 'Fac', height, 0)
    material.node_tree.links.new(detail_weight, height.inputs[1])
    bump = _node(material, 'ShaderNodeBump', 'Very shallow polished wood fibers')
    bump.inputs['Strength'].default_value = .05 if watermelon else .12
    bump.inputs['Distance'].default_value = .0005 if watermelon else .0012
    _link(material, height, 0, bump, 'Height')
    _link(material, bump, 'Normal', bsdf, 'Normal')
    # The distant physical table receives too little of the fruit lights.
    # Add camera-only ambient fill there, without lighting the fruit again.
    far_depth = _node(material, 'ShaderNodeMapRange', 'Far tabletop ambient depth')
    far_depth.clamp = True
    far_depth.inputs['From Min'].default_value = 10.0 if watermelon else 8.7
    far_depth.inputs['From Max'].default_value = 17.5 if watermelon else 22.5
    _link(material, camera, 'View Z Depth', far_depth, 'Value')
    ambient_points = [
        (0.0, (0, 0, 0, 1)),
        (3.5/7.5, (.10, .10, .10, 1)),
        (1.0, (.30, .21, .16, 1)),
    ] if watermelon else [
        (0.0, (0, 0, 0, 1)),
        (1.5/13.8, (0, .065, .09, 1)),
        (5.3/13.8, (.12, .095, .06, 1)),
        (1.0, (.25, .106, .034, 1)),
    ]
    ambient = _ramp(material, 'Source far tabletop ambient fill', ambient_points)
    _link(material, far_depth, 'Result', ambient, 'Fac')
    _link(material, ambient, 'Color', bsdf, 'Emission Color')
    ray = _node(material, 'ShaderNodeLightPath', 'Table ambient affects camera only')
    _link(material, ray, 'Is Camera Ray', bsdf, 'Emission Strength')

    # Soft rear boundary approximates the source's defocused distant edge;
    # text and the fruit stay sharp because this is local to the table.
    distances = []
    edge_origin = (-10.0469, 9.6936, -1.08)
    edge_normals = ((.998321, .057941, 0), (-.049173, -.998790, 0))
    if not watermelon and vertices:
        edge_origin = tuple(vertices[0])
        dx=vertices[3][0]-vertices[0][0]; dy=vertices[3][1]-vertices[0][1]
        length=math.hypot(dx,dy)
        edge_normals=((dy/length,-dx/length,0),)
    for index, normal in enumerate(edge_normals):
        delta = _node(material, 'ShaderNodeVectorMath', 'Rear edge relative position %d' % index)
        delta.operation = 'SUBTRACT'
        delta.inputs[1].default_value = edge_origin
        _link(material, coordinates, 'Object', delta, 0)
        dot = _node(material, 'ShaderNodeVectorMath', 'Rear edge interior distance %d' % index)
        dot.operation = 'DOT_PRODUCT'; dot.inputs[1].default_value = normal
        _link(material, delta, 'Vector', dot, 0)
        distances.append(dot)
    nearest = _node(material, 'ShaderNodeMath', 'Nearest rear edge')
    nearest.operation = 'MINIMUM'; nearest.inputs[1].default_value=10000.0
    for i,node in enumerate(distances):_link(material, node, 'Value', nearest, i)
    edge_alpha = _node(material, 'ShaderNodeMapRange', 'Optical softness of rear table edge')
    edge_alpha.clamp = True; edge_alpha.interpolation_type = 'SMOOTHSTEP'
    edge_alpha.inputs['From Min'].default_value = 0.0
    edge_alpha.inputs['From Max'].default_value = .10
    _link(material, nearest, 0, edge_alpha, 'Value')
    transparent = _node(material, 'ShaderNodeBsdfTransparent', 'Outside distant tabletop')
    edge_mix = _node(material, 'ShaderNodeMixShader', 'Defocused distant boundary')
    _link(material, edge_alpha, 'Result', edge_mix, 0)
    _link(material, transparent, 0, edge_mix, 1)
    _link(material, bsdf, 0, edge_mix, 2)
    _link(material, edge_mix, 0, nodes.get('Material Output'), 'Surface')
    material.surface_render_method = 'DITHERED'
    material['R04_actual_QA'] = ('W frame0 ROI: far tan fill; focus9.45; contrast0.65' if watermelon else
                                 'S frame60 ROI: tan far fill; focus8.3; asymmetric foreground/far grain')
    material['reference_grain_period_world'] = .04909
    material['reference_grain_direction'] = 'world Y with +0.035 X longitudinal drift'
    material['procedural_depth_softening'] = True
    return material


def build_macro_environment(film='watermelon'):
    """Return native macro objects; root controller toggles their visibility."""
    # The two rear edges follow the reference opening's actual tabletop outline.
    # Camera-ray intersections: corner (944,354), left edge (0,514), right (1080,405).
    # A finite quadrilateral is enough; a wall would block the controller's bokeh.
    back = (-10.0469, 9.6936, -1.08)
    along_left = (2.3038, -39.6936, 0.0)
    along_right = (45.0, -2.2155, 0.0)
    left = tuple(back[i] + along_left[i] for i in range(3))
    right = tuple(back[i] + along_right[i] for i in range(3))
    front = tuple(left[i] + along_right[i] for i in range(3))
    vertices=[back,left,front,right]
    if film=='strawberry':
        config=json.loads(Path(__file__).with_name('opening_camera.json').read_text())
        v=config['strawberry']['table_vertices']
        vertices=[v[0],v[3],v[2],v[1]]
    tabletop = mesh('MACRO_Finite_Wood_Tabletop', vertices,
                    [(0, 1, 2, 3)], make_wood_material(film, vertices))
    tabletop['reference_surface_z'] = -1.08
    tabletop['reference_opening_camera'] = 'R03 camera-only fit after watermelon Z90'
    return [tabletop]


if __name__ == '__main__':
    objects = build_macro_environment()
    print('MACRO_ENVIRONMENT_READY', len(objects), 'native procedural, no render')


def update_macro_focus(objects, camera, film, opening_keys):
    """Track the native table's optical focus with the moving reference camera.

    Preserve the measured S60/W0 look exactly. A fixed camera-space focus
    distance had erased all wood grain when the camera moved toward the fruit.
    This shifts only the procedural optical envelope and distant ambient map;
    the grain remains one fixed world-space material.
    """
    from mathutils import Vector, Euler
    if not opening_keys:return
    reference_frame=0 if film=='watermelon' else 60
    key=min(opening_keys,key=lambda row:abs(row['frame']-reference_frame))['camera']
    target=Vector((0.,0.,-1.08))
    reference_depth=-(Euler(key['rotation_euler_xyz_radians'],'XYZ').to_matrix().transposed() @ (target-Vector(key['location']))).z
    current_depth=-(camera.rotation_euler.to_matrix().transposed() @ (target-camera.location)).z
    delta=current_depth-reference_depth
    for ob in objects:
        for material in ob.data.materials:
            if not material or not material.use_nodes:continue
            nodes=material.node_tree.nodes
            focus=nodes.get('Distance from macro focus plane')
            if focus:focus.inputs[1].default_value=(9.45 if film=='watermelon' else 8.3)+delta
            far=nodes.get('Far tabletop ambient depth')
            if far:
                far.inputs['From Min'].default_value=(10.0 if film=='watermelon' else 8.7)+delta
                far.inputs['From Max'].default_value=(17.5 if film=='watermelon' else 22.5)+delta
            material['camera_following_focus_delta']=float(delta)
