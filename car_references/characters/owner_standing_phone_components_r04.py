"""Source-specific S04 bent-arm body replacements; no native acceptance.

Canonical F73 remains in owner_phone_poses_r03. These are the distinct
observed body/grip families at F78, F84, F92 and F93. The matching head is a
separate uniform source transform, and expressions have independent holds.
No phone raster or phone stand-in is included in these vector contours.
"""
from __future__ import annotations

from .artwork_r01 import shape,stroke


def body78():
    s=shape
    return [
        s("S04B upper trousers behind bonnet","M 267 570 L 321 568 L 345 613 L 305 611 L 292 591 L 287 602 L 262 590 Z","grey_lit",1,"legs",2.5),
        s("S04B crotch fragment","M 288 592 C 291 588 294 590 297 597 L 298 603 L 287 599 Z","ink",2,"legs"),
        s("S04B relaxed visible hand","M 322 564 C 327 561 332 563 335 566 L 335 581 L 338 588 C 338 590 335 592 333 589 L 331 580 L 332 590 C 331 594 328 594 327 591 L 326 581 L 326 592 C 324 596 321 595 320 591 L 320 582 L 318 592 C 315 593 315 590 315 587 L 317 574 Z","skin",3,"free_hand",1.8),
        stroke("S04B finger crease","M 328 574 L 328 584",3.1,"free_hand",.7),
        s("S04B continuous leaning torso and far sleeve","M 242 483 L 269 470 L 291 462 L 308 465 C 321 477 330 503 337 530 L 341 567 L 319 568 L 313 529 L 317 573 C 305 581 282 580 267 575 L 264 551 L 244 550 L 231 545 C 224 542 223 536 226 524 L 229 501 C 230 491 235 486 242 483 Z","red",5,"body",3.1),
        s("S04B far sleeve shade","M 320 490 C 330 513 334 541 336 563 L 323 563 L 315 523 Z","red_shade",6,"body"),
        s("S04B torso cloth side plane","M 268 516 L 279 534 L 282 559 L 285 576 L 270 573 L 267 552 L 262 532 Z","red_shade",6.1,"body"),
        s("S04B connected exposed neck","M 260 476 L 282 467 L 286 477 C 284 484 276 489 270 489 L 261 483 Z","skin",9,"neck",1.8),
        s("S04B neck shade","M 261 479 L 270 482 L 279 479 L 278 486 L 270 488 Z","skin_shade",10,"neck"),
        s("S04B wrapped hood collar","M 241 478 L 250 481 L 264 490 L 278 488 L 292 442 L 298 447 L 304 466 C 309 483 298 499 282 505 C 265 505 249 498 241 488 Z","red",12,"collar",2.1),
        s("S04B collar inner shade","M 244 482 L 253 488 L 266 495 L 277 497 L 280 502 C 264 500 250 493 244 488 Z","red_shade",13,"collar"),
        s("S04B throat opening","M 268 486 C 274 486 281 482 285 478 L 282 496 L 277 492 Z","ink",14,"collar"),
        s("S04B near bent sleeve","M 238 485 C 232 492 230 508 228 524 L 252 530 L 270 535 L 278 536 L 273 553 C 257 551 241 548 231 544 C 225 541 223 536 225 527 L 228 506 C 229 495 232 489 238 485 Z","red",15,"phone_arm"),
        s("S04B bent sleeve lower plane","M 227 536 C 238 541 254 544 272 546 L 271 551 C 252 549 239 547 231 542 Z","red_shade",16,"phone_arm"),
        stroke("S04B bent sleeve contour","M 238 485 C 232 492 230 508 228 524 L 252 530 L 270 535 M 273 553 C 257 551 241 548 231 544 C 225 541 223 536 225 527 L 228 506 C 229 495 232 489 238 485",17,"phone_arm",2.7),
        s("S04B sleeve opening at grip","M 272 535 C 279 533 284 537 282 544 L 279 551 C 273 555 270 554 267 551 C 266 544 267 539 272 535 Z","ink",18,"phone_arm"),
        s("S04B source angled-phone grip","M 276 540 L 293 532 C 297 529 300 532 298 536 L 287 541 L 300 538 C 303 538 305 542 301 545 L 289 547 L 299 550 C 303 551 302 555 299 555 L 288 552 L 296 557 C 300 559 298 562 295 560 L 282 555 C 276 553 273 551 273 547 C 273 544 274 542 276 540 Z","skin",36,"phone_fingers_near",1.8),
        s("S04B palm side shade","M 276 541 L 284 538 L 281 547 L 284 553 C 278 552 275 550 275 547 Z","skin_shade",37,"phone_fingers_near"),
    ]


