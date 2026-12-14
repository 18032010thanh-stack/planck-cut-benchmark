"""Source-specific S10 temple hands and S15 airborne graduate.

The head, hands, clothing and leg silhouettes are independently authored
for these views. S10 has one held body with observed mouth replacements;
S15 is one airborne hold, not a grounded standing pose. No raster is used
by the native builder. Geometry, occlusion, self-contact and cast shadows
still require GitHub Blender image and motion review.
"""
from __future__ import annotations

from .artwork_r01 import shape, stroke

SOURCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
AVAILABLE_CANONICAL_FRAMES=[209,285]
S10_PALETTE={'ink':'100401','skin':'D89976','skin_shade':'D29570',
    'hair':'351A11','hair_shade':'29150E','red':'B71910','red_shade':'AE0001',
    'red_deep':'8D0200','grey':'6C6354','grey_lit':'736A59','shoe':'A59981',
    'white':'F7E6BD','heart':'AC1212'}
S15_PALETTE={'ink':'160D06','skin':'F6BB8B','skin_shade':'EAB18A',
    'hair':'342118','hair_shade':'24170E','graduate':'42362A',
    'graduate_shade':'1B120B','graduate_lit':'4C3F2F','shoe':'DAC29E',
    'white':'FFFDD5','tongue':'D65B57','hat':'302B23','hat_shade':'211C17'}


def heart_mouth_state(frame):
    if not 204<=frame<=217:
        raise ValueError('S10 owner is visible only F204--217')
    if frame in (207,208,211,212,213,214):return 'open_grin'
    if frame in (209,210):return 'small_open'
    if frame in (215,216):return 'closed'
    return 'toothy_grin'


