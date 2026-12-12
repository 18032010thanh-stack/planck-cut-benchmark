import bpy,collections
from mathutils import Vector
for ob in bpy.data.objects:
 if ob.type!='MESH' or ob.get('source_asset')!='abandoned-warehouse':continue
 for ma in ob.data.materials:
  if not ma or 'floor_' not in ma.name:continue
  ps=[p for p in ob.data.polygons if ob.data.materials[p.material_index]==ma];zs=[(ob.matrix_world@ob.data.vertices[i].co).z for p in ps for i in p.vertices]
  print('FLOOR',ob.name,ma.name,len(ps),min(zs),max(zs),collections.Counter(round(z,3) for z in zs).most_common(10))
