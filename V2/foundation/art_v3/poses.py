"""Film-required drawing poses, extending the accepted V2 art_v3 language.

Every path is an authored Bézier contour. Existing new head artwork is reused
as editable curves; no rejected mesh puppet or reference image is imported.
These are pose foundations. Film choreography is authored in film_actors.py.
"""
import math
import bpy
from drawing import Drawing,hero_cross24,hero_grimace194,hero_profile588,friend_profile588
from motion import transform_path

_HEAD_CACHE={}

def _template(scene,kind,depth):
    if kind in _HEAD_CACHE:return _HEAD_CACHE[kind]
    factory={'front':hero_grimace194,'threequarter':hero_cross24,'profile':hero_profile588,'friendprofile':friend_profile588}[kind]
    d=factory(scene,depth);group='head' if kind in {'front','threequarter'} else 'profile head'
    rows=[]
    for ob in d.layers:
        if ob.parent!=d.groups.get(group):continue
        rows.append({'name':ob.name[len(d.name)+1:].rsplit(' ',1)[0],
                     'path':ob['source_path'],'layer':float(ob['drawing_layer']),
                     'ink':ob['shape_role']=='ink stroke','color':ob.data.materials[0].name.removeprefix('V2_ART3_'),
                     'width':float(ob.data.bevel_depth)*2/d.unit})
    for ob in list(d.collection.objects):bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.collections.remove(d.collection)
    _HEAD_CACHE[kind]=rows;return rows

def head(d,kind,bbox,expression='original',group='head',layer=30):
    """Reposition the authored head and its handles, without tracing pixels."""
    bounds={'front':(153,235,402,587),'threequarter':(220,308,426,574),
            'profile':(135,380,207,453),'friendprofile':(319,375,382,457)}[kind]
    x0,y0,x1,y1=bounds;tx,ty,tw,th=bbox;sx=tw/(x1-x0);sy=th/(y1-y0)
    fn=lambda x,y:(tx+(x-x0)*sx,ty+(y-y0)*sy)
    pivot=(tx+tw/2,ty+th)
    for row in _template(d.scene,kind,d.depth):
        nm=row['name']
        if expression!='original' and any(s in nm for s in ['brow','eyelid','nose','grin','teeth','tooth','mouth','lip','eye','cheek pressure']):continue
        path=transform_path(row['path'],fn);lay=layer+row['layer']*.1
        if row['ink']:d.stroke(nm,path,lay,row['width']*math.sqrt(abs(sx*sy)),group,pivot)
        else:d.shape(nm,path,row['color'],lay,group,pivot)
    if expression!='original':face(d,bbox,expression,group,layer+5)
    return d.groups[group]

def face(d,bbox,expression,group='head',layer=35):
    """Designed features on a 200×280 front/three-quarter face convention."""
    x,y,w,h=bbox;fx=lambda a,b:(x+w*a/200,y+h*b/280);pivot=(x+w/2,y+h)
    def sh(n,p,c,l=0,ink=0):return d.shape(n,transform_path(p,fx),c,layer+l,group,pivot,outline=ink*w/200)
    def ln(n,p,l=0,width=2):return d.stroke(n,transform_path(p,fx),layer+l,width*w/200,group,pivot)
    # Features sit below the deliberately angular hair, with asymmetric brows.
    if expression in {'happy','jackpot'}:
        sh('open left eyebrow','M 29 147 C 41 130 60 126 77 131 C 82 132 82 140 76 140 C 57 137 43 139 29 147 Z','ink')
        sh('open right eyebrow','M 119 132 C 139 127 157 133 173 149 C 157 140 141 139 123 141 C 117 141 116 135 119 132 Z','ink')
        for side,dx in [('left',0),('right',86)]:
            sh(side+' warm black eye',f'M {37+dx} 158 C {49+dx} 151 {69+dx} 152 {82+dx} 158 C {84+dx} 167 {82+dx} 179 {75+dx} 183 C {60+dx} 180 {48+dx} 184 {39+dx} 182 C {34+dx} 175 {35+dx} 165 {37+dx} 158 Z','ink',1)
            sh(side+' eye highlight',f'M {58+dx} 162 C {64+dx} 157 {73+dx} 159 {73+dx} 165 C {72+dx} 171 {65+dx} 175 {60+dx} 170 C {57+dx} 168 {55+dx} 165 {58+dx} 162 Z','white',2)
            sh(side+' eye small glint',f'M {55+dx} 170 C {60+dx} 170 {64+dx} 172 {64+dx} 175 C {59+dx} 175 {55+dx} 174 {55+dx} 170 Z','white',2)
    elif expression=='speak':
        sh('dismiss left angled brow','M 25 141 L 33 133 C 48 136 64 140 78 141 C 83 141 83 150 77 151 C 59 147 43 144 25 148 Z','ink')
        sh('dismiss right raised brow','M 112 151 C 132 152 153 148 169 147 L 179 156 C 161 154 138 158 114 158 C 108 157 108 152 112 151 Z','ink')
        sh('dismiss left weighted eye','M 27 164 C 39 160 60 163 76 166 C 83 167 81 172 74 173 L 66 173 C 63 183 55 184 44 183 L 30 182 C 25 179 24 170 27 164 Z','ink',1)
        sh('dismiss right pinched eye','M 113 162 C 132 162 154 168 169 174 C 174 179 168 182 158 180 L 151 180 C 154 185 163 189 173 195 C 155 190 139 188 121 190 L 130 185 C 118 185 110 180 109 174 C 108 168 110 165 113 162 Z','ink',1)
    else:
        sh('relaxed left brow','M 27 142 C 44 134 59 138 78 141 L 77 148 C 57 147 42 141 27 148 Z','ink')
        sh('relaxed right brow','M 111 143 C 131 141 149 137 169 142 L 176 149 C 153 147 134 150 113 151 Z','ink')
        if expression=='shrug':
            sh('closed left eye','M 29 163 C 40 173 58 174 73 163 C 65 182 42 183 29 170 Z','ink',1)
            sh('closed right eye','M 110 165 C 129 178 151 178 169 168 C 160 183 127 184 111 172 Z','ink',1)
        else:
            sh('half left eye','M 29 163 C 43 160 61 162 75 165 C 76 170 71 173 67 173 C 59 180 40 180 32 174 Z','ink',1)
            sh('half right eye','M 111 164 C 130 160 151 162 171 167 C 171 171 164 171 160 171 C 153 179 130 178 120 172 Z','ink',1)
    sh('small smiling nose','M 85 199 C 95 205 103 205 113 199 C 105 209 94 208 85 199 Z','ink',2)
    if expression in {'happy','shrug'}:
        sh('warm open grin','M 63 211 C 79 210 91 217 106 216 C 120 216 134 208 145 213 C 154 223 146 236 132 239 C 112 247 82 243 70 236 C 61 230 58 218 63 211 Z','ink',3)
        sh('grin white teeth','M 67 215 C 84 216 96 220 109 220 C 122 219 134 214 142 216 C 147 221 139 225 136 228 C 141 228 143 226 144 225 C 140 235 124 237 108 237 C 90 237 75 235 69 229 L 76 230 C 69 225 66 219 67 215 Z','white',4)
    elif expression=='speak':
        sh('small asymmetric speech mouth','M 74 217 C 87 212 105 215 128 223 C 115 235 96 240 84 232 Z','ink',3)
        sh('speech top tooth','M 82 218 C 95 216 109 220 117 223 C 104 224 94 222 82 218 Z','white',4)
        sh('speech lower warm interior','M 91 231 C 101 229 111 231 117 232 C 109 237 98 237 91 231 Z','red_shade',4)
        ln('speech lower lip','M 83 244 C 94 250 107 250 120 244',4,1.5)
    else:
        ln('calm closed smile','M 66 219 C 78 230 110 235 132 220',3,3)
        ln('small smile corner','M 132 220 C 131 216 135 214 137 218',3,1.8)

