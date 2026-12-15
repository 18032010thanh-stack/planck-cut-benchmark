"""V02 opening caller, authored editable curves from exact source F0.

Only the shape/stroke data convention is shared with V01. This module imports
no V01 pose, timeline, scene, source raster, mask, or generated image. The
phone is a separate native prop requirement; it is not painted into the actor.
F0 is the sole authored pose. Later observed exposures are recorded separately
and cannot silently select this drawing. Native material, contact, support and
motion acceptance are pending the V02 environment and actual render.
"""
from __future__ import annotations

from .artwork_r01 import shape, stroke

SOURCE_SHA256 = "e2dae0b453dad537dc5bcff0ef87b1f383dec882cb08cb80776433eaa86528f6"
REVISION = "CAR_V02_PASSENGER_OPENING_R01_F000_NATIVE_REVIEW_PENDING"
CANVAS = (540, 960)
AVAILABLE_CANONICAL_FRAMES = [0]

# Median5x5 display samples from interior flat regions of exact source F0.
# These are V02 display targets, not V01 inverse-material values. The native
# V02 view/lighting must be calibrated independently before appearance passes.
PALETTE = {
    "ink": "020000", "skin": "DE977B", "skin_lit": "D8A48D",
    "skin_shade": "D8A18D", "hair": "2F1911", "hair_shade": "26130A",
    "red": "D72900", "red_shade": "C20D00", "red_collar": "DD2900",
    "grey": "595959", "grey_lit": "6C6C6C", "white": "F4F4F2",
}


