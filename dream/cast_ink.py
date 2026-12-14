"""Minh and Bao. Local origin at the nose, right is the positive look direction."""
from cels import group, oval, shape, stroke, line, star, INK, CREAM
from math import atan2, hypot, sin, cos, pi, sqrt

GOLD = 'ffbd29'
TEAL = '147878'
NAVY = '29334a'
SKIN = ('ffbb83','b6654e')
SHADE = ('ea7754','803d3c')
COAT = (GOLD,'f34442')
DARK = ('d86622','ad2941')
HAIR = ('332138','221b30')


def cap(rear):
    shape('-85 -45 Q-91 -133 -8 -135 Q65 -139 76 -67 L72 -43 Q1 -62 -85 -32', TEAL, 5)
    shape('-79 -50 Q-82 -120 -15 -130 Q-55 -118 -47 -53', '239795')
    stroke('-48 -51 Q-56 -117 -9 -132', 2, '105058')
    oval(-7,-135,10,5,'17585f',3)
    if rear:
        shape('-42 -44 Q-38 -79 0 -78 Q38 -77 43 -44',HAIR[0],4)
        shape('-47 -53 L43 -54 L44 -38 L-48 -36','40bfb1',4)
        for x in (-23,-11,1,13):
            oval(x,-46,2.6,2.6,INK)
        return
    shape('-68 -51 Q-18 -78 70 -73 Q106 -72 117 -55 Q110 -48 93 -45 Q34 -62 -68 -38','0e4957',5)
    stroke('-64 -51 Q10 -77 92 -67',3,'5fdbbf')
    with group(18,-98,-.09):
        oval(0,0,21,20,CREAM,3)
        shape('3 -16 L-11 2 L-2 2 L-4 15 L12 -4 L4 -4',DARK[0],2)


def mouth(mood, talk, shade):
    if mood == 'shock':
        oval(0,0,10,10+talk*8,'511e33',3)
        oval(1,5+talk*6,6,3,'fb7063')
    elif mood in ('doubt','tired'):
        stroke('-18 4 Q-9 -4 8 -1 L18 1',4)
        if talk > .37:
            shape('-17 3 Q-2 -6 18 1 Q18 13 1 10 Q-15 10 -17 3','6c2437',3)
    elif mood == 'effort':
        shape('-23 3 Q-23 -8 -13 -8 L16 -8 Q26 -8 24 4 Q0 0 -23 6',CREAM,3)
        stroke('-2 -6 L-1 1',2)
    elif mood == 'smirk' and talk < .45:
        stroke('-21 0 Q1 14 25 -6',4)
        stroke('21 -8 L28 -4',2.5,shade)
    else:
        h = 10+talk*16
        shape(f'-26 -5 Q-1 0 27 -9 Q18 {h} 1 {h} Q-17 {h} -26 -5','522137',4)
        shape('-22 -4 Q0 0 24 -7 L20 0 Q4 6 -18 2',CREAM)
        if talk > .4:
            shape(f'-11 {h-5} Q0 {h-14} 12 {h-6} Q4 {h+1} -11 {h-5}','ff8078')