def new_drawing(scene,name,frame,depth):
    d=Drawing(scene,'V2 ART3 '+name,depth,frame);d.root['probe_only']=False
    d.root['pose_status']='AUTHORED_POSE_FOUNDATION_PENDING_FULL_MOTION_AND_ENVIRONMENT_QA'
    return d

def tools(d,group='body',pivot=(270,650)):
    def sh(n,p,c,l,ink=0):return d.shape(n,p,c,l,group,pivot,outline=ink)
    def ln(n,p,l,w=2):return d.stroke(n,p,l,w,group,pivot)
    return sh,ln

def omit_joint_closing_ink(d,names):
    """The hidden cut across an arm's attachment is not a visible contour."""
    for name in names:
        ob=next((o for o in d.layers if o.name==d.name+' '+name+' ink'),None)
        if not ob:continue
        path=ob['source_path'].rstrip().removesuffix('Z').rstrip()
        width=ob.data.bevel_depth*2/d.unit;layer=ob['drawing_layer'];group=ob.parent
        gname=next(n for n,g in d.groups.items()if g==group);pivot=tuple(group['drawing_pivot'])
        d.layers.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
        d.stroke(name+' visible outer contour',path,layer,width,gname,pivot)

def medium_hero(scene,depth,pose='perfect',frame=170):
    """S04 palm-up, S06 two-handed shrug, S08 relaxed happy front."""
    d=new_drawing(scene,'HERO '+pose.upper(),frame,depth);s,line=tools(d)
    if pose=='dismiss':
        hb=(180,292,205,283)
        s('dismiss far sleeve','M 384 567 C 414 575 426 605 435 650 L 474 878 C 460 895 430 899 403 885 L 381 741 L 350 608 Z','red_shade',1,7)
        s('dismiss far sleeve light','M 399 719 C 421 724 426 746 431 773 L 457 875 C 445 886 421 889 408 881 L 388 735 Z','red',2)
        s('dismiss hanging hand','M 418 897 L 457 894 C 456 919 449 944 436 961 L 420 957 L 429 929 L 414 944 L 411 931 Z','skin',3,3)
        s('dismiss continuous hoodie','M 186 579 C 209 563 231 559 252 556 L 350 552 C 377 558 398 568 405 591 C 392 647 383 704 387 766 L 400 985 L 208 987 L 187 747 C 185 700 176 645 186 579 Z','red',4,7)
        s('dismiss side red plane','M 362 597 C 378 621 383 653 382 685 L 386 980 L 358 985 L 346 739 C 345 673 355 630 362 597 Z','red_shade',5)
        s('dismiss bent raised sleeve','M 192 586 C 161 592 144 599 130 619 L 139 551 C 117 540 91 540 73 551 L 42 626 C 32 646 32 668 47 679 C 75 691 125 680 152 675 L 193 650 Z','red_shade',6,7)
        s('dismiss raised sleeve light','M 74 559 C 91 568 108 572 127 570 L 120 626 C 115 650 94 663 69 665 C 47 664 47 650 55 630 Z','red',7)
        s('dismiss open palm','M 74 474 C 83 481 91 491 100 505 L 112 526 C 115 536 125 551 123 560 C 112 573 96 571 82 562 C 64 553 49 541 41 528 L 27 487 L 25 468 L 40 466 L 47 493 L 56 513 L 54 487 Z','skin',10,4)
        s('dismiss outer finger','M 57 487 L 69 473 C 79 482 89 494 98 505 L 104 532 C 107 543 102 546 98 539 L 90 519 L 77 510 L 76 539 C 69 539 65 525 65 517 Z','skin_lit',11,3)
        line('dismiss middle crease','M 47 492 C 44 512 53 540 65 550',12,2)
        line('dismiss finger crease','M 76 510 C 71 519 73 531 77 539',12,1.5)
        collar(d,(202,542,164,104));head(d,'threequarter',hb,'speak')
    elif pose=='shrug':
        hb=(214,335,165,215)
        s('shrug trousers','M 215 883 L 382 884 L 385 1000 L 204 1000 Z','grey',0,6)
        s('shrug hoodie continuous','M 218 555 C 233 548 248 546 268 544 L 343 543 C 366 548 381 562 388 586 L 386 884 C 369 930 253 929 215 895 L 208 679 L 192 614 Z','red',4,7)
        s('shrug right torso plane','M 365 581 C 376 603 376 625 375 670 L 375 893 C 361 905 347 908 333 910 L 339 672 Z','red_shade',5)
        s('shrug left continuous bent sleeve','M 218 558 C 199 571 182 598 168 627 L 122 575 L 82 610 C 105 646 123 680 150 695 C 176 713 195 695 215 674 L 239 611 Z','red_shade',6,7)
        s('shrug left sleeve light','M 207 571 C 191 599 175 627 167 647 C 149 626 133 601 120 585 L 90 615 C 111 644 133 673 154 683 C 169 690 186 678 203 659 Z','red',7)
        s('shrug right continuous sleeve','M 363 552 C 385 565 399 591 413 621 L 443 586 L 480 619 C 476 654 466 684 452 705 C 432 730 409 721 395 700 L 363 651 Z','red_shade',8,7)
        s('shrug right sleeve light','M 383 573 C 394 588 402 612 416 636 L 443 603 L 466 622 C 464 648 453 670 445 686 C 435 701 421 695 410 683 L 387 636 Z','red',9)
        s('shrug left open hand','M 82 612 C 73 603 68 591 60 578 C 54 568 47 562 43 555 C 39 549 43 544 47 545 C 53 547 59 556 65 562 C 70 567 75 574 78 576 C 73 565 64 555 57 546 C 53 542 52 538 56 536 C 60 534 65 541 69 545 C 79 556 87 567 95 575 C 98 568 94 557 94 552 C 95 547 103 545 106 549 C 110 555 108 565 111 572 C 116 586 111 604 102 616 C 97 622 88 618 82 612 Z','skin',12,3.2)
        line('shrug left fingers','M 49 555 C 55 563 65 572 72 579',13,1.4)
        line('shrug left cupped palm','M 75 583 C 82 585 87 590 89 597',13,1.2)
        s('shrug right open hand','M 443 628 C 438 619 438 606 440 594 C 442 579 447 567 449 553 C 449 547 454 545 459 548 C 463 550 461 557 460 562 C 458 569 457 575 458 580 C 465 573 471 564 476 555 C 480 549 482 541 487 538 C 492 534 498 537 498 542 C 496 551 489 559 485 568 C 481 575 477 581 476 584 C 483 578 489 567 497 558 C 501 553 506 553 508 557 C 510 561 504 569 501 574 C 494 584 488 593 481 602 C 472 614 468 629 455 635 C 450 638 445 634 443 628 Z','skin',12,3.2)
        line('shrug right fingers','M 484 579 C 476 586 471 596 469 605',13,1.4)
        line('shrug right cupped palm','M 458 610 C 460 601 464 597 469 595',13,1.2)
        collar(d,(235,540,130,83));head(d,'threequarter',hb,'shrug')
    else:
        hb=(176,304,176,230)
        s('perfect trousers','M 173 876 L 350 876 L 370 1030 L 155 1030 Z','grey',0,6)
        s('perfect left hanging sleeve','M 175 551 C 151 557 139 584 133 619 L 79 833 C 97 854 121 860 140 853 L 177 715 L 201 607 Z','red_shade',1,7)
        s('perfect left sleeve light','M 157 598 C 163 627 159 651 152 677 L 119 833 C 110 846 96 846 87 837 L 137 640 Z','red',2)
        s('perfect right hanging sleeve','M 355 548 C 379 554 394 582 402 618 L 447 840 C 432 857 405 866 384 856 L 350 710 L 327 605 Z','red_shade',1,7)
        s('perfect right sleeve light','M 392 700 C 410 725 418 769 426 808 L 438 838 C 426 851 409 857 393 852 L 377 748 Z','red',2)
        s('perfect long hoodie','M 179 547 C 206 534 232 530 262 531 C 292 529 326 532 355 546 L 373 584 C 366 620 355 651 354 690 L 352 878 C 325 912 213 913 172 883 L 176 681 L 159 593 Z','red_shade',4,7)
        s('perfect broad red light','M 180 551 C 202 540 231 535 261 537 L 286 603 C 264 693 251 804 245 899 C 216 898 190 892 177 882 L 180 679 L 165 594 Z','red',5)
        s('perfect left hanging fingers','M 88 855 L 135 858 L 140 889 L 125 894 L 118 879 C 113 894 116 914 123 925 L 112 939 C 93 923 88 895 88 855 Z','skin',10,3.5)
        line('perfect left finger joint','M 105 877 C 103 901 111 919 117 927',11,1.5)
        s('perfect right hanging fingers','M 386 859 L 439 854 C 441 891 430 922 410 942 L 398 930 C 413 910 414 898 411 881 L 401 898 L 387 892 Z','skin',10,3.5)
        line('perfect right finger joint','M 429 876 C 430 900 416 924 407 934',11,1.4)
        collar(d,(182,511,164,92));head(d,'front',hb,'happy')
    omit_joint_closing_ink(d,['dismiss bent raised sleeve','shrug left continuous bent sleeve','shrug right continuous sleeve'])
    d.root['head_canvas_bbox']=hb;d.root['authored_layer_count']=len(d.layers);return d

