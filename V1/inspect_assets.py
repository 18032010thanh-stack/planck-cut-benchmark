import bpy
from mathutils import Vector
from pathlib import Path
P=Path(__file__).resolve().parent
for slug,path in [('r35',P/'assets/decoded/nissan_gtr_r35.glb'),('cnc',P/'assets/tevy/decoded/cnc-machine-set.glb')]:
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 bpy.ops.import_scene.gltf(filepath=str(path));bpy.context.view_layer.update()
 for ob in bpy.data.objects:
  if ob.type!='MESH':continue
  if slug=='r35' and not any(k in ob.name.lower() for k in ['headlight_l','taillight','spoiler','rollcage']):continue
  ps=[ob.matrix_world@Vector(c)for c in ob.bound_box]
  print('ASSET_PART',slug,ob.name,'bounds',[round(min(p[i]for p in ps),3)for i in range(3)],[round(max(p[i]for p in ps),3)for i in range(3)],'verts',len(ob.data.vertices))
