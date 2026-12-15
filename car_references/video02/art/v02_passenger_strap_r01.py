"""Observed V02 S07 reach and strap grips as editable native curve artwork.

Three visible body families and eight expression exposures cover F150–174.
The webbing is a separate native surface: no belt, seat, car, mask or source
pixel is baked into this artwork. Contact markers are candidates until the
native ribbon and cabin have been fitted and their actual rays reviewed.
The settled head uses one measured uniform transform of the frontal drawing.
"""
from __future__ import annotations
from copy import deepcopy
from functools import partial
import hashlib, json, math, re
from pathlib import Path
from .artwork_r01 import shape, stroke

REVISION = 'CAR_V02_PASSENGER_STRAP_R01_SOURCE25_NATIVE_PENDING'
SOURCE_SHA256 = 'e2dae0b453dad537dc5bcff0ef87b1f383dec882cb08cb80776433eaa86528f6'
DATA_SHA256 = '9821fed6a9ce4a8c19e3971a80226188edb4e5c208a2a10acf2aeec963b0ec86'
CANVAS = (540, 960)
PALETTE = {
    'ink': '000000', 'skin': 'D8A48D', 'skin_warm': 'DE967D',
    'skin_light': 'D8A28A', 'hand': 'D7A28C', 'hand_lit': 'DDB79E',
    'hair': '2F1911', 'hair_shade': '26130A',
    'red': 'D72900', 'red_shade': 'C30F00', 'red_lit': 'D82A00',
    'grey': '595959', 'grey_lit': '6C6C6C', 'white': 'F5F5F3',
    'tongue': 'C02000',
}
IDENTITY = {'scale': 1., 'rotation_degrees': 0.,
            'translation_canvas': [0., 0.], 'pivot_canvas': [0., 0.]}
_PAIR = re.compile(r'(-?(?:\d+(?:\.\d*)?|\.\d+))\s+(-?(?:\d+(?:\.\d*)?|\.\d+))')
_DATA = None


def _data():
    global _DATA
    if _DATA is None:
        raw = Path(__file__).with_name('V02_PASSENGER_STRAP_TRACKS_R01.json').read_bytes()
        if hashlib.sha256(raw).hexdigest() != DATA_SHA256:
            raise ValueError('Observed S07 exposure data changed')
        data = json.loads(raw)
        if data['source_sha256'] != SOURCE_SHA256 or data['frames'] != list(range(150, 175)):
            raise ValueError('Wrong V02 S07 source scope')
        if [f for e in data['exposures'] for f in range(e['start'], e['end'] + 1)] != data['frames']:
            raise ValueError('S07 exposures must cover every frame once')
        _DATA = data
    return _DATA


def point(p, t):
    px, py = t['pivot_canvas']; tx, ty = t['translation_canvas']
    a = math.radians(t['rotation_degrees']); c, s = math.cos(a), math.sin(a)
    x, y = p[0] - px, p[1] - py
    return [px + t['scale'] * (c*x - s*y) + tx,
            py + t['scale'] * (s*x + c*y) + ty]


def placed(rows, t):
    out = []
    for row in rows:
        q = deepcopy(row)
        if re.search(r'[AHVSTahvstmlcqz]', q['path']) or q['path'].count('M') != 1:
            raise ValueError('Editable rows must be connected absolute M/L/C/Q/Z')
        def sub(m):
            p = point((float(m[1]), float(m[2])), t)
            return f'{p[0]:.6f} {p[1]:.6f}'
        q['path'] = _PAIR.sub(sub, q['path'])
        q['outline_width'] *= t['scale']
        out.append(q)
    return out