def opening_caller_f000():
    """One independently authored phone-to-ear pose in source canvas space.

    The visible trouser legs leave the bottom crop. Their continuation below
    y960 is inferred solely to avoid a fabricated edge; feet are not authored.
    Hands remain separate editable groups for later actual prop depth binding.
    """
    s = shape
    return [
        s("V02 caller cropped trousers", "M 299 783 C 330 808 388 826 428 806 L 437 1100 L 363 1100 L 350 865 Q 344 849 337 848 L 322 1100 L 277 1100 Z", "grey", 1, "legs", 6.2),
        s("V02 caller left trouser light plane", "M 300 792 C 321 808 342 814 365 818 L 378 858 L 375 1100 L 364 1100 L 350 866 Q 344 848 337 848 L 322 1100 L 284 1100 Z", "grey_lit", 2, "legs"),
        s("V02 caller hanging hand", "M 262 742 L 279 747 L 279 754 Q 283 756 284 763 L 281 768 L 278 763 L 276 757 L 272 755 L 273 768 L 280 776 L 277 781 L 269 773 L 265 761 L 266 776 L 273 785 L 270 790 L 262 780 Q 258 768 260 753 Z", "skin_lit", 3, "free_hand", 2.0),
        stroke("V02 caller hanging finger fold", "M 267 751 L 270 764 L 275 772", 3.2, "free_hand", .95),
        s("V02 caller standing hoodie torso", "M 309 524 L 283 536 Q 277 539 277 554 L 299 662 L 299 780 Q 302 805 341 816 Q 387 830 428 809 L 441 624 L 425 546 L 406 517 L 387 518 Z", "red", 5, "body", 6.6),
        s("V02 caller hanging sleeve", "M 283 538 Q 276 539 274 554 L 253 722 Q 249 737 260 744 Q 269 750 281 749 Q 290 748 294 734 L 299 654 L 298 580 Z", "red", 5.5, "free_arm"),
        stroke("V02 caller hanging sleeve visible outline", "M 283 538 Q 276 539 274 554 L 253 722 Q 249 737 260 744 Q 269 750 281 749 Q 290 748 294 734 L 297 684", 5.6, "free_arm", 6.4),
        s("V02 caller front hoodie red plane", "M 367 580 L 389 572 L 395 601 L 416 596 L 437 620 L 426 806 Q 405 819 372 817 L 362 749 L 361 669 Z", "red_shade", 6, "body"),
        s("V02 caller hanging sleeve shadow", "M 277 566 L 280 614 L 273 671 L 261 737 Q 266 744 276 744 L 286 683 L 288 614 Z", "red_shade", 6.2, "free_arm"),
        stroke("V02 caller hanging sleeve interior crease", "M 291 621 Q 289 665 292 704", 7, "free_arm", 1.2),
        s("V02 caller visible neck", "M 318 509 L 389 505 L 391 527 Q 376 544 349 550 Q 329 548 320 534 Z", "skin_lit", 10, "neck", 4.0),
        s("V02 caller neck side plane", "M 327 526 Q 345 537 359 536 L 355 548 Q 338 548 328 539 Z", "skin_shade", 11, "neck"),
        s("V02 caller folded hood collar", "M 309 520 L 319 519 Q 321 536 345 548 Q 370 542 390 524 L 390 510 L 407 505 L 425 538 Q 412 560 389 570 L 343 588 Q 318 581 308 560 Q 301 543 309 520 Z", "red_collar", 12, "collar", 3.5),
        s("V02 caller collar left shadow", "M 310 525 L 319 524 Q 323 541 343 549 L 347 571 L 335 578 L 326 567 L 326 552 Q 315 546 310 535 Z", "red_shade", 13, "collar"),
        s("V02 caller dark collar throat", "M 340 544 L 355 548 L 346 572 Z", "ink", 14, "collar"),
        s("V02 caller collar right shadow", "M 358 552 L 391 535 L 412 525 L 417 539 Q 402 552 380 562 L 350 578 Z", "red_shade", 14.1, "collar"),
        stroke("V02 caller collar fold", "M 350 584 Q 394 571 425 546", 15, "collar", 1.6),
        s("V02 caller screen-left ear", "M 288 446 Q 279 441 283 456 Q 285 470 292 473 L 296 469 Z", "skin_lit", 20, "head", 3.0),
        s("V02 caller screen-right ear glimpse", "M 404 444 Q 414 437 417 448 L 419 477 Q 417 487 410 489 Z", "skin", 20, "head", 2.8),
        s("V02 caller front-threequarter face", "M 288 410 L 326 407 L 344 414 L 363 404 L 404 401 L 409 447 L 411 492 Q 409 507 388 523 Q 365 538 347 537 Q 322 530 298 501 L 290 461 Z", "skin", 22, "head", 4.6),
        s("V02 caller face left plane", "M 291 412 L 326 410 L 344 417 L 349 534 Q 324 527 301 499 L 293 459 Z", "skin_lit", 23, "head"),
        s("V02 caller angular crown", "M 279 389 L 303 352 L 383 342 L 414 366 L 412 429 L 407 435 L 404 400 L 363 403 L 344 413 L 326 407 L 287 411 L 289 443 L 283 443 Z", "hair", 24, "head", 6.4),
        s("V02 caller crown right plane", "M 372 348 L 410 369 L 408 425 L 404 397 L 363 400 L 345 409 L 343 383 Z", "hair_shade", 25, "head"),
        s("V02 caller left brow", "M 296 440 Q 310 439 325 442 L 333 441 Q 337 443 334 446 Q 320 449 299 444 L 294 445 Q 292 444 296 440 Z", "ink", 27, "face"),
        s("V02 caller right brow", "M 361 429 Q 377 426 392 428 Q 397 428 401 432 L 402 434 Q 387 430 362 434 Q 357 434 361 429 Z", "ink", 27, "face"),
        s("V02 caller left weighted eye", "M 304 450 Q 319 449 334 450 Q 341 451 338 459 Q 336 466 326 467 Q 313 467 308 461 L 307 454 L 303 454 Q 300 452 304 450 Z", "ink", 28, "face"),
        s("V02 caller right weighted eye", "M 360 445 Q 379 442 396 445 Q 401 446 400 453 L 398 459 Q 384 458 368 464 L 365 463 L 369 459 Q 366 456 367 451 L 361 452 Q 357 450 360 445 Z", "ink", 28, "face"),
        s("V02 caller small nose underside", "M 336 487 Q 347 492 359 486 Q 350 495 336 487 Z", "ink", 29, "face"),
        s("V02 caller F0 grin opening", "M 318 491 Q 323 487 332 491 Q 353 497 374 488 Q 383 484 386 489 Q 388 499 379 506 Q 360 515 335 511 Q 319 509 317 499 Q 315 493 318 491 Z", "ink", 30, "face"),
        s("V02 caller F0 grin teeth", "M 322 493 Q 343 501 378 491 Q 381 500 373 504 Q 354 511 332 506 Q 321 505 322 493 Z", "white", 31, "face"),
        s("V02 caller grin left tooth notch", "M 320 494 L 332 503 L 327 502 L 321 499 Z", "ink", 31.1, "face"),
        s("V02 caller grin right tooth notch", "M 378 494 L 369 502 L 372 501 L 379 498 Z", "ink", 31.1, "face"),
        s("V02 caller raised phone hand", "M 431 438 Q 442 445 447 455 Q 450 470 452 489 L 431 490 Q 432 481 431 470 Q 429 464 422 460 L 419 456 Q 419 450 425 452 L 435 457 L 440 463 Q 437 451 424 448 L 421 446 Q 423 439 427 436 Z", "skin_lit", 35, "phone_hand", 2.4),
        s("V02 caller raised hand side plane", "M 441 453 Q 448 466 449 487 L 443 487 L 440 468 L 432 458 L 426 454 Z", "skin", 36, "phone_hand"),
        stroke("V02 caller phone finger fold", "M 424 449 Q 436 452 440 461", 37, "phone_hand", 1.1),
        s("V02 caller raised phone sleeve", "M 412 503 Q 422 491 445 495 L 464 501 L 543 629 Q 551 640 535 643 Q 509 650 487 644 L 451 633 L 426 578 Z", "red", 40, "phone_arm"),
        stroke("V02 caller raised sleeve visible outline", "M 412 503 Q 422 491 445 495 L 464 501 L 543 629 Q 551 640 535 643 Q 509 650 487 644 L 451 633", 40.1, "phone_arm", 6.4),
        s("V02 caller raised sleeve red plane", "M 444 501 L 461 506 L 533 628 Q 537 636 524 640 L 512 642 L 507 627 L 475 570 Z", "red_shade", 41, "phone_arm"),
        s("V02 caller shoulder-to-elbow tapered seam", "M 409 504 L 415 501 Q 435 554 461 615 L 455 605 Q 427 552 409 504 Z", "ink", 42, "phone_arm"),
    ]


