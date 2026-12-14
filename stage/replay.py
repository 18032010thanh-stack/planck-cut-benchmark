"""Direct render from archived artist-editable .blend scenes on GitHub-hosted runners."""
import json,os,hashlib,sys,re,time
from pathlib import Path
assert os.environ.get('GITHUB_ACTIONS')=='true'
import bpy
from job import configure
from frontplan import need
packet=sys.argv[-1]
assert re.fullmatch(r'[0-9]{2}_[0-9]+-[0-9]+',packet)
k='S'+packet[:2]
a,b=map(int,packet[3:].split('-'));check=json.load(open('stage/data/'+k+'.check'))
assert check['range'][0]<=a<=b<=check['range'][1]
src=Path('native5')/(k+'.blend')
override=Path('stage/overrides')/src.name
expected=check['sha']
if override.exists():
 src=override
 expected=src.with_suffix('.sha256').read_text().split()[0]
assert hashlib.file_digest(src.open('rb'),'sha256').hexdigest()==expected
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()),load_ui=False,use_scripts=False)
s=bpy.context.scene;configure(s)
root=Path('renders');root.mkdir(exist_ok=True);log=[]
def render(f,tag,label):
 s.frame_set(f);bpy.context.view_layer.update()
 name=root/(tag+'%04d.png'%f)
 s.render.filepath=str(name.resolve())
 bpy.ops.render.render(write_still=True)
 log.append([k+label,f,hashlib.sha256(name.read_bytes()).hexdigest(),os.getenv('GITHUB_SHA'),os.getenv('GITHUB_RUN_ID'),os.getenv('GITHUB_RUN_ATTEMPT'),s.camera.name,list(s.camera.location),s.camera.data.lens,expected])
 (root/(packet+'.json')).write_text(json.dumps(log))
fore=k in ('S01','S02','S03','S04','S05','S06','S08','S09')
full={6,15,16,17,195}
for f in range(a,b+1):
 if not fore or f in full:render(f,'','')
if fore:
 actors=[o for o in s.objects if 'drawing' in o]
 assert actors
 rays=("visible_camera","visible_shadow","visible_glossy","visible_diffuse","visible_transmission","visible_volume_scatter")
 saved=[(o,r,getattr(o,r)) for o in actors for r in rays]
 for o,r,_ in saved:setattr(o,r,False)
 for f in range(a,b+1):
  if f in need:render(f,'B',' Background')
 for o,r,value in saved:setattr(o,r,value)
 for o in list(s.objects):
  if o.type not in ('CAMERA','EMPTY') and 'drawing' not in o:bpy.data.objects.remove(o,do_unlink=True)
 s.render.film_transparent=True;s.render.image_settings.color_mode='RGBA'
 s.cycles.samples=8;s.cycles.use_denoising=False;s.cycles.max_bounces=0
 for f in range(a,b+1):
  if f not in full:render(f,'C','')
