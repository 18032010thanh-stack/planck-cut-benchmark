"""S13-only candidate: bounded direct-light transmission through native glass.

Actual R6B frames 352/357 did not show the required window footprint. The old
MNEE flags were ineffective: every existing pane has flat normals, whereas
Cycles 4.3 requires smooth caustic-caster normals. Smoothing these thin closed
boxes would change the camera-visible refraction. Keep their exact geometry,
normals and Principled shader instead, and use an attenuated Transparent BSDF
only for shadow rays. This is the documented Cycles window-shadow technique,
with angular Fresnel/tint loss rather than an unattenuated transparent window.

At the measured sun incidence (31.138 degrees), the two-interface Schlick
transmittance before the existing tint is .92149; exact dielectric Fresnel
gives .91815. Ignoring the 18 mm slab's lateral shift changes this straight
shadow path by only 4.264 mm. Mullions, walls and all other blockers remain
fully opaque and determine the actual footprint. No light energy is added.

Call after production.environment.prepare_environment, before actor creation,
on the original immutable S13 environment. Camera rays retain the original
Principled refraction. Existing sun direction from the first candidate is
retained; MNEE opt-ins return to their original false state to avoid competing
estimators. Camera, animation, contacts, geometry, normals, visible material
inputs, light energy/color and every other material remain unchanged.

This is an approximation of a parallel clear pane, not a simulated caustic.
Only GitHub-rendered 352/357 can establish appearance and practical render cost.
Primary method/limitation references:
https://docs.blender.org/manual/en/4.3/render/cycles/optimizations/reducing_noise.html
https://docs.blender.org/manual/en/4.3/render/cycles/object_settings/object_data.html
"""

import hashlib
import json
import math

from mathutils import Vector

VERSION = 's13-parallel-glass-shadow-transmission-02-candidate'
SCENES = ('S13',)
SUN_NAME = 'V2 directional afternoon sunlight'
SOURCE_DIRECTION = Vector((.593442440033, -.461566358805, .659380435944))
# Towards the source of sunlight, in room coordinates.  The 8.006 m window
# to left-wall span drops the 4.65 m top to 2.6485 m at the opposite wall.
# The y shift is 4.4033 m, placing the near visible grid around x0..52,y404..420
# in the original 540x960 framing.  These are geometric bounds, not radiance.
TARGET_DIRECTION = Vector((1., -.55, .25)).normalized()
EXPECTED_PREPARED_ENERGY = .65 * 4.8
CASTERS = tuple(prefix + 'V2 window clear glazing ' + str(i)
                for prefix in ('', 'RESTORED ') for i in range(6))
RECEIVERS = tuple(prefix + name for prefix in ('', 'RESTORED ')
                  for name in ('V2 foundation floor', 'V2 left wall'))
MARKER = 'master_s13_daylight_revision'
MATERIAL_NAME = 'V2 clean intact clear glass'
BASE_COLOR = (.83, .91, .95, 1.)
IOR = 1.5
NODE_PREFIX = 'Master S13 '


def _close(actual, expected, epsilon=2e-5):
    return (Vector(actual) - Vector(expected)).length <= epsilon


def _direction(sun):
    # No parent/constraints/delta rotation are admitted below.  Read the RNA
    # transform so immediate idempotence does not depend on a depsgraph tick.
    return (sun.rotation_euler.to_matrix() @ Vector((0, 0, 1))).normalized()


def _graph_hash(material):
    nodes = []
    for node in material.node_tree.nodes:
        inputs = []
        for socket in node.inputs:
            value = getattr(socket, 'default_value', None)
            if value is not None and not isinstance(value, (str, bool, int, float)):
                value = list(value)
            inputs.append([socket.identifier, value,
                           [(link.from_node.name, link.from_socket.identifier) for link in socket.links]])
        nodes.append([node.name, node.type, getattr(node, 'operation', None),
                      getattr(node, 'blend_type', None), getattr(node, 'use_clamp', None),
                      node.mute, inputs])
    return hashlib.sha256(json.dumps(nodes, sort_keys=True).encode()).hexdigest()


