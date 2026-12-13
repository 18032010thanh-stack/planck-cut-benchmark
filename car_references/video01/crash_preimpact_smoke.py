"""Observed S24 F534--559 foreground tire haze, in ordinary world depth.

R07's finite stream stayed far left and at low optical depth. The reference
instead shows a broad white veil crossing the seller's lower body, then
drifting upward/right before impact. This is one bounded reconstruction of
that observed action, not a claim about the author's original effect setup.
All source pixels stay outside Blender. The R12B world field uses overlapping
soft eddies, advected coarse/fine noise, deterministic time and one broad
scatter-only fill. After F542, the existing haze cohorts advect right/up and
dilute with age, instead of continuing to grow their optical mass in place.
This leaves the already-reviewed F534--542 state unchanged. It replaces
the legacy pre-impact puffs, preserving the post560 dust, flash and debris.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

VERSION = 'V01_S24_PREIMPACT_WORLD_HAZE_R12B_TRANSPORT_AND_FADE'
KEYS = (
    # frame, world x, world y, world z, sigma x/y/z, peak extinction /m
    (534, 1.70, -1.25, .60, .82, .85, .58, .50),
    (542, 1.97, -1.18, .76, .97, .85, .62, .64),
    (550, 2.30, -1.08, .90, 1.06, .88, .68, .58),
    (559, 2.58, -.98, 1.02, 1.10, .90, .71, .64),
)
BOUNDS = ((-1.6, -3.25, .015), (6.0, 2.15, 3.2))
COLOR = (.94, .95, .96, 1.)
TRANSPORT_START_FRAME = 542.
TRANSPORT_END_FRAME = 559.
TRANSPORT_RIGHT_M = .65
# F542 is the observed broad veil before the source's left side clears.
# Mass dilution below is a bounded reconstruction, not source alpha recovery.
ANCHOR_SIGMA_PRODUCT_M3 = .97*.85*.62
ANCHOR_PEAK_PER_M = .64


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
    elapsed = (float(frame)-534.)/24.
    state = {
        'frame': float(frame), 'reaction_world': list(reaction),
        'bounds_world_m': [[v+s for v, s in zip(p, shift)] for p in BOUNDS],
        'lobes': [
            {'center_world_m': center, 'sigma_m': [sx, sy, sz], 'peak_per_m': peak},
            {'center_world_m': [center[0]+.16, center[1]-.62, .35+shift[2]],
             'sigma_m': [1.20, .68, .45], 'peak_per_m': peak*.46},
            {'center_world_m': [center[0]-.48, center[1]+.10, center[2]+.18],
             'sigma_m': [.52, .65, .40], 'peak_per_m': peak*.82},
            {'center_world_m': [center[0]+.56, center[1]-.28, center[2]-.12],
             'sigma_m': [.67, .54, .37], 'peak_per_m': peak*.72},
        ],
        'combination': 'MAXIMUM_NOT_SUM',
        'noise_scale_per_m': .85, 'noise_w': 12.5+elapsed*.08,
        'noise_fine_scale_per_m': 3.1,
        'noise_drift_world_m': [.20*elapsed, -.05*elapsed, .16*elapsed],
        'noise_density_range': [.10, 1.55],
        'coarse_noise_weight': .80, 'fine_noise_weight': .20,
        'morphology': 'Advected irregular density inside four soft world-depth eddies',
        'height_full_clear_m': [1.10+shift[2], 2.00+shift[2]],
        'scatter_light_world_m': [1.0+shift[0], -1.95+shift[1], 3.40+shift[2]],
        'scatter_target_world_m': [2.15+shift[0], -.95+shift[1], .85+shift[2]],
        'scatter_light_watts': 120., 'scatter_light_size_m': [4., 4.],
    }
    if float(frame) > TRANSPORT_START_FRAME:
        phase = _smooth(float(frame), TRANSPORT_START_FRAME, TRANSPORT_END_FRAME)
        age = (float(frame)-TRANSPORT_START_FRAME)/24.
        rightward = TRANSPORT_RIGHT_M*phase
        # One coherent world transport, with modest buoyancy differences
        # among finite haze cohorts. These positions are independent of the
        # camera, future actor drawing and screen-space mask geometry.
        for lobe, rise in zip(state['lobes'], (.22, .25, .25, .32)):
            lobe['center_world_m'][0] += rightward
            lobe['center_world_m'][2] += rise*phase
        primary, low_trailing, upper_trailing, leading = state['lobes']
        # A spreading cohort cannot gain optical mass merely because its
        # Gaussian radius grows. Each underlying lobe's integral decreases;
        # the MAX-combined, height-bounded medium is not claimed conservative.
        primary['peak_per_m'] = (ANCHOR_PEAK_PER_M*
            ANCHOR_SIGMA_PRODUCT_M3/math.prod(primary['sigma_m'])*math.exp(-.12*age))
        low_trailing['peak_per_m'] = ANCHOR_PEAK_PER_M*.46*math.exp(-1.50*age)
        upper_trailing['peak_per_m'] = ANCHOR_PEAK_PER_M*.82*math.exp(-.85*age)
        leading['peak_per_m'] = ANCHOR_PEAK_PER_M*.72*math.exp(-.20*age)
        # Lift the upper feather together with the drifting plume. Keeping
        # the old fixed1.1--2.0m fade would clip rising haze near a real face.
        state['height_full_clear_m'] = [1.10+shift[2]+.20*phase,
                                         2.00+shift[2]+.35*phase]
        state['noise_drift_world_m'][0] += rightward
        state['noise_drift_world_m'][2] += .22*phase
        state['transport'] = {
            'anchor_frame': TRANSPORT_START_FRAME,
            'phase': phase, 'cohort_age_seconds': age,
            'extra_rightward_advection_m': rightward,
            'cohort_rise_m': [rise*phase for rise in (.22, .25, .25, .32)],
            'primary_dilution': 'F542 sigma-product / current sigma-product; exponential age loss',
            'no_new_smoke_cohort_after_anchor': True,
        }
        state['morphology'] = 'Rightward buoyant transport of four age-fading world-depth haze cohorts'
    return state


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
    advect = nodes.new('ShaderNodeVectorMath')
    advect.operation = 'SUBTRACT'
    links.new(position.outputs['Position'], advect.inputs[0])
    advect.inputs[1].default_value = state['noise_drift_world_m']
    links.new(advect.outputs['Vector'], noise.inputs['Vector'])
    fine = nodes.new('ShaderNodeTexNoise')
    fine.noise_dimensions = '4D'
    fine.inputs['Scale'].default_value = state['noise_fine_scale_per_m']
    fine.inputs['Detail'].default_value = 2.
    fine.inputs['Roughness'].default_value = .6
    fine.inputs['W'].default_value = state['noise_w']+4.73
    links.new(advect.outputs['Vector'], fine.inputs['Vector'])
    coarse_weighted = _math(nodes, links, 'MULTIPLY', noise.outputs['Fac'], state['coarse_noise_weight'])
    fine_weighted = _math(nodes, links, 'MULTIPLY', fine.outputs['Fac'], state['fine_noise_weight'])
    mixed = _math(nodes, links, 'ADD', coarse_weighted, fine_weighted)
    factor = _range(nodes, links, mixed, .30, .70, *state['noise_density_range'])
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
        'status': 'R12B_CANDIDATE_PENDING_GITHUB_534_546_558_AND_CONTINUOUS_QA',
        'reference_frames': [534, 542, 546, 550, 554, 558],
        'state': state, 'medium_object': medium.name, 'retired_legacy_puffs': retired_ids,
        'scatter_only_light': light.name, 'medium_color_linear': list(COLOR),
        'emission_strength': 0., 'volume_bounces_before_after': [settings['volume_bounces'], scene.cycles.volume_bounces],
        'preserved_existing_object_count': len(preserved),
        'camera_render_settings_unchanged_except_explicit_volume_bounce': True,
        'actor_depth': 'World medium lies both before and across the future actor; it is not a backdrop behind the body.',
        'post560_dust_flash_and_debris_unchanged': True,
        'source_pixels_used': False, 'simulation_state_required': False,
        'construction_inference': 'F534--542 preserved; after F542 four existing Gaussian haze cohorts advect right/up and dilute with age, with coherent advected multiscale variation in one true volume. Separate volume-only illumination retained. Morphology is a candidate, not recovered author settings.',
        'visual_pass': False, 'motion_pass': False,
    }
