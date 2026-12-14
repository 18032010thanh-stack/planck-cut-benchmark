"""Source-specific S03 body/skull replacements; not native acceptance.

Only observed upper-body fragments are drawn where the car hides the legs.
The late planted shoe is separate from the earlier lifted-shoe pose.
"""
from __future__ import annotations
from .artwork_r01 import shape,stroke
from .owner_walk_photo_r03 import walk66_body,walk66_head


def body47():
    s=shape
    return [
        s("S03A continuous visible torso and near sleeve","M 199 495 L 213 483 L 231 476 L 257 478 L 278 482 C 285 488 287 499 286 512 L 283 539 L 280 558 L 281 583 L 211 582 L 199 557 L 196 539 L 197 514 Z","red",5,"body",3.0),
        s("S03A far sleeve behind torso","M 278 490 L 287 501 L 285 527 L 284 561 L 274 564 L 273 542 Z","red_shade",4,"far_arm",2.4),
        s("S03A torso side cloth","M 242 497 L 251 499 L 257 498 L 259 517 L 254 537 L 250 560 L 255 580 L 280 579 L 280 558 L 284 526 L 284 501 L 278 490 Z","red_shade",6,"body"),
        s("S03A near sleeve inner shade","M 216 514 C 213 520 211 536 210 551 L 210 560 L 216 560 L 220 524 L 220 515 Z","red_shade",6.1,"body"),
        s("S03A exposed connected neck","M 240 466 L 266 471 L 267 482 C 261 489 251 484 242 480 L 238 477 Z","skin",10,"neck",1.5),
        s("S03A raised collar and hood","M 228 466 L 239 468 L 238 477 C 247 482 255 485 263 484 L 269 480 L 271 475 L 280 480 L 284 489 L 282 498 L 267 502 L 251 497 C 234 495 219 491 211 486 L 208 476 Z","red",12,"collar",2.0),
        s("S03A collar underside","M 212 479 L 230 482 L 240 486 L 252 491 L 262 493 L 266 499 C 248 495 229 493 213 486 Z","red_collar",13,"collar"),
        s("S03A dark throat opening","M 241 478 C 250 482 259 485 268 481 L 268 490 L 263 498 L 260 488 L 248 484 Z","ink",14,"collar"),
    ]


def body52():
    s=shape
    return [
        s("S03B seen edge of relaxed hand beyond bonnet","M 325 569 C 330 568 333 571 336 574 L 340 579 L 337 582 L 334 577 L 335 583 L 331 583 L 328 577 L 325 578 L 322 574 Z","skin",4,"free_hand",1.4),
        s("S03B continuous torso and extended far sleeve","M 215 494 L 230 483 L 251 477 L 274 480 L 287 483 C 294 490 295 500 300 514 L 311 538 L 330 566 L 323 576 L 312 566 L 293 543 L 286 532 L 281 562 L 282 584 L 226 582 L 216 556 L 210 554 L 204 553 L 209 523 Z","red",5,"body",3.0),
        s("S03B broad torso side cloth","M 258 499 L 269 500 L 278 494 L 287 492 L 290 514 L 286 533 L 281 561 L 281 581 L 253 580 L 251 559 L 256 539 L 259 517 Z","red_shade",6,"body"),
        s("S03B extended sleeve underside","M 291 509 C 299 528 312 550 326 567 L 323 572 L 309 558 L 294 540 L 287 526 Z","red_shade",6.1,"body"),
        s("S03B near sleeve inner shade","M 225 515 L 232 510 L 231 520 L 220 553 L 216 552 L 220 534 Z","red_shade",6.2,"body"),
        s("S03B short source neck","M 250 470 L 278 473 L 278 482 C 272 489 259 483 250 479 Z","skin",10,"neck",1.6),
        s("S03B source raised hood","M 238 467 L 249 470 L 249 478 C 261 483 269 487 278 483 L 280 478 L 288 483 L 291 492 L 289 498 L 276 503 L 263 498 C 247 496 231 491 222 486 L 219 477 Z","red",12,"collar",2.0),
        s("S03B folded collar side","M 222 480 L 242 485 L 251 491 L 264 495 L 276 500 L 274 502 C 251 496 234 493 223 487 Z","red_collar",13,"collar"),
        s("S03B dark throat","M 252 479 C 261 485 270 486 278 482 L 277 493 L 273 498 L 269 491 Z","ink",14,"collar"),
        s("S03B far cuff opening","M 323 567 C 327 564 332 565 333 569 L 329 573 L 324 577 L 320 575 Z","ink",15,"far_arm"),
    ]


