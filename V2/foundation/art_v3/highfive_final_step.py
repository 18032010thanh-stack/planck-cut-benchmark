"""One separately drawn final inward step, visible only at film frame599.

The observed profile heads and clasp retain their view. New neck, cloth,
forearm, bent trouser and stepping-shoe contours describe the weight change;
no leg or body part is rotated or stretched into this final pose. Construction
empties document joint/contact targets and never contribute rendered pixels.
"""
import json
import bpy
from mathutils import Vector

FINAL_CLASP=(304.0,455.0)
FINAL_HERO_SOLE=(250.0,714.0)
FINAL_FRIEND_SOLE=(354.0,729.0)


def _last_visibility(objects,visible):
    # A half-frame state boundary keeps the entire0.45shutter of F598 intact.
    for ob in objects:
        for f in (598.5,599):
            ob.hide_render=not visible;ob.hide_viewport=not visible
            ob.keyframe_insert(data_path='hide_render',frame=f)
            ob.keyframe_insert(data_path='hide_viewport',frame=f)
        for fc in ob.animation_data.action.fcurves:
            if fc.data_path in {'hide_render','hide_viewport'}:
                for kp in fc.keyframe_points:kp.interpolation='CONSTANT'


def hold_final_boundary(objects):
    """Preserve old matrices through F598's shutter, then switch at598.5."""
    for ob in objects:
        action=ob.animation_data.action if ob.animation_data else None
        if action is None:continue
        for fc in action.fcurves:
            if fc.data_path not in {'location','rotation_quaternion','rotation_euler','scale'}:continue
            previous=fc.evaluate(598);final=fc.evaluate(599)
            for kp in fc.keyframe_points:
                if abs(kp.co.x-598)<1e-6:kp.interpolation='CONSTANT'
            # The film root baker makes transform curves linear. This guard
            # key preserves the old state through the latest598 shutter sample
            # (598.225), even after that generic bake changes interpolation.
            guard=fc.keyframe_points.insert(598.25,previous,options={'FAST'})
            guard.interpolation='CONSTANT'
            pt=fc.keyframe_points.insert(598.5,final,options={'FAST'})
            pt.interpolation='CONSTANT';fc.update()


def _new_draw(d,rows):
    before=len(d.layers)
    for name,path,color,layer,ink in rows:
        d.shape('final599 '+name,path,color,layer,'final step599',(270,480),ink)
    new=d.layers[before:]
    for ob in new:
        for f in (581,598):
            ob.hide_render=True;ob.hide_viewport=True
            ob.keyframe_insert(data_path='hide_render',frame=f)
            ob.keyframe_insert(data_path='hide_viewport',frame=f)
        ob['final_step_authorship']='Independently authored final-step contour; no source pixels or automatic path tracing'
    _last_visibility(new,True)
    return new


def _head_translation(d,dx,dy):
    sc=d.scene;sc.frame_set(598);bpy.context.view_layer.update()
    ob=d.groups['profile head'];position=ob.location.copy()+Vector((dx*d.unit,-dy*d.unit,0))
    for f in (598.5,599):
        ob.location=position;ob.keyframe_insert(data_path='location',frame=f)
    hold_final_boundary([ob])


def _support(d,joints,primary,far):
    group=d.group('final step599 construction',(270,480))
    group['render_policy']='Construction only; non-rendering empty landmarks'
    group['joint_canvas_json']=json.dumps(joints,sort_keys=True)
    for name,xy in joints.items():
        ob=bpy.data.objects.new(d.name+' FINAL599 SUPPORT '+name,None)
        d.collection.objects.link(ob);ob.parent=group
        ob.location=((xy[0]-270)*d.unit,(480-xy[1])*d.unit,0)
        ob.hide_render=True;ob.hide_viewport=True;ob['pose_support_only']=True
        ob['visible_film_frame']=599
    d.root['final_step_primary_sole_canvas']=list(primary)
    d.root['final_step_far_sole_canvas']=list(far)
    d.root['final_step_shared_clasp_canvas']=list(FINAL_CLASP)
    d.root['final_step_method']='Independent2D body/limb contours with hidden joint support; same-view head translation and retained clasp'


