from edit import *
from figure import *
from test import close
import ink as ink_state
import numpy as np,os,json,sys,hashlib
from PIL import ImageChops, ImageEnhance
from pathlib import Path
rows=json.load(open('MANIFEST.json'))
markers=[(k,v['frames'][0]) for k,v in rows.items()]
def caption(f):
    for a,b,c in [(12,25,'Nah'),(26,40,'too small'),(54,68,'too big'),(86,109,'not my style'),(162,181,"It's perfect"),(201,208,'Oh'),(209,221,'my'),(222,241,'God'),(249,265,'jackpot!'),(367,376,'BRO!'),(377,390,'You said'),(391,413,'you got a new house!'),(414,431,'what IS this?!')]:
        if a<=f<=b:return c
@functools.lru_cache(10)
def plate(i):
    return Image.open('plates/%04d.png'%i).convert('RGB')
def fade(a,b,q):return Image.blend(a,b,sat(q))
def glow(im,v):
    return fade(im,Image.new('RGB',im.size,'#fffaff'),v)
def radial(im,q):
    out=im
    for i in range(1,8):
        out=fade(out,pan(im,1+q*i/7),1/(1+i))
    return out
def advance(f,keys):
    if f<=keys[0]:return plate(keys[0])
    for a,b in zip(keys,keys[1:]):
        if f<=b:return fade(plate(a),plate(b),(f-a)/(b-a))
    return plate(keys[-1])
def shutter(f):
    if f<446:
        # The near plane is oblique. Hold through the press, move the edge upward.
        a=plate(440);b=plate(443)
        q=ease((f-440)/3)
        if q in (0,1):return a if q==0 else b
        im=a.copy()
        for x in range(0,705,2):
            y=int(1289+x*.661-q*87)
            im.paste(b.crop((x,y,x+2,1920)),(x,y))
        return im
    # Measure edge heights on the left jamb of each Cycles key. No whole-plate dissolve.
    rails=[(446,1054),(451,1023),(456,985),(461,946),(470,877)]
    if f>=470:return plate(470)
    for (a,ya),(b,yb) in zip(rails,rails[1:]):
        if a<=f<b:
            if f==a:return plate(a)
            y=round(mix(ya,yb,(f-a)/(b-a)))
            im=plate(b).copy()
            im.paste(plate(a).crop((0,0,1080,y-3)),(0,0))
            im.paste(plate(a).crop((0,ya-3,1080,ya)),(0,y-3))
            return im
def backdrop(f):
    if f<=11:return pan(plate(7),1.011+.027*ease(f/11),0,0)
    if f<=35:return plate(24)
    if f<=53:
        im=plate(36 if f<40 else 40 if f<43 else 43 if f<46 else 46)
        return pan(im,1+.097*(1-ease((f-40)/13)))
    if f<=68:return plate(60)
    if f<=85:
        im=advance(f,[69,72,75,79])
        if 70<=f<=76:im=im.resize((64,1920),Image.Resampling.BILINEAR).resize((1080,1920),Image.Resampling.BICUBIC)
        return im
    if f<=117:return plate(100)
    if f<=184:
        a=pan(plate(135),1+.048*ease((f-118)/32))
        t=ease((f-151)/10)
        if f<141:return a
        b=plate(175 if f<=180 else f)
        return fade(a,b,t)
    if f<=199:
        im=advance(f,[185,188,191,194])
        return radial(im,.217*sin((f-185)*pi/8)) if 186<=f<=192 else im
    if f<=248:return pan(plate(220),1+.082*(f-200)/48)
    if f<=262:return pan(plate(255),1+.038*(1-ease((f-249)/6)))
    if f<=366:
        m=[(263,263),(269,270),(274,277),(283,283),(287,288),(294,294),(299,299),(302,304),(306,309),(311,313),(317,318),(322,322),(325,326),(329,330),(333,334),(336,336),(338,339),(342,343),(346,349),(352,355),(359,361),(365,366)]
        return plate([x for a,x in m if a<=f][-1])
    if f<=413:return pan(plate(395),1+.048*ease((f-367)/46),0,0)
    if f<=432:return plate(423)
    if f<=475:return shutter(f)
    if f<=505:return pan(plate(489),1+.065*(f-476)/29)
    if f<=531:return pan(plate(516),1+.027*(f-506)/25)
    if f<=548:return pan(plate(540),1+.048*(f-532)/16)
    if f<=564:return pan(plate(555),1+.041*(f-549)/15)
    if f<=581:return pan(plate(574),1+.048*(f-565)/16)
    return plate(588)
