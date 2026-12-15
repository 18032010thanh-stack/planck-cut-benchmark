"""Independent V02 passenger approach and cabin entry, editable cubic artwork.

Eight observed pose families cover S02 F30-67 and S04 F83-101. Source pixels
are never production assets. Each returned path and marker is already placed
once by the measured uniform source hold transform. Car, seat, door, phone and
contact/support geometry remain separate native dependencies. The authored
body contains only visible anatomy and modest continuation behind native
occluders; no hidden full 3D skeleton is asserted. Native acceptance is pending.
"""
from __future__ import annotations
from copy import deepcopy
from functools import partial
import hashlib,json,math,re
from pathlib import Path
from .artwork_r01 import shape,stroke

REVISION='CAR_V02_PASSENGER_APPROACH_ENTRY_R01_SOURCE57_NATIVE_PENDING'
SOURCE_SHA256='e2dae0b453dad537dc5bcff0ef87b1f383dec882cb08cb80776433eaa86528f6'
DATA_SHA256='e0d63ea0f62a8b26d188c68f6f996f9f18b78280f5225e19ea5c198473b7993f'
CANVAS=(540,960)
PALETTE={'ink':'020000','skin':'DE977B','skin_lit':'D8A48D','skin_shade':'D8A18D','skin_approach':'DAA28D',
 'hair':'2F1911','hair_shade':'26130A','red':'D72900','red_shade':'C20D00',
 'red_collar':'DD2900','grey':'595959','grey_lit':'6C6C6C','white':'F4F4F2','tongue':'CD2A08'}
IDENTITY={'scale':1.,'rotation_degrees':0.,'translation_canvas':[0.,0.],'pivot_canvas':[0.,0.]}
_PAIR=re.compile(r'(-?(?:\d+(?:\.\d*)?|\.\d+))\s+(-?(?:\d+(?:\.\d*)?|\.\d+))')
_DATA=None

def _data():
 global _DATA
 if _DATA is None:
  raw=Path(__file__).with_name('V02_PASSENGER_APPROACH_ENTRY_TRACKS_R01.json').read_bytes()
  if hashlib.sha256(raw).hexdigest()!=DATA_SHA256:raise ValueError('Observed approach/entry exposure data changed')
  _DATA=json.loads(raw)
  if _DATA['source_sha256']!=SOURCE_SHA256 or _DATA['frames']!=list(range(30,68))+list(range(83,102)):raise ValueError('Wrong V02 source scope')
 return _DATA

def point(p,t):
 px,py=t['pivot_canvas'];tx,ty=t['translation_canvas'];a=math.radians(t['rotation_degrees']);c,s=math.cos(a),math.sin(a);x,y=p[0]-px,p[1]-py
 return [px+t['scale']*(c*x-s*y)+tx,py+t['scale']*(s*x+c*y)+ty]

def placed(rows,t):
 out=[]
 for row in rows:
  q=deepcopy(row)
  if re.search(r'[AHVSTahvstmlcqz]',q['path']) or q['path'].count('M')!=1:raise ValueError('Editable paths must be connected absolute M/L/C/Q/Z')
  def sub(m):
   p=point((float(m[1]),float(m[2])),t);return f'{p[0]:.6f} {p[1]:.6f}'
  q['path']=_PAIR.sub(sub,q['path']);q['outline_width']*=t['scale'];out.append(q)
 return out

def _similarity(scale,angle,old,new):
 return {'scale':scale,'rotation_degrees':angle,'pivot_canvas':list(old),'translation_canvas':[new[0]-old[0],new[1]-old[1]]}

def _standing_head_030(mouth):
 s=shape
 rows=[
 s('Approach left ear','M 438 541 Q 429 537 434 551 Q 436 560 442 562 L 443 553 Z','skin_lit',20,'head',1.9),
 s('Approach right ear','M 516 530 Q 524 525 527 535 L 528 555 Q 525 566 521 565 Z','skin',20,'head',1.8),
 s('Approach face','M 436 513 L 459 509 L 475 514 L 487 505 L 512 501 L 517 532 L 522 559 Q 519 569 502 580 Q 491 588 482 585 Q 460 578 445 566 L 439 544 Z','skin_approach',22,'head',3.0),
 s('Approach face light plane','M 439 515 L 459 512 L 475 517 L 483 582 Q 461 575 448 563 L 441 542 Z','skin_lit',23,'head'),
 s('Approach angular hair','M 424 498 L 441 474 L 494 466 L 515 483 L 518 523 L 514 528 L 511 502 L 487 506 L 475 515 L 459 510 L 436 514 L 439 535 L 434 536 Z','hair',24,'head',4.0),
 s('Approach hair right plane','M 489 471 L 511 485 L 514 522 L 511 500 L 487 503 L 475 512 L 473 492 Z','hair_shade',25,'head'),
 s('Approach left brow','M 443 531 Q 456 533 468 528 Q 473 527 472 531 Q 458 535 443 535 L 440 538 Q 438 535 443 531 Z','ink',27,'face'),
 s('Approach right brow','M 485 520 Q 499 516 508 519 L 512 522 L 509 523 Q 497 520 486 524 Q 482 525 485 520 Z','ink',27,'face'),
 s('Approach left weighted eye','M 447 540 Q 460 539 470 538 Q 474 538 473 542 Q 471 546 465 548 Q 456 550 450 546 L 450 543 L 445 544 Q 442 542 447 540 Z','ink',28,'face'),
 s('Approach right weighted eye','M 486 532 Q 498 529 509 529 Q 514 530 513 535 L 512 541 Q 504 538 495 542 L 490 544 L 493 541 Q 490 538 490 535 L 485 536 Q 482 534 486 532 Z','ink',28,'face'),
 s('Approach small nose','M 478 555 Q 485 558 492 553 Q 487 560 478 555 Z','ink',29,'face'),
 ]
 if mouth=='toothy_grin':
  rows += [s('Approach grin opening','M 463 560 Q 467 556 473 560 Q 486 563 498 557 Q 503 555 504 559 Q 504 566 496 570 Q 482 575 469 572 Q 461 570 461 564 Z','ink',30,'face'),s('Approach grin teeth','M 465 561 Q 478 567 500 559 Q 500 565 493 568 Q 479 572 468 569 L 466 566 L 471 566 Z','white',31,'face')]
 elif mouth=='rounded_open':
  rows += [s('Approach rounded speech opening','M 470 561 Q 480 559 491 560 Q 491 568 484 573 Q 476 574 471 568 Q 468 565 470 561 Z','ink',30,'face'),s('Approach rounded tooth edge','M 473 562 Q 482 561 488 562 L 484 565 L 474 565 Z','white',31,'face'),stroke('Approach rounded lower lip','M 476 576 Q 482 579 488 573',31.2,'face',.7)]
 elif mouth=='quiet_smile':
  rows += [stroke('Approach quiet smile','M 467 567 Q 480 569 495 563',30,'face',1.4)]
 else:raise ValueError('Unobserved S02 mouth')
 return rows

