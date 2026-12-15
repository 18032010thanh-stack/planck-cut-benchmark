"""Source-specific buyer views and exposure, without production activation.

The 540 x 960 drawings use independently observed body, hand and face
states, with measured uniform source placement within each held view.
These native Bezier paths are hand-authored from visible structure,
not raster traces. Pure source coverage is not native contact/quality QA.
No local Blender render, source texture, AI image or owner recolor is used.
"""
from __future__ import annotations

from .artwork_r01 import shape, stroke
from .buyer_source_placement_r03 import S21_PLACEMENT, SOURCE_TRACKS, SOURCE_TRACK_EVIDENCE, S23_SOURCE_CROWN_TRACK
from . import buyer_pose_variants_r03 as variants
from . import buyer_rear_departure_r03 as rear_departure
from .native_candidate import _point
from .driving_contact_art_r10 import driving_rows

REVISION = "CAR_V01_BUYER_LIBRARY_R03_UNVALIDATED"
SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
AVAILABLE_CANONICAL_FRAMES = [401, 405, 418, 421, 423, 425, 435, 439, 452, 454, 466,
                              475, 477, 483, 490, 492, 496, 497, 498, 499,
                              500, 503, 506, 513, 520, 526]
PALETTE = {
    "ink": "090504", "buyer_skin": "C87958", "buyer_skin_lit": "D68B6C",
    "buyer_skin_shade": "B86D50", "buyer_shirt": "333C3F", "buyer_shirt_shade": "262D30",
    "buyer_trousers": "928C75", "buyer_trousers_lit": "A6A08B",
    "buyer_hair": "341B0F", "buyer_goatee": "2D1A10", "buyer_goatee_lit": "462B1B",
    "cap": "6B604C", "cap_lit": "827760", "cap_shade": "514A3C",
    "cap_stitch": "A39679", "cap_buckle": "84847A", "chain": "B0A087",
    "white": "FBFBF7", "tongue": "C84F43", "earring": "D8B647",
}


# Pressure centres lie inside the unchanged visible skin, rather than in the
# open space inside a drawn hook. Exact native rim witnesses were measured at
# the source frame; source art, camera, prop, and contact clearance are unchanged.
_SUPPORTED_RIM_PRESSURE_PADS_R13 = {405: {'wheel_hand_near': [331.5, 626.0], 'wheel_hand_far': [419.0, 478.5]},
 406: {'wheel_hand_near': [331.5, 625.5], 'wheel_hand_far': [419.0, 478.5]},
 407: {'wheel_hand_near': [331.5, 625.5], 'wheel_hand_far': [419.0, 478.5]},
 408: {'wheel_hand_near': [331.5, 625.0], 'wheel_hand_far': [419.0, 478.5]},
 409: {'wheel_hand_near': [331.5, 625.0], 'wheel_hand_far': [419.0, 478.5]},
 421: {'wheel_hand_near': [346.5, 604.5]},
 422: {'wheel_hand_near': [346.5, 606.0]},
 475: {'wheel_hand_far': [115.0, 488.0]},
 476: {'wheel_hand_far': [115.0, 488.5]},
 477: {'wheel_hand_far': [115.0, 488.0]},
 478: {'wheel_hand_far': [115.0, 488.0]},
 479: {'wheel_hand_far': [115.5, 488.5]},
 480: {'wheel_hand_far': [115.5, 488.0]},
 481: {'wheel_hand_far': [115.5, 488.0]},
 482: {'wheel_hand_far': [115.5, 488.0]},
 483: {'wheel_hand_far': [115.0, 488.0]},
 484: {'wheel_hand_far': [115.0, 488.0]},
 485: {'wheel_hand_far': [114.5, 488.5]},
 486: {'wheel_hand_far': [114.5, 488.0]},
 487: {'wheel_hand_far': [114.5, 488.0]},
 488: {'wheel_hand_far': [114.5, 488.0]},
 489: {'wheel_hand_far': [114.0, 488.5]},
 490: {'wheel_hand_far': [115.0, 488.0]},
 491: {'wheel_hand_far': [115.0, 488.0]},
 492: {'wheel_hand_far': [115.0, 488.0]},
 493: {'wheel_hand_far': [115.0, 488.0]},
 494: {'wheel_hand_far': [115.0, 488.0]},
 495: {'wheel_hand_far': [120.5, 488.0]},
 498: {'wheel_hand_near': [20.0, 556.0]}}


# S21 source-interior pressure witnesses under the R14 rigid roof/window/rim
# camera fit. Source contours and2mm clearance stay unchanged. These are
# separately verified complete native arm planes, not fingertip landmarks.
_S21_CLOSE_CABIN_PRESSURE_PADS_R14 = {456: [509.0, 860.0],
 457: [511.0, 859.0],
 458: [511.5, 860.5],
 459: [513.0, 860.5],
 460: [513.0, 862.0],
 461: [514.0, 862.0],
 462: [515.0, 862.0],
 463: [515.0, 863.5],
 464: [516.0, 863.5],
 465: [516.5, 864.0],
 466: [517.5, 864.0],
 467: [518.0, 864.5],
 468: [519.0, 864.5],
 469: [519.0, 865.0],
 470: [519.0, 865.0],
 471: [519.0, 865.0],
 472: [519.0, 865.0],
 473: [519.0, 865.0],
 474: [519.0, 865.0]}


def _line(name, path, color, layer, group="head", width=1.0):
    row = stroke(name, path, layer, group, width)
    row["color"] = color
    return row


def s19_seated_body():
    """Visible seated silhouette and separately bindable hands at F418."""
    s = shape
    return [
        s("S19 buyer far trouser thigh", "M 215 743 L 388 718 L 460 724 L 441 784 L 411 815 L 297 789 L 217 777 Z", "buyer_trousers", 1, "far_leg", 3.5),
        s("S19 buyer far thigh light edge", "M 217 742 L 390 719 L 452 725 L 451 736 L 385 731 L 216 755 Z", "buyer_trousers_lit", 2, "far_leg"),
        s("S19 buyer near trouser thigh", "M 111 817 L 190 779 L 318 794 L 411 817 L 374 866 L 322 898 L 242 902 L 150 859 Z", "buyer_trousers", 3, "near_leg", 3.5),
        s("S19 buyer near trouser upper plane", "M 124 819 L 192 787 L 313 801 L 405 821 L 399 833 L 314 812 L 194 799 Z", "buyer_trousers_lit", 4, "near_leg"),
        s("S19 buyer far upper arm", "M 237 557 L 270 566 L 311 580 L 339 539 L 366 504 L 383 496 L 373 520 L 335 589 L 304 614 L 240 605 L 220 592 Z", "buyer_skin", 5, "far_steering_arm", 3.5),
        s("S19 buyer far hand over rim", "M 373 495 L 390 478 L 413 464 L 428 466 L 438 474 L 435 485 L 418 488 L 401 497 L 386 502 Z", "buyer_skin", 6, "far_steering_hand", 2.8),
        s("S19 buyer dark sleeveless torso", "M 142 505 C 120 506 99 523 83 539 L 40 572 L 36 606 L 74 659 L 90 758 L 104 817 C 151 808 200 789 228 760 L 224 700 L 223 626 L 240 565 L 215 547 Z", "buyer_shirt", 7, "body", 4.5),
        s("S19 buyer torso side plane", "M 207 600 L 224 601 L 220 695 L 226 758 L 189 780 L 168 787 L 169 729 Z", "buyer_shirt_shade", 8, "body"),
        s("S19 buyer near arm opening", "M 48 574 C 77 574 109 589 121 616 L 124 648 L 112 674 L 94 684 L 53 648 L 33 604 Z", "ink", 9, "body"),
        s("S19 buyer neck", "M 149 505 L 186 520 L 214 549 L 204 558 C 199 565 191 566 182 562 C 166 555 154 545 150 534 Z", "buyer_skin", 11, "neck", 3.0),
        s("S19 buyer continuous bent near arm", "M 51 608 C 60 600 76 603 88 613 L 102 641 L 119 714 L 112 738 L 142 716 L 204 667 L 253 631 L 282 638 L 290 659 L 252 687 L 173 746 L 111 786 C 98 791 90 790 85 778 L 62 712 L 48 652 C 45 634 46 617 51 608 Z", "buyer_skin", 13, "near_steering_arm", 4.2),
        s("S19 buyer near upper arm light plane", "M 50 611 C 60 607 72 611 79 621 L 88 651 L 101 724 L 92 744 L 74 703 L 57 650 Z", "buyer_skin_lit", 14, "near_steering_arm"),
        s("S19 buyer visible near grip", "M 252 631 C 267 612 285 600 307 597 L 336 593 L 377 584 L 385 603 L 337 619 L 334 623 L 387 614 L 391 632 L 345 646 L 389 638 L 389 656 C 374 665 354 668 334 669 L 376 675 L 373 689 C 357 694 335 690 317 685 L 282 672 L 262 655 Z", "buyer_skin", 15, "near_steering_hand", 3.4),
        s("S19 buyer finger upper light plane", "M 338 594 L 376 587 L 382 601 L 340 614 Z", "buyer_skin_lit", 16, "near_steering_hand"),
        _line("S19 buyer thumb mound crease", "M 301 603 C 308 598 317 597 325 597", "ink", 16.5, "near_steering_hand", 1.1),
        _line("S19 buyer chain", "M 135 510 C 131 538 151 582 176 600 C 190 612 206 610 214 594 C 219 582 221 568 220 553", "chain", 18, "necklace", 1.6),
    ]


