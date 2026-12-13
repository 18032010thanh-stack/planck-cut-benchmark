"""Bake editable 2D mesh exposures directly into the 23 original, packed Blender environments.
This script never renders. Can be run in Blender 4.3 or with the bpy Python module.
"""
import sys,os,json,hashlib,time,bpy
from pathlib import Path
root=Path.cwd()
sys.path[:0]=[str(root/'stage'),str(root.parent/'deps5'),str(root)]
from build import stage
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
rows=json.load(open('MANIFEST.json'))
dest=Path(os.getenv('STUDIO','../native5')).resolve()
dest.mkdir(exist_ok=True,parents=True)
for k,r in rows.items():
 if args and k not in args:continue
 a,b=r['frames'];n=int(k[1:]);file=Path(os.getenv('ASTRA_ENV','../environments'))/r['file']
 assert hashlib.file_digest(file.open('rb'),'sha256').hexdigest()==r['sha']
 bpy.ops.wm.open_mainfile(filepath=str(file.resolve()),load_ui=False,use_scripts=False)
 s=bpy.context.scene;s.name='Astra • '+k
 s.cycles.samples=10;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_min_samples=4;s.cycles.adaptive_threshold=.075;s.cycles.use_denoising=True
 s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
 s.render.filepath='//raw/####.png';s.render.use_persistent_data=True
 if n==8:a=141;s.frame_start=a
 if n not in [7,10,18,20,21,22]:stage(s,k,a,b)
 notes=bpy.data.texts.get('Astra.Supports.json')
 if notes:(dest/(k+'.json')).write_text(notes.as_string())
 for ob in list(s.objects):
  if 'drawing' in ob:ob['created_from']='Astra Studio • meshink';ob['source_scene']=k
 t=bpy.data.texts.new('READ ME • ASTRA')
 t.write('Editable Astra two-dimensional cels. Select an object named Astra.<frame> in the Outliner. Mesh faces use emission inks. Select material slots to edit fills. Anchor empties and Astra.Supports.json record 3D staging. Scene range includes the S08 prelap. Camera and scenery are the original environment-only bridge. Film captions, opticals and audio belong to the separate finish pass. Render on GitHub Actions only.')
 for py in Path('stage').glob('*.py'):
  tx=bpy.data.texts.new(py.name);tx.write(py.read_text());tx.use_module=False
 s.frame_set(a);bpy.context.view_layer.update()
 for area in bpy.context.screen.areas:
  if area.type=='VIEW_3D':
   area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_overlays=False
   area.spaces.active.shading.color_type='MATERIAL'
 bpy.context.preferences.filepaths.save_version=0
 dst=str(dest/(k+'.blend'))
 bpy.ops.wm.save_as_mainfile(filepath=dst,compress=False,relative_remap=False)
 bpy.ops.wm.open_mainfile(filepath=dst,load_ui=False,use_scripts=False)
 s=bpy.context.scene
 actors=[o for o in s.objects if 'drawing' in o]
 assert s.camera and (s.frame_start,s.frame_end)==(a,b)
 timeline={}
 for f in range(a,b+1):
  s.frame_set(f)
  timeline[f]=[o.name for o in actors if not o.hide_render]
  if actors:assert timeline[f] and all(o['exposure']==f for o in actors if not o.hide_render), (k,f,timeline[f])
 proof=dict(scene=k,base=r['sha'],range=[a,b],keys=timeline,sha=hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest(),missing=[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file and im.filepath and not Path(bpy.path.abspath(im.filepath)).is_file()])
 (dest/(k+'.check')).write_text(json.dumps(proof))
 print('Reopened',k,len(actors),len(timeline),proof['missing'],flush=True)