def _shadow_branch(material, bsdf, output):
    """T_interface = base_color * (1-F0) * (1-(1-|N.I|)^5)."""
    nodes, links = material.node_tree.nodes, material.node_tree.links

    def node(kind, name):
        value = nodes.new(kind)
        value.name = NODE_PREFIX + name
        value.label = name
        return value

    def math_node(name, operation, first=0., second=0.):
        value = node('ShaderNodeMath', name)
        value.operation = operation
        value.inputs[0].default_value = first
        value.inputs[1].default_value = second
        return value

    geometry = node('ShaderNodeNewGeometry', 'existing surface normal')
    dot = node('ShaderNodeVectorMath', 'incidence cosine')
    dot.operation = 'DOT_PRODUCT'
    links.new(geometry.outputs['Normal'], dot.inputs[0])
    links.new(geometry.outputs['Incoming'], dot.inputs[1])
    cosine = math_node('absolute incidence cosine', 'ABSOLUTE')
    links.new(dot.outputs['Value'], cosine.inputs[0])
    grazing = math_node('grazing complement', 'SUBTRACT', 1.)
    links.new(cosine.outputs[0], grazing.inputs[1])
    fifth = math_node('Schlick fifth power', 'POWER', second=5.)
    links.new(grazing.outputs[0], fifth.inputs[0])
    complement = math_node('transmitted angular fraction', 'SUBTRACT', 1.)
    links.new(fifth.outputs[0], complement.inputs[1])
    f0 = ((IOR - 1.) / (IOR + 1.)) ** 2
    transmission = math_node('Fresnel interface transmission', 'MULTIPLY', second=1. - f0)
    links.new(complement.outputs[0], transmission.inputs[0])
    tint = node('ShaderNodeMixRGB', 'existing glass tint times transmission')
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = 1.
    tint.inputs[1].default_value = tuple(bsdf.inputs['Base Color'].default_value)
    links.new(transmission.outputs[0], tint.inputs[2])
    transparent = node('ShaderNodeBsdfTransparent', 'attenuated shadow transmission')
    links.new(tint.outputs['Color'], transparent.inputs['Color'])
    path = node('ShaderNodeLightPath', 'shadow rays only')
    mix = node('ShaderNodeMixShader', 'preserve camera refraction')
    links.new(path.outputs['Is Shadow Ray'], mix.inputs[0])
    links.new(bsdf.outputs['BSDF'], mix.inputs[1])
    links.new(transparent.outputs['BSDF'], mix.inputs[2])
    # Only this one original output link is replaced. Every original Principled
    # input and normal stays exactly as loaded for all non-shadow rays.
    links.new(mix.outputs[0], output.inputs['Surface'])


