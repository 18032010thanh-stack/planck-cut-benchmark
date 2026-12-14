"""Source-observed S02 absence and five S13 cabin views; inactive library.

S02 never exposes a separable cartoon driver contour in its 21 source
frames. S13 changes from left profile through a pillar crossing into a
front windshield view. Its five authored skulls are separate drawings,
not horizontal squashes of one head. The opaque external mirror, pillar,
wheel and dashboard must remain real native occluders. No hands, hidden
expression changes, glass tint, smoke or scene fade are drawn here.
"""
from __future__ import annotations

import math

from .artwork_r01 import shape, stroke
from .owner_cabin_tracks_r03 import placement_at, receipt_at, absence_at

SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
AVAILABLE_CANONICAL_FRAMES = [251, 253, 254, 257, 259]
SOURCE_OBSERVED_OCCLUDED_INTERVALS = {"V01_S02": (15, 35)}


def profile251():
    """Visible left profile before the side mirror crosses the lower face."""
    s = shape
    return [
        s("S13 profile hidden neck continuation", "M 477 446 L 488 444 L 486 457 L 476 458 Z", "skin", 1, "neck", .45),
        s("S13 profile visible red hood", "M 482 451 L 491 449 L 500 452 L 505 456 L 481 459 L 476 456 Z", "red", 4, "body", .55),
        s("S13 profile hood lower fold", "M 482 455 L 501 455 L 504 458 L 482 459 L 477 457 Z", "red_shade", 5, "body"),
        s("S13 profile skull face silhouette", "M 463 430 L 469 429 L 472 435 L 488 435 L 493 436 L 493 442 C 490 447 486 449 482 451 L 482 455 L 463 455 L 462 451 L 460 450 L 460 448 L 457.8 446.8 L 461.5 441.8 L 462 436 Z", "skin", 22, "head", .7),
        s("S13 profile rear cheek plane", "M 488 436 L 492 437 L 492 442 C 489 446 485 449 482 450 L 481 454 L 477 454 L 481 449 L 486 445 Z", "skin_shade", 23, "head"),
        s("S13 profile full crown behind native roof", "M 460.5 426 L 468.5 418 L 480.5 415.5 L 490.5 419 L 496 425 L 498 431 L 496.5 435 L 487.5 435.5 L 474 436.3 L 470.5 434.7 L 469.3 429.5 L 463.5 430 L 461.5 434 Z", "hair", 24, "head", .8),
        s("S13 profile crown side tone", "M 461.8 426.2 L 469 419 L 476 417.2 L 474.7 426.5 L 470.2 433.2 L 469.3 429.5 L 463.5 430 L 461.5 434 Z", "hair_shade", 25, "head"),
        s("S13 profile relaxed heavy brow", "M 462.8 435.6 C 465 434.5 467.8 433.9 470.5 434.5 L 470.3 436.1 L 463.1 437 Z", "ink", 27, "face"),
        s("S13 profile one visible weighted eye", "M 463 438.2 L 469.7 437.5 L 469.8 440 C 468.8 442.6 465.4 442.9 463.3 440.9 Z", "ink", 28, "face"),
        stroke("S13 profile ear inner fold", "M 487.8 438.1 C 488.6 440 488.7 442 487.7 443.1", 29, "face", .5),
        stroke("S13 profile small closed mouth", "M 461 449.4 C 463.4 449.6 464.1 449.3 465.2 448.5", 30, "face", .55),
    ]