def _standing_030(mouth):
 s=shape
 rows=[
 s('Approach cropped trousers','M 445 775 Q 493 795 551 777 L 563 1060 L 505 1060 L 494 963 L 497 953 L 495 826 Q 493 817 490 816 L 490 945 L 487 958 L 488 1060 L 422 1060 L 427 951 L 433 940 Z','grey',1,'legs',4.0),
 s('Approach trouser lit plane','M 448 780 Q 470 789 490 790 L 501 824 L 501 955 L 496 962 L 505 1060 L 492 1060 L 490 958 L 493 946 L 493 824 L 490 816 L 489 945 L 485 959 L 486 1060 L 425 1060 L 430 951 L 436 940 Z','grey_lit',2,'legs'),
 s('Approach crotch ink fold','M 489 819 Q 492 814 495 820 L 498 949 L 496 964 L 491 951 Z','ink',2.5,'legs'),
 s('Approach relaxed hand','M 393 744 L 410 750 L 407 768 Q 405 772 402 769 L 403 758 L 399 764 L 399 773 L 402 779 L 399 782 L 395 776 L 393 764 L 392 775 L 396 785 L 393 790 Q 388 785 388 774 Q 387 759 393 744 Z','skin_lit',3,'free_hand',1.0),
 stroke('Approach relaxed finger fold','M 395 752 L 397 763 L 395 771',3.2,'free_hand',.65),
 s('Approach standing torso','M 450 582 L 428 600 Q 423 602 421 613 L 444 679 L 444 774 Q 454 789 499 790 Q 532 790 563 776 L 572 633 L 550 583 L 527 573 Z','red',5,'body',4.3),
 s('Approach hanging sleeve','M 428 601 Q 421 603 418 616 L 390 735 L 388 744 L 419 755 L 441 681 L 440 645 Z','red',5.5,'free_arm'),
 stroke('Approach hanging sleeve edge','M 428 601 Q 421 603 418 616 L 390 735 L 388 744 L 419 755 L 439 686',5.6,'free_arm',4.1),
 s('Approach body right plane','M 532 624 L 550 615 L 555 636 L 568 635 L 580 657 L 570 775 Q 550 788 530 786 L 523 741 Z','red_shade',6,'body'),
 s('Approach sleeve shadow','M 425 632 L 427 666 L 414 708 L 400 742 L 416 749 L 432 695 L 434 654 Z','red_shade',6.2,'free_arm'),
 s('Approach neck','M 467 576 L 511 573 L 512 589 Q 500 601 485 601 L 471 592 Z','skin_lit',10,'neck',2.5),
 s('Approach folded collar','M 451 578 L 465 579 Q 468 591 485 600 Q 501 598 515 584 L 515 574 L 527 572 L 544 592 Q 526 609 506 619 L 484 631 Q 458 621 449 599 Z','red_collar',12,'collar',2.3),
 s('Approach collar dark throat','M 481 596 L 494 600 L 487 617 Z','ink',14,'collar'),
 s('Approach collar side plane','M 503 603 L 520 587 L 538 583 L 540 593 Q 524 608 494 621 Z','red_shade',14.1,'collar'),
 stroke('Approach collar fold','M 484 630 Q 514 620 540 599',15,'collar',1.0),
 s('Approach visible phone hand','M 538 523 Q 549 530 552 544 L 555 558 L 540 560 Q 541 548 537 542 L 532 538 Q 528 535 531 532 L 541 536 L 544 541 Q 541 531 533 530 L 531 528 L 535 523 Z','skin_lit',35,'phone_hand',1.6),
 stroke('Approach phone finger fold','M 533 531 Q 541 533 544 540',36,'phone_hand',.7),
 s('Approach raised sleeve beyond right crop','M 532 568 Q 542 559 557 561 L 571 565 L 626 648 L 612 661 L 578 654 L 555 612 Z','red',40,'phone_arm',4.1),
 ]
 return rows+_standing_head_030(mouth)

