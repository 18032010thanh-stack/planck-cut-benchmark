"""Manually authored native-curve candidates from the V01 source observations.

No source image, trace mask, extracted SVG or generated image is embedded.
Coordinates use the preserved art_v3 540x960 drawing convention.  S06 and S24
are separate authored views: the worried 3/4 portrait is not a squashed front
face.  These candidates have NOT been rendered or visually accepted yet.
"""

PALETTE = {
    "ink": "090402", "skin": "D9AF9F", "skin_lit": "D9AF9F",
    "skin_shade": "DCA390", "hair": "3F241B", "hair_shade": "311D16",
    "red": "D93325", "red_shade": "C90A02", "red_deep": "B70700",
    "grey": "626260", "grey_lit": "7F7F7D", "shoe": "D5D5CF",
    "white": "FBFBF8",
}

# AG622 directly exposed a brighter body and hair than this shot's source.
# Keep the accepted S06 display targets independent. S24 has a stronger
# source position-dependent grade; these observed regional targets are a
# first material correction, not acceptance of the full native vignette.
S24_PALETTE = {
    "skin": "D8AE9E", "skin_lit": "D8AE9E", "skin_shade": "D7A290",
    "hair": "381F18", "hair_shade": "2B1812",
    "red": "C12D20", "red_shade": "B00A02",
    "red_collar": "D53325", "red_collar_shade": "C00A02",
    "grey": "60605E", "grey_lit": "555553",
}


def shape(name, path, color, layer, group="body", width=0.0):
    return {"name": name, "path": path, "color": color, "layer": layer,
            "group": group, "outline_width": width, "stroke": False}


def stroke(name, path, layer, group="head", width=1.5):
    return {"name": name, "path": path, "color": "ink", "layer": layer,
            "group": group, "outline_width": width, "stroke": True}


