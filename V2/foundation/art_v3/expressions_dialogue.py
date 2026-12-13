"""Observed dialogue drawings and native timing for the active single V2.

Scope: S08 mouth162–184, S14 friend367–413, S15 friend414–432,
S16 remote thumb440–445, S19 frontal standing friend506–531.
The source is observed only; no reference raster is loaded by this module.
All controls persist as ordinary native curve/shape/visibility actions.
"""
import math
import bpy
from mathutils import Vector
from motion import constant_visibility,curve_family,transform_path
from expressions import keyed_curve_shape
from hands import palm_up

PERFECT_MOUTHS=[(155,164,'teeth'),(165,166,'closed'),(167,170,'teeth'),
 (171,173,'pinched'),(174,176,'oval'),(177,178,'teeth'),(179,184,'teeth')]
FRIEND_MOUTHS=[(367,368,'closed'),(369,370,'small'),(371,374,'open'),
 (375,378,'small'),(379,382,'teeth'),(383,384,'open'),(385,386,'teeth'),
 (387,388,'pursed'),(389,390,'teeth'),(391,394,'open'),(395,398,'teeth'),
 (399,402,'pursed'),(403,406,'open'),(407,408,'pursed'),(409,410,'small'),
 (411,412,'teeth')]
REVERSE_MOUTHS=[(414,415,'teeth'),(416,417,'pursed'),(418,421,'open'),(422,427,'teeth')]

def _show(objects,intervals):
    keys={0:False,600:False}
    for a,b in intervals:keys[a]=True;keys[b+1]=False
    constant_visibility(objects,sorted(keys.items()))

def _names(d,names):
    return [ob for ob in d.layers if any(n in ob.name for n in names)]

def _draw_tools(d,fn,group,pivot,width_scale=1):
    def sh(n,p,c,l,ink=0):return d.shape(n,transform_path(p,fn),c,l,group,pivot,outline=ink*width_scale)
    def ln(n,p,l,ink=1.6):return d.stroke(n,transform_path(p,fn),l,ink*width_scale,group,pivot)
    return sh,ln

def _map_curves(d,objects,fn):
    for ob in objects:
        p=ob.parent['drawing_pivot']
        for sp in ob.data.splines:
            for pt in sp.bezier_points:
                for attr in ['co','handle_left','handle_right']:
                    co=getattr(pt,attr).copy();q=fn(co.x/d.unit+p[0],p[1]-co.y/d.unit)
                    setattr(pt,attr,((q[0]-p[0])*d.unit,(p[1]-q[1])*d.unit,co.z))
        ob['source_path']=transform_path(ob['source_path'],fn)

def _open_sleeve_ink(d,stem,label,intervals):
    # Blender truncates object names at63 bytes. Capture the newly authored
    # stroke objects directly instead of resolving a long descriptive name.
    prefix=(d.name+' '+stem)[:60]
    ob=next((o for o in d.layers if o.get('shape_role')=='ink stroke' and o.name.startswith(prefix)),None)
    if ob is None:return
    path=ob['source_path'].rstrip().removesuffix('Z').rstrip()
    width=ob.data.bevel_depth*2/d.unit;layer=float(ob['drawing_layer']);group=ob.parent
    groupname=next(n for n,g in d.groups.items()if g==group);pivot=tuple(group['drawing_pivot'])
    d.layers.remove(ob);bpy.data.objects.remove(ob,do_unlink=True);before=len(d.layers)
    d.stroke(label,path,layer,width,groupname,pivot);_show(d.layers[before:],intervals)

