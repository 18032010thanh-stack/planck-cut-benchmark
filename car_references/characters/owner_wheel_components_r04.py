"""Source-specific S12 visible components. No body squash or hidden feet.

The F241 source foundation remains the late reference. Earlier face views,
cropped legs and the observed shoulder/elbow/hand changes are explicit
drawings. Named groups retain the same native wheel/ground binding API.
"""
from __future__ import annotations
from .artwork_r01 import shape,stroke
from .native_candidate import transform_path
from .owner_repair_r03 import wheel241

def _pick(groups):
    return [dict(r) for r in wheel241() if r['group'] in set(groups)]

def head235():
    s=shape
    return [
        s('S12 initial visible neck','M 514 196 L 536 199 L 539 240 L 513 235 Z','skin',10,'neck',1.8),
        s('S12 initial lowered profile skull','M 434 188 L 453 195 L 465 181 L 478 144 L 493 152 C 507 158 515 172 516 197 L 514 228 L 508 262 L 478 258 L 468 260 L 459 264 L 451 250 L 438 242 L 423 240 L 413 237 L 412 233 L 423 231 L 420 217 Z','skin',22,'head',2.5),
        s('S12 initial cheek side plane','M 433 189 L 440 193 L 429 217 L 429 231 L 422 235 L 437 241 L 423 239 L 414 236 L 415 234 L 423 231 L 422 217 Z','skin_shade',23,'head'),
        s('S12 initial angular crown across title band','M 378 207 L 391 171 L 406 116 L 460 106 L 499 142 L 518 162 L 519 193 L 512 194 L 509 172 L 497 155 L 479 144 L 466 178 L 463 187 L 458 196 L 437 188 L 426 213 L 423 228 L 410 231 L 386 219 Z','hair',24,'head',3.0),
        s('S12 initial crown shaded side','M 381 206 L 394 174 L 408 119 L 420 116 L 417 161 L 402 204 L 403 226 L 388 217 Z','hair_shade',25,'head'),
        stroke('S12 initial visible ear arch','M 470 179 C 476 157 483 155 493 160 L 501 166 L 499 178',26,'head',1.7),
        s('S12 initial slanted concentrating brow','M 442 230 C 447 215 455 203 459 202 L 457 208 L 446 231 Z','ink',27,'face'),
        s('S12 initial weighted profile eye','M 460 208 C 461 213 459 216 463 218 C 464 230 456 237 449 236 L 454 228 L 457 216 Z','ink',28,'face'),
        stroke('S12 initial closed work mouth','M 482 242 L 485 241 C 481 252 480 257 476 259',30,'face',1.5),
    ]

def head236():
    s=shape
    return [
        s('S12 deep bend neck','M 429 257 L 449 257 L 451 296 L 430 292 Z','skin',10,'neck',1.8),
        s('S12 deep bend separate profile skull','M 355 248 L 375 256 L 379 244 L 389 248 L 407 202 L 423 213 C 431 221 432 239 433 260 L 429 295 L 423 321 L 396 318 L 388 317 L 380 323 L 370 308 L 359 299 L 346 297 L 337 292 L 337 289 L 346 287 L 344 276 Z','skin',22,'head',2.5),
        s('S12 deep bend cheek side plane','M 355 249 L 362 252 L 352 275 L 351 287 L 346 291 L 358 297 L 346 295 L 340 291 L 347 287 L 346 276 Z','skin_shade',23,'head'),
        s('S12 deep bend angular crown under title','M 310 271 L 322 224 L 335 188 L 371 151 L 400 164 L 431 210 L 435 253 L 429 255 L 427 229 L 420 214 L 407 202 L 392 235 L 389 247 L 380 243 L 376 256 L 357 247 L 346 275 L 346 287 L 337 290 L 320 282 Z','hair',24,'head',3.0),
        s('S12 deep bend crown side plane','M 314 269 L 325 226 L 338 190 L 352 176 L 345 220 L 334 262 L 333 285 L 321 279 Z','hair_shade',25,'head'),
        stroke('S12 deep bend visible ear arch','M 393 238 C 400 221 405 220 413 224 L 421 229 L 418 240',26,'head',1.7),
        s('S12 deep bend concentrating brow','M 365 288 C 368 273 378 263 380 263 L 379 270 L 369 291 Z','ink',27,'face'),
        s('S12 deep bend weighted profile eye','M 382 272 C 383 278 382 281 386 282 C 390 291 383 299 379 301 L 373 300 C 373 293 378 283 378 279 Z','ink',28,'face'),
        stroke('S12 deep bend closed work mouth','M 406 302 L 408 301 C 404 313 403 318 399 319',30,'face',1.5),
    ]