def collar(d,box,layer=15):
    x,y,w,h=box;fn=lambda a,b:(x+a*w/180,y+b*h/100);pivot=(x+w/2,y+h/2)
    def s(n,p,c,l,ink=0):return d.shape(n,transform_path(p,fn),c,l,'collar',pivot,outline=ink*w/180)
    s('connected warm neck','M 48 0 L 132 0 L 130 34 C 105 48 78 48 51 33 Z','skin',layer,3)
    s('hood dark throat','M 15 10 L 87 42 L 166 9 L 150 64 L 91 96 L 34 64 Z','ink',layer+1)
    s('left folded hood','M 12 2 C 4 15 6 45 23 62 C 42 78 66 93 89 100 L 84 63 L 52 34 L 40 10 Z','red',layer+2,3)
    s('left hood fold shade','M 13 6 C 23 24 44 42 59 51 L 70 54 L 59 63 L 62 82 L 86 98 L 84 63 L 51 34 Z','red_shade',layer+3)
    s('right folded hood','M 165 2 C 178 22 169 43 155 61 C 138 77 113 94 89 100 L 83 81 L 89 61 L 127 30 L 143 7 Z','red_shade',layer+4,3)
    s('right hood turn light','M 141 11 L 126 32 L 137 37 C 117 52 100 74 91 94 L 85 81 L 92 62 L 126 30 Z','red',layer+5)

def jackpot_kneel(scene,depth,frame=255):
    d=new_drawing(scene,'HERO JACKPOT KNEEL',frame,depth);s,line=tools(d)
    # The left shin points down, the right knee opens sideways; feet fold
    # behind both legs. No white shoes float in the foreground.
    s('folded far ankle','M 182 681 C 170 690 170 714 173 749 L 185 746 L 199 700 Z','grey',0,4)
    s('continuous kneeling trousers','M 185 656 C 213 664 255 664 281 654 C 301 657 328 666 349 674 C 368 679 380 693 374 710 C 369 733 352 730 333 721 L 292 705 C 277 700 260 703 244 708 L 248 786 C 247 815 234 835 215 836 C 196 835 187 817 187 792 L 183 719 Z','grey',1,6)
    s('left kneeling thigh light','M 190 670 C 202 679 219 685 232 686 L 239 787 C 239 811 230 825 215 826 C 201 825 194 811 194 790 Z','grey_lit',2)
    line('folded right hip crease','M 240 706 C 247 696 255 692 272 694',3,2)
    s('kneel long torso','M 179 503 C 194 496 214 494 235 496 C 256 495 278 499 292 510 L 307 543 L 289 611 L 282 663 C 269 690 218 704 190 677 L 178 585 L 158 540 Z','red_shade',4,6)
    s('kneel torso red light','M 180 507 C 195 503 210 504 225 510 L 248 564 C 237 596 235 635 239 687 C 220 689 201 685 194 673 L 183 583 L 166 542 Z','red',5)
    s('kneel right bent sleeve','M 287 508 C 309 499 319 491 327 481 L 315 447 L 341 439 C 355 466 367 494 376 518 C 383 536 371 543 353 546 L 293 563 L 276 537 Z','red_shade',6,6)
    s('kneel right sleeve light','M 326 484 L 320 455 L 339 448 C 350 476 360 499 366 519 C 368 530 356 535 344 535 L 308 542 L 299 523 Z','red',7)
    s('kneel left continuous raised sleeve','M 172 504 L 151 476 L 125 485 L 94 538 C 85 550 85 564 97 570 C 116 582 144 577 166 574 L 197 549 L 196 518 Z','red_shade',6,7)
    s('kneel left sleeve light','M 149 480 L 171 493 L 139 548 C 130 561 114 568 102 565 C 92 562 97 549 103 541 Z','red',7)
    collar(d,(179,497,112,67),12)
    head(d,'threequarter',(168,344,133,185),'jackpot')
    # Separate hand silhouettes explicitly meet the two transformed temples.
    s('left temple palm and fingers','M 169 450 C 171 433 178 418 185 406 L 195 391 C 198 386 203 389 202 394 L 194 411 L 208 391 C 211 387 216 391 214 395 L 200 417 L 215 401 C 220 396 224 400 220 406 L 207 423 L 224 415 C 229 413 231 417 227 421 L 204 438 L 197 456 L 184 466 Z','skin',42,3)
    line('left palm thumb fold','M 188 446 C 195 432 205 424 215 421',43,1.4)
    s('right temple palm and fingers','M 301 396 C 304 392 307 396 310 402 L 318 416 L 309 397 C 308 392 313 392 316 397 L 330 419 C 337 431 339 441 335 448 C 329 456 320 456 312 450 L 300 432 L 298 419 L 308 426 L 299 408 C 297 403 300 401 303 405 L 315 421 Z','skin',42,3)
    line('right palm crease','M 311 421 L 326 437',43,1.4)
    omit_joint_closing_ink(d,['kneel left continuous raised sleeve','kneel right bent sleeve'])
    d.root['sole_canvas_anchor']=[216,836];d.root['ground_contact_kind']='left knee';d.root['authored_layer_count']=len(d.layers);return d

def remap_drawing(d,source_box,target_box):
    """Bake an affine design placement into all native curve handles/pivots."""
    ax,ay,aw,ah=source_box;bx,by,bw,bh=target_box;sx=bw/aw;sy=bh/ah
    for ob in d.layers:
        p=ob.parent['drawing_pivot'];px,py=p
        for sp in ob.data.splines:
            for pt in sp.bezier_points:
                for attr in ['co','handle_left','handle_right']:
                    co=getattr(pt,attr).copy();x=co.x/d.unit+px;y=py-co.y/d.unit
                    nx=bx+(x-ax)*sx;ny=by+(y-ay)*sy
                    setattr(pt,attr,((nx-px)*d.unit,(py-ny)*d.unit,co.z))
        ob['source_path']=transform_path(ob['source_path'],lambda x,y:(bx+(x-ax)*sx,by+(y-ay)*sy))
        if ob['shape_role']=='ink stroke':ob.data.bevel_depth*=math.sqrt(abs(sx*sy))
    if 'sole_canvas_anchor'in d.root:
        x,y=d.root['sole_canvas_anchor'];d.root['sole_canvas_anchor']=[bx+(x-ax)*sx,by+(y-ay)*sy]
    return d

