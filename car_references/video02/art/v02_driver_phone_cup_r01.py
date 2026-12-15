"""Independent anime driver master, exact source S05/F126 view.

Editable authored curves, source-derived colour targets and projected native
prop markers. No V01 character drawing, source raster/mask, generated image,
phone/cup picture or copied scene is imported. Only shape/stroke conventions
are shared. The cup and licensed phone remain separate native geometry.
This first master is F126 only; it does not substitute a still for the source
cup-lowering action. The actually viewed S05 exposure map is separate.
"""
from __future__ import annotations
import re
from .artwork_r01 import shape, stroke

REVISION = 'CAR_V02_ANIME_DRIVER_PHONE_CUP_R01_F126_NATIVE_REVIEW_PENDING'
SOURCE_SHA256 = 'e2dae0b453dad537dc5bcff0ef87b1f383dec882cb08cb80776433eaa86528f6'
CANVAS = (540, 960)
PALETTE = {
    'ink': '2C201A', 'skin': 'FBCFC9', 'skin_face': 'FACDC8',
    'skin_shade': 'E6B4AA', 'skin_nail': 'F7D8D1', 'blush': 'E8AAA6',
    'hair_back': '543720', 'hair_dark': '704729', 'hair_shadow': 'A47250',
    'hair': 'CFA997', 'hair_light': 'DAC1B4', 'hair_lit': 'E4C9BA',
    'hair_bang': 'C6997F', 'hair_highlight': 'F3E5DE',
    'eye_white': 'F5FAFB', 'iris_deep': '162F38', 'iris': '2E5968',
    'iris_light': '4A8592', 'eye_glint': 'F7FEFF',
    'shirt': 'E4E9EB', 'shirt_lit': 'EDF2F2', 'shirt_shade': 'C5D0D1',
    'shirt_trim': '333433', 'pants': '8A3C3E', 'pants_shade': '612B2D',
    'pants_lit': '974549',
}
DISPLAY_GRADIENTS = {
    'hair': {'coordinate_group':'head','source_canvas_axis':'y',
        'stops':[[300.,'E2C9BA'],[330.,'DAC1B4'],[365.,'CFA997'],
                 [395.,'C6997F'],[435.,'A7744D'],[485.,'704829']]},
    'hair_shadow': {'coordinate_group':'head','source_canvas_axis':'y',
        'stops':[[375.,'B5825C'],[430.,'81532D'],[490.,'543720']]},
    'hair_bang': {'coordinate_group':'head','source_canvas_axis':'y',
        'stops':[[370.,'D1AE98'],[410.,'C6997F'],[460.,'9A683D']]},
    'hair_lit': {'coordinate_group':'head','source_canvas_axis':'y',
        'stops':[[260.,'EAD2C4'],[310.,'D3AD94']]},
}


def _separate_strokes(rows):
    """The shared native parser receives one connected subpath per stroke."""
    output=[]
    for row in rows:
        paths=re.split(r'(?=M\s)',row['path']) if row['stroke'] else [row['path']]
        paths=[p.strip() for p in paths if p.strip()]
        for index,path in enumerate(paths):
            copy=dict(row,path=path)
            if len(paths)>1:copy['name']+=f' part{index+1}'
            output.append(copy)
    return output


