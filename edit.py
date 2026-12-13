from PIL import Image, ImageFont, ImageDraw, ImageFilter
import os,subprocess,functools
import imageio_ffmpeg as ff
from ink import *
@functools.lru_cache(20)
def banner(title):
    im=Image.new('RGBA',(1120,120)); d=ImageDraw.Draw(im)
    font=ImageFont.truetype('fonts/Lilita.ttf',78)
    d.text((560,60),title,font=font,fill='black',stroke_width=1,anchor='mm')
    im=im.crop(im.getbbox())
    w=round(48*im.width/im.height)
    a=Image.new('RGBA',(w+32,86));d=ImageDraw.Draw(a)
    d.rounded_rectangle((0,0,w+31,85),10,'#fbff03')
    a.alpha_composite(im.resize((w,51),Image.Resampling.LANCZOS),(16,17))
    return a
@functools.lru_cache(50)
def subtitle(sub):
    font=ImageFont.truetype('fonts/Montserrat.ttf',49)
    font.set_variation_by_axes([800])
    a=Image.new('RGBA',(1080,104));d=ImageDraw.Draw(a)
    d.text((542,55),sub,font=font,anchor='mm',stroke_width=6,stroke_fill='#00000090',fill='black')
    d.text((540,51),sub,font=font,anchor='mm',stroke_width=5,stroke_fill='#0b0408',fill='white')
    return a
def titlecard(im,title,sub):
    if title:
        b=banner(title);im.paste(b,((1080-b.width)//2,284),b)
    if sub:
        a=subtitle(sub);im.paste(a,(0,1232),a)
    return im
def comp(bg):
    layer=finish();im=bg.convert('RGB')
    im.paste(layer,(0,0),layer)
    return im
def pan(im,z=1,dx=0,dy=0):
    if z==1 and dx==dy==0 and im.size==(1080,1920):return im
    u=im.width/2;v=im.height/2
    return im.resize((1080,1920),Image.Resampling.BICUBIC,box=(max(0,u-u/z+dx),max(0,v-v/z+dy),min(im.width,u+u/z+dx),min(im.height,v+v/z+dy)))
class Film:
    def __init__(self,name,crf=14):
        self.proc=subprocess.Popen([ff.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1080x1920','-framerate','24','-i','pipe:0','-vcodec','libx264','-pix_fmt','yuv420p','-crf',str(crf),'-threads','3','-preset','veryfast','-movflags','faststart',name],stdin=subprocess.PIPE)
    def write(self,img):self.proc.stdin.write(img.convert('RGB').tobytes())
    def close(self):
        self.proc.stdin.close();assert self.proc.wait()==0
def mouth(f):
    return [0,.17,.73,.23,0,.49,.12,0,.15,.64,.74,.42,.08,0][int(f)%14]
