"""Observed S08 driver and S14 passenger-facing owner cabin views.

S08 has one visible head/grip family. S14 has a different turned skull and
an exact two-frame blink. Roof, windshield, dashboard and wheel provide
native occlusion. Hidden torsos are short continuations, not invented full
bodies. Vehicle parenting is required before these are activated, so the
S08 drawing follows the same shutter samples as the car.
"""
from __future__ import annotations

from .artwork_r01 import shape,stroke

SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
# Actual source skin pixels that also strike the unchanged native prop.
# Original outer-finger landmarks miss at these exact source exposures.
# This changes pressure witnesses only; it does not move or redraw the hand.
_SUPPORTED_CONTACT_PADS_R11 = {145: [337.0, 456.5], 146: [337.75, 458.25], 147: [338.25, 460.25], 150: [331.75, 451.25], 151: [335.25, 452.5], 152: [336.25, 453.25], 153: [337.5, 454.25], 154: [337.5, 455.0], 155: [337.25, 455.5], 170: [336.5, 457.0], 171: [336.0, 458.25], 172: [335.25, 459.0]}

AVAILABLE_CANONICAL_FRAMES=[162,273]


def driver162():
    s=shape
    return [
        s("S08 driver neck continuation behind wheel","M 318 448 L 332 447 L 334 460 L 319 461 Z","skin",1,"neck",.7),
        s("S08 driver hoodie fragment behind dash","M 314 451 L 326 449 L 339 453 L 350 460 L 347 467 L 315 468 Z","red",3,"body",1.0),
        s("S08 driver visible cuff","M 340 454 L 347 456 L 350 460 L 347 463 L 341 461 Z","red",5,"wheel_arm",1.0),
        s("S08 fresh mild three quarter head","M 310 434 L 317 434 L 321 435 L 326 433 L 331 432 L 332 442 L 335 441 C 338 442 338 447 334 450 L 332 453 L 322 456 L 314 454 L 311 448 L 309 440 Z","skin",22,"head",1.0),
        s("S08 driver face side plane","M 311 435 L 317 435 L 321 437 L 320 454 L 315 453 L 312 447 L 310 441 Z","skin_shade",23,"head"),
        s("S08 cropped crown behind roof","M 307 426 L 314 419 L 331 419 L 338 427 L 335 442 L 332 441 L 331 433 L 325 434 L 321 435 L 317 434 L 311 435 L 310 441 L 307 438 Z","hair",24,"head",1.1),
        s("S08 cropped crown side tone","M 308 427 L 315 421 L 320 422 L 319 433 L 311 434 L 309 439 Z","hair_shade",25,"head"),
        s("S08 near road gaze brow","M 313 438 L 319 436 L 320 438 L 313 440 Z","ink",27,"face"),
        s("S08 far road gaze brow","M 324 436 C 327 435 330 435 331 437 L 325 438 Z","ink",27,"face"),
        s("S08 near weighted eye","M 313 442 L 319 440 L 319 443 C 318 446 314 447 313 445 Z","ink",28,"face"),
        s("S08 far weighted eye","M 324 440 L 330 439 L 330 442 C 328 445 325 444 324 442 Z","ink",28,"face"),
        stroke("S08 nose bridge","M 322 443 L 321 447",29,"face",.45),
        stroke("S08 small source closed smile","M 318 451 C 322 452 326 452 329 449",30,"face",.65),
        s("S08 visible fingers over wheel","M 331 451 C 334 450 336 453 338 454 L 341 455 L 343 457 L 343 460 L 341 460 L 340 457 L 340 460 L 338 461 L 337 457 L 336 460 L 334 459 L 334 455 L 332 457 L 330 455 Z","skin",36,"wheel_hand",.8),
        stroke("S08 steering thumb crease","M 334 452 L 336 455",37,"wheel_hand",.4),
    ]


