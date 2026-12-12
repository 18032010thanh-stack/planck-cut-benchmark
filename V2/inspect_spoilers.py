import bpy
from mathutils import Vector
for slug in ['electric-gt','spectral']:
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath='/workspace/scratch/2a63329d9da4/project/V2/assets/decoded/'+slug+'.glb');bpy.context.view_layer.update()
 for o in bpy.data.objects:
  if o.type=='MESH' and any(k in o.name.lower()for k in ['wing','spoiler']):
   pts=[o.matrix_world@Vector(p)for p in o.bound_box];print(slug,o.name,[round(min(p[i]for p in pts),3)for i in range(3)],[round(max(p[i]for p in pts),3)for i in range(3)])
