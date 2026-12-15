"""Independent native POV hands and source-observed game exposures, V02.

Numeric sparse keys were authored while inspecting the original video. The
source frames remain private review material and are never production textures.
Between observed keys, phone and finger motion are explicit interpolation.
"""
from math import sin, pi
from car_references.video02.art.artwork_r01 import shape, stroke
from car_references.video02.art.v02_driver_phone_cup_r01 import PALETTE as DRIVER_PALETTE

SOURCE_SHA256='e2dae0b453dad537dc5bcff0ef87b1f383dec882cb08cb80776433eaa86528f6'
RANGES={'V02_S12':(229,284),'V02_S25':(589,635),'V02_S38':(995,1013)}
PALETTE={**DRIVER_PALETTE,'trousers':'4A4846','trousers_light':'64615B',
         'trousers_dark':'2D2B2A','shoe':'6A3F2B','shoe_light':'8E5B3C','sole':'382A25'}

def sample(keys,frame):
    if frame<=keys[0][0]:return keys[0][1]
    if frame>=keys[-1][0]:return keys[-1][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if a<=frame<=b:
            t=(frame-a)/(b-a)
            if isinstance(x,(list,tuple)):return [sample([(a,u),(b,v)],frame) for u,v in zip(x,y)]
            return x+(y-x)*t

def held(keys,frame):
    return next(v for at,v in reversed(keys) if at<=frame)

QUADS={
 'V02_S12':[(229,[[82,409],[248,392],[301,752],[130,793]]),
            (241,[[78,409],[246,392],[303,751],[128,793]]),
            (253,[[84,410],[251,395],[303,750],[135,789]]),
            (265,[[77,413],[241,398],[294,756],[125,795]]),
            (277,[[82,419],[248,404],[298,756],[129,794]]),
            (284,[[84,422],[247,407],[299,757],[133,796]])],
 'V02_S25':[(589,[[61,451],[241,436],[296,833],[111,884]]),
            (602,[[61,457],[242,440],[296,835],[111,886]]),
            (614,[[58,458],[239,440],[296,837],[111,886]]),
            (626,[[57,461],[239,443],[298,836],[112,888]]),
            (635,[[56,455],[240,437],[298,829],[111,888]])],
 'V02_S38':[(995,[[147,452],[277,401],[396,696],[276,766]]),
            (1001,[[149,450],[279,399],[398,698],[279,767]]),
            (1007,[[152,453],[282,403],[400,700],[282,770]]),
            (1013,[[151,457],[283,404],[402,703],[282,775]])]
}
TAPS={
 'V02_S12':[(229,[.15,.56]),(235,[.23,.56]),(241,[.04,.48]),(247,[.07,.47]),
            (253,[.25,.49]),(259,[.25,.60]),(265,[.22,.51]),(271,[.37,.53]),
            (277,[.17,.47]),(284,[.12,.46])],
 'V02_S25':[(589,[.25,.76]),(596,[.24,.72]),(602,[.47,.66]),(608,[.09,.60]),
            (614,[.07,.52]),(620,[.08,.50]),(626,[.08,.52]),(632,[.08,.53]),(635,[.07,.55])],
 'V02_S38':[(995,[1.03,.61]),(1001,[1.01,.57]),(1007,[1.04,.64]),(1013,[1.02,.67])]
}

def exposure_at(shot,frame):
    if shot not in RANGES or not RANGES[shot][0]<=frame<=RANGES[shot][1]:
        raise ValueError('Phone POV exposure outside its exact reviewed source shot')
    e={'id':f'{shot}_PHONE_F{frame:06d}','shot':shot,'frame':frame,
       'family':'reclined_two_hands' if shot=='V02_S38' else 'single_hand_rings',
       'phone_quad':sample(QUADS[shot],frame),'tap_uv':sample(TAPS[shot],frame),
       'source_sha256':SOURCE_SHA256,'sparse_pose_keys':[p[0] for p in QUADS[shot]],
       'sparse_tap_keys':[p[0] for p in TAPS[shot]],'interpolated_motion':True,
       'source_image_in_scene':False,'image_round_pass':False,'motion_round_pass':False,
       'dialogue_ja':'','dialogue_en':'','game_logo':None}
    if shot=='V02_S12':
        e.update(level=37,counter=int(round(sample([(229,2011),(235,2350),(241,2375),(253,3150),(265,3550),(277,3550),(284,4071)],frame))),
                 coin_count=held([(229,0),(259,1),(271,2)],frame),
                 game_phase=held([(229,'red_and_lower'),(241,'upper_burst'),(247,'lower_three'),(271,'last_two'),(282,'last_burst')],frame),
                 praise=held([(229,''),(238,'Amazing!'),(247,''),(257,'Excellent!'),(269,''),(282,'Incredible!')],frame),
                 booster_counts=[8,6],mascot_phase=None)
    elif shot=='V02_S25':
        e.update(level=38,counter=int(round(sample([(589,550),(602,650),(608,686),(610,694),(614,944),(626,950),(632,950),(635,956)],frame))),
                 coin_count=1 if frame<604 else 0,game_phase='connected_board',
                 praise=held([(589,''),(596,'Great!'),(606,'Excellent!'),(621,''),(632,'Amazing!')],frame),
                 booster_counts=[8,6],mascot_phase=None,
                 dialogue_ja='いい感じ〜' if frame>=632 else '',dialogue_en='Looking good!' if frame>=632 else '',
                 incoming_camera_whip=(frame==589))
    else:
        e.update(level=None,counter=0,coin_count=0,game_phase='completion',praise='',booster_counts=[],
                 mascot_phase=held([(995,'standing'),(998,'jump'),(1005,'banner'),(1010,'score')],frame),
                 win_score=int(round(sample([(1007,3),(1010,807),(1013,3765)],frame))),
                 game_logo='brand',logo_entrance_scale=sample([(995,.65),(998,1)],frame),
                 dialogue_ja='できた!' if frame==1013 else '',dialogue_en='I did it!' if frame==1013 else '')
    return e

def uv_point(quad,u,v):
    # Bilinear drawing registration uses the ACTUAL projected rigid asset quad.
    a,b,c,d=quad
    return [(1-v)*((1-u)*a[k]+u*b[k])+v*((1-u)*d[k]+u*c[k]) for k in (0,1)]

def canvas_uv(quad,x,y):
    u,v=.5,.5
    a,b,c,d=quad
    for _ in range(12):
        q=uv_point(quad,u,v);ex,ey=x-q[0],y-q[1]
        du=[(1-v)*(b[k]-a[k])+v*(c[k]-d[k]) for k in (0,1)]
        dv=[(1-u)*(d[k]-a[k])+u*(c[k]-b[k]) for k in (0,1)]
        det=du[0]*dv[1]-du[1]*dv[0]
        if abs(det)<1e-10:raise ValueError('Degenerate rigid phone quad')
        u+=(ex*dv[1]-ey*dv[0])/det;v+=(du[0]*ey-du[1]*ex)/det
    return (u,v)

def uv_path(quad,commands):
    out=[]
    for cmd,points in commands:
        out.append(cmd)
        for u,v in points:out.extend(f'{q:.6f}' for q in uv_point(quad,u,v))
    return ' '.join(out)

def hand_rows(e,quad):
    """Two observed reusable contour families; actual phone remains real GLB."""
    rows=[]
    def add(name,commands,color,layer,group,width=1.5):
        rows.append(shape(name,uv_path(quad,commands),color,layer,group,width))
    if e['family']=='single_hand_rings':
        add('Phone support palm and forearm',[
          ('M',[(-.64,1.62)]),('C',[(-.43,1.28),(-.39,1.12),(-.37,.93)]),
          ('C',[(-.45,.79),(-.31,.67),(-.10,.57)]),('C',[(-.01,.54),(.02,.61),(-.04,.69)]),
          ('L',[(-.04,.96)]),('Q',[(.40,1.06),(.94,.98)]),('Q',[(1.13,.95),(1.12,1.01)]),
          ('C',[(1.12,1.09),(.29,1.20),(.01,1.35)]),('L',[(-.14,1.63)]),('Z',[])],
          'skin',1,'support_back')
        add('Phone support forearm soft shade',[
          ('M',[(-.64,1.62)]),('C',[(-.42,1.24),(-.42,1.01),(-.34,.87)]),
          ('Q',[(-.22,.72),(-.10,.63)]),('C',[(-.29,1.04),(-.22,1.33),(-.35,1.62)]),('Z',[])],
          'skin_shade',2,'support_back',0)
        for i,v in enumerate([.61,.74,.91]):
            add('Rear supporting finger '+str(i),[
             ('M',[(.90,v-.015)]),('Q',[(1.16,v-.095),(1.17,v-.05)]),
             ('Q',[(1.20,v+.004),(1.00,v+.065)]),('L',[(.91,v+.065)]),('Z',[])],
             'skin',3+i,'support_back')
        u,v=e['tap_uv']
        add('Articulated screen thumb',[
          ('M',[(-.30,.90)]),('C',[(-.29,.80),(-.18,.72),(u-.12,v+.11)]),
          ('C',[(u-.08,v+.04),(u+.005,v-.025),(u+.052,v+.004)]),
          ('C',[(u+.10,v+.05),(u+.012,v+.125),(u-.09,v+.19)]),
          ('Q',[(-.02,.82),(-.11,.97)]),('Z',[])], 'skin',8,'touch_front',0)
        rows.append(stroke('Continuous thumb visible crease',uv_path(quad,[('M',[(u+.052,v+.004)]),('C',[(u+.10,v+.05),(u+.012,v+.125),(u-.09,v+.19)]),('Q',[(-.02,.82),(-.11,.97)])]),8.5,'touch_front',1.1))
        add('Thumb pale nail',[
          ('M',[(u-.045,v+.032)]),('Q',[(u+.02,v-.005),(u+.045,v+.014)]),
          ('Q',[(u+.052,v+.046),(u-.018,v+.103)]),('Q',[(u-.045,v+.075),(u-.045,v+.032)]),('Z',[])],
          'skin_nail',9,'touch_front',1.0)
    else:
        add('Reclined left support palm',[
          ('M',[canvas_uv(quad,210,1040)]),('L',[(-.28,1.03)]),('C',[(-.32,.84),(-.26,.71),(-.16,.58)]),
          ('Q',[(-.08,.58),(-.06,.69)]),('L',[(.01,1.02)]),('Q',[(.26,1.05),(.43,1.10)]),
          ('C',[canvas_uv(quad,322,850),canvas_uv(quad,303,909),canvas_uv(quad,315,1040)]),('Z',[])], 'skin',1,'support_back')
        add('Reclined left forearm shade',[
          ('M',[canvas_uv(quad,210,1040)]),('L',[(-.28,1.02)]),('Q',[(-.22,.76),(-.16,.72)]),
          ('C',[(-.13,.97),canvas_uv(quad,228,910),canvas_uv(quad,245,1040)]),('Z',[])], 'skin_shade',2,'support_back',0)
        add('Reclined resting left thumb',[
          ('M',[(-.18,.83)]),('Q',[(-.20,.65),(-.12,.60)]),('Q',[(-.06,.58),(-.045,.65)]),
          ('L',[(-.035,.82)]),('Q',[(-.10,.89),(-.18,.83)]),('Z',[])], 'skin',8,'touch_front')
        add('Reclined left thumbnail',[
          ('M',[(-.145,.62)]),('Q',[(-.08,.60),(-.062,.655)]),('L',[(-.055,.72)]),
          ('Q',[(-.105,.74),(-.145,.70)]),('Z',[])], 'skin_nail',9,'touch_front',.9)
        u,v=e['tap_uv']
        add('Reclined right palm and forearm',[
          ('M',[canvas_uv(quad,610,810)]),('C',[(1.39,.97),(1.33,.82),(1.24,.74)]),
          ('Q',[(1.12,.68),(1.02,.69)]),('Q',[(.95,.73),(1.05,.79)]),
          ('Q',[(1.15,.89),(1.19,.99)]),('L',[canvas_uv(quad,610,1000)]),('Z',[])], 'skin',3,'right_back')
        add('Reclined right opposing thumb and cropped wrist',[
          ('M',[canvas_uv(quad,610,1000)]),('L',[canvas_uv(quad,550,790)]),
          ('Q',[(1.30,1.03),(1.12,.94)]),('Q',[(1.035,.89),(1.015,.835)]),
          ('Q',[(.99,.785),(1.04,.775)]),('Q',[(1.105,.79),(1.15,.86)]),
          ('Q',[(1.31,.91),(1.45,.91)]),('L',[canvas_uv(quad,610,810)]),('Z',[])],
          'skin',9,'right_front',1.4)
        for i,(vv,reach) in enumerate([(v-.13,1.02),(v-.055,.99),(v+.025,1.035)]):
            add('Reclined right curved finger '+str(i),[
              ('M',[(1.36,vv+.035)]),('Q',[(1.24,vv-.03),(reach,vv)]),
              ('Q',[(reach-.07,vv+.025),(reach+.005,vv+.055)]),
              ('Q',[(1.18,vv+.10),(1.34,vv+.10)]),('Z',[])], 'skin',10+i,'right_front')
    return rows

def body_rows(e):
    if e['family']=='single_hand_rings':
        return [
          shape('Observed left grey trouser leg','M 155 960 L 176 715 Q 190 661 215 647 L 248 658 L 266 960 Z','trousers',1,'body',1.5),
          shape('Left trouser light seam','M 182 960 L 194 743 L 216 676 L 229 676 L 222 960 Z','trousers_light',2,'body'),
          shape('Observed right grey trouser leg','M 375 960 L 389 691 Q 413 655 449 660 L 496 847 L 530 960 Z','trousers',1,'body',1.5),
          shape('Right trouser dark seam','M 409 961 L 405 742 L 421 682 L 433 691 L 452 960 Z','trousers_dark',2,'body'),
          shape('Driver burgundy lap','M 129 960 L 144 899 Q 248 845 317 824 L 372 839 L 387 831 L 394 850 L 421 834 L 540 878 L 540 960 Z','pants',4,'body',1.4),
          shape('Driver burgundy lap shade','M 146 900 L 226 861 L 211 960 L 129 960 Z','pants_shade',5,'body'),
          stroke('Burgundy garment folds','M 316 826 L 287 893 L 302 960',6,'body',1.1),
          stroke('Burgundy garment right seam','M 422 837 L 443 960',6,'body',1.1)]
    return [
      shape('Reclined burgundy lap','M 0 455 Q 81 451 143 529 Q 206 653 266 850 L 299 960 L 0 960 Z','pants',1,'body',1.8),
      shape('Reclined burgundy side shade','M 0 633 Q 90 667 145 796 L 186 960 L 0 960 Z','pants_shade',2,'body'),
      shape('Reclined left leg','M 30 524 Q 16 464 35 396 L 55 338 L 84 344 L 91 429 L 106 551 Z','trousers',2,'legs',1.5),
      shape('Reclined right leg','M 93 538 Q 85 459 98 402 L 116 328 L 141 333 L 145 418 L 176 597 Z','trousers',2,'legs',1.5),
      shape('Left leg seam','M 42 516 L 45 411 L 65 354 L 72 360 L 63 455 L 70 535 Z','trousers_light',3,'legs'),
      shape('Right leg seam','M 107 506 L 113 402 L 127 343 L 135 347 L 132 430 L 143 554 Z','trousers_light',3,'legs'),
      shape('Left brown shoe sole','M 48 351 Q 39 323 44 296 L 62 275 Q 75 271 86 287 L 90 324 L 77 355 Z','sole',4,'legs',1.6),
      shape('Left brown shoe upper','M 50 340 Q 46 314 50 297 L 63 282 Q 74 279 81 291 L 85 319 L 73 345 Z','shoe',5,'legs'),
      shape('Right brown shoe sole','M 108 347 Q 101 322 108 295 L 126 268 Q 139 264 147 279 L 149 317 L 137 351 Z','sole',4,'legs',1.6),
      shape('Right brown shoe upper','M 112 335 Q 108 316 113 296 L 128 275 Q 138 271 143 283 L 144 315 L 133 342 Z','shoe',5,'legs'),
      stroke('Left shoe lace','M 54 313 L 77 305',6,'legs',1.1),
      stroke('Right shoe lace','M 116 308 L 140 300',6,'legs',1.1),
      stroke('Reclined burgundy folds','M 53 638 Q 118 679 160 820',6,'body',1.3)]

def sequence_exposures():
    return [exposure_at(shot,f) for shot,(a,b) in RANGES.items() for f in range(a,b+1)]
