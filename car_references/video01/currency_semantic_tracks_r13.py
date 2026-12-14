"""Two existing paper IDs follow independently observed source-note semantics.

The old38-track construction propagates hero corrections into random children.
Its lower diagonal note has already left F393, creating an unsupported gap
under SOLD. This stage runs after all old parent/child and pair generation:
only IDs9/10 change. Their supporting children remain byte-for-byte unchanged.

Pose, a complete constant-aspect native paper profile and one fixed depth per
note are the only authored variables. Original scans/UV, common studio key,
opacity, held-pose cadence, SOLD and the independent FX camera are preserved.
No source raster, screen warp, per-note material gain or local render is used.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

DATA_PATH = Path(__file__).with_name('data')/'currency_semantic_r13.json'
DATA_SHA256 = 'dcef289246e0dda641e3297ee8a9b2132e655d48e8f37ceaf598eab6512bcbe4'
_bytes = DATA_PATH.read_bytes()
if hashlib.sha256(_bytes).hexdigest() != DATA_SHA256:
    raise RuntimeError('Currency semantic track data differs from the reviewed candidate')
DATA = json.loads(_bytes)
SELECTED_IDS = (9, 10)
VERSION = DATA['schema']
if (DATA['selected_ids'] != list(SELECTED_IDS) or DATA['configured_count'] != 38
        or abs(DATA['aspect_ratio']-6.14/2.61) > 1e-12
        or DATA['profile'] != 'flat' or DATA['curl'] != .1
        or DATA['curl_phase'] != 0. or DATA['twist'] != 0.):
    raise RuntimeError('Currency semantic candidate changed its two IDs or metric profile')


def _packed(rows):
    return json.dumps(rows, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def _sample(note, frame):
    keys = note['keys']
    if frame <= keys[0]['frame']:
        a = b = keys[0]
        t = 0.
    else:
        a = b = keys[-1]
        t = 0.
        for left, right in zip(keys, keys[1:]):
            if frame <= right['frame']:
                a, b = left, right
                t = (frame-a['frame'])/(b['frame']-a['frame'])
                break
    scalar = {k: a[k]+(b[k]-a[k])*t for k in ('u', 'v', 'width')}
    scalar['rotation'] = tuple(x+(y-x)*t for x, y in zip(a['rotation'], b['rotation']))
    return scalar


def override_tracks(poses):
    """Apply after currency_hero_wave.override_tracks, never in parent rows."""
    if not poses:
        return poses
    if sorted(p['id'] for p in poses) != list(range(38)):
        raise RuntimeError('Semantic currency stage expects the existing38 complete note identities')
    held_frames = {p['pose_frame'] for p in poses}
    if len(held_frames) != 1 or not 383 <= next(iter(held_frames)) <= 399:
        raise RuntimeError('Semantic notes must share the original active/held-pose clock')
    frame = next(iter(held_frames))
    if isinstance(frame, bool) or not math.isfinite(frame) or int(frame) != frame:
        raise RuntimeError('Semantic paper pose frame must be an absolute integer')
    original_other = [p for p in poses if p['id'] not in SELECTED_IDS]
    before = _packed(original_other)
    result = []
    for original in poses:
        if original['id'] not in SELECTED_IDS:
            result.append(original)
            continue
        note = DATA['notes'][str(original['id'])]
        if (original['name'] != note['name'] or original['parent_track'] != note['parent_track']
                or abs(original['distance']-note['input_distance']) > 1e-12
                or original['paper_profile'] != note['input_paper_profile']):
            raise RuntimeError('Semantic note input no longer has its reviewed legacy identity/depth/profile')
        current = dict(original)
        current.update(_sample(note, frame))
        current.update(distance=note['distance'], paper_profile=DATA['profile'],
                       curl=DATA['curl'], curl_phase=DATA['curl_phase'], twist=DATA['twist'])
        for key in ('id', 'name', 'parent_track', 'opacity', 'pose_frame', 'status'):
            if current[key] != original[key]:
                raise RuntimeError('Semantic currency stage changed identity, opacity or pose cadence')
        if not all(math.isfinite(v) for v in (current['u'], current['v'], current['width'],
                                             current['distance'], *current['rotation'])):
            raise RuntimeError('Nonfinite semantic paper placement')
        result.append(current)
    after = _packed([p for p in result if p['id'] not in SELECTED_IDS])
    if after != before:
        raise RuntimeError('Semantic currency stage modified a protected note or support child')
    next(p for p in result if p['id'] == 9)['semantic_tracks_r13'] = {
        'schema': VERSION, 'data_sha256': DATA_SHA256,
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'selected_ids': list(SELECTED_IDS), 'protected_other_count': 36,
        'protected_other36_pose_sha256': hashlib.sha256(before).hexdigest(),
        'protected_other36_pose_exact': True,
        'parent_support_generation_already_complete': True,
        'prior_pair_ids2_16_exact': True,
        'prior_pair_guard_scope': 'Earlier pair stage only; this subsequent stage intentionally changes9/10',
        'source_identity': 'C strong390/392/393 and held394; E partial392/393; other intervals include authored inference',
        'metric_profile': 'Complete existing native flat rectangle, arc1, short side1/aspect, curl.1, no twist/UV transform',
        'depths_m': {str(k): DATA['notes'][str(k)]['distance'] for k in SELECTED_IDS},
        'scale_depth_inferred': True, 'physical_size_preserved': False,
        'scale_convention': 'long_arc_m=(gate_right-gate_left)*distance*width*inherited_optical_factor; short=long/aspect',
        'per_note_material_gain': False, 'SOLD_opacity_camera_studio_scans_unchanged': True,
        'status': DATA['status'], 'visual_pass': False, 'motion_pass': False,
        'limits': DATA['notes_on_inference']}
    return result
