import bpy,hashlib,json,numpy as np
from pathlib import Path
ROOT=Path('/workspace/scratch/2a63329d9da4')
OUT=ROOT/'project/V1/evidence/roof_r21'
paths={'R20':ROOT/'project/V1/evidence/release_r20/DREAM_HOUSE_V1.blend','R21':OUT/'attempt1/DREAM_HOUSE_V1.blend'}
def digest_json(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def sha(path):
 h=hashlib.sha256()
 with path.open('rb')as f:
  for c in iter(lambda:f.read(1048576),b''):h.update(c)
 return h.hexdigest()
def action_sha(data,cache):
 a=data.animation_data.action if data and data.animation_data else None
 if not a:return None
 if a.as_pointer()in cache:return cache[a.as_pointer()]
 h=hashlib.sha256()
 for fc in sorted(a.fcurves,key=lambda fc:(fc.data_path,fc.array_index)):
  h.update(json.dumps([fc.data_path,fc.array_index,fc.mute]).encode())
  vals=np.empty(len(fc.keyframe_points)*2,dtype=np.float32);fc.keyframe_points.foreach_get('co',vals);h.update(vals.tobytes())
  h.update(','.join(k.interpolation for k in fc.keyframe_points).encode())
 cache[a.as_pointer()]=h.hexdigest();return h.hexdigest()
def geom_sha(data,cache):
 if not data:return None
 if data.as_pointer()in cache:return cache[data.as_pointer()]
 h=hashlib.sha256()
 if isinstance(data,bpy.types.Mesh):
  a=np.empty(len(data.vertices)*3,dtype=np.float32);data.vertices.foreach_get('co',a);h.update(a.tobytes())
  a=np.empty(len(data.loops),dtype=np.int32);data.loops.foreach_get('vertex_index',a);h.update(a.tobytes())
  a=np.empty(len(data.polygons),dtype=np.int32);data.polygons.foreach_get('loop_total',a);h.update(a.tobytes())
 elif isinstance(data,bpy.types.Curve):
  h.update(json.dumps([data.dimensions,data.bevel_depth,data.bevel_resolution,data.resolution_u]).encode())
  for sp in data.splines:
   h.update(json.dumps([sp.type,sp.use_cyclic_u]).encode())
   for p in sp.points:h.update(np.array(p.co,dtype=np.float32).tobytes())
   for p in sp.bezier_points:h.update(np.array([*p.co,*p.handle_left,*p.handle_right],dtype=np.float32).tobytes())
 elif isinstance(data,bpy.types.Light):
  h.update(json.dumps([data.type,data.energy,list(data.color),getattr(data,'size',None),getattr(data,'spot_size',None),getattr(data,'angle',None)]).encode())
 elif isinstance(data,bpy.types.Camera):
  h.update(json.dumps([data.type,data.lens,data.sensor_fit,data.sensor_width,data.sensor_height,data.clip_start,data.clip_end]).encode())
 cache[data.as_pointer()]=h.hexdigest();return h.hexdigest()
def excluded(ob):return ob.name.startswith(('broken roof panel','jagged roof opening','R21 retained concrete shard'))
snapshots={};before={k:sha(p)for k,p in paths.items()}
for revision,path in paths.items():
 bpy.context.preferences.filepaths.use_scripts_auto_execute=False;bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False,load_ui=False)
 sc=bpy.context.scene;sc.frame_set(1);bpy.context.view_layer.update();gc={};ac={};objects={}
 for ob in sc.objects:
  if excluded(ob):continue
  row={'type':ob.type,'parent':ob.parent.name if ob.parent else None,'basis':[list(r)for r in ob.matrix_basis],'parent_inverse':[list(r)for r in ob.matrix_parent_inverse],'action':action_sha(ob,ac),'data_action':action_sha(ob.data,ac),'geometry':geom_sha(ob.data,gc),'materials':[slot.material.name if slot.material else None for slot in ob.material_slots],'hide_render':ob.hide_render,'modifiers':[(m.type,m.name)for m in ob.modifiers]}
  objects[ob.name]=row
 camera_samples={}
 for f in [24,194,220,287,343,366,489,588]:
  sc.frame_set(f);bpy.context.view_layer.update();c=sc.camera
  camera_samples[f]={'matrix':[list(r)for r in c.matrix_world],'lens':c.data.lens}
 snapshots[revision]={'objects':objects,'camera_samples':camera_samples,'object_count':len(sc.objects),'excluded_roof_count':sum(excluded(ob)for ob in sc.objects),'source_models':sorted({ob.get('provenance')for ob in sc.objects if ob.get('provenance')})}
a,b=snapshots['R20'],snapshots['R21'];common=set(a['objects'])&set(b['objects']);diff=[]
for name in sorted(common):
 fields=[k for k in a['objects'][name] if a['objects'][name][k]!=b['objects'][name][k]]
 if fields:diff.append({'object':name,'changed_fields':fields})
report={'schema':1,'base_scene_sha256':before['R20'],'candidate_scene_sha256':before['R21'],'files_unchanged_after_read':all(sha(p)==before[k]for k,p in paths.items()),'scope':'Exact loaded geometry/control transforms, baked actions, material assignments and light/camera properties outside explicitly allowed old-roof object prefixes. No render and no builder execution.','base_objects':a['object_count'],'candidate_objects':b['object_count'],'base_excluded_roof_objects':a['excluded_roof_count'],'candidate_excluded_roof_objects':b['excluded_roof_count'],'common_nonroof_objects':len(common),'removed_nonroof':sorted(set(a['objects'])-set(b['objects'])),'added_nonroof':sorted(set(b['objects'])-set(a['objects'])),'changed_nonroof_objects':diff,'camera_samples_identical':a['camera_samples']==b['camera_samples'],'source_model_ids_identical':a['source_models']==b['source_models'],'source_model_count':len(a['source_models'])}
report['outside_roof_unchanged']=not diff and not report['removed_nonroof']and not report['added_nonroof']and report['camera_samples_identical']and report['source_model_ids_identical']
(OUT/'R20_R21_SCOPE_AUDIT.json').write_text(json.dumps(report,indent=2)+'\n')
print('R21_SCOPE_AUDIT',json.dumps(report),flush=True)