def s19_head():
    s = shape
    return [
        s("S19 buyer back cap brim", "M 122 404 L 104 431 L 96 459 L 123 449 L 138 427 Z", "cap_shade", 20, "head", 2.7),
        s("S19 buyer fresh right three quarter skull", "M 144 404 L 181 397 L 234 402 L 295 414 L 290 447 L 287 471 L 282 479 L 286 488 L 283 495 L 278 496 L 276 525 L 267 545 L 249 553 C 213 544 181 530 151 510 L 130 488 L 124 468 L 123 443 Z", "buyer_skin", 22, "head", 3.0),
        s("S19 buyer near face light plane", "M 200 402 L 267 412 L 268 438 L 268 474 L 279 483 L 277 494 L 272 497 L 272 523 L 263 541 L 250 547 L 199 526 Z", "buyer_skin_lit", 23, "head"),
        s("S19 buyer hair below cap", "M 122 420 L 134 409 L 166 406 L 157 423 L 142 428 L 128 436 L 125 455 L 129 470 L 151 474 L 134 477 L 126 474 L 123 464 Z", "buyer_hair", 24, "head", 1.4),
        s("S19 buyer backward cap crown", "M 110 405 L 108 374 C 111 347 133 324 160 312 L 184 306 L 211 306 C 249 309 277 328 292 351 L 304 385 L 302 410 L 295 416 L 267 410 L 231 403 L 185 396 L 151 400 L 123 406 Z", "cap", 25, "head", 3.5),
        s("S19 buyer cap near panel", "M 179 309 L 211 308 C 244 313 267 327 280 350 L 286 388 L 264 399 L 232 401 L 182 396 Z", "cap_lit", 26, "head"),
        s("S19 buyer cap opening", "M 236 377 C 241 356 252 348 266 351 C 282 352 295 369 299 390 L 297 399 L 236 390 Z", "buyer_hair", 27, "head", 1.7),
        s("S19 buyer cap strap", "M 230 388 L 298 398 L 298 412 L 228 401 Z", "cap_lit", 28, "head", .9),
        s("S19 buyer strap buckle", "M 288 394 L 299 397 L 298 411 L 288 409 Z", "cap_buckle", 29, "head", .6),
        _line("S19 buyer cap left seam", "M 181 311 C 171 336 169 369 170 395", "cap_stitch", 30, "head", .7),
        _line("S19 buyer cap right seam", "M 266 326 C 278 349 282 374 281 395", "cap_stitch", 30, "head", .7),
        _line("S19 buyer lower cap seam", "M 117 402 C 149 394 177 394 210 399 L 294 412", "cap_stitch", 30, "head", .6),
        s("S19 buyer goatee border", "M 245 539 L 268 540 L 275 536 L 275 551 C 268 562 247 562 237 555 L 235 549 Z", "ink", 35, "head"),
        s("S19 buyer goatee face", "M 246 543 L 269 543 L 267 553 C 259 557 249 555 242 552 Z", "buyer_goatee_lit", 36, "head"),
    ]


def s19_face():
    s = shape
    return [
        s("S19 buyer near brow", "M 192 426 C 208 415 230 411 252 417 L 255 421 L 254 427 C 230 421 211 427 192 429 Z", "ink", 31, "face"),
        s("S19 buyer far brow", "M 283 425 L 295 427 L 296 434 L 284 432 Z", "ink", 31, "face"),
        s("S19 buyer near weighted lid", "M 204 439 C 221 437 242 441 257 446 C 263 450 260 458 257 461 L 235 458 L 207 452 Z", "ink", 32, "face"),
        s("S19 buyer far weighted lid", "M 275 451 C 281 448 286 450 291 454 L 287 464 L 276 465 L 270 459 Z", "ink", 32, "face"),
        _line("S19 buyer glasses near rectangular rim", "M 198 451 L 266 462 L 261 483 L 195 477 Z", "ink", 34, "face", 2.3),
        _line("S19 buyer glasses far rectangular rim", "M 277 462 L 320 467 L 316 489 L 283 487 Z", "ink", 34, "face", 2.0),
        _line("S19 buyer glasses bridge and temple", "M 131 435 L 198 453 M 266 463 L 277 464", "ink", 34, "face", 1.6),
        s("S19 buyer open grin", "M 216 485 C 222 481 235 493 250 497 C 262 502 272 500 278 496 L 277 518 C 274 526 257 527 241 520 C 226 514 211 499 216 485 Z", "ink", 37, "face"),
        s("S19 buyer grin teeth", "M 220 487 C 236 499 257 506 274 502 L 273 515 C 261 524 234 513 223 503 C 219 499 217 492 220 487 Z", "white", 38, "face"),
        _line("S19 buyer nose underside", "M 264 491 C 269 495 274 496 279 493", "ink", 39, "face", 1.4),
    ]


def s20_body():
    s = shape
    return [
        s("S20 buyer far arm toward wheel", "M 58 479 L 154 472 L 168 481 L 164 507 L 119 507 L 56 502 Z", "buyer_skin", 3, "far_steering_arm", 2.4),
        s("S20 buyer far upper arm light", "M 64 480 L 152 475 L 151 484 L 61 489 Z", "buyer_skin_lit", 4, "far_steering_arm"),
        s("S20 buyer upper torso in aperture", "M 159 456 L 195 455 L 226 467 L 262 480 L 281 489 L 290 514 L 278 541 L 234 549 L 198 550 L 146 569 L 151 536 L 155 516 L 152 479 Z", "buyer_shirt", 6, "body", 3.0),
        s("S20 buyer shoulder cutout", "M 267 491 C 278 490 287 501 292 516 L 291 531 L 272 526 L 260 505 Z", "ink", 7, "body"),
        s("S20 buyer short seated neck", "M 217 481 L 242 487 L 247 493 L 236 500 L 220 497 L 213 488 Z", "buyer_skin", 9, "neck", 1.8),
        s("S20 buyer pointing upper arm", "M 270 507 C 277 506 284 519 288 528 L 307 559 C 318 574 313 585 303 586 C 296 586 287 575 278 564 L 264 545 L 257 530 Z", "buyer_skin", 11, "gesture_upper_arm", 2.8),
        s("S20 buyer connected pointing forearm", "M 302 580 L 279 557 L 262 543 L 249 535 L 256 521 L 270 527 L 289 550 L 310 568 C 313 574 309 580 302 580 Z", "buyer_skin", 12, "gesture_forearm", 2.4),
        s("S20 buyer down pointing hand", "M 226 518 L 236 520 C 242 513 252 512 259 514 C 267 516 271 523 273 532 L 275 541 L 272 548 L 267 550 L 262 548 L 258 552 L 253 551 L 250 557 L 247 556 L 244 541 L 242 534 L 228 531 L 223 526 Z", "buyer_skin_lit", 14, "gesture_hand", 2.1),
        _line("S20 buyer folded ring and little fingers", "M 260 535 L 258 546 M 267 538 L 264 546 M 272 541 L 269 547", "ink", 15, "gesture_hand", .9),
        _line("S20 buyer index joint", "M 246 537 L 250 540", "buyer_skin_shade", 15, "gesture_hand", .7),
        _line("S20 buyer necklace left segment", "M 190 464 C 185 470 184 477 185 484", "chain", 18, "necklace", 1.0),
        _line("S20 buyer necklace low segment", "M 188 495 L 194 502 L 200 505", "chain", 18, "necklace", 1.0),
    ]


