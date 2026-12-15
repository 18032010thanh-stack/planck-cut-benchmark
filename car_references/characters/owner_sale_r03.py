"""Observed owner listening views during the V01 sale conversation.

S19 has a small oblique front skull and a visible four-finger cash grip.
S20 is a separately authored rear view; its eyes and far cash hand are hidden.
S21 reuses the observed front skull family at uniform scale with a new sad
expression. The buyer's foreground gesture is owned by the buyer library.
No foot, hidden grasp, glass occlusion or metric body contact is certified.
"""
from __future__ import annotations

import math
from .artwork_r01 import shape, stroke, front_deadpan
from .native_candidate import transform_path

SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
AVAILABLE_CANONICAL_FRAMES = [410,439,466]
PALETTE = {"ink":"090402","skin":"D6A18C","skin_shade":"D59A86",
           "hair":"302018","hair_shade":"281A14","red":"D9301E",
           "red_shade":"BF0A00","red_lit":"DF3927","grey":"676765","grey_lit":"737371"}


def front410():
    s=shape
    return [
        s('S19 cropped trousers behind actual cabin','M 354 477 L 450 476 L 459 625 L 404 625 L 398 523 L 392 625 L 349 625 Z','grey',1,'body',2.7),
        s('S19 hanging free hand behind buyer arm','M 459 457 L 480 459 L 484 475 C 486 483 486 496 482 506 L 477 504 C 479 495 480 488 478 483 L 475 482 L 474 492 L 467 494 L 458 488 L 453 483 L 448 480 L 451 476 L 457 479 L 462 481 L 463 478 L 457 474 L 451 473 L 449 468 L 455 464 Z','skin',3,'free_hand',1.5),
        stroke('S19 relaxed knuckle fold','M 460 480 L 469 478 L 474 483',3.1,'free_hand',.8),
        stroke('S19 relaxed second fold','M 460 487 L 469 485 L 473 489',3.2,'free_hand',.7),
        s('S19 front torso and downturned far sleeve','M 365 326 L 345 343 L 335 373 L 353 411 L 353 482 C 373 490 402 484 424 487 L 451 479 L 453 411 L 469 465 L 488 460 L 462 365 L 451 334 L 430 328 L 425 310 L 410 307 L 397 316 L 380 307 Z','red',5,'body',3.3),
        s('S19 narrow torso shade','M 354 362 L 373 368 L 384 405 L 388 484 L 356 480 Z','red_shade',6,'body'),
        s('S19 far sleeve shade','M 449 370 L 459 389 L 478 461 L 469 463 L 453 411 Z','red_shade',6.2,'body'),
        s('S19 raised cash forearm sleeve','M 349 346 L 357 361 L 351 397 L 354 414 L 344 429 C 334 429 325 421 321 413 C 317 406 319 399 321 392 L 337 354 Z','red',7,'cash_arm',2.8),
        s('S19 raised sleeve warm plane','M 343 355 L 349 359 L 343 391 L 346 407 L 340 416 C 333 413 329 407 330 400 Z','red_lit',8,'cash_arm'),
        s('S19 short neck','M 379 298 L 408 298 L 410 315 L 397 323 L 381 316 Z','skin',10,'neck',1.9),
        s('S19 listening collar','M 368 309 L 379 305 L 388 313 L 397 318 L 408 309 L 425 311 L 426 329 L 409 337 L 393 339 L 375 328 Z','red',12,'collar',2.0),
        s('S19 collar side plane','M 374 310 L 380 309 L 388 317 L 398 322 L 393 334 L 377 326 Z','red_shade',13,'collar'),
        s('S19 short throat opening','M 390 317 L 404 316 L 397 330 Z','ink',14,'collar'),
        s('S19 screen left ear','M 354 268 C 347 265 346 270 347 278 C 348 285 351 290 356 289 Z','skin',20,'head',1.9),
        s('S19 screen right ear','M 427 266 C 435 261 437 265 436 273 C 436 281 432 287 426 287 Z','skin',20,'head',1.9),
        s('S19 independent oblique front skull','M 357 239 L 378 234 L 389 238 L 401 232 L 426 233 L 428 270 L 425 292 C 419 300 407 306 397 310 C 384 309 369 302 358 295 L 354 272 Z','skin',22,'head',2.5),
        s('S19 face side plane','M 358 240 L 378 236 L 388 240 L 390 307 C 378 305 366 299 360 293 L 356 272 Z','skin_shade',23,'head'),
        s('S19 separately drawn slanted crown','M 349 224 L 367 198 L 417 193 L 439 216 L 430 258 L 425 257 L 426 233 L 401 232 L 389 238 L 378 234 L 357 240 L 354 268 L 351 267 Z','hair',24,'head',3.0),
        s('S19 crown shaded side','M 351 224 L 368 201 L 375 204 L 381 224 L 382 235 L 377 233 L 357 238 L 354 263 Z','hair_shade',25,'head'),
        s('S19 sad raised inner left brow','M 360 257 C 366 253 377 253 383 250 C 385 249 385 251 383 252 C 375 257 367 259 360 260 Z','ink',27,'face'),
        s('S19 sad right brow','M 399 253 C 407 255 414 249 420 250 L 425 254 L 425 256 C 420 253 415 254 409 256 L 400 257 Z','ink',27,'face'),
        s('S19 near low heavy eye','M 400 263 C 407 264 414 262 420 262 C 423 262 423 264 420 265 C 418 270 413 272 407 271 C 402 270 400 267 400 263 Z','ink',28,'face'),
        s('S19 far low heavy eye','M 364 267 C 371 266 377 264 383 262 C 386 261 385 264 383 265 C 381 271 374 274 367 273 C 364 273 362 269 364 267 Z','ink',28,'face'),
        s('S19 tiny nose underside','M 385 281 C 388 282 392 282 396 280 C 392 284 389 284 385 281 Z','ink',29,'face'),
        stroke('S19 quiet sad mouth','M 379 292 C 386 288 395 288 402 291',30,'face',1.8),
        s('S19 cash palm and rounded fingers','M 335 415 C 338 412 344 411 349 411 L 353 411 L 354 416 L 343 419 L 353 420 L 353 425 L 342 427 L 351 428 L 352 433 L 341 434 L 350 435 L 350 440 L 340 441 C 335 441 332 438 331 434 L 330 424 C 330 421 332 417 335 415 Z','skin',36,'cash_hand',1.3),
        stroke('S19 cash finger separation','M 334 421 L 347 419 M 334 428 L 346 427 M 335 435 L 345 434',37,'cash_hand',.55),
    ]