def blink(f,*values):return max([0]+[sat(1-abs(f-v)*.69) for v in values])
def say(f):
    return min(.98,.87*phon.get(str(f),0)+.09*phon.get(str(f-1),0))
def _folded_rear_actor(*args,far_view='compact',**kwargs):
    """Draw the hidden far forearm inside the native back-view torso.

    The visible elbow is round and continuous with the sleeve. Its cuff/wrist
    lies across the front of the torso, so the normal torso draw order hides
    it. The compact projected82/159-unit segments and the lower79/125-unit
    view fit the existing181/171-unit arm through a positive elbow-depth
    view; depth is anatomical inference. Source S05 starts with the lower
    fold on69 and changes to the compact view on70.
    No matte, crop, alpha erase or shared ink default is changed.
    """
    original=ink_state.arm
    def folded(a,e,b,side,g,kind,rot,front=False,hand_scale=1):
        if side<0:
            a=(-72,160)
            if far_view=='lower':e=(-94,236);b=(28,210)
            elif far_view=='compact':e=(-70,242);b=(60,150)
            else:raise ValueError('Unknown folded rear arm view')
            upper=hypot(e[0]-a[0],e[1]-a[1]);lower=hypot(b[0]-e[0],b[1]-e[1])
            if upper>=181 or lower>=171:raise ValueError('Unreachable folded rear arm view')
        return original(a,e,b,side,g,kind,rot,front,hand_scale)
    ink_state.arm=folded
    try:return actor(*args,**kwargs)
    finally:ink_state.arm=original

def rear(f):
    """Source exposure families through the house transition and folded hold.

    The reviewed36–41 branch is unchanged. Full source42–53 shows paired
    holds42–43/44–45/46–47, then a hold48–52 and a new outward elbow at53.
    Shoulder fingers disappear at46. The final elbow is not interpolated
    across the preceding hold. Source-head measurements set one coherent
    body/head profile per exposure; the scene clock is never remapped.
    """
    if f<42:
        x=key(f,(36,38),(38,38),(39,42),(40,57),(41,73))
        y=key(f,(36,449),(38,449),(39,463),(40,512),(41,566))
        s=key(f,(36,.85),(39,.85),(40,.74),(41,.64))
        hs=(key(f,(36,1),(39,1),(40,1.05),(41,1.10)),key(f,(36,1),(39,1),(40,.92),(41,.94)))
        ho=(0,key(f,(36,0),(39,0),(40,-8),(41,-15)));elbow=151
        actor(x,y,s,f,'back','back',tilt=-.065,
              arms=[((-118,236),(-117,275),None,0),((elbow,181),(93,141),None,0)],head_scale=hs,head_offset=ho)
    else:
        # One discrete authored pose per observed exposure family, not a
        # continuous elbow/head drift through held source drawings.
        if f<=43:x,y,hs,hy,elbow=86.,601.,(1.16,1.03),12.5,(145.,190.)
        elif f<=45:x,y,hs,hy,elbow=86.9,599.,(1.15,1.02),12.2,(145.,191.)
        elif f<=47:x,y,hs,hy,elbow=89.8,593.,(1.10,.96),11.2,(145.7,192.)
        elif f<=52:x,y,hs,hy,elbow=91.2,590.,(1.09,.95),13.2,(145.,194.5)
        else:x,y,hs,hy,elbow=99.,590.,(1.03,.85),-.6,(182.,184.)
        s=.600;ho=(0,hy)
        _folded_rear_actor(x,y,s,f,'back','back',tilt=-.065,
              arms=[((-70,242),(60,150),None,0),(elbow,(93,141),None,0)],
              head_scale=hs,head_offset=ho,breath_scale=0)
    # The far fingers rest on the opposite shoulder, following the sleeve.
    if f<=45:
        push(x,y,0,s)
        p('M76 127 Q87 118 100 123 L118 137 125 153 117 152 108 139 117 153 108 150 98 139 105 150 97 145 86 140 77 141Z',SK,3.2)
        pop()
