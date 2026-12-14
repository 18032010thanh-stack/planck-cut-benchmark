"""S23 source-visible rear cabin fragments; not a native quality pass.

The rear cap has three genuinely different projected silhouettes. Later
small fragments reuse the suitable view with measured crown/width placement.
The complete head continuation sits behind the real roof/window geometry;
there is no screen-space roof mask and no invented visible eye or wheel hand.
"""
from __future__ import annotations

from .artwork_r01 import shape, stroke
from .buyer_pose_variants_r03 import similarity_rows


def line(name, path, color, layer, group="head", width=.6):
    row = stroke(name, path, layer, group, width)
    row["color"] = color
    return row


def head_500():
    s = shape
    return [
        s("S23 F500 rear skull continuation", "M 294 582 L 333 586 L 344 600 L 340 614 L 327 621 L 312 618 L 301 611 L 294 603 Z", "buyer_skin", 22, "head", 1.1),
        s("S23 F500 near ear", "M 294 591 C 287 590 289 602 294 606 L 299 608 L 299 601 Z", "buyer_skin", 23, "head", .7),
        s("S23 F500 cap rear dome", "M 290 587 L 290 574 C 290 559 302 548 318 548 C 335 548 346 559 348 575 L 348 594 L 342 606 L 333 612 L 309 612 L 297 603 Z", "cap", 25, "head", 1.25),
        s("S23 F500 rear cap panel", "M 317 550 C 332 550 343 560 345 576 L 345 594 L 322 595 L 318 577 Z", "cap_shade", 26, "head"),
        s("S23 F500 back facing visor", "M 294 588 C 308 592 330 594 346 589 L 344 605 C 334 617 312 620 300 610 Z", "cap_shade", 28, "head", .7),
        line("S23 F500 radial cap seams", "M 317 550 L 318 588 M 315 551 C 302 561 297 575 296 586 M 321 551 C 336 558 341 574 342 588", "cap_stitch", 30, "head", .45),
        line("S23 F500 visor seams", "M 298 598 C 313 605 330 608 341 601 M 300 603 C 313 610 328 612 339 606", "cap_stitch", 30, "head", .35),
    ]


def body_500():
    s = shape
    return [
        s("S23 F500 seated shirt fragment", "M 302 621 L 321 624 L 344 611 L 346 638 L 326 670 L 303 661 L 288 643 L 291 627 Z", "buyer_shirt", 6, "body", 1.4),
        s("S23 F500 rear neck", "M 308 614 L 334 616 L 334 624 L 320 630 L 308 624 Z", "buyer_skin", 9, "neck", .7),
        s("S23 F500 visible leaning forearm", "M 289 635 L 295 648 L 279 655 L 265 659 C 258 661 254 655 259 649 L 272 642 Z", "buyer_skin", 12, "lean_forearm", 1.05),
    ]


def head_503():
    s = shape
    return [
        s("S23 F503 rear skull continuation", "M 230 557 L 263 559 L 270 574 L 263 586 L 252 593 L 238 587 L 230 578 Z", "buyer_skin", 22, "head", .9),
        s("S23 F503 ear at rear edge", "M 228 563 C 221 562 224 573 229 577 L 232 576 L 232 568 Z", "buyer_skin", 23, "head", .6),
        s("S23 F503 narrower rear dome", "M 225 561 L 225 547 C 227 535 236 527.5 250 527.5 C 264 528 273 538 275 550 L 275 565 L 269 578 L 261 585 L 241 585 L 230 576 Z", "cap", 25, "head", 1.1),
        s("S23 F503 rear panel", "M 249 529 C 263 530 271 539 272 552 L 272 567 L 252 567 Z", "cap_shade", 26, "head"),
        s("S23 F503 longer rear visor", "M 229 562 L 272 565 L 268 581 C 260 591 245 593 234 583 Z", "cap_shade", 28, "head", .65),
        line("S23 F503 radial seams", "M 249 529 L 249 563 M 247 530 C 237 538 231 551 231 561 M 252 529 C 264 538 267 550 269 563", "cap_stitch", 30, "head", .4),
        line("S23 F503 visor seams", "M 233 573 C 245 578 258 579 267 574 M 236 579 C 246 584 256 584 265 579", "cap_stitch", 30, "head", .3),
    ]


def body_503():
    s = shape
    return [
        s("S23 F503 shirt visible behind door", "M 239 591 L 260 589 L 268 583 L 270 609 L 249 638 L 232 627 L 226 609 Z", "buyer_shirt", 6, "body", 1.1),
        s("S23 F503 rear neck", "M 239 583 L 260 585 L 259 593 L 249 599 L 239 593 Z", "buyer_skin", 9, "neck", .6),
        s("S23 F503 forearm over aperture", "M 223 604 L 230 616 L 217 621 L 209 624 C 203 625 200 620 204 615 L 215 608 Z", "buyer_skin", 12, "lean_forearm", .85),
    ]


def head_506():
    s = shape
    return [
        s("S23 F506 narrow rear skull continuation", "M 184 538 L 211 541 L 215 554 L 205 568 L 193 570 L 184 561 Z", "buyer_skin", 22, "head", .75),
        s("S23 F506 cap dome", "M 178 540 L 180 526 C 183 516 190 511 198 511 C 210 511 219 518 220 530 L 217 544 L 210 556 L 204 562 L 188 561 L 181 553 Z", "cap", 25, "head", .9),
        s("S23 F506 rear panel", "M 198 513 C 210 514 216 520 217 531 L 212 546 L 198 547 Z", "cap_shade", 26, "head"),
        s("S23 F506 long rear visor", "M 182 540 L 214 545 L 207 562 C 201 570 192 572 183 564 Z", "cap_shade", 28, "head", .55),
        line("S23 F506 panel seams", "M 198 513 L 197 540 M 195 514 C 186 522 183 532 183 539 M 201 514 C 211 521 214 530 212 542", "cap_stitch", 30, "head", .3),
        line("S23 F506 visor seams", "M 185 550 C 193 556 201 557 208 552 M 185 556 C 192 561 199 562 205 558", "cap_stitch", 30, "head", .25),
    ]


