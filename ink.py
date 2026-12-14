"""Analytic ink rig. Half-HD model coordinates. Draw order is also occlusion order."""
from math import *
import re, functools
import cairocffi as cr
from PIL import Image
K='060206';W='fffeff'
SK='e8b1a2';SH='d9998b';BR='c27f55';BS='a35f43'
R='bb0804';L='ce2815';B='8a0007';G='5c892d';GL='719d3e';GB='39571e'
def begin(w=1080,h=1920):
    global ctx,surf
    surf=cr.ImageSurface(cr.FORMAT_ARGB32,w,h);ctx=cr.Context(surf);ctx.scale(w/540,h/960)
    ctx.set_line_cap(cr.LINE_CAP_ROUND);ctx.set_line_join(cr.LINE_JOIN_ROUND)
def finish():
    surf.flush()
    b,g,r,a=Image.frombytes('RGBa',(surf.get_width(),surf.get_height()),bytes(surf.get_data())).convert('RGBA').split()
    return Image.merge('RGBA',(r,g,b,a))
def push(x=0,y=0,a=0,s=1,t=None):
    ctx.save();ctx.translate(x,y);ctx.rotate(a);ctx.scale(s or 0.0001,(s if t is None else t) or 0.0001)
def pop():ctx.restore()
@functools.lru_cache(200)
def col(c):return [int(c[i:i+2],16)/255 for i in (0,2,4)]+[int(c[6:8],16)/255 if len(c)==8 else 1]
def paint(c,w,k):
    if c:
        ctx.set_source_rgba(*col(c));ctx.fill_preserve()
    if w:ctx.set_source_rgba(*col(k));ctx.set_line_width(w);ctx.stroke()
    else:ctx.new_path()
@functools.lru_cache(1024)
def parse(path):
    return [(q,list(map(float,re.findall(r'[-.0-9]+',nums)))) for q,nums in re.findall('([MLCQZ])([^MLCQZ]*)',path)]
def p(path,c=None,w=0,k=K):
    ctx.new_path()
    for op,v in parse(path):
        if op=='Z':ctx.close_path()
        if op=='M':ctx.move_to(*v[:2]);v=v[2:]
        if op in ('M','L'):
            for j in range(0,len(v),2):ctx.line_to(*v[j:j+2])
        if op=='C':
            for j in range(0,len(v),6):ctx.curve_to(*v[j:j+6])
        if op=='Q':
            for j in range(0,len(v),4):
                x,y=ctx.get_current_point();a,b,d,e=v[j:j+4]
                ctx.curve_to((x+2*a)/3,(y+2*b)/3,(d+2*a)/3,(e+2*b)/3,d,e)
    paint(c,w,k)
def el(x,y,rx,ry,c=K,w=0,k=K):
    if min(rx,ry)<=0:return
    push(x,y,0,rx,ry);ctx.new_path();ctx.arc(0,0,1,0,tau);pop();paint(c,w,k)
def line(a,b,w,c=K):
    ctx.move_to(*a);ctx.line_to(*b);paint(None,w,c)
def mix(a,b,t):return a+(b-a)*t
def sat(t):return min(1,max(0,t))
def ease(t):t=sat(t);return t*t*(3-2*t)
def key(f,*keys):
    if f<=keys[0][0]:return keys[0][1]
    for (i,a),(j,b) in zip(keys,keys[1:]):
        if f<=j:return mix(a,b,ease((f-i)/(j-i)))
    return keys[-1][1]
def eye(side,mood,blink,look,brow):
    # in local coordinates, outer corner to the left
    push(0,0,0,-side,1)
    if mood=='skeptical':
        # The raised far brow and compressed near lid are a paired expression,
        # not two mirrored angry eyebrows. Side is anatomical, before yaw.
        if side==1:
            p('M-28 -23 L-20 -30 Q-15 -31 -5 -28 L22 -23 Q25 -19 21 -18 L-15 -23 -28 -20Z',K)
            if blink>.86:p('M-26 -2 Q-7 8 23 -2 Q10 8 -10 7 Q-23 6 -26 -2Z',K)
            else:p('M-26 -4 Q-12 -8 19 -5 Q27 -5 22 0 L10 1 Q6 9 -12 8 Q-25 7 -26 -4Z',K)
        else:
            p('M-29 -16 L-19 -24 Q1 -24 26 -17 L29 -12 Q7 -13 -23 -12Z',K)
            if blink>.86:p('M-28 -2 Q-8 9 25 -2 Q11 8 -11 8 Q-24 7 -28 -2Z',K)
            else:
                p('M-28 -4 Q-15 -9 24 -4 L25 0 12 2 Q3 9 -15 7 Q-26 7 -28 -4Z',K)
                p('M-26 10 Q-7 5 20 14 L9 16 Q-5 9 -26 14Z',K)
        pop();return
    if mood=='grit':
        # One joined brow/closed-lid wedge in the strained source exposure.
        p('M-28 -14 L-18 -25 -8 -23 23 -5 28 -11 27 7 1 -1 Q-13 -5 -27 7 Q-23 -5 -12 -8Z',K)
        pop();return
    arch= -4 if mood in ['wow','beam','shut','gasp'] else 0
    push(0,arch-brow, .24 if mood in ('mad','squint','doubt','effort') else (-.15 if mood in ('shut','wow','gasp') else .04))
    if mood in ('mad','squint','effort'):
        p('M-26 -17 L-21 -25 -13 -26 22 -23 Q28 -20 23 -15 L-15 -19Z',K)
    else:p('M-27 -14 Q-13 -35 14 -29 Q23 -29 20 -22 C2 -23 -7 -24 -27 -11Z',K)
    pop()
    if mood in ('shut','effort') or blink>.86:
        p('M-23 -3 C-20 6 11 4 21 -6 Q16 13 -14 9 Q-23 8 -23 -3Z',K)
        if mood=='effort':p('M-21 -6 L18 1 -21 6',None,4)
    elif mood in ('squint','mad','doubt','smug'):
        p('M-23 0 Q-18 -8 14 -5 Q25 -4 21 1 L11 2 Q10 9 3 10 L-14 9 Q-22 7 -21 1Z',K)
        if side==1 or mood=='mad':p('M-21 10 Q-7 4 14 11 Q-4 9 -21 14Z',K)
    else:
        op=1-blink
        if mood in ['wow','gasp','beam']:op*=1.3
        push(0,1,0,1,op)
        p('M-23 1 Q-24 -6 -13 -8 Q4 -11 18 -8 Q26 -7 22 1 Q13 -4 -23 1Z',K)
        el(-side*look*4,1,17.7,10.1,K)
        p('M-21 14 Q-13 6 17 9 L21 13 Q7 10 -21 14Z',K)
        if mood!='calm':
            el(-side*look*6-side*2,1,6.5,4.5,W);el(-side*look*6+side*4,4,2.7,1.7,W)
        pop()
    pop()
