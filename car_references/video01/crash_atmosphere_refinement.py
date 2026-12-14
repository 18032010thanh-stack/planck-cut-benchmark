"""S24 post-impact world dust: pale warm veil, one bounded native medium.

Call after environment._crash_atmosphere(), only for the actual S24 scene.
The pre-impact tire haze, brief impact camera flash, vignette, scene lighting,
camera and debris poses remain owned by their existing builders. From F560,
this replaces the identified legacy dust box and finite tire-smoke objects;
it does not add another overlapping atmosphere on top of them.

Observed: F568-F580 has a warm bright region behind/right of the seller, and
F598-F606 retains a low warm veil while the upper sky clears. Inferred native
construction: a high-albedo dusty medium and a broad local scatter-only light.
No reference image, camera-facing replacement background, simulation bake or
render-quality reduction is used. Actual GitHub F572/F606 must validate both
appearance and time; reducing object overlap alone is not a speed result.
"""

import copy
import hashlib
import json
from pathlib import Path


VERSION = 'V01_S24_POST_IMPACT_ATMOSPHERE_R13_UPPER_DUST_CANDIDATE'
FIRST_FRAME = 560
LAST_FRAME = 622
NEAR_CLEARANCE_M = 0.24
DUST_COLOR = (0.52, 0.42, 0.31, 1.)
LIGHT_COLOR = (1., 0.82, 0.62)
# frame, density coefficient, full-density height, clear height, scatter watts
ATMOSPHERE_KEYS = (
    (560, .235, 2.20, 6.20, 2000.),
    (564, .215, 2.15, 6.10, 1600.),
    (568, .195, 2.05, 5.95, 1250.),
    (572, .175, 1.95, 5.80, 950.),
    (580, .120, 1.65, 5.20, 450.),
    (588, .075, 1.30, 4.40, 180.),
    (598, .045, 1.00, 3.60, 65.),
    (606, .037, .85, 3.30, 35.),
    (622, .024, .65, 2.80, 15.),
)


def _sample(frame):
    if frame <= ATMOSPHERE_KEYS[0][0]:
        return ATMOSPHERE_KEYS[0][1:]
    if frame >= ATMOSPHERE_KEYS[-1][0]:
        return ATMOSPHERE_KEYS[-1][1:]
    for a, b in zip(ATMOSPHERE_KEYS, ATMOSPHERE_KEYS[1:]):
        if a[0] <= frame <= b[0]:
            u = (frame-a[0])/(b[0]-a[0])
            return tuple(x+(y-x)*u for x, y in zip(a[1:], b[1:]))
    raise RuntimeError('Missing crash atmosphere temporal segment')


def crash_atmosphere_state(frame, reaction=(2.1, -.3, .14)):
    """Pure deterministic parameters; all spatial locations are world-fixed."""
    if frame < FIRST_FRAME or frame > LAST_FRAME:
        return None
    density, full_height, clear_height, power = _sample(float(frame))
    rx, ry, rz = (float(value) for value in reaction)
    near_y = ry+NEAR_CLEARANCE_M
    lo = (rx-10., near_y, .02)
    hi = (rx+10., near_y+18., 6.50)
    state = {
        'frame': float(frame), 'reaction_world': [rx, ry, rz],
        'bounds_world_m': [list(lo), list(hi)],
        'center_world_m': [(a+b)*.5 for a, b in zip(lo, hi)],
        'dimensions_m': [b-a for a, b in zip(lo, hi)],
        'density_coefficient': density,
        'height_full_m': full_height, 'height_clear_m': clear_height,
        'near_full_y': near_y+1.60, 'far_fade_y': near_y+14.,
        'noise_scale_per_m': .65, 'noise_detail': 2.,
        'noise_w': (float(frame)-FIRST_FRAME)*.016,
        'noise_density_range': [.72, 1.14],
        'light_world_m': [rx+.98, ry+4., rz+1.60],
        'light_target_world_m': [rx+.83, ry+.40, rz+1.30],
        'light_size_m': [2.8, 2.6], 'light_power_watts': power*.18,
        'near_clearance_from_actor_anchor_m': NEAR_CLEARANCE_M,
    }
    from .impact_field_r13 import upper_dust_state
    from .impact_dust_tail_r15 import amend_state
    return amend_state(upper_dust_state(state))


