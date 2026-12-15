"""Source-specific buyer re-poses; native visual/contact validation pending.

These are authored vector contours for observed silhouette changes. Reuse is
limited to genuinely held components, using uniform similarity transforms.
No source raster, nonuniform squash, local Blender or generated imagery.
"""
from __future__ import annotations

import math

from .artwork_r01 import shape, stroke
from .native_candidate import transform_path, _point


def line(name, path, color, layer, group="head", width=1.0):
    row = stroke(name, path, layer, group, width)
    row["color"] = color
    return row


def similarity_rows(rows, placement, label=""):
    """Preserve every contour and its aspect ratio in an observed rigid move."""
    return [dict(row, path=transform_path(row["path"], **placement),
                 name=label + row["name"],
                 outline_width=row["outline_width"]*placement["scale"])
            for row in rows]


def inverse_similarity(placement):
    """Map a source component back into its held-body reference canvas."""
    scale = placement["scale"]
    angle = math.radians(placement["rotation_degrees"])
    c, s = math.cos(angle), math.sin(angle)
    tx, ty = placement["translation_canvas"]
    return {"scale": 1./scale, "rotation_degrees": -placement["rotation_degrees"],
            "translation_canvas": [-(c*tx+s*ty)/scale, -(-s*tx+c*ty)/scale],
            "pivot_canvas": list(placement["pivot_canvas"])}


def s19_early_body():
    s = shape
    return [
        s("S19 early far trouser thigh", "M 204 735 L 363 715 L 446 721 L 425 772 L 399 799 L 299 781 L 211 774 Z", "buyer_trousers", 1, "far_leg", 3.5),
        s("S19 early far thigh upper plane", "M 210 735 L 366 718 L 437 724 L 433 736 L 365 732 L 209 749 Z", "buyer_trousers_lit", 2, "far_leg"),
        s("S19 early near trouser thigh", "M 111 803 L 199 770 L 298 782 L 398 802 L 378 850 L 324 890 L 239 887 L 147 847 Z", "buyer_trousers", 3, "near_leg", 3.5),
        s("S19 early near trouser top plane", "M 123 803 L 201 781 L 299 791 L 391 811 L 383 824 L 295 806 L 204 793 Z", "buyer_trousers_lit", 4, "near_leg"),
        s("S19 early far arm toward upper wheel", "M 223 552 L 269 572 L 302 541 L 345 513 L 376 494 L 392 494 L 385 514 L 345 546 L 304 585 L 264 610 L 219 599 Z", "buyer_skin", 5, "far_steering_arm", 3.3),
        s("S19 early far wheel hand", "M 374 496 L 397 478 L 420 468 L 441 471 L 450 481 L 444 491 L 423 489 L 406 501 L 387 509 Z", "buyer_skin", 6, "far_steering_hand", 2.6),
        s("S19 early seated sleeveless torso", "M 106 508 C 82 514 53 536 29 561 L -14 602 L -10 676 L 36 748 L 70 802 L 113 797 C 162 788 208 771 230 748 L 218 682 L 218 607 L 231 550 L 205 538 L 158 528 Z", "buyer_shirt", 7, "body", 4.5),
        s("S19 early torso dark side", "M 197 599 L 219 601 L 217 680 L 227 748 L 183 772 L 159 780 L 161 712 Z", "buyer_shirt_shade", 8, "body"),
        s("S19 early near arm opening", "M 27 598 C 55 590 80 606 92 634 L 97 659 L 83 680 L 62 670 L 14 638 Z", "ink", 9, "body"),
        s("S19 early neck", "M 109 506 L 141 520 L 182 541 L 205 537 L 202 548 C 189 560 176 559 162 554 L 120 535 Z", "buyer_skin", 11, "neck", 2.8),
        s("S19 early bent near arm", "M 29 612 C 40 607 55 612 66 624 L 82 661 L 117 710 L 151 680 L 208 631 L 260 587 L 285 587 L 293 605 L 253 641 L 186 700 L 134 748 C 126 755 115 756 107 750 L 74 718 L 41 679 L 23 646 C 17 630 19 618 29 612 Z", "buyer_skin", 13, "near_steering_arm", 4.0),
        s("S19 early near arm lit plane", "M 29 615 C 39 613 51 618 57 627 L 74 667 L 111 716 L 105 728 L 73 691 L 49 659 Z", "buyer_skin_lit", 14, "near_steering_arm"),
        s("S19 early open near grip", "M 254 588 C 268 573 286 558 307 554 L 336 549 L 382 549 L 386 565 L 340 572 L 337 575 L 384 576 L 387 592 L 340 596 L 382 600 L 381 616 L 335 616 L 372 624 L 369 640 C 350 641 332 635 315 631 L 286 620 L 267 607 Z", "buyer_skin", 15, "near_steering_hand", 3.1),
        s("S19 early index lit surface", "M 337 552 L 380 552 L 382 563 L 338 570 Z", "buyer_skin_lit", 16, "near_steering_hand"),
        line("S19 early thumb mound", "M 299 561 C 309 555 318 553 328 553", "ink", 16.5, "near_steering_hand", 1.0),
        line("S19 early chain", "M 101 512 C 100 536 124 573 155 591 C 171 601 184 596 197 578 L 208 552", "chain", 18, "necklace", 1.6),
    ]


def s19_early_head():
    s = shape
    return [
        s("S19 early cap back brim", "M 83 401 L 65 430 L 60 450 L 84 444 L 98 422 Z", "cap_shade", 20, "head", 2.5),
        s("S19 early upright skull", "M 105 393 L 151 387 L 199 394 L 246 404 L 244 431 L 238 458 L 232 476 L 231 510 L 222 530 L 204 543 L 185 545 C 148 535 117 514 91 491 L 79 470 L 75 447 L 83 425 Z", "buyer_skin", 22, "head", 3.0),
        s("S19 early large near ear", "M 87 433 C 70 426 68 439 72 454 C 76 468 87 478 101 475 L 104 468 L 91 460 L 91 441 Z", "buyer_skin", 23, "head", 1.9),
        s("S19 early face lit plane", "M 164 393 L 220 400 L 234 408 L 231 452 L 226 476 L 225 508 L 217 528 L 202 539 L 182 539 L 154 521 Z", "buyer_skin_lit", 23.5, "head"),
        s("S19 early hair", "M 80 421 L 94 409 L 120 405 L 137 392 L 164 390 L 147 408 L 113 413 L 88 432 L 86 444 L 81 444 Z", "buyer_hair", 24, "head", 1.0),
        s("S19 early backward cap crown", "M 70 406 L 66 373 C 67 346 91 324 116 311 L 142 302 L 169 301 C 203 305 229 320 243 341 L 254 369 L 254 399 L 245 407 L 217 401 L 179 394 L 135 390 L 105 396 L 78 408 Z", "cap", 25, "head", 3.4),
        s("S19 early cap lit front panel", "M 145 304 L 171 304 C 199 307 223 322 235 342 L 242 374 L 218 389 L 179 392 L 135 390 Z", "cap_lit", 26, "head"),
        s("S19 early cap opening", "M 175 366 C 179 345 193 337 210 340 C 227 344 241 356 247 375 L 246 382 L 174 376 Z", "buyer_hair", 27, "head", 1.5),
        s("S19 early cap strap", "M 171 375 L 249 385 L 247 401 L 169 389 Z", "cap_lit", 28, "head", .9),
        s("S19 early cap buckle", "M 234 383 L 246 384 L 246 398 L 235 397 Z", "cap_buckle", 29, "head", .6),
        line("S19 early cap seam", "M 108 317 C 102 338 101 365 103 394 M 211 313 C 224 326 228 337 230 347", "cap_stitch", 30, "head", .7),
        line("S19 early cap lower seam", "M 73 404 L 104 396 L 135 391 L 173 394 L 243 405", "cap_stitch", 30, "head", .6),
        s("S19 early goatee border", "M 191 530 C 201 525 211 529 219 534 L 220 545 C 214 553 201 554 189 546 L 182 538 Z", "ink", 35, "head"),
        s("S19 early goatee centre", "M 192 534 C 199 531 210 534 214 538 L 213 546 L 202 547 L 188 540 Z", "buyer_goatee_lit", 36, "head"),
    ]


