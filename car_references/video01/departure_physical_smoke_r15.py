"""Inactive R15 clock-aware world smoke field; no native or ordinary hook.

The R12 finite-eddy recipe is retained in physical SI units. Birth locations
follow actual widened tire-contact paths, ages use the common clock, and
world noise/advection use physical seconds. No gain/cadence/lifetime tuning.
Inferred latent S23 pre-roll is explicit; no S22 continuity is claimed.
"""
from functools import lru_cache
from pathlib import Path
import copy
import hashlib
import json
import math
import time

from . import departure_physical_clock_r15 as CLOCK
from . import departure_smoke_eddies as RECIPE
from . import departure_smoke_vdb as FIELD

VERSION = 'V01_R15_PHYSICAL_CLOCK_FINITE_EDDIES_CANDIDATE_01'
RECIPE_SHA256 = 'a08355fb9c6d14ea1f85acfede5c96531bc0bd0d0c47f5ab1533d7b843ab3afb'
FIELD_SHA256 = '04a43e263f5b4a3280e7c352cdad96e5b2391b3c21823bea9929aad561a99a8b'
SCHEDULE = {
    'policy': 'Same authored release sampler coordinates/IDs; physical birth times use the common 2.5 clock',
    'post500_interval_sampler_units': 1.65, 'right_lane_phase_sampler_units': .55,
    'maximum_post500_events_per_lane': 24, 'causal_speed_window_sampler_units': .75,
    'latent_seed_physical_time_seconds': CLOCK.HISTORY_START,
    'seed_is_inferred': True, 'density_gain': 3.2, 'lifetime_physical_seconds': 2.2,
    'maturity_physical_seconds': .4, 'physical_wind_xy_m_s': [.13, -.035],
    'camera_masks_or_source_pixels': False,
}
RECIPE_CONTRACT_SHA256 = CLOCK._digest({'schedule': SCHEDULE, 'eddy_source': RECIPE_SHA256,
                                      'field_source': FIELD_SHA256, 'clock': CLOCK.CLOCK_SHA256,
                                      'contact': CLOCK.CONTACT_SHA256})


@lru_cache(maxsize=1)
def _guard_recipe():
    for module, expected in ((RECIPE, RECIPE_SHA256), (FIELD, FIELD_SHA256)):
        if hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest() != expected:
            raise RuntimeError('Frozen physical smoke base recipe changed')
    CLOCK._foundation()
    return True


def _release_events(frame, include_preroll):
    current = CLOCK.physical_time(frame)
    events = []
    for lane, wheel in enumerate(('rear_left', 'rear_right')):
        births = [(0, CLOCK.HISTORY_START)] + [
            (i+1, CLOCK.FACTOR * (.55*lane + i*1.65) / CLOCK.FPS)
            for i in range(24) if 500 + .55*lane + i*1.65 <= frame]
        for release_id, birth in births:
            if release_id == 0 and not include_preroll:
                continue
            previous = max(CLOCK.HISTORY_START if include_preroll else 0.,
                           birth - CLOCK.FACTOR*.75/CLOCK.FPS)
            contact = CLOCK.rear_contact_at_time(birth, wheel)
            prior = CLOCK.rear_contact_at_time(previous, wheel)
            delta = [a-b for a, b in zip(contact['world_m'], prior['world_m'])]
            distance = math.hypot(*delta[:2])
            dt = birth-previous
            speed = min(38., distance/dt) if dt > 0 and distance > 1e-6 else 0.
            tangent = [delta[0]/distance, delta[1]/distance] if dt > 0 and distance > 1e-6 else [0., -1.]
            events.append({'id': f'tire_{lane}_release_{release_id:02d}', 'lane': lane,
                'release_id': release_id, 'wheel': wheel, 'birth_physical_seconds': birth,
                'birth_sampler_coordinate': CLOCK.history_coordinate(birth),
                'birth_is_inferred_latent_S23': birth < 0,
                'birth_world_m': list(contact['world_m']), 'tangent_xy': tangent,
                'birth_speed_m_per_s': speed, 'velocity_sample_physical_seconds': [previous, birth],
                'clock_contract_sha256': CLOCK.CLOCK_SHA256,
                'contact_contract_sha256': CLOCK.CONTACT_SHA256,
                'age_physical_seconds': current-birth})
    return events