def _mouths(d,bbox,rows,prefix='dialogue',group='friend head',kind='friend'):
    x,y,w,h=bbox;den=(200,280)if kind=='hero'else(160,190)
    # Front speech follows the face centre (100), not the old asymmetric
    # 3/4 mouth centre (107).  Each contour is designed for this front view;
    # modest local mouth closure is articulation, not a head/view transform.
    fn=(lambda a,b:(x+(100+(a-107)*.94)*w/den[0],y+(224+(b-224)*.78)*h/den[1])) if kind=='hero' else (lambda a,b:(x+(a+7)*w/den[0],y+(b+3)*h/den[1]))
    pivot=(x+w/2,y+h)
    sh,ln=_draw_tools(d,fn,group,pivot,abs(w)/den[0])
    variants={}
    states=sorted({k for a,b,k in rows})
    if kind=='hero':
        _show(_names(d,['warm open grin','grin white teeth']),[(a,b)for a,b,k in rows if k=='teeth'])
        states.remove('teeth')
    else:_show(_names(d,['friend speaking grin','friend speaking tooth']),[])
    for state in states:
        before=len(d.layers);nm=prefix+' '+state
        if kind=='hero':
            if state=='closed':
                ln(nm+' mouth','M 64 218 C 85 226 115 226 142 217',45,2.8)
                ln(nm+' lower lip','M 92 238 C 102 241 115 241 124 237',46,1.2)
            elif state=='pinched':
                sh(nm+' opening','M 64 218 C 86 219 100 223 111 221 C 123 219 136 216 145 220 C 145 227 137 231 124 232 L 112 230 L 101 233 C 82 234 68 229 64 218 Z','ink',45)
                sh(nm+' tooth','M 69 222 C 86 224 102 226 112 224 C 126 223 134 220 141 223 C 133 229 120 226 112 227 C 101 231 81 229 69 222 Z','white',46)
                ln(nm+' lower lip','M 94 240 C 102 236 114 236 124 239',47,1.3)
            elif state=='oval':
                sh(nm+' opening','M 66 213 C 81 210 96 215 109 214 C 123 214 137 210 145 216 C 153 226 148 243 133 249 C 114 257 88 249 75 241 C 66 235 61 223 66 213 Z','ink',45)
                sh(nm+' tooth','M 70 216 C 86 216 100 220 113 218 L 143 217 C 145 222 140 226 130 228 C 112 233 87 226 74 222 Z','white',46)
                sh(nm+' lower warm interior','M 88 242 C 104 238 118 241 134 246 C 123 251 103 249 88 242 Z','red_shade',46)
            else:
                sh(nm+' opening','M 77 216 C 95 217 114 222 138 215 C 145 221 141 235 128 240 C 109 245 88 237 82 230 Z','ink',45)
                sh(nm+' tooth','M 82 220 C 101 222 119 226 136 220 C 134 228 110 231 91 225 Z','white',46)
                sh(nm+' lower warm interior','M 100 236 C 111 233 122 235 129 239 C 119 243 108 240 100 236 Z','red_shade',46)
        else:
            if state=='closed':
                ln(nm+' mouth','M 99 149 C 109 151 120 152 134 148',45,1.9)
                ln(nm+' lower lip','M 118 158 C 123 159 129 157 131 154',46,1.5)
            elif state=='pursed':
                sh(nm+' opening','M 108 148 C 116 150 124 150 134 145 C 134 151 129 155 124 157 C 117 157 111 153 108 148 Z','ink',45)
                ln(nm+' lower lip','M 116 163 C 122 165 130 162 132 159',46,1.4)
            elif state=='teeth':
                sh(nm+' opening','M 83 143 C 99 143 113 150 134 143 C 139 153 131 164 116 165 C 101 165 89 158 85 151 Z','ink',45)
                sh(nm+' white teeth','M 88 147 C 103 147 116 154 132 147 C 133 153 127 157 125 157 L 131 156 C 127 161 109 162 98 156 C 92 153 89 150 88 147 Z','white',46)
            elif state=='open':
                sh(nm+' opening','M 83 144 C 97 142 113 151 135 143 C 141 153 132 167 119 169 C 102 170 89 160 84 151 Z','ink',45)
                sh(nm+' upper tooth','M 88 147 C 101 146 117 154 133 147 C 135 152 129 156 118 156 C 103 156 95 152 88 147 Z','white',46)
                sh(nm+' warm interior','M 106 164 C 114 161 124 163 131 165 C 124 170 113 169 106 164 Z','red_shade',46)
            else:
                sh(nm+' opening','M 99 146 C 109 147 120 151 134 145 C 139 153 131 162 121 163 C 110 163 103 156 99 146 Z','ink',45)
                sh(nm+' upper tooth','M 103 149 C 113 151 124 153 133 149 C 133 154 121 156 112 153 Z','white',46)
                sh(nm+' warm interior','M 113 159 C 119 157 125 158 129 160 C 122 164 116 162 113 159 Z','red_shade',46)
        new=d.layers[before:];variants[state]=new
        for ob in new:ob['observed_dialogue_mouth']=state
        _show(new,[(a,b)for a,b,k in rows if k==state])
    d.root['observed_mouth_intervals']=str(rows)
    return variants