def s20_head():
    s = shape
    return [
        s("S20 buyer front tilted skull", "M 198 394 L 230 395 L 267 404 L 286 418 L 282 446 L 275 470 L 263 486 L 249 493 L 232 494 L 213 487 L 196 474 L 187 457 L 188 432 Z", "buyer_skin", 22, "head", 2.6),
        s("S20 buyer visible ear", "M 188 416 C 180 412 179 418 181 430 L 187 438 L 190 433 Z", "buyer_skin", 23, "head", 1.5),
        s("S20 buyer front face light plane", "M 245 401 L 267 407 L 282 419 L 277 448 L 270 469 L 259 482 L 247 488 L 236 484 Z", "buyer_skin_lit", 24, "head"),
        s("S20 buyer back facing cap", "M 192 399 L 195 377 C 200 358 216 347 235 344 C 257 343 278 354 287 370 L 298 391 L 297 407 L 288 419 L 269 414 L 242 406 L 214 400 Z", "cap", 25, "head", 3.0),
        s("S20 buyer cap light central panel", "M 226 347 L 251 347 L 267 352 L 261 391 L 228 390 L 195 398 L 197 379 C 202 361 212 351 226 347 Z", "cap_lit", 26, "head"),
        s("S20 buyer cap opening", "M 229 391 C 234 376 245 373 257 377 C 271 381 277 391 279 401 L 228 395 Z", "buyer_hair", 27, "head", 1.2),
        s("S20 buyer cap strap", "M 225 391 L 281 402 L 280 413 L 223 401 Z", "cap_lit", 28, "head", .8),
        s("S20 buyer cap buckle", "M 262 398 L 270 399 L 268 409 L 260 407 Z", "cap_buckle", 29, "head", .5),
        _line("S20 buyer cap panel seam", "M 257 348 L 260 372 L 256 377", "cap_stitch", 30, "head", .6),
        _line("S20 buyer lower cap seam", "M 194 398 L 223 400 L 280 412", "cap_stitch", 30, "head", .6),
        s("S20 buyer goatee", "M 218 484 C 224 480 233 483 240 488 L 241 493 C 235 498 223 496 217 491 Z", "buyer_goatee", 35, "head", 1.2),
    ]


def s20_face():
    s = shape
    return [
        s("S20 buyer near brow", "M 204 415 C 213 407 225 409 235 414 L 236 417 C 224 415 213 413 204 417 Z", "ink", 31, "face"),
        s("S20 buyer far brow", "M 260 419 C 267 419 275 424 279 429 L 279 432 C 272 428 266 425 259 424 Z", "ink", 31, "face"),
        s("S20 buyer near weighted lid", "M 208 423 C 218 421 229 427 235 430 L 235 435 C 230 439 216 434 211 432 Z", "ink", 32, "face"),
        s("S20 buyer far weighted lid", "M 252 435 C 260 431 271 435 276 439 L 273 446 C 265 448 254 443 250 440 Z", "ink", 32, "face"),
        _line("S20 buyer glasses near rim", "M 195 426 L 237 438 L 233 450 L 193 441 Z", "ink", 34, "face", 1.6),
        _line("S20 buyer glasses far rim", "M 249 442 L 285 450 L 280 464 L 247 456 Z", "ink", 34, "face", 1.6),
        _line("S20 buyer glasses bridge and temple", "M 237 439 L 249 442 M 190 418 L 195 429", "ink", 34, "face", 1.1),
        s("S20 buyer broad grin", "M 211 453 C 216 448 226 458 238 460 C 247 462 252 461 256 461 L 256 468 C 252 478 239 478 228 473 C 217 468 208 461 211 453 Z", "ink", 37, "face"),
        s("S20 buyer visible teeth", "M 214 455 C 226 464 242 467 253 463 L 250 469 C 241 475 224 468 217 462 Z", "white", 38, "face"),
        _line("S20 buyer nose", "M 234 455 C 240 459 245 459 249 456", "ink", 39, "face", 1.0),
    ]


def s21_body_and_gesture():
    """New close profile arm projection; hidden off-frame shoulder stays unsolved."""
    s = shape
    return [
        s("S21 buyer lower torso fragment", "M -18 618 L 32 635 L 124 802 L 265 853 L 312 955 L 14 967 L -13 857 Z", "buyer_shirt_shade", 3, "body", 4.5),
        s("S21 buyer free gesture forearm", "M 158 648 L 183 622 L 229 600 L 249 582 L 262 586 L 274 610 L 258 629 L 223 645 L 179 658 Z", "buyer_skin", 7, "gesture_forearm", 3.0),
        s("S21 buyer upward pointing hand", "M 231 597 L 242 584 L 243 571 L 251 562 L 259 567 L 267 579 L 298 536 L 309 532 L 318 541 L 297 573 L 283 590 L 294 600 L 301 612 L 298 626 L 291 633 L 280 636 L 267 631 L 259 620 L 241 628 Z", "buyer_skin_lit", 9, "gesture_hand", 2.7),
        _line("S21 buyer folded fingers", "M 269 603 C 280 600 286 595 285 590 M 268 615 C 280 614 292 606 292 602 M 274 625 C 283 625 296 618 297 614", "ink", 10, "gesture_hand", 1.5),
        s("S21 buyer continuous foreshortened steering arm", "M -18 659 L 14 690 L 134 803 L 252 844 L 365 865 L 436 860 L 475 847 L 499 825 L 528 815 L 542 836 L 522 854 L 503 847 L 503 853 L 520 860 L 548 858 L 551 868 L 548 950 L 488 934 L 390 912 L 246 900 L 101 887 L 21 842 L -11 809 Z", "buyer_skin", 13, "near_steering_arm", 4.0),
        s("S21 buyer steering arm light plane", "M -10 672 L 12 700 L 130 811 L 250 853 L 366 873 L 436 868 L 480 853 L 489 861 L 440 880 L 365 885 L 246 865 L 122 822 L 3 715 Z", "buyer_skin_lit", 14, "near_steering_arm"),
        # The source F466/F474 thumb gap is an exterior notch in the arm fill.
        # Its border replaces the former internal V crease.
    ]


def s21_head():
    s = shape
    return [
        s("S21 buyer new close right profile skull", "M -24 414 L 51 413 L 101 424 L 154 449 L 185 478 L 178 501 L 167 528 L 166 540 L 173 553 L 171 565 L 162 573 L 153 596 L 139 629 L 126 650 L 104 657 L 30 635 L -21 609 Z", "buyer_skin", 22, "head", 3.5),
        s("S21 buyer profile cheek light plane", "M 75 421 L 131 438 L 159 459 L 172 481 L 164 514 L 158 537 L 165 552 L 157 567 L 148 589 L 138 614 L 126 643 L 100 640 L 45 613 L 40 584 Z", "buyer_skin_lit", 23, "head"),
        s("S21 buyer cap crown cropped by frame and roof", "M -22 322 L 44 316 C 94 316 143 332 169 353 L 201 387 L 209 425 L 205 455 L 195 483 L 185 490 L 164 470 L 135 451 L 99 433 L 51 420 L -20 413 Z", "cap", 25, "head", 4.0),
        s("S21 buyer cap near panel", "M 44 318 C 87 318 125 329 152 347 L 166 363 L 143 389 L 125 425 L 102 432 L 44 419 Z", "cap_lit", 26, "head"),
        s("S21 buyer cap opening", "M 133 395 C 149 371 170 378 190 400 L 201 424 L 198 443 L 179 432 L 154 416 Z", "buyer_hair", 27, "head", 1.6),
        s("S21 buyer cap diagonal strap", "M 132 415 L 200 452 L 198 469 L 183 482 L 123 438 Z", "cap_lit", 28, "head", 1.2),
        s("S21 buyer buckle", "M 184 446 L 192 451 L 187 468 L 179 464 Z", "cap_buckle", 29, "head", .8),
        _line("S21 buyer cap panel seam", "M 52 319 L 44 363 L 42 416", "cap_stitch", 30, "head", .9),
        _line("S21 buyer cap lower seam", "M -6 414 L 45 417 L 100 432 L 143 453 L 185 479", "cap_stitch", 30, "head", .8),
        s("S21 buyer profile goatee", "M 97 620 C 105 618 120 625 130 634 L 128 649 L 120 657 L 105 655 L 91 646 L 84 632 Z", "ink", 35, "head"),
        s("S21 buyer goatee lit centre", "M 99 625 C 108 624 119 630 124 636 L 119 647 C 109 649 99 642 93 635 Z", "buyer_goatee_lit", 36, "head"),
    ]