def _smooth_range(value, lo, hi, start, end):
    t = min(1., max(0., (value-lo)/(hi-lo)))
    t = t*t*(3.-2.*t)
    return start+(end-start)*t


def density_envelope_at(point, state, noise_factor=.5):
    """Pure envelope for depth/occlusion audits; noise value is a parameter."""
    if state is None:
        return 0.
    x, y, z = point
    lo, hi = state['bounds_world_m']
    if any(value < low or value > high for value, low, high in zip(point, lo, hi)):
        return 0.
    rx = state['reaction_world'][0]
    lateral = _smooth_range(abs(x-rx), 7., 10., 1., 0.)
    near = _smooth_range(y, lo[1], state['near_full_y'], 0., 1.)
    far = _smooth_range(y, state['far_fade_y'], hi[1], 1., 0.)
    ground = _smooth_range(z, .02, .18, 0., 1.)
    height = _smooth_range(z, state['height_full_m'], state['height_clear_m'], 1., 0.)
    n = min(1., max(0., (float(noise_factor)-.2)/.6))
    noise = .72+(1.14-.72)*n
    return state['density_coefficient']*lateral*near*far*ground*height*noise


def _input(links, socket, value):
    if isinstance(value, (int, float)):
        socket.default_value = value
    else:
        links.new(value, socket)


def _math(nodes, links, operation, a, b=None, name=None):
    node = nodes.new('ShaderNodeMath')
    node.operation = operation
    if name:
        node.name = name
    _input(links, node.inputs[0], a)
    if b is not None:
        _input(links, node.inputs[1], b)
    return node.outputs[0]


def _range(nodes, links, value, lo, hi, start, end, smooth=True):
    node = nodes.new('ShaderNodeMapRange')
    node.clamp = True
    node.interpolation_type = 'SMOOTHSTEP' if smooth else 'LINEAR'
    _input(links, node.inputs['Value'], value)
    for name, number in [('From Min', lo), ('From Max', hi),
                         ('To Min', start), ('To Max', end)]:
        node.inputs[name].default_value = number
    return node.outputs['Result']


def _make_medium(state):
    import bpy
    from . import common
    material = bpy.data.materials.new('S24 pale warm world dust')
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    volume = nodes.new('ShaderNodeVolumePrincipled')
    volume.inputs['Color'].default_value = DUST_COLOR
    volume.inputs['Anisotropy'].default_value = .15
    volume.inputs['Emission Strength'].default_value = 0.
    position = nodes.new('ShaderNodeNewGeometry')
    xyz = nodes.new('ShaderNodeSeparateXYZ')
    links.new(position.outputs['Position'], xyz.inputs[0])
    rx = state['reaction_world'][0]
    lo, hi = state['bounds_world_m']
    dx = _math(nodes, links, 'SUBTRACT', xyz.outputs['X'], rx)
    absolute_x = _math(nodes, links, 'ABSOLUTE', dx)
    factors = [
        _range(nodes, links, absolute_x, 7., 10., 1., 0.),
        _range(nodes, links, xyz.outputs['Y'], lo[1], state['near_full_y'], 0., 1.),
        _range(nodes, links, xyz.outputs['Y'], state['far_fade_y'], hi[1], 1., 0.),
        _range(nodes, links, xyz.outputs['Z'], .02, .18, 0., 1.),
        _range(nodes, links, xyz.outputs['Z'], state['height_full_m'],
               state['height_clear_m'], 1., 0.),
    ]
    noise = nodes.new('ShaderNodeTexNoise')
    noise.noise_dimensions = '4D'
    noise.inputs['Scale'].default_value = state['noise_scale_per_m']
    noise.inputs['Detail'].default_value = state['noise_detail']
    noise.inputs['Roughness'].default_value = .55
    noise.inputs['W'].default_value = state['noise_w']
    links.new(position.outputs['Position'], noise.inputs['Vector'])
    factors.append(_range(nodes, links, noise.outputs['Fac'], .2, .8, .72, 1.14, smooth=False))
    density = state['density_coefficient']
    for factor in factors:
        density = _math(nodes, links, 'MULTIPLY', density, factor)
    links.new(density, volume.inputs['Density'])
    links.new(volume.outputs['Volume'], output.inputs['Volume'])
    obj = common.box('S24 consolidated warm dust field', state['center_world_m'],
                     state['dimensions_m'], material)
    obj['crash_atmosphere_refinement'] = VERSION
    obj['reference_role'] = 'bounded_world_post_impact_dust_behind_seller'
    obj['world_density_uses_camera_coordinates'] = False
    obj['density_coefficient'] = state['density_coefficient']
    from .impact_dust_tail_r15 import record_medium_witness
    record_medium_witness(obj, state)
    return obj


