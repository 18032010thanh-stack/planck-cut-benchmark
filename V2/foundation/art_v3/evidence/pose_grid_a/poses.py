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
        sh('small speech mouth','M 78 218 C 89 212 105 214 123 219 C 112 234 92 240 78 224 Z','ink',3)
        sh('speech top tooth','M 81 219 C 94 216 105 219 116 221 C 103 224 91 223 81 219 Z','white',4)
        ln('speech lower lip','M 89 241 C 96 246 106 246 113 241',4,1.4)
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
        s('shrug left open hand','M 83 611 C 72 598 63 583 56 570 L 42 550 L 50 543 L 67 562 L 78 572 L 54 542 L 61 536 L 87 566 L 96 575 L 94 549 L 105 546 L 111 570 C 116 583 113 600 102 616 Z','skin',12,3.5)
        line('shrug left fingers','M 49 554 L 68 575 L 78 580',13,1.5)
        s('shrug right open hand','M 442 627 C 436 614 438 596 443 580 L 450 548 L 462 550 L 458 578 L 474 558 L 486 536 L 499 540 L 485 567 L 478 580 L 500 553 L 509 559 L 489 592 C 477 609 468 626 453 636 Z','skin',12,3.5)
        line('shrug right fingers','M 480 582 L 470 601 L 468 614',13,1.5)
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
    d.root['sole_canvas_anchor']=[216,836];d.root['authored_layer_count']=len(d.layers);return d