def _s05_rear_pose(f):
    """Measured rear-portrait views; native art units, not a generic stand.

    The hip/hem and both legs are outside the source crop. Their lengths and
    attachments remain coherent, but this adapter makes no floor claim.
    The waist stays nearly stationary while the neck and head turn above it.
    69 is a head-touch view,70–78 a turn/settle,79–85 a recoil/settle.
    The blurred79 observation has lower confidence; no invented breathing.
    """
    if not 69<=f<=85:raise ValueError('S05 rear portrait outside its source domain')
    # f, neckX/Y, waistX, headX/Y, hair viewX/Y/roll, visible elbowX/Y,
    # wristX/Y, chin. Source keys describe exposure families, not joint warps.
    keys=[
      (69,121,691,115.5,113.6660,618.8890,.87739,.70713,-.015,222.95,750.49,179,681,678),
      (70,113,715,122.5,94.5728,640.4556,1.04686,.88075,-.005,208.95,767.11,166,713,698),
      (72,131,722,123,129.6252,647.7818,.98817,.93751,.025,215.95,777.73,183,722,703),
      (74,140,723,128,141.6826,653.3368,1.01210,.97107,.065,221.95,784.23,190,726,706),
      (78,139,726,126.5,139.1644,655.9633,1.02759,.98585,.075,221.95,788.30,189,729,709),
      (79,108,721,119,85.3002,652.2050,1.03981,.94743,-.025,208.95,780.89,159,722,707),
      (80,96,718,113.5,81.5313,650.1512,1.02485,.94389,-.015,200.95,773.10,147,718,705),
      (81,107,719,115,94.0783,648.6462,1.03959,.93119,.015,204.95,776.88,159,720,706),
      (85,105,721,112.5,91.4488,651.2687,1.06170,.94811,.015,204.95,780.42,159,722,708)]
    # The source settles steadily in the last two families; use their actual
    # linear drift instead of adding a periodic or automatic ease/breath.
    def sample(i):
        for a,b in zip(keys,keys[1:]):
            if a[0]<=f<=b[0]:
                u=(f-a[0])/(b[0]-a[0]);u=u if a[0] in (74,81) else ease(u)
                return mix(a[i],b[i],u)
        return keys[-1][i]
    nx,ny,waist=[sample(i) for i in (1,2,3)];s=.85
    collar=key(f,(69,6),(70,7),(72,-5),(74,-6),(78,-6),(79,0),(80,16),(81,14),(85,14))
    hx=(waist-nx)/s
    # The observed hand point is its upper skin edge, not the anatomical
    # wrist. Later folded views show the far hand wrapping the near shoulder;
    # the other forearm ends behind the torso. Hidden laterality is inference.
    hand=((sample(11)-nx)/s,(sample(12)+(0 if f==69 else 6)-ny)/s)
    near=((52,35),((sample(9)-nx)/s,(sample(10)-ny)/s),(hand if f==69 else (-20,113)))
    far=((-72,44),((-95,156) if f==69 else (-44,116)),((16,111) if f==69 else hand))
    depth=[]
    for a,e,w in (far,near):
        upper=hypot(e[0]-a[0],e[1]-a[1]);lower=hypot(w[0]-e[0],w[1]-e[1])
        if upper>=181 or lower>=171:raise ValueError('Unreachable S05 folded arm view')
        ez=sqrt(181**2-upper**2);wz=ez-sqrt(171**2-lower**2)
        depth.append(dict(shoulder=(*a,0),elbow=(*e,ez),wrist=(*w,wz),lengths=(181,171)))
    return dict(profile='rear.folded_lean.v01-candidate',frame=f,neck=(nx,ny),waist=(waist,ny+340*s),scale=s,
                hip_local=(hx,340),head=(sample(4),sample(5)),hair_view=(sample(6),sample(7),sample(8)),chin=sample(13),
                far=far,near=near,hand=hand,hidden_wrist_side=-1 if f==69 else 1,arm_depth=depth,far_width=86 if f==69 else 111,collar_pitch=collar,
                hand_view='head_touch' if f==69 else 'shoulder_narrow' if f<=78 else 'shoulder_wide',
                support_status='CROPPED_UNOBSERVED_NO_FLOOR_ASSERTION')
def _s05_sleeve(a,e,w,side):
    """Source rear sleeve view: full elbow, narrow projected cuff."""
    original=ink_state.taper
    def viewed(pa,pb,ra,rb,c,rounded=True):
        if pa==e and pb==w:rb=12+(rb-29)
        return original(pa,pb,ra,rb,c,rounded)
    ink_state.taper=viewed
    try:ink_state.arm(a,e,w,side,False,None,0)
    finally:ink_state.taper=original