def rear_hero(scene,depth,frame=45,small=True,work=False):
    d=new_drawing(scene,'HERO REAR '+str(frame),frame,depth);s,line=tools(d)
    s('rear soft trousers','M 211 696 L 336 695 C 344 755 352 830 350 909 L 346 985 L 296 987 L 282 806 L 267 790 L 251 982 L 204 982 L 203 824 Z','grey',1,6)
    s('rear trousers soft light','M 217 704 L 272 705 L 267 787 L 250 979 L 211 978 L 210 827 Z','grey_lit',2)
    s('rear left shoe','M 205 970 L 250 974 L 250 991 C 233 1001 209 1000 193 996 L 195 984 Z','shoe',3,4)
    s('rear right shoe','M 297 974 L 344 971 L 352 990 C 339 1001 315 1001 298 993 Z','shoe',3,4)
    s('rear neck','M 233 406 L 314 407 L 313 449 L 239 451 Z','skin',4,4)
    s('rear hanging sleeve','M 321 447 C 343 454 353 477 357 507 L 373 672 C 365 691 344 697 330 686 L 316 542 Z','red_shade',5,6)
    s('rear torso cloth','M 216 445 C 245 435 294 433 323 445 C 341 467 345 496 343 532 L 338 693 C 306 715 248 715 209 698 L 204 535 L 194 484 Z','red_shade',6,7)
    s('rear broad light','M 216 450 C 245 441 274 440 300 444 L 309 694 C 280 703 244 703 215 695 L 211 536 L 201 485 Z','red',7)
    s('rear hair and nape','M 205 369 L 231 331 C 260 323 296 328 322 336 L 343 368 L 333 410 C 304 429 267 440 232 430 L 213 416 Z','hair',15,5)
    s('rear hair side plane','M 298 331 L 321 337 L 341 368 L 333 408 C 310 422 292 427 271 429 L 283 364 Z','hair_shade',16)
    s('rear lower head','M 215 410 C 247 420 291 421 332 407 L 330 435 C 310 448 275 457 242 446 L 218 434 Z','skin',17,4)
    s('rear hood','M 210 443 C 231 434 249 438 267 443 C 287 443 308 438 325 435 L 333 459 C 306 483 256 488 224 472 Z','red',18,5)
    if small:
        s('rear crossed near sleeve','M 210 463 C 200 470 199 491 215 503 L 319 538 C 339 545 356 531 360 517 C 362 504 355 493 341 491 L 282 480 L 257 467 Z','red',20,6)
        s('rear crossed shade','M 213 494 C 249 510 291 524 325 530 C 340 533 351 524 356 516 C 351 538 335 544 319 538 L 216 505 Z','red_shade',21)
        s('rear gripping fingers','M 312 478 C 319 469 329 465 337 472 L 346 483 C 349 488 344 492 340 488 L 334 481 L 335 490 L 325 486 Z','skin',22,3)
    else:
        s('rear left side sleeve','M 208 457 C 187 469 183 493 182 522 L 181 659 C 191 679 210 684 224 671 L 230 521 Z','red',19,6)
        s('rear relaxed hand','M 345 688 L 366 686 L 360 706 L 345 712 L 339 703 Z','skin',20,3)
    d.root['sole_canvas_anchor']=[270,995]
    box=(15,548,177,495)if small else(-113,344,250,784)
    remap_drawing(d,(182,325,191,674),box);d.root['authored_layer_count']=len(d.layers);return d

def friend_head(d,bbox,expression='talk',layer=35):
    x,y,w,h=bbox;fn=lambda a,b:(x+a*w/160,y+b*h/190);pivot=(x+w/2,y+h)
    def s(n,p,c,l=0,ink=0):return d.shape(n,transform_path(p,fn),c,layer+l,'friend head',pivot,outline=ink*w/160)
    def ln(n,p,l=0,width=2):return d.stroke(n,transform_path(p,fn),layer+l,width*w/160,'friend head',pivot)
    s('friend connected neck','M 46 143 L 132 139 L 131 177 L 96 189 L 51 177 Z','tan',0,4)
    s('friend cheek jaw','M 15 65 C 17 42 34 27 63 27 L 139 32 L 149 69 L 143 105 L 153 111 L 148 126 L 140 130 C 134 155 112 171 88 176 C 57 174 36 157 25 137 L 14 131 C 3 132 0 119 3 110 L 16 109 Z','tan',1,4)
    s('friend rounded haircut','M 14 90 C 10 68 7 45 15 28 C 28 4 54 3 81 5 C 111 7 138 8 149 25 C 157 39 154 64 150 78 L 140 84 L 135 65 C 114 70 92 66 70 60 C 54 57 48 68 43 78 C 36 87 24 87 14 87 Z','friend_hair',2,5)
    s('friend hair warm plane','M 35 15 C 61 7 105 13 126 19 C 98 16 82 22 68 35 L 46 62 L 41 75 C 35 81 26 83 17 82 C 13 55 15 24 35 15 Z','hair',3)
    s('friend talking left brow','M 66 99 C 81 94 98 98 112 106 L 111 113 C 95 109 81 106 66 106 Z','ink',4)
    s('friend far talking brow','M 131 107 L 146 103 L 145 112 L 133 115 Z','ink',4)
    s('friend pinched near eye','M 66 115 C 81 111 100 115 111 121 C 97 120 90 122 83 125 L 67 124 L 76 119 Z','ink',5)
    s('friend far closed eye','M 132 120 L 145 118 L 144 125 L 132 126 Z','ink',5)
    ln('friend small nose','M 128 119 L 124 134 L 135 136',6,1.4)
    s('friend speaking grin','M 84 143 C 100 141 115 148 134 143 C 138 158 126 167 109 164 C 96 162 86 154 84 148 Z','ink',7)
    s('friend speaking tooth','M 88 146 C 102 146 118 151 132 147 C 129 156 111 158 98 152 Z','white',8)
    return d.groups['friend head']