def get_pose_spec(shot_id, frame):
    """Return F0 only; unmeasured holds never expand an authored still."""
    if shot_id != "V02_S01" or isinstance(frame, bool) or frame != 0:
        return None
    return {
        "factory": opening_caller_f000,
        "drawing_id": "v02_passenger_red_hoodie_call_f000",
        "role": "passenger_red_hoodie",
        "source_sha256": SOURCE_SHA256,
        "reference_frame": 0, "frames": [0, 0], "palette": dict(PALETTE),
        "view": "standing_front_threequarter_phone_at_screen_right_ear",
        "expression": "weighted_open_eyes_toothy_grin",
        "head_pivot": [347., 537.], "body_pivot": [359., 807.],
        "eye_centres_canvas": {"screen_left": [322., 458.], "screen_right": [383., 453.]},
        "head_landmarks_canvas": {"crown": [343., 347.], "chin": [347., 537.], "neck": [349., 548.]},
        "contact_landmarks_canvas": {
            "phone_index_edge": [423.0, 447.6],
            "phone_middle_edge": [422.5, 456.6],
            "phone_wrist": [441.0, 489.5],
            "free_wrist": [270.0, 747.0],
        },
        "contact_groups": {"phone_index_edge": "phone_hand", "phone_middle_edge": "phone_hand", "phone_wrist": "phone_hand", "free_wrist": "free_hand"},
        "contact_layers": {"phone_index_edge": 35., "phone_middle_edge": 35., "phone_wrist": 35., "free_wrist": 3.},
        "anatomical_landmarks_canvas": {
            "phone_shoulder": [416., 536.], "phone_elbow": [511., 623.], "phone_wrist": [441., 489.5],
            "free_shoulder": [288., 550.], "free_elbow": [274., 661.], "free_wrist": [270., 747.],
        },
        "native_dependencies": ["V02_OPENING_CALLER_SUPPORT_LOCATOR", "V02_OPENING_CALLER_PHONE_CASE"],
        "native_dependency_names_are_integration_requirements_not_existing_object_claims": True,
        "phone_prop_registration": {
            "kind": "NATIVE_THIN_BEVELED_CASE_NOT_ACTOR_ARTWORK",
            "observed_visible_case_quad_canvas": [[411.5, 438.0], [419.0, 436.5], [424.0, 489.5], [416.5, 492.0]],
            "phone_ear_contact_candidate_canvas": [413.5, 465.0],
            "hidden_case_width_and_depth_inferred": True,
            "contact_status": "SOURCE_PROJECTED_MARKERS_REQUIRE_ACTUAL_NATIVE_SURFACE_RAYS",
            "hidden_thumb_not_invented": True,
        },
        "support_status": "FEET_OFFSCREEN_NO_INVENTED_FOOT_POSE_NATIVE_GROUND_SUPPORT_PENDING",
        "gaze_status": "WEIGHTED_LID_SOURCE_STATE_NO_IRIS_TARGET_CLAIM",
        "measured_placement": {"scale": 1., "rotation_degrees": 0., "translation_canvas": [0., 0.], "pivot_canvas": [0., 0.]},
        "pose_diagnostic_only": True,
        "native_visual_pass": False, "native_contact_pass": False, "native_motion_pass": False,
        "warning": "F0 source drawing only. Separate phone registration, metric arm/cuff continuity, native palette, actual prop collision/occlusion and crop support require a V02 canary. Later S01 source exposures are not implemented by this factory.",
    }