def s19_early_face(mouth="small_open"):
    s = shape
    rows = [
        s("S19 early near brow", "M 139 411 C 150 402 169 402 188 407 L 191 413 L 188 416 C 169 411 154 414 139 416 Z", "ink", 31, "face"),
        s("S19 early far brow", "M 222 410 L 240 414 L 240 421 L 221 417 Z", "ink", 31, "face"),
        s("S19 early near weighted eye", "M 145 432 C 160 431 179 436 193 443 L 193 451 L 176 451 L 145 442 Z", "ink", 32, "face"),
        s("S19 early far weighted eye", "M 220 440 C 226 438 233 442 237 447 L 233 454 L 219 450 Z", "ink", 32, "face"),
        line("S19 early near rectangular glasses", "M 129 442 L 204 451 L 201 475 L 126 469 Z", "ink", 34, "face", 2.2),
        line("S19 early far glasses", "M 218 449 L 269 453 L 265 476 L 231 475 Z", "ink", 34, "face", 2.0),
        line("S19 early glasses temple and bridge", "M 88 433 L 130 445 M 203 452 L 217 453", "ink", 34, "face", 1.5),
        line("S19 early nose", "M 220 460 L 219 471 C 225 481 223 486 214 487 L 209 484", "ink", 36.5, "face", 2.0),
    ]
    if mouth == "closed":
        rows += [line("S19 early closed speaking smile", "M 177 499 C 187 506 202 507 216 501", "ink", 38, "face", 1.7)]
    elif mouth == "toothy":
        rows += [s("S19 early broad mouth", "M 164 486 C 178 491 195 495 218 489 L 218 506 C 207 520 181 511 171 501 Z", "ink", 37, "face"),
                 s("S19 early broad white teeth", "M 168 490 C 183 496 201 498 215 493 L 212 503 C 199 509 180 503 172 498 Z", "white", 38, "face")]
    else:
        rows += [s("S19 early small open smile", "M 176 494 C 187 497 203 493 216 490 L 216 506 C 210 515 194 515 184 508 Z", "ink", 37, "face"),
                 s("S19 early small upper teeth", "M 179 496 C 192 500 204 495 213 494 L 212 501 C 202 505 188 503 182 500 Z", "white", 38, "face"),
                 line("S19 early lower lip", "M 190 516 C 199 520 209 517 212 513", "ink", 39, "face", 1.2)]
    return rows


def s19_middle_face(mouth="toothy"):
    from .buyer_pose_library_r03 import s19_face
    rows = [row for row in s19_face() if row["name"] not in {"S19 buyer open grin", "S19 buyer grin teeth"}]
    s = shape
    if mouth == "toothy":
        return s19_face()
    if mouth == "small_open":
        rows += [s("S19 middle small speech mouth", "M 236 505 C 246 509 262 508 274 501 L 276 515 C 274 525 261 532 252 527 L 244 519 Z", "ink", 37, "face"),
                 s("S19 middle small upper teeth", "M 241 507 C 251 511 263 508 273 504 L 272 511 C 263 518 252 516 246 512 Z", "white", 38, "face"),
                 line("S19 middle lower lip", "M 252 532 C 260 535 268 531 272 527", "ink", 39, "face", 1.0)]
    else:
        rows += [s("S19 middle open grin", "M 216 485 C 228 490 251 504 278 496 L 277 521 C 273 534 252 535 237 521 C 225 512 212 496 216 485 Z", "ink", 37, "face"),
                 s("S19 middle open grin teeth", "M 220 488 C 237 500 257 507 274 502 L 271 514 C 259 521 234 511 223 502 Z", "white", 38, "face"),
                 s("S19 middle small tongue", "M 245 525 C 254 524 261 528 266 530 C 256 534 250 530 245 527 Z", "tongue", 39, "face")]
    return rows


def s19_front_point_body():
    """F405--409 arm re-pose while the earlier front head view is retained."""
    from .buyer_pose_library_r03 import s19_seated_body
    rows = [row for row in s19_early_body()
            if row["group"] not in {"near_steering_arm", "near_steering_hand", "far_steering_arm", "far_steering_hand"}]
    rows += [row for row in s19_seated_body() if row["group"] == "far_steering_hand"]
    s = shape
    rows += [
        s("S19 front point far upper arm", "M 218 558 L 263 575 L 301 584 L 334 543 L 372 504 L 387 496 L 378 519 L 340 574 L 309 607 L 266 614 L 215 601 Z", "buyer_skin", 5, "far_steering_arm", 3.4),
        s("S19 front point continuous near arm", "M 29 611 C 43 606 59 614 70 627 L 83 666 L 102 719 L 131 699 L 190 655 L 247 618 L 268 623 L 276 642 L 237 674 L 170 721 L 111 764 C 104 770 96 772 89 764 L 66 730 L 43 682 L 27 645 C 22 629 21 617 29 611 Z", "buyer_skin", 13, "near_steering_arm", 4.0),
        s("S19 front point arm light plane", "M 29 615 C 40 612 52 619 60 631 L 73 668 L 92 722 L 86 740 L 67 705 L 48 664 Z", "buyer_skin_lit", 14, "near_steering_arm"),
    ]
    shift = {"scale": 1., "rotation_degrees": 0., "translation_canvas": [-8., -13.], "pivot_canvas": [207., 546.]}
    rows += similarity_rows([row for row in s19_seated_body() if row["group"] == "near_steering_hand"], shift, "front point ")
    return rows


S19_FRONT_HEAD_PLACEMENT = {"scale": 1., "rotation_degrees": 0.,
                            "translation_canvas": [22., 1.], "pivot_canvas": [156., 546.]}


def s19_front_point_head():
    return similarity_rows(s19_early_head(), S19_FRONT_HEAD_PLACEMENT, "front point ")


def s19_front_point_face(mouth="small_open"):
    return similarity_rows(s19_early_face(mouth), S19_FRONT_HEAD_PLACEMENT, "front point ")


def s22_low_arm_body(raised=False):
    from .buyer_pose_library_r03 import s22_body_and_peace_hand
    rows = [row for row in s22_body_and_peace_hand()
            if row["group"] not in {"gesture_arm", "gesture_hand"}]
    s = shape
    rows += [
        s("S22 low gesture bent arm", "M 333 572 C 342 566 351 572 356 583 L 361 617 L 364 652 C 365 668 361 679 353 681 C 347 682 337 677 329 671 L 276 638 L 223 609 L 191 595 L 188 578 L 203 572 L 230 588 L 279 611 L 330 641 L 339 645 L 326 607 L 321 586 Z", "buyer_skin", 12, "gesture_arm", 3.2),
        s("S22 low upper arm light", "M 334 575 C 341 571 348 578 350 588 L 354 624 L 353 646 L 340 634 L 332 603 L 326 585 Z", "buyer_skin_lit", 13, "gesture_arm"),
    ]
    if raised:
        rows += [
            s("S22 rising index hand", "M 190 594 L 177 593 L 170 587 L 161 586 L 157 577 L 150 573 L 143 564 L 146 558 L 156 558 L 170 566 L 170 557 L 164 541 L 168 532 L 180 536 L 176 516 L 171 507 L 178 505 L 184 512 L 202 545 L 211 564 L 207 581 L 199 593 Z", "buyer_skin_lit", 15, "gesture_hand", 2.3),
            line("S22 rising folded fingers", "M 169 569 C 178 564 186 568 187 577 L 181 586 M 177 575 L 184 582", "ink", 17, "gesture_hand", 1.0),
        ]
    else:
        rows += [
            s("S22 low pointing hand", "M 189 593 L 176 596 L 164 592 L 155 588 L 151 580 L 157 573 L 159 565 L 156 557 L 144 544 L 137 532 L 141 526 L 148 531 L 165 548 L 171 551 L 175 539 L 183 537 L 187 543 L 187 558 L 199 572 L 201 585 Z", "buyer_skin_lit", 15, "gesture_hand", 2.3),
            line("S22 low folded fingers", "M 160 566 L 170 568 L 174 576 M 157 576 L 168 579 L 173 585 M 157 584 L 166 588", "ink", 17, "gesture_hand", 1.0),
        ]
    return rows


def s22_early_head(raised=False):
    """The lowered head at F475 differs from the F483 peace pose."""
    s = shape
    rows = [
        s("S22 early rear cap brim", "M 399 448 L 407 471 L 410 491 L 400 486 L 390 466 Z", "cap_shade", 20, "head", 1.6),
        s("S22 early lowered skull", "M 282 414 L 317 422 L 352 438 L 386 457 L 393 480 L 387 499 L 364 516 L 335 527 L 307 531 L 279 528 L 262 520 L 258 507 L 263 486 L 271 472 L 271 463 L 279 452 L 280 434 Z", "buyer_skin", 22, "head", 2.6),
        s("S22 early cheek light plane", "M 299 423 L 347 442 L 379 459 L 386 482 L 377 500 L 359 512 L 332 522 L 307 526 L 279 523 L 266 514 L 269 491 L 281 468 Z", "buyer_skin_lit", 23, "head"),
        s("S22 early side hair", "M 371 442 L 390 452 L 401 466 L 394 482 L 386 483 L 378 469 Z", "buyer_hair", 24, "head", 1.0),
        s("S22 early lower cap", "M 282 413 L 290 389 C 303 365 322 352 345 352 C 375 352 401 365 417 389 L 429 413 L 430 439 L 417 461 L 403 475 L 381 462 L 352 447 L 317 430 Z", "cap", 25, "head", 3.2),
        s("S22 early cap light panel", "M 314 365 C 332 353 353 354 370 359 L 382 366 L 380 408 L 358 441 L 319 427 L 284 413 L 294 388 Z", "cap_lit", 26, "head"),
        s("S22 early cap opening", "M 300 392 C 307 376 319 375 331 383 C 341 389 345 399 345 412 L 295 400 Z", "buyer_hair", 27, "head", 1.4),
        s("S22 early cap strap", "M 290 399 L 346 416 L 342 429 L 285 413 Z", "cap_lit", 28, "head", .9),
        s("S22 early cap buckle", "M 329 410 L 338 413 L 335 424 L 326 421 Z", "cap_buckle", 29, "head", .6),
        line("S22 early cap seams", "M 357 356 C 340 364 327 376 324 382 M 404 381 C 406 406 396 435 383 458 M 287 413 L 321 430 L 352 444 L 401 471", "cap_stitch", 30, "head", .7),
        s("S22 early ear stud", "M 376 499 L 379 496 L 380 500 L 378 504 L 375 503 Z", "earring", 35, "head"),
        s("S22 early goatee", "M 262 509 L 273 511 L 280 519 L 281 525 C 274 532 264 530 260 522 Z", "buyer_goatee", 36, "head", 1.3),
    ]
    if raised:
        rows = similarity_rows(rows, {"scale": 1., "rotation_degrees": 0.,
                                "translation_canvas": [0., -4.], "pivot_canvas": [315., 522.]}, "raised ")
    return rows


