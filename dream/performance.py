"""Performance in 24 fps, with feet locked to the floor through weight shifts."""
from math import pi, sin, cos
from cast_ink import actor, GOLD, TEAL, NAVY
from cels import group, line, stroke, star, shape, oval, INK, CREAM


def ease(t, a, b):
    u = min(1,max(0,(t-a)/(b-a)))
    return u*u*(3-2*u)


def beat(t,a,b,c,d):
    return ease(t,a,b)-ease(t,c,d)


def blink(t,*times):
    return max((max(0,1-abs(t-i)/2.4) for i in times), default=0)


def voice(t):
    return .55+.45*sin(t*1.16+.7*sin(t*.51))


def gesture(side, amount, x, y, kind='palm', angle=.45):
    # Outward arc keeps the hand clear of the rib cage on the upswing.
    u = amount
    return (side*(99+(x-99)*u+43*sin(pi*u)),323+(y-323)*u,
            kind if u>.35 else 'fist',side*(3.04+(angle-3.04)*u))


def rays(x,y,size):
    if size<=.01:
        return
    with group(x,y,0,size):
        for a in (-.6,0,.6):
            with group(0,0,a):
                shape('12 -4 L50 -11 L48 4 L14 3',GOLD,3)


def opening(f):
    if f<24 or 60<=f<84 or 120<=f<144:
        t=f%60
        actor(91+7*sin(.17*t),632+4*cos(.29*t),1.2,rear=True,
              tilt=.09*sin(.23*t)-.08,lean=.03,
              hands=[gesture(-1,0,0,0),gesture(1,.85*beat(t,1,9,17,24) if f>=60 else 0,173,35,'point',.25)])
    elif f<180:
        i=f//60
        t=f%60-24
        up=beat(t,1,10,26,35)
        snap=beat(t,5,10,10,16)
        l=gesture(-1,up if i!=1 else 0,146,32+sin(.3*t)*9,'point' if i==0 else 'palm',-.1 if i==0 else .88)
        r=gesture(1,up if i!=0 else 0,156,62+10*cos(.4*t),'palm',.9)
        actor(267,345,1.26,look=-.7+.95*ease(t,20,23),tilt=(-.18,.19,-.11)[i]*up+.055*sin(.47*t),
              blink=blink(t,5,27),mood=('doubt','shock','tired')[i] if t<28 else 'smirk',
              talk=voice(t) if 6<t<27 else 0,hands=[l,r],lean=.035*sin(.23*t),bob=6-12*snap+3*sin(.26*t))
    elif 216<=f<252:
        t=f-216
        up=beat(t,4,12,24,35)
        jump= max(0,1-((t-14)/8)**2)
        squash=beat(t,0,5,5,9)+beat(t,19,23,23,30)
        actor(268,358-65*jump,.92,mood='shock' if t<7 else 'laugh' if t<18 else 'smile',
              talk=voice(t),blink=blink(t,6,21),tilt=.13*cos(t*.26),
              hands=[gesture(s,up,177,-31,'fist',.45) for s in (-1,1)],
              feet=[(-56-30*jump,575-54*jump),(62+18*jump,575-12*jump)],bob=30*squash)
        rays(401,252,up)
        star(118,351,27*up,CREAM)
    elif 252<=f<276:
        t=f-252
        actor(290,367,1.18,mood='shock' if t<10 else 'tired',look=.08,
              blink=blink(t,9),tilt=.08*ease(t,9,16),bob=25*ease(t,7,14),
              hands=[gesture(s,1-ease(t,0,10),140,186) for s in (-1,1)])


def broom(t, x, floor, scale):
    # Grip points, handle and contact patch share one rigid transform.
    angle=.37+.32*sin(t*pi/9)
    ax, ay=87,136
    reach=(595-ay)/cos(angle)
    end=ax+reach*sin(angle)
    actor(x,floor-595*scale,scale,mood='effort',tilt=.12,look=1,
          hands=[(ax,ay,'fist',.35),(ax+125*sin(angle),ay+125*cos(angle),'fist',.7)],
          feet=[(-93,575),(86,575)],bob=10+8*sin(t*pi/9))
    with group(x,floor-595*scale,0,scale):
        with group(ax,ay,-angle):
            shape([(-6,-88),(6,-88),(6,reach-22),(-6,reach-22)],'ba8054',3)
        with group(end,595):
            shape('-60 0 L-52 -38 L48 -38 L61 0','c99b67',4)
            shape('-58 -26 L-54 -48 L53 -48 L58 -26',TEAL,4)
            for i in range(-4,5):
                line([(i*11,-19),(i*12,-2)],2,INK)
            for i in range(7):
                u=(t*.067+i*.27)%1
                oval(48+u*135,-12-60*sin(pi*u),13*(1-u),9*(1-u),'f4d5a3')