def front_deadpan():
    """S24 held body and face, canonical F622, observed through F534--622.

    Legs continue below the image; there is no invented on-screen foot pose.
    Cash itself belongs to the native prop builder, never to this drawing.
    """
    s = shape
    rows = [
        s("trousers", "M 194 795 L 349 803 L 381.244 1200 L 299.91 1200 L 270 866 L 240.09 1200 L 160.415 1200 Z", "grey", 1, width=7),
        s("trouser front plane", "M 201 805 L 264 824 L 257 854 L 230.932 1200 L 168.59 1200 Z", "grey_lit", 2),
        s("hanging cash hand", "M 136 790 L 166 800 L 160 826 C 157 829 151 829 147 826 L 150 810 C 146 808 142 810 141 814 C 138 816 137 819 136 821 C 133 825 130 826 128 821 C 124 811 127 799 132 794 Z", "skin", 3, "cash_hand", 2.6),
        stroke("cash pinch fold", "M 140 812 C 143 808 147 808 150 810", 3.1, "cash_hand", 1.1),
        s("occluded folded far finger glimpse", "M 394 821 C 393 825 391 830 392 834 L 394 836 L 397 830 Z", "skin", 2.8, "free_hand", 1.2),
        s("relaxed far hand", "M 378 784 L 405 781 C 408 796 410 809 411 822 C 413 835 410 849 406 860 L 393 856 C 395 843 397 831 396 823 C 394 818 392 814 390 811 L 385 827 L 375 825 C 376 813 376 799 378 784 Z", "skin", 3, "free_hand", 2.7),
        stroke("relaxed fingers fold", "M 409 826 C 411 837 408 850 403 858", 3.1, "free_hand", 1.0),
        s("hoodie continuous outer silhouette", "M 202 512 L 171 524 L 127 774 C 125 782 136 792 143 797 C 151 803 160 807 169 804 C 176 779 186 718 194 673 L 193 801 C 202 817 235 825 270 826 C 302 826 333 822 350 811 L 350 673 C 354 711 362 765 366 793 L 420 781 L 380 526 L 344 512 L 344 487 L 322 479 L 304 487 L 238 488 L 221 480 L 202 486 Z", "red", 5, width=8),
        s("left torso shadow", "M 206 530 L 245 553 L 253 602 L 260 651 L 262 739 L 257 819 C 231 820 205 812 197 802 L 198 694 L 188 609 L 183 573 Z", "red_shade", 6),
        s("left sleeve shadow", "M 175 549 L 180 579 L 175 647 L 150 774 L 143 791 L 134 779 Z", "red_shade", 6.1),
        s("right sleeve shadow", "M 358 584 L 366 620 L 382 695 L 383 785 L 370 789 L 352 716 L 351 636 Z", "red_shade", 6.2),
        s("neck", "M 240 478 L 303 478 L 306 505 C 300 515 284 524 271 524 C 257 524 242 518 238 508 Z", "skin", 10, "neck", 5.8),
        s("neck shadow", "M 240 488 L 265 502 L 270 522 C 257 521 244 515 241 506 Z", "skin_shade", 11, "neck"),
        s("collar", "M 203 487 L 221 480 L 240 489 L 237 500 C 242 516 254 524 270 525 C 287 525 303 514 306 501 L 303 488 L 322 480 L 343 488 L 343 514 C 336 536 306 548 270 565 C 235 550 211 536 203 514 Z", "red_collar", 12, "collar", 3.5),
        s("collar shadow left", "M 209 491 L 224 487 L 237 498 C 242 513 250 520 266 526 L 269 559 L 247 548 L 244 534 L 222 516 L 212 504 Z", "red_collar_shade", 13, "collar"),
        s("collar black throat", "M 261 522 L 278 523 L 270 547 Z", "ink", 14, "collar"),
        s("collar right fold", "M 277 528 L 290 531 L 289 549 L 274 558 L 271 548 Z", "red_collar_shade", 14.1, "collar"),
        s("screen left ear", "M 207 413 C 197 407 195 415 197 425 C 198 436 202 443 210 443 Z", "skin", 20, "head", 4),
        s("screen right ear", "M 333 414 C 343 407 349 413 346 424 C 344 436 339 443 331 445 Z", "skin", 20, "head", 4),
        s("front face", "M 209 366 L 251 367 L 270 375 L 291 367 L 333 367 L 336 413 L 332 468 C 329 477 292 502 270 505 C 248 502 221 483 212 472 L 206 417 Z", "skin", 22, "head", 5),
        s("front face side plane", "M 210 368 L 252 369 L 269 377 L 269 503 C 250 499 222 482 214 471 L 208 417 Z", "skin_shade", 23, "head"),
        s("front crown", "M 197 336 L 229 304 L 313 304 L 349 336 L 337 398 L 333 399 L 332 367 L 291 368 L 270 376 L 252 369 L 210 368 L 208 398 L 203 397 Z", "hair", 24, "head", 6.5),
        s("front crown side plane", "M 199 337 L 229 307 L 242 317 L 258 340 L 258 370 L 252 368 L 210 367 L 208 393 L 204 393 Z", "hair_shade", 25, "head"),
        s("left heavy brow", "M 215 404 C 228 402 244 404 256 401 C 258 402 258 405 256 407 L 216 409 C 211 409 211 407 215 404 Z", "ink", 27, "face"),
        s("right heavy brow", "M 283 399 C 295 401 314 401 323 404 L 327 407 C 330 410 325 409 321 409 L 283 404 C 279 404 280 399 283 399 Z", "ink", 27, "face"),
        s("left heavy lid eye", "M 220 416 C 232 415 246 416 255 417 C 260 417 259 421 255 422 L 252 423 C 251 429 243 431 236 430 C 226 430 222 426 221 423 C 216 423 216 418 220 416 Z", "ink", 28, "face"),
        s("right heavy lid eye", "M 284 416 C 295 416 307 416 319 418 C 325 419 323 422 319 423 C 317 429 311 431 302 430 C 291 430 286 427 285 423 C 279 423 278 418 284 416 Z", "ink", 28, "face"),
        s("left tired lower crease", "M 255 429 C 251 433 247 436 243 437 C 250 438 255 434 258 430 Z", "ink", 29, "face"),
        s("right tired lower crease", "M 282 427 C 285 431 291 435 297 438 C 291 437 285 435 282 432 C 280 430 280 428 282 427 Z", "ink", 29, "face"),
        s("forehead lower wrinkle", "M 232 393 C 254 389 280 388 307 394 C 285 391 256 392 232 393 Z", "ink", 29, "face"),
        s("forehead upper wrinkle", "M 253 384 C 266 381 277 382 286 384 C 274 383 265 384 253 384 Z", "ink", 29, "face"),
        s("small nose underside", "M 259 456 C 266 458 273 458 280 456 C 274 462 265 462 259 456 Z", "ink", 29, "face"),
        s("deadpan mouth", "M 247 462 C 257 466 280 467 293 463 C 296 463 297 467 295 469 C 280 468 261 470 246 467 Z", "ink", 30, "face"),
        s("mouth left corner", "M 246 459 C 244 461 242 466 244 469 L 247 468 L 247 463 Z", "ink", 30.1, "face"),
        s("mouth right corner", "M 292 460 C 296 461 298 466 296 469 L 293 468 L 293 463 Z", "ink", 30.1, "face"),
        s("lower lip", "M 256 478 C 264 474 272 474 280 478 C 270 476 263 477 256 478 Z", "ink", 30.2, "face"),
    ]
    return rows