viseme=''
FACE_PROFILES={
    'skeptical_close':dict(fringe=18,crown=0,hair_width=1.055,eyes='skeptical',mouth_y=1),
    'skeptical_threequarter':dict(fringe=15,crown=-3,hair_width=1,hair_left=-112,hair_right=80,eyes='skeptical',mouth_y=-3),
    'relaxed_threequarter':dict(fringe=15,crown=-3,hair_width=1,hair_left=-94,hair_right=80,eyes='relaxed',mouth_y=-3),
    'bright_front':dict(fringe=12,crown=0,hair_width=1,eyes=None,mouth_y=0),
}
def face(mood,op,turn,blink,look,brow,green=False,profile=None):
    skin=BR if green else SK;sh=BS if green else SH
    spec=FACE_PROFILES.get(profile,{})
    if mood=='back':
        if profile=='rear_opening':
            # S01 rear three-quarter view: short crown, a tall exposed skin
            # band and the small right ear. The generic back view stays intact.
            p('M-81 -5 L118 14 115 64 Q111 87 103 100 Q75 100 43 81 L18 73 -4 68 -38 42 -78 25Z',skin,7)
            p('M-84 -78 Q-41 -99 43 -99 L104 -59 Q126 -41 129 -20 L121 28 Q66 7 17 6 L-78 6Z','2b1711',9)
            p('M-81 -74 Q-42 -94 39 -94 L99 -57 Q61 -72 36 -55 L12 7 -78 1Z','351d17')
            p('M114 23 Q104 24 101 44 Q100 52 103 50 Q111 36 114 23Z',skin,2.7)
            p('M109 29 Q104 39 103 46',None,1.4)
            return
        p('M-73 -35 L-64 67 Q-36 99 0 98 Q47 100 69 67 L75 -35Z',skin,5)
        p('M-81 -77 L-46 -115 51 -115 86 -77 74 13 Q29 31 -68 22Z','2b1711',7)
        p('M-76 -76 L-43 -109 23 -110 -6 -73 -13 20 -66 18Z','351d17')
        return
    if turn<0:push(0,0,0,-1,1);flip=True;look=-look;turn=-turn
    else:flip=False
    u=turn
    push(0,0,0,1-.1*u,1)
    for side in (-1,1):
        if side==1 and u>.56:continue
        push(side*74,12+u*6,0,side,1)
        p('M-6 21 Q14 33 15 1 Q17 -16 -4 -9Z',sh,5);pop()
    push(0,0,0,1,.99)
    path=f'M-76 -60 L76 -63 72 21 {68+u*5} 63 Q{42+u*28} 85 {15+u*40} 96 Q{u*42} 103 {-14+u*39} 96 Q{-29+u*22} 91 {-64+u*7} 65 L-73 -1Z'
    p(path,skin,6)
    p(f'M-70 -40 L72 -63 69 19 {65+u*5} 62 Q{43+u*28} 80 {15+u*40} 93 L{u*42} 96 L{16+u*25} 44 {4+u*32} 38 Q{4+u*32} -18 {14+u*26} -33Z',sh)
    if green:
        p('M-71 9 Q-98 0 -84 -73 Q-74 -121 -10 -116 C70 -118 98 -96 78 -44 L68 -29 4 -43 Q-10 -46 -16 -29 Q-30 -12 -70 -15Z','20100e',7)
        p('M-73 -86 Q-52 -115 22 -107 Q80 -103 79 -62 Q14 -96 -73 -86','28140e')
    else:
        # The hero has a tall, angular crown. The old short crown changed his
        # silhouette in every close shot even when the jaw was correctly placed.
        fr=spec.get('fringe',0);cr=spec.get('crown',0)
        hl=spec.get('hair_left',-81);hr=spec.get('hair_right',87)
        push(0,0,0,spec.get('hair_width',1),1)
        p(f'M-72 -20 L{hl} -91 -45 {-130-cr} Q0 {-132-cr} 49 {-129-cr} L{hr} -91 75 -12 68 -14 66 {-43-fr} {21+u*23} {-47-fr} {1+u*32} {-39-fr} {-18+u*22} {-47-fr} -64 {-45-fr} -66 -16 -72 -17Z','2a1711',7)
        p(f'M{hl+4} -89 L-43 {-125-cr} 26 {-126-cr} {u*24} -87 {u*30} {-45-fr} {-18+u*20} {-51-fr} -67 {-49-fr} -69 -24Z','361e18');pop()
    for side in (-1,1):
        skeptical=spec.get('eyes')=='skeptical'
        offset=(8 if side==1 else -3) if skeptical else 0
        push(31*u+side*(35-7*u)+offset,2 if skeptical else 3,0,(1-(.47 if side>0 else .05)*u)*(1.12 if skeptical else 1),.92 if skeptical else 1)
        eye(side,'skeptical' if skeptical else 'smug' if spec.get('eyes')=='relaxed' else mood,blink,look,brow*(1 if side==-1 else .63));pop()
    push(u*44,0,0,1-.24*u,1)
    if u>.39:p('M2 18 L7 33 Q6 41 -6 42',None,1.5)
    p('M-12 42 Q-1 45 10 42 Q2 50 -12 42',K)
    push(0,54+spec.get('mouth_y',0),0, .87 if green else 1,1)
    if viseme=='s06_open':
        # S06's measured open-teeth exposure; source mouth state, not an
        # inferred phoneme or a change to the shared speech defaults.
        p('M-36 -7 Q-7 -11 32 -6 Q43 -1 32 15 Q8 25 -27 15 Q-40 10 -36 -7Z','33070f',4.5)
        p('M-30 -5 Q-5 -8 28 -4 Q34 1 26 7 Q6 13 -25 6 Q-32 3 -30 -5Z',W)
        p('M-13 16 Q0 12 16 16 Q0 20 -13 16Z','de6972')
    elif viseme=='s06_teeth':
        p('M-38 -7 Q-8 -11 32 -6 Q43 -2 35 12 Q9 24 -27 15 Q-40 10 -38 -7Z','33070f',4.5)
        p('M-32 -5 Q-7 -8 29 -4 Q36 0 30 8 Q8 18 -25 10 Q-34 5 -32 -5Z',W)
    elif viseme=='s06_narrow':
        p('M-29 1 Q-4 -5 27 -1 Q32 1 26 5 Q3 12 -25 8 Q-31 6 -29 1Z','33070f',3.2)
        p('M-25 1 Q-4 -2 24 0 L20 3 Q0 7 -22 5Z',W)
    elif viseme=='half_ah':
        p('M-23 -1 Q-6 -5 23 0 L26 4 Q5 17 -18 8 Q-22 5 -23 -1Z','33070f',3.4)
        p('M-18 0 Q-4 -2 18 1 L12 3 Q0 5 -16 2Z',W)
        p('M-8 9 Q1 5 12 9 Q0 12 -8 9Z','dc6770')
        p('M-12 21 Q0 27 14 20',None,2)
    elif viseme=='grin':
        p('M-40 -8 Q-23 -4 -6 -3 Q18 -2 35 -9 Q44 -12 43 2 Q43 17 12 21 Q-20 24 -37 12 Q-43 6 -40 -8Z','33070f',4.5)
        p('M-34 -5 Q-7 3 35 -5 Q39 5 28 10 Q2 19 -23 10 Q-34 6 -34 -5Z',W)
        p('M-25 12 Q0 19 24 12',None,1.6,'9f8881')
    elif viseme=='flat_closed':
        # A held neutral closure: slight curvature, without a sad corner drop.
        p('M-27 4 Q-3 0 27 4',None,4)
    elif viseme=='frown':
        p('M-35 8 Q-30 -8 -11 -9 Q5 -8 34 6 M-35 1 L-36 10 M34 1 L36 10',None,3.8)
        p('M-15 13 Q1 7 17 13',None,2)
    elif viseme=='closed':
        p('M-29 -2 Q-5 7 30 -1 M-10 9 Q0 6 13 9',None,3.3)
    elif viseme=='oo':
        el(2,4,14,10+op*6,'350d0b',4)
        p('M-7 8 Q2 4 10 10 Q0 16 -7 8Z','e07970')
    elif viseme=='ee':
        p('M-36 -6 Q-7 -10 31 -6 Q41 0 31 14 Q7 21 -28 14 Q-39 10 -36 -6Z','33070f',4.5)
        p('M-30 -5 Q-4 -8 28 -5 Q32 -2 27 4 Q3 10 -29 4Z',W)
        p('M-13 14 Q2 10 15 14 Q1 18 -13 14Z','d96069')
    elif viseme=='ah':
        # An open speaking mouth retains the upper teeth and lower tongue. It
        # must also work with the bright eyes used on "It's perfect".
        push(0,2,0,1,.73+op*.48)
        p('M-33 -7 Q-8 -11 30 -6 Q40 2 25 16 Q1 27 -26 15 Q-40 8 -33 -7Z','33070f',4.5)
        p('M-28 -6 Q-5 -8 27 -5 L24 0 Q1 6 -25 0Z',W)
        p('M-16 15 Q-1 9 16 15 Q1 21 -16 15Z','de6972');pop()
    elif mood=='grit':
        p('M-43 -8 Q-43 -23 -30 -17 Q-8 -4 2 -5 Q16 -6 32 -17 Q44 -23 43 -8 L42 14 Q42 23 30 19 Q0 11 -31 18 Q-44 22 -43 -8Z',K)
        p('M-31 -14 Q-13 -1 1 -1 Q17 -1 32 -14 Q38 -6 28 1 Q36 5 32 15 Q1 11 -31 15 Q-36 8 -28 2 Q-36 -3 -31 -14Z',W)
        p('M-13 25 Q0 20 15 25',None,1.8)
    elif mood=='effort':
        p('M-45 -7 Q-46 -21 -32 -14 Q-4 1 32 -14 Q46 -21 45 -6 L44 13 Q44 23 29 19 Q0 12 -33 19 Q-45 23 -45 10Z',K)
        p('M-33 -10 Q-3 3 33 -10 L29 -2 36 1 28 6 32 14 Q2 8 -31 14 L-27 7 -35 2 -28 -1Z',W)
        p('M-32 2 L-9 3 M15 3 L33 1 M-14 24 Q0 20 17 24',None,1.8)
    elif mood in ('doubt','mad','gasp') and op<.1:p('M-23 5 Q-3 0 25 5',None,4.3)
    elif mood in ('smug','calm','wow') and op<.1:
        p('M-30 -4 Q-22 6 24 0 L32 -5 M-29 -5 L-29 0 M32 -6 L33 0',None,3.3)
        p('M-12 14 Q0 9 14 14 Q0 12 -12 14',K)
    elif mood=='gasp' or (op>.59 and mood!='beam'):
        push(0,5,0,.51+op*.16,.58+op*.65)
        p('M-29 -5 Q-8 -2 27 -6 Q34 7 20 15 Q1 25 -23 12Z','2f0811',4)
        p('M-21 -3 Q-5 1 21 -3 L18 2 Q-2 7 -18 2Z',W);p('M-14 13 Q-3 7 14 14 Q-1 19 -14 13','df777e');pop()
    else:
        push(0,3,0,1.05-op*.24,.90+op*.68)
        p('M-36 5 Q-42 -11 -28 -10 Q-13 -7 17 -9 C36 -12 41 -5 35 6 Q29 15 -6 14 Q-34 14 -36 5Z','33070f',5.5)
        p(f'M-30 -7 Q-2 -4 26 -7 Q36 -6 30 {2-6*op} Q25 {8-9*op} -23 {4-8*op} Q-33 3 -30 -7Z',W)
        if op<.46:p('M-26 3 Q0 9 29 4 Q27 12 -5 11 Q-29 11 -26 3Z',W)
        else:p('M-17 9 Q-4 4 14 10 Q-5 14 -17 9Z','e46a76')
        pop()
    pop();pop();pop();pop()
    if flip:pop()
