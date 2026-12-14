"""Bounded, fixed-world S08/S15 reflection-environment candidate.

Actual Q components show a broad WORLD-fed glossy region independently of the
small valid SUN glint. This changes the physical environment seen by *all*
non-camera rays. Paint, SUN, camera, geometry, compositor and the authored
camera-visible sky remain unchanged. No glossy-only light-path exception.

The one weather field per shot uses the already licensed visible cloud mask,
not screen coordinates or reference pixels. Atmosphere/contrast/gain are
authored candidate parameters, not recovered source radiometry. Native
beauty/component/holdout validation remains mandatory.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

VERSION = 'V01_R12_COHERENT_CLEAN_REFLECTION_ENVIRONMENT_R01'
PREFIX = 'R12 coherent reflection '
CLOUD_SHA = '66f8fbaf7452c332d05ce607e2c785a2f99578e2b3a095a11cfe9fde7e82c275'
KLOOF_SHA = '5244534e9cf5b606f2ff513aa00ddb161b0a4826ffd88a0d3bd03ac29247d198'
NEW_DUST_DENSITY = 1.0
CLEAR_FACTOR = .5
CLOUD_ADDITION = 1.0
HORIZON_Z = (0., .1)
MODES = ('coherent', 'aerosol_only')
PROFILES = {
    8: {'frames': (144, 185), 'physical_background': 'Low sunset sky lighting',
        'sky': 'S08 physical Nishita aligned to actual SUN',
        'clear_palette': 'S08 observed clear teal atmosphere',
        'old_dust': 2.4, 'air': 1.3, 'physical_strength': .4,
        'cloud_rotation_z': .56, 'cloud_coverage_max': 1.,
        'sun_direction': (-.531543018, .841367605, .097788409),
        'sun_energy': 1.75, 'sun_color': (1., .68, .32),
        'gains': {'coherent': 1.1335137233835768, 'aerosol_only': 1.0130816872518507}},
    15: {'frames': (279, 290), 'physical_background': 'Day physical lighting without duplicated solar regions',
         'sky': 'Day physical Nishita without duplicate solar disc',
         'clear_palette': 'S15 observed teal clear atmosphere',
         'old_dust': 1.3, 'air': 1.15, 'physical_strength': .42,
         'cloud_rotation_z': -.55, 'cloud_coverage_max': .76,
         'sun_direction': (-.037867424, .845876413, .532033037),
         'sun_energy': 2.7, 'sun_color': (1., .88, .67),
         'gains': {'coherent': 1.296915172681241, 'aerosol_only': 1.0438396352813823}},
}


def profile_for_frame(frame, mode='coherent'):
    if isinstance(frame, bool) or not math.isfinite(float(frame)) or int(frame) != float(frame):
        raise ValueError('Reflection environment requires a finite reference-frame integer')
    if mode not in MODES:
        raise ValueError('Reflection environment mode must be coherent or aerosol_only')
    frame = int(frame)
    for shot, data in PROFILES.items():
        if data['frames'][0] <= frame <= data['frames'][1]:
            return dict(data, shot=shot, frame=frame, mode=mode, neutral_gain=data['gains'][mode])
    return None


def _close(actual, expected, tolerance=2e-6):
    try:
        actual, expected = tuple(actual), tuple(expected)
    except TypeError:
        return abs(float(actual)-float(expected)) <= tolerance
    return (len(actual) == len(expected) and bool(actual)
            and max(abs(float(a)-float(b)) for a, b in zip(actual, expected)) <= tolerance)


def _only_link(socket, expected_type=None):
    if len(socket.links) != 1:
        raise RuntimeError('Reflection environment requires one exact incoming link at '+socket.name)
    link = socket.links[0]
    if expected_type and link.from_node.type != expected_type:
        raise RuntimeError('Reflection environment upstream node type changed at '+socket.name)
    return link


def _links_record(links, selected):
    selected = set(selected)
    return sorted((l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier)
                  for l in links if l.from_node in selected and l.to_node in selected)


def _graph_record(tree, node_record):
    if tree is None:
        return None
    return {'nodes': sorted((node_record(n) for n in tree.nodes), key=lambda n: n['name']),
            'links': _links_record(tree.links, tree.nodes)}


def _clone_mix(nodes, links, source, name, replacements=None):
    if source.type != 'MIX_RGB':
        raise RuntimeError('Expected an existing linear physical MixRGB stage')
    clone = nodes.new('ShaderNodeMixRGB')
    clone.name = name
    for key in ('blend_type', 'use_alpha', 'use_clamp'):
        setattr(clone, key, getattr(source, key))
    replacements = replacements or {}
    for index, socket in enumerate(source.inputs):
        clone.inputs[index].default_value = socket.default_value
        if index in replacements:
            links.new(replacements[index], clone.inputs[index])
        elif socket.is_linked:
            links.new(_only_link(socket).from_socket, clone.inputs[index])
    return clone


def _camera_cloud_contract(nodes, camera_nodes, profile, bpy):
    """Use the existing cloud coverage graph, including its physical horizon."""
    clear = nodes.get(profile['clear_palette'])
    if clear is None or clear not in camera_nodes:
        raise RuntimeError('The reviewed camera sky must exist before reflection refinement')
    mixes = [n for n in camera_nodes if n.type == 'MIX_RGB' and n.blend_type == 'MIX'
             and len(n.inputs[1].links) == 1 and n.inputs[1].links[0].from_node == clear]
    if len(mixes) != 1:
        raise RuntimeError('Cannot bind the unique original clear/cloud camera mix')
    coverage_link = _only_link(mixes[0].inputs[0], 'MATH')
    coverage = coverage_link.from_node
    if coverage.operation != 'MULTIPLY':
        raise RuntimeError('Camera coverage no longer multiplies licensed mask and horizon')
    ranges = [_only_link(coverage.inputs[i], 'MAP_RANGE').from_node for i in (0, 1)]
    mask = next((n for n in ranges if _close(n.inputs['From Min'].default_value, .22)), None)
    horizon = next((n for n in ranges if _close(n.inputs['From Min'].default_value, .10)), None)
    if mask is None or horizon is None:
        raise RuntimeError('Cloud coverage range identities changed')
    for node, expected in ((mask, (.22, .57, profile['cloud_coverage_max'], 0.)),
                           (horizon, (.10, .20, 0., 1.))):
        keys = ('From Min', 'From Max', 'To Min', 'To Max')
        values = [node.inputs[k].default_value for k in keys]
        if not node.clamp or not _close(values, expected) or any(node.inputs[k].is_linked for k in keys):
            raise RuntimeError('Cloud coverage source parameters differ from numeric energy audit')
    if mask.interpolation_type != 'SMOOTHSTEP' or horizon.interpolation_type != 'LINEAR':
        raise RuntimeError('Cloud coverage interpolation changed')
    hsv = _only_link(mask.inputs['Value'], 'SEPARATE_COLOR').from_node
    if hsv.mode != 'HSV' or mask.inputs['Value'].links[0].from_socket != hsv.outputs[1]:
        raise RuntimeError('Cloud mask must use original HDR saturation')
    environment = _only_link(hsv.inputs[0], 'TEX_ENVIRONMENT').from_node
    mapping = _only_link(environment.inputs['Vector'], 'MAPPING').from_node
    if (environment.projection != 'EQUIRECTANGULAR' or environment.interpolation != 'Linear'
            or mapping.vector_type != 'POINT'
            or any(mapping.inputs[k].is_linked for k in ('Location', 'Rotation', 'Scale'))
            or not _close(mapping.inputs['Location'].default_value, (0., 0., 0.))
            or not _close(mapping.inputs['Rotation'].default_value, (0., 0., profile['cloud_rotation_z']))
            or not _close(mapping.inputs['Scale'].default_value, (1., 1., 1.2))):
        raise RuntimeError('Licensed cloud field no longer has its audited fixed-world mapping')
    image = environment.image
    if (not image or image.source != 'FILE' or not image.is_float
            or image.colorspace_settings.name != 'Linear Rec.709'
            or tuple(image.size) != (2048, 1024)):
        raise RuntimeError('Cloud Layers must retain its existing float scene-linear image')
    path = Path(bpy.path.abspath(image.filepath))
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != CLOUD_SHA:
        raise RuntimeError('Cloud Layers resource differs from its manifest-locked CC0 source')
    altitude = _only_link(horizon.inputs['Value'], 'SEPXYZ')
    if altitude.from_socket.name != 'Z':
        raise RuntimeError('Cloud horizon is no longer measured in world elevation')
    direction = _only_link(mapping.inputs['Vector'])
    if _only_link(altitude.from_node.inputs[0]).from_socket != direction.from_socket:
        raise RuntimeError('Cloud texture and horizon must share exactly one world direction')
    coordinates = direction
    if profile['shot'] == 15:
        if direction.from_node.type != 'VECT_MATH' or direction.from_node.operation != 'NORMALIZE':
            raise RuntimeError('S15 fixed-world unit direction changed')
        coordinates = _only_link(direction.from_node.inputs[0])
    if coordinates.from_node.type != 'TEX_COORD' or coordinates.from_socket.name != 'Generated':
        raise RuntimeError('Cloud coverage must remain based on world Generated ray direction')
    return coverage_link.from_socket, altitude.from_socket, image


def refine_clean_reflection_environment(frame, mode='coherent'):
    """After S08 sky/alignment or S15 day/campus appearance; before render.

    The mode argument exists for an explicit aerosol-only native factor probe.
    It must remain fixed across a shot in production. No scene property is read
    to select a per-frame tuning, and no out-of-scope call imports bpy.
    """
    profile = profile_for_frame(frame, mode)
    if profile is None:
        return {'schema': VERSION, 'frame': int(frame), 'applied': False,
                'scene_mutated': False, 'reason': 'Only S08 144–185 and S15 279–290 are in scope'}
    import bpy
    from mathutils import Vector
    from .sunset_physical_sky_alignment import (
        SKY_PROPERTIES, _node_record, _camera_branch_fingerprint,
        _object_snapshot, nishita_world_source)

    scene = bpy.context.scene
    world = scene.world
    if not world or not world.use_nodes or not scene.camera:
        raise RuntimeError('Reflection candidate requires the built world and production camera')
    nodes, links = world.node_tree.nodes, world.node_tree.links
    if any(n.name.startswith(PREFIX) for n in nodes):
        raise RuntimeError('Reflection environment must be applied exactly once per fresh world')
    physical, sky = nodes.get(profile['physical_background']), nodes.get(profile['sky'])
    if not physical or physical.type != 'BACKGROUND' or not sky or sky.type != 'TEX_SKY':
        raise RuntimeError('Expected the separated physical sky before reflection refinement')
    if (sky.sky_type != 'NISHITA' or sky.sun_disc or sky.inputs['Vector'].is_linked
            or not _close(sky.dust_density, profile['old_dust'])
            or not _close(sky.air_density, profile['air'])
            or not _close(sky.altitude, 50.) or not _close(sky.ozone_density, 1.)
            or physical.inputs['Strength'].is_linked
            or not _close(physical.inputs['Strength'].default_value, profile['physical_strength'])):
        raise RuntimeError('Physical sky baseline differs from the measured energy profile')
    outputs = [n for n in nodes if n.type == 'OUTPUT_WORLD' and n.is_active_output]
    if len(outputs) != 1:
        raise RuntimeError('Expected exactly one active world output')
    split = _only_link(outputs[0].inputs['Surface'], 'MIX_SHADER').from_node
    if (_only_link(split.inputs[1]).from_node != physical
            or _only_link(split.inputs[0], 'LIGHT_PATH').from_socket.name != 'Is Camera Ray'):
        raise RuntimeError('All non-camera paths must share the one physical background')
    camera_background = _only_link(split.inputs[2], 'BACKGROUND').from_node
    camera_before, camera_nodes, _ = _camera_branch_fingerprint(camera_background, links)
    if sky in camera_nodes or physical in camera_nodes:
        raise RuntimeError('The physical sky is still shared by the camera branch')
    coverage, altitude, cloud_image = _camera_cloud_contract(nodes, camera_nodes, profile, bpy)
    suns = [o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
    if len(suns) != 1 or suns[0].name != 'Directional sunlight':
        raise RuntimeError('Expected exactly the retained named physical SUN')
    bpy.context.view_layer.update()
    sun = suns[0]
    source = (sun.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    if (not _close(source, profile['sun_direction'])
            or not _close(source, nishita_world_source(sky.sun_elevation, sky.sun_rotation))
            or not _close(sun.data.energy, profile['sun_energy'])
            or not _close(sun.data.color, profile['sun_color'])
            or not _close(sun.data.angle, math.radians(1))):
        raise RuntimeError('The physical SUN or its aligned sky differs from the audited shot')
    old_incoming = _only_link(physical.inputs['Color'])
    old_color = old_incoming.from_socket
    removed_link = (old_incoming.from_node.name, old_incoming.from_socket.identifier,
                    physical.name, physical.inputs['Color'].identifier)
    if profile['shot'] == 8 and old_incoming.from_node != sky:
        raise RuntimeError('S08 physical color no longer comes directly from aligned Nishita')
    if profile['shot'] == 15:
        ambient = nodes.get('Day physical bounded ambient sky')
        balance = nodes.get('S15 bounded warm non-solar environment')
        if (not ambient or not balance or old_incoming.from_node != balance
                or ambient.type != 'MIX_RGB' or ambient.blend_type != 'MIX'
                or balance.type != 'MIX_RGB' or balance.blend_type != 'MULTIPLY'
                or ambient.use_clamp or balance.use_clamp
                or ambient.inputs[0].is_linked or balance.inputs[0].is_linked
                or balance.inputs[2].is_linked
                or not _close(ambient.inputs[0].default_value, .22)
                or not _close(balance.inputs[0].default_value, 1.)
                or not _close(balance.inputs[2].default_value, (2.47, 1.9, 1.216, 1.))
                or _only_link(ambient.inputs[2]).from_node != sky
                or _only_link(balance.inputs[1]).from_node != ambient):
            raise RuntimeError('S15 physical HDR/Nishita balance differs from numeric audit')
        tint = _only_link(ambient.inputs[1], 'MIX_RGB').from_node
        cap = _only_link(tint.inputs[1], 'VECT_MATH').from_node
        env = _only_link(cap.inputs[0], 'TEX_ENVIRONMENT').from_node
        env_mapping = _only_link(env.inputs['Vector'], 'MAPPING').from_node
        hdr_path = Path(bpy.path.abspath(env.image.filepath)) if env.image else None
        if (tint.blend_type != 'MULTIPLY' or tint.use_clamp
                or not _close(tint.inputs[0].default_value, 1.)
                or tint.inputs[0].is_linked or tint.inputs[2].is_linked
                or not _close(tint.inputs[2].default_value, (1., .93, .82, 1.))
                or cap.operation != 'MINIMUM' or not _close(cap.inputs[1].default_value, (1.2,)*3)
                or cap.inputs[1].is_linked or env.projection != 'EQUIRECTANGULAR'
                or env.interpolation != 'Linear' or env_mapping.vector_type != 'POINT'
                or any(env_mapping.inputs[k].is_linked for k in ('Location', 'Rotation', 'Scale'))
                or not _close(env_mapping.inputs['Location'].default_value, (0., 0., 0.))
                or not _close(env_mapping.inputs['Rotation'].default_value, (0., 0., 1.25))
                or not _close(env_mapping.inputs['Scale'].default_value, (1., 1., 1.))
                or hdr_path is None or not hdr_path.is_file()
                or env.image.colorspace_settings.name != 'Linear Rec.709'
                or not env.image.is_float or tuple(env.image.size) != (2048, 1024)
                or hashlib.sha256(hdr_path.read_bytes()).hexdigest() != KLOOF_SHA):
            raise RuntimeError('S15 retained clamped HDR source/tint/mapping changed')

    old_nodes = list(nodes)
    old_records = [_node_record(n) for n in old_nodes]
    old_links = _links_record(links, old_nodes)
    objects_before = _object_snapshot(scene)
    data_before = (tuple(m.as_pointer() for m in bpy.data.meshes),
                   tuple(m.as_pointer() for m in bpy.data.materials),
                   tuple(i.as_pointer() for i in bpy.data.images))
    materials_before = [_graph_record(m.node_tree, _node_record) for m in bpy.data.materials]
    compositor_before = _graph_record(scene.node_tree, _node_record)
    camera = scene.camera
    camera_data_before = (camera.data.lens, camera.data.sensor_fit, camera.data.sensor_width,
                          camera.data.sensor_height, camera.data.shift_x, camera.data.shift_y)
    sun_before = (sun.data.energy, tuple(sun.data.color), sun.data.angle)
    view_before = (scene.view_settings.exposure, scene.view_settings.view_transform,
                   scene.view_settings.look, scene.view_settings.gamma)

    reduced_sky = nodes.new('ShaderNodeTexSky')
    reduced_sky.name = PREFIX+'same-sun lower-aerosol atmosphere'
    for name in SKY_PROPERTIES:
        if hasattr(sky, name):
            setattr(reduced_sky, name, getattr(sky, name))
    reduced_sky.inputs['Vector'].default_value = sky.inputs['Vector'].default_value
    reduced_sky.dust_density = NEW_DUST_DENSITY
    base = reduced_sky.outputs['Color']
    if profile['shot'] == 15:
        cloned_ambient = _clone_mix(nodes, links, ambient, PREFIX+'retained HDR mixture', {2: base})
        cloned_balance = _clone_mix(nodes, links, balance, PREFIX+'retained warm balance', {1: cloned_ambient.outputs[0]})
        base = cloned_balance.outputs[0]

    coverage_scale = nodes.new('ShaderNodeMath')
    coverage_scale.name = PREFIX+'authored cloud contrast'
    coverage_scale.operation = 'MULTIPLY'
    coverage_scale.inputs[1].default_value = CLOUD_ADDITION
    if mode == 'coherent':
        links.new(coverage, coverage_scale.inputs[0])
    else:
        coverage_scale.inputs[0].default_value = 0.
    multiplier = nodes.new('ShaderNodeMath')
    multiplier.name = PREFIX+'bounded cloud modulation'
    multiplier.operation = 'ADD'
    multiplier.inputs[1].default_value = CLEAR_FACTOR if mode == 'coherent' else 1.
    links.new(coverage_scale.outputs[0], multiplier.inputs[0])
    gain = nodes.new('ShaderNodeMath')
    gain.name = PREFIX+'one neutral upper-sky irradiance gain'
    gain.operation = 'MULTIPLY'
    gain.inputs[1].default_value = profile['neutral_gain']
    links.new(multiplier.outputs[0], gain.inputs[0])
    modulated = nodes.new('ShaderNodeMixRGB')
    modulated.name = PREFIX+'one field for all non-camera rays'
    modulated.blend_type = 'MULTIPLY'
    modulated.inputs[0].default_value = 1.
    links.new(base, modulated.inputs[1])
    links.new(gain.outputs[0], modulated.inputs[2])
    horizon = nodes.new('ShaderNodeMapRange')
    horizon.name = PREFIX+'continuous preserved lower-world horizon'
    horizon.clamp = True
    horizon.interpolation_type = 'SMOOTHSTEP'
    horizon.inputs['From Min'].default_value = HORIZON_Z[0]
    horizon.inputs['From Max'].default_value = HORIZON_Z[1]
    horizon.inputs['To Min'].default_value = 0.
    horizon.inputs['To Max'].default_value = 1.
    links.new(altitude, horizon.inputs['Value'])
    final = nodes.new('ShaderNodeMixRGB')
    final.name = PREFIX+'physical color with unchanged lower hemisphere'
    final.blend_type = 'MIX'
    links.new(horizon.outputs['Result'], final.inputs[0])
    links.new(old_color, final.inputs[1])
    links.new(modulated.outputs[0], final.inputs[2])
    links.new(final.outputs[0], physical.inputs['Color'])

    camera_after, _, _ = _camera_branch_fingerprint(camera_background, links)
    expected_old_links = list(old_links)
    expected_old_links.remove(removed_link)
    if (camera_before != camera_after or [_node_record(n) for n in old_nodes] != old_records
            or _links_record(links, old_nodes) != expected_old_links
            or _object_snapshot(scene) != objects_before
            or data_before != (tuple(m.as_pointer() for m in bpy.data.meshes),
                               tuple(m.as_pointer() for m in bpy.data.materials),
                               tuple(i.as_pointer() for i in bpy.data.images))
            or materials_before != [_graph_record(m.node_tree, _node_record) for m in bpy.data.materials]
            or compositor_before != _graph_record(scene.node_tree, _node_record)
            or camera_data_before != (camera.data.lens, camera.data.sensor_fit, camera.data.sensor_width,
                                      camera.data.sensor_height, camera.data.shift_x, camera.data.shift_y)
            or sun_before != (sun.data.energy, tuple(sun.data.color), sun.data.angle)
            or view_before != (scene.view_settings.exposure, scene.view_settings.view_transform,
                              scene.view_settings.look, scene.view_settings.gamma)):
        raise RuntimeError('Reflection candidate changed a protected production property')
    if not _close(source, nishita_world_source(reduced_sky.sun_elevation, reduced_sky.sun_rotation)):
        raise RuntimeError('New physical atmosphere lost actual-SUN angular alignment')
    receipt = {'schema': VERSION, 'applied': True, 'frame': int(frame), 'shot': profile['shot'],
        'mode': mode, 'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'profile': profile, 'dust_density_after': NEW_DUST_DENSITY,
        'cloud_clear_scalar': CLEAR_FACTOR, 'cloud_scalar_addition': CLOUD_ADDITION,
        'horizon_blend_z_smoothstep': HORIZON_Z,
        'camera_branch_sha256_before': camera_before, 'camera_branch_sha256_after': camera_after,
        'existing_world_nodes_unchanged': len(old_nodes), 'replaced_existing_links': [removed_link],
        'new_world_nodes': [n.name for n in nodes if n not in old_nodes],
        'SUN_geometry_materials_camera_compositor_exposure_preserved': True,
        'all_non_camera_rays_share_one_environment': True, 'glossy_only_routing': False,
        'cloud_source_image': cloud_image.name, 'cloud_source_sha256': CLOUD_SHA,
        'cloud_source_license': 'CC0-1.0', 'cloud_source_author': 'Greg Zaal',
        'cloud_source_page': 'https://polyhaven.com/a/cloud_layers',
        'resource_persistence': 'Reuses the existing file-backed HDR; normal pack_all/reopen audit applies',
        'new_images_objects_materials_lights': 0, 'reference_pixels_or_AI_used': False,
        'status': 'CANDIDATE_PENDING_NATIVE_COMPONENTS_AND_FRONT_DOOR_GLASS_GROUND_HOLDOUTS',
        'visual_pass': False, 'motion_pass': False,
        'limits': ['This is a bounded artistic weather approximation, not recovered author lighting.',
                   'Camera colour grade is retained; only its fixed-world cloud coverage is shared physically.',
                   'Neutral gain preserves estimated upward sky Y, not every directional irradiance or rendered pixel.',
                   'All physical paths intentionally respond, including diffuse, transmission, indirect and volume.',
                   'North-facing upper-sky irradiance is estimated to fall 23% in S08 and 14% in S15; native holdouts must judge it.',
                   'AOV glossy family does not separate coat from base reflection; no paint claim is made.',
                   'Other clean shots stay unchanged until this mechanism has actual native evidence.']}
    # World is rebuilt per frame; do not introduce another persistent Scene ID property.
    world['clean_reflection_environment_diagnostics_json'] = json.dumps(receipt, sort_keys=True)
    return receipt
