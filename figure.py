"""Actor staging on a 540 x 960 layout. Joint targets are camera-plane distances."""
from edit import mouth
from ink import *
import ink as ink_state
def shadow(x,y,w,skew=0):
    push(x,y,skew,w,w)
    for i in range(9):el(0,0,1.03-i*.075,.181-i*.013,'1b101815')
    pop()
def dialogue_head(open_,mood,view=0):
    """Guest view library: three-quarter face to profile, with closed smile lids.

    View is yaw, independent of expression and phoneme. Every outline remains a
    native vector path; no per-frame image is used by this drawing.
    """
    v=sat(view)
    push(0,0,0,mix(.90,.95,v),mix(.925,.95,v))
    jaw=mix(111,87,v);chin=mix(118,94,v)
    p(f'M-84 -18 L88 -36 87 16 Q84 29 {90+7*v} 37 L{99+8*v} 45 Q{101+8*v} 53 88 56 L84 69 83 {jaw} Q76 {chin} 56 {chin-3} L-47 {mix(80,67,v)} Q-82 63 -86 29Z',BR,6)
    p(f'M-78 28 Q-73 59 -45 {mix(76,64,v)} L56 {chin-8} Q73 {chin-5} 78 {jaw-3} L78 72 Q19 66 -6 30Z',BS)
    # The source's ear is a restrained inner fold, not a protruding oval.
    p('M-84 18 Q-91 17 -92 30 L-91 56 Q-76 63 -61 60',BR,4.2)
    p('M-78 24 Q-89 21 -88 36 L-87 53 -65 55',None,3.5)
    p('M-87 16 L-93 -45 Q-99 -94 -65 -114 Q-35 -129 20 -122 Q72 -119 95 -100 Q107 -89 99 -55 L92 -26 Q55 -25 13 -39 Q-5 -43 -15 -26 Q-29 -12 -82 -9 L-81 16Z','20100e',6.5)
    p('M-84 -89 Q-60 -118 -9 -117 Q52 -120 88 -99 Q32 -113 -16 -110 Q-56 -112 -84 -89Z','28140e')
    ey=10+4*v
    push(0,ey)
    p('M-4 -17 L10 -24 Q26 -23 58 -9 L57 -2 Q32 -9 4 -11Z',K)
    p('M-2 2 Q15 -9 53 2 L49 8 Q27 5 5 12 L-1 11 9 5Z',K)
    p('M10 18 Q25 11 48 18 L39 20 Q27 16 10 21Z',K)
    if v<.8:
        push(82,2,0,1-v,1)
        p('M-5 -14 L3 -10 5 -2 -4 -5Z M-4 4 L5 7 4 13 -3 10Z',K);pop()
    pop()
    p(f'M{78+9*v} 23 Q{73+13*v} 39 {89+6*v} 44',None,2.2)
    shape=ink_state.viseme
    push(mix(53,70,v),mix(74,58,v),.05-.04*v,1-.13*v,1)
    if shape=='closed':
        p('M-23 0 Q0 4 28 -3',None,3)
        p('M3 11 L15 11 Q17 14 11 16 L5 15Z',K)
    elif shape=='oo':
        p('M-4 -2 Q10 3 24 -3 Q27 14 9 16 Q0 13 -4 -2Z','331018',3.5)
        p('M5 10 Q13 8 19 11 Q13 15 5 10Z','cf6263')
    elif shape=='half_ah':
        p('M-25 -2 Q-4 -7 29 -3 L29 4 Q9 18 -16 9Z','331018',3.8)
        p('M-20 -2 Q0 -4 25 -1 L21 3 Q2 6 -18 1Z',W)
        p('M-1 10 Q8 6 19 10 Q9 14 -1 10Z','d66a6b')
    elif shape in ('grin','ee'):
        p('M-28 -5 Q-16 -13 29 -7 L30 9 Q7 24 -19 13 Q-30 7 -28 -5Z','331018',4.2)
        p('M-23 -5 Q0 -8 25 -5 L24 5 Q3 18 -21 5Z',W)
        p('M-13 12 Q5 17 22 9',None,1.5,'ad8e7e')
    else:
        p('M-28 -5 Q-14 -12 29 -6 L30 12 Q10 30 -18 16 Q-30 9 -28 -5Z','331018',4.2)
        p('M-23 -5 Q0 -8 25 -4 L23 2 Q3 10 -20 1Z',W)
        p('M-13 17 Q4 10 21 17 Q4 23 -13 17Z','d26b6e')
    pop()
    p(f'M44 {mix(99,81,v)} Q62 {mix(108,88,v)} 77 {mix(99,81,v)}',None,2.4)
    pop()
