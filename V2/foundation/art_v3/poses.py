"""Film-required drawing poses, extending the accepted V2 art_v3 language.

Every path is an authored Bézier contour. Existing new head artwork is reused
as editable curves; no rejected mesh puppet or reference image is imported.
These are pose foundations. Film choreography is authored in film_actors.py.
"""
import math
import bpy
from drawing import Drawing,hero_cross24,hero_grimace194,hero_profile588,friend_profile588
from motion import transform_path
from views import hero_turn
from hands import palm_up,relaxed_hand

_HEAD_CACHE={}

def _template(scene,kind,depth):
    if kind in _HEAD_CACHE:return _HEAD_CACHE[kind]
    factory={'front':hero_grimace194,'threequarter':hero_cross24,'profile':hero_profile588,'friendprofile':friend_profile588}[kind]
    d=factory(scene,depth);group='head' if kind in {'front','threequarter'} else 'profile head'
    rows=[]
    for ob in d.layers:
        if ob.parent!=d.groups.get(group):continue
        rows.append({'name':ob.get('shape_label',ob.name[len(d.name)+1:].rsplit(' ',1)[0]),
                     'path':ob['source_path'],'layer':float(ob['drawing_layer']),
                     'ink':ob['shape_role']=='ink stroke','color':ob.data.materials[0].name.removeprefix('V2_ART3_'),
                     'width':float(ob.data.bevel_depth)*2/d.unit})
    for ob in list(d.collection.objects):bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.collections.remove(d.collection)
    _HEAD_CACHE[kind]=rows;return rows

def head(d,kind,bbox,expression='original',group='head',layer=30,view=None):
    """Use an authored turn for new expressions, preserve accepted originals."""
    if kind=='threequarter' and expression!='original':
        return hero_turn(d,bbox,expression,view or ('right3_high' if expression=='jackpot' else 'left3'),group,layer)
    bounds={'front':(153,235,402,587),'threequarter':(220,308,426,574),
            'profile':(135,380,207,453),'friendprofile':(319,375,382,457)}[kind]
    x0,y0,x1,y1=bounds;tx,ty,tw,th=bbox;sx=tw/(x1-x0);sy=th/(y1-y0)
    fn=lambda x,y:(tx+(x-x0)*sx,ty+(y-y0)*sy)
    pivot=(tx+tw/2,ty+th)
    for row in _template(d.scene,kind,d.depth):
        nm=row['name']
        if expression!='original' and any(s in nm for s in ['brow','eyelid','nose','grin','teeth','tooth','mouth','lip','eye','cheek pressure']):continue
        path=transform_path(row['path'],fn);lay=layer+row['layer']*.1
        if row['ink']:
            weight=1.16 if kind=='front' and expression=='happy' and any(t in nm for t in ('face','jaw','hair','ear')) else 1.0
            d.stroke(nm,path,lay,row['width']*math.sqrt(abs(sx*sy))*weight,group,pivot)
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
        sh('warm open grin','M 59 214 C 75 213 89 219 101 218 C 116 218 130 212 140 215 C 147 223 140 234 127 238 C 110 244 81 241 68 235 C 60 230 56 220 59 214 Z','ink',3)
        sh('grin white teeth','M 65 218 C 80 219 91 223 103 222 C 116 221 129 216 137 219 C 140 223 134 226 131 229 C 124 234 111 235 99 234 C 83 233 71 230 67 226 L 73 227 C 68 223 65 220 65 218 Z','white',4)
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
        ob=next((o for o in d.layers if o.get('shape_role')=='ink stroke' and (o.get('shape_label')==name or o.name==d.name+' '+name+' ink')),None)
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
        palm_up(d,'dismiss open palm',(25,478,100,90),view='near',layer=10,ink=4)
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
        palm_up(d,'shrug left open hand',(43,547,72,83),view='near',layer=12,ink=4.1)
        palm_up(d,'shrug right open hand',(435,549,72,89),view='far',mirror=True,layer=12,ink=4.1)
        collar(d,(235,540,130,83));head(d,'threequarter',hb,'shrug',view='left3_strong')
    else:
        hb=(176,304,176,230)
        s('perfect trousers','M 173 876 L 350 876 L 370 1030 L 155 1030 Z','grey',0,6)
        s('perfect left hanging sleeve','M 175 551 C 151 557 139 584 133 619 L 79 833 C 97 854 121 860 140 853 L 177 715 L 201 607 Z','red_shade',1,7)
        s('perfect left sleeve light','M 157 598 C 163 627 159 651 152 677 L 119 833 C 110 846 96 846 87 837 L 137 640 Z','red',2)
        s('perfect right hanging sleeve','M 355 548 C 379 554 394 582 402 618 L 447 840 C 432 857 405 866 384 856 L 350 710 L 327 605 Z','red_shade',1,7)
        s('perfect right sleeve light','M 392 700 C 410 725 418 769 426 808 L 438 838 C 426 851 409 857 393 852 L 377 748 Z','red',2)
        s('perfect long hoodie','M 179 547 C 206 534 232 530 262 531 C 292 529 326 532 355 546 L 373 584 C 366 620 355 651 354 690 L 352 878 C 325 912 213 913 172 883 L 176 681 L 159 593 Z','red_shade',4,7)
        s('perfect broad red light','M 180 551 C 202 540 231 535 261 537 L 286 603 C 264 693 251 804 245 899 C 216 898 190 892 177 882 L 180 679 L 165 594 Z','red',5)
        relaxed_hand(d,'perfect left hanging fingers',(80,854,62,83),layer=10,ink=4.6)
        relaxed_hand(d,'perfect right hanging fingers',(383,855,63,84),mirror=True,layer=10,ink=4.6)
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
    s('kneel right bent sleeve','M 287 508 C 309 499 319 491 327 481 L 292 447 L 318 439 C 337 466 367 494 376 518 C 383 536 371 543 353 546 L 293 563 L 276 537 Z','red_shade',6,6)
    s('kneel right sleeve light','M 326 484 L 297 455 L 316 448 C 335 476 360 499 366 519 C 368 530 356 535 344 535 L 308 542 L 299 523 Z','red',7)
    s('kneel left continuous raised sleeve','M 172 504 L 165 488 L 164 467 L 182 451 L 199 464 L 178 507 L 149 557 C 137 578 115 582 98 572 C 85 566 84 550 94 536 L 129 488 L 153 480 Z','red_shade',6,7)
    s('kneel left sleeve light','M 169 470 L 183 458 L 192 467 L 171 505 L 140 551 C 130 565 113 573 102 565 C 92 560 98 548 104 540 L 135 494 L 152 489 Z','red',7)
    collar(d,(179,497,112,67),12)
    head(d,'threequarter',(168,344,133,185),'jackpot',view='right3_high')
    # Separate hand silhouettes explicitly meet the two transformed temples.
    s('left temple palm and fingers','M 169 450 C 171 433 178 418 185 406 L 195 391 C 198 386 203 389 202 394 L 194 411 L 208 391 C 211 387 216 391 214 395 L 200 417 L 215 401 C 220 396 224 400 220 406 L 207 423 L 224 415 C 229 413 231 417 227 421 L 204 438 L 197 456 L 184 466 Z','skin',42,3)
    line('left palm thumb fold','M 188 446 C 195 432 205 424 215 421',43,1.4)
    s('right temple palm and fingers','M 301 396 C 304 392 307 396 310 402 L 318 416 L 309 397 C 308 392 313 392 316 397 L 330 419 C 337 431 339 441 335 448 C 329 456 320 456 312 450 L 300 432 L 298 419 L 308 426 L 299 408 C 297 403 300 401 303 405 L 315 421 Z','skin',42,3)
    line('right palm crease','M 311 421 L 326 437',43,1.4)
    for ob in d.layers:
        if not any(n in ob.get('shape_label',ob.name) for n in ['right temple palm','right palm crease']):continue
        px,py=ob.parent['drawing_pivot']
        for sp in ob.data.splines:
            for pt in sp.bezier_points:
                for attr in ['co','handle_left','handle_right']:
                    co=getattr(pt,attr).copy();co.x-=23*d.unit;setattr(pt,attr,co)
        ob['source_path']=transform_path(ob['source_path'],lambda a,b:(a-23,b))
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
    for name in ['sole_canvas_anchor','support_canvas_anchor']:
        if name in d.root:
            x,y=d.root[name];d.root[name]=[bx+(x-ax)*sx,by+(y-ay)*sy]
    if 'grip_canvas_anchors' in d.root:
        old=list(d.root['grip_canvas_anchors']);d.root['grip_canvas_anchors']=[v for i in range(0,len(old),2) for v in (bx+(old[i]-ax)*sx,by+(old[i+1]-ay)*sy)]
    return d

