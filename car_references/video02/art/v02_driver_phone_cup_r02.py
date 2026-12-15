"""S05 source-held anime driver drawings, F102–126.

F126 delegates exactly to the frozen R01 master. Earlier source exposures use
an independently authored early face/fringe, visible cup grips and cup arm.
Only genuinely shared R01 shirt, phone hand and final head/body components are
reused. Actual native phone/cup geometry and cabin occlusion remain required.
No source raster, image mask, V01 scene or hidden full-body anatomy is added.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import json
import math
import re

from .artwork_r01 import shape, stroke
from . import v02_driver_phone_cup_r01 as master

REVISION = 'CAR_V02_DRIVER_S05_CUP_EXPOSURES_R02_NATIVE_REVIEW_PENDING'
SOURCE_SHA256 = master.SOURCE_SHA256
TRACKS_PATH = Path(__file__).with_name('V02_DRIVER_S05_TRACKS_R02.json')
CANVAS = master.CANVAS
PALETTE = master.PALETTE


def _tracks():
    data = json.loads(TRACKS_PATH.read_text(encoding='utf-8'))
    if data['source_sha256'] != SOURCE_SHA256:
        raise ValueError('S05 source track does not match its independently authored drawings')
    return data


def _similarity(point, placement):
    x, y = map(float, point)
    px, py = placement['pivot_canvas']
    scale = placement['scale']
    a = math.radians(placement['rotation_degrees'])
    c, s = math.cos(a), math.sin(a)
    tx, ty = placement['translation_canvas']
    return [px + scale*(c*(x-px)-s*(y-py)) + tx,
            py + scale*(s*(x-px)+c*(y-py)) + ty]


def _place_path(path, placement):
    tokens = re.findall(r'[MLCQZ]|[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?', path)
    output = []
    index = 0
    while index < len(tokens):
        if tokens[index] in ('M', 'L', 'C', 'Q', 'Z'):
            output.append(tokens[index])
            index += 1
        else:
            if index+1 >= len(tokens) or tokens[index+1] in ('M', 'L', 'C', 'Q', 'Z'):
                raise ValueError('Source-derived curve must contain complete editable XY pairs')
            x, y = _similarity((tokens[index], tokens[index+1]), placement)
            output.extend((f'{x:.6f}', f'{y:.6f}'))
            index += 2
    return ' '.join(output)


def _place_rows(rows, placement):
    if placement == {'scale':1., 'rotation_degrees':0.,
                     'translation_canvas':[0.,0.], 'pivot_canvas':[0.,0.]}:
        return [dict(row) for row in rows]
    return [dict(row, path=_place_path(row['path'], placement),
                 outline_width=row['outline_width']*placement['scale']) for row in rows]


def _translate(rows, x, y):
    return _place_rows(rows, {'scale':1., 'rotation_degrees':0.,
                             'translation_canvas':[x,y], 'pivot_canvas':[0.,0.]})


def _early_head():
    """Visible earlier three-quarter head; the native cup conceals the mouth.

    The crown/ponytail upper cap is shared where its source contour matches.
    Face, front fringe, visible eye and back-hair silhouette are separate
    curves. No hidden left iris or hidden mouth expression is asserted.
    """
    s = shape
    cap = [dict(row) for row in master.driver_phone_cup_f126()
           if row['name'] == 'V02 driver rear tied hair upper silhouette']
    return cap + [
        s('V02 early driver back hair outer silhouette', 'M 265 307 Q 246 315 231 339 L 216 327 L 229 347 Q 209 375 202 420 Q 196 466 174 493 L 196 482 L 192 503 L 215 487 L 211 512 L 234 484 L 245 507 L 258 478 L 281 500 L 296 523 L 329 533 Q 354 542 376 538 Q 390 524 395 482 L 416 505 L 412 478 L 431 473 L 434 517 L 441 477 L 457 469 L 449 450 L 455 446 L 443 426 L 441 387 L 473 392 Q 452 383 441 367 L 418 336 L 389 308 Z', 'hair_back', 9, 'head', 1.1),
        s('V02 early driver left back hair plane', 'M 251 324 Q 219 354 213 399 L 207 451 L 188 485 L 206 474 L 201 493 L 225 468 L 233 426 L 251 379 Z', 'hair_dark', 9.1, 'head'),
        s('V02 early driver right back hair plane', 'M 392 341 Q 430 371 439 412 L 437 456 L 449 465 L 431 451 L 433 500 L 418 463 L 396 447 Z', 'hair_shadow', 9.2, 'head'),
        s('V02 early driver right ear glimpse', 'M 373 441 Q 386 438 388 450 Q 389 465 378 477 L 370 467 Z', 'skin_shade', 20.1, 'head', .7),
        s('V02 early driver visible threequarter face', 'M 255 412 L 275 391 Q 294 379 315 390 L 361 408 L 382 435 L 379 468 Q 375 492 349 509 Q 326 525 307 534 Q 285 523 267 508 Q 250 491 248 465 L 249 437 Z', 'skin_face', 22, 'head', 1.),
        s('V02 early driver partial left white above cup', 'M 242 438 Q 257 431 276 442 L 277 462 L 245 465 Q 240 452 242 438 Z', 'eye_white', 24, 'face'),
        s('V02 early driver visible right white eye', 'M 327 440 Q 348 430 373 435 L 376 460 Q 369 473 332 470 Q 324 457 327 440 Z', 'eye_white', 24, 'face'),
        s('V02 early driver visible right iris border', 'M 341 440 Q 356 436 364 446 Q 370 455 365 468 L 340 470 Q 334 457 341 440 Z', 'iris_deep', 24.1, 'face'),
        s('V02 early driver visible right blue iris', 'M 343 444 Q 355 441 361 449 L 365 459 L 362 468 L 342 468 Q 338 457 343 444 Z', 'iris', 24.2, 'face'),
        s('V02 early driver right lower iris light', 'M 341 460 Q 352 463 365 458 L 362 467 Q 350 471 342 468 Z', 'iris_light', 24.3, 'face'),
        s('V02 early driver visible oval eye glint', 'M 341 457 C 335 456 330 461 331 466 C 334 471 344 468 345 462 C 345 459 344 458 341 457 Z', 'eye_glint', 24.4, 'face'),
        s('V02 early driver left upper lash glimpse', 'M 239 438 Q 256 430 275 437 L 281 443 L 274 440 Q 256 434 242 443 L 241 449 Z', 'ink', 25, 'face'),
        s('V02 early driver right upper lash', 'M 325 439 Q 346 429 372 432 L 379 440 L 373 437 Q 349 433 330 443 L 326 447 Z', 'ink', 25, 'face'),
        stroke('V02 early driver right lower eye contour', 'M 332 470 Q 354 474 373 464', 25.1, 'face', .6),
        stroke('V02 early driver left brow glimpse', 'M 241 414 Q 254 416 267 423', 26, 'face', 1.),
        stroke('V02 early driver right brow glimpse', 'M 330 413 Q 348 404 364 406', 26, 'face', 1.),
        s('V02 early driver authored front crown and fringe', 'M 224 350 Q 241 319 271 305 L 286 302 L 266 296 Q 292 290 310 307 L 342 291 L 337 307 Q 374 304 403 322 Q 423 339 436 368 Q 450 386 472 392 Q 459 398 440 389 Q 442 420 451 439 Q 434 436 417 421 Q 432 450 455 468 Q 438 467 424 457 Q 425 486 432 517 Q 420 499 409 472 Q 393 458 382 438 L 367 411 Q 350 399 329 383 Q 340 413 341 427 Q 326 420 313 407 Q 299 393 294 370 L 285 397 L 276 420 L 272 431 L 267 409 L 257 426 L 257 411 L 248 431 L 245 446 L 239 468 L 235 488 L 233 462 L 222 486 L 220 466 L 199 497 Q 207 479 208 461 L 209 422 L 218 383 Z', 'hair', 30, 'head', 1.1),
        s('V02 early driver left fringe shadow plane', 'M 225 373 L 239 379 L 239 402 L 246 392 L 240 428 L 233 453 L 223 479 L 225 449 L 212 478 L 214 435 L 216 407 Z', 'hair_shadow', 30.2, 'head'),
        s('V02 early driver right fringe warm plane', 'M 357 375 L 384 380 L 397 374 Q 414 398 436 426 L 445 436 Q 421 429 403 410 L 389 393 L 402 421 Q 419 447 441 461 L 425 455 Q 397 432 382 407 Z', 'hair_bang', 30.2, 'head'),
        s('V02 early driver central fringe shadow', 'M 295 369 Q 307 397 325 414 L 336 426 Q 317 417 305 400 L 294 379 L 282 404 L 274 423 L 280 402 Z', 'hair_shadow', 30.3, 'head'),
        stroke('V02 early driver central crown part', 'M 287 347 Q 291 344 299 350', 31, 'head', .7),
        stroke('V02 early driver fringe separations', 'M 308 362 Q 310 391 335 418 M 269 372 L 256 412 M 345 378 Q 365 391 382 412', 31.1, 'head', .8),
        s('V02 early driver left angular hair highlight', 'M 225 366 L 226 379 L 221 389 L 229 380 L 236 386 L 253 387 L 276 384 L 249 384 L 238 378 L 235 382 L 233 374 Z', 'hair_highlight', 32, 'head'),
        s('V02 early driver right angular hair highlight', 'M 334 375 L 375 375 L 373 367 L 391 380 L 388 366 L 409 385 L 411 399 L 399 390 L 388 384 L 391 390 L 373 381 L 350 379 Z', 'hair_highlight', 32.1, 'head'),
    ]


def _early_cup_rows(lowered=False):
    """The two observed early cup holds; forearm elbow stays at its source seat-side position."""
    s = shape
    dx, dy = (-4.,11.) if lowered else (0.,0.)
    fingers = [
        s('V02 early driver cup palm behind body', 'M 213 487 Q 198 491 192 508 Q 186 529 192 548 L 202 568 L 216 586 L 238 592 L 249 567 L 243 521 L 237 487 Z', 'skin', 34, 'cup_palm_back', .9),
        s('V02 early driver cup upper curled index', 'M 214 480 L 220 475 Q 226 476 223 483 L 218 487 L 234 482 Q 241 483 237 490 L 225 497 L 213 502 L 204 512 L 194 512 Q 196 498 204 489 Z', 'skin', 35, 'cup_hand', .9),
        s('V02 early driver cup middle curled fingers', 'M 194 513 Q 211 506 229 509 Q 238 511 232 519 Q 226 525 211 526 L 204 531 L 194 537 L 188 534 Q 186 526 194 513 Z', 'skin', 35.2, 'cup_hand', .9),
        s('V02 early driver cup lower visible thumb', 'M 190 540 Q 202 533 214 535 Q 222 536 218 543 L 207 549 Q 197 551 199 556 L 205 559 Q 210 567 204 570 Q 196 571 190 562 Q 184 551 190 540 Z', 'skin', 35.4, 'cup_hand', .9),
        stroke('V02 early driver cup middle finger fold', 'M 211 514 Q 219 515 227 513', 35.5, 'cup_hand', .5),
    ]
    wrist_x, wrist_y = 249+dx, 599+dy
    rows = [
        s('V02 early driver raised cup forearm', f'M {207+dx} {563+dy} Q {213+dx} {577+dy} {224+dx} {586+dy} Q {242+dx} {588+dy} {wrist_x} {wrist_y} Q {255+dx} {606+dy} {252+dx} {623+dy} L 250 683 L 260 680 L 250 718 Q 244 738 229 747 L 216 741 Q 203 725 193 704 L 204 659 L {214+dx} {618+dy} Q {220+dx} {604+dy} {216+dx} {595+dy} L {198+dx} {575+dy} Z', 'skin', 3, 'cup_arm', 1.),
    ]
    return rows + _translate(fingers,dx,dy)


def _intermediate_cup_rows():
    """Actual F119–121 lowered intermediate grip, distinct from F126."""
    s = shape
    return [
        s('V02 intermediate driver cup forearm', 'M 174 642 L 194 649 L 220 663 L 242 679 L 253 715 Q 254 738 238 747 Q 229 754 220 749 Q 206 738 196 715 L 185 683 L 167 657 Z', 'skin', 3, 'cup_arm', 1.),
        s('V02 intermediate driver cup palm behind body', 'M 185 561 Q 169 565 163 583 Q 157 604 158 626 L 167 649 L 188 658 L 213 628 L 218 577 Z', 'skin', 34, 'cup_palm_back', .9),
        s('V02 intermediate driver cup upper curled index', 'M 183 562 Q 188 555 196 555 Q 203 556 199 563 L 191 570 L 179 576 L 168 585 L 166 576 Q 169 567 183 562 Z', 'skin', 35, 'cup_hand', 1.),
        s('V02 intermediate driver cup second curled finger', 'M 166 582 Q 180 574 194 574 Q 202 575 199 582 Q 195 589 181 591 L 173 596 L 169 608 L 158 610 Q 157 596 166 582 Z', 'skin', 35.1, 'cup_hand', 1.),
        s('V02 intermediate driver cup middle curled finger', 'M 158 606 Q 174 602 185 607 Q 195 612 190 619 Q 185 623 176 619 L 166 617 L 169 626 L 159 636 L 152 628 Q 150 615 158 606 Z', 'skin', 35.2, 'cup_hand', 1.),
        s('V02 intermediate driver cup lower visible thumb', 'M 156 632 Q 165 628 175 634 Q 182 638 178 644 Q 175 650 166 646 L 160 645 L 162 651 L 157 654 Q 148 651 149 643 Q 149 636 156 632 Z', 'skin', 35.4, 'cup_hand', 1.),
        stroke('V02 intermediate driver cup middle nail fold', 'M 175 608 Q 178 614 184 614', 35.5, 'cup_hand', .5),
        stroke('V02 intermediate driver cup thumb nail fold', 'M 167 635 Q 171 641 176 640', 35.5, 'cup_hand', .5),
    ]


def _head_hold(frame):
    return next(row for row in _tracks()['head_holds'] if row['frames'][0] <= frame <= row['frames'][1])


def _cup_hold(frame):
    return next(row for row in _tracks()['cup_holds'] if row['frames'][0] <= frame <= row['frames'][1])


def drawing_rows(frame):
    if type(frame) is not int or not 102 <= frame <= 126:
        raise ValueError('S05 source exposure frame must be an integer102–126')
    if frame == 126:
        return master.driver_phone_cup_f126()
    if frame <= 118:
        shared = []
        for row in master.driver_phone_cup_f126():
            group = row['group']
            if group in ('head','face','cup_arm','cup_hand','cup_palm_back'):
                continue
            dx,dy = (-11.,-2.) if group in ('phone_arm','phone_hand') else (-8.,0.) if group == 'legs' else (-10.,0.)
            shared += _translate([row],dx,dy)
        rows = shared + _early_head() + _early_cup_rows(frame >= 117)
    else:
        rows = master.driver_phone_cup_f126()
        if frame <= 121:
            rows = [row for row in rows if row['group'] not in ('cup_arm','cup_hand','cup_palm_back')] + _intermediate_cup_rows()
    hold = _head_hold(frame)
    placement = hold['placement']
    placed = []
    for row in rows:
        placed += _place_rows([row],placement) if row['group'] in ('head','face') else [dict(row)]
    return master._separate_strokes(placed)


def get_pose_spec(shot_id, frame):
    if shot_id != 'V02_S05' or type(frame) is not int or not 102 <= frame <= 126:
        return None
    if frame == 126:
        return master.get_pose_spec(shot_id,frame)
    spec = deepcopy(master.get_pose_spec('V02_S05',126))
    head_hold = _head_hold(frame)
    cup_hold = _cup_hold(frame)
    early = frame <= 118
    spec.update({
        'factory':lambda: drawing_rows(frame),
        'drawing_id':f'v02_driver_s05_r02_{head_hold["id"]}_{cup_hold["id"]}_f{frame}',
        'reference_frame':head_hold['reference_frame'],
        'frames':[102,125],
        'source_frame':frame,
        'exposure':{'head_hold':head_hold['id'],'head_frames':head_hold['frames'],
                    'cup_hold':cup_hold['id'],'cup_frames':cup_hold['frames'],
                    'mouth':'NATIVE_CUP_OCCLUDED_NOT_INFERRED' if early else 'quiet_closed_smile',
                    'eye_visibility':'right_blue_eye_open_left_iris_cup_occluded' if early else 'both_blue_eyes_open'},
        'view':'seated_early_threequarter_cup_at_mouth' if early else 'seated_front_threequarter_lowering_cup',
        'expression':'visible_right_blue_eye_open_mouth_hidden_by_cup' if early else 'blue_open_eyes_quiet_closed_smile',
        'head_pivot':_similarity([307.,534.] if early else [322.,532.],head_hold['placement']),
        'body_pivot':[319.,768.] if early else [329.,768.],
        'eye_centres_canvas':{'screen_right':_similarity([350.,454.],head_hold['placement'])} if early else {key:_similarity(value,head_hold['placement']) for key,value in spec['eye_centres_canvas'].items()},
        'head_landmarks_canvas':{key:_similarity(value,head_hold['placement']) for key,value in ({'crown':[319.,259.],'chin':[307.,534.],'neck':[313.,544.]} if early else spec['head_landmarks_canvas']).items()},
        'native_display_gradients':deepcopy(master.DISPLAY_GRADIENTS),
        'native_gradient_helper':'car_references.characters.v02_driver_gradient_r02.apply',
        'native_gradient_canvas_similarity':deepcopy(head_hold['placement']),
        'measured_placement':{'scale':1.,'rotation_degrees':0.,'translation_canvas':[0.,0.],'pivot_canvas':[0.,0.]},
        'placement_already_applied_to_paths_and_markers_once':True,
        'head_placement_source_evidence':head_hold['evidence'],
        'required_native_occlusion':spec['required_native_occlusion'] + (['early_cup_body_before_hidden_left_iris_nose_and_mouth'] if early else []),
        'warning':'S05 R02 observed held drawings; returned paths and markers are already placed exactly once. Actual cup and licensed phone must follow this frame-specific registration and pass native surface contact/occlusion. Source rasters appear only in private QA. F126 delegates frozenR01 unchanged; no image/contact/motion acceptance is inferred.',
    })
    if early:
        spec['contact_landmarks_canvas']['phone_thumb_pad'] = [326.,697.]
        spec['contact_landmarks_canvas']['phone_index_edge'] = [284.,720.]
        spec['anatomical_landmarks_canvas'].update({'cup_shoulder':[259.,554.],
            'cup_elbow':[226.,738.],'cup_wrist':cup_hold['cup_wrist_canvas'],
            'phone_shoulder':[419.,556.],'phone_elbow':[467.,768.],'phone_wrist':[411.,753.]})
        spec['native_prop_registration']['phone']['observed_back_case_quad_canvas'] = deepcopy(_tracks()['early_phone_back_case_quad_canvas'])
    else:
        spec['anatomical_landmarks_canvas']['cup_wrist'] = cup_hold['cup_wrist_canvas']
    for name,point in cup_hold['contact_markers_canvas'].items():
        spec['contact_landmarks_canvas'][name] = list(point)
    cup = spec['native_prop_registration']['cup']
    cup['observed_outer_quad_canvas'] = deepcopy(cup_hold['outer_quad_canvas'])
    cup['rim_endpoints_canvas'] = deepcopy(cup_hold['rim_endpoints_canvas'])
    cup['bottom_centre_canvas'] = deepcopy(cup_hold['bottom_centre_canvas'])
    cup['observed_hold'] = cup_hold['id']
    spec['native_visual_pass'] = False
    spec['native_contact_pass'] = False
    spec['native_motion_pass'] = False
    return spec