def body84():
    s=shape
    return [
        s("S04C upper trousers hidden by native bonnet","M 273 581 L 326 580 L 345 625 L 298 621 L 287 597 L 283 615 L 265 605 Z","grey_lit",1,"legs",2.5),
        s("S04C partly occluded hanging hand","M 318 581 C 324 577 329 579 331 584 L 328 598 L 330 606 L 326 609 L 322 600 L 321 611 L 317 610 L 316 602 L 312 610 L 309 608 L 311 595 Z","skin",3,"free_hand",1.8),
        s("S04C deep leaning torso and far sleeve","M 252 496 L 275 480 L 295 473 L 311 475 C 325 482 337 506 342 533 C 344 548 341 572 337 586 L 316 584 L 315 549 L 313 529 L 314 583 L 290 586 L 274 579 L 270 565 L 248 560 L 239 553 C 234 549 235 539 238 524 L 243 508 Z","red",5,"body",3.1),
        s("S04C far sleeve side shade","M 322 495 C 335 520 339 545 336 581 L 323 581 L 319 550 L 314 528 Z","red_shade",6,"body"),
        s("S04C torso side cloth","M 275 517 L 287 536 L 290 555 L 297 583 L 278 579 L 274 561 L 268 537 Z","red_shade",6.1,"body"),
        s("S04C short connected neck","M 265 484 L 287 478 L 291 485 C 287 492 280 496 274 496 L 266 491 Z","skin",9,"neck",1.8),
        s("S04C neck side shade","M 267 487 L 278 490 L 287 485 L 282 494 L 274 495 Z","skin_shade",10,"neck"),
        s("S04C hood follows deeper head inclination","M 250 489 L 261 495 L 274 503 L 286 502 L 298 450 L 306 455 L 312 475 C 316 492 302 508 287 515 C 271 511 255 504 249 495 Z","red",12,"collar",2.1),
        s("S04C collar shade","M 253 495 L 265 503 L 278 507 L 286 508 L 285 513 C 270 508 258 503 253 498 Z","red_shade",13,"collar"),
        s("S04C throat opening","M 274 494 C 281 493 287 490 292 483 L 287 508 L 281 503 Z","ink",14,"collar"),
        s("S04C downward bent near sleeve","M 250 498 C 244 510 241 525 240 540 L 254 547 L 272 552 L 278 553 L 275 566 C 259 563 248 560 240 554 C 236 551 235 548 237 538 L 241 514 C 243 505 247 500 250 498 Z","red",15,"phone_arm"),
        s("S04C near sleeve inner shade","M 242 547 C 252 552 264 555 275 557 L 273 564 C 258 561 248 558 241 553 Z","red_shade",16,"phone_arm"),
        stroke("S04C near bent sleeve contour","M 250 498 C 244 510 241 525 240 540 L 254 547 L 272 552 M 275 566 C 259 563 248 560 240 554 C 236 551 235 548 237 538 L 241 514 C 243 505 247 500 250 498",17,"phone_arm",2.7),
        s("S04C narrow cuff opening","M 273 546 C 279 543 283 547 282 554 L 280 563 C 275 568 270 566 268 562 C 267 556 269 550 273 546 Z","ink",18,"phone_arm"),
        s("S04C upright-phone gripping fingers","M 272 548 L 286 538 C 290 535 293 538 290 542 L 282 550 L 292 546 C 295 545 298 549 294 552 L 284 556 L 294 558 C 298 559 297 563 294 563 L 283 561 L 293 566 C 296 569 293 572 290 570 L 279 564 C 273 562 270 560 270 555 C 270 552 271 550 272 548 Z","skin",36,"phone_fingers_near",1.8),
        s("S04C palm side plane","M 273 549 L 281 544 L 279 554 L 281 561 C 274 560 272 558 272 554 Z","skin_shade",37,"phone_fingers_near"),
    ]