def friend_dialogue(scene,depth,frame=391,reverse=False):
    d=new_drawing(scene,'FRIEND DIALOGUE '+str(frame),frame,depth);s,line=tools(d)
    s('friend full trousers','M 51 785 C 88 795 134 793 167 780 L 185 860 L 200 1000 L 140 1004 L 115 855 L 107 1003 L 48 1002 L 48 866 Z','grey',1,6)
    s('friend trousers left light','M 58 799 L 105 808 L 105 993 L 55 993 Z','grey_lit',2)
    s('friend far upper sleeve','M 147 554 C 169 558 185 578 189 605 L 180 676 L 151 673 L 143 618 Z','green_shade',3,6)
    s('friend far arm','M 160 665 L 181 666 L 179 738 L 166 783 L 151 785 L 154 741 Z','tan',4,4)
    s('friend continuous polo','M 63 547 C 84 539 113 540 141 547 C 159 557 173 580 174 610 L 167 782 C 141 822 89 828 50 807 L 50 688 L 22 624 Z','green',5,7)
    s('friend polo broad light','M 62 554 C 87 549 111 550 134 556 C 146 585 150 617 148 654 L 139 690 C 108 693 78 685 55 676 L 27 624 Z','green_lit',6)
    s('friend bent near sleeve','M 57 555 C 34 570 13 588 -2 612 L -34 687 C -29 705 -7 715 12 706 L 65 647 L 84 593 Z','green',7,7)
    s('friend bent exposed forearm','M -18 696 C 3 700 29 710 52 717 L 100 726 L 129 705 L 142 710 L 137 734 C 142 746 157 756 170 765 L 166 779 L 145 771 L 172 788 L 168 800 C 148 791 133 782 122 769 L 99 752 C 66 755 24 747 -10 736 L -28 725 Z','tan',9,5)
    line('friend gesturing finger fold','M 135 747 L 153 762 L 166 770',10,1.8)
    s('friend black collar opening','M 72 535 L 114 563 L 151 549 L 138 580 L 103 593 L 71 567 Z','ink',15)
    s('friend pointed left polo collar','M 70 536 L 102 566 L 111 587 L 96 579 L 79 608 L 68 586 L 52 563 Z','green_lit',16,3)
    s('friend pointed right polo collar','M 141 548 L 153 555 L 150 584 L 138 576 L 115 588 L 111 571 Z','green',16,3)
    friend_head(d,(58,391,143,174),'talk')
    if reverse:
        # A separately designed open-arm silhouette follows the high-angle
        # front view. Head/body scaling is a staging transform, not a new rig.
        for ob in list(d.layers):
            if any(n in ob.name for n in ['bent near sleeve','bent exposed forearm','gesturing finger fold','far upper sleeve','far arm','friend full trousers','friend trousers left light']):
                d.layers.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
        s('reverse left foreshortened trouser','M 53 788 C 70 799 93 802 113 797 L 107 852 C 96 865 87 880 84 894 C 70 911 41 916 25 902 L 24 882 L 39 838 Z','grey',1,6)
        s('reverse right standing trouser','M 111 797 L 166 783 L 168 865 L 171 947 C 156 960 132 963 117 950 L 119 877 L 109 855 Z','grey',2,6)
        s('reverse left shoe','M 24 892 C 42 908 65 909 85 895 L 90 914 C 77 934 45 941 19 928 L 16 914 Z','shoe',3,4)
        s('reverse right shoe','M 119 944 C 135 954 155 955 172 945 L 178 972 C 172 998 149 1010 132 996 C 124 984 119 965 119 944 Z','shoe',3,4)
        s('reverse left short sleeve','M 55 557 C 30 568 13 595 7 628 C 6 644 20 654 36 650 L 71 611 Z','green',7,6)
        s('reverse left open arm','M 16 631 C 13 652 24 678 33 699 L 38 724 L 50 731 L 60 730 L 65 738 L 77 738 L 75 728 L 61 721 L 52 711 L 45 679 L 39 653 C 35 638 25 628 16 631 Z','tan',9,4)
        s('reverse right short sleeve','M 145 558 C 163 566 179 594 187 614 C 188 628 176 639 163 638 L 137 605 Z','green',7,6)
        s('reverse right open arm','M 170 615 C 187 620 207 620 222 613 L 247 594 L 253 603 L 238 619 L 255 617 L 265 623 L 263 632 L 249 634 L 260 639 L 257 647 L 244 644 L 248 653 L 241 658 L 226 647 L 218 638 C 201 644 183 646 168 638 Z','tan',9,4)
        d.root['sole_canvas_anchor']=[125,1000]
        remap_drawing(d,(0,391,270,609),(239,397,130,281))
    omit_joint_closing_ink(d,['friend bent near sleeve','reverse left short sleeve','reverse right short sleeve'])
    d.root['authored_layer_count']=len(d.layers);return d

def hero_lean_remote(scene,depth,frame=391,remote=False):
    d=new_drawing(scene,'HERO '+('REMOTE' if remote else 'LEAN'),frame,depth);s,line=tools(d)
    s('lean soft trousers','M 355 742 C 389 757 433 762 475 758 L 483 944 L 474 1020 L 415 1017 L 402 817 L 390 951 C 383 980 365 993 340 980 L 331 962 L 347 863 Z','grey',1,6)
    s('lean trousers light','M 356 750 C 371 762 389 772 403 776 L 394 822 L 384 948 C 375 974 358 981 341 966 L 351 861 Z','grey_lit',2)
    s('lean far sleeve','M 363 541 C 349 546 343 565 342 594 L 343 708 L 361 728 L 377 710 L 389 590 Z','red_shade',3,6)
    s('lean far fingers','M 352 715 L 368 713 L 378 738 L 371 750 L 362 737 L 353 736 Z','skin',4,3)
    s('lean hoodie continuous','M 369 536 C 399 525 440 531 469 542 C 487 552 495 574 494 608 L 481 757 C 455 784 397 771 359 749 L 357 613 Z','red',5,6)
    s('lean hoodie right red plane','M 461 549 C 475 565 478 601 475 631 L 470 759 L 443 767 L 438 650 Z','red_shade',6)
    s('lean near hanging sleeve','M 477 549 C 499 558 510 587 513 617 L 517 769 C 510 791 492 798 477 783 L 465 650 L 453 598 Z','red_shade',7,6)
    s('lean near sleeve light','M 484 557 C 502 576 504 604 506 636 L 510 770 C 506 784 496 791 484 782 L 477 654 L 465 600 Z','red',8)
    s('lean near hand at pocket','M 472 767 L 490 784 L 480 794 L 467 786 L 459 779 Z','skin',9,3)
    collar(d,(363,524,120,66),15);head(d,'threequarter',(357,407,119,148),'calm')
    if remote:
        # Larger three-quarter body for433–445, then a dedicated continuous
        # sleeve/palm/remote pose. It is not a scaled old front puppet.
        remap_drawing(d,(331,407,186,613),(306,298,238,782))
        for ob in list(d.layers):
            if any(n in ob.name for n in ['lean far sleeve','lean far fingers']):
                d.layers.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
        s('remote continuous reaching sleeve','M 345 518 C 321 525 305 544 291 562 L 209 580 L 201 631 C 245 632 286 618 317 604 L 350 576 Z','red_shade',12,6)
        s('remote sleeve red light','M 332 533 C 319 547 305 565 293 575 L 219 588 L 213 620 C 244 620 284 608 309 597 L 338 575 Z','red',13)
        s('remote holding hand','M 184 577 L 204 582 L 206 625 L 183 639 L 168 633 L 158 623 L 149 620 L 145 610 L 159 606 L 154 597 L 162 593 L 170 602 L 183 603 L 179 584 Z','skin',15,3)
        s('remote black body','M 155 588 L 176 578 L 191 611 L 167 622 Z','ink',16,1.5)
        s('remote slate upper surface','M 158 591 L 175 584 L 184 605 L 166 613 Z','grey',17)
        s('remote red button','M 163 584 C 166 579 176 579 180 586 C 184 592 179 599 173 600 C 165 599 160 592 163 584 Z','red',18,1)
        line('remote thumb wrap','M 153 616 L 164 618 L 172 612',19,1.3)
        omit_joint_closing_ink(d,['remote continuous reaching sleeve'])
    d.root['authored_layer_count']=len(d.layers);return d

