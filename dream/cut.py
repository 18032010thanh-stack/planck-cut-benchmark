"""Camera moves, floor contacts, lettering and sound layback, 24 fps."""
import os
import subprocess
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageChops
import numpy as np

SIZE = (1080,1920)
# Opening and ending sit on the same 120 BPM grid as the music.
EDIT = [
    (0,7),(24,24),(60,45),(84,60),(120,80),(144,100),
    (180,135),(216,175),(252,194),(276,220),(312,255),
    (348,265),(367,299),(386,318),(405,332),(420,343),(438,366),
    (456,395),(504,440),(528,446),(576,489),(600,540),(612,574),
    (624,555),(636,423),(672,588),(720,None)
]
LINES = [
    (2,24,'Nhà trong mơ?'), (27,58,'Chật quá!'),
    (86,118,'Ai lau hết nổi?'), (146,178,'Vẫn thiếu gì đó…'),
    (184,215,'Khoan đã.'), (217,251,'Đúng nó rồi!'),
    (257,274,'Ơ…'), (279,309,'Một đống sắt vụn?'),
    (315,346,'Một đống tiềm năng!'),
    (458,501,'Cậu mua cả cái KHO?!'),
    (505,527,'Xem này.'),
    (549,599,'Hai xe.'), (637,671,'Mà có MỘT giường?'),
    (674,719,'Ai bảo tối nay ngủ?')
]
FONT = 'shared/fonts/Montserrat_700Bold.ttf'
BLUR = Image.Resampling.BICUBIC


def ramp(t):
    t = min(1,max(0,t))
    return t*t*(3-2*t)


@lru_cache(12)
def plate(key):
    with Image.open(f'plates/{key}.png') as im:
        img = im.convert('RGB')
    img = ImageEnhance.Color(img).enhance(1.16)
    img = ImageEnhance.Contrast(img).enhance(1.07)
    return img