def rear439():
    s=shape
    return [
        s('S20 cropped rear trousers','M 415 776 L 562 773 L 580 1100 L 495 1100 L 502 835 C 484 852 476 875 470 915 L 460 1100 L 382 1100 L 397 860 Z','grey',1,'body',5.0),
        s('S20 trouser side plane','M 417 793 L 440 800 L 428 850 L 411 1000 L 407 1100 L 386 1100 L 401 862 Z','grey_lit',2,'body'),
        s('S20 visible relaxed palm and fingers','M 390 777 L 429 790 L 427 820 L 424 844 C 422 850 417 850 414 846 L 411 828 L 410 842 C 410 848 404 850 400 846 L 396 831 L 395 843 C 392 849 388 848 385 844 L 383 826 L 378 835 L 373 831 L 375 815 C 378 803 383 793 390 777 Z','skin',3,'free_hand',2.6),
        stroke('S20 relaxed thumb root','M 391 803 L 383 819',3.1,'free_hand',1.0),
        s('S20 rear torso continues outside camera','M 471 488 L 512 476 L 556 486 L 588 581 L 578 772 C 545 789 501 801 462 792 L 423 784 L 445 699 L 449 564 Z','red_shade',5,'body',5.6),
        s('S20 rear broad cloth plane','M 508 489 L 545 490 L 569 577 L 565 769 C 532 784 498 789 470 784 L 447 780 L 462 691 L 470 566 Z','red',6,'body'),
        s('S20 back neck and visible left cheek','M 455 351 L 561 347 L 568 422 L 542 436 L 542 468 L 503 472 L 504 445 L 472 450 C 465 450 465 445 463 440 L 449 393 Z','skin',10,'head',3.7),
        s('S20 near ear inside rear skull','M 478 367 C 484 365 493 371 496 379 L 497 398 C 493 402 488 403 484 402 C 490 401 491 398 491 394 L 489 381 C 487 374 482 371 478 371 Z','ink',11,'head'),
        s('S20 neck side shadow','M 508 448 L 535 438 L 540 466 L 507 470 Z','skin_shade',12,'head'),
        s('S20 rear folded collar','M 471 476 L 505 464 L 548 465 L 563 487 L 546 511 L 518 511 L 493 500 L 471 500 Z','red',14,'collar',3.1),
        s('S20 collar red fold','M 512 469 L 540 470 L 554 485 L 542 505 L 518 505 L 498 496 L 519 491 Z','red_shade',15,'collar'),
        s('S20 continuous hanging sleeve','M 472 501 C 484 494 507 503 518 519 L 526 556 L 513 640 L 498 695 L 450 768 L 436 795 C 428 801 404 791 393 787 C 385 783 379 778 378 771 L 428 685 C 437 660 437 624 441 589 L 444 548 Z','red_shade',17,'near_arm',5.4),
        s('S20 upper sleeve broad red plane','M 474 504 C 484 499 496 504 505 514 L 505 551 L 489 601 L 479 648 L 462 696 L 405 787 C 395 782 389 777 387 770 L 435 687 C 442 665 442 629 447 589 L 449 551 Z','red',18,'near_arm'),
        s('S20 angular rear crown clipped by right image','M 464 251 L 558 231 L 587 260 L 586 355 L 473 364 L 470 353 L 461 354 L 459 347 L 454 323 L 453 279 Z','hair',24,'head',5.0),
        s('S20 rear crown broad side plane','M 464 254 L 507 245 L 508 290 L 483 302 L 481 357 L 476 358 L 473 350 L 465 351 L 462 342 L 458 322 L 458 279 Z','hair_shade',25,'head'),
    ]


