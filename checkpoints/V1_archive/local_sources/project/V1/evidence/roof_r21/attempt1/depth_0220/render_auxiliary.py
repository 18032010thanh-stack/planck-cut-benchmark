#!/usr/bin/env python3
"""One diagnostic pass render from the packed R20 scene. No builder execution."""
import bpy,sys,time,json,hashlib,resource
from pathlib import Path
import numpy as np

ROOT=Path('/workspace/scratch/2a63329d9da4')
SCENE=Path('/workspace/scratch/2a63329d9da4/project/V1/evidence/roof_r21/attempt1/DREAM_HOUSE_V1.blend')
OUT=Path('/workspace/scratch/2a63329d9da4/project/V1/evidence/roof_r21/attempt1/depth_0220')
OUT.mkdir(parents=True,exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for x in iter(lambda:f.read(1048576),b''):h.update(x)
 return h.hexdigest()
start=time.perf_counter();scene_hash=sha(SCENE)
bpy.context.preferences.filepaths.use_scripts_auto_execute=False
bpy.ops.wm.open_mainfile(filepath=str(SCENE),use_scripts=False,load_ui=False)
sc=bpy.context.scene
sc.frame_set(220);bpy.context.view_layer.update()
load_seconds=time.perf_counter()-start
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=1
sc.cycles.use_adaptive_sampling=False;sc.cycles.use_denoising=False
sc.render.threads_mode='FIXED';sc.render.threads=4
sc.render.resolution_x=360;sc.render.resolution_y=640;sc.render.resolution_percentage=100
sc.render.film_transparent=False
layer=sc.view_layers[0]
layer.use_pass_z=True;layer.use_pass_mist=True;layer.use_pass_object_index=True
sc.world.mist_settings.use_mist=True;sc.world.mist_settings.start=0;sc.world.mist_settings.depth=30;sc.world.mist_settings.falloff='LINEAR'
actor_roots={'HERO_OUTDOOR','HERO_BACK','HERO_RENOVATE','HERO_RENOVATE_BACK','HERO_AT_DOOR','HERO_AT_DOOR_BACK','FRIEND_AT_DOOR','HERO_FINAL','FRIEND_FINAL'}
actor_objects=[]
# Z/ObjectIndex should describe solid first-hit geometry, not stochastic medium events.
# Use a zero-density volume in this unsaved auxiliary scene only.
volume_overrides=[]
for owner in [*bpy.data.materials, sc.world]:
 if not owner or not owner.use_nodes:continue
 for node in list(owner.node_tree.nodes):
  if node.type not in {'OUTPUT_MATERIAL','OUTPUT_WORLD'}:continue
  inp=node.inputs.get('Volume')
  if not inp or not inp.is_linked:continue
  old=[link.from_node.name for link in inp.links]
  zero=owner.node_tree.nodes.new('ShaderNodeVolumeAbsorption');zero.inputs['Density'].default_value=0.0
  for link in list(inp.links):owner.node_tree.links.remove(link)
  owner.node_tree.links.new(zero.outputs[0],inp)
  volume_overrides.append({'datablock':owner.name,'former_volume_nodes':old,'auxiliary_density':0.0})
for ob in sc.objects:
 if ob.type not in {'MESH','CURVE'}:continue
 q=ob;is_actor=False
 while q:
  if q.name in actor_roots:is_actor=True;break
  q=q.parent
 ob.pass_index=1 if is_actor else 0
 if is_actor:actor_objects.append(ob.name)
sc.use_nodes=True;nodes=sc.node_tree.nodes;nodes.clear();links=sc.node_tree.links
rl=nodes.new('CompositorNodeRLayers');rl.layer=layer.name
id_mask=nodes.new('CompositorNodeIDMask');id_mask.index=1;id_mask.use_antialiasing=True
links.new(rl.outputs['IndexOB'],id_mask.inputs[0])
outputs={}
for label,socket in [('depth',rl.outputs['Depth']),('mist',rl.outputs['Mist']),('actor',id_mask.outputs[0])]:
 node=nodes.new('CompositorNodeOutputFile');node.base_path=str(OUT)
 node.format.file_format='OPEN_EXR';node.format.color_depth='32';node.format.color_mode='RGB';node.format.exr_codec='ZIP'
 node.file_slots[0].path=label+'_'
 links.new(socket,node.inputs[0]);outputs[label]=OUT/f'{label}_0220.exr'
comp=nodes.new('CompositorNodeComposite');links.new(rl.outputs['Image'],comp.inputs[0])
started=time.perf_counter();bpy.ops.render.render(write_still=False);render_seconds=time.perf_counter()-started
stats={}
for label,path in outputs.items():
 image=bpy.data.images.load(str(path),check_existing=False)
 pixels=np.array(image.pixels[:],dtype=np.float32).reshape((image.size[1],image.size[0],4))
 scalar=np.flipud(pixels[:,:,0]).copy();np.save(OUT/(label+'_0220.npy'),scalar)
 stats[label]={'exr_file':path.name,'sha256':sha(path),'bytes':path.stat().st_size,'shape':list(scalar.shape),'min':float(scalar.min()),'max':float(scalar.max()),'finite_pixels':int(np.isfinite(scalar).sum())}
 if label=='depth':
  valid=scalar[(scalar>0)&(scalar<10000)&np.isfinite(scalar)]
  stats[label]['finite_geometry_distance_m_quantiles']=np.quantile(valid,[0,.1,.5,.9,1]).tolist()
  stats[label]['world_infinite_depth_pixels']=int(((scalar>=10000)|~np.isfinite(scalar)).sum())
 if label=='actor':stats[label]['mask_positive_pixels']=int((scalar>.01).sum())
 bpy.data.images.remove(image)
after=sha(SCENE)
report={'schema':1,'variant':'V1','frame':220,'resolution':[360,640],'samples':1,'engine':'CYCLES','threads':4,'denoising':False,'builder_executed':False,'source_scene':str(SCENE),'source_scene_sha256':scene_hash,'source_scene_unchanged':after==scene_hash,'load_and_hash_seconds':round(load_seconds,3),'pass_render_seconds':round(render_seconds,3),'total_seconds':round(time.perf_counter()-start,3),'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'actor_mesh_curve_count':len(actor_objects),'surface_depth_volume_overrides':volume_overrides,'passes':stats,'note':'Auxiliary pass outputs only. One-sample Combined beauty discarded; canonical scene and existing R20 colour PNG untouched.'}
(OUT/'PASS_RENDER_METRICS.json').write_text(json.dumps(report,indent=2)+'\n')
print('DEPTH_PASS_REPORT',json.dumps(report),flush=True)
assert after==scene_hash