def _perfect(d):
    _mouths(d,(176,304,176,230),PERFECT_MOUTHS,'perfect speech','head','hero')
    group=d.groups['head'];rest=group.location.copy()
    for f,dy in [(155,6),(162,6),(170,0),(184,-6)]:
        group.location=rest+Vector((0,-dy*d.unit,0));group.keyframe_insert(data_path='location',frame=f)
    for fc in group.animation_data.action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    d.root['head_motion_basis']='Observed small upward screen drift; endpoints are visual estimates, no synthesized bob.'

def _friend_frontal_head(d,bbox,prefix='friend frontal',group='friend frontal head',layer=35):
    x,y,w,h=bbox;fn=lambda a,b:(x+a*w/160,y+b*h/190);pivot=(x+w/2,y+h)
    s,ln=_draw_tools(d,fn,group,pivot,w/160)
    s(prefix+' neck','M 48 147 L 112 147 L 115 180 L 81 189 L 45 179 Z','tan',layer,4)
    s(prefix+' rounded jaw','M 20 63 C 23 39 45 28 80 28 C 116 28 137 42 140 67 L 139 106 C 148 104 149 111 146 122 C 144 129 140 130 136 129 C 128 153 108 172 80 176 C 52 172 32 155 24 132 C 16 134 11 129 12 117 C 10 108 14 104 20 108 Z','tan',layer+1,4)
    s(prefix+' high rounded haircut','M 18 86 C 12 65 12 39 19 24 C 28 6 48 3 79 4 C 107 3 129 7 139 24 C 146 38 146 60 140 81 L 132 88 L 130 65 C 111 71 100 69 81 67 C 59 68 42 69 27 62 L 26 87 Z','friend_hair',layer+2,4.5)
    s(prefix+' restrained hair plane','M 24 25 C 33 9 60 7 81 9 C 55 12 40 26 37 45 L 28 64 L 25 79 L 19 79 C 15 59 16 38 24 25 Z','hair',layer+3)
    s(prefix+' asymmetric left brow','M 27 103 C 43 100 57 105 69 113 C 54 111 41 109 27 110 Z','ink',layer+4)
    s(prefix+' right brow','M 91 108 C 107 104 121 104 133 107 L 131 113 C 117 111 105 112 91 114 Z','ink',layer+4)
    s(prefix+' squeezed left eyelid','M 27 118 C 39 116 55 119 68 124 C 54 124 44 126 32 126 L 39 122 Z','ink',layer+5)
    s(prefix+' curved right eyelid','M 92 120 C 104 123 118 124 130 119 C 123 129 105 130 93 125 Z','ink',layer+5)
    ln(prefix+' small nose','M 72 136 C 77 141 84 141 89 135',layer+6,1.5)
    s(prefix+' grin opening','M 48 146 C 66 153 92 155 113 144 C 117 153 107 168 81 169 C 61 168 52 160 48 146 Z','ink',layer+7)
    s(prefix+' grin white teeth','M 53 150 C 73 157 91 158 110 149 C 108 156 102 158 99 158 L 106 157 C 100 164 73 165 60 158 Z','white',layer+8)