def _make_scatter_light(state):
    from . import common
    light = common.area_light('S24 broad warm impact scatter', state['light_world_m'],
                              state['light_target_world_m'], state['light_power_watts'],
                              state['light_size_m'][0], LIGHT_COLOR,
                              state['light_size_m'][1])
    # Same pinned Cycles light-ray visibility method used by the bridge helper.
    # No diffuse/glossy light is added to the buildings, debris or future actor.
    light.visible_camera = False
    light.visible_diffuse = False
    light.visible_glossy = False
    light.visible_transmission = False
    light.visible_volume_scatter = True
    light['crash_atmosphere_refinement'] = VERSION
    light['construction_status'] = 'Inferred broad scatter source for observed F568-F580 warm hotspot'
    return light


def _volume_materials(obj):
    if obj.type != 'MESH':
        return []
    return [material for material in obj.data.materials
            if material and material.use_nodes and
            any(node.bl_idname == 'ShaderNodeVolumePrincipled'
                for node in material.node_tree.nodes)]


def _scene_settings(scene, camera):
    return {
        'camera_matrix': [float(v) for row in camera.matrix_world for v in row],
        'camera_lens_shift_clip': [camera.data.lens, camera.data.shift_x,
                                  camera.data.shift_y, camera.data.clip_start,
                                  camera.data.clip_end],
        'engine': scene.render.engine,
        'resolution': [scene.render.resolution_x, scene.render.resolution_y,
                       scene.render.resolution_percentage],
        'samples': scene.cycles.samples, 'device': scene.cycles.device,
        'threads': [scene.render.threads_mode, scene.render.threads],
        'use_adaptive_sampling': scene.cycles.use_adaptive_sampling,
        'adaptive_threshold': scene.cycles.adaptive_threshold,
        'use_denoising': scene.cycles.use_denoising,
        'volume_bounces': scene.cycles.volume_bounces,
        'volume_step_rate': getattr(scene.cycles, 'volume_step_rate', None),
        'color_management': [scene.view_settings.view_transform,
                             scene.view_settings.look, scene.view_settings.exposure,
                             scene.view_settings.gamma],
    }