def turned253():
    """Fresh narrower view; mirror owns the source lower-face occlusion."""
    s = shape
    return [
        s("S13 turned neck continuation", "M 430 449 L 440 448 L 438 461 L 428 462 Z", "skin", 1, "neck", .45),
        s("S13 turned visible red collar", "M 436 453 L 445 454 L 452 457 L 454 461 L 431 463 L 427 459 Z", "red", 4, "body", .55),
        s("S13 turned collar fold", "M 435 459 L 450 459 L 453 462 L 430 463 Z", "red_shade", 5, "body"),
        s("S13 turned source skull", "M 415.5 435.4 L 425.5 434.3 L 428.3 439.5 L 440.5 440 L 444.2 442 C 444.6 447.2 440.5 452 435 455 L 435.2 459.1 L 417.8 459.4 L 416.5 455.4 L 414 453.1 L 411.8 450.8 L 414.6 446.4 Z", "skin", 22, "head", .7),
        s("S13 turned rear cheek plane", "M 439.4 441 L 443.4 442.5 L 442.7 447.5 L 438.2 451.8 L 434.2 455.2 L 431 456.4 L 433.8 450.1 L 439.3 446.7 Z", "skin_shade", 23, "head"),
        s("S13 turned crown behind native roof", "M 413.8 431.8 L 423.5 424.3 L 435 422.2 L 443 427.5 L 447 434.5 L 445.2 440.6 L 431.6 441 L 427.8 439.4 L 425.8 434.1 L 417.1 435.6 L 414.5 438.3 Z", "hair", 24, "head", .8),
        s("S13 turned crown side plane", "M 414.7 431.9 L 424.1 425.1 L 428.5 425.4 L 426.5 433.7 L 417.3 435.3 L 414.8 437 Z", "hair_shade", 25, "head"),
        s("S13 turned heavy brow", "M 418.3 440.5 C 420.9 439.5 424 439.4 426.8 440.3 L 426.4 442.1 L 418.4 442.4 Z", "ink", 27, "face"),
        s("S13 turned weighted visible eye", "M 419.1 443.3 L 426.3 442.4 L 426.1 445.2 C 424.8 447.3 421 447.5 419.3 445.8 Z", "ink", 28, "face"),
        stroke("S13 turned ear fold", "M 440 443.5 L 440.3 447.2 L 438.7 449.5", 29, "face", .5),
    ]


def pillar254():
    """Head before/at the pillar crossing, with a source-observed narrower crown."""
    s = shape
    return [
        s("S13 pillar view neck continuation", "M 402 451 L 413 449 L 410 462 L 400 464 Z", "skin", 1, "neck", .4),
        s("S13 pillar view red hood sliver", "M 408 455 L 417 455 L 423 460 L 425 464 L 400 465 L 399 462 Z", "red", 4, "body", .5),
        s("S13 pillar view hood fold", "M 407 461 L 422 461 L 424 464 L 402 465 Z", "red_shade", 5, "body"),
        s("S13 pillar view source skull", "M 391.8 439 L 400.1 437.5 L 403.3 443.1 L 412.9 443.5 L 415.1 446.4 L 413.9 450.2 L 408.8 454 L 406.7 458.6 L 409.1 461.5 L 392.2 461.1 L 390.3 457.6 L 387.9 455.2 L 386.8 451.4 L 389.6 447.9 Z", "skin", 22, "head", .65),
        s("S13 pillar view cheek tone", "M 412 444 L 414 446.2 L 412.7 450 L 407.6 454.2 L 406 458.7 L 402.4 458 L 404.2 451.8 L 409.9 448.5 Z", "skin_shade", 23, "head"),
        s("S13 pillar view source crown", "M 389.6 434.6 L 398.1 428.5 L 408.7 426.7 L 415.1 431.3 L 417.6 437.4 L 415.8 443.5 L 405.1 444.2 L 401.9 441.9 L 400.2 437.3 L 392 439.1 L 389.7 442.1 Z", "hair", 24, "head", .7),
        s("S13 pillar crown side tone", "M 390.5 434.9 L 398.5 429.3 L 402.8 429.1 L 401.1 436.7 L 392.2 438.7 L 390.3 441.2 Z", "hair_shade", 25, "head"),
        s("S13 pillar visible brow", "M 392.2 443.1 C 394.5 442.4 397.2 442.4 400.2 443.5 L 400 445 L 392.5 444.8 Z", "ink", 27, "face"),
        s("S13 pillar weighted eye", "M 393.6 446 L 400.5 445.2 L 400.2 447.9 C 398.6 449.6 395.3 449.5 393.8 448.1 Z", "ink", 28, "face"),
        stroke("S13 pillar ear inner fold", "M 412 446.6 L 412 449.1 L 410.3 450.7", 29, "face", .45),
    ]