def _rear_think_head69(d):
    """Authored raised rear/right head for the one-frame thinking action.

    These final-canvas contours are drawn after the legacy body placement.
    They are not a compressed/mirrored copy of the ordinary rear head. The
    lower, tilted hairline exposes the rear skull and a narrower neck, while
    the existing hand, sleeve, torso, hood and trajectory remain untouched.
    """
    replaced={'rear neck','rear hair and nape','rear crown side plane',
              'rear lower head','rear visible ear'}
    for ob in list(d.layers):
        if ob.get('shape_label') in replaced:
            d.layers.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
    group='S05 thinking rear head69';pivot=(104.5,630)
    def sh(n,p,c,l,ink=0):return d.shape('S05 think69 '+n,p,c,l,group,pivot,outline=ink)
    def st(n,p,l,width):return d.stroke('S05 think69 '+n,p,l,width,group,pivot)
    sh('narrow connected neck','M 90 678 L 132 677 L 140 716 L 119 722 L 78 716 L 82 693 Z','skin',4,3)
    sh('raised rear crown','M 43 584 L 56 557 C 78 549 101 549 126 550 L 148 557 L 166 576 L 165 622 C 135 633 100 638 60 638 L 49 625 Z','hair',15,3.4)
    sh('near crown side plane','M 43 584 L 56 557 L 80 553 L 86 578 L 83 619 L 60 638 L 49 625 Z','hair_shade',16)
    sh('rear skull and nape','M 60 637 C 100 637 135 632 165 621 L 170 643 C 174 652 175 665 169 678 L 160 690 L 128 694 L 98 688 C 79 686 57 685 51 668 L 50 651 Z','skin',17,3.3)
    sh('side ear','M 164 634 C 171 631 174 639 173 650 L 170 665 L 165 668 L 162 658 Z','skin',18,1.7)
    st('ear folded inner','M 168 639 C 171 641 169 648 166 650',18.2,.85)
    d.root['head_view']='rear_right_raised_think69'
    d.root['head_view_method']='Independent raised rear/right crown, sloped hairline, skull/nape and narrow neck in final canvas units; no rotation, mirroring, warp or nonuniform scale'
    d.root['head_gaze_target']='villa above the street while near fingers touch the side of the cheek'
    d.root['head_support_canvas']=[104.5,600,113,680,110,708,167,665]


