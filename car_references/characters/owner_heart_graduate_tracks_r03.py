"""Hashed source similarity samples for the implemented S10/S15 states."""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path

DATA_SHA256='18f66c8ec2e33fcd5e8b5c20ee14b74be005e347c3dbf815829545ff26cd33f5'
_DATA=None


def _data():
    global _DATA
    if _DATA is None:
        raw=Path(__file__).with_name('OWNER_HEART_GRADUATE_SOURCE_TRACKS_R03.json').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=DATA_SHA256:
            raise RuntimeError('Source S10/S15 placement data changed without a reviewed revision')
        _DATA=json.loads(raw)
    return _DATA


def _row(shot_id,frame):
    if isinstance(frame,bool) or int(frame)!=frame:
        raise ValueError('Source actor placement requires an integer source frame')
    shot={'V01_S10':'S10','V01_S15':'S15'}.get(shot_id)
    rows=_data()['tracks'].get(shot,[])
    matches=[row for row in rows if row['frame']==frame]
    if len(matches)!=1:
        raise ValueError('S10/S15 source placement is missing for '+str(shot_id)+' F'+str(frame))
    return matches[0]


def placement_at(shot_id,frame):
    row=_row(shot_id,frame)
    return {key:deepcopy(row[key]) for key in ('scale','rotation_degrees','translation_canvas','pivot_canvas')}


def receipt_at(shot_id,frame):
    row=_row(shot_id,frame)
    return {'kind':'SOURCE_OBSERVED_POSE_HOLD_WITH_MEASURED_UNIFORM_SIMILARITY',
        'frame':int(frame),'shot_id':shot_id,'source_sha256':_data()['source_sha256'],
        'data_sha256':DATA_SHA256,'registration_normalized_rms':row['normalized_rms'],
        'independent_head_registration_normalized_rms':row['independent_head_registration_normalized_rms'],
        'body_head_registration_disagreement_canvas':row['max_body_head_fit_disagreement_canvas'],
        'metric_disagreement_is_not_ground_truth_error':True,'native_visual_pass':False,
        'native_motion_pass':False,'support_contact_and_shadow_acceptance':False}