def prof(g,open_,mood,profile=None,view=0):
    if g and profile=='dialogue':
        dialogue_head(open_,mood,view);return
    sk=BR if g else SK;sh=BS if g else SH
    p('M-78 -45 Q-89 39 -51 58 L26 100 Q66 118 70 92 L72 67 80 61 77 41 Q94 37 83 29 L74 21 79 -61Z',sk,7)
    p('M-69 -21 L-39 7 -25 42 48 94 Q57 100 63 87 L71 -43Z',sh)
    p('M-78 -6 Q-93 -85 -62 -99 Q-28 -119 43 -102 Q89 -91 82 -47 L75 -32 Q12 -41 -6 -45 L-24 -17 -62 -12 -65 14Z' if g else 'M-76 10 L-88 -71 -47 -113 38 -110 82 -82 78 -40 15 -47 -6 -30 -53 -31 -55 12Z','21100b' if g else '351b15',7)
    p('M-43 10 C-84 -20 -101 38 -57 45 L-41 46',sk,5)
    push(45,2,.094,-.97,.96);eye(-1,mood,0,0,0);pop()
    p('M47 41 Q57 46 79 42',None,2)
    shape=ink_state.viseme
    if shape=='closed':
        p('M20 59 Q43 69 72 59',None,3)
    elif shape=='oo':
        push(66,63,.12,.69,1)
        el(0,0,15,9+6*open_,'331018',3.6)
        p('M-8 5 Q2 1 9 6 Q0 11 -8 5Z','ce6364');pop()
    elif shape=='ee':
        push(44,61,.11,.86,.69)
        p('M-27 -8 Q-13 -12 31 -9 L34 9 Q2 29 -24 9Z','331018',5)
        p('M-24 -6 L29 -7 29 1 Q4 11 -22 2Z',W)
        p('M-8 17 Q8 10 21 14 Q6 21 -8 17Z','c85d5b');pop()
    elif shape=='ah' or open_>.12 or mood=='smile':
        push(44,61,.11,.86,.45+open_)
        p('M-27 -8 Q-13 -12 31 -9 L34 9 Q2 29 -24 9Z','331018',5)
        p('M-24 -6 L29 -7 29 0 Q-17 7 -24 -6Z',W)
        if open_<.35 and shape!='ah':p('M-18 4 L27 5 Q8 21 -18 4Z',W)
        else:p('M-10 15 Q5 9 21 14 Q7 21 -10 15Z','ce6364')
        pop()
    else:p('M20 59 Q41 73 72 60',None,3)
    p('M42 83 Q52 85 66 79',None,2)
def palm(x,y,a,side,g,kind='open',s=1):
    push(x,y,a,side*s,s);sk=BR if g else SK
    if kind=='open':
        p('M-16 8 Q-34 -3 -37 -31 L-43 -66 Q-40 -76 -33 -69 L-22 -46 -30 -83 Q-26 -94 -19 -86 L-6 -52 -11 -90 Q-8 -100 1 -92 L9 -51 10 -78 Q13 -88 22 -81 L23 -29 37 -46 Q47 -52 46 -40 L31 -12 15 8Z',sk,3.6)
        p('M23 -29 Q11 -22 12 -13 M-23 -34 L-12 -30',None,2)
    elif kind=='catch':
        p('M-16 4 Q-40 -12 -35 -44 L-31 -60 -22 -59 -19 -72 Q-13 -79 -7 -71 L-7 -58 6 -60 12 -38 20 -31 24 -51 Q33 -56 36 -42 Q38 -14 18 5Z',sk,4)
        p('M-30 -58 L-20 -34 M-10 -56 L-5 -32 M7 -40 L13 -26 M21 -30 Q9 -27 5 -14',None,2.5)
    else:hand(0,0,0,kind,1,g)
    pop()