def rear_hero(scene,depth,frame=45,small=True,work=False):
    d=new_drawing(scene,'HERO REAR '+str(frame),frame,depth);s,line=tools(d)
    # Head and shoulder volumes are drawn for a rear three-quarter view. The
    # previous shallow head is not lengthened by a nonuniform object scale.
    s('rear soft trousers','M 196 889 L 345 886 C 353 968 365 1090 361 1199 L 355 1248 L 296 1249 L 278 1049 L 259 1034 L 240 1243 L 181 1242 L 185 1077 Z','grey',1,6)
    s('rear trousers light','M 203 896 L 269 899 L 259 1033 L 239 1238 L 189 1237 L 191 1076 Z','grey_lit',2)
    s('rear left shoe','M 182 1230 L 240 1235 L 242 1253 C 221 1263 190 1263 174 1256 Z','shoe',3,4)
    s('rear right shoe','M 297 1238 L 354 1234 L 366 1253 C 349 1267 317 1267 298 1256 Z','shoe',3,4)
    s('rear neck','M 238 508 L 320 505 L 319 559 L 242 560 Z','skin',4,4)
    if not small:
        s('rear hanging sleeve','M 332 553 C 360 560 378 590 385 635 L 409 868 C 398 889 373 900 352 885 L 328 682 Z','red_shade',5,6)
    s('rear torso cloth','M 204 549 C 238 536 291 536 329 549 C 357 576 367 618 364 665 L 350 891 C 314 917 245 917 192 897 L 188 671 L 173 605 Z','red_shade',6,7)
    s('rear broad light','M 206 556 C 240 545 276 544 311 550 L 322 891 C 287 906 236 904 199 892 L 196 671 L 182 605 Z','red',7)
    s('rear hair and nape','M 198 387 L 231 332 C 261 320 303 326 333 339 L 359 384 L 348 486 C 320 515 277 525 235 507 L 209 479 Z','hair',15,5)
    s('rear crown side plane','M 306 331 L 333 340 L 357 385 L 346 485 C 324 505 302 512 277 511 L 286 397 Z','hair_shade',16)
    s('rear lower head','M 210 476 C 245 500 301 503 348 482 L 345 522 C 318 545 274 553 238 537 L 214 516 Z','skin',17,4)
    s('rear visible ear','M 342 486 C 353 481 358 488 356 501 C 354 514 348 522 340 522 Z','skin',18,3)
    # The back shape below the nape is the folded hood. It drapes down the
    # upper back; crossed forearms stay in front of the chest and cannot form
    # a belt across the back. The visible sleeve is a shoulder-to-elbow view.
    s('rear hood','M 199 548 C 224 536 244 540 268 548 C 292 550 319 544 340 539 L 346 557 C 334 580 312 601 289 613 C 271 622 246 616 228 606 C 212 594 203 572 199 548 Z','red',19,4.5)
    s('rear hood folded underside','M 205 564 C 220 579 241 588 260 591 C 287 594 313 578 339 551 L 344 558 C 328 584 311 601 289 613 C 270 622 247 615 228 606 C 217 595 209 579 205 564 Z','red_shade',19.4)
    line('rear hood lower seam','M 216 589 C 235 612 260 620 283 614 C 307 604 329 581 343 560',19.8,2.3)
    if small:
        if frame==69:
            # The first S05 frame finishes the hand-by-cheek action. This
            # sleeve/forearm/hand projection is authored for that action;
            # the S03 rear fold cannot stand in for it.
            s('S05 far relaxed upper sleeve','M 204 562 C 179 575 167 605 164 646 L 160 752 C 174 769 195 775 212 766 L 224 665 L 220 602 Z','red_shade',5,5)
            s('S05 thinking near upper sleeve','M 319 553 C 344 559 373 582 393 607 C 405 621 407 635 395 645 C 383 654 365 648 352 636 L 324 608 L 308 580 Z','red',20,0)
            line('S05 thinking upper sleeve outer ink','M 319 553 C 344 559 373 582 393 607 C 405 621 407 635 395 645 C 383 654 365 648 352 636 L 324 608',20,6)
            s('S05 thinking raised forearm','M 374 617 C 366 595 354 573 346 550 L 345 535 L 360 532 C 366 550 372 568 382 585 L 400 615 C 405 625 401 636 394 640 C 385 641 378 632 374 617 Z','red',21,0)
            line('S05 thinking forearm visible ink','M 374 617 C 366 595 354 573 346 550 L 345 535 L 360 532 C 366 550 372 568 382 585 L 400 615',21,4.2)
            s('S05 hand beside cheek','M 346 537 L 342 520 C 340 516 341 511 344 507 L 341 493 C 343 489 347 489 349 494 L 352 506 L 351 484 C 352 480 356 481 358 486 L 361 508 L 365 493 C 367 489 370 492 370 497 L 368 516 L 365 533 L 360 542 Z','skin',24,2.5)
            line('S05 thinking finger fold','M 352 506 L 357 522 L 357 532',25,1.4)
            d.root['rear_action_construction']='S05 F69: near hand beside cheek; connected raised forearm and visible far relaxed sleeve.'
        elif 70<=frame<=85:
            # The fingers resting over the opposite upper arm are visibly
            # pale in the source sequence. They are a hand, separate from
            # the red hood and visible only in this crossed S05 action.
            s('S05 crossed near upper sleeve','M 319 553 C 347 557 374 575 397 601 C 409 615 413 632 401 645 C 389 658 368 672 347 678 L 327 628 L 308 580 Z','red',20,0)
            line('S05 crossed near sleeve visible ink','M 319 553 C 347 557 374 575 397 601 C 409 615 413 632 401 645 C 389 658 368 672 347 678 L 327 628',20,6)
            s('S05 crossed sleeve light','M 328 562 C 349 565 373 583 391 606 C 403 622 402 634 393 641 L 351 661 L 337 624 L 319 582 Z','red_lit',21)
            s('S05 crossed far cuff edge','M 326 536 C 339 532 349 535 357 544 L 351 557 L 332 553 Z','red_shade',22,2.5)
            s('S05 fingers over upper arm','M 330 544 C 343 545 357 552 363 561 L 378 579 C 381 584 378 588 374 585 L 361 571 L 371 587 C 372 591 368 592 365 589 L 351 573 L 360 588 C 360 593 356 594 353 590 L 339 575 L 331 570 Z','skin',24,2.5)
            line('S05 resting finger fold','M 340 554 C 347 559 353 567 357 575',25,1.2)
            d.root['rear_action_construction']='S05 F70–85: crossed arms; far fingers resting visibly over the near upper arm, separately drawn from the hood.'
        else:
            s('rear crossed near sleeve','M 319 553 C 343 561 367 581 384 605 C 394 619 397 635 385 645 C 375 653 363 644 348 635 L 326 617 L 306 579 Z','red',20,0)
            # Only the visible outer/inner sleeve contour is inked. The
            # terminal shoulder segment would cross the hood into an X.
            line('rear crossed near sleeve visible outer contour','M 319 553 C 343 561 367 581 384 605 C 394 619 397 635 385 645 C 375 653 363 644 348 635 L 326 617',20,6)
            s('rear crossed sleeve light','M 324 559 C 345 569 364 588 378 608 C 388 623 389 633 383 638 L 356 623 L 335 606 L 316 580 Z','red_lit',21)
            line('rear crossed elbow crease','M 351 618 C 361 620 370 624 376 632',22,1.8)
            d.root['rear_action_construction']='Crossed forearms in front of chest; visible near upper arm and elbow only; hood hangs from nape across upper back.'
    else:
        s('rear left side sleeve','M 201 565 C 176 578 169 608 166 647 L 163 853 C 177 880 204 884 224 866 L 231 644 Z','red',20,6)
        s('rear relaxed hand','M 372 882 L 399 878 L 393 909 L 372 917 L 362 904 Z','skin',21,3)
    d.root['sole_canvas_anchor']=[270,1262]
    if 1<=frame<=11 or 36<=frame<=53:
        # R01 exposed that the source close rear view has a shorter head and
        # waist than S05. Keep the S05 contour and calibrate this view's actual
        # control points separately; never use an object squash as a head turn.
        rows=[(320,330),(553,487.5),(917,781.5),(1267,1085)]
        def yy(v):
            pair=next(((a,b)for a,b in zip(rows,rows[1:])if a[0]<=v<=b[0]),(rows[0],rows[1])if v<320 else(rows[-2],rows[-1]))
            a,b=pair;return a[1]+(v-a[0])*(b[1]-a[1])/(b[0]-a[0])
        for ob in d.layers:
            label=ob.get('shape_label',ob.name)
            is_head=any(n in label for n in ['hair','crown','lower head','visible ear'])
            factor=(1.0 if is_head else 1.2) if 36<=frame<=53 else (1.13 if is_head else .92)
            fn=lambda a,b:(270+(a-270)*factor,yy(b))
            px,py=ob.parent['drawing_pivot']
            for sp in ob.data.splines:
                for pt in sp.bezier_points:
                    for attr in ['co','handle_left','handle_right']:
                        co=getattr(pt,attr).copy();q=fn(co.x/d.unit+px,py-co.y/d.unit)
                        setattr(pt,attr,((q[0]-px)*d.unit,(py-q[1])*d.unit,co.z))
            ob['source_path']=transform_path(ob['source_path'],fn)
        d.root['sole_canvas_anchor']=[270,yy(1262)]
        d.root['rear_view_calibration']='S01/S03 independently calibrated from R01; S03 close-to-wide placement narrows after pullback; S05 retained'
    d.root['head_view']='rear_threequarter'
    box=(15,548,177,495)if small else(-113,344,250,784)
    # Same nominal API box as the inherited S03 camera pullback; actual legs
    # extend out of this medium-shot crop and their true sole remains defined.
    remap_drawing(d,(182,325,191,674),box)
    if small and frame==69:_rear_think_head69(d)
    d.root['authored_layer_count']=len(d.layers);return d

def rear_high_view(scene,depth,frame=423):
    """S15: high rear three-quarter, leaning at the doorway's foreground pier.

    Source silhouette is narrow and foreshortened, with the side ear visible.
    It cannot use the long legs authored outside the opening medium crop.
    Coordinates are the same 540x960 drawing convention as all other views.
    The pier performs actual scene occlusion; no matte is part of this art.
    """
    d=new_drawing(scene,'HERO HIGH REAR',frame,depth);s,line=tools(d)
    s('high rear far trouser','M 95 629 L 138 631 L 151 676 L 160 711 L 144 733 L 121 726 L 110 689 L 91 657 Z','grey',1,3)
    s('high rear near trouser','M 135 633 L 163 638 L 174 680 L 190 712 L 179 732 L 154 731 L 144 702 L 128 669 Z','grey',2,3)
    s('high rear far shoe','M 124 718 L 149 718 L 158 732 C 150 746 129 751 116 742 L 113 730 Z','shoe',3,2.5)
    s('high rear near shoe','M 164 720 L 184 713 L 196 729 C 193 746 177 754 160 750 L 156 740 Z','shoe',3,2.5)
    s('high rear long torso','M 85 540 C 102 535 120 536 137 547 L 151 573 L 164 635 C 152 654 122 662 102 648 L 83 598 L 75 561 Z','red_shade',5,3.5)
    s('high rear shoulder light','M 87 545 C 103 541 120 544 133 552 L 143 575 L 150 634 C 138 647 122 650 108 643 L 90 596 L 80 562 Z','red',6)
    s('high rear left sleeve','M 85 548 C 75 554 70 567 72 584 L 87 625 L 98 625 L 106 612 L 96 578 Z','red_shade',7,3)
    s('high rear right sleeve','M 133 548 C 149 555 160 575 165 598 L 177 633 C 179 643 174 652 166 654 L 157 650 L 143 615 L 133 581 Z','red',9,3)
    s('high rear relaxed fingertips','M 161 649 L 172 645 L 178 656 L 174 665 L 167 664 L 164 657 Z','skin',10,1.5)
    s('high rear short neck','M 99 521 L 130 521 L 137 550 L 111 557 L 100 542 Z','skin',11,2)
    s('high rear angular crown','M 71 472 L 84 452 C 101 447 121 452 133 461 L 142 483 L 139 512 C 128 524 105 528 86 516 L 74 500 Z','hair',15,3)
    s('high rear crown top plane','M 84 454 C 100 451 121 456 131 463 L 138 480 C 120 473 100 472 77 477 Z','hair_lit',16)
    s('high rear crown side plane','M 128 462 L 140 483 L 137 510 C 129 519 120 522 112 522 L 119 489 Z','hair_shade',16)
    s('high rear nape side jaw','M 86 513 C 101 522 122 523 138 512 L 137 532 C 128 542 114 547 101 538 L 91 529 Z','skin',17,2.3)
    s('high rear visible side ear','M 132 512 C 140 508 143 513 141 522 C 139 529 135 533 131 532 L 130 522 Z','skin',18,1.5)
    line('high rear ear fold','M 137 515 C 134 518 134 524 136 526',19,.65)
    s('high rear hood opening','M 90 540 C 103 538 111 544 121 547 L 140 540 L 148 555 C 140 565 126 573 111 568 L 99 561 Z','red_shade',20,2.3)
    s('high rear folded hood','M 90 543 C 101 543 107 550 119 553 L 137 546 L 142 554 C 134 563 123 566 112 563 L 100 556 Z','red',21)
    # Exact R01/source comparison: head aligns, but shoes need to finish near
    # y725 instead of751. Shorten only the exposed lower legs in this high view.
    for ob in d.layers:
        if not any(n in ob.get('shape_label',ob.name) for n in ['trouser','shoe']):continue
        def project(a,b):return a,650+(b-650)*.74 if b>650 else b
        px,py=ob.parent['drawing_pivot']
        for sp in ob.data.splines:
            for pt in sp.bezier_points:
                for attr in ['co','handle_left','handle_right']:
                    co=getattr(pt,attr).copy();q=project(co.x/d.unit+px,py-co.y/d.unit)
                    setattr(pt,attr,((q[0]-px)*d.unit,(py-q[1])*d.unit,co.z))
        ob['source_path']=transform_path(ob['source_path'],project)
    d.root['sole_canvas_anchor']=[174,724.74]
    d.root['ground_contact_kind']='foreshortened near shoe'
    d.root['head_view']='rear_right_high'
    d.root['pose_basis']='Dedicated high-view contours, side ear and foreshortened knees; source F423/F428'
    d.root['authored_layer_count']=len(d.layers)
    return d