def _s05_rear_draw(v):
    """One articulated rear clothing/head view, painted as native 2D paths."""
    nx,ny=v['neck'];s=v['scale'];hx,hy=v['hip_local'];fw=v['far_width'];cp=v['collar_pitch']
    push(nx,ny,0,s)
    # Latent legs keep the original native segment lengths below the crop.
    for side in (-1,1):
        leg((hx+side*43,hy-9),(hx+side*64,hy+186),(hx+side*86,hy+370),side,True)
    p(f'M{hx-89} {hy-20} L{hx-85} {hy+51} {hx-4} {hy+33} {hx+76} {hy+46} {hx+89} {hy-23}Z','6b696a')
    for side,joints in [(-1,v['far']),(1,v['near'])]:
        a,e,w=joints;_s05_sleeve(a,e,w,side)
    # Separate shoulder/waist offsets describe a bent cloth silhouette. The
    # hem width is a profile dimension; no limb is stretched with the torso.
    p(f'M-49 {-9+cp} Q-82 {-16+cp} {-fw} 33 Q{-fw-12} 59 {-fw+10} 99 C-84 138 {hx-74} 175 {hx-73} 224 L{hx-72} 340 Q{hx} 367 {hx+72} 340 L{hx+73} 174 Q82 137 89 104 L78 40 Q67 {-13+cp} 50 {-9+cp}Z',R,5.8)
    p(f'M{-fw+5} 41 Q{-fw-6} 65 {-fw+15} 104 C-78 147 {hx-64} 184 {hx-64} 236 L{hx-62} 339 {hx-72} 340 {hx-73} 224 C{hx-74} 175 -84 138 {-fw+10} 99 Q{-fw-12} 59 {-fw} 33Z',L)
    p(f'M{hx+66} 175 Q{hx+57} 223 {hx+65} 248 L{hx+66} 340 {hx+72} 340 {hx+73} 174Z',B)
    nb=max(0,cp+1)
    p(f'M-30 -25 L-30 {nb} Q0 {nb+4} 33 {nb} L33 -25Z',SK,4.8)
    # The source rear hood has a broad off-center fold, not the symmetric
    # generic hoodie.69 is a narrower three-quarter opening view.
    hl=-84 if v['frame']==69 else -110
    p(f'M{hl+15} {-7+cp} Q-63 {-25+cp} -14 {-16+cp} L46 {-7+cp} 42 28 C29 78 -7 101 -32 98 C-69 97 {hl-9} 68 {hl} 34 Q{hl-8} 12 {hl+15} {-7+cp}Z',L,6)
    p(f'M{hl+4} 41 Q-50 65 31 36 C17 79 -12 96 -32 92 Q-66 90 {hl+4} 41Z',R)
    p('M-48 -4 Q-11 9 42 -7',None,6)
    # Every visible hand starts at its actual sleeve wrist. The other cuff is
    # naturally behind the painted torso; no opacity mask is used.
    push(*v['hand'])
    if v['frame']!=69:push(0,-6/s)
    if v['hand_view']=='head_touch':
        p('M-4 1 L-4 -15 Q-12 -24 -8 -28 L-2 -30 5 -13 3 -38 Q4 -43 8 -41 Q24 -23 18 -8 L15 3Z',SK,3.2)
        p('M6 -31 Q14 -15 12 -2',None,1.7)
    elif v['hand_view']=='shoulder_narrow':
        p('M0 0 Q10 -4 19 1 C28 5 32 15 34 27 L29 25 24 14 28 26 23 24 18 14 22 24 17 21 10 12 0 13Z',SK,3.1)
    else:
        p('M0 0 Q14 -3 25 2 C35 5 42 13 46 25 L39 24 32 14 36 25 31 23 23 13 29 24 23 21 13 12 0 13Z',SK,3.1)
    if v['frame']!=69:pop()
    pop();pop()
    # Rear head view: the exposed skin band and ear remain distinct from the
    # independently foreshortened hair crown. This is a drawn angle profile.
    xx,yy=v['head'];sx,sy,roll=v['hair_view'];jaw=(v['chin']-yy)/s-8
    push(xx,yy,0,s)
    push(0,0,roll,1 if v['frame']==69 else sx,1)
    p('M70 13 Q86 11 79 35 Q77 48 67 51 L66 43Z',SK,3.5)
    p(f'M-73 -35 L-68 30 Q-65 {jaw-3} -43 {jaw+1} Q0 {jaw+16} 63 {jaw-9} L74 -35Z',SK,5.5)
    p('M71 30 Q76 33 69 42',None,1.8);pop()
    push(0,0,roll,sx,sy)
    p('M-81 -77 L-46 -115 51 -115 86 -77 74 -5 Q17 48 -68 22Z','2b1711',7)
    p('M-76 -76 L-43 -109 23 -110 -6 -73 -13 25 -66 18Z','351d17')
    pop();pop()