def s22_early_face(raised=False):
    s = shape
    rows = [
        s("S22 early far brow", "M 281 424 L 294 432 L 294 438 L 280 430 Z", "ink", 31, "face"),
        s("S22 early near brow", "M 309 444 C 322 446 337 452 348 458 L 350 463 L 346 464 C 333 457 320 453 307 451 Z", "ink", 31, "face"),
        line("S22 early far glasses", "M 251 435 L 286 452 L 281 466 L 248 451 Z", "ink", 34, "face", 1.7),
        line("S22 early near glasses", "M 294 461 L 340 479 L 334 496 L 289 477 Z", "ink", 34, "face", 1.8),
        line("S22 early bridge and temple", "M 284 453 L 294 461 M 341 478 L 377 478 L 388 485", "ink", 34, "face", 1.2),
        line("S22 early nose", "M 278 460 L 271 469 C 265 475 270 482 279 483", "ink", 36, "face", 1.6),
        line("S22 early closed smile", "M 269 489 C 278 495 288 499 299 498", "ink", 38, "face", 1.6),
    ]
    if raised:
        rows += [line("S22 early closed far lid", "M 277 446 C 281 449 285 451 289 449", "ink", 32, "face", 1.0),
                 line("S22 early closed near lid", "M 308 467 C 318 475 330 480 341 475", "ink", 32, "face", 1.4)]
        return similarity_rows(rows, {"scale": 1., "rotation_degrees": 0.,
                               "translation_canvas": [0., -4.], "pivot_canvas": [315., 522.]}, "raised ")
    rows += [s("S22 early weighted far eye", "M 278 440 C 284 441 289 445 291 448 L 287 454 L 279 450 L 275 445 Z", "ink", 32, "face"),
             s("S22 early weighted near eye", "M 307 459 C 318 458 331 466 341 471 L 340 478 C 330 479 316 472 307 467 Z", "ink", 32, "face")]
    return rows


def s22_held_expression(mouth="open", blink=False):
    from .buyer_pose_library_r03 import s22_face
    rows = [row for row in s22_face()
            if row["name"] not in {"S22 buyer open peace speech mouth", "S22 buyer tooth band", "S22 buyer tongue"}]
    if blink:
        rows = [row for row in rows if row["name"] not in {"S22 buyer far weighted eye", "S22 buyer near weighted eye"}]
        rows += [line("S22 blink far closed lid", "M 276 437 C 280 440 285 441 289 439", "ink", 32, "face", 1.0),
                 line("S22 blink near closed lid", "M 313 457 C 322 465 335 470 343 466", "ink", 32, "face", 1.3)]
    s = shape
    if mouth == "closed":
        rows += [line("S22 small closed smile", "M 269 477 C 280 482 292 485 303 482", "ink", 38, "face", 1.4)]
    elif mouth == "round":
        rows += [s("S22 rounded goodbye mouth", "M 268 477 C 275 476 286 481 290 487 L 286 492 C 276 491 269 486 267 481 Z", "ink", 38, "face"),
                 s("S22 tiny visible upper tooth", "M 270 478 L 281 482 L 280 484 L 272 482 Z", "white", 39, "face")]
    else:
        rows += [row for row in s22_face()
                 if row["name"] in {"S22 buyer open peace speech mouth", "S22 buyer tooth band", "S22 buyer tongue"}]
    return rows


def s22_turning_body(later=False):
    from .buyer_pose_library_r03 import s22_body_and_peace_hand
    rows = [row for row in s22_body_and_peace_hand()
            if row["group"] not in {"gesture_arm", "gesture_hand", "neck", "body"}]
    s = shape
    rows += [
        s("S22 turning torso", "M 283 510 L 323 503 L 357 494 L 379 495 L 389 518 L 385 555 L 372 580 L 326 585 L 271 581 L 267 552 Z", "buyer_shirt", 6, "body", 3.0),
        s("S22 turning shoulder opening", "M 334 536 C 349 532 365 541 372 557 L 371 583 L 355 591 L 325 578 L 312 555 Z", "ink", 7, "body"),
        s("S22 turning neck", "M 290 496 L 338 496 L 347 502 L 330 516 L 306 518 L 289 510 Z", "buyer_skin", 8, "neck", 1.8),
        s("S22 turning continuous arm", "M 330 554 C 341 546 350 553 356 565 L 363 598 L 369 629 C 373 644 367 655 359 656 C 351 657 338 652 330 648 L 282 628 L 238 610 L 217 599 L 219 582 L 237 581 L 279 598 L 323 615 L 351 621 L 335 595 L 321 568 Z", "buyer_skin", 12, "gesture_arm", 3.2),
        s("S22 turning upper arm light", "M 333 555 C 340 551 347 558 350 568 L 355 597 L 357 618 L 345 614 L 334 589 L 326 567 Z", "buyer_skin_lit", 13, "gesture_arm"),
    ]
    if later:
        rows += [
            s("S22 lowered two finger hand", "M 218 598 L 205 599 L 196 594 L 189 587 L 189 574 L 194 562 L 199 551 L 184 545 L 175 542 L 173 534 L 176 530 L 190 532 L 181 528 L 181 519 L 187 520 L 209 525 L 222 534 L 229 548 L 238 570 L 241 588 L 231 597 Z", "buyer_skin_lit", 15, "gesture_hand", 2.3),
            line("S22 lowered folded fingers", "M 200 557 C 211 547 223 550 226 560 L 216 574 M 196 570 L 207 575 L 216 570 M 195 580 L 205 585 L 213 580", "ink", 17, "gesture_hand", 1.1),
        ]
    else:
        rows += [
            s("S22 turning peace hand", "M 218 599 L 205 599 L 197 594 L 189 586 L 190 574 L 193 558 L 197 547 L 184 532 L 177 525 L 179 516 L 186 518 L 204 533 L 196 515 L 191 508 L 195 501 L 203 506 L 215 523 L 226 546 L 235 565 L 240 586 L 231 596 Z", "buyer_skin_lit", 15, "gesture_hand", 2.3),
            line("S22 turning folded fingers", "M 201 558 C 211 550 222 552 225 562 L 214 581 M 196 568 L 205 574 L 214 570 M 195 579 L 203 584 L 211 579", "ink", 17, "gesture_hand", 1.1),
        ]
    return rows