def friend_head(d,bbox,expression='talk',layer=35):
    x,y,w,h=bbox;fn=lambda a,b:(x+a*w/160,y+b*h/190);pivot=(x+w/2,y+h)
    def s(n,p,c,l=0,ink=0):return d.shape(n,transform_path(p,fn),c,layer+l,'friend head',pivot,outline=ink*w/160)
    def ln(n,p,l=0,width=2):return d.stroke(n,transform_path(p,fn),layer+l,width*w/160,'friend head',pivot)
    s('friend connected neck','M 44 141 L 130 154 L 128 182 L 98 190 L 49 172 Z','tan',0,4)
    s('friend cheek jaw','M 16 68 C 20 42 41 29 66 29 L 139 37 L 148 73 L 144 103 C 141 114 143 125 148 130 L 152 134 C 154 140 150 143 144 140 L 143 151 C 145 166 139 178 132 183 C 120 187 108 181 96 176 L 58 160 C 39 151 28 144 23 134 L 14 134 L 6 130 L 6 111 L 16 111 Z','tan',1,4)
    s('friend rounded haircut','M 14 90 C 10 68 7 45 15 28 C 28 4 54 3 81 5 C 111 7 138 8 149 25 C 157 39 154 64 150 78 L 140 84 L 135 65 C 114 70 92 66 70 60 C 54 57 48 68 43 78 C 36 87 24 87 14 87 Z','friend_hair',2,5)
    s('friend near cheek soft plane','M 20 81 C 28 74 38 72 45 73 L 44 118 C 45 132 54 145 66 155 L 58 157 C 39 148 29 139 25 129 L 18 128 L 17 113 Z','tan_lit',1.2)
    s('friend far jaw soft plane','M 137 137 L 145 141 L 142 154 C 143 168 138 178 132 181 C 119 184 106 177 95 172 L 101 170 C 116 177 128 177 131 168 Z','tan_shade',1.3)
    s('friend hair warm plane','M 35 15 C 61 7 105 13 126 19 C 98 16 82 22 68 35 L 46 62 L 41 75 C 35 81 26 83 17 82 C 13 55 15 24 35 15 Z','hair',3)
    s('friend talking left brow','M 72 102 C 87 96 104 102 126 109 L 126 116 C 106 112 89 107 72 109 Z','ink',4)
    s('friend far talking brow','M 145 104 L 150 106 L 149 111 L 145 110 Z','ink',4)
    s('friend pinched near eye','M 74 119 C 87 112 109 116 125 123 C 128 128 123 131 116 130 L 114 130 C 114 134 119 137 125 140 C 113 136 99 135 85 138 L 92 133 C 83 134 77 132 77 129 L 72 129 C 71 125 71 122 74 119 Z','ink',5)
    s('friend far closed eye','M 145 120 L 150 122 L 150 128 L 146 127 Z','ink',5)
    ln('friend small nose','M 140 103 C 138 113 137 125 145 132',6,1.1)
    ln('friend nostril','M 144 139 C 148 142 150 140 151 138',6.1,1.1)
    s('friend speaking grin','M 93 147 C 109 144 124 152 141 147 C 145 161 136 172 119 170 C 106 168 96 159 93 153 Z','ink',7)
    s('friend speaking tooth','M 97 150 C 110 150 124 155 139 151 C 138 161 125 166 111 160 L 103 157 L 111 158 C 104 155 100 153 97 150 Z','white',8)
    ln('friend near ear upper fold','M 17 112 L 27 113',6,1.4)
    ln('friend near ear lower fold','M 16 130 L 26 130',6,1.4)
    d.root['friend_head_view']='right_threequarter'
    d.root['friend_gaze_target']='hero'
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
        # F416–427: the near forearm comes forward, so the palm is seen
        # foreshortened at the waist. The old straight hanging forearm was
        # anatomically connected but described a different dialogue gesture.
        s('reverse left open arm','M 16 631 C 10 642 13 654 23 664 L 35 674 C 36 681 39 688 44 694 L 51 697 C 55 698 57 694 55 691 L 51 684 L 58 693 C 62 697 66 696 67 692 L 64 684 L 70 689 C 74 692 78 689 76 685 L 63 674 L 57 659 C 54 655 50 657 50 661 L 50 669 L 43 664 L 37 650 C 34 639 25 629 16 631 Z','tan',9,4)
        line('reverse left open arm palm fold','M 37 672 C 42 669 47 672 51 677 L 57 683',10,1.4)
        d.root['reverse_near_gesture']='F416–427 separately drawn foreshortened forearm and waist-level open palm; original sleeve and observed visibility timing retained.'
        s('reverse right short sleeve','M 145 558 C 163 566 179 594 187 614 C 188 628 176 639 163 638 L 137 605 Z','green',7,6)
        s('reverse right open arm','M 170 615 C 187 620 207 620 222 613 L 247 594 L 253 603 L 238 619 L 255 617 L 265 623 L 263 632 L 249 634 L 260 639 L 257 647 L 244 644 L 248 653 L 241 658 L 226 647 L 218 638 C 201 644 183 646 168 638 Z','tan',9,4)
        d.root['sole_canvas_anchor']=[125,1000]
        remap_drawing(d,(0,391,270,609),(239,397,130,281))
    if not reverse:
        d.root['sole_canvas_anchor']=[155,1030]
        d.root['ground_contact_kind']='offscreen standing sole'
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
    collar(d,(363,524,120,66),15);head(d,'threequarter',(345,407 if remote else 403,143,160 if remote else 155),'calm')
    d.root['sole_canvas_anchor']=[445,1030]
    d.root['ground_contact_kind']='standing sole beyond medium crop'
    if remote:
        s('remote far shoe','M 337 969 L 381 971 L 383 1011 C 369 1028 340 1028 326 1017 Z','shoe',10,4)
        s('remote near shoe','M 418 1007 L 474 1004 L 481 1033 C 465 1044 436 1043 418 1035 Z','shoe',10,4)
        d.root['sole_canvas_anchor']=[446,1043]
        # Larger three-quarter body for433–445, then a dedicated continuous
        # sleeve/palm/remote pose. It is not a scaled old front puppet.
        remap_drawing(d,(331,407,186,613),(306,298,238,925))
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

