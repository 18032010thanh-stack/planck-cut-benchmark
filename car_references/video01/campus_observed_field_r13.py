"""Bounded S15 common world field; isolated candidate, not auto-hooked.

The current campus palette is an approximate authored radiometry hypothesis.
It is retained exactly, including its same-SUN halo/core. No source pixel XY
anchors or colour calibration are invented. Five fixed camera frusta include
the existing vertical shift; only their inward-feathered union uses this field.
Outside it, the current physical world is unchanged. One active Background
serves every ray family. Explicit SUN, paint, camera and compositor stay fixed.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

VERSION = 'V01_R13_S15_BOUNDED_CURRENT_PALETTE_SHARED_FIELD_R01'
PREFIX = 'R13 campus observed '
FRAME_RANGE = (279, 290)
SUPPORT_FRAMES = (279, 282, 285, 288, 290)
FEATHER_DEGREES = 3.
INSET_DOT = 2e-6
HORIZON_Z = (0., .1)
DATA_PATH = Path(__file__).with_name('data')/'campus_observed_field_r13.json'
DATA_SHA256 = 'bda5aa35328babef0165bcf6b60a25e827107eadafc6cfc9c790ddb051f8b5b6'


def _dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def _unit(value):
    length = math.sqrt(_dot(value, value))
    if not math.isfinite(length) or length <= 1e-12:
        raise ValueError('Campus angular field needs a finite nonzero direction')
    return tuple(x/length for x in value)


def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def _smoothstep(value):
    value = min(1., max(0., value))
    return value*value*(3.-2.*value)


def camera_basis(frame):
    from .campus_relative_motion import camera_pose
    pose = camera_pose(frame)
    fw = _unit(tuple(t-c for t, c in zip(pose['target'], pose['location'])))
    r = _unit((fw[1], -fw[0], 0.))
    u = _cross(r, fw)
    roll = pose['roll']
    right = tuple(x*math.cos(roll)+y*math.sin(roll) for x, y in zip(r, u))
    up = tuple(y*math.cos(roll)-x*math.sin(roll) for x, y in zip(r, u))
    return pose['location'], fw, right, up


def frustum_planes(frame):
    from .campus_relative_motion import camera_pose
    pose = camera_pose(frame)
    _, fw, right, up = camera_basis(frame)
    ty = 18./pose['lens']
    tx = ty*9./16.
    shift = 2.*pose['shift_y']*ty
    return [_unit(tuple(f*tx+r for f, r in zip(fw, right))),
            _unit(tuple(f*tx-r for f, r in zip(fw, right))),
            _unit(tuple(f*(ty+shift)-u for f, u in zip(fw, up))),
            _unit(tuple(f*(ty-shift)+u for f, u in zip(fw, up)))]


def load_frozen_data():
    from . import campus_relative_motion as camera
    from . import location_campus as appearance
    from . import clean_reflection_environment_refinement as prior
    payload = DATA_PATH.read_bytes()
    if hashlib.sha256(payload).hexdigest() != DATA_SHA256:
        raise RuntimeError('Frozen S15 angular data changed')
    data = json.loads(payload)
    for name, module in (('camera_module_sha256', camera),
                         ('appearance_module_sha256', appearance),
                         ('prior_world_module_sha256', prior)):
        if hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest() != data[name]:
            raise RuntimeError('Reviewed S15 dependency changed: '+name)
    if (tuple(data['frame_range']) != FRAME_RANGE
            or tuple(data['support_key_frames']) != SUPPORT_FRAMES
            or data['inward_feather_degrees'] != FEATHER_DEGREES
            or data['support_inset_dot'] != INSET_DOT
            or tuple(data['horizon_z']) != HORIZON_Z
            or data['palette_reanchored'] or data['independent_source_xy_anchors']):
        raise RuntimeError('S15 support/palette provenance changed')
    for frame in range(FRAME_RANGE[0], FRAME_RANGE[1]+1):
        pose = camera.camera_pose(frame)
        if (pose['lens'] != data['camera_lens_mm'] or pose['shift_x'] != 0.
                or pose['shift_y'] != data['camera_shift_y']):
            raise RuntimeError('S15 lens or asymmetric image shift changed')
        profile = {k: v for k, v in appearance.campus_appearance_profile(frame).items() if k != 'frame'}
        if profile != data['appearance_profile_without_frame']:
            raise RuntimeError('Current campus palette/halo differs from the frozen hypothesis')
    if [f['frame'] for f in data['frusta']] != list(SUPPORT_FRAMES):
        raise RuntimeError('The five fixed S15 support frusta changed')
    for row in data['frusta']:
        if max(abs(a-b) for p, q in zip(frustum_planes(row['frame']), row['planes'])
               for a, b in zip(p, q)) > 2e-12:
            raise RuntimeError('S15 frozen plane disagrees with the current shifted camera')
    return data


def support_weight(direction, data=None):
    data = data if data is not None else load_frozen_data()
    d = _unit(direction)
    signed = max(min(_dot(d, p) for p in f['planes']) for f in data['frusta'])
    angle = math.asin(max(-1., min(1., signed-INSET_DOT)))
    return (_smoothstep(angle/math.radians(FEATHER_DEGREES))
            * _smoothstep(d[2]/HORIZON_Z[1]))


def profile_for_frame(frame):
    if isinstance(frame, bool) or not math.isfinite(float(frame)) or int(frame) != float(frame):
        raise ValueError('Campus common field requires a finite integer reference frame')
    frame = int(frame)
    if not FRAME_RANGE[0] <= frame <= FRAME_RANGE[1]:
        return None
    return {'shot': 15, 'frame': frame, 'frames': FRAME_RANGE,
            'support_frames': SUPPORT_FRAMES, 'support_is_world_fixed': True,
            'shift_y': -.1909, 'inward_feather_degrees': FEATHER_DEGREES,
            'support_inset_dot': INSET_DOT, 'horizon_z': HORIZON_Z,
            'radiance_gain': 1., 'energy_normalization': 'None',
            'palette_reanchored': False, 'radiometry': 'Retained approximate camera palette',
            'same_key_analytic_halo_core': 'Retained in shared observed field; replace prior, do not add atop prior'}


def refine_campus_observed_field(frame):
    """After retained coherent R12 campus weather, before render. Not hooked."""
    profile = profile_for_frame(frame)
    if profile is None:
        return {'schema': VERSION, 'frame': int(frame), 'applied': False,
                'scene_mutated': False, 'reason': 'Only S15 is in scope'}
    data = load_frozen_data()
    app = data['appearance_profile_without_frame']
    import bpy
    from mathutils import Vector
    from .clean_reflection_environment_refinement import (
        PREFIX as OLD_PREFIX, PROFILES, CLOUD_SHA, _close, _only_link,
        _links_record, _graph_record, _camera_cloud_contract)
    from .sunset_physical_sky_alignment import (
        _node_record, _camera_branch_fingerprint, _object_snapshot)

    scene = bpy.context.scene
    world = scene.world
    if not world or not world.use_nodes or not scene.camera:
        raise RuntimeError('S15 common field needs the completed native world/camera')
    nodes, links = world.node_tree.nodes, world.node_tree.links
    if any(n.name.startswith(PREFIX) for n in nodes):
        raise RuntimeError('S15 observed field already exists in this world')
    expected = dict(PROFILES[15], shot=15)
    physical = nodes.get(expected['physical_background'])
    camera_bg = nodes.get('Background')
    if (not physical or physical.type != 'BACKGROUND' or not camera_bg
            or camera_bg.type != 'BACKGROUND' or physical.inputs['Strength'].is_linked
            or not _close(physical.inputs['Strength'].default_value, .42)
            or camera_bg.inputs['Strength'].is_linked
            or not _close(camera_bg.inputs['Strength'].default_value, 1.)):
        raise RuntimeError('S15 physical/camera radiance units changed')
    outputs = [n for n in nodes if n.type == 'OUTPUT_WORLD' and n.is_active_output]
    if len(outputs) != 1:
        raise RuntimeError('S15 requires one active world output')
    output_link = _only_link(outputs[0].inputs['Surface'], 'MIX_SHADER')
    split = output_link.from_node
    if (_only_link(split.inputs[1], 'BACKGROUND').from_node != physical
            or _only_link(split.inputs[2], 'BACKGROUND').from_node != camera_bg
            or _only_link(split.inputs[0], 'LIGHT_PATH').from_socket.name != 'Is Camera Ray'):
        raise RuntimeError('S15 original camera/physical world split changed')
    camera_before, camera_nodes, _ = _camera_branch_fingerprint(camera_bg, links)
    coverage, altitude, cloud_image = _camera_cloud_contract(nodes, camera_nodes, expected, bpy)
    direction = _only_link(altitude.node.inputs[0], 'VECT_MATH').from_socket
    if direction.node.operation != 'NORMALIZE':
        raise RuntimeError('S15 must use its existing normalized world direction')
    clear = nodes.get('S15 observed teal clear atmosphere')
    cloud_mix = nodes.get('S15 sunlit cream clouds over clear atmosphere')
    if (not clear or clear.type != 'VALTORGB' or clear.color_ramp.interpolation != 'LINEAR'
            or _only_link(clear.inputs[0]).from_socket != altitude
            or len(clear.color_ramp.elements) != len(app['clear_sky_palette'])
            or not cloud_mix or cloud_mix.type != 'MIX_RGB'
            or cloud_mix.blend_type != 'MIX' or cloud_mix.use_clamp
            or _only_link(cloud_mix.inputs[0]).from_socket != coverage
            or _only_link(cloud_mix.inputs[1]).from_node != clear
            or cloud_mix.inputs[2].is_linked
            or not _close(cloud_mix.inputs[2].default_value, (*app['cloud_color'], 1.))):
        raise RuntimeError('S15 retained clear/cloud mixture changed')
    for element, (z, rgb) in zip(clear.color_ramp.elements, app['clear_sky_palette']):
        if not _close(element.position, z) or not _close(element.color, (*rgb, 1.)):
            raise RuntimeError('S15 approximate palette values changed')
    color = cloud_mix.outputs['Color']
    positive = None
    for label, power_key, color_key in (('halo', 'solar_halo_power', 'solar_halo_color'),
                                        ('soft core', 'solar_core_power', 'solar_core_color')):
        glow = nodes.get('S15 same-key visible '+label)
        falloff = nodes.get('S15 world sun '+label+' falloff')
        if (not glow or glow.type != 'MIX_RGB' or glow.blend_type != 'ADD' or glow.use_clamp
                or _only_link(glow.inputs[1]).from_socket != color
                or glow.inputs[2].is_linked
                or not _close(glow.inputs[2].default_value, (*app[color_key], 1.))
                or not falloff or falloff.type != 'MATH' or falloff.operation != 'POWER'
                or falloff.inputs[1].is_linked or not _close(falloff.inputs[1].default_value, app[power_key])
                or _only_link(glow.inputs[0]).from_node != falloff):
            raise RuntimeError('S15 same-key circumsolar lobe changed: '+label)
        source = _only_link(falloff.inputs[0], 'MATH').from_node
        if positive is not None and positive != source:
            raise RuntimeError('S15 solar lobes must use the same angular direction')
        positive = source
        color = glow.outputs['Color']
    if (_only_link(camera_bg.inputs['Color']).from_socket != color
            or positive.operation != 'MAXIMUM' or positive.inputs[1].is_linked
            or not _close(positive.inputs[1].default_value, 0.)):
        raise RuntimeError('S15 existing visible field or positive solar cosine changed')
    dot = _only_link(positive.inputs[0], 'VECT_MATH').from_node
    if (dot.operation != 'DOT_PRODUCT' or _only_link(dot.inputs[0]).from_socket != direction
            or dot.inputs[1].is_linked or not _close(dot.inputs[1].default_value, app['source_direction'])):
        raise RuntimeError('S15 circumsolar field no longer uses the actual SUN direction')
    horizon = nodes.get((OLD_PREFIX+'continuous preserved lower-world horizon')[:63])
    old_color = _only_link(physical.inputs['Color'], 'MIX_RGB').from_socket
    if (old_color.node.name != (OLD_PREFIX+'physical color with unchanged lower hemisphere')[:63]
            or not horizon or horizon.type != 'MAP_RANGE' or not horizon.clamp
            or horizon.interpolation_type != 'SMOOTHSTEP'
            or any(horizon.inputs[k].is_linked for k in ('From Min', 'From Max', 'To Min', 'To Max'))
            or not _close([horizon.inputs[k].default_value for k in ('From Min', 'From Max', 'To Min', 'To Max')], (*HORIZON_Z, 0., 1.))
            or _only_link(horizon.inputs['Value']).from_socket != altitude):
        raise RuntimeError('S15 prior/horizon differs from the reviewed coherent weather')
    prior_receipt = json.loads(world.get('clean_reflection_environment_diagnostics_json', '{}'))
    if (not prior_receipt.get('applied') or prior_receipt.get('shot') != 15
            or prior_receipt.get('frame') != int(frame) or prior_receipt.get('mode') != 'coherent'
            or prior_receipt.get('profile', {}).get('neutral_gain') != expected['gains']['coherent']):
        raise RuntimeError('S15 common field must follow the retained coherent weather')
    suns = [o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
    if len(suns) != 1 or suns[0].name != 'Directional sunlight':
        raise RuntimeError('S15 must retain the single explicit native SUN')
    sun = suns[0]
    bpy.context.view_layer.update()
    sun_direction = (sun.matrix_world.to_3x3()@Vector((0, 0, 1))).normalized()
    if (not _close(sun_direction, expected['sun_direction'])
            or not _close(sun.data.energy, expected['sun_energy'])
            or not _close(sun.data.color, expected['sun_color'])
            or not _close(sun.data.angle, math.radians(1.))):
        raise RuntimeError('S15 explicit key differs from its unchanged baseline')
    camera = scene.camera
    location, fw, right, up = camera_basis(frame)
    expected_matrix = [right[0], up[0], -fw[0], location[0],
                       right[1], up[1], -fw[1], location[1],
                       right[2], up[2], -fw[2], location[2], 0., 0., 0., 1.]
    if (camera.data.sensor_fit != 'VERTICAL'
            or not _close(camera.data.sensor_height, data['camera_vertical_sensor_mm'])
            or not _close(camera.data.lens, data['camera_lens_mm'])
            or not _close((camera.data.shift_x, camera.data.shift_y), (0., data['camera_shift_y']))
            or max(abs(a-b) for a, b in zip(expected_matrix, [x for row in camera.matrix_world for x in row])) > 2e-6):
        raise RuntimeError('S15 current camera path or asymmetric frustum changed')

    old_nodes = list(nodes)
    old_records = [_node_record(n) for n in old_nodes]
    old_links = _links_record(links, old_nodes)
    removed = (output_link.from_node.name, output_link.from_socket.identifier,
               output_link.to_node.name, output_link.to_socket.identifier)
    objects_before = _object_snapshot(scene)
    data_before = (tuple(m.as_pointer() for m in bpy.data.meshes), tuple(m.as_pointer() for m in bpy.data.materials), tuple(i.as_pointer() for i in bpy.data.images))
    materials_before = [_graph_record(m.node_tree, _node_record) for m in bpy.data.materials]
    compositor_before = _graph_record(scene.node_tree, _node_record)
    camera_before_data = (camera.data.lens, camera.data.sensor_fit, camera.data.sensor_width, camera.data.sensor_height, camera.data.shift_x, camera.data.shift_y)
    sun_before = (sun.data.energy, tuple(sun.data.color), sun.data.angle)
    view_before = (scene.view_settings.exposure, scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.gamma)

    def math_node(operation, name, left, right=None):
        node = nodes.new('ShaderNodeMath'); node.name = PREFIX+name; node.operation = operation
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
        for i, plane in enumerate(frustum['planes']):
            node = nodes.new('ShaderNodeVectorMath'); node.name = PREFIX+'F%d plane%d' % (frustum['frame'], i)
            node.operation = 'DOT_PRODUCT'; links.new(direction, node.inputs[0]); node.inputs[1].default_value = plane
            dots.append(node.outputs['Value'])
        value = dots[0]
        for i, dot_socket in enumerate(dots[1:], 1):
            value = math_node('MINIMUM', 'F%d inside%d' % (frustum['frame'], i), value, dot_socket)
        margins.append(value)
    value = margins[0]
    for i, margin in enumerate(margins[1:], 1):
        value = math_node('MAXIMUM', 'fixed union%d' % i, value, margin)
    value = math_node('SUBTRACT', 'conservative dot inset', value, INSET_DOT)
    value = math_node('MAXIMUM', 'asin lower domain', value, -1.)
    value = math_node('MINIMUM', 'asin upper domain', value, 1.)
    angle = math_node('ARCSINE', 'signed angular margin', value)
    feather = nodes.new('ShaderNodeMapRange'); feather.name = PREFIX+'inward angular feather'
    feather.clamp = True; feather.interpolation_type = 'SMOOTHSTEP'
    for key, val in (('From Min', 0.), ('From Max', math.radians(FEATHER_DEGREES)), ('To Min', 0.), ('To Max', 1.)):
        feather.inputs[key].default_value = val
    links.new(angle, feather.inputs['Value'])
    weight = math_node('MULTIPLY', 'bounded support times horizon', feather.outputs['Result'], horizon.outputs['Result'])
    prior = nodes.new('ShaderNodeMixRGB'); prior.name = PREFIX+'prior radiance units'; prior.blend_type = 'MULTIPLY'
    prior.inputs[0].default_value = 1.
    prior.inputs[2].default_value = (physical.inputs['Strength'].default_value,)*3+(1.,)
    links.new(old_color, prior.inputs[1])
    shared = nodes.new('ShaderNodeMixRGB'); shared.name = PREFIX+'one fixed world field'; shared.blend_type = 'MIX'
    links.new(weight, shared.inputs[0]); links.new(prior.outputs[0], shared.inputs[1]); links.new(color, shared.inputs[2])
    replacement = nodes.new('ShaderNodeBackground'); replacement.name = PREFIX+'all rays background'
    replacement.inputs['Strength'].default_value = 1.; links.new(shared.outputs[0], replacement.inputs['Color'])
    links.new(replacement.outputs[0], outputs[0].inputs['Surface'])
    reachable, stack = set(), [replacement]
    while stack:
        node = stack.pop()
        if node in reachable:
            continue
        reachable.add(node)
        stack.extend(link.from_node for socket in node.inputs for link in socket.links)
    if any(n.type == 'LIGHT_PATH' for n in reachable) or _only_link(outputs[0].inputs['Surface']).from_node != replacement:
        raise RuntimeError('S15 active world must be the same field for every ray')
    camera_after, _, _ = _camera_branch_fingerprint(camera_bg, links)
    expected_old_links = list(old_links); expected_old_links.remove(removed)
    if (camera_before != camera_after or [_node_record(n) for n in old_nodes] != old_records
            or _links_record(links, old_nodes) != expected_old_links
            or _object_snapshot(scene) != objects_before
            or data_before != (tuple(m.as_pointer() for m in bpy.data.meshes), tuple(m.as_pointer() for m in bpy.data.materials), tuple(i.as_pointer() for i in bpy.data.images))
            or materials_before != [_graph_record(m.node_tree, _node_record) for m in bpy.data.materials]
            or compositor_before != _graph_record(scene.node_tree, _node_record)
            or camera_before_data != (camera.data.lens, camera.data.sensor_fit, camera.data.sensor_width, camera.data.sensor_height, camera.data.shift_x, camera.data.shift_y)
            or sun_before != (sun.data.energy, tuple(sun.data.color), sun.data.angle)
            or view_before != (scene.view_settings.exposure, scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.gamma)):
        raise RuntimeError('S15 candidate altered a protected production property')
    return {'schema': VERSION, 'applied': True, 'frame': int(frame), 'shot': 15,
            'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'data_sha256': DATA_SHA256, 'profile': profile,
            'palette_and_circumsolar_values_unchanged': True, 'palette_reanchored': False,
            'independent_source_xy_anchors': False,
            'same_world_function_for_every_ray_family': True, 'active_light_path_nodes': 0,
            'physical_prior_exact_outside_five_frusta': True, 'previous_lower_hemisphere_preserved': True,
            'camera_baseline_branch_sha256_before': camera_before, 'camera_baseline_branch_sha256_after': camera_after,
            'existing_world_nodes_unchanged': len(old_nodes), 'replaced_existing_links': [removed],
            'new_world_nodes': [n.name for n in nodes if n not in old_nodes],
            'SUN_paint_geometry_camera_compositor_exposure_preserved': True,
            'new_images_objects_materials_lights': 0, 'cloud_source_image': cloud_image.name,
            'cloud_source_sha256': CLOUD_SHA, 'cloud_source_license': 'CC0-1.0',
            'cloud_source_author': 'Greg Zaal', 'cloud_source_page': 'https://polyhaven.com/a/cloud_layers',
            'reference_raster_pixels_or_AI_used': False,
            'status': 'CANDIDATE_PENDING_NATIVE_PNG_AOV_PACK_REOPEN_AND_MOTION', 'visual_pass': False, 'motion_pass': False,
            'limits': ['Current campus palette/halo are approximate; no source HDR radiometry is claimed.',
                       'Five frusta give angular support, not a per-direction sky occlusion mask.',
                       'Inward feather can expose prior near camera edges; native sky/road/facade/glint holdouts are required.',
                       'Existing analytic halo/core now participate in all ray families inside support; their energy is separately audited.',
                       'No new energy compensation, SUN/glare changes, BRDF edits or camera fit.']}
