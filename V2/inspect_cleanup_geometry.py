import bpy,sys,json
from pathlib import Path
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
p=Path('/workspace/scratch/2a63329d9da4/project/V2/assets/decoded')
for slug in ['wrecked-sedan','cnc-machine-set','witch-broom','casual-walker']:
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(p/(slug+'.glb')));bpy.context.view_layer.update();obs=set(bpy.data.objects)-before
 pts=[o.matrix_world@Vector(v)for o in obs if o.type=='MESH'for v in o.bound_box];lo=[min(v[i]for v in pts)for i in range(3)];hi=[max(v[i]for v in pts)for i in range(3)]
 print('HOUSE_BOUNDS',slug,lo,hi)
 for o in obs:
  if o.type=='MESH':
   pts=[o.matrix_world@Vector(v)for v in o.bound_box];print('ASSET_OBJECT',o.name,[[round(min(v[i]for v in pts),3),round(max(v[i]for v in pts),3)]for i in range(3)])
 for o in obs:bpy.data.objects.remove(o,do_unlink=True)
