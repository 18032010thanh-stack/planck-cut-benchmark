"""Solve the inherited F299 gap by rigid placement of the existing engine only. No render."""
import bpy,sys,json,math,time,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[1]
for p in [R/'V2/foundation',R/'V2/candidatecar_v3',R/'shared/tools']:sys.path.insert(0,str(p))
from film_environment import build_cleanup
from cameras_v3 import install_camera
r=json.load(open(R/'qa/r03/corrective_batch_native_contacts.json'));row=next(q for q in r['frames']if q['frame']==299);actor=row['actors'][0]['record'];hands=list(map(Vector,actor['grip_world_anchors']));joints={k:Vector(v)for k,v in actor['construction_world_landmarks'].items()if k in ['head','chest','hip','knee_near','knee_far']}
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=100;start=time.monotonic();env=build_cleanup('S12');cam=install_camera(s,'S12');s.frame_set(299);bpy.context.view_layer.update();root=env['ruin']['cleanup_roots']['engine'];original=root.matrix_world.copy();inv=original.inverted();dep=bpy.context.evaluated_depsgraph_get();verts=[];faces=[];names=[]
for ob in root.children_recursive:
 if ob.type!='MESH' or ob.hide_render:continue
 ev=ob.evaluated_get(dep);me=ev.to_mesh();base=len(verts);verts.extend(inv@ev.matrix_world@v.co for v in me.vertices)
 for poly in me.polygons:faces.append(tuple(base+i for i in poly.vertices));names.append(ob.name)
 ev.to_mesh_clear()
tree=BVHTree.FromPolygons(verts,faces,all_triangles=False);scale=root.scale.x;z=root.location.z;old=(root.location.x,root.location.y,root.rotation_euler.z);camera=cam.matrix_world.translation
# Root keeps the same uniform scale/Z, so its floor contact is invariant.
def evaluate(x,y,yaw,details=False):
 mat=Matrix.Translation((x,y,z))@Matrix.Rotation(yaw,4,'Z')@Matrix.Diagonal((scale,scale,scale,1));iv=mat.inverted();dist=[];signed=[];near=[]
 for h in hands:
  hl=iv@h;p,n,i,d=tree.find_nearest(hl);dm=d*scale;sg=(hl-p).dot(n)*scale;dist.append(dm);signed.append(sg);near.append({'mesh':names[i],'nearest_world':list(mat@p),'grip_world':list(h),'gap_m':dm,'signed_normal_gap_m':sg})
 score=sum((d-.010)**2 for d in dist)+sum(max(0,.001-g)**2*20 for g in signed)+.00008*((x-old[0])**2+(y-old[1])**2+.15*(yaw-old[2])**2)
 blocked_count=0
 for joint_name,joint in joints.items():
  origin=iv@camera;aim=iv@joint;delta=aim-origin;hit,n,i,t=tree.ray_cast(origin,delta.normalized())
  if hit is not None and t<delta.length-.015/scale:blocked_count+=1
 score+=.05*blocked_count
 if not details:return score,(x,y,yaw)
 blocked={}
 for name,p in joints.items():
  origin=iv@camera;aim=iv@p;delta=aim-origin;hit,n,i,t=tree.ray_cast(origin,delta.normalized());blocked[name]=hit is not None and t<delta.length-.015/scale
 return {'pose':[x,y,yaw],'score':score,'grips':near,'joint_rays_blocked':blocked,'all_core_joints_clear':not any(blocked.values()),'world_min_z_unchanged':min((original@v).z for v in verts)}
best=[]
for xi in range(21):
 x=2.05+xi*.025
 for yi in range(25):
  y=6.50+yi*.025
  for ai in range(29):best.append(evaluate(x,y,-.42+ai*.03))
best.sort();center=best[0][1];fine=[]
for xi in range(-6,7):
 for yi in range(-6,7):
  for ai in range(-6,7):fine.append(evaluate(center[0]+xi*.004,center[1]+yi*.004,center[2]+ai*.005))
fine.sort();candidates=[evaluate(*v,details=True)for _,v in fine[:10]]
out={'status':'UNAPPLIED_RIGID_ENGINE_CANDIDATE','rendered':False,'frame':299,'original_pose':old,'preserved_z':z,'preserved_scale':scale,'input_contact_report_sha256':hashlib.sha256((R/'qa/r03/corrective_batch_native_contacts.json').read_bytes()).hexdigest(),'source_hashes':r['source_hashes'],'candidates':candidates,'seconds':time.monotonic()-start};path=R/'qa/r03/f299_engine_contact_candidates.json';path.write_text(json.dumps(out,indent=2)+'\n');print('F299_ENGINE_SOLVED',json.dumps({'output':str(path),'seconds':out['seconds'],'best':candidates[0]}),flush=True)