def _dialogue_arms(d):
    s,ln=_draw_tools(d,lambda x,y:(x,y),'dialogue gestures',(105,670))
    original_near=_names(d,['friend bent near sleeve','friend bent exposed forearm','friend gesturing finger fold'])
    original_far=_names(d,['friend far upper sleeve','friend far arm'])
    _show(original_near,[(371,394)]);_show(original_far,[(367,392)])
    before=len(d.layers)
    s('dialogue hanging short sleeve','M 58 553 C 33 566 13 589 0 613 L -13 669 C 0 684 21 683 40 669 L 64 615 L 80 584 Z','green',7,6)
    s('dialogue hanging relaxed arm','M -8 669 L 21 680 L 18 774 L 21 817 C 30 832 36 848 42 859 C 45 867 38 872 32 866 L 23 853 L 23 887 C 24 898 20 909 15 908 L 8 895 C 9 908 6 918 1 915 C -6 906 -13 891 -17 874 L -18 828 L -15 774 Z','tan',9,4)
    ln('dialogue hanging finger crease','M 5 842 C 10 854 13 869 14 886',10,1.4)
    hanging=d.layers[before:];_show(hanging,[(367,370)])
    for ob in hanging:
        keyed_curve_shape(d,ob,'ObservedHandTowardHip369',[(367,0),(368,0),(369,.7),(370,1)],warp=lambda x,y:(x+24*max(0,min(1,(y-675)/190)),y-4*max(0,min(1,(y-675)/190))))
    before=len(d.layers)
    s('dialogue raised far sleeve','M 147 555 C 171 558 187 579 191 609 L 177 640 L 149 629 L 143 590 Z','green_shade',3,6)
    s('dialogue raised far palmup arm','M 158 620 L 181 625 C 195 613 213 606 233 603 L 248 615 L 246 631 C 234 629 224 632 215 638 C 201 647 188 651 179 649 L 160 644 Z','tan',4,4)
    palm_up(d,'dialogue far open palm',(209,560,70,66),view='far',color='tan',layer=5,group='dialogue gestures',pivot=(105,670),ink=4.4)
    far=d.layers[before:];_show(far,[(393,413)])
    for ob in far:
        keyed_curve_shape(d,ob,'FarHandLift393',[(393,1),(394,.65),(395,0),(413,0)],warp=lambda x,y:(x,y+60*max(0,min(1,(x-180)/90))))
    before=len(d.layers)
    s('dialogue raised near sleeve','M 57 555 C 31 567 10 590 -5 617 L -30 676 C -25 693 -7 703 11 699 L 48 657 L 79 588 Z','green',7,6)
    s('dialogue raised near forearm','M -18 685 C 12 683 40 667 65 652 L 83 644 L 101 664 L 83 681 C 59 704 22 724 -12 722 L -31 712 Z','tan',9,4.5)
    palm_up(d,'dialogue near open palm',(65,605,66,70),view='near',mirror=True,color='tan',layer=10,group='dialogue gestures',pivot=(105,670),ink=4.5)
    near=d.layers[before:];_show(near,[(395,412)])
    before=len(d.layers)
    s('dialogue profile extended near sleeve','M 57 555 C 38 563 26 586 28 611 L 43 659 C 58 669 75 663 85 651 L 96 605 L 91 578 Z','green',7,6)
    s('dialogue profile extended near forearm','M 54 649 L 77 639 C 104 631 125 619 145 605 L 154 584 C 157 578 163 580 163 587 L 161 599 L 178 586 C 184 582 189 587 184 593 L 169 609 L 189 598 C 196 594 201 600 195 606 L 177 620 L 192 614 C 199 612 202 618 195 623 L 177 633 C 169 637 159 634 152 631 C 128 651 98 672 77 680 L 59 674 Z','tan',9,4)
    profilearm=d.layers[before:];_show(profilearm,[(413,413)])
    for stem,label,iv in [('dialogue hanging short sleeve','D14 hanging sleeve ink',[(367,370)]),('dialogue raised near sleeve','D14 raised sleeve ink',[(395,412)]),('dialogue profile extended near sleeve','D14 profile sleeve ink',[(413,413)])]:_open_sleeve_ink(d,stem,label,iv)