def _standing_049():
 s=shape
 rows=[
 s('Waiting cropped trousers','M 470 814 Q 514 833 576 816 L 583 1100 L 532 1100 L 525 909 Q 523 863 519 858 L 514 1100 L 455 1100 Z','grey',1,'legs',4.4),
 s('Waiting trouser light plane','M 473 818 Q 494 830 519 831 L 529 872 L 531 1100 L 522 1100 L 521 903 Q 522 868 519 858 L 512 1100 L 460 1100 Z','grey_lit',2,'legs'),
 s('Waiting crotch ink fold','M 517 858 Q 519 851 522 859 L 526 960 L 527 1100 L 514 1100 Z','ink',2.5,'legs'),
 s('Waiting relaxed changed hand','M 428 790 L 450 798 L 449 815 Q 445 820 442 814 L 439 806 L 437 804 L 440 820 L 447 829 L 443 833 L 435 822 L 433 810 L 434 827 L 442 839 L 438 843 L 429 829 Q 425 814 428 790 Z','skin_lit',3,'free_hand',1.1),
 stroke('Waiting finger crease','M 432 799 Q 435 814 438 819',3.2,'free_hand',.7),
 s('Waiting torso','M 478 594 L 451 613 Q 447 616 445 630 L 468 697 L 469 813 Q 480 832 533 831 L 579 819 L 587 669 L 563 604 L 547 590 Z','red',5,'body',4.5),
 s('Waiting hanging sleeve','M 453 613 Q 447 616 444 633 L 422 778 L 420 792 Q 433 800 457 800 L 468 710 L 468 653 Z','red',5.5,'free_arm'),
 stroke('Waiting sleeve edge','M 453 613 Q 447 616 444 633 L 422 778 L 420 792 Q 433 800 457 800 L 466 725',5.6,'free_arm',4.2),
 s('Waiting hanging sleeve shadow','M 451 638 L 454 699 L 444 756 L 430 792 L 454 796 L 463 722 L 462 665 Z','red_shade',6,'free_arm'),
 s('Waiting body right plane','M 558 644 L 579 631 L 583 652 L 602 651 L 605 702 L 597 817 L 565 827 L 555 761 Z','red_shade',6.2,'body'),
 s('Waiting neck','M 493 588 L 540 584 L 543 604 Q 528 619 518 620 Q 505 617 495 606 Z','skin_lit',10,'neck',2.7),
 s('Waiting folded hood','M 476 590 L 490 589 Q 494 606 516 619 Q 535 615 547 600 L 548 587 L 559 588 L 576 608 Q 558 628 539 636 L 517 650 Q 490 636 475 615 Z','red_collar',12,'collar',2.4),
 s('Waiting dark collar throat','M 513 615 L 525 620 L 518 636 Z','ink',14,'collar'),
 s('Waiting right collar plane','M 534 621 L 554 604 L 572 601 L 570 610 Q 557 628 526 641 Z','red_shade',14.1,'collar'),
 stroke('Waiting collar fold','M 517 650 Q 544 640 574 617',15,'collar',1.0),
 s('Waiting left ear','M 465 542 Q 456 539 461 554 Q 463 565 469 566 Z','skin_lit',20,'head',2.0),
 s('Waiting face','M 465 511 L 491 507 L 508 512 L 527 504 L 554 504 L 560 551 L 552 580 Q 536 595 518 601 Q 499 600 478 584 L 471 569 Z','skin_approach',22,'head',3.1),
 s('Waiting face light plane','M 468 514 L 491 510 L 508 516 L 515 597 Q 499 597 481 582 L 474 566 Z','skin_lit',23,'head'),
 s('Waiting angular hair','M 456 492 L 474 473 L 527 463 L 551 483 L 558 524 L 551 532 L 551 505 L 527 507 L 508 515 L 492 510 L 466 514 L 466 540 L 462 540 Z','hair',24,'head',4.2),
 s('Waiting hair right plane','M 519 471 L 546 486 L 553 522 L 550 502 L 527 504 L 509 511 L 507 489 Z','hair_shade',25,'head'),
 s('Waiting left brow','M 473 527 Q 487 529 498 525 Q 502 525 502 528 Q 490 532 474 531 L 469 532 Q 468 529 473 527 Z','ink',27,'face'),
 s('Waiting right brow','M 520 524 Q 535 521 548 524 L 552 528 Q 535 525 521 528 Q 516 529 520 524 Z','ink',27,'face'),
 s('Waiting left weighted eye','M 474 538 Q 488 537 501 536 Q 505 537 502 544 Q 500 549 489 550 Q 478 552 477 544 L 473 544 Q 469 542 474 538 Z','ink',28,'face'),
 s('Waiting right weighted eye','M 520 537 Q 535 534 548 536 Q 551 537 551 545 L 549 550 Q 535 546 526 550 L 522 552 L 524 548 L 522 542 L 518 542 Q 516 540 520 537 Z','ink',28,'face'),
 s('Waiting small nose','M 505 563 Q 513 567 520 561 Q 516 569 505 563 Z','ink',29,'face'),
 stroke('Waiting quiet smile','M 498 575 Q 514 577 531 572',30,'face',1.5),
 ]
 return rows

# S04 head is a separate entry view. Later compatible entry holds share its
# editable curves by uniform pose transforms, not by a stretched portrait.
def _entry_head_090(mouth):
 s=shape
 rows=[
 s('Entry left ear','M 315 434 Q 299 425 300 447 Q 300 467 313 472 L 319 460 Z','skin_lit',20,'head',3.5),
 s('Entry right ear','M 480 465 Q 490 460 489 475 Q 487 489 478 496 Z','skin',20,'head',3.0),
 s('Entry face','M 344 377 L 398 386 L 431 406 L 455 401 L 498 414 L 486 461 L 467 529 Q 464 544 433 561 Q 407 577 391 574 Q 361 565 332 536 Q 319 524 311 511 L 311 467 L 319 429 Z','skin_lit',22,'head',5.6),
 s('Entry face light plane','M 348 381 L 398 390 L 430 409 L 395 571 Q 365 561 337 533 L 316 509 L 315 467 L 323 430 Z','skin',23,'head'),
 s('Entry angular crown','M 328 335 L 392 303 L 500 329 L 523 388 L 503 434 L 498 413 L 456 400 L 431 405 L 399 385 L 344 377 L 330 424 L 318 428 Z','hair',24,'head',8.0),
 s('Entry crown dark plane','M 395 312 L 495 334 L 518 387 L 502 425 L 498 410 L 456 397 L 431 402 L 458 365 Z','hair_shade',25,'head'),
 s('Entry left brow','M 343 419 Q 371 409 396 419 Q 404 421 404 428 Q 399 432 391 427 Q 371 420 346 427 L 338 428 Q 335 424 343 419 Z','ink',27,'face'),
 s('Entry right brow','M 449 435 Q 475 438 486 454 L 489 462 Q 483 461 480 456 Q 469 446 450 444 Q 444 443 449 435 Z','ink',27,'face'),
 s('Entry left weighted eye','M 343 438 Q 359 433 382 439 L 399 446 Q 404 449 400 452 L 388 451 Q 389 460 381 465 L 386 472 Q 368 464 344 465 L 341 461 Q 334 458 339 446 Z','ink',28,'face'),
 s('Entry right weighted eye','M 433 458 Q 450 455 470 465 Q 476 468 474 473 L 466 471 Q 465 479 459 483 L 468 491 Q 450 483 432 484 Q 423 481 428 468 Z','ink',28,'face'),
 s('Entry nose underside','M 402 508 Q 411 516 422 515 Q 409 520 402 508 Z','ink',29,'face'),
 ]
 if mouth=='quiet_smile':
  rows+=[stroke('Entry gentle smile','M 370 508 C 387 533 424 540 440 520',30,'face',4.0),stroke('Entry smile left corner','M 370 508 Q 364 509 368 514',30.1,'face',2.5),stroke('Entry smile right corner','M 439 520 Q 444 518 440 526',30.1,'face',2.3)]
 elif mouth in ('open_grin','toothy_grin'):
  rows+=[s('Entry open grin','M 359 508 Q 363 500 371 505 Q 397 523 437 519 Q 446 518 445 525 Q 440 542 422 551 Q 398 555 377 540 Q 364 530 359 518 Z','ink',30,'face'),s('Entry grin teeth','M 366 507 Q 398 528 439 522 Q 434 532 424 535 Q 399 537 374 522 Z','white',31,'face')]
  if mouth=='open_grin':rows+=[s('Entry tongue','M 384 538 Q 399 541 413 541 L 423 543 Q 416 550 405 548 Q 391 544 384 538 Z','tongue',31.2,'face')]
  else:rows+=[s('Entry lower tooth extension','M 374 521 Q 396 539 426 534 L 436 529 Q 431 541 417 545 Q 395 547 380 535 Z','white',31.1,'face')]
 elif mouth=='rounded_open':
  rows+=[s('Entry rounded speaking mouth','M 382 515 Q 399 510 416 521 L 427 527 Q 416 541 399 540 Q 386 534 380 525 Z','ink',30,'face'),s('Entry rounded tooth glimpse','M 385 516 Q 402 515 416 523 Q 402 521 389 520 Z','white',31,'face'),stroke('Entry rounded lower lip','M 391 547 Q 404 553 418 542',31.2,'face',1.5)]
 else:raise ValueError('Unobserved entry mouth')
 return rows

