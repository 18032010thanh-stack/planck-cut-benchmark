"""GitHub-only private review. Inputs used for examination, never for the Astra picture."""
import os,sys,subprocess,hashlib
from pathlib import Path
from PIL import Image, ImageDraw,ImageFont
import imageio_ffmpeg as ff
assert os.getenv('GITHUB_ACTIONS')
exe=ff.get_ffmpeg_exe()
inputs=['original.mp4','delivery/Astra.mp4','stage/master/Astra-Stage.mp4']
frames=[1,7,16,28,39,49,56,64,73,82,93,109,125,141,151,161,165,182,189,199,220,245,249,255,262,264,270,277,282,286,293,299,303,304,310,319,327,333,336,339,344,354,359,361,362,363,364,366,371,387,399,413,419,429,437,444,451,459,469,485,503,516,530,540,554,575,583,588,590,599]
assert len(frames)%4==0
font=ImageFont.truetype('fonts/Lilita.ttf',32)
src=[subprocess.Popen([exe,'-v','error','-threads','2','-i',p,'-vf','scale=540:960','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE) for p in inputs]
out=subprocess.Popen([exe,'-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1620x1024','-r','24','-i','-','-an','-crf','21','-preset','veryfast','-pix_fmt','yuv420p','-movflags','faststart','Triple.mp4'],stdin=subprocess.PIPE)
Path('boards').mkdir()
for f in range(1,600):
    im=Image.new('RGB',(1620,1024),'#141620');d=ImageDraw.Draw(im)
    for j,r in enumerate(src):
        im.paste(Image.frombytes('RGB',(540,960),r.stdout.read(540*960*3)),(540*j,64))
        d.text((540*j+20,11),['ORIGINAL','ASTRA  /  441698B','ASTRA  /  STAGE'][j],font=font,fill='#ffe850' if j==2 else 'white')
    d.text((1326,11),'F%04d   %06.3f s'%(f,(f-1)/24),font=font)
    out.stdin.write(im.tobytes())
    if f in frames:
        n=frames.index(f)
        if n%4==0:sheet=Image.new('RGB',(3240,2048))
        sheet.paste(im,(n%2*1620,n%4//2*1024))
        if n%4==3:sheet.save('boards/Board%02d.jpg'%(1+n//4),quality=92,subsampling=0)
out.stdin.close();assert out.wait()==0
for r in src:assert r.wait()==0
