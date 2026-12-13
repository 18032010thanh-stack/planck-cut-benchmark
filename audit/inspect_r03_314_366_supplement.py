"""Non-render source-bound supplemental checks for center kneel314 and gesture366."""
import bpy,sys,json,hashlib,time,math
from pathlib import Path
from types import SimpleNamespace
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'V2/foundation'))
from build_v3 import build_shot,SOURCE_SNAPSHOT
POSEFILES=['V2/foundation/art_v3/film_actors.py','V2/foundation/art_v3/poses_ab.py','V2/foundation/art_v3/pose_support.json']
before={n:hashlib.sha256((R/n).read_bytes()).hexdigest()for n in POSEFILES}
ROOTNAMES={'flywheel':'V4 cleanup control flywheel','lathe':'V2 sourced rear machine group','engine':'V4 cleanup control engine','window_equipment':'V4 observed cleanup window_equipment'}
def tree(objects,dep):
 vv=[];ff=[];names=[]
 for ob in objects:
  if ob.type!='MESH' or ob.hide_render:continue
  ev=ob.evaluated_get(dep);me=ev.to_mesh();base=len(vv);vv.extend(ev.matrix_world@v.co for v in me.vertices)
  for poly in me.polygons:ff.append(tuple(base+i for i in poly.vertices));names.append(ob.name)
  ev.to_mesh_clear()
 return(BVHTree.FromPolygons(vv,ff,all_triangles=False),names)if ff else None

def px(s,p):
 q=world_to_camera_view(s,s.camera,Vector(p));return[q.x*1080,(1-q.y)*1920]
def inspect(s,p,t):
 if t is None:return{'visible':False}
 b,names=t;p=Vector(p);q,normal,ix,dist=b.find_nearest(p);origin=s.camera.matrix_world.translation;ray=p-origin;hit,_,idx,depth=b.ray_cast(origin,ray.normalized());qq=px(s,q);pp=px(s,p)
 return{'visible':True,'distance_m':dist,'nearest_mesh':names[ix],'world':list(q),'nearest_pixel':qq,'landmark_pixel':pp,'pixel_gap':sum((x-y)**2for x,y in zip(qq,pp))**.5,'ray_first_mesh':names[idx]if hit is not None else None,'ray_depth_minus_landmark_m':depth-ray.length if hit is not None else None,'landmark_occluded':hit is not None and depth<ray.length-.015}
report={'status':'NATIVE_POSE_AND_OCCLUSION_CHECK_NOT_VISUAL_PASS','rendered':False,'blender_version':bpy.app.version_string,'three_pose_hashes_before':before,'source_hashes':{n:hashlib.sha256(v).hexdigest()for n,v in SOURCE_SNAPSHOT.items()},'prior_engine_report_sha256':hashlib.sha256((R/'qa/r03/corrective_batch_native_contacts.json').read_bytes()).hexdigest(),'frames':[]};start=time.monotonic();args=SimpleNamespace(samples=4,width=1080,height=1920)
for shot,frame in [('S12',314),('S13',366)]:
 s,receipt=build_shot(shot,args);s.frame_set(frame);bpy.context.view_layer.update();dep=bpy.context.evaluated_depsgraph_get();actors=next(x['actors']for x in receipt['actor_frame_records']if x['frame']==frame);props={k:tree(list(bpy.data.objects[n].children_recursive),dep)for k,n in ROOTNAMES.items()if n in bpy.data.objects};allenv=tree(list(s.objects),dep);rr={'frame':frame,'shot':shot,'actors':[]}
 for a in actors:
  joints=a['construction_world_landmarks'];pixels={k:px(s,v)for k,v in joints.items()};joint_rays={k:inspect(s,v,allenv)for k,v in joints.items()if k in {'head','chest','hip','knee_near','knee_far','wrist_near','wrist_far'}}
  wrists={k:{prop:inspect(s,joints[k],t)for prop,t in props.items()}for k in ['wrist_near','wrist_far']if k in joints}
  active=[o for o in s.objects if o.type=='CURVE'and o.get('authored_curve')and not o.hide_render];points=[];finite=True;shoe=[]
  for o in active:
   for spline in o.data.splines:
    for p in spline.bezier_points:
     finite=finite and all(math.isfinite(v)for v in p.co)
   ev=o.evaluated_get(dep);me=ev.to_mesh();pp=[ev.matrix_world@v.co for v in me.vertices];points.extend(pp)
   if any(k in o.name.lower()for k in ['shoe','sole']):shoe.extend(pp)
   ev.to_mesh_clear()
  pps=[px(s,p)for p in points]
  rr['actors'].append({'record':a,'joint_pixels':pixels,'environment_joint_rays':joint_rays,'wrists_to_visible_machines':wrists,'visible_authored_curve_count':len(active),'all_bezier_control_points_finite':finite,'actual_art_pixel_bounds':[min(p[0]for p in pps),min(p[1]for p in pps),max(p[0]for p in pps),max(p[1]for p in pps)],'actual_art_min_z_m':min(p.z for p in points),'actual_shoe_min_z_m':min(p.z for p in shoe)if shoe else None,'floor_anchor_z_m':a['contact_world_anchor'][2],'front_knee_right_of_hip_px':pixels['knee_far'][0]-pixels['hip'][0],'trailing_foot_left_of_hip_px':pixels['foot_near'][0]-pixels['hip'][0]})
 report['frames'].append(rr)
report['three_pose_hashes_after']={n:hashlib.sha256((R/n).read_bytes()).hexdigest()for n in POSEFILES};report['three_pose_hashes_stable']=report['three_pose_hashes_before']==report['three_pose_hashes_after'];report['inspection_seconds']=time.monotonic()-start;report['frame366_semantics']='Near raised palm and waist-level far hand in source-flash transition; no foreground-engine contact asserted. Distances to flywheel/lathe are observations, not proof of intended contact.';out=R/'qa/r03/corrective314_366_native_supplement.json';out.write_text(json.dumps(report,indent=2)+'\n');print('SUPPLEMENT',json.dumps({'output':str(out),'seconds':report['inspection_seconds'],'stable':report['three_pose_hashes_stable'],'frames':[{'frame':r['frame'],'actors':[{'state':a['record']['state'],'wrist_pixels':{k:v for k,v in a['joint_pixels'].items()if 'wrist'in k},'occluded':[k for k,v in a['environment_joint_rays'].items()if v['landmark_occluded']],'floor':a['floor_anchor_z_m'],'shoe_min_z':a['actual_shoe_min_z_m'],'front_knee_dx':a['front_knee_right_of_hip_px'],'trailing_foot_dx':a['trailing_foot_left_of_hip_px']}for a in r['actors']]}for r in report['frames']]}),flush=True)