def driver_phone_cup_f126():
    """Visible lowered-cup/phone pose, including only cropped lower body.

    Phone and cup surfaces are deliberately absent. Their actual native
    geometry must sit inside these separately editable finger contours.
    The native steering wheel and seat must provide their true occlusion.
    """
    s=shape
    rows = [
        s('V02 driver cropped burgundy trousers', 'M 255 749 L 380 759 Q 394 766 396 797 L 403 861 L 409 965 L 416 1100 L 334 1100 L 326 934 L 312 912 L 295 1100 L 218 1100 L 235 861 L 242 786 Z', 'pants', 1, 'legs', 1.2),
        s('V02 driver left trouser plane', 'M 257 781 L 278 785 L 256 862 L 276 875 L 253 1100 L 220 1100 L 236 860 L 245 804 Z', 'pants_lit', 1.2, 'legs'),
        s('V02 driver lap folded shadow', 'M 254 864 L 344 886 L 326 901 L 319 936 L 306 947 L 310 902 L 281 893 L 250 883 Z', 'pants_shade', 1.4, 'legs'),
        stroke('V02 driver trouser front seam', 'M 326 790 L 342 855 L 344 881 L 360 891 M 279 789 L 263 845', 1.6, 'legs', .75),
        s('V02 driver waistband', 'M 251 753 L 377 765 L 390 781 L 384 796 Q 319 793 250 773 Z', 'pants_lit', 2, 'legs', .9),
        stroke('V02 driver waistband folds', 'M 254 761 Q 314 779 381 784 M 274 771 L 266 788 M 333 779 L 342 787 L 337 796', 2.1, 'legs', .65),
        s('V02 driver cup forearm', 'M 177 650 L 201 657 L 221 673 L 242 679 L 259 722 Q 269 742 252 750 Q 233 762 215 741 L 181 698 L 165 672 Z', 'skin', 3, 'cup_arm', 1.),
        s('V02 driver phone upper arm', 'M 447 677 L 469 686 L 483 745 L 468 765 L 449 750 L 440 714 Z', 'skin', 3.1, 'phone_arm', 1.),
        s('V02 driver pale short sleeve shirt', 'M 296 524 L 281 535 L 261 540 Q 247 549 246 576 L 238 644 L 239 670 L 263 681 L 267 721 L 252 728 L 245 738 L 256 749 Q 308 767 382 772 L 425 751 L 443 703 L 475 690 L 465 654 L 458 615 L 452 615 Q 458 582 443 549 L 380 532 L 363 516 Z', 'shirt', 5, 'body', 1.1),
        s('V02 driver shirt left side plane', 'M 270 556 Q 262 577 257 608 L 259 642 L 276 694 L 273 726 L 258 733 L 272 743 L 307 757 L 282 748 L 261 747 L 249 738 L 264 724 L 261 682 L 248 675 L 248 645 L 248 602 Q 251 568 270 556 Z', 'shirt_shade', 6, 'body'),
        s('V02 driver shirt right sleeve plane', 'M 444 552 Q 454 577 451 616 L 458 617 L 464 657 L 473 681 L 444 691 L 435 669 L 433 599 Z', 'shirt_lit', 6.1, 'body'),
        stroke('V02 driver shirt sleeve seam', 'M 442 550 Q 422 570 411 587 M 432 600 Q 431 638 440 668', 6.2, 'body', .65),
        s('V02 driver left dark sleeve trim', 'M 239 660 L 266 673 L 267 684 L 238 673 Z', 'shirt_trim', 7, 'body', .6),
        s('V02 driver right dark sleeve trim', 'M 444 688 L 474 678 L 478 691 L 449 702 Z', 'shirt_trim', 7.1, 'body', .7),
        s('V02 driver neck', 'M 300 513 L 360 506 L 365 529 L 336 550 L 315 548 L 300 532 Z', 'skin', 10, 'neck', 1.),
        s('V02 driver neck chin shadow', 'M 306 520 L 323 531 L 353 514 L 357 524 L 325 546 L 312 535 Z', 'skin_shade', 10.5, 'neck'),
        s('V02 driver left collar trim', 'M 299 523 L 317 541 L 305 550 L 296 572 L 289 552 Z', 'shirt_trim', 12, 'collar', .6),
        s('V02 driver left pale collar', 'M 299 526 L 312 539 L 303 545 L 296 560 L 294 551 Z', 'shirt_lit', 12.2, 'collar'),
        s('V02 driver right collar trim', 'M 361 516 L 380 535 L 338 575 L 327 548 L 321 552 L 317 541 L 331 543 Z', 'shirt_trim', 12.3, 'collar', .7),
        s('V02 driver right pale collar', 'M 360 521 L 372 534 L 343 561 L 334 542 Z', 'shirt_lit', 12.5, 'collar'),
        stroke('V02 driver shirt opening seam', 'M 320 554 L 309 589', 13, 'body', .55),
        s('V02 driver rear tied hair upper silhouette', 'M 265 307 Q 281 270 306 260 Q 318 255 332 261 Q 365 270 386 300 L 402 320 L 325 324 Z', 'hair_lit', 18, 'head', 1.),
        s('V02 driver back hair outer silhouette', 'M 268 306 Q 247 315 234 339 L 221 329 L 236 350 Q 214 379 207 420 Q 200 467 182 493 L 205 482 L 198 506 L 222 493 L 217 515 L 241 485 L 251 507 L 263 480 L 281 500 L 299 527 L 346 534 Q 374 541 386 539 Q 398 530 403 478 L 421 509 L 414 480 L 435 474 L 451 520 L 451 477 L 466 469 L 457 451 L 466 446 L 452 426 L 454 386 L 482 386 Q 466 384 452 368 L 429 336 L 396 307 Z', 'hair_back', 9, 'head', 1.2),
        s('V02 driver back hair left plane', 'M 258 320 Q 222 354 218 401 L 214 447 L 199 484 L 217 471 L 211 494 L 236 468 L 240 430 L 256 379 Z', 'hair_dark', 9.1, 'head'),
        s('V02 driver back hair right plane', 'M 404 340 Q 444 371 450 411 L 451 458 L 458 467 L 440 453 L 442 495 L 428 458 L 406 446 Z', 'hair_shadow', 9.2, 'head'),
        s('V02 driver screen left ear glimpse', 'M 260 441 Q 253 438 254 454 Q 254 468 264 477 L 270 470 Z', 'skin_shade', 20, 'head', .8),
        s('V02 driver screen right ear glimpse', 'M 391 441 Q 403 437 405 450 Q 406 467 394 477 L 387 468 Z', 'skin_shade', 20.1, 'head', .8),
        s('V02 driver soft front threequarter face', 'M 268 413 L 286 392 Q 308 379 333 393 L 379 411 L 396 439 L 394 467 Q 390 493 367 510 Q 341 530 321 533 Q 296 522 277 506 Q 260 489 258 462 L 260 435 Z', 'skin_face', 22, 'head', 1.1),
        s('V02 driver screen left white eye', 'M 265 443 Q 283 435 303 447 L 302 468 Q 286 474 271 471 Q 265 459 265 443 Z', 'eye_white', 24, 'face'),
        s('V02 driver screen right white eye', 'M 348 443 Q 367 433 390 438 L 389 464 Q 371 472 349 468 Q 345 456 348 443 Z', 'eye_white', 24, 'face'),
        s('V02 driver screen left iris border', 'M 276 444 Q 290 442 298 452 Q 302 460 298 468 Q 286 471 273 468 Q 270 455 276 444 Z', 'iris_deep', 24.1, 'face'),
        s('V02 driver screen right iris border', 'M 361 441 Q 376 437 383 450 Q 387 458 382 468 L 359 470 Q 353 455 361 441 Z', 'iris_deep', 24.1, 'face'),
        s('V02 driver screen left blue iris', 'M 278 449 Q 287 445 294 451 L 297 461 L 295 468 L 277 469 Q 273 460 278 449 Z', 'iris', 24.2, 'face'),
        s('V02 driver screen right blue iris', 'M 363 445 Q 373 442 379 450 L 382 461 L 379 469 L 361 469 Q 357 457 363 445 Z', 'iris', 24.2, 'face'),
        s('V02 driver screen left lower iris light', 'M 277 461 Q 285 464 296 459 L 295 467 Q 287 470 278 468 Z', 'iris_light', 24.3, 'face'),
        s('V02 driver screen right lower iris light', 'M 361 461 Q 369 463 381 458 L 379 467 Q 370 470 362 468 Z', 'iris_light', 24.3, 'face'),
        s('V02 driver left oval eye glint', 'M 274 460 C 270 459 269 465 272 468 C 276 471 281 467 281 463 C 280 460 278 459 274 460 Z', 'eye_glint', 24.4, 'face'),
        s('V02 driver right oval eye glint', 'M 363 459 C 358 458 356 464 359 467 C 363 470 369 466 369 462 C 369 459 366 458 363 459 Z', 'eye_glint', 24.4, 'face'),
        s('V02 driver left upper lash', 'M 262 442 Q 280 437 298 442 L 304 448 L 299 445 Q 280 439 265 447 L 264 453 Z', 'ink', 25, 'face'),
        s('V02 driver right upper lash', 'M 346 442 Q 366 434 389 434 L 394 440 L 389 438 Q 374 436 360 443 L 348 446 Z', 'ink', 25, 'face'),
        stroke('V02 driver eye lower left contour', 'M 271 472 Q 288 472 302 468', 25.1, 'face', .65),
        stroke('V02 driver eye lower right contour', 'M 349 468 Q 372 472 389 464', 25.1, 'face', .65),
        stroke('V02 driver left brow glimpse', 'M 266 416 Q 279 416 294 424', 26, 'face', 1.1),
        stroke('V02 driver right brow glimpse', 'M 349 418 Q 365 409 380 410', 26, 'face', 1.1),
        stroke('V02 driver tiny nose', 'M 322 484 Q 323 488 322 490', 27, 'face', .8),
        stroke('V02 driver quiet closed smile', 'M 313 500 Q 324 508 338 500', 27.2, 'face', .65),
        s('V02 driver left blush hatch1', 'M 274 483 L 280 478 L 280.6 478.6 L 274.6 483.6 Z', 'blush', 27.3, 'face'),
        s('V02 driver left blush hatch2', 'M 279 486 L 287 479 L 287.6 479.6 L 279.6 486.6 Z', 'blush', 27.3, 'face'),
        s('V02 driver left blush hatch3', 'M 285 489 L 292 482 L 292.6 482.6 L 285.6 489.6 Z', 'blush', 27.3, 'face'),
        s('V02 driver right blush hatch1', 'M 352 486 L 360 479 L 360.6 479.6 L 352.6 486.6 Z', 'blush', 27.3, 'face'),
        s('V02 driver right blush hatch2', 'M 358 489 L 366 481 L 366.6 481.6 L 358.6 489.6 Z', 'blush', 27.3, 'face'),
        s('V02 driver right blush hatch3', 'M 364 490 L 373 482 L 373.6 482.6 L 364.6 490.6 Z', 'blush', 27.3, 'face'),
        s('V02 driver right blush hatch4', 'M 371 489 L 377 483 L 377.6 483.6 L 371.6 489.6 Z', 'blush', 27.3, 'face'),
        s('V02 driver independent front crown and fringe', 'M 233 353 Q 245 322 275 308 L 296 303 L 282 298 Q 311 294 326 310 L 355 293 L 349 310 Q 386 308 413 325 Q 435 345 445 372 Q 459 383 478 386 Q 466 391 450 385 Q 452 414 466 444 C 448 440 430 428 417 410 Q 430 441 448 456 C 430 450 413 440 400 425 L 382 397 Q 368 390 345 379 Q 348 408 376 432 C 350 422 329 396 318 370 Q 312 392 299 414 L 291 440 Q 290 428 288 414 L 274 440 L 276 407 Q 263 431 259 442 L 252 469 L 243 484 L 243 454 Q 239 479 230 493 L 233 463 L 213 500 Q 220 479 220 462 L 220 422 L 230 379 Z', 'hair', 30, 'head', 1.1),
        s('V02 driver left fringe shadow plane', 'M 237 372 L 250 379 L 250 402 L 258 392 L 253 428 L 243 456 L 235 476 L 238 446 L 226 474 L 226 435 L 227 408 Z', 'hair_shadow', 30.2, 'head'),
        s('V02 driver right fringe warm plane', 'M 377 372 L 403 379 L 417 374 Q 433 398 451 425 L 456 437 Q 431 424 413 406 L 405 394 L 417 418 Q 431 438 439 449 L 428 444 Q 397 415 384 391 Z', 'hair_bang', 30.2, 'head'),
        s('V02 driver central bang shadow', 'M 319 368 Q 330 394 346 409 L 366 427 Q 346 420 329 400 L 318 379 L 307 401 L 292 428 L 298 405 Z', 'hair_shadow', 30.3, 'head'),
        stroke('V02 driver central crown part', 'M 306 355 Q 311 352 317 359', 31, 'head', .7),
        stroke('V02 driver central fringe separation', 'M 328 363 Q 329 392 355 417 M 292 369 L 280 411 M 366 377 Q 385 389 398 409', 31.1, 'head', .8),
        s('V02 driver left angular hair highlight', 'M 242 370 L 242 381 L 236 390 L 242 385 L 244 396 L 249 382 L 261 388 L 284 385 L 261 384 L 248 379 L 246 386 Z', 'hair_highlight', 32, 'head'),
        s('V02 driver right angular hair highlight', 'M 371 382 L 400 382 L 399 374 L 417 386 L 414 372 L 433 398 L 419 389 L 409 382 L 411 388 L 396 385 Z', 'hair_highlight', 32.1, 'head'),
        s('V02 driver cup palm behind case', 'M 151 596 Q 141 599 137 611 Q 134 623 139 637 L 148 649 L 165 651 L 177 623 L 173 595 Z', 'skin', 34, 'cup_palm_back', .9),
        s('V02 driver cup upper curled finger', 'M 149 589 Q 152 581 161 580 Q 170 580 168 587 L 162 593 L 160 601 L 148 600 Z', 'skin', 35, 'cup_hand', 1.),
        s('V02 driver cup middle curled finger', 'M 140 606 Q 150 601 160 602 Q 170 602 168 610 Q 166 616 157 617 L 149 617 L 154 620 L 151 634 L 138 633 Q 131 623 134 615 Z', 'skin', 35.2, 'cup_hand', 1.),
        s('V02 driver cup lower visible thumb', 'M 138 634 L 155 639 Q 169 644 162 653 Q 158 658 151 654 L 136 643 Q 130 638 134 635 Z', 'skin', 35.4, 'cup_hand', 1.),
        stroke('V02 driver cup middle nail fold', 'M 157 605 Q 155 610 162 609', 35.5, 'cup_hand', .5),
        stroke('V02 driver cup thumb nail fold', 'M 153 646 Q 149 651 157 652', 35.5, 'cup_hand', .5),
        s('V02 driver phone cupped palm and forearm', 'M 449 741 Q 451 718 440 692 L 428 674 L 415 718 Q 407 731 394 731 Q 376 733 357 714 L 340 694 Q 333 686 329 691 Q 326 696 333 703 L 347 721 Q 361 736 373 743 Q 353 732 337 731 L 324 737 Q 312 740 300 728 L 287 709 Q 280 696 275 695 Q 269 694 272 702 L 280 722 Q 287 740 303 750 Q 328 763 359 767 L 406 778 L 438 788 Q 468 798 483 790 Q 495 780 487 762 Q 480 746 467 741 Q 457 737 449 741 Z', 'skin', 40, 'phone_hand', 1.1),
        s('V02 driver phone outside visible finger', 'M 274 699 Q 270 694 267 698 Q 266 704 270 716 L 280 735 Q 290 749 309 753 L 331 759 L 304 746 L 290 732 L 280 713 Z', 'skin', 40.1, 'phone_hand', 1.),
        s('V02 driver phone thumb nail', 'M 333 692 Q 338 694 344 701 L 338 706 L 331 698 Z', 'skin_nail', 41, 'phone_hand', .6),
        s('V02 driver phone finger nail', 'M 278 700 Q 283 702 287 709 L 282 712 L 275 704 Z', 'skin_nail', 41.1, 'phone_hand', .6),
        stroke('V02 driver phone palm fold', 'M 341 733 Q 354 739 369 742', 41.3, 'phone_hand', .65),
        stroke('V02 driver phone elbow fold', 'M 449 741 Q 465 733 480 748', 41.4, 'phone_hand', .9),
    ]
    return _separate_strokes(rows)


