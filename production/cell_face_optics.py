"""Bounded native scattering tint for the measured cell cut faces.

R08's front field, front pigment, and specular/coat/normal graph are retained.
Only a pale non-white layer on native top faces, plus the early watermelon
longitudinal face, is calibrated here. No emission, opacity, image, camera,
light, screen coordinate, or frame-specific color map is introduced.

The input is the existing complete native tissue color, so its continuous
material field and fine relief remain editable and shared by both halves.
"""


def cell_face_optical_color(nodes, links, pigment, normal, maturity,
                            visibility, film):
    """Build scalar/vector nodes, also evaluable in native Geometry Nodes QA.

    X-dominant front faces return the original pigment exactly. Mature Y
    interiors also remain unchanged: source/actual crops show that a blanket
    pale Y glaze would brighten already over-bright red interiors. Their
    localized pale overlap requires separate departure-pose evidence.
    """
    def node(kind, name):
        n = nodes.new(kind); n.name = n.label = name; return n

    def math_node(op, a, b=None, name='R09_CELL_OPTIC_MATH'):
        n = node('ShaderNodeMath', name); n.operation = op
        for i, value in enumerate((a, b)):
            if value is None: continue
            if isinstance(value, (int, float)): n.inputs[i].default_value = value
            else: links.new(value, n.inputs[i])
        return n.outputs[0]

    def mix(a, b, weight, name):
        n = node('ShaderNodeMixRGB', name)
        for i, value in enumerate((weight, a, b)):
            if isinstance(value, (int, float)):
                n.inputs[i].default_value = value
            elif isinstance(value, (tuple, list)):
                n.inputs[i].default_value = tuple(value)
            else:
                links.new(value, n.inputs[i])
        return n.outputs[0]

    absolute = node('ShaderNodeVectorMath', 'R09_CELL_OPTIC_ABSOLUTE_NORMAL')
    absolute.operation = 'ABSOLUTE'; links.new(normal, absolute.inputs[0])
    xyz = node('ShaderNodeSeparateXYZ', 'R09_CELL_OPTIC_NORMAL_XYZ')
    links.new(absolute.outputs[0], xyz.inputs[0])
    top = math_node('GREATER_THAN', xyz.outputs['Z'],
                    math_node('MAXIMUM', xyz.outputs['X'], xyz.outputs['Y']),
                    'R09_CELL_OPTIC_TOP_SCOPE')
    side = math_node('GREATER_THAN', xyz.outputs['Y'],
                     math_node('MAXIMUM', xyz.outputs['X'], xyz.outputs['Z']),
                     'R09_CELL_OPTIC_LONGITUDINAL_SCOPE')
    rgb = node('ShaderNodeSeparateXYZ', 'R09_EXISTING_CELL_PIGMENT')
    links.new(pigment, rgb.inputs[0])

    def tinted_red(ratios, name):
        combine = node('ShaderNodeCombineXYZ', name)
        for channel, ratio in zip(('X', 'Y', 'Z'), ratios):
            value = math_node('MULTIPLY', rgb.outputs['X'], ratio)
            links.new(value, combine.inputs[channel])
        return combine.outputs[0]

    if film == 'watermelon':
        # Non-white top medians: early source246/151/134 vs actual246/113/94;
        # mature source200/167/168 vs actual200/124/124. Keep the matching red
        # channel; the neutral layer redistributes only its missing G/B light.
        early_top = tinted_red((1.0, .90, .76), 'R09_EARLY_TOP_SCATTER_TINT')
        mature_top = tinted_red((1.0, .87, .90), 'R09_MATURE_TOP_SCATTER_TINT')
        top_tint = mix(early_top, mature_top, maturity,
                       'R09_CONTINUOUS_TOP_SCATTER_TINT')
        top_strength = math_node('ADD', .22,
                                 math_node('MULTIPLY', maturity, .40))
        top_strength = math_node('MULTIPLY', top_strength, visibility)

        # Early unoccluded longitudinal source228/124/107 vs actual238/106/78.
        # This is an orientation-scoped red attenuation plus weak cool-neutral
        # scattering, never a global gain. It fades out with cell maturity.
        attenuation = node('ShaderNodeMixRGB', 'R09_EARLY_SIDE_ATTENUATION')
        attenuation.blend_type = 'MULTIPLY'; attenuation.inputs[0].default_value = 1.0
        links.new(pigment, attenuation.inputs[1])
        attenuation.inputs[2].default_value = (.92, 1.0, 1.0, 1.0)
        side_tint = tinted_red((.874, .883, .896), 'R09_EARLY_SIDE_SCATTER_TINT')
        side_color = mix(attenuation.outputs[0], side_tint, .10,
                         'R09_EARLY_SIDE_SCATTER_LAYER')
        side_strength = math_node('MULTIPLY', visibility,
                                  math_node('SUBTRACT', 1.0, maturity))
    else:
        # Visible cap wedge below steel: source175/134/134 vs actual194/116/117.
        # The fit excludes the blade and fully white cap glint. No strawberry
        # early-fruit/tissue change occurs while maturity is zero.
        top_tint = tinted_red((.59, .56, .56), 'R09_STRAWBERRY_TOP_SCATTER_TINT')
        top_strength = math_node('MULTIPLY', maturity, .50)
        side_color = pigment
        side_strength = 0.0

    top_alpha = math_node('MULTIPLY', top, top_strength,
                          'R09_CELL_TOP_SCATTER_WEIGHT')
    side_alpha = math_node('MULTIPLY', side, side_strength,
                           'R09_CELL_SIDE_SCATTER_WEIGHT')
    top_color = mix(pigment, top_tint, top_alpha, 'R09_NATIVE_TOP_SCATTER')
    result = mix(top_color, side_color, side_alpha, 'R09_NATIVE_CELL_FACE_OPTICS')
    return result, {'top_weight': top_alpha, 'side_weight': side_alpha}


def configure_cell_face_optics(material, film):
    """Apply once after the original field/pigment configuration."""
    if film not in ('watermelon', 'strawberry') or material.get('R09_CELL_FACE_OPTICS'):
        return False
    nodes = material.node_tree.nodes; links = material.node_tree.links
    surface = nodes.get('FLESH_SURFACE')
    normal = nodes.get('R07_CELL_CUT_FACE_NORMAL')
    if not surface or not normal or not surface.inputs['Base Color'].links:
        return False
    pigment = surface.inputs['Base Color'].links[0].from_socket
    color, _ = cell_face_optical_color(
        nodes, links, pigment, normal.outputs[0],
        nodes['CELL_MATURITY'].outputs[0], nodes['CELL_WEB_VISIBILITY'].outputs[0], film)
    links.new(color, surface.inputs['Base Color'])
    material['R09_CELL_FACE_OPTICS'] = True
    material['R09_CELL_FACE_OPTICS_SCOPE'] = 'native Z faces; early W Y faces; X/front and mature Y unchanged'
    material['R09_CELL_FACE_OPTICS_EVIDENCE'] = 'R08 actual/source W480,W780,S660, unoccluded non-white face samples; native render pending'
    material['R09_CELL_SPECULAR_GRAPH_UNCHANGED'] = True
    return True
