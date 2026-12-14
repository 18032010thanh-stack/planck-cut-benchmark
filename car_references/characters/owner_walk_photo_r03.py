"""Fresh owner walk and rear-photo pose keys from V01 F66 and F102.

Only source-visible anatomy is drawn. S03 has a forward lifted shoe and
an occluded supporting leg; S05 has two separately drawn crouched legs.
Source geometry is authored as curves, never rasterized into the scene.
The keys do not automatically claim every intervening source frame.
"""
from __future__ import annotations

from .artwork_r01 import shape,stroke

SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"


def walk66_body():
    s=shape
    return [
        s("S03 obscured far trouser leg","M 276 571 L 289 582 L 292 632 L 281 687 L 264 695 L 254 674 L 258 617 L 258 580 Z","grey",1,"far_leg",3.0),
        s("S03 forward stride continuous trouser leg","M 281 572 L 304 574 L 322 621 L 350 675 L 355 685 L 335 708 L 321 708 L 307 677 L 294 641 L 289 607 L 278 592 Z","grey_lit",2,"near_leg",3.0),
        s("S03 forward lifted shoe","M 335 700 L 355 681 L 365 677 C 373 679 383 685 389 691 L 382 704 C 373 714 360 720 346 721 L 332 720 L 324 713 Z","shoe",3,"near_foot",3.1),
        s("S03 shoe upper shadow","M 334 700 L 350 687 L 353 691 L 341 703 L 338 710 L 329 714 L 325 712 Z","grey",4,"near_foot"),
        s("S03 relaxed swinging hand","M 351 535 C 356 533 363 537 368 542 L 373 550 C 374 553 372 555 370 553 L 365 546 L 367 553 C 367 555 365 556 363 554 L 359 547 L 360 553 C 360 555 357 555 356 553 L 353 546 C 349 545 348 540 351 535 Z","skin",4,"free_hand",1.8),
        s("S03 continuous torso and walking sleeves","M 249 477 L 266 467 L 296 468 L 311 481 L 320 505 L 338 521 L 356 534 L 349 547 L 328 532 L 309 516 L 304 579 C 287 584 263 584 252 577 L 246 553 C 235 548 227 539 226 531 L 232 509 L 240 488 Z","red",5,"body",3.2),
        s("S03 torso broad side plane","M 273 484 L 281 488 L 279 579 L 254 576 L 250 553 L 263 553 L 268 533 Z","red_shade",6,"body"),
        s("S03 swinging sleeve shade","M 309 492 L 319 510 L 338 528 L 353 537 L 349 544 L 330 530 L 310 513 Z","red_shade",6.1,"body"),
        s("S03 lower near phone sleeve","M 240 506 L 249 510 L 246 526 C 247 533 252 538 260 543 L 254 558 L 243 557 C 234 548 226 538 226 532 L 231 518 Z","red",7,"phone_arm"),
        s("S03 near sleeve inner shade","M 242 509 L 246 516 L 241 531 L 248 542 L 254 544 L 252 553 L 244 551 L 236 539 L 234 530 Z","red_shade",8,"phone_arm"),
        stroke("S03 near sleeve visible contour","M 240 506 L 234 526 C 233 532 235 538 242 543 M 252 556 L 244 557 C 236 549 229 540 227 535",9,"phone_arm",2.1),
        s("S03 sleeve cuff around hand","M 249 543 C 255 541 261 544 264 548 L 259 562 L 250 560 L 246 554 Z","ink",10,"phone_arm"),
        s("S03 connected front neck","M 267 455 L 298 454 L 299 464 C 293 473 284 477 274 469 L 267 463 Z","skin",11,"neck",1.7),
        s("S03 neck side plane","M 270 462 L 283 466 L 285 472 L 276 469 Z","skin_shade",12,"neck"),
        s("S03 standing hood collar","M 252 456 L 265 450 L 270 456 L 268 460 C 275 470 287 475 299 461 L 299 452 L 305 455 L 310 467 L 307 480 C 300 486 289 486 280 487 C 267 485 255 481 251 473 Z","red",13,"collar",2.0),
        s("S03 collar folded side","M 253 458 L 264 455 L 268 463 C 274 471 281 473 285 475 L 280 483 L 269 480 L 258 473 Z","red_shade",14,"collar"),
        s("S03 collar black opening","M 266 460 C 275 467 286 471 299 460 L 297 468 L 286 476 L 279 473 L 268 466 Z","ink",15,"collar"),
        s("S03 low phone grip palm","M 251 549 C 256 546 261 547 266 550 L 272 551 C 277 552 277 556 272 556 L 263 554 L 260 556 L 271 560 C 275 562 273 565 270 564 L 260 561 L 271 566 C 274 568 271 571 269 570 L 258 566 L 263 571 C 266 574 264 576 262 574 L 253 568 C 247 565 248 554 251 549 Z","skin",36,"phone_fingers_near",1.8),
        s("S03 palm side tone","M 252 550 L 258 550 L 256 560 L 259 566 L 253 563 C 251 561 251 556 252 550 Z","skin_shade",37,"phone_fingers_near"),
    ]


