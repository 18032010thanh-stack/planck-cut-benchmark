"""A slower, monotone S24 dust decay after the observed impact.

The native V576/W592/W606 images clear the background before the source.
Only the density coefficient of the existing world medium changes. Its
spatial envelope, colour, noise, scatter light, actor clearance, short flash
and vignette retain their current construction. This is an authored physical
inference, not a recovered fluid simulation or a source-image overlay.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
from pathlib import Path

VERSION = 'V01_S24_MONOTONE_DUST_TAIL_R15_CANDIDATE'
DECLARATION = 's24_dust_tail_r15_json'
DENSITY_KEYS = ((572., .175), (580., .145), (588., .110),
                (598., .078), (606., .060), (622., .038))
BASELINE_KEYS = ((572., .175), (580., .120), (588., .075),
                 (598., .045), (606., .037), (622., .024))


def _tangents():
    intervals = [b[0] - a[0] for a, b in zip(DENSITY_KEYS, DENSITY_KEYS[1:])]
    slopes = [(b[1] - a[1]) / h for a, b, h in
              zip(DENSITY_KEYS, DENSITY_KEYS[1:], intervals)]
    # Match the retained F568..572 incoming slope. Harmonic interior slopes
    # keep each interval monotone; no overshoot or temporal density reset.
    result = [-.005]
    for i in range(1, len(DENSITY_KEYS) - 1):
        before, after = slopes[i - 1], slopes[i]
        w1, w2 = 2 * intervals[i] + intervals[i - 1], intervals[i] + 2 * intervals[i - 1]
        result.append((w1 + w2) / (w1 / before + w2 / after))
    result.append(slopes[-1])
    return tuple(result)


DENSITY_TANGENTS = _tangents()


def density_at(frame):
    """C1, shape-preserving density at an absolute zero-based source frame."""
    frame = float(frame)
    if not math.isfinite(frame) or not DENSITY_KEYS[0][0] <= frame <= DENSITY_KEYS[-1][0]:
        raise ValueError('Dust-tail evaluator requires a finite source frame572..622')
    for i, (a, b) in enumerate(zip(DENSITY_KEYS, DENSITY_KEYS[1:])):
        if a[0] <= frame <= b[0]:
            h = b[0] - a[0]
            t = (frame - a[0]) / h
            return ((2*t**3 - 3*t*t + 1)*a[1]
                    + (t**3 - 2*t*t + t)*h*DENSITY_TANGENTS[i]
                    + (-2*t**3 + 3*t*t)*b[1]
                    + (t**3 - t*t)*h*DENSITY_TANGENTS[i + 1])
    raise RuntimeError('No dust-tail interval')


def _baseline_density(frame):
    for a, b in zip(BASELINE_KEYS, BASELINE_KEYS[1:]):
        if a[0] <= frame <= b[0]:
            t = (frame - a[0]) / (b[0] - a[0])
            return a[1] + (b[1] - a[1]) * t
    raise RuntimeError('No retained baseline interval')


def amend_state(state):
    """Change one existing medium's coefficient; no camera-space dependence."""
    frame = float(state['frame'])
    if not math.isfinite(frame):
        raise ValueError('Dust frame must be finite')
    if not 572. <= frame <= 622.:
        return state
    if 'late_dust_tail_r15' in state:
        raise RuntimeError('Late dust-tail correction may be applied once')
    before = float(state['density_coefficient'])
    if abs(before - _baseline_density(frame)) > 1e-12:
        raise RuntimeError('Late dust tail no longer matches the observed native baseline')
    result = copy.deepcopy(state)
    result['density_coefficient'] = density_at(frame)
    result['late_dust_tail_r15'] = {
        'schema': VERSION, 'frame': frame, 'baseline_density_coefficient': before,
        'density_coefficient': result['density_coefficient'],
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'density_keys': [list(v) for v in DENSITY_KEYS],
        'interpolation': 'C1 monotone cubic Hermite; preserved incoming slope at572',
        'spatial_envelope_colour_noise_light_and_actor_clearance_unchanged': True,
        'absolute_frame_independent': True, 'source_pixels_used': False,
        'construction_inference': 'Slower settling tail of the one retained world dust medium',
        'native_visual_pass': False, 'motion_pass': False,
    }
    return result


def record_medium_witness(obj, state):
    """Save the actual native graph fingerprint with its retained state."""
    if not state.get('late_dust_tail_r15'):
        return None
    from .tire_surface_r15 import material_signature
    if obj.get(DECLARATION) or len(obj.material_slots) != 1:
        raise RuntimeError('Dust witness expects one new consolidated medium')
    material = obj.material_slots[0].material
    receipt = {
        'schema': VERSION, 'object': obj.name, 'material': material.name,
        'density_coefficient': float(state['density_coefficient']),
        'state_sha256': hashlib.sha256(json.dumps(state, sort_keys=True,
            separators=(',', ':'), allow_nan=False).encode()).hexdigest(),
        'material_signature': material_signature(material),
        'bounds_world_m': state['bounds_world_m'],
    }
    obj[DECLARATION] = json.dumps(receipt, sort_keys=True, allow_nan=False)
    return receipt


def verify_scene(scene, required=False):
    """Check saved/reopened native medium inputs without re-authoring them."""
    from .tire_surface_r15 import material_signature
    objects = [obj for obj in scene.objects if obj.get(DECLARATION)]
    if required and len(objects) != 1:
        raise RuntimeError('Expected one S24 dust-tail medium')
    if len(objects) > 1:
        raise RuntimeError('Overlapping S24 dust-tail medium detected')
    result = []
    for obj in objects:
        witness = json.loads(obj[DECLARATION])
        if len(obj.material_slots) != 1:
            raise RuntimeError('Dust-tail material ownership changed')
        mat = obj.material_slots[0].material
        if (mat.name != witness['material'] or
                material_signature(mat) != witness['material_signature'] or
                float(obj['density_coefficient']) != witness['density_coefficient']):
            raise RuntimeError('Native dust-tail graph changed after construction/save')
        result.append(witness)
    return {'schema': VERSION, 'checked_objects': result,
            'native_visual_pass': False, 'motion_pass': False}
