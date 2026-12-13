from edit import *
from figure import *
from test import close,rear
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
    # interpolate the moving bottom rail only; preserve stationary details.
    keys=[440,443,446,451,456,461,470]
    if f<446:return advance(f,keys[:2])
    return advance(f,keys[2:])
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
        t=ease((f-141)/20)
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
def opening(f):
    if f<=11:
        a=ease((f-9)/3)
        actor(39,428,.96,f,'back','back',tilt=.048+f*.003,arms=[((-125,266),(-124,408),'hang',0),((109+39*a,281-40*a),(117-53*a,399-283*a),'hang',0)])
    elif f<=35:close(f)
    elif f<=53:rear(f)
    elif f<=68:
        t=f-54
        actor(274,437+4*sin(t*.51),1.12,f,'offer','squint' if t<9 else 'doubt',say(f) if t<10 else 0,turn=-.33,tilt=.084+.05*sin(t*.48),gesture=key(t,(0,-.75),(4,.62),(10,.38),(14,.47)))
    elif f<=85:
        actor(93+59*ease((f-69)/10),563,.705,f,'back','back',tilt=-.099,arms=[((-145,242),(-124,185),None,0),((163,209),(87,117),'grip',-.4)])
    elif f<=117:
        t=f-86;u=ease((t-19)/12)
        actor(282,453+4*sin(.21*t),.951-.07*ease(t/32),f,'cross' if t<4 else 'shrug','shut' if t<6 else 'doubt' if t>23 else 'squint',say(f),turn=-.59+.17*cos(t*.21),tilt=.048*sin(.215*t),blink=blink(t,17),gesture=key(t,(0,-.22),(7,.65),(18,.26),(24,.68),(30,.33)),nod=-u*5)
    elif 141<=f<=184:
        z=.919+(f-141)*.00212
        actor(263,431,z,f,'idle','wow' if f<168 else 'beam',say(f),turn=.016*sin(.21*f),tilt=.017*sin(.19*f),look=key(f,(141,-.71),(150,-.52),(155,.91),(163,0)),brow=1.28*sin(.31*f),blink=blink(f,161,176))
    elif f>=185:
        q=ease((f-185)/5);v=ease((f-190)/4)
        arms=[((i*(113+21*v),264),(i*(125+30*v),356-56*q+112*v),'grip' if v<.6 else 'hang',pi if v<.6 else 0) for i in [-1,1]]
        actor(269,438+9*sin(f*1.1)*(1-v),1.049,f,'idle','effort' if f<195 else 'doubt',0,tilt=.037*sin(f*.62),arms=arms,nod=-8*ease((f-196)/3))
def wide(f):
    z=ease((f-414)/14)
    shadow(286,785,79)
    p('M213 780 L284 780 385 960 345 960Z','15141839')
    actor(261,463+6*sin(f*.43),.369,f,'shrug' if f>422 else 'ask','squint',say(f),turn=-.41,tilt=.16-.15*z,gesture=.3+z*.21,g=True)
    actor(106,533,.412,f,'back','back',tilt=-.27,lean=-.3)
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
    elif 367<=f<=413:duo(f)
    elif 414<=f<=432:wide(f)
    elif 433<=f<=445:remote(f)
    elif 446<=f<=475:
        x=508+(f-446)*.93;shadow(x,600,39)
        actor(x,398,.226,f,'offer' if f<=451 else 'idle','smug',turn=-.36,tilt=-.07)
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
            alpha=alpha.point(lambda x:int(x*ease((f-141)/20)))
        if 186<=f<=192:alpha.save('aux/F%04d-matte.png'%f)
        if 367<=f<=445 or 582<=f<=599:
            sh=alpha.point(lambda v:int(v*.245)).filter(ImageFilter.GaussianBlur(14))
            im.paste((17,13,21),(24,13,1104,1933),sh)
        if 284<=f<=285 or 303<=f<=305:
            d=ImageDraw.Draw(alpha)
            if f>=303:d.polygon([(0,1110),(91,1102),(144,1173),(121,1350),(0,1394)],fill=0)
            else:d.polygon([(0,1015),(298,957),(299,1129),(0,1222)],fill=0)
        im.paste(fg,(0,0),alpha)
    if 335<=f<=345:
        if f<=338:
            d=ImageDraw.Draw(im);d.polygon([(0,568),(1080,580),(1080,628),(0,617)],fill='#4b4947');d.line((0,569,1080,581),fill='#aba5a2',width=5)
        im=glow(im,.31 if f<340 else .096)
    if 359<=f<=367:im=glow(im,key(f,(359,.17),(362,1),(363,1),(367,.4),(368,0)))
    if 589<=f<=597:
        q=im.convert('L').point(lambda i: 226 if i>107 else 12)
        if f in (589,590,591,595,596,597):q=ImageChops.invert(q)
        im=fade(im,q.convert('RGB'),.81)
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
