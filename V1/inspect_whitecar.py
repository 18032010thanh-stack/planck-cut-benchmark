import bpy
from pathlib import Path
from mathutils import Vector
p=Path(__file__).resolve().parent
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(p/'assets/tevy/decoded/supercar.glb'));bpy.context.view_layer.update()
for ob in bpy.data.objects:
 if ob.type!='MESH':continue
 if not any(k in ob.name for k in ['body','glass','wheel_FL','wheel_RL']):continue
 ps=[ob.matrix_world@Vector(c)for c in ob.bound_box];print('WHITE_PART',ob.name,[round(min(p[i]for p in ps),3)for i in range(3)],[round(max(p[i]for p in ps),3)for i in range(3)])
