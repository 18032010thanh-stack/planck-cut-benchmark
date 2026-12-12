import bpy,json
from mathutils import Vector
r=bpy.data.objects['hero'];o=next(o for o in r.children_recursive if o.type=='MESH'and'outline'not in o.name);print('ROOT',r.matrix_world);print('MESH',o.matrix_world)
e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();p=[e.matrix_world@v.co for v in me.vertices];print('BODYHEIGHT',min(v.z for v in p),max(v.z for v in p))
for mi,ma in enumerate(o.data.materials):
 ids=set(i for poly in me.polygons if poly.material_index==mi for i in poly.vertices);ps=[e.matrix_world@me.vertices[i].co for i in ids]
 if ps:print(mi,ma.name,[round(min(v[i]for v in ps),3)for i in range(3)],[round(max(v[i]for v in ps),3)for i in range(3)])
e.to_mesh_clear()