def shutter(f):
    # Interpolate the actual bottom edge of the roller shutter in camera space.
    keys=[446,451,456,461,467,475]
    v=446+29*ramp((f-529)/39)
    i=next((j for j,k in enumerate(keys[1:]) if k>=v),4)
    lower,upper=keys[i:i+2]
    a,b=plate(lower),plate(upper)
    if v==lower or v==upper:
        return a if v==lower else b
    t=(v-lower)/(upper-lower)
    # Only the shutter moves. A travelling matte keeps the cars below it sharp.
    diff=ImageChops.difference(a,b).convert('L')
    rows=np.asarray(diff)[:,a.width//6:a.width*5//6].mean(axis=1)
    changed=np.where(rows>max(12,rows.max()*.26))[0]
    if len(changed)<3:
        return Image.blend(a,b,t)
    y=int(changed[-1]*(1-t)+changed[0]*t)
    frame=a.copy()
    frame.paste(b.crop((0,y,b.width,b.height)),(0,y))
    return frame


def camera(f):
    index=max(i for i,(start,_) in enumerate(EDIT) if start<=f)
    start,key=EDIT[index]
    end=EDIT[index+1][0]
    t=(f-start)/(end-start)
    if key==446:
        bg=shutter(f)
    else:
        bg=plate(key)
    if start in (60,120,180) and f-start<6:
        prev=plate({60:36,120:45,180:80}[start])
        shift=int(bg.width*ramp((f-start+1)/6))
        pan=Image.new('RGB',bg.size)
        pan.paste(prev,(-shift,0))
        pan.paste(bg,(bg.width-shift,0))
        bg=pan.filter(ImageFilter.GaussianBlur(8*np.sin(shift*np.pi/bg.width)))
    if start==348 and f>=358:
        bg=plate(283)
    if start==504 and f>=515:
        bg=plate(445)
    if start==576 and f>=588:
        bg=plate(516)
    wide = start in (0,60,120,180,276,576,600,612,624)
    scale=1+(.13 if wide else .038)*ramp(t)
    if start==528:
        scale=1.08-.08*ramp(t)
    if start==276:
        scale=1.2-.2*ramp(t)
    x=(bg.width-bg.width/scale)*(.36+.21*t)
    y=(bg.height-bg.height/scale)*.5
    return bg.resize(SIZE,BLUR,box=(x,y,x+bg.width/scale,y+bg.height/scale))


def contacts(bg,f):
    anchors=[]
    if 216<=f<252:
        anchors=[(268,904,114,15)]
    if 348<=f<405:
        i=(f-348)//19
        anchors=[([128,254,124][i],[830,681,595][i],[62,42,28][i],8)]
    if 405<=f<444:
        anchors=[(248,706,54,8)]
    if 456<=f<504:
        anchors=[(133,867,114,17),(413,869,108,16)]
    if 636<=f<672:
        anchors=[(120,897,107,16),(405,894,102,16)]
    if f>=672:
        anchors=[(148,895,106,16),(392,895,106,16)]
    if anchors:
        mask=Image.new('L',SIZE)
        draw=ImageDraw.Draw(mask)
        for x,y,w,h in anchors:
            draw.ellipse((2*(x-w),2*(y-h),2*(x+w),2*(y+h)),fill=92)
            for s in (-1,1):
                cx=x+s*w*.47
                draw.ellipse((2*(cx-.3*w),2*y-h,2*(cx+.3*w),2*y+h),fill=147)
        bg.paste((22,16,30),(0,0,*SIZE),mask.filter(ImageFilter.GaussianBlur(11)))


@lru_cache(3)
def cel(key):
    with Image.open(f'cels/{key:03}.png') as im:
        return im.convert('RGBA').resize(SIZE,Image.Resampling.LANCZOS)


@lru_cache(100)
def lettering(text,size,title):
    font=ImageFont.truetype(FONT,size)
    box=font.getbbox(text)
    w,h=box[2]-box[0]+76,box[3]-box[1]+56
    img=Image.new('RGBA',(w,h))
    d=ImageDraw.Draw(img)
    if title:
        d.rounded_rectangle((4,9,w-4,h-1),radius=25,fill='#231d2d')
        d.rounded_rectangle((4,1,w-4,h-11),radius=25,fill='#ffcb36',outline='#231d2d',width=6)
    d.text((38-box[0],23-box[1]),text,font=font,
           fill='#231d2d' if title else 'white',stroke_width=0 if title else 10,stroke_fill='#231d2d')
    return img


def frame(f):
    bg=camera(f)
    contacts(bg,f)
    if f<180 or 216<=f<276 or 312<=f<444 or 456<=f<528 or f>=636:
        fg=cel(f//2*2)
        bg.paste(fg,(0,0),fg)
    if 439<=f<=455:
        bg=Image.blend(bg,Image.new('RGB',SIZE,'#fff9de'),.95*ramp((f-439)/16))
    if f<23:
        label=lettering('NHÀ TRONG MƠ',84,True).rotate(3,BLUR,expand=True)
        bg.paste(label,((1080-label.width)//2,218-round(96*(1-ramp(f/5)))),label)
    for start,end,text in LINES:
        if start<=f<end and start>2:
            img=lettering(text,74 if len(text)<17 else 64,False)
            y=1360-round(14*ramp((f-start)/3))
            bg.paste(img,((1080-img.width)//2,y),img)
    return bg


if __name__=='__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise SystemExit('The release edit runs on GitHub Actions')
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920',
         '-r','24','-i','-','-i','score.wav','-c:v','libx264','-crf','16','-preset','fast',
         '-pix_fmt','yuv420p','-c:a','aac','-b:a','224k','-movflags','+faststart','Dream-House.mp4']
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
        for f in range(720):
            img=frame(f)
            process.stdin.write(img.tobytes())
        process.stdin.close()
        if process.wait()!=0:
            raise RuntimeError('Encoder failed')
    subprocess.run(['ffmpeg','-v','error','-xerror','-i','Dream-House.mp4','-f','null','-'],check=True)
    subprocess.run(['ffmpeg','-v','error','-i','Dream-House.mp4','-vf','fps=2,scale=144:256,tile=10x6',
                    '-frames:v','1','-q:v','2','review.jpg'],check=True)
