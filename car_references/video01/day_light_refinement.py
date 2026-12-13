"""One physical daylight key for S15 and the continuous S19--S24 street.

R07 campus/city physically summed the unclamped licensed HDR solar region,
a separate Nishita solar disc and an explicit SUN. R09 mall188/195 proves
the native camera/physical-world separation works and improves several
materials together. Mall paint also changed, so this is not a claim that its
lighting alone was isolated or that its key direction fits another location.

The campus key is an inferred fixed world ray through the source F288 solar
glow, checked against the source lower-left ground shadow. Actual R10 exposed
the retained city key behind the37m pink building: its rays to the roof, door
and road hit the facade at22.7--24.2m. That direction was not established by
a matched caster/shadow pair. The source432/438 thin street-light shadow
instead runs toward image upper-left, supporting an open-side azimuth near
345deg. Elevation55deg is a bounded choice clearing the unchanged low near
wall at both the car and the S24 reaction-floor point. The solar-free city ambient is balanced against actual actor-free
R07/R10 wall/road patches; its finite cloud radiance cannot reintroduce the
old73000-linear solar peak. The city key stays fixed across all six cuts.
All materials, geometry, original camera sky, exposure and key power/color
remain unchanged. Native F288/F432/F530 must judge this bounded candidate.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path


VERSION = 'V01_DAY_ONE_PHYSICAL_KEY_R02_CITY_OPEN_SIDE'
HDR_SHA256 = '5244534e9cf5b606f2ff513aa00ddb161b0a4826ffd88a0d3bd03ac29247d198'
HDR_CAP_LINEAR = 1.2
BACKGROUND_STRENGTH = .42
HDR_WEIGHT = .78
HDR_TINT = (1., .93, .82, 1.)
EXPECTED_SUN_ENERGY = 2.7
EXPECTED_SUN_COLOR = (1., .88, .67)
CAMPUS_SOURCE_GLOW_PIXEL_1080 = (850., 420.)
# Pure projection of that observed glow centre through the actual R07 F288
# 18mm camera with its original roll/shift. This is not a scene object or a
# camera-facing light; the fixed world ray is reused throughout S15.
CAMPUS_SOURCE_DIRECTION = (-.03786739377610519, .8458762607089779,
                           .532033280968026)
CITY_SOURCE_AZIMUTH_RADIANS = math.radians(345.)
CITY_ELEVATION_RADIANS = math.radians(55.)
CITY_AMBIENT_GAIN = 2.5
CITY_AMBIENT_TINT = (1.30, 1.08, .84)
SHOT_FRAMES = {15: (279, 290), 19: (393, 422), 20: (423, 455),
               21: (456, 474), 22: (475, 499), 23: (500, 533),
               24: (534, 622)}


def _unit(vector):
    size = math.sqrt(sum(float(x)**2 for x in vector))
    if not math.isfinite(size) or size <= 0:
        raise ValueError('Daylight direction must be finite and nonzero')
    return tuple(float(x)/size for x in vector)


def _shot_number(shot):
    return int(shot.rsplit('S', 1)[-1]) if isinstance(shot, str) else int(shot)


def daylight_profile(shot, frame=None):
    """Pure candidate parameters; out-of-scope calls need no Blender import."""
    shot = _shot_number(shot)
    if shot not in SHOT_FRAMES:
        return None
    if frame is not None:
        if isinstance(frame, bool) or not math.isfinite(float(frame)) or int(frame) != float(frame):
            raise ValueError('Reference frame must be a finite integer')
        if not SHOT_FRAMES[shot][0] <= int(frame) <= SHOT_FRAMES[shot][1]:
            raise ValueError('Daylight shot/frame identity is inconsistent')
    source = (_unit(CAMPUS_SOURCE_DIRECTION) if shot == 15 else
              (math.cos(CITY_ELEVATION_RADIANS)*math.cos(CITY_SOURCE_AZIMUTH_RADIANS),
               math.cos(CITY_ELEVATION_RADIANS)*math.sin(CITY_SOURCE_AZIMUTH_RADIANS),
               math.sin(CITY_ELEVATION_RADIANS)))
    azimuth = math.atan2(source[1], source[0]) % math.tau
    elevation = math.asin(source[2])
    return {
        'profile': 'campus' if shot == 15 else 'shared_city',
        'ray_direction': [-v for v in source],
        'source_direction': list(source),
        'source_azimuth_degrees': math.degrees(azimuth),
        'elevation_degrees': math.degrees(elevation),
        'nishita_RNA_rotation_radians': (math.pi/2-azimuth) % math.tau,
        'sun_energy': EXPECTED_SUN_ENERGY,
        'sun_color': list(EXPECTED_SUN_COLOR),
        'ambient_gain': 1. if shot == 15 else CITY_AMBIENT_GAIN,
        'ambient_tint': [1., 1., 1.] if shot == 15 else list(CITY_AMBIENT_TINT),
        'direction_basis': (
            'Observed F288 solar-glow centre around850,420 at1080x1920; '
            'one fixed ray through the existing native camera, consistent '
            'with source ground shadow left/down. Glow-centre precision '
            'and original author lighting remain uncertain.' if shot == 15 else
            'Source432/438 thin street-light ground shadow runs from roughly '
            '1020,263 toward744,215 at1080x1920. Reconstructed ground azimuth '
            'supports source341.8deg, varying to348.1deg with sampled line '
            'endpoints/curb height; choose345deg. Elevation55deg is inferred '
            'within45--55deg to clear the unchanged4.616m owner-side wall '
            'at the car and the S24 reaction-floor point. '
            'The previous150.642deg key was blocked by the37m opposite '
            'building; no object shadow visibility or massing is altered.'),
        'status': 'CANDIDATE_PENDING_NATIVE_F288_F432_F530',
    }


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _value(value):
    if isinstance(value, (str, float, int, bool)) or value is None:
        return value
    try:
        return list(value)
    except TypeError:
        return str(value)


def _node_record(node):
    result = {'name': node.name, 'type': node.bl_idname,
              'inputs': {str(i)+':'+socket.name: _value(socket.default_value)
                         for i, socket in enumerate(node.inputs)
                         if hasattr(socket, 'default_value')}}
    for name in ('sky_type', 'sun_disc', 'sun_size', 'sun_intensity',
                 'sun_elevation', 'sun_rotation', 'altitude', 'air_density',
                 'dust_density', 'ozone_density', 'operation', 'blend_type',
                 'projection', 'vector_type'):
        if hasattr(node, name):
            result[name] = _value(getattr(node, name))
    if hasattr(node, 'image') and node.image:
        result['image'] = {'name': node.image.name,
                           'filepath': node.image.filepath,
                           'colorspace': node.image.colorspace_settings.name}
    return result


def _object_identity(obj):
    data = obj.data
    return (data.as_pointer() if data else None,
            tuple(slot.material.as_pointer() if slot.material else None
                  for slot in obj.material_slots),
            obj.hide_render,
            tuple(getattr(obj, name, None) for name in (
                'visible_camera', 'visible_shadow', 'visible_diffuse',
                'visible_glossy', 'visible_transmission', 'visible_volume_scatter')))


def _city_structural_probes(scene, old_source, new_source):
    """Record rays against the actual evaluated opaque wall meshes.

    These are geometric clearance probes, not a rendered shadow pass: they
    intentionally isolate the known architectural blockers from car self-
    shadow, alpha foliage and later-created dust. No visibility is changed.
    """
    import bpy
    from mathutils import Vector
    depsgraph = bpy.context.evaluated_depsgraph_get()
    names = ('Sale pink building volume', 'Sale owner-side building shell',
             'Sale owner-side cream header')
    originals = [scene.objects.get(name) for name in names]
    if any(obj is None or obj.type != 'MESH' for obj in originals):
        raise RuntimeError('City daylight structural probe targets differ from the audited walls')
    originals += [obj for obj in scene.objects
                  if obj.name.startswith('Sale owner-side square pier')]
    targets = []
    for obj in originals:
        evaluated = obj.evaluated_get(depsgraph)
        targets.append((obj, evaluated, evaluated.matrix_world.inverted()))
    points = {
        'parked_car_roof_clearance': (0., 0., 1.35),
        'parked_driver_door_clearance': (.84, 0., .70),
        'street_near_car': (-1.5, -2., .02),
        'S24_reaction_floor': (2.1, -.3, .145),
        'S24_reaction_head': (2.1, -.3, 1.8),
        'S24_near_wall_floor_residual': (3.25, -.3, .145),
        'S24_crash_origin_low_plume': (2.1, 3.7, .6),
        'S23_F530_approach_car_roof_site': (-2.97446, -15.01387, 1.65),
    }
    records = []
    for name, coordinates in points.items():
        origin = Vector(coordinates)
        row = {'role': name, 'world_origin': list(origin)}
        for label, direction in (('previous_key', old_source), ('candidate_key', new_source)):
            direction = Vector(direction).normalized()
            intersections = []
            for original, evaluated, inverse in targets:
                local_origin = inverse @ origin
                local_direction = (inverse.to_3x3() @ direction).normalized()
                hit, local_point, _, polygon = evaluated.ray_cast(
                    local_origin, local_direction, distance=10000.)
                if hit:
                    world_point = evaluated.matrix_world @ local_point
                    intersections.append({
                        'object': original.name, 'polygon_index': int(polygon),
                        'world_intersection': list(world_point),
                        'distance_m': float((world_point-origin).length),
                        'object_visible_shadow': bool(original.visible_shadow),
                    })
            intersections.sort(key=lambda item: item['distance_m'])
            row[label] = {'source_direction': list(direction),
                          'blocked_by_audited_structure': bool(intersections),
                          'first_hit': intersections[0] if intersections else None}
        records.append(row)
    return {'method': 'Object.evaluated_get(depsgraph).ray_cast in each actual mesh space',
            'target_objects': [obj.name for obj in originals],
            'points_are_fixed_world_clearance_sites_not_recovered_author_surface_samples': True,
            'all_scene_visibility_or_volume_transport_claimed': False,
            'records': records}


def refine_day_light(shot, frame=None):
    """Call after the native camera, before local cabin/scatter light helpers.

    Only changes the reviewed world graph and the explicit SUN rotation.
    It creates no geometry, materials, images, light objects or camera nodes.
    """
    shot = _shot_number(shot)
    profile = daylight_profile(shot, frame)
    if profile is None:
        return {'schema': VERSION, 'applied': False, 'shot': shot,
                'reason': 'Only S15 and S19--S24 daylight are in scope',
                'scene_mutated': False}
    import bpy
    from mathutils import Vector
    scene = bpy.context.scene
    world = scene.world
    if not world or not world.use_nodes or world.name != 'Car reference world':
        raise RuntimeError('Expected the original world from common.setup_lighting(day)')
    tree = world.node_tree
    nodes, links = tree.nodes, tree.links
    if nodes.get('Day physical sky versus unchanged camera sky'):
        raise RuntimeError('Daylight refinement was already applied to this world graph')
    outputs = [n for n in nodes if n.type == 'OUTPUT_WORLD']
    backgrounds = [n for n in nodes if n.type == 'BACKGROUND']
    skies = [n for n in nodes if n.type == 'TEX_SKY']
    environments = [n for n in nodes if n.type == 'TEX_ENVIRONMENT']
    if tuple(map(len, (outputs, backgrounds, skies, environments))) != (1, 1, 1, 1):
        raise RuntimeError('Day world differs from the audited R07/R08 graph')
    output, original_bg, original_sky, environment = (
        outputs[0], backgrounds[0], skies[0], environments[0])
    if (len(output.inputs['Surface'].links) != 1 or
            output.inputs['Surface'].links[0].from_node != original_bg or
            original_sky.sky_type != 'NISHITA' or not original_sky.sun_disc or
            abs(original_bg.inputs['Strength'].default_value-BACKGROUND_STRENGTH) > 1e-6 or
            abs(original_sky.sun_elevation-math.radians(38)) > 1e-6 or
            abs(original_sky.sun_rotation-math.radians(130)) > 1e-6 or
            abs(original_sky.air_density-1.15) > 1e-6 or
            abs(original_sky.dust_density-1.3) > 1e-6):
        raise RuntimeError('Day world is not the expected unchanged daylight mode')
    image = environment.image
    path = Path(bpy.path.abspath(image.filepath)) if image else None
    if path is None or not path.is_file() or _sha(path) != HDR_SHA256:
        raise RuntimeError('Day HDR differs from the measured licensed source')
    suns = [obj for obj in scene.objects if obj.type == 'LIGHT' and obj.data.type == 'SUN']
    if len(suns) != 1 or suns[0].name != 'Directional sunlight':
        raise RuntimeError('Expected one named native SUN before daylight refinement')
    sun = suns[0]
    if (abs(sun.data.energy-EXPECTED_SUN_ENERGY) > 1e-6 or
            max(abs(a-b) for a, b in zip(sun.data.color, EXPECTED_SUN_COLOR)) > 1e-6):
        raise RuntimeError('Day SUN power/color differ from the immutable source')
    bpy.context.view_layer.update()
    previous_ray = (sun.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    expected_ray = Vector(_unit((.8, -.45, -math.tan(math.radians(38)))))
    if (previous_ray-expected_ray).length > 1e-5:
        raise RuntimeError('Day SUN direction differs from the audited source')
    new_ray = Vector(profile['ray_direction'])
    structural_probes = (_city_structural_probes(scene, -previous_ray, -new_ray)
                         if shot != 15 else None)
    old_objects = {obj: (tuple(v for row in obj.matrix_world for v in row),
                         _object_identity(obj)) for obj in scene.objects}
    old_materials = tuple(mat.as_pointer() for mat in bpy.data.materials)
    old_meshes = tuple(mesh.as_pointer() for mesh in bpy.data.meshes)
    sun_before = {'ray_direction': list(previous_ray), 'energy': float(sun.data.energy),
                  'color': list(sun.data.color), 'angle_radians': float(sun.data.angle)}
    camera = scene.camera
    if camera is None:
        raise RuntimeError('Day refinement must run after the actual scene camera exists')
    camera_before = (camera, tuple(v for row in camera.matrix_world for v in row),
                     camera.data.lens, camera.data.shift_x, camera.data.shift_y)
    view_before = (scene.view_settings.exposure, scene.view_settings.view_transform,
                   scene.view_settings.look, scene.view_settings.gamma)
    original_nodes = list(nodes)
    original_records = [_node_record(n) for n in original_nodes]

    def original_links():
        return sorted((link.from_node.name, link.from_socket.identifier,
                       link.to_node.name, link.to_socket.identifier)
                      for link in links
                      if link.from_node in original_nodes and link.to_node in original_nodes
                      and not (link.to_node == output and link.to_socket == output.inputs['Surface']))

    links_before = original_links()
    cap = nodes.new('ShaderNodeVectorMath')
    cap.name = 'Day physical HDR solar cap only'
    cap.operation = 'MINIMUM'
    cap.inputs[1].default_value = (HDR_CAP_LINEAR,)*3
    links.new(environment.outputs['Color'], cap.inputs[0])
    tint = nodes.new('ShaderNodeMixRGB')
    tint.name = 'Day physical HDR original warm tint'
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = 1.
    tint.inputs[2].default_value = HDR_TINT
    links.new(cap.outputs['Vector'], tint.inputs[1])
    sky = nodes.new('ShaderNodeTexSky')
    sky.name = 'Day physical Nishita without duplicate solar disc'
    for name in ('sky_type', 'sun_direction', 'turbidity', 'ground_albedo',
                 'sun_size', 'sun_intensity', 'sun_elevation', 'sun_rotation',
                 'altitude', 'air_density', 'dust_density', 'ozone_density'):
        if hasattr(original_sky, name):
            setattr(sky, name, getattr(original_sky, name))
    sky.sun_disc = False
    sky.sun_elevation = math.radians(profile['elevation_degrees'])
    # Pinned Cycles4.3.2 negates RNA rotation, then adds pi/2 to geographic
    # azimuth. This aligns the diffuse-sky solar direction with the one key.
    sky.sun_rotation = profile['nishita_RNA_rotation_radians']
    ambient = nodes.new('ShaderNodeMixRGB')
    ambient.name = 'Day physical bounded ambient sky'
    ambient.blend_type = 'MIX'
    ambient.inputs[0].default_value = 1-HDR_WEIGHT
    links.new(tint.outputs['Color'], ambient.inputs[1])
    links.new(sky.outputs['Color'], ambient.inputs[2])
    physical = nodes.new('ShaderNodeBackground')
    physical.name = 'Day physical lighting without duplicated solar regions'
    physical.inputs['Strength'].default_value = BACKGROUND_STRENGTH
    if shot == 15:
        links.new(ambient.outputs['Color'], physical.inputs['Color'])
    else:
        balance = nodes.new('ShaderNodeMixRGB')
        balance.name = 'City bounded non-solar ambient balance from actual wall and road'
        balance.blend_type = 'MULTIPLY'
        balance.inputs[0].default_value = 1.
        balance.inputs[2].default_value = (
            *(profile['ambient_gain']*value for value in profile['ambient_tint']), 1.)
        links.new(ambient.outputs['Color'], balance.inputs[1])
        links.new(balance.outputs['Color'], physical.inputs['Color'])
    rays = nodes.new('ShaderNodeLightPath')
    rays.name = 'Day original sky remains visible to camera'
    mix = nodes.new('ShaderNodeMixShader')
    mix.name = 'Day physical sky versus unchanged camera sky'
    links.new(rays.outputs['Is Camera Ray'], mix.inputs[0])
    links.new(physical.outputs['Background'], mix.inputs[1])
    links.new(original_bg.outputs['Background'], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs['Surface'])
    sun.rotation_euler = new_ray.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    if [_node_record(n) for n in original_nodes] != original_records or original_links() != links_before:
        raise RuntimeError('Day refinement changed original camera-sky graph values or links')
    if set(scene.objects) != set(old_objects):
        raise RuntimeError('Day refinement added or removed scene geometry/lights')
    for obj, (matrix, identity) in old_objects.items():
        if _object_identity(obj) != identity:
            raise RuntimeError('Day refinement changed existing geometry/material identity or visibility')
        if obj != sun and tuple(v for row in obj.matrix_world for v in row) != matrix:
            raise RuntimeError('Day refinement moved an object other than the declared key')
    if (tuple(mat.as_pointer() for mat in bpy.data.materials) != old_materials or
            tuple(mesh.as_pointer() for mesh in bpy.data.meshes) != old_meshes):
        raise RuntimeError('Day refinement changed mesh/material datablock membership')
    if camera_before != (scene.camera, tuple(v for row in camera.matrix_world for v in row),
                         camera.data.lens, camera.data.shift_x, camera.data.shift_y):
        raise RuntimeError('Day refinement changed the camera')
    if view_before != (scene.view_settings.exposure, scene.view_settings.view_transform,
                       scene.view_settings.look, scene.view_settings.gamma):
        raise RuntimeError('Day refinement changed exposure or color management')
    if (sun.data.energy != sun_before['energy'] or list(sun.data.color) != sun_before['color'] or
            sun.data.angle != sun_before['angle_radians']):
        raise RuntimeError('Day refinement changed retained SUN power/color/softness')
    after_ray = (sun.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    if (after_ray-new_ray).length > 1e-6:
        raise RuntimeError('Day physical key does not match its declared fixed-world direction')
    receipt = {
        'schema': VERSION, 'applied': True, 'shot': shot,
        'frame': int(frame) if frame is not None else None,
        'module_sha256': _sha(__file__), 'profile': profile,
        'status': 'CANDIDATE_PENDING_NATIVE_F288_F432_F530_AND_CONNECTED_SHOTS',
        'hdr_source_sha256': HDR_SHA256, 'physical_hdr_channel_cap': HDR_CAP_LINEAR,
        'physical_background_strength': BACKGROUND_STRENGTH,
        'physical_hdr_weight': HDR_WEIGHT, 'physical_hdr_tint': list(HDR_TINT),
        'physical_ambient_gain': profile['ambient_gain'],
        'physical_ambient_tint': profile['ambient_tint'],
        'physical_nishita_disc_enabled': sky.sun_disc,
        'physical_nishita_elevation_degrees': math.degrees(sky.sun_elevation),
        'physical_nishita_RNA_rotation_degrees': math.degrees(sky.sun_rotation),
        'original_camera_world_graph_preserved': True,
        'original_camera_graph_nodes': len(original_nodes),
        'original_camera_graph_internal_links': len(links_before),
        'key_before': sun_before,
        'key_after': {'ray_direction': list(after_ray), 'energy': float(sun.data.energy),
                      'color': list(sun.data.color), 'angle_radians': float(sun.data.angle)},
        'actual_evaluated_city_wall_ray_probes': structural_probes,
        'existing_object_data_and_material_slot_identities_preserved': True,
        'existing_object_ray_visibility_including_cast_shadows_preserved': True,
        'existing_object_count_preserved': len(old_objects),
        'mesh_and_material_datablock_membership_preserved': True,
        'camera_and_exposure_unchanged': True,
        'additional_geometry_images_materials_or_lights': 0,
        'reference_pixels_or_ai_used': False,
        'limits': [
            'Original camera sky remains blue/insufficiently warm in campus; this helper only addresses physical illumination.',
            'Key directions are bounded reconstruction hypotheses, not recovered author settings.',
            'City key is fixed for all six shots. A ground-shadow line constrains azimuth, while caster height/elevation remain inferred.',
            'R10 showed real37m-building occlusion; this revision changes the inferred key, never hides a building from shadows.',
            'City ambient gain/white balance is one bounded candidate from actual wall/road brightness and color; no exposure or paint correction.',
            'Campus physical/camera warmth and clean-paint reflection remain unresolved separate appearance issues; R02 leaves that profile unchanged.',
            'Clean paint and facade material inputs remain unchanged to isolate lighting in the first native comparison.',
            'Smoke/dust scattering will respond to the corrected shared world; existing volume-only lights are unchanged.',
            'Object/data/slot identities are checked; this helper performs no geometry or material write operation.',
            'R09 mall188/195 validates the mechanism, not appearance approval for these seven other shots.',
        ],
    }
    scene['day_light_refinement_json'] = json.dumps(receipt, sort_keys=True)
    return receipt
