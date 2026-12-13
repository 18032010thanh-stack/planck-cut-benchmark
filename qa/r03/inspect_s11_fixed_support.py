"""Final fixed-source S11 contour check, with one cached static environment BVH."""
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
import silhouette_clearance as clearance

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def hashes():return {n:sha(ART_ROOT/n)for n in SOURCE_SNAPSHOT}
def env_signature(objects):
 rows=[(o.name,o.hide_render,tuple(v for row in o.matrix_world for v in row),len(o.data.vertices),len(o.data.polygons))for o in objects]
 return hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
start=time.monotonic();out={'schema':1,'rendered':False,'status':'FIXED_SOURCE_NATIVE_S11_SUPPORT_EVIDENCE_NOT_VISUAL_PASS','source_hashes_before':hashes(),'art_source_root':str(ART_ROOT),'inspector_sha256':sha(Path(__file__)),'helper_sha256':sha(QA_ROOT/'qa/r03/silhouette_clearance.py'),'frames':[],'limitations':['Every evaluated visible authored-curve vertex is tested against visible environment meshes. This is geometry, not pixel-area or actual-image approval.','The static S11 environment BVH is built once; each checked frame must retain the exact mesh/object matrix/visibility signature.','Existing later-knee occlusion is recorded separately; new folded shoes are not falsely claimed to contact the ground.']}
scene,receipt=build_shot('S11',SimpleNamespace(samples=4,width=1080,height=1920));actors={r['frame']:r['actors']for r in receipt['actor_frame_records']};scene.frame_set(249);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
env=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and not o.get('authored_curve')];signature=env_signature(env);tree=clearance.environment_bvh(env,dg);clearance.environment_bvh=lambda objects,depsgraph:tree
out['environment_mesh_count']=len(env);out['environment_static_signature']=signature
baseline=json.loads((QA_ROOT/'qa/r03/final_repair_evidence/s11_new_shoes_native.json').read_text());oldactors={r['frame']:r['actor_records']for r in baseline['frames']};max_delta=0
for frame in [249,250,251,253,262]:
 scene.frame_set(frame);bpy.context.view_layer.update();sig=env_signature(env);assert sig==signature,(frame,sig)
 report=clearance.inspect_contours(scene,env,max_samples_per_curve=100000,depth_tolerance_m=.002)
 row={'frame':frame,'actor_records':actors[frame],'environment_signature_unchanged':True,'contours':report,'blocked_curves':[r for r in report['curves']if r['occluded_samples']>0],'shoe_contours':[r for r in report['curves']if r['part']=='shoe_or_sole']}
 if frame>=251:
  row['later_support_exactly_unchanged_from_diagnostic']=all(a['depth_m']==b['depth_m'] and a['surface_contact']==b['surface_contact']for a,b in zip(actors[frame],oldactors[frame]))
 else:
  D=actors[frame][0]['depth_m'];Dold=oldactors[frame][0]['depth_m'];O=scene.camera.matrix_world.translation.copy();dg=bpy.context.evaluated_depsgraph_get()
  for ob in scene.objects:
   if ob.type!='CURVE' or ob.hide_render or not ob.get('authored_curve'):continue
   ev=ob.evaluated_get(dg);mesh=ev.to_mesh()
   for v in mesh.vertices:
    p=ev.matrix_world@v.co;q=O+(p-O)*(Dold/D);a=world_to_camera_view(scene,scene.camera,p);b=world_to_camera_view(scene,scene.camera,q);max_delta=max(max_delta,abs(a.x-b.x)*1080,abs(a.y-b.y)*1920)
   ev.to_mesh_clear()
 out['frames'].append(row);print('FRAME',frame,'BLOCKS',[(r['shape_label'],r['occluded_samples'],r['occluders'])for r in row['blocked_curves']],'SHOEBLOCKS',sum(r['occluded_samples']for r in row['shoe_contours']),flush=True)
out['uniform_depth_screen_projection_max_delta_px']=max_delta;out['source_hashes_after']=hashes();out['source_stable_during_check']=out['source_hashes_before']==out['source_hashes_after'];out['changed_source_paths']=[n for n in out['source_hashes_before']if out['source_hashes_before'][n]!=out['source_hashes_after'][n]];out['elapsed_seconds']=time.monotonic()-start
out['early_all_contours_clear']=all(not r['blocked_curves']for r in out['frames']if r['frame']<=250);out['all_new_shoes_clear']=all(all(c['occluded_samples']==0 for c in r['shoe_contours'])for r in out['frames']);out['later_support_unchanged']=all(r.get('later_support_exactly_unchanged_from_diagnostic',True)for r in out['frames'])
path=QA_ROOT/'qa/r03/final_repair_evidence/s11_fixed_support_native.json';path.write_text(json.dumps(out,indent=2)+'\n');print('REPORT',path,'EARLY',out['early_all_contours_clear'],'SHOES',out['all_new_shoes_clear'],'LATER',out['later_support_unchanged'],'STABLE',out['source_stable_during_check'],'SECONDS',out['elapsed_seconds'],flush=True)