def turned_driver273(frame):
    s=shape
    rows=[
        s("S14 owner neck continuation","M 301 495 L 317 493 L 315 507 L 306 510 L 299 506 Z","skin",1,"neck",.9),
        s("S14 owner visible red collar fragment","M 294 500 L 304 501 L 312 505 L 312 511 L 293 511 Z","red",3,"body",1.0),
        s("S14 owner turned near ear","M 336 475 C 344 471 347 475 344 483 L 341 487 L 336 486 Z","skin",20,"head",1.2),
        s("S14 owner fresh companion-facing skull","M 290 466 L 298 465 L 307 467 L 312 463 L 330 462 L 331 472 L 336 472 L 337 478 L 341 477 L 343 482 L 340 490 L 325 494 L 308 502 L 300 500 L 295 493 L 292 483 Z","skin",22,"head",1.35),
        s("S14 owner turned face side tone","M 291 467 L 299 467 L 307 469 L 308 500 L 301 499 L 296 492 L 293 481 Z","skin_shade",23,"head"),
        s("S14 owner crown cropped by native roof","M 287 451 L 300 440 L 336 440 L 347 452 L 343 474 L 336 475 L 336 472 L 331 472 L 330 462 L 312 464 L 307 468 L 299 465 L 291 467 L 292 477 L 288 476 Z","hair",24,"head",1.6),
        s("S14 owner crown side plane","M 288 452 L 301 441 L 308 442 L 307 465 L 299 464 L 291 465 L 290 474 Z","hair_shade",25,"head"),
        s("S14 owner far horizontal brow","M 292 475 L 304 475 L 304 477 L 292 477 Z","ink",27,"face"),
        s("S14 owner near turned brow","M 312 473 C 319 471 325 471 328 473 L 328 475 C 322 474 316 475 311 475 Z","ink",27,"face"),
        stroke("S14 owner nose bridge","M 302 484 L 300 489",29,"face",.65),
        s("S14 owner source grin","M 300 492 C 306 494 314 492 322 490 C 326 489 327 492 324 495 C 318 500 309 503 303 500 C 300 498 299 495 300 492 Z","ink",30,"face"),
        s("S14 owner source white teeth","M 302 494 C 308 496 316 493 323 492 L 322 495 C 316 499 309 501 304 498 Z","white",31,"face"),
    ]
    if frame in (266,267):
        eyes=[
            s("S14 owner exact far blink","M 292 480 C 296 484 301 483 304 480 C 303 486 296 488 292 482 Z","ink",28,"face"),
            s("S14 owner exact near blink","M 312 478 C 316 482 322 482 325 477 C 325 484 317 486 312 481 Z","ink",28,"face"),
        ]
    else:
        eyes=[
            s("S14 owner far weighted lid","M 292 479 L 304 479 L 303 482 C 301 485 296 484 294 483 Z","ink",28,"face"),
            s("S14 owner near weighted lid","M 312 477 L 325 475 L 325 478 L 323 478 C 321 483 316 483 312 481 Z","ink",28,"face"),
        ]
    return rows+eyes


