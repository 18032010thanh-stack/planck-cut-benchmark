"""Native macro tabletop recovered from the supplied opening reference.

The scene controller owns the camera, warm wall/background, lights and bokeh.
This module supplies a finite tabletop with procedural wood, so the background
is visible above the rear edge.  No image textures or camera footage are used.

The rear edge is calibrated to the R03 watermelon opening camera-only fit in
analysis/opening_camera_R03.json, with the tabletop surface at Z=-1.08.
"""

import bpy
import json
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


def make_wood_material():
    """Fine honey-brown grain along world Y, with an optical detail envelope.

    Grain period is about 0.049 scene units: at the opening fruit's depth this
    projects to roughly 7--9 pixels at 1080x1920.  The old texture was about
    two pixels and ran in the orthogonal direction.  A camera-depth envelope
    reduces only grain contrast/bump away from the in-focus tabletop region;
    it never blurs the fruit or adds a postprocess to the HUD.
    """
    material = bpy.data.materials.new('MACRO_Honey_Wood_Reference_Grain')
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
    _link(material, fiber, 'Color', tint, 1)
    _link(material, cloud, 'Color', tint, 2)

    camera = _node(material, 'ShaderNodeCameraData', 'Macro depth of field envelope')
    distance = _node(material, 'ShaderNodeMath', 'Distance from macro focus plane')
    distance.operation = 'SUBTRACT'
    distance.inputs[1].default_value = 10.3
    _link(material, camera, 'View Z Depth', distance, 0)
    absolute = _node(material, 'ShaderNodeMath', 'Absolute defocus distance')
    absolute.operation = 'ABSOLUTE'
    _link(material, distance, 0, absolute, 0)
    blur = _node(material, 'ShaderNodeMapRange', 'Grain fades smoothly out of focus')
    blur.clamp = True
    blur.interpolation_type = 'SMOOTHSTEP'
    blur.inputs['From Min'].default_value = .65
    blur.inputs['From Max'].default_value = 4.1
    blur.inputs['To Min'].default_value = 1.0
    blur.inputs['To Max'].default_value = .045
    _link(material, absolute, 0, blur, 'Value')
    softened = _node(material, 'ShaderNodeMixRGB', 'Optical wood detail blend')
    softened.blend_type = 'MIX'
    softened.inputs[1].default_value = (.267, .117, .045, 1)
    _link(material, blur, 'Result', softened, 0)
    _link(material, tint, 'Color', softened, 2)
    _link(material, softened, 'Color', bsdf, 'Base Color')

    height = _node(material, 'ShaderNodeMath', 'In-focus fiber relief only')
    height.operation = 'MULTIPLY'
    _link(material, wave, 'Fac', height, 0)
    _link(material, blur, 'Result', height, 1)
    bump = _node(material, 'ShaderNodeBump', 'Very shallow polished wood fibers')
    bump.inputs['Strength'].default_value = .12
    bump.inputs['Distance'].default_value = .0012
    _link(material, height, 0, bump, 'Height')
    _link(material, bump, 'Normal', bsdf, 'Normal')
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
                    [(0, 1, 2, 3)], make_wood_material())
    tabletop['reference_surface_z'] = -1.08
    tabletop['reference_opening_camera'] = 'R03 camera-only fit after watermelon Z90'
    return [tabletop]


if __name__ == '__main__':
    objects = build_macro_environment()
    print('MACRO_ENVIRONMENT_READY', len(objects), 'native procedural, no render')