def _friend_dialogue(d):
    _mouths(d,(58,391,143,174),FRIEND_MOUTHS,'friend speech')
    _dialogue_arms(d)
    oldhead=[ob for ob in d.layers if ob.parent==d.groups.get('friend head')]
    mouths=[ob for ob in oldhead if ob.get('observed_dialogue_mouth')]
    _show([ob for ob in oldhead if ob not in mouths and not any(n in ob.name for n in ['friend speaking grin','friend speaking tooth'])],[(367,412)])
    # The observed lean changes shoulder/head together, keeping the neck joined.
    def lean(x,y):
        t=max(0,min(1,(800-y)/240));return x+30*t,y+8*t
    for ob in list(d.layers):
        if 'trouser' not in ob.name:keyed_curve_shape(d,ob,'ObservedUpperBodyLean395',[(367,0),(394,0),(395,1),(413,1)],warp=lean)
    before=len(d.layers)
    # A purpose-drawn dialogue profile preserves the observed haircut/jaw.
    # The high-five's tilted profile is a different pose and is not stretched.
    fn=lambda x,y:(88+x*143/160,399+y*174/190)
    s,ln=_draw_tools(d,fn,'friend profile turn',(159.5,573),143/160)
    s('D14 profile connected neck','M 50 143 L 129 141 L 129 178 L 96 189 L 54 177 Z','tan',40,4)
    s('D14 profile cheek and nose','M 19 68 C 24 44 47 30 80 31 L 137 43 L 144 76 L 141 108 L 153 116 C 158 120 154 126 145 127 L 142 138 C 138 156 117 170 93 175 L 65 169 L 39 152 L 24 137 L 14 132 C 3 131 2 117 7 110 L 19 109 Z','tan',41,4)
    s('D14 profile rounded haircut','M 15 88 C 10 70 9 43 16 26 C 27 6 51 3 81 5 C 111 6 136 10 147 28 C 153 41 152 65 145 80 C 132 69 123 62 107 59 C 87 53 67 56 51 68 L 34 81 Z','friend_hair',42,4.5)
    s('D14 profile hair plane','M 34 16 C 49 8 72 9 91 12 C 65 13 49 26 43 44 L 33 69 L 20 81 C 16 57 18 29 34 16 Z','hair',43)
    ln('D14 profile ear','M 24 112 C 12 109 12 126 22 127 L 29 126',44,1.6)
    s('D14 profile pinched brow','M 101 102 C 116 98 130 103 141 109 L 139 114 C 125 109 113 108 101 110 Z','ink',45)
    s('D14 profile closed eye','M 100 118 C 113 114 130 118 140 124 C 126 121 116 124 105 125 L 112 121 Z','ink',46)
    s('D14 profile teeth opening','M 111 145 C 122 142 133 148 144 143 C 148 151 141 164 128 165 C 117 163 112 155 111 145 Z','ink',47)
    s('D14 profile white teeth','M 115 148 C 125 147 135 151 142 147 C 143 152 138 156 133 156 L 139 155 C 135 160 124 161 119 155 Z','white',48)
    _show(d.layers[before:],[(413,413)])
    _dialogue_profile_projected_palms(d)
    d.root['observed_gesture_intervals']='367–368 hanging;369–370 hip preparation;371–392 waist;393–394 far hand rising;395–412 two open palms+lean;413 profile turn'

