"""Independent montage exposures. Foot/contact locations in 270 by 480 screen space."""
import sys
if hasattr(sys.modules['__main__'],'out') and hasattr(sys.modules['__main__'],'draw'):
    from __main__ import p,flat,detail,out,RED,INK,SKIN,HAIR,DARK,GREY,SHADE,LIGHT
else:
    from cels import p,flat,detail,out,RED,INK,SKIN,HAIR,DARK,GREY,SHADE,LIGHT

def line(d,c,w=1.65): p(d,c,w)
def sole(d): line(d,'#c1bdb8',1.3)
def skin(d): line(d,SKIN,1.15)

def gaze():
    skin('M-10 10 L-9 22 Q-5 29 0 30 L8 25 L10 21 Q16 18 11 15 L10 10Z')
    flat('M9 13 L10 18 L7 24 L0 29 L-4 27 L5 24Z',SHADE)
    line('M-10 17 L-12 6 L-7 1 L7 2 L13 7 L11 17 L8 16 L7 12 L0 12 L-3 10 L-9 11Z',HAIR)
    detail('M-8 15 L-3 17 M1 17 L7 17 M-8 18 L-4 19 M2 20 L6 20',1.55)
    detail('M-3 21 L-1 22 M-4 25 Q-1 23 2 25',.85)

def broom(right):
    if not right:
        line('M-13 88 L-17 53 L-7 51 L-4 78 L-6 90Z M-7 51 L5 50 L18 87 L8 92 L-4 69',GREY)
        sole('M-13 86 L-6 86 L-6 93 Q-13 97 -18 92Z M8 89 L17 86 Q22 96 17 99 L11 98Z')
        line('M-10 28 L-17 36 L-21 32 L-25 39 Q-22 51 -14 45 L-15 55 Q-7 60 4 56 L11 34 L6 26Z',RED)
        flat('M-13 46 L-3 48 L4 43 L3 55 Q-5 58 -14 54Z',DARK)
        line('M-24 22 L-22 21 L-7 90 L-10 90Z','#906247',1)
        line('M-21 90 L1 84 L6 96 L-19 102Z','#534534',1.25)
        detail('M-17 93 L-16 100 M-11 91 L-9 98 M-5 89 L-2 96',.8)
        skin('M-23 37 Q-28 35 -24 30 L-20 29 L-17 34 L-19 37Z')
        skin('M-11 45 L-16 42 Q-22 43 -19 47 L-16 49 L-11 49Z')
        line('M10 32 Q12 42 4 49 Q-1 52 -13 49 L-12 43 L0 42 L4 35',RED)
    else:
        line('M-9 47 L10 51 L12 89 L2 91 L0 65 L-9 86 L-20 83Z',GREY)
        sole('M-20 82 Q-27 94 -19 96 Q-13 97 -9 85Z M2 89 L12 88 Q20 100 11 100 L3 98Z')
        line('M-6 25 Q-15 25 -20 41 L-13 47 L-11 44 L-10 52 L9 57 L13 45 L14 57 L20 56 Q20 27 6 26Z',RED)
        flat('M8 35 L10 45 L8 55 L-5 52 L-7 45Z',DARK)
        line('M-18 37 L52 73 L51 75 L-19 39Z','#996749',.9)
        line('M48 66 L60 69 L59 88 L47 84Z','#755e43',1)
        skin('M12 55 L19 54 Q23 61 17 62 L14 60Z M-6 43 Q-1 42 0 47 L-3 51 L-10 48Z')
        line('M-20 37 Q-21 44 -9 49 L-5 43 L-13 36',RED)
    detail('M-11 28 L-3 36 L8 29 M-10 32 L-6 37',1)
    gaze()

def rear(head=True):
    line('M-11 48 L10 48 L12 90 L2 91 L-2 65 L-8 88 L-20 87Z',GREY)
    sole('M-19 85 L-8 86 L-8 93 L-22 93Z M3 90 L12 89 Q21 97 14 99 L3 97Z')
    line('M-10 25 L-14 27 L-20 52 L-14 55 L-11 44 L-11 57 L10 58 L11 43 L14 47 L20 42 L13 28 L9 25Z',RED)
    flat('M7 33 L10 43 L9 57 L4 56Z',DARK)
    skin('M-10 13 L-9 23 L-6 27 L8 28 L12 15Z')
    line('M-10 18 L-13 6 L-7 1 L8 1 L13 7 L11 18Z',HAIR)
    line('M-13 27 Q-5 21 11 26 L8 35 Q-6 42 -13 27Z',RED,1.1)