def windshield257():
    """Oblique frontal skull; wheel and dash hide the mouth and lower neck."""
    s = shape
    return [
        s("S13 windshield hidden neck continuation", "M 307 453 L 318 452 L 317 465 L 306 465 Z", "skin", 1, "neck", .4),
        s("S13 windshield hidden red collar continuation", "M 304 459 L 311 458 L 320 458 L 326 462 L 326 467 L 302 467 Z", "red", 4, "body", .45),
        s("S13 windshield oblique source face", "M 299 439.4 L 305.2 439 L 308.1 440.2 L 312.7 438.6 L 320.1 438.8 L 321.2 444.8 L 324 446.7 L 323.2 451.8 L 320.7 455.8 L 312.1 459.2 L 305.3 455.1 L 301 452.1 L 298.6 447.6 Z", "skin", 22, "head", .6),
        s("S13 windshield oblique face side plane", "M 299.5 439.8 L 305.1 439.5 L 307.8 440.7 L 307.8 455.4 L 305.6 454.6 L 301.5 451.5 L 299.2 447.4 Z", "skin_shade", 23, "head"),
        s("S13 windshield oblique full crown", "M 297 432.3 L 303.3 427.4 L 314.6 427.1 L 322.4 432.1 L 323.4 438 L 320.6 441.5 L 319.6 438.6 L 313.1 438.4 L 308.1 440.3 L 305.1 439 L 299.2 439.6 L 298.6 443 L 296.8 439.6 Z", "hair", 24, "head", .7),
        s("S13 windshield oblique crown side tone", "M 297.7 432.5 L 303.5 428.1 L 308 428 L 307.8 439.2 L 305.2 438.6 L 299.6 439 L 299.1 441.7 L 297.5 439 Z", "hair_shade", 25, "head"),
        s("S13 windshield far brow", "M 299.8 442.6 L 304.1 442 L 305.2 443.1 L 300 444.1 Z", "ink", 27, "face"),
        s("S13 windshield near brow", "M 311.7 441.9 C 314.5 441.5 317.4 441.9 319.2 442.7 L 318.9 444.1 L 312 443.5 Z", "ink", 27, "face"),
        s("S13 windshield far weighted eye", "M 300 445.5 L 304.4 444.9 L 304.7 446.6 C 303.9 448.5 301.8 448.9 300.5 447.4 Z", "ink", 28, "face"),
        s("S13 windshield near weighted eye", "M 312.6 445.4 L 319.1 445 L 319.3 447.2 C 318.2 450.1 314.4 450.5 313 448.3 Z", "ink", 28, "face"),
        stroke("S13 windshield nose bridge partly behind wheel", "M 308.9 447.7 L 307.7 450.1", 29, "face", .35),
    ]


def front259():
    """Near-front view drawn anew; obscured mouth has no guessed expression."""
    s = shape
    return [
        s("S13 front hidden neck continuation", "M 247 452 L 261 452 L 261 465 L 248 465 Z", "skin", 1, "neck", .4),
        s("S13 front hidden red collar continuation", "M 244 457 L 253 458 L 263 456 L 271 463 L 270 468 L 240 467 Z", "red", 4, "body", .45),
        s("S13 front source face", "M 241.5 439.8 L 248.3 439.3 L 253.3 440.8 L 260.2 439.1 L 265.1 439.3 L 266 445.5 L 269 447.4 L 268.2 451.7 L 264.7 455 L 254.6 459.2 L 247 455.8 L 242.1 452.4 L 240.7 446.2 Z", "skin", 22, "head", .6),
        s("S13 front face side plane", "M 242 440.1 L 248.4 439.8 L 253.1 441.2 L 253.4 458.3 L 247.4 455.4 L 242.5 451.9 L 241.2 446.4 Z", "skin_shade", 23, "head"),
        s("S13 front full crown behind native roof", "M 239.6 433.4 L 246.1 429 L 260.9 428.7 L 267 433.1 L 266.5 440.5 L 265.1 442.3 L 264.5 439.3 L 260.1 439 L 253.4 440.8 L 248.2 439.3 L 242 439.9 L 241.3 443 L 239.6 441.6 Z", "hair", 24, "head", .65),
        s("S13 front crown side tone", "M 240.3 433.5 L 246.4 429.7 L 250.4 429.8 L 251.4 439.8 L 248.4 439 L 242.3 439.5 L 241.6 441.7 L 240.2 441 Z", "hair_shade", 25, "head"),
        s("S13 front screen left brow", "M 243.9 442.6 C 246.4 442.2 248.8 442.3 250.9 442.5 L 250.8 443.8 L 243.9 444.1 Z", "ink", 27, "face"),
        s("S13 front screen right brow", "M 257.1 442.8 C 259.1 442.7 262.1 443 264.1 443.6 L 263.8 444.9 L 257.2 444.2 Z", "ink", 27, "face"),
        s("S13 front screen left weighted eye", "M 244.5 446 L 250.8 445.5 L 250.9 447.1 C 249.6 449.2 246.2 449.5 244.8 447.8 Z", "ink", 28, "face"),
        s("S13 front screen right weighted eye", "M 257.6 446.6 L 264 446.7 L 263.9 448.6 C 262.5 450.2 259.3 450.2 258 448.6 Z", "ink", 28, "face"),
        stroke("S13 front nose bridge behind wheel", "M 254.2 447.5 L 253.3 450.6", 29, "face", .35),
    ]