def body92():
    s=shape
    return [
        s("S04D trousers behind foreground bonnet","M 262 560 L 314 571 L 335 623 L 290 614 L 282 587 L 270 606 L 253 594 Z","grey_lit",1,"legs",2.5),
        s("S04D free hand fragment behind bonnet","M 295 558 L 307 562 C 312 565 313 571 308 576 L 297 573 L 285 567 L 283 564 Z","skin",3,"free_hand",1.8),
        s("S04D upright torso with changed far elbow","M 246 473 L 272 460 L 298 451 L 314 458 L 326 467 C 337 485 342 507 340 527 L 327 550 L 314 574 L 313 580 L 291 574 L 261 565 L 260 540 L 237 539 C 226 539 221 535 220 528 C 220 521 228 504 234 493 Z","red",5,"body",3.1),
        s("S04D torso left shade","M 262 494 L 272 515 L 273 539 L 278 569 L 264 564 L 262 540 L 255 519 Z","red_shade",6,"body"),
        s("S04D connected neck","M 260 459 L 288 450 L 294 461 C 287 472 279 478 271 477 L 261 470 Z","skin",9,"neck",1.8),
        s("S04D neck side plane","M 262 464 L 274 469 L 284 467 L 280 475 L 271 475 Z","skin_shade",10,"neck"),
        s("S04D raised hood and front collar","M 249 466 L 260 471 L 271 481 L 284 479 L 302 438 L 310 441 L 314 459 C 319 475 306 490 286 497 C 269 493 252 482 248 475 Z","red",12,"collar",2.1),
        s("S04D collar inner plane","M 253 471 L 264 480 L 274 486 L 285 487 L 286 494 C 270 488 258 481 253 476 Z","red_shade",13,"collar"),
        s("S04D collar dark opening","M 271 476 C 279 476 286 470 291 464 L 285 488 L 279 485 Z","ink",14,"collar"),
        s("S04D far arm bent inward toward hip","M 322 479 C 333 494 341 515 339 527 C 330 541 318 557 309 571 L 289 556 C 300 541 308 527 311 514 L 311 490 Z","red",15,"far_bent_arm"),
        s("S04D far bent sleeve plane","M 334 516 L 337 526 L 306 566 L 294 557 C 306 542 319 528 326 509 Z","red_shade",16,"far_bent_arm"),
        stroke("S04D inner bent-arm contour","M 312 510 C 310 527 301 540 291 553 L 289 557 L 309 571",17,"far_bent_arm",2.8),
        s("S04D near phone sleeve","M 241 481 C 235 492 229 506 225 516 L 246 517 L 255 515 L 263 523 L 259 539 L 236 538 C 227 536 222 533 222 527 C 221 521 226 508 230 499 Z","red",19,"phone_arm"),
        s("S04D near phone sleeve shade","M 225 530 C 234 533 247 532 259 531 L 258 536 L 237 536 C 230 535 227 533 225 530 Z","red_shade",20,"phone_arm"),
        stroke("S04D phone sleeve exposed edge","M 241 481 C 235 492 229 506 225 516 L 246 517 L 255 515 M 259 539 L 236 538 C 227 536 222 533 222 527 C 221 521 226 508 230 499",21,"phone_arm",2.6),
        s("S04D phone cuff opening","M 254 516 C 261 514 264 519 262 525 L 260 534 C 256 537 251 536 249 532 C 247 527 250 520 254 516 Z","ink",22,"phone_arm"),
        s("S04D higher-phone gripping palm","M 255 517 L 268 509 C 271 507 275 510 273 513 L 263 521 L 274 516 C 278 515 280 519 276 522 L 265 527 L 275 529 C 279 530 277 534 274 534 L 263 531 L 273 537 C 277 540 274 543 271 540 L 260 534 C 254 533 252 531 252 527 C 252 523 254 520 255 517 Z","skin",36,"phone_fingers_near",1.8),
        s("S04D palm side shade","M 255 519 L 263 514 L 260 525 L 263 532 C 256 531 254 529 254 526 Z","skin_shade",37,"phone_fingers_near"),
    ]

