"""S10 entry F204--206: early body, visible far calf, retained temple view.

The later F209 skull and temple hands remain a single component under one
uniform source registration. The early torso and lower limbs have source-
specific contours because later body similarity and car occlusion differ.
Only the observed far sole supplies a ground ray; the near sole is cropped.
"""
from __future__ import annotations
from .artwork_r01 import shape
from .native_candidate import transform_path,_point
from .owner_heart_graduate_r03 import heart209,S10_PALETTE
from .owner_heart_entry_tracks_r04 import CANONICAL_HEAD_FROM209,placement_at,receipt_at,SOURCE_SHA256
AVAILABLE_CANONICAL_FRAMES=[204]

def early_body204():
    s=shape
    return [
        s('S10 entry visible far shoe under hem','M 407 523 L 435 523 L 430 537 C 428 542 420 544 407 547 L 403 544 Z','shoe',1,'far_shoe',3.0),
        s('S10 entry far thigh calf and flared hem','M 447 407 L 480 422 L 476 436 L 431 477 L 432 498 L 439 515 L 436 525 C 425 528 416 528 404 525 L 399 458 Z','grey_lit',2,'far_leg',3.0),
        s('S10 entry cropped near shoe','M 501 541 L 550 541 C 559 550 566 557 564 568 L 561 581 C 557 592 544 594 533 588 C 520 581 505 567 502 557 Z','shoe',3,'near_shoe',3.0),
        s('S10 entry near trouser and pelvis','M 447 407 L 514 399 L 540 468 L 541 516 L 549 535 L 546 548 C 535 552 516 552 500 546 L 500 472 L 486 432 C 482 428 476 431 471 435 L 431 477 L 420 451 Z','grey',4,'near_leg',3.2),
        s('S10 entry near trouser light plane','M 449 410 C 470 416 492 409 512 403 L 526 452 L 518 465 L 521 525 L 530 548 L 503 546 L 503 472 L 487 432 C 482 427 477 429 472 433 L 432 474 L 424 453 Z','grey_lit',4.1,'near_leg'),
        s('S10 entry bent torso and temple sleeves','M 371 274 L 391 279 L 389 304 L 412 295 L 437 286 L 461 247 L 520 280 C 534 290 531 304 523 309 L 501 315 L 514 399 C 495 409 474 415 449 415 L 440 408 L 431 369 L 416 338 L 411 330 L 376 336 C 363 340 357 333 361 320 Z','red',6,'body',3.2),
        s('S10 entry far cuff sleeve shade','M 372 278 L 381 283 L 376 319 C 377 325 383 327 390 324 L 411 320 L 414 330 L 376 334 C 366 337 361 332 365 321 Z','red_shade',7,'body'),
        s('S10 entry long torso shade','M 413 311 L 433 315 L 452 342 L 471 367 L 476 412 L 450 412 L 443 405 L 433 368 L 417 338 Z','red_shade',7.1,'body'),
        s('S10 entry near bent upper sleeve shade','M 463 271 L 522 300 L 501 311 L 483 292 Z','red_deep',7.2,'body'),
    ]

def canonical204():
    rows=early_body204();head_groups={'head','face','neck','collar','temple_hand_far','temple_hand_near'}
    for r in heart209(204):
        if r['group'] in head_groups:
            rows.append(dict(r,name=r['name']+' entry204 reuse',
                path=transform_path(r['path'],**CANONICAL_HEAD_FROM209),
                outline_width=r['outline_width']*CANONICAL_HEAD_FROM209['scale']))
    return rows

def get_pose_spec(shot_id,frame):
    if (shot_id!='V01_S10' or isinstance(frame,bool) or not isinstance(frame,(int,float))
            or int(frame)!=frame or not 204<=frame<=206):return None
    frame=int(frame);p=lambda q:_point(q,CANONICAL_HEAD_FROM209)
    return {'factory':canonical204,'drawing_id':'owner_s10_entry204_heart_eyes_temple_hands',
        'reference_frame':204,'frames':[204,206],'intended_shot_frames':[202,217],
        'source_sha256':SOURCE_SHA256,'view':'bent_front_threequarter_toward_car',
        'expression':'heart_eyes_toothy_grin','head_pivot':p([378,301]),'body_pivot':[470,407],
        'eye_centres_canvas':{'far':p([359,271]),'near':p([383,262])},
        'head_landmarks_canvas':{'crown':p([383,190]),'chin':p([378,305]),'neck':p([389,303])},
        'contact_landmarks_canvas':{'visible_far_sole':[414,546.5]},
        'contact_groups':{'visible_far_sole':'far_shoe'},'contact_layers':{'visible_far_sole':1},
        'single_visible_sole':{'landmark':'visible_far_sole','group':'far_shoe'},
        'ground_surface':'Open lot continuous paving',
        'ground_source_evidence':{'visible_far_sole':{'observed_frame':204,'source_canvas':[414,546.5],
            'current_frame_visibility':'SHORT_FAR_SOLE_SEGMENT_VISIBLE_ADJACENT_TO_CAR','source_interval':[204,206]},
            'near_sole':{'current_frame_visibility':'CROPPED_BY_RIGHT_IMAGE_EDGE','support_contact_claimed':False}},
        'contact_binding_status':'NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE','depth_anchor':'owner_s10_pelvis',
        'support_status':'FAR_SOLE_VISIBLE_NEAR_SOLE_CROPPED_ACTUAL_CAR_OCCLUSION_AND_FOOT_SUPPORT_PENDING',
        'gaze_status':'SOURCE_SYMBOLIC_HEART_EYES_WITH_TEMPLE_HANDS_NO_ADDED_PUPILS',
        'native_dependencies':['ground','vehicle_shell','owner_s10_pelvis'],
        'native_visibility_flags':{'visible_shadow':True},'palette':dict(S10_PALETTE),
        'measured_placement':placement_at(frame),'placement_evidence':receipt_at(frame),
        'source_exposure':{'body':[204,206],'face':'toothy_grin_heart_eyes','hands':'temple_self_contact_hold'},
        'native_visual_pass':False,'native_motion_pass':False,'native_contact_binding_checked':False,
        'warning':'The first visible source pose has separate body and calf contours. Head and temple hands reuse one registered source component. Native foot support, whole hand/skull overlap, car occlusion, cast shadow and motion are not yet accepted; cropped near-foot support is not claimed.'}