def worker_pose(scene,depth,pose='sweep',frame=270,bbox=None):
    """Small full-body action drawings with designed knees, elbows and grips.

    The canonical work canvas is200×380. Placement is deliberately separate
    from these contour designs, so room-camera changes do not redesign limbs.
    """
    defaults={'sweep':(361,451,77,170),'frontsweep':(280,448,116,270),
              'lowsweep':(430,444,104,234),'jumpready':(70,445,72,165),'jump':(225,381,75,89),
              'land':(244,477,70,125),'pushback':(432,507,57,130),'wallpush':(18,459,47,105),
              'pushstand':(-27,437,179,234),'push':(326,495,44,72),'hang':(204,373,37,67),'run':(175,467,25,61)}
    box=bbox or defaults[pose];x,y,w,h=box;fn=lambda a,b:(x+a*w/200,y+b*h/380)
    d=new_drawing(scene,'HERO WORK '+pose.upper(),frame,depth)
    def s(n,p,c,l,ink=0,group='work body'):return d.shape(n,transform_path(p,fn),c,l,group,fn(100,220),outline=ink*math.sqrt(w*h/(200*380)))
    def line(n,p,l,ink=2,group='work body'):return d.stroke(n,transform_path(p,fn),l,ink*math.sqrt(w*h/(200*380)),group,fn(100,220))
    if pose in {'sweep','frontsweep','jumpready','run','land','pushback','wallpush'}:
        s('work left bent trouser','M 65 224 L 106 229 L 98 285 C 80 301 66 315 64 340 L 59 365 C 46 375 27 370 22 359 L 30 319 C 36 290 48 257 65 224 Z','grey',1,5,'work legs')
        s('work right bent trouser','M 104 229 L 145 228 L 145 295 L 139 364 C 129 375 111 375 99 364 L 101 301 L 96 277 Z','grey',2,5,'work legs')
        s('work left shoe','M 23 358 C 34 364 47 367 59 364 L 62 375 C 47 382 30 382 18 376 Z','shoe',3,3,'work legs')
        s('work right shoe','M 99 362 C 110 370 126 369 140 365 L 142 376 C 127 384 110 384 96 376 Z','shoe',3,3,'work legs')
        s('work back neck','M 74 57 L 126 58 L 131 96 L 77 99 Z','skin',4,3)
        s('work rear hair','M 62 36 C 66 10 91 1 118 4 L 139 20 L 140 57 C 119 67 93 72 72 64 Z','hair',5,4)
        s('work back lower head','M 68 55 C 91 48 118 48 139 56 L 137 81 C 120 90 99 92 77 83 Z','skin',6,3)
        s('work continuous back shirt','M 65 93 C 82 82 114 82 138 90 L 147 117 L 143 230 C 120 237 89 238 64 229 L 62 141 L 49 115 Z','red_shade',7,5)
        s('work back red plane','M 65 97 C 85 91 107 89 122 91 L 130 228 C 110 234 86 233 68 228 L 65 140 L 54 115 Z','red',8)
        s('work rear hood','M 63 88 C 82 81 110 82 136 85 L 145 106 C 126 120 89 123 69 112 Z','red',9,3)
        s('work raised continuous sleeve','M 135 110 L 164 121 L 156 89 L 177 82 C 186 99 193 128 192 143 C 183 157 166 153 150 147 L 130 137 Z','red',10,5,'work arms')
        s('work raised gripping hand','M 155 90 L 151 78 C 152 70 163 68 170 73 L 177 84 L 171 94 Z','skin',14,3,'work arms')
        if pose in {'sweep','frontsweep'}:
            s('work lowered gripping sleeve','M 62 107 C 46 115 43 137 48 152 L 115 178 L 123 159 L 76 137 L 81 116 Z','red',11,4,'work arms')
            s('work lower grip','M 115 158 C 120 151 128 151 136 158 L 138 169 L 126 178 L 115 176 Z','skin',14,2.5,'work arms')
            # The separate broom is own authored native curve geometry. The
            # two grip centers are exposed for a future3D prop replacement.
            s('broom wooden handle','M 166 49 L 171 50 L 132 333 L 126 332 Z','shoe_shade',12,1)
            s('broom brush wooden bar','M 101 323 L 158 331 L 157 343 L 99 334 Z','hair_lit',13,1)
            s('broom bristles','M 100 333 L 157 342 L 161 358 L 94 349 Z','grey_lit',13,1)
            for k in range(7):line('broom bristle '+str(k),f'M {101+8*k} {336+k} L {99+9*k} {348+k}',14,.6)
            d.root['grip_canvas_anchors']=[*fn(164,83),*fn(129,165)]
        else:
            s('run lower pumping sleeve','M 63 106 C 45 115 40 133 43 150 L 74 166 L 84 148 L 63 135 L 81 118 Z','red',11,4,'work arms')
            s('run lower fist','M 75 146 C 87 145 94 153 91 160 L 83 168 L 72 164 Z','skin',14,2,'work arms')
        d.root['sole_canvas_anchor']=fn(80,380)
        if pose in {'frontsweep','jumpready'}:
            for ob in list(d.layers):
                if any(n in ob.name for n in ['work rear hair','work back lower head','work rear hood','work raised continuous','work raised gripping','work lowered gripping','work lower grip','broom wooden','broom brush','broom bristle']):
                    d.layers.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
            s('front work hood','M 67 95 C 79 84 97 82 116 86 L 145 96 L 136 122 L 104 137 L 77 123 Z','red',9,3)
            s('front work throat','M 83 95 L 107 110 L 133 96 L 120 122 L 104 131 Z','red_shade',10)
            p=fn(66,1);head(d,'threequarter',(p[0],p[1],w*.47,h*.27),'calm')
            s('front broom upright sleeve','M 72 113 C 56 116 48 137 49 154 L 36 141 L 39 113 L 58 110 L 64 139 L 80 132 Z','red',11,4,'work arms')
            s('front broom high gripping hand','M 39 113 L 32 103 C 30 95 37 90 44 94 L 50 104 L 59 107 L 58 120 L 49 124 Z','skin',14,2.5,'work arms')
            s('front broom across chest sleeve','M 137 116 C 150 123 156 145 149 160 C 130 181 101 192 73 191 L 68 171 L 114 153 L 118 132 Z','red_shade',11,4,'work arms')
            s('front across chest light','M 128 128 C 138 138 141 147 135 154 C 120 166 98 174 75 179 L 75 185 C 103 184 129 174 143 159 C 147 145 139 132 128 128 Z','red',12)
            s('front broom lower grip','M 68 171 L 59 163 L 51 166 L 48 177 L 55 188 L 74 190 Z','skin',14,2.5,'work arms')
            s('front broom wood shaft','M 33 74 L 38 74 L 88 346 L 83 347 Z','shoe_shade',13,.8)
            s('front broom brush bar','M 65 340 L 117 337 L 121 346 L 64 350 Z','hair_lit',14,.8)
            s('front broom visible bristles','M 65 348 L 120 344 L 127 363 L 61 366 Z','grey_lit',14,.8)
            d.root['grip_canvas_anchors']=[*fn(42,108),*fn(58,178)]
            if pose=='jumpready':
                for ob in list(d.layers):
                    if any(n in ob.name for n in ['front broom','front across chest','run lower pumping','run lower fist']):
                        d.layers.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
                s('ready raised continuous sleeve','M 130 108 C 143 103 153 88 163 66 L 179 74 C 173 103 157 128 141 136 L 125 127 Z','red',11,4,'work arms')
                s('ready raised holding fingers','M 163 68 L 161 55 C 165 47 173 47 178 54 L 182 72 L 176 79 Z','skin',14,2.5,'work arms')
                s('ready hanging left sleeve','M 71 107 C 52 113 47 136 45 165 L 42 216 L 62 221 L 70 160 L 87 126 Z','red',11,4,'work arms')
                s('ready hanging hand','M 44 215 L 61 220 L 61 239 L 53 247 L 43 240 Z','skin',14,2,'work arms')
                s('ready upright broom handle','M 169 57 L 157 -109 L 163 -110 L 175 57 Z','shoe_shade',12,.8)
                s('ready broom brush block','M 140 -139 L 176 -127 L 177 -106 L 145 -114 Z','hair_lit',13,1)
                s('ready broom bristles','M 141 -136 L 174 -125 L 173 -113 L 145 -119 Z','grey_lit',14,.8)
                d.root['grip_canvas_anchors']=[*fn(171,61)]
        elif pose in {'land','pushback','wallpush'}:
            for ob in list(d.layers):
                if any(n in ob.name for n in ['work raised continuous','work raised gripping','run lower pumping','run lower fist']):
                    d.layers.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
            if pose!='wallpush':
                for ob in list(d.layers):
                    if ob.parent==d.groups.get('work legs'):
                        d.layers.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
                s('back kneel left folded thigh','M 67 229 L 104 237 L 104 284 C 92 302 65 312 45 315 L 29 304 L 37 286 L 66 274 Z','grey',1,4,'work legs')
                s('back kneel near folded thigh','M 104 235 L 145 231 L 148 273 L 157 294 C 145 316 117 317 99 305 L 87 285 L 101 268 Z','grey',2,4,'work legs')
                s('back kneel folded left shoe','M 34 298 C 46 311 63 313 77 307 L 83 320 C 69 330 47 327 30 315 Z','shoe',3,3,'work legs')
                s('back kneel folded right shoe','M 120 302 L 152 294 L 157 308 C 153 320 135 324 124 316 Z','shoe',3,3,'work legs')
                d.root['sole_canvas_anchor']=fn(93,327)
            if pose=='land':
                s('landing left raised reach','M 71 106 C 57 92 43 78 28 60 L 2 25 L 15 11 L 48 45 L 84 76 L 97 104 Z','red',11,4,'work arms')
                s('landing left contact fingers','M 2 25 L -5 13 C -5 5 3 0 8 6 L 18 16 L 14 28 Z','skin',14,2.4,'work arms')
                s('landing hanging far sleeve','M 138 106 C 151 118 154 144 154 162 L 158 227 L 144 236 L 132 216 L 130 149 Z','red',11,4,'work arms')
                s('landing lower hand','M 145 229 L 157 226 L 160 247 L 154 255 L 146 249 Z','skin',14,2,'work arms')
                s('landing retained broom handle','M 3 14 L -45 -167 L -40 -169 L 8 13 Z','shoe_shade',12,.8)
                s('landing retained broom brush','M -66 -184 L -35 -194 L -25 -171 L -57 -160 Z','hair_lit',13,1)
                s('landing retained broom bristles','M -63 -180 L -34 -190 L -29 -176 L -57 -166 Z','grey_lit',14,.7)
                d.root['grip_canvas_anchors']=[*fn(5,15)]
            else:
                s('back push left straight sleeve','M 66 107 C 55 115 45 136 45 157 L 17 146 L 8 165 L 47 181 C 63 179 73 166 78 148 Z','red',11,4,'work arms')
                s('back push left contact hand','M 9 146 L -4 139 L -10 147 L -6 160 L 9 166 L 18 156 Z','skin',14,2,'work arms')
                s('back push right straight sleeve','M 137 105 C 152 108 162 126 164 146 L 187 144 L 191 165 L 160 177 C 146 173 136 159 130 144 Z','red',11,4,'work arms')
                s('back push right contact hand','M 186 144 L 198 138 L 204 148 L 200 162 L 188 166 Z','skin',14,2,'work arms')
                d.root['grip_canvas_anchors']=[*fn(0,152),*fn(199,151)]
    elif pose=='lowsweep':
        # Source281–283 is a separate bent, downward sweep drawing. This
        # deliberate pose is not the upright263 contour with a rotated stick.
        s('low sweep far bent trouser','M 79 222 C 69 244 47 268 38 290 L 32 329 L 69 345 L 86 307 L 106 283 L 121 236 Z','grey',1,5,'work legs')
        s('low sweep near bent trouser','M 108 227 L 143 222 L 148 267 L 137 294 L 163 353 C 155 364 139 371 126 361 L 99 306 L 94 282 Z','grey',2,5,'work legs')
        s('low sweep far shoe','M 30 324 C 43 336 59 340 73 337 L 80 351 C 63 364 36 359 19 347 L 20 334 Z','shoe',3,3,'work legs')
        s('low sweep near shoe','M 126 353 C 137 364 153 362 165 354 L 174 371 C 160 385 136 383 120 371 Z','shoe',3,3,'work legs')
        s('low sweep connected neck','M 64 70 L 106 76 L 112 111 L 77 121 L 56 99 Z','skin',4,3)
        s('low sweep bent continuous torso','M 45 98 C 66 87 94 84 114 94 C 135 113 142 145 144 176 L 146 228 C 129 242 102 248 82 237 L 62 165 L 37 124 Z','red_shade',5,5)
        s('low sweep chest light','M 48 102 C 66 93 82 93 94 100 C 105 124 110 165 108 198 L 111 239 L 84 236 L 66 164 L 42 124 Z','red',6)
        s('low sweep curved hood','M 44 95 C 59 86 82 87 106 92 L 119 111 C 98 131 76 135 57 121 Z','red',8,3)
        p=fn(20,1);hg=head(d,'threequarter',(p[0],p[1],w*.49,h*.27),'calm');hg.rotation_euler.z=math.radians(11)
        s('low sweep far upper sleeve','M 51 113 C 34 118 24 133 20 152 L 35 177 L 50 165 L 42 151 L 67 133 Z','red_shade',9,4,'work arms')
        s('low sweep far grip','M 32 164 C 23 161 21 168 24 176 L 36 187 L 46 183 L 47 173 Z','skin',14,2.5,'work arms')
        s('low sweep near continuous sleeve','M 114 107 C 132 112 142 135 141 156 L 130 213 L 109 216 L 113 168 L 103 135 Z','red',10,4,'work arms')
        s('low sweep near holding fingers','M 110 211 C 107 217 108 228 115 233 L 127 233 L 136 223 L 130 212 Z','skin',14,2.5,'work arms')
        s('low sweep diagonal wooden shaft','M 6 152 L 238 298 L 235 303 L 2 157 Z','shoe_shade',12,.8)
        s('low sweep diagonal brush block','M 220 286 L 256 309 L 247 324 L 211 302 Z','hair_lit',13,1)
        s('low sweep diagonal bristles','M 215 299 L 251 319 L 244 337 L 204 314 Z','grey_lit',14,.8)
        d.root['grip_canvas_anchors']=[*fn(35,175),*fn(121,223)]
        d.root['sole_canvas_anchor']=fn(99,380)
    elif pose=='jump':
        s('jump forward bent trouser','M 95 208 C 83 210 61 214 48 225 C 42 241 46 266 47 296 L 75 297 L 77 253 L 112 250 L 129 220 Z','grey',1,5,'work legs')
        s('jump far stretched trouser','M 119 210 C 135 220 148 241 162 246 L 193 245 L 192 278 C 168 282 146 276 130 266 L 101 246 Z','grey',2,5,'work legs')
        s('jump left shoe','M 47 286 L 75 291 L 77 313 L 30 313 L 28 304 Z','shoe',3,3,'work legs')
        s('jump right shoe','M 190 240 C 197 240 205 248 208 258 L 202 294 L 187 290 L 180 277 Z','shoe',3,3,'work legs')
        s('jump stretched torso','M 89 83 L 130 81 C 143 112 136 144 136 168 L 138 212 C 122 226 104 226 89 218 L 86 160 L 78 111 Z','red_shade',4,4)
        s('jump torso light','M 90 88 L 113 87 L 117 216 L 93 218 L 90 159 L 83 111 Z','red',5)
        s('jump reaching continuous sleeve','M 126 87 C 116 77 99 78 87 80 L 52 66 L 44 87 L 81 105 C 98 115 119 116 129 105 Z','red',7,4,'work arms')
        s('jump far reaching sleeve','M 99 101 L 61 88 L 55 103 L 85 122 L 112 124 Z','red_shade',6,3,'work arms')
        s('jump broom hand','M 45 64 C 38 61 31 68 30 75 L 35 86 L 46 91 L 56 81 L 53 71 Z','skin',14,2,'work arms')
        hb=fn(90,29);head(d,'profile',(hb[0]+w*.33,hb[1],-w*.33,h*.19),'original')
        s('jump broom long handle','M 35 73 L -87 -227 L -82 -230 L 40 71 Z','shoe_shade',11,.8)
        s('jump broom head','M -111 -233 L -76 -249 L -61 -220 L -97 -207 Z','grey_lit',12,.6)
        d.root['grip_canvas_anchors']=[*fn(40,77)];d.root['sole_canvas_anchor']=fn(105,315)
    elif pose in {'push','pushstand'}:
        s('push far folded knee','M 89 223 C 68 235 50 254 44 276 L 26 304 L 40 324 L 83 293 L 108 258 Z','grey',1,5,'work legs')
        s('push near folded knee','M 107 225 C 130 225 145 245 153 266 L 176 287 L 164 313 L 139 300 L 112 276 L 91 263 Z','grey',2,5,'work legs')
        s('push far white sole','M 25 302 L 44 315 L 37 332 L 11 322 L 14 310 Z','shoe',3,3,'work legs')
        s('push near white sole','M 163 303 L 178 285 L 190 296 L 182 325 L 167 324 Z','shoe',3,3,'work legs')
        s('push leaning torso','M 79 128 C 103 121 131 127 141 148 L 149 221 C 133 240 105 247 84 233 L 61 171 Z','red_shade',4,5)
        s('push chest light','M 79 132 C 95 128 109 132 117 147 L 123 229 C 108 237 96 239 85 231 L 67 171 Z','red',5)
        s('push near continuous sleeve','M 130 146 C 146 153 155 180 159 203 L 182 229 L 170 244 L 143 227 C 125 208 115 184 113 163 Z','red',6,4,'work arms')
        s('push near object palm','M 174 228 L 187 230 L 197 243 L 193 254 L 183 250 L 168 243 Z','skin',12,2.5,'work arms')
        s('push far continuous sleeve','M 76 143 C 62 149 60 172 65 192 L 110 230 L 125 219 L 91 180 L 94 151 Z','red',7,4,'work arms')
        s('push far object palm','M 111 219 L 125 220 L 141 236 L 137 245 L 127 240 L 115 234 Z','skin',12,2.5,'work arms')
        s('push connected neck','M 94 78 L 131 77 L 134 129 L 111 140 L 92 119 Z','skin',3.5,3)
        p=fn(68,0);head(d,'threequarter',(p[0],p[1],w*.43,h*.25),'calm')
        d.root['grip_canvas_anchors']=[*fn(186,245),*fn(133,239)];d.root['sole_canvas_anchor']=fn(100,328)
        if pose=='pushstand':
            for ob in list(d.layers):
                if ob.parent==d.groups.get('work legs'):
                    d.layers.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
            s('standing push far knee','M 84 224 L 112 238 L 106 294 L 90 355 C 80 366 65 362 59 352 L 72 289 Z','grey',1,4,'work legs')
            s('standing push near knee','M 112 233 L 146 220 L 154 280 L 165 351 C 157 365 141 368 129 358 L 122 292 L 106 266 Z','grey',2,4,'work legs')
            s('standing push far shoe','M 59 345 L 91 350 L 92 370 C 79 383 58 380 50 370 Z','shoe',3,3,'work legs')
            s('standing push near shoe','M 130 351 L 166 347 L 172 367 C 163 383 142 383 131 374 Z','shoe',3,3,'work legs')
            for ob in list(d.layers):
                if any(n in ob.name for n in ['push near continuous sleeve','push far continuous sleeve','push near object palm','push far object palm']):
                    d.layers.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
            s('car push long near sleeve','M 135 140 C 129 159 109 181 88 193 L 20 230 L 30 246 C 64 235 104 216 128 199 C 150 181 158 161 150 147 Z','red',7,4,'work arms')
            s('car push long far sleeve','M 79 131 C 69 143 54 161 43 177 L 2 206 L 11 224 C 35 216 61 197 80 180 L 98 150 Z','red_shade',6,4,'work arms')
            s('car push near palm','M 21 229 L 10 231 L -1 242 L 0 250 L 13 247 L 27 244 Z','skin',12,2.5,'work arms')
            s('car push far palm','M 2 205 L -11 210 L -19 222 L -14 228 L -2 221 L 11 221 Z','skin',12,2.5,'work arms')
            d.root['grip_canvas_anchors']=[*fn(5,243),*fn(-8,219)]
            d.root['sole_canvas_anchor']=fn(110,380)
    elif pose=='hang':
        s('hang left leg','M 86 221 L 114 231 L 96 288 L 60 355 L 39 346 L 68 274 Z','grey',1,5,'work legs')
        s('hang right leg','M 112 227 L 144 222 L 147 278 L 130 354 L 105 350 L 113 282 Z','grey',2,5,'work legs')
        s('hang left white shoe','M 42 340 L 62 351 L 55 370 C 42 376 31 369 30 360 Z','shoe',3,3,'work legs')
        s('hang right white shoe','M 106 343 L 130 347 L 129 366 C 117 374 104 369 100 360 Z','shoe',3,3,'work legs')
        s('hang long torso','M 97 117 L 142 119 L 153 215 C 135 236 105 242 83 222 L 83 162 Z','red',4,5)
        s('hang overhead sleeve','M 97 140 C 90 129 88 111 91 93 L 97 13 L 120 15 L 116 103 L 127 134 Z','red_shade',6,4,'work arms')
        s('hang overhead grip','M 98 16 L 97 2 C 101 -6 113 -6 119 2 L 121 17 Z','skin',12,2,'work arms')
        s('hang side bent sleeve','M 141 132 C 161 138 174 157 176 179 L 155 201 L 143 186 L 154 169 L 135 154 Z','red_shade',6,4,'work arms')
        p=fn(117,61);head(d,'profile',(p[0],p[1],w*.35,h*.22),'original')
        d.root['grip_canvas_anchors']=[*fn(109,4)];d.root['sole_canvas_anchor']=fn(85,370)
    omit_joint_closing_ink(d,['work raised continuous sleeve','work lowered gripping sleeve','run lower pumping sleeve','jump reaching continuous sleeve','jump far reaching sleeve','push near continuous sleeve','push far continuous sleeve','hang overhead sleeve','hang side bent sleeve','front broom upright sleeve','front broom across chest sleeve','landing left raised reach','landing hanging far sleeve','back push left straight sleeve','back push right straight sleeve','car push long near sleeve','car push long far sleeve','low sweep far upper sleeve','low sweep near continuous sleeve','ready raised continuous sleeve','ready hanging left sleeve'])
    d.root['work_pose']=pose;d.root['airborne']=pose in {'jump','hang'};d.root['design_canvas_bbox']=box;d.root['authored_layer_count']=len(d.layers);return d