def hero_wide_remote(scene,depth,frame=461):
    """S17 source holds the remote by his ribs; S16's reach has finished.

    Reuse the accepted cloth/leg art and turned face, but draw the bent elbow,
    palm and black remote for this view before staging the full body. A box
    around S16's extended arm would incorrectly push the head off-frame.
    """
    d=hero_lean_remote(scene,depth,frame,False);s,line=tools(d)
    for ob in list(d.layers):
        if any(n in ob.name for n in ['lean far sleeve','lean far fingers']):
            d.layers.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
    s('wide remote bent sleeve','M 364 548 C 347 550 335 567 330 587 L 324 618 L 311 613 L 303 629 L 325 646 C 336 653 346 645 351 632 L 372 588 Z','red_shade',12,4)
    s('wide remote sleeve light','M 357 558 C 346 566 340 580 337 596 L 330 627 L 316 621 L 313 628 L 329 638 C 337 642 341 634 344 623 L 363 582 Z','red',13)
    s('wide remote cupped palm','M 306 608 C 300 607 296 612 295 620 L 297 632 L 305 639 L 316 635 L 324 624 L 320 614 L 314 617 L 314 607 L 309 601 L 305 604 Z','skin',15,2.5)
    s('wide remote black body','M 299 591 L 312 587 L 322 617 L 310 623 Z','ink',16,1)
    s('wide remote top plane','M 302 593 L 311 591 L 318 612 L 309 616 Z','grey',17)
    s('wide remote red button','M 304 594 C 306 591 311 592 312 595 C 313 599 309 601 306 600 C 303 599 302 596 304 594 Z','red',18,.7)
    s('wide remote thumb','M 313 606 C 318 604 321 607 321 613 L 318 622 L 312 624 L 308 618 Z','skin',19,1.2)
    s('wide remote far shoe','M 337 969 L 381 971 L 383 1011 C 369 1028 340 1028 326 1017 Z','shoe',10,4)
    s('wide remote near shoe','M 418 1007 L 474 1004 L 481 1033 C 465 1044 436 1043 418 1035 Z','shoe',10,4)
    d.root['sole_canvas_anchor']=[446,1043]
    omit_joint_closing_ink(d,['wide remote bent sleeve'])
    remap_drawing(d,(331,407,186,636),(500,365,63,210))
    d.root['ground_contact_kind']='wide reveal standing sole'
    d.root['pose_basis']='S17 hand returned to ribs, full body at source right crop; no S16 extended-arm remap'
    d.root['authored_layer_count']=len(d.layers)
    return d