def _s09_grit_actor(f,x,garment_y,s,head_y,hs,wrists,elbows):
    """Compact front collar around a fixed head/shoulder guide,185–191.

    The source throat stays near y550 while the loose hoodie hem descends.
    The former independent moving torso origin elongated the exposed neck.
    Here the anatomical body follows the preserved head guide; the original
    hem motion is garment drape. The actual head and fist/wrist transforms
    are unchanged. Unseen feet have no asserted floor contact.
    """
    if not 185<=f<=191:raise ValueError('S09 grit collar outside its source domain')
    drape=(garment_y-head_y)/s
    arms=[(elbows[j],((w[0]-x)/s,(w[1]-garment_y)/s),None,0) for j,w in enumerate(wrists)]
    # Existing181/171-unit anatomy can project to these compact sleeves.
    # Elbow/wrist depth is inferred, never rendered as a3D character.
    for j,(e,w,_,_) in enumerate(arms):
        a=((-1+2*j)*91,157-drape);e=(e[0],e[1]-drape)
        upper=hypot(e[0]-a[0],e[1]-a[1]);lower=hypot(w[0]-e[0],w[1]-e[1])
        if upper>=181 or lower>=171:raise ValueError('Unreachable S09 front arm view')
    cvx=key(f,(185,1.),(188,.975),(191,.935))
    cvy=key(f,(185,1.),(188,.99),(191,.982))
    # Only the lower cloth/hem points retain the old world-screen drift.
    # Shoulder/hip/leg proportions are the unchanged native body anatomy.
    body={
      'M-92 123 Q-16 92 92 123 L118 187 96 258 90 429 C77 472 -73 472 -91 430 L-95 269 -119 184Z':
        f'M-92 {123-drape} Q-16 {92-drape} 92 {123-drape} L118 {187-drape} 96 {258-drape} 90 429 C77 472 -73 472 -91 430 L-95 {269-drape} -119 {184-drape}Z',
      'M-92 126 L-31 110 14 166 C-22 234 4 365 -19 453 Q-81 450 -87 425 L-91 263 -112 169Z':
        f'M-92 {126-drape} L-31 {110-drape} 14 {166-drape} C-22 {234-drape} 4 365 -19 453 Q-81 450 -87 425 L-91 {263-drape} -112 {169-drape}Z',
      'M-96 242 L-90 425 C-73 472 74 472 90 429 L95 239 M-92 123 L-50 106 M50 105 L92 123':
        f'M-96 {242-drape} L-90 425 C-73 472 74 472 90 429 L95 {239-drape} M-92 {123-drape} L-50 {106-drape} M50 {105-drape} L92 {123-drape}'}
    collar={
      'M-44 76 Q-64 76 -78 92 Q-83 107 -72 138 Q-52 158 -3 174 L-11 133 Q-37 116 -44 76Z':
        'M-40 92 L-75 99 -76 122 Q-54 144 1 154 L-10 111 Q-31 106 -40 92Z',
      'M44 78 Q66 77 82 94 L76 127 Q53 154 -3 174 L9 131 Q39 114 44 78Z':
        'M39 92 L74 99 74 121 Q51 144 1 154 L9 111 Q30 105 39 92Z',
      'M-25 116 Q-11 128 -5 149 L-3 172 7 144 15 124 Q1 132 -25 116Z':
        'M-15 110 L-5 142 1 154 6 139 10 111 0 116Z',
      'M-11 134 L-3 160 6 134Z':'M-7 114.5 L8 113.5 1 139.5Z'}
    original=ink_state.p;original_arm=ink_state.arm;original_leg=ink_state.leg;seen=[]
    def arm_view(a,e,w,*args,**kwargs):
        return original_arm((a[0],a[1]-drape),(e[0],e[1]-drape),w,*args,**kwargs)
    def leg_view(a,e,w,*args,**kwargs):
        return original_leg((a[0],a[1]-drape),(e[0],e[1]-drape),(w[0],w[1]-drape),*args,**kwargs)
    def viewed(path,c=None,w=0,k=K):
        if path in body:seen.append('cloth');return original(body[path],c,w,k)
        if path.startswith('M-40 ') and 'L-39 111 Q-17 137 0 139 Q24 130 42 109' in path:
            seen.append('neck');push(0,-drape,0,1,cvy)
            original('M-40 57 L-40 100 0 115.5 39 100 38 57Z',c,w,k);pop();return
        if path in collar:
            seen.append('collar');push(0,-drape,0,cvx,cvy)
            original(collar[path],c,w,k);pop();return
        return original(path,c,w,k)
    ink_state.p=viewed;ink_state.arm=arm_view;ink_state.leg=leg_view
    try:
        actor(x,garment_y,s,f,'idle','grit',0,arms=arms,head_scale=hs,
              head_offset=(0,(head_y-garment_y)/s),breath_scale=0,hood_profile='open_fold')
        if seen.count('cloth')!=3 or seen.count('neck')!=1 or seen.count('collar')!=4:
            raise ValueError('S09 compact collar no longer matches its native base paths')
    finally:ink_state.p=original;ink_state.arm=original_arm;ink_state.leg=original_leg