def hand(x,y,a=0,kind='palm',side=1,g=False,s=1):
    c=BR if g else SK;h=BS if g else SH
    push(x,y,a,side*s,s)
    if kind=='s06_palm_near':
        # Adjacent extended fingers, opposed thumb and a relaxed palm.
        # These four S06 views do not replace the shared S04 cup drawings.
        p('M-16 10 Q-35 0 -40 -21 L-55 -61 -46 -69 -42 -75 -30 -83 -10 -54 Q-1 -39 6 -38 L5 -65 16 -69 23 -39 Q29 -16 12 9Z',c,3.8)
        p('M-46 -69 L-21 -33 -11 -17 M-49 -50 L-38 -58 M-39 -32 L-26 -40',None,2.8)
    elif kind=='s06_palm_far':
        # More upright oblique view of the same relaxed hand anatomy.
        p('M-16 9 Q-38 3 -42 -23 L-52 -68 -41 -76 -25 -43 -37 -88 -23 -100 -5 -64 Q0 -49 6 -47 L5 -82 20 -84 27 -51 Q32 -19 17 8Z',c,3.8)
        p('M-37 -88 L-24 -76 M-46 -58 L-32 -66 M-33 -40 L-17 -48 -5 -20',None,2.8)
    elif kind=='s06_cup_near':
        # Palm-visible cup: an open thumb opposes three grouped curled
        # finger contours. The previous closed fist was the wrong view.
        p('M-15 8 Q-34 2 -41 -18 L-50 -44 -50 -65 -40 -66 -39 -78 -26 -77 Q-25 -60 -14 -46 L0 -39 5 -35 -3 -65 10 -72 23 -44 Q32 -22 16 7 Q0 14 -15 8Z',c,4)
        p('M-40 -66 L-34 -49 -43 -46 -42 -30 M-39 -78 L-26 -77 -23 -61 -34 -60 M-34 -49 Q-24 -48 -21 -31 L-18 -17 M-21 -31 Q-7 -36 -5 -17 L-5 -8',None,2.8)
    elif kind=='s06_cup_far':
        # Back/edge cup with curled knuckles; not the former two upright
        # prongs. Fixed drawn view and connected wrist, never a pixel warp.
        p('M11 10 Q25 8 27 -10 L22 -30 17 -44 Q14 -48 11 -41 L8 -23 5 -59 Q2 -69 -6 -64 L-12 -59 -11 -40 -18 -72 Q-22 -83 -29 -76 L-29 -48 -32 -88 Q-32 -99 -40 -95 L-46 -72 -43 -42 Q-39 -17 -15 7 Q0 16 11 10Z',c,4)
        p('M8 -23 Q4 -37 5 -52 M-11 -40 L-16 -65 M-29 -48 L-33 -77',None,2.8)
    elif kind in ('cup','cup_tucked','cup_upright'):
        # Three-quarter palm-up question: fingers curl together around the
        # palm, with the thumb opposing them. This is not a camera-facing fan.
        if kind=='cup_tucked':
            p('M-17 9 Q-35 0 -40 -28 L-44 -61 -34 -75 -22 -76 -16 -65 -7 -72 4 -64 10 -42 21 -27 27 -4 Q18 15 -17 9Z',c,4)
            p('M-41 -52 L-23 -60 -15 -49 -29 -24 M-15 -49 L-5 -37 -15 -18 M6 -31 L15 -17 -1 -3',None,3)
        else:
            push(0,0,0,.74 if kind=='cup_upright' else 1,1)
            p('M-17 9 Q-42 -1 -53 -30 Q-65 -54 -67 -84 L-53 -85 -49 -64 -37 -39 -33 -24 -38 -57 -25 -66 -14 -52 -4 -30 -8 -53 -26 -75 -14 -84 1 -73 20 -49 29 -24 28 -4 Q21 12 9 13Z',c,4)
            p('M-65 -69 L-50 -71 M-48 -57 Q-48 -35 -34 -22 M-36 -53 L-22 -57 -17 -42 -14 -22 M-5 -51 Q-10 -31 2 -14',None,2.8)
            p('M-19 3 Q2 12 20 3 Q11 -8 7 -23 L1 -14Z',h)
            pop()
    elif kind in ('explain','explain_far'):
        # Oblique palm-up: four grouped, relaxed fingers and an opposed thumb.
        # It can rotate into a low conversational gesture without changing view.
        push(0,0,0,.82 if kind=='explain_far' else 1)
        p('M-12 -10 Q8 -27 23 -38 L29 -70 Q33 -79 39 -75 L40 -50 35 -32 Q48 -32 71 -49 Q81 -55 84 -48 L65 -30 90 -43 Q98 -45 97 -37 L76 -19 96 -28 Q106 -28 100 -19 L76 -2 Q47 18 20 16 L-8 11Z',c,3.4)
        p('M65 -30 L47 -15 M76 -19 L56 -5 M23 -38 Q28 -20 42 -12 M9 5 Q29 11 47 5',None,2.2)
        pop()
    elif kind=='loose_down':
        # Long foreshortened fingers in the foreground of the low conversation
        # pose; the thumb remains opposed instead of merging into a mitten.
        p('M-20 -10 L20 -9 Q28 14 30 28 L60 49 48 68 24 55 Q13 76 22 106 L39 136 22 163 Q2 150 -18 119 Q-33 92 -33 56 L-25 20Z',c,3.5)
        p('M24 55 Q1 61 0 85 Q1 115 21 140 M-16 55 Q-21 94 8 132',None,2.6)
    elif kind in ('edge','palm_up'):
        # Side view of a relaxed explanatory palm. The grouped fingers have
        # visible joints, and the thumb opens into the palm instead of growing
        # from the outside of the wrist.
        p('M-18 10 Q-39 0 -45 -21 L-61 -61 -50 -69 -30 -39 -46 -77 -34 -84 -14 -50 Q-7 -37 0 -39 L2 -66 15 -67 22 -34 Q27 -11 13 9Z',c,3.8)
        p('M-57 -51 L-45 -58 M-40 -62 L-29 -69 M-46 -29 L-32 -38 -19 -18 M-18 0 Q-3 9 12 3',None,2.8)
        p('M-33 -33 L-19 -18 -10 0 Q-25 -7 -33 -33Z',h)
    elif kind=='flat':
        p('M-15 8 L-20 -19 -18 -57 Q-17 -71 -10 -69 L-5 -32 -6 -76 Q-3 -85 3 -78 L7 -33 10 -72 Q15 -79 20 -71 L20 -28 25 -48 Q32 -55 36 -46 L31 -9 15 8Z',c,3.6)
        p('M-7 -28 L-1 -9 M7 -30 L12 -11 M20 -28 L22 -13',None,2)
    elif kind=='gesture':
        p('M-20 11 Q-38 -10 -38 -28 L-46 -64 Q-45 -72 -38 -68 L-25 -42 -32 -78 Q-29 -86 -23 -80 L-10 -47 -14 -86 Q-12 -95 -5 -90 L4 -48 6 -75 Q10 -84 17 -76 L21 -32 Q29 -52 39 -47 Q46 -42 36 -29 L27 -6 Q24 5 16 12Z',c,4)
        p('M20 -32 Q10 -20 15 -5 Q3 -24 20 -32 M-22 -36 Q-4 -32 6 -37',h,1.8)
        p('M-20 4 Q1 15 20 4',None,2.7)
    elif kind=='soft_down':
        # Relaxed fingers in the foreground: the palm and thumb are wider
        # than the edge-on hanging hand, while the four fingers remain distinct.
        p('M-28 -11 L27 -10 Q38 6 35 30 L34 49 Q30 56 23 50 L21 28 17 69 Q14 80 7 75 L5 34 0 73 Q-4 82 -10 75 L-11 32 -19 69 Q-24 76 -30 69 L-27 27 -36 57 Q-43 62 -43 52 L-36 17Z',c,3.8)
        p('M-29 16 L-27 42 M-12 22 L-11 48 M5 23 L6 49 M21 22 L23 40',None,2,h)
    elif kind=='tucked_rear':
        # Rear view under an oversized hoodie cuff. The palm and folded
        # fingers are inside the sleeve; its lower thumb/knuckle edge is seen.
        # arm() draws this view before the sleeve, so the cuff really occludes it.
        p('M-14 -18 L13 -14 Q23 -6 27 2 L34 15 Q27 23 13 27 L15 14 Q15 6 10 -1Z',c,3)
        p('M16 13 L25 17',None,1.7,h)
    elif kind=='hang':
        p('M-18 -7 L18 -5 23 31 14 35 6 17 Q0 28 12 52 L3 60 -5 56 -16 42 -21 17Z',c,3)
        p('M-15 19 L-9 41 2 55 -3 53 -13 40Z',h)
        p('M-11 31 Q-11 45 3 57',None,1.8)
    elif kind=='point':
        p('M-16 2 L-19 -26 -17 -42 -14 -75 Q-11 -84 -4 -78 L0 -46 9 -46 14 -40 Q27 -41 26 -27 L27 -9 12 3Z',c,3.5)
        p('M0 -44 L1 -27 M13 -38 L13 -26 M23 -28 Q12 -31 0 -20',None,2)
    elif kind=='grip':
        p('M-20 3 L-27 -23 Q-22 -51 -11 -48 L3 -52 22 -45 29 -28 19 -4 10 2Z',c,4)
        p('M-18 -38 L-15 -25 Q-4 -19 0 -27 L0 -44 M0 -29 Q12 -18 14 -27 L13 -41 M-23 -20 Q-3 -26 8 -13',None,2.5)
    elif kind=='spread':
        p('M-16 2 L-28 -29 -38 -56 Q-40 -65 -33 -63 L-18 -43 -28 -83 Q-26 -90 -20 -86 L-6 -51 -11 -89 Q-8 -98 -1 -91 L8 -53 10 -84 Q14 -90 20 -83 L23 -32 34 -49 Q41 -51 41 -43 L31 -19 15 2Z',c,3.2)
        p('M24 -32 Q9 -24 13 -12 M-17 -36 L-8 -30',None,2)
    else:
        p('M-18 3 Q-37 -10 -38 -32 L-40 -72 Q-37 -81 -29 -76 L-24 -67 -22 -79 Q-15 -88 -9 -79 L2 -50 17 -39 14 -67 Q20 -74 26 -67 L34 -31 Q32 -10 16 4Z',c,4)
        p('M-35 -55 Q-21 -65 -17 -52 L-11 -39 Q-3 -48 5 -38 L14 -18 Q13 -13 6 -12 L-8 -18 -19 -23 -30 -35Z',h)
        p('M-24 -66 L-17 -50 M-34 -54 Q-18 -64 -12 -38 L-8 -23 M-11 -38 Q-1 -49 6 -35 L14 -17 M16 -39 Q23 -28 19 -19',None,2.8)
    pop()