def push(near):
    line('M-8 43 L12 43 L23 88 L12 93 L2 60 L-1 91 L-13 91 L-14 69Z',GREY)
    sole('M-13 88 L-2 89 Q-3 100 -19 99 L-20 95Z M12 90 L23 87 Q29 94 23 98 L15 99Z')
    line('M-22 31 L-41 50 L-37 56 L-19 44 L-11 57 Q3 59 15 48 Q9 21 -4 18 L-19 19Z',RED)
    flat('M-18 33 L-7 45 Q2 49 13 42 L14 48 Q2 57 -10 55Z',DARK)
    skin('M-41 49 L-47 52 Q-48 58 -43 59 L-37 55Z M-26 51 L-33 58 L-28 61 L-21 56Z')
    line('M-6 28 L-13 39 L-28 52 L-22 58 L-2 43 L2 34',RED)
    detail('M-18 36 L-6 23 L-3 24',1.25)
    out.append('<g transform="translate(-25 4)">')
    gaze()
    out.append('</g>')

def stride(leap):
    if leap:
        line('M-6 53 L-24 61 L-17 75 L-9 71 L-12 66 L-1 64 L8 80 L31 79 L32 68 L15 68 L8 50Z',GREY)
        sole('M-17 74 L-10 69 L-6 77 L-15 87 L-20 85Z M31 69 L35 66 Q42 67 36 86 L30 82Z')
        line('M8 28 L-1 24 L-18 12 L-24 19 L-10 32 L-8 55 L9 55 L15 45 L13 33Z',RED)
        skin('M-24 18 L-28 10 L-23 7 L-18 13Z')
        detail('M-29 4 L-10 26',2)
    else:
        line('M-11 50 L-22 63 L-39 65 L-39 77 L-15 75 L-4 65 L19 72 L26 92 L37 88 L29 60 L6 48Z',GREY)
        sole('M-38 65 L-42 64 Q-49 66 -46 84 L-39 83Z M26 90 L36 87 Q50 90 45 96 L30 99Z')
        line('M-15 48 L-6 26 L-26 29 L-28 21 L-4 15 L15 23 L20 36 L29 33 L31 41 L15 46 L10 40 L6 57Z',RED)
        skin('M-27 21 L-35 23 L-34 30 L-26 28Z M28 35 L34 29 L39 35 L30 42Z')
        flat('M-14 47 L-2 38 L9 40 L6 55Z',DARK)
    out.append('<g transform="translate(10 0) scale(-1 1)">')
    gaze()
    out.append('</g>')
def work(mode):
    if mode in ('high','pull'):
        line('M-7 51 L8 48 L13 90 L3 93 L0 64 L-16 91 L-26 86Z',GREY)
        sole('M3 91 L12 89 L16 97 L5 99Z M-26 85 L-16 90 L-21 96 L-33 92Z')
        if mode=='high':
            line('M-8 28 L-20 10 L-26 15 L-15 35 L-9 56 L8 58 L18 48 L13 28Z',RED)
            skin('M-26 15 L-30 6 L-23 5 L-20 11Z')
            detail('M-30 1 L-21 15 M-35 6 L-24 0',2)
        else:
            line('M-8 23 L-35 32 L-32 40 L-11 36 L-12 57 L11 54 L12 28Z',RED)
            skin('M-34 31 L-40 31 L-41 40 L-33 40Z')
            detail('M-40 10 L-40 91',2)
            line('M-7 30 L-19 42 L-36 42 L-36 49 L-14 51 L1 37',RED)
        out.append('<g transform="translate(-5 0)">')
    else:
        line('M-12 60 L-27 81 L-15 90 L6 85 L19 87 Q32 68 3 57Z',GREY)
        sole('M-19 86 L-4 86 L-8 95 L-29 95 Q-30 91 -19 86Z M13 85 L21 80 L32 90 Q29 97 14 94Z')
        line('M-4 27 Q-17 29 -20 65 L0 74 L8 58 L21 64 L25 56 L15 47 L13 28Z',RED)
        line('M4 35 L-2 52 L14 58 L12 67 L-12 58 L-9 39',RED)
        skin('M13 57 L20 57 L20 64 L12 65Z')
        detail('M18 53 L25 75 L38 75',2)
        out.append('<g transform="translate(9 7) scale(-1 1)">')
    gaze()
    out.append('</g>')