def sleeve(a,e,b,side,g,kind='open',rot=0,hand_scale=1):
    arm(a,e,b,side,g,None,rot)
    if kind:
        if not g:el(*b,28,13,K)
        palm(*b,rot,-side,g,kind,hand_scale)
def highfive_leg(a,e,b,side):
    """Close side-view trouser and shoe contour; bone/sole anchors stay fixed.

    This is a view profile for S23, not a rescale of the lower limb. The shoe
    keeps its authored sole at y=42 relative to the ankle, just like leg().
    """
    for d,v in [(5,K),(0,'757476')]:
        taper(a,e,53+d,47+d,v)
        taper(e,b,47+d,43+d,v,False)
    push(*b,0,side,1)
    p('M-60 -22 Q-27 -12 5 -33 Q26 -32 43 -12 L81 8 Q92 13 90 30 Q87 42 57 42 L-57 42 Q-72 38 -71 25Z','d9d8d3',5.5)
    p('M-68 28 Q-7 39 88 28',None,2.5,'615d60')
    pop()
def sidebody(x,y,s,flip,g,tilt,op,near,far,legs,slant=0,mood='smile',torso=0,head_shift=(0,0),head_profile=None,view=0,near_shoulder=(-36,164),leg_profile=None):
    push(x,y,0,flip*s,s)
    leg_draw=highfive_leg if leg_profile=='highfive' else leg
    for i,(k,b) in enumerate(legs):leg_draw((-28+i*56,410+torso),k,b,1)
    push(0,412,slant);push(0,-412)
    sleeve((28,154),*far[:2],1,g,*far[2:])
    push(0,110,0,1,1+torso/356);push(0,-110)
    p('M-61 126 Q-9 94 49 113 Q92 136 82 218 L68 408 Q35 466 -83 434 Q-102 343 -98 218 Q-100 158 -61 126Z',G if g else R,9)
    p('M-82 319 Q-68 364 -83 419 L-38 428 -25 332 -45 199Z',GL if g else L)
    pop();pop()
    p('M-66 127 Q-8 145 49 119 L31 168 7 142 -16 162Z',GL,4) if g else p('M-18 94 Q-95 58 -112 117 L-56 172 -57 133 Q-29 152 56 151 L66 113Z',L,6)
    p('M-18 55 L-28 95 28 126 42 73Z',BR if g else SK,4)
    push(4+head_shift[0],2+head_shift[1],tilt);prof(g,op,mood,head_profile,view);pop()
    sleeve(near_shoulder,*near[:2],-1,g,*near[2:])
    pop();pop();pop()