def head244():
    s=shape
    return [
        s('S12 raised neck at hood','M 374 196 L 397 203 L 392 219 L 378 215 Z','skin',10,'neck',1.8),
        s('S12 raised separate left profile skull','M 282 179 L 309 163 L 327 157 L 342 147 L 360 117 L 378 132 L 384 146 L 379 183 L 371 214 L 359 236 L 336 230 L 327 226 L 319 228 L 313 212 L 305 204 L 298 201 L 288 197 L 283 190 Z','skin',22,'head',2.5),
        s('S12 raised cheek side plane','M 283 181 L 290 185 L 288 191 L 299 199 L 305 203 L 298 201 L 286 196 L 282 190 Z','skin_shade',23,'head'),
        s('S12 raised angular crown above title','M 258 138 L 300 78 L 347 78 L 370 113 L 386 140 L 382 152 L 377 144 L 361 117 L 347 137 L 334 159 L 320 169 L 306 174 L 297 184 L 283 187 L 279 190 L 266 181 Z','hair',24,'head',3.0),
        s('S12 raised crown side plane','M 261 138 L 302 81 L 312 81 L 301 118 L 286 155 L 280 185 L 268 179 Z','hair_shade',25,'head'),
        stroke('S12 raised partial ear arch above title','M 347 138 C 353 130 358 130 365 134 L 369 138',26,'head',1.7),
        s('S12 raised brow partly title occluded','M 309 176 L 313 178 L 309 193 L 306 194 Z','ink',27,'face'),
        s('S12 raised visible weighted eye','M 323 176 L 325 185 C 327 193 322 202 317 204 C 310 206 309 200 312 195 L 318 184 Z','ink',28,'face'),
        stroke('S12 raised closed work mouth','M 339 207 L 342 207 L 336 223 L 334 228',30,'face',1.5),
    ]

def initial_body235():
    s=shape
    return [
        s('S12 initial torso cropped at right','M 538 151 L 600 128 L 675 235 L 644 361 L 586 391 L 536 372 L 533 276 L 521 253 L 520 225 Z','red',6,'body',3.3),
        s('S12 initial collar edge','M 537 152 L 551 160 L 542 192 L 544 235 L 535 255 L 521 244 L 528 218 Z','red',12,'collar',2.0),
    ]

def initial_arms235():
    s=shape
    return [
        s('S12 initial far sleeve reaching tire','M 533 228 L 552 243 L 488 349 L 448 353 L 446 344 L 484 303 Z','red',4,'wheel_arm_far',2.6),
        s('S12 initial far spread fingers on tread','M 445 345 L 424 346 C 416 347 407 350 402 355 L 405 358 L 415 352 L 424 351 L 413 357 L 405 362 L 409 364 L 420 357 L 433 354 L 445 354 Z','skin',5,'wheel_hand_far',1.0),
        s('S12 initial near forearm cropped upper arm','M 563 234 L 585 255 L 542 335 L 495 376 L 492 345 L 517 296 Z','red',14,'wheel_arm_near',3.2),
        s('S12 initial near sleeve lit plane','M 566 243 L 575 256 L 533 333 L 499 365 L 498 347 L 523 299 Z','red_lit',15,'wheel_arm_near'),
        s('S12 initial near curved grip','M 492 348 L 488 373 L 478 375 L 479 369 L 483 366 C 474 365 465 363 459 368 L 452 372 L 448 370 L 453 361 L 462 355 L 475 352 Z','skin',18,'wheel_hand_near',1.1),
        stroke('S12 initial near grip crease','M 463 360 C 469 356 476 356 482 357',19,'wheel_hand_near',.5),
    ]

def early_legs236():
    s=shape
    return [
        s('S12 early cropped toe and visible sole','M 540 564 L 590 576 L 600 620 L 523 622 L 516 619 L 516 582 C 516 574 527 568 540 564 Z','shoe',1,'near_shoe',3.1),
        s('S12 early cropped bent near calf','M 560 390 L 598 400 L 565 460 L 596 540 L 578 578 L 548 571 L 540 541 C 527 528 517 504 513 484 L 508 458 C 506 450 523 436 542 423 Z','grey',2,'near_leg',3.7),
        s('S12 early cropped near trouser light plane','M 561 396 L 590 402 L 557 459 L 584 542 L 573 569 L 550 565 L 543 537 C 530 522 522 501 518 482 L 514 457 L 546 425 Z','grey_lit',3,'near_leg'),
    ]