def worker_pose(scene,depth,pose='sweep',frame=270,bbox=None):
    """Small full-body action drawings with designed knees, elbows and grips.

    The canonical work canvas is200×380. Placement is deliberately separate
    from these contour designs, so room-camera changes do not redesign limbs.
    """
    from poses_ab import SUPPORTED,authored_pose
    if pose in SUPPORTED:return authored_pose(scene,depth,pose,frame)
    defaults={'sweep':(361,451,77,170),'frontsweep':(280,448,116,270),
              'lowsweep':(430,444,104,234),'jumpready':(70,445,72,165),'jump':(225,381,75,89),
              'land':(244,477,70,125),'pushback':(432,507,57,130),'wallpush':(18,459,47,105),
              'pushstand':(-27,437,179,234),'push':(326,495,44,72),'hang':(204,373,37,67),'repair':(269,467,27,51),'beam':(168,255,60,112),'beamcrouch':(202,211,45,74),'repairkneel':(220,487,28,55),'run':(175,467,25,61)}
    for extra in ['backsweeplow','rearraise','kneelwork','sidepush','sidework','sideworkright','frontkneel','wallleft','wallright','sidelean','landlow','runright','slip','fallflat']:
        defaults[extra]=(200,440,60,130)
    box=bbox or defaults[pose];x,y,w,h=box;fn=lambda a,b:(x+a*w/200,y+b*h/380)
    d=new_drawing(scene,'HERO WORK '+pose.upper()+' '+str(frame),frame,depth)
    def s(n,p,c,l,ink=0,group='work body'):
        if pose=='kneelwork' and group=='work legs':
            p=transform_path(p,lambda a,b:(a,230+(b-230)*1.35 if b>230 else b))
        if pose=='kneelwork' and ('back crown' in n or 'kneeling nape' in n):
            p=transform_path(p,lambda a,b:(105+(a-105)*1.25,b))
        if pose=='land' and n.startswith(('landing left','landing retained')):
            p=transform_path(p,lambda a,b:(a,b-75*(1-max(0,min(1,(b-30)/75)))))
        return d.shape(n,transform_path(p,fn),c,l,group,fn(100,220),outline=ink*math.sqrt(w*h/(200*380)))
    def line(n,p,l,ink=2,group='work body'):return d.stroke(n,transform_path(p,fn),l,ink*math.sqrt(w*h/(200*380)),group,fn(100,220))
    if pose in {'sweep','frontsweep','jumpready','run','land','landlow','pushback','wallpush','backsweeplow','wallleft','wallright'}:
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
            p=fn(66,1);head(d,'threequarter',(p[0],p[1],h*.175,h*.27),'calm')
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
        elif pose in {'land','landlow','pushback','wallpush'}:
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
            if pose in {'land','landlow'}:
                s('landing left raised reach','M 71 106 C 57 92 43 78 28 60 L 2 25 L 15 11 L 48 45 L 84 76 L 97 104 Z','red',11,4,'work arms')
                s('landing left contact fingers','M 2 25 L -5 13 C -5 5 3 0 8 6 L 18 16 L 14 28 Z','skin',14,2.4,'work arms')
                s('landing hanging far sleeve','M 138 106 C 151 118 154 144 154 162 L 158 227 L 144 236 L 132 216 L 130 149 Z','red',11,4,'work arms')
                s('landing lower hand','M 145 229 L 157 226 L 160 247 L 154 255 L 146 249 Z','skin',14,2,'work arms')
                s('landing retained broom handle','M 3 14 L -45 -167 L -40 -169 L 8 13 Z','shoe_shade',12,.8)
                s('landing retained broom brush','M -66 -184 L -35 -194 L -25 -171 L -57 -160 Z','hair_lit',13,1)
                s('landing retained broom bristles','M -63 -180 L -34 -190 L -29 -176 L -57 -166 Z','grey_lit',14,.7)
                d.root['grip_canvas_anchors']=[*fn(5,-60 if pose=='land' else 15)]
            else:
                s('back push left straight sleeve','M 66 107 C 55 115 45 136 45 157 L 17 146 L 8 165 L 47 181 C 63 179 73 166 78 148 Z','red',11,4,'work arms')
                s('back push left contact hand','M 9 146 L -4 139 L -10 147 L -6 160 L 9 166 L 18 156 Z','skin',14,2,'work arms')
                s('back push right straight sleeve','M 137 105 C 152 108 162 126 164 146 L 187 144 L 191 165 L 160 177 C 146 173 136 159 130 144 Z','red',11,4,'work arms')
                s('back push right contact hand','M 186 144 L 198 138 L 204 148 L 200 162 L 188 166 Z','skin',14,2,'work arms')
                d.root['grip_canvas_anchors']=[*fn(0,152),*fn(199,151)]
        if pose in {'backsweeplow','wallleft','wallright'}:
            for ob in list(d.layers):
                if any(n in ob.name for n in ['work raised continuous','work raised gripping','run lower pumping','run lower fist']):
                    d.layers.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
            if pose=='backsweeplow':
                s('back low near sleeve','M 135 109 C 154 118 166 138 165 161 L 150 196 L 130 191 L 140 159 L 120 132 Z','red',10,4,'work arms')
                s('back low near grip','M 132 188 L 149 193 L 151 206 L 140 213 L 128 204 Z','skin',14,2,'work arms')
                s('back low far sleeve','M 64 108 C 48 117 45 140 50 159 L 72 185 L 88 174 L 75 147 L 84 119 Z','red_shade',11,4,'work arms')
                s('back low far grip','M 72 178 L 86 173 L 96 184 L 91 195 L 80 195 Z','skin',14,2,'work arms')
                s('back low broom shaft','M 84 186 L 270 332 L 266 337 L 80 191 Z','shoe_shade',13,.8)
                s('back low broom brush','M 251 316 L 280 341 L 269 355 L 241 330 Z','grey_lit',14,.8)
                d.root['grip_canvas_anchors']=[*fn(85,186),*fn(140,200)]
            else:
                s('wall far forward sleeve','M 132 109 C 119 113 103 123 88 133 L 43 116 L 34 133 L 83 156 C 101 159 125 144 145 130 Z','red_shade',10,4,'work arms')
                s('wall far flat palm','M 35 114 L 24 107 L 17 113 L 21 131 L 35 137 L 45 125 Z','skin',14,2,'work arms')
                s('wall near forward sleeve','M 65 107 C 49 115 44 136 46 153 L 18 147 L 10 164 L 48 177 C 65 178 79 156 82 133 Z','red',11,4,'work arms')
                s('wall near flat palm','M 11 146 L 2 139 L -5 144 L -3 159 L 9 168 L 18 156 Z','skin',14,2,'work arms')
                s('wall side visible ear','M 67 54 C 60 50 57 57 60 65 L 69 73 L 73 63 Z','skin',15,1.5)
                d.root['grip_canvas_anchors']=[*fn(28,122),*fn(7,154)]
    elif pose=='lowsweep':
        # Source281–283 is a separate bent, downward sweep drawing. This
        # deliberate pose is not the upright263 contour with a rotated stick.
        s('low sweep far bent trouser','M 79 222 C 69 244 47 268 38 290 L 32 329 L 69 345 L 86 307 L 106 283 L 121 236 Z','grey',1,5,'work legs')
        s('low sweep near bent trouser','M 108 227 L 143 222 L 148 267 L 137 294 L 163 353 C 155 364 139 371 126 361 L 99 306 L 94 282 Z','grey',2,5,'work legs')
        s('low sweep far shoe','M 30 324 C 43 336 59 340 73 337 L 80 351 C 63 364 36 359 19 347 L 20 334 Z','shoe',3,3,'work legs')
        s('low sweep near shoe','M 126 353 C 137 364 153 362 165 354 L 174 371 C 160 385 136 383 120 371 Z','shoe',3,3,'work legs')
        s('low sweep connected neck','M 62 87 L 99 76 L 108 99 L 91 114 L 69 110 L 55 97 Z','skin',4,3)
        s('low sweep bent continuous torso','M 45 98 C 66 87 94 84 114 94 C 135 113 142 145 144 176 L 146 228 C 129 242 102 248 82 237 L 62 165 L 37 124 Z','red_shade',5,5)
        s('low sweep chest light','M 48 102 C 66 93 82 93 94 100 C 105 124 110 165 108 198 L 111 239 L 84 236 L 66 164 L 42 124 Z','red',6)
        s('low sweep curved hood','M 49 96 C 69 103 84 100 105 86 L 123 96 L 119 115 C 103 128 80 134 61 119 Z','red',8,3)
        # Source F281 looks down at the broom. Crown, tilted facial axis,
        # foreshortened chin and neck are a new drawing, not a rotated head.
        s('low sweep down-view near ear','M 99 50 C 108 44 114 52 110 63 L 104 73 L 99 68 Z','skin',16,2.3,'head')
        s('low sweep down-view face','M 23 40 C 36 35 56 32 77 33 L 99 42 L 107 58 C 106 75 94 86 79 93 L 60 103 C 51 105 43 99 38 91 L 28 72 L 20 53 Z','skin',17,3.5,'head')
        s('low sweep down-view face plane','M 25 43 L 47 43 L 58 47 L 53 75 L 62 97 L 55 101 C 45 95 39 90 36 79 L 27 58 Z','skin_lit',18,0,'head')
        s('low sweep down-view jaw plane','M 97 71 L 85 79 L 75 95 L 63 101 L 70 95 C 84 85 92 78 97 71 Z','skin_shade',19,0,'head')
        s('low sweep lowered crown','M 10 29 L 18 12 L 61 0 L 91 5 L 111 26 L 108 52 L 97 60 L 89 51 L 89 37 L 72 42 L 58 45 L 46 41 L 25 47 L 17 43 Z','hair',20,3.8,'head')
        s('low sweep crown side plane','M 91 5 L 111 26 L 108 52 L 97 60 L 89 51 L 89 37 Z','hair_shade',21,0,'head')
        s('low sweep far working brow','M 30 56 L 40 54 L 45 56 L 45 59 L 32 59 Z','ink',23,0,'head')
        s('low sweep near working brow','M 52 54 L 82 48 L 91 52 L 79 53 L 55 58 Z','ink',23,0,'head')
        s('low sweep far downward eye','M 31 62 L 43 60 L 46 64 L 45 71 L 36 72 L 33 68 Z','ink',24,0,'head')
        s('low sweep near downward eye','M 55 61 L 82 56 L 89 60 L 84 67 L 62 69 L 57 66 Z','ink',24,0,'head')
        line('low sweep working nose bridge','M 45 59 L 42 70 L 44 77',25,1.4,'head')
        line('low sweep nose underside','M 44 78 C 49 79 53 78 57 76',25,1.3,'head')
        line('low sweep closed working mouth','M 49 85 C 58 89 69 86 78 80',25,1.6,'head')
        line('low sweep lower lip','M 58 93 L 66 92',25,.6,'head')
        d.root['head_view']='left3_down_work'
        d.root['head_view_method']='Independently drawn pitched crown, eye line, jaw, neck and hood; no head group rotation.'
        d.root['gaze_target']='broom shaft between working hands; authored downward eyes'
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
        s('push connected neck','M 89 104 L 130 104 L 133 132 L 111 140 L 91 127 Z','skin',3.5,3)
        p=fn(38,5);head(d,'threequarter',(p[0],p[1],h*.24,h*.34),'calm',view='left3_high')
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
    elif pose in {'repair','beam','rearraise'}:
        s('repair left trouser','M 66 220 L 102 226 L 95 357 L 58 358 Z','grey',1,4,'work legs')
        s('repair right trouser','M 102 226 L 140 218 L 145 355 L 108 360 Z','grey',2,4,'work legs')
        s('repair left shoe','M 58 351 L 95 352 L 96 372 C 81 380 62 378 51 371 Z','shoe',3,3,'work legs')
        s('repair right shoe','M 108 352 L 145 348 L 153 369 C 140 380 120 379 108 372 Z','shoe',3,3,'work legs')
        s('repair torso','M 65 94 C 84 84 118 85 139 93 L 149 130 L 141 229 C 116 241 87 240 62 229 L 57 133 Z','red',5,4)
        s('repair rear neck','M 78 68 L 123 68 L 125 100 L 78 104 Z','skin',6,2.5)
        s('repair rear crown','M 62 39 L 76 7 L 120 3 L 141 32 L 134 73 C 112 86 84 84 66 69 Z','hair',8,4)
        s('repair rear nape','M 68 68 C 87 78 112 79 133 71 L 129 92 C 110 99 87 97 74 90 Z','skin',9,2.5)
        if pose=='beam':
            s('beam left relaxed sleeve','M 65 105 C 47 113 42 135 44 159 L 47 221 L 66 223 L 74 149 L 84 121 Z','red_shade',10,4,'work arms')
            s('beam left relaxed fingers','M 48 217 L 64 217 L 65 237 L 57 248 L 48 242 Z','skin',12,2,'work arms')
            s('beam right relaxed sleeve','M 135 106 C 151 114 156 137 153 161 L 151 220 L 132 223 L 127 148 L 116 121 Z','red',10,4,'work arms')
            s('beam right relaxed fingers','M 133 217 L 150 217 L 150 237 L 143 247 L 134 241 Z','skin',12,2,'work arms')
        elif pose=='rearraise':
            s('rear raised left sleeve','M 65 107 L 38 135 L 20 93 L 2 102 C 7 129 20 158 33 166 C 49 170 69 146 83 129 Z','red_shade',10,4,'work arms')
            s('rear raised left palm','M 4 105 L -1 93 L 5 85 L 17 89 L 23 102 Z','skin',12,2,'work arms')
            s('rear raised right sleeve','M 136 105 L 164 133 L 181 93 L 199 102 C 194 129 183 156 169 164 C 154 168 137 146 121 128 Z','red',10,4,'work arms')
            s('rear raised right palm','M 181 102 L 182 88 L 193 85 L 201 94 L 197 107 Z','skin',12,2,'work arms')
        else:
            s('repair left raised sleeve','M 66 109 L 36 93 L 32 52 L 52 48 L 59 80 L 80 92 Z','red_shade',10,4,'work arms')
            s('repair left contact palm','M 32 54 L 27 43 L 30 31 L 42 29 L 51 37 L 53 51 Z','skin',12,2,'work arms')
            s('repair right raised sleeve','M 134 107 L 164 91 L 166 55 L 145 48 L 143 78 L 123 91 Z','red',10,4,'work arms')
            s('repair right contact palm','M 145 51 L 143 40 L 150 29 L 162 30 L 170 43 L 166 56 Z','skin',12,2,'work arms')
        s('repair rear hood','M 69 91 C 88 87 115 88 134 92 L 140 108 C 119 120 88 120 66 108 Z','red',15,3)
        d.root['sole_canvas_anchor']=fn(103,378)
        d.root['grip_canvas_anchors']=[] if pose=='beam' else([*fn(11,95),*fn(191,95)] if pose=='rearraise' else [*fn(40,36),*fn(158,36)])
    elif pose in {'beamcrouch','repairkneel','kneelwork','frontkneel'}:
        # Separate folded silhouette: hips, knees and shoes remain one
        # continuous shape. The same authored pose is staged on a roof beam
        # at F338 and on the rear floor at F346–348; it is not a scaled stand.
        s('repair kneeling far thigh','M 84 215 L 117 223 L 108 275 L 69 307 L 39 309 L 29 294 L 57 276 L 76 251 Z','grey',1,4,'work legs')
        s('repair kneeling near thigh','M 113 217 L 147 212 L 160 250 L 157 284 L 126 311 L 95 300 L 102 275 L 124 259 Z','grey',2,4,'work legs')
        s('repair kneeling far folded shoe','M 33 295 C 48 309 65 310 79 303 L 85 317 C 66 329 44 324 28 314 Z','shoe',3,3,'work legs')
        s('repair kneeling near folded shoe','M 128 300 L 153 283 L 165 294 L 159 309 L 143 319 L 128 315 Z','shoe',3,3,'work legs')
        s('repair kneeling tilted torso','M 74 89 C 90 77 114 77 132 88 L 147 132 L 150 216 C 131 238 103 244 80 231 L 68 173 L 59 118 Z','red',5,4)
        s('repair kneeling torso shade','M 125 91 L 138 100 L 148 134 L 150 215 C 136 229 127 232 115 235 L 115 157 Z','red_shade',6)
        s('repair kneeling short neck','M 89 61 L 126 61 L 127 93 L 91 104 L 82 85 Z','skin',7,2)
        if pose=='beamcrouch':
            hp=fn(81,3);head(d,'profile',(hp[0],hp[1],w*.35,h*.23),'original')
        elif pose=='frontkneel':
            hp=fn(57,0);head(d,'threequarter',(hp[0],hp[1],h*.22,h*.28),'calm',view='left3_high')
        else:
            s('repair kneeling back crown','M 71 29 L 85 3 L 120 2 L 139 26 L 135 65 C 116 78 91 77 76 65 Z','hair',8,3)
            s('repair kneeling nape','M 77 62 C 94 69 117 70 135 63 L 129 84 C 112 91 91 87 81 80 Z','skin',9,2)
        s('repair kneeling far sleeve','M 76 108 C 55 119 52 141 57 164 L 67 210 L 86 206 L 80 158 L 94 123 Z','red_shade',10,4,'work arms')
        s('repair kneeling far grip','M 68 207 L 84 205 L 90 220 L 84 230 L 74 228 Z','skin',13,2,'work arms')
        s('repair kneeling near sleeve','M 130 108 C 148 117 157 137 159 160 L 160 213 L 141 218 L 137 164 L 116 128 Z','red',11,4,'work arms')
        s('repair kneeling near grip','M 143 213 L 158 211 L 164 227 L 156 236 L 145 231 Z','skin',13,2,'work arms')
        s('repair kneeling hood','M 77 88 C 92 81 115 83 132 89 L 140 104 C 122 117 99 119 81 109 Z','red',14,3)
        d.root['sole_canvas_anchor']=fn(97,355.55 if pose=='kneelwork' else 323)
        d.root['grip_canvas_anchors']=[*fn(81,223),*fn(152,226)]
        d.root['ground_contact_kind']='folded knees and shoes'
    elif pose in {'sidepush','sidework','sideworkright','sidelean'}:
        s('profile work far trouser','M 94 220 L 119 225 L 117 290 L 102 359 L 81 357 L 88 288 Z','grey',1,4,'work legs')
        s('profile work near trouser','M 117 226 L 145 220 L 151 284 L 154 359 L 128 364 L 119 294 L 108 266 Z','grey',2,4,'work legs')
        s('profile work far shoe','M 83 350 L 105 354 L 105 372 C 92 382 70 379 64 371 L 68 360 Z','shoe',3,3,'work legs')
        s('profile work near shoe','M 129 354 L 153 352 L 162 370 C 151 382 128 384 116 375 L 117 365 Z','shoe',3,3,'work legs')
        s('profile work connected neck','M 96 66 L 123 65 L 129 108 L 100 113 L 89 89 Z','skin',4,2.5)
        s('profile work turned torso','M 96 98 C 109 90 131 93 140 104 L 150 145 L 148 224 C 133 239 111 241 92 229 L 82 171 L 82 121 Z','red_shade',5,4)
        s('profile work torso light','M 99 101 C 111 97 122 101 128 112 L 133 224 C 122 233 107 233 97 226 L 88 171 L 88 121 Z','red',6)
        hp=fn(136,0);head(d,'profile',(hp[0],hp[1],-w*.35,h*.23),'original')
        s('profile work turned hood','M 93 92 L 120 93 L 141 101 L 145 119 C 129 130 109 127 93 116 L 85 106 Z','red',8,3)
        if pose in {'sidework','sideworkright'}:
            s('profile work raised far sleeve','M 99 109 C 89 115 74 122 61 117 L 47 87 L 30 96 L 48 140 C 63 147 85 137 105 130 Z','red_shade',9,4,'work arms')
            s('profile work high grasp','M 32 97 L 23 91 L 23 80 L 34 76 L 46 86 L 49 96 Z','skin',14,2,'work arms')
            grips=(35,88,43,165)
        else:
            s('profile push far sleeve','M 96 108 C 82 118 65 131 50 133 L 15 130 L 12 149 L 52 153 C 71 148 89 138 105 129 Z','red_shade',9,4,'work arms')
            s('profile push far palm','M 15 130 L 2 127 L -6 133 L -4 145 L 12 152 L 20 141 Z','skin',14,2,'work arms')
            grips=(7,139,43,165)
        if pose=='sidelean':
            s('profile lean hanging near sleeve','M 138 107 C 151 116 159 136 159 160 L 161 217 L 145 222 L 138 166 L 125 130 Z','red',10,4,'work arms')
            s('profile lean relaxed near palm','M 145 216 L 160 214 L 165 231 L 158 240 L 148 234 Z','skin',14,2,'work arms')
            grips=(7,139)
        else:
            s('profile work bent near sleeve','M 135 109 C 145 121 146 143 139 162 C 120 174 91 180 65 178 L 37 176 L 35 158 L 67 157 L 115 147 L 118 123 Z','red',10,4,'work arms')
            s('profile work near holding palm','M 36 157 L 24 154 L 16 162 L 22 173 L 36 180 L 45 170 Z','skin',14,2,'work arms')
        d.root['grip_canvas_anchors']=[v for i in range(0,len(grips),2) for v in fn(grips[i],grips[i+1])]
        d.root['sole_canvas_anchor']=fn(113,380)
    elif pose in {'runright','slip'}:
        # Source359–360 is a right-facing stride,361–362 a separate back-leaning
        # slip drawing. A rear-view idle walk cannot represent either action.
        if pose=='runright':
            s('stride far bent leg','M 91 220 L 121 238 L 85 288 L 39 302 L 34 347 L 10 346 L 7 297 C 10 277 35 270 59 264 Z','grey',1,4,'work legs')
            s('stride near planted leg','M 119 226 L 149 236 L 164 296 L 176 355 L 149 362 L 126 307 L 94 284 Z','grey',2,4,'work legs')
            s('stride far shoe','M 7 337 L 34 343 L 36 358 L 16 364 L 0 354 Z','shoe',3,3,'work legs')
            s('stride near shoe','M 148 350 L 176 347 L 194 361 L 190 376 L 147 378 Z','shoe',3,3,'work legs')
            s('stride leaning torso','M 82 105 L 128 104 L 139 142 L 132 217 L 152 238 L 108 257 L 82 220 L 68 158 Z','red_shade',5,4)
            s('stride torso light','M 88 112 L 120 110 L 127 146 L 119 213 L 138 239 L 111 250 L 90 217 L 77 156 Z','red',6)
            s('stride trailing arm','M 86 115 C 72 108 49 106 31 108 L 9 111 L 8 132 L 42 128 L 81 139 Z','red',8,4,'work arms')
            s('stride trailing palm','M 10 111 L -2 110 L -9 118 L -3 131 L 10 130 Z','skin',12,2,'work arms')
            s('stride leading bent arm','M 125 123 L 142 158 L 161 141 L 178 158 L 150 184 C 141 189 132 184 126 175 L 109 143 Z','red',9,4,'work arms')
            s('stride leading fist','M 160 142 L 157 132 L 164 125 L 178 133 L 183 145 L 176 158 Z','skin',13,2,'work arms')
            hp=fn(107,18);head(d,'profile',(hp[0],hp[1],w*.40,h*.28),'original')
            d.root['sole_canvas_anchor']=fn(169,378)
        else:
            s('slip far raised leg','M 115 220 L 142 224 L 179 270 L 196 307 L 176 323 L 145 282 L 111 258 Z','grey',1,4,'work legs')
            s('slip near bent leg','M 104 220 L 128 242 L 105 292 L 91 314 L 120 349 L 103 373 L 69 345 C 56 332 61 316 72 302 L 88 266 Z','grey',2,4,'work legs')
            s('slip raised shoe','M 177 310 L 196 300 L 210 315 L 204 328 L 183 339 L 172 329 Z','shoe',3,3,'work legs')
            s('slip lower shoe','M 99 348 L 121 348 L 133 364 L 122 379 L 101 382 L 88 370 Z','shoe',3,3,'work legs')
            s('slip backward torso','M 42 109 L 89 98 L 108 146 L 143 218 L 120 246 L 90 225 L 66 174 Z','red_shade',5,4)
            s('slip chest plane','M 49 115 L 81 106 L 98 150 L 130 218 L 117 233 L 97 217 L 73 171 Z','red',6)
            s('slip far lower arm','M 51 125 L 34 158 L 45 186 L 61 178 L 53 159 L 68 140 Z','red_shade',8,4,'work arms')
            s('slip far palm','M 43 177 L 35 184 L 40 199 L 52 201 L 61 188 L 58 178 Z','skin',12,2,'work arms')
            s('slip near forward arm','M 83 118 L 105 149 L 143 146 L 146 165 L 100 172 C 89 172 82 162 77 149 L 65 127 Z','red',9,4,'work arms')
            s('slip near open palm','M 141 146 L 153 140 L 165 143 L 164 154 L 153 166 L 144 165 Z','skin',12,2,'work arms')
            hp=fn(31,14);head(d,'profile',(hp[0],hp[1],w*.40,h*.27),'original')
            d.root['sole_canvas_anchor']=fn(112,382)
        d.root['grip_canvas_anchors']=[]
    elif pose=='fallflat':
        # Exact363 horizontal fall before364–365 white flash. Keep the contour
        # in native geometry; the finish pipeline supplies the observed flash.
        s('fallen far leg','M 197 48 L 259 42 L 347 24 L 355 45 L 275 66 L 214 77 Z','grey',1,3,'work legs')
        s('fallen near straight leg','M 194 66 L 266 62 L 356 58 L 359 81 L 268 91 L 196 89 Z','grey',2,3,'work legs')
        s('fallen far shoe','M 342 25 L 350 9 L 365 9 L 370 42 L 357 49 L 346 44 Z','shoe',3,2,'work legs')
        s('fallen near shoe','M 353 57 L 362 34 L 377 35 L 379 83 L 357 87 Z','shoe',3,2,'work legs')
        s('fallen red torso','M 62 45 C 85 34 120 35 150 43 L 203 48 L 207 86 L 146 91 L 93 83 L 64 78 Z','red',5,3)
        s('fallen lower sleeve','M 84 66 L 120 77 L 128 100 L 111 109 L 100 89 L 75 86 Z','red_shade',8,3,'work arms')
        s('fallen lower palm','M 111 103 L 121 98 L 135 106 L 130 117 L 118 118 Z','skin',12,1.5,'work arms')
        s('fallen side neck','M 53 49 L 72 47 L 76 73 L 55 79 Z','skin',6,2)
        s('fallen lowered face','M 28 42 L 52 42 L 61 55 L 67 69 L 59 80 L 45 87 L 26 76 Z','skin',10,2)
        s('fallen side hair','M 12 31 L 28 23 L 49 28 L 56 44 L 44 54 L 42 69 L 30 76 L 14 67 Z','hair',11,2)
        line('fallen downcast eye','M 47 65 L 53 66',12,1.4)
        d.root['sole_canvas_anchor']=fn(130,118);d.root['ground_contact_kind']='fallen forearm/floor contact';d.root['grip_canvas_anchors']=[]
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
        d.root['support_canvas_anchor']=fn(109,4);d.root['support_contact_kind']='raised hand on roof beam'
    omit_joint_closing_ink(d,['work raised continuous sleeve','work lowered gripping sleeve','run lower pumping sleeve','jump reaching continuous sleeve','jump far reaching sleeve','push near continuous sleeve','push far continuous sleeve','hang overhead sleeve','hang side bent sleeve','front broom upright sleeve','front broom across chest sleeve','landing left raised reach','landing hanging far sleeve','back push left straight sleeve','back push right straight sleeve','car push long near sleeve','car push long far sleeve','low sweep far upper sleeve','low sweep near continuous sleeve','ready raised continuous sleeve','ready hanging left sleeve'])
    if pose in {'wallright','sideworkright'}:remap_drawing(d,box,(x+w,y,-w,h))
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