_S22_PROFILE = {
    497: {
        "skull": "M 241 415 L 278 430 L 317 452 L 349 477 L 345 493 L 321 508 L 295 519 L 267 522 L 241 519 L 224 513 L 216 501 L 220 485 L 213 470 L 220 458 L 213 452 L 227 440 L 234 425 Z",
        "cap": "M 242 414 L 250 386 C 262 365 282 353 306 353 C 336 354 364 368 382 390 L 396 415 L 397 444 L 384 474 L 361 487 L 331 472 L 298 450 L 268 433 Z",
        "opening": "M 244 403 L 248 391 L 254 388 L 263 398 L 266 410 L 260 420 Z",
        "strap": "M 240 409 L 267 422 L 265 431 L 237 418 Z",
        "brim": "M 377 459 L 389 480 L 399 501 C 402 508 396 514 389 511 L 369 495 L 356 478 Z",
        "hair": "M 295 440 L 326 457 L 361 476 L 355 489 L 329 477 L 308 461 Z",
        "ear": "M 301 474 C 314 468 328 481 323 491 C 318 502 309 505 300 498 L 296 491",
        "goatee": "M 217 501 L 230 503 L 233 512 L 229 518 L 219 514 L 213 507 Z",
        "brow": "M 241 430 C 250 435 260 442 267 450 L 264 453 C 254 446 246 439 237 436 Z",
        "eye": "M 237 441 C 246 442 256 450 261 457 L 255 463 C 246 459 239 453 233 448 Z",
        "glasses": "M 226 441 L 269 460 L 263 475 L 221 455 Z M 269 462 L 301 473 L 321 482 M 217 431 L 229 438 L 226 449",
        "nose": "M 227 441 L 217 451 L 211 456 L 218 466 L 226 468",
        "mouth": "M 222 473 C 235 478 243 485 248 492 L 245 500 C 234 500 223 492 219 482 Z",
        "teeth": "M 224 476 C 233 481 241 487 245 493 L 241 496 C 232 494 226 487 223 481 Z",
        "head_pivot": [279, 517], "crown": [306, 353], "chin": [228, 519], "eye_centre": [247, 452],
    },
    498: {
        "skull": "M 260 410 L 293 438 L 320 459 L 352 487 L 350 507 L 327 519 L 303 527 L 274 528 L 244 521 L 223 511 L 216 499 L 220 483 L 214 462 L 224 447 L 237 436 L 249 422 Z",
        "cap": "M 261 409 L 271 384 C 284 366 306 358 328 359 C 357 361 382 377 396 400 L 405 425 L 403 452 L 391 479 L 368 494 L 341 477 L 310 451 L 282 429 Z",
        "opening": "M 265 405 L 267 395 L 272 393 L 278 402 L 278 415 L 272 418 Z",
        "strap": "M 260 409 L 278 419 L 275 428 L 256 419 Z",
        "brim": "M 387 472 L 398 495 L 402 518 C 401 527 393 533 385 529 L 370 514 L 361 492 Z",
        "hair": "M 309 443 L 340 469 L 367 485 L 361 499 L 338 484 L 317 465 Z",
        "ear": "M 302 482 C 316 477 330 490 324 501 C 320 510 310 515 300 509 L 295 503",
        "goatee": "M 216 500 L 229 504 L 232 514 L 227 520 L 217 515 L 212 507 Z",
        "brow": "M 253 422 C 260 430 268 439 273 448 L 269 451 C 261 441 254 432 249 429 Z",
        "eye": "M 246 437 C 254 441 263 451 267 458 L 261 463 C 252 457 246 449 242 443 Z",
        "glasses": "M 234 434 L 274 460 L 266 474 L 228 448 Z M 274 462 L 303 482 L 322 492 M 225 425 L 239 436 L 235 448",
        "nose": "M 235 434 L 224 442 L 217 449 L 222 458 L 231 463",
        "mouth": "M 228 466 C 238 472 247 481 251 490 L 248 498 C 238 498 227 487 224 477 Z",
        "teeth": "M 230 470 C 238 476 245 483 248 491 L 244 494 C 236 490 231 483 227 475 Z",
        "head_pivot": [287, 523], "crown": [328, 359], "chin": [227, 521], "eye_centre": [254, 451],
    },
    499: {
        "skull": "M 135 396 L 167 419 L 204 447 L 244 473 L 242 487 L 225 499 L 202 506 L 173 507 L 145 499 L 118 490 L 108 478 L 111 462 L 103 444 L 112 431 L 121 417 L 127 406 Z",
        "cap": "M 137 400 L 150 372 C 163 350 187 340 212 342 C 240 344 267 361 283 385 L 293 411 L 291 442 L 274 464 L 255 476 L 227 456 L 196 435 L 165 414 Z",
        "opening": "M 140 393 L 144 381 L 149 380 L 153 391 L 150 404 Z",
        "strap": "M 136 398 L 152 408 L 148 416 L 132 406 Z",
        "brim": "M 275 448 L 290 475 L 296 495 C 297 505 286 514 277 509 L 257 489 L 248 470 Z",
        "hair": "M 194 429 L 226 450 L 257 470 L 250 482 L 225 468 L 205 451 Z",
        "ear": "M 173 465 C 187 461 201 474 196 484 C 191 494 181 499 172 493 L 168 486",
        "goatee": "M 107 481 L 119 484 L 123 494 L 118 501 L 108 495 L 103 488 Z",
        "brow": "M 129 406 C 136 413 143 423 148 434 L 144 436 C 136 427 130 418 125 414 Z",
        "eye": "M 124 421 C 132 426 140 435 145 443 L 138 447 C 130 441 124 433 120 427 Z",
        "glasses": "M 113 420 L 150 445 L 142 458 L 107 433 Z M 150 447 L 173 465 L 193 475 M 103 412 L 117 423 L 112 435",
        "nose": "M 115 421 L 105 426 L 100 433 L 106 443 L 113 446",
        "mouth": "M 112 450 C 123 455 130 464 134 472 L 131 479 C 121 478 113 471 109 461 Z",
        "teeth": "M 114 453 C 123 460 129 466 131 473 L 127 475 C 120 472 114 465 112 458 Z",
        "head_pivot": [174, 500], "crown": [212, 342], "chin": [119, 501], "eye_centre": [133, 435],
    },
    490: {
        "skull": "M 277 399 L 315 412 L 352 432 L 381 451 L 389 468 L 380 489 L 360 501 L 330 507 L 307 509 L 273 507 L 256 503 L 253 490 L 258 472 L 262 461 L 255 455 L 266 445 L 270 424 Z",
        "cap": "M 274 397 L 281 373 C 292 349 313 338 338 338 C 370 338 394 351 411 373 L 428 401 L 431 428 L 418 454 L 401 463 L 366 446 L 329 427 L 298 412 Z",
        "opening": "M 280 382 C 284 365 295 360 308 366 C 318 372 321 384 318 397 L 278 389 Z",
        "strap": "M 275 388 L 320 402 L 316 412 L 272 399 Z",
        "brim": "M 403 446 L 415 460 L 421 481 L 413 485 L 402 469 L 393 455 Z",
        "hair": "M 351 423 L 380 439 L 401 450 L 399 469 L 382 464 L 361 451 Z",
        "ear": "M 351 458 C 365 454 380 461 380 471 C 377 484 367 491 356 489 L 350 483",
        "goatee": "M 253 491 L 267 492 L 270 501 L 270 508 L 258 508 L 250 502 Z",
        "brow": "M 288 426 C 300 427 316 435 327 441 L 328 446 C 312 440 300 435 287 433 Z",
        "eye": "M 286 438 C 296 436 312 443 322 449 L 323 457 C 311 461 293 451 286 446 Z",
        "glasses": "M 273 442 L 325 460 L 319 474 L 269 457 Z M 325 459 L 355 460 L 376 464 M 249 421 L 276 435 L 272 449 L 246 437 Z",
        "nose": "M 272 442 L 264 452 L 255 456 L 260 465 L 268 467",
        "mouth": "M 258 467 C 269 473 282 475 295 473 L 296 480 C 289 492 270 490 258 482 Z",
        "teeth": "M 260 470 C 272 477 283 477 292 476 L 290 482 C 278 486 268 480 261 476 Z",
        "head_pivot": [312, 503], "crown": [338, 338], "chin": [266, 510], "eye_centre": [305, 449],
    },
    492: {
        "skull": "M 264 397 L 302 410 L 346 434 L 377 448 L 383 465 L 368 483 L 345 492 L 316 499 L 287 503 L 255 500 L 248 490 L 251 475 L 244 464 L 250 455 L 241 451 L 250 440 L 257 419 Z",
        "cap": "M 263 395 L 269 370 C 280 345 302 328 327 328 C 356 327 383 342 400 363 L 417 391 L 421 419 L 408 444 L 393 452 L 359 442 L 324 421 L 292 409 Z",
        "opening": "M 266 379 C 268 365 276 355 284 360 C 291 365 295 377 291 388 L 264 385 Z",
        "strap": "M 262 386 L 294 397 L 291 407 L 259 397 Z",
        "brim": "M 406 425 L 421 444 L 434 457 C 438 464 434 468 427 468 L 413 458 L 398 443 Z",
        "hair": "M 323 411 L 355 429 L 394 441 L 392 454 L 365 450 L 337 438 Z",
        "ear": "M 342 449 C 353 444 366 453 364 464 C 361 474 352 481 342 477 L 337 472",
        "goatee": "M 249 487 L 259 488 L 260 497 L 258 503 L 249 501 L 245 495 Z",
        "brow": "M 270 420 C 280 422 291 426 302 431 L 303 435 C 291 432 280 427 268 426 Z",
        "eye": "M 269 435 C 281 435 292 441 299 447 L 296 452 C 285 452 272 444 267 440 Z",
        "glasses": "M 256 437 L 301 450 L 296 464 L 251 451 Z M 300 449 L 342 447 L 359 451 M 247 420 L 257 426 L 254 440",
        "nose": "M 255 436 L 246 447 L 241 450 L 247 458 L 255 459",
        "mouth": "M 250 463 C 258 468 269 469 277 468 L 279 475 C 271 483 259 482 250 476 Z",
        "teeth": "M 252 465 C 260 470 269 472 276 471 L 274 476 C 266 478 257 473 253 470 Z",
        "head_pivot": [305, 498], "crown": [327, 328], "chin": [254, 503], "eye_centre": [283, 443],
    },
    496: {
        "skull": "M 249 414 L 282 427 L 321 448 L 365 466 L 375 475 L 363 495 L 340 505 L 310 513 L 285 517 L 253 511 L 237 507 L 234 494 L 238 483 L 229 471 L 236 462 L 226 457 L 237 444 L 243 428 Z",
        "cap": "M 251 411 L 259 385 C 269 362 290 349 315 349 C 344 350 370 364 388 386 L 404 412 L 407 442 L 393 467 L 378 475 L 343 465 L 307 446 L 276 428 Z",
        "opening": "M 253 396 C 255 385 261 378 269 381 C 276 386 278 397 274 407 L 251 403 Z",
        "strap": "M 247 405 L 279 419 L 276 429 L 244 416 Z",
        "brim": "M 393 448 L 410 468 L 422 484 C 426 492 418 497 411 494 L 396 481 L 383 465 Z",
        "hair": "M 305 436 L 338 453 L 377 464 L 374 477 L 349 473 L 320 457 Z",
        "ear": "M 317 468 C 331 463 344 474 340 485 C 336 496 325 501 315 494 L 310 488",
        "goatee": "M 231 498 L 244 500 L 245 509 L 241 516 L 230 511 L 226 504 Z",
        "brow": "M 253 430 C 262 434 272 441 280 448 L 278 452 C 269 446 260 440 250 436 Z",
        "eye": "M 247 443 C 257 444 266 452 272 458 L 267 464 C 257 460 250 455 244 450 Z",
        "glasses": "M 237 443 L 279 461 L 273 476 L 232 458 Z M 279 462 L 316 466 L 338 473 M 230 428 L 241 435 L 238 447",
        "nose": "M 239 441 L 230 453 L 225 457 L 232 467 L 239 467",
        "mouth": "M 236 471 C 248 476 258 482 264 488 L 263 496 C 251 500 239 491 235 482 Z",
        "teeth": "M 238 474 C 248 480 257 485 261 490 L 258 494 C 248 493 242 487 238 482 Z",
        "head_pivot": [293, 511], "crown": [315, 349], "chin": [239, 516], "eye_centre": [258, 453],
    },
}