def s21_expression_at(frame):
    if int(frame) != frame or not 456 <= frame <= 474:
        raise ValueError("S21 mouth evidence is scoped to F456--474")
    return "small_open" if frame <= 459 else "wide_toothy" if frame <= 464 else "closed_smile"


def s21_face(frame=466):
    s = shape
    rows = [
        s("S21 buyer profile brow", "M 61 450 C 82 436 118 449 142 467 L 144 473 L 139 476 C 112 460 88 456 61 454 Z", "ink", 31, "face"),
        s("S21 buyer far brow fragment", "M 165 497 L 181 510 L 178 519 L 164 511 Z", "ink", 31, "face"),
        s("S21 buyer near heavy eye", "M 78 482 C 99 483 118 497 134 509 L 127 520 L 102 516 L 71 505 Z", "ink", 32, "face"),
        _line("S21 buyer near glasses rim", "M 72 481 L 145 523 L 133 552 L 60 516 Z", "ink", 34, "face", 2.4),
        _line("S21 buyer far glasses rim", "M 161 541 L 209 563 L 196 591 L 168 580", "ink", 34, "face", 2.2),
        _line("S21 buyer glasses temple and bridge", "M -1 461 L 72 485 M 145 526 L 162 541", "ink", 34, "face", 1.8),
        _line("S21 buyer nose contour", "M 165 535 C 174 547 174 556 165 565 L 156 568", "ink", 36, "face", 3.0),
    ]
    mouth = s21_expression_at(frame)
    base_face_count = len(rows)
    if mouth == "closed_smile":
        rows.append(s("S21 buyer closed smile", "M 93 551 C 99 545 109 546 106 551 L 100 556 C 104 569 121 579 145 581 L 145 591 C 121 587 101 574 94 559 Z", "ink", 38, "face"))
    elif mouth == "wide_toothy":
        rows.extend([
            s("S21 buyer open toothy mouth", "M 67 551 C 80 549 110 562 136 573 L 151 580 L 143 611 L 134 617 C 116 611 92 596 76 585 C 60 575 50 562 59 554 Z", "ink", 38, "face"),
            s("S21 buyer tooth band", "M 69 556 C 85 557 111 569 143 581 L 137 599 C 119 593 94 582 76 573 C 68 570 64 561 69 556 Z", "white", 39, "face"),
        ])
    else:
        rows.extend([
            s("S21 buyer small speech mouth", "M 96 578 C 111 583 125 579 140 574 L 149 575 L 145 594 C 141 605 132 614 122 611 C 109 608 103 592 96 581 Z", "ink", 38, "face"),
            s("S21 buyer small visible upper teeth", "M 108 584 L 134 584 C 131 590 127 596 121 596 L 114 593 Z", "white", 39, "face"),
            _line("S21 buyer lower speaking lip", "M 111 611 C 116 620 124 625 130 620 L 135 613", "ink", 40, "face", 1.5),
        ])
    if mouth != "closed_smile":
        # Mouth controls were authored from F456/F460. Remove that source
        # camera placement before the full F466-body transform is applied,
        # so facial expression does not receive the camera move twice.
        mouth_source_frame = 456 if mouth == "small_open" else 460
        rows = rows[:base_face_count] + variants.similarity_rows(
            rows[base_face_count:], variants.inverse_similarity(S21_PLACEMENT[mouth_source_frame]),
            "registered ")
    return rows


def s22_body_and_peace_hand():
    s = shape
    return [
        s("S22 buyer far steering arm", "M 267 486 L 229 484 L 173 479 L 128 473 L 110 470 C 99 470 89 474 85 481 L 83 491 L 86 503 L 90 501 L 92 489 C 97 483 105 484 107 488 L 105 499 L 111 502 L 122 490 L 157 494 L 223 509 L 267 522 Z", "buyer_skin", 4, "far_steering_arm", 2.6),
        s("S22 buyer upper torso", "M 277 516 L 312 518 L 342 509 L 376 504 L 390 520 L 391 551 L 382 581 L 346 588 L 312 582 L 264 584 L 264 550 Z", "buyer_shirt", 6, "body", 3.5),
        s("S22 buyer near shoulder opening", "M 329 545 C 346 538 363 550 371 566 L 372 590 L 359 599 L 327 586 L 313 566 Z", "ink", 7, "body"),
        s("S22 buyer short neck", "M 290 510 L 337 514 L 344 518 L 330 528 L 304 528 L 289 520 Z", "buyer_skin", 8, "neck", 1.8),
        s("S22 buyer continuous bent peace arm", "M 331 565 C 339 558 348 565 353 575 L 362 613 L 368 645 C 369 659 365 668 356 669 C 348 669 339 665 329 659 L 282 632 L 232 610 L 215 599 L 221 581 L 239 587 L 281 607 L 316 619 L 350 631 L 335 612 L 321 584 L 320 573 Z", "buyer_skin", 12, "gesture_arm", 3.2),
        s("S22 buyer near upper arm light plane", "M 332 565 C 338 562 345 568 347 577 L 354 611 L 357 630 L 347 624 L 334 602 L 325 580 Z", "buyer_skin_lit", 13, "gesture_arm"),
        s("S22 buyer peace hand two extended fingers", "M 218 594 L 207 596 L 198 592 L 188 585 L 190 573 L 201 570 L 196 551 L 184 520 L 191 511 L 198 512 L 208 539 L 202 503 L 204 497 L 212 496 L 217 507 L 226 550 C 233 554 238 563 239 574 L 243 589 L 234 598 Z", "buyer_skin_lit", 15, "gesture_hand", 2.4),
        s("S22 buyer folded finger palm plane", "M 218 552 C 209 552 201 557 200 566 C 199 575 205 582 214 584 L 221 579 L 219 571 C 215 563 220 559 225 560 Z", "buyer_skin", 16, "gesture_hand", 1.1),
        _line("S22 buyer thumb fold", "M 223 562 C 216 567 220 578 225 583 L 218 589 L 207 585", "ink", 17, "gesture_hand", 1.1),
        _line("S22 buyer peace middle finger joint", "M 202 548 L 207 545", "buyer_skin_shade", 17, "gesture_hand", .8),
        _line("S22 buyer necklace near segment", "M 287 522 L 288 536", "chain", 18, "necklace", .9),
        _line("S22 buyer necklace far segment", "M 350 516 L 359 510 L 364 502", "chain", 18, "necklace", 1.0),
    ]