_FAMILIES = {
    251: (profile251, [249, 252], "left_driver_profile", [478., 451.], [490., 457.],
          {"visible_near": [466.5, 440.]},
          {"crown": [480.5, 415.5], "chin": [475., 455.], "neck": [481., 455.]}),
    253: (turned253, [253, 253], "left_driver_turn_mirror_crossing", [432., 456.], [441., 460.],
          {"visible_near": [422.7, 445.]},
          {"crown": [435., 422.2], "chin_inferred_behind_mirror": [427., 459.], "neck": [435., 459.]}),
    254: (pillar254, [254, 255], "oblique_driver_pillar_crossing", [405., 456.], [412., 463.],
          {"visible_near_before_pillar": [397., 447.]},
          {"crown": [408.7, 426.7], "chin_inferred_behind_mirror": [401., 461.], "neck": [407., 461.]}),
    257: (windshield257, [256, 257], "oblique_frontal_driver_windshield", [312., 455.], [314., 464.],
          {"far": [302.4, 446.9], "near": [316., 447.4]},
          {"crown_inferred_under_roof_haze": [309., 427.3], "chin_inferred_behind_wheel": [312., 459.2], "neck": [312., 463.]}),
    259: (front259, [258, 261], "near_front_driver_windshield", [254., 455.], [255., 465.],
          {"screen_left": [247.7, 447.4], "screen_right": [260.8, 448.]},
          {"crown_inferred_under_roof_haze": [253.5, 428.9], "chin_inferred_behind_wheel": [254.6, 459.2], "neck": [254., 463.]}),
}


def _supported_frame(frame):
    return (not isinstance(frame, bool) and isinstance(frame, (int, float))
            and math.isfinite(frame) and int(frame) == frame)


def get_absence_spec(shot_id, frame):
    """Affirmative source absence evidence, distinct from unsupported artwork."""
    if not _supported_frame(frame):
        return None
    return absence_at(shot_id, int(frame))


def get_pose_spec(shot_id, frame):
    if not _supported_frame(frame):
        return None
    shot_id = "V01_"+shot_id if shot_id in ("S02", "S13") else shot_id
    if shot_id != "V01_S13" or not 249 <= frame <= 261:
        return None
    frame = int(frame)
    evidence = receipt_at(shot_id, frame)
    canonical = evidence["canonical_frame"]
    factory, frames, view, head_pivot, body_pivot, eyes, landmarks = _FAMILIES[canonical]
    return {
        "factory": factory, "drawing_id": "owner_s13_cabin_view_"+str(canonical),
        "reference_frame": canonical, "frames": list(frames), "view": view,
        "expression": ("weighted_single_visible_eye_closed_mouth" if canonical == 251
                       else "weighted_road_gaze_mouth_hidden_by_native_occluder"),
        "head_pivot": list(head_pivot), "body_pivot": list(body_pivot),
        "eye_centres_canvas": {name: list(point) for name, point in eyes.items()},
        "head_landmarks_canvas": {name: list(point) for name, point in landmarks.items()},
        "contact_landmarks_canvas": {}, "contact_groups": {}, "contact_layers": {},
        "contact_binding_status": "NO_VISIBLE_SURFACE_CONTACT", "native_plane_contacts": [],
        "support_status": "HEAD_NECK_COLLAR_ONLY_SEATED_SUPPORT_AND_NATIVE_CABIN_OCCLUSION_PENDING",
        "gaze_status": "SOURCE_WEIGHTED_LIDS_FORWARD_IN_CAR_COORDINATES_NO_ADDED_IRIS_OR_BLINK",
        "depth_anchor": "driver_seat", "native_parent_anchor": "V01_E46_ROOT",
        "native_dependencies": ["driver_seat", "roof", "driver_side_window", "windshield",
                                "driver_mirror", "driver_A_pillar", "steering_wheel", "dashboard"],
        "measured_placement": placement_at(shot_id, frame), "placement_evidence": evidence,
        "source_sha256": SOURCE_SHA256,
        "source_observed_occluders": evidence["source_observed_occluders"],
        "native_contact_binding_checked": False, "contact_pass": False,
        "native_occlusion_checked": False, "native_visual_pass": False, "native_motion_pass": False,
        "production_activation": False,
        "warning": "Five source-view drawings plus uniform similarity placement. No anatomical 3D reconstruction or native quality pass is claimed. Hidden skull/neck continuations require actual roof, mirror, pillar, wheel, glass and dashboard occlusion. No hands or hidden mouth expression are inferred; haze and scene fade must come from the environment/finishing.",
    }