def work(f):
    if f<348:
        t=f-312
        u=ease(t,7,16)
        actor(256,414,1.02,look=.9-1.5*ease(t,4,8),tilt=.21-.31*u,
              mood='tired' if t<8 else 'smirk' if t<14 else 'smile',
              blink=blink(t,7),talk=voice(t)*u,bob=20-25*u,
              hands=[gesture(-1,u,127,-32,'point',.02),gesture(1,0,0,0)])
        rays(83,252,beat(t,10,15,24,29))
    elif f<405:
        i=(f-348)//19
        t=(f-348)%19
        broom(t+3*i,[128,254,124][i],[830,681,595][i],[.51,.34,.22][i])
    elif f<444:
        t=f-405
        u=beat(t,0,8,24,37)
        actor(248,474,.39,mood='laugh',hands=[gesture(s,u,163,-50,'palm',.35) for s in (-1,1)],
              bob=14*sin(.33*t))
        for j in range(9):
            r=beat(t,3+j,8+j,14+j,27+j)
            if r>0:
                star(55+j*54,413+91*sin(j*2.6),r*(13+j%3*5),CREAM)


def friends(f):
    t=f-456
    if f<504:
        u=beat(t,4,15,33,46)
        actor(133,344,.88,b=1,look=.94,mood='doubt' if t<24 else 'shock',
              blink=blink(t,7,37),talk=voice(t) if 6<t<39 else 0,
              lean=.047*sin(t*.15),tilt=-.08+.22*u,
              hands=[gesture(-1,u*.62,135,90),gesture(1,u,167,75+12*sin(.41*t),'palm',1.2)])
        actor(413,375,.83,flip=True,look=.82,mood='smirk',tilt=.15-.24*ease(t,34,44),
              blink=blink(t,14,39),bob=3*sin(.27*t),
              hands=[gesture(-1,0,0,0),gesture(1,ease(t,35,47),134,80,'remote',.16)])
    elif f<528:
        t=f-504
        click=beat(t,8,12,12,17)
        actor(380,353,1.48,mood='smirk',look=-.82,tilt=-.08,blink=blink(t,12),
              hands=[(-154,106+12*click,'remote',-.23-.18*click),gesture(1,0,0,0)])
        rays(174,382,.85*beat(t,11,14,14,21))
    elif 636<=f<672:
        t=f-636
        actor(120,391,.85,b=1,mood='shock' if t<19 else 'doubt',look=1,
              tilt=-.2*ease(t,7,18),talk=voice(t),blink=blink(t,8),
              hands=[gesture(-1,0,0,0),gesture(1,beat(t,0,10,25,35),124,28,'point',-.08)])
        actor(405,412,.81,flip=True,mood='smirk',look=.92,blink=blink(t,15),bob=4*sin(.2*t))
    elif f>=672:
        t=f-672
        u=beat(t,7,19,25,38)
        recoil=beat(t,19,23,23,31)
        x=148+u*7-recoil*6
        # Mirrored fist centres meet at the middle at frame 691.
        reach=(270-x)/.87-27
        for b in (1,0):
            actor(x if b else 540-x,377,.87,b=b,flip=not b,look=.85,
                  mood='laugh' if t>19 else 'smile',tilt=.09*sin(.29*t),
                  talk=voice(t),blink=blink(t,16),bob=5*sin(.36*t),
                  hands=[gesture(-1,0,0,0),(101+(reach-101)*u,323-201*u,'fist',3.08-1.51*u)])
        r=beat(t,17,20,21,29)
        if r:
            for j in range(8):
                with group(270,482,j*pi/4):
                    shape([(0,-30),(-6,-31-r*44),(6,-31-r*44)],GOLD,2)


def draw(f):
    if f<276:
        opening(f)
    elif 312<=f<444:
        work(f)
    elif 456<=f<528 or f>=636:
        friends(f)