def s22_head():
    s = shape
    return [
        s("S22 buyer backward brim", "M 397 434 L 402 463 L 406 488 L 394 481 L 385 459 Z", "cap_shade", 20, "head", 1.6),
        s("S22 buyer fresh left three quarter skull", "M 282 401 L 319 406 L 352 421 L 378 439 L 389 462 L 390 479 L 383 495 L 365 508 L 345 516 L 319 522 L 292 520 L 272 517 L 261 511 L 258 499 L 262 482 L 269 468 L 269 460 L 276 452 L 276 435 Z", "buyer_skin", 22, "head", 2.6),
        s("S22 buyer near face light plane", "M 298 410 L 349 425 L 373 442 L 382 465 L 382 483 L 369 499 L 341 510 L 318 516 L 294 515 L 274 510 L 267 502 L 272 480 L 280 461 Z", "buyer_skin_lit", 23, "head"),
        s("S22 buyer visible side hair", "M 367 428 L 386 439 L 397 455 L 391 475 L 384 478 L 376 462 L 373 453 Z", "buyer_hair", 24, "head", 1.0),
        s("S22 buyer cap new opposite view", "M 279 402 L 285 379 C 296 355 316 344 341 345 C 373 345 397 355 410 377 L 423 398 L 427 425 L 418 445 L 402 461 L 380 449 L 351 434 L 316 419 Z", "cap", 25, "head", 3.3),
        s("S22 buyer cap central light panel", "M 309 355 C 328 345 349 347 366 350 L 380 357 L 376 397 L 357 430 L 316 416 L 280 403 L 287 382 Z", "cap_lit", 26, "head"),
        s("S22 buyer cap opening", "M 292 386 C 300 369 313 366 327 373 C 339 380 344 389 343 403 L 290 392 Z", "buyer_hair", 27, "head", 1.4),
        s("S22 buyer cap strap", "M 285 390 L 344 405 L 341 417 L 281 402 Z", "cap_lit", 28, "head", .9),
        s("S22 buyer cap buckle", "M 326 400 L 335 402 L 332 413 L 323 411 Z", "cap_buckle", 29, "head", .6),
        _line("S22 buyer cap panel seam", "M 354 349 C 334 356 322 368 320 372", "cap_stitch", 30, "head", .7),
        _line("S22 buyer cap side seam", "M 399 368 C 401 393 391 422 380 446", "cap_stitch", 30, "head", .7),
        _line("S22 buyer lower cap seam", "M 282 402 L 316 416 L 351 431 L 399 456", "cap_stitch", 30, "head", .7),
        s("S22 buyer small ear stud", "M 374 489 L 377 486 L 378 490 L 376 494 L 373 493 Z", "earring", 35, "head"),
        s("S22 buyer goatee", "M 260 503 L 271 505 L 280 511 L 282 518 C 276 525 265 523 260 517 Z", "buyer_goatee", 36, "head", 1.4),
    ]


def s22_face():
    s = shape
    return [
        s("S22 buyer far brow", "M 281 414 L 294 420 L 294 425 L 280 421 Z", "ink", 31, "face"),
        s("S22 buyer near brow", "M 308 431 C 323 432 341 440 350 447 L 352 451 L 347 452 C 333 444 320 441 307 438 Z", "ink", 31, "face"),
        s("S22 buyer far weighted eye", "M 277 430 C 282 429 287 432 289 435 L 285 444 L 278 445 L 274 440 Z", "ink", 32, "face"),
        s("S22 buyer near weighted eye", "M 312 447 C 319 444 333 448 341 454 C 347 461 346 467 340 470 L 321 466 C 316 462 311 455 312 447 Z", "ink", 32, "face"),
        _line("S22 buyer far glasses rim", "M 250 429 L 286 443 L 281 458 L 247 445 Z", "ink", 34, "face", 1.7),
        _line("S22 buyer near glasses rim", "M 295 453 L 340 468 L 334 484 L 290 469 Z", "ink", 34, "face", 1.8),
        _line("S22 buyer glasses bridge and temple", "M 285 445 L 294 451 M 341 468 L 376 468 L 388 474", "ink", 34, "face", 1.2),
        _line("S22 buyer nose contour", "M 279 451 L 271 458 C 266 463 270 469 280 470", "ink", 36, "face", 1.6),
        s("S22 buyer open peace speech mouth", "M 268 472 C 281 476 295 478 307 482 C 315 485 316 494 309 497 C 299 501 283 499 272 493 C 267 488 266 480 268 472 Z", "ink", 38, "face"),
        s("S22 buyer tooth band", "M 270 475 C 282 480 296 482 306 485 C 311 488 308 492 303 492 C 291 490 280 487 271 482 Z", "white", 39, "face"),
        s("S22 buyer tongue", "M 280 491 C 287 487 297 492 305 495 C 297 499 287 497 280 494 Z", "tongue", 40, "face"),
    ]


_CANONICAL = {
    "S19": {"frame": 418, "range": [393, 422], "view": "right_three_quarter_seated_cabin",
            "body": s19_seated_body, "head": s19_head, "face": s19_face,
            "head_pivot": [207, 546], "body_pivot": [166, 749],
            "eyes": {"near": [232, 450], "far": [282, 458]},
            "head_landmarks": {"crown": [204, 307], "chin": [254, 553], "neck": [185, 551]},
            "contacts": {"wheel_hand_near": [338, 638], "wheel_hand_far": [419, 479]},
            "contact_groups": {"wheel_hand_near": "near_steering_hand", "wheel_hand_far": "far_steering_hand"},
            "contact_layers": {"wheel_hand_near": 15, "wheel_hand_far": 6},
            "joints": {"near_shoulder": [69, 607], "near_elbow": [93, 772], "near_wrist": [275, 651]},
            "expression": "broad_toothy_grin", "warning": "Native wheel intersections and both grip planes unvalidated; thighs visible, knees and feet unsolved."},
    "S20": {"frame": 439, "range": [423, 455], "view": "front_above_tilt_leaning_out_window",
            "body": s20_body, "head": s20_head, "face": s20_face,
            "head_pivot": [235, 489], "body_pivot": [220, 530],
            "eyes": {"near": [223, 430], "far": [263, 440]},
            "head_landmarks": {"crown": [241, 345], "chin": [233, 496], "neck": [233, 494]},
            "contacts": {}, "contact_groups": {}, "contact_layers": {},
            "joints": {"gesture_shoulder": [273, 512], "gesture_elbow": [303, 576], "gesture_wrist": [264, 540], "index_tip": [249, 556]},
            "expression": "broad_grin_down_point", "warning": "F439 elbow is below the sill in projection; no resting-contact constraint inferred. Far wheel hand is hidden and not invented."},
    "S21": {"frame": 466, "range": [456, 474], "view": "close_right_profile_strong_arm_foreshortening",
            "body": s21_body_and_gesture, "head": s21_head, "face": lambda: s21_face(466),
            "head_pivot": [60, 637], "body_pivot": [45, 765],
            "eyes": {"visible_near": [104, 502]},
            "head_landmarks": {"crown_visible": [42, 319], "chin": [117, 656], "neck_visible": [29, 637]},
            "contacts": {"wheel_hand_near_visible": [519, 865]},
            "contact_groups": {"wheel_hand_near_visible": "near_steering_arm"},
            "contact_layers": {"wheel_hand_near_visible": 13},
            "joints": {"gesture_wrist": [243, 612], "index_tip": [308, 536]},
            "expression": "closed_smile_up_point", "warning": "Left skull/shoulder and near grip partly outside canvas; visible contour only. Do not derive hidden limb lengths or whole arm rotation from this drawing."},
    "S22": {"frame": 483, "range": [475, 499], "view": "left_three_quarter_outside_driver_window",
            "body": s22_body_and_peace_hand, "head": s22_head, "face": s22_face,
            "head_pivot": [315, 515], "body_pivot": [329, 574],
            "eyes": {"near": [330, 458], "far": [282, 439]},
            "head_landmarks": {"crown": [343, 345], "chin": [273, 522], "neck": [318, 523]},
            "contacts": {"wheel_hand_far": [100, 488]},
            "contact_groups": {"wheel_hand_far": "far_steering_arm"},
            "contact_layers": {"wheel_hand_far": 4},
            "joints": {"gesture_shoulder": [340, 569], "gesture_elbow": [356, 654], "gesture_wrist": [237, 593], "index_tip": [209, 497], "middle_tip": [192, 513]},
            "expression": "open_peace_speech", "warning": "Peace fingers and wrist are a separate source pose. Every-frame car placement and held body/face exposure still need native binding; no head morph to later profile."},
}


