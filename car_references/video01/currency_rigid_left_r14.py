"""Two existing native paper identities, with fixed size and source-led paths.

This stage follows the retained pair and semantic stages. Only IDs4/11 change.
Their complete intrinsic units are snapshots of the existing native units at
F393. The long arc, short dimension, curl, twist, topology and UV then remain
fixed. Scale in the image comes from distance, never a per-frame mesh stretch.

The inherited optical camera and its0.5/1 similarity are retained. Compensating
that similarity before capture makes evaluated physical size and the held
F387/388 paper pose equal. The camera/basis cut at393 is explicitly inherited;
a continuous world trajectory across that cut is not recovered here.

No Blender import, reference raster, new note, material or compositor edit.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import struct


DATA_PATH = Path(__file__).with_name('data') / 'currency_rigid_left_r14.json'
DATA_SHA256 = '69cb76a763775a309a251f8293a8d4cdea8f452866ede2eee77ab1cfda678d20'
_raw = DATA_PATH.read_bytes()
if hashlib.sha256(_raw).hexdigest() != DATA_SHA256:
    raise RuntimeError('Rigid-left currency data differs from the reviewed candidate')
DATA = json.loads(_raw)
VERSION = DATA['schema']
SELECTED_IDS = (4, 11)
LONG_ARC_M = 6.14 * .0254
HOLDS = {385:384, 388:387, 391:390, 394:393, 397:396, 400:399}
INPUT_KEYS = ('id', 'name', 'parent_track', 'u', 'v', 'width', 'rotation',
              'distance', 'curl', 'curl_phase', 'twist', 'paper_profile')
if (DATA['selected_ids'] != list(SELECTED_IDS) or DATA['configured_count'] != 38
        or DATA['nominal_evaluated_long_arc_m'] != LONG_ARC_M
        or DATA['aspect_ratio'] != 6.14 / 2.61
        or DATA['geometry_phase_anchor_frame'] != 393):
    raise RuntimeError('Rigid-left currency identity/metric contract changed')


def _packed(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      allow_nan=False).encode()


def _digest(value):
    return hashlib.sha256(_packed(value)).hexdigest()


def _frame(frame):
    if isinstance(frame, bool) or int(frame) != frame or not 383 <= frame <= 400:
        raise ValueError('Rigid-left paper requires an active absolute integer frame')
    return int(frame)


def _sample(note, pose_frame):
    keys = note['keys']
    left = right = keys[-1]
    t = 0.
    if pose_frame <= keys[0]['frame']:
        left = right = keys[0]
    else:
        for a, b in zip(keys, keys[1:]):
            if pose_frame <= b['frame']:
                left, right = a, b
                t = (pose_frame-a['frame']) / (b['frame']-a['frame'])
                break
    result = {k:left[k]+(right[k]-left[k])*t for k in ('u', 'v', 'width')}
    result['rotation'] = tuple(a+(b-a)*t for a,b in zip(left['rotation'], right['rotation']))
    return result


def override_tracks(poses, frame):
    """Apply after all parent/support, pair and two-note semantic evaluation."""
    if not poses:
        return poses
    frame = _frame(frame)
    pose_frame = HOLDS.get(frame, frame)
    if (sorted(p['id'] for p in poses) != list(range(38))
            or any(p['pose_frame'] != pose_frame for p in poses)):
        raise RuntimeError('Rigid-left stage requires the existing38 identities and held clock')
    incoming = [{k:p[k] for k in INPUT_KEYS} for p in poses if p['id'] in SELECTED_IDS]
    if _digest(incoming) != DATA['incoming_pose_contract_sha256'][str(frame)]:
        raise RuntimeError('Rigid-left stage received a changed or already refined selected pose')
    before = _packed([p for p in poses if p['id'] not in SELECTED_IDS])
    from .currency_optical_layer import source_optics
    lens = float(source_optics(frame)['lens'])
    ideal_gate_width = (36. / lens) * 9. / 16.
    factor = .5 if frame <= 387 else 1.
    result = []
    for original in poses:
        if original['id'] not in SELECTED_IDS:
            result.append(original)
            continue
        note = DATA['notes'][str(original['id'])]
        current = dict(original)
        current.update(_sample(note, pose_frame))
        current.update(note['intrinsic_profile'])
        current.update(rigid_native_long_arc_m=LONG_ARC_M,
                       rigid_optical_similarity_factor=factor,
                       rigid_left_frame=frame, rigid_left_data_sha256=DATA_SHA256,
                       distance=(LONG_ARC_M/factor)/(ideal_gate_width*current['width']))
        for key in ('id', 'name', 'parent_track', 'opacity', 'pose_frame', 'status'):
            if current[key] != original[key]:
                raise RuntimeError('Rigid-left stage changed identity/opacity/cadence')
        if not all(math.isfinite(x) for x in (current['u'], current['v'], current['width'],
                                               current['distance'], *current['rotation'])):
            raise RuntimeError('Nonfinite rigid-left paper placement')
        result.append(current)
    if _packed([p for p in result if p['id'] not in SELECTED_IDS]) != before:
        raise RuntimeError('Rigid-left stage changed one of the protected36 notes')
    next(p for p in result if p['id'] == 4)['rigid_left_r14'] = {
        'schema': VERSION, 'data_sha256': DATA_SHA256,
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'selected_ids': list(SELECTED_IDS), 'protected_other_count': 36,
        'protected_other36_pose_sha256': hashlib.sha256(before).hexdigest(),
        'protected_other36_exact': True, 'retained_pair2_16_and_semantic9_10_exact': True,
        'prior_isolation_receipts_scope': 'Each earlier producer stage only',
        'constant_evaluated_long_arc_m': LONG_ARC_M,
        'intrinsic_unit_anchor_frame': 393, 'phase_locked_to_source_native_anchor': True,
        'pre_capture_similarity_compensation': factor,
        'depth_inferred_from_native_gate_and_projected_width': True,
        'native_RNA_float32_location_rounding_before_strict_guard': True,
        'source_particle_identity_and_visible_count_recovered': False,
        'SOLD_camera_white_studio_scans_unchanged': True,
        'source_raster_in_production': False,
        'status': DATA['status'], 'visual_pass': False, 'motion_pass': False,
        'limits': DATA['notes_on_inference']}
    return result


def native_metric_placement(pose, gate):
    """Exact fixed mesh scale and native-RNA location, for the two notes only.

    Use the actual supplied view-frame gate. Computing distance with the ideal
    double gate while building vertices with Blender's float32 gate otherwise
    introduces a small per-frame mesh scale. The old paths never call this.
    Native location rounding is explicit, so the existing1e-7 source-position
    guard stays strict even for the compact burst's more distant rigid sheets.
    """
    if (pose.get('id') not in SELECTED_IDS
            or pose.get('rigid_left_data_sha256') != DATA_SHA256
            or pose.get('rigid_native_long_arc_m') != LONG_ARC_M):
        raise RuntimeError('Unrecognized rigid native paper placement')
    frame = _frame(pose['rigid_left_frame'])
    factor = .5 if frame <= 387 else 1.
    if pose.get('rigid_optical_similarity_factor') != factor:
        raise RuntimeError('Rigid paper and inherited optical similarity disagree')
    note = DATA['notes'][str(pose['id'])]
    if any(pose[k] != value for k,value in note['intrinsic_profile'].items()):
        raise RuntimeError('Rigid note intrinsic geometry changed after path evaluation')
    if (len(gate) != 4 or not all(math.isfinite(x) for x in gate)
            or gate[1] <= gate[0] or gate[3] <= gate[2]
            or not math.isfinite(pose['width']) or pose['width'] <= 0):
        raise RuntimeError('Invalid native paper gate or projected width')
    left, right, bottom, top = gate
    scale = LONG_ARC_M / factor
    distance = scale / ((right-left)*pose['width'])
    raw = ((left+pose['u']*(right-left))*distance,
           (top-pose['v']*(top-bottom))*distance, -distance)
    location = tuple(struct.unpack('<f', struct.pack('<f', value))[0] for value in raw)
    if not all(math.isfinite(x) for x in location) or -location[2] <= .05:
        raise RuntimeError('Rigid paper native placement is not finite/in front of near guard')
    return scale, location
