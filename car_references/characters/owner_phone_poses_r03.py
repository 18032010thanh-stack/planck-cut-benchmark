"""Source-specific standing-phone owner at canonical F73.

The head, bent sleeve, phone grip and hanging hand are fresh authored
curves in their observed view. This is not the portrait shrunk or squashed
into a full body. Native phone-plane contact and car occlusion remain
mandatory, and the canonical state does not imply all25 S04 exposures.
"""
from __future__ import annotations

from .artwork_r01 import shape,stroke

SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"


def standing_phone_body73():
    s=shape
    return [
        s("S04 visible upper trousers behind bonnet","M 230 564 L 303 560 L 320 585 L 344 620 L 300 615 L 281 590 L 275 611 L 230 600 Z","grey_lit",1,"legs",2.5),
        s("S04 trouser crotch opening","M 278 589 C 282 586 285 591 286 598 L 290 610 L 276 608 Z","ink",2,"legs"),
        s("S04 relaxed hanging hand","M 305 550 C 310 549 316 551 319 555 L 321 574 C 321 578 319 579 317 577 L 316 570 L 316 582 C 315 586 312 586 311 583 L 310 574 L 309 584 C 307 587 304 586 304 583 L 304 573 L 302 582 C 300 585 297 583 298 579 L 300 562 Z","skin",3,"free_hand",1.8),
        stroke("S04 hanging index fold","M 316 563 C 315 566 316 570 316 573",3.1,"free_hand",.65),
        s("S04 continuous torso and far sleeve","M 231 476 L 269 455 L 293 457 C 301 465 307 482 312 495 C 320 518 325 539 329 559 L 309 562 L 302 522 L 305 567 C 285 575 252 580 232 571 L 227 544 L 216 541 L 210 531 L 210 496 C 211 485 220 479 231 476 Z","red",5,"body",3.1),
        s("S04 far sleeve cloth shade","M 299 477 C 308 499 316 529 320 555 L 312 557 L 302 524 L 297 497 Z","red_shade",6,"body"),
        s("S04 torso side plane","M 237 496 L 249 518 L 251 535 L 256 544 L 252 572 L 235 570 L 232 549 L 227 531 L 230 514 Z","red_shade",6.1,"body"),
        s("S04 connected neck","M 235 464 L 261 455 L 268 468 L 262 482 C 252 486 242 477 238 471 Z","skin",9,"neck",1.7),
        s("S04 neck side plane","M 239 469 L 249 474 L 258 474 L 260 480 C 251 482 245 477 239 472 Z","skin_shade",10,"neck"),
        s("S04 hood and folded collar","M 218 461 L 226 458 L 235 464 L 237 469 C 242 478 250 481 261 478 L 271 450 L 276 453 L 283 474 C 284 485 274 496 265 499 C 248 495 229 493 220 483 Z","red",12,"collar",2.1),
        s("S04 hood inside plane","M 219 464 L 229 466 L 237 476 L 251 484 L 259 486 L 263 495 C 250 492 237 488 229 482 Z","red_shade",13,"collar"),
        s("S04 dark collar opening","M 239 476 C 247 480 255 479 262 474 L 259 487 L 250 486 Z","ink",14,"collar"),
        s("S04 separate visible near bent sleeve","M 216 484 C 211 490 212 504 211 518 L 246 519 L 252 523 L 248 537 L 249 543 L 217 543 C 208 542 207 535 208 525 L 208 500 C 208 493 210 487 216 484 Z","red",15,"phone_arm"),
        s("S04 near sleeve lower shade","M 209 532 C 216 537 232 536 248 536 L 248 541 L 218 541 C 212 540 210 538 209 532 Z","red_shade",16,"phone_arm"),
        stroke("S04 near sleeve exposed contour","M 216 484 C 211 490 212 504 211 518 L 247 519 M 248 542 L 217 543 C 208 542 207 535 208 525 L 208 500 C 208 493 210 487 216 484",17,"phone_arm",2.6),
        s("S04 phone cuff opening","M 247 519 C 253 519 259 519 262 521 L 260 539 L 248 541 C 243 537 244 526 247 519 Z","ink",18,"phone_arm"),
        s("S04 authored phone gripping palm","M 251 524 C 256 521 265 517 272 514 C 276 512 278 516 275 519 L 266 525 L 276 522 C 279 521 281 525 278 528 L 267 531 L 275 533 C 279 534 278 538 275 538 L 264 536 L 272 542 C 276 545 274 548 271 546 L 259 539 C 252 539 249 536 249 532 C 249 529 250 526 251 524 Z","skin",36,"phone_fingers_near",1.8),
        s("S04 palm soft side plane","M 251 525 L 260 521 L 258 531 L 261 537 C 253 537 250 535 250 532 Z","skin_shade",37,"phone_fingers_near"),
    ]