def s22_profile_head(reference):
    d = _S22_PROFILE[reference]; prefix = "S22 F"+str(reference)+" "
    return [
        shape(prefix+"cap back brim", d["brim"], "cap_shade", 20, "head", 1.6),
        shape(prefix+"new profile skull", d["skull"], "buyer_skin", 22, "head", 2.6),
        shape(prefix+"side hair", d["hair"], "buyer_hair", 24, "head", 1.0),
        shape(prefix+"new profile cap", d["cap"], "cap", 25, "head", 3.0),
        shape(prefix+"narrow cap opening", d["opening"], "buyer_hair", 27, "head", 1.0),
        shape(prefix+"cap strap", d["strap"], "cap_lit", 28, "head", .8),
        line(prefix+"near ear", d["ear"], "ink", 34, "head", 1.7),
        shape(prefix+"profile goatee", d["goatee"], "buyer_goatee", 36, "head", 1.0),
    ]


def s22_profile_face(reference):
    d = _S22_PROFILE[reference]; prefix = "S22 F"+str(reference)+" "
    return [
        shape(prefix+"profile brow", d["brow"], "ink", 31, "face"),
        shape(prefix+"single visible eye", d["eye"], "ink", 32, "face"),
        line(prefix+"view specific glasses", d["glasses"], "ink", 34, "face", 1.5),
        line(prefix+"profile nose", d["nose"], "ink", 36, "face", 1.4),
        shape(prefix+"smiling mouth", d["mouth"], "ink", 38, "face"),
        shape(prefix+"visible teeth", d["teeth"], "white", 39, "face"),
    ]


def s22_driving_body():
    s = shape
    return [
        s("S22 driving far wheel arm", "M 267 501 L 218 496 L 158 485 L 115 476 L 89 472 C 75 472 66 479 63 488 L 64 501 L 69 505 L 72 495 L 77 487 L 84 486 L 87 490 L 85 499 L 91 504 L 99 496 L 112 493 L 155 506 L 216 523 L 262 536 Z", "buyer_skin", 4, "far_steering_arm", 2.6),
        s("S22 driving torso", "M 270 517 L 305 510 L 339 502 L 350 514 L 355 543 L 344 576 L 321 596 L 276 596 L 244 590 L 245 558 Z", "buyer_shirt", 6, "body", 3.0),
        s("S22 driving shoulder opening", "M 310 538 C 328 536 344 549 347 565 L 338 596 L 315 602 L 286 582 L 287 556 Z", "ink", 7, "body"),
        s("S22 driving neck", "M 271 506 L 315 510 L 333 508 L 333 516 L 312 529 L 290 531 L 272 520 Z", "buyer_skin", 8, "neck", 1.8),
        s("S22 driving continuous near arm", "M 301 559 C 312 550 327 557 330 569 L 328 592 L 317 625 L 304 653 C 299 664 293 665 285 660 L 236 638 L 183 614 L 137 598 L 116 589 L 120 572 L 137 573 L 190 589 L 239 609 L 280 624 L 284 598 L 289 574 Z", "buyer_skin", 12, "near_steering_arm", 3.0),
        s("S22 driving near arm light plane", "M 302 562 C 311 557 320 564 320 574 L 318 594 L 307 628 L 298 647 L 287 642 L 295 616 L 298 588 Z", "buyer_skin_lit", 13, "near_steering_arm"),
        s("S22 driving near wheel grip", "M 137 575 L 122 563 L 107 555 L 94 552 L 83 555 L 76 564 L 81 568 L 91 564 L 106 568 L 94 568 L 82 574 L 80 580 L 89 582 L 105 577 L 94 585 L 87 596 L 94 598 L 103 590 L 114 587 L 129 594 L 142 588 Z", "buyer_skin_lit", 15, "near_steering_hand", 2.0),
        line("S22 driving grip creases", "M 92 563 L 106 566 M 90 573 L 106 571 M 95 582 L 110 577", "ink", 16, "near_steering_hand", .8),
        line("S22 driving necklace fragment", "M 280 522 L 283 537", "chain", 18, "necklace", .8),
    ]


