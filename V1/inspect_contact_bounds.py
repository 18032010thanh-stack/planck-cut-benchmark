import bpy,json
from mathutils import Vector
s=bpy.context.scene;s.frame_set(588);bpy.context.view_layer.update()
for root in [o for o in bpy.data.objects if o.get('provenance') in ['power-rack','weight-bench']]:
 vs=[o.matrix_world@Vector(v)for o in [root]+list(root.children_recursive)if o.type=='MESH' for v in o.bound_box]
 print('CONTACT_BOUNDS',root.name,[tuple(round(min(v[k]for v in vs),3)for k in range(3)),tuple(round(max(v[k]for v in vs),3)for k in range(3))],flush=True)