def head(b, mood, look, blink, talk, rear):
    skin, shade, hair = SKIN[b], SHADE[b], HAIR[b]
    oval(-3,-12,85,87,hair,5)
    for side in (-1,1):
        with group(73*side,13,0,side,1):
            oval(0,0,17,20,skin,4)
            stroke('1 -6 Q14 -12 8 6 L4 5',3,shade)
    if rear:
        shape('-73 2 L-72 48 L-54 39 L-36 64 L-21 58 L-10 74 L9 61 L31 71 L48 54 L65 60 L74 4',hair,4)
        cap(True)
        return
    shape('-70 -33 Q-84 22 -55 52 Q-16 82 14 78 Q58 71 73 28 Q78 -8 66 -54 L-43 -66',skin,5)
    shape('-70 -29 Q-74 20 -53 50 Q-15 81 13 75 Q-42 61 -42 26 L-49 -17 L58 -30 L67 -51 L-54 -51',shade)
    shape('-76 -46 L-74 9 L-60 13 L-52 -23 L-34 -37 L-39 -20 Q-1 -22 13 -40 L12 -30 L46 -43 L68 -28 L75 -13 L72 -63',hair,4)
    if b:
        for x,y,r in [(-68,-50,32),(-48,-82,36),(-12,-96,39),(27,-89,36),(60,-68,35),(72,-44,23),(-19,-61,31),(24,-57,32)]:
            oval(x,y,r,r,hair,3)
            stroke(f'{x-r*.77} {y} Q{x-r*.7} {y-r*.8} {x} {y-r*.78}',4,'503048')
        oval(-77,29,6,6,GOLD,2)
        stroke('-70 -1 L-55 5',4)
        stroke('68 -1 L58 4',4)
    else:
        cap(False)
    with group(look*11,0):
        for side in (-1,1):
            with group(33*side,5,.04*side,1-.09*side*look,1):
                oval(0,20,15,5,'ef8b67' if not b else 'a24e45')
                height = (19 if mood=='shock' else 10 if mood in ('doubt','tired') else 16)*(1-blink)
                if height<3 or mood in ('effort','laugh'):
                    stroke('-15 4 Q1 -10 16 3' if mood!='effort' else '-14 -6 L11 2 L-13 6',4)
                else:
                    oval(0,0,16,height,'fffbee',3)
                    oval(6*look,1,8,height*.88,INK)
                    oval(6*look+2,-height*.36,3.1,3.2,'ffffff')
                    stroke(f'-16 -1 Q-13 {-height*1.8} 13 {-height*.69}',3)
                brow = -24 + (7*side if mood=='doubt' else -6 if mood=='shock' else 0)
                with group(0,brow,side*(-.35 if mood=='effort' else .12)):
                    shape('-18 1 Q-4 -9 17 -4 L19 2 Q-5 -1 -17 6',hair,1.6)
                if b:
                    oval(0,1,25,24,None,4.5)
                    stroke('-19 -9 L-13 -16',2.6,CREAM)
                else:
                    for x,y in [(-7,20),(0,23),(6,19)]:
                        oval(x,y,1.7,1.7,'ad513d')
        if b:
            stroke('-8 1 Q0 -4 8 1',5)
        with group(look*6,18):
            shape('-3 -8 L7 1 Q8 6 -4 6',shade)
            stroke('2 -5 L8 2 Q7 6 -2 6',2.4)
        with group(look*5,41):
            mouth(mood,talk,shade)


def segment(start, end, a, b, fill, shadow, width=5):
    dx, dy = end[0]-start[0], end[1]-start[1]
    length = hypot(dx,dy)
    with group(*start,atan2(-dx,dy)):
        def strip(u,v):
            return [(-u,0),(-v,length),(v,length),(u,0)]
        half = width/2
        shape(strip(a+half,b+half),INK)
        for y,r in [(0,a),(length,b)]:
            oval(0,y,r+half,r+half,INK)
        shape(strip(a,b),fill)
        oval(0,0,a,a,fill)
        oval(0,length,b,b,fill)
        shape([(-a,0),(-b,length),(-b*.3,length),(-a*.55,0)],shadow)


def hand(b, kind):
    skin, shade = SKIN[b], SHADE[b]
    if kind in ('palm','point'):
        fingers = [(-17,-39,-.31),(-6,-48,-.08),(6,-44,.08),(17,-34,.24)]
        for i,(x,y,a) in enumerate(fingers):
            if kind=='point' and i!=0:
                continue
            segment((x*.76,-15),(x+y*(-a),y),6.6,5.2,skin,shade,3.4)
        shape('-17 3 Q-27 -8 -21 -25 L-12 -28 L18 -24 Q26 -7 14 5 L11 12 L-12 12',skin,3.5)
        stroke('-15 -19 Q-2 -21 7 -12',2,shade)
        if kind=='point':
            for x in (-5,6,16):
                oval(x,-21,6,10,skin,2.5)
        shape('8 -8 Q15 -29 28 -30 Q38 -29 31 -19 L22 -3 Q16 8 10 8',skin,3)
    else:
        shape('-15 9 Q-26 -2 -22 -22 Q-15 -31 15 -27 Q24 -24 22 -6 L14 9',skin,4)
        for x in (-10,0,10):
            stroke(f'{x} -23 L{x+1} -16',2.2,shade)
        shape('13 1 Q33 -16 17 -21 L-2 -18 Q-6 -9 9 -9',skin,3)
        if kind=='remote':
            shape('-18 -14 L-22 -48 Q-23 -59 -12 -59 L6 -59 Q13 -57 14 -48 L16 -14',NAVY,4)
            oval(-3,-40,8,8,'ff5947',2)
            oval(-5,-43,2,2,CREAM)
            stroke('-7 -56 L-9 -70',5)
            oval(-10,-71,4,4,INK)