def _legs():
    s = shape
    return [
        s('S07 seated cropped trousers', 'M 237 910 L 377 840 Q 428 799 474 802 L 567 818 L 621 1014 L 620 1100 L 331 1100 L 256 1002 Z', 'grey', 1, 'legs', 7.),
        s('S07 near thigh light plane', 'M 330 864 Q 368 844 402 836 Q 418 837 412 856 L 407 875 Q 400 883 411 898 L 501 981 L 540 1017 L 471 1028 L 363 925 Q 334 898 330 884 Z', 'grey_lit', 2, 'legs'),
        s('S07 inner bent-leg edge', 'M 410 872 Q 400 883 409 898 L 541 1017 L 557 1005 L 419 884 Z', 'ink', 2.5, 'legs'),
    ]


def _angle_mouth(mouth):
    s = shape
    if mouth == 'speech_small':
        return [
            s('Reach small speech opening', 'M 291 440 Q 313 432 337 437 Q 339 447 329 456 Q 317 468 299 453 Q 293 448 291 440 Z', 'ink', 30, 'face'),
            s('Reach small speech teeth', 'M 297 441 Q 316 436 333 439 Q 324 443 304 445 Z', 'white', 31, 'face'),
            stroke('Reach lower lip', 'M 306 468 Q 319 472 330 462', 31.2, 'face', 1.2),
        ]
    if mouth == 'clenched':
        t = {'scale': .94, 'rotation_degrees': -1.0,
             'translation_canvas': [25., -1.], 'pivot_canvas': [282., 440.]}
        return placed(_front_mouth('clenched'), t)
    raise ValueError('Unobserved reach mouth')


def _head_angle(mouth):
    s = shape
    return [
        s('Reach visible left ear', 'M 202 363 Q 181 359 184 381 Q 187 398 199 405 L 209 397 Z', 'skin', 20, 'head', 5.),
        s('Reach three-quarter face', 'M 219 298 L 292 300 L 319 311 L 341 302 L 382 304 L 380 339 L 373 405 L 364 445 Q 352 474 321 493 Q 302 494 278 479 L 235 454 Q 210 440 204 425 L 197 404 L 200 373 L 210 360 L 207 337 L 219 298 Z', 'skin', 22, 'head', 5.7),
        s('Reach warm cheek plane', 'M 222 301 L 242 301 L 242 324 Q 246 334 268 340 L 294 345 Q 309 351 307 368 L 303 390 Q 294 406 263 400 L 233 396 L 233 419 L 242 440 L 278 477 Q 255 465 235 453 Q 211 438 207 423 L 200 401 L 203 373 L 212 363 L 219 362 Z', 'skin_warm', 23, 'head'),
        s('Reach lit cheek plane', 'M 239 385 Q 260 391 287 383 L 298 392 Q 299 402 272 401 L 246 397 Z', 'skin_light', 23.1, 'head'),
        s('Reach angular hair', 'M 182 260 L 228 213 L 362 211 L 396 268 L 387 302 L 382 342 L 379 307 L 341 303 L 319 312 L 292 302 L 220 301 L 220 343 L 209 341 L 210 357 L 198 357 L 193 337 Z', 'hair', 24, 'head', 7.),
        s('Reach left hair shadow', 'M 186 260 L 230 218 L 246 255 L 238 293 L 219 294 L 215 335 L 204 333 L 205 351 L 197 352 L 192 319 Z', 'hair_shade', 25, 'head'),
        s('Reach left weighted brow', 'M 231 351 L 250 344 Q 276 350 298 351 Q 304 351 304 357 Q 303 362 296 361 L 246 356 L 231 357 Q 226 357 231 351 Z', 'ink', 27, 'face'),
        s('Reach right weighted brow', 'M 341 336 Q 362 333 376 338 L 381 344 Q 380 349 375 346 Q 361 342 341 345 Q 335 345 338 339 Z', 'ink', 27, 'face'),
        s('Reach left weighted eye', 'M 237 364 Q 264 361 298 366 Q 302 367 300 372 L 285 373 Q 287 389 274 390 L 247 389 Q 232 388 232 377 Q 232 369 237 364 Z', 'ink', 28, 'face'),
        s('Reach right weighted eye', 'M 334 363 Q 347 361 367 363 Q 371 364 368 370 L 360 370 L 360 381 L 369 389 Q 355 385 346 387 L 335 391 L 338 384 Q 329 383 329 375 Q 329 368 334 363 Z', 'ink', 28, 'face'),
        stroke('Reach nose bridge', 'M 329 382 Q 329 398 336 412 L 332 418', 29, 'face', 1.1),
        s('Reach nose underside', 'M 311 424 Q 323 430 335 423 Q 326 433 317 430 Z', 'ink', 29.1, 'face'),
    ] + _angle_mouth(mouth)