def standing_pair(scene,depth,frame=516):
    hero=hero_lean_remote(scene,depth,frame,False);s,line=tools(hero)
    s('standing hero left shoe','M 339 971 L 383 972 L 385 1015 C 372 1035 341 1031 326 1018 Z','shoe',20,4)
    s('standing hero right shoe','M 419 1007 L 474 1004 L 481 1033 C 466 1046 436 1045 418 1034 Z','shoe',20,4)
    hero.root['sole_canvas_anchor']=[405,1043]
    remap_drawing(hero,(326,407,191,641),(230,440,31,111))
    friend=friend_dialogue(scene,depth,frame,False);s,line=tools(friend)
    for ob in list(friend.layers):
        if any(n in ob.name for n in ['bent near sleeve','bent exposed forearm','gesturing finger fold','far upper sleeve','far arm']):
            friend.layers.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
    s('standing friend left short sleeve','M 57 555 C 36 568 27 591 22 626 L 57 637 L 79 591 Z','green',8,5)
    s('standing friend left hanging arm','M 27 627 L 53 635 L 49 735 L 48 778 L 34 791 L 25 781 L 27 747 Z','tan',9,3.5)
    s('standing friend right short sleeve','M 146 554 C 170 563 181 585 190 617 L 169 638 L 143 610 Z','green',8,5)
    s('standing friend right hanging arm','M 173 628 L 189 618 L 198 735 L 191 785 L 178 794 L 170 783 L 179 739 Z','tan',9,3.5)
    s('standing friend left shoe','M 49 985 L 107 987 L 105 1020 C 91 1035 63 1032 46 1021 Z','shoe',20,4)
    s('standing friend right shoe','M 142 989 L 196 986 L 205 1018 C 195 1034 164 1037 146 1024 Z','shoe',20,4)
    friend.root['sole_canvas_anchor']=[126,1034]
    remap_drawing(friend,(22,391,184,646),(265,440,33,112))
    omit_joint_closing_ink(friend,['standing friend left short sleeve','standing friend right short sleeve'])
    for d in [hero,friend]:d.root['authored_layer_count']=len(d.layers)
    return [hero,friend]
