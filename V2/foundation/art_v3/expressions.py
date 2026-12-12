"""Observed front-expression states185–199 with native Blender actions.

Head proportions, compact hands and the relaxed closed mouth are authored from
the actual source keys. Intermediate191–195 framing is interpolation pending
the clean-motion review, not a claim of frame-by-frame measurement.
"""
import json
import bpy
from mathutils import Matrix,Vector
from drawing import hero_grimace194
from motion import curve_family,constant_visibility,transform_path


def key_group(d,group,rows):
    ob=d.groups[group];rest=ob.location.copy()
    for f,dx,dy,sx,sy in rows:
        ob.location=rest+Vector((dx*d.unit,-dy*d.unit,0));ob.scale=(sx,sy,1)
        ob.keyframe_insert(data_path='location',frame=f);ob.keyframe_insert(data_path='scale',frame=f)
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'


def keyed_curve_shape(d,ob,name,rows,path=None,warp=None):
    from drawing import parse_path
    if ob.data.shape_keys is None:ob.shape_key_add(name='Basis',from_mix=False)
    key=ob.shape_key_add(name=name,from_mix=False);pivot=ob.parent['drawing_pivot']
    nodes=None
    if path is not None:
        nodes,closed=parse_path(path)
        if len(nodes)!=len(key.data):raise ValueError(f'{ob.name}: keyed contour topology mismatch')
    for i,pt in enumerate(key.data):
        for attr,label in [('co','p'),('handle_left','l'),('handle_right','r')]:
            co=Vector(getattr(pt,attr));xy=(co.x/d.unit+pivot[0],pivot[1]-co.y/d.unit)
            q=nodes[i][label] if nodes is not None else warp(*xy)
            setattr(pt,attr,((q[0]-pivot[0])*d.unit,(pivot[1]-q[1])*d.unit,co.z))
    for f,value in rows:key.value=value;key.keyframe_insert(data_path='value',frame=f)
    for fc in ob.data.shape_keys.animation_data.action.fcurves:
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
                        (191,-10,-51,.64,.59),(192,-2,-39,.75,.75),(193,-2,-39,.75,.75),(194,0,0,1,1),(195,0,0,1,1),
                        (196,-16,-40,.76,.75),(199,-12,-38,.78,.77)])
    key_group(d,'torso',[(185,-12,-11,.88,.86),(186,-12,-11,.88,.86),(190,-10,-5,.90,.92),
                         (191,-10,-5,.90,.92),(194,0,0,1,1),(195,0,0,1,1),
                         (196,-14,0,.90,.96),(199,-10,0,.90,.98)])
    key_group(d,'hood',[(185,-12,-30,.80,.47),(186,-12,-30,.80,.47),(190,-10,-30,.80,.50),
                        (191,-10,-30,.80,.50),(194,0,0,1,1),(195,0,0,1,1),
                        (196,-14,-29,.80,.80),(199,-12,-28,.81,.81)])
    key_group(d,'left arm',[(185,5,-17,.45,.65),(186,5,-17,.45,.65),(190,6,-35,.43,.60),
                            (191,6,-35,.43,.60),(192,4,12,.62,.7333),(193,4,12,.62,.7333),(194,0,0,1,1),(195,0,0,1,1),
                            (196,-5,-10,.40,.84),(199,-2,-3,.42,.86)])
    key_group(d,'right arm',[(185,-10,-17,.70,.65),(186,-10,-17,.70,.65),(190,-12,-35,.65,.60),
                             (191,-12,-35,.65,.60),(192,-8,15,.7667,.7333),(193,-8,15,.7667,.7333),(194,0,0,1,1),(195,0,0,1,1),
                             (196,-13,-10,.55,.84),(199,-10,-3,.57,.86)])

    # The earlier grimace has a pinched lower tooth contour. Scaling the194
    # mouth alone makes185 read as a grin. These targets are drawn for185,
    # then transformed into the existing head's local canvas coordinates.
    inv_head185=lambda x,y:(275+(x+12-275)/.67,579+(y+51-579)/.60)
    early_mouth={
        'grimace mouth opening':'M 231 477 C 240 475 252 483 265 483 C 279 483 291 475 298 478 C 304 481 305 495 302 504 C 300 513 286 507 266 505 L 234 510 C 223 513 220 506 222 492 C 224 483 226 478 231 477 Z',
        'grimace white teeth':'M 234 480 C 243 481 254 486 266 486 C 279 486 289 480 296 481 C 299 488 296 492 291 495 C 294 497 297 499 298 502 C 296 507 291 503 287 502 C 272 496 254 499 237 505 C 232 503 231 498 231 494 L 238 496 C 233 492 230 485 234 480 Z',
        'lower lip tension':'M 251 510 C 258 504 270 504 278 510 C 269 508 259 508 251 510 Z'}
    for name,path in early_mouth.items():
        for ob in curve_family(d,name):
            keyed_curve_shape(d,ob,'EarlyGrimace185',[(185,1),(186,1),(190,1),(191,1),(192,1),(193,1),(194,0),(195,0),(196,0),(199,0)],path=transform_path(path,inv_head185))

    # Medium-shot shoulder ends stay inside the torso contour. This deforms
    # only the upper authored sleeve; wrist and hand landmarks are unchanged.
    join_values=[(185,1),(186,1),(190,1),(191,1),(194,0),(195,0),(196,1),(199,1)]
    for group,side in [('left arm',1),('right arm',-1)]:
        for ob in list(d.layers):
            if ob.parent==d.groups[group] and 'sleeve' in ob.name:
                def join(x,y,side=side):
                    t=max(0,min(1,(660-y)/110));return x+side*15*t,y+25*t
                keyed_curve_shape(d,ob,'MediumShoulderJoin',join_values,warp=join)

    # The compact collar and the relaxed collar are separately designed
    # targets. Compressing the large194 hood alone creates pointed wings.
    hood_targets={
        'left hood folded fabric':(
            'M 187 538 C 185 552 188 564 203 573 C 220 586 238 595 260 598 L 257 572 C 236 558 219 545 206 540 Z',
            'M 185 513 C 179 531 183 558 201 581 C 218 601 241 613 260 617 L 256 580 C 238 565 222 549 208 525 Z'),
        'right hood folded fabric':(
            'M 343 536 C 344 550 340 566 325 574 C 302 586 281 594 260 598 L 254 586 L 260 570 C 286 556 309 544 326 538 Z',
            'M 343 513 C 350 537 340 563 324 585 C 307 601 282 614 260 617 L 252 600 L 259 578 C 281 564 307 545 326 519 Z')}
    for name,(p185,p196) in hood_targets.items():
        inv185=lambda x,y:(276+(x+12-276)/.8,602+(y+30-602)/.47)
        inv196=lambda x,y:(276+(x+14-276)/.8,602+(y+29-602)/.8)
        for ob in curve_family(d,name):
            keyed_curve_shape(d,ob,'CompactCollar185',[(185,1),(190,1),(191,1),(194,0),(195,0),(196,0),(199,0)],path=transform_path(p185,inv185))
            keyed_curve_shape(d,ob,'RelaxedCollar196',[(185,0),(195,0),(196,1),(199,1)],path=transform_path(p196,inv196))
            if ob.get('shape_role')=='ink stroke':
                base=ob.data.bevel_depth
                for f,m in [(185,2),(190,2),(191,2),(194,1),(195,1),(196,1.45),(199,1.45)]:
                    ob.data.bevel_depth=base*m;ob.data.keyframe_insert(data_path='bevel_depth',frame=f)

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

    # The medium close-up192/193 exposes complete fingers. The194 close-up
    # hands were intentionally designed beyond the picture edge, so they must
    # not be scaled down and reveal their cropped drawing boundary.
    before=len(d.layers)
    s('transition left complete hand','M 80 818 C 100 813 119 817 130 826 C 140 837 142 854 138 868 L 134 889 C 132 896 126 895 125 890 L 121 867 L 118 881 L 113 910 C 112 917 106 918 102 913 L 103 884 L 97 913 C 95 919 92 916 89 912 L 90 884 L 84 908 C 81 914 76 910 77 902 L 79 884 L 71 864 C 73 838 76 825 80 818 Z','skin',15,('transition hands',(270,865)),3)
    line('transition left thumb fold','M 113 845 C 117 852 120 860 121 867',16,1.3,('transition hands',(270,865)))
    s('transition right complete hand','M 387 849 C 400 844 416 845 430 852 C 440 862 444 878 449 893 L 457 929 C 457 935 451 937 447 933 L 435 909 L 440 935 C 440 944 433 946 429 939 L 417 915 L 421 942 C 420 947 414 947 411 941 L 400 914 L 401 938 C 398 943 392 939 389 931 L 382 888 Z','skin',15,('transition hands',(270,865)),3)
    line('transition right thumb fold','M 399 875 C 398 889 399 903 400 914',16,1.3,('transition hands',(270,865)))
    transition_hands=d.layers[before:]

    before=len(d.layers)
    s('worried left hanging hand','M 111 852 C 121 855 133 857 140 853 L 144 875 C 145 882 142 885 138 881 L 131 869 L 135 895 C 135 903 131 910 127 913 C 118 908 113 899 112 888 Z','skin',15,('worried hands',(265,880)),3)
    line('worried left finger crease','M 125 866 C 125 878 127 888 131 896',16,1.2,('worried hands',(265,880)))
    s('worried right hanging hand','M 389 857 C 398 860 409 859 419 856 L 417 881 C 416 892 411 903 404 913 L 394 907 C 390 903 390 898 393 892 L 398 878 L 391 890 C 386 895 383 889 384 884 Z','skin',15,('worried hands',(265,880)),3)
    line('worried right finger crease','M 410 869 C 408 883 404 895 399 904',16,1.2,('worried hands',(265,880)))
    worried_hands=d.layers[before:]
    key_group(d,'worried hands',[(196,0,0,1,1),(199,1,14,1.03,1.08)])

    # Native alternate face layer on the SAME front head group and action.
    before=len(d.layers)
    s('worried left raised brow','M 177 425 C 192 390 211 380 240 382 C 247 382 248 393 240 394 C 215 394 195 405 177 425 Z','ink',31,head)
    s('worried right raised brow','M 304 382 C 333 378 357 387 378 411 C 357 397 336 393 308 395 C 301 395 300 385 304 382 Z','ink',31,head)
    le='M 193 440 C 209 431 232 431 249 435 C 256 437 253 446 246 446 C 249 459 244 470 237 474 C 222 478 206 477 199 473 C 193 464 193 451 195 446 C 185 447 186 443 193 440 Z'
    re='M 294 436 C 310 431 335 431 354 440 C 361 444 357 448 349 447 C 351 461 348 469 341 474 C 325 477 309 477 301 472 C 295 464 295 451 297 446 C 289 446 288 439 294 436 Z'
    s('worried left half-closed eye',transform_path(le,lambda x,y:(x+1.3,431+.83*(y-431)-17.3)),'ink',32,head)
    s('worried right half-closed eye',transform_path(re,lambda x,y:(315+(x-315)*1.04+4,431+.83*(y-431)-19.3)),'ink',32,head)
    s('worried subtle nose','M 257 488 C 268 493 280 494 291 488 C 281 498 268 498 257 488 Z','ink',32,head)
    s('worried downturned mouth','M 219 516 C 225 501 238 494 253 497 C 276 500 304 507 325 516 C 329 519 330 522 331 525 L 333 515 C 336 527 333 532 328 529 C 321 521 312 519 303 516 L 253 505 C 239 501 230 505 222 517 L 226 520 C 218 523 215 519 217 510 Z','ink',33,head)
    s('worried lower lip','M 251 524 C 262 516 280 519 291 524 C 278 522 266 522 251 524 Z','ink',34,head)
    worried_face=d.layers[before:]

    constant_visibility(d.layers,[(184,False),(185,True),(199,True),(200,False)])
    close_hands=[]
    for name in ['left hanging hand','left hand warm shade','left hand finger one','left hand finger two','left hand finger three','right hanging hand','right hand light']:
        close_hands.extend(curve_family(d,name))
    constant_visibility(close_hands+curve_family(d,'torso broad red light'),[(184,False),(193,False),(194,True),(195,True),(196,False),(200,False)])
    constant_visibility(relaxed_light,[(184,False),(185,True),(193,True),(194,False),(196,True),(199,True),(200,False)])
    constant_visibility(medium_hands,[(184,False),(185,True),(191,True),(192,False),(200,False)])
    constant_visibility(transition_hands,[(184,False),(191,False),(192,True),(193,True),(194,False),(200,False)])
    constant_visibility(worried_hands+worried_face,[(184,False),(195,False),(196,True),(199,True),(200,False)])
    grimace_names=['squeezed left brow and eye','squeezed right brow and eye','grimace mouth opening','grimace white teeth','lower lip tension','left brow warm patch','left cheek pressure shade','grimace nose smiling base']
    constant_visibility([ob for n in grimace_names for ob in curve_family(d,n)],[(184,False),(185,True),(195,True),(196,False),(200,False)])
    constant_visibility(curve_family(d,'left hood fold shade')+curve_family(d,'right hood red light'),[(184,False),(191,False),(192,True),(195,True),(196,False),(200,False)])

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
