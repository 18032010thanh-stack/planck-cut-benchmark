import bpy,json,math,ast,hashlib
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
R=Path('/workspace/scratch/2a63329d9da4/project/V2');S=bpy.context.scene;CAM=S.camera
pillar=bpy.data.objects['S15 existing gallery wall door jamb'];hero=bpy.data.objects['hero'];body=next(o for o in hero.children_recursive if o.type=='MESH'and'outline'not in o.name and len(o.data.vertices)>10000)
names={g.index:g.name for g in body.vertex_groups};ids={v.index for v in body.data.vertices if sum(g.weight for g in v.groups if names.get(g.group)in ['head','eye_L','eye_R','jaw'])>.5};ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();heads=[ev.matrix_world@me.vertices[i].co for i in ids];ev.to_mesh_clear();right=CAM.matrix_world.to_3x3()@Vector((1,0,0));base=pillar.location.copy();records=[]
def bbox(points):
 q=[world_to_camera_view(S,CAM,p)for p in points];return [min(p.x for p in q),min(1-p.y for p in q),max(p.x for p in q),max(1-p.y for p in q)]if q else None
for i in range(61):
 shift=i*.005;pillar.location=base-right*shift;bpy.context.view_layer.update();verts=[];faces=[]
 for ob in pillar.children_recursive:
  if ob.type!='MESH':continue
  off=len(verts);verts += [ob.matrix_world@v.co for v in ob.data.vertices];faces += [[i+off for i in p.vertices]for p in ob.data.polygons]
 tree=BVHTree.FromPolygons(verts,faces);visible=[]
 for p in heads:
  ray=p-CAM.location;hit=tree.ray_cast(CAM.location,ray.normalized(),ray.length-.0001)[0]
  if hit is None:visible.append(p)
 bb=bbox(visible);records.append({'shift_left_m':shift,'center':list(pillar.location),'head_visible_bbox':bb,'visible_width':bb[2]-bb[0]if bb else 0,'head_vertex_visible_fraction':len(visible)/len(heads)})
best=min(records,key=lambda x:abs(x['visible_width']-.12));pillar.location=base
remote=next(o for o in S.objects if o.type=='EMPTY'and o.name.startswith('desktop-monitor')and o.users_collection and o.users_collection[0].name=='props')
remote_info=[]
for ob in remote.children_recursive:
 if ob.type!='MESH':continue
 pts=[ob.matrix_world@Vector(v)for v in ob.bound_box];normal=sum((ob.matrix_world.to_3x3()@p.normal*p.area for p in ob.data.polygons),Vector());uv=ob.data.uv_layers.active;uvs=[list(l.uv)for l in uv.data]if uv else[]
 remote_info.append({'name':ob.name,'vertices':len(ob.data.vertices),'materials':[m.name for m in ob.data.materials if m],'weighted_normal_world':list(normal.normalized()),'relative_matrix':[[*row]for row in remote.matrix_world.inverted()@ob.matrix_world],'bounds':[list(min(p[i]for p in pts)for i in range(3)),list(max(p[i]for p in pts)for i in range(3))],'uv_bounds':[list(min(p[i]for p in uvs)for i in range(2)),list(max(p[i]for p in uvs)for i in range(2))]if uvs else None})
report={'scene':bpy.data.filepath,'scene_saved':False,'builder_executed':False,'pillar_base':list(base),'pillar_first':records[0],'pillar_measured_solution':best,'remote_root':remote.name,'remote_meshes':remote_info};(R/'S15_S16_GEOMETRY_REPAIR_PLAN.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