def s22_departure_body(frame):
    """Fresh arm/torso projections as the car passes the camera, F497--499.

    Off-canvas hands are not drawn or falsely constrained to a visible rim.
    """
    s = shape
    if frame == 497:
        # R17: the visible hook moves 24 canvas units toward the unchanged
        # actual rim. Forearm join/shoulder, source expression and all other
        # frames are retained; the source inference is explicit in the receipt.
        return [
            s("S22 F497 far steering arm", "M 248 503 L 191 498 L 122 485 L 89 473 C 69 468 55 474 51 484 L 49 498 L 54 502 L 58 491 L 64 484 L 71 485 L 71 496 L 77 499 L 86 490 L 120 503 L 188 523 L 239 538 Z", "buyer_skin", 4, "far_steering_arm", 2.6),
            s("S22 F497 torso", "M 251 520 L 285 515 L 326 507 L 340 523 L 340 552 L 319 589 L 275 603 L 214 593 L 216 557 Z", "buyer_shirt", 6, "body", 3.0),
            s("S22 F497 shoulder opening", "M 283 540 C 302 540 320 555 322 574 L 307 604 L 279 605 L 251 583 L 259 553 Z", "ink", 7, "body"),
            s("S22 F497 neck", "M 251 511 L 295 514 L 314 509 L 311 522 L 284 533 L 258 529 Z", "buyer_skin", 8, "neck", 1.7),
            s("S22 F497 bent near arm", "M 277 562 C 290 555 302 565 303 579 L 297 603 L 282 636 L 266 659 C 261 665 255 666 248 662 L 199 639 L 144 615 L 91 595 L 75 586 L 80 570 L 99 575 L 154 593 L 204 615 L 250 634 L 253 609 L 261 583 Z", "buyer_skin", 12, "near_steering_arm", 3.0),
            s("S22 F497 visible near grip", "M 96 578 L 81 564 L 64 555 L 52 554 L 43 561 L 42 569 L 47 572 L 58 566 L 69 570 L 55 570 L 44 578 L 44 585 L 51 585 L 65 578 L 56 586 L 47 596 L 54 599 L 64 590 L 76 591 L 89 596 L 101 589 Z", "buyer_skin_lit", 15, "near_steering_hand", 2.0),
            line("S22 F497 grip creases", "M 54 564 L 67 568 M 52 576 L 67 573 M 58 584 L 73 578", "ink", 16, "near_steering_hand", .8),
        ]
    if frame == 498:
        return [
            s("S22 F498 cropped far arm", "M 241 508 L 187 503 L 110 498 L -18 489 L -19 512 L 102 530 L 180 539 L 224 539 Z", "buyer_skin", 4, "far_steering_arm", 2.6),
            s("S22 F498 torso", "M 240 523 L 284 519 L 323 514 L 333 535 L 325 569 L 306 596 L 252 602 L 187 594 L 202 559 Z", "buyer_shirt", 6, "body", 3.0),
            s("S22 F498 shoulder opening", "M 269 545 C 286 545 303 559 304 576 L 290 600 L 259 603 L 234 583 L 242 558 Z", "ink", 7, "body"),
            s("S22 F498 neck", "M 249 516 L 289 521 L 308 516 L 305 528 L 280 539 L 253 532 Z", "buyer_skin", 8, "neck", 1.7),
            s("S22 F498 bent near arm", "M 263 563 C 275 556 286 566 286 579 L 278 599 L 262 621 L 239 646 C 234 651 228 653 222 650 L 168 632 L 108 613 L 51 593 L 35 583 L 41 568 L 58 574 L 118 591 L 175 610 L 225 629 L 237 606 L 247 580 Z", "buyer_skin", 12, "near_steering_arm", 3.0),
            s("S22 F498 near grip fragment", "M 57 578 L 43 564 L 26 555 L 16 556 L 9 562 L 10 568 L 18 566 L 29 569 L 17 570 L 11 576 L 13 581 L 24 577 L 17 584 L 13 594 L 20 596 L 27 586 L 39 587 L 52 594 L 63 587 Z", "buyer_skin_lit", 15, "near_steering_hand", 1.8),
            line("S22 F498 grip creases", "M 17 563 L 30 567 M 17 574 L 31 571 M 23 583 L 38 577", "ink", 16, "near_steering_hand", .7),
        ]
    if frame == 499:
        return [
            s("S22 F499 cropped far arm", "M 140 494 L 93 494 L 39 491 L -20 491 L -20 515 L 37 523 L 91 526 L 129 522 Z", "buyer_skin", 4, "far_steering_arm", 2.4),
            s("S22 F499 torso fragment", "M 135 510 L 176 502 L 212 498 L 223 519 L 218 551 L 198 584 L 156 596 L 92 589 L 104 554 Z", "buyer_shirt", 6, "body", 2.8),
            s("S22 F499 shoulder opening", "M 151 538 C 169 539 183 553 183 569 L 170 592 L 141 595 L 120 577 L 128 550 Z", "ink", 7, "body"),
            s("S22 F499 neck fragment", "M 142 497 L 179 501 L 198 498 L 196 510 L 174 520 L 148 513 Z", "buyer_skin", 8, "neck", 1.6),
            s("S22 F499 cropped near forearm", "M 144 548 C 155 541 166 550 166 563 L 157 584 L 139 604 L 107 628 C 102 633 97 634 91 631 L 46 616 L -20 593 L -20 571 L 46 589 L 92 603 L 113 583 L 129 560 Z", "buyer_skin", 12, "near_steering_arm", 2.8),
        ]
    raise ValueError("Departure body is authored only for F497/F498/F499")


def s19_late_body():
    from .buyer_pose_library_r03 import s19_seated_body
    rows = [row for row in s19_seated_body()
            if row["group"] not in {"near_steering_arm", "near_steering_hand", "far_steering_arm", "far_steering_hand"}]
    s = shape
    rows += [
        s("S19 late extended far arm", "M 233 554 L 284 552 L 328 525 L 368 491 L 409 465 L 425 472 L 412 490 L 366 530 L 311 574 L 267 602 L 232 600 Z", "buyer_skin", 5, "far_steering_arm", 3.4),
        s("S19 late far upper wheel grip", "M 410 466 L 432 451 L 455 458 L 464 469 L 456 480 L 438 482 L 421 491 L 409 484 Z", "buyer_skin", 6, "far_steering_hand", 2.5),
        s("S19 late near bent arm", "M 68 609 C 82 606 99 614 108 629 L 120 670 L 126 727 L 162 700 L 216 653 L 267 598 L 289 604 L 297 624 L 256 665 L 186 727 L 125 781 C 117 788 107 788 102 778 L 79 719 L 64 665 C 58 642 56 619 68 609 Z", "buyer_skin", 13, "near_steering_arm", 4.0),
        s("S19 late arm light plane", "M 69 613 C 81 611 93 619 98 630 L 111 675 L 115 726 L 106 746 L 91 707 L 76 659 Z", "buyer_skin_lit", 14, "near_steering_arm"),
        s("S19 late fingers closer on wheel", "M 267 597 C 284 574 309 557 334 553 L 368 550 L 396 558 L 401 574 L 358 575 L 338 578 L 398 582 L 400 600 L 339 601 L 393 610 L 392 626 L 341 621 L 380 638 L 374 651 L 333 642 L 306 637 L 281 619 Z", "buyer_skin", 15, "near_steering_hand", 3.3),
        line("S19 late thumb mound crease", "M 311 566 C 320 560 329 558 338 558", "ink", 16, "near_steering_hand", 1.1),
    ]
    return rows


def s19_late_head():
    s = shape
    return [
        s("S19 late longer back cap brim", "M 113 420 L 89 440 L 73 463 L 83 466 L 115 446 L 134 426 Z", "cap_shade", 20, "head", 2.6),
        s("S19 late turned right skull", "M 136 413 L 188 405 L 244 412 L 291 419 L 289 448 L 286 468 L 287 478 L 301 486 L 300 496 L 288 502 L 284 528 L 274 550 L 256 560 L 220 550 L 187 534 L 157 513 L 125 491 L 117 464 L 120 437 Z", "buyer_skin", 22, "head", 3.2),
        s("S19 late face light plane", "M 221 410 L 278 420 L 277 450 L 276 473 L 290 488 L 288 497 L 279 501 L 276 526 L 268 547 L 255 553 L 222 544 Z", "buyer_skin_lit", 23, "head"),
        s("S19 late side hair", "M 118 439 L 131 426 L 170 422 L 194 407 L 222 410 L 191 434 L 154 440 L 137 447 L 129 462 L 134 484 L 161 489 L 140 490 L 127 482 Z", "buyer_hair", 24, "head", 1.1),
        s("S19 late cap profile crown", "M 105 427 L 101 386 L 101 365 C 112 341 137 324 165 317 L 192 312 L 218 315 C 250 320 276 335 289 352 L 298 378 L 299 408 L 290 422 L 258 418 L 220 411 L 184 411 L 149 422 Z", "cap", 25, "head", 3.5),
        s("S19 late cap side panel", "M 180 316 L 210 316 C 244 320 265 333 281 353 L 289 382 L 266 399 L 233 410 L 184 410 Z", "cap_lit", 26, "head"),
        s("S19 late cap opening", "M 255 380 C 258 362 271 356 281 365 C 291 374 294 386 295 400 L 253 395 Z", "buyer_hair", 27, "head", 1.5),
        s("S19 late cap strap", "M 251 394 L 295 402 L 293 416 L 249 408 Z", "cap_lit", 28, "head", .9),
        s("S19 late cap buckle", "M 282 399 L 292 400 L 291 413 L 282 413 Z", "cap_buckle", 29, "head", .6),
        line("S19 late cap panel stitches", "M 181 317 L 180 356 L 181 408 M 220 317 L 220 354 L 219 409", "cap_stitch", 30, "head", .7),
        line("S19 late ear contour", "M 152 444 C 137 440 135 454 139 472 L 145 482 L 162 485", "ink", 34, "head", 2.2),
        s("S19 late profile goatee", "M 258 545 L 279 544 L 280 555 L 271 562 L 260 560 L 249 554 Z", "buyer_goatee", 35, "head", 1.0),
    ]


def s19_late_face():
    s = shape
    return [
        s("S19 late near eyebrow", "M 215 434 C 230 425 248 424 270 428 L 274 434 L 271 438 C 251 433 232 438 216 440 Z", "ink", 31, "face"),
        s("S19 late near weighted lid", "M 225 451 C 244 449 264 454 274 460 L 274 471 L 251 469 L 227 463 Z", "ink", 32, "face"),
        line("S19 late visible rectangular glasses", "M 236 465 L 306 473 L 300 495 L 232 490 Z", "ink", 34, "face", 2.1),
        line("S19 late glasses temple", "M 148 447 L 236 469", "ink", 34, "face", 1.6),
        line("S19 late nose", "M 285 470 L 284 479 L 297 486", "ink", 36, "face", 1.6),
        s("S19 late side grin", "M 239 494 C 252 500 270 502 286 498 L 284 518 C 273 531 251 523 241 513 C 233 506 231 499 239 494 Z", "ink", 37, "face"),
        s("S19 late grin white teeth", "M 239 498 C 253 504 269 506 282 503 L 280 514 C 267 519 248 511 242 506 Z", "white", 38, "face"),
    ]