def front466():
    s=shape
    rows=[
        s('S21 torso continuing behind actual door','M 219 514 L 195 527 L 168 572 L 151 632 L 200 696 L 403 707 L 391 620 L 365 529 L 334 515 L 331 498 L 313 493 L 302 506 L 253 506 L 240 495 L 219 503 Z','red',5,'body',4.7),
        s('S21 left chest side plane','M 208 530 L 240 535 L 253 571 L 260 645 L 250 698 L 205 691 L 173 631 L 188 572 Z','red_shade',6,'body'),
        s('S21 hanging far sleeve shade','M 339 545 L 349 565 L 367 619 L 373 680 L 355 680 L 342 611 Z','red_shade',6.1,'body'),
        s('S21 raised cash sleeve behind buyer gesture','M 201 530 C 215 530 224 544 221 557 L 213 581 L 240 582 L 246 600 L 217 612 L 182 634 L 165 625 C 168 605 176 578 184 557 Z','red',7,'cash_arm',3.8),
        s('S21 wrist fragment beside cash behind buyer hand','M 227 585 C 233 582 239 580 245 582 L 251 591 L 246 608 L 235 612 L 225 601 Z','skin',9,'cash_hand',1.3),
        s('S21 short front neck','M 253 491 L 302 491 L 303 511 L 279 518 L 253 510 Z','skin',10,'neck',2.5),
        s('S21 front folded listening collar','M 221 504 L 240 496 L 251 503 L 253 511 L 279 518 L 303 511 L 305 502 L 317 494 L 332 501 L 334 519 L 308 534 L 279 549 L 245 534 L 221 523 Z','red',12,'collar',2.8),
        s('S21 collar left fold','M 225 508 L 239 502 L 251 511 L 276 522 L 279 543 L 252 531 Z','red_shade',13,'collar'),
        s('S21 throat black triangle','M 272 515 L 286 515 L 279 534 Z','ink',14,'collar'),
    ]
    # The source front skull keeps its proportions. No XY squash is used to
    # make the S19 oblique view or the S20 rear view from this front drawing.
    for item in front_deadpan():
        if item['group']!='head':continue
        item=dict(item);item['name']='S21 reused front family '+item['name']
        item['path']=transform_path(item['path'],scale=.8,rotation_degrees=0.,
            translation_canvas=(7.,0.),pivot_canvas=(270.,505.))
        item['outline_width']*=.8;rows.append(item)
    rows.extend([
        s('S21 sad left listening brow','M 229 424 C 239 424 253 424 263 420 C 266 419 267 423 264 425 C 253 429 239 429 230 428 C 227 428 226 425 229 424 Z','ink',27,'face'),
        s('S21 sad right listening brow','M 289 421 C 301 426 314 425 322 426 C 326 426 326 429 323 430 C 310 430 297 429 289 425 Z','ink',27,'face'),
        s('S21 low near heavy eye','M 289 436 C 299 438 310 438 320 437 C 324 437 324 440 321 441 C 320 446 318 449 312 450 L 298 450 C 292 448 291 444 291 442 L 287 439 Z','ink',28,'face'),
        s('S21 low far heavy eye','M 237 436 C 246 439 257 438 267 437 C 271 437 271 441 267 441 C 266 448 261 451 254 451 L 249 451 C 243 450 241 446 240 442 L 235 440 Z','ink',28,'face'),
        s('S21 small nose underside','M 270 462 C 275 465 281 465 286 462 C 280 468 275 467 270 462 Z','ink',29,'face'),
        stroke('S21 quiet slightly downturned mouth','M 262 484 C 273 481 284 482 295 484',30,'face',2.2),
    ])
    return rows


