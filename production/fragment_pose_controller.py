"""Measured absolute native fragment poses, keyed by film and cut owner.

The renderer calls the same function for a current half and its later history
parent. Camera, mesh, materials, scale, visibility and retained geometry are
untouched. Unmeasured owners are a strict no-op. Knots and C1 Hermite tangents
use absolute source video frames, not the advanced molecular zoom clock.
"""
import json
from bisect import bisect_right
from pathlib import Path

_DATA = json.loads(Path(__file__).with_name('fragment_pose_keys.json').read_text())
_RECORDS = {(r['film'], int(r['owner_count'])): r for r in _DATA['records']}


def evaluate_fragment_pose(film, owner_count, source_frame):
    record = _RECORDS.get((film, int(owner_count)))
    if record is None:
        return None
    frame = float(source_frame)
    knots = record['knots']
    if frame < knots[0]['frame']:
        return None
    frames = [k['frame'] for k in knots]
    i = bisect_right(frames, frame) - 1
    left = knots[i]
    a = left['location'] + left['rotation']
    da = left['tangent_per_frame']
    if i == len(knots) - 1:
        # Keep the measured outgoing velocity after the last visible anchor.
        # Native history lifetime still controls whether the parent exists.
        dt = frame - left['frame']
        return tuple(v + dt * d for v, d in zip(a, da))
    right = knots[i + 1]
    b = right['location'] + right['rotation']
    db = right['tangent_per_frame']
    h = right['frame'] - left['frame']
    u = (frame - left['frame']) / h
    h00 = 2 * u**3 - 3 * u**2 + 1
    h10 = u**3 - 2 * u**2 + u
    h01 = -2 * u**3 + 3 * u**2
    h11 = u**3 - u**2
    return tuple(h00 * va + h10 * h * ta + h01 * vb + h11 * h * tb
                 for va, ta, vb, tb in zip(a, da, b, db))


def apply_fragment_pose(parent, film, owner_count, source_frame):
    pose = evaluate_fragment_pose(film, owner_count, source_frame)
    if pose is None:
        return False
    parent.location = pose[:3]
    parent.rotation_euler = pose[3:]
    return True
