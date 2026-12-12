"""Read-only Blender checks of externally sourced decoded assets."""
import argparse,bpy,hashlib,json,math,sys,time
from pathlib import Path
from mathutils import Vector
p=argparse.ArgumentParser();p.add_argument('--files',nargs='+',required=True);p.add_argument('--report',required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);report=[]
for file in args.files:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 start=time.monotonic();bpy.ops.import_scene.gltf(filepath=str(Path(file).resolve()))
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];arms=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
 assert meshes,f'No meshes imported: {file}'
 bounds=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
 mdata=[]
 for obj in meshes:
  assert all(math.isfinite(c) for v in obj.data.vertices for c in v.co),f'Nonfinite vertex {obj.name}'
  mdata.append({'name':obj.name,'vertices':len(obj.data.vertices),'polygons':len(obj.data.polygons),'triangles':sum(len(poly.vertices)-2 for poly in obj.data.polygons),'uv_layers':len(obj.data.uv_layers),'materials':[m.name if m else None for m in obj.data.materials],'vertex_groups':len(obj.vertex_groups),'armature_modifiers':sum(m.type=='ARMATURE' for m in obj.modifiers),'dimensions':list(obj.dimensions)})
 images=[{'name':i.name,'size':list(i.size),'has_pixels':bool(i.has_data),'colorspace':i.colorspace_settings.name} for i in bpy.data.images if i.source!='VIEWER']
 assert all(i['has_pixels'] and min(i['size'])>0 for i in images),f'Missing texture pixels in {file}'
 animations=[{'name':a.name,'frame_range':list(a.frame_range),'fcurves':len(a.fcurves)} for a in bpy.data.actions]
 for arm in arms:
  ad=arm.animation_data_create()
  for track in ad.nla_tracks:track.mute=True
  for action in bpy.data.actions:
   ad.action=action
   first,last=action.frame_range
   digests=[]
   for frame in [first,first+(last-first)*0.37]:
    bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update()
    values=[round(float(v),6) for bone in arm.pose.bones for row in bone.matrix for v in row]
    digests.append(hashlib.sha256(json.dumps(values).encode()).hexdigest())
   next(a for a in animations if a['name']==action.name)['pose_changes']=digests[0]!=digests[1]
 result={'source':str(Path(file).resolve()),'blender':bpy.app.version_string,'import_seconds':time.monotonic()-start,'object_count':len(bpy.context.scene.objects),'meshes':mdata,'armatures':[{'name':a.name,'bones':len(a.data.bones)} for a in arms],'animations':animations,'images':images,'bbox_min':[min(v[i] for v in bounds) for i in range(3)],'bbox_max':[max(v[i] for v in bounds) for i in range(3)],'status':'IMPORT_AND_INTEGRITY_PASS_VISUAL_NOT_REVIEWED'}
 report.append(result);print(json.dumps(result))
Path(args.report).parent.mkdir(parents=True,exist_ok=True);Path(args.report).write_text(json.dumps(report,indent=2))