def body60():
    s=shape
    return [
        s("S03C far sleeve vertical behind torso","M 299 485 L 307 494 L 306 531 L 309 567 L 298 570 L 296 539 Z","red_shade",4,"far_arm",2.4),
        s("S03C upright torso with near straight sleeve","M 233 480 L 250 469 L 269 466 L 289 469 L 302 478 C 308 486 306 501 304 518 L 297 541 L 294 564 L 294 584 L 247 583 L 236 565 L 231 553 L 230 526 Z","red",5,"body",3.0),
        s("S03C torso side colour plane","M 271 484 L 282 484 L 299 478 L 305 487 L 303 519 L 297 541 L 294 564 L 294 581 L 269 580 L 267 554 L 270 526 L 274 501 Z","red_shade",6,"body"),
        s("S03C near sleeve inner fold plane","M 247 498 L 250 493 L 252 499 L 247 526 L 249 555 L 244 555 L 240 535 L 242 518 Z","red_shade",6.1,"body"),
        s("S03C exposed neck bridge","M 263 452 L 291 454 L 292 464 C 285 472 275 469 264 464 L 261 459 Z","skin",10,"neck",1.6),
        s("S03C raised hood collar","M 254 451 L 263 455 L 263 461 C 273 467 282 471 291 466 L 295 460 L 301 466 L 304 478 L 301 482 L 287 488 L 273 482 C 255 479 244 475 239 469 L 236 460 Z","red",12,"collar",2.0),
        s("S03C collar folded side plane","M 240 463 L 253 468 L 266 475 L 278 479 L 284 485 L 274 482 C 256 480 244 475 241 471 Z","red_collar",13,"collar"),
        s("S03C collar dark opening","M 266 462 C 276 468 284 469 292 465 L 291 475 L 286 483 L 282 474 Z","ink",14,"collar"),
    ]


def body67():
    s=shape
    return [
        s("S03E trousers and newly lowered near leg","M 267 588 L 325 582 L 343 619 L 355 660 L 360 675 L 367 679 L 369 694 L 333 700 L 327 687 L 317 654 L 304 617 L 299 612 L 287 631 L 273 631 Z","grey_lit",2,"near_leg",3.0),
        s("S03E visible planted near shoe","M 338 696 C 348 691 361 692 368 697 C 375 702 375 711 371 720 L 367 724 L 340 724 C 334 720 331 709 333 702 Z","shoe",3,"near_foot",3.1),
        s("S03E shoe side plane","M 339 698 L 347 696 L 343 703 L 342 716 L 347 722 L 340 722 C 335 718 333 709 335 703 Z","grey_lit",3.1,"near_foot"),
        s("S03E hanging free hand after arm switch","M 352 544 C 358 540 364 543 368 548 C 371 552 374 557 372 565 L 371 570 L 366 569 L 367 561 L 364 554 L 364 567 L 360 567 L 359 557 L 356 552 L 357 558 L 353 559 L 349 551 Z","skin",4,"free_hand",1.8),
        stroke("S03E relaxed fingertip fold","M 364 552 C 368 557 369 561 367 568",4.1,"free_hand",.8),
        s("S03E walking torso and outward free sleeve","M 235 491 L 250 478 L 269 475 L 292 476 C 307 478 320 491 335 509 L 360 537 L 367 544 L 349 551 L 327 530 L 312 513 L 314 548 L 324 583 C 303 591 280 595 256 589 L 253 554 L 235 553 L 223 549 C 216 546 217 535 220 519 L 225 502 Z","red",5,"body",3.1),
        s("S03E source torso side plane","M 286 491 L 295 481 L 306 488 L 311 513 L 314 549 L 322 581 L 303 587 L 291 560 L 289 530 Z","red_shade",6,"body"),
        s("S03E upper free sleeve dark plane","M 305 485 C 323 497 342 522 363 542 L 358 545 L 334 524 L 312 509 Z","red_shade",6.1,"body"),
        s("S03E near bent phone sleeve","M 233 498 C 229 506 225 521 222 535 C 220 542 224 547 232 548 L 241 552 L 246 537 L 237 533 L 242 519 L 242 507 Z","red",7,"phone_arm",2.7),
        s("S03E bent sleeve inner plane","M 235 511 L 240 516 L 236 528 L 242 535 L 238 541 L 229 539 L 228 534 Z","red_shade",8,"phone_arm"),
        s("S03E phone cuff opening","M 233 533 C 240 529 246 531 247 537 L 244 551 L 240 553 C 231 551 228 546 229 541 Z","ink",9,"phone_arm"),
        s("S03E short exposed neck","M 249 466 L 280 457 L 281 470 C 277 480 266 486 257 482 L 247 477 Z","skin",10,"neck",1.6),
        s("S03E leaning neck side plane","M 249 473 L 257 476 L 267 478 L 276 475 C 270 482 262 484 255 479 Z","skin_shade",11,"neck"),
        s("S03E raised hood around inclined head","M 235 471 L 244 473 L 248 479 C 260 487 271 485 281 476 L 283 468 L 289 460 L 299 462 C 304 468 305 479 299 487 L 276 500 C 261 503 245 500 236 496 C 228 490 229 479 235 471 Z","red",12,"collar",2.0),
        s("S03E collar folded side plane","M 234 476 L 247 485 L 258 490 L 269 491 L 267 499 C 252 498 240 495 235 489 Z","red_collar",13,"collar"),
        s("S03E collar throat opening","M 250 479 C 260 485 272 483 281 475 L 275 489 L 266 495 L 264 488 Z","ink",14,"collar"),
        s("S03E near palm gripping upright phone","M 237 534 C 243 530 250 529 256 530 L 259 532 L 259 535 L 249 538 L 257 539 L 258 543 L 247 544 L 255 549 L 256 552 L 252 553 L 244 550 L 251 556 L 247 559 L 240 554 C 232 550 230 544 233 539 Z","skin",36,"phone_fingers_near",1.7),
        s("S03E phone palm side tone","M 236 535 L 243 533 L 240 541 L 242 549 L 248 556 C 239 552 233 548 234 541 Z","skin_shade",37,"phone_fingers_near"),
    ]


