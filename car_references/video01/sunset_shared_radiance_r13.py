"""S08 candidate: one calibrated upper-sky RGB field for all ray families.

Actual D181 camera ENV validates the existing angular colour field. The
separate physical Nishita field is numerically about 11x brighter in the same
hood-reflection directions. Two measured paint-lobe reductions did not repair
that mismatch. Reuse the camera field above world Z=.1, without exposure or
energy normalization, for every non-camera ray. Preserve the previous lower
hemisphere with the existing smooth Z=0..0.1 transition.

This changes diffuse, glossy, transmission and indirect illumination together.
It is a lighting hypothesis, not a visual pass or recovered author lighting.
S03, S15 and all other shots retain their existing environment.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

VERSION = 'V01_R13_S08_SHARED_UPPER_SKY_RADIANCE_R01'
PREFIX = 'R13 shared sky radiance '
FRAME_RANGE = (144, 185)
HORIZON_Z = (0., .1)
CAMERA_STRENGTH = 1.
RADIANCE_GAIN = 1.


def profile_for_frame(frame):
    if isinstance(frame, bool) or not math.isfinite(float(frame)) or int(frame) != float(frame):
        raise ValueError('Shared sky radiance requires a finite reference-frame integer')
    frame = int(frame)
    if not FRAME_RANGE[0] <= frame <= FRAME_RANGE[1]:
        return None
    return {'shot': 8, 'frame': frame, 'frames': FRAME_RANGE,
            'upper_sky_radiance_gain': RADIANCE_GAIN, 'horizon_z': HORIZON_Z,
            'normalization': 'None; same scene-linear radiance as camera sky'}


def refine_sunset_shared_radiance(frame):
    """Call only for component shot8, after the existing R12 weather helper.

    The old backgrounds and their graph remain available as a frozen baseline.
    Exactly one original link, physical Background -> ray split, is replaced.
    No scene property or frame-dependent parameter selects a lighting variant.
    """
    profile = profile_for_frame(frame)
    if profile is None:
        return {'schema': VERSION, 'frame': int(frame), 'applied': False,
                'scene_mutated': False, 'reason': 'Only component S08 is in scope'}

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
    if any(n.name.startswith(PREFIX) for n in nodes):
        raise RuntimeError('Shared sky radiance may be applied only once to a fresh world')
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

    # Convert the old background's colour to radiance, retaining its real .4
    # strength. This is a unit-preserving lower-world copy, not a tuning gain.
    lower = nodes.new('ShaderNodeMixRGB')
    lower.name = PREFIX+'previous physical radiance units'
    lower.blend_type = 'MULTIPLY'
    lower.inputs[0].default_value = 1.
    lower.inputs[2].default_value = (physical.inputs['Strength'].default_value,)*3+(1.,)
    links.new(old_color, lower.inputs[1])
    shared = nodes.new('ShaderNodeMixRGB')
    shared.name = PREFIX+'same upper sky with preserved lower world'
    shared.blend_type = 'MIX'
    links.new(horizon.outputs['Result'], shared.inputs[0])
    links.new(lower.outputs[0], shared.inputs[1])
    links.new(camera_color, shared.inputs[2])
    replacement = nodes.new('ShaderNodeBackground')
    replacement.name = PREFIX+'one environment for every physical ray'
    replacement.inputs['Strength'].default_value = CAMERA_STRENGTH
    links.new(shared.outputs[0], replacement.inputs['Color'])
    links.new(replacement.outputs[0], split.inputs[1])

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
        raise RuntimeError('Shared radiance changed a protected production property')
    receipt = {'schema': VERSION, 'applied': True, 'frame': int(frame), 'shot': 8,
               'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'profile': profile, 'camera_branch_sha256_before': camera_before,
               'camera_branch_sha256_after': camera_after,
               'same_scene_linear_camera_radiance_for_world_z_at_least': HORIZON_Z[1],
               'previous_lower_hemisphere_preserved': True,
               'existing_world_nodes_unchanged': len(old_nodes),
               'new_world_nodes': [n.name for n in nodes if n not in old_nodes],
               'replaced_existing_links': [removed],
               'all_non_camera_rays_share_one_environment': True,
               'glossy_only_routing': False, 'new_light_path_nodes': 0,
               'SUN_paint_geometry_camera_compositor_exposure_preserved': True,
               'new_images_objects_materials_lights': 0,
               'cloud_source_image': cloud_image.name, 'cloud_source_sha256': CLOUD_SHA,
               'cloud_source_license': 'CC0-1.0', 'cloud_source_author': 'Greg Zaal',
               'cloud_source_page': 'https://polyhaven.com/a/cloud_layers',
               'reference_pixels_or_AI_used': False,
               'status': 'CANDIDATE_PENDING_NATIVE_PNG_AOV_PACK_REOPEN_AND_MOTION',
               'visual_pass': False, 'motion_pass': False,
               'limits': ['The camera palette is a scene-linear inverse-display hypothesis, not measured physical HDR.',
                          'Upper-sky radiance and directional illuminance change together; no brightness compensation.',
                          'Ground, both side panels, windshield and cabin visibility require native holdouts.',
                          'Lower-world radiance remains inherited; this is upper-sky coherence, not a recovered full environment.',
                          'All other shot worlds retain their prior state.']}
    # The caller records this in frame metadata. Do not add a World/Scene ID
    # property that could survive the builder's next component or frame.
    return receipt
