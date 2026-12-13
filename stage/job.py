import os,subprocess,sys,json,hashlib,time
from pathlib import Path
import bpy
assert os.getenv('GITHUB_ACTIONS')=='true'
manifest=json.load(open('MANIFEST.json'))
packet=sys.argv[-1]
os.makedirs('renders',exist_ok=True);os.makedirs('proof5',exist_ok=True)
def fetch(k):
 v=manifest[k];aid=v['pack'];loc=Path('environments')/v['file']
 if not loc.exists():
  pack=subprocess.check_output(['gh','api',f'repos/{os.environ["GITHUB_REPOSITORY"]}/actions/artifacts/{aid}','--jq','.name'],text=True).strip()
  subprocess.run(['gh','run','download',str(v['run']),'-n',pack,'-D',str(aid)],check=True)
  loc=next(Path(str(aid)).rglob(v['file']))
 assert hashlib.sha256(loc.read_bytes()).hexdigest()==v['sha']
 bpy.ops.wm.open_mainfile(filepath=str(loc.resolve()),load_ui=False,use_scripts=False)
 sc=bpy.context.scene
 assert all('art_actor_id' not in o for o in sc.objects)
 return sc
def configure(sc):
 sc.render.engine='CYCLES';sc.cycles.samples=10;sc.cycles.use_denoising=True
 sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_min_samples=4;sc.cycles.adaptive_threshold=.075
 sc.render.resolution_percentage=100;sc.render.use_persistent_data=True
 sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.compression=15
 sc.render.fps=24
if __name__=='__main__':
 from PIL import Image
 k='S'+packet[:2];start,end=map(int,packet[3:].split('-'));sc=fetch(k);configure(sc)
 skip=json.loads(Path('skip.json').read_text()) if Path('skip.json').exists() else []
 records=[]
 from frontplan import need
 fore=int(k[1:]) in [1,2,3,4,5,6,8,9]
 if fore:
  if k=="S08":sc.frame_start=141
  # Complete the moving cameras at exactly the missing times. Render character layer through
  # the same physical camera separately in foreground-only shots (no intervening geometry).
  for f in range(start,end+1):
   if f in need:
    sc.frame_set(f);bpy.context.view_layer.update()
    path=Path('renders/B%04d.png'%f)
    sc.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
    records.append([k+' Background',f,hashlib.sha256(path.read_bytes()).hexdigest(),os.getenv('GITHUB_SHA'),os.getenv('GITHUB_RUN_ID'),os.getenv('GITHUB_RUN_ATTEMPT'),sc.camera.name,list(sc.camera.location),sc.camera.data.lens])
  for o in sc.objects:
   if o!=sc.camera:
    o.visible_camera=False;o.visible_shadow=False
    if o.type not in ('CAMERA','EMPTY'):o.hide_set(True)
  sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA'
  sc.cycles.samples=8;sc.cycles.use_denoising=False;sc.cycles.max_bounces=0
  for o in list(sc.objects):
   if o.type not in ('CAMERA','EMPTY'):bpy.data.objects.remove(o,do_unlink=True)
 if k not in ('S07','S10','S18','S20','S21','S22'):
  from build import stage
  stage(sc,k,start,end,skip)
 for f in range(start,end+1):
  if f in skip:continue
  t=time.time();sc.frame_set(f);bpy.context.view_layer.update()
  path=Path(('renders/C%04d.png' if fore else 'renders/%04d.png')%f);sc.render.filepath=str(path.resolve())
  bpy.ops.render.render(write_still=True)
  print('COMPLETED',k,f,round(time.time()-t,2),flush=True)
  records.append([k,f,hashlib.sha256(path.read_bytes()).hexdigest(),os.getenv('GITHUB_SHA'),os.getenv('GITHUB_RUN_ID'),os.getenv('GITHUB_RUN_ATTEMPT'),sc.camera.name,list(sc.camera.location),sc.camera.data.lens])
  Image.open(path).convert('RGB').resize((540,960)).save('proof5/%04d.jpg'%f,quality=92)
  Path('renders/'+packet+'.json').write_text(json.dumps(records))