def s20_rest_body(early=False):
    """Bent arm over the open window; no invented elbow support plane."""
    from .buyer_pose_library_r03 import s20_body
    rows = [row for row in s20_body()
            if row["group"] not in {"gesture_upper_arm", "gesture_forearm", "gesture_hand", "neck"}]
    s = shape
    rows += [
        s("S20 resting neck", "M 210 477 L 240 482 L 241 491 L 228 496 L 211 489 Z", "buyer_skin", 9, "neck", 1.6),
        s("S20 resting continuous near arm", "M 258 510 C 268 503 279 507 284 518 L 288 545 L 290 572 C 290 581 287 585 281 584 L 242 580 L 193 573 L 151 571 L 140 560 L 151 548 L 198 552 L 240 556 L 269 557 L 255 530 C 251 520 251 514 258 510 Z", "buyer_skin", 12, "gesture_arm", 2.8),
        s("S20 resting forearm light edge", "M 151 550 L 195 554 L 241 559 L 270 560 L 270 566 L 239 565 L 193 560 L 151 557 Z", "buyer_skin_lit", 13, "gesture_arm"),
        s("S20 resting lightly curled hand", "M 150 548 L 132 547 L 118 550 C 112 553 112 559 114 563 L 111 571 L 114 575 L 121 572 L 134 568 L 150 569 L 161 565 L 161 554 Z", "buyer_skin", 14, "gesture_hand", 1.9),
        line("S20 resting finger creases", "M 115 558 L 129 554 M 115 565 L 132 560 M 117 571 L 134 566", "ink", 15, "gesture_hand", .7),
    ]
    if early:
        move = {"scale": 1., "rotation_degrees": 0., "translation_canvas": [-12., -9.], "pivot_canvas": [235., 489.]}
        rows = [row if row["group"] not in {"gesture_arm", "gesture_hand"}
                else similarity_rows([row], move, "early ")[0] for row in rows]
    return rows


def s20_initial_point_body():
    from .buyer_pose_library_r03 import s20_body
    rows = [row for row in s20_body() if row["group"] not in {"gesture_forearm", "gesture_hand"}]
    s = shape
    rows += [
        s("S20 initial down point forearm", "M 302 581 L 277 561 L 251 542 L 238 535 L 242 522 L 258 529 L 282 548 L 309 568 C 314 574 310 581 302 581 Z", "buyer_skin", 12, "gesture_forearm", 2.4),
        s("S20 initial lower pointing hand", "M 203 531 L 216 527 C 225 517 236 517 244 519 C 251 521 255 528 255 535 L 254 548 L 249 557 L 243 557 L 240 552 L 235 560 L 230 559 L 226 566 L 218 568 L 214 565 L 218 548 L 221 538 L 211 541 L 203 540 Z", "buyer_skin_lit", 14, "gesture_hand", 2.0),
        line("S20 initial folded fingers", "M 236 539 L 232 554 M 243 540 L 239 552 M 250 540 L 245 552", "ink", 15, "gesture_hand", .8),
    ]
    return rows


def s20_turn_point_body(final=False):
    from .buyer_pose_library_r03 import s20_body
    rows = [row for row in s20_body() if row["group"] not in {"gesture_forearm", "gesture_hand"}]
    s = shape
    rows += [
        s("S20 turning point forearm", "M 301 576 L 276 554 L 252 538 L 239 531 L 244 519 L 260 525 L 281 542 L 308 563 C 314 569 311 576 301 576 Z", "buyer_skin", 12, "gesture_forearm", 2.4),
        s("S20 diagonal pointing hand", "M 216 516 L 224 512 L 236 518 C 244 515 252 519 258 526 L 262 538 L 257 546 L 251 548 L 246 545 L 238 551 L 231 550 L 225 555 L 220 552 L 227 536 L 216 530 L 211 523 Z", "buyer_skin_lit", 14, "gesture_hand", 2.0),
        line("S20 diagonal folded fingers", "M 244 533 L 237 546 M 251 535 L 246 544 M 258 538 L 252 545", "ink", 15, "gesture_hand", .8),
    ]
    if final:
        rows = [row for row in rows if row["group"] not in {"far_steering_arm", "gesture_forearm", "gesture_hand"}]
        rows += [
            s("S20 final lower far arm", "M 151 488 L 151 510 L 117 530 L 49 541 L 43 528 L 111 516 L 137 492 Z", "buyer_skin", 3, "far_steering_arm", 2.4),
            s("S20 final pointing forearm", "M 302 576 L 271 559 L 245 546 L 227 542 L 234 526 L 254 531 L 285 550 L 309 564 C 314 570 309 578 302 576 Z", "buyer_skin", 12, "gesture_forearm", 2.4),
            s("S20 final sideways index hand", "M 213 523 L 218 514 L 228 518 L 237 529 L 249 530 L 257 537 L 254 550 L 245 555 L 236 554 L 230 560 L 220 559 L 214 551 L 197 549 L 195 543 L 201 539 L 219 535 Z", "buyer_skin_lit", 14, "gesture_hand", 2.0),
            line("S20 final folded finger creases", "M 232 542 L 229 552 M 240 543 L 237 551 M 249 543 L 245 550", "ink", 15, "gesture_hand", .8),
        ]
    return rows


def s20_expression(mouth="toothy"):
    from .buyer_pose_library_r03 import s20_face
    rows = [row for row in s20_face() if row["name"] not in {"S20 buyer broad grin", "S20 buyer visible teeth"}]
    s = shape
    if mouth == "toothy":
        return s20_face()
    if mouth == "closed":
        rows += [line("S20 closed speaking smile", "M 215 461 C 222 465 231 467 242 467 L 247 464", "ink", 38, "face", 1.7)]
    elif mouth == "round":
        rows += [s("S20 round speech mouth", "M 224 463 C 230 461 239 465 243 468 C 243 474 237 477 232 474 C 226 473 222 469 224 463 Z", "ink", 38, "face"),
                 s("S20 round mouth tiny tooth", "M 228 463 L 239 467 L 238 469 L 230 467 Z", "white", 39, "face")]
    else:
        rows += [s("S20 open speaking grin", "M 211 453 C 222 461 240 465 257 461 L 256 473 C 250 486 228 479 216 467 Z", "ink", 38, "face"),
                 s("S20 speaking upper teeth", "M 215 456 C 229 465 241 467 253 464 L 251 469 C 240 474 225 467 218 462 Z", "white", 39, "face"),
                 s("S20 speaking small tongue", "M 232 474 C 238 471 244 474 247 477 C 241 480 236 477 232 476 Z", "tongue", 40, "face")]
    return rows