def kneel(f,describe=False):
    # 251–252 use one measured open-temple view, not a morph from the clasp.
    # Contact-normalized art coordinates let the physical knee adapter place
    # this same drawing on either measured exposure without moving its limbs.
    q=0 if f<=250 else 1
    x=169+64*q;y=354+69*q;s=.714
    view=None
    if 251<=f<=252:
        origin=(239+31*s,787-548*s)
        def art(point):return ((point[0]-origin[0])/s,(point[1]-origin[1])/s)
        def fixed_chain(a,e,b,upper,lower):
            ax,ay=a;ex,ey=e;bx,by=b
            u2=(ex-ax)**2+(ey-ay)**2;v2=(bx-ex)**2+(by-ey)**2
            if u2>=upper**2 or v2>=lower**2:
                raise ValueError(('kneel projected limb is unreachable',f,a,e,b,upper,lower))
            ez=sqrt(upper**2-u2);bz=ez-sqrt(lower**2-v2)
            return [(*a,0),(*e,ez),(*b,bz)]
        arms=[tuple(map(art,points)) for points in [
            ((191,527),(132,576),(165,501)),
            ((289,522),(351,509),(335,461))]]
        loaded=((-31,505));nearhip=art((227,668));nearheel=art((181,681))
        far=tuple(map(art,((277,668),(345,702),(348,734))))
        view=dict(id='kneel.open_temple.foreshortened.v01',head=art((224.218023,441.662194)),
                  head_scale=(1.15757488,1.08296683),head_tilt=-.0775617794,
                  hips=art((242,665)),arms=arms,near_leg=(nearhip,loaded,nearheel),far_leg=far,
                  free_sole=art((350,761)),foot_evidence='visible folded shoe; load/contact not established',
                  chains={'near_arm':fixed_chain(*arms[0],181,171),'far_arm':fixed_chain(*arms[1],181,171),
                          'loaded_leg':fixed_chain(nearhip,loaded,nearheel,194,192),
                          'far_leg':fixed_chain(*far,194,192)},
                  inference='One positive elbow/knee-depth branch; hidden segment depth is anatomical inference, not a measured source coordinate.')
    if describe:return view
    shadow(238,805,131,-.08)
    push(x,y,-.27*(1-q),s)
    if view:
        # Native reusable view drawing. The source supplies joint/contour
        # landmarks; these are analytic paths, never image samples or overlays.
        def path_ref(path,c=None,w=0,k=K):
            commands=[]
            for command,values in parse(path):
                points=[art(values[i:i+2]) for i in range(0,len(values),2)]
                commands.append(command+' '.join(f'{u:.6f} {v:.6f}' for u,v in points))
            p(' '.join(commands),c,w,k)
        # Folded near shin and visible heel sit behind the loaded thigh.
        path_ref('M231 772 Q167 749 163 701 Q159 672 183 660 L209 658 237 692Z','5d5e61',6)
        path_ref('M166 704 Q160 677 180 663 Q188 658 204 661 L203 675 Q183 674 176 693 L172 712Z','e1dedb',4)
        hip,knee,ankle=view['far_leg']
        taper(knee,ankle,35,27,K);taper(knee,ankle,29,21,'646263')
        push(*ankle)
        p('M-32 -5 Q0 5 28 -9 L25 21 Q19 39 3 39 Q-19 36 -31 19Z','e1dedb',4)
        pop()
        taper(hip,knee,54,43,K);taper(hip,knee,48,37,'646263')
        a,e,_=view['near_leg']
        taper(a,e,54,43,K);taper(a,e,48,37,'787677')
        path_ref('M207 729 Q225 718 251 730',None,2.4,'59585a')
        path_ref('M199 650 L205 697 247 684 291 678 288 640Z','6f6c6d',4)
        # Draw sleeves behind the torso so shoulder caps join the hoodie.
        for side,(a,e,b) in zip((-1,1),view['arms']):sleeve(a,e,b,side,False,None)
        path_ref('M185 523 Q233 495 291 514 L305 548 288 655 Q270 681 239 682 Q215 686 202 665 L187 565Z',L,8)
        path_ref('M239 534 L297 526 285 654 Q270 677 237 680 L234 580Z',R)
        path_ref('M207 500 L212 521 243 540 272 518 272 499Z',SK,5)
        path_ref('M207 508 Q186 504 185 521 L201 541 Q224 551 244 556 L235 533 Q215 526 207 508Z',L,4)
        path_ref('M271 506 Q284 500 294 513 L291 536 Q269 552 244 556 L251 533Z',R,4)
        path_ref('M228 525 L244 537 257 523 244 546Z',B)
        previous_viseme=ink_state.viseme;ink_state.viseme='ee'
        push(*view['head'],view['head_tilt'],*view['head_scale'])
        face('shut',.10,.25,0,0,3)
        pop();ink_state.viseme=previous_viseme
        # A: narrow flat hand beside the near temple; A+B: oblique edge palm.
        # The long visible near fingers are a side view, not a camera-facing fan.
        near=view['arms'][0][2];far=view['arms'][1][2]
        push(*near,-.10,.90,1.49);hand(0,0,0,'flat',1,False);pop()
        hand(*far,.15,'edge',1,False)
        pop();return view
    # Bent legs. Rear shoe tucks behind the left knee, right ankle cuts back.
    # Draw the knee closest to the camera last. The shins recede out of sight.
    # Foreshortened shin, tucked heel and fabric folds behind the loaded knee.
    if f<=250:
        # The clasp exposure rests on the folded rear knee. Its authored outer
        # contact is (-100,410), on the straight bottom patch below. The other
        # leg reaches forward; its white-sole landmark is (91,630).
        p('M-85 313 Q-116 330 -137 361 Q-151 383 -128 399 L-116.39 405.46 -83.61 414.54 Q-60 395 -28 369 L-22 321Z',K)
        p('M-82 320 Q-109 336 -131 364 Q-143 381 -123 394 L-114 400 -85 408 Q-60 391 -34 366 L-28 325Z','787677')
        p('M-125 379 Q-111 384 -91 378',None,2.4,'59585a')
        leg((22,332),(67,520),(76,589),1)
    else:
        p('M-70 493 Q-124 444 -108 374 L-79 341 -18 358 -14 485Z','5d5e61',6)
        p('M-109 399 Q-127 358 -98 335 L-72 340 -73 382Z','e1dedb',4)
        if f<=252:
            leg((22,332),(144,389),(158-22*q,601-105*q-max(0,f-251)*25),1)
        else:
            taper((22,332),(144,386),54,43,K)
            taper((22,332),(144,386),48,37,'646263')
            p('M106 404 Q89 390 108 369',None,2.4,'4e4e4d')
        taper((-38,336),(-31,505),54,43,K)
        taper((-38,336),(-31,505),48,37,'787677')
        p('M-69 465 Q-44 445 -8 457 L-38 455Z','59585a')
    p('M-90 313 L-84 393 34 362 80 324Z','6f6c6d',4)
    p('M-111 131 Q-49 77 63 101 L101 160 80 330 Q-4 387 -91 344Z',L,8)
    p('M-5 136 L91 124 74 320 Q42 351 -32 357Z',R)
    p('M-105 100 L-64 65 55 78 61 116 3 177Z',R,6)
    # Source exposures: clasp249–250, open hands251–252, temples253–262.
    # The pose holds after254; no free-running sinusoid may move the head.
    head_tilt=key(f,(249,.065),(250,.065),(251,-.015),(252,-.04),(253,-.025),(254,0))
    expression='smug' if f<=250 or 253<=f<=254 else 'shut' if f<=252 else 'wow'
    mouth_shape='ee' if f<=254 or f>=261 else 'closed' if f<=257 else 'ah'
    previous_viseme=ink_state.viseme
    ink_state.viseme=mouth_shape
    push(6,0,head_tilt)
    face(expression,.30 if mouth_shape=='ah' else .10,.25,0,0,3)
    pop();ink_state.viseme=previous_viseme
    if f<=250:
        sleeve((84,154),(167,162),(22,119),1,False,'grip',-1.07)
        sleeve((-82,147),(-112,238),(5,154),-1,False,'catch',.94)
        p('M-21 141 Q-14 113 25 100 L39 105 12 129 43 112 Q55 110 53 122 L15 153Z',SK,4)
        p('M6 139 L27 122 M17 144 L39 128',None,2)
        pop()
        return
    u=11 if f<=252 else 0
    for i in [-1,1]:
        w=(i*(94+u),8-u)
        sleeve((84*i,150),(156*i,169),w,i,False,None)
        # Back of a relaxed hand resting against the side of the head.
        push(*w,i*(-.61+u*.044),-i*.86,.86)
        p('M-21 4 L-32 -43 Q-35 -55 -28 -57 L-22 -56 -20 -79 Q-17 -87 -10 -82 L-7 -74 -5 -94 Q1 -100 7 -93 L9 -76 12 -84 Q20 -88 23 -82 L24 -62 27 -68 Q35 -74 39 -62 L35 -21 Q32 -8 17 6Z',SK,4)
        p('M-21 -55 L-14 -31 M-7 -74 L-5 -38 M9 -76 L10 -40 M24 -62 L23 -33',None,2.4)
        pop()
    pop()
