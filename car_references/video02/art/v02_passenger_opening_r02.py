"""Two source-observed editable caller poses and their exact S01 exposures.

R01 F0 is delegated unchanged. F8 is a separately authored body/head drawing,
not a nonuniformly scaled F0 portrait. Only the unchanged phone-hand view is
reused with an observed rigid screen-space transform. Small measured uniform
placement within each held source family is applied once to editable paths.
No source raster, mask, generated imagery, or V01 scene enters this module.
The separate licensed phone must follow the declared transform and retain
actual native surface contact. Native interval image/motion QA is pending.
"""
from __future__ import annotations

from copy import deepcopy
from functools import partial
import hashlib
import json
import math
from pathlib import Path
import re

from .artwork_r01 import shape, stroke
from . import v02_passenger_opening_r01 as r01

REVISION = 'CAR_V02_PASSENGER_OPENING_R02_SOURCE30_NATIVE_INTERVAL_REVIEW_PENDING'
SOURCE_SHA256 = r01.SOURCE_SHA256
DATA_SHA256 = 'f80099784de334b97509332c59d149ce2532f927654dd9dae41ec5407c25f55e'
R01_MODULE_SHA256 = '4466267044ffaface683e7a09f2073671cf9d185804c8572155e8f784264bc37'
PALETTE = dict(r01.PALETTE, mouth_tongue='D32A0F')
CANVAS = (540, 960)
FRAME_RANGE = (0, 29)
_DATA = None
_PAIR = re.compile(r'(-?(?:\d+(?:\.\d*)?|\.\d+))\s+(-?(?:\d+(?:\.\d*)?|\.\d+))')
IDENTITY = {'scale': 1., 'rotation_degrees': 0.,
            'translation_canvas': [0., 0.], 'pivot_canvas': [0., 0.]}
PHONE_F008_FROM_F000 = {'scale': 1., 'rotation_degrees': -6.,
    'translation_canvas': [10., -10.], 'pivot_canvas': [426., 464.5]}


def _data():
    global _DATA
    if _DATA is None:
        if hashlib.sha256(Path(r01.__file__).read_bytes()).hexdigest() != R01_MODULE_SHA256:
            raise ValueError('The actually rendered frozen V02 F0 drawing changed')
        raw = Path(__file__).with_name('V02_PASSENGER_OPENING_TRACKS_R02.json').read_bytes()
        if hashlib.sha256(raw).hexdigest() != DATA_SHA256:
            raise ValueError('V02 S01 observed exposure/placement data changed')
        _DATA = json.loads(raw)
        if (_DATA['source_sha256'] != SOURCE_SHA256 or _DATA['frames'] != list(range(30))
                or _DATA['pose_family_intervals'] != [[0, 7], [8, 29]]):
            raise ValueError('V02 S01 source interval does not match the authored two poses')
    return _DATA


def _point(point, placement):
    px, py = placement['pivot_canvas'];tx, ty = placement['translation_canvas']
    theta = math.radians(placement['rotation_degrees']);c, s = math.cos(theta), math.sin(theta)
    scale = placement['scale'];x, y = point[0]-px, point[1]-py
    return [px+scale*(c*x-s*y)+tx, py+scale*(s*x+c*y)+ty]


def _rows_placed(rows, placement):
    """Uniformly place authored M/L/C/Q/Z path coordinates, preserving editability."""
    if placement == IDENTITY:
        return deepcopy(rows)
    result = []
    for original in rows:
        row = dict(original)
        def pair(match):
            p = _point((float(match.group(1)), float(match.group(2))), placement)
            return f'{p[0]:.6f} {p[1]:.6f}'
        if re.search(r'[AHVSTahvstmlcqz]', row['path']):
            raise ValueError('Only explicit absolute M/L/C/Q/Z authored paths are supported')
        row['path'] = _PAIR.sub(pair, row['path'])
        row['outline_width'] *= placement['scale']
        result.append(row)
    return result