def heart209(frame):
    s=shape
    rows=[
        s('S10 far trouser fragment behind native car','M 407 406 L 438 423 L 430 440 L 389 474 L 365 480 L 358 451 Z','grey_lit',2,'far_leg',3.0),
        s('S10 planted near shoe','M 459 541 L 507 541 C 514 547 523 553 522 563 L 519 578 C 515 589 502 590 491 586 C 477 580 463 569 460 560 Z','shoe',3,'near_shoe',3.0),
        s('S10 held near leg and pelvis','M 408 407 L 475 398 L 500 465 L 502 516 L 511 529 L 509 545 C 494 550 472 551 458 546 L 458 469 L 442 432 C 437 429 432 432 428 435 L 391 467 L 381 448 Z','grey',4,'near_leg',3.2),
        s('S10 near trouser lit plane','M 410 411 C 431 416 452 411 472 404 L 484 451 L 476 465 L 480 523 L 490 546 L 461 544 L 461 469 L 444 431 C 437 425 431 429 427 433 L 390 463 L 384 449 Z','grey_lit',4.1,'near_leg'),
        s('S10 continuous bent torso and temple sleeves','M 329 275 L 345 279 L 344 307 L 365 297 L 390 287 L 419 248 L 480 282 C 489 290 487 301 478 307 L 463 313 L 475 398 C 464 407 436 412 412 412 L 403 408 L 393 370 L 377 338 L 372 331 L 336 337 C 324 340 319 335 321 323 Z','red',6,'body',3.2),
        s('S10 left cuff and sleeve shade','M 329 279 L 337 282 L 333 321 C 334 326 340 327 348 325 L 371 321 L 374 331 L 335 335 C 326 338 323 332 324 323 Z','red_shade',7,'body'),
        s('S10 long torso shade','M 370 311 L 390 316 L 409 341 L 426 367 L 431 409 L 413 410 L 405 405 L 395 368 L 378 337 Z','red_shade',7.1,'body'),
        s('S10 near bent upper sleeve shade','M 420 270 L 476 300 L 462 310 L 440 291 Z','red_deep',7.2,'body'),
        s('S10 neck under tilted skull','M 371 289 L 407 278 L 409 291 L 389 308 L 378 302 Z','skin',10,'neck',1.8),
        s('S10 folded hood collar','M 367 298 L 376 295 L 387 306 L 407 284 L 419 280 L 416 301 C 413 314 405 322 397 326 C 385 323 374 315 368 306 Z','red',12,'collar',1.3),
        s('S10 dark throat fold','M 380 303 L 390 308 L 403 296 L 394 321 Z','ink',13,'collar'),
        s('S10 left collar shadow','M 369 299 L 375 297 L 381 309 L 390 315 L 394 325 L 383 319 L 371 308 Z','red_shade',14,'collar'),
        s('S10 tilted skull toward car','M 341 246 L 364 249 L 376 242 L 399 237 L 407 245 L 416 260 L 413 276 C 405 287 388 305 378 305 C 365 302 350 286 344 273 L 338 259 Z','skin',22,'head',2.1),
        s('S10 tilted face side plane','M 341 248 L 350 249 L 357 268 L 368 287 L 379 304 C 365 301 352 287 345 273 L 340 260 Z','skin_shade',23,'head'),
        s('S10 angular brown crown','M 337 219 L 352 201 L 383 190 L 392 191 L 404 198 L 408 210 L 415 246 L 411 247 L 402 241 L 393 232 L 384 239 L 374 242 L 365 249 L 345 248 L 339 251 C 334 246 331 237 337 219 Z','hair',24,'head',2.3),
        s('S10 crown side plane','M 337 221 L 352 204 L 358 207 L 362 219 L 364 247 L 345 246 L 339 248 C 333 242 333 233 337 221 Z','hair_shade',25,'head'),
        s('S10 brow above far heart','M 347 262 C 353 260 358 257 361 253 L 362 256 C 359 261 352 265 347 265 Z','ink',27,'face'),
        s('S10 brow above near heart','M 371 253 L 390 253 L 390 255 L 371 255 Z','ink',27,'face'),
        s('S10 far heart eye','M 358 266 C 350 258 345 265 349 272 C 352 278 358 281 363 281 C 370 271 368 264 363 264 C 361 264 359 265 358 266 Z','heart',28,'face',1.0),
        s('S10 near heart eye','M 382 255 C 374 249 369 255 370 261 C 372 268 378 272 386 272 C 393 269 398 257 393 252 C 389 250 384 252 382 255 Z','heart',28,'face',1.0),
        stroke('S10 nose under heart gaze','M 369 273 L 367 281',29,'face',.65),
        s('S10 far temple palm and separated fingertips','M 334 273 L 337 253 C 337 249 340 248 341 250 L 340 263 L 344 253 C 345 251 348 252 346 256 L 342 266 L 348 258 C 350 256 352 259 349 262 L 345 270 L 350 265 C 352 264 354 266 352 268 L 344 279 C 340 286 335 283 334 280 Z','skin',34,'temple_hand_far',1.25),
        stroke('S10 far temple thumb crease','M 343 271 L 340 277',35,'temple_hand_far',.6),
        s('S10 near temple palm and fanned fingers','M 415 241 C 418 238 421 243 421 247 L 426 255 L 421 264 C 419 268 415 267 410 264 L 389 255 C 386 253 387 249 390 250 L 399 253 L 384 244 C 382 241 385 238 388 240 L 401 247 L 388 237 C 384 234 387 231 390 233 L 404 242 L 395 234 C 392 231 394 228 398 231 L 411 241 L 416 248 Z','skin',36,'temple_hand_near',1.3),
        stroke('S10 near thumb self contact crease','M 412 249 L 416 255',37,'temple_hand_near',.65),
    ]
    state=heart_mouth_state(frame)
    if state=='closed':
        rows.append(stroke('S10 closed source smile','M 365 291 C 371 296 380 295 390 289',30,'face',1.0))
        rows.append(stroke('S10 closed smile corner','M 387 290 L 392 287',30.1,'face',.65))
    else:
        outlines={
            'toothy_grin':'M 362 288 C 369 291 380 288 390 282 C 394 281 394 285 390 290 C 383 297 372 300 366 295 Z',
            'small_open':'M 362 289 C 371 293 380 288 390 283 C 394 282 391 288 388 291 C 381 298 371 300 366 295 Z',
            'open_grin':'M 361 287 C 371 294 381 288 391 282 C 395 280 395 286 392 291 C 383 304 372 307 365 298 Z'}
        teeth={
            'toothy_grin':'M 365 290 C 373 292 382 287 391 284 C 388 291 379 296 371 296 Z',
            'small_open':'M 365 292 C 374 293 383 288 391 284 L 388 288 C 380 294 373 296 368 295 Z',
            'open_grin':'M 364 290 C 374 294 383 287 392 284 L 390 290 C 383 298 374 301 367 297 Z'}
        rows.extend([s('S10 mouth '+state,outlines[state],'ink',30,'face'),
                     s('S10 teeth '+state,teeth[state],'white',31,'face')])
    return rows


