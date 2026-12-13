import sys,json,hashlib,importlib.util,math
from pathlib import Path
from types import SimpleNamespace
import bpy
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'V2/foundation'))
import build_v3,film_actors
from pose_support import world_landmarks
from poses_ab import authored_pose
# The baseline is the immutable c73 source used by the independent production
# partition. Only its authored 2D shapes are compared; no render is performed.
import tempfile,subprocess
baseline_commit='c407e309e3030f6943d0dc325f0131a42e2fb600'
baseline_bytes=subprocess.check_output(['git','show',baseline_commit+':V2/foundation/art_v3/poses_ab.py'],cwd=root)
with tempfile.NamedTemporaryFile(suffix='.py',delete=False) as baseline_file:
 baseline_file.write(baseline_bytes);baseline_path=Path(baseline_file.name)
spec=importlib.util.spec_from_file_location('old_push_poses',baseline_path);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old);baseline_path.unlink()
film_actors._SYSTEMS.clear();bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.name='NATIVE_PUSH_EXTERIOR_PRODUCTION_S12'
row=next(r for r in build_v3.SHOTS if r[0]=='S12');scene.frame_start=row[1];scene.frame_end=row[2];scene.frame_set(row[1])
build_v3.configure(scene,SimpleNamespace(samples=1,width=1080,height=1920));build_v3.build_environment('S12',(row[1]+row[2])//2)
camera=build_v3.install_camera(scene,'S12');meta={'actor_frame_records':film_actors.bake_film_actors(scene,range(303,306),camera,build_v3.character_placement)}
d=film_actors._SYSTEMS[scene.as_pointer()]['S12_PUSH_NEAR_WRECK'][0]
new=authored_pose(scene,3.15,'pushstand',305);prior=old.authored_pose(scene,3.15,'pushstand',305)
bpy.context.view_layer.update()
def signature(art):
 return {(o['shape_label'],o['shape_role']):(o['source_path'],o['drawing_layer'],round(o.data.bevel_depth/art.unit,7)) for o in art.layers if ' arm' not in o['shape_label'] and 'palm' not in o['shape_label'] and 'finger' not in o['shape_label'] and 'sleeve' not in o['shape_label']}
assert signature(new)==signature(prior),'Unrelated body/head/leg curve changed'
bbnew=film_actors._authored_actor_bounds(new);bbold=film_actors._authored_actor_bounds(prior)
assert max(abs(a-b) for a,b in zip(bbnew,bbold))<1e-4,(bbnew,bbold)
assert list(new.root['sole_canvas_anchor'])==list(prior.root['sole_canvas_anchor'])==[214,384]
assert list(new.root['grip_canvas_anchors'])==list(prior.root['grip_canvas_anchors'])==[14,198,109,207]
for art in [new,prior]:
 for ob in list(art.collection.objects):bpy.data.objects.remove(ob,do_unlink=True)
 bpy.data.collections.remove(art.collection)
rows=[]
samples={'far':[(100,140),(81,145),(63,153),(48,160),(25,185),(14,198)],'near':[(160,155),(153,173),(136,189),(118,205),(109,207)]}
for f in [303,304,305]:
 scene.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 cam=scene.camera;cm=cam.matrix_world.copy();ci=cm.inverted();origin=cm.translation.copy();car=scene.objects['Object_4'].evaluated_get(dg);mi=car.matrix_world.inverted()
 supports=world_landmarks(d);checks=[];projection_errors=[]
 rec=next(a for row in meta['actor_frame_records'] if row['frame']==f for a in row['actors'] if a['actor']=='hero')
 for side,points in samples.items():
  group=d.groups['push exterior '+side+' arm'];vals=list(group['exterior_authored_basis']);basis=Matrix([vals[i:i+4] for i in range(0,16,4)]);pivot=group['drawing_pivot'];base=d.root.matrix_world@basis
  assert abs(group.scale.x-group.scale.y)<2e-6 and abs(group.scale.x-group.scale.z)<2e-6,(f,side,list(group.scale))
  assert max(abs(v) for v in group.rotation_euler)<1e-7
  for x,y in points:
   local=Vector(((x-pivot[0])*d.unit,(pivot[1]-y)*d.unit,0));before=base@local;after=group.matrix_world@local
   p=world_to_camera_view(scene,cam,before);q=world_to_camera_view(scene,cam,after);error=math.hypot((p.x-q.x)*1080,(p.y-q.y)*1920);projection_errors.append(error)
   direction=(after-origin).normalized();hit,pt,normal,face=car.ray_cast(mi@origin,(mi.to_3x3()@direction).normalized())
   hitworld=car.matrix_world@pt if hit else None;gap=(hitworld-origin).length-(after-origin).length if hit else None
   checks.append({'side':side,'authored_canvas':[x,y],'projected_native_px':[q.x*1080,(1-q.y)*1920],'visible_before_outer_panel':not hit or gap>=-.001,'ray_clearance_m':gap})
  wrist=supports['wrist_'+side];bind=next(a for a in rec['exterior_contact_binding']['contacts'] if a['joint']=='wrist_'+side)
  assert (Vector(wrist)-Vector(bind['wrist_world'])).length<1e-5,(f,side,'baked hidden support drift',wrist,bind['wrist_world'])
 assert max(projection_errors)<.002,(f,max(projection_errors))
 visible=sum(r['visible_before_outer_panel'] for r in checks)
 rows.append({'frame':f,'body_root_scale':list(d.root.scale),'sole_world':rec['contact_world_anchor'],'projection_error_max_native_px':max(projection_errors),'sampled_visible_count':visible,'sampled_total':len(checks),'samples':checks,'contacts':rec['exterior_contact_binding'],'rendered':False})
 assert visible==len(checks),(f,'occluded arm sample',checks)
files=['poses_ab.py','pose_support.py','pose_support.json','film_actors.py']
result={'status':'NATIVE_EXTERIOR_CONTACT_AND_PROJECTION_PASS_ACTUAL_PRODUCTION_PENDING','scope':[303,305],'native_build_scope':'Exact S12 environment/camera/placement plus cached303–305 production state; full S12 built successfully in earlier native run, without render','new_authored_paths':True,'native_2d_curves_only':True,'body_head_legs_feet_curve_signatures_equal':True,'old_new_unbound_bounds':[bbold,bbnew],'sole_canvas_unchanged':[214,384],'grip_canvas_unchanged':[14,198,109,207],'files_sha256':{n:hashlib.sha256((root/'V2/foundation/art_v3'/n).read_bytes()).hexdigest() for n in files},'rows':rows,'limitations':['2D arm cards retain a flat drawn silhouette at a real exterior depth. Hidden B joints describe reach in3D, not a rendered3D character.','No local render. Actual full production303–305 must confirm all contour occlusion and sleeve/hood junctions.']}
(root/'qa/r03/push_exterior_303_305_native.json').write_text(json.dumps(result,indent=2)+'\n');print('PUSH_EXTERIOR_PASS',json.dumps({'status':result['status'],'rows':[{'frame':r['frame'],'max_projection_error_px':r['projection_error_max_native_px'],'visible':r['sampled_visible_count']} for r in rows]}))