def prepare_s13_daylight(scene, scene_id):
    """Apply one source-guarded, S13-only direct-shadow transport candidate."""
    if scene_id not in SCENES:
        return None
    sun = scene.objects.get(SUN_NAME)
    if sun is None or sun.type != 'LIGHT' or sun.data.type != 'SUN':
        raise ValueError('S13 source sun identity changed')
    if (sun.parent or sun.constraints or sun.rotation_mode != 'XYZ'
            or not _close(sun.delta_rotation_euler, (0, 0, 0))):
        raise ValueError('S13 sun transform is no longer the inspected static XYZ transform')
    if sun.animation_data and (sun.animation_data.action or sun.animation_data.drivers):
        raise ValueError('S13 sun object now has animation')
    if sun.data.animation_data and (sun.data.animation_data.action or sun.data.animation_data.drivers):
        raise ValueError('S13 sun data now has animation')
    if abs(sun.data.energy - EXPECTED_PREPARED_ENERGY) > .002:
        raise ValueError('S13 daylight must follow the inspected environment preparation')
    targets = {name: scene.objects.get(name) for name in CASTERS + RECEIVERS}
    if any(obj is None or obj.type != 'MESH' for obj in targets.values()):
        raise ValueError('S13 physical glass/floor/wall identity changed')
    for name in CASTERS:
        obj = targets[name]
        if len(obj.data.vertices) != 8 or len(obj.data.polygons) != 6 or obj.modifiers:
            raise ValueError('S13 closed window pane topology changed: ' + name)
        if len(obj.data.materials) != 1:
            raise ValueError('S13 window material slots changed: ' + name)
        material = obj.data.materials[0]
        bsdfs = [n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'] if material and material.use_nodes else []
        if (material is None or material.name != MATERIAL_NAME
                or len(bsdfs) != 1
                or abs(bsdfs[0].inputs['Transmission Weight'].default_value - 1) > 1e-6
                or abs(bsdfs[0].inputs['IOR'].default_value - IOR) > 1e-6
                or abs(bsdfs[0].inputs['Roughness'].default_value - .04) > 1e-5
                or not _close(bsdfs[0].inputs['Base Color'].default_value, BASE_COLOR)
                or any(socket.is_linked for socket in bsdfs[0].inputs)
                or any(p.use_smooth for p in obj.data.polygons) or obj.data.has_custom_normals):
            raise ValueError('S13 refractive window material changed: ' + name)
    glass = targets[CASTERS[0]].data.materials[0]
    if (any(targets[name].data.materials[0] != glass for name in CASTERS)
            or {o.name for o in scene.objects if o.type == 'MESH' and glass in list(o.data.materials)} != set(CASTERS)
            or not glass.use_transparent_shadow
            or scene.cycles.transparent_max_bounces < 2):
        raise ValueError('S13 glass users or transparent-shadow transport settings changed')
    marker = scene.get(MARKER)
    if marker is not None:
        if (marker != VERSION or not _close(_direction(sun), TARGET_DIRECTION)
                or sun.data.cycles.is_caustics_light
                or any(targets[n].cycles.is_caustics_caster for n in CASTERS)
                or any(targets[n].cycles.is_caustics_receiver for n in RECEIVERS)
                or _graph_hash(glass) != scene.get('master_s13_glass_graph_sha256')):
            raise ValueError('S13 daylight marker does not match actual state')
        return json.loads(scene['master_s13_daylight_evidence'])
    if not _close(_direction(sun), SOURCE_DIRECTION):
        raise ValueError('S13 source sun orientation changed before daylight preparation')
    if (sun.data.cycles.is_caustics_light
            or any(targets[n].cycles.is_caustics_caster for n in CASTERS)
            or any(targets[n].cycles.is_caustics_receiver for n in RECEIVERS)):
        raise ValueError('S13 source caustic opt-ins changed before preparation')
    outputs = [node for node in glass.node_tree.nodes if node.type == 'OUTPUT_MATERIAL']
    bsdf = next(node for node in glass.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
    if (len(glass.node_tree.nodes) != 2 or len(outputs) != 1
            or len(outputs[0].inputs['Surface'].links) != 1
            or outputs[0].inputs['Surface'].links[0].from_node != bsdf
            or outputs[0].inputs['Volume'].is_linked):
        raise ValueError('S13 source glass shader graph is no longer the inspected direct Principled surface')
    # All source guards precede mutation. No geometry, normal or contact moves.
    energy = float(sun.data.energy)
    color = list(sun.data.color)
    original_graph = _graph_hash(glass)
    sun.rotation_euler = TARGET_DIRECTION.to_track_quat('Z', 'Y').to_euler('XYZ')
    sun.data.cycles.is_caustics_light = False
    for name in CASTERS:
        targets[name].cycles.is_caustics_caster = False
    for name in RECEIVERS:
        targets[name].cycles.is_caustics_receiver = False
    _shadow_branch(glass, bsdf, outputs[0])
    graph_hash = _graph_hash(glass)
    cosine = abs(TARGET_DIRECTION.x)
    f0 = ((IOR - 1.) / (IOR + 1.)) ** 2
    transmission = (1. - f0) * (1. - (1. - cosine) ** 5)
    evidence = dict(version=VERSION, scene='S13', visual_gate='NOT_REVIEWED',
                    source_direction=list(SOURCE_DIRECTION),
                    target_direction=list(TARGET_DIRECTION),
                    unchanged_energy=energy, unchanged_color=color,
                    physical_panes=list(CASTERS), physical_receivers=list(RECEIVERS),
                    method='shadow-ray-only parallel-pane approximation with Schlick Fresnel and existing tint',
                    material=glass.name, original_material_graph_sha256=original_graph,
                    prepared_material_graph_sha256=graph_hash,
                    camera_shader='original unmodified Principled BSDF, IOR 1.5, roughness 0.04',
                    mnee_opt_ins=False, pane_faces_remain_flat=True,
                    sun_incidence_degrees=math.degrees(math.acos(cosine)),
                    per_interface_sun_transmission=transmission,
                    two_interface_sun_rgb_transmission=[(transmission * channel) ** 2 for channel in BASE_COLOR[:3]],
                    maximum_gain=1., no_light_energy_increment=True,
                    render_cost='unmeasured until GitHub canary')
    scene[MARKER] = VERSION
    scene['master_s13_glass_graph_sha256'] = graph_hash
    scene['master_s13_daylight_evidence'] = json.dumps(evidence, sort_keys=True)
    return evidence
