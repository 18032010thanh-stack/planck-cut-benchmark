"""Three existing bottom papers: one bounded rigid path after native393.

383..394 are exact. From395 onward, slots23/25/34 keep their complete393
native geometry and UV, then move rigidly toward three partial source399
regions. This is an inferred graphic-transition path, not recovered particle
identity, true currency scale, a force simulation or a native quality pass.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import struct

DATA_PATH = Path(__file__).with_name('data')/'currency_bottom_phase_r18.json'
DATA_SHA256 = 'd252ce74e598b281a92d9b9510e5b41cab1049e05891688e4b881e166c5d51fa'
_raw = DATA_PATH.read_bytes()
if hashlib.sha256(_raw).hexdigest() != DATA_SHA256:
    raise RuntimeError('Bottom phase data differs from the frozen source-role candidate')
DATA = json.loads(_raw)
CHANGED_IDS = (23, 25, 34)
HOLDS = {397:396, 400:399}
_GEOMETRY_KEYS = ('paper_profile', 'curl', 'curl_phase', 'twist')
_POSE_KEYS = ('u', 'v', 'width', 'distance', 'rotation')
if (DATA['changed_ids'] != list(CHANGED_IDS)
        or DATA['changed_absolute_frames'] != [395,400]
        or DATA['frozen_intrinsic_geometry_frame'] != 393
        or DATA['configured_count'] != 38
        or DATA['aspect_ratio'] != 6.14/2.61):
    raise RuntimeError('Bottom phase identity, scope or aspect changed')


def _packed(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def _frame(value):
    if isinstance(value, bool) or not math.isfinite(value) or int(value) != value:
        raise ValueError('Bottom phase requires a finite absolute integer frame')
    return int(value)


def _key(note_id, frame):
    rows = [r for r in DATA['keys'] if r['id'] == note_id
            and r['frame'] == HOLDS.get(frame, frame)]
    if note_id not in CHANGED_IDS or len(rows) != 1:
        raise RuntimeError('Unknown bottom paper or held pose')
    return rows[0]


def override_tracks(poses, frame):
    frame = _frame(frame)
    if not 395 <= frame <= 400:
        return poses
    if (not isinstance(poses, list) or [p.get('id') for p in poses] != list(range(38))
            or hashlib.sha256(_packed(poses)).hexdigest()
            != DATA['incoming_all38_pose_sha256'][str(frame)]):
        raise RuntimeError('Bottom phase requires the exact unmodified R17 producer')
    protected = _packed([p for p in poses if p['id'] not in CHANGED_IDS])
    result = []
    for original in poses:
        note_id = original['id']
        if note_id not in CHANGED_IDS:
            result.append(original)
            continue
        canonical = DATA['canonical'][str(note_id)]
        row = _key(note_id, frame)
        if any(original[k] != canonical[k] for k in ('id', 'name', 'parent_track')):
            raise RuntimeError('Bottom paper identity differs from native393')
        current = dict(original)
        current.update({k:row[k] for k in _POSE_KEYS})
        current.update({k:canonical[k] for k in _GEOMETRY_KEYS})
        current['bottom_phase_r18_absolute_frame'] = frame
        current['bottom_phase_r18_data_sha256'] = DATA_SHA256
        current['bottom_phase_r18'] = {
            'schema':DATA['schema'], 'data_sha256':DATA_SHA256,
            'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'selected_id':note_id, 'changed_ids':list(CHANGED_IDS),
            'changed_absolute_frames':[395,400], 'held_pose_frame':current['pose_frame'],
            'all38_exact_through394':True, 'native393_geometry_frozen':True,
            'constant_full_UV':True, 'physical_geometry_preserved_relative_to_entry':True,
            'absolute_currency_scale_validated':False,
            'geometry_profile':{k:canonical[k] for k in _GEOMETRY_KEYS},
            'long_arc_at_ideal_24mm_gate_m':.84375*canonical['distance']*canonical['width'],
            'other35_pose_sha256':hashlib.sha256(protected).hexdigest(),
            'other35_producer_poses_exact':True,
            'R17_A_B_C_and_accepted3_4_11_13_32_exact':True,
            'camera_studio_material_SOLD_unchanged':True,
            'source_role':DATA['source_roles'][str(note_id)],
            'source_particle_identity_recovered':False,
            'source_raster_in_production':False,
            'trajectory_method':DATA['trajectory_method'],
            'limitations':DATA['limitations'],
            'force_simulation_pass':False, 'whole_mesh_collision_pass':False,
            'native_visual_pass':False, 'native_motion_pass':False,
            'whole_layout_pass':False, 'full_video_QA_rounds':0,
        }
        result.append(current)
    if _packed([p for p in result if p['id'] not in CHANGED_IDS]) != protected:
        raise RuntimeError('Bottom phase changed a protected paper')
    return result


def native_locked_placement(pose, gate):
    """393's exact native size, followed by a rigid camera-local transform.

The entry mesh used gate width * entry depth * nominal width. Repeat that
same multiplication order, with the same actual gate, for every later pose.
Only the translation uses Blender RNA float32; UV and vertices stay fixed.
"""
    frame = _frame(pose.get('bottom_phase_r18_absolute_frame', 0))
    note_id = pose.get('id')
    if (not 395 <= frame <= 400 or note_id not in CHANGED_IDS
            or pose.get('bottom_phase_r18_data_sha256') != DATA_SHA256):
        raise RuntimeError('Unknown bottom phase declaration')
    canonical = DATA['canonical'][str(note_id)]
    row = _key(note_id, frame)
    if (any(pose.get(k) != canonical[k] for k in ('id','name','parent_track'))
            or any(_packed(pose.get(k)) != _packed(row[k]) for k in _POSE_KEYS)):
        raise RuntimeError('Bottom rigid pose changed after evaluation')
    if (any(pose.get(k) != canonical[k] for k in _GEOMETRY_KEYS)
            or pose.get('pose_frame') != HOLDS.get(frame, frame)
            or pose.get('opacity') != ((1.+(.30-1.)) if frame == 400 else 1.)):
        raise RuntimeError('Bottom geometry or source exposure changed')
    allowed = ((-.421875,.421875,-.75,.75),
               (-.42187498742714563,.42187498742714563,
                -.7499999776482589,.7499999776482589))
    if tuple(gate) not in allowed:
        raise RuntimeError('Bottom phase requires the retained native24mm gate')
    scale = (gate[1]-gate[0])*canonical['distance']*canonical['width']
    location = tuple(struct.unpack('<f',struct.pack('<f',v))[0] for v in row['location'])
    if not all(math.isfinite(v) for v in location) or -location[2] <= .05:
        raise RuntimeError('Bottom translation is nonfinite or inside the near guard')
    return scale, location