def _eddy_from_event(event):
    """Unchanged R12 scalar recipe, evaluated with physical age/speed."""
    age = event['age_physical_seconds']
    if age < 0:
        raise RuntimeError('Physical smoke event is born in the future')
    if age >= 2.2:
        return None
    index, lane = event['release_id'], event['lane']
    variation = RECIPE._scalar_random(index, lane, 10723)
    phase = math.tau * RECIPE._scalar_random(index, lane, 64891)
    growth, speed = math.sqrt(age), event['birth_speed_m_per_s']
    tangent = event['tangent_xy']
    lateral = [-tangent[1], tangent[0]]
    outward = 1. if lane == 0 else -1.
    along = .24 + .42*growth + .028*speed
    across = (.25 + .78*growth)*(.84 + .24*variation)
    vertical = (.18 + .30*growth)*(.90 + .12*variation)
    curl = math.sin(phase + age*2.1)
    drift = (.12 + .24*variation)*age
    origin = event['birth_world_m']
    center = [origin[i] + outward*lateral[i]*drift - .06*tangent[i]*age + [.13, -.035][i]*age for i in range(2)]
    center.append(origin[2] + .12 + .14*growth + .045*curl*min(age/.2, 1.))
    amplitude = float(RECIPE.smooth(age/.075))*float(RECIPE.smooth((2.2-age)/.7))
    amplitude *= (.83 + .17*variation)/(1. + .22*age)
    undiluted = amplitude
    volume = along*across*vertical
    reference_volume, dilution = volume, 1.
    if age > .4:
        mature = math.sqrt(.4)
        reference_volume = ((.24 + .42*mature + .028*speed)*
            ((.25 + .78*mature)*(.84 + .24*variation))*
            ((.18 + .30*mature)*(.90 + .12*variation)))
        dilution = reference_volume/volume
        amplitude *= dilution
    return {'id': event['id'], 'lane': lane, 'birth_sampler_coordinate': event['birth_sampler_coordinate'],
            'birth_physical_seconds': event['birth_physical_seconds'], 'age_seconds': age,
            'clock_contract_sha256': CLOCK.CLOCK_SHA256,
            'birth_world_m': list(origin), 'center_world_m': center,
            'tangent_xy': list(tangent), 'lateral_xy': lateral, 'radii_m': [along, across, vertical],
            'amplitude': amplitude, 'phase': phase, 'birth_speed_m_per_s': speed,
            'birth_velocity_sample_physical_seconds': list(event['velocity_sample_physical_seconds']),
            'undiluted_age_seconds': .4, 'undiluted_amplitude': undiluted,
            'volume_dilution_factor': dilution, 'support_volume_product_m3': volume,
            'reference_volume_product_m3': reference_volume, 'optical_mass_proxy_m3': amplitude*volume}


def history_identity(state):
    keys = ('frame_zero_based', 'physical_time_seconds', 'clock_contract_sha256',
            'contact_contract_sha256', 'source_pose_sha256', 'recipe_contract_sha256',
            'include_inferred_latent_preroll', 'events')
    return CLOCK._digest({key: state[key] for key in keys})


def history_state(frame, include_inferred_preroll=True):
    _guard_recipe()
    tau = CLOCK.physical_time(frame)
    if not isinstance(include_inferred_preroll, bool):
        raise ValueError('History mode must be explicitly boolean')
    state = {'schema': VERSION, 'frame_zero_based': float(frame), 'physical_time_seconds': tau,
             'clock_contract_sha256': CLOCK.CLOCK_SHA256, 'contact_contract_sha256': CLOCK.CONTACT_SHA256,
             'source_pose_sha256': CLOCK.FIT.CANDIDATE_SHA256,
             'recipe_contract_sha256': RECIPE_CONTRACT_SHA256,
             'include_inferred_latent_preroll': include_inferred_preroll,
             'events': _release_events(float(frame), include_inferred_preroll),
             'inferred_history_description': '0.55 physical seconds of C2 S23 launch from rest, common clock for hero/camera/traffic; not observed S22 frame history',
             'S22_continuity_proven': False, 'source_editor_clock_recovered': False,
             'native_widened_contact_and_road_validation_pending': True,
             'native_pass': False, 'motion_pass': False, 'visual_pass': False}
    state['history_sha256'] = history_identity(state)
    return state