def _dialogue_profile_projected_palms(d):
    #413 is a separate profile exposure. Its two hands project outward and
    #remain separated; the former near palm pointed back at the sternum.
    #Keep the profile skull, torso and short sleeves. Draw complete bare-arm
    #projections from those retained cuffs to newly constructed open palms.
    _show(_names(d,['dialogue profile extended near forearm']),[])
    _show(_names(d,['dialogue raised far palmup arm','dialogue far open palm']),[(393,412)])
    before=len(d.layers)
    s,ln=_draw_tools(d,lambda x,y:(x,y),'D14 final projected arms',(105,670))
    s('D14 profile far continuous forearm and palm','M 183 627 L 200 640 C 215 628 230 610 240 597 L 258 585 C 264 581 264 575 258 575 L 248 582 L 260 569 C 265 564 260 559 255 563 L 244 575 L 255 559 C 259 554 253 550 249 555 L 237 568 L 241 554 C 245 549 239 546 235 550 L 227 563 L 224 578 L 226 590 C 216 605 203 620 191 625 Z','tan',4,4)
    ln('D14 profile far finger fold','M 237 567 L 232 581 L 236 588',5,1.5)
    s('D14 profile near continuous forearm and palm','M 73 654 L 99 646 L 118 684 C 148 665 180 647 211 630 L 229 612 L 235 600 C 239 594 245 597 243 604 L 240 616 L 255 607 L 268 595 C 273 591 278 596 273 602 L 261 616 L 276 605 C 282 601 287 606 282 612 L 269 624 L 281 618 C 287 615 291 622 285 626 L 268 639 C 256 646 248 645 241 640 C 210 659 181 683 149 707 C 135 720 119 726 106 716 L 86 687 Z','tan',9,4)
    ln('D14 profile near thumb fold','M 229 612 C 226 624 234 632 241 640',10,1.6)
    ln('D14 profile near finger fold','M 255 607 L 249 620 L 253 629',10,1.4)
    _show(d.layers[before:],[(413,413)])
    d.root['profile413_arm_construction']='Retained cuff/upper-sleeve and body; fresh continuous bent bare arms with separated forward/upward palms. No old-hand translation or rotation.'
    d.root['profile413_B_landmarks_canvas']=[84,652,118,704,239,635,264,615,194,628,215,614,233,590,247,573]

