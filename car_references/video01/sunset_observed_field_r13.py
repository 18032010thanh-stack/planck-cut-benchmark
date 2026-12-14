"""Bounded S08 common radiance field, pending native visual/motion acceptance.

G181 removed the pale hood reflection but made road and facades much too dark.
Its full upper-hemisphere replacement applied sparse low-elevation colours to
unobserved sky. This candidate reanchors the SAME ten scene-linear colours to
the F166 camera and uses them inside five frozen world-direction frusta. The
entire prior physical field is retained exactly outside that inscribed union.

One Background feeds the active World Output directly for camera, diffuse,
glossy, transmission and indirect rays. No Light Path selection, new images,
per-material gain, energy normalization, exposure or road-material edit.
Three-degree inward feather is the largest whole-degree width that leaves all
ten measured directions on its unit-weight plateau. It is an explicit angular
inference, not a fit to native rendered colour. This file is not auto-hooked.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

VERSION = 'V01_R13_S08_BOUNDED_OBSERVED_SHARED_FIELD_R01'
PREFIX = 'R13 observed field '
FRAME_RANGE = (144, 185)
HORIZON_Z = (0., .1)
CAMERA_STRENGTH = 1.
DATA_PATH = Path(__file__).with_name('data') / 'sunset_observed_field_r13.json'
DATA_SHA256 = '7317dd83dc0e110c197a217dcada803821fa408c06cacea309422eab7e944f2f'
CAMERA_SHA256 = '0b66c274c994399929928361dc6ffbcdb4b31d03b32cf093720025bcbba91af4'
SUPPORT_FRAMES = (144, 156, 166, 181, 185)
FEATHER_DEGREES = 3.
INSET_DOT = 2e-6


def _dot(left, right):
    return sum(a * b for a, b in zip(left, right))


def _unit(value):
    norm = math.sqrt(_dot(value, value))
    if not math.isfinite(norm) or norm <= 1e-12:
        raise ValueError('Observed field needs a finite nonzero direction')
    return tuple(x / norm for x in value)


def _smoothstep(value):
    value = min(1., max(0., value))
    return value * value * (3. - 2. * value)


def load_frozen_data():
    """Verify angular data without loading Blender or any raster image."""
    from . import sunset_camera_r13 as camera
    from .sunset_sky import CLEAR_PALETTE, CLOUD_PALETTE
    payload = DATA_PATH.read_bytes()
    if hashlib.sha256(payload).hexdigest() != DATA_SHA256:
        raise RuntimeError('Observed angular field data changed')
    if hashlib.sha256(Path(camera.__file__).read_bytes()).hexdigest() != CAMERA_SHA256:
        raise RuntimeError('Frozen F camera changed; re-audit the angular calibration')
    data = json.loads(payload)
    if (tuple(data['support_key_frames']) != SUPPORT_FRAMES
            or data['inward_feather_degrees'] != FEATHER_DEGREES
            or data['support_inset_dot'] != INSET_DOT):
        raise RuntimeError('Observed angular support profile changed')
    for category, old in (('clear', CLEAR_PALETTE), ('cloud', CLOUD_PALETTE)):
        values = data['palettes'][category]
        if [row[1] for row in values] != [list(row[1]) for row in old]:
            raise RuntimeError('The ten observed RGB values or endpoint copies changed')
    location, forward, right, up = camera.camera_basis(data['calibration_frame'])
    focal = 1920. * camera.LENS_MM / camera.SENSOR_HEIGHT_MM
    for anchor in data['anchors']:
        x, y = anchor['source_xy']
        direction = _unit(tuple(f + r * (x - 540.) / focal + u * (960. - y) / focal
                                for f, r, u in zip(forward, right, up)))
        if max(abs(a - b) for a, b in zip(direction, anchor['world_direction'])) > 2e-12:
            raise RuntimeError('Frozen observed direction differs from F166 projection')
    ty = 18. / camera.LENS_MM
    tx = ty * 9. / 16.
    for frustum in data['frusta']:
        _, fw, rt, up = camera.camera_basis(frustum['frame'])
        planes = [_unit(tuple(f * extent + sign * v for f, v in zip(fw, axis)))
                  for extent, axis in ((tx, rt), (ty, up)) for sign in (1, -1)]
        if max(abs(a - b) for p, q in zip(planes, frustum['planes'])
               for a, b in zip(p, q)) > 2e-12:
            raise RuntimeError('Frozen support plane differs from the reviewed F camera')
    return data


def support_weight(direction, data=None):
    """Pure CPU reference for the shader; one fixed function for the shot."""
    data = data if data is not None else load_frozen_data()
    direction = _unit(direction)
    signed_dot = max(min(_dot(direction, plane) for plane in frustum['planes'])
                     for frustum in data['frusta'])
    angle = math.asin(min(1., max(-1., signed_dot - INSET_DOT)))
    support = _smoothstep(angle / math.radians(FEATHER_DEGREES))
    return support * _smoothstep(direction[2] / HORIZON_Z[1])


def profile_for_frame(frame):
    if isinstance(frame, bool) or not math.isfinite(float(frame)) or int(frame) != float(frame):
        raise ValueError('Observed shared sky requires a finite reference-frame integer')
    frame = int(frame)
    if not FRAME_RANGE[0] <= frame <= FRAME_RANGE[1]:
        return None
    return {'shot': 8, 'frame': frame, 'frames': FRAME_RANGE,
            'calibration_frame': 166, 'support_frames': SUPPORT_FRAMES,
            'support_is_world_fixed': True, 'inward_feather_degrees': FEATHER_DEGREES,
            'numerical_inset_dot': INSET_DOT, 'horizon_z': HORIZON_Z,
            'radiance_gain': 1., 'normalization': 'None'}


def refine_sunset_observed_field(frame):
    """Use instead of G, immediately after retained R12 weather, for S08.

    Does not modify any old node or colour value. Removes only the final
    Mix Shader -> World Output link; the original camera/physical subgraphs
    remain as an auditable baseline. No persistent Scene/World selector.
    """
    profile = profile_for_frame(frame)
    if profile is None:
        return {'schema': VERSION, 'frame': int(frame), 'applied': False,
                'scene_mutated': False, 'reason': 'Only component S08 is in scope'}

    data = load_frozen_data()
    import bpy
    from mathutils import Vector
    from .clean_reflection_environment_refinement import (
        PREFIX as PREVIOUS_PREFIX, PROFILES, CLOUD_SHA, _close, _only_link,
        _links_record, _graph_record, _camera_cloud_contract)
    from .sunset_physical_sky_alignment import (
        _node_record, _camera_branch_fingerprint, _object_snapshot)
    from .sunset_sky import CLEAR_PALETTE, CLOUD_PALETTE

    scene = bpy.context.scene
    world = scene.world
    if not world or not world.use_nodes or not scene.camera:
        raise RuntimeError('Shared radiance requires the completed S08 world and camera')
    nodes, links = world.node_tree.nodes, world.node_tree.links
    if any(n.name.startswith((PREFIX, 'R13 shared sky radiance ')) for n in nodes):
        raise RuntimeError('Observed field replaces G; neither helper may already exist in a fresh world')
    expected = dict(PROFILES[8], shot=8)
    physical = nodes.get(expected['physical_background'])
    camera_background = nodes.get('Background')
    if (not physical or physical.type != 'BACKGROUND' or not camera_background
            or camera_background.type != 'BACKGROUND'
            or physical.inputs['Strength'].is_linked
            or not _close(physical.inputs['Strength'].default_value, expected['physical_strength'])
            or camera_background.inputs['Strength'].is_linked
            or not _close(camera_background.inputs['Strength'].default_value, CAMERA_STRENGTH)):
        raise RuntimeError('Shared radiance backgrounds differ from actual D181 units')
    outputs = [n for n in nodes if n.type == 'OUTPUT_WORLD' and n.is_active_output]
    if len(outputs) != 1:
        raise RuntimeError('Shared radiance requires exactly one active world output')
    split = _only_link(outputs[0].inputs['Surface'], 'MIX_SHADER').from_node
    old_link = _only_link(split.inputs[1], 'BACKGROUND')
    if (old_link.from_node != physical
            or _only_link(split.inputs[2], 'BACKGROUND').from_node != camera_background
            or _only_link(split.inputs[0], 'LIGHT_PATH').from_socket.name != 'Is Camera Ray'):
        raise RuntimeError('All non-camera paths must share the existing physical input')
    camera_before, camera_nodes, _ = _camera_branch_fingerprint(camera_background, links)
    coverage, altitude, cloud_image = _camera_cloud_contract(nodes, camera_nodes, expected, bpy)
    camera_color = _only_link(camera_background.inputs['Color'], 'MIX_RGB').from_socket
    mix = camera_color.node
    if (mix.blend_type != 'MIX' or mix.use_clamp
            or _only_link(mix.inputs[0]).from_socket != coverage):
        raise RuntimeError('The calibrated upper sky must retain the original cloud mixture')
    for name, palette in (('S08 observed clear teal atmosphere', CLEAR_PALETTE),
                          ('S08 observed warm cloud illumination', CLOUD_PALETTE)):
        node = nodes.get(name)
        if (node is None or node.type != 'VALTORGB' or node not in camera_nodes
                or node.color_ramp.interpolation != 'LINEAR'
                or len(node.color_ramp.elements) != len(palette)
                or _only_link(node.inputs[0]).from_socket != altitude):
            raise RuntimeError('The measured sky palette or world-altitude binding changed')
        for element, (z, rgb) in zip(node.color_ramp.elements, palette):
            if not _close(element.position, z) or not _close(element.color, (*rgb, 1.)):
                raise RuntimeError('The measured scene-linear sky palette changed')
    if _only_link(mix.inputs[1]).from_node != nodes['S08 observed clear teal atmosphere']:
        raise RuntimeError('Clear sky must be the zero-coverage field')
    shade = _only_link(mix.inputs[2], 'MIX_RGB').from_node
    detail = _only_link(shade.inputs[2], 'MAP_RANGE').from_node
    gray = _only_link(detail.inputs['Value'], 'RGBTOBW').from_node
    if (shade.blend_type != 'MULTIPLY' or shade.use_clamp
            or shade.inputs[0].is_linked or not _close(shade.inputs[0].default_value, 1.)
            or _only_link(shade.inputs[1]).from_node != nodes['S08 observed warm cloud illumination']
            or not detail.clamp or detail.interpolation_type != 'LINEAR'
            or any(detail.inputs[k].is_linked for k in ('From Min', 'From Max', 'To Min', 'To Max'))
            or not _close([detail.inputs[k].default_value for k in
                           ('From Min', 'From Max', 'To Min', 'To Max')], (.10, .95, .88, 1.08))
            or _only_link(gray.inputs[0], 'TEX_ENVIRONMENT').from_node.image != cloud_image):
        raise RuntimeError('The calibrated licensed cloud detail path changed')
    # Native Blender4.3.2 stores node names in63 UTF-8 bytes. These ASCII names
    # are bound to the exact truncated D181 receipt, not a fuzzy prefix search.
    horizon = nodes.get((PREVIOUS_PREFIX+'continuous preserved lower-world horizon')[:63])
    old_color = _only_link(physical.inputs['Color'], 'MIX_RGB').from_socket
    if (old_color.node.name != (PREVIOUS_PREFIX+'physical color with unchanged lower hemisphere')[:63]
            or not horizon or horizon.type != 'MAP_RANGE' or not horizon.clamp
            or horizon.interpolation_type != 'SMOOTHSTEP'
            or any(horizon.inputs[k].is_linked for k in ('From Min', 'From Max', 'To Min', 'To Max'))
            or not _close([horizon.inputs[k].default_value for k in
                           ('From Min', 'From Max', 'To Min', 'To Max')], (*HORIZON_Z, 0., 1.))
            or _only_link(horizon.inputs['Value']).from_socket != altitude):
        raise RuntimeError('The previously reviewed lower-world transition changed')
    previous = json.loads(world.get('clean_reflection_environment_diagnostics_json', '{}'))
    if (not previous.get('applied') or previous.get('shot') != 8
            or previous.get('frame') != int(frame) or previous.get('mode') != 'coherent'
            or previous.get('profile', {}).get('neutral_gain') != expected['gains']['coherent']):
        raise RuntimeError('Shared radiance must follow the retained R12 weather baseline')
    suns = [o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
    if len(suns) != 1 or suns[0].name != 'Directional sunlight':
        raise RuntimeError('Shared radiance must retain exactly the actual S08 SUN')
    sun = suns[0]
    bpy.context.view_layer.update()
    source = (sun.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    if (not _close(source, expected['sun_direction'])
            or not _close(sun.data.energy, expected['sun_energy'])
            or not _close(sun.data.color, expected['sun_color'])
            or not _close(sun.data.angle, math.radians(1))):
        raise RuntimeError('The actual SUN changed from the measured S08 baseline')

    if (scene.camera.data.sensor_fit != 'VERTICAL'
            or not _close(scene.camera.data.sensor_height, data['camera_vertical_sensor_mm'])
            or not _close(scene.camera.data.lens, data['camera_lens_mm'])
            or not _close((scene.camera.data.shift_x, scene.camera.data.shift_y), (0., 0.))):
        raise RuntimeError('Observed field requires the frozen F camera calibration')
    # Replace the final ray-split output, not just its non-camera input.
    # Camera and all physical paths then evaluate exactly the same field.
    old_link = _only_link(outputs[0].inputs['Surface'], 'MIX_SHADER')
    old_nodes = list(nodes)
    old_records = [_node_record(n) for n in old_nodes]
    old_links = _links_record(links, old_nodes)
    removed = (old_link.from_node.name, old_link.from_socket.identifier,
               old_link.to_node.name, old_link.to_socket.identifier)
    objects_before = _object_snapshot(scene)
    data_before = (tuple(m.as_pointer() for m in bpy.data.meshes),
                   tuple(m.as_pointer() for m in bpy.data.materials),
                   tuple(i.as_pointer() for i in bpy.data.images))
    materials_before = [_graph_record(m.node_tree, _node_record) for m in bpy.data.materials]
    compositor_before = _graph_record(scene.node_tree, _node_record)
    camera = scene.camera
    camera_before_data = (camera.data.lens, camera.data.sensor_fit, camera.data.sensor_width,
                          camera.data.sensor_height, camera.data.shift_x, camera.data.shift_y)
    sun_before = (sun.data.energy, tuple(sun.data.color), sun.data.angle)
    view_before = (scene.view_settings.exposure, scene.view_settings.view_transform,
                   scene.view_settings.look, scene.view_settings.gamma)

    # Same unit world direction feeds the frozen support for all ray families.
    coordinates = _only_link(altitude.node.inputs[0], 'TEX_COORD').from_socket
    unit = nodes.new('ShaderNodeVectorMath')
    unit.name = PREFIX + 'unit world direction'
    unit.operation = 'NORMALIZE'
    links.new(coordinates, unit.inputs[0])

    def math_node(operation, label, left, right=None):
        node = nodes.new('ShaderNodeMath')
        node.name = PREFIX + label
        node.operation = operation
        for index, value in enumerate((left, right)):
            if value is None:
                continue
            if isinstance(value, (float, int)):
                node.inputs[index].default_value = value
            else:
                links.new(value, node.inputs[index])
        return node.outputs[0]

    margins = []
    for frustum in data['frusta']:
        dots = []
        for index, plane in enumerate(frustum['planes']):
            node = nodes.new('ShaderNodeVectorMath')
            node.name = PREFIX + 'F%d plane%d' % (frustum['frame'], index)
            node.operation = 'DOT_PRODUCT'
            links.new(unit.outputs['Vector'], node.inputs[0])
            node.inputs[1].default_value = plane
            dots.append(node.outputs['Value'])
        margin = dots[0]
        for index, dot in enumerate(dots[1:], 1):
            margin = math_node('MINIMUM', 'F%d inside%d' % (frustum['frame'], index), margin, dot)
        margins.append(margin)
    union = margins[0]
    for index, margin in enumerate(margins[1:], 1):
        union = math_node('MAXIMUM', 'fixed union%d' % index, union, margin)
    inset = math_node('SUBTRACT', 'conservative floating point inset', union, INSET_DOT)
    clipped = math_node('MAXIMUM', 'asin lower domain', inset, -1.)
    clipped = math_node('MINIMUM', 'asin upper domain', clipped, 1.)
    angle = math_node('ARCSINE', 'signed angular margin', clipped)
    feather = nodes.new('ShaderNodeMapRange')
    feather.name = PREFIX + 'inward angular feather'
    feather.clamp = True
    feather.interpolation_type = 'SMOOTHSTEP'
    for key, value in (('From Min', 0.), ('From Max', math.radians(FEATHER_DEGREES)),
                       ('To Min', 0.), ('To Max', 1.)):
        feather.inputs[key].default_value = value
    links.new(angle, feather.inputs['Value'])
    weight = math_node('MULTIPLY', 'bounded support times horizon',
                       feather.outputs['Result'], horizon.outputs['Result'])

    # Copy native float32 colour values exactly, changing only new knot Z.
    ramps = {}
    for category, old_name in (('clear', 'S08 observed clear teal atmosphere'),
                               ('cloud', 'S08 observed warm cloud illumination')):
        source_ramp = nodes[old_name].color_ramp
        values = data['palettes'][category]
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.name = PREFIX + category + ' F166 reanchored palette'
        ramp.color_ramp.interpolation = source_ramp.interpolation
        ramp.color_ramp.color_mode = source_ramp.color_mode
        ramp.color_ramp.hue_interpolation = source_ramp.hue_interpolation
        for element in list(ramp.color_ramp.elements)[1:]:
            ramp.color_ramp.elements.remove(element)
        for index, (z, _rgb) in enumerate(values):
            element = (ramp.color_ramp.elements[0] if index == 0
                       else ramp.color_ramp.elements.new(z))
            element.position = z
            element.color = tuple(source_ramp.elements[index].color)
        links.new(altitude, ramp.inputs[0])
        if [tuple(e.color) for e in ramp.color_ramp.elements] != [
                tuple(e.color) for e in source_ramp.elements]:
            raise RuntimeError('Reanchoring changed native RGB values')
        ramps[category] = ramp
    new_shade = nodes.new('ShaderNodeMixRGB')
    new_shade.name = PREFIX + 'unchanged licensed cloud detail'
    new_shade.blend_type = 'MULTIPLY'
    new_shade.inputs[0].default_value = 1.
    links.new(ramps['cloud'].outputs[0], new_shade.inputs[1])
    links.new(detail.outputs['Result'], new_shade.inputs[2])
    observed = nodes.new('ShaderNodeMixRGB')
    observed.name = PREFIX + 'reanchored clear and cloud field'
    observed.blend_type = 'MIX'
    links.new(coverage, observed.inputs[0])
    links.new(ramps['clear'].outputs[0], observed.inputs[1])
    links.new(new_shade.outputs[0], observed.inputs[2])

    # .4 converts the inherited physical Background colour to its radiance
    # units. It is not a new gain, fit, normalization or exposure compensation.
    prior = nodes.new('ShaderNodeMixRGB')
    prior.name = PREFIX + 'prior physical radiance units'
    prior.blend_type = 'MULTIPLY'
    prior.inputs[0].default_value = 1.
    prior.inputs[2].default_value = (physical.inputs['Strength'].default_value,) * 3 + (1.,)
    links.new(old_color, prior.inputs[1])
    shared = nodes.new('ShaderNodeMixRGB')
    shared.name = PREFIX + 'one field inside and outside support'
    shared.blend_type = 'MIX'
    links.new(weight, shared.inputs[0])
    links.new(prior.outputs[0], shared.inputs[1])
    links.new(observed.outputs[0], shared.inputs[2])
    replacement = nodes.new('ShaderNodeBackground')
    replacement.name = PREFIX + 'one world for every ray family'
    replacement.inputs['Strength'].default_value = 1.
    links.new(shared.outputs[0], replacement.inputs['Color'])
    links.new(replacement.outputs[0], outputs[0].inputs['Surface'])

    reachable, stack = set(), [replacement]
    while stack:
        node = stack.pop()
        if node in reachable:
            continue
        reachable.add(node)
        stack.extend(link.from_node for socket in node.inputs for link in socket.links)
    if (any(node.type == 'LIGHT_PATH' for node in reachable)
            or _only_link(outputs[0].inputs['Surface']).from_node != replacement):
        raise RuntimeError('The active world must be one identical field for all rays')

    camera_after, _, _ = _camera_branch_fingerprint(camera_background, links)
    expected_old_links = list(old_links)
    expected_old_links.remove(removed)
    if (camera_before != camera_after or [_node_record(n) for n in old_nodes] != old_records
            or _links_record(links, old_nodes) != expected_old_links
            or _object_snapshot(scene) != objects_before
            or data_before != (tuple(m.as_pointer() for m in bpy.data.meshes),
                               tuple(m.as_pointer() for m in bpy.data.materials),
                               tuple(i.as_pointer() for i in bpy.data.images))
            or materials_before != [_graph_record(m.node_tree, _node_record) for m in bpy.data.materials]
            or compositor_before != _graph_record(scene.node_tree, _node_record)
            or camera_before_data != (camera.data.lens, camera.data.sensor_fit, camera.data.sensor_width,
                                     camera.data.sensor_height, camera.data.shift_x, camera.data.shift_y)
            or sun_before != (sun.data.energy, tuple(sun.data.color), sun.data.angle)
            or view_before != (scene.view_settings.exposure, scene.view_settings.view_transform,
                              scene.view_settings.look, scene.view_settings.gamma)):
        raise RuntimeError('Observed field changed a protected production property')
    return {
        'schema': VERSION, 'applied': True, 'frame': int(frame), 'shot': 8,
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'data_sha256': DATA_SHA256, 'camera_helper_sha256': CAMERA_SHA256,
        'profile': profile, 'source_colour_observations_sha256': data['source_colour_observations_sha256'],
        'ten_observed_RGB_values_unchanged': True,
        'all_ten_measured_directions_on_unit_support_plateau': all(
            support_weight(a['world_direction'], data) == 1. for a in data['anchors']),
        'palette_reanchored_world_Z_once_at_F166': True,
        'same_world_function_for_camera_diffuse_glossy_transmission_indirect': True,
        'physical_prior_exact_outside_five_frusta': True,
        'five_frusta_are_inscribed_subset_of_full_shot_view_union': True,
        'previous_lower_hemisphere_preserved': True,
        'camera_baseline_branch_sha256_before': camera_before,
        'camera_baseline_branch_sha256_after': camera_after,
        'camera_baseline_retained_but_not_routed_to_active_output': True,
        'existing_world_nodes_unchanged': len(old_nodes),
        'new_world_nodes': [n.name for n in nodes if n not in old_nodes],
        'active_light_path_nodes': 0, 'new_light_path_nodes': 0,
        'replaced_existing_links': [removed],
        'SUN_paint_geometry_camera_compositor_exposure_preserved': True,
        'new_images_objects_materials_lights': 0,
        'cloud_source_image': cloud_image.name, 'cloud_source_sha256': CLOUD_SHA,
        'cloud_source_license': 'CC0-1.0', 'cloud_source_author': 'Greg Zaal',
        'cloud_source_page': 'https://polyhaven.com/a/cloud_layers',
        'reference_raster_pixels_or_AI_used': False,
        'status': 'CANDIDATE_PENDING_NATIVE_PNG_AOV_PACK_REOPEN_AND_MOTION',
        'visual_pass': False, 'motion_pass': False,
        'limits': [
            'The ten numeric palette samples are an inverse-display hypothesis, not measured physical HDR.',
            'Frustum support is an upper bound on observed sky; scene objects occlude some directions.',
            'Five-frustum inner approximation omits tiny corners of the dense quarter-frame view union.',
            'Three-degree inward feather is constrained by measured-anchor directions, not rendered colour.',
            'The field is continuous; piecewise-linear palettes and min/max support have gradient seams.',
            'An inferred transition to the untouched prior may remain visible near top/side image boundaries.',
            'No brightness compensation; road, front, side panels and cabin require native holdouts.',
            'Other shot worlds are unchanged.']}
