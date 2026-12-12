import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import hero_cars as OLD;import hero_cars_r05_normals as NEW
results={}
for name,module in [('stable_R04',OLD),('candidate_R05_normals',NEW)]:
 bpy.ops.wm.read_factory_settings(use_empty=True);root,objects=module.build_gtr(corrected=True);rows={}
 for o in objects:
  if o.type!='MESH':continue
  m=o.data;xyz=np.asarray([v.co[:]for v in m.vertices],dtype=np.float32);ix=np.asarray([x.vertex_index for x in m.loops],dtype=np.int32);sp=np.asarray([(p.loop_start,p.loop_total)for p in m.polygons],dtype=np.int32);uv=b''.join(np.asarray([x.uv[:]for x in layer.data],dtype=np.float32).tobytes()for layer in m.uv_layers)
  rows[o.name]={'vertices':len(m.vertices),'faces':len(m.polygons),'geometry_uv_sha256':hashlib.sha256(xyz.tobytes()+ix.tobytes()+sp.tobytes()+uv).hexdigest(),'source_asset':o.get('source_asset'),'smooth_polygons':sum(p.use_smooth for p in m.polygons)}
 results[name]=rows
old,new=results.values();missing=sorted(set(old)^set(new));changed=[k for k in old.keys()&new.keys()if old[k]['geometry_uv_sha256']!=new[k]['geometry_uv_sha256']]
report={'scope':'Independent direct R04-vs-R05 object-data comparison; no render in this check','stable_source_sha256':hashlib.sha256((HERE/'hero_cars.py').read_bytes()).hexdigest(),'candidate_source_sha256':hashlib.sha256((HERE/'hero_cars_r05_normals.py').read_bytes()).hexdigest(),'mesh_count':len(old),'object_name_difference':missing,'changed_geometry_or_uv':changed,'geometry_uv_identical':not missing and not changed,'smooth_face_count_changes':{k:[old[k]['smooth_polygons'],new[k]['smooth_polygons']]for k in old.keys()&new.keys()if old[k]['smooth_polygons']!=new[k]['smooth_polygons']},'objects':results}
(HERE/'NORMALS_R05_GEOMETRY_PRESERVATION.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items()if k!='objects'})
assert report['geometry_uv_identical']
