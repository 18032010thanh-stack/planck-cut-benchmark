import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
for slug in ['cnc-machine-set','nissan_gtr_r35']:
 bpy.ops.import_scene.gltf(filepath='/workspace/scratch/2a63329d9da4/project/V2/assets/decoded/'+slug+'.glb');bpy.context.view_layer.update();obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(p) for o in obs for p in o.bound_box];print('BOUND',slug,[min(p[i] for p in pts)for i in range(3)],[max(p[i] for p in pts)for i in range(3)])
 for o in obs:
  if slug=='cnc-machine-set' or any('paint' in m.name or 'lamp' in m.name for m in o.data.materials):
   pts=[o.matrix_world@Vector(p)for p in o.bound_box];print('OBJ',o.name,[round(min(p[i]for p in pts),3)for i in range(3)],[round(max(p[i]for p in pts),3)for i in range(3)],[m.name for m in o.data.materials])
 bpy.ops.wm.read_factory_settings(use_empty=True)
