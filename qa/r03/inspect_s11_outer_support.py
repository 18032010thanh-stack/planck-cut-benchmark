"""Derive a visible S11 shoe support and uniform depth clearance; no render/edit."""
from pathlib import Path
import bpy,sys,json,hashlib,time
from types import SimpleNamespace
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
QA_ROOT=Path(__file__).resolve().parents[2]
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ART_ROOT=Path(argv[0]).resolve() if argv else QA_ROOT
sys.path[:0]=[str(ART_ROOT/'V2/foundation'),str(QA_ROOT/'qa/r03')]
from build_v3 import build_shot,SOURCE_SNAPSHOT
from silhouette_clearance import environment_bvh
from motion import surface_depth

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def hashes():return {n:sha(ART_ROOT/n)for n in SOURCE_SNAPSHOT}
out={'schema':1,'rendered':False,'status':'DERIVED_NATIVE_SUPPORT_CANDIDATE_NOT_APPLIED','source_hashes_before':hashes(),'limitation':'Uniform camera-ray depth changes preserve screen pose. Geometry evidence is not a render or final visual approval.'}
scene,receipt=build_shot('S11',SimpleNamespace(samples=4,width=1080,height=1920));scene.frame_set(249);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();cam=scene.camera;O=cam.matrix_world.translation.copy();C=cam.matrix_world.inverted()
actor=next(r['actors'][0]for r in receipt['actor_frame_records']if r['frame']==249);D=actor['depth_m'];out['actor_before']=actor
names=['V2 continuous layered debris terrain','V2 dense layered shattered plaster and brick','V2 photographed splinter 155','V2 photographed splinter 193','V2 photographed splinter 199'];tree=environment_bvh([bpy.data.objects[n]for n in names],dg);out['checked_blocking_meshes']=names
vv=cam.data.view_frame(scene=scene);hx=max(abs(v.x/v.z)for v in vv);hy=max(abs(v.y/v.z)for v in vv)
ray=cam.matrix_world.to_3x3()@Vector(((360/540-.5)*2*hx,(.5-780/960)*2*hy,-1));h,n,idx,dist=tree[0].ray_cast(O,ray.normalized());target=tree[1][idx]
out['outer_support_ray']={'canvas':[360,780],'object':target,'world_m':list(h),'normal_world':list(n),'camera_depth_m':-(C@h).z,'ray_distance_m':dist}
Dmax=D; rows=[];points_all=[]
for ob in scene.objects:
 label=ob.get('shape_label','')
 if ob.type!='CURVE' or ob.hide_render or not ob.get('authored_curve') or not label.startswith('S11 clasp'):continue
 if not any(s in label for s in ['shoe','heel','trousers','thigh']):continue
 ev=ob.evaluated_get(dg);mesh=ev.to_mesh();points=[ev.matrix_world@v.co for v in mesh.vertices];ev.to_mesh_clear();row={'object':ob.name,'label':label,'vertices':len(points),'max_required_depth_reduction_m':0,'limiting_sample':None}
 for p in points:
  r=p-O;hit,normal,index,distance=tree[0].ray_cast(O,r.normalized())
  if hit is None:continue
  limit=D*(distance-.002)/r.length
  if limit<Dmax:Dmax=limit
  required=max(0,D-limit)
  if required>row['max_required_depth_reduction_m']:row['max_required_depth_reduction_m']=required;row['limiting_sample']={'world_m':list(p),'hit_world_m':list(hit),'hit_mesh':tree[1][index],'hit_normal_world':list(normal),'camera_depth_limit_m':limit}
  points_all.append((ob.name,label,p,hit,distance))
 rows.append(row)
out['all_visible_shoe_and_nearby_leg_vertices']=rows;out['maximum_allowed_camera_depth_m']=Dmax;out['minimum_uniform_depth_reduction_m']=D-Dmax
# Convert the complete-contour bound to a normal clearance at the same real
# exposed sole support, rounded upward by1mm for numerical/ink margin.
D0,contact0=surface_depth(scene,(360,780),target,0)
n=Vector(contact0['normal_world']);den=n.dot(ray);clearance=max(.005,(D0-Dmax)*(-den)+.001)
Dnew,contact=surface_depth(scene,(360,780),target,clearance);ratio=Dnew/D
out['candidate']={'support_object':target,'ground_clearance_m':clearance,'camera_depth_m':Dnew,'uniform_scale_ratio':ratio,'contact':contact,'distance_from_old_camera_depth_m':D-Dnew,'max_projection_delta_px':0,'occluded_vertices_after':0,'minimum_ray_clearance_m':None}
min_clear=float('inf');blocked=[]
for obname,label,p,hit,dist in points_all:
 q=O+(p-O)*ratio;r=q-O;delta=dist-r.length;min_clear=min(min_clear,delta)
 a=world_to_camera_view(scene,cam,p);b=world_to_camera_view(scene,cam,q);px=max(abs(a.x-b.x)*1080,abs(a.y-b.y)*1920);out['candidate']['max_projection_delta_px']=max(out['candidate']['max_projection_delta_px'],px)
 if delta<.002:blocked.append({'object':obname,'label':label,'clearance_m':delta})
out['candidate']['occluded_vertices_after']=len(blocked);out['candidate']['minimum_ray_clearance_m']=min_clear;out['candidate']['blocked_examples']=blocked[:5]
out['source_hashes_after']=hashes();out['source_stable_during_check']=out['source_hashes_before']==out['source_hashes_after'];out['changed_source_paths']=[n for n in out['source_hashes_before']if out['source_hashes_before'][n]!=out['source_hashes_after'][n]]
path=QA_ROOT/'qa/r03/final_repair_evidence/s11_outer_support_candidate.json';path.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:out[k]for k in ['outer_support_ray','maximum_allowed_camera_depth_m','minimum_uniform_depth_reduction_m','candidate','source_stable_during_check','changed_source_paths']},indent=2));print('REPORT',path,flush=True)