def head47():
    s=shape
    return [
        s("S03A near ear silhouette","M 235 445 C 228 441 225 445 228 452 C 230 456 233 459 237 459 Z","skin",20,"head",1.6),
        s("S03A source forward threequarter skull","M 239 429 L 257 430 L 266 433 L 274 431 L 288 432 L 287 451 L 283 465 C 278 473 269 479 262 481 C 252 479 241 472 234 466 L 230 457 L 231 446 L 237 446 Z","skin",22,"head",2.0),
        s("S03A face light side plane","M 239 430 L 257 431 L 262 433 L 262 479 C 252 477 241 471 235 465 L 232 456 L 233 447 L 238 447 Z","skin_shade",23,"head"),
        s("S03A angular crown source view","M 227 415 L 237 404 C 250 401 273 404 284 409 L 295 420 L 289 447 L 286 447 L 287 431 L 274 431 L 266 434 L 257 431 L 239 430 L 238 444 L 235 443 L 235 447 L 231 447 Z","hair",24,"head",2.3),
        s("S03A crown side plane","M 229 416 L 239 406 L 246 406 L 250 414 L 249 430 L 239 430 L 237 442 L 233 443 Z","hair_shade",25,"head"),
    ]


def front_head66():
    return [row for row in walk66_head() if row['group']!='face']


def body40():
    s=shape
    return [
        s("S03P mostly hidden far sleeve","M 253 500 L 265 509 L 264 528 L 255 554 L 251 564 L 245 561 L 248 534 Z","red_shade",4,"far_arm",2.3),
        s("S03P earlier threequarter torso and sleeve","M 181 503 L 196 491 L 212 486 L 239 489 L 257 496 L 264 508 C 266 519 259 539 251 554 L 249 580 L 187 579 L 181 555 L 178 537 L 179 517 Z","red",5,"body",3.0),
        s("S03P broad source side cloth","M 225 509 L 235 509 L 242 501 L 255 498 L 262 508 L 260 527 L 252 551 L 248 578 L 221 576 L 222 553 L 226 529 Z","red_shade",6,"body"),
        s("S03P near sleeve inner plane","M 196 519 L 199 523 L 197 549 L 201 558 L 197 557 L 193 546 L 193 530 Z","red_shade",6.1,"body"),
        s("S03P short exposed neck below turned jaw","M 217 478 L 244 486 L 242 494 C 237 499 225 494 215 489 L 212 486 Z","skin",10,"neck",1.6),
        s("S03P source collar under threequarter head","M 208 477 L 216 480 L 214 487 C 224 494 233 498 241 495 L 244 491 L 249 489 L 257 493 L 259 503 L 257 509 L 241 515 L 230 509 C 213 507 199 501 192 497 L 189 485 Z","red",12,"collar",2.0),
        s("S03P collar folded side plane","M 192 488 L 209 494 L 219 500 L 231 504 L 241 512 L 230 509 C 214 508 199 502 193 498 Z","red_collar",13,"collar"),
        s("S03P small throat opening","M 217 488 C 227 495 235 499 243 494 L 243 503 L 239 511 L 235 502 L 228 498 Z","ink",14,"collar"),
    ]