def deep_body236():
    s=shape
    return [
        s('S12 deep back cropped torso','M 454 211 L 483 191 L 500 226 L 519 227 L 565 254 L 597 330 L 581 384 L 547 393 L 516 355 L 484 322 L 464 296 L 448 264 Z','red',6,'body',3.3),
        s('S12 deep back shade','M 499 231 L 520 231 L 559 257 L 589 330 L 577 377 L 549 387 L 521 350 L 491 315 Z','red_shade',7,'body'),
        s('S12 deep open hood collar','M 452 213 L 481 194 L 493 223 L 472 223 L 468 254 L 468 296 L 475 316 L 461 316 L 451 296 L 446 260 Z','red',12,'collar',1.8),
    ]

def deep_arms(frame):
    s=shape
    if frame<=237:
        far='M 460 268 L 478 285 L 482 307 L 466 328 L 440 343 L 407 348 L 406 367 L 442 370 L 477 357 L 501 333 L 501 318 L 482 282 Z'
        near='M 488 232 C 507 226 526 241 535 262 L 558 301 L 560 331 C 546 353 511 376 458 393 L 452 390 L 456 357 L 510 327 C 516 324 515 316 510 307 L 486 280 L 478 259 Z'
        lit='M 490 239 C 507 235 522 248 529 266 L 549 304 L 551 328 C 536 347 500 370 460 384 L 462 361 L 513 332 C 522 326 522 318 517 309 L 491 279 L 485 258 Z'
        far_hand='M 407 357 L 388 357 C 381 358 373 361 368 366 L 376 367 L 386 362 L 393 361 L 383 366 L 390 367 L 401 362 L 407 363 Z'
        near_hand='M 454 367 L 454 381 C 445 377 433 374 423 371 L 428 369 L 443 367 Z'
    elif frame==238:
        far='M 459 268 L 478 285 L 482 310 L 465 328 L 382 348 L 377 349 L 375 369 L 407 373 L 480 354 L 502 334 L 501 318 L 482 281 Z'
        near='M 488 232 C 506 226 526 239 531 258 L 543 297 C 550 321 540 339 527 345 L 425 391 L 423 358 L 482 334 L 502 320 C 504 312 494 287 489 278 L 481 260 Z'
        lit='M 491 239 C 507 235 521 245 525 262 L 537 298 C 542 317 534 333 523 340 L 431 381 L 430 361 L 486 338 L 508 322 C 510 311 499 286 495 277 L 487 258 Z'
        far_hand='M 375 357 L 355 356 C 348 358 341 361 337 367 L 344 368 L 356 362 L 365 360 L 353 366 L 359 368 L 370 364 L 376 364 Z'
        near_hand='M 423 366 L 423 384 C 414 379 399 375 388 371 L 395 368 L 411 367 Z'
    else:
        far='M 458 269 L 478 288 L 475 308 L 452 324 L 355 348 L 352 370 L 395 373 L 463 350 L 484 333 L 489 312 L 483 281 Z'
        near='M 488 232 C 508 228 528 239 531 258 L 535 310 C 536 333 534 342 522 348 L 406 391 L 400 388 L 399 352 L 480 326 L 490 315 L 483 279 Z'
        lit='M 492 240 C 508 235 521 247 525 262 L 529 309 C 531 328 526 339 517 343 L 407 382 L 405 356 L 483 331 L 496 317 L 490 279 Z'
        far_hand='M 350 357 L 332 358 C 323 360 317 365 313 369 L 319 371 L 330 365 L 339 363 L 329 368 L 337 370 L 346 365 L 352 365 Z'
        near_hand='M 400 361 L 403 380 L 401 389 L 397 392 L 394 387 L 397 382 L 388 378 L 382 382 L 378 384 L 373 381 L 370 377 L 378 369 L 390 364 Z'
    return [s('S12 deep far sleeve state'+str(frame),far,'red',4,'wheel_arm_far',2.6),
        s('S12 deep far contact fragments state'+str(frame),far_hand,'skin',5,'wheel_hand_far',1.0),
        s('S12 deep near sleeve state'+str(frame),near,'red',14,'wheel_arm_near',3.2),
        s('S12 deep near sleeve light state'+str(frame),lit,'red_lit',15,'wheel_arm_near'),
        s('S12 deep near visible contact state'+str(frame),near_hand,'skin',18,'wheel_hand_near',1.1)]

