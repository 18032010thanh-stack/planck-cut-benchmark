import bpy,json
from mathutils import Vector
roots=[o for o in bpy.data.objects if o.name.startswith('Existing rubble scattered')]
print('RUBBLE_COUNT',len(roots))
for root in roots[:10]:
 pts=[o.matrix_world@Vector(v)for o in root.children_recursive if o.type=='MESH'for v in o.bound_box]
 print(root.name,list(root.location),len(root.children_recursive),[round(min(p[i]for p in pts),3)for i in range(3)],[round(max(p[i]for p in pts),3)for i in range(3)])
