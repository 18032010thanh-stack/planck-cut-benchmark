"""Hashed source placements and sparse dusk palette for the held S16 drawing."""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path

DATA_SHA256 = "e6533e405c1c914c9e346825b67fc47d4628712883e1e1ed2bdb7050455c8e3c"
_DATA = None


def _data():
    global _DATA
    if _DATA is None:
        raw=Path(__file__).with_name("OWNER_SEATED_SOURCE_TRACKS_R03.json").read_bytes()
        if hashlib.sha256(raw).hexdigest()!=DATA_SHA256:
            raise RuntimeError("S16 source tracks changed without reviewed provenance")
        _DATA=json.loads(raw)
    return _DATA


def _row(frame):
    if isinstance(frame,bool) or int(frame)!=frame or not 293<=frame<=332:
        raise ValueError("S16 source placement requires an integer frame293--332")
    return _data()["tracks"][int(frame)-293]


def placement_at(frame):
    row=_row(frame)
    return {key:deepcopy(row[key]) for key in
            ("scale","rotation_degrees","translation_canvas","pivot_canvas")}


def _palette_bracket(frame):
    _row(frame);keys=_data()["appearance"]["keys"]
    lower=max((r for r in keys if r["frame"]<=frame),key=lambda r:r["frame"],default=keys[0])
    upper=min((r for r in keys if r["frame"]>=frame),key=lambda r:r["frame"],default=keys[-1])
    return lower,upper


def palette_at(frame):
    lower,upper=_palette_bracket(frame)
    t=0. if lower["frame"]==upper["frame"] else (frame-lower["frame"])/(upper["frame"]-lower["frame"])
    palette={}
    for role,a in lower["palette"].items():
        b=upper["palette"][role]
        rgb=[round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t) for i in (0,2,4)]
        palette[role]="".join(f"{v:02X}" for v in rgb)
    return palette


def receipt_at(frame):
    row=_row(frame);lower,upper=_palette_bracket(frame)
    return {"kind":"SOURCE_OBSERVED_SEATED_HOLD_WITH_MEASURED_UNIFORM_SCALE",
        "frame":int(frame),"shot_id":"V01_S16","source_sha256":_data()["source_sha256"],
        "data_sha256":DATA_SHA256,"canonical_source_frame":309,
        "registration_normalized_rms":row["normalized_rms"],
        "independent_head_edge_max_disagreement_canvas":row["independent_head_edge_max_disagreement_canvas"],
        "independent_palm_max_disagreement_canvas":row["independent_palm_max_disagreement_canvas"],
        "source_hold_interval":[293,332],"all_source_frames_directly_inspected":True,
        "appearance_source_key_frames":[lower["frame"],upper["frame"]],
        "appearance_display_fade_retained":True,"appearance_native_pass":False,
        "source_appearance_endpoints_inferred_under_fade":frame<297 or frame>330,
        "native_placement_checked":False,"native_visual_pass":False,
        "native_motion_pass":False,"seated_support_or_panel_contact_accepted":False}
