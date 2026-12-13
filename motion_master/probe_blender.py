"""A bounded diagnostic in two original Blender scenes. Never publish reference footage."""
import os,sys,json,subprocess,hashlib,time
from pathlib import Path
assert os.environ.get('GITHUB_ACTIONS')=='true'
root=Path.cwd();sys.path[:0]=[str(root/'motion_master'),str(root/'stage'),str(root)]
import bpy
from mathutils import Vector as V
import meshink as m
from structure import world_pose,prop,nearest,support_surface
from solve import sample,metrics
from PIL import Image
import imageio_ffmpeg
case=sys.argv[-1]
cfg={'S12':(263,(.4,4.59,0),1.55,0,1),'S13':(352,(-2.38,12.15,0),1.43,.08,-1)}[case]
baseframe,origin,shaft,low,d=cfg
row=json.loads(Path('MANIFEST.json').read_text())[case]
folder=Path('scene-download')
name=subprocess.check_output(['gh','api',f'repos/{os.environ["GITHUB_REPOSITORY"]}/actions/artifacts/{row["pack"]}','--jq','.name'],text=True).strip()
subprocess.run(['gh','run','download',str(row['run']),'-n',name,'-D',str(folder)],check=True)
file=next(folder.rglob(row['file']))
assert hashlib.file_digest(file.open('rb'),'sha256').hexdigest()==row['sha']
bpy.ops.wm.open_mainfile(filepath=str(file.resolve()),load_ui=False,use_scripts=False)
sc=bpy.context.scene;sc.frame_set(baseframe);bpy.context.view_layer.update();m.camera(sc)
assert not any('drawing' in o or 'art_actor_id' in o for o in sc.objects)
if case=='S12':
 from warehouse import aisle
 aisle(sc);bpy.context.view_layer.update()
# Use evaluated support when present. Record actual residuals separately from ideal model tests.
def floor_z(x,y,z):
 # Do not let an FX dust boundary certify the actor's physical support.
 try:
  loc,obj=support_surface(V((x,y,z)),name='V2 foundation floor')
  return float(loc.z),obj
 except ValueError:
  return None,None
z,support=floor_z(*origin)
if z is not None and abs(z-origin[2])<.10:origin=(origin[0],origin[1],z)
sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.use_denoising=True
sc.render.resolution_percentage=25;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.render.use_persistent_data=True
out=Path('visual-proof');out.mkdir(exist_ok=True)
rows=[];baseline=set(o.name for o in sc.objects)
for i in range(6):
 t=time.monotonic();f=baseframe;sc.frame_set(f);bpy.context.view_layer.update();m.camera(sc)
 p=sample(i/5,origin,shaft,low,d);notes=[]
 tip,top,bottom=map(V,(p['tip'],p['top'],p['bottom']))
 stick=prop(f,'master broom handle',bottom,top,.021,(.43,.235,.067))
 prop(f,'master broom shoe',tip+V((0,0,.105)),tip+V((0,0,.105)),0,(.145,.075,.04),(.39,.085,.06))
 prop(f,'master broom bristles',tip+V((0,0,.045)),tip+V((0,0,.045)),0,(.25,.18,.11),(.37,.08,.09))
 world_pose(f,notes,'broom stroke',stick.name,V(p['hip']),V(p['chest']),list(map(V,p['feet'])),list(map(V,p['grips'])),d,'front',.12*d,'grip',support=support or 'unverified support',force=V((d,0,0)),elbows=list(map(V,p['elbows'])),knees=list(map(V,p['knees'])))
 sc.frame_set(f);bpy.context.view_layer.update()
 target=out/('%02d.png'%i);sc.render.filepath=str(target.resolve());bpy.ops.render.render(write_still=True)
 assert Image.open(target).size==(270,480)
 # Ray checks exclude generated actor/prop geometry by removing it after rendering.
 for ob in list(sc.objects):
  if ob.name not in baseline:bpy.data.objects.remove(ob,do_unlink=True)
 bpy.context.view_layer.update()
 supports=[]
 for pos in [*p['feet'],p['tip']]:
  actual,obj=floor_z(*pos);supports.append(dict(point=pos,object=obj,gap_m=None if actual is None else pos[2]-actual))
 rows.append(dict(index=i,phase=p['phase'],pose=p,geometry=metrics(p),notes=notes,support_checks=supports,sha256=hashlib.file_digest(target.open('rb'),'sha256').hexdigest(),seconds=round(time.monotonic()-t,2)))
 (out/'receipt.json').write_text(json.dumps(dict(case=case,scene_frame=baseframe,scene_sha=row['sha'],support=support,source_commit=os.environ['GITHUB_SHA'],run=os.environ['GITHUB_RUN_ID'],status='RENDERED_AWAITING_VISUAL_REVIEW',frames=rows),indent=1))
 print('MOTION_PROBE',case,i,rows[-1]['seconds'],flush=True)
# Six authored phase samples, held for two video frames each (not continuous 24fps drawing).
for i in range(6):
 for j in range(2):
  (out/('play%03d.png'%(i*2+j))).write_bytes((out/('%02d.png'%i)).read_bytes())
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-framerate','24','-i',str(out/'play%03d.png'),'-c:v','libx264','-pix_fmt','yuv420p',str(out/'Sweep-pilot.mp4')],check=True)
for p in out.glob('play*.png'):p.unlink()