def _front_mouth(mouth):
    s = shape
    if mouth == 'clenched':
        return [
            s('Front clenched speech opening', 'M 233 420 Q 239 411 249 416 Q 273 439 286 435 Q 305 437 323 416 Q 331 413 333 423 L 332 445 Q 334 452 326 454 L 247 458 Q 230 456 229 447 Q 226 434 233 420 Z', 'ink', 30, 'face'),
            s('Front clenched teeth', 'M 240 421 Q 264 441 286 438 Q 308 440 325 422 L 325 438 L 315 444 L 326 443 L 326 448 Q 288 451 243 451 L 238 446 L 246 445 L 239 441 Q 234 432 240 421 Z', 'white', 31, 'face'),
            stroke('Front clenched lower lip', 'M 267 465 Q 281 461 296 465', 31.2, 'face', 1.5),
        ]
    if mouth == 'speech_wide':
        return [
            s('Front wide speaking opening', 'M 238 430 Q 242 423 250 426 Q 273 438 291 435 Q 310 433 324 423 Q 332 418 333 431 Q 330 451 317 461 Q 302 469 270 466 Q 246 465 237 450 Q 231 440 238 430 Z', 'ink', 30, 'face'),
            s('Front wide speaking teeth', 'M 243 431 Q 271 447 295 442 Q 312 439 327 427 Q 326 439 313 446 Q 290 456 260 446 L 244 440 Z', 'white', 31, 'face'),
            s('Front wide speaking tongue', 'M 259 451 Q 274 454 300 453 L 303 462 Q 279 465 260 460 Z', 'tongue', 31.1, 'face'),
            stroke('Front speaking lower lip', 'M 274 476 Q 288 473 302 476', 31.2, 'face', 1.0),
        ]
    if mouth == 'quiet':
        return [
            stroke('Front quiet mouth', 'M 252 446 Q 285 452 320 441', 30, 'face', 3.7),
            stroke('Front quiet lower lip', 'M 272 459 Q 286 455 303 459', 31, 'face', 1.7),
        ]
    if mouth == 'speech_round':
        return [
            s('Front rounded speech opening', 'M 255 435 Q 277 422 304 432 Q 311 435 306 443 Q 298 458 281 459 Q 264 455 255 445 Q 249 439 255 435 Z', 'ink', 30, 'face'),
            s('Front rounded tooth edge', 'M 259 435 Q 280 429 302 434 Q 297 439 281 439 L 262 438 Z', 'white', 31, 'face'),
            stroke('Front rounded lower lip', 'M 270 469 Q 282 473 294 467', 31.2, 'face', 1.4),
        ]
    raise ValueError('Unobserved frontal mouth')


