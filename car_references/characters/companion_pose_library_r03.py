"""Source-specific S14 passenger artwork; inactive until native cabin QA.

The canonical drawing is F273, in a 540 x 960 canvas. Only the visible
head, hair and a small neck continuation are authored. The windshield,
dashboard, roof and passenger seat must provide real native occlusion.
There is no inferred hand, hidden standing body, source raster or AI image.
"""
from __future__ import annotations

from .artwork_r01 import shape, stroke

REVISION = "CAR_V01_COMPANION_LIBRARY_R03_SOURCE_EXPOSURE_UNVALIDATED"
SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
AVAILABLE_CANONICAL_FRAMES = [273]
PALETTE = {
    "ink": "170C0D", "companion_skin": "CF8E79",
    "companion_skin_shade": "BC7766", "companion_hair": "76503D",
    "companion_hair_shade": "543428", "companion_lip": "88352E",
}

# Every source frame F264--276 was directly inspected. The head/hair/lids
# and mouth hold; only a small source camera registration remains. These
# translations are measured on crown/long-hair edges, independently of the
# face, with no nonuniform scaling or generated in-betweens. Numeric evidence:
# qa/companion_buyer_r03/S14_SOURCE_HOLD_REGISTRATION.json.
_SOURCE_TRANSLATION = {
    264: [.59996, .32621], 265: [.60192, .33779], 266: [.42842, .26045],
    267: [.35731, .22490], 268: [.30530, .17232], 269: [.21459, .14102],
    270: [.12651, .06946], 271: [.05231, .06802], 272: [.07561, .08025],
    273: [0., 0.], 274: [.67667, .20120], 275: [.62149, .22147],
    276: [.61613, .22332],
}


def s14_head_and_neck():
    """A fresh, slightly turned passenger skull; not an owner recolor."""
    s = shape
    return [
        s("S14 companion long rear hair", "M 193 461 C 196 456 208 454 220 453 L 234 452 L 242 457 L 246 473 L 244 493 L 246 511 L 183 510 C 187 495 187 478 193 461 Z", "companion_hair", 17, "head", 1.35),
        s("S14 companion rear hair shade", "M 191 471 L 197 465 L 198 506 L 186 507 Z", "companion_hair_shade", 18, "head"),
        s("S14 companion neck below jaw", "M 217 500 L 235 502 L 236 514 L 218 515 Z", "companion_skin", 19, "neck", .9),
        s("S14 companion turned face", "M 207 475 L 217 468 L 231 461 L 237 468 L 242 477 L 242 488 L 240 499 C 237 505 234 509 230 509 L 211 502 L 208 496 Z", "companion_skin", 21, "head", 1.15),
        s("S14 companion far face plane", "M 237 468 L 242 477 L 242 489 L 240 500 L 235 506 L 235 489 Z", "companion_skin_shade", 22, "head"),
        s("S14 companion parted front hair", "M 193 462 L 208 456 L 220 454 L 233 453 L 238 458 L 242 468 L 243 478 L 236 469 L 232 462 L 225 469 L 208 477 L 208 496 L 207 506 L 199 507 L 201 486 Z", "companion_hair", 23, "head", 1.1),
        stroke("S14 companion near hair division", "M 207 477 C 205 488 207 499 207 507", 24, "head", .7),
        stroke("S14 companion side part", "M 232 454 L 232 462", 24, "head", .65),
    ]


def s14_face():
    """Heavy author-style lids and a small pursed mouth; no added pupils."""
    s = shape
    return [
        s("S14 companion near brow", "M 210 475 C 216 475 222 477 227 477 L 227 478 C 220 477 216 477 210 477 Z", "ink", 27, "face"),
        s("S14 companion far brow", "M 235 477 L 241 477 L 241 478 L 235 478 Z", "ink", 27, "face"),
        s("S14 companion near weighted lid", "M 210 480 C 215 481 221 483 227 483 C 225 487 220 488 215 486 L 212 484 Z", "ink", 28, "face"),
        s("S14 companion far weighted lid", "M 234 482 C 237 481 239 481 241 482 L 241 485 C 238 488 235 487 233 485 Z", "ink", 28, "face"),
        stroke("S14 companion nose underside", "M 232 490 L 234 493 L 232 494 L 230 493", 29, "face", .65),
        s("S14 companion upper lip", "M 227 498 L 230 496 L 232 497 L 234 497 L 234 499 L 230 500 Z", "companion_lip", 30, "face"),
        s("S14 companion lower lip", "M 228 500 L 233 500 C 232 503 229 503 228 500 Z", "companion_lip", 31, "face"),
        stroke("S14 companion lip separation", "M 228 499 L 233 499", 32, "face", .45),
    ]


def s14_pose_spec(frame=273):
    if frame not in _SOURCE_TRANSLATION:
        raise ValueError("S14 companion source exposure is limited to F264--276")
    frame = int(frame)
    return {
        "entity_id": "companion", "drawing_id": "companion_s14_f273",
        "factory": lambda: s14_head_and_neck() + s14_face(),
        "palette": dict(PALETTE), "reference_frame": 273, "frames": [264, 276],
        "source_sha256": SOURCE_SHA256,
        "measured_placement": {"scale": 1.0, "rotation_degrees": 0.0,
                               "translation_canvas": list(_SOURCE_TRANSLATION[frame]), "pivot_canvas": [226, 505]},
        "placement_evidence": {"kind": "VISUALLY_VERIFIED_HOLD_WITH_MEASURED_CROWN_HAIR_TRANSLATION",
                               "frame": frame, "reference_frame": 273,
                               "source_sha256": SOURCE_SHA256,
                               "numeric_evidence": "qa/companion_buyer_r03/S14_SOURCE_HOLD_REGISTRATION.json",
                               "all_source_frames_directly_inspected": True,
                               "source_regions_px": [[382, 904, 476, 940], [382, 940, 411, 1006]],
                               "native_placement_checked": False},
        "component_exposure": {"head_and_hair": "hold_264_276", "lids_and_mouth": "hold_264_276"},
        "intended_shot_frames": [264, 276], "view": "passenger_front_mild_right_turn",
        "expression": "weighted_lids_small_pursed_mouth",
        "head_pivot": [226, 505], "body_pivot": [226, 513],
        "eye_centres_canvas": {"near": [219, 484.5], "far": [237, 484]},
        "head_landmarks_canvas": {"crown": [219, 454], "chin": [230, 509], "neck": [226, 512]},
        "contact_landmarks_canvas": {}, "contact_groups": {}, "contact_layers": {},
        "depth_anchor": "passenger_seat", "native_parent_anchor": "V01_E46_ROOT",
        "contact_binding_status": "NO_VISIBLE_SURFACE_CONTACT",
        "support_status": "VISIBLE_HEAD_ONLY_PASSENGER_SEAT_AND_DASHBOARD_OCCLUSION_PENDING",
        "gaze_status": "SOURCE_WEIGHTED_LIDS_NO_SEPARATE_PUPIL_TARGET_CLAIM",
        "native_dependencies": ["passenger_seat", "windshield", "roof", "A_pillars", "dashboard"],
        "native_visual_pass": False,
        "native_motion_pass": False,
        "warning": "Source exposure and tiny translation cover F264--276; native placement, cabin occlusion, glass transmission and face readability remain unvalidated. Neck below visible jaw is a short occluded continuation, not a solved hidden torso.",
    }


def get_pose_spec(shot_id, frame):
    """Return only a supported source state; the timeline must hold otherwise."""
    return s14_pose_spec(frame) if shot_id in ("S14", "V01_S14") and frame in _SOURCE_TRANSLATION else None