def install_final_step599(hero,friend):
    """Add the frame599 drawing without changing earlier evaluated artwork."""
    # Keep only same-view heads, the common clasp, and the friend's planted
    # near shoe. Every moving torso/limb is a new action-specific contour.
    for d in (hero,friend):
        keep={'profile head'}|({'contact palm'} if d is hero else set())
        shoes={'near broad white sneaker','sneaker upper highlight'} if d is friend else set()
        old=[ob for ob in d.layers if ob.parent not in [d.groups[k] for k in keep]
             and ob.get('shape_label') not in shoes]
        _last_visibility(old,False)

    _new_draw(hero,[
      ('far bent trouser','M 222 559 L 243 562 C 246 582 248 602 241 621 C 233 638 222 653 216 671 L 214 686 L 199 684 L 204 660 C 212 641 223 622 224 607 L 217 581 Z ','grey',1,2.7),
      ('far trouser light','M 224 566 L 236 566 C 238 586 239 606 234 620 L 211 672 L 207 680 L 202 679 L 207 660 C 217 640 228 619 229 605 Z ','grey_lit',2,0),
      ('near bent trouser','M 242 559 C 256 566 266 585 271 603 C 275 615 269 636 266 650 L 261 684 C 246 691 228 689 218 680 L 225 666 C 234 647 238 630 236 614 L 229 589 L 223 562 Z ','grey',3,2.7),
      ('near trouser light','M 245 568 C 257 578 264 594 266 607 C 268 620 261 639 259 653 L 254 679 L 238 683 L 242 663 C 250 643 251 627 249 613 L 238 584 Z ','grey_lit',4,0),
      ('far stepping shoe','M 202 680 L 220 681 L 223 695 C 214 702 196 700 190 694 L 192 687 Z ','shoe',5,2.5),
      ('near stepping shoe','M 221 680 C 236 686 250 688 266 682 L 279 694 L 280 707 C 259 715 235 714 218 704 L 217 696 Z ','shoe',5,2.5),
      ('neck bridge','M 239 433 L 258 442 L 255 460 L 230 453 Z ','skin',6,2),
      ('lowered far sleeve','M 259 470 C 272 487 281 509 294 530 L 290 543 C 278 534 267 522 256 510 L 249 490 Z ','red_shade',7,2.5),
      ('lowered sleeve light','M 263 480 C 273 495 283 518 292 531 L 288 536 C 276 525 265 511 258 496 Z ','red',8,0),
      ('lowered hand','M 290 537 C 295 540 299 543 302 548 L 305 553 C 306 556 303 557 301 554 L 295 550 L 302 557 C 303 560 300 561 298 558 L 293 554 L 299 561 C 299 564 296 565 294 562 L 288 554 C 285 549 286 543 290 537 Z ','skin',9,1.25),
      ('hoodie torso','M 221 444 C 232 440 245 445 255 453 C 262 463 266 478 268 495 C 269 519 264 543 261 563 L 222 560 C 217 537 218 514 218 490 L 211 460 Z ','red_shade',10,2.8),
      ('hoodie torso light','M 223 451 C 235 448 244 454 251 462 C 255 480 255 500 252 519 L 246 557 L 223 555 C 220 531 222 507 222 489 Z ','red',11,0),
      ('hood folded roll','M 222 443 C 233 440 247 447 255 454 L 259 467 C 245 459 233 454 221 454 L 214 455 L 211 447 Z ','red',12,2.2),
      ('hood inner shade','M 225 446 C 235 447 247 453 255 458 L 258 465 C 246 460 234 455 222 455 Z ','red_shade',13,0),
      ('contact bent sleeve','M 306 460 L 290 448 C 281 462 265 481 251 491 C 242 479 234 463 226 457 L 221 480 C 231 496 244 512 258 505 C 278 492 297 474 306 460 Z ','red',14,2.6),
      ('contact sleeve shade','M 303 459 L 297 454 L 256 495 C 246 500 234 487 227 471 L 222 479 C 232 495 245 507 257 503 C 278 490 294 474 303 459 Z ','red_shade',15,0),
    ])
    _new_draw(friend,[
      ('far bent trouser','M 347 563 L 369 566 C 362 587 346 607 332 624 L 321 657 L 318 681 L 296 683 C 293 665 298 643 307 622 C 316 599 326 578 333 565 Z ','grey',1,2.7),
      ('far stepping shoe','M 297 679 L 319 679 C 323 688 331 692 342 693 L 343 705 C 326 710 300 708 285 701 L 286 690 Z ','shoe',2,2.6),
      ('near bent trouser','M 339 563 L 378 565 C 368 589 350 613 351 633 C 352 652 366 675 382 691 C 368 700 344 698 328 690 L 327 675 C 330 658 323 642 323 626 C 324 606 335 579 339 563 Z ','grey',3,2.8),
      ('near trouser light','M 344 570 L 369 570 C 358 596 343 616 342 633 C 342 650 352 672 365 685 L 341 689 C 338 675 333 655 332 637 C 330 618 340 588 344 570 Z ','grey_lit',4,0),
      ('neck bridge','M 342 434 L 366 434 L 374 452 L 345 454 Z ','tan',7,1.8),
      ('contact bent far forearm','M 337 486 L 324 482 L 318 470 C 314 465 310 463 306 460 L 299 455 C 296 454 294 452 296 450 C 300 448 305 451 310 454 C 317 458 321 464 323 469 L 339 473 Z ','tan',8,1.8),
      ('polo torso','M 350 450 C 365 444 386 448 396 461 C 400 484 393 531 383 567 C 367 571 348 569 332 565 C 331 541 331 511 331 485 C 331 467 338 457 350 450 Z ','green',10,2.6),
      ('polo side light','M 349 456 C 340 462 337 475 337 490 L 337 560 C 349 564 362 566 374 564 L 377 485 L 381 454 Z ','green_lit',11,0),
      ('polo side shade','M 389 454 C 398 465 397 486 393 509 L 382 567 L 372 567 C 376 539 379 506 378 484 Z ','green_shade',12,0),
      ('near polo sleeve','M 381 455 C 396 455 405 468 402 481 L 396 493 C 385 494 373 487 369 481 L 366 468 Z ','green',13,2.5),
      ('near relaxed forearm','M 396 486 C 402 489 401 496 394 502 L 381 516 C 374 525 369 537 367 548 L 365 558 C 364 562 361 562 360 558 L 361 546 L 357 558 C 355 561 352 559 354 555 L 358 541 L 351 553 C 349 555 347 552 349 549 L 358 530 C 363 518 371 508 378 502 L 389 490 Z ','tan',14,1.7),
      ('polo collar','M 349 443 C 363 439 382 441 391 447 L 390 456 L 377 454 L 363 466 L 350 460 L 340 467 L 329 454 C 335 448 343 446 349 443 Z ','green',16,2),
      ('polo collar underside','M 352 447 L 350 456 L 363 463 L 373 454 L 380 447 L 367 447 L 358 456 Z ','green_shade',17,0),
    ])
    before=len(friend.layers)
    friend.stroke('final599 far finger crease','M 300 450 C 305 451 310 456 313 459',31,.65,'final step599',(270,480))
    new=friend.layers[before:]
    for ob in new:
        for f in (581,598):
            ob.hide_render=True;ob.hide_viewport=True
            ob.keyframe_insert(data_path='hide_render',frame=f);ob.keyframe_insert(data_path='hide_viewport',frame=f)
    _last_visibility(new,True)
    _head_translation(hero,8,1);_head_translation(friend,-7,1)
    _support(hero,{'head':[248,414],'neck':[245,445],'shoulder':[231,461],'elbow':[252,495],
                  'clasp':FINAL_CLASP,'hip':[242,560],'knee_near':[255,614],'knee_far':[233,614],
                  'ankle_near':[246,686],'ankle_far':[211,683]},FINAL_HERO_SOLE,(208,700))
    _support(friend,{'head':[361,412],'neck':[358,444],'shoulder':[339,470],'elbow':[322,477],
                    'clasp':FINAL_CLASP,'hip':[354,564],'knee_near':[338,632],'knee_far':[317,627],
                    'ankle_near':[354,694],'ankle_far':[308,683]},FINAL_FRIEND_SOLE,(314,709))

