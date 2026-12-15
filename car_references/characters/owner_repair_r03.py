"""Source-specific kneeling drill work and detached-wheel body views.

S11 is the observed upper-fender drill action with the wheel still fitted.
S12 is a separate left-profile bend around the existing detached tire.
Source floor silhouettes are not ankle/knee joint centres. Native support,
tool wrap and limb-depth continuity remain explicit validation tasks.
"""
from __future__ import annotations
import math

from .artwork_r01 import shape,stroke

SOURCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
# Source-interior pressure pads on the unchanged actual drill handle.
# All four witnesses hit native polygon1156; artwork/props remain unchanged.
_S11_SOURCE_PRESSURE_PADS_R12 = {229: [290.0, 547.75], 230: [290.0, 547.5], 231: [290.0, 547.25], 232: [290.0, 547.25]}

AVAILABLE_CANONICAL_FRAMES=[226,241]
S11_PALETTE={'ink':'0D0602','skin':'E79871','skin_shade':'E89777',
    'hair':'2B170E','hair_shade':'291710','red':'B60000','red_shade':'9A0000',
    'red_lit':'C61A14','grey':'645B4C','grey_lit':'716858','shoe':'998D75'}
S12_PALETTE={'ink':'090300','skin':'DB8F6B','skin_shade':'DA916E',
    'hair':'331B11','hair_shade':'2A160F','red':'AB0003','red_shade':'9E0000',
    'red_lit':'B50E0B','grey':'5D5548','grey_lit':'6D6454','shoe':'8E836D'}


def kneel226():
    s=shape
    return [
        s('S11 actual trailing shoe silhouette','M 145 593 L 159 599 L 142 643 L 127 656 C 119 663 114 659 105 653 L 103 651 Z','shoe',1,'rear_toe',2.4),
        s('S11 forward support shoe under raised thigh','M 230 632 L 266 625 L 280 631 L 282 647 C 267 650 251 650 231 650 Z','shoe',2,'front_sole',2.4),
        s('S11 raised forward trouser leg','M 230 564 L 267 560 L 282 565 C 288 573 283 592 277 605 C 269 620 252 629 230 634 L 221 620 Z','grey',3,'front_leg',2.6),
        s('S11 forward thigh soft plane','M 234 568 L 266 564 L 278 569 C 279 582 275 596 269 604 C 256 615 245 622 231 626 L 227 616 Z','grey_lit',3.1,'front_leg'),
        stroke('S11 forward trouser fold','M 233 582 L 230 596 L 255 592 L 269 586',3.2,'front_leg',1.4),
        s('S11 kneeling thigh shin and supported knee','M 186 578 L 229 584 L 229 658 C 221 663 195 660 177 660 L 155 657 L 143 660 L 136 655 L 145 601 L 191 614 Z','grey',4,'knee_floor',2.8),
        s('S11 rear shin lit plane','M 147 605 L 185 620 L 201 635 L 212 652 L 177 657 L 155 654 L 144 658 L 140 653 Z','grey_lit',4.1,'knee_floor'),
        stroke('S11 knee cloth fold','M 198 622 C 207 630 213 638 216 647',4.2,'knee_floor',1.0),
        s('S11 hoodie back and lower torso','M 213 470 L 237 470 L 257 493 L 267 514 L 255 531 L 237 548 L 229 582 C 226 591 203 584 187 580 L 185 555 C 185 541 200 514 213 498 L 209 490 Z','red',6,'body',2.5),
        s('S11 hoodie back neck hood','M 212 470 L 238 470 L 257 494 L 249 509 L 239 496 L 220 491 Z','red',8,'collar',2.0),
        s('S11 hood inner plane','M 220 473 L 237 473 L 253 494 L 248 501 L 236 487 Z','red_lit',9,'collar'),
        s('S11 neck tilted toward work','M 250 472 L 267 488 L 273 498 L 264 503 L 255 493 L 246 481 Z','skin',10,'neck',1.6),
        s('S11 near bent sleeve','M 234 496 C 246 495 252 505 251 519 L 250 536 L 278 532 C 285 532 290 534 290 540 L 287 550 C 278 557 253 563 237 563 C 230 563 227 556 227 549 L 228 514 Z','red',14,'tool_arm',2.4),
        s('S11 sleeve warm lit plane','M 238 499 C 246 501 249 508 247 521 L 246 540 L 278 536 C 283 535 286 536 286 540 L 282 545 L 244 552 C 238 551 236 546 237 536 Z','red_lit',15,'tool_arm'),
        stroke('S11 continuous elbow fold','M 230 550 C 233 556 236 559 243 559',15.1,'tool_arm',.8),
        s('S11 fresh downward right profile skull','M 253 442 L 271 459 L 283 472 L 289 467 L 297 472 L 307 467 L 307 479 L 300 490 L 298 499 L 291 499 L 283 503 L 276 508 L 263 495 L 255 480 L 248 464 Z','skin',22,'head',1.8),
        s('S11 profile cheek side plane','M 253 444 L 261 453 L 260 475 L 268 491 L 278 505 L 276 506 L 264 495 L 256 479 L 250 463 Z','skin_shade',23,'head'),
        s('S11 tilted angular brown crown','M 255 420 L 289 419 L 320 450 L 306 471 L 297 471 L 289 466 L 283 472 L 268 460 L 254 444 L 250 451 L 248 444 Z','hair',24,'head',2.1),
        s('S11 crown shaded side','M 256 422 L 264 422 L 263 441 L 279 462 L 282 469 L 268 458 L 254 442 L 250 448 L 250 443 Z','hair_shade',25,'head'),
        stroke('S11 near ear fold','M 259 467 C 261 460 266 462 269 465',26,'head',1.05),
        s('S11 concentrating brow','M 286 479 L 300 484 L 299 486 L 286 481 Z','ink',27,'face'),
        s('S11 downward heavy eye','M 287 484 C 291 487 295 488 298 488 C 296 494 292 494 288 491 Z','ink',28,'face'),
        stroke('S11 small closed work mouth','M 282 497 L 286 501 L 289 500',30,'face',1.0),
        s('S11 visible gripping palm and relaxed wrapped fingertips','M 286 536 C 291 535 294 539 294 543 L 299 545 C 301 547 299 550 297 548 L 295 546 L 295 551 L 298 553 C 300 556 298 558 296 556 L 293 552 L 294 557 C 294 560 291 561 290 557 L 288 552 L 285 554 L 284 551 L 286 546 Z','skin',36,'tool_hand',.9),
        stroke('S11 gripping index crease','M 290 541 L 292 547',37,'tool_hand',.4),
    ]