def graduate285():
    s=shape
    return [
        s('S15 folded far shoe visible behind calf','M 323 597 C 311 599 304 609 303 623 C 302 630 306 635 314 636 L 328 627 L 333 609 Z','shoe',1,'far_shoe',2.1),
        s('S15 far trouser leg bent backward','M 322 608 L 351 610 L 369 627 L 357 637 L 354 659 C 352 674 342 681 331 675 C 323 671 319 650 315 640 L 310 630 Z','graduate',2,'far_leg',2.5),
        s('S15 far calf shade','M 322 614 L 333 618 L 332 669 C 326 666 322 648 319 637 L 315 630 Z','graduate_shade',2.1,'far_leg'),
        s('S15 raised near shoe','M 370 662 L 411 661 C 420 666 424 671 421 681 L 414 695 C 409 702 400 701 391 696 C 382 691 373 682 370 676 Z','shoe',3,'near_shoe',2.5),
        s('S15 thigh and folded near calf','M 350 614 L 388 603 C 407 604 426 618 441 627 L 443 631 C 438 647 430 659 417 665 C 406 671 384 675 372 669 L 369 664 L 370 651 C 375 645 384 641 393 640 L 372 632 Z','graduate',4,'near_leg',2.6),
        s('S15 bent knee cloth shade','M 356 619 L 374 625 L 394 637 L 402 639 C 389 643 382 646 375 651 L 373 664 C 385 669 402 668 415 664 C 406 671 385 672 375 669 L 371 665 L 372 653 L 376 648 L 393 640 L 371 632 Z','graduate_shade',4.1,'near_leg'),
        s('S15 graduate torso','M 327 486 L 341 479 L 364 486 L 393 478 L 407 491 L 415 519 L 404 542 L 395 608 C 381 616 356 619 338 615 L 321 610 L 321 560 L 309 536 L 308 514 L 315 498 Z','graduate',6,'body',2.4),
        s('S15 torso dark plane','M 374 499 L 392 485 L 404 500 L 400 545 L 393 606 C 384 610 375 613 365 614 L 365 540 Z','graduate_shade',7,'body'),
        s('S15 neck above graduate collar','M 344 478 L 379 480 L 378 488 C 375 496 371 499 365 499 L 347 490 Z','skin',10,'neck',1.6),
        s('S15 folded graduate collar','M 339 479 L 350 486 L 365 496 L 379 487 L 388 478 L 394 480 L 385 508 L 374 519 L 361 515 L 339 500 L 331 488 Z','graduate',12,'collar',1.7),
        s('S15 dark collar throat','M 366 498 L 377 492 L 373 509 L 376 514 L 369 520 L 359 515 Z','graduate_shade',13,'collar'),
        s('S15 bent far sleeve under crossed arm','M 393 485 L 407 491 L 436 526 C 444 537 444 545 436 548 L 409 547 L 389 540 L 383 525 L 397 514 L 404 525 L 418 531 L 409 514 Z','graduate',15,'crossed_arm_far',2.4),
        s('S15 far sleeve lit plane','M 402 499 L 412 512 L 432 531 C 437 537 438 542 433 544 L 410 541 L 398 535 L 402 529 L 421 533 L 414 518 Z','graduate_lit',16,'crossed_arm_far'),
        s('S15 far resting hand on upper arm','M 393 512 L 400 512 L 401 510 L 405 510 L 408 513 L 412 514 L 414 517 L 418 519 L 418 522 L 414 522 L 411 519 L 412 523 L 409 523 L 406 519 L 407 522 L 403 521 L 399 517 L 392 515 Z','skin',18,'resting_hand_far',.9),
        s('S15 near sleeve crossing body','M 314 499 C 306 512 303 537 308 557 L 317 569 C 344 559 376 542 394 532 C 400 528 402 521 399 516 C 397 513 393 513 388 516 L 342 536 L 330 516 L 327 507 Z','graduate',20,'crossed_arm_near',2.4),
        s('S15 near sleeve underside','M 309 551 L 318 565 L 368 543 L 392 529 L 396 519 C 400 521 397 528 392 532 L 343 558 L 317 570 Z','graduate_shade',21,'crossed_arm_near'),
        s('S15 visible relaxed fingertips over sleeve','M 341 527 C 348 522 358 519 369 518 L 376 518 L 377 522 L 371 524 L 363 525 L 356 530 C 353 533 350 533 352 529 L 357 524 L 350 528 L 346 534 C 344 536 341 535 343 531 L 347 527 L 340 533 L 337 535 C 334 536 333 533 336 530 Z','skin',23,'resting_hand_near',1.0),
        stroke('S15 natural fingertip crease','M 360 524 L 355 528',23.1,'resting_hand_near',.45),
        s('S15 far ear','M 398 442 C 403 439 405 444 403 451 L 400 458 L 396 456 Z','skin',24,'head',1.5),
        s('S15 near ear','M 330 449 C 323 445 320 450 323 459 C 324 465 328 468 332 466 Z','skin',24,'head',1.6),
        s('S15 smiling graduate skull','M 331 425 L 356 424 L 369 427 L 389 423 L 395 430 L 398 444 L 399 467 C 394 477 379 489 369 491 C 355 490 338 480 334 472 L 330 456 Z','skin',25,'head',2.0),
        s('S15 skull side tone','M 332 427 L 337 427 L 338 458 L 344 477 L 357 486 C 345 482 336 475 334 468 L 331 456 Z','skin_shade',26,'head'),
        s('S15 hair visible below mortarboard','M 330 419 L 392 416 L 399 441 L 396 442 L 390 424 L 370 428 L 358 425 L 337 429 L 335 445 L 331 447 Z','hair',27,'head',1.4),
        s('S15 mortarboard plane','M 305 403 L 389 384 L 406 412 L 334 430 Z','hat',28,'head',1.4),
        s('S15 mortarboard fitted band','M 333 412 L 387 406 L 395 424 L 370 427 L 359 425 L 333 432 Z','hat_shade',29,'head',1.0),
        s('S15 near happy brow','M 338 444 C 345 438 353 438 360 439 L 359 441 C 351 441 345 442 337 447 Z','ink',30,'face'),
        s('S15 far happy brow','M 373 437 C 380 435 387 437 392 439 L 392 441 C 385 439 380 438 373 439 Z','ink',30,'face'),
        s('S15 near weighted eye','M 339 449 C 347 446 354 447 361 447 L 361 450 L 356 451 L 356 455 C 352 459 345 459 340 456 Z','ink',31,'face'),
        s('S15 far weighted eye','M 372 445 C 378 443 385 444 389 445 L 389 447 L 385 448 L 385 452 C 380 455 375 454 372 452 Z','ink',31,'face'),
        stroke('S15 source nose underside','M 367 466 C 370 468 374 468 377 465',32,'face',.65),
        s('S15 held graduate grin','M 345 469 C 358 474 375 471 388 465 C 393 463 395 469 390 475 C 382 485 366 488 354 482 C 348 479 343 473 345 469 Z','ink',33,'face'),
        s('S15 held grin teeth','M 347 471 C 360 476 375 472 390 467 L 388 473 C 378 480 362 482 352 476 Z','white',34,'face'),
        s('S15 small lower tongue accent','M 356 480 C 363 482 371 482 378 480 C 374 484 365 486 359 483 Z','tongue',34.1,'face'),
    ]