def walk66_head():
    s=shape
    return [
        s("S03 near ear","M 253 427 C 246 424 246 430 248 436 C 250 441 253 443 257 442 Z","skin",20,"head",1.8),
        s("S03 far ear","M 302 426 C 309 423 311 429 308 436 L 302 441 L 299 438 Z","skin",20,"head",1.8),
        s("S03 source front skull","M 257 413 L 277 413 L 283 416 L 290 413 L 303 413 L 305 437 L 302 450 C 298 456 291 462 283 464 C 274 463 262 455 257 450 L 253 434 Z","skin",22,"head",2.0),
        s("S03 face side tone","M 257 414 L 276 414 L 282 417 L 283 463 C 273 461 262 454 258 449 L 254 435 Z","skin_shade",23,"head"),
        s("S03 angular source front crown","M 246 401 L 256 390 L 296 390 L 307 401 L 304 426 L 302 426 L 301 413 L 290 413 L 283 416 L 277 413 L 257 413 L 257 427 L 251 427 Z","hair",24,"head",2.4),
        s("S03 crown side tone","M 247 402 L 257 391 L 267 391 L 269 412 L 257 413 L 255 425 L 252 426 Z","hair_shade",25,"head"),
        s("S03 near raised brow","M 260 424 C 265 420 273 418 280 419 L 280 421 C 272 420 265 423 260 426 Z","ink",27,"face"),
        s("S03 far raised brow","M 291 419 C 297 417 303 419 307 423 L 306 425 C 301 422 297 421 291 422 Z","ink",27,"face"),
        s("S03 near weighted eye","M 262 429 L 279 429 L 279 433 L 276 435 C 272 440 265 438 263 436 Z","ink",28,"face"),
        s("S03 far weighted eye","M 290 428 L 305 428 L 304 433 L 301 436 C 296 438 291 436 290 433 Z","ink",28,"face"),
        s("S03 source grin opening","M 270 444 C 279 446 287 447 295 443 C 298 441 301 442 299 447 C 294 455 276 456 270 449 Z","ink",30,"face"),
        s("S03 source grin teeth","M 273 446 C 281 449 290 448 296 445 L 295 449 C 288 452 279 452 274 449 Z","white",31,"face"),
    ]


def rear_photo102():
    s=shape
    return [
        s("S05 cropped far crouched leg","M -24 593 L 23 595 L 16 619 L 25 676 C 19 684 11 690 -4 694 L -23 680 Z","grey",1,"far_leg",3.5),
        s("S05 cropped far shoe","M -22 672 L -7 670 L 16 673 L 22 677 L 18 686 L -2 697 L -21 697 Z","shoe",2,"far_foot",3.8),
        s("S05 forward crouched shoe","M 43 667 L 88 647 L 101 647 C 109 651 117 658 117 664 L 115 676 C 102 686 75 694 51 696 L 44 691 L 42 677 Z","shoe",3,"near_foot",4.3),
        s("S05 forward bent thigh and shin","M -25 591 L 16 578 L 48 563 C 66 555 94 565 109 571 L 109 591 L 104 623 L 102 647 C 98 662 72 674 49 676 C 42 675 38 670 38 662 L 37 649 L 54 634 L 60 613 C 45 617 25 623 2 624 L -23 615 Z","grey_lit",5,"near_leg",4.0),
        stroke("S05 visible knee and thigh crease","M 1 622 C 26 621 45 615 60 611 L 77 594 L 94 581",6,"near_leg",2.5),
        s("S05 continuous rear torso and bent camera sleeve","M -25 431 L 13 428 C 36 433 57 443 69 453 L 72 474 L 87 488 L 91 467 C 94 458 106 458 114 465 C 118 469 117 480 114 493 L 111 517 C 107 533 99 537 87 533 L 67 525 L 60 519 L 47 542 L 48 567 L 53 584 L 9 596 L -23 604 Z","red",8,"body",4.5),
        s("S05 lower rear torso cloth plane","M -20 476 L 31 471 L 48 479 L 46 518 L 41 541 L 43 568 L 47 580 L 9 589 L -20 597 Z","red_shade",9,"body"),
        s("S05 lifted sleeve outer light plane","M 98 465 C 106 461 113 467 112 475 L 109 496 L 103 520 C 101 526 96 530 92 530 L 87 526 L 97 497 Z","red",10,"body"),
        s("S05 source rear neck fragment","M -18 407 L 69 410 L 71 433 L 67 449 C 50 438 29 433 6 431 L -19 431 Z","skin",12,"neck",2.2),
        s("S05 cropped rear head silhouette","M -22 369 L 63 368 L 77 384 L 76 409 L 72 432 L 69 445 L 54 439 L 42 432 L -20 421 Z","skin",20,"head",2.5),
        s("S05 cropped rear angular hair","M -24 362 L 61 362 L 72 372 L 79 385 L 76 414 L 73 418 L 68 412 L 25 409 L -24 407 Z","hair",24,"head",3.0),
        s("S05 hair side plane","M -24 363 L 19 363 L 21 408 L -24 406 Z","hair_shade",25,"head"),
        stroke("S05 rear visible ear crease","M 70 416 C 66 418 66 426 67 431",26,"head",1.3),
        s("S05 rear raised hood fold","M -23 429 C 13 423 40 433 62 445 L 70 455 L 70 473 C 48 466 32 461 13 466 L -23 471 Z","red",28,"collar",2.0),
        stroke("S05 rear hood fold edge","M -13 469 C 14 470 32 461 49 465",29,"collar",1.8),
        s("S05 phone edge holding thumb","M 92 466 C 95 461 99 460 102 463 L 101 470 L 97 476 L 93 477 L 89 474 Z","skin",36,"phone_fingers_near",1.3),
        stroke("S05 thumb curved joint","M 94 468 L 98 470",37,"phone_fingers_near",.6),
    ]


