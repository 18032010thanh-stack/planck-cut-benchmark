"""Explicit source-observed visibility endpoints for measured native owners."""
import json
from pathlib import Path

_RECORDS = {(r['film'], int(r['owner_count'])): r for r in
            json.loads(Path(__file__).with_name('fragment_visibility_keys.json').read_text())['records']}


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
