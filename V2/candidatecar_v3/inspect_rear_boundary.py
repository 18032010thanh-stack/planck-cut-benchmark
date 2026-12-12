import sys,json,hashlib
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import hero_cars_r04 as C
bpy.ops.wm.read_factory_settings(use_empty=True)
r,meshes=C.import_source('nissan_gtr_r35')
records=[]
for o in meshes:
 if 'bumper_R_2017' not in o.name or 'paint' not in o.name:continue
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00003);bm.verts.ensure_lookup_table();bm.edges.ensure_lookup_table();bm.normal_update()
 edges=[e for e in bm.edges if len(e.link_faces)==1]
 remaining=set(edges);components=[]
 while remaining:
  seed=remaining.pop();comp={seed};todo=[seed]
  while todo:
   edge=todo.pop()
   for v in edge.verts:
    for ee in v.link_edges:
     if ee in remaining:remaining.remove(ee);comp.add(ee);todo.append(ee)
  vs=list({v for e in comp for v in e.verts});lo=[min(v.co[i]for v in vs)for i in range(3)];hi=[max(v.co[i]for v in vs)for i in range(3)]
  if hi[1]>1.9 and lo[2]<.75:
   components.append({'edge_count':len(comp),'min':lo,'max':hi,'edges':[[list(v.co)for v in e.verts]for e in comp]})
 records.append({'object':o.name,'vertices':len(bm.verts),'faces':len(bm.faces),'boundary_edges':len(edges),'components':components})
 bm.free()
(HERE/'REAR_SOURCE_BOUNDARY_INSPECTION.json').write_text(json.dumps(records,indent=2))
print(json.dumps([{**{k:v for k,v in r.items()if k!='components'},'components':[{k:v for k,v in c.items()if k!='edges'}for c in r['components']]}for r in records],indent=2))