def opening(f):
    if f<=11:
        # The source holds a hanging rear arm on1–9, then folds it behind
        # the torso on10–11. Its hand never rises toward the head here.
        # One measured push-in carries the held drawing through the shot.
        zoom=1+.0047495396857398335*(f-6)
        fx,fy=271.3495259063556,469.982650814619
        x=fx+(9-fx)*zoom;y=fy+(437.8087630841291-fy)*zoom;s=.96*zoom
        if f<=9:
            actor(x,y,s,f,'back','back',tilt=0,arms=[((-125,266),(-124,408),'hang',0),((109,290),(117,445),'tucked_rear',0)],breath_scale=0,face_profile='rear_opening',hand_scale=1)
        else:
            # A measured folded sleeve/waist view for the single10–11
            # exposure family. The source retains a small INNER skin wedge;
            # its fingers and wrist are covered by the real sleeve/torso.
            # Shoulder/elbow/wrist keep181/171-unit anatomical links through
            # a foreshortened depth view, not stretched2D segments. Cloth
            # contours are authored separately from those hidden joints.
            elbow,wrist=(144,285),(134,366)
            upper=hypot(elbow[0]-91,elbow[1]-157);lower=hypot(wrist[0]-elbow[0],wrist[1]-elbow[1])
            if upper>=181 or lower>=171:raise ValueError('Unreachable S01 folded arm view')
            original_arm=ink_state.arm;original_p=ink_state.p
            torso={
              'M-92 123 Q-16 92 92 123 L118 187 96 258 90 429 C77 472 -73 472 -91 430 L-95 269 -119 184Z':
              'M-92 123 Q-16 92 92 123 L118 187 117 258 113 418 Q112 441 76 444 Q-14 451 -65 442 Q-91 438 -91 420 L-95 269 -119 184Z',
              'M-92 126 L-31 110 14 166 C-22 234 4 365 -19 453 Q-81 450 -87 425 L-91 263 -112 169Z':
              'M-92 126 L-31 110 14 166 C-22 234 4 354 -19 439 Q-81 438 -87 413 L-91 263 -112 169Z',
              'M-96 242 L-90 425 C-73 472 74 472 90 429 L95 239 M-92 123 L-50 106 M50 105 L92 123':
              'M-96 242 L-90 420 Q-91 438 -65 442 Q-14 451 76 444 Q112 441 113 418 L117 239 M-92 123 L-50 106 M50 105 L92 123'}
            seen=set()
            def folded_torso(path,c=None,w=0,k=K):
                if path in torso:seen.add(path)
                return original_p(torso.get(path,path),c,w,k)
            def folded_arm(a,e,b,side,g,kind,rot,front=False,hand_scale=1):
                if side<0:return original_arm(a,e,b,side,g,kind,rot,front,hand_scale)
                ink_state.hand(*b,-.42,'tucked_rear',-side,g,.94)
                original_p('M55 145 Q94 119 137 145 C144 183 156 237 166 279 Q171 299 161 348 L157 365 Q154 380 141 379 Q125 379 117 367 L109 294 71 217Z',R,8)
                original_p('M135 151 C144 184 156 239 163 280 Q166 300 159 348 L153 365 Q159 319 144 282 L115 188Z',L)
                original_p('M94 262 Q100 287 109 294',None,4,L)
            ink_state.arm=folded_arm;ink_state.p=folded_torso
            try:
                actor(x,y,s,f,'back','back',tilt=0,arms=[((-125,266),(-124,408),'hang',0),(elbow,wrist,'tucked_rear',-.42)],breath_scale=0,face_profile='rear_opening',hand_scale=.72)
                if len(seen)!=3:raise ValueError('S01 torso view no longer matches its native base paths')
            finally:ink_state.arm=original_arm;ink_state.p=original_p
    elif f<=35:close(f)
    elif f<=53:rear(f)
    elif f<=68:
        t=f-54
        actor(287,438+4*sin(t*.51),1.147,f,'offer','squint' if t<9 else 'doubt',say(f) if t<10 else 0,turn=-.33,tilt=.084+.05*sin(t*.48),arms=[((-171,219+9*cos(t*.51)),(-165,96+30*cos(t*.53)),'palm',-.33-.4*sin(t*.43)),((123,265),(154,405),'hang',-.1)])
    elif f<=85:
        _s05_rear_draw(_s05_rear_pose(f))
    elif f<=117:
        t=f-86;u=ease((t-19)/12)
        actor(284,453+4*sin(.21*t),.951-.07*ease(t/32),f,'cross' if t<4 else 'shrug','shut' if t<6 else 'doubt' if t>23 else 'squint',say(f),turn=-.59+.17*cos(t*.21),tilt=.048*sin(.215*t),blink=blink(t,17),gesture=key(t,(0,-.22),(7,.65),(18,.26),(24,.68),(30,.33)),nod=-u*5)
    elif 141<=f<=184:
        z=.937+(f-141)*.00212
        actor(263,431,z,f,'idle','beam',(.19 if f<161 else .54*say(f)),turn=.016*sin(.21*f),tilt=.017*sin(.19*f),look=key(f,(141,-.71),(150,-.52),(155,.91),(163,0)),brow=1.28*sin(.31*f),blink=blink(f,161,176))
    elif f>=185:
        # Exact exposure families, including the two-frame foreground reach.
        # Source194–195 is a large strained head and relaxed foreground hands;
        # source196 changes to the disappointed mouth, not one frame later.
        if f<=191:
            s=1.;x=267;y=key(f,(185,450),(188,458),(191,473));head_y=439;hs=(.94,.90)
            wrists=[(key(f,(185,112),(188,118),(191,132)),key(f,(185,769),(188,753),(191,737))),
                    (key(f,(185,433),(188,425),(191,413)),key(f,(185,767),(188,754),(191,735)))]
            elbows=[(-130,230),(130,230)];kind=None
        elif f<=193:
            s=1.15;x=270;y=418;head_y=424;hs=(.92,.956)
            wrists=[(110,831),(414,853)];elbows=[(-126,256),(126,267)];kind='soft_down'
        elif f<=195:
            s=1.20;x=274;y=400;head_y=432;hs=(1.19,1.26)
            wrists=[(75,869),(433,915)];elbows=[(-126,248),(125,270)];kind='soft_down'
        elif f<=197:
            s=1.10;x=261;y=435.5;head_y=424;hs=(.96,.99)
            wrists=[(128,860),(403,870)];elbows=[(-123,277),(124,283)];kind='hang'
        else:
            s=1.10;x=265;y=441;head_y=424;hs=(.99,1.02)
            wrists=[(134,902),(392,911)];elbows=[(-122,294),(119,302)];kind='hang'
        arms=[(elbows[j],((w[0]-x)/s,(w[1]-y)/s),kind,0) for j,w in enumerate(wrists)]
        if f<=191:
            # Source185–191 holds compact curled fists; fingers open at192.
            # Reuse the grip view before the existing sleeves so each cuff
            # occludes the proximal hand. Wrist/elbow/body transforms stay fixed.
            fist_scale=key(f,(185,.80),(188,.74),(191,.60))
            for j,w in enumerate(wrists):
                side=1-2*j
                hand(*w,side*(pi-.35),'grip',side,False,s*fist_scale)
        before=ink_state.viseme;ink_state.viseme='frown' if f>=196 else ''
        if f<=191:_s09_grit_actor(f,x,y,s,head_y,hs,wrists,elbows)
        else:actor(x,y,s,f,'idle','grit' if f<196 else 'smug',0,arms=arms,head_scale=hs,head_offset=(0,(head_y-y)/s),breath_scale=0,hood_profile='open_fold')
        ink_state.viseme=before
