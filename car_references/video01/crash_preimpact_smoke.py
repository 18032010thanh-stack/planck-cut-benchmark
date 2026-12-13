"""Observed S24 F534--559 foreground tire haze, in ordinary world depth.

R07's finite stream stayed far left and at low optical depth. The reference
instead shows a broad white veil crossing the seller's lower body, then
drifting upward/right before impact. This is one bounded reconstruction of
that observed action, not a claim about the author's original effect setup.
All source pixels stay outside Blender. The world field uses two soft lobes,
one medium, deterministic time and one broad scatter-only fill. It replaces
the legacy pre-impact puffs, preserving the post560 dust, flash and debris.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

VERSION = 'V01_S24_PREIMPACT_WORLD_HAZE_R01'
KEYS = (
    # frame, world x, world y, world z, sigma x/y/z, peak extinction /m
    (534, 1.70, -1.25, .60, .82, .85, .58, .50),
    (542, 1.97, -1.18, .76, .97, .85, .62, .64),
    (550, 2.30, -1.08, .90, 1.06, .88, .68, .58),
    (559, 2.58, -.98, 1.02, 1.10, .90, .71, .64),
)
BOUNDS = ((-1.6, -3.25, .015), (6.0, 2.15, 3.2))
COLOR = (.94, .95, .96, 1.)


def smoke_state(frame, reaction=(2.1, -.3, .14)):
    if not 534 <= float(frame) < 560:
        return None
    for left, right in zip(KEYS, KEYS[1:]):
        if left[0] <= frame <= right[0]:
            u = (float(frame)-left[0])/(right[0]-left[0])
            values = [a+(b-a)*u for a, b in zip(left[1:], right[1:])]
            break
    else:
        raise ValueError('Missing pre-impact haze time interval')
    shift = [float(reaction[i])-v for i, v in enumerate((2.1, -.3, .14))]
    x, y, z, sx, sy, sz, peak = values
    center = [x+shift[0], y+shift[1], z+shift[2]]
    return {
        'frame': float(frame), 'reaction_world': list(reaction),
        'bounds_world_m': [[v+s for v, s in zip(p, shift)] for p in BOUNDS],
        'lobes': [
            {'center_world_m': center, 'sigma_m': [sx, sy, sz], 'peak_per_m': peak},
            {'center_world_m': [center[0]+.16, center[1]-.62, .35+shift[2]],
             'sigma_m': [1.20, .68, .45], 'peak_per_m': peak*.46},
        ],
        'combination': 'MAXIMUM_NOT_SUM',
        'noise_scale_per_m': 1.45, 'noise_w': (float(frame)-534)*.018,
        'noise_density_range': [.72, 1.12],
        'height_full_clear_m': [1.10+shift[2], 2.00+shift[2]],
        'scatter_light_world_m': [1.0+shift[0], -1.95+shift[1], 3.40+shift[2]],
        'scatter_target_world_m': [2.15+shift[0], -.95+shift[1], .85+shift[2]],
        'scatter_light_watts': 120., 'scatter_light_size_m': [4., 4.],
    }


def _smooth(value, low, high):
    u = max(0., min(1., (value-low)/(high-low)))
    return u*u*(3.-2.*u)


def envelope_density(point, state, noise_factor=.92):
    """Pure 3D envelope for ray/actor-depth checks, never a replacement image."""
    if state is None:
        return 0.
    low, high = state['bounds_world_m']
    if any(p < a or p > b for p, a, b in zip(point, low, high)):
        return 0.
    lobes = [v['peak_per_m']*math.exp(-.5*sum(((p-c)/s)**2
             for p, c, s in zip(point, v['center_world_m'], v['sigma_m'])))
             for v in state['lobes']]
    edge = 1.
    for p, a, b in zip(point, low, high):
        edge *= _smooth(p, a, a+.22)*(1.-_smooth(p, b-.22, b))
    edge *= 1.-_smooth(point[2], *state['height_full_clear_m'])
    return max(lobes)*edge*float(noise_factor)


def _make_medium(state):
    import bpy
    from . import common
    from .crash_atmosphere_refinement import _math, _range
    material = bpy.data.materials.new('S24 pre-impact white world haze')
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    volume = nodes.new('ShaderNodeVolumePrincipled')
    volume.inputs['Color'].default_value = COLOR
    volume.inputs['Anisotropy'].default_value = .08
    volume.inputs['Emission Strength'].default_value = 0.
    position = nodes.new('ShaderNodeNewGeometry')
    separate = nodes.new('ShaderNodeSeparateXYZ')
    links.new(position.outputs['Position'], separate.inputs[0])
    xyz = [separate.outputs[key] for key in ('X', 'Y', 'Z')]
    density = 0.
    for lobe in state['lobes']:
        exponent = 0.
        for value, center, sigma in zip(xyz, lobe['center_world_m'], lobe['sigma_m']):
            offset = _math(nodes, links, 'SUBTRACT', value, center)
            normalized = _math(nodes, links, 'DIVIDE', offset, sigma)
            squared = _math(nodes, links, 'MULTIPLY', normalized, normalized)
            exponent = _math(nodes, links, 'ADD', exponent, squared)
        exponent = _math(nodes, links, 'MULTIPLY', exponent, -.5)
        gaussian = _math(nodes, links, 'EXPONENT', exponent)
        scaled = _math(nodes, links, 'MULTIPLY', gaussian, lobe['peak_per_m'])
        density = _math(nodes, links, 'MAXIMUM', density, scaled)
    low, high = state['bounds_world_m']
    for value, a, b in zip(xyz, low, high):
        density = _math(nodes, links, 'MULTIPLY', density,
                        _range(nodes, links, value, a, a+.22, 0., 1.))
        density = _math(nodes, links, 'MULTIPLY', density,
                        _range(nodes, links, value, b-.22, b, 1., 0.))
    density = _math(nodes, links, 'MULTIPLY', density,
        _range(nodes, links, xyz[2], *state['height_full_clear_m'], 1., 0.))
    noise = nodes.new('ShaderNodeTexNoise')
    noise.noise_dimensions = '4D'
    noise.inputs['Scale'].default_value = state['noise_scale_per_m']
    noise.inputs['Detail'].default_value = 2.2
    noise.inputs['Roughness'].default_value = .55
    noise.inputs['W'].default_value = state['noise_w']
    links.new(position.outputs['Position'], noise.inputs['Vector'])
    factor = _range(nodes, links, noise.outputs['Fac'], .2, .8, .72, 1.12, smooth=False)
    density = _math(nodes, links, 'MULTIPLY', density, factor)
    links.new(density, volume.inputs['Density'])
    links.new(volume.outputs['Volume'], out.inputs['Volume'])
    obj = common.box('S24 pre-impact foreground world haze',
        tuple((a+b)/2 for a, b in zip(low, high)),
        tuple(b-a for a, b in zip(low, high)), material)
    obj['preimpact_smoke_refinement'] = VERSION
    obj['reference_role'] = 'world_foreground_white_haze_crosses_future_actor'
    return obj


def refine_preimpact_smoke(camera, frame, reaction):
    state = smoke_state(frame, reaction)
    if state is None:
        return {'schema': VERSION, 'applied': False, 'reason': 'OUTSIDE_534_559'}
    import bpy
    from . import common
    from .crash_atmosphere_refinement import _scene_settings, _volume_materials
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    if any(ob.get('preimpact_smoke_refinement') == VERSION for ob in scene.objects):
        raise RuntimeError('Pre-impact haze already exists')
    legacy = [ob for ob in scene.objects
              if ob.name.startswith('Deterministic rear tire smoke')
              and 'birth_phase' in ob and 'age_phase' in ob and _volume_materials(ob)]
    if not legacy:
        raise RuntimeError('Expected the existing S24 pre-impact puff stream')
    retired = set(legacy)
    preserved = [(ob, tuple(v for row in ob.matrix_world for v in row))
                 for ob in scene.objects if ob not in retired]
    settings = _scene_settings(scene, camera)
    retired_ids = [ob.name for ob in legacy]
    for ob in legacy:
        mesh = ob.data
        materials = list(mesh.materials)
        bpy.data.objects.remove(ob, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
        for material in materials:
            if material and material.users == 0:
                bpy.data.materials.remove(material)
    medium = _make_medium(state)
    light = common.area_light('S24 white haze broad scatter fill',
        state['scatter_light_world_m'], state['scatter_target_world_m'],
        state['scatter_light_watts'], 4., (1., .98, .94), 4.)
    light.visible_camera = False
    light.visible_diffuse = False
    light.visible_glossy = False
    light.visible_transmission = False
    light.visible_volume_scatter = True
    light['preimpact_smoke_refinement'] = VERSION
    scene.cycles.volume_bounces = max(1, scene.cycles.volume_bounces)
    expected_settings = dict(settings)
    expected_settings['volume_bounces'] = max(1, settings['volume_bounces'])
    bpy.context.view_layer.update()
    if _scene_settings(scene, camera) != expected_settings:
        raise RuntimeError('Pre-impact haze changed protected camera/render/color settings')
    for ob, matrix in preserved:
        if tuple(v for row in ob.matrix_world for v in row) != matrix:
            raise RuntimeError('Pre-impact haze moved preserved geometry')
    return {
        'schema': VERSION, 'applied': True,
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'status': 'CANDIDATE_PENDING_GITHUB_534_546_558_AND_CONTINUOUS_QA',
        'reference_frames': [534, 542, 546, 550, 554, 558],
        'state': state, 'medium_object': medium.name, 'retired_legacy_puffs': retired_ids,
        'scatter_only_light': light.name, 'medium_color_linear': list(COLOR),
        'emission_strength': 0., 'volume_bounces_before_after': [settings['volume_bounces'], scene.cycles.volume_bounces],
        'preserved_existing_object_count': len(preserved),
        'camera_render_settings_unchanged_except_explicit_volume_bounce': True,
        'actor_depth': 'World medium lies both before and across the future actor; it is not a backdrop behind the body.',
        'post560_dust_flash_and_debris_unchanged': True,
        'source_pixels_used': False, 'simulation_state_required': False,
        'construction_inference': 'Two moving Gaussian lobes in one true volume; separate volume-only illumination is inferred from the observed pale foreground veil.',
        'visual_pass': False, 'motion_pass': False,
    }