def arm(b, side, wrist, kind, angle):
    shoulder = (side*65,128)
    dx, dy = wrist[0]-shoulder[0], wrist[1]-shoulder[1]
    dist = max(1,hypot(dx,dy))
    arc = sqrt(max(0,106**2-(dist*.5)**2))
    # Follow one IK branch through the horizontal to avoid an elbow flip.
    elbow = (shoulder[0]+dx*.5-side*dy/dist*arc,
             shoulder[1]+dy*.5+side*dx/dist*arc)
    segment(shoulder,elbow,30,25,COAT[b],DARK[b])
    segment(elbow,wrist,25,19,COAT[b],DARK[b])
    oval(*elbow,25,25,COAT[b])
    with group(*elbow,atan2(-dx,dy),side,1):
        stroke('18 -8 Q10 -3 15 6',2.2,DARK[b])
    with group(*wrist,atan2(elbow[0]-wrist[0],wrist[1]-elbow[1])):
        shape('-21 -17 L21 -17 L21 4 L-20 4',NAVY if not b else '82223c',3)
        stroke('-17 -10 L16 -10',3,CREAM)
    with group(*wrist,angle,side,1):
        hand(b,kind)


def shoe(b,side):
    with group(0,0,0,side,1):
        shape('-28 -17 L20 -17 Q28 -5 50 0 Q64 6 58 20 L-27 20 Q-32 3 -28 -17',CREAM,5)
        shape('-27 -11 L-8 -11 L2 3 L35 3 L23 10 L-27 9',COAT[b])
        stroke('-26 10 L57 10',3)
        stroke('12 -6 L21 -9',3)


def actor(x,y,scale,b=0,mood='smile',look=.6,tilt=0,blink=0,talk=0,
          hands=None,feet=None,rear=False,lean=0,bob=0,flip=False):
    with group(x,y,0,-scale if flip else scale,scale):
        trousers = '33415a' if not b else '286361'
        for side,(fx,fy) in zip((-1,1),feet or [(-55,575),(62,575)]):
            u,v = side*38,305+bob
            knee = ((fx+u)/2+side*max(0,575-fy)*.65, (fy+v)/2)
            kx,ky = knee
            outline = [(u-38,v-6),(u+38,v-6),(kx+34,ky-12),
                       (kx+31,ky),(kx+36,ky+9),(fx+27,fy-41),
                       (fx+31,fy-28),(fx+29,fy-11),(fx-29,fy-11),
                       (fx-31,fy-29),(fx-26,fy-46),(kx-35,ky+14),
                       (kx-31,ky+4),(kx-36,ky-6)]
            shape(outline,trousers,5)
            shape([(u-36,v),(u-15,v),(kx-12,ky-11),(kx+6,ky-1),
                   (kx-17,ky+5),(fx-12,fy-35),(fx+19,fy-22),
                   (fx-27,fy-22),(fx-23,fy-45),(kx-32,ky+14),
                   (kx-28,ky+4),(kx-33,ky-6)],'20293d' if not b else '1e4149')
            line([(kx+30,ky-2),(kx+13,ky+4)],2.5)
            line([(fx-27,fy-28),(fx+27,fy-23)],3)
            with group(fx,fy):
                shoe(b,side)
        with group(0,305+bob,lean):
            with group(0,-305):
                if hands is None:
                    hands = [(-101,324,'fist',-3),(99,324,'fist',3)]
                for side,h in zip((-1,1),hands):
                    if h[1]>235 or rear:
                        arm(b,side,h[:2],*h[2:])
                shape('-77 119 Q-58 83 -21 85 L24 85 Q64 91 78 116 L74 255 Q87 285 76 319 Q8 336 -77 320 Q-86 293 -74 257',COAT[b],6)
                shape('-73 126 Q-58 153 -52 212 L-37 255 L-58 249 L-38 298 L65 306 L75 316 Q4 332 -75 317 L-72 265 L-64 247',DARK[b])
                shape('-76 300 Q4 312 76 301 L76 321 Q-4 337 -77 322',NAVY,4)
                stroke('-70 312 Q-5 322 71 312',3,CREAM)
                if rear:
                    with group(0,202,0,2):
                        star(0,0,31,CREAM)
                        star(0,0,17,TEAL)
                else:
                    shape('-40 89 L31 90 L20 304 L-15 305',CREAM,3)
                    shape('-42 92 L-18 135 L-55 151 L-66 100',DARK[b],3)
                    shape('40 92 L21 135 L57 150 L65 101',DARK[b],3)
                    stroke('-65 263 L-39 233',4)
                    stroke('64 263 L41 233',4)
                    oval(47,182,18,18,CREAM,3)
                    star(47,182,14,TEAL if not b else DARK[1])
                    for py in (166,202,238,274):
                        oval(-24,py,3,3,INK)
                shape('-27 46 L27 47 L30 99 Q5 128 -28 100',SHADE[b],4)
                with group(0,0,tilt):
                    head(b,mood,look,blink,talk,rear)
                for side,h in zip((-1,1),hands):
                    if h[1]<=235 and not rear:
                        arm(b,side,h[:2],*h[2:])
