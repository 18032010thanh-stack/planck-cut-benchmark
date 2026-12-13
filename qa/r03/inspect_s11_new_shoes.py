"""One native geometry check for S11's new source-observed shoe phases.

No render is executed. Full visible environment meshes are tested against
actual evaluated artwork contours, with separate terrain-bottom evidence.
"""
from pathlib import Path
import bpy,sys,json,hashlib,time
from types import SimpleNamespace
from mathutils import Vector
QA_ROOT=Path(__file__).resolve().parents[2]
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ART_ROOT=Path(argv[0]).resolve() if argv else QA_ROOT
sys.path[:0]=[str(ART_ROOT/'V2/foundation'),str(QA_ROOT/'qa/r03')]
from build_v3 import build_shot,SOURCE_SNAPSHOT
from silhouette_clearance import inspect_contours

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def hashes():return {n:sha(ART_ROOT/n)for n in SOURCE_SNAPSHOT}
start=time.monotonic()
out={'schema':1,'status':'NATIVE_S11_SHOE_CLEARANCE_EVIDENCE_NOT_VISUAL_PASS','rendered':False,'art_source_root':str(ART_ROOT),'source_hashes_before':hashes(),'helper_sha256':sha(QA_ROOT/'qa/r03/silhouette_clearance.py'),'inspector_sha256':sha(Path(__file__)),'frames':[],'limitation':'Evaluated geometry/rays are supporting evidence. Counts are not pixel area or actual-image approval; the final production images remain mandatory.'}
scene,receipt=build_shot('S11',SimpleNamespace(samples=4,width=1080,height=1920))
actors={r['frame']:r['actors']for r in receipt['actor_frame_records']}
terrain=bpy.data.objects['V2 continuous layered debris terrain']
for frame in [249,250,251,253,262]:
 scene.frame_set(frame);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 env=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and not o.get('authored_curve')]
 report=inspect_contours(scene,env,max_samples_per_curve=512,depth_tolerance_m=.002)
 tev=terrain.evaluated_get(dg);inv=tev.matrix_world.inverted();ground=[]
 for o in scene.objects:
  label=o.get('shape_label','')
  if o.type!='CURVE' or o.hide_render or not o.get('authored_curve') or not any(k in label.lower()for k in ['shoe','heel']):continue
  ev=o.evaluated_get(dg);mesh=ev.to_mesh();points=[ev.matrix_world@v.co for v in mesh.vertices];ev.to_mesh_clear()
  clearances=[];below=[]
  for p in points:
   origin=Vector((p.x,p.y,20));ok,local,n,idx=tev.ray_cast(inv@origin,(inv.to_3x3()@Vector((0,0,-1))).normalized())
   if ok:
    surface=tev.matrix_world@local;delta=p.z-surface.z;clearances.append(delta)
    if delta<-.002 and len(below)<5:below.append({'world_m':list(p),'surface_world_m':list(surface),'vertical_clearance_m':delta,'terrain_polygon':idx})
  ground.append({'object':o.name,'shape_label':label,'tested_vertices':len(points),'terrain_hits':len(clearances),'minimum_vertical_clearance_m':min(clearances,default=None),'vertices_below_terrain_by_more_than_2mm':sum(x<-.002 for x in clearances),'examples_below':below})
 row={'frame':frame,'actor_records':actors[frame],'environment_mesh_count':len(env),'contours':report,'terrain_shoe_contours':ground,'blocked_curves':[r for r in report['curves']if r['occluded_samples']>0]}
 out['frames'].append(row);print('FRAME',frame,'BLOCKS',[(r['shape_label'],r['occluded_samples'],r['occluders'])for r in row['blocked_curves']],'GROUND',[(r['shape_label'],r['minimum_vertical_clearance_m'],r['vertices_below_terrain_by_more_than_2mm'])for r in ground],flush=True)
out['source_hashes_after']=hashes();out['source_stable_during_check']=out['source_hashes_before']==out['source_hashes_after'];out['changed_source_paths']=[n for n in out['source_hashes_before']if out['source_hashes_before'][n]!=out['source_hashes_after'][n]];out['elapsed_seconds']=time.monotonic()-start
path=QA_ROOT/'qa/r03/final_repair_evidence/s11_new_shoes_native.json';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(out,indent=2)+'\n');print('REPORT',path,'stable',out['source_stable_during_check'],'seconds',out['elapsed_seconds'],flush=True)
