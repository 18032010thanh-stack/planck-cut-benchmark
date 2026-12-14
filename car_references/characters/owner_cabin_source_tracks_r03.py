"""Pure source similarity tracks for two separately authored cabin views."""
from functools import lru_cache
from pathlib import Path
import json,hashlib

DATA_SHA256 = '4ab51f1d730ebdc7f2d924e3ea5bc4bd3ffee5bbc8f2029591d68e90ad9aec01'

@lru_cache(maxsize=1)
def _data():
    raw=Path(__file__).with_name("OWNER_CABIN_SOURCE_TRACKS_R03.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DATA_SHA256:
        raise RuntimeError("Owner cabin source track changed without re-audit")
    return json.loads(raw)

def _row(shot_id,frame):
    if isinstance(frame,bool) or int(frame)!=frame:
        raise ValueError("Cabin source frame must be integral")
    try:return _data()["tracks"][shot_id][str(int(frame))]
    except KeyError as error:raise ValueError("No observed/inferred cabin track at this source frame") from error

def placement_at(shot_id,frame):
    row=_row(shot_id,frame)
    return {key:row[key] for key in ("scale","rotation_degrees","translation_canvas","pivot_canvas")}

def receipt_at(shot_id,frame):
    row=_row(shot_id,frame)
    return {"schema":"CAR_OWNER_CABIN_SOURCE_PLACEMENT_R03","kind":row["basis"],
            "shot_id":shot_id,"frame":int(frame),"canonical_frame":_data()["canonical_frames"][shot_id],
            "source_video_sha256":_data()["source_sha256"],"source_track_sha256":DATA_SHA256,
            "normalized_luminance_rms":row["source_registration_normalized_rms"],
            "native_parent_required":"V01_E46_ROOT","native_visual_pass":False,"native_motion_pass":False,
            "contact_pass":False,"source_registration_does_not_prove_native_support":True}