def _s19_state(frame):
    data = dict(_CANONICAL["S19"])
    if frame <= 404:
        mouth = "toothy" if frame == 395 else "small_open"
        data.update(frame=401, range=[393, 404], track="S19_early",
                    body=variants.s19_early_body, head=variants.s19_early_head,
                    face=lambda: variants.s19_early_face(mouth),
                    view="upright_right_three_quarter_seated_cabin",
                    head_pivot=[156, 546], body_pivot=[146, 743],
                    eyes={"near": [169, 442], "far": [229, 447]},
                    head_landmarks={"crown": [158, 301], "chin": [202, 548], "neck": [158, 540]},
                    # Shared interior palm pad; exact native rim rays checked F393–404.
                    contacts={"wheel_hand_near": [339., 599.5], "wheel_hand_far": [430, 480]},
                    joints={"near_shoulder": [45, 620], "near_elbow": [119, 745], "near_wrist": [267, 601]})
    elif frame <= 409:
        mouth = "closed" if frame == 409 else "small_open"
        data.update(frame=405, range=[405, 409], track="S19_front_point",
                    body=variants.s19_front_point_body, head=variants.s19_front_point_head,
                    face=lambda: variants.s19_front_point_face(mouth),
                    view="upright_right_three_quarter_arm_repose",
                    head_pivot=[178, 547], body_pivot=[146, 749],
                    eyes={"near": [191, 443], "far": [251, 448]},
                    head_landmarks={"crown": [180, 302], "chin": [224, 549], "neck": [180, 541]},
                    contacts={"wheel_hand_near": [330, 625], "wheel_hand_far": [419, 479]},
                    joints={"near_shoulder": [42, 616], "near_elbow": [99, 760], "near_wrist": [260, 637]})
    elif frame <= 420:
        mouth = "small_open" if frame <= 413 else "toothy" if frame <= 418 else "open_grin"
        data.update(frame=418, range=[410, 420], track="S19_middle",
                    face=lambda: variants.s19_middle_face(mouth))
    else:
        mouth = "profile_grin"
        data.update(frame=421, range=[421, 422], track="S19_late",
                    body=variants.s19_late_body, head=variants.s19_late_head,
                    face=variants.s19_late_face, view="strong_right_profile_turn_toward_wheel",
                    head_pivot=[218, 548], body_pivot=[168, 750],
                    eyes={"visible_near": [260, 459]},
                    head_landmarks={"crown": [192, 312], "chin": [265, 560], "neck": [196, 548]},
                    contacts={"wheel_hand_near": [337, 602], "wheel_hand_far": [444, 471]},
                    joints={"near_shoulder": [79, 623], "near_elbow": [113, 777], "near_wrist": [278, 615]})
    data["expression"] = mouth
    data["component_exposure"] = {"body_and_hands": data["track"], "head": data["view"], "mouth": mouth}
    return data


def _s20_mouth(frame):
    if frame <= 427 or 432 <= frame <= 434 or 439 <= frame <= 440 or frame == 454:
        return "toothy"
    if 435 <= frame <= 436 or 441 <= frame <= 442:
        return "closed"
    if 445 <= frame <= 447 or frame == 455:
        return "round"
    return "open"


def _s20_open_elbow_ink_r10(rows, frame):
    """Retain the source inner fold across the two reviewed body exposures.

    Actual CB435/439 native/source review accepted removal of the redundant
    closed forearm outline. The same source forearms are held at435--436
    and437--451. All skin/control paths and the two accepted canary recipes
    remain exact. The two terminal source poses452/454 use their own
    original inner fold segments and still need actual native canary review;
    wider motion is reviewed in the assembled sequence.
    """
    folds = {
        435: ("S20 initial down point forearm", "M 242 522 L 258 529 L 282 548 L 309 568"),
        439: ("S20 buyer connected pointing forearm", "M 256 521 L 270 527 L 289 550 L 310 568"),
        452: ("S20 turning point forearm", "M 244 519 L 260 525 L 281 542 L 308 563"),
        454: ("S20 final pointing forearm", "M 234 526 L 254 531 L 285 550 L 309 564"),
    }
    reference = (435 if 435 <= frame <= 436 else 439 if 437 <= frame <= 451
                 else 452 if 452 <= frame <= 453 else 454 if 454 <= frame <= 455 else None)
    if reference is None:
        raise ValueError("S20 open elbow ink is scoped to source435--455")
    label, path = folds[reference]
    matches = [r for r in rows if r["name"] == label]
    if len(matches) != 1 or matches[0]["group"] != "gesture_forearm" or matches[0]["stroke"]:
        raise ValueError("S20 open ink lost its original forearm fill")
    original = matches[0]
    result = [dict(r, outline_width=0.) if r is original else r for r in rows]
    result.append(stroke("S20 source open inner elbow fold R10", path,
                         original["layer"], original["group"], original["outline_width"]))
    return result


def _s20_state(frame):
    data = dict(_CANONICAL["S20"])
    mouth = _s20_mouth(frame)
    if frame <= 424:
        reference, interval, track = 423, [423, 424], "S20_rest_a"
        body = lambda: variants.s20_rest_body(early=True)
        joints = {"gesture_shoulder": [252, 508], "gesture_elbow": [272, 569],
                  "gesture_wrist": [138, 549], "fingertip_visible": [102, 560]}
    elif frame <= 434:
        reference, interval, track = 425, [425, 434], "S20_rest_b"
        body = variants.s20_rest_body
        joints = {"gesture_shoulder": [264, 517], "gesture_elbow": [284, 578],
                  "gesture_wrist": [150, 558], "fingertip_visible": [114, 569]}
    elif frame <= 436:
        reference, interval, track = 435, [435, 436], "S20_point_a"
        body = variants.s20_initial_point_body
        joints = {"gesture_shoulder": [273, 512], "gesture_elbow": [303, 576],
                  "gesture_wrist": [250, 536], "index_tip": [220, 567]}
    elif frame <= 451:
        reference, interval, track = 439, [437, 451], "S20_point_b"
        body, joints = s20_body, data["joints"]
    elif frame <= 453:
        reference, interval, track = 452, [452, 453], "S20_point_c"
        body = variants.s20_turn_point_body
        joints = {"gesture_shoulder": [273, 512], "gesture_elbow": [303, 572],
                  "gesture_wrist": [248, 535], "index_tip": [221, 553]}
    else:
        reference, interval, track = 454, [454, 455], "S20_point_d"
        body = lambda: variants.s20_turn_point_body(final=True)
        joints = {"gesture_shoulder": [273, 512], "gesture_elbow": [303, 571],
                  "gesture_wrist": [245, 542], "index_tip": [197, 546]}
    if 435 <= frame <= 455:
        original_body = body
        body = lambda: _s20_open_elbow_ink_r10(original_body(), frame)
    data.update(frame=reference, range=interval, track=track, body=body,
                joints=joints, expression=mouth)
    if reference in variants._S20_HEAD_PATHS:
        head = variants._S20_HEAD_PATHS[reference]
        data.update(head=lambda: variants.s20_new_head(reference),
                    face=lambda: variants.s20_new_face(reference, mouth),
                    head_pivot=head["head_pivot"], eyes=head["eyes"],
                    head_landmarks={"crown": head["crown"], "chin": head["chin"],
                                    "neck": head["head_pivot"]})
    elif reference == 435:
        # The inspected cap/skull are the same view with a small rigid
        # component shift. This is not the rejected cross-view 423/425 fit.
        head_placement = {"scale": 1.0089955, "rotation_degrees": .51945,
                          "translation_canvas": [-2.732802, -.376611], "pivot_canvas": [235, 489]}
        data.update(head=lambda: variants.similarity_rows(s20_head(), head_placement, "F435 "),
                    face=lambda: variants.similarity_rows(variants.s20_expression(mouth), head_placement, "F435 "),
                    head_pivot=_point(data["head_pivot"], head_placement),
                    eyes={k: _point(v, head_placement) for k, v in data["eyes"].items()},
                    head_landmarks={k: _point(v, head_placement) for k, v in data["head_landmarks"].items()})
    else:
        data["face"] = lambda: variants.s20_expression(mouth)
    data["component_exposure"] = {"body_and_hands": track, "head": "source_f"+str(reference), "mouth": mouth}
    return data