def taper(a,b,ra,rb,c,rounded=True):
    dx=b[0]-a[0];dy=b[1]-a[1];d=hypot(dx,dy)
    push(*a,atan2(dy,dx))
    ctx.move_to(0,-ra);ctx.line_to(d,-rb)
    if rounded:ctx.arc(d,0,rb,-pi/2,pi/2)
    else:ctx.curve_to(d+rb*.24,-rb*.5,d+rb*.24,rb*.5,d,rb)
    ctx.line_to(0,ra);ctx.arc(0,0,ra,pi/2,pi*1.5);ctx.close_path();paint(c,0,None);pop()
def arm(a,e,b,side,g,kind,rot,front=False,hand_scale=1):
    skin=BR if g else SK;colr=G if g else (L if side<0 else R)
    if kind=='tucked_rear':hand(*b,rot,kind,-side,g,hand_scale)
    for outer in [True,False]:
        d=5 if outer else 0;c=K if outer else colr
        if g:
            taper(a,e,40+d,24+d,c)
            taper(e,b,24+d*.69,16+d*.68,K if outer else skin,False)
            mid=(mix(a[0],e[0],.58),mix(a[1],e[1],.58))
            if not outer:taper(a,mid,40,34,K,False)
            taper(a,mid,39+d,31+d,c,False)
        else:
            taper(a,e,36+d,33+d,c)
            taper(e,b,33+d,29+d,c,False)
    if not g:
        if side>0:
            taper((e[0]+8,e[1]),(b[0]+10,b[1]-3),9,4,L,False)
        else:
            taper((e[0]-7,e[1]),(b[0]-7,b[1]),10,7,R,False)
    if kind and kind!='tucked_rear':
        if not g and kind!='hang':el(*b,29,21,K)
        hand(*b,rot,kind,-side,g,(.94 if g else 1)*hand_scale)
