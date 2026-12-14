"""Source-observed bright left note, replacing one unsupported late spike.

Existing slot13 gets a new late path; legacy32 gets a ray-preserving depth order.  A complete constant-size rectangular
paper uses the existing topology, UV, scanned material, studio and optical
camera.  Three exposed corners constrain393/395/399; a visible left edge rejects
the other geometric branch. 396/398 retain interpolated orientation and use
their two visible upper corners. Hidden corners remain inference.

This is a component candidate. It neither recovers the source particle IDs nor
accepts the other36 notes, their occlusions, the whole layout or the motion.
There is no Blender import and no source raster in this module/data.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import struct


DATA_PATH = Path(__file__).with_name('data') / 'currency_left_bright_r16.json'
DATA_SHA256 = '21257f38c32f5d6a469c0e08f7d0c988ddcb8ec828166c9b38dda3bf19e5ef8b'
_raw = DATA_PATH.read_bytes()
if hashlib.sha256(_raw).hexdigest() != DATA_SHA256:
    raise RuntimeError('Bright-left currency data changed after source review')
DATA = json.loads(_raw)
SELECTED_ID = 13
SUPPORT_ID = 32
SUPPORT_SIMILARITY = 1.748064
CHANGED_IDS = (SELECTED_ID, SUPPORT_ID)
LONG_ARC_M = .155956
SHORT_EDGE_M = .066294
HOLDS = {394:393, 397:396, 400:399}
PROFILE = {'paper_profile':'flat', 'curl':0., 'curl_phase':0., 'twist':0.}
if (DATA['selected_id'] != SELECTED_ID or DATA['configured_count'] != 38
        or DATA['active_absolute_frames'] != [393, 400]
        or DATA['long_arc_m'] != LONG_ARC_M
        or DATA['short_edge_m'] != SHORT_EDGE_M or DATA['profile'] != PROFILE
        or DATA['depth_order_support_id'] != SUPPORT_ID
        or DATA['depth_order_similarity'] != SUPPORT_SIMILARITY):
    raise RuntimeError('Bright-left paper identity/geometry contract changed')


def _packed(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      allow_nan=False).encode()


def _frame(value):
    if isinstance(value, bool) or not math.isfinite(value) or int(value) != value:
        raise ValueError('Bright-left paper requires an absolute integer frame')
    return int(value)


def _sample(pose_frame):
    # Every source pose in this small interval has a measured/declared key.
    matches = [row for row in DATA['keys'] if row['frame'] == pose_frame]
    if len(matches) != 1:
        raise RuntimeError('Bright-left source exposure has no declared pose')
    row = matches[0]
    return {key:row[key] for key in ('u', 'v', 'width', 'rotation')}


def override_tracks(poses, frame):
    """Run after R15. Protect all other producer records byte for byte."""
    frame = _frame(frame)
    if not poses or not 393 <= frame <= 400:
        return poses
    if sorted(p['id'] for p in poses) != list(range(38)):
        raise RuntimeError('Bright-left stage requires the existing38-note roster')
    original = next(p for p in poses if p['id'] == SELECTED_ID)
    if hashlib.sha256(_packed(original)).hexdigest() != DATA['incoming_selected_pose_sha256'][str(frame)]:
        raise RuntimeError('Bright-left stage received a changed/already refined selected pose')
    pose_frame = HOLDS.get(frame, frame)
    if original['pose_frame'] != pose_frame or original['name'] != DATA['incoming_name']:
        raise RuntimeError('Bright-left stage received a different identity/exposure')
    support = next(p for p in poses if p['id'] == SUPPORT_ID)
    if hashlib.sha256(_packed(support)).hexdigest() != DATA['incoming_support_pose_sha256'][str(frame)]:
        raise RuntimeError('Bright-left stage received a changed/already refined support32')
    protected = _packed([p for p in poses if p['id'] not in CHANGED_IDS])
    current = dict(original)
    current.update(_sample(pose_frame))
    current.update(PROFILE)
    current.update(distance=LONG_ARC_M / (.84375 * current['width']),
                   left_bright_native_long_arc_m=LONG_ARC_M,
                   left_bright_r16_data_sha256=DATA_SHA256,
                   left_bright_absolute_frame=frame)
    for key in ('id', 'name', 'parent_track', 'opacity', 'pose_frame', 'status'):
        if current[key] != original[key]:
            raise RuntimeError('Bright-left stage changed identity, cadence or opacity')
    if not all(math.isfinite(x) for x in (current['u'], current['v'],
                current['width'], current['distance'], *current['rotation'])):
        raise RuntimeError('Nonfinite bright-left paper placement')
    current['left_bright_r16'] = {
        'schema':DATA['schema'], 'data_sha256':DATA_SHA256,
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'selected_id':SELECTED_ID, 'changed_absolute_frames':[393, 400],
        'held_pose_frame':pose_frame, 'metric_long_arc_m':LONG_ARC_M,
        'metric_short_edge_m':SHORT_EDGE_M,
        'geometry':'Complete existing24-section rectangular sheet; fixed metric and UV',
        'protected_other36_producer_poses_exact':True,
        'depth_order_support_id':SUPPORT_ID,
        'depth_order_support_similarity':SUPPORT_SIMILARITY,
        'support32_projection_uv_normal_cadence_preserved':True,
        'support32_metric_status':'Legacy nonmetric sheet; one fixed camera-ray similarity',
        'native_depth_order_verified':False,
        'other36_pose_sha256':hashlib.sha256(protected).hexdigest(),
        'accepted_ids3_4_11_unchanged':True,
        'earlier_producer_receipt_scope':'Earlier stages only; this later stage changes13',
        'source_particle_identity_recovered':False,
        'source_raster_in_production':False,
        'inference':DATA['inference'], 'status':DATA['status'],
        'visual_pass':False, 'motion_pass':False, 'whole_layout_pass':False}
    support_new = dict(support)
    support_new['distance'] = support['distance'] * SUPPORT_SIMILARITY
    result = [current if p['id'] == SELECTED_ID else
              support_new if p['id'] == SUPPORT_ID else p for p in poses]
    if _packed([p for p in result if p['id'] not in CHANGED_IDS]) != protected:
        raise RuntimeError('Bright-left stage changed a protected other note')
    return result


def native_metric_placement(pose, gate):
    """Use actual native gate and explicit RNA rounding without wider guards."""
    frame = _frame(pose.get('left_bright_absolute_frame', 0))
    if (pose.get('id') != SELECTED_ID
            or pose.get('left_bright_r16_data_sha256') != DATA_SHA256
            or pose.get('left_bright_native_long_arc_m') != LONG_ARC_M
            or not 393 <= frame <= 400):
        raise RuntimeError('Unrecognized bright-left metric placement')
    if any(pose.get(key) != value for key, value in PROFILE.items()):
        raise RuntimeError('Bright-left intrinsic geometry changed after evaluation')
    expected = _sample(HOLDS.get(frame, frame))
    if any(_packed(pose.get(key)) != _packed(value) for key, value in expected.items()):
        raise RuntimeError('Bright-left pose changed after source evaluation')
    if (len(gate) != 4 or not all(math.isfinite(x) for x in gate)
            or gate[1] <= gate[0] or gate[3] <= gate[2]
            or not math.isfinite(pose['width']) or pose['width'] <= 0):
        raise RuntimeError('Invalid bright-left native gate or width')
    left, right, bottom, top = gate
    distance = LONG_ARC_M / ((right-left) * pose['width'])
    values = ((left+pose['u']*(right-left))*distance,
              (top-pose['v']*(top-bottom))*distance, -distance)
    location = tuple(struct.unpack('<f', struct.pack('<f', value))[0]
                     for value in values)
    if not all(math.isfinite(x) for x in location) or -location[2] <= .05:
        raise RuntimeError('Bright-left paper is nonfinite/inside the near guard')
    return LONG_ARC_M, location
