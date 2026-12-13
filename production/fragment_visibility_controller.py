"""Observed owner endpoints and an evidence-based unmeasured history lifetime.

Nine measured examples across cells, molecules and late volumes disappear
near1.5 owner intervals, within one displayed frame. Exact measured endpoints
take precedence. The default is an inference, not an exact675-cut audit.
"""
import json
import math
from pathlib import Path

_RECORDS = {(r['film'], int(r['owner_count'])): r for r in
            json.loads(Path(__file__).with_name('fragment_visibility_keys.json').read_text())['records']}


def fragment_history_deadline(film,owner_count,start_frame,end_frame):
    record=_RECORDS.get((film,int(owner_count)))
    if record is not None:return float(record['visible_until_frame_exclusive'])
    return float(start_frame)+math.floor(1.5*max(1.,float(end_frame)-float(start_frame)))


def fragment_visibility(film, owner_count, source_frame):
    record = _RECORDS.get((film, int(owner_count)))
    if record is None:
        return None
    return float(source_frame) < record['visible_until_frame_exclusive']


def apply_fragment_visibility(objects, film, owner_count, source_frame):
    visible = fragment_visibility(film, owner_count, source_frame)
    if visible is None:
        return False
    for obj in objects:
        obj.hide_render = not visible
    return True