def standing_phone_head73():
    s=shape
    return [
        s("S04 near ear","M 270 434 C 278 431 281 435 280 442 C 280 446 277 449 274 450 L 268 447 Z","skin",20,"head",1.8),
        s("S04 fresh tilted front skull","M 211 428 L 229 426 L 234 428 L 243 424 L 263 418 L 267 433 L 274 435 L 276 455 C 271 464 256 475 245 477 C 236 475 228 470 223 466 C 217 461 215 451 213 440 Z","skin",22,"head",2.3),
        s("S04 tilted face side plane","M 212 430 L 230 428 L 235 431 L 238 451 L 244 476 C 235 473 228 468 224 465 C 218 458 217 449 215 440 Z","skin_shade",23,"head"),
        s("S04 fresh oblique angular crown","M 204 416 L 215 399 L 254 391 L 272 403 L 274 433 L 270 431 L 266 420 L 244 425 L 235 430 L 228 428 L 212 430 L 213 444 L 209 436 Z","hair",24,"head",2.6),
        s("S04 crown side plane","M 205 416 L 216 400 L 229 397 L 230 426 L 212 429 L 212 437 L 210 434 Z","hair_shade",25,"head"),
    ]


def standing_phone_face73():
    s=shape
    return [
        s("S04 source left happy brow","M 216 437 C 222 433 229 432 235 432 L 236 434 C 227 434 221 437 216 440 Z","ink",27,"face"),
        s("S04 source right happy brow","M 241 429 C 250 425 257 426 263 429 L 263 431 C 255 429 248 430 241 432 Z","ink",27,"face"),
        s("S04 source left weighted eye","M 217 444 L 239 440 L 239 444 L 236 446 L 236 450 C 231 454 221 455 219 452 Z","ink",28,"face"),
        s("S04 source right weighted eye","M 243 438 C 249 437 258 434 263 434 L 262 438 L 259 440 L 258 445 C 252 449 245 448 242 446 Z","ink",28,"face"),
        s("S04 source nose underside","M 241 454 C 246 456 250 455 254 452 C 251 458 246 459 241 456 Z","ink",29,"face"),
        s("S04 source grin silhouette","M 227 457 C 235 458 245 458 254 454 C 258 451 263 451 263 455 C 262 462 253 466 246 467 C 236 469 229 465 227 461 Z","ink",30,"face"),
        s("S04 source upper tooth band","M 230 458 C 239 461 250 457 259 455 C 259 460 253 463 247 464 C 238 466 233 463 230 461 Z","white",31,"face"),
    ]


def pose73():
    return {
        "factory":lambda:standing_phone_body73()+standing_phone_head73()+standing_phone_face73(),
        "drawing_id":"owner_s04_standing_phone_f73","reference_frame":73,"frames":[73,73],
        "intended_shot_frames":[70,94],"view":"tilted_front_standing_phone",
        "expression":"weighted_open_eyes_toothy_grin",
        "head_pivot":[246,477],"body_pivot":[268,559],
        "eye_centres_canvas":{"left":[227,448],"right":[251,443]},
        "head_landmarks_canvas":{"crown":[236,395],"chin":[245,477],"neck":[251,477]},
        "contact_landmarks_canvas":{"phone_finger_back":[270,531],"phone_wrist":[251,532]},
        "contact_groups":{"phone_finger_back":"phone_fingers_near","phone_wrist":"phone_arm"},
        "contact_layers":{"phone_finger_back":36,"phone_wrist":18},
        "depth_policy":"BEHIND_REAL_PHONE_CASE_FOR_SOURCE_DOF",
        "contact_binding_status":"NATIVE_PHONE_PLANE_CANDIDATE_R02",
        "measured_placement":{"scale":1.0,"rotation_degrees":0.0,"translation_canvas":[0.0,0.0],"pivot_canvas":[246,477]},
        "placement_evidence":{"kind":"CANONICAL_AUTHORED_SOURCE_FRAME","frame":73},
        "source_sha256":SOURCE_SHA256,
        "native_dependencies":["handheld_phone","photographer_stand","car_bonnet_foreground"],
        "support_status":"FEET_OCCLUDED_BY_CAR_AND_FRAME_VISIBLE_STANDING_UPPER_BODY_NATIVE_DEPTH_PENDING",
        "gaze_status":"SOURCE_HEAD_AND_EYES_INCLINED_TOWARD_PHONE_NO_INVENTED_PUPILS",
        "native_visual_pass":False,"native_motion_pass":False,
        "warning":"Canonical only. Forearm length, finger wrap, hidden support and native car occlusion require actual proof; does not claim the source head-lean interval or remaining mouth states.",
    }