def validate_history(state):
    _guard_recipe()
    if (state.get('schema') != VERSION or state.get('clock_contract_sha256') != CLOCK.CLOCK_SHA256
        or state.get('contact_contract_sha256') != CLOCK.CONTACT_SHA256
        or state.get('recipe_contract_sha256') != RECIPE_CONTRACT_SHA256
        or state.get('source_pose_sha256') != CLOCK.FIT.CANDIDATE_SHA256):
        raise RuntimeError('Physical smoke history has mixed clock/contact/pose/recipe provenance')
    if state.get('physical_time_seconds') != CLOCK.physical_time(state['frame_zero_based']):
        raise RuntimeError('Physical smoke current time disagrees with output-frame clock')
    expected = _release_events(state['frame_zero_based'], state['include_inferred_latent_preroll'])
    if CLOCK._digest(expected) != CLOCK._digest(state['events']) or state.get('history_sha256') != history_identity(state):
        raise RuntimeError('Physical smoke birth/age/origin/velocity history changed')
    return True


def field_state_from_history(history):
    import numpy as np
    validate_history(history)
    state = copy.deepcopy(history)
    state['eddies'] = [eddy for event in state['events'] if (eddy := _eddy_from_event(event)) is not None]
    if not state['eddies']:
        raise RuntimeError('Physical smoke field has no retained events')
    low, high = RECIPE.bounded_support(state, FIELD.VOXEL_SIZE_M)
    origin = np.floor(low/FIELD.VOXEL_SIZE_M)*FIELD.VOXEL_SIZE_M
    shape = np.ceil((high-origin)/FIELD.VOXEL_SIZE_M).astype(int)+1
    if np.prod(shape) > FIELD.MAX_DENSE_VOXELS:
        raise RuntimeError('Physical smoke exceeded unchanged bounded VDB memory guard')
    state.update(voxel_size_m=FIELD.VOXEL_SIZE_M, grid_origin_world_m=origin.tolist(),
                 grid_last_sample_world_m=(origin+(shape-1)*FIELD.VOXEL_SIZE_M).tolist(),
                 shape_xyz=shape.tolist(), density_gain=FIELD.DENSITY_GAIN,
                 recipe_parameters_changed=False, emission_schedule_policy=copy.deepcopy(SCHEDULE))
    state['eddy_sha256'] = CLOCK._digest(state['eddies'])
    return state


def _validate_field(state):
    import numpy as np
    validate_history(state)
    expected = [e for event in state['events'] if (e := _eddy_from_event(event)) is not None]
    if CLOCK._digest(expected) != state.get('eddy_sha256') or CLOCK._digest(state['eddies']) != state.get('eddy_sha256'):
        raise RuntimeError('Physical smoke eddy geometry/age changed after history binding')
    if state['voxel_size_m'] != FIELD.VOXEL_SIZE_M or state['density_gain'] != FIELD.DENSITY_GAIN:
        raise RuntimeError('Physical smoke may not silently change resolution or density gain')
    low, high = RECIPE.bounded_support({'eddies': expected}, FIELD.VOXEL_SIZE_M)
    origin = np.floor(low/FIELD.VOXEL_SIZE_M)*FIELD.VOXEL_SIZE_M
    shape = np.ceil((high-origin)/FIELD.VOXEL_SIZE_M).astype(int)+1
    last = origin+(shape-1)*FIELD.VOXEL_SIZE_M
    if (state['grid_origin_world_m'] != origin.tolist() or state['shape_xyz'] != shape.tolist()
        or state['grid_last_sample_world_m'] != last.tolist() or np.prod(shape) > FIELD.MAX_DENSE_VOXELS):
        raise RuntimeError('Physical smoke grid no longer encloses its actual eddy support')