def get_pose_spec(shot_id,frame):
    from .owner_heart_graduate_tracks_r03 import placement_at,receipt_at
    if shot_id=='V01_S10' and 207<=frame<=217:
        state=heart_mouth_state(frame)
        spec={'factory':lambda:heart209(frame),'drawing_id':'owner_s10_temple_hands_'+state,
            'reference_frame':209,'frames':[207,217],'view':'bent_front_threequarter_toward_car',
            'expression':'heart_eyes_'+state,'head_pivot':[378,301],'body_pivot':[431,405],
            'eye_centres_canvas':{'far':[359,271],'near':[383,262]},
            'head_landmarks_canvas':{'crown':[383,190],'chin':[378,305],'neck':[389,303]},
            'contact_landmarks_canvas':{'near_sole':[501,588]},
            'contact_groups':{'near_sole':'near_shoe'},'contact_layers':{'near_sole':3},
            'single_visible_sole':{'landmark':'near_sole','group':'near_shoe'},
            'ground_surface':'Open lot continuous paving',
            'ground_source_evidence':{'near_sole':{'observed_frame':209,'current_frame_visibility':'VISIBLE_SOURCE_SOLE'},
                'far_leg':{'current_frame_visibility':'OCCLUDED_BY_CAR','hidden_foot_drawn':False,'hidden_support_contact_claimed':False}},
            'contact_binding_status':'NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE',
            'depth_anchor':'owner_s10_pelvis','palette':S10_PALETTE,
            'support_status':'HELD_STANCE_ONE_VISIBLE_SOLE_NATIVE_OCCLUSION_AND_SUPPORT_PENDING_HIDDEN_FOOT_NOT_CLAIMED',
            'gaze_status':'SOURCE_SYMBOLIC_HEART_EYES_AND_HEAD_TILT_TOWARD_CAR_NO_PUPILS',
            'native_dependencies':['ground','vehicle_shell','owner_s10_pelvis']}
    elif shot_id=='V01_S15' and 279<=frame<=290:
        spec={'factory':graduate285,'drawing_id':'owner_s15_airborne_folded_arms_hold',
            'reference_frame':285,'frames':[279,290],'view':'front_threequarter_airborne',
            'expression':'weighted_eyes_toothy_grin','head_pivot':[369,488],'body_pivot':[361,605],
            'eye_centres_canvas':{'near':[349,453],'far':[380,449]},
            'head_landmarks_canvas':{'cap_top':[389,384],'chin':[369,491],'neck':[366,498]},
            'contact_landmarks_canvas':{},'contact_groups':{},'contact_layers':{},
            'contact_binding_status':'NO_VISIBLE_SURFACE_CONTACT',
            'depth_anchor':'graduation_stand','palette':S15_PALETTE,
            'vertical_native_art_plane':{'anchor':'graduation_stand',
                'ground_surface':'S15 continuous street at vehicle tire contact',
                'ground_depth_ray_canvas':[385,745],
                'airborne_groups':['far_shoe','near_shoe'],
                'minimum_visible_ground_clearance_m':.01},
            'support_status':'AIRBORNE_FOLDED_LEGS_NO_FOOT_SUPPORT_CONTACT_NATIVE_HEIGHT_AND_CAST_SHADOW_PENDING',
            'gaze_status':'SOURCE_HEAVY_HAPPY_LIDS_NO_ADDED_PUPIL_TARGET',
            'native_dependencies':['graduation_stand','ground','physical_day_key']}
    else:return None
    spec.update(source_sha256=SOURCE_SHA256,measured_placement=placement_at(shot_id,frame),
        placement_evidence=receipt_at(shot_id,frame),native_visibility_flags={'visible_shadow':True},
        native_visual_pass=False,native_motion_pass=False,
        warning='Source-held drawings with numeric placement only. S10 early204206 is handled by its source-specific entry library because whole-pose similarity did not agree with independent head registration. The source-specific palette is not native lighting/shadow acceptance. S10 hidden foot is not drawn or claimed as support; S15 is airborne and its actual ground clearance must remain positive.')
    return spec