def head40():
    s=shape
    return [
        s("S03P near ear at partly turned head","M 212 456 C 204 452 201 456 204 464 C 207 469 210 471 214 470 Z","skin",20,"head",1.6),
        s("S03P source right-looking threequarter skull","M 218 441 L 234 441 L 246 445 L 253 441 L 262 442 L 260 463 L 257 480 C 255 485 250 490 245 490 C 231 486 215 477 209 470 L 205 460 L 212 456 L 217 457 Z","skin",22,"head",2.0),
        s("S03P near face side tone","M 218 442 L 234 442 L 240 445 L 239 486 C 225 482 214 475 210 469 L 207 461 L 214 458 L 218 459 Z","skin_shade",23,"head"),
        s("S03P source angular crown before view change","M 204 423 L 211 417 C 225 415 242 418 257 420 L 265 433 L 262 454 L 260 453 L 260 442 L 253 441 L 246 445 L 235 441 L 218 441 L 218 453 L 214 452 L 214 456 L 209 455 L 205 449 L 203 436 Z","hair",24,"head",2.3),
        s("S03P crown side tone","M 205 424 L 213 418 L 221 418 L 221 438 L 217 441 L 217 451 L 211 452 L 207 446 Z","hair_shade",25,"head"),
    ]


def head67():
    s=shape
    return [
        s("S03E near ear visible after source head turn","M 288 442 C 295 439 298 443 296 450 L 293 455 L 287 455 L 285 447 Z","skin",20,"head",1.7),
        s("S03E source left-facing inclined skull","M 237 434 L 250 434 L 257 436 L 265 432 L 281 427 L 284 440 L 290 442 L 293 455 C 289 465 276 475 264 478 C 252 475 240 468 235 461 L 232 446 L 236 446 Z","skin",22,"head",2.0),
        s("S03E face side tone","M 238 436 L 249 435 L 255 438 L 255 459 L 263 476 C 251 472 242 467 237 460 L 234 447 L 238 447 Z","skin_shade",23,"head"),
        s("S03E angular crown after distinct source view change","M 229 422 L 237 409 C 249 404 266 401 274 401 L 286 409 L 289 440 L 285 439 L 282 426 L 266 430 L 257 436 L 250 433 L 237 434 L 237 447 L 234 446 Z","hair",24,"head",2.4),
        s("S03E crown side plane","M 231 422 L 239 410 L 249 407 L 251 432 L 239 433 L 236 443 L 234 439 Z","hair_shade",25,"head"),
    ]


def body56():
    """Separate lower far-arm pose observed at54--57; no torso squash."""
    s=shape
    return [
        s("S03B2 small free-hand fragment over bonnet","M 309 576 C 312 572 317 574 319 578 L 321 581 L 319 583 L 316 579 L 317 584 L 313 584 L 311 581 L 308 581 Z","skin",4,"free_hand",1.3),
        s("S03B2 source torso and lower extended far sleeve","M 225 477 L 242 472 L 262 475 L 282 479 L 292 483 C 298 489 299 503 302 518 L 310 545 L 326 572 L 318 579 L 306 575 L 295 553 L 284 533 L 279 563 L 280 584 L 232 583 L 225 560 L 214 554 L 208 551 L 214 515 C 216 496 219 483 225 477 Z","red",5,"body",3.0),
        s("S03B2 source broad torso side plane","M 269 491 L 279 489 L 290 483 L 296 493 L 294 517 L 283 533 L 279 562 L 279 581 L 257 580 L 257 550 L 259 517 Z","red_shade",6,"body"),
        s("S03B2 lower far sleeve underside","M 294 510 L 301 531 L 312 553 L 324 572 L 319 575 L 307 564 L 297 544 L 286 526 Z","red_shade",6.1,"body"),
        s("S03B2 near sleeve inner shade","M 239 503 L 240 509 L 233 534 L 230 552 L 224 551 L 229 530 Z","red_shade",6.2,"body"),
        s("S03B2 short source neck","M 256 462 L 278 471 L 278 477 C 275 482 263 476 254 471 L 251 469 Z","skin",10,"neck",1.6),
        s("S03B2 source raised hood","M 247 450 L 253 456 L 251 467 C 260 474 269 479 277 479 L 281 475 L 280 469 L 287 471 L 291 478 L 290 487 L 279 495 L 269 490 C 249 489 231 484 219 479 L 218 463 Z","red",12,"collar",2.0),
        s("S03B2 collar folded side","M 222 467 L 238 473 L 251 480 L 266 485 L 274 491 L 268 489 C 249 488 231 483 222 478 Z","red_collar",13,"collar"),
        s("S03B2 dark throat","M 254 470 C 264 476 273 480 280 475 L 280 482 L 275 492 L 272 480 L 262 476 Z","ink",14,"collar"),
        s("S03B2 free sleeve cuff opening","M 309 573 L 321 570 L 326 573 L 320 579 L 313 578 L 307 579 Z","ink",15,"far_arm"),
    ]