def _mouth(expression, family):
    s = shape
    if family == 0:
        if expression == 'toothy_grin':
            return [deepcopy(row) for row in r01.opening_caller_f000()
                    if row['name'] in _R01_MOUTH_NAMES]
        if expression != 'small_rounded_speech_open':
            raise ValueError('Unobserved upright caller expression')
        return [
            s('V02 upright rounded speech opening', 'M 331 494 Q 346 489 366 491 Q 363 504 353 510 Q 340 513 334 504 Q 332 500 331 494 Z', 'ink', 30, 'face'),
            s('V02 upright rounded speech tooth edge', 'M 336 494 Q 349 491 360 493 Q 352 496 337 496 Z', 'white', 31, 'face'),
            stroke('V02 upright rounded speech lower lip', 'M 340 516 Q 351 522 361 513', 31.5, 'face', 1.1),
        ]
    if expression in ('wider_toothy_grin', 'toothy_grin'):
        return [
            s('V02 tilted toothy grin opening', 'M 334 490 Q 339 485 347 488 Q 369 491 389 482 Q 397 477 401 482 Q 404 491 397 498 Q 376 505 347 507 Q 335 507 332 501 Q 328 494 334 490 Z', 'ink', 30, 'face'),
            s('V02 tilted toothy grin teeth', 'M 338 491 Q 359 495 392 484 Q 396 488 389 493 L 394 492 Q 392 498 378 500 L 348 503 Q 338 504 335 499 L 342 498 Z', 'white', 31, 'face'),
        ]
    if expression == 'wide_half_open_speech':
        return [
            s('V02 tilted half open speech opening', 'M 333 491 Q 357 492 390 482 Q 398 479 401 482 Q 400 493 393 499 Q 372 504 348 507 Q 337 508 332 502 Q 329 497 333 491 Z', 'ink', 30, 'face'),
            s('V02 tilted half open speech teeth', 'M 337 492 Q 361 495 392 485 Q 385 493 365 497 Q 347 501 337 495 Z', 'white', 31, 'face'),
            s('V02 tilted half open speech tongue glimpse', 'M 350 504 Q 363 500 377 500 L 375 503 L 356 506 Z', 'mouth_tongue', 31.1, 'face'),
        ]
    if expression == 'open_speech_with_tongue':
        return [
            s('V02 tilted open speech opening', 'M 334 490 Q 345 487 358 488 Q 375 487 389 482 Q 397 481 399 486 Q 402 496 392 505 Q 379 511 352 512 Q 339 513 333 506 Q 328 500 334 490 Z', 'ink', 30, 'face'),
            s('V02 tilted open speech teeth', 'M 338 491 Q 357 493 391 485 Q 384 493 370 497 Q 350 500 337 496 Z', 'white', 31, 'face'),
            s('V02 tilted open speech tongue', 'M 348 506 Q 351 501 361 501 L 375 500 Q 380 501 381 506 Q 365 511 348 509 Z', 'mouth_tongue', 31.1, 'face'),
        ]
    if expression == 'rounded_puckered_open':
        return [
            s('V02 tilted puckered speech opening', 'M 349 493 Q 356 487 366 486 Q 376 486 383 489 L 389 489 L 382 496 Q 378 503 370 504 Q 360 504 352 498 L 346 496 Z', 'ink', 30, 'face'),
            s('V02 tilted puckered speech tooth edge', 'M 354 492 Q 365 488 379 490 L 375 492 L 360 493 Z', 'white', 31, 'face'),
            stroke('V02 tilted puckered lower lip', 'M 360 508 Q 370 514 380 505', 31.5, 'face', 1.1),
        ]
    if expression == 'small_rounded_speech_open':
        return [
            s('V02 tilted rounded speech opening', 'M 352 492 Q 361 487 369 488 L 384 488 Q 386 501 374 507 Q 362 511 353 503 Q 347 499 352 492 Z', 'ink', 30, 'face'),
            s('V02 tilted rounded speech tooth edge', 'M 356 492 Q 367 489 379 491 Q 369 495 355 495 Z', 'white', 31, 'face'),
            stroke('V02 tilted rounded lower lip', 'M 358 512 Q 370 517 380 508', 31.5, 'face', 1.1),
        ]
    if expression == 'thin_toothy_smile':
        return [
            s('V02 tilted thin toothy smile opening', 'M 331 493 Q 340 490 354 493 Q 374 495 393 484 L 400 482 Q 397 489 392 492 L 389 491 Q 376 501 357 500 L 345 502 Q 338 501 331 498 L 328 496 Z', 'ink', 30, 'face'),
            s('V02 tilted thin toothy smile teeth', 'M 334 494 Q 355 499 374 494 L 394 486 L 389 492 Q 377 497 355 498 L 344 500 Z', 'white', 31, 'face'),
        ]
    raise ValueError('No authored source mouth exposure '+repr(expression))


_R01_MOUTH_NAMES = frozenset(('V02 caller F0 grin opening', 'V02 caller F0 grin teeth',
    'V02 caller grin left tooth notch', 'V02 caller grin right tooth notch'))