def _s22_state(frame):
    data = dict(_CANONICAL["S22"])
    if frame <= 478:
        raised = frame >= 477
        reference, interval, track = ((477, [477, 478], "S22_raised") if raised
                                      else (475, [475, 476], "S22_low"))
        data.update(frame=reference, range=interval, track=track,
                    body=lambda: variants.s22_low_arm_body(raised),
                    head=lambda: variants.s22_early_head(raised),
                    face=lambda: variants.s22_early_face(raised),
                    view="lowered_left_three_quarter", expression="closed_smile_blink" if raised else "closed_smile",
                    head_pivot=[315, 518 if raised else 522],
                    eyes={} if raised else {"near": [324, 469], "far": [283, 447]},
                    head_landmarks={"crown": [345, 348 if raised else 352],
                                    "chin": [277, 524 if raised else 528], "neck": [318, 523]},
                    joints={"gesture_shoulder": [340, 575], "gesture_elbow": [353, 675],
                            "gesture_wrist": [198, 585], "index_tip": [178, 507] if raised else [140, 529]})
    elif frame <= 489:
        mouth = "round" if frame >= 488 else "open"
        data.update(frame=483, range=[479, 489], track="S22_peace", expression=mouth+"_peace",
                    face=lambda: variants.s22_held_expression(mouth))
    elif frame <= 495:
        later = frame >= 492
        reference, interval, track = ((492, [492, 495], "S22_turn_b") if later
                                      else (490, [490, 491], "S22_turn_a"))
        head = variants._S22_PROFILE[reference]
        data.update(frame=reference, range=interval, track=track,
                    body=lambda: variants.s22_turning_body(later),
                    head=lambda: variants.s22_profile_head(reference),
                    face=lambda: variants.s22_profile_face(reference),
                    head_pivot=head["head_pivot"], eyes={"visible_near": head["eye_centre"]},
                    head_landmarks={"crown": head["crown"], "chin": head["chin"], "neck": [318, 510]},
                    view="left_profile_turn_toward_road", expression="profile_grin_lowering_hand",
                    joints={"gesture_shoulder": [340, 561], "gesture_elbow": [359, 648],
                            "gesture_wrist": [232, 585], "index_tip": [184, 522] if later else [197, 505]})
    else:
        reference = frame
        head = variants._S22_PROFILE[reference]
        contacts = ({"wheel_hand_far": [83, 488], "wheel_hand_near": [100, 577]} if frame == 496 else
                    {"wheel_hand_far": [42, 488], "wheel_hand_near": [66, 575]} if frame == 497 else
                    {"wheel_hand_near": [28, 578]} if frame == 498 else {})
        contact_groups = {k: ("far_steering_hand" if frame == 496 else "far_steering_arm") if k.endswith("far") else "near_steering_hand" for k in contacts}
        contact_layers = {k: 4 if k.endswith("far") else 15 for k in contacts}
        data.update(frame=reference, range=[frame, frame],
                    body=(lambda: driving_rows(variants.s22_driving_body())) if frame == 496 else lambda: variants.s22_departure_body(frame),
                    head=lambda: variants.s22_profile_head(reference),
                    face=lambda: variants.s22_profile_face(reference),
                    head_pivot=head["head_pivot"], eyes={"visible_near": head["eye_centre"]},
                    head_landmarks={"crown": head["crown"], "chin": head["chin"], "neck": head["head_pivot"]},
                    contacts=contacts, contact_groups=contact_groups, contact_layers=contact_layers,
                    view="left_profile_driving_departure", expression="profile_grin_driving",
                    joints=({"near_shoulder": [307, 567], "near_elbow": [294, 655], "near_wrist": [129, 585]} if frame == 496 else
                            {"near_shoulder": [278, 566], "near_elbow": [258, 657], "near_wrist": [84, 582]} if frame == 497 else
                            {"near_shoulder": [266, 568], "near_elbow": [231, 646], "near_wrist": [46, 582]} if frame == 498 else
                            {"near_shoulder": [147, 553], "near_elbow": [101, 624]}))
        data["warning"] = "Fresh source projections for the accelerating car. Cropped hands are omitted; no hidden rim contact or limb length is invented."
    data["component_exposure"] = {"body_and_hands": "source_f"+str(data["frame"]),
                                  "head": data["view"], "face": data["expression"]}
    return data


def _state_for_frame(shot, frame):
    if shot == "S23":
        if not 500 <= frame <= 533:
            return None
        reference, rear = next((r, d) for r, d in rear_departure.CANONICAL.items()
                               if d["frames"][0] <= frame <= d["frames"][1])
        contact = rear["contact"]
        data = {"frame": reference, "range": rear["frames"], "track": "S23",
                "body": rear["body"], "head": rear["head"], "face": lambda: [],
                "head_pivot": rear["head_pivot"], "body_pivot": rear["body_pivot"],
                "eyes": {}, "head_landmarks": {"crown": rear["crown"], "rear_head_base": rear["head_pivot"]},
                "contacts": {"visible_forearm_sill": contact} if contact else {},
                "contact_groups": {"visible_forearm_sill": "lean_forearm"} if contact else {},
                "contact_layers": {"visible_forearm_sill": 12} if contact else {},
                "joints": {}, "view": "rear_cabin_departure_visible_fragments", "expression": "road_facing_eyes_occluded",
                "component_exposure": {"rear_view": "source_f"+str(reference), "visible_face": "eyes_and_mouth_occluded",
                                       "occlusion": "native_roof_pillars_glass_and_passing_traffic"},
                "warning": "Only source-visible rear head/neck/shirt/arm fragments are authored. Native roof and window occlusion must be inspected; no source mask or hidden eye/hand is invented.",
                "rear_cap_reference": rear}
        return data
    if shot not in _CANONICAL or not _CANONICAL[shot]["range"][0] <= frame <= _CANONICAL[shot]["range"][1]:
        return None
    if shot == "S19":
        return _s19_state(frame)
    if shot == "S20":
        return _s20_state(frame)
    if shot == "S22":
        return _s22_state(frame)
    data = dict(_CANONICAL[shot])
    if shot == "S21":
        data.update(track="S21", face=lambda: s21_face(frame), expression=s21_expression_at(frame),
                    component_exposure={"head_body_and_hands": "hold_456_474", "mouth": s21_expression_at(frame),
                                        "body_head_reference_frame": 466,
                                        "mouth_source_frame": 456 if frame <= 459 else 460 if frame <= 464 else 466,
                                        "mouth_normalized_into_body_reference": True})
        return data
    return data if frame == data["frame"] else None