def wide(f):
    z=ease((f-414)/14)
    shadow(294,723,66)
    p('M248 716 L315 716 465 960 396 960Z','15141839')
    actor(293,453+5*sin(f*.43),.315,f,'shrug' if f>422 else 'ask','squint',say(f),turn=-.41,tilt=.16-.15*z,gesture=.3+z*.21,g=True)
    actor(24,492,.35,f,'back','back',tilt=-.27,lean=-.3)
def remote(f):
    t=f-433;v=ease((t-4)/3)
    x=407;y=419
    actor(x,y,.852,f,'idle','smug',turn=-.61,tilt=-.16,blink=blink(t,5),arms=[((-155,246),(-276,254),'grip',-1.48),((126,290),(126,441),'hang',0)])
    push(x-258,y+202,.345)
    p('M-16 -28 Q-1 -37 16 -29 L16 16 Q6 27 -14 18Z','26242c',3)
    el(0,-13,11,10,'ff482a' if v>.55 else '95251e',3)
    p('M17 22 Q35 18 31 -7 L22 -21 Q14 -24 11 -13 L13 2 -1 13 -1 21Z',SK,3)
    for i in range(3):el(-13,1+i*8,8,5,SK,2)
    pop()
def cast(f):
    begin()
    if f<=199:opening(f)
    elif 249<=f<=262:kneel(f)
    elif 263<=f<=366:redmontage(f)
    elif 367<=f<=413:duo(f,say(f))
    elif 414<=f<=432:wide(f)
    elif 433<=f<=445:remote(f)
    elif 446<=f<=475:
        x=508+(f-446)*.93;shadow(x,582,39)
        actor(x,390,.226,f,'offer' if f<=451 else 'idle','smug',turn=-.36,tilt=-.07)
    elif 506<=f<=531:
        for i in [0,1]:
            x=243+i*38;shadow(x,545,19)
            actor(x,449,.113,f,'idle','smile',turn=(.14 if not i else -.41),g=bool(i))
    elif f>=582:finale(f)
    return finish()