def _reverse(d):
    oldhead=[ob for ob in d.layers if ob.parent==d.groups.get('friend head')]
    bbox=(239+58*130/270,397,143*130/270,174*281/609);x,y,w,h=bbox
    _map_curves(d,oldhead,lambda xx,yy:(2*x+w-xx,yy))
    _mouths(d,(x+w,y,-w,h),REVERSE_MOUTHS,'reverse speech')
    _show([ob for ob in oldhead if not any(n in ob.name for n in ['friend speaking grin','friend speaking tooth'])],[(414,427)])
    # Early forward nod rotates both the old face and newly drawn mouth states.
    group=d.groups['friend head'];actualpivot=(x+w*.52,y+h*.93)
    # A small affine tilt about the actual remapped chin, not the stale source pivot.
    def tilt(xx,yy):
        a=math.radians(-11);dx=xx-actualpivot[0];dy=yy-actualpivot[1]
        return actualpivot[0]+math.cos(a)*dx-math.sin(a)*dy,actualpivot[1]+math.sin(a)*dx+math.cos(a)*dy+3
    for ob in d.layers:
        if ob.parent==group:keyed_curve_shape(d,ob,'ObservedForwardQuestion414',[(414,1),(415,1),(416,0),(432,0)],warp=tilt)
    before=len(d.layers);_friend_frontal_head(d,bbox,'question frontal','question frontal head')
    _show(d.layers[before:],[(428,432)])
    fn=lambda xx,yy:(239+xx*130/270,397+(yy-391)*281/609)
    s,ln=_draw_tools(d,fn,'reverse observed gestures',fn(110,620),math.sqrt((130/270)*(281/609)))
    _show(_names(d,['reverse left short sleeve','reverse left open arm','reverse right short sleeve','reverse right open arm']),[(416,427)])
    before=len(d.layers)
    s('reverse initial reaching sleeve','M 55 557 C 27 564 6 587 -11 614 L -5 646 C 13 656 28 649 42 635 L 73 597 Z','green',7,6)
    s('reverse initial reaching palm','M -6 632 C -24 635 -39 643 -48 655 L -69 668 L -68 678 L -54 675 L -64 689 L -57 695 L -43 683 L -42 698 L -33 697 L -30 679 L -15 669 L 18 651 L 25 639 Z','tan',9,4)
    s('reverse initial far sleeve','M 145 558 C 164 567 177 589 178 616 L 166 648 L 140 635 L 134 598 Z','green',7,6)
    s('reverse initial far low hand','M 155 634 L 175 639 L 173 689 L 160 725 L 144 738 L 134 734 L 138 722 L 132 725 L 125 719 L 143 700 L 151 666 Z','tan',9,4)
    _show(d.layers[before:],[(414,415)])
    before=len(d.layers)
    s('reverse question left out sleeve','M 58 556 C 37 560 17 567 -4 577 L -10 617 C 10 630 32 621 50 612 L 78 585 Z','green',7,6)
    s('reverse question left raised palm','M -4 581 L -16 591 L -35 570 L -42 550 L -43 530 C -45 522 -51 521 -54 528 L -52 546 L -66 531 C -72 526 -77 531 -73 537 L -58 557 L -76 544 C -82 541 -87 547 -81 553 L -62 568 L -76 562 C -83 562 -84 568 -78 572 L -59 583 C -52 585 -46 581 -42 579 L -29 607 L -15 623 L -2 616 Z','tan',9,4)
    ln('reverse question left palm fold','M -54 560 C -46 562 -41 569 -42 578',10,1.4)
    s('reverse question right out sleeve','M 143 555 C 167 557 193 568 214 580 L 214 616 C 192 630 173 619 156 608 L 135 585 Z','green',7,6)
    s('reverse question right raised palm','M 208 585 L 224 594 L 244 570 L 251 551 L 252 531 C 254 524 260 525 262 532 L 260 548 L 273 533 C 279 527 284 533 280 539 L 266 559 L 284 546 C 291 543 295 549 289 555 L 271 570 L 285 564 C 292 564 292 571 286 574 L 267 585 C 260 587 253 582 250 581 L 236 610 L 221 625 L 208 615 Z','tan',9,4)
    ln('reverse question right palm fold','M 262 561 C 255 564 251 571 250 580',10,1.4)
    _show(d.layers[before:],[(428,432)])
    d.root['observed_gesture_intervals']='414–415 reaching/nodding;416–427 one palm question;428–432 frontal with two raised open hands'

def _remote(d):
    # Only the observed thumb/button movement. The listening/smiling face is held.
    for ob in curve_family(d,'remote red button'):
        keyed_curve_shape(d,ob,'ObservedButtonPress440',[(433,0),(439,0),(440,1),(443,1),(444,0),(445,0)],warp=lambda x,y:(x+1,y+4))
    before=len(d.layers)
    d.shape('remote pressing thumb','M 176 578 C 181 577 185 582 185 587 L 181 598 C 178 602 174 602 171 598 L 167 591 C 166 587 169 583 173 584 L 177 587 Z','skin',19,'body',(270,650),outline=1.6)
    _show(d.layers[before:],[(440,443)])
    before=len(d.layers)
    d.shape('remote released thumb','M 176 583 L 175 570 C 176 565 182 565 184 570 L 188 585 L 185 600 L 176 604 L 171 597 L 173 589 Z','skin',19,'body',(270,650),outline=1.6)
    _show(d.layers[before:],[(444,445)])
    d.root['observed_remote_intervals']='433–439 rest;440–443 thumb press;444–445 lift. Face deliberately held throughout.'