# Last frame inclusive, drawing, contact x, contact y, height. Negative height mirrors the entire cel.
EXPOSURES=[
(265,'sweep',165,361,141),(267,'cast',178,360,141),
(270,'rear',199,305,80),(272,'rear',191,316,-85),
(275,'pull',145,299,37),(278,'low',148,298,34),
(280,'pull',231,337,117),(283,'low',236,340,-125),
(285,'high',48,335,-109),(289,'jump',127,227,81),
(293,'high',138,280,70),(295,'high',44,300,73),
(297,'push',147,295,-52),(299,'rear',230,304,66),
(302,'push',131,272,52),(305,'car',50,341,119),
(307,'push',97,269,-34),(309,'push',159,278,45),
(311,'low',177,282,45),(314,'rear',132,271,33),
(316,'rear',74,304,85),(319,'push',166,271,-33),
(321,'low',201,297,53),(324,'pull',92,267,-35),
(326,'rear',114,260,27),(329,'pull',22,285,55),
(331,'rear',291,412,198),(334,'pull',28,273,49),
(337,'beam',101,177,59),(338,'low',112,126,49),
(340,'beam',134,175,50),(342,'beam',105,175,42),
(345,'high',112,281,36),(348,'low',118,263,28),
(351,'high',141,260,-29),(353,'low',88,272,33),
(356,'pull',80,267,37),(358,'high',93,261,31),
(361,'run',81,282,55),(362,'run',95,289,-50),(363,'fall',132,290,49),
(365,'white',0,0,0),(366,'low',141,292,50)]

def construction(f):
    if not 263<=f<=366: raise ValueError(f)
    end,kind,x,y,h=next(row for row in EXPOSURES if row[0]>=f)
    if kind=='white': return
    cut=None
    if kind=='car': cut='M0 0 H270 V480 H44 L39 318 L31 285 L0 284Z'
    elif 284<=f<=285: cut='M0 0 H270 V250 L0 262Z'
    elif 290<=f<=293: cut='M0 0 H270 V480 H164 L164 273 L149 260 L130 260 L109 266 L76 265 L50 256 L0 273Z'
    elif f in (294,295): cut='M0 0 H270 V250 L0 260Z'
    elif kind=='beam': cut='M0 0 H270 V143 H0Z M0 159 H270 V480 H0Z'
    elif f in (310,311): cut='M0 0 H270 V262 H0Z'
    if cut:
        out.append(f'<defs><clipPath id="edge{f}"><path d="{cut}"/></clipPath></defs><g clip-path="url(#edge{f})">')
    if kind not in ('beam','jump','high','fall') and f<359:
        out.append(f'<ellipse cx="{x-abs(h)*.04}" cy="{y-abs(h)*.025}" rx="{abs(h)*.25}" ry="{abs(h)*.044}" fill="#231c1a" opacity=".27"/>')
    out.append(f'<g transform="translate({x} {y-abs(h)}) scale({h/100} {abs(h)/100})">')
    if kind in ('sweep','cast'): broom(kind=='cast')
    elif kind=='rear': rear()
    elif kind in ('push','car'): push(kind=='car')
    elif kind in ('run','jump'): stride(kind=='jump')
    elif kind=='fall':
        out.append('<g transform="translate(47 55) rotate(90)">')
        stride(False)
        out.append('</g>')
    elif kind=='beam':
        line('M-10 46 L12 48 L29 69 L23 84 L15 81 L15 71 L3 65 L-4 94 L-16 91Z',GREY)
        sole('M-16 89 L-4 92 L-2 98 L-22 97Z M14 78 L24 80 L31 88 L14 87Z')
        line('M-10 26 L-24 42 L-23 55 L-16 55 L-11 44 L-10 56 L13 58 L14 36 L24 37 L23 28 L5 24Z',RED)
        skin('M-23 53 L-16 54 L-16 60 L-24 60Z M22 28 L31 28 L30 37 L23 37Z')
        gaze()
    else: work(kind)
    out.append('</g>')
    if cut: out.append('</g>')