def late_arms242():
    s=shape
    return [
        s('S12 late far sleeve wrist adjusted','M 398 216 L 428 229 L 429 284 L 414 320 L 376 352 L 373 376 L 350 386 L 343 379 L 345 356 L 386 328 L 406 295 L 395 278 Z','red',4,'wheel_arm_far',2.6),
        s('S12 late far fingers after roll','M 344 359 L 331 359 C 319 360 309 364 303 369 L 309 370 L 320 365 L 327 365 L 316 370 L 323 372 L 334 367 L 342 368 L 343 375 L 336 375 L 336 379 L 348 379 Z','skin',5,'wheel_hand_far',1.0),
        s('S12 late near sleeve wrist adjusted','M 417 203 C 431 201 443 214 451 232 L 477 283 C 482 293 477 300 472 308 L 433 363 L 411 380 L 390 357 L 417 324 L 433 294 C 436 286 425 273 418 261 L 407 245 L 404 221 Z','red',14,'wheel_arm_near',3.2),
        s('S12 late near sleeve light adjusted','M 415 208 C 426 205 438 218 444 234 L 470 283 C 476 292 470 300 465 307 L 429 358 L 412 374 L 397 357 L 423 325 L 439 295 C 441 286 430 271 422 256 L 411 240 L 409 222 Z','red_lit',15,'wheel_arm_near'),
        s('S12 late curved separated tread fingers','M 389 357 L 406 375 L 401 383 C 399 387 396 384 397 381 L 400 378 L 391 380 C 383 381 379 386 377 390 L 376 397 C 374 402 371 402 371 398 L 372 387 L 369 394 L 369 400 C 367 402 364 400 365 396 L 367 383 C 372 373 381 364 389 357 Z','skin',18,'wheel_hand_near',1.1),
        stroke('S12 late relaxed finger crease','M 376 382 L 372 395',19,'wheel_hand_near',.5),
    ]

def raised_body244():
    s=shape
    return [
        s('S12 raised back and hoodie silhouette','M 391 147 L 436 132 L 459 181 L 507 226 L 550 272 L 568 320 L 559 362 C 539 371 519 377 500 381 L 470 337 L 449 307 L 418 277 L 391 253 L 383 211 Z','red',6,'body',3.3),
        s('S12 raised back shadow','M 447 168 L 466 190 L 501 229 L 540 276 L 557 319 L 552 358 L 503 376 L 475 334 L 453 304 L 441 257 Z','red_shade',7,'body'),
        s('S12 raised hood collar','M 390 148 L 409 145 L 407 175 L 398 201 L 395 236 L 413 262 L 414 277 L 391 255 L 382 241 L 382 208 Z','red',12,'collar',1.8),
    ]

def raised_arms244():
    s=shape
    rows=[
        s('S12 raised far sleeve','M 411 212 L 433 228 L 428 276 L 408 309 L 378 351 L 375 379 L 357 388 L 347 381 L 346 354 L 377 300 L 392 263 L 397 230 Z','red',4,'wheel_arm_far',2.6),
        s('S12 raised far visible hand','M 346 366 L 336 367 C 329 369 322 372 317 375 L 324 377 L 333 373 L 344 372 L 344 378 L 335 379 L 346 381 Z','skin',5,'wheel_hand_far',1.0),
        s('S12 raised near sleeve','M 416 157 C 434 155 443 170 449 192 L 462 255 C 466 268 464 283 459 296 L 433 352 L 411 380 L 391 360 L 414 320 L 428 276 C 431 267 424 238 418 217 L 409 191 L 408 173 Z','red',14,'wheel_arm_near',3.2),
        s('S12 raised near sleeve light','M 419 162 C 432 162 438 175 442 194 L 455 256 C 459 268 458 280 453 293 L 428 349 L 411 374 L 398 359 L 420 321 L 435 277 C 437 266 429 235 424 215 L 415 190 L 414 174 Z','red_lit',15,'wheel_arm_near'),
    ]
    t={'scale':1.,'rotation_degrees':0.,'translation_canvas':[2.,0.],'pivot_canvas':[0.,0.]}
    rows.extend(dict(r,name=r['name']+' raised hold',path=transform_path(r['path'],**t))for r in late_arms242()if r['group']=='wheel_hand_near')
    return rows