def _standing_friend(d):
    _show(d.layers,[])
    fn=lambda x,y:(265+x*33/184,440+y*112/646);width=math.sqrt((33/184)*(112/646))
    s,ln=_draw_tools(d,fn,'standing frontal body',fn(104,390),width)
    before=len(d.layers)
    s('standing frontal left trouser','M 55 398 L 108 404 L 99 504 L 93 623 C 79 637 58 633 49 622 L 48 510 Z','grey',1,6)
    s('standing frontal right trouser','M 104 404 L 153 397 L 163 508 L 161 622 C 149 636 126 638 116 624 L 111 512 Z','grey',1,6)
    s('standing frontal trouser light','M 59 409 L 98 416 L 90 617 L 55 619 L 55 514 Z','grey_lit',2)
    s('standing frontal left shoe','M 49 616 C 62 625 78 626 93 619 L 94 637 C 81 647 59 646 45 638 Z','shoe',3,4)
    s('standing frontal right shoe','M 115 619 C 130 626 148 626 162 618 L 166 637 C 153 648 130 648 114 638 Z','shoe',3,4)
    s('standing frontal continuous polo','M 51 178 C 72 169 124 169 150 179 C 165 196 168 218 164 249 L 156 401 C 129 423 82 425 53 408 L 45 251 C 40 223 39 195 51 178 Z','green',5,6)
    s('standing frontal polo light','M 57 184 C 77 179 104 179 122 182 L 125 399 C 99 411 78 410 58 401 L 53 247 Z','green_lit',6)
    s('standing frontal left short sleeve','M 52 180 C 33 190 23 215 19 246 L 14 281 C 28 290 45 291 57 281 L 66 231 Z','green',7,5)
    s('standing frontal left hanging arm','M 18 279 L 45 287 L 43 366 L 40 417 C 42 429 37 440 31 443 L 24 438 L 22 426 L 18 431 L 12 426 L 16 393 Z','tan',8,3.5)
    ln('standing frontal left fingers','M 29 410 L 29 432',9,1.3)
    s('standing frontal right short sleeve','M 149 179 C 169 190 180 216 185 246 L 189 281 C 176 292 158 290 147 280 L 135 229 Z','green',7,5)
    s('standing frontal right hanging arm','M 160 286 L 187 279 L 190 393 L 192 427 L 187 431 L 182 426 L 180 438 L 172 444 C 166 440 161 428 163 416 L 160 365 Z','tan',8,3.5)
    ln('standing frontal right fingers','M 174 410 L 175 432',9,1.3)
    s('standing frontal collar dark','M 63 166 L 104 187 L 143 167 L 143 196 L 108 220 L 66 196 Z','ink',15)
    s('standing frontal left collar','M 62 165 L 104 188 L 97 219 L 80 204 L 66 216 L 51 186 Z','green_lit',16,3)
    s('standing frontal right collar','M 144 165 L 153 186 L 140 215 L 124 204 L 110 219 L 105 190 Z','green',16,3)
    hb=(fn(32.5,0)[0],440,143*33/184,174*112/646)
    _friend_frontal_head(d,hb,'standing friend frontal','standing friend frontal head')
    _show(d.layers[before:],[(506,531)])
    # The measured root/sole stays exactly the existing S19 placement.
    d.root['sole_canvas_anchor']=[265+(126-22)*33/184,440+(1034-391)*112/646]
    d.root['observed_standing_pose']='506–531 frontal, arms down, eyes closed grin. Root and sole anchors preserved.'

def apply_observed_dialogue(key,arts):
    if key=='S08_PERFECT':_perfect(arts[0])
    elif key=='S14_DIALOGUE':_friend_dialogue(next(d for d in arts if 'FRIEND' in d.name))
    elif key=='S15_REVERSE':_reverse(next(d for d in arts if 'FRIEND' in d.name))
    elif key=='S16_REMOTE':_remote(arts[0])
    elif key=='S19_PAIR':_standing_friend(next(d for d in arts if 'FRIEND' in d.name))
    else:return
    for d in arts:
        d.root['authored_layer_count']=len(d.layers)
        d.root['dialogue_module']='expressions_dialogue.py; observed source state timing; native editable curves only'