def get_pose_spec(shot_id,frame):
    if (isinstance(frame,bool) or not isinstance(frame,(int,float)) or
            not math.isfinite(frame) or int(frame)!=frame):return None
    if shot_id=='V01_S19' and 393<=frame<=422:
        spec={'factory':front410,'drawing_id':'owner_s19_sad_listening_front_cash',
              'reference_frame':410,'frames':[393,422],'view':'slight_oblique_front',
              'expression':'sad_heavy_eyes_closed_downturned_mouth',
              'head_pivot':[397,310],'body_pivot':[399,482],
              'head_landmarks_canvas':{'crown':[394,195],'chin':[397,310],'neck':[397,320]},
              'eye_centres_canvas':{'screen_left':[374,270],'screen_right':[411,267]},
              'contact_landmarks_canvas':{'cash_fingers_front':[352,414]},
              'contact_groups':{'cash_fingers_front':'cash_hand'},
              'contact_layers':{'cash_fingers_front':36},
              'native_plane_contacts':[{'landmark':'cash_fingers_front','group':'cash_hand',
                  'clearance_m':.0015,'mesh_name':'V01 USD100 obverse'}],
              'contact_binding_status':'EXPLICIT_NATIVE_PLANE_CONTACTS',
              'support_status':'LOWER_BODY_OCCLUDED_BY_ACTUAL_CABIN_NO_VISIBLE_SOLE_CLAIM',
              'gaze_status':'OBSERVED_DOWNCAST_OWNER_LISTENING_TO_BUYER_NO_ADDED_IRIS'}
    elif shot_id=='V01_S20' and 423<=frame<=455:
        spec={'factory':rear439,'drawing_id':'owner_s20_rear_listening_hold',
              'reference_frame':439,'frames':[423,455],'view':'rear_over_shoulder',
              'expression':'FACE_AND_EYES_NOT_VISIBLE',
              'head_pivot':[510,446],'body_pivot':[497,791],
              'head_landmarks_canvas':{'crown':[499,244],'visible_jaw':[474,449],'neck':[508,468]},
              'eye_centres_canvas':{},'contact_landmarks_canvas':{},'contact_groups':{},'contact_layers':{},
              'contact_binding_status':'NO_VISIBLE_SURFACE_CONTACT',
              'support_status':'FEET_CROPPED_AND_CASH_HAND_HIDDEN_BEHIND_BODY_NO_CONTACT_CLAIM',
              'gaze_status':'EYES_OCCLUDED_REAR_VIEW_NO_GAZE_AXIS_INVENTED'}
    elif shot_id=='V01_S21' and 456<=frame<=474:
        spec={'factory':front466,'drawing_id':'owner_s21_front_listening_behind_buyer_gesture',
              'reference_frame':466,'frames':[456,474],'view':'front',
              'expression':'sad_heavy_eyes_closed_neutral_mouth',
              'head_pivot':[277,505],'body_pivot':[279,670],
              'head_landmarks_canvas':{'crown':[277,344.2],'chin':[277,505],'neck':[279,517]},
              'eye_centres_canvas':{'screen_left':[253,444],'screen_right':[306,444]},
              'contact_landmarks_canvas':{},'contact_groups':{},'contact_layers':{},
              'contact_binding_status':'NO_VISIBLE_SURFACE_CONTACT',
              'support_status':'CASH_GRIP_MOSTLY_OCCLUDED_BY_BUYER_HAND_AND_LOWER_BODY_BY_NATIVE_DOOR_NO_VISIBLE_CONTACT_CLAIM',
              'gaze_status':'OBSERVED_DOWNCAST_LISTENING_OWNER_NO_IRIS_TARGET_CLAIM'}
    else:return None
    from .owner_sale_tracks_r03 import placement_at,receipt_at
    spec.update(source_sha256=SOURCE_SHA256,palette=PALETTE,depth_anchor='seller_stand',
        native_dependencies=['seller_stand','seller_cash_bundle','seller_cash_grip_left'],
        measured_placement=placement_at(shot_id,frame),
        placement_evidence=receipt_at(shot_id,frame),
        native_visual_pass=False,native_motion_pass=False,contact_pass=False,
        warning='Native car glazing, roof/window occlusion, owner-to-buyer gesture depth and retained cash must be reviewed together. No scene object or cash pose is moved by this spec.')
    if shot_id == 'V01_S19':
        spec['depth_policy'] = 'BODY_BEHIND_ACTUAL_HELD_CASH'
    return spec