def worker(f,x,y,s,kind,flip=1):
    # local ground y=830. Torsion rotates shoulder line about the hip.
    push(x,y,0,s*flip,s)
    phase=f*1.43
    if kind!='climb' and not 335<=f<=345:shadow(0,824,216)
    feet=[((-103,615),(-146,785)),((76,608),(116,785))]
    if kind in ('sweep','mop'):
        z=.83*sin(phase)
        tip=(204+215*z,794);top=(-174-z*56,117)
        def point(t):return (mix(top[0],tip[0],t),mix(top[1],tip[1],t))
        wrists=(point(.185),point(.443))
        actor(0,0,1,f,'idle','mad',turn=-.54,tilt=-.1,legs=feet,arms=[((-149,239),wrists[0],None,0),((109,329),wrists[1],None,0)])
        line(top,tip,18,K);line(top,tip,12,'b3824a')
        push(*tip,-.12*z)
        p('M-104 12 L-88 -45 89 -43 110 18Z','544535',6)
        for j in range(-90,100,13):line((j,-34),(j+4,18),4,'a89671')
        line((-95,-41),(92,-41),22,'352f27');pop()
        for j,w in enumerate(wrists):
            taper([(-149,239),(109,329)][j],w,29,25,L if not j else R)
            hand(*w,.92,'grip',1-2*j,False,1.22)
    elif kind in ('push','tool','drag'):
        # target wrists are fixed in the coordinate system of the load
        a= (.403+.041*sin(phase)) if kind=='push' else .18
        if kind=='tool':
            line((197,110),(285,55),21,'322f2c')
            line((283,52),(344,124),39,'494a47')
        if kind=='drag':
            for i in range(2):
                el(249+i*117,764,58,58,'1d1714',8)
                el(249+i*117,764,32,32,'676869',8)
            p('M195 651 L198 415 412 401 434 701 215 701Z','5c5751',13)
            for j in range(3):line((229,464+68*j),(397,454+68*j),17,'272628')
            line((256,156),(252,516),28,'2a2928')
        near=((130,276),(282,294),'open',1.33);far=((178,224),(300,232),'open',1.31)
        if 303<=f<=305:
            near=((142,303),(292,338),'open',1.65);far=((156,276),(298,329),'open',1.53)
        if kind=='tool':
            near=((146,274),(192,159),'grip',.32);far=((174,156),(212,100),'grip',.2)
        if kind=='drag':near=((140,238),(239,144),'grip',.44)
        sidebody(0,0,1,1,False,.23,0,near,far,[((-99,627),(-210,780)),((113,611),(69,780))],a,'mad')
    elif kind=='climb':
        z=sin(phase)
        if f<290:
            for xx in [-167,110]:
                line((xx,-872),(xx,25),25,'272521')
                line((xx,-872),(xx,22),9,'846744')
            for r in range(-680,-20,130):line((-167,r),(110,r),12,'342c25')
        if f>=335:
            # Hook palms around the upper lip while the knees swing.
            rail=290 if f<339 else 361
            h=(rail-y)/s
            grip=[((-148,32),(-153,h+15),'grip',0),((143,16),(104,h+10),'grip',0)]
        else:grip=[((-156,34),(-174,-165+35*z),'grip',0),((134,29),(99,-206-28*z),'grip',0)]
        actor(0,0,1,f,'back','back',tilt=.065*z,legs=[((-116,524+61*z),(-137,692+28*z)),((174,416-45*z),(144,580-77*z))],arms=grip)
    elif kind=='run':
        sidebody(0,0,1,1,False,.1,0,((-185,252),(-326,156),'grip',-1),((205,195),(302,24),'grip',.32),[((-103,607),(-339,518)),((248,520),(272,770))],.32,'mad')
    elif kind=='reach':
        actor(0,0,1,f,'back','back',lean=.27,tilt=.19,arms=[((-183,37),(-244,-112),'grip',0),((132,194),(120,362),'grip',pi)])
        line((-204,-75),(-345,-544),27,'392d2c');line((-204,-75),(-345,-544),14,'bf9e66')
        line((-398,-512),(-291,-577),53,'222124')
    elif kind=='low':
        sidebody(0,156,1,1,False,.24,0,((132,307),(234,373),'grip',pi/2),((126,274),(235,322),'grip',1.4),[((-72,587),(-212,551)),((149,422),(114,615))],.28,'mad')
    else:actor(0,0,1,f,'back','back',phase=phase,lean=.07*sin(phase))
    pop()