def _front_eyes(mode):
    s = shape
    rows = []
    if mode == 'straight':
        rows += [
            s('Front straight left brow', 'M 203 348 L 224 342 Q 245 347 267 348 Q 272 349 271 354 Q 269 357 262 356 L 204 354 Q 197 354 203 348 Z', 'ink', 27, 'face'),
            s('Front straight right brow', 'M 311 336 Q 335 333 355 338 L 363 343 Q 365 348 358 346 Q 336 342 312 344 Q 306 344 308 339 Z', 'ink', 27, 'face'),
        ]
    elif mode == 'blink':
        rows += [
            s('Front blink left brow', 'M 203 348 Q 232 348 267 349 Q 272 350 270 354 Q 269 357 263 356 L 204 355 Q 198 354 203 348 Z', 'ink', 27, 'face'),
            s('Front blink right brow', 'M 310 333 Q 333 343 356 347 Q 363 348 362 353 Q 360 356 354 354 Q 328 349 307 340 Q 303 337 305 333 Q 307 331 310 333 Z', 'ink', 27, 'face'),
        ]
    else:
        rows += [
            s('Front worried left brow', 'M 203 348 Q 230 348 263 343 Q 270 342 270 347 Q 270 351 264 352 Q 234 358 203 355 Q 196 354 199 351 Z', 'ink', 27, 'face'),
            s('Front worried right brow', 'M 310 333 Q 333 343 356 347 Q 363 348 362 353 Q 360 356 354 354 Q 328 349 307 340 Q 303 337 305 333 Q 307 331 310 333 Z', 'ink', 27, 'face'),
        ]
    if mode == 'blink':
        return rows + [
            s('Front closed blink left eye', 'M 201 368 Q 219 389 249 378 Q 260 375 269 365 Q 263 385 246 389 Q 219 394 207 380 Z', 'ink', 28, 'face'),
            s('Front closed blink right eye', 'M 305 367 Q 322 386 345 379 Q 355 376 361 366 Q 357 386 340 390 Q 320 394 310 380 Z', 'ink', 28, 'face'),
        ]
    if mode == 'straight':
        return rows + [
            s('Front straight left weighted eye', 'M 205 360 Q 230 357 267 360 Q 271 361 270 366 L 253 367 Q 255 382 244 384 L 217 384 Q 202 384 201 375 Q 199 367 205 360 Z', 'ink', 28, 'face'),
            s('Front straight right weighted eye', 'M 306 359 Q 326 357 351 361 Q 356 362 353 367 L 343 368 L 341 378 L 354 388 Q 340 384 325 385 L 311 389 L 315 384 Q 302 384 301 376 Q 300 365 306 359 Z', 'ink', 28, 'face'),
        ]
    return rows + [
        s('Front left weighted eye', 'M 205 360 Q 230 357 267 360 Q 271 361 270 366 L 252 367 Q 255 377 247 382 L 256 389 Q 239 384 221 386 L 208 390 L 212 385 Q 202 386 201 379 Q 198 368 205 360 Z', 'ink', 28, 'face'),
        s('Front right weighted eye', 'M 305 359 Q 323 358 350 361 Q 355 362 353 367 L 341 368 L 341 376 Q 340 383 331 384 L 312 384 Q 300 383 300 374 Q 300 364 305 359 Z', 'ink', 28, 'face'),
    ]


def _head_front(mouth, eyes, settled=False):
    s = shape
    # The source changes the lower-face outline with speech. The frontal
    # clenched/quiet exposures have a shorter jaw, revealing the neck strip;
    # the settled clenched hold shortens less than the earlier frontal pose.
    jaw = {'speech_wide': 0., 'speech_round': 1.,
           'clenched': 4. if settled else 7., 'quiet': 7.}[mouth]
    rows = [
        s('Front visible left ear', 'M 183 361 Q 163 354 166 377 Q 168 399 185 406 L 194 397 Z', 'skin', 20, 'head', 4.3),
        s('Front right ear glimpse', 'M 368 359 Q 377 357 373 375 L 368 394 L 361 397 Z', 'skin', 20, 'head', 3.2),
        s('Front face', f'M 190 292 L 258 290 L 287 303 L 312 293 L 368 297 L 368 344 L 361 411 L 353 445 Q 333 {476-jaw*.7} 296 {499-jaw} Q 288 {506-jaw} 278 {503-jaw} Q 241 {487-jaw*.5} 194 449 Q 187 438 186 418 L 183 370 L 181 337 Z', 'skin', 22, 'head', 5.7),
        s('Front warm cheek plane', f'M 194 296 L 215 295 L 218 317 Q 222 331 245 336 L 266 338 Q 278 341 277 359 L 274 383 Q 273 399 246 399 L 212 395 L 214 424 Q 219 449 244 {474-jaw*.4} L 271 {497-jaw} Q 235 {479-jaw*.4} 197 447 Q 190 438 190 417 L 187 371 Z', 'skin_warm', 23, 'head'),
        s('Front cheek light plane', 'M 207 381 Q 231 385 255 380 L 268 390 Q 272 399 250 398 L 218 394 Z', 'skin_light', 23.1, 'head'),
        s('Front angular hair', 'M 162 249 L 210 202 L 349 204 L 385 258 L 374 303 L 370 340 L 366 298 L 312 295 L 287 306 L 258 293 L 192 296 L 191 339 L 180 337 Z', 'hair', 24, 'head', 7.),
        s('Front left hair shadow', 'M 166 250 L 208 209 L 231 249 L 222 288 L 191 289 L 185 331 L 181 331 L 177 309 Z', 'hair_shade', 25, 'head'),
        s('Front nose underside', 'M 275 427 Q 289 433 304 425 Q 295 437 284 433 Z', 'ink', 29, 'face'),
    ]
    return rows + _front_eyes(eyes) + _front_mouth(mouth)