def body93():
    """Final upright shoulder/forearm replacement observed at F93--94."""
    s=shape
    return [
        s("S04E lower trousers behind bonnet","M 260 565 L 318 573 L 337 606 L 295 608 L 284 587 L 272 604 L 251 592 Z","grey_lit",1,"legs",2.4),
        s("S04E small free hand above bonnet","M 289 559 C 291 558 293 558 294 560 L 298 566 L 297 569 L 277 566 L 277 564 Z","skin",3,"free_hand",1.5),
        s("S04E connected upright torso","M 242 476 L 257 466 L 299 453 L 316 470 L 331 477 C 338 490 339 510 339 529 C 338 539 326 549 323 556 L 322 580 L 257 562 L 257 539 L 231 540 C 223 539 219 534 219 528 L 226 509 Z","red",5,"body",3.0),
        s("S04E torso long side shade","M 261 485 L 276 502 L 280 522 L 290 543 L 290 565 L 258 559 L 259 535 L 267 526 Z","red_shade",6,"body"),
        s("S04E free bent sleeve","M 323 481 C 335 489 340 507 339 528 C 338 535 330 542 321 550 L 299 570 L 286 554 C 295 545 306 535 313 523 L 314 513 Z","red",7,"free_arm",2.7),
        s("S04E bent sleeve inner shade","M 324 491 L 330 510 L 330 528 C 320 539 307 550 295 560 L 289 554 L 310 531 L 317 516 Z","red_shade",8,"free_arm"),
        s("S04E neck below upright jaw","M 260 460 L 296 459 L 296 470 C 290 479 280 482 270 477 Z","skin",9,"neck",1.8),
        s("S04E neck shadow side","M 260 463 L 274 474 L 279 479 L 270 476 L 265 469 Z","skin_shade",10,"neck"),
        s("S04E folded collar around upright head","M 249 460 L 257 459 L 263 469 C 272 480 281 482 291 475 C 300 468 301 455 301 445 L 310 447 L 318 456 L 317 472 C 311 486 293 491 284 497 L 266 489 L 251 485 L 244 476 Z","red",12,"collar",2.1),
        s("S04E collar inner plane","M 249 463 L 258 469 L 269 480 L 279 484 L 283 494 L 267 486 L 254 481 Z","red_shade",13,"collar"),
        s("S04E throat opening","M 267 476 C 273 481 280 482 289 477 L 284 487 L 278 486 Z","ink",14,"collar"),
        s("S04E near sleeve bent across waist","M 240 487 C 232 498 224 514 220 526 C 218 532 223 537 232 538 L 256 538 L 260 528 L 254 518 L 236 518 L 243 507 L 249 496 Z","red",18,"phone_arm"),
        s("S04E near sleeve lower shade","M 222 530 C 231 535 242 535 256 533 L 256 538 L 232 537 C 226 536 223 535 222 530 Z","red_shade",19,"phone_arm"),
        s("S04E sleeve elbow light plane","M 241 489 L 242 500 L 248 511 L 249 514 L 233 512 Z","red_lit",20,"phone_arm"),
        stroke("S04E near sleeve visible line","M 240 487 C 232 498 224 514 220 526 C 218 532 223 537 232 538 L 256 538 M 254 518 L 236 518 L 243 507",21,"phone_arm",2.6),
        s("S04E phone cuff opening","M 254 515 C 260 515 264 519 261 525 L 260 534 C 255 538 250 535 249 532 C 246 526 249 520 254 515 Z","ink",22,"phone_arm"),
        s("S04E upright phone gripping palm","M 255 516 L 264 504 C 266 502 269 505 268 507 L 259 518 L 269 512 C 272 511 274 514 272 516 L 261 524 L 272 525 C 275 525 275 529 273 530 L 261 530 L 273 535 C 276 536 274 540 272 538 L 260 534 C 252 533 250 531 250 526 C 251 522 253 519 255 516 Z","skin",36,"phone_fingers_near",1.8),
        s("S04E palm side shade","M 254 518 L 260 511 L 258 524 L 260 532 C 253 532 251 529 252 524 Z","skin_shade",37,"phone_fingers_near"),
    ]
