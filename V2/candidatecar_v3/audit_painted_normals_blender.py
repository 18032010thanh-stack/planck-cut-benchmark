"""Read-only normal-state diagnosis. Never renders or changes stable source."""
import bpy,sys,json,hashlib,time
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import hero_cars as C
report={'source_module_sha256':hashlib.sha256((HERE/'hero_cars.py').read_bytes()).hexdigest(),'stages':{}}
original_world_normals={}
def selected(o):
 return o.type=='MESH' and any(q in o.name for q in ['r35_body_','r35_hood_','r35_trunk_','r35_roof_','r35_door_','r35_bumper_R_']) and any(m and ('r35_paint' in m.name or 'silver paint' in m.name)for m in o.data.materials)
def stats(objects):
 result=[]
 for o in objects:
  if not selected(o):continue
  m=o.data;xyz=np.array([v.co[:]for v in m.vertices],dtype=np.float32);norm=np.empty(len(m.corner_normals)*3,dtype=np.float32);m.corner_normals.foreach_get('vector',norm);norm=norm.reshape(-1,3)
  nm=np.array(o.matrix_world.inverted().transposed().to_3x3());world_norm=norm@nm.T;world_norm/=np.maximum(1e-12,np.linalg.norm(world_norm,axis=1)[:,None])
  if o.name not in original_world_normals:original_world_normals[o.name]=world_norm.copy()
  original=original_world_normals[o.name];world_delta=np.degrees(np.arccos(np.clip(np.sum(world_norm*original,axis=1),-1,1)))if world_norm.shape==original.shape else None
  deviations=[]
  for p in m.polygons:
   q=norm[p.loop_start:p.loop_start+p.loop_total];deviations.append(float(np.max(np.linalg.norm(q-q[0],axis=1))))
  result.append({'name':o.name,'verts':len(m.vertices),'polys':len(m.polygons),'loops':len(m.loops),'has_custom_normals':m.has_custom_normals,'smooth_polygons':sum(p.use_smooth for p in m.polygons),'sharp_edges':sum(e.use_edge_sharp for e in m.edges),'near_constant_corner_normal_fraction':float(np.mean(np.array(deviations)<.016)),'median_corner_spread':float(np.median(deviations)),'coincident_extra_vertices_10micron':len(xyz)-len(np.unique(np.round(xyz,5),axis=0)),'vertex_sha256':hashlib.sha256(xyz.tobytes()).hexdigest(),'normal_sha256':hashlib.sha256(norm.tobytes()).hexdigest(),'matrix_world':[list(row)for row in o.matrix_world],'world_normal_delta_from_first_import_degrees':{'median':float(np.median(world_delta)),'max':float(np.max(world_delta))}if world_delta is not None else None})
 return result
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(C.SOURCES['nissan_gtr_r35']['path']));bpy.context.view_layer.update()
try:report['gltf_import_shading_default']=bpy.ops.import_scene.gltf.get_rna_type().properties['import_shading'].default
except Exception as e:report['gltf_import_shading_default']=str(e)
report['stages']['direct_gltf_import']=stats(list(bpy.data.objects))
bpy.ops.wm.read_factory_settings(use_empty=True);r,obs=C.import_source('nissan_gtr_r35');bpy.context.view_layer.update();report['stages']['normalized_private_source']=stats(obs)
bpy.ops.wm.read_factory_settings(use_empty=True);r,obs=C.build_gtr(corrected=True);bpy.context.view_layer.update();report['stages']['corrected_R04']=stats(obs)
(HERE/'BLENDER_PAINTED_NORMAL_AUDIT.json').write_text(json.dumps(report,indent=2))
for stage,rows in report['stages'].items():
 print(stage)
 for row in rows:print(row['name'],row['has_custom_normals'],row['smooth_polygons'],'of',row['polys'],'flatfrac',row['near_constant_corner_normal_fraction'])