def get_pose_spec(shot_id,frame):
    from .owner_cabin_source_tracks_r03 import placement_at,receipt_at
    if shot_id=="V01_S08" and 142<=frame<=185:
        spec={"factory":driver162,"drawing_id":"owner_s08_road_driver_hold",
            "reference_frame":162,"frames":[142,185],"view":"mild_threequarter_driver_front",
            "expression":"weighted_road_gaze_small_closed_smile","head_pivot":[324,453],"body_pivot":[332,459],
            "eye_centres_canvas":{"near":[316,443],"far":[327,442]},
            "head_landmarks_canvas":{"visible_crown":[322,426],"chin":[322,456],"neck":[325,459]},
            "contact_landmarks_canvas":{"visible_wheel_grip":[337,456]},
            "contact_groups":{"visible_wheel_grip":"wheel_hand"},"contact_layers":{"visible_wheel_grip":36},
            "contact_binding_status":"EXPLICIT_NATIVE_PLANE_CONTACTS",
            "native_plane_contacts":[{"landmark":"visible_wheel_grip","group":"wheel_hand","clearance_m":.0015,
                "surface":{"owner_root":"V01_E46_ROOT","source_part_contains":"/steering-wheel-rim_"}}],
            "support_status":"LOWER_TORSO_AND_LEGS_HIDDEN_BY_DASH_NATIVE_SEAT_AND_GRIP_SUPPORT_PENDING",
            "gaze_status":"SOURCE_HEAVY_LID_DRIVER_ROAD_CONTEXT_NO_SEPARATE_IRIS_TARGET"}
    elif shot_id=="V01_S14" and 264<=frame<=276:
        spec={"factory":lambda:turned_driver273(frame),"drawing_id":"owner_s14_companion_turn_"+("blink" if frame in (266,267) else "grin"),
            "reference_frame":273,"frames":[264,276],"view":"driver_left_threequarter_toward_companion",
            "expression":"eyes_closed_grin" if frame in (266,267) else "weighted_lids_grin",
            "head_pivot":[308,500],"body_pivot":[307,508],
            "eye_centres_canvas":{"far":[298,481],"near":[319,479]},
            "head_landmarks_canvas":{"crown":[318,448],"chin":[307,502],"neck":[308,507]},
            "contact_landmarks_canvas":{},"contact_groups":{},"contact_layers":{},
            "contact_binding_status":"NO_VISIBLE_SURFACE_CONTACT",
            "support_status":"VISIBLE_HEAD_AND_SMALL_COLLAR_ONLY_NATIVE_SEAT_OCCLUSION_PENDING",
            "gaze_status":"SOURCE_HEAD_TURN_TOWARD_COMPANION_AND_BLINK266267_NO_ADDED_PUPILS"}
    else:
        return None
    if shot_id=="V01_S08" and frame in (142,143):
        from .s08_fade_entry_r04 import placement_at as entry_placement,receipt_at as entry_receipt
        placement=entry_placement(frame);evidence=entry_receipt(frame)
    else:
        placement=placement_at(shot_id,frame);evidence=receipt_at(shot_id,frame)
    spec.update(depth_anchor="driver_seat",native_parent_anchor="V01_E46_ROOT",
        measured_placement=placement,placement_evidence=evidence,
        source_sha256=SOURCE_SHA256,native_dependencies=["driver_seat","windshield","roof","dashboard","steering_wheel"],
        native_visual_pass=False,native_motion_pass=False,
        warning="Native vehicle parenting is required for shutter-time motion. Source registration is not an anatomy, glass, roof, wheel contact or native visual acceptance. Hidden body continuations and dissolved early placement remain limited evidence.")
    if shot_id == "V01_S08" and frame in _SUPPORTED_CONTACT_PADS_R11:
        spec["contact_landmarks_canvas"]["visible_wheel_grip"] = list(_SUPPORTED_CONTACT_PADS_R11[frame])
        spec["contact_pad_evidence_r11"] = {
            "kind": "SOURCE_SKIN_INTERIOR_PRESSURE_WITNESS_ON_ACTUAL_STEERING_RIM",
            "frame": frame, "source_sha256": SOURCE_SHA256,
            "source_artwork_and_placement_unchanged": True,
            "native_visual_or_motion_pass": False}
    if shot_id == "V01_S08" and frame in (148, 149):
        from .s08_entry_grip_art_r11 import articulate, placement, evidence
        grip_pose = placement(frame)
        spec["factory"] = lambda: articulate(driver162(), frame)
        spec["drawing_id"] += "_native_entry_rim_r11_f"+str(int(frame))
        spec["contact_landmarks_canvas"]["visible_wheel_grip"] = grip_pose["pressure_marker_canvas"]
        spec["native_grip_articulation_r11"] = evidence(frame)
    if shot_id == "V01_S08" and 173 <= frame <= 185:
        from .s08_late_grip_art_r11 import articulate, placement, evidence
        grip_pose = placement(frame)
        spec["factory"] = lambda: articulate(driver162(), frame)
        spec["drawing_id"] += "_native_rim_r11_f"+str(int(frame))
        spec["contact_landmarks_canvas"]["visible_wheel_grip"] = grip_pose["pressure_marker_canvas"]
        spec["native_grip_articulation_r11"] = evidence(frame)
    if shot_id == "V01_S08" and 142 <= frame <= 185:
        spec["native_s08_source_registration_r16"] = True
    return spec