def refine_crash_atmosphere(camera, frame, reaction, legacy_diagnostics=None):
    """Replace only S24 legacy post560 dust/puffs, returning authoritative QA.

    Integration after existing atmosphere construction::

        legacy = _crash_atmosphere(cam, frame, reaction)
        receipt['crash_atmosphere'] = refine_crash_atmosphere(
            cam, frame, reaction, legacy_diagnostics=legacy)

    Before F560, return the legacy receipt with a not-active annotation and
    change nothing. The native flash and vignette are never retired here.
    """
    state = crash_atmosphere_state(frame, reaction)
    if state is None:
        result = copy.deepcopy(legacy_diagnostics or {})
        result['post_impact_refinement_status'] = 'NOT_ACTIVE_OUTSIDE_F560_F622'
        return result
    import bpy
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    if any(obj.get('crash_atmosphere_refinement') == VERSION for obj in scene.objects):
        raise RuntimeError('S24 atmosphere refinement was already applied to this scene')
    legacy_dust = [obj for obj in scene.objects
                   if obj.get('reference_role') == 'depth_dependent_post_impact_brown_dust'
                   and _volume_materials(obj)]
    legacy_puffs = [obj for obj in scene.objects
                    if obj.name.startswith('Deterministic rear tire smoke')
                    and 'birth_phase' in obj and 'age_phase' in obj
                    and _volume_materials(obj)]
    if len(legacy_dust) != 1:
        raise RuntimeError('S24 refinement expects exactly one identified legacy dust box')
    if not legacy_puffs:
        raise RuntimeError('S24 refinement found no identified legacy post-impact puff stream')
    retired = legacy_dust+legacy_puffs
    retired_set = set(retired)
    preserved = [(obj, tuple(v for row in obj.matrix_world for v in row))
                 for obj in scene.objects if obj not in retired_set]
    settings_before = _scene_settings(scene, camera)
    removed_ids = [obj.name for obj in retired]
    removed_materials = set()
    for obj in retired:
        mesh = obj.data
        materials = list(mesh.materials)
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
        for material in materials:
            if material and material.users == 0:
                removed_materials.add(material.name)
                bpy.data.materials.remove(material)
    medium = _make_medium(state)
    light = _make_scatter_light(state)
    bpy.context.view_layer.update()
    if settings_before != _scene_settings(scene, camera):
        raise RuntimeError('S24 dust refinement changed camera/render/color settings')
    for obj, matrix in preserved:
        if tuple(v for row in obj.matrix_world for v in row) != matrix:
            raise RuntimeError('S24 dust refinement changed a preserved object pose')
    legacy = copy.deepcopy(legacy_diagnostics or {})
    legacy['status'] = 'SUPERSEDED_WORLD_DUST_AND_PUFFS_ONLY_FLASH_VIGNETTE_RETAINED'
    legacy['world_volume_object_retired'] = True
    legacy['density_candidate_superseded'] = True
    return {
        'schema': VERSION, 'status': 'CANDIDATE_PENDING_NATIVE_F572_F606_AND_MOTION_QA',
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'reference_frames': [560, 568, 572, 580, 598, 606, 622],
        'state': state, 'world_volume_object': medium.name,
        'world_volume_count_after': 1, 'scatter_light_object': light.name,
        'medium_color_linear': list(DUST_COLOR), 'scatter_light_color_linear': list(LIGHT_COLOR),
        'medium_emission_strength': 0., 'anisotropy': .15,
        'volume_shader_node_count': len(medium.data.materials[0].node_tree.nodes),
        'retired_legacy_object_ids': removed_ids,
        'retired_legacy_dust_count': len(legacy_dust),
        'retired_legacy_puff_count': len(legacy_puffs),
        'retired_unreferenced_material_ids': sorted(removed_materials),
        'legacy_diagnostics_superseded': legacy,
        'preserved_brief_impact_flash': True, 'preserved_camera_vignette': True,
        'preserved_object_pose_count': len(preserved),
        'camera_render_and_color_settings_unchanged': settings_before,
        'future_actor_world_anchor': list(reaction),
        'actor_anchor_density': density_envelope_at(reaction, state),
        'occlusion_basis': 'Dust begins .24m behind the seller anchor and scatters in world depth; debris and distant geometry remain inside the medium.',
        'superseded_failure': 'Low-albedo overlapping box/puffs made F572 brown-gray and late F598/F606 too clear while increasing active puff count.',
        'construction_inference': 'One pale dusty medium and a local broad volume-only light; the original authors production method is unknown.',
        'source_pixels_used': False, 'simulation_state_required': False,
        'camera_facing_atmosphere_added': False,
        'speedup_claimed': False,
        'required_proof': 'Same renderer/settings native F572/F606, actual warm veil/debris occlusion, then continuous S24; compare timing with source IDs.',
    }