def _modulation(x, y, z, state):
    elapsed = state['physical_time_seconds']
    x, y, z = x-.13*elapsed, y+.035*elapsed, z-.07*elapsed
    mix = .76*FIELD._value_noise(x, y, z, 1.15, 10723) + .24*FIELD._value_noise(x, y, z, 3.8, 64891)
    return RECIPE.smooth((mix-.36)/.32)


def density_at_points(points, state):
    import numpy as np
    _validate_field(state)
    p = np.asarray(points, dtype=float)
    support = RECIPE.support_at_points(p, state['eddies'])
    ground = RECIPE.smooth((p[..., 2]-.006)/.054)
    result = support*ground*_modulation(p[..., 0], p[..., 1], p[..., 2], state)*FIELD.DENSITY_GAIN
    lo, hi = np.asarray(state['grid_origin_world_m']), np.asarray(state['grid_last_sample_world_m'])
    return np.where(np.all((p >= lo) & (p <= hi), axis=-1), result, 0.)


def bake_density(state):
    """Real numeric physical-clock density bake, no Blender or render call."""
    import numpy as np
    _validate_field(state)
    started = time.perf_counter()
    shape = tuple(state['shape_xyz'])
    if np.prod(shape) > FIELD.MAX_DENSE_VOXELS:
        raise RuntimeError('Physical smoke dense voxel budget changed')
    origin = np.asarray(state['grid_origin_world_m'])
    voxel = FIELD.VOXEL_SIZE_M
    support = np.zeros(shape, dtype=np.float32)
    for eddy in state['eddies']:
        if eddy['amplitude'] <= 0:
            continue
        low, high = RECIPE.bounded_support({'eddies': [eddy]}, voxel)
        first = np.maximum(0, np.floor((low-origin)/voxel).astype(int))
        last = np.minimum(shape, np.ceil((high-origin)/voxel).astype(int)+1)
        if np.any(last <= first):
            continue
        axes = [origin[i] + np.arange(first[i], last[i])*voxel for i in range(3)]
        p = np.stack(np.meshgrid(*axes, indexing='ij'), axis=-1)
        values = RECIPE.support_at_points(p, [eddy]).astype(np.float32)
        slices = tuple(slice(int(a), int(b)) for a, b in zip(first, last))
        np.maximum(support[slices], values, out=support[slices])
    active = np.nonzero(support > 0.)
    p = [origin[i] + active[i]*voxel for i in range(3)]
    values = support[active].astype(float)*FIELD.DENSITY_GAIN
    values *= RECIPE.smooth((p[2]-.006)/.054)*_modulation(*p, state)
    values[values < FIELD.CLEAR_DENSITY_BELOW] = 0.
    density = np.zeros(shape, dtype=np.float32)
    density[active] = values.astype(np.float32)
    if not np.isfinite(density).all() or not np.any(density > 0):
        raise RuntimeError('Physical smoke bake is empty or non-finite')
    proof = {'schema': VERSION, 'frame_zero_based': state['frame_zero_based'],
             'physical_time_seconds': state['physical_time_seconds'],
             'clock_contract_sha256': CLOCK.CLOCK_SHA256, 'history_sha256': state['history_sha256'],
             'eddy_sha256': state['eddy_sha256'], 'field_xyz_sha256': hashlib.sha256(density.tobytes()).hexdigest(),
             'shape_xyz': list(shape), 'grid_origin_world_m': origin.tolist(), 'voxel_size_m': voxel,
             'axis_order': 'array[i,j,k] maps to VDB(i,j,k) and world XYZ',
             'density_gain': FIELD.DENSITY_GAIN, 'clear_below_per_m': FIELD.CLEAR_DENSITY_BELOW,
             'active_voxels': int((density > 0).sum()), 'dense_voxels': int(density.size),
             'peak_density_per_m': float(density.max()),
             'density_volume_integral_m2': float(density.astype(float).sum()*voxel**3),
             'retained_eddy_count': len(state['eddies']), 'bake_seconds': time.perf_counter()-started,
             'physical_history_was_computed': True, 'source_pixels_or_camera_mask_used': False,
             'no_native_VDB_or_render_executed': True, 'native_pass': False, 'visual_pass': False}
    return density, proof