def leg(a,e,b,side,back=False,profile=None):
    c='616063' if side>0 else '777679'
    widths=(48,49,49) if profile=='relaxed_hoodie' else (45,38,36)
    for d,v in [(5,K),(0,c)]:
        taper(a,e,widths[0]+d,widths[1]+d,v)
        taper(e,b,widths[1]+d,widths[2]+d,v,False)
    push(*b,0,side,1)
    p('M-31 -6 Q-3 3 29 -12 Q46 9 63 16 Q73 18 70 34 Q64 47 -29 41 Q-40 37 -31 -6Z','e9e6de',4.8)
    p('M-32 30 Q33 38 69 28 M26 2 L14 13 M36 9 L23 18',None,2.2,'655f62')
    pop()
def actor(x,y,s,f=0,pose='idle',mood='smile',op=0,turn=0,tilt=0,blink=0,look=0,brow=0,g=False,phase=0,gesture=0,lean=0,arms=None,legs=None,nod=0,head_scale=(1,1),head_offset=(0,0),breath_scale=1,face_profile=None,hood_profile=None,hand_scale=1,torso_profile=None):
    push(x,y,0,s)
    back=mood=='back'
    breath=sin(f*.123)*2.8*breath_scale
    hip=434
    if pose=='run':
        hip=414
        # Contact foot stays on the ground, heel of passing leg lifts.
        legs=[((i*48+i*92*sin(phase),584+26*i*cos(phase)),(i*56+i*138*sin(phase-.44),764+18*abs(sin(phase))-104*max(0,i*cos(phase-.44)))) for i in (-1,1)]
        if back:
            legs=[((i*57,598+20*i*sin(phase)),(i*61,768-105*max(0,i*sin(phase)))) for i in (-1,1)]
    if not legs:legs=[((-64,620),(-86,804)),((66,623),(81,804))]
    if pose=='lean':legs=[((-90,611),(-147,761)),((55,613),(44,805))]
    for i,(e,b) in enumerate(legs):leg(((i*2-1)*43,hip-9),e,b,i*2-1,back,torso_profile)
    s06_cross=torso_profile in ('s06_cross_first','s06_cross_hold')
    s06_cloth=torso_profile=='s06_hoodie' or s06_cross
    if torso_profile=='relaxed_hoodie':
        p('M-70 407 L-84 491 -2 478 91 488 105 425Z','6b696a')
    else:p('M-89 414 L-85 485 -4 467 76 480 89 411Z','6b696a')
    push(0,420,lean);push(0,-420+breath)
    a=[(-91,157),(91,157)]
    if not arms:
        arms=[((-133,279),(-159,411),'hang',.08),((130,287),(151,411),'hang',-.06)]
        if pose in ('offer','shrug','ask','present'):
            for j,side in enumerate((-1,1)):
                if j==1 and pose=='offer' or j==0 and pose=='present':continue
                if pose in ('present','ask'):
                    arms[j]=((side*136,274),(side*(247+gesture*14),216+gesture*16),'palm',side*(.92+.26*gesture))
                else:
                    arms[j]=((side*171,245+gesture*12),(side*(145+gesture*18),116+gesture*26),'palm',side*(.28+gesture*.54))
        if pose=='lean':arms=[((-123,292),(-98,382),'grip',pi*.77),((132,287),(114,441),'hang',.1)]
        if pose=='back':arms=[((-112,284),(-112,408),'hang',0),((120,284),(115,411),'hang',0)]
        if pose=='cross':arms=[((-151,257),(-65,228),None,0),((146,266),(61,229),None,0)]
        if pose=='head':arms=[((-172,170),(-109,12),'spread',.49),((177,170),(107,11),'spread',-.49)]
        if pose=='run':arms=[((-136-15*sin(phase),252),(-127-24*sin(phase),287-73*sin(phase)),'grip',pi),((141+12*sin(phase),251),(139+24*sin(phase),287+73*sin(phase)),'grip',pi)]
    for j,(e,b,kind,r) in enumerate(arms):arm(a[j],e,b,j*2-1,g,kind,r,hand_scale=hand_scale)
    if s06_cloth:
        # Long hoodie hem below the unchanged hip434/leg guides. This is
        # clothing coverage, not elongation of the spine or limb skeleton.
        d=77 if s06_cross else 50
        push(10 if s06_cross else 5,0)
        p(f'M-92 123 Q-16 92 92 123 L118 187 96 258 90 {429+d} C77 {472+d} -73 {472+d} -91 {430+d} L-95 269 -119 184Z',G if g else R)
        p(f'M-92 126 L-31 110 14 166 C-22 234 4 {365+d} -19 {453+d} Q-81 {450+d} -87 {425+d} L-91 263 -112 169Z',GL if g else L)
        p(f'M-96 242 L-90 {425+d} C-73 {472+d} 74 {472+d} 90 {429+d} L95 239 M-92 123 L-50 106 M50 105 L92 123',None,9)
        pop()
    elif torso_profile=='relaxed_hoodie':
        # A held three-quarter hoodie view: the hem descends toward the far
        # pocket and the loose trousers remain underneath it. The head/neck
        # transform is unchanged; this is not a whole-figure stretch.
        p('M-92 123 Q-16 92 102 123 L127 187 111 258 104 442 C92 486 14 482 -70 423 L-74 269 -119 184Z',G if g else R)
        p('M-92 126 L-31 110 14 166 C-22 234 16 370 5 458 Q-51 454 -65 419 L-74 263 -112 169Z',GL if g else L)
        p('M-75 242 L-70 423 C14 482 92 486 104 442 L110 239 M-92 123 L-50 106 M50 105 L102 123',None,9)
    else:
        p('M-92 123 Q-16 92 92 123 L118 187 96 258 90 429 C77 472 -73 472 -91 430 L-95 269 -119 184Z',G if g else R)
        p('M-92 126 L-31 110 14 166 C-22 234 4 365 -19 453 Q-81 450 -87 425 L-91 263 -112 169Z',GL if g else L)
        p('M-96 242 L-90 425 C-73 472 74 472 90 429 L95 239 M-92 123 L-50 106 M50 105 L92 123',None,9)
    if not back:
        nt=min(57,57+head_offset[1])
        if s06_cross:
            hx=head_offset[0]
            p(f'M{-40+hx} {nt+5} L-24 111 Q-2 137 15 139 Q39 130 57 109 L{38+hx} {nt}Z',BR if g else SK,5)
        elif hood_profile=='open_fold':
            p(f'M-40 {nt+5} L-39 111 Q-17 137 0 139 Q24 130 42 109 L38 {nt}Z',BR if g else SK,5)
        else:
            p(f'M-40 {nt+5} L-39 114 1 164 42 109 38 {nt}Z',BR if g else SK,5)
            p('M-32 113 L30 112 0 174Z',K)
    else:
        # Keep the neck connected when the back-view head is foreshortened.
        nt=min(58,58+head_offset[1])
        p(f'M-39 {nt} L-39 119 42 119 40 {nt}Z',BR if g else SK,4)
    if g and back:
        p('M-54 80 L-57 108 Q-5 94 56 108 L49 79Z',GL,4)
    elif g:
        p('M-46 76 L-62 99 -39 160 -26 133 2 163 -36 105Z',G,4)
        p('M41 80 L57 100 58 147 36 134 8 163 39 107Z',G,4)
    elif back:
        p('M-85 108 Q-50 88 2 91 L77 99 83 124 Q51 182 -9 187 Q-62 178 -84 140Z',L,6)
        p('M-79 131 Q-29 160 73 123 Q50 177 -9 180 Q-55 171 -79 131Z',R)
        p('M-73 135 Q-28 165 62 132 M-59 108 L-31 105',None,2.8,B)
    elif hood_profile=='open_fold':
        # The hood wraps around the neck in soft asymmetric folds. The dark
        # opening is a narrow slit, not a large flat triangle on the chest.
        push(turn*28+(15 if s06_cross else 0),0)
        p('M-44 76 Q-64 76 -78 92 Q-83 107 -72 138 Q-52 158 -3 174 L-11 133 Q-37 116 -44 76Z',L,4)
        p('M44 78 Q66 77 82 94 L76 127 Q53 154 -3 174 L9 131 Q39 114 44 78Z',R,4)
        p('M-25 116 Q-11 128 -5 149 L-3 172 7 144 15 124 Q1 132 -25 116Z',B)
        p('M-11 134 L-3 160 6 134Z',K)
        pop()
    else:
        p('M-46 75 L-80 91 -76 134 Q-51 159 0 176 L-9 123 Q-43 107 -46 75Z',L,4)
        p('M44 78 L82 95 78 134 Q52 156 0 176 L10 126 Q43 108 44 78Z',R,4)
        p('M-38 109 L-13 126 0 174 25 123 63 105 39 131 0 177 -27 152 -25 132Z',B)
    cap_kinds=('gesture','cup','cup_tucked','cup_upright','edge','palm_up','s06_palm_near','s06_palm_far','s06_cup_near','s06_cup_far')
    if arms and any(b[2] in cap_kinds for b in arms):
        for side,item in zip((-1,1),arms):
            if item[2] in cap_kinds:
                push(0,0,0,side,1)
                p('M87 149 Q126 170 140 211 L91 249 81 202Z',(G if side>0 else GL) if g else (R if side>0 else L))
                p('M95 239 Q103 220 116 205',None,5)
                pop()
    if pose=='cross':
        if s06_cross:push(-3 if torso_profile=='s06_cross_first' else -18,-11 if torso_profile=='s06_cross_first' else -23)
        p('M-166 219 L30 164 Q75 159 79 208 L-129 289 Q-188 312 -183 253 Q-182 231 -166 219Z',L,10)
        p('M-101 204 Q-112 176 -66 176 L59 172 Q90 173 110 209 L74 225Z',SK,4)
        p('M47 177 Q77 184 87 204 M63 179 Q91 190 96 204',None,3)
        p('M-54 161 C-103 146 -127 219 -82 236 L108 307 Q170 326 177 268 Q187 206 120 213Z',R,10)
        p('M-52 167 Q-96 157 -96 203 L-80 220 111 296 Q159 311 171 266 Q177 225 117 218Z',L)
        if s06_cross:pop()
    push(turn*6+head_offset[0],breath+nod+head_offset[1],tilt,head_scale[0],head_scale[1])
    face(mood,op,turn,blink,look,brow,g,face_profile)
    pop();pop();pop();pop()