def compose(f):
    im=backdrop(f).copy()
    if 118<=f<=140 or 200<=f<=248 or 476<=f<=505 or 532<=f<=581:fg=None
    else:fg=cast(f)
    if fg:
        alpha=fg.getchannel('A')
        if 141<=f<=161:
            fg.save('aux/F%04d-ink.png'%f)
            alpha=alpha.point(lambda x:int(x*sat((f-140)/10)))
        if 186<=f<=192:alpha.save('aux/F%04d-matte.png'%f)
        if 367<=f<=445 or 582<=f<=599:
            sh=alpha.point(lambda v:int(v*.245)).filter(ImageFilter.GaussianBlur(14))
            im.paste((17,13,21),(24,13,1104,1933),sh)
        if 294<=f<=295:
            # The car is in front of the far actor at this camera angle.
            ImageDraw.Draw(alpha).polygon([(0,1036),(116,1009),(299,973),(377,1050),(357,1325),(0,1350)],fill=0)
        if 284<=f<=285 or 303<=f<=305:
            d=ImageDraw.Draw(alpha)
            if f>=303:d.polygon([(0,1110),(91,1102),(144,1173),(121,1350),(0,1394)],fill=0)
            else:d.polygon([(0,1015),(298,957),(299,1129),(0,1222)],fill=0)
        im.paste(fg,(0,0),alpha)
    if 335<=f<=345:
        if 337<=f<=338:
            im.paste(plate(336).crop((80,580,919,626)),(80,580))
        im=glow(im,.31 if f<340 else .096)
    if 286<=f<=289:
        d=ImageDraw.Draw(im)
        for x in (454,522):d.line((x,632,x,714),fill='#28241c',width=5)
    if 249<=f<=334:
        # Airborne dust, warmer shadows and skylight around the stripped roof
        im=fade(im,Image.new('RGB',im.size,'#be956e'),.057)
        if f<322:
            particles=Image.new('RGBA',im.size)
            d=ImageDraw.Draw(particles)
            for i in range(92):
                xx=(i*373+f*(i%3-1))%1080
                yy=500+(i*229+f*(1+i%4))%973
                r=1+(i%3)
                d.ellipse((xx-r,yy-r,xx+r,yy+r),fill=(253,222,168,35+i%40))
            im.paste(particles,(0,0),particles)
    if 359<=f<=367:im=glow(im,key(f,(359,.17),(362,1),(363,1),(367,.4),(368,0)))
    if 589<=f<=597:
        q=im.convert('L').point(lambda i: 226 if i>107 else 12)
        if f<=592:q=ImageChops.invert(q)
        im=fade(im,q.convert('RGB'),.97 if f<=594 else .97*(598-f)/4)
    return titlecard(im,"GUY'S DREAM HOUSE:",caption(f))
if __name__=='__main__':
    assert os.environ.get('GITHUB_ACTIONS')
    phon=json.load(open('export/jaw.json'))
    for n in ['aux','proof','master']:os.makedirs(n,exist_ok=True)
    film=Film('export/picture.mp4',15)
    for f in range(1,600):
        img=compose(f);film.write(img)
        if f in [6,24,44,59,73,99,134,151,169,188,195,222,250,255,264,280,286,292,303,317,336,344,359,383,397,426,439,450,468,490,515,540,555,573,585,590,599]:
            img.save('proof/F%04d.jpg'%f,quality=89);print(f,flush=True)
    film.close()
    subprocess.run([ff.get_ffmpeg_exe(),'-v','error','-y','-i','export/picture.mp4','-i','export/mix.wav','-c:v','copy','-c:a','aac','-b:a','224k','-movflags','faststart','master/Astra.mp4'],check=True)