def redmontage(f):
    # Exposure chart (frame, x head pivot, height, scale, technique, direction)
    cues=[(263,341,470,.284,'sweep',1),(266,366,468,.301,'sweep',-1),(268,404,456,.195,'mop',-1),(271,385,457,.19,'back',1),(273,285,464,.105,'push',1),(276,305,461,.103,'mop',1),(279,459,470,.213,'sweep',1),(281,464,467,.232,'mop',1),(284,98,452,.135,'reach',-1),(286,253,397,.144,'climb',1),(288,251,377,.142,'climb',1),(290,268,477,.182,'reach',1),(292,278,481,.192,'reach',1),(294,95,459,.108,'back',-1),(296,274,462,.102,'low',1),(298,457,490,.196,'low',-1),(300,271,467,.137,'push',-1),(303,138,453,.279,'push',-1),(306,205,461,.099,'push',-1),(308,326,464,.133,'push',-1),(310,304,467,.127,'low',1),(312,289,466,.121,'low',-1),(314,366,473,.133,'low',1),(315,158,470,.146,'drag',-1),(317,322,466,.132,'low',1),(320,386,465,.154,'low',1),(322,194,467,.092,'tool',1),(325,226,466,.081,'mop',1),(327,35,464,.117,'tool',-1),(330,554,448,.433,'tool',-1),(332,48,462,.113,'drag',1),(335,189,328,.128,'climb',1),(337,213,201,.119,'low',1),(339,220,244,.082,'tool',1),(343,224,383,.108,'climb',1),(346,235,469,.087,'low',1),(349,282,465,.092,'reach',-1),(352,171,483,.078,'low',1),(354,155,466,.085,'tool',1),(357,187,463,.092,'mop',1),(359,150,466,.144,'run',1),(361,158,471,.128,'low',1),(364,157,472,.141,'low',1)]
    a,x,y,s,k,d=[q for q in cues if q[0]<=f][-1]
    if f in (361,362,363,364):return
    worker(f,x+(f-a)*(9 if k=='run' else 1)*d,y+1.7*sin(f),s,k,d)
