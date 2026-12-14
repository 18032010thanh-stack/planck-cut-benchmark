"""Source-measured S06 editorial placement; pure math, no raster artifact.

The contour stays in one view and receives a uniform similarity. The hair
contour fit avoids the small source eyelid replacement at F116. Independent
hand registration is a held-out region: its residual is disclosed and is
not a grip/collision pass. Native hand-plane binding remains mandatory.
"""
from __future__ import annotations

REVISION = "CAR_V01_S06_SOURCE_PLACEMENT_R03"
FRAME_RANGE = (108,124)
CANONICAL_FRAME = 116
PIVOT_CANVAS = (270.0,480.0)
COEFFICIENTS = {'scale': [0.003855593459920235, 1.6546039684814734e-05], 'dx': [-0.18893933957532652, 0.0011848478764243198], 'dy': [-0.01722048109836034, 0.00023370900072739993]}
MODEL_HOLDOUT_FRAMES = (110,114,120,123)


def placement_at(frame):
    if isinstance(frame,bool) or int(frame)!=frame or not FRAME_RANGE[0]<=frame<=FRAME_RANGE[1]:
        raise ValueError("S06 placement is defined only at integral source frames108--124")
    t=int(frame)-CANONICAL_FRAME
    def value(key):
        a,b=COEFFICIENTS[key]
        return a*t+b*t*t
    return {"scale":1.0+value("scale"),"rotation_degrees":0.0,
            "translation_canvas":[value("dx"),value("dy")],"pivot_canvas":list(PIVOT_CANVAS)}


def receipt_at(frame):
    placement=placement_at(frame)
    return {"schema":REVISION,"frame":int(frame),"canonical_frame":CANONICAL_FRAME,
            "kind":"SOURCE_CROWN_SIMILARITY_TRACK_WITH_INDEPENDENT_HAND_REGION",
            "source_frames_measured":list(range(108,125)),
            "model_fit_excluded_frames":list(MODEL_HOLDOUT_FRAMES),
            "source_crown_registration_model_max_error_canvas":0.10669738194060426,
            "independent_source_hand_pinch_model_max_error_canvas":1.6567703516619119,
            "placement":placement,"native_visual_pass":False,"native_motion_pass":False,
            "contact_pass":False,"limitation":"Subtle hand deformation is not solved by whole-pose similarity. End-frame native grip and wrist motion require review."}