def body_506():
    s = shape
    return [
        s("S23 F506 torso partly inside rear glass", "M 185 568 L 204 565 L 213 574 L 211 594 L 198 610 L 182 601 L 176 586 Z", "buyer_shirt", 6, "body", .85),
        s("S23 F506 neck continuation", "M 190 562 L 206 563 L 205 572 L 196 577 L 188 572 Z", "buyer_skin", 9, "neck", .5),
        s("S23 F506 forearm fragment", "M 180 582 L 185 590 L 177 596 L 172 598 C 168 599 166 595 169 592 Z", "buyer_skin", 12, "lean_forearm", .6),
    ]


def head_513():
    return similarity_rows(head_506(), {"scale": .65, "rotation_degrees": 0.,
                           "translation_canvas": [73., -40.], "pivot_canvas": [198., 511.]}, "F513 ")


def body_513():
    # Only the shirt/neck islands visible through the actual rear glazing.
    # No contour is used as a replacement roof or window occlusion mask.
    s = shape
    return [
        s("S23 F513 rear shirt through glazing", "M 258 495 L 276 494 L 285 502 L 286 527 L 276 537 L 259 532 L 251 511 Z", "buyer_shirt", 6, "body", .55),
        s("S23 F513 rear neck in glazing", "M 260 497 L 277 496 L 277 504 L 268 508 L 260 504 Z", "buyer_skin", 9, "neck", .35),
    ]


def head_520():
    return similarity_rows(head_506(), {"scale": .425, "rotation_degrees": 0.,
                           "translation_canvas": [221., -54.], "pivot_canvas": [198., 511.]}, "F520 ")


def body_520():
    s = shape
    return [
        s("S23 F520 shirt in left aperture", "M 411 479 L 425 476 L 430 482 L 428 495 L 416 499 L 409 492 Z", "buyer_shirt", 6, "body", .45),
        s("S23 F520 neck glimpse", "M 412 478 L 423 477 L 423 482 L 417 485 L 412 482 Z", "buyer_skin", 9, "neck", .25),
        s("S23 F520 leaning arm glimpse", "M 410 486 L 414 491 L 406 495 L 402 493 L 403 490 Z", "buyer_skin", 12, "lean_forearm", .3),
    ]


def head_526():
    s = shape
    return [
        s("S23 F526 rear left skull", "M 353 465 L 365 466 L 367 474 L 363 481 L 356 482 L 351 478 L 350 471 Z", "buyer_skin", 22, "head", .35),
        s("S23 F526 near rear ear", "M 351 469 L 349 470 L 350 475 L 353 477 L 354 474 Z", "buyer_skin", 23, "head", .25),
        s("S23 F526 rear side cap", "M 352 467 L 352 462 C 353 458 357 457 361 457 C 365 457 369 460 369 464 L 369 471 L 366 476 L 357 476 L 353 473 Z", "cap", 25, "head", .45),
        s("S23 F526 rear visor", "M 354 469 L 367 470 L 366 477 C 362 480 357 479 354 476 Z", "cap_shade", 28, "head", .25),
        line("S23 F526 cap seam", "M 360 458 L 360 469", "cap_stitch", 30, "head", .18),
    ]


def body_526():
    s = shape
    return [
        s("S23 F526 torso side glimpse", "M 355 481 L 366 478 L 370 482 L 367 493 L 357 494 L 350 488 Z", "buyer_shirt", 6, "body", .4),
        s("S23 F526 neck glimpse", "M 355 478 L 365 478 L 364 483 L 359 485 L 354 482 Z", "buyer_skin", 9, "neck", .22),
        s("S23 F526 leaning arm", "M 352 484 L 356 489 L 347 494 L 343 492 L 344 489 Z", "buyer_skin", 12, "lean_forearm", .3),
    ]


CANONICAL = {
    500: {"frames": [500, 502], "head": head_500, "body": body_500, "crown": [318, 548], "width": 57., "head_pivot": [320, 616], "body_pivot": [316, 649], "contact": [268, 656]},
    503: {"frames": [503, 505], "head": head_503, "body": body_503, "crown": [250, 527.5], "width": 50., "head_pivot": [250, 587], "body_pivot": [248, 617], "contact": [211, 623]},
    506: {"frames": [506, 509], "head": head_506, "body": body_506, "crown": [198, 511], "width": 40., "head_pivot": [198, 566], "body_pivot": [196, 594], "contact": [173, 597]},
    513: {"frames": [510, 517], "head": head_513, "body": body_513, "crown": [271, 471], "width": 26., "head_pivot": [271, 507], "body_pivot": [269, 518], "contact": None},
    520: {"frames": [518, 522], "head": head_520, "body": body_520, "crown": [419, 457], "width": 17., "head_pivot": [419, 480], "body_pivot": [419, 489], "contact": None},
    526: {"frames": [523, 533], "head": head_526, "body": body_526, "crown": [360, 457], "width": 17., "head_pivot": [360, 479], "body_pivot": [360, 488], "contact": None},
}