def worried_phone():
    """S06 hand-held phone portrait, canonical F116.

    The visible finger fan lies on the back of the real phone.  Its thumb is
    on the unseen screen side, not an extra visible finger.  Near/far depth
    binding is deliberately separated from this projected artwork.
    """
    s = shape
    return [
        s("crouched trouser foreground", "M 99 972 C 137 948 178 919 211 928 C 247 933 274 951 303 982 L 310 1020 L 88 1020 Z", "grey_lit", 1, width=6),
        s("portrait torso", "M 206 572 L 242 564 L 356 555 L 432 605 L 487 624 L 535 784 C 546 819 544 857 526 896 L 504 970 L 394 1010 L 202 1000 L 214 928 L 228 822 L 207 778 L 183 672 Z", "red", 4, width=8),
        s("portrait chest shadow", "M 230 586 L 269 641 L 286 690 L 306 718 L 314 780 L 352 863 L 332 909 L 314 973 L 208 1002 L 218 932 L 235 824 L 219 783 L 208 696 Z", "red_shade", 5),
        s("portrait far sleeve shadow", "M 452 698 L 458 732 L 478 814 L 475 850 L 442 936 L 429 1000 L 397 1000 L 411 938 L 434 853 L 437 818 L 428 784 L 430 750 Z", "red_shade", 5.1),
        s("portrait near bent sleeve", "M 201 609 C 182 598 166 608 155 631 L 149 692 L 78 686 L 34 666 L 28 690 L 47 792 C 50 822 65 843 91 845 C 112 846 131 832 148 819 L 191 779 L 208 750 L 212 667 Z", "red", 6, "phone_arm"),
        stroke("portrait sleeve visible contour", "M 201 609 C 182 598 166 608 155 631 L 149 692 L 78 686 L 34 666 L 28 690 L 47 792 C 50 822 65 843 91 845 C 112 846 131 832 148 819 L 207 778", 6.2, "phone_arm", 8.5),
        s("portrait near sleeve shadow", "M 35 688 L 76 702 L 93 764 L 105 828 C 86 839 69 826 61 806 L 45 753 Z", "red_shade", 7, "phone_arm"),
        s("portrait wrist opening", "M 39 644 C 53 622 78 619 91 626 L 130 664 L 128 704 C 111 718 88 725 70 720 L 42 707 C 29 690 29 665 39 644 Z", "ink", 8, "phone_arm"),
        s("portrait neck", "M 248 565 L 351 561 L 358 603 C 351 621 327 637 303 638 C 280 638 256 627 251 614 Z", "skin", 10, "neck", 6.5),
        s("portrait neck side plane", "M 252 580 L 294 593 L 308 636 C 286 635 261 626 255 612 Z", "skin_shade", 11, "neck"),
        s("portrait folded collar", "M 208 574 L 240 556 L 254 566 L 249 588 C 248 612 266 635 301 642 C 327 642 355 625 359 605 L 354 574 L 386 542 L 433 551 L 434 602 C 416 651 366 692 305 715 C 254 700 216 677 205 648 C 196 625 197 596 208 574 Z", "red", 12, "collar", 4.3),
        s("portrait collar inner shadow", "M 216 577 L 239 565 L 253 580 L 249 602 L 262 622 L 290 643 L 298 706 L 274 694 L 261 665 L 228 641 L 239 629 L 224 607 Z", "red_shade", 13, "collar"),
        s("portrait throat black", "M 283 638 L 320 638 L 303 681 Z", "ink", 14, "collar"),
        s("portrait collar right fold", "M 319 652 L 337 656 L 336 690 L 307 709 L 305 683 Z", "red_shade", 14.1, "collar"),
        s("portrait face", "M 189 384 L 244 377 L 270 386 L 301 374 L 379 374 L 381 423 L 395 426 L 394 450 C 415 450 430 461 425 484 C 422 502 414 508 403 509 L 399 536 C 380 559 327 589 276 597 C 248 593 222 575 204 558 L 190 485 Z", "skin", 22, "head", 6.4),
        s("portrait face side plane", "M 191 386 L 244 380 L 270 390 L 270 594 C 247 589 224 574 206 557 L 192 483 Z", "skin_shade", 23, "head"),
        s("portrait angular crown", "M 176 354 L 216 286 L 347 277 L 419 334 L 424 347 L 414 455 L 405 454 L 395 446 L 397 425 L 383 423 L 382 375 L 302 376 L 271 388 L 245 378 L 190 386 L 188 473 L 183 471 Z", "hair", 24, "head", 7.5),
        s("portrait crown side plane", "M 179 354 L 217 291 L 242 300 L 268 335 L 268 383 L 245 376 L 188 384 L 186 462 Z", "hair_shade", 25, "head"),
        s("portrait raised left brow", "M 197 444 C 215 440 231 432 245 424 C 249 421 253 427 250 430 C 235 442 217 448 196 450 C 190 452 191 447 197 444 Z", "ink", 27, "face"),
        s("portrait raised right brow", "M 294 423 C 314 432 337 433 365 433 C 374 434 376 438 368 440 C 342 443 315 438 293 430 C 289 429 290 423 294 423 Z", "ink", 27, "face"),
        s("portrait near heavy eye", "M 296 444 C 317 445 340 446 361 448 C 367 448 368 452 362 453 L 357 454 C 356 466 351 473 343 473 L 310 473 C 301 475 296 470 296 462 L 294 451 C 288 449 289 445 296 444 Z", "ink", 28, "face"),
        s("portrait far heavy eye", "M 204 452 C 219 449 236 449 247 448 C 252 448 254 453 249 455 L 246 457 C 245 468 243 475 235 477 L 208 478 C 202 478 202 470 202 465 C 197 463 197 455 204 452 Z", "ink", 28, "face"),
        s("portrait near lower eye contour", "M 309 470 C 325 470 344 471 359 476 C 339 473 319 474 302 477 Z", "ink", 28.1, "face"),
        s("portrait far lower eye contour", "M 208 474 C 219 474 232 475 244 479 L 219 478 L 201 483 Z", "ink", 28.1, "face"),
        s("portrait fine nose bridge", "M 264 467 C 263 480 258 490 256 498 C 257 485 261 478 264 467 Z", "ink", 29, "face"),
        s("portrait nose underside", "M 251 514 C 260 515 272 515 283 513 C 273 521 261 521 251 514 Z", "ink", 29, "face"),
        s("portrait worried mouth", "M 243 537 C 262 530 289 531 309 536 C 313 537 314 541 309 542 C 287 538 265 538 244 543 C 238 544 239 539 243 537 Z", "ink", 30, "face"),
        s("phone back grouped fingers", "M 64 674 C 69 653 78 632 89 612 L 111 583 C 116 584 123 590 127 596 L 106 626 L 89 650 L 113 631 L 132 618 C 137 620 142 627 145 634 L 116 654 L 101 670 L 153 667 C 155 672 156 680 156 684 L 106 691 L 156 697 C 158 701 160 708 159 710 L 151 718 L 110 710 L 93 713 C 79 710 63 700 61 688 Z", "skin", 36, "phone_fingers_near", 5.2),
        s("phone grip finger plane", "M 71 670 C 81 647 95 632 109 623 L 97 642 L 86 660 L 108 650 L 97 671 L 151 671 L 151 679 L 102 690 L 154 701 L 154 708 L 107 701 L 91 708 C 79 705 68 693 67 685 Z", "skin_shade", 37, "phone_fingers_near"),
    ]


