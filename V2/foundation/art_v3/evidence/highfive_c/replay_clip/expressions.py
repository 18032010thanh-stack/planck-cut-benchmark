"""Observed front-expression states185–199 with native Blender actions.

Head proportions, compact hands and the relaxed closed mouth are authored from
the actual source keys. Intermediate191–195 framing is interpolation pending
the clean-motion review, not a claim of frame-by-frame measurement.
"""
import json
import bpy
from mathutils import Matrix,Vector
from drawing import hero_grimace194
from motion import curve_family,constant_visibility


def key_group(d,group,rows):
    ob=d.groups[group];rest=ob.location.copy()
    for f,dx,dy,sx,sy in rows:
        ob.location=rest+Vector((dx*d.unit,-dy*d.unit,0));ob.scale=(sx,sy,1)
        ob.keyframe_insert(data_path='location',frame=f);ob.keyframe_insert(data_path='scale',frame=f)
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'


def front_185_199(scene):
    scene.frame_set(194);bpy.context.view_layer.update()
    d=hero_grimace194(scene,float(scene.camera.data.dof.focus_distance))
    original=list(d.layers)
    body=('torso',(273,724));head=('head',(275,579));hood=('hood',(276,602))
    def s(name,path,color,layer,where=body,ink=0):return d.shape(name,path,color,layer,*where,outline=ink)
    def line(name,path,layer,width=2,where=head):return d.stroke(name,path,layer,width,*where)
    # The head-tilt and camera-pop are not a uniform full-character zoom.
    key_group(d,'head',[(185,-12,-51,.67,.60),(186,-12,-50,.66,.60),(190,-10,-51,.64,.59),
                        (191,-10,-51,.64,.59),(194,0,0,1,1),(195,0,0,1,1),
                        (196,-16,-40,.76,.75),(199,-12,-38,.78,.77)])
    key_group(d,'torso',[(185,-12,-11,.88,.86),(186,-12,-11,.88,.86),(190,-10,-5,.90,.92),
                         (191,-10,-5,.90,.92),(194,0,0,1,1),(195,0,0,1,1),
                         (196,-14,0,.90,.96),(199,-10,0,.90,.98)])
    key_group(d,'hood',[(185,-12,-30,.80,.47),(186,-12,-30,.80,.47),(190,-10,-30,.80,.50),
                        (191,-10,-30,.80,.50),(194,0,0,1,1),(195,0,0,1,1),
                        (196,-14,-29,.80,.80),(199,-12,-28,.81,.81)])
    key_group(d,'left arm',[(185,5,-17,.45,.65),(186,5,-17,.45,.65),(190,6,-35,.43,.60),
                            (191,6,-35,.43,.60),(194,0,0,1,1),(195,0,0,1,1),
                            (196,-5,-10,.40,.84),(199,-2,-3,.42,.86)])
    key_group(d,'right arm',[(185,-10,-17,.70,.65),(186,-10,-17,.70,.65),(190,-12,-35,.65,.60),
                             (191,-12,-35,.65,.60),(194,0,0,1,1),(195,0,0,1,1),
                             (196,-13,-10,.55,.84),(199,-10,-3,.57,.86)])

    s('front trousers below hoodie','M 176 927 L 353 926 L 382 1060 L 151 1060 Z','grey',0,body,6)
    s('front trousers left light','M 180 931 L 261 940 L 240 1060 L 155 1060 Z','grey_lit',.1,body)
    # A connected neck becomes visible when the head returns to its smaller
    # medium-shot drawing. It is hidden naturally behind the large194 face.
    s('front medium neck bridge','M 230 523 L 297 524 L 298 547 C 279 562 250 559 231 546 Z','skin',7.5,('front neck',(264,539)),3)
    s('front medium neck light','M 233 525 L 263 525 L 263 555 C 251 553 240 549 233 544 Z','skin_lit',7.6,('front neck',(264,539)))

    # The broad relaxed shade is distinct from the folds in the194 leaning pose.
    before=len(d.layers)
    s('medium torso broad light','M 178 550 C 154 557 145 576 145 601 C 151 631 166 648 172 677 L 176 860 C 181 893 198 927 235 949 L 254 951 C 264 838 285 708 297 638 L 278 592 Z','red',6,body)
    relaxed_light=d.layers[before:]

    # Small wind-up fists/loose fingers at185 are not the extended hands used
    # in the close grimace at194. Each is an intentional silhouette.
    before=len(d.layers)
    s('medium left compact hand','M 102 768 C 111 767 124 774 134 781 L 145 785 L 147 795 C 146 801 141 801 137 796 L 134 792 L 130 807 C 128 812 123 814 119 809 L 116 803 C 114 810 110 808 108 803 L 103 793 C 99 794 96 790 96 785 C 95 777 98 772 102 768 Z','skin',12,('medium hands',(270,790)),3)
    line('medium left finger fold','M 110 785 L 116 803',14,1.3,('medium hands',(270,790)))
    s('medium right compact hand','M 399 779 C 409 779 422 774 430 770 C 438 774 443 781 444 789 C 446 795 441 800 437 798 L 431 809 C 428 815 423 813 420 809 L 417 804 C 414 811 409 810 407 804 L 403 792 C 400 798 394 799 392 794 L 392 785 Z','skin',15,('medium hands',(270,790)),3)
    line('medium right finger fold','M 426 787 L 420 805',16,1.3,('medium hands',(270,790)))
    medium_hands=d.layers[before:]
    key_group(d,'medium hands',[(185,0,0,1,1),(186,0,0,1,1),(190,0,-36,.93,1),(191,0,-36,.93,1)])

    before=len(d.layers)
    s('worried left hanging hand','M 111 852 C 121 855 133 857 140 853 L 144 875 C 145 882 142 885 138 881 L 131 869 L 135 895 C 135 903 131 910 127 913 C 118 908 113 899 112 888 Z','skin',15,('worried hands',(265,880)),3)
    line('worried left finger crease','M 125 866 C 125 878 127 888 131 896',16,1.2,('worried hands',(265,880)))
    s('worried right hanging hand','M 389 857 C 398 860 409 859 419 856 L 417 881 C 416 892 411 903 404 913 L 394 907 C 390 903 390 898 393 892 L 398 878 L 391 890 C 386 895 383 889 384 884 Z','skin',15,('worried hands',(265,880)),3)
    line('worried right finger crease','M 410 869 C 408 883 404 895 399 904',16,1.2,('worried hands',(265,880)))
    worried_hands=d.layers[before:]
    key_group(d,'worried hands',[(196,0,0,1,1),(199,1,14,1.03,1.08)])

    # Native alternate face layer on the SAME front head group and action.
    before=len(d.layers)
    s('worried left raised brow','M 180 425 C 195 400 214 393 243 395 C 250 395 251 406 243 407 C 218 407 198 414 180 425 Z','ink',31,head)
    s('worried right raised brow','M 291 396 C 320 393 344 400 365 424 C 344 410 323 406 295 408 C 288 408 287 399 291 396 Z','ink',31,head)
    s('worried left half-closed eye','M 193 440 C 209 431 232 431 249 435 C 256 437 253 446 246 446 C 249 459 244 470 237 474 C 222 478 206 477 199 473 C 193 464 193 451 195 446 C 185 447 186 443 193 440 Z','ink',32,head)
    s('worried right half-closed eye','M 294 436 C 310 431 335 431 354 440 C 361 444 357 448 349 447 C 351 461 348 469 341 474 C 325 477 309 477 301 472 C 295 464 295 451 297 446 C 289 446 288 439 294 436 Z','ink',32,head)
    s('worried downturned mouth','M 219 516 C 225 501 238 494 253 497 C 276 500 304 507 325 516 C 329 519 330 522 331 525 L 333 515 C 336 527 333 532 328 529 C 321 521 312 519 303 516 L 253 505 C 239 501 230 505 222 517 L 226 520 C 218 523 215 519 217 510 Z','ink',33,head)
    s('worried lower lip','M 251 529 C 262 521 280 524 291 529 C 278 527 266 527 251 529 Z','ink',34,head)
    worried_face=d.layers[before:]

    constant_visibility(d.layers,[(184,False),(185,True),(199,True),(200,False)])
    close_hands=[]
    for name in ['left hanging hand','left hand warm shade','left hand finger one','left hand finger two','left hand finger three','right hanging hand','right hand light']:
        close_hands.extend(curve_family(d,name))
    constant_visibility(close_hands+curve_family(d,'torso broad red light'),[(184,False),(191,False),(192,True),(195,True),(196,False),(200,False)])
    constant_visibility(relaxed_light,[(184,False),(185,True),(191,True),(192,False),(196,True),(199,True),(200,False)])
    constant_visibility(medium_hands,[(184,False),(185,True),(191,True),(192,False),(200,False)])
    constant_visibility(worried_hands+worried_face,[(184,False),(195,False),(196,True),(199,True),(200,False)])
    grimace_names=['squeezed left brow and eye','squeezed right brow and eye','grimace mouth opening','grimace white teeth','lower lip tension','left brow warm patch','left cheek pressure shade']
    constant_visibility([ob for n in grimace_names for ob in curve_family(d,n)],[(184,False),(185,True),(195,True),(196,False),(200,False)])

    # All camera-relative placement is baked. No runtime drawing or handler is
    # required when the file is opened with script auto-execution disabled.
    root=d.root;root.rotation_mode='QUATERNION';records=[]
    for f in range(185,200):
        scene.frame_set(f);bpy.context.view_layer.update();depth=float(scene.camera.data.dof.focus_distance)
        vv=scene.camera.data.view_frame(scene=scene);unit=2*max(abs(v.y/v.z)for v in vv)*depth/960
        root.matrix_world=scene.camera.matrix_world@Matrix.Translation((0,0,-depth))@Matrix.Scale(unit/d.unit,4)
        for prop in ['location','rotation_quaternion','scale']:root.keyframe_insert(data_path=prop,frame=f)
        records.append({'frame':f,'depth_m':depth,'expression':'grimace' if f<196 else 'worried'})
    for fc in root.animation_data.action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    root['probe_only']=False;root['animation_coverage']='185–199 front; native part/visibility keys, no handlers'
    root['authored_layer_count']=len(d.layers)
    root['timing']='Grimace already185; worried eyes and closed mouth switch196; measured bounds at185/186/190/194/196/199'
    root['limitation']='Intermediate191–195 part interpolation requires actual clip review; environment remains separate failing baseline'
    scene.frame_set(194);bpy.context.view_layer.update()
    return [d],{'front_states':records}
