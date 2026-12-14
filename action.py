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
def rear(f):
    """Measured back view through the fast house transition at frames 39–42.

    Frames 36–38 hold, frame 40 still shows the small house, frame 41 shows the
    incoming house, and 42 reaches the wider composition. Head squash follows
    this perspective change without changing the character identity.
    """
    if f<42:
        x=key(f,(36,38),(38,38),(39,42),(40,57),(41,73))
        y=key(f,(36,449),(38,449),(39,463),(40,512),(41,566))
        s=key(f,(36,.85),(39,.85),(40,.74),(41,.64))
        hs=(key(f,(36,1),(39,1),(40,1.05),(41,1.10)),key(f,(36,1),(39,1),(40,.92),(41,.94)))
        ho=(0,key(f,(36,0),(39,0),(40,-8),(41,-15)));elbow=151
    else:
        x=key(f,(42,83),(45,87),(49,98),(53,102))
        y=key(f,(42,599),(45,599),(49,590),(53,589))
        s=.600;hs=(key(f,(42,1.10),(45,1.10),(53,1.03)),key(f,(42,.94),(45,.94),(53,.88)))
        ho=(0,0);elbow=key(f,(42,137),(45,137),(49,153),(53,180))
    actor(x,y,s,f,'back','back',tilt=-.065,
          arms=[((-118,236),(-117,275),None,0),((elbow,181),(93,141),None,0)],head_scale=hs,head_offset=ho)
    # The far fingers rest on the opposite shoulder, following the sleeve.
    if f<49:
        push(x,y,0,s)
        p('M76 127 Q87 118 100 123 L118 137 125 153 117 152 108 139 117 153 108 150 98 139 105 150 97 145 86 140 77 141Z',SK,3.2)
        pop()
def opening(f):
    if f<=11:
        # The source holds a hanging rear arm on1–9, then folds it behind
        # the torso on10–11. Its hand never rises toward the head here.
        # One measured push-in carries the held drawing through the shot.
        zoom=1+.0047495396857398335*(f-6)
        fx,fy=271.3495259063556,469.982650814619
        x=fx+(9-fx)*zoom;y=fy+(437.8087630841291-fy)*zoom;s=.96*zoom
        elbow,wrist=((109,290),(117,445)) if f<=9 else ((131,285),(135,378))
        # The tucked-hand view is attached at this wrist and drawn before
        # the oversized sleeve; the cuff occludes its palm and folded fingers.
        actor(x,y,s,f,'back','back',tilt=0,arms=[((-125,266),(-124,408),'hang',0),(elbow,wrist,'tucked_rear',0 if f<=9 else -.18)],breath_scale=0,face_profile='rear_opening',hand_scale=1 if f<=9 else .72)
    elif f<=35:close(f)
    elif f<=53:rear(f)
    elif f<=68:
        t=f-54
        actor(287,438+4*sin(t*.51),1.147,f,'offer','squint' if t<9 else 'doubt',say(f) if t<10 else 0,turn=-.33,tilt=.084+.05*sin(t*.48),arms=[((-171,219+9*cos(t*.51)),(-165,96+30*cos(t*.53)),'palm',-.33-.4*sin(t*.43)),((123,265),(154,405),'hang',-.1)])
    elif f<=85:
        # Measured rear portrait in the second house swap. The source holds a
        # large foreground actor, then changes composition at79–80.
        x=key(f,(69,120),(70,109),(72,142),(74,154),(78,153),(79,95),(80,83),(82,93),(85,92))
        y=key(f,(69,621),(70,625),(72,630),(74,635),(78,638),(80,634),(85,637))
        s=.85
        actor(x,y,s,f,'back','back',tilt=-.099,arms=[((-118,230),(-118,273),None,0),((145,161),(92,117),None,0)],head_scale=(1,.87),breath_scale=0)
        push(x,y,0,s)
        p('M77 101 Q90 95 105 103 L120 117 123 130 115 128 106 114 116 129 107 127 97 114 106 127 96 122 86 117 77 117Z',SK,3.1)
        pop()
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
            elbows=[(-130,230),(130,230)];kind='hang'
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
        before=ink_state.viseme;ink_state.viseme='frown' if f>=196 else ''
        actor(x,y,s,f,'idle','grit' if f<196 else 'smug',0,arms=arms,head_scale=hs,head_offset=(0,(head_y-y)/s),breath_scale=0,hood_profile='open_fold')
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
