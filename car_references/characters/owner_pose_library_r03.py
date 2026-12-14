"""New V01 owner components, prepared while native method R02 is reviewed.

S01 is a fresh source-specific left-profile drawing on canonical F6, with
independent eye and mouth exposures observed across all15 source frames.
The S04 expression set reuses the source-matched front skull convention,
but is only a HEAD COMPONENT until its standing-phone body is supplied.
No geometry here has yet been rendered or accepted. No source raster is
embedded, and no Dream House body/timing is substituted for a missing pose.
"""
from __future__ import annotations

from .artwork_r01 import shape, stroke, front_deadpan

SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
REVISION = "CAR_V01_OWNER_LIBRARY_R03_UNVALIDATED"


def s01_expression_at(frame):
    if int(frame) != frame or not 0 <= frame <= 14:
        raise ValueError("S01 expression evidence is scoped to source F0--14")
    frame = int(frame)
    mouth = ("small_open" if frame == 0 else "speech_open" if frame <= 9
             else "toothy_grin" if frame <= 13 else "closed")
    return {"eyes": "blink" if frame in (1, 2) else "weighted_open",
            "brows": "low" if frame <= 2 else "raised", "mouth": mouth}


def s01_profile_body():
    """Visible cabin parts observed at F6; hidden crown extension is inferred.

    The native car, roof, window aperture and steering wheel must occlude
    these editable curves. Hands require real wheel-surface depth binding;
    body placement alone does not constitute steering contact.
    """
    s = shape
    return [
        s("S01 far sleeve cuff", "M 150 484 L 159 480 L 168 506 L 155 510 Z", "red_shade", 1, "far_steering_arm", 2.1),
        s("S01 far hand visible fragments", "M 150 485 C 153 484 155 486 156 490 L 159 499 L 157 503 L 153 502 L 151 496 L 148 495 L 147 491 L 150 491 Z", "skin", 2, "far_steering_hand", 1.8),
        s("S01 continuous bent near sleeve", "M 174 477 C 195 481 229 500 255 505 C 278 509 300 499 326 495 L 352 501 L 342 524 L 291 532 C 246 534 208 520 174 509 L 168 503 Z", "red", 5, "near_steering_arm", 3.2),
        s("S01 lower sleeve cloth plane", "M 174 496 C 201 510 234 519 263 521 L 300 520 L 337 513 L 339 524 L 291 530 C 247 531 210 518 174 507 Z", "red_shade", 6, "near_steering_arm"),
        s("S01 hoodie torso behind door", "M 346 486 L 375 470 L 396 470 C 405 473 410 483 409 499 L 400 536 L 346 550 L 320 531 L 326 499 Z", "red", 7, "body", 3.2),
        s("S01 torso shade", "M 378 483 L 400 482 L 400 533 L 354 544 L 351 520 Z", "red_shade", 8, "body"),
        s("S01 near steering palm", "M 162 475 C 169 476 175 480 181 483 L 177 496 C 172 497 168 493 166 488 L 164 482 L 169 484 L 171 484 L 168 480 L 163 478 Z", "skin", 9, "near_steering_hand", 2.0),
        stroke("S01 near thumb fold", "M 169 483 L 174 487", 9.2, "near_steering_hand", .85),
        s("S01 connected seated neck", "M 333 479 L 359 474 L 366 486 L 346 504 C 340 504 337 499 336 494 Z", "skin", 11, "neck", 2.3),
        s("S01 neck shadow", "M 334 481 L 344 480 L 347 499 L 343 502 L 337 495 Z", "skin_shade", 12, "neck"),
        s("S01 raised hood and collar", "M 332 493 L 351 487 L 371 470 L 374 465 L 397 466 L 406 477 L 405 503 L 391 508 L 378 501 L 370 506 L 354 524 L 339 526 L 328 513 Z", "red", 14, "collar", 2.7),
        s("S01 hood inner red plane", "M 373 469 L 392 470 L 401 479 L 399 497 L 389 502 L 378 496 L 365 506 L 349 520 L 340 521 L 352 506 Z", "red_shade", 15, "collar"),
        s("S01 collar dark opening", "M 335 492 L 343 502 L 347 505 L 355 498 L 349 510 L 341 513 Z", "ink", 16, "collar"),
        stroke("S01 visible collar fold", "M 329 500 C 331 513 338 522 348 525", 17, "collar", 1.4),
        s("S01 independent left profile skull", "M 310 413 L 336 412 L 336 431 L 345 431 L 346 438 L 396 437 L 394 456 C 389 469 366 480 351 486 L 312 498 L 309 487 L 307 478 L 305 470 L 296 467 L 292 462 L 299 454 L 304 444 L 307 433 Z", "skin", 22, "head", 2.5),
        s("S01 profile face shade", "M 310 414 L 327 413 L 327 431 L 335 438 L 335 490 L 313 496 L 310 485 L 308 477 L 305 470 L 295 466 L 293 462 L 300 454 L 305 443 L 308 432 Z", "skin_shade", 23, "head"),
        s("S01 profile angular crown under roof", "M 304 408 L 319 382 L 393 382 L 417 407 L 403 436 L 396 438 L 345 438 L 345 430 L 336 431 L 337 412 L 317 413 L 309 418 Z", "hair", 24, "head", 3.0),
        s("S01 crown side plane", "M 304 408 L 319 383 L 330 385 L 334 411 L 317 413 L 309 417 Z", "hair_shade", 25, "head"),
        stroke("S01 near ear inner contour", "M 365 440 C 371 438 378 441 378 448 L 377 457 C 376 460 373 461 368 461", 26, "head", 1.7),
    ]


