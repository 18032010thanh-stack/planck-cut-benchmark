"""Measured source owner placements; two currency-covered frames inferred."""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path

DATA_SHA256 = "883c5e77698db29449f5ed77e84f3b0781bed00eb865ebe2575516d3c42905c7"
_DATA = None


def _data():
    global _DATA
    if _DATA is None:
        raw = Path(__file__).with_name("OWNER_SALE_SOURCE_TRACKS_R03.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != DATA_SHA256:
            raise RuntimeError("Owner sale placement provenance changed without review")
        _DATA = json.loads(raw)
    return _DATA


def _row(shot_id, frame):
    if isinstance(frame, bool) or int(frame) != frame:
        raise ValueError("Owner sale exposure needs an integer source frame")
    key = {"V01_S19":"S19", "V01_S20":"S20", "V01_S21":"S21"}.get(shot_id)
    matches = [row for row in _data()["tracks"].get(key, []) if row["frame"] == frame]
    if len(matches) != 1:
        raise ValueError("No source owner placement for "+str(shot_id)+" F"+str(frame))
    return matches[0]


def placement_at(shot_id, frame):
    row = _row(shot_id, frame)
    return {key: deepcopy(row[key]) for key in
            ("scale", "rotation_degrees", "translation_canvas", "pivot_canvas")}


def receipt_at(shot_id, frame):
    row = _row(shot_id, frame)
    return {"kind": row["placement_kind"], "frame": int(frame), "shot_id": shot_id,
            "source_sha256": _data()["source_sha256"], "data_sha256": DATA_SHA256,
            "primary_registration_normalized_rms": row["normalized_rms"],
            "independent_registration_normalized_rms": row["independent_region_registration_normalized_rms"],
            "independent_region_disagreement_canvas": row["independent_region_disagreement_canvas"],
            "inference_anchor_frames": row.get("inference_anchor_frames"),
            "all_source_frames_directly_inspected": True, "native_placement_checked": False,
            "native_visual_pass": False, "native_motion_pass": False,
            "source_metric_anatomy_or_cash_contact_accepted": False}