def wheel241():
    s=shape
    return [
        s('S12 visible planted near shoe','M 469 565 L 540 575 L 558 582 L 558 621 L 482 625 L 435 622 L 432 618 L 432 591 C 433 577 448 569 469 565 Z','shoe',1,'near_shoe',3.1),
        s('S12 bent visible trouser leg','M 518 384 L 558 375 L 568 416 L 501 459 L 538 538 L 559 564 L 559 581 L 510 576 L 469 564 L 443 492 L 431 453 C 434 439 463 417 483 402 Z','grey',2,'near_leg',3.7),
        s('S12 near trouser lit fold','M 520 390 L 555 382 L 558 412 L 492 458 L 529 540 L 543 565 L 512 570 L 477 560 L 455 492 L 446 455 L 488 414 Z','grey_lit',3,'near_leg'),
        s('S12 far bent sleeve behind wheel','M 398 216 L 428 229 L 429 284 L 411 318 L 373 349 L 370 373 L 347 383 L 340 376 L 342 353 L 383 325 L 404 294 L 395 278 Z','red',4,'wheel_arm_far',2.6),
        s('S12 far fingers above tire','M 341 356 L 328 356 C 316 357 306 361 300 366 L 306 367 L 317 362 L 324 362 L 313 367 L 320 369 L 331 364 L 339 365 L 340 372 L 333 372 L 333 376 L 345 376 Z','skin',5,'wheel_hand_far',1.0),
        s('S12 bent back and hoodie silhouette','M 397 183 L 431 180 L 488 218 L 543 271 L 565 316 L 558 371 C 543 380 519 384 499 387 L 468 345 L 451 317 L 418 286 L 395 266 L 388 217 Z','red',6,'body',3.3),
        s('S12 back cloth shadow','M 450 201 L 480 218 L 531 269 L 553 316 L 550 368 L 502 382 L 472 341 L 454 310 L 441 264 Z','red_shade',7,'body'),
        s('S12 neck at deep hood','M 360 225 L 392 215 L 397 246 L 379 248 L 363 241 Z','skin',10,'neck',1.8),
        s('S12 opened hood collar','M 394 182 L 417 184 L 412 210 L 403 231 L 400 267 L 413 276 L 398 274 L 387 264 L 387 223 Z','red',12,'collar',1.8),
        s('S12 near shoulder and bent forearm sleeve','M 417 203 C 431 201 443 214 451 232 L 477 283 C 482 293 477 300 472 308 L 428 366 L 404 383 L 383 358 L 413 323 L 429 293 C 432 285 423 273 416 261 L 407 245 L 404 221 Z','red',14,'wheel_arm_near',3.2),
        s('S12 shoulder and forearm lit plane','M 415 208 C 426 205 438 218 444 234 L 470 283 C 476 292 470 300 465 307 L 425 359 L 405 377 L 390 358 L 419 324 L 435 294 C 438 286 428 271 420 256 L 411 240 L 409 222 Z','red_lit',15,'wheel_arm_near'),
        s('S12 near curved fingers wrapping tread edge','M 383 357 L 396 370 L 395 378 C 390 383 389 384 387 382 L 389 375 C 381 376 375 380 373 385 L 371 394 C 370 397 367 397 367 393 L 368 382 L 364 391 L 364 397 C 361 399 359 397 360 393 L 361 383 C 365 373 373 364 383 357 Z','skin',18,'wheel_hand_near',1.1),
        stroke('S12 tread finger crease','M 369 381 L 366 392',19,'wheel_hand_near',.5),
        s('S12 independent left profile bending skull','M 295 171 L 335 155 L 373 173 L 377 195 L 370 226 L 367 242 L 358 239 L 350 252 L 344 260 L 326 252 L 321 248 L 307 251 L 305 240 L 293 226 L 282 217 L 277 200 Z','skin',22,'head',2.5),
        s('S12 cheek side plane','M 295 174 L 304 172 L 301 196 L 294 212 L 309 233 L 311 248 L 307 248 L 304 239 L 293 225 L 282 216 L 279 200 Z','skin_shade',23,'head'),
        s('S12 angular profile crown partly behind source title','M 267 137 L 307 103 L 353 106 L 375 150 L 376 176 L 366 197 L 361 193 L 363 177 L 342 166 L 322 177 L 308 177 L 296 190 L 286 209 L 276 201 L 260 188 L 257 174 Z','hair',24,'head',3.0),
        s('S12 profile crown side plane','M 267 139 L 307 106 L 316 108 L 314 146 L 302 172 L 293 187 L 285 205 L 277 199 L 263 186 L 261 174 Z','hair_shade',25,'head'),
        s('S12 downward profile brow','M 310 191 C 304 195 300 204 298 216 L 301 216 C 304 206 309 200 314 196 Z','ink',27,'face'),
        s('S12 visible downward weighted eye','M 316 203 C 319 206 317 212 318 216 C 320 225 314 231 309 231 C 303 231 304 223 307 217 Z','ink',28,'face'),
        stroke('S12 closed concentration mouth','M 335 234 L 332 234 L 329 244 L 326 252',30,'face',1.2),
    ]