def s01_profile_face(frame):
    state = s01_expression_at(frame)
    s = shape
    rows = []
    brow = ("M 312 429 C 320 428 328 431 336 434 L 335 436 C 327 433 319 432 311 432 Z"
            if state["brows"] == "low" else
            "M 312 427 C 319 425 330 430 337 434 L 335 436 C 326 433 319 431 311 431 Z")
    rows.append(s("S01 profile brow", brow, "ink", 27, "face"))
    eye = ("M 312 440 C 319 447 327 448 334 440 C 332 451 319 453 313 446 Z"
           if state["eyes"] == "blink" else
           "M 312 438 C 319 437 327 438 334 439 L 333 442 L 331 442 C 332 450 329 452 324 451 L 316 450 C 312 448 310 443 312 438 Z")
    rows.append(s("S01 profile eye " + state["eyes"], eye, "ink", 28, "face"))
    mouth = state["mouth"]
    if mouth == "small_open":
        rows.extend([
            s("S01 small open mouth", "M 305 468 C 312 468 317 471 317 473 C 313 477 309 479 306 477 Z", "ink", 30, "face"),
            s("S01 small tooth accent", "M 307 470 L 313 472 L 309 473 Z", "white", 31, "face"),
        ])
    elif mouth == "speech_open":
        rows.extend([
            s("S01 open speech mouth", "M 304 468 C 315 465 328 466 332 470 C 334 475 320 483 309 484 L 307 479 Z", "ink", 30, "face"),
            s("S01 upper tooth band", "M 307 470 C 315 468 326 468 330 471 L 329 474 C 319 477 312 476 307 474 Z", "white", 31, "face"),
        ])
    elif mouth == "toothy_grin":
        rows.extend([
            s("S01 narrow grin", "M 307 472 C 315 468 326 470 332 474 C 330 480 317 483 310 479 Z", "ink", 30, "face"),
            s("S01 grin teeth", "M 309 473 C 316 471 324 472 329 474 L 326 477 C 319 480 313 478 309 476 Z", "white", 31, "face"),
        ])
    else:
        rows.append(stroke("S01 closed mouth", "M 306 478 C 315 481 324 479 332 475", 30, "face", 1.7))
    return rows


def s01_pose_spec(frame):
    state = s01_expression_at(frame)
    return {
        "factory": lambda: s01_profile_body() + s01_profile_face(frame),
        "reference_frame": 6, "frames": [0, 14],
        "view": "left_profile_in_driver_aperture",
        "expression": "/".join(state.values()),
        "head_pivot": [340, 485], "body_pivot": [340, 518],
        "eye_centres_canvas": {"visible_near": [323, 446]},
        "head_landmarks_canvas": {"crown": [356, 389], "chin": [312, 498], "neck": [343, 502]},
        "contact_landmarks_canvas": {"wheel_hand_near": [174, 486], "wheel_hand_far": [153, 496]},
        "contact_groups": {"wheel_hand_near": "near_steering_hand", "wheel_hand_far": "far_steering_hand"},
        "contact_layers": {"wheel_hand_near": 9, "wheel_hand_far": 2},
        "support_status": "SEATED_LOWER_BODY_OCCLUDED_SEAT_AND_ARM_DEPTH_UNVALIDATED",
        "gaze_status": "SOURCE_LEFT_PROFILE_ROAD_CONTEXT_NO_PUPIL_TARGET_CLAIM",
        "native_dependencies": ["driver_seat", "steering_wheel", "driver_window"],
        "warning": "CanonicalF6 only until source placement track is measured; native wheel contact and roof occlusion unrendered. Hidden crown extension is inferred.",
    }


def s04_expression_at(frame):
    """Exact source face exposure; standing-body source states live separately."""
    from .owner_standing_phone_r04 import expression_at
    return expression_at(frame)