POSES = {
    "owner_s24_front_deadpan": {
        "factory": front_deadpan, "reference_frame": 622, "frames": [534, 622],
        "palette": S24_PALETTE,
        "view": "front", "expression": "deadpan_heavy_lids_closed_mouth",
        "head_pivot": [270, 505], "body_pivot": [270, 825],
        "eye_centres_canvas": {"screen_left": [238, 422], "screen_right": [302, 422]},
        "head_landmarks_canvas": {"crown": [270, 304], "chin": [270, 505],
                                  "neck": [270, 523]},
        "contact_landmarks_canvas": {"cash_pinch": [145, 814]},
        "contact_groups": {"cash_pinch": "cash_hand"},
        "contact_layers": {"cash_pinch": 3},
        "support_status": "FEET_OFF_SCREEN_WORLD_SUPPORT_INFERRED_NOT_VALIDATED",
        "gaze_status": "HEAVY_LID_STATE_NO_IRIS_TARGET_CLAIM",
        "native_dependencies": ["seller_reaction_stand", "seller_cash"],
        "warning": "S24 needs retained hanging cash; inherited environment only built cash in19--21.",
    },
    "owner_s06_worried_phone": {
        "factory": worried_phone, "reference_frame": 116, "frames": [108, 124],
        "view": "mild_threequarter_down", "expression": "worried_phone",
        "head_pivot": [276, 597], "body_pivot": [300, 920],
        "eye_centres_canvas": {"screen_left": [224, 464], "screen_right": [327, 462]},
        "head_landmarks_canvas": {"crown": [281, 280], "chin": [276, 597],
                                  "neck": [301, 639]},
        "contact_landmarks_canvas": {"phone_finger_back": [125, 673],
                                     "phone_wrist": [75, 698]},
        "contact_groups": {"phone_finger_back": "phone_fingers_near", "phone_wrist": "phone_arm"},
        "contact_layers": {"phone_finger_back": 36, "phone_wrist": 8},
        "support_status": "CROUCH_KNEE_CROPPED_DEPTH_INFERRED_FROM_PRESERVED_S06_BUNDLE",
        "gaze_status": "DOWNCAST_HEAVY_LIDS_PHONE_CONTEXT_REQUIRES_NATIVE_REVIEW",
        "native_dependencies": ["photo_crouch", "phone_hold"],
        "warning": "Native phone surface/contact and sleeve-depth chain must be validated; silhouette alone is insufficient.",
    },
}