_ENTRY_HEAD_TRANSFORMS={
 83:_similarity(.700,-.2,(394,573),(386,467)),
 85:_similarity(.700,-7.,(394,573),(402,470)),
 90:deepcopy(IDENTITY),
 92:_similarity(.950,0.,(394,573),(335,559)),
 96:_similarity(.970,4.,(394,573),(287,540)),
 100:_similarity(1.025,-4.,(394,573),(243,530)),
}

def _entry_body_early(family):
 s=shape
 if family==83:
  rows=[
   s('Lean far cropped leg','M 337 685 Q 412 683 451 728 L 457 826 L 361 824 L 328 740 Z','grey',1,'far_leg',6),
   s('Lean far leg light plane','M 359 692 Q 421 701 444 734 L 447 821 L 424 817 L 420 746 Z','grey_lit',2,'far_leg'),
   s('Lean near bent trouser leg','M 243 655 Q 286 628 323 640 Q 359 642 395 659 Q 407 666 409 689 L 410 739 Q 406 771 389 790 L 287 794 L 286 756 L 321 714 Q 302 728 269 724 L 250 710 Z','grey',3,'near_leg',6),
   s('Lean inner knee connected cloth','M 263 716 L 321 714 L 307 753 L 284 747 Z','grey',3.5,'near_leg'),
   s('Lean near trouser light plane','M 259 653 Q 284 641 315 647 Q 354 651 390 668 Q 397 674 397 702 L 397 741 Q 394 772 379 787 L 364 786 L 377 743 L 375 689 Q 342 667 296 665 Z','grey_lit',4,'near_leg'),
   stroke('Lean knee crease','M 263 717 Q 297 730 322 716 L 305 752 L 284 747',4.2,'near_leg',4.2),
   s('Lean torso','M 306 416 L 282 420 L 195 448 L 153 467 L 161 499 L 249 489 L 224 551 L 245 655 Q 273 637 324 637 Q 341 590 365 567 L 413 527 Q 428 516 427 498 L 415 475 L 346 405 Z','red',5,'body',6.1),
   s('Lean reaching sleeve behind native seat','M 281 420 L 199 443 L 150 461 L 154 499 L 218 487 L 252 484 L 231 527 L 245 529 L 291 462 Z','red',5.5,'outer_arm'),
   s('Lean shoulder warm plane','M 277 424 L 291 427 L 301 448 L 291 453 L 266 446 L 188 475 L 164 483 L 160 469 Z','red_collar',6,'outer_arm'),
   s('Lean torso shadow','M 298 442 L 330 477 L 359 488 L 413 504 Q 416 521 396 538 L 362 559 L 276 571 L 265 579 L 250 635 L 244 598 L 237 552 L 254 489 Z','red_shade',6.2,'body'),
   s('Lean neck','M 339 421 L 411 450 L 417 475 L 385 494 L 355 477 Z','skin_lit',10,'neck',3.5),
   s('Lean folded hood','M 309 385 L 330 390 L 339 425 Q 357 458 384 474 L 418 461 L 427 482 Q 432 497 422 508 Q 403 519 384 516 L 364 519 Q 333 495 321 463 Z','red_collar',12,'collar',3.1),
   s('Lean collar side shadow','M 315 393 L 327 397 L 335 430 L 353 465 L 371 489 L 356 510 L 337 483 L 325 450 Z','red_shade',13,'collar'),
   s('Lean collar dark throat','M 347 451 Q 367 474 385 477 L 378 491 L 358 498 Z','ink',14,'collar'),
   stroke('Lean right collar fold','M 363 518 Q 394 519 420 498',15,'collar',1.5),
  ]
 else:
  rows=[
   s('Second lean far cropped leg','M 382 688 Q 445 687 485 710 L 494 746 L 505 839 L 409 839 L 377 750 Z','grey',1,'far_leg',6),
   s('Second lean far trouser light','M 425 696 L 475 716 L 484 744 L 493 839 L 471 839 L 462 746 Z','grey_lit',2,'far_leg'),
   s('Second lean near bent leg','M 244 655 Q 297 618 356 612 L 399 608 Q 423 607 433 635 L 452 697 L 455 749 L 468 801 L 337 821 L 346 695 Q 330 720 276 729 L 290 751 L 340 758 L 337 787 L 269 754 L 247 700 Z','grey',3,'near_leg',6.4),
   s('Second lean inner knee connected cloth','M 273 726 L 349 696 L 346 759 L 289 753 Z','grey',3.5,'near_leg'),
   s('Second lean near trouser light','M 256 650 Q 312 626 364 619 L 395 617 Q 416 616 423 639 L 442 704 L 446 752 L 458 801 L 427 805 L 416 742 L 405 669 Q 392 641 368 639 L 307 642 Z','grey_lit',4,'near_leg'),
   stroke('Second lean knee crease','M 276 729 Q 317 719 349 700 L 346 758',4.2,'near_leg',4.0),
   s('Second lean torso','M 328 425 L 298 425 Q 280 438 241 470 L 204 501 L 222 555 L 246 655 Q 291 625 351 612 Q 367 570 402 548 L 435 520 L 441 501 L 429 476 L 350 407 Z','red',5,'body',6.1),
   s('Second lean arm behind native seat','M 297 427 L 252 461 L 207 500 L 211 527 L 233 553 L 248 536 L 292 503 L 317 473 Z','red',5.5,'outer_arm'),
   s('Second lean arm lit plane','M 289 479 L 300 477 L 287 498 L 239 532 L 222 545 L 216 529 L 246 507 Z','red_collar',6,'outer_arm'),
   s('Second lean torso shadow','M 312 428 L 332 458 L 354 485 L 392 491 L 434 504 Q 433 522 416 533 L 382 556 L 278 566 L 270 572 L 249 645 L 239 598 L 236 554 L 258 525 L 290 501 Z','red_shade',6.2,'body'),
   s('Second lean hidden far elbow glimpse','M 393 548 L 413 542 Q 420 559 414 574 Q 406 580 390 567 Z','red',7,'inner_arm',2.7),
   s('Second lean neck','M 357 431 L 422 451 L 430 481 L 404 495 L 372 478 Z','skin_lit',10,'neck',3.5),
   s('Second lean folded hood','M 331 396 L 351 398 L 359 433 Q 377 464 400 476 L 430 465 L 439 483 Q 445 502 432 509 Q 413 518 393 518 L 377 524 Q 349 497 341 465 Z','red_collar',12,'collar',3.1),
   s('Second lean collar side shadow','M 337 404 L 349 405 L 356 440 L 370 471 L 386 493 L 375 515 L 355 489 L 346 460 Z','red_shade',13,'collar'),
   s('Second lean collar dark throat','M 367 454 Q 385 475 402 478 L 394 492 L 376 501 Z','ink',14,'collar'),
   stroke('Second lean right collar fold','M 378 523 Q 409 521 435 503',15,'collar',1.5),
  ]
 return rows

