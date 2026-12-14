"""S15 common sky with a complete visible plateau and inferred outward apron.

Actual L290 improves broad hood colour but exposes a pale rectangular border:
the old inward feather blends physical prior into visible camera directions.
This isolated wrapper preserves its RGB, licensed clouds, SUN and all scene
state. Only the angular support factor changes, identically for every ray.

The linear S15 camera needs .429143 degrees of conservative continuous cover;
.44 degrees plus the three-degree outward apron replaces S08's independent
1.20-degree choice. Actual S15 has motion blur disabled; this fact is guarded,
not silently replaced by the S08 shutter contract.
"""
from pathlib import Path
import hashlib
import json
import math

from . import campus_observed_field_r13 as BASE
from . import campus_relative_motion as CAMERA

VERSION = 'V01_R14_S15_SHARED_FIELD_OUTWARD_APRON_R01'
PREFIX = 'R14 campus outward '
DATA_PATH = Path(__file__).with_name('data')/'campus_outward_field_r14.json'
DATA_SHA256 = 'd6721254f68d2d097faa33b2c0d2edcf43a40d0cfad746fba9355c97b6cb9ed7'
PLATEAU_PADDING_DEGREES = .44
OUTWARD_APRON_DEGREES = 3.


def load_profile():
    raw = DATA_PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DATA_SHA256:
        raise RuntimeError('S15 outward profile changed without re-audit')
    profile = json.loads(raw)
    if (hashlib.sha256(Path(BASE.__file__).read_bytes()).hexdigest()
            != profile['base_observed_module_sha256']
            or BASE.DATA_SHA256 != profile['base_observed_data_sha256']
            or hashlib.sha256(Path(CAMERA.__file__).read_bytes()).hexdigest()
            != profile['camera_helper_sha256']):
        raise RuntimeError('S15 frozen palette, field or camera changed')
    data = BASE.load_frozen_data()
    speed = sum(abs(v) for v in CAMERA.VELOCITY[3:])
    bound = max((b-a)*.5*speed for a, b in zip(BASE.SUPPORT_FRAMES, BASE.SUPPORT_FRAMES[1:]))
    if (tuple(profile['support_key_frames']) != BASE.SUPPORT_FRAMES
            or tuple(profile['frame_range']) != BASE.FRAME_RANGE
            or profile['plateau_padding_degrees'] != PLATEAU_PADDING_DEGREES
            or profile['outward_apron_degrees'] != OUTWARD_APRON_DEGREES
            or profile['camera_lens_mm'] != CAMERA.LENS
            or profile['camera_shift_y'] != CAMERA.SHIFT_Y
            or profile['camera_motion_blur_enabled'] is not False
            or profile['effective_shutter_offset_frames'] != [0., 0.]
            or abs(bound-profile['angular_bound_rad']) > 1e-14
            or math.radians(PLATEAU_PADDING_DEGREES)
            <= bound+profile['analytic_and_float32_allowance_rad']):
        raise RuntimeError('S15 complete visible-camera cover is no longer valid')
    return profile, data


def angular_weight(direction, data=None):
    """Angular plateau/apron, before the separately retained lower horizon."""
    if data is None:
        _, data = load_profile()
    direction = BASE._unit(direction)
    dot = max(min(BASE._dot(direction, plane) for plane in row['planes'])
              for row in data['frusta'])
    margin = math.asin(min(1., max(-1., dot-BASE.INSET_DOT)))
    low = -math.radians(PLATEAU_PADDING_DEGREES+OUTWARD_APRON_DEGREES)
    return BASE._smoothstep((margin-low)/math.radians(OUTWARD_APRON_DEGREES))


def support_weight(direction, data=None):
    direction = BASE._unit(direction)
    return angular_weight(direction, data)*BASE._smoothstep(direction[2]/BASE.HORIZON_Z[1])