def _body_reach():
    s = shape
    return _legs() + [
        s('Reach cropped torso', 'M 182 509 L 266 489 L 351 470 L 376 574 L 373 649 L 387 725 L 437 810 L 240 910 Q 205 808 187 728 Q 174 675 176 614 Z', 'red', 5, 'body', 6.),
        s('Reach torso left shadow', 'M 184 610 L 220 615 L 221 663 L 249 776 L 283 887 L 242 907 Q 216 828 198 758 L 180 661 Z', 'red_shade', 6, 'body'),
        s('Reach extended far sleeve', 'M 352 468 Q 379 461 397 484 L 457 566 L 510 599 Q 475 625 398 649 Q 383 652 375 640 L 365 572 Z', 'red', 7, 'far_arm', 6.5),
        s('Reach far sleeve lower shade', 'M 377 616 Q 451 606 489 586 L 504 599 Q 459 628 398 646 L 382 643 Z', 'red_shade', 8, 'far_arm'),
        s('Reach neck', 'M 235 448 Q 273 478 319 491 L 342 477 L 346 496 L 324 516 L 274 500 L 234 473 Z', 'skin', 10, 'neck', 3.8),
        s('Reach broad folded hood', 'M 116 479 L 179 450 L 206 448 L 234 456 L 231 475 Q 267 485 316 496 L 332 520 L 267 529 L 194 515 L 171 549 L 151 544 Z', 'red_lit', 12, 'collar', 5.),
        s('Reach collar left shade', 'M 124 480 L 177 458 L 193 465 L 187 499 L 224 505 L 246 520 L 194 516 L 174 545 L 154 540 Z', 'red_shade', 13, 'collar'),
        s('Reach collar opening', 'M 231 459 L 234 474 Q 270 485 316 496 L 327 518 L 320 521 L 313 500 Q 265 487 230 479 Z', 'ink', 14, 'collar'),
        stroke('Reach hood shoulder fold', 'M 178 457 Q 202 464 229 467', 15, 'collar', 1.8),
        s('Reach dark sleeve opening at wrist', 'M 474 548 L 482 546 L 501 579 L 511 597 L 502 603 L 480 585 L 470 568 Z', 'ink', 38, 'reach_cuff'),
        s('Reach visible cropped hand', 'M 479 552 Q 500 537 525 530 L 553 521 L 576 521 L 582 535 L 553 541 L 531 548 L 542 550 L 573 547 L 581 560 L 550 567 L 536 568 L 493 582 Z', 'hand', 39, 'reach_hand', 4.0),
        stroke('Reach cropped finger fold', 'M 496 552 L 532 546 L 546 547', 39.2, 'reach_hand', 2.3),
        s('Reach near arm continuous cloth', 'M 213 509 Q 239 505 268 516 L 397 519 Q 416 520 428 538 L 462 558 Q 474 570 472 583 Q 471 599 451 606 Q 365 634 225 624 L 220 612 L 214 552 Q 203 532 213 509 Z', 'red', 40, 'near_arm'),
        stroke('Reach near sleeve visible outer edge', 'M 251 518 L 397 523 Q 416 522 428 539 L 462 558 Q 475 570 472 584 Q 470 599 451 606 Q 376 631 260 626', 40.2, 'near_arm', 6.8),
        s('Reach near sleeve lower shade', 'M 225 617 Q 361 633 449 602 L 440 612 Q 361 638 224 627 L 219 618 Z', 'red_shade', 41, 'near_arm'),
    ]


