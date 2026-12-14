"""S08 shared sky with complete camera plateau and an inferred outward apron.

Actual K156/166/181 showed bright frustum-shaped borders. The inward feather
mixed the bright physical prior into the visible sky. This replacement keeps
the SAME10 RGB observations, F166 calibration, licensed clouds and physical
prior; it changes only where their one common angular field blends.

The continuous camera union including shutter is covered conservatively by a
1.20degree padding of the five frozen frusta. A3degree transition then runs
outward to the unchanged far prior. Additional support is explicitly inferred.
There is no per-ray-family selector, gain, image input or exposure adjustment.
"""
from pathlib import Path
import hashlib
import inspect
import json
import math

from . import sunset_observed_field_r13 as BASE
from . import sunset_camera_r13 as CAMERA

VERSION = 'V01_R13_S08_SHARED_FIELD_OUTWARD_APRON_R01'
PREFIX = 'R13 outward field '
DATA_PATH = Path(__file__).with_name('data')/'sunset_outward_field_r13.json'
DATA_SHA256 = '0d4b295e8539261c1d6f5e2072ef52607b1fa3c8cca9739dacdb9859b4f73f57'
PLATEAU_PADDING_DEGREES = 1.20
OUTWARD_APRON_DEGREES = 3.


def load_profile():
    raw = DATA_PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DATA_SHA256:
        raise RuntimeError('Outward apron profile changed without re-audit')
    profile = json.loads(raw)
    if (hashlib.sha256(Path(BASE.__file__).read_bytes()).hexdigest() != profile['base_observed_module_sha256']
            or BASE.DATA_SHA256 != profile['base_observed_data_sha256']
            or hashlib.sha256(Path(CAMERA.__file__).read_bytes()).hexdigest() != profile['camera_helper_sha256']
            or hashlib.sha256(inspect.getsource(CAMERA._baseline._sample).encode()).hexdigest() != profile['camera_sampler_function_sha256']):
        raise RuntimeError('Frozen observed field or continuous camera interpolation changed')
    data = BASE.load_frozen_data()
    if (tuple(profile['support_key_frames']) != BASE.SUPPORT_FRAMES
            or profile['plateau_padding_degrees'] != PLATEAU_PADDING_DEGREES
            or profile['outward_apron_degrees'] != OUTWARD_APRON_DEGREES):
        raise RuntimeError('Outward apron constants differ from the frozen continuous cover')
    total = [sum(abs(right[1][i]-left[1][i]) for i in (3, 4, 5))/2.
             for left, right in zip(CAMERA.CAMERA_KEYS, CAMERA.CAMERA_KEYS[1:])]
    if abs(max(total)-profile['angular_bound_rad']) > 1e-14:
        raise RuntimeError('Continuous camera union proof no longer matches the keys')
    if math.radians(PLATEAU_PADDING_DEGREES) <= max(total)+profile['analytic_and_float32_allowance_rad']:
        raise RuntimeError('Plateau is too small to contain all observed camera directions')
    return profile, data


def angular_weight(direction, data=None):
    """Angular plateau/apron alone, before the unchanged lower-world horizon."""
    if data is None:
        _, data = load_profile()
    direction = BASE._unit(direction)
    dot = max(min(BASE._dot(direction, plane) for plane in frustum['planes'])
              for frustum in data['frusta'])
    margin = math.asin(min(1., max(-1., dot-BASE.INSET_DOT)))
    low = -math.radians(PLATEAU_PADDING_DEGREES+OUTWARD_APRON_DEGREES)
    return BASE._smoothstep((margin-low)/math.radians(OUTWARD_APRON_DEGREES))


def support_weight(direction, data=None):
    direction = BASE._unit(direction)
    return angular_weight(direction, data)*BASE._smoothstep(direction[2]/BASE.HORIZON_Z[1])