def refine_campus_outward_field(frame):
    """Call INSTEAD of L's constructor; invoke that frozen constructor once."""
    scope = BASE.profile_for_frame(frame)
    if scope is None:
        return {'schema': VERSION, 'frame': int(frame), 'applied': False,
                'scene_mutated': False, 'reason': 'Only S15 is in scope'}
    profile, data = load_profile()
    import bpy
    from .clean_reflection_environment_refinement import _only_link, _links_record, _graph_record, _close
    from .sunset_physical_sky_alignment import _node_record, _object_snapshot
    scene = bpy.context.scene
    if scene.render.use_motion_blur:
        raise RuntimeError('S15 actual camera uses no shutter sampling; re-audit before enabling motion blur')
    constructed = BASE.refine_campus_observed_field(frame)
    world = scene.world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    if any(n.name.startswith(PREFIX) for n in nodes):
        raise RuntimeError('S15 outward field requires a fresh world')
    angle = nodes.get(BASE.PREFIX+'signed angular margin')
    shared = nodes.get(BASE.PREFIX+'one fixed world field')
    old_weight = nodes.get(BASE.PREFIX+'bounded support times horizon')
    background = nodes.get(BASE.PREFIX+'all rays background')
    outputs = [n for n in nodes if n.type == 'OUTPUT_WORLD' and n.is_active_output]
    if (not angle or angle.type != 'MATH' or angle.operation != 'ARCSINE'
            or not shared or shared.type != 'MIX_RGB' or shared.blend_type != 'MIX'
            or not old_weight or old_weight.type != 'MATH' or old_weight.operation != 'MULTIPLY'
            or not background or background.type != 'BACKGROUND'
            or _only_link(background.inputs['Color']).from_node != shared
            or _only_link(shared.inputs[0]).from_node != old_weight
            or len(outputs) != 1
            or _only_link(outputs[0].inputs['Surface']).from_node != background):
        raise RuntimeError('Actual L290 world topology differs from the frozen S15 constructor')
    horizon = _only_link(old_weight.inputs[1], 'MAP_RANGE').from_socket
    if (not _close(horizon.node.inputs['From Min'].default_value, BASE.HORIZON_Z[0])
            or not _close(horizon.node.inputs['From Max'].default_value, BASE.HORIZON_Z[1])
            or horizon.node.interpolation_type != 'SMOOTHSTEP'):
        raise RuntimeError('Retained S15 lower-world horizon changed')
    if not _close(scene.render.resolution_x*scene.render.pixel_aspect_x
                  /(scene.render.resolution_y*scene.render.pixel_aspect_y), 9./16.):
        raise RuntimeError('S15 complete visible cover requires the same9:16 image gate')
    # BASE validates exact sensor/shift/lens and central native camera matrix.
    # The pinned linear camera controls and zero effective shutter cover all
    # continuous times in279..290, not only the five support snapshots.
    old_nodes = list(nodes); old_records = [_node_record(n) for n in old_nodes]
    old_links = _links_record(links, old_nodes)
    old_link = _only_link(shared.inputs[0])
    removed = (old_link.from_node.name, old_link.from_socket.identifier,
               old_link.to_node.name, old_link.to_socket.identifier)
    protected_objects = _object_snapshot(scene)
    protected_materials = [_graph_record(m.node_tree, _node_record) for m in bpy.data.materials]
    protected_compositor = _graph_record(scene.node_tree, _node_record)
    protected_resources = (tuple(x.as_pointer() for x in bpy.data.images),
        tuple(x.as_pointer() for x in bpy.data.materials), tuple(x.as_pointer() for x in bpy.data.meshes))
    protected_view = (scene.view_settings.view_transform, scene.view_settings.look,
                      scene.view_settings.exposure, scene.view_settings.gamma)
    protected_shutter = (scene.render.use_motion_blur, scene.render.motion_blur_shutter,
                         scene.render.motion_blur_position)

    feather = nodes.new('ShaderNodeMapRange')
    feather.name = PREFIX+'plateau and inferred apron'
    feather.clamp = True; feather.interpolation_type = 'SMOOTHSTEP'
    for key, value in {'From Min': -math.radians(PLATEAU_PADDING_DEGREES+OUTWARD_APRON_DEGREES),
                       'From Max': -math.radians(PLATEAU_PADDING_DEGREES),
                       'To Min': 0., 'To Max': 1.}.items():
        feather.inputs[key].default_value = value
    links.new(angle.outputs[0], feather.inputs['Value'])
    weight = nodes.new('ShaderNodeMath'); weight.name = PREFIX+'same lower-world horizon'
    weight.operation = 'MULTIPLY'
    links.new(feather.outputs['Result'], weight.inputs[0])
    links.new(horizon, weight.inputs[1])
    links.new(weight.outputs[0], shared.inputs[0])
    expected_links = list(old_links); expected_links.remove(removed)
    if ([_node_record(n) for n in old_nodes] != old_records
            or _links_record(links, old_nodes) != expected_links
            or _object_snapshot(scene) != protected_objects
            or [_graph_record(m.node_tree, _node_record) for m in bpy.data.materials] != protected_materials
            or _graph_record(scene.node_tree, _node_record) != protected_compositor
            or (tuple(x.as_pointer() for x in bpy.data.images), tuple(x.as_pointer() for x in bpy.data.materials),
                tuple(x.as_pointer() for x in bpy.data.meshes)) != protected_resources
            or (scene.view_settings.view_transform, scene.view_settings.look,
                scene.view_settings.exposure, scene.view_settings.gamma) != protected_view
            or (scene.render.use_motion_blur, scene.render.motion_blur_shutter,
                scene.render.motion_blur_position) != protected_shutter):
        raise RuntimeError('S15 outward support changed protected production state')
    reachable, pending = set(), [background]
    while pending:
        node = pending.pop()
        if node in reachable:
            continue
        reachable.add(node)
        pending.extend(link.from_node for socket in node.inputs for link in socket.links)
    if any(n.type == 'LIGHT_PATH' for n in reachable):
        raise RuntimeError('S15 outward world must remain identical for every ray family')
    return {'schema': VERSION, 'applied': True, 'frame': int(frame), 'shot': 15,
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'profile_sha256': DATA_SHA256,
        'base_constructor_module_sha256': profile['base_observed_module_sha256'],
        'base_L_construction_receipt_sha256': hashlib.sha256(json.dumps(constructed, sort_keys=True).encode()).hexdigest(),
        'base_L_inward_support_superseded': True,
        'active_support': {'plateau_padding_degrees': PLATEAU_PADDING_DEGREES,
            'outward_inferred_apron_degrees': OUTWARD_APRON_DEGREES,
            'far_prior_signed_margin_degrees': -(PLATEAU_PADDING_DEGREES+OUTWARD_APRON_DEGREES),
            'continuous_camera_cover_bound_degrees': math.degrees(profile['angular_bound_rad']),
            'complete_frustum_and_effective_shutter_plateau': True,
            'native_motion_blur_enabled': False, 'effective_shutter_offset_frames': [0., 0.],
            'lower_world_horizon_preserved': BASE.HORIZON_Z,
            'prior_exact_immediately_outside_observed_union': False,
            'prior_exact_outside_inferred_apron': True},
        'palette_cloud_coverage_and_same_SUN_halo_core_preserved': True,
        'same_field_all_ray_families': True, 'new_world_node_count': 2,
        'active_LightPath_count': 0, 'gain_or_exposure_adjustment': False,
        'geometry_materials_SUN_camera_compositor_preserved': True,
        'new_images_meshes_materials_lights': 0, 'reference_raster_or_AI_used': False,
        'status': 'CANDIDATE_PENDING_NATIVE279_290_EDGE_HOOD_ROAD_AND_MOTION',
        'visual_pass': False, 'motion_pass': False,
        'limits': ['Additional plateau/apron directions are inferred, not observed source radiometry.',
            'Current campus palette remains approximate; this changes no RGB values.',
            'The same field changes physical illumination without energy compensation.',
            'Existing cloud morphology and absolute camera/car disagreement remain open.',
            'Motion blur is still disabled; a future shutter change requires new coverage evidence.']}
