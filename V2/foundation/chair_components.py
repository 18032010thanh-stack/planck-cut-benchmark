import bpy,bmesh,json
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath="/workspace/scratch/2a63329d9da4/project/V2/assets/decoded/office-chair.glb");bpy.context.view_layer.update();o=next(o for o in bpy.data.objects if o.type=="MESH"and o.name.startswith("seat_mesh"));o.data.transform(o.matrix_world);bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00001);left=set(bm.verts);rows=[]
while left:
 seed=left.pop();group={seed};todo=[seed]
 while todo:
  v=todo.pop()
  for e in v.link_edges:
   w=e.other_vert(v)
   if w in left:left.remove(w);group.add(w);todo.append(w)
 ps=[v.co for v in group];lo=[min(v[i]for v in ps)for i in range(3)];hi=[max(v[i]for v in ps)for i in range(3)];rows.append({"n":len(group),"lo":lo,"hi":hi})
print(json.dumps(sorted(rows,key=lambda x:-x["n"]),indent=2))