def front_skull_component():
    """Retain the separately authored front skull, ears, hair and shade only."""
    return [dict(row) for row in front_deadpan() if row["group"] == "head"]


def s04_front_expression_component(frame):
    """Face only in canonical front-head space; no standing body is implied."""
    exact = s04_expression_at(frame)
    state = {"eyes":"narrow_down" if exact["eyes"]=="downward_narrow" else "weighted_open",
             "mouth":"speech_narrow" if exact["mouth"]=="small_speech_open" else
                     "closed" if exact["mouth"]=="closed" else "toothy_grin"}
    s = shape
    rows = [
        s("S04 happy left brow", "M 216 404 C 226 398 240 397 255 400 L 257 404 C 243 402 229 402 215 408 Z", "ink", 27, "face"),
        s("S04 happy right brow", "M 284 401 C 300 398 314 399 326 405 L 326 409 C 313 404 299 404 285 406 Z", "ink", 27, "face"),
        s("S04 nose underside", "M 259 451 C 266 455 274 455 281 451 C 275 459 265 459 259 451 Z", "ink", 29, "face"),
    ]
    if state["eyes"] == "narrow_down":
        eyes = ["M 219 418 C 231 424 245 423 254 416 C 250 429 228 432 219 422 Z",
                "M 283 417 C 295 425 311 425 322 418 C 318 431 291 432 283 422 Z"]
    else:
        eyes = ["M 219 416 C 233 412 246 414 255 416 L 254 423 C 252 429 235 432 223 427 L 220 423 Z",
                "M 284 416 C 297 413 313 414 323 417 L 322 423 C 315 431 297 431 286 426 Z"]
    rows.extend(s("S04 eye " + str(index), path, "ink", 28, "face") for index,path in enumerate(eyes))
    if state["mouth"] == "closed":
        rows.append(stroke("S04 closed smile", "M 249 469 C 261 473 279 475 293 469", 30, "face", 2.6))
    elif state["mouth"] == "speech_narrow":
        rows.extend([
            s("S04 narrow speech opening", "M 244 465 C 260 466 279 467 301 463 C 301 475 287 481 269 480 C 255 479 247 475 244 470 Z", "ink", 30, "face"),
            s("S04 narrow speech upper teeth", "M 248 467 C 263 470 282 469 297 466 L 294 471 C 279 474 261 472 250 470 Z", "white", 31, "face"),
        ])
    else:
        rows.extend([
            s("S04 open grin", "M 238 463 C 248 459 259 465 269 465 C 281 466 294 458 304 461 C 308 468 300 477 291 481 C 277 487 252 482 242 475 C 238 472 236 468 238 463 Z", "ink", 30, "face"),
            s("S04 grin teeth", "M 243 465 C 251 465 260 469 269 469 C 281 470 293 465 301 464 L 300 469 C 290 479 264 482 250 475 Z", "white", 31, "face"),
        ])
    return rows


AVAILABLE_CANONICAL_FRAMES = [6,40,47,52,56,60,66,67,73,78,84,92,93,95,102,116,136,162,209,226,241,251,253,254,257,259,273,285,309,358,368,374,410,439,466,500,502,622]


def s06_worried_with_source_lids(frame):
    """One worried expression with the small source upper-lid replacement.

    Source registration isolates a contour change at F116. This is not a
    blink or a new gaze target. Early contours remain native candidates.
    """
    from .artwork_r01 import worried_phone
    rows = worried_phone()
    if frame>=116:
        return rows
    early = {
        "portrait near heavy eye":"M 296 447 C 317 447 340 448 361 449 C 367 449 368 453 362 454 L 357 455 C 356 467 351 473 343 473 L 310 473 C 301 475 296 470 296 463 L 294 453 C 288 451 289 447 296 447 Z",
        "portrait far heavy eye":"M 204 455 C 219 452 236 451 247 450 C 252 450 254 455 249 457 L 246 459 C 245 470 243 475 235 477 L 208 478 C 202 478 202 470 202 467 C 197 465 197 458 204 455 Z",
    }
    return [dict(row,path=early[row["name"]]) if row["name"] in early else row for row in rows]


