import bpy
from mathutils import Vector
root=bpy.data.objects['cnc-machine-set'];inv=root.matrix_world.inverted();pts=[inv@o.matrix_world@o.data.vertices[i].co for o in root.children_recursive if o.type=='MESH'for p in o.data.polygons for i in p.vertices]
print('MACHINE_LOCAL_POLY_BOUNDS',[min(p[i]for p in pts)for i in range(3)],[max(p[i]for p in pts)for i in range(3)])
for o in root.children_recursive:
 if o.type!='MESH' or not o.data.polygons:continue
 ps=[inv@o.matrix_world@o.data.vertices[i].co for p in o.data.polygons for i in p.vertices];print(o.name,[round(min(p[i]for p in ps),3)for i in range(3)],[round(max(p[i]for p in ps),3)for i in range(3)])