def opening_caller_f008_base():
    """Independent later source pose, canonical F8, without substitutable mouth.

    Visible limbs/collar/head and relaxed free fingers follow the changed
    source silhouette. Offscreen trouser/elbow continuation only prevents a
    fabricated crop edge; no hidden full anatomy or visible foot is claimed.
    """
    s = shape
    rows = [
        s('V02 tilted cropped trousers', 'M 304 783 C 335 808 395 834 435 808 L 438 1100 L 365 1100 L 353 876 Q 349 859 340 856 L 320 1100 L 274 1100 Z', 'grey', 1, 'legs', 6.2),
        s('V02 tilted left trouser light plane', 'M 305 792 C 328 815 349 821 373 826 L 383 865 L 379 1100 L 365 1100 L 353 877 Q 349 860 340 856 L 320 1100 L 281 1100 Z', 'grey_lit', 2, 'legs'),
        s('V02 tilted relaxed hanging hand', 'M 254 742 L 276 750 L 273 778 Q 270 782 266 779 L 266 763 L 264 773 L 264 784 L 269 790 L 266 794 L 261 787 L 258 773 L 258 787 L 262 797 L 258 801 Q 250 789 250 777 Q 249 763 254 742 Z', 'skin_lit', 3, 'free_hand', 2.0),
        stroke('V02 tilted relaxed finger separation', 'M 259 754 Q 260 765 258 775', 3.2, 'free_hand', 1.),
        s('V02 tilted hoodie torso', 'M 312 520 L 284 538 Q 277 541 277 557 L 307 666 L 301 778 Q 304 805 348 821 Q 396 836 436 811 L 450 624 L 435 544 L 416 515 L 400 513 Z', 'red', 5, 'body', 6.6),
        s('V02 tilted hanging sleeve', 'M 284 539 Q 277 541 275 556 L 247 726 Q 244 737 257 745 Q 269 754 282 751 L 302 676 L 303 618 L 300 575 Z', 'red', 5.5, 'free_arm'),
        stroke('V02 tilted hanging sleeve outer edge', 'M 284 539 Q 277 541 275 556 L 247 726 Q 244 737 257 745 Q 269 754 282 751 L 301 682', 5.6, 'free_arm', 6.4),
        s('V02 tilted front hoodie red plane', 'M 373 586 L 396 576 L 401 602 L 420 595 L 447 622 L 435 808 Q 416 822 380 823 L 369 750 L 368 670 Z', 'red_shade', 6, 'body'),
        s('V02 tilted hanging sleeve shadow', 'M 278 568 L 281 616 L 270 682 L 254 736 Q 263 745 276 747 L 289 685 L 291 616 Z', 'red_shade', 6.2, 'free_arm'),
        stroke('V02 tilted hanging sleeve crease', 'M 295 620 Q 295 658 301 681', 7, 'free_arm', 1.2),
        s('V02 tilted visible hood shoulder junction', 'M 396 524 L 422 494 L 434 513 L 437 542 L 419 547 Z', 'red_collar', 9, 'body'),
        s('V02 tilted visible neck', 'M 333 519 L 397 512 L 399 532 Q 385 548 363 552 Q 345 548 337 540 Z', 'skin_lit', 10, 'neck', 4.),
        s('V02 tilted neck side plane', 'M 339 533 Q 351 541 366 541 L 364 549 Q 348 546 341 541 Z', 'skin_shade', 11, 'neck'),
        s('V02 tilted folded hood collar', 'M 313 515 L 320 515 Q 322 532 348 545 Q 372 558 398 532 L 398 520 L 410 511 L 435 536 Q 420 560 392 575 L 344 595 Q 320 582 312 562 Q 304 540 313 515 Z', 'red_collar', 12, 'collar', 3.5),
        s('V02 tilted collar left shadow', 'M 314 520 L 321 520 Q 325 537 346 547 L 351 574 L 339 585 L 330 572 L 330 555 Q 317 543 314 529 Z', 'red_shade', 13, 'collar'),
        s('V02 tilted collar dark throat', 'M 350 545 L 367 550 L 355 576 Z', 'ink', 14, 'collar'),
        s('V02 tilted collar right shadow', 'M 370 553 L 399 537 L 420 525 L 427 540 Q 409 558 382 572 L 350 587 Z', 'red_shade', 14.1, 'collar'),
        stroke('V02 tilted collar fold', 'M 348 594 Q 398 579 434 542', 15, 'collar', 1.6),
        s('V02 tilted screen left ear', 'M 295 458 Q 282 453 287 470 Q 291 486 301 486 L 302 478 Z', 'skin_lit', 20, 'head', 3.),
        s('V02 tilted screen right ear glimpse', 'M 416 432 Q 423 428 426 439 L 431 470 Q 430 482 424 485 Z', 'skin', 20, 'head', 2.8),
        s('V02 tilted threequarter face', 'M 293 409 L 331 401 L 354 408 L 372 398 L 409 395 L 417 444 L 424 482 Q 425 498 399 518 Q 378 535 363 532 Q 330 524 304 507 L 294 467 Z', 'skin', 22, 'head', 4.6),
        s('V02 tilted face left plane', 'M 297 412 L 331 404 L 354 411 L 364 529 Q 332 521 307 504 L 298 465 Z', 'skin_lit', 23, 'head'),
        s('V02 tilted angular crown', 'M 279 389 L 304 350 L 383 338 L 417 367 L 417 426 L 412 438 L 408 396 L 372 398 L 354 408 L 331 401 L 293 410 L 296 441 L 289 443 Z', 'hair', 24, 'head', 6.4),
        s('V02 tilted crown right plane', 'M 376 344 L 413 370 L 413 424 L 408 393 L 371 395 L 354 404 L 350 381 Z', 'hair_shade', 25, 'head'),
        s('V02 tilted left brow', 'M 304 435 Q 321 435 341 431 Q 346 429 348 433 Q 349 436 343 438 L 310 442 L 301 446 Q 299 442 304 435 Z', 'ink', 27, 'face'),
        s('V02 tilted right brow', 'M 374 421 Q 393 416 407 420 L 412 425 Q 412 428 408 426 Q 395 422 376 427 Q 369 428 371 423 Z', 'ink', 27, 'face'),
        s('V02 tilted left weighted eye', 'M 310 446 Q 327 443 346 442 Q 354 442 354 450 Q 355 459 346 463 Q 331 468 320 462 L 317 454 L 310 454 Q 305 451 310 446 Z', 'ink', 28, 'face'),
        s('V02 tilted right weighted eye', 'M 374 436 Q 394 432 408 435 Q 413 436 412 444 L 411 452 Q 397 449 384 455 L 378 457 L 381 452 Q 377 449 377 442 L 371 443 Q 367 440 374 436 Z', 'ink', 28, 'face'),
        s('V02 tilted nose underside', 'M 354 480 Q 365 484 376 477 Q 369 487 354 480 Z', 'ink', 29, 'face'),
        s('V02 tilted raised phone sleeve', 'M 423 490 Q 439 476 458 479 L 474 484 L 558 591 Q 571 612 565 628 Q 560 643 538 642 Q 494 644 449 628 L 428 577 Z', 'red', 40, 'phone_arm'),
        stroke('V02 tilted raised sleeve outer edge', 'M 423 490 Q 439 476 458 479 L 474 484 L 558 591 Q 571 612 565 628 Q 560 643 538 642 Q 494 644 449 628', 40.1, 'phone_arm', 6.4),
        s('V02 tilted raised sleeve red plane', 'M 454 484 L 471 489 L 549 593 Q 561 613 556 628 Q 552 636 533 638 L 520 638 L 514 617 L 479 556 Z', 'red_shade', 41, 'phone_arm'),
        s('V02 tilted shoulder elbow taper', 'M 422 490 L 427 489 Q 456 548 476 601 L 470 590 Q 439 542 422 490 Z', 'ink', 42, 'phone_arm'),
    ]
    held_phone_hand = [row for row in r01.opening_caller_f000() if row['group'] == 'phone_hand']
    rows.extend(_rows_placed(held_phone_hand, PHONE_F008_FROM_F000))
    return rows