def get_pose_spec(shot_id, frame):
    if shot_id != 'V02_S05' or type(frame) is not int or frame != 126:
        return None
    return {
        'factory':driver_phone_cup_f126,
        'drawing_id':'v02_driver_anime_front_phone_and_lowered_cup_f126',
        'role':'driver_anime','source_sha256':SOURCE_SHA256,
        'reference_frame':126,'frames':[126,126],'palette':dict(PALETTE),
        'native_display_gradients':DISPLAY_GRADIENTS,
        'native_gradient_helper':'car_references.characters.v02_driver_gradient_r01.apply',
        'view':'seated_front_threequarter_separate_anime_driver',
        'expression':'blue_open_eyes_quiet_closed_smile',
        'head_pivot':[322.,532.],'body_pivot':[329.,768.],
        'eye_centres_canvas':{'screen_left':[285.,458.],'screen_right':[372.,455.]},
        'head_landmarks_canvas':{'crown':[319.,259.],'chin':[321.,533.],'neck':[325.,544.]},
        'contact_landmarks_canvas':{
            'phone_thumb_pad':[337.,699.],'phone_index_edge':[295.,722.],
            'cup_index_pad':[165.,590.],'cup_middle_pad':[162.,609.],
            'cup_thumb_pad':[156.,648.],
        },
        'contact_groups':{'phone_thumb_pad':'phone_hand','phone_index_edge':'phone_hand',
            'cup_index_pad':'cup_hand','cup_middle_pad':'cup_hand','cup_thumb_pad':'cup_hand'},
        'contact_layers':{'phone_thumb_pad':40.,'phone_index_edge':40.,
            'cup_index_pad':35.,'cup_middle_pad':35.2,'cup_thumb_pad':35.4},
        'anatomical_landmarks_canvas':{
            'cup_shoulder':[269.,554.],'cup_elbow':[245.,735.],'cup_wrist':[177.,665.],
            'phone_shoulder':[430.,558.],'phone_elbow':[478.,770.],'phone_wrist':[422.,755.],
        },
        'native_dependencies':['V02_DRIVER_BUCKET_SEAT','V02_DRIVER_LICENSED_PHONE_CASE',
            'V02_DRIVER_CUP_BODY','V02_MAIN_STEERING_WHEEL'],
        'native_dependency_names_are_integration_requirements_not_existing_object_claims':True,
        'native_prop_registration':{
            'phone':{'kind':'SEPARATE_LICENSED_NATIVE_PHONE_CASE_NOT_ACTOR_ARTWORK',
                'observed_back_case_quad_canvas':[[309.,589.],[440.,589.],[407.,735.],[287.,731.]],
                'back_camera_cluster_visible':True,'screen_facing_driver':True,
                'hidden_case_width_depth_inferred':True,
                'contact_status':'PROJECTED_MARKERS_REQUIRE_ACTUAL_NATIVE_CASE_RAYS'},
            'cup':{'kind':'SEPARATE_NATIVE_TAPERED_CUP_WITH_RIM_NOT_ACTOR_ARTWORK',
                'observed_outer_quad_canvas':[[180.,526.],[279.,553.],[230.,702.],[143.,675.]],
                'rim_endpoints_canvas':[[180.,526.],[279.,553.]],
                'bottom_centre_canvas':[190.,685.],
                'source_label':'@lugan3d with a small original anime line emblem; author as editable native text/curves, never source pixels',
                'contact_status':'PROJECTED_MARKERS_REQUIRE_ACTUAL_NATIVE_CUP_SURFACE_RAYS'},
        },
        'required_native_occlusion':['actual_steering_wheel_before_lower_left_actor',
            'cup_body_before_hidden_palm_and_shirt','phone_case_before_shirt_and_behind_visible_grip',
            'bucket_seat_behind_driver'],
        'native_prop_layering':{'cup_palm_back':'retain_on_body_side_behind_native_cup',
            'cup_hand':'visible_fingers_bind_to_camera_side_of_native_cup_surface',
            'phone_hand':'visible_grip_binds_to_camera_side_of_native_phone_case'},
        'support_status':'SEATED_NATIVE_BUCKET_SEAT_SUPPORT_PENDING; LOWER_LEGS_CROPPED_NO_SHOES_OR_UNSEEN_ANATOMY_AUTHORED',
        'gaze_status':'SOURCE_BLUE_EYES_OPEN_NO_INVENTED_BLINK_OR_STEERING_GAZE',
        'measured_placement':{'scale':1.,'rotation_degrees':0.,'translation_canvas':[0.,0.],'pivot_canvas':[0.,0.]},
        'pose_diagnostic_only':True,'native_visual_pass':False,'native_contact_pass':False,
        'native_motion_pass':False,'full3d_anatomy_claimed':False,
        'warning':'First separate anime driver source drawing atF126. Actual phone/cup geometry and visible contacts/occlusion must be integrated. Native hair gradients use original shader nodes and authored colour stops without images. Earlier S05 cup lowering and other camera views require their own observed exposures; they cannot silently select this still.',
    }
