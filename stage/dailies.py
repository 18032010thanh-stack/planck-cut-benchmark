import os,sys,json,subprocess,hashlib,shutil,time,re
from pathlib import Path
assert os.environ.get('GITHUB_ACTIONS')=='true'
from paper import open_source,build
from job import configure
import bpy
from PIL import Image
from frontplan import need
packet=sys.argv[-1]
assert re.fullmatch(r'\d\d_\d+-\d+',packet)
k='S'+packet[:2];a,b=map(int,packet[3:].split('-'));frames=list(range(a,b+1))
sc=open_source(k,'native5');configure(sc);root=Path('src');root.mkdir(exist_ok=True)
fore=int(k[1:])<=9
sources={}
def checksum(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def borrow(rid,shot,f,tag):
 dst=root/(tag+'%04d.png'%f)
 folder=Path('borrow')/shot
 if not folder.exists():
  subprocess.run(['gh','run','download',str(rid),'-n','native-'+shot,'-D',str(folder)],check=True)
 entry=next(row for row in json.load(open(folder/(shot+'.json'))) if row[1]==f and (('Background' in row[0])==(tag=='B')))
 assert entry[0]=='S07' or (tag=='B' and entry[0]==k+' Background')
 assert str(entry[4])==str(rid) and checksum(folder/dst.name)==entry[2]
 sources[dst.name]=entry;os.link(folder/dst.name,dst)
if fore:
 for f in frames:
  if f in need:
   shot=next(t for t in ['03_36-53','05_69-73','05_74-85','09_185-188','09_189-192','09_193-199'] if int(t[3:].split('-')[0])<=f<=int(t.split('-')[1]))
   borrow(49139523489,shot,f,'B')
 for f in sorted({min(154,f) for f in frames if 141<=f<=161}):
  shot='07_141-141' if f==141 else '07_142-147' if f<148 else '07_148-154'
  borrow(49138791500 if f==141 else 49139061968,shot,f,'')
 for ob in list(sc.objects):
  if ob.type not in ('EMPTY','CAMERA'):bpy.data.objects.remove(ob,do_unlink=True)
 sc.render.image_settings.color_mode='RGBA';sc.render.film_transparent=True;sc.cycles.max_bounces=0
 sc.cycles.samples=16;sc.cycles.use_denoising=False
build(sc,k,a,b)
from redraw import exposure
seen={}
for f in frames:
 sc.frame_set(f);bpy.context.view_layer.update()
 path=root/(('C' if fore else '')+'%04d.png'%f)
 unique=exposure(f)
 if unique in seen:os.link(seen[unique],path)
 else:
  sc.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
  seen[unique]=path
 sources[path.name]=[k,f,checksum(path),os.environ['GITHUB_SHA'],os.environ['GITHUB_RUN_ID'],os.environ['GITHUB_RUN_ATTEMPT'],sc.camera.name,unique]
Path('sources.json').write_text(json.dumps(sources))
from finish_blender import bake

name=packet[3:]
if os.getenv('ASTRA_PNG_ONLY')=='1':
 assert a==b and (k,a) in [('S02',16),('S04',56),('S06',93),('S11',256),('S12',282),('S23',599)]
 bake([a])
 dst=Path('stills');dst.mkdir(exist_ok=True)
 path=Path('graded/%04d.png'%a)
 with Image.open(path) as im:
  assert im.format=='PNG' and im.size==(1080,1920)
  im.verify()
 sources['output']=[checksum(path),os.environ['GITHUB_SHA'],os.environ['GITHUB_RUN_ID'],os.environ['GITHUB_RUN_ATTEMPT']]
 (dst/('F%04d.json'%a)).write_text(json.dumps(sources))
 shutil.copyfile(path,dst/('F%04d.png'%a))
 sys.exit(0)
import imageio_ffmpeg as ff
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
  if f==frames[0] or f in (16,56,90,151,186,254,263,284,303,337,361,389,418,438,590,599):Image.open(p).convert('RGB').resize((540,960)).save(dst/('%04d.jpg'%f),quality=95)
  if 141<=f<=161 and Path('src/C%04d.png'%f).exists():shutil.copy('src/C%04d.png'%f,dst)
  if 186<=f<=192:Image.open('src/C%04d.png'%f).getchannel('A').save(dst/('M%04d.png'%f))
  if 359<=f<=366 or 589<=f<=597:Image.open('src/%04d.png'%f).convert('RGB').resize((540,960)).save(dst/('pre%04d.jpg'%f),quality=95)
subprocess.run([ff.get_ffmpeg_exe(),'-v','error','-framerate','24','-i','spool/%04d.png','-c:v','libx264','-threads','4','-preset','fast','-crf','14','-pix_fmt','yuv420p','-movflags','faststart',str(dst/(name+'.mp4'))],check=True)