def _entry_body_090():
 s=shape
 return [
 s('Raised entry far leg','M 140 887 Q 261 850 361 865 Q 399 870 431 902 L 425 1000 L 186 1000 Z','grey',1,'far_leg',7),
 s('Raised entry far leg light','M 158 908 Q 272 879 348 883 Q 392 886 422 909 L 410 940 L 304 934 L 213 970 Z','grey_lit',2,'far_leg'),
 s('Raised entry near thigh and shin','M 126 908 Q 183 891 222 867 L 325 704 Q 374 633 407 620 L 439 630 L 566 687 L 580 893 L 421 792 L 328 959 L 291 1020 L 111 1020 Z','grey',35,'near_leg',9),
 s('Raised entry trouser light upper plane','M 410 631 L 434 640 L 554 696 L 563 800 Q 500 777 464 741 Q 439 720 426 684 Z','grey_lit',36,'near_leg'),
 s('Raised entry shin light plane','M 421 761 L 433 761 L 411 798 L 362 868 L 326 937 L 307 1005 L 258 1007 L 285 925 L 333 865 L 383 817 Z','grey_lit',36.1,'near_leg'),
 s('Raised entry visible seat-side hand','M -5 770 Q 17 775 23 794 L 27 842 Q 19 850 3 850 L -8 818 Z','skin_lit',3,'outer_hand',3.0),
 s('Raised entry waistband shadow','M 121 881 Q 168 891 216 869 L 231 886 Q 179 912 126 926 L 117 915 Z','ink',4.5,'body'),
 s('Raised entry torso','M 249 510 L 214 518 L 137 543 L 153 630 L 127 733 L 121 891 Q 166 889 216 869 L 326 716 Q 368 656 404 630 L 403 601 L 384 575 L 326 526 Z','red',5,'body',8),
 s('Raised entry long sleeve','M 239 511 Q 167 527 57 565 Q 42 570 30 593 L -38 707 L -26 768 Q -1 763 24 791 L 113 642 L 179 620 L 234 596 L 268 562 Z','red',5.5,'outer_arm'),
 stroke('Raised entry sleeve outer edge','M 239 511 Q 167 527 57 565 Q 42 570 30 593 L -38 707 L -26 768 Q -1 763 24 791 L 113 642 L 179 620',5.6,'outer_arm',8),
 s('Raised entry shoulder light plane','M 74 562 L 67 583 L 33 639 L 7 678 L -19 711 L -27 702 L 35 593 L 51 573 Z','red_collar',6,'outer_arm'),
 s('Raised entry shoulder shadow','M 237 578 L 249 593 L 261 661 L 258 677 L 245 687 L 202 672 L 183 664 L 162 702 L 164 796 L 174 887 L 136 899 L 129 815 L 137 711 L 150 656 L 174 633 L 203 626 L 223 600 Z','red_shade',6.2,'body'),
 s('Raised entry neck','M 322 519 Q 349 554 385 573 L 380 590 L 361 604 L 332 575 Z','skin_lit',10,'neck',4),
 s('Raised entry hood fold','M 240 486 Q 251 476 277 486 L 311 496 Q 324 526 346 551 L 369 581 L 382 575 L 401 592 Q 409 610 394 621 L 369 632 L 344 649 Q 329 622 312 601 L 293 559 L 273 528 L 239 512 Z','red_collar',12,'collar',4),
 s('Raised entry hood dark fold','M 250 488 L 276 493 L 298 504 L 311 534 L 329 565 L 345 586 L 336 609 L 320 591 L 301 548 L 280 520 L 248 504 Z','red_shade',13,'collar'),
 s('Raised entry dark collar throat','M 345 559 L 368 584 L 361 609 L 350 619 Z','ink',14,'collar'),
 stroke('Raised entry left hood seam','M 248 511 Q 276 514 293 550 L 318 600',15,'collar',2.4),
 ]