def get_pose_spec(shot_id,frame):
    if (isinstance(frame,bool) or not isinstance(frame,(int,float)) or
            not math.isfinite(frame) or int(frame)!=frame):
        return None
    if shot_id=='V01_S11' and 219<=frame<=232:
        spec={'factory':kneel226,'drawing_id':'owner_s11_right_profile_drill_kneel',
            'reference_frame':226,'frames':[219,232],'view':'right_profile_kneeling',
            'expression':'downward_heavy_eye_small_closed_work_mouth','palette':S11_PALETTE,
            'head_pivot':[274,501],'body_pivot':[213,581],
            'eye_centres_canvas':{'visible_near':[292,490]},
            'head_landmarks_canvas':{'crown':[276,420],'chin':[276,508],'neck':[262,496]},
            'contact_landmarks_canvas':{'rear_toe_floor':[118,662],'knee_floor':[221.5,661.5],
                'front_sole_floor':[281.5,648.5],'drill_grip':[291,548]},
            'contact_groups':{'rear_toe_floor':'rear_toe','knee_floor':'knee_floor',
                'front_sole_floor':'front_sole','drill_grip':'tool_hand'},
            'contact_layers':{'rear_toe_floor':1,'knee_floor':4,'front_sole_floor':2,'drill_grip':36},
            'ground_sole_landmarks':{'rear_toe_floor':[118,662],'knee_floor':[221.5,661.5]},
            'ground_surface':'Garage floor','depth_anchor':'repair_kneel',
            'secondary_grounded_groups':{'landmark':'front_sole_floor','sole_group':'front_sole','groups':['front_leg','front_sole']},
            'native_plane_contacts':[{'landmark':'drill_grip','group':'tool_hand','clearance_m':.0015,
                'mesh_name':'V01_S11_ORIGINAL_POLYHAVEN_DRILL'}],
            'contact_binding_status':'NATIVE_KNEELING_GROUND_AND_TOOL_PLANES',
            'support_status':'VISIBLE_KNEE_TRAILING_TOE_AND_FORWARD_SOLE_OUTLINE_SUPPORTS_NATIVE_BINDING_PENDING_NOT_JOINT_CENTRES',
            'gaze_status':'OBSERVED_DOWNWARD_PROFILE_TOWARD_UPPER_FENDER_WORK_NO_ADDED_IRIS',
            'native_dependencies':['repair_kneel','owner_s11_knee_floor','owner_s11_rear_toe_floor','owner_s11_front_sole_floor','drill_grip','repair_front_contact'],
            'ground_source_evidence':{'knee_floor':{'observed_frame':226,'source_pixel1080':[443,1323],'is_joint_centre':False},
                'rear_toe_floor':{'observed_frame':226,'source_pixel1080':[236,1324],'is_joint_centre':False},
                'front_sole_floor':{'observed_frame':226,'source_pixel1080':[563,1297],'is_joint_centre':False}}}
    elif shot_id=='V01_S12' and frame==241:
        spec={'factory':wheel241,'drawing_id':'owner_s12_profile_wheel_bend_late',
            'reference_frame':241,'frames':[241,241],'view':'left_profile_bend',
            'expression':'heavy_downward_eye_closed_mouth','palette':S12_PALETTE,
            'head_pivot':[358,239],'body_pivot':[510,375],
            'eye_centres_canvas':{'visible_near':[312,221]},
            'head_landmarks_canvas':{'crown':[330,104],'chin':[344,260],'neck':[376,237]},
            'contact_landmarks_canvas':{'near_sole':[486,625.5],'wheel_far_grip':[326,365],'wheel_near_grip':[368,389]},
            'contact_groups':{'near_sole':'near_shoe','wheel_far_grip':'wheel_hand_far','wheel_near_grip':'wheel_hand_near'},
            'contact_layers':{'near_sole':1,'wheel_far_grip':5,'wheel_near_grip':18},
            'single_visible_sole':{'landmark':'near_sole','group':'near_shoe'},
            'ground_surface':'Garage floor','depth_anchor':'wheel_work_bend',
            'native_plane_contacts':[{'landmark':name,'group':group,'clearance_m':.0015,'mesh_name':'V01_REPAIR_DETACHED_WHEEL'}
                for name,group in [('wheel_far_grip','wheel_hand_far'),('wheel_near_grip','wheel_hand_near')]],
            'contact_binding_status':'NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE',
            'support_status':'VISIBLE_NEAR_SOLE_ONLY_FAR_BODY_OUTSIDE_CROP_NATIVE_TREAD_GRIP_AND_SUPPORT_PENDING',
            'gaze_status':'OBSERVED_LEFT_PROFILE_EYE_DOWN_TOWARD_HELD_TIRE_NO_ADDED_IRIS',
            'native_dependencies':['wheel_work_bend','wheel_grip_L','wheel_grip_R','detached_wheel_top','ground'],
            'ground_source_evidence':{'near_sole':{'observed_frame':242,'source_pixel1080':[972,1251],'source_hold_covers241242243':True},'far_leg':{'outside_crop':True,'support_contact_claimed':False}}}
    else:return None
    from .owner_repair_tracks_r03 import placement_at,receipt_at
    spec.update(source_sha256=SOURCE_SHA256,
        measured_placement=placement_at(shot_id,frame),
        placement_evidence=receipt_at(shot_id,frame),
        native_visibility_flags={'visible_shadow':True},native_visual_pass=False,native_motion_pass=False,
        warning='Combined ground and hand bindings are mandatory. S11 floor outlines are not anatomical joints; source title hides part of S12 crown. The source-complete S12 library routes neighbouring frames to independently authored head/arm/hand states; this module retains its F241 foundation.')
    if shot_id == 'V01_S11' and frame in _S11_SOURCE_PRESSURE_PADS_R12:
        spec['contact_landmarks_canvas']['drill_grip'] = list(_S11_SOURCE_PRESSURE_PADS_R12[frame])
        spec['contact_pad_evidence_r12'] = {
            'kind': 'SOURCE_SKIN_INTERIOR_PRESSURE_WITNESS_ON_ACTUAL_DRILL_HANDLE',
            'frame': int(frame), 'source_sha256': SOURCE_SHA256,
            'original_outer_marker_canvas': [291., 548.],
            'native_surface_polygon': 1156,
            'source_artwork_placement_and_native_prop_unchanged': True,
            'native_visual_or_motion_pass': False}
    return spec