# Discrete observed head re-poses. Each skull/cap/ear contour is authored in
# its source frame. These are not rescaled copies of the F439 skull.
_S20_HEAD_PATHS = {
    423: {
        "skull": "M 181 400 L 213 404 L 254 415 L 274 429 L 270 452 L 261 475 L 246 490 L 224 499 L 207 498 L 187 487 L 177 472 L 171 451 L 173 429 Z",
        "ear": "M 267 438 C 276 433 279 439 274 450 L 268 458 L 263 454 Z",
        "cap": "M 176 398 L 182 373 C 190 349 209 337 232 337 C 257 337 278 349 286 370 L 290 391 L 286 409 L 277 421 L 251 416 L 214 406 Z",
        "panel": "M 214 341 C 234 335 251 341 267 349 L 258 383 L 232 393 L 177 398 L 185 370 Z",
        "opening": "M 201 394 C 206 377 219 374 232 380 C 243 385 250 394 249 404 L 201 399 Z",
        "strap": "M 196 395 L 253 408 L 250 418 L 193 405 Z",
        "goatee": "M 195 488 C 202 485 213 490 218 494 L 217 500 C 209 504 197 500 192 496 Z",
        "buckle": "M 233 403 L 242 406 L 240 414 L 231 412 Z",
        "seams": "M 235 339 L 226 373 M 177 398 L 195 405 L 249 417",
        "brow_near": "M 176 414 C 184 408 196 413 205 421 L 205 425 C 194 418 184 414 176 418 Z",
        "brow_far": "M 229 427 C 240 425 253 432 259 438 L 258 441 C 247 435 238 432 229 432 Z",
        "eye_near": "M 178 423 C 187 422 197 428 202 433 L 201 439 C 194 440 183 433 177 429 Z",
        "eye_far": "M 221 441 C 230 436 244 441 251 446 L 250 453 C 240 456 226 450 220 447 Z",
        "glasses": "M 165 430 L 208 444 L 203 457 L 163 444 Z M 216 447 L 260 459 L 256 471 L 215 460 Z M 208 445 L 216 448 M 175 420 L 166 431",
        "nose": "M 210 444 L 207 454 C 210 460 217 462 223 459",
        "mouth_transform": {"scale": 1.02, "rotation_degrees": 8., "translation_canvas": [-24., 6.], "pivot_canvas": [235., 465.]},
        "head_pivot": [221, 494], "crown": [232, 337], "chin": [220, 500],
        "eyes": {"near": [190, 432], "far": [237, 447]},
    },
    425: {
        "skull": "M 194 394 L 226 398 L 266 410 L 283 426 L 278 452 L 268 475 L 248 487 L 228 493 L 210 488 L 194 477 L 184 459 L 181 440 L 187 419 Z",
        "ear": "M 277 439 C 287 433 290 441 284 452 L 277 458 L 273 453 Z",
        "cap": "M 192 393 L 197 368 C 204 347 222 334 240 334 C 264 335 287 348 295 369 L 301 390 L 295 412 L 284 420 L 261 410 L 225 402 Z",
        "panel": "M 222 338 C 238 330 254 337 270 344 L 263 378 L 240 390 L 194 393 L 199 370 Z",
        "opening": "M 215 387 C 219 371 232 368 245 373 C 258 378 265 388 265 398 L 214 391 Z",
        "strap": "M 210 390 L 269 404 L 267 414 L 208 400 Z",
        "goatee": "M 208 481 C 216 477 226 483 232 488 L 230 494 C 222 498 211 493 205 489 Z",
        "buckle": "M 250 400 L 259 402 L 257 411 L 248 409 Z",
        "seams": "M 248 336 L 238 368 M 194 393 L 210 401 L 267 414",
        "brow_near": "M 190 405 C 200 400 211 405 222 412 L 222 416 C 210 410 200 406 190 409 Z",
        "brow_far": "M 245 416 C 258 415 268 423 273 430 L 273 433 C 262 427 255 422 245 421 Z",
        "eye_near": "M 195 417 C 204 416 217 423 223 427 L 222 434 C 214 435 201 428 195 423 Z",
        "eye_far": "M 239 434 C 249 430 261 435 269 441 L 266 447 C 256 449 243 443 238 439 Z",
        "glasses": "M 183 422 L 229 437 L 224 451 L 180 437 Z M 238 440 L 279 451 L 273 464 L 235 454 Z M 229 438 L 238 441 M 186 412 L 183 425",
        "nose": "M 229 438 L 226 450 C 230 456 237 457 243 454",
        "mouth_transform": {"scale": 1., "rotation_degrees": 3., "translation_canvas": [-12., -4.], "pivot_canvas": [235., 465.]},
        "head_pivot": [229, 488], "crown": [240, 334], "chin": [225, 494],
        "eyes": {"near": [209, 426], "far": [254, 440]},
    },
    452: {
        "skull": "M 201 400 L 231 406 L 269 417 L 286 430 L 281 453 L 271 478 L 252 491 L 235 499 L 216 493 L 200 482 L 190 462 L 189 441 L 194 421 Z",
        "ear": "M 191 419 C 184 415 183 424 185 434 L 190 442 L 194 436 Z",
        "cap": "M 198 400 L 203 375 C 211 357 226 348 245 347 C 267 348 287 358 294 376 L 301 397 L 298 414 L 288 425 L 264 417 L 232 408 Z",
        "panel": "M 227 352 C 245 344 262 351 276 358 L 268 387 L 241 397 L 199 400 L 205 376 Z",
        "opening": "M 227 396 C 231 382 243 378 255 382 C 269 387 274 397 274 406 L 226 400 Z",
        "strap": "M 223 399 L 279 412 L 276 422 L 221 410 Z",
        "goatee": "M 216 489 C 223 485 234 490 240 494 L 238 500 C 230 502 220 499 214 495 Z",
        "buckle": "M 260 408 L 268 410 L 266 419 L 258 417 Z",
        "seams": "M 252 350 L 245 380 M 199 400 L 223 411 L 276 422",
        "brow_near": "M 202 416 C 211 408 223 414 231 419 L 231 423 C 220 418 211 415 201 420 Z",
        "brow_far": "M 254 427 C 263 425 273 431 278 437 L 277 440 C 267 435 262 431 254 432 Z",
        "eye_near": "M 206 428 C 214 426 225 431 232 436 L 231 441 C 222 442 212 436 206 433 Z",
        "eye_far": "M 247 440 C 256 436 268 443 274 447 L 271 453 C 261 455 251 448 246 445 Z",
        "glasses": "M 193 429 L 235 442 L 231 455 L 191 442 Z M 246 446 L 283 457 L 277 469 L 242 458 Z M 235 444 L 245 447 M 192 421 L 193 432",
        "nose": "M 236 446 L 232 456 C 236 461 241 463 247 460",
        "mouth_transform": {"scale": .96, "rotation_degrees": 0., "translation_canvas": [-2., 6.], "pivot_canvas": [235., 465.]},
        "head_pivot": [237, 494], "crown": [245, 347], "chin": [232, 500],
        "eyes": {"near": [219, 436], "far": [260, 447]},
    },
    454: {
        "skull": "M 204 405 L 237 414 L 275 430 L 285 446 L 275 471 L 258 489 L 239 499 L 220 498 L 206 488 L 196 472 L 191 452 L 195 430 Z",
        "ear": "M 277 448 C 287 443 290 451 283 461 L 275 466 L 270 460 Z",
        "cap": "M 203 402 L 209 377 C 216 358 231 349 249 350 C 272 352 291 365 298 384 L 304 407 L 298 427 L 286 435 L 262 426 L 232 415 Z",
        "panel": "M 232 353 C 249 347 266 355 280 364 L 271 391 L 244 404 L 204 403 L 212 378 Z",
        "opening": "M 224 400 C 229 386 241 384 254 391 C 265 396 271 405 271 414 L 224 405 Z",
        "strap": "M 220 403 L 277 421 L 274 430 L 217 413 Z",
        "goatee": "M 211 489 C 217 485 229 490 235 495 L 232 501 C 224 503 213 499 208 495 Z",
        "buckle": "M 258 416 L 266 419 L 263 427 L 255 424 Z",
        "seams": "M 254 353 L 247 385 M 204 403 L 219 414 L 273 430",
        "brow_near": "M 202 419 C 212 418 221 424 229 432 L 228 435 C 218 428 210 424 201 423 Z",
        "brow_far": "M 247 434 C 257 432 269 441 273 447 L 270 450 C 261 443 254 438 246 439 Z",
        "eye_near": "M 204 431 C 215 431 225 440 230 445 L 227 450 C 218 450 208 443 203 437 Z",
        "eye_far": "M 243 449 C 253 446 264 453 270 458 L 267 464 C 257 465 246 458 241 454 Z",
        "glasses": "M 190 435 L 233 451 L 227 465 L 185 449 Z M 241 455 L 280 469 L 274 481 L 237 468 Z M 233 453 L 241 456 M 196 424 L 192 439",
        "nose": "M 233 454 L 227 463 C 229 468 237 471 243 466",
        "mouth_transform": {"scale": .96, "rotation_degrees": 6., "translation_canvas": [-8., 11.], "pivot_canvas": [235., 465.]},
        "head_pivot": [233, 494], "crown": [249, 350], "chin": [226, 501],
        "eyes": {"near": [217, 441], "far": [256, 457]},
    },
}


def s20_new_head(reference):
    data = _S20_HEAD_PATHS[reference]
    prefix = "S20 F" + str(reference) + " "
    rows = [
        shape(prefix+"authored skull", data["skull"], "buyer_skin", 22, "head", 2.5),
        shape(prefix+"visible ear", data["ear"], "buyer_skin", 23, "head", 1.4),
        shape(prefix+"cap crown", data["cap"], "cap", 25, "head", 3.0),
        shape(prefix+"cap panel", data["panel"], "cap_lit", 26, "head"),
        shape(prefix+"cap opening", data["opening"], "buyer_hair", 27, "head", 1.1),
        shape(prefix+"cap strap", data["strap"], "cap_lit", 28, "head", .8),
        shape(prefix+"cap buckle", data["buckle"], "cap_buckle", 29, "head", .5),
        line(prefix+"cap seams", data["seams"], "cap_stitch", 30, "head", .6),
        shape(prefix+"goatee", data["goatee"], "buyer_goatee", 35, "head", 1.0),
    ]
    return rows


def s20_new_face(reference, mouth):
    data = _S20_HEAD_PATHS[reference]
    prefix = "S20 F" + str(reference) + " "
    rows = [shape(prefix+name, data[key], "ink", layer, "face")
            for name, key, layer in (("near brow", "brow_near", 31), ("far brow", "brow_far", 31),
                                     ("near weighted eye", "eye_near", 32), ("far weighted eye", "eye_far", 32))]
    rows += [line(prefix+"glasses", data["glasses"], "ink", 34, "face", 1.5),
             line(prefix+"nose", data["nose"], "ink", 36, "face", 1.1)]
    mouth_rows = [row for row in s20_expression(mouth)
                  if row["name"] not in {"S20 buyer near brow", "S20 buyer far brow", "S20 buyer near weighted lid",
                                         "S20 buyer far weighted lid", "S20 buyer glasses near rim", "S20 buyer glasses far rim",
                                         "S20 buyer glasses bridge and temple", "S20 buyer nose"}]
    rows += similarity_rows(mouth_rows, data["mouth_transform"], prefix)
    return rows
