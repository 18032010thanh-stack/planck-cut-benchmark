"""Generate mesh exposures from the original Astra staging. This file never renders."""
import sys,os,json,hashlib,bpy
from pathlib import Path
sys.path[:0]=[str(Path.cwd()),str(Path.cwd()/'stage'),str(Path.cwd().parent/'deps5')]
import meshink as m
def open_source(k,folder):
 src=Path(folder)/(k+'.blend')
 check=json.load(open('stage/data/'+k+'.check'))
 assert hashlib.file_digest(src.open('rb'),'sha256').hexdigest()==check['sha']
 bpy.ops.wm.open_mainfile(filepath=str(src.resolve()),load_ui=False,use_scripts=False)
 sc=bpy.context.scene
 for o in list(sc.objects):
  if 'drawing' in o:bpy.data.objects.remove(o,do_unlink=True)
 for x in list(bpy.data.meshes):
  if not x.users:bpy.data.meshes.remove(x)
 return sc
def build(sc,k,a,b):
 from redraw import draw
 for f in range(a,b+1):
  sc.frame_set(f);bpy.context.view_layer.update();m.camera(sc)
  draw(k,f)
 sc.frame_set(a)
if __name__=='__main__':
 for k in sys.argv[sys.argv.index('--')+1:]:
  sc=open_source(k,'../native5');a,b=sc.frame_start,sc.frame_end
  build(sc,k,a,b)
  for t in list(bpy.data.texts):
   if t.name.endswith('.py') or t.name.startswith('READ ME'):bpy.data.texts.remove(t)
  for name in ('redraw','paper','meshink','gesture','shop','people','keyart'):
   path=Path('stage/'+name+'.py')
   if path.exists():bpy.data.texts.new(path.name).write(path.read_text())
  bpy.data.texts.new('READ ME').write('Drawn • Blender 4.3. Original environment with 2D ink exposures. Select Astra.#### in Outliner. Edit the packed mesh or edit the Python source in the accompanying repository. Captions and opticals are a separate pass. GitHub Actions rendering only.')
  dst=Path('../drawn')/(k+'.blend')
  bpy.context.preferences.filepaths.save_version=0
  bpy.ops.wm.save_as_mainfile(filepath=str(dst.resolve()),relative_remap=False,compress=False)
  bpy.ops.wm.open_mainfile(filepath=str(dst.resolve()),load_ui=False,use_scripts=False)
  s=bpy.context.scene
  assert s.camera and (s.frame_start,s.frame_end)==(a,b)
  actors=[o for o in s.objects if 'drawing' in o]
  for f in range(a,b+1):
   s.frame_set(f);active=[o['exposure'] for o in actors if not o.hide_render];assert set(active)=={f},(k,f,active)
  print('REOPENED',k,len(actors),flush=True)
