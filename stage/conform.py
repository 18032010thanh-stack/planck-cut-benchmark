from pull import gather
import os,sys,json,hashlib,subprocess,shutil
from pathlib import Path
import imageio_ffmpeg as ff
from PIL import Image
from finish_blender import bake
name=sys.argv[-1]
test=[6,15,16,17,118,195,221,482]
def span(part):
 a,b=map(int,part.split('-'))
 return list(range(a,b+1))
frames=test if name=='test' else sum((span(x) for x in name.split('_')),[])
gather(frames,json.load(open('stage/runs.json')))
bake(frames)
dst=Path('conform');dst.mkdir(exist_ok=True)
shutil.copy('sources.json',dst/(name+'.json'))
tmp=Path('spool');tmp.mkdir(exist_ok=True)
with open(dst/(name+'.tsv'),'w') as h:
 for i,f in enumerate(frames):
  p=Path('graded/%04d.png'%f)
  assert p.exists(),(p,f)
  print(f,hashlib.sha256(p.read_bytes()).hexdigest(),os.getenv('GITHUB_SHA'),os.getenv('GITHUB_RUN_ID'),os.getenv('GITHUB_RUN_ATTEMPT'),file=h,sep='\t')
  os.link(p,tmp/('%04d.png'%i))
  if name=='test' or f==frames[0]:Image.open(p).convert('RGB').resize((540,960)).save(dst/('%04d.jpg'%f),quality=95)
  if 141<=f<=161 and Path('src/C%04d.png'%f).exists():shutil.copy('src/C%04d.png'%f,dst)
  if 186<=f<=192:Image.open('src/C%04d.png'%f).getchannel('A').save(dst/('M%04d.png'%f))
  if 359<=f<=366 or 589<=f<=597:Image.open('src/%04d.png'%f).convert('RGB').resize((540,960)).save(dst/('pre%04d.jpg'%f),quality=95)
subprocess.run([ff.get_ffmpeg_exe(),'-v','error','-framerate','24','-i','spool/%04d.png','-c:v','libx264','-threads','4','-preset','fast','-crf','14','-pix_fmt','yuv420p','-movflags','faststart',str(dst/(name+'.mp4'))],check=True)