def duo(f,voice=None):
    t=f-367
    z=key(t,(0,0),(8,.123),(15,.43),(22,.79),(29,1),(37,.79),(45,.55))
    actor(414+t*.53,478,.64+.0016*t,f,'lean','smug',turn=-.79,tilt=-.09,blink=.99 if t in (11,12,31) else 0,lean=.04)
    r=key(t,(0,0),(10,.36),(17,.52),(27,.91),(37,1),(46,.86))
    near=((-114,281),(mix(-22,68,z),mix(423,252,z)),'hang' if t<9 else 'open',.19+z*.95)
    far=((103,249),(92+131*r,405-251*r),'hang' if t<16 else 'open',.18+.65*r)
    sidebody(104+t*.502,473+4*sin(t*.42),.694,1,True,.106-.2*z,mouth(t) if voice is None else voice,near,far,[((-57,602),(-50,782)),((94,602),(91,779))],.03+.064*r,'squint' if t>17 else 'doubt')
def finale(f):
    t=ease((f-587)/3);a=ease((f-591)/8);xx=165+62*a;xx2=371-26*a
    s=.366; yy=408
    shadow(xx,713,52);shadow(xx2,712,52)
    for x,d,g in [(xx,1,False),(xx2,-1,True)]:
        contact=(276,468-33*sin(pi*t))
        end=((contact[0]-x)*d/s-10,(contact[1]-yy)/s+14)
        z=ease((f-582)/5)
        start=(125 if g else -142,201-161*z if g else 43-80*z)
        b=(mix(start[0],end[0],t),mix(start[1]+18*(1-z),end[1],t))
        near=((mix(122 if g else -188,67,t),mix(94,272,t)),b,'open' if t<.7 else 'grip',t*.61-.48)
        far=((90,286),(193-136*a,386),'hang',-.22)
        if g:near,far=((32,242),(88,399),'hang',.21),near
        sidebody(x,yy+sin(f*.43)*2,s,d,g,.073,0,near,far,[((-43,595),(-94,787)),((97,606),(114,770))],0,'smile')
