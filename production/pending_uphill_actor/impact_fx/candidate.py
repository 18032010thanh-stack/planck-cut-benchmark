"""Four unrendered native2D impact exposures, using the existing ink recorder.

Pass the current `ink` module while stage.meshink.Cel owns ink.paint. Coordinates
are the existing 540x960 full-frame drawing space: top-left origin, +Y down.
Paths were authored from visible source shapes; no source pixels or image data.
This module creates no scene, camera, object, material, timeline or renderer.

Fills already express the observed POST-impact polarity. Composite these cels
after the background's monochrome/inversion treatment, before final text; do
not invert their colors a second time. The later caller owns placement/layers.
"""

STATUS = 'CANDIDATE_UNRENDERED'
SOURCE_REF = 'sediment://file_00000000d7ec82128de107385f917a98'
DRAWING_SIZE = (540, 960)

# Independent observed exposures, with no interpolation or looping cycle.
# Each tuple is (part, opaque fill, authored path). No strokes or soft masks.
EXPOSURES = {
    394: (
        ('light_burst', 'ffffff',
         'M343 687 Q366 680 368 657 Q369 646 381 644 '
         'Q358 633 346 607 Q366 605 379 619 '
         'Q375 588 394 569 Q394 590 408 604 '
         'Q420 582 415 565 Q438 578 440 601 '
         'Q470 604 487 635 Q497 618 487 592 '
         'Q515 608 519 640 L536 625 Q528 651 509 665 '
         'Q512 684 500 699 L481 679 Q463 698 441 694 '
         'Q412 694 395 684 Q372 681 359 688 Z'),
    ),
    395: (
        ('dark_burst', '000000',
         'M315 581 Q339 581 351 563 L384 503 '
         'Q375 540 398 582 Q409 563 405 541 '
         'Q430 541 449 565 Q472 538 517 519 '
         'Q491 551 498 569 L540 551 L529 595 L540 598 '
         'L540 657 Q520 676 509 708 Q473 714 448 699 '
         'L417 706 L400 694 Q382 700 369 731 L321 717 '
         'Q346 697 357 669 Q323 662 306 641 '
         'Q335 653 349 644 Q329 617 315 581 Z'),
    ),
    396: (
        ('dark_burst_expanded', '000000',
         'M287 696 Q315 689 326 663 Q321 633 338 612 '
         'Q318 610 313 603 Q331 593 339 571 '
         'Q320 561 300 546 Q310 538 323 538 '
         'Q304 516 287 519 Q303 493 341 496 '
         'Q367 487 388 499 L437 460 L419 505 '
         'Q458 512 492 506 L514 520 L486 530 '
         'Q503 554 514 564 L535 558 L540 541 L540 626 '
         'Q523 657 490 700 L485 725 L447 714 L420 707 '
         'L389 701 L371 721 L339 715 Q317 701 287 696 Z'),
        ('visible_light_notch', 'ffffff',
         'M298 521 Q308 511 324 522 L345 541 '
         'Q330 535 320 543 L307 538 L314 530 Z'),
    ),
    397: (
        ('dark_departure_wedge', '000000',
         'M177 376 L283 633 L521 583 Z'),
        ('light_departure_wedge', 'ffffff',
         'M263 381 L540 454 L540 581 Z'),
        ('small_dark_notch', '000000',
         'M300 417 L329 438 L300 436 Z'),
    ),
}


def draw_impact_fx(ink, frame):
    """Record exactly one supported exposure into the caller's native cel.

    Use a separate cel with shadow=False when the caller finishes it. No pose,
    actor, physical exhaust, camera or environment geometry is changed here.
    Return the authored part names; unsupported exposures fail explicitly.
    """
    if type(frame) is not int or frame not in EXPOSURES:
        raise ValueError('Impact FX has only the observed F394-F397 exposures')
    for _part, fill, path in EXPOSURES[frame]:
        ink.p(path, fill)
    return tuple(part for part, _fill, _path in EXPOSURES[frame])