def _body_grip(low=False):
    s = shape
    rows = _legs() + [
        s('Grip torso', 'M 170 511 L 233 481 L 301 504 L 350 480 L 378 578 L 378 692 L 437 810 L 241 910 Q 211 831 187 740 L 174 656 Z', 'red', 5, 'body', 6.),
        s('Grip torso left shadow', 'M 179 640 L 210 665 L 226 732 L 252 811 L 283 888 L 244 907 Q 213 829 193 756 L 179 687 Z', 'red_shade', 6, 'body'),
        s('Grip far sleeve beyond crop', 'M 351 482 L 377 501 L 445 618 L 548 665 L 586 698 L 586 748 L 462 701 L 401 672 L 360 594 Z' if not low else 'M 351 484 L 375 510 L 432 602 L 492 668 L 574 727 L 586 783 L 558 782 L 463 724 L 404 662 L 362 597 Z', 'red', 7, 'far_arm', 6.8),
        s('Grip far sleeve lower shade', 'M 400 650 L 468 681 L 581 729 L 583 743 L 463 696 L 402 667 Z' if not low else 'M 405 645 L 464 706 L 558 766 L 579 775 L 560 778 L 464 721 L 403 659 Z', 'red_shade', 8, 'far_arm'),
        s('Grip neck and collar opening behind jaw', 'M 215 466 L 245 458 L 329 451 L 350 477 L 336 502 L 284 532 L 219 500 Z', 'ink', 9, 'neck'),
        s('Grip visible neck', 'M 223 469 Q 249 483 281 498 L 308 486 L 304 512 L 282 526 L 222 494 Z', 'skin', 10, 'neck', 3.6),
        s('Grip folded hood', 'M 144 469 L 199 448 L 222 461 L 224 480 L 284 507 L 340 474 L 347 501 Q 341 534 316 548 L 294 567 L 164 514 L 152 510 Z', 'red_lit', 12, 'collar', 4.6),
        s('Grip hood left shade', 'M 150 471 L 198 455 L 211 467 L 192 475 L 230 497 L 231 532 L 291 564 L 169 514 L 158 513 Z', 'red_shade', 13, 'collar'),
        s('Grip dark collar throat', 'M 211 465 L 223 472 L 224 482 L 283 507 L 282 529 L 278 510 L 222 488 L 212 487 L 193 475 Z', 'ink', 14, 'collar'),
        stroke('Grip right hood fold', 'M 339 481 Q 346 513 326 537 L 308 555', 15, 'collar', 1.6),
    ]
    if not low:
        rows += [
            s('High grip near arm continuous cloth', 'M 166 513 Q 139 527 118 549 Q 112 598 127 658 Q 140 721 163 754 L 190 777 Q 198 780 209 774 L 390 691 L 377 593 L 235 646 L 196 662 L 178 566 Z', 'red', 40, 'near_arm'),
            stroke('High grip sleeve visible contour', 'M 166 513 Q 139 527 118 549 Q 112 598 127 658 Q 140 721 163 754 L 190 777 Q 198 780 209 774 L 390 691 L 377 593 L 235 646 L 196 662', 40.2, 'near_arm', 7.),
            s('High grip sleeve side shade', 'M 125 553 L 141 557 Q 137 613 148 663 Q 163 726 196 768 L 188 770 L 165 748 Q 140 708 128 650 Q 118 602 125 553 Z', 'red_shade', 41, 'near_arm'),
            s('High grip hand around native webbing', 'M 378 619 L 394 603 L 402 601 L 407 610 L 418 609 L 448 597 L 455 609 L 452 615 L 435 623 L 459 617 L 464 632 L 442 642 L 462 638 L 466 654 L 443 662 L 463 662 L 462 679 L 420 679 L 386 671 Z', 'hand', 42, 'strap_hand', 4.),
            s('High grip upper finger lit plane', 'M 398 608 L 404 609 L 407 615 L 419 614 L 447 603 L 450 609 L 433 620 L 409 625 L 397 620 Z', 'hand_lit', 43, 'strap_hand'),
            stroke('High grip index edge', 'M 435 623 L 454 617', 44, 'strap_hand', 2.2),
            stroke('High grip middle edge', 'M 442 642 L 460 637', 44, 'strap_hand', 2.3),
            stroke('High grip lower finger edge', 'M 442 662 L 461 659', 44, 'strap_hand', 2.3),
        ]
    else:
        rows += [
            s('Low grip near arm continuous cloth', 'M 164 515 Q 138 528 118 549 Q 104 600 109 675 Q 113 736 130 776 Q 142 789 172 782 L 357 742 L 345 635 L 234 655 L 197 664 L 185 615 L 173 565 Z', 'red', 40, 'near_arm'),
            stroke('Low grip sleeve visible contour', 'M 164 515 Q 138 528 118 549 Q 104 600 109 675 Q 113 736 130 776 Q 142 789 172 782 L 357 742 L 345 635 L 234 655 L 197 664', 40.2, 'near_arm', 7.4),
            s('Low grip sleeve side shade', 'M 124 552 L 140 557 Q 127 612 130 677 Q 133 734 148 774 L 133 771 Q 118 731 114 674 Q 109 607 124 552 Z', 'red_shade', 41, 'near_arm'),
            stroke('Low grip elbow cloth crease', 'M 186 615 Q 194 632 197 656', 41.2, 'near_arm', 1.9),
            s('Low grip hand around native webbing', 'M 347 661 L 367 647 L 374 651 L 380 656 L 414 648 L 422 666 L 403 674 L 424 670 L 429 687 L 408 695 L 428 694 L 428 711 L 409 717 L 425 719 L 423 734 L 395 729 L 374 723 L 351 715 Z', 'hand', 42, 'strap_hand', 4.),
            s('Low grip upper finger lit plane', 'M 352 663 L 367 653 L 374 657 L 380 662 L 412 654 L 415 661 L 394 670 L 371 671 Z', 'hand_lit', 43, 'strap_hand'),
            stroke('Low grip index edge', 'M 403 674 L 420 669', 44, 'strap_hand', 2.2),
            stroke('Low grip middle edge', 'M 408 695 L 425 691', 44, 'strap_hand', 2.3),
            stroke('Low grip lower finger edge', 'M 409 717 L 425 716', 44, 'strap_hand', 2.3),
        ]
    return rows