def refine_sunset_outward_field(frame):
    """Call INSTEAD of K; its frozen constructor runs once inside this helper.

    Two additional native nodes replace only the old support-factor link.
    Every old RGB/physical/background node and all scene state are preserved.
    """
    scope = BASE.profile_for_frame(frame)
    if scope is None:
        return {'schema': VERSION, 'frame': int(frame), 'applied': False,
                'scene_mutated': False, 'reason': 'Only S08 is in scope'}
    profile, data = load_profile()
    constructed = BASE.refine_sunset_observed_field(frame)
    import bpy
    from .clean_reflection_environment_refinement import _only_link, _links_record, _graph_record, _close
    from .sunset_physical_sky_alignment import _node_record, _object_snapshot
    scene = bpy.context.scene; world = scene.world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    if any(n.name.startswith(PREFIX) for n in nodes):
        raise RuntimeError('Outward field must be applied once to a fresh S08 world')
    angle = nodes.get(BASE.PREFIX+'signed angular margin')
    shared = nodes.get(BASE.PREFIX+'one field inside and outside support')
    old_weight = nodes.get(BASE.PREFIX+'bounded support times horizon')
    output = nodes.get(BASE.PREFIX+'one world for every ray family')
    if (not angle or angle.type != 'MATH' or angle.operation != 'ARCSINE'
            or not shared or shared.type != 'MIX_RGB' or shared.blend_type != 'MIX'
            or not old_weight or old_weight.type != 'MATH' or old_weight.operation != 'MULTIPLY'
            or not output or output.type != 'BACKGROUND'
            or _only_link(output.inputs['Color']).from_node != shared
            or _only_link(shared.inputs[0]).from_node != old_weight):
        raise RuntimeError('Frozen K world topology differs from the actual reviewed baseline')
    horizon = _only_link(old_weight.inputs[1], 'MAP_RANGE').from_socket
    if (not _close(horizon.node.inputs['From Min'].default_value, BASE.HORIZON_Z[0])
            or not _close(horizon.node.inputs['From Max'].default_value, BASE.HORIZON_Z[1])
            or horizon.node.interpolation_type != 'SMOOTHSTEP'):
        raise RuntimeError('The retained lower-world horizon changed')
    # Position is irrelevant to an infinitely distant field, but orientation
    # must be the one covered by the complete-frustum proof.
    _, forward, right, up = CAMERA.camera_basis(float(frame))
    if (scene.camera.data.type != 'PERSP'
            or not _close(scene.render.resolution_x*scene.render.pixel_aspect_x /
                          (scene.render.resolution_y*scene.render.pixel_aspect_y), 9./16.)):
        raise RuntimeError('Actual image gate differs from the complete-frustum proof')
    actual = scene.camera.matrix_world.to_3x3()
    for axis, expected in ((0, right), (1, up), (2, tuple(-v for v in forward))):
        if max(abs(float(actual[i][axis])-expected[i]) for i in range(3)) > 2e-6:
            raise RuntimeError('Actual camera orientation is outside the frozen union proof')
    old_nodes = list(nodes); old_records = [_node_record(n) for n in old_nodes]
    old_links = _links_record(links, old_nodes)
    old_link = _only_link(shared.inputs[0]); removed = (old_link.from_node.name,
        old_link.from_socket.identifier, old_link.to_node.name, old_link.to_socket.identifier)
    protected_objects = _object_snapshot(scene)
    protected_materials = [_graph_record(m.node_tree, _node_record) for m in bpy.data.materials]
    protected_compositor = _graph_record(scene.node_tree, _node_record)
    protected_resources = (tuple(x.as_pointer() for x in bpy.data.images),
        tuple(x.as_pointer() for x in bpy.data.materials), tuple(x.as_pointer() for x in bpy.data.meshes))
    protected_view = (scene.view_settings.view_transform, scene.view_settings.look,
        scene.view_settings.exposure, scene.view_settings.gamma)
    feather = nodes.new('ShaderNodeMapRange'); feather.name = PREFIX+'plateau and inferred apron'
    feather.clamp = True; feather.interpolation_type = 'SMOOTHSTEP'
    values = {'From Min': -math.radians(PLATEAU_PADDING_DEGREES+OUTWARD_APRON_DEGREES),
              'From Max': -math.radians(PLATEAU_PADDING_DEGREES), 'To Min': 0., 'To Max': 1.}
    for key, value in values.items():
        feather.inputs[key].default_value = value
    links.new(angle.outputs[0], feather.inputs['Value'])
    weight = nodes.new('ShaderNodeMath'); weight.name = PREFIX+'same lower-world horizon'
    weight.operation = 'MULTIPLY'; links.new(feather.outputs['Result'], weight.inputs[0])
    links.new(horizon, weight.inputs[1]); links.new(weight.outputs[0], shared.inputs[0])
    expected_links = list(old_links); expected_links.remove(removed)
    if ([_node_record(n) for n in old_nodes] != old_records
            or _links_record(links, old_nodes) != expected_links
            or _object_snapshot(scene) != protected_objects
            or [_graph_record(m.node_tree, _node_record) for m in bpy.data.materials] != protected_materials
            or _graph_record(scene.node_tree, _node_record) != protected_compositor
            or (tuple(x.as_pointer() for x in bpy.data.images), tuple(x.as_pointer() for x in bpy.data.materials),
                tuple(x.as_pointer() for x in bpy.data.meshes)) != protected_resources
            or (scene.view_settings.view_transform, scene.view_settings.look,
                scene.view_settings.exposure, scene.view_settings.gamma) != protected_view):
        raise RuntimeError('Outward apron changed protected production state')
    reachable, stack = set(), [output]
    while stack:
        node = stack.pop()
        if node in reachable:
            continue
        reachable.add(node)
        stack.extend(link.from_node for socket in node.inputs for link in socket.links)
    if any(node.type == 'LIGHT_PATH' for node in reachable):
        raise RuntimeError('Outward field must remain identical for every ray family')
    return {'schema': VERSION, 'applied': True, 'frame': int(frame), 'shot': 8,
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'profile_sha256': DATA_SHA256, 'base_constructor_module_sha256': profile['base_observed_module_sha256'],
        'base_K_construction_receipt_sha256': hashlib.sha256(json.dumps(constructed, sort_keys=True).encode()).hexdigest(),
        'base_K_inward_support_superseded': True,
        'active_support': {'plateau_padding_degrees': PLATEAU_PADDING_DEGREES,
            'outward_inferred_apron_degrees': OUTWARD_APRON_DEGREES,
            'far_prior_signed_margin_degrees': -(PLATEAU_PADDING_DEGREES+OUTWARD_APRON_DEGREES),
            'continuous_camera_rotation_cover_bound_degrees': math.degrees(profile['angular_bound_rad']),
            'complete_frustum_and_shutter_plateau': True,
            'lower_world_horizon_preserved': BASE.HORIZON_Z,
            'prior_exact_immediately_outside_observed_union': False,
            'prior_exact_outside_inferred_apron': True},
        'ten_RGB_values_F166_reanchor_cloud_field_preserved': True,
        'same_field_all_ray_families': True, 'new_world_node_count': 2,
        'active_LightPath_count': 0, 'gain_or_exposure_adjustment': False,
        'geometry_materials_SUN_camera_compositor_preserved': True,
        'new_images_meshes_materials_lights': 0,
        'reference_raster_or_AI_used': False,
        'status': 'CANDIDATE_PENDING_NATIVE_EDGE_HOOD_ROAD_AND_MOTION_REVIEW',
        'visual_pass': False, 'motion_pass': False,
        'limits': ['Additional plateau and apron directions are inferred, not measured source radiance.',
            'The same field changes actual illumination; no brightness compensation is introduced.',
            'Fixed min/max support is continuous with interior derivative seams; palette interpolation remains linear.',
            'The retained horizon blend below worldZ0.1 is distinct from angular camera coverage.',
            'Road darkness, hood colour and cloud morphology require actual native review.']}
