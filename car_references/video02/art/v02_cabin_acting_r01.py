"""Intent-authored cabin actions for the eleven V02 cabin-acting shots.

Shared identities are the original S05 driver and S07 passenger vector masters.
New camera-specific arms, rear hair, grips, tumble legs and acting are independent
editable cubic paths. Sparse source-observed exposures cover all279 frames once.
The source movie is never loaded by this module. Cars, seats, phone and cup are
separate licensed native geometry; paths contain no background or prop pictures.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import json
import math
import re

from .artwork_r01 import shape, stroke
from . import v02_driver_phone_cup_r01 as driver
from . import v02_passenger_strap_r01 as passenger

SOURCE_SHA256 = driver.SOURCE_SHA256
REVISION = 'V02_CABIN_ACTING_R01_AUTHORED_NATIVE_REVIEW_PENDING'
CANVAS = (540, 960)
TRACKS = Path(__file__).with_name('V02_CABIN_ACTING_EXPOSURES_R01.json')
PAIR = re.compile(r'(-?(?:\d+(?:\.\d*)?|\.\d+))\s+(-?(?:\d+(?:\.\d*)?|\.\d+))')
DP = dict(driver.PALETTE, tongue='F3AAA7', mouth='482821', grey='64615D')
PP = dict(passenger.PALETTE)


def placed(rows, scale=1., angle=0., source=(0., 0.), target=(0., 0.), mirror=False):
    """One declared rigid canvas placement; never warp individual silhouette parts."""
    a = math.radians(angle); c, s = math.cos(a), math.sin(a)
    def convert(match):
        x, y = float(match[1])-source[0], float(match[2])-source[1]
        if mirror: x = -x
        return f'{target[0]+scale*(c*x-s*y):.6f} {target[1]+scale*(s*x+c*y):.6f}'
    out = []
    for row in rows:
        q = dict(row, path=PAIR.sub(convert, row['path']), outline_width=row['outline_width']*scale)
        if 'native_gradient_source_y' in row:
            gx,gy,g0=row['native_gradient_source_y']
            # Inverse of this exact uniform placement, applied to the gradient
            # coordinate as well as the editable paths; never bake a hair image.
            sign=-1. if mirror else 1.
            ax=(gx*sign*c-gy*s)/scale;by=(gx*sign*s+gy*c)/scale
            q['native_gradient_source_y']=[ax,by,g0+gx*source[0]+gy*source[1]-ax*target[0]-by*target[1]]
        out.append(q)
    return out


def renamed(rows, prefix, group=None):
    return [dict(row, name=prefix+' '+row['name'], **({'group':group} if group else {})) for row in rows]


def _driver_head(mouth='quiet', eyes='open', wind=None):
    rows = [deepcopy(r) for r in driver.driver_phone_cup_f126() if r['group'] in ('head', 'face')]
    rows = [r for r in rows if 'quiet closed smile' not in r['name']]
    if eyes != 'open':
        excluded = ('white eye', 'iris', 'glint', 'upper lash', 'eye lower', 'brow glimpse')
        rows = [r for r in rows if not any(x in r['name'] for x in excluded)]
        rows += [stroke('Driver closed relaxed left eyelid', 'M 266 451 Q 285 464 304 449', 27, 'face', 3.1),
                 stroke('Driver closed relaxed right eyelid', 'M 348 449 Q 368 462 389 447', 27, 'face', 3.1)]
    if mouth == 'quiet':
        rows += [stroke('Driver quiet smile', 'M 313 500 Q 325 508 339 498', 28, 'face', .8)]
    elif mouth == 'question':
        rows += [shape('Driver questioning speech mouth', 'M 311 496 Q 328 491 341 500 L 337 513 Q 326 525 314 512 Z', 'mouth', 28, 'face', .8),
                 shape('Driver speech tongue', 'M 318 509 Q 328 504 337 512 L 330 519 Q 322 520 318 509 Z', 'tongue', 28.2, 'face')]
    elif mouth == 'small':
        rows += [shape('Driver small speech mouth', 'M 310 499 Q 325 505 340 497 Q 339 511 329 514 Q 317 513 310 499 Z', 'mouth', 28, 'face', .7),
                 shape('Driver small speech tongue', 'M 317 508 Q 326 506 334 510 Q 326 515 317 508 Z', 'tongue', 28.2, 'face')]
    elif mouth == 'open':
        rows += [shape('Driver happy open speech mouth', 'M 309 493 Q 325 503 344 493 Q 344 515 331 523 Q 315 522 309 493 Z', 'mouth', 28, 'face', .8),
                 shape('Driver happy speech upper teeth', 'M 312 495 Q 327 503 341 495 L 339 501 Q 326 508 314 501 Z', 'eye_white', 28.1, 'face'),
                 shape('Driver happy speech tongue', 'M 316 511 Q 329 505 339 513 Q 331 526 322 519 Z', 'tongue', 28.2, 'face')]
    else:
        raise ValueError('Unknown observed driver mouth')
    if wind is not None:
        rows = [r for r in rows if 'rear tied hair upper silhouette' not in r['name']]
        # Three designed wind silhouettes, held rather than random per-frame noise.
        tip = {'high':(400, 162), 'back':(442, 218), 'low':(448, 270), 'rest':(352, 239)}[wind]
        tx, ty = tip
        rows += [shape('Driver wind ponytail silhouette', f'M 267 316 Q 246 270 274 242 Q 302 220 351 220 L {tx-30} {ty-15} L {tx-22} {ty+24} Q {tx+23} {ty+4} {tx+26} {ty+27} Q {tx+27} 270 382 317 L 338 338 Z', 'hair', 8, 'head', 1.2),
                 shape('Driver wind ponytail deep plane', f'M 316 241 Q 324 267 348 281 Q {tx+15} {ty+55} {tx+24} {ty+31} Q 412 293 373 324 L 337 331 Z', 'hair_dark', 8.1, 'head'),
                 shape('Driver wind ponytail light edge', f'M 287 252 Q 332 261 {tx-12} {ty+22} Q {tx-2} {ty+58} 338 279 Q 309 276 287 252 Z', 'hair_highlight', 8.2, 'head')]
    for row in rows:
        if row['color'] in driver.DISPLAY_GRADIENTS:row['native_gradient_source_y']=[0.,1.,0.]
    return rows


def _driver_body_front():
    rows = [r for r in driver.driver_phone_cup_f126() if r['group'] in ('body','neck','collar','legs')]
    return placed(rows, source=(329, 768), target=(270, 768))


def _front_driver(frame, exposure):
    is_tumble = exposure['shot'] == 'V02_S10'
    closed = exposure.get('eyes') == 'closed'
    mouth = exposure.get('mouth', 'quiet')
    head_target = (120, 536) if is_tumble else (268, 533)
    head_scale = 1.18 if is_tumble else 1.17
    rows = placed(_driver_head(mouth, 'closed' if closed else 'open'), head_scale,
                  -7 if is_tumble else 0, (322, 533), head_target)
    body = _driver_body_front()
    if is_tumble:
        body = placed(body, 1., 0, (270, 768), (137, 785))
        rows += body + [
            shape('Tumble shot driver cup forearm', 'M 35 638 L 67 638 Q 71 674 94 692 L 122 710 Q 127 724 118 738 Q 109 749 94 740 L 55 712 Q 39 695 29 669 Z', 'skin', 35, 'cup_arm', 1.0),
            shape('Tumble shot driver phone forearm', 'M 220 652 L 245 652 Q 256 685 272 699 L 299 674 L 318 616 L 336 612 Q 336 677 321 710 Q 300 749 275 747 Q 245 744 228 711 Z', 'skin', 35, 'phone_arm', 1.0),
            shape('Tumble phone palm', 'M 298 612 Q 303 594 316 582 L 331 580 L 336 592 L 327 609 L 343 595 Q 351 594 351 602 L 338 623 L 333 647 Q 318 660 307 647 Z', 'skin', 40, 'phone_hand', 1.0),
            stroke('Tumble phone index fold', 'M 312 614 L 328 600', 41, 'phone_hand', .7),
        ]
        cup = {'center':[96,651], 'height_px':185, 'roll_deg':-8, 'tilt_deg':16}
        phone = {'quad':[[267,455],[358,471],[322,625],[228,608]], 'screen_visible':False}
        cup_grip = (53, 638)
    else:
        rows += body + [
            shape('Front relaxed cup arm', 'M 144 686 L 174 695 Q 165 751 146 790 L 122 822 L 91 811 Q 120 758 128 718 Z', 'skin', 35, 'cup_arm', 1.0),
            shape('Front driver phone upper arm', 'M 377 687 L 402 680 L 421 727 L 403 753 L 379 735 Z', 'skin', 35, 'phone_arm', 1.0),
        ]
        if closed:
            rows += [shape('Front extended phone forearm', 'M 394 730 Q 413 721 430 738 L 491 776 L 518 786 L 508 820 Q 487 823 468 811 L 407 779 Q 391 769 388 753 Z', 'skin', 36, 'phone_arm', 1.),
                     shape('Front low phone palm', 'M 443 805 Q 451 795 456 807 L 469 824 L 478 821 L 465 804 Q 466 793 475 798 L 496 819 L 505 815 L 490 800 Q 490 789 499 793 L 521 812 L 533 805 L 549 817 L 531 842 Q 512 858 490 855 Q 462 847 443 825 Z', 'skin', 40, 'phone_hand', 1.)]
            phone = {'quad':[[475,782],[560,749],[538,794],[433,834]], 'screen_visible':True}
        else:
            rows += [shape('Front upturned phone forearm', 'M 395 724 L 415 714 Q 441 738 462 736 L 480 724 L 495 744 Q 479 774 455 777 Q 418 779 395 755 Z', 'skin', 36, 'phone_arm', 1.),
                     shape('Front upturned phone palm', 'M 362 735 Q 369 731 374 744 L 384 750 L 383 730 Q 390 721 398 734 L 409 750 L 420 747 L 414 726 Q 420 716 428 729 L 439 746 L 457 730 L 474 722 L 487 735 Q 478 758 453 773 Q 427 786 403 778 Q 377 768 362 747 Z', 'skin', 40, 'phone_hand', 1.)]
            phone = {'quad':[[416,650],[496,674],[451,740],[369,713]], 'screen_visible':False}
        cup = {'center':[52,852], 'height_px':194, 'roll_deg':19, 'tilt_deg':34}
        cup_grip = (14, 889)
    rows += _cup_grip(*cup_grip)
    return _actor('driver_anime', rows, DP, exposure, 'V02 driver Recaro seat',
                  [(140,680),(270,755),(300,840)] if not is_tumble else [(100,640),(140,740)],
                  props={'phone':phone,'cup':cup}, contacts={'phone_hand':{'object':'V02 driver licensed phone','search_canvas':phone['quad']},
                  'cup_hand':{'object':'V02 driver licensed cup','search_canvas':[[cup_grip[0]+10,cup_grip[1]]]}},
                  extent='visible head, torso, arms and cropped lap; hidden anatomy not reconstructed')


def _cup_grip(x, y):
    rows = [shape('Cup curved gripping palm', 'M 0 -27 Q 15 -35 25 -24 L 30 24 L 19 35 L 2 22 L -5 1 Z', 'skin', 40, 'cup_hand', 1.),
            shape('Cup index around rim-side wall', 'M -1 -25 Q 14 -32 27 -24 Q 33 -17 26 -14 L 9 -17 L 1 -11 Z', 'skin', 41, 'cup_hand', 1.),
            stroke('Cup middle finger separation', 'M 1 -1 Q 14 -5 28 1', 42, 'cup_hand', .8),
            stroke('Cup ring finger separation', 'M 3 12 Q 14 9 27 15', 42, 'cup_hand', .8)]
    return placed(rows, target=(x,y))


def _seat_grip(x, y, angle=0., scale=1., group='seat_hand'):
    rows = [shape('Seat grip palm behind fingers', 'M -26 35 L -26 6 Q -22 -10 -7 -18 L 13 -18 L 27 -8 L 22 9 L 6 37 Z', 'hand', 39, group, 3.5)]
    for i in range(4):
        yy = -22+i*17
        rows.append(shape(f'Seat curled finger {i+1}', f'M -15 {yy} Q 2 {yy-7} 17 {yy-3} L 29 {yy+8} L 20 {yy+19} L 5 {yy+11} L -13 {yy+13} Z', 'hand', 40+i*.1, group, 3.3))
    return placed(rows, scale, angle, (0,0), (x,y))


def _passenger_head(mouth='quiet', eyes='worried', clenched_turn=False):
    if not clenched_turn:
        return passenger._head_front(mouth, eyes, settled=True)
    rows = passenger._head_angle('clenched')
    rows = [r for r in rows if 'weighted eye' not in r['name'] or 'brow' in r['name']]
    rows += [stroke('Turned squeezed left eye', 'M 233 373 Q 259 362 285 383', 29, 'face', 7.),
             stroke('Turned squeezed right eye', 'M 337 375 L 367 365', 29, 'face', 7.)]
    return rows


def _passenger_brace(exposure):
    shot = exposure['shot']
    both = shot == 'V02_S32'
    mouth = exposure.get('mouth', 'clenched')
    head = _passenger_head(mouth, exposure.get('eyes', 'worried'), exposure.get('turned', False))
    if both:
        rows = placed(head, .91, 0, (282,503), (207,606))
        rows += [shape('Rear brace grey lap', 'M 73 860 Q 144 836 210 879 Q 279 832 363 866 L 407 1010 L 32 1010 Z', 'grey', 1, 'legs', 7),
                 shape('Rear brace broad hoodie torso', 'M 117 591 L 155 578 L 230 608 L 305 574 L 346 610 L 330 844 L 260 847 L 209 880 L 134 850 Z', 'red', 5, 'body', 6),
                 shape('Rear brace hoodie warm plane', 'M 126 605 L 190 648 L 189 830 L 209 875 L 136 848 Z', 'red_lit', 6, 'body'),
                 shape('Rear brace folded hood', 'M 116 566 L 143 555 L 185 600 L 220 615 L 288 552 L 310 514 L 320 545 L 318 581 Q 303 623 267 650 L 215 669 L 160 639 Z', 'red', 12, 'collar', 5),
                 shape('Rear brace left sleeve', 'M 130 610 L 86 610 L 28 522 L 13 467 L 34 457 L 62 512 L 147 565 Z', 'red', 7, 'left_arm', 6),
                 shape('Rear brace right sleeve', 'M 309 588 Q 347 582 373 606 L 407 615 L 409 654 Q 377 706 340 713 L 327 677 Z', 'red', 7, 'right_arm', 6)]
        rows += _seat_grip(9,459,-24,.85,'left_hand')+_seat_grip(405,590,34,1.0,'right_hand')
        props = {'cup':{'center':[215,1010], 'height_px':190, 'roll_deg':0, 'tilt_deg':40}}
        contacts = {'left_hand':{'object':'V02 driver Recaro seat','search_canvas':[[18,467],[25,491]]},
                    'right_hand':{'object':'V02 passenger Recaro seat','search_canvas':[[411,587],[398,610]]}}
        support = [(210,880),(270,900),(150,870)]
    else:
        rows = placed(head,.89,0,(282,503),(250,495))
        rows += [shape('Warning passenger cropped hoodie', 'M 179 482 L 238 492 L 321 463 L 365 503 L 354 651 L 340 774 L 298 787 L 211 665 L 168 555 Z', 'red',5,'body',6),
                 shape('Warning passenger hoodie shadow', 'M 183 533 L 215 586 L 267 715 L 302 777 L 323 769 L 270 654 L 244 547 Z','red_shade',6,'body'),
                 shape('Warning folded hood', 'M 188 461 L 216 454 L 244 486 L 270 497 L 322 455 L 335 421 L 353 419 L 358 474 Q 337 518 292 549 L 235 539 L 197 515 Z','red',12,'collar',5),
                 shape('Warning near bent sleeve', 'M 186 524 Q 162 538 168 573 L 184 638 Q 194 686 217 696 Q 240 705 262 678 L 273 618 L 244 594 L 227 633 L 211 582 Z','red',38,'near_arm',6),
                 shape('Warning near sleeve shade', 'M 179 548 Q 170 572 190 633 L 207 676 L 221 686 L 214 696 Q 195 690 183 654 L 168 582 Z','red_shade',38.1,'near_arm'),
                 shape('Warning far arm above seatback', 'M 333 484 L 366 462 L 407 390 L 425 380 L 443 402 L 400 484 L 350 518 Z','red',7,'far_arm',6)]
        rows += _seat_grip(250,579,-17,1.0,'near_hand')+_seat_grip(425,368,23,.78,'far_hand')
        props = {}
        contacts = {'near_hand':{'object':'V02 passenger Recaro seat','search_canvas':[[270,570],[258,592]]},
                    'far_hand':{'object':'V02 passenger Recaro seat','search_canvas':[[430,357],[421,382]]}}
        support = [(270,730),(300,780)]
    return _actor('passenger_red_hoodie',rows,PP,exposure,'V02 authored rear bench',support,
                  props=props,contacts=contacts,extent='rear passenger visible torso, head, seat grips and cropped lap')


def _rear_driver(exposure):
    lowered = exposure.get('phone') == 'lowered'
    rows = [
        shape('Over shoulder burgundy pleated lap', 'M 285 620 L 392 647 L 491 761 L 513 976 L 296 978 L 225 887 L 163 718 L 198 654 Z','pants',1,'legs',1.1),
        shape('Over shoulder lap shadow', 'M 225 690 L 278 699 L 331 808 L 360 978 L 307 978 L 259 850 Z','pants_shade',1.1,'legs'),
        stroke('Over shoulder pleat folds', 'M 218 660 L 289 819 M 251 663 L 319 812 M 285 680 L 351 824 M 324 695 L 379 837',2,'legs',1),
        shape('Over shoulder extended near trouser leg', 'M 189 654 L 208 692 L 126 701 L 38 695 L -32 681 L -18 644 L 80 647 Z','grey',2,'legs',1),
        shape('Over shoulder white shirt back', 'M 407 548 L 478 560 L 566 672 L 585 938 L 470 972 L 421 873 L 357 769 L 345 665 L 369 598 Z','shirt',5,'body',1.2),
        shape('Over shoulder sleeve shade', 'M 372 617 Q 413 628 427 683 L 437 757 L 409 775 L 371 713 L 345 661 Z','shirt_shade',6,'body'),
        shape('Over shoulder black sleeve hem', 'M 357 691 L 410 733 L 422 756 L 407 774 L 358 725 Z','shirt_trim',7,'body',.8),
        shape('Over shoulder cup arm', 'M 425 647 L 412 668 Q 380 645 347 629 L 318 606 L 322 580 L 344 581 L 363 614 Z','skin',8,'cup_arm',1),
        shape('Over shoulder neck', 'M 457 530 L 494 551 L 508 584 L 483 610 L 450 582 Z','skin',10,'neck',1),
        shape('Over shoulder rear hair silhouette', 'M 340 385 Q 321 336 355 298 Q 392 264 455 284 L 492 272 L 488 290 Q 545 292 565 349 L 585 451 L 563 478 L 580 494 L 558 496 L 565 544 L 543 526 L 535 582 L 513 557 L 503 619 L 486 603 L 469 647 L 449 621 L 440 641 L 427 615 L 409 626 L 401 600 L 375 612 L 379 578 L 355 586 L 365 559 L 345 561 L 357 527 L 341 504 L 347 481 L 329 465 Z','hair',20,'head',1.2),
        shape('Over shoulder rear hair shaded plane', 'M 345 407 Q 345 463 369 489 L 386 525 L 382 577 L 365 581 L 376 559 L 351 560 L 365 523 L 348 498 Z','hair_shadow',21,'head'),
        shape('Over shoulder rear hair lower shadow', 'M 410 497 Q 452 527 520 494 L 551 466 L 540 519 L 531 550 L 518 538 L 506 603 L 489 585 L 470 632 L 450 607 L 439 626 L 429 603 L 411 613 L 407 584 L 392 590 Z','hair_dark',21.1,'head'),
        shape('Over shoulder rear angular hair highlight', 'M 348 362 L 367 350 L 363 362 L 412 366 L 447 359 L 443 371 L 490 354 L 506 345 L 498 364 L 455 381 L 430 376 L 397 379 L 372 369 L 356 374 Z','hair_highlight',22,'head'),
        stroke('Over shoulder rear hair crown', 'M 367 306 Q 410 286 464 304 M 431 325 Q 458 336 482 365',23,'head',.8),
    ]
    px,py=(143,600) if lowered else (180,598)
    rows += [shape('Over shoulder raised phone arm', f'M 404 760 L 430 781 Q 431 855 397 920 Q 380 949 350 937 Q 323 929 312 890 L {px-20} 677 L {px-14} 641 L {px+18} 631 L {px+31} 656 L 369 863 L 385 797 Z','skin',35,'phone_arm',1.1),
             shape('Over shoulder phone grip', f'M {px-21} {py+41} L {px-30} {py+18} L {px-30} {py-17} Q {px-24} {py-30} {px-17} {py-20} L {px-14} {py+5} L {px+5} {py-8} L {px+18} {py-5} L {px+23} {py+27} L {px+9} {py+51} Z','skin',40,'phone_hand',1.)]
    rows += _cup_grip(331,580)
    phone={'quad':[[113,519],[195,525],[210,665],[132,676]] if lowered else [[145,511],[226,522],[227,661],[152,673]],'screen_visible':True}
    for row in rows:
        if row['group']=='head' and row['color'] in driver.DISPLAY_GRADIENTS:row['native_gradient_source_y']=[0.,.6,120.]
    return _actor('driver_anime',rows,DP,exposure,'V02 driver Recaro seat',[(465,775),(470,850),(420,810)],
                  props={'phone':phone,'cup':{'center':[300,556],'height_px':119,'roll_deg':7,'tilt_deg':34}},
                  contacts={'phone_hand':{'object':'V02 driver licensed phone','search_canvas':phone['quad']},
                            'cup_hand':{'object':'V02 driver licensed cup','search_canvas':[[319,568],[325,591]]}},
                  extent='rear head and shirt, near arm, phone grip, far cup grip, source-cropped reclined legs')


def _passenger_tumble(exposure):
    pose=exposure['pose']
    rows=[]
    if pose in ('sweep','lean','upright'):
        scale,angle,target={'sweep':(1.,-20,(583,430)), 'lean':(.95,-18,(449,493)), 'upright':(.83,5,(344,455))}[pose]
        rows += placed(_passenger_head('quiet','blink'),scale,angle,(282,503),target)
        rows += [shape('Tumbling red torso behind front seats','M 331 450 L 453 399 L 600 464 L 622 701 L 432 689 L 354 575 Z','red',5,'body',6),
                 shape('Tumbling passenger sweeping sleeve','M 428 436 L 444 477 L 331 473 L 249 432 L 213 405 L 223 381 L 273 399 L 357 420 Z','red',7,'arm',6)]
        if pose=='sweep':rows=placed(rows,1.,0,target=(17,-37))
    else:
        rows += [shape('Tumble low hoodie','M 247 526 L 376 488 L 453 567 L 441 654 L 300 655 L 239 589 Z','red',5,'body',6)]
        feet={'back':[(382,453,42),(487,425,38)], 'raised':[(250,336,-4),(353,331,3)], 'settle':[(232,331,-13),(314,330,-8)]}[pose]
        for index,(x,y,a) in enumerate(feet):
            leg=[shape('Tumble visible raised trouser leg','M -27 15 L 26 20 L 36 201 L 27 279 L -19 284 L -33 196 Z','grey',6+index,'legs',6),
                 shape('Tumble grey shoe sole','M -42 -48 Q -29 -71 -8 -69 Q 22 -72 38 -44 L 45 33 Q 24 62 -11 52 L -35 37 Z','grey_lit',8+index,'feet',6),
                 stroke('Tumble sole toe seam','M -29 -34 Q -9 -47 24 -31',9+index,'feet',2)]
            rows += placed(leg,1.,a,(0,0),(x,y))
        if pose=='back': rows += placed(_passenger_head('quiet','blink'),.45,-25,(282,503),(250,449))
    return _actor('passenger_red_hoodie',rows,PP,exposure,'V02 authored rear bench',[],
                  extent='airborne partial passenger; only the visible torso/head or trousers/soles are authored',
                  support_mode='AIRBORNE_TUMBLE_NO_SEAT_CONTACT_CLAIM')


def _passenger_behind(exposure):
    rows=placed(_passenger_head('clenched','worried'),.65,0,(282,503),(448,449))
    rows += [shape('Behind driver worried passenger hoodie','M 406 439 L 468 448 L 510 411 L 568 444 L 579 560 L 439 556 L 401 511 Z','red',5,'body',5),
             stroke('Behind driver hoodie fold','M 473 457 L 496 490 L 551 500',8,'body',4)]
    return _actor('passenger_red_hoodie',rows,PP,exposure,'V02 authored rear bench',[(470,540)],extent='head and cropped upper hoodie behind front driver seat')


def _passenger_conversation(exposure):
    rows=placed(_passenger_head(exposure['mouth'],exposure.get('eyes','worried')),1.19,-12,(282,503),(293,625))
    if exposure.get('settled'):rows=placed(rows,.94,0,(293,625),(281,621))
    rows += [shape('Conversing passenger red cropped torso','M 346 585 L 434 474 L 546 531 L 595 954 L 450 1042 L 391 913 L 377 774 L 293 688 Z','red',5,'body',7),
             shape('Conversing hoodie right light plane','M 464 527 L 514 535 L 543 655 L 525 690 L 500 655 L 520 792 L 567 964 L 505 977 L 462 789 L 422 678 Z','red_lit',6,'body'),
             shape('Conversing folded hood','M 254 599 L 304 625 L 342 603 L 391 535 L 408 478 L 440 475 L 466 531 Q 441 625 395 682 L 357 705 L 312 691 L 275 644 Z','red',12,'collar',5),
             shape('Conversing seat-reaching sleeve','M 299 652 L 288 697 Q 233 736 193 727 Q 132 705 92 656 L 77 624 Q 76 608 95 597 L 117 602 Q 175 640 218 657 L 260 638 Z','red',38,'near_arm',7),
             shape('Conversing sleeve light plane','M 95 606 L 121 613 L 217 666 L 260 650 L 269 662 L 221 688 L 179 681 L 108 642 Z','red_lit',39,'near_arm'),
             shape('Conversing cropped grey knees','M 214 882 L 335 900 L 386 958 L 340 1040 L 131 1010 Z','grey',1,'legs',7)]
    rows += _seat_grip(87,594,-70,.65,'seat_hand')
    return _actor('passenger_red_hoodie',rows,PP,exposure,'V02 authored rear bench',[(435,870),(454,920)],
                  contacts={'seat_hand':{'object':'V02 passenger Recaro seat','search_canvas':[[86,591],[96,607]]}},
                  extent='close head/hoodie/near seat-reaching arm and cropped knees')


def _driver_reclined(exposure, celebration=False):
    mouth=exposure.get('mouth','quiet');eyes=exposure.get('eyes','open')
    head=placed(_driver_head(mouth,eyes,exposure.get('wind','rest')),1.,10,(322,533),(251,616))
    rows=head+[
        shape('Reclined burgundy lower body','M 260 820 L 358 781 L 415 816 L 580 749 L 623 882 L 522 1030 L 360 1021 L 262 930 L 246 863 Z','pants',1,'legs',1.2),
        shape('Reclined trouser fold shade','M 329 834 L 389 828 L 434 869 L 564 852 L 540 879 L 445 890 L 403 881 L 420 951 L 450 986 L 404 976 L 353 921 Z','pants_shade',1.1,'legs'),
        stroke('Reclined trouser seams','M 285 844 L 343 841 L 386 871 M 358 894 L 382 954 M 410 824 L 455 863',2,'legs',1.),
        shape('Reclined white collared shirt','M 193 599 L 222 606 L 258 615 L 286 644 L 313 686 L 324 743 L 359 770 L 363 793 L 310 814 L 253 844 L 230 846 L 216 820 L 158 757 L 128 750 L 101 702 Q 94 658 124 637 L 171 624 Z','shirt',5,'body',1.1),
        shape('Reclined shirt side shade','M 148 676 L 173 673 L 190 718 L 220 750 L 250 763 L 266 790 L 241 818 L 217 810 L 180 763 L 150 745 Z','shirt_shade',6,'body'),
        shape('Reclined right shirt light plane','M 228 636 L 266 647 L 292 686 L 310 743 L 335 771 L 324 784 L 300 759 L 272 694 Z','shirt_lit',6.1,'body'),
        shape('Reclined shirt cuff black edge','M 113 731 L 143 722 L 161 740 L 156 753 L 127 747 Z','shirt_trim',7,'body',.8),
        shape('Reclined collar black edge','M 193 595 L 218 609 L 233 614 L 234 642 L 208 632 L 183 624 Z','shirt_trim',12,'collar',.8),
        shape('Reclined white collar','M 196 601 L 220 614 L 228 617 L 227 634 L 209 626 L 188 619 Z','shirt_lit',12.1,'collar'),
        stroke('Reclined shirt button seam','M 235 646 L 271 738 L 310 800',13,'body',.75),
        shape('Reclined phone holding far forearm','M 321 727 L 342 728 L 365 754 L 380 709 L 396 667 L 421 667 L 434 698 L 420 743 Q 410 779 390 791 L 366 784 L 349 758 Z','skin',34,'holding_arm',1),
        shape('Reclined supporting phone hand','M 373 699 L 375 679 L 389 672 L 381 649 Q 383 639 392 643 L 407 669 L 417 669 L 409 639 L 407 619 Q 412 610 418 620 L 434 655 L 438 681 L 431 704 L 411 723 L 391 713 Z','skin',40,'holding_hand',1),
    ]
    release=exposure.get('hand')=='released'
    lowered=exposure.get('phone')=='lowered'
    if lowered:
        rows=[r for r in rows if r['group'] not in ('holding_arm','holding_hand')]
        rows += [shape('Lowered phone far forearm','M 320 730 L 344 727 Q 365 756 389 759 L 474 735 L 496 749 L 496 771 Q 436 796 388 790 Q 346 782 320 750 Z','skin',34,'holding_arm',1.),
                 shape('Lowered phone far holding fingers','M 481 742 L 510 720 L 527 701 Q 534 699 536 707 L 531 724 L 547 719 Q 558 720 559 730 L 542 738 L 551 742 Q 560 747 554 754 L 542 764 L 527 780 L 507 779 L 493 769 Z','skin',40,'holding_hand',1.),
                 stroke('Lowered phone supporting finger fold','M 520 743 L 540 732 M 520 755 L 542 745',41,'holding_hand',.7)]
        rows += [shape('Lowered phone near forearm','M 127 745 L 152 734 L 170 824 L 430 774 L 453 805 L 163 914 Q 136 922 126 900 L 113 865 Z','skin',35,'typing_arm',1.1),
                 shape('Lowered phone resting hand','M 430 778 L 446 747 Q 458 729 471 734 L 503 740 L 507 752 L 473 751 L 460 766 L 496 762 Q 508 766 501 773 L 468 781 L 475 788 L 503 782 Q 515 788 506 797 L 476 807 L 453 808 Z','skin',41,'typing_hand',1)]
        phone={'quad':[[531,672],[568,683],[548,830],[511,820]],'screen_visible':False}
    elif release:
        rows += [shape('Released tapping forearm','M 130 748 L 157 737 L 169 802 L 322 649 L 343 651 L 350 677 L 191 867 Q 167 887 151 864 L 141 812 Z','skin',35,'typing_arm',1.1),
                 shape('Released fingers above screen','M 319 655 L 322 623 L 330 586 Q 333 574 342 580 L 337 606 L 359 584 Q 370 575 373 584 L 354 607 L 382 598 Q 393 598 391 606 L 363 620 L 386 621 Q 397 624 389 631 L 358 638 L 350 672 Z','skin',41,'typing_hand',1)]
        phone={'quad':[[435,520],[463,530],[415,727],[385,716]],'screen_visible':False}
    else:
        rows += [shape('Reclined raised typing forearm','M 130 749 L 155 737 L 169 795 L 326 664 L 340 631 L 358 632 L 371 660 L 355 689 L 182 856 Q 162 872 148 855 L 144 813 Z','skin',35,'typing_arm',1.1),
                 shape('Reclined tapping hand silhouette','M 334 648 L 338 599 L 349 563 Q 356 548 374 540 L 396 530 Q 407 529 406 536 L 381 549 L 374 566 L 398 552 Q 407 550 412 560 L 384 575 L 379 586 L 408 573 Q 418 573 424 583 L 394 597 L 387 611 L 414 601 Q 425 603 421 611 L 392 626 L 377 656 L 358 674 Z','skin',41,'typing_hand',1),
                 stroke('Reclined index nail','M 377 543 L 396 535',42,'typing_hand',.6)]
        phone={'quad':[[421,516],[451,526],[405,724],[376,715]],'screen_visible':False}
    if celebration:
        rows=placed(rows,1.19,0,(251,616),(220,592))
        phone['quad']=[[(p[0]-251)*1.19+220,(p[1]-616)*1.19+592] for p in phone['quad']]
    contacts={'holding_hand':{'object':'V02 driver licensed phone','search_canvas':phone['quad']}}
    if not release and not lowered:contacts['typing_hand']={'object':'V02 driver licensed phone','search_canvas':phone['quad']}
    return _actor('driver_anime',rows,DP,exposure,'V02 driver Recaro seat',[(330,780),(400,850),(450,910)],props={'phone':phone},contacts=contacts,
                  extent='reclined driver head, shirt, two separate hand actions and cropped trousers')


def _window_actor(exposure):
    shot=exposure['shot']
    if shot=='V02_S24':
        head=placed(_passenger_head('quiet','blink'),.44,0,(282,503),(266,515))
        torso=[shape('Rear glass passenger hoodie glimpse','M 211 512 L 254 506 L 291 507 L 329 520 L 331 572 L 211 574 Z','red',5,'body',3)]
        return _actor('passenger_red_hoodie',head+torso,PP,exposure,'V02 authored rear bench',[(266,550)],extent='head and tiny shoulder strip visible through rear glass; trunk supplies occlusion')
    head=placed(_passenger_head(exposure.get('mouth','quiet'),exposure.get('eyes','straight')),.45,0,(282,503),(304,512))
    torso=[shape('Side window passenger hoodie','M 259 492 L 294 518 L 334 495 L 352 497 L 389 541 L 386 614 L 213 566 L 227 542 L 257 527 Z','red',5,'body',3),
           shape('Side window passenger folded hood','M 258 474 L 277 482 L 294 507 L 316 512 L 344 482 L 352 488 L 351 515 L 323 541 L 292 541 L 257 509 Z','red',12,'collar',3)]
    return _actor('passenger_red_hoodie',head+torso,PP,exposure,'V02 authored rear bench',[(281,556),(300,570)],extent='head and upper hoodie through actual rear side window')


def _driver_glimpse(exposure):
    # A visible part remains an actor record; it never implies unseen body construction.
    if exposure['shot']=='V02_S19':
        rows=[shape('Background driver phone edge gripping fingers','M 160 581 L 169 573 L 177 584 L 188 594 L 194 610 L 190 632 L 181 629 L 173 609 Z','skin',40,'phone_hand',.6)]
        return _actor('driver_anime',rows,DP,exposure,'V02 driver Recaro seat',[],props={'phone':{'quad':[[163,567],[190,574],[204,622],[178,618]],'screen_visible':True}},contacts={},extent='only the source-visible distant hand around a phone; no unseen face/body',support_mode='PARTIAL_BACKGROUND_HAND')
    if exposure['shot']=='V02_S24':
        rows=[shape('Rear window driver ponytail glimpse','M 372 441 Q 387 421 397 415 Q 413 421 428 443 L 425 473 L 374 475 Z','hair',20,'head',.7)]
    else:
        rows=placed(_driver_head('quiet','open','rest'),1.,0,(322,533),(552,638))
        rows=[r for r in rows if r['group']=='head']
    return _actor('driver_anime',rows,DP,exposure,'V02 driver Recaro seat',[],extent='source-visible hair only; no full body or hidden face inferred',support_mode='PARTIAL_HAIR_GLIMPSE')


def _windshield_actors(exposure):
    d=_driver_reclined(dict(exposure,wind='high',eyes='closed',mouth=exposure.get('driver_mouth','open')))
    d['rows']=placed(d['rows'],.54,-6,(251,616),(95,553))
    theta=math.radians(-6)
    d['props']['phone']['quad']=[[95+.54*(math.cos(theta)*(p[0]-251)-math.sin(theta)*(p[1]-616)),553+.54*(math.sin(theta)*(p[0]-251)+math.cos(theta)*(p[1]-616))] for p in d['props']['phone']['quad']]
    d['support_probes']=[[120,650],[190,680],[230,690],[150,630]]
    shift=exposure.get('lurch',0)
    p=_passenger_brace(dict(exposure,shot='V02_S14',mouth='clenched',eyes='blink'))
    p['rows']=[r for r in p['rows'] if r['group'] not in ('far_arm','near_arm','near_hand','far_hand')]
    p['rows']=placed(p['rows'],.57,-8,(250,495),(291+shift,446))
    p['rows'] += [shape('Windshield passenger upper braced sleeve',f'M {277+shift} 447 L {258+shift} 432 L 236 418 L 226 402 L 218 415 L 242 450 L {274+shift} 471 Z','red',7,'far_arm',3.7),
                  shape('Windshield passenger near braced sleeve',f'M {315+shift} 459 L {321+shift} 486 L 307 510 L 291 505 L 283 485 L 290 469 Z','red',38,'near_arm',3.7)]
    p['rows'] += _seat_grip(228,409,-34,.42,'far_hand')+_seat_grip(291,475,-8,.50,'near_hand')
    p['exposure']=exposure
    p['support_probes']=[[303,536]]
    p['contacts']={'far_hand':{'object':'V02 driver Recaro seat','search_canvas':[[228,409],[231,418]]},
                   'near_hand':{'object':'V02 driver Recaro seat','search_canvas':[[291,476],[290,485]]}}
    return [d,p]


def _actor(role,rows,palette,exposure,seat,probes,props=None,contacts=None,extent='',support_mode='LAYERED_SEATED_INFERENCE'):
    rows=driver._separate_strokes(rows)
    return {'role':role,'rows':rows,'palette':dict(palette),'drawing_id':REVISION+'_'+role+'_'+exposure['id'],
            'exposure':deepcopy(exposure),'seat_object':seat,'support_probes':deepcopy(probes),
            'props':deepcopy(props or {}),'contacts':deepcopy(contacts or {}),'visible_extent':extent,
            'support_mode':support_mode,'full_hidden_anatomy_claimed':False}


def exposure_at(frame):
    if type(frame) is not int: raise ValueError('Exact source-frame integer required')
    data=json.loads(TRACKS.read_text(encoding='utf-8'))
    if data['source_sha256']!=SOURCE_SHA256: raise ValueError('Cabin exposures use another source')
    candidates=[e for e in data['exposures'] if e['start']<=frame<=e['end']]
    if len(candidates)!=1: raise ValueError('Cabin frame must have exactly one sparse exposure')
    return deepcopy(candidates[0])


def get_actors(shot_id,frame):
    e=exposure_at(frame)
    if e['shot']!=shot_id: raise ValueError('Cabin actor shot/frame mismatch')
    if shot_id=='V02_S10': actors=[_front_driver(frame,e),_passenger_tumble(e)]
    elif shot_id=='V02_S13': actors=[_rear_driver(e)]
    elif shot_id in ('V02_S14','V02_S32'): actors=[_passenger_brace(e)]
    elif shot_id=='V02_S15': actors=[_front_driver(frame,e),_passenger_behind(e)]
    elif shot_id=='V02_S19': actors=[_passenger_conversation(e),_driver_glimpse(e)]
    elif shot_id in ('V02_S24','V02_S27'): actors=[_window_actor(e),_driver_glimpse(e)]
    elif shot_id=='V02_S30': actors=[_driver_reclined(e)]
    elif shot_id=='V02_S35': actors=_windshield_actors(e)
    elif shot_id=='V02_S39': actors=[_driver_reclined(e,True)]
    else: raise ValueError('Unsupported cabin shot')
    for actor in actors:
        actor['frame']=frame;actor['source_sha256']=SOURCE_SHA256
    return actors