def _entry_body_092():
 s=shape
 return [
 s('Lowering entry far leg','M 112 918 Q 233 861 356 874 L 463 909 L 462 1020 L 117 1020 Z','grey',1,'far_leg',7),
 s('Lowering entry far trouser light','M 148 929 Q 253 884 359 887 L 451 922 L 425 947 L 303 936 L 217 982 Z','grey_lit',2,'far_leg'),
 s('Lowering entry near thigh and shin','M 117 938 Q 174 919 215 877 L 365 708 Q 426 650 479 628 L 550 660 L 593 921 L 457 835 L 356 1005 L 116 1033 Z','grey',35,'near_leg',9),
 s('Lowering entry thigh light plane','M 474 640 L 491 648 L 550 675 L 578 808 Q 519 787 486 745 Q 465 722 448 667 Z','grey_lit',36,'near_leg'),
 s('Lowering entry shin light plane','M 452 820 L 464 828 L 428 867 L 383 948 L 370 1005 L 328 1009 L 343 947 L 384 885 L 416 852 Z','grey_lit',36.1,'near_leg'),
 s('Lowering entry torso','M 199 521 L 164 535 L 103 584 L 119 655 L 98 759 L 115 940 Q 161 926 204 890 L 313 759 Q 345 720 359 681 L 350 621 L 329 573 L 281 545 Z','red',5,'body',8),
 s('Lowering entry extended outer sleeve','M 205 520 Q 135 541 38 594 L -35 646 L -43 769 L 20 735 L 107 664 L 168 640 L 210 601 L 234 563 Z','red',5.5,'outer_arm'),
 stroke('Lowering outer sleeve edge','M 205 520 Q 135 541 38 594 L -35 646 L -43 769 L 20 735 L 107 664 L 168 640',5.6,'outer_arm',8),
 s('Lowering entry torso side plane','M 199 605 L 208 614 L 210 666 L 198 695 L 168 705 L 144 692 L 136 729 L 139 809 L 174 916 L 134 940 L 111 838 L 111 759 L 121 689 L 151 653 L 179 634 Z','red_shade',6,'body'),
 s('Lowering entry inner sleeve behind knee','M 343 616 Q 368 634 407 646 L 427 649 L 394 688 L 377 698 L 337 694 L 331 670 Z','red',7,'inner_arm',4),
 s('Lowering entry inner sleeve shadow','M 338 671 L 377 682 L 397 678 L 376 695 L 338 692 Z','red_shade',8,'inner_arm'),
 s('Lowering entry neck','M 269 515 Q 296 541 330 557 L 325 577 L 306 589 L 282 558 Z','skin_lit',10,'neck',4),
 s('Lowering entry hood','M 183 493 Q 194 482 220 491 L 253 504 Q 269 528 288 548 L 316 574 L 331 565 L 352 583 L 346 602 L 351 613 L 336 625 L 310 628 Q 295 606 278 587 L 257 548 L 220 523 L 182 521 Z','red_collar',12,'collar',4),
 s('Lowering entry hood dark fold','M 191 496 L 218 496 L 247 509 L 265 538 L 291 562 L 299 581 L 291 597 L 274 578 L 254 548 L 222 527 L 193 512 Z','red_shade',13,'collar'),
 s('Lowering entry collar throat','M 294 552 L 317 575 L 313 604 L 305 608 Z','ink',14,'collar'),
 stroke('Lowering entry hood seam','M 193 522 Q 234 523 261 555 L 286 590',15,'collar',2.4),
 ]

def _entry_body_096():
 s=shape
 return [
 s('Seating far cropped thigh','M 317 836 Q 406 768 579 722 L 622 832 L 474 924 Z','grey',1,'far_leg',7),
 s('Seating far thigh light','M 334 839 Q 428 781 572 735 L 588 772 L 463 819 L 397 850 Z','grey_lit',2,'far_leg'),
 s('Seating outer hand below crop','M -20 918 Q 3 928 20 950 L 26 992 L -25 997 Z','skin_lit',3,'outer_hand',3),
 s('Seating torso','M 143 517 L 111 544 L 96 650 L 78 740 L 100 864 L 136 978 Q 208 927 250 885 L 330 836 L 301 767 L 318 656 L 323 606 L 300 561 L 251 537 L 214 525 Z','red',5,'body',8),
 s('Seating outer long sleeve','M 149 519 Q 106 539 80 580 L 17 665 L -37 747 L -34 933 Q -12 926 17 946 L 37 942 L 94 727 L 159 625 L 187 587 Z','red',5.5,'outer_arm'),
 stroke('Seating outer sleeve edge','M 149 519 Q 106 539 80 580 L 17 665 L -37 747 L -34 933 Q -12 926 17 946 L 37 942 L 94 727 L 159 625',5.6,'outer_arm',8),
 s('Seating outer shoulder light','M 102 554 L 99 585 L 62 634 L 11 714 L -19 744 L -29 739 L 25 660 L 79 584 Z','red_collar',6,'outer_arm'),
 s('Seating torso side shadow','M 170 614 L 179 640 L 174 694 L 161 752 L 162 802 L 177 855 L 209 937 L 138 985 L 109 885 L 92 788 L 105 720 L 139 658 L 162 630 Z','red_shade',6.2,'body'),
 s('Seating extended inner sleeve','M 318 599 Q 347 631 376 644 L 405 649 L 478 657 L 495 663 L 519 688 L 522 701 Q 503 714 463 714 L 366 710 L 319 693 L 309 660 Z','red',7,'inner_arm',5),
 s('Seating inner sleeve shade','M 322 669 Q 353 685 380 690 L 475 690 L 516 693 L 519 699 Q 500 709 462 710 L 367 707 L 319 690 Z','red_shade',8,'inner_arm'),
 s('Seating door-side hand','M 491 657 Q 514 639 534 638 L 552 639 L 558 649 L 545 652 L 537 648 Q 522 651 517 660 L 535 654 L 553 656 L 560 665 L 542 667 Q 530 669 520 678 L 517 687 L 505 676 Z','skin_lit',9,'inner_hand',2.7),
 stroke('Seating visible finger fold','M 520 654 Q 531 648 541 649',9.2,'inner_hand',1.1),
 s('Seating neck','M 227 496 Q 250 521 286 540 L 291 554 L 279 568 L 247 546 Z','skin_lit',10,'neck',4),
 s('Seating hood','M 135 488 Q 156 477 185 489 L 221 503 Q 244 532 273 548 L 286 551 L 289 544 L 312 556 L 320 582 L 314 596 L 284 611 Q 260 586 234 570 L 198 544 L 171 527 L 133 525 Z','red_collar',12,'collar',4),
 s('Seating hood side plane','M 143 491 L 182 496 L 212 510 L 238 537 L 259 554 L 263 572 L 257 585 L 232 566 L 199 541 L 172 527 L 143 516 Z','red_shade',13,'collar'),
 s('Seating throat','M 276 542 L 288 551 L 284 581 Z','ink',14,'collar'),
 stroke('Seating hood seam','M 140 523 Q 181 518 217 548 L 260 585',15,'collar',2.2),
 s('Seating near thigh across foreground','M 144 1006 Q 179 945 254 885 Q 312 848 388 831 L 584 794 L 601 1020 Z','grey',35,'near_leg',8),
 s('Seating thigh light plane','M 185 951 Q 256 878 351 849 L 584 806 L 586 825 L 370 866 Q 276 887 208 950 Z','grey_lit',36,'near_leg'),
 ]