def _base(frame,view,head_pivot,body_pivot):
    return {"reference_frame":frame,"frames":[frame,frame],"view":view,
            "head_pivot":head_pivot,"body_pivot":body_pivot,
            "source_sha256":SOURCE_SHA256,"native_visual_pass":False,"native_motion_pass":False,
            "measured_placement":{"scale":1.0,"rotation_degrees":0.0,"translation_canvas":[0.0,0.0],"pivot_canvas":head_pivot},
            "placement_evidence":{"kind":"CANONICAL_AUTHORED_SOURCE_FRAME","frame":frame},
            "depth_policy":"BEHIND_REAL_PHONE_CASE_FOR_SOURCE_DOF",
            "contact_binding_status":"NATIVE_PHONE_PLANE_CANDIDATE_R02"}


def pose66():
    spec=_base(66,"front_walking_phone_low",[283,464],[282,577])
    spec.update(factory=lambda:walk66_body()+walk66_head(),drawing_id="owner_s03_walk_f66",
        intended_shot_frames=[36,69],expression="weighted_eyes_open_grin",
        eye_centres_canvas={"near":[271,434],"far":[297,432]},
        head_landmarks_canvas={"crown":[277,390],"chin":[283,464],"neck":[283,470]},
        contact_landmarks_canvas={"phone_finger_back":[271,562]},
        contact_groups={"phone_finger_back":"phone_fingers_near"},contact_layers={"phone_finger_back":36},
        anatomy_landmarks_canvas={"near_knee":[316,646],"near_ankle":[343,699],"visible_shoe_lowest":[346,721]},
        native_dependencies=["handheld_phone","front_bumper_owner_path","car_front_foreground","ground"],
        support_status="FORWARD_SHOE_LIFTED_AT_SOURCE_KEY_SUPPORTING_LEG_PARTLY_OCCLUDED_GROUND_SUPPORT_PENDING",
        gaze_status="SOURCE_FRONT_HEAVY_LIDS_OPEN_GRIN_NO_ADDED_PUPIL",
        warning="This walking key is not an entire walk cycle. Native phone grip, foot clearance, support-leg occlusion, arm length and source exposure require canary/motion review.")
    return spec


def pose102():
    spec=_base(102,"cropped_rear_threequarter_photo_crouch",[38,426],[36,573])
    # The photographer's crouched body is nearer than the extended phone.
    # Its existing ground/depth guide remains the body reference; only the
    # visible thumb goes to the actual front screen surface. Reusing the
    # portrait phone-depth policy here would bury the drawn shoes.
    spec.pop("depth_policy")
    spec["depth_anchor"]="photo_crouch"
    spec["contact_binding_status"]="EXPLICIT_NATIVE_PLANE_CONTACTS"
    spec["native_plane_contacts"]=[{"landmark":"phone_thumb_front","group":"phone_fingers_near",
                                   "mesh_name":"V01 HANDHELD PHONE screen","clearance_m":.0015}]
    spec.update(factory=rear_photo102,drawing_id="owner_s05_rear_photo_f102",
        exclude_from_phone_capture=True,
        intended_shot_frames=[95,107],expression="face_not_visible",
        eye_centres_canvas={},head_landmarks_canvas={"visible_crown":[37,365],"rear_neck":[45,436]},
        contact_landmarks_canvas={"phone_thumb_front":[99.5,468]},
        contact_groups={"phone_thumb_front":"phone_fingers_near"},contact_layers={"phone_thumb_front":36},
        anatomy_landmarks_canvas={"near_knee":[104,578],"near_ankle":[64,667],"near_shoe_lowest":[57,695]},
        native_dependencies=["handheld_phone","phone_camera","photo_crouch","ground"],
        support_status="CROUCHED_THIGH_SHIN_SHOES_DRAWN_SEPARATELY_NATIVE_SOLE_GROUND_BINDING_PENDING",
        gaze_status="FACE_AND_EYES_OCCLUDED_REAR_HEAD_ORIENTATION_ONLY",
        warning="The visible hand is a small near-edge thumb/grip. Back-side unseen fingers are not invented. Native phone-front occlusion, camera-screen capture, shoe support and sunlight grading require actual proof.")
    return spec
