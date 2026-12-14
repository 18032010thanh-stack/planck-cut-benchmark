"""Source S05 component corrections and first-frame lower-body replacement.

Upper body/head reuse the retained rear view. F95 lower-limb silhouette is
separate from96--107. Explicit shoe outer/inner contours describe the
observed sole shape; no unseen support or AI image is introduced.
"""
from __future__ import annotations
from .artwork_r01 import shape,stroke
from .owner_walk_photo_r03 import rear_photo102


def head102():
    return [r for r in rear_photo102() if r['group']=='head']


def torso102():
    rows=[dict(r) for r in rear_photo102() if r['group'] in ('body','neck','collar')]
    changed={
      'S05 continuous rear torso and bent camera sleeve':'M -25 431 L 13 428 C 36 433 57 443 69 453 L 72 474 L 87 495 L 94 479 C 97 468 106 466 113 471 C 119 475 118 482 115 494 L 111 517 C 107 533 99 537 87 533 L 67 525 L 60 519 L 47 542 L 48 567 L 53 584 L 9 596 L -23 604 Z',
      'S05 lifted sleeve outer light plane':'M 101 471 C 106 469 113 473 112 481 L 108 502 L 103 520 C 101 526 96 530 92 530 L 87 526 L 97 497 Z',
    }
    return [dict(r,path=changed[r['name']]) if r['name'] in changed else r for r in rows]


def legs102():
    s=shape
    return [
      s('S05 late cropped far shoe behind trouser hem','M -22 686 L 1 685 L 16 684 L 17 691 L 3 702 L -21 705 Z','shoe',.5,'far_foot',3.),
      s('S05 late cropped far trouser leg','M -24 601 L 24 604 L 24 627 L 28 674 C 25 685 10 695 -5 702 L -23 703 Z','grey',1,'far_leg',4.2),
      s('S05 late visible near shoe outer silhouette','M 43 668 L 98 641 C 108 642 117 650 120 658 L 119 674 C 111 688 91 697 68 701 L 54 702 C 46 702 43 695 42 685 Z','ink',2,'near_foot'),
      s('S05 late near shoe light inset','M 48 674 C 67 675 97 658 110 650 L 114 657 L 112 673 C 103 684 80 693 57 694 L 51 691 Z','shoe',3,'near_foot'),
      s('S05 late source bent thigh and shin','M -24 595 L 22 588 L 50 567 C 70 559 100 565 114 575 L 113 596 L 108 624 L 105 629 L 107 633 L 105 650 C 102 665 80 676 55 678 C 46 678 41 672 41 663 L 41 653 L 57 635 L 64 615 C 45 625 29 629 15 625 L -24 625 Z','grey_lit',5,'near_leg',4.),
      stroke('S05 late observed inner thigh crease','M 6 625 C 27 628 46 621 64 612 L 84 593 L 106 578',6,'near_leg',2.5),
      stroke('S05 late far trouser small crease','M 7 658 L 13 666 L 18 670 L 11 667',6,'far_leg',1.2),
    ]


def legs95():
    s=shape
    return [
      s('S05 first cropped far trouser leg','M -24 581 L 25 598 L 27 624 L 32 657 C 28 671 12 682 -5 691 L -24 693 Z','grey',1,'far_leg',4.),
      s('S05 first near shoe outer silhouette','M 47 661 L 104 637 C 112 641 119 646 123 653 L 122 670 C 114 683 88 692 65 694 L 54 693 C 48 692 46 683 46 673 Z','ink',2,'near_foot'),
      s('S05 first near shoe light inset','M 51 668 C 74 672 104 653 113 647 L 117 654 L 115 669 C 107 678 84 686 66 687 L 56 686 Z','shoe',3,'near_foot'),
      s('S05 first lower crouch bent thigh and shin','M -24 578 L 22 575 L 56 557 C 75 552 103 560 117 568 L 116 591 L 109 622 L 107 626 L 109 629 L 106 646 C 103 659 83 670 64 673 C 51 675 44 670 43 663 L 43 645 L 58 629 L 67 604 C 44 612 25 611 16 607 L -24 606 Z','grey_lit',5,'near_leg',4.),
      stroke('S05 first observed shallow thigh crease','M 16 606 C 36 611 55 605 67 600 L 91 583 L 108 576',6,'near_leg',2.6),
      stroke('S05 first far trouser small crease','M 16 638 L 21 643 L 25 646 L 20 644',6,'far_leg',1.2),
    ]


def thumb(frame):
    s=shape
    if frame==95:
      path='M 99 458.3 C 100 458.1 102 459.5 104 460.5 L 101.3 464.8 C 99.8 464.2 97.6 463.1 96.7 461.8 Z'
    else:
      path='M 96.2 467.7 C 97.4 467.6 99.6 469.1 101 470.1 L 98 474 C 96.2 473.5 94.4 472.4 93.1 471 Z'
    return [s('S05 source small near-edge thumb pad',path,'skin',36,'phone_fingers_near',1.25)]