def get_pose_spec(shot_id,frame):
    """Return complete authored pose data, never a substitute for a gap."""
    from .artwork_r01 import POSES
    if shot_id=="V01_S01" and 0<=frame<=14:
        spec = s01_pose_spec(frame)
        spec["drawing_id"] = "owner_s01_driver_profile_"+"_".join(s01_expression_at(frame).values())
        spec["depth_anchor"] = "driver_seat"
        spec["native_parent_anchor"] = "V01_E46_ROOT"
        spec["contact_binding_status"] = "EXPLICIT_NATIVE_PLANE_CONTACTS"
        spec["native_plane_contacts"] = [
            {"landmark":landmark,"group":group,"clearance_m":.0015,
             "surface":{"owner_root":"V01_E46_ROOT","source_part_contains":"/steering-wheel-rim_"}}
            for landmark,group in spec["contact_groups"].items()]
    elif shot_id=="V01_S03" and 36<=frame<=69:
        from .owner_walking_library_r04 import get_pose_spec as walking_spec
        spec=walking_spec(shot_id,frame)
        if spec is None:
            return None
    elif shot_id=="V01_S13":
        from .owner_cabin_library_r03 import get_pose_spec as turning_cabin_spec
        spec=turning_cabin_spec(shot_id,frame)
        if spec is None:
            return None
    elif shot_id=="V01_S04" and 70<=frame<=94:
        from .owner_standing_phone_r04 import get_pose_spec as standing_phone_spec
        spec = standing_phone_spec(shot_id,frame)
        if spec is None:
            return None
    elif shot_id=="V01_S05" and 95<=frame<=107:
        from .owner_photo_library_r04 import get_pose_spec as photo_spec
        spec=photo_spec(shot_id,frame)
        if spec is None:
            return None
    elif shot_id=="V01_S06" and 108<=frame<=124:
        from .s06_editorial_placement_r03 import placement_at,receipt_at
        spec = dict(POSES["owner_s06_worried_phone"])
        spec["factory"] = lambda: s06_worried_with_source_lids(frame)
        spec["drawing_id"] = "owner_s06_worried_phone_"+("early_lids" if frame<116 else "late_lids")
        spec["measured_placement"] = placement_at(frame)
        spec["placement_evidence"] = receipt_at(frame)
        spec["expression"] = "worried_early_upper_lids" if frame<116 else "worried_late_upper_lids"
        spec["depth_policy"] = "BEHIND_REAL_PHONE_CASE_FOR_SOURCE_DOF"
        spec["contact_binding_status"] = "NATIVE_PHONE_PLANE_CANDIDATE_R02"
    elif shot_id in {"V01_S08","V01_S14"}:
        from .owner_cabin_r03 import get_pose_spec as cabin_spec
        spec=cabin_spec(shot_id,frame)
        if spec is None:
            return None
    elif shot_id in {"V01_S10","V01_S15"}:
        if shot_id=="V01_S10" and 204<=frame<=206:
            from .owner_heart_entry_r04 import get_pose_spec as special_spec
        else:
            from .owner_heart_graduate_r03 import get_pose_spec as special_spec
        spec=special_spec(shot_id,frame)
        if spec is None:
            return None
    elif shot_id in {"V01_S11","V01_S12"}:
        from .owner_repair_r03 import get_pose_spec as repair_spec
        spec=repair_spec(shot_id,frame)
        if spec is None:
            return None
    elif shot_id=="V01_S16":
        from .owner_seated_r03 import get_pose_spec as seated_spec
        spec=seated_spec(shot_id,frame)
        if spec is None:
            return None
    elif shot_id in {"V01_S19","V01_S20","V01_S21"}:
        from .owner_sale_r03 import get_pose_spec as sale_spec
        spec=sale_spec(shot_id,frame)
        if spec is None:
            return None
    elif shot_id in {"V01_S07","V01_S18"}:
        from .owner_pov_poses_r03 import get_pose_spec as pov_spec
        spec=pov_spec(shot_id,frame)
        if spec is None:
            return None
    elif shot_id=="V01_S23" and 500<=frame<=533:
        from .owner_departure_r03 import get_pose_spec as departure_spec
        spec=departure_spec(frame)
    elif shot_id=="V01_S24" and 534<=frame<=622:
        from .s24_editorial_placement_r01 import placement_at,receipt_at
        spec = dict(POSES["owner_s24_front_deadpan"])
        spec["drawing_id"] = "owner_s24_front_deadpan"
        spec["depth_anchor"] = "seller_reaction_stand"
        spec["depth_policy"] = "SHARED_S24_SOURCE_CROP_PAVEMENT_BOUND"
        spec["measured_placement"] = placement_at(frame)
        spec["placement_evidence"] = receipt_at(frame)
        spec["contact_binding_status"] = "NATIVE_RETAINED_CASH_ANCHOR_COMPARISON_REQUIRED"
    else:
        return None
    spec["source_sha256"] = SOURCE_SHA256
    spec["native_visual_pass"] = False
    spec["native_motion_pass"] = False
    if frame==spec["reference_frame"]:
        spec.setdefault("measured_placement",{"scale":1.0,"rotation_degrees":0.0,
                                             "translation_canvas":[0.0,0.0],
                                             "pivot_canvas":spec["head_pivot"]})
        spec.setdefault("placement_evidence",{"kind":"CANONICAL_AUTHORED_SOURCE_FRAME","frame":int(frame)})
    return spec