def _entry_body_100():
 s=shape
 return [
 s('Seated far cropped thigh','M 283 861 Q 401 810 578 747 L 607 850 L 447 923 Z','grey',1,'far_leg',7),
 s('Seated far thigh light','M 306 857 Q 422 807 578 762 L 591 795 L 430 843 L 348 879 Z','grey_lit',2,'far_leg'),
 s('Seated torso','M 92 529 L 53 563 L 55 675 L 73 740 L 90 847 L 110 989 Q 182 960 235 907 L 312 858 L 283 782 L 301 695 L 305 600 L 280 559 L 237 542 L 169 528 Z','red',5,'body',8),
 s('Seated relaxed outer sleeve','M 98 530 Q 63 543 34 596 L -29 697 L -27 982 Q 10 977 40 981 L 104 996 L 82 766 L 132 642 L 151 594 Z','red',5.5,'outer_arm'),
 stroke('Seated outer sleeve edge','M 98 530 Q 63 543 34 596 L -29 697 L -27 982 Q 10 977 40 981 L 104 996 L 82 766 L 132 642',5.6,'outer_arm',8),
 s('Seated torso shadow','M 128 632 L 141 653 L 146 716 L 139 775 L 148 829 L 166 894 L 192 947 L 145 983 L 111 948 L 92 835 L 86 764 L 103 704 L 116 651 Z','red_shade',6.2,'body'),
 s('Seated relaxed inner sleeve','M 295 689 Q 331 705 362 717 L 415 737 L 435 758 L 443 775 Q 422 792 395 788 L 329 774 L 288 755 L 284 722 Z','red',7,'inner_arm',5),
 s('Seated inner sleeve shade','M 292 726 L 335 745 L 392 758 L 432 761 L 439 775 Q 421 787 399 784 L 330 770 L 289 752 Z','red_shade',8,'inner_arm'),
 s('Seated inner hand at trim','M 434 736 L 457 725 L 465 722 L 473 728 L 464 732 L 478 732 L 482 745 L 465 750 L 453 762 L 447 769 L 437 764 L 430 751 Z','skin_lit',9,'inner_hand',2.7),
 stroke('Seated fingers on edge','M 440 739 Q 456 731 471 733',9.2,'inner_hand',1.2),
 s('Seated neck','M 179 488 Q 208 516 240 531 L 240 547 L 221 556 L 192 532 Z','skin_lit',10,'neck',4),
 s('Seated hood','M 78 488 Q 111 479 141 487 L 174 499 Q 204 525 227 540 L 241 541 L 242 532 L 271 542 L 280 568 L 275 585 L 244 604 Q 223 580 195 560 L 153 541 L 113 531 L 78 531 Z','red_collar',12,'collar',4),
 s('Seated hood side plane','M 85 491 L 118 490 L 151 499 L 175 512 L 207 536 L 225 548 L 227 565 L 221 580 L 192 558 L 151 539 L 112 529 L 86 519 Z','red_shade',13,'collar'),
 s('Seated collar throat','M 229 529 L 243 540 L 242 570 Z','ink',14,'collar'),
 stroke('Seated hood seam','M 86 529 Q 124 521 171 546 L 223 581',15,'collar',2.2),
 s('Seated foreground thigh','M 111 1021 Q 164 958 230 901 Q 297 854 380 836 L 589 796 L 600 1020 Z','grey',35,'near_leg',8),
 s('Seated foreground thigh light','M 165 966 Q 251 874 365 850 L 586 808 L 587 829 L 379 864 Q 264 886 188 965 Z','grey_lit',36,'near_leg'),
 ]

_FAMILY_FUNCTIONS={83:_entry_body_early,85:_entry_body_early,90:_entry_body_090,92:_entry_body_092,96:_entry_body_096,100:_entry_body_100}
_CANONICAL_CONTACTS={
 30:{'phone_index_edge':([532.,530.],'phone_hand',35.),'phone_middle_edge':([531.,536.],'phone_hand',35.),'free_wrist':([400.,748.],'free_hand',3.)},
 49:{'free_wrist':([438.,797.],'free_hand',3.)},
 83:{'hip_support_candidate':([285.,653.],'near_leg',3.)},
 85:{'hip_support_candidate':([290.,644.],'near_leg',3.)},
 90:{'seat_side_palm_candidate':([16.,834.],'outer_hand',3.),'seat_side_wrist':([9.,790.],'outer_hand',3.),'hip_support_candidate':([167.,887.],'body',5.)},
 92:{'hip_support_candidate':([165.,920.],'body',5.)},
 96:{'door_edge_index_candidate':([532.,650.],'inner_hand',9.),'door_edge_middle_candidate':([538.,664.],'inner_hand',9.),'inner_wrist':([507.,671.],'inner_hand',9.),'hip_support_candidate':([239.,889.],'body',5.)},
 100:{'door_trim_finger_candidate':([465.,733.],'inner_hand',9.),'inner_wrist':([446.,750.],'inner_hand',9.),'hip_support_candidate':([228.,905.],'body',5.)},
}