def exposure_at(frame):
    if type(frame) is not int or not 0 <= frame <= 29:
        raise ValueError('Caller exposure requires an integer source frame0–29')
    return next(deepcopy(row) for row in _data()['exposure_holds'] if row['start'] <= frame <= row['end'])


def rows_at(frame):
    exposure = exposure_at(frame)
    if frame == 0:
        return r01.opening_caller_f000()
    family = 0 if frame < 8 else 8
    if family == 0:
        rows = [row for row in r01.opening_caller_f000() if row['name'] not in _R01_MOUTH_NAMES]
    else:
        rows = opening_caller_f008_base()
    rows += _mouth(exposure['mouth'], family)
    return _rows_placed(rows, _data()['placements'][frame])


def get_pose_spec(shot_id, frame):
    if shot_id != 'V02_S01' or type(frame) is not int or not 0 <= frame <= 29:
        return None
    # Preserve the actual rendered F0 contract and editable row values exactly.
    if frame == 0:
        return r01.get_pose_spec(shot_id, frame)
    spec = deepcopy(r01.get_pose_spec('V02_S01', 0))
    placement = deepcopy(_data()['placements'][frame]);family = 0 if frame < 8 else 8
    exposure = exposure_at(frame)
    family_phone = IDENTITY if family == 0 else PHONE_F008_FROM_F000
    def placed(point):
        return _point(point, placement)
    def phone(point):
        return placed(_point(point, family_phone))
    if family == 8:
        spec.update({'head_pivot': [363., 532.], 'body_pivot': [366., 819.],
            'eye_centres_canvas': {'screen_left': [336., 454.], 'screen_right': [396., 444.]},
            'head_landmarks_canvas': {'crown': [344., 344.], 'chin': [363., 532.], 'neck': [363., 550.]},
            'anatomical_landmarks_canvas': {'phone_shoulder': [430., 529.], 'phone_elbow': [537., 618.],
                'phone_wrist': _point([441., 489.5], family_phone),
                'free_shoulder': [286., 550.], 'free_elbow': [268., 663.], 'free_wrist': [265., 750.]}})
    spec['head_pivot'] = placed(spec['head_pivot']);spec['body_pivot'] = placed(spec['body_pivot'])
    for field in ('eye_centres_canvas', 'head_landmarks_canvas', 'anatomical_landmarks_canvas'):
        spec[field] = {name: placed(point) for name, point in spec[field].items()}
    contacts = r01.get_pose_spec('V02_S01', 0)['contact_landmarks_canvas']
    spec['contact_landmarks_canvas'] = {name: phone(point) if name.startswith('phone_') else placed([265., 750.] if family == 8 else point) for name, point in contacts.items()}
    registration = spec['phone_prop_registration']
    registration['observed_visible_case_quad_canvas'] = [phone(p) for p in registration['observed_visible_case_quad_canvas']]
    registration['phone_ear_contact_candidate_canvas'] = phone(registration['phone_ear_contact_candidate_canvas'])
    registration['native_center_canvas_from_F0_426_464_5'] = phone([426., 464.5])
    registration['source_similarity_from_F0'] = {'family_transform': deepcopy(family_phone), 'within_hold_placement': deepcopy(placement),
        'composition_order': 'family_transform_then_within_hold_placement',
        'native_camera_Z_rotation_delta_degrees': -(family_phone['rotation_degrees']+placement['rotation_degrees']),
        'native_uniform_scale_multiplier': family_phone['scale']*placement['scale'],
        'phone_case_and_contact_markers_must_share_transform': True}
    registration['native_registration_status'] = 'ACTUAL_F0_LICENSED_PROP_TRANSFORM_MUST_FOLLOW_THIS_SOURCE_SIMILARITY_AND_RECHECK_RAYS'
    spec.update({'factory': partial(rows_at, frame), 'drawing_id': 'v02_passenger_opening_r02_'+('upright' if family == 0 else 'tilted')+'_'+exposure['mouth'],
        'reference_frame': family, 'frames': [0, 29], 'palette': dict(PALETTE),
        'view': 'standing_front_threequarter_phone_at_screen_right_ear_'+('upright' if family == 0 else 'tilted'),
        'expression': 'weighted_open_eyes_'+exposure['mouth'],
        'source_exposure_hold': exposure, 'source_family_placement': placement,
        'placement_evidence': {'source_sha256': SOURCE_SHA256, 'data_sha256': DATA_SHA256, 'frame': frame,
            'all30_visible_body_and_head_frames_actually_viewed': True, 'pose_change_at_frame': 8,
            'method': 'measured uniform similarity inside two separately authored observed source pose families'},
        'measured_placement': deepcopy(IDENTITY),
        'canvas_placement_baked_into_returned_editable_paths_and_markers': True,
        'do_not_apply_source_family_placement_twice': True,
        'held_phone_hand_reused_as_rigid_view': family == 8,
        'warning': 'Authored source exposure candidate. F0 delegates frozen R01 exactly. Later native phone must follow declared two-stage similarity and actual native case rays; review all30 native frames includingF7→8. No source-pixel production art, hidden full3D anatomy, final actor or film acceptance is claimed.'})
    return spec