def exposure_at(frame):
    if type(frame) is not int:
        raise ValueError('Exact integer source frame required')
    e = next((e for e in _data()['exposures'] if e['start'] <= frame <= e['end']), None)
    if e is None:
        raise ValueError('No authored S07 exposure')
    return deepcopy(e)


def rows_at(frame):
    e = exposure_at(frame)
    if e['canonical_frame'] == 150:
        return _body_reach() + _head_angle(e['mouth'])
    head = _head_front(e['mouth'], e['eyes_and_brows'], e['canonical_frame'] == 165)
    if e['canonical_frame'] == 165:
        head = placed(head, _data()['head_settled_similarity'])
        # Upper-face similarity does not move the observed speech drawings
        # verbatim: their source registration is independently held.
        delta = [5., 9.] if e['mouth'] == 'speech_round' else [2., 4.]
        mouth_t = dict(IDENTITY, translation_canvas=delta)
        nose_t = dict(IDENTITY, translation_canvas=[-2., -2.])
        head = [placed([r], mouth_t)[0] if r['layer'] >= 30 else
                placed([r], nose_t)[0] if r['name'] == 'Front nose underside' and e['mouth'] == 'clenched' else r
                for r in head]
    return _body_grip(e['canonical_frame'] == 165) + head


def get_pose_spec(shot_id, frame):
    if shot_id != 'V02_S07' or type(frame) is not int or not 150 <= frame <= 174:
        return None
    e = exposure_at(frame); family = e['canonical_frame']
    ht = _data()['head_settled_similarity'] if family == 165 else IDENTITY
    jaw = {'speech_wide': 0., 'speech_round': 1.,
           'clenched': 4. if family == 165 else 7., 'quiet': 7.}.get(e['mouth'], 0.)
    chin = [320., 493.] if family == 150 else point([287., 504.-jaw], ht)
    eyes = {'screen_left': [261., 377.], 'screen_right': [347., 376.]} if family == 150 else {k: point(p, ht) for k, p in {'screen_left': [231., 375.], 'screen_right': [321., 373.]}.items()}
    contacts = deepcopy(_data()['grip_contacts'][str(family)])
    crown = [281., 213.] if family == 150 else point([279., 204.], ht)
    return {
        'factory': partial(rows_at, frame),
        'drawing_id': f'v02_passenger_strap_r01_{family}_{e["eyes_and_brows"]}_{e["mouth"]}',
        'role': 'passenger_red_hoodie', 'source_sha256': SOURCE_SHA256,
        'reference_frame': family, 'frames': [150, 174], 'palette': dict(PALETTE),
        'head_pivot': chin, 'body_pivot': [285., 887.],
        'eye_centres_canvas': eyes,
        'head_landmarks_canvas': {'crown': crown, 'chin': chin},
        'contact_landmarks_canvas': contacts,
        'contact_groups': {k: 'strap_hand' for k in contacts},
        'contact_layers': {k: 42. for k in contacts},
        'native_dependencies': ['V02_PASSENGER_NATIVE_BUCKET_SEAT', 'V02_PASSENGER_NATIVE_CABIN_APERTURE', 'V02_PASSENGER_NATIVE_WEBBING'],
        'native_dependency_names_are_integration_requirements_not_existing_object_claims': True,
        'native_prop_registration': {'strap': deepcopy(_data()['native_webbing_registration'][str(family)])},
        'source_exposure_hold': e, 'source_head_placement': deepcopy(ht),
        'settled_mouth_translation_after_head_placement': ([5., 9.] if e['mouth'] == 'speech_round' else [2., 4.]) if family == 165 else [0., 0.],
        'measured_placement': deepcopy(IDENTITY), 'paths_and_markers_already_include_placement': True,
        'view': 'passenger_cabin_reach_then_pull_native_webbing',
        'expression': e['eyes_and_brows'] + '_' + e['mouth'],
        'gaze_status': 'SOURCE_WEIGHTED_LIDS_OR_OBSERVED_BLINK_NO_INFERRED_IRIS_TARGET',
        'native_occlusion_contract': {
            'webbing_is_separate_native_surface': True,
            'webbing_projected_depth_order_intent': 'Above torso and collar, behind head, near sleeve and gripping hand; nominal layer18 intent must be resolved as actual native geometry.',
            'head_layers': [20, 31.2], 'near_sleeve_layers': [40, 41.2], 'hand_layers': [42, 44],
            'native_roof_door_and_seat_preserved': True,
            'no_source_pixel_mask_or_native_geometry_hide': True,
            'visible_grip_contact_claimed': False,
            'near_hand_contacts_require_actual_ribbon_surface_rays': family != 150,
            'reach_150_155_has_no_asserted_visible_prop_grip': family == 150,
            'far_hand_and_feet_outside_crop_not_authored': True,
        },
        'pose_diagnostic_only': True, 'native_visual_pass': False,
        'native_contact_pass': False, 'native_motion_pass': False,
        'full_hidden_anatomy_claimed': False,
        'warning': 'Source drawing coverage is not native webbing contact or cabin occlusion acceptance. Apply no second placement transform.',
    }
