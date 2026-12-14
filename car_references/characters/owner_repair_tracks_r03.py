"""Hashed source exposures and uniform placements for observed repair poses."""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path

DATA_SHA256 = "06cd0f70783f7a0554aa3629525ada2d27b6ed1885d900e43277ca2e95c66131"
_DATA = None


def _data():
    global _DATA
    if _DATA is None:
        raw = Path(__file__).with_name("OWNER_REPAIR_SOURCE_TRACKS_R03.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != DATA_SHA256:
            raise RuntimeError("Source repair placement changed without reviewed provenance")
        _DATA = json.loads(raw)
    return _DATA


def _row(shot_id, frame):
    if isinstance(frame, bool) or int(frame) != frame:
        raise ValueError("Repair source exposure requires an integer frame")
    key = {"V01_S11": "S11", "V01_S12": "S12"}.get(shot_id)
    matches = [row for row in _data()["tracks"].get(key, []) if row["frame"] == frame]
    if len(matches) != 1:
        raise ValueError("No observed repair placement for "+str(shot_id)+" F"+str(frame))
    return matches[0]


def placement_at(shot_id, frame):
    row = _row(shot_id, frame)
    return {key: deepcopy(row[key]) for key in
            ("scale", "rotation_degrees", "translation_canvas", "pivot_canvas")}


def receipt_at(shot_id, frame):
    row = _row(shot_id, frame)
    return {"kind": "SOURCE_OBSERVED_REPAIR_POSE_WITH_UNIFORM_PLACEMENT",
            "frame": int(frame), "shot_id": shot_id, "source_sha256": _data()["source_sha256"],
            "data_sha256": DATA_SHA256,
            "registration_normalized_rms": row["normalized_rms"],
            "independent_head_registration_normalized_rms": row["independent_head_registration_normalized_rms"],
            "body_head_registration_disagreement_canvas": row["max_body_head_fit_disagreement_canvas"],
            "source_hold_interval": row.get("observed_source_hold_interval"),
            "all_source_frames_directly_inspected": True,
            "native_placement_checked": False, "native_visual_pass": False,
            "native_motion_pass": False, "support_or_tool_grip_accepted": False}