def get_pose_spec(shot_id, frame):
    """Return only a source-observed exposure with explicit placement evidence."""
    if not isinstance(frame, (int, float)) or int(frame) != frame:
        return None
    frame = int(frame)
    shot = str(shot_id).removeprefix("V01_")
    data = _state_for_frame(shot, frame)
    if data is None:
        return None
    reference, track = data["frame"], data.get("track")
    if track == "S23":
        source = S23_SOURCE_CROWN_TRACK[frame]
        rear = data["rear_cap_reference"]
        placement = {"scale": source["cap_width_canvas"]/rear["width"], "rotation_degrees": 0.,
                     "translation_canvas": [source["crown_canvas"][i]-rear["crown"][i] for i in (0, 1)],
                     "pivot_canvas": list(rear["crown"])}
        evidence = "qa/companion_buyer_r03/S23_SOURCE_CROWN_TRACK.json"
    elif track == "S21":
        placement = dict(S21_PLACEMENT[frame])
        evidence = "qa/companion_buyer_r03/S21_SOURCE_SIMILARITY_REGISTRATION.json"
    elif track:
        placement = dict(SOURCE_TRACKS[track][frame])
        evidence = SOURCE_TRACK_EVIDENCE[track]
    else:
        placement = {"scale": 1.0, "rotation_degrees": 0.0,
                     "translation_canvas": [0.0, 0.0], "pivot_canvas": list(data["head_pivot"])}
        evidence = None
    spec = {
        "entity_id": "buyer", "drawing_id": "buyer_"+shot.lower()+"_f"+str(reference)+"_"+data["expression"],
        "factory": lambda: data["body"]()+data["head"]()+data["face"](),
        "palette": dict(PALETTE), "reference_frame": reference,
        "frames": list(data["range"]) if track else [frame, frame],
        "source_sha256": SOURCE_SHA256,
        "measured_placement": placement,
        "placement_evidence": {"kind": ("OVERLAY_OCCLUDED_SOURCE_HOLD_BOUNDED_CAMERA_TREND_EXTRAPOLATION" if frame in (393, 394)
                                        else "EVERY_FRAME_MANUAL_SOURCE_CROWN_AND_WIDTH" if track == "S23"
                                        else "DIRECT_SOURCE_STATE_WITH_MEASURED_UNIFORM_SIMILARITY" if track
                                        else "CANONICAL_AUTHORED_SOURCE_FRAME"),
                               "frame": frame, "reference_frame": reference, "source_sha256": SOURCE_SHA256,
                               "numeric_evidence": evidence,
                               "all_source_frames_directly_inspected": True,
                               "occluded_fit_uncertainty_canvas_px": 3.0 if frame in (393, 394) else None,
                               "manual_landmark_uncertainty_canvas_px": S23_SOURCE_CROWN_TRACK[frame]["landmark_uncertainty_canvas_px"] if track == "S23" else None,
                               "native_placement_checked": False},
        "component_exposure": dict(data.get("component_exposure", {})),
        "intended_shot_frames": [500, 533] if shot == "S23" else list(_CANONICAL[shot]["range"]), "view": data["view"],
        "expression": data["expression"],
        "head_pivot": list(data["head_pivot"]), "body_pivot": list(data["body_pivot"]),
        "eye_centres_canvas": dict(data["eyes"]), "head_landmarks_canvas": dict(data["head_landmarks"]),
        "contact_landmarks_canvas": dict(data["contacts"]), "contact_groups": dict(data["contact_groups"]),
        "contact_layers": dict(data["contact_layers"]), "anatomy_landmarks_canvas": dict(data["joints"]),
        "depth_anchor": "driver_seat", "native_parent_anchor": "V01_E46_ROOT",
        "contact_binding_status": ("NATIVE_F496_LAYERED_DRIVING_CONTACT_ART" if shot == "S22" and frame == 496
                                   else "NATIVE_S20_LEANING_WINDOW_ART_PLANE" if shot == "S20"
                                   else "EXPLICIT_NATIVE_PLANE_CONTACTS" if data["contacts"] else "NO_VISIBLE_SURFACE_CONTACT"),
        "native_plane_contacts": [
            {"landmark": landmark, "group": data["contact_groups"][landmark],
             "surface": ({"owner_root": "V01_E46_ROOT", "source_part_contains": "/door_4/",
                          "topology_counts": [5889, 8117, 24351], "triangles_only": True}
                         if shot == "S23" else
                         {"owner_root": "V01_E46_ROOT", "source_part_contains": "/steering-wheel-rim_"}),
             "clearance_m": .002,
             "provenance": "MANUAL_VISIBLE_SURFACE_LANDMARK_NOT_YET_RAY_HIT_AGAINST_NATIVE_MESH"}
            for landmark in data["contacts"]
        ],
        "native_contact_binding_checked": False, "contact_pass": False,
        "support_status": "SOURCE_VISIBLE_SEATED_PARTS_NATIVE_SEAT_AND_LIMB_SUPPORT_UNVALIDATED",
        "gaze_status": "REAR_VIEW_EYES_OCCLUDED_NO_INVENTED_GAZE" if shot == "S23" else "SOURCE_HEAVY_LIDS_AND_VIEW_SPECIFIC_GLASSES_NO_ADDED_PUPILS",
        "native_dependencies": ["driver_seat", "steering_wheel", "side_window", "roof", "A_pillars", "door_sill", "cap_native_cloth_finish"],
        "native_visual_pass": False, "native_motion_pass": False,
        "warning": data["warning"]+" Source exposure is not a native anatomy, contact or motion pass. Glass transmission, real cabin occlusion and cap cloth finish remain unvalidated.",
    }

    if shot == "S22" and 475 <= frame <= 489:
        # The source cap and near gesture are outside the open window.
        # Keep the original seat/rim binding for the far steering arm.
        from .s22_window_layers_r15 import KIND
        spec["contact_binding_status"] = KIND
        spec["outside_window_source_r15"] = {
            "observed_scope": [475, 489], "canary_frames": [475, 482, 489],
            "source_contours_palette_and_placement_preserved": True,
            "near_gesture_is_free_not_a_sill_pressure_contact": True,
            "native_geometry_and_image_review_required": True}

    if frame in _SUPPORTED_RIM_PRESSURE_PADS_R13:
        pads = _SUPPORTED_RIM_PRESSURE_PADS_R13[frame]
        spec["contact_landmarks_canvas"].update({name: list(point) for name, point in pads.items()})
        for contact in spec["native_plane_contacts"]:
            if contact["landmark"] in pads:
                contact["provenance"] = "SOURCE_SKIN_INTERIOR_NATIVE_RIM_PRESSURE_PAD_R13_PENDING_IMAGE_REVIEW"
        spec["contact_pad_evidence_r13"] = {
            "kind": "SOURCE_SKIN_INTERIOR_PRESSURE_WITNESS_ON_ORIGINAL_LICENSED_RIM",
            "frame": frame, "source_sha256": SOURCE_SHA256,
            "changed_landmarks": sorted(pads),
            "source_artwork_placement_and_native_prop_unchanged": True,
            "full_hand_surface_contact_claimed": False,
            "native_visual_or_motion_pass": False}
    if shot == "S22" and frame in (497,498):
        spec["post_binding_source_layers"]="S22_F497_F498_F496_OUTSIDE_BODY_LAYERS_R17"
    if shot == "S22" and frame == 497:
        # The original visible hook had no real rim overlap. A bounded source
        # wrist reconstruction in variants moves only that hook 24 canvas units;
        # both witnesses remain inside their visible native skin contours.
        spec["contact_landmarks_canvas"].update({"wheel_hand_far": [81., 488.],
                                                  "wheel_hand_near": [61., 564.]})
        for contact in spec["native_plane_contacts"]:
            contact["provenance"] = "S22_F497_R17_VISIBLE_SKIN_INTERIOR_ACTUAL_RIM_WITNESS"
        spec["contact_pad_evidence_r17"] = {
            "scope_frame": 497, "far_hook_translation_canvas": [24., 0.],
            "far_forearm_join_and_shoulder_unchanged": True,
            "near_hand_contours_unchanged": True,
            "actual_native_rim_and_camera_unchanged": True,
            "source_inference": "Bounded visible wrist registration to the original licensed rim; hidden anatomy is not recovered.",
            "contact_clearance_m": .002, "whole_hand_contact_pass": False,
            "native_visual_pass": False, "native_motion_pass": False}
    if shot == "S21":
        pad=list(_S21_CLOSE_CABIN_PRESSURE_PADS_R14[frame])
        spec["contact_landmarks_canvas"]["wheel_hand_near_visible"]=pad
        for contact in spec["native_plane_contacts"]:
            contact["provenance"]="S21_R14_SOURCE_SKIN_INTERIOR_COMPLETE_ARM_PLANE_UNDER_SOURCE_GUIDED_CABIN_CAMERA"
        spec["s21_native_pressure_evidence_r14"]={
            "frame":frame,"source_sha256":SOURCE_SHA256,
            "camera_revision":"V01_S21_SOURCE_RIM_WINDOW_CAMERA_AND_CASH_R14",
            "source_artwork_and_placement_unchanged":False,
            "source_placement_and_pressure_markers_unchanged":True,
            "source_hand_outline_revision":"S21_EXTERIOR_THUMB_GAP_R15_PENDING_NATIVE_IMAGE_REVIEW",
            "native_car_geometry_and_contact_clearance_unchanged":True,
            "source_pressure_marker_canvas":pad,
            "full_hand_surface_contact_or_metric_anatomy_claimed":False,
            "native_visual_pass":False,"native_motion_pass":False}
    return spec