def exposure_at(frame):
 if type(frame) is not int:raise ValueError('Exact integer source frame required')
 record=next((r for r in _data()['exposures'] if r['start']<=frame<=r['end']),None)
 if record is None:raise ValueError('No authored approach/entry exposure')
 return deepcopy(record)

def rows_at(frame):
 e=exposure_at(frame);f=e['canonical_frame']
 if f==30:rows=_standing_030(e['mouth'])
 elif f==49:rows=_standing_049()
 else:
  body=_FAMILY_FUNCTIONS[f](f) if f in (83,85) else _FAMILY_FUNCTIONS[f]()
  rows=body+placed(_entry_head_090(e['mouth']),_ENTRY_HEAD_TRANSFORMS[f])
 return placed(rows,_data()['placements'][str(frame)])

def get_pose_spec(shot_id,frame):
 if type(frame) is not int or (shot_id,frame) not in {(s,f) for s,a,b in [('V02_S02',30,67),('V02_S04',83,101)] for f in range(a,b+1)}:return None
 e=exposure_at(frame);family=e['canonical_frame'];t=_data()['placements'][str(frame)]
 contacts={k:point(v[0],t) for k,v in _CANONICAL_CONTACTS[family].items()}
 pivots={30:([484.,585.],[497.,786.]),49:([518.,601.],[528.,829.]),83:([386.,467.],[285.,653.]),85:([402.,470.],[290.,644.]),90:([394.,573.],[167.,887.]),92:([335.,559.],[165.,920.]),96:([287.,540.],[239.,889.]),100:([243.,530.],[228.,905.])}
 deps=['V02_APPROACH_NATIVE_GROUND_SUPPORT'] if family in (30,49) else ['V02_PASSENGER_NATIVE_BUCKET_SEAT','V02_PASSENGER_NATIVE_DOOR_AND_APERTURE','V02_PASSENGER_NATIVE_CABIN_ROOF']
 if family==30:deps+=['V02_APPROACH_PHONE_CASE']
 spec={'factory':partial(rows_at,frame),'drawing_id':f'v02_passenger_approach_entry_r01_{family}_{e["mouth"]}','role':'passenger_red_hoodie','source_sha256':SOURCE_SHA256,'reference_frame':family,'frames':[30,67] if family in (30,49) else [83,101],'palette':dict(PALETTE),'head_pivot':point(pivots[family][0],t),'body_pivot':point(pivots[family][1],t),'contact_landmarks_canvas':contacts,'contact_groups':{k:v[1] for k,v in _CANONICAL_CONTACTS[family].items()},'contact_layers':{k:v[2] for k,v in _CANONICAL_CONTACTS[family].items()},'native_dependencies':deps,'native_dependency_names_are_integration_requirements_not_existing_object_claims':True,'source_exposure_hold':e,'source_family_placement':deepcopy(t),'measured_placement':deepcopy(IDENTITY),'paths_and_markers_already_include_placement':True,'view':'standing_street_right_crop' if family in (30,49) else 'passenger_entry_seen_across_native_bucket_seat','expression':'weighted_open_lids_'+e['mouth'],'full_hidden_anatomy_claimed':False,'pose_diagnostic_only':True,'native_visual_pass':False,'native_contact_pass':False,'native_motion_pass':False,'gaze_status':'SOURCE_WEIGHTED_LIDS_NO_INFERRED_IRIS_TARGET','support_status':'VISIBLE_BODY_CONTINUATION_ONLY_ACTUAL_NATIVE_SEAT_OR_GROUND_SUPPORT_MUST_BE_SOLVED','warning':'Observed source drawing coverage is not native contact, occlusion or motion acceptance. Return paths already include each hold placement; never apply it twice.'}
 if family in (30,49):
  eyes={30:([459.,545.],[502.,537.]),49:([489.,545.],[536.,543.])}[family];crown={30:[474.,470.],49:[505.,469.]}[family]
  spec['eye_centres_canvas']={k:point(p,t) for k,p in zip(('screen_left','screen_right'),eyes)}
  spec['head_landmarks_canvas']={'crown':point(crown,t),'chin':spec['head_pivot']}
 else:
  ht=_ENTRY_HEAD_TRANSFORMS[family]
  spec['eye_centres_canvas']={k:point(point(p,ht),t) for k,p in {'screen_left':[365.,452.],'screen_right':[448.,475.]}.items()}
  spec['head_landmarks_canvas']={'crown':point(point([392.,303.],ht),t),'chin':spec['head_pivot']}
 if family==30:
  spec['phone_prop_registration']={'kind':'SEPARATE_LICENSED_NATIVE_PHONE_CASE','observed_visible_case_quad_canvas':[point(p,t) for p in [[523.,524.],[529.,523.],[534.,560.],[527.,562.]]],'phone_ear_contact_candidate_canvas':point([524.,547.],t),'screen_faces_actor':True,'observed_quad_is_visible_edge_strip_not_full_case_bounds':True,'hidden_case_width_and_depth_inferred':True,'source_hold_projection_may_leave_right_crop':True,'arbitrary_phone_visibility_hide_allowed':False,'native_registration_status':'REQUIRES_ACTUAL_CASE_SURFACE_RAYS_AFTER_SOURCE_PLACEMENT'}
 if family not in (30,49):
  spec['native_occlusion_contract']={'roof_and_door_aperture_occlude_head_or_body':True,'front_bucket_seat_occludes_entry_body_83_89':family in (83,85),'foreground_near_leg_is_authored_visible_body':family in (90,92,96,100),'no_source_pixel_occlusion_mask':True,'no_native_car_or_seat_geometry_may_be_hidden':True,'contact_candidate_labels_do_not_assert_surface_hit':True,'new_front_arm_pose_at_96_and_100_requires_actual_native_door_trim_fit':family in (96,100)}
 return spec
