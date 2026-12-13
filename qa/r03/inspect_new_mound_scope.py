"""One non-render whole-scope check for the newly added retained mound."""
from pathlib import Path
import bpy,sys,json,hashlib,time
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'V2/foundation'),str(ROOT/'qa/r03')]
from build_v3 import build_shot,SOURCE_SNAPSHOT
from silhouette_clearance import inspect_contours
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def hashes():return {n:sha(ROOT/n)for n in SOURCE_SNAPSHOT}
start=time.monotonic()
out={'schema':1,'status':'NATIVE_MOUND_OCCLUSION_EVIDENCE_NOT_VISUAL_PASS','rendered':False,
     'frame_scope':[283,314],'source_hashes_before':hashes(),
     'helper_sha256':sha(ROOT/'qa/r03/silhouette_clearance.py'),
     'occluder_scope':'Only the three new retained local flywheel mound/fragment meshes; all existing scene props excluded from this new-change check.',
     'limitations':['Sampled evaluated curve vertices plus extrema are not pixel area.','Zero occlusion does not certify sole contact or every untested point inside a polygon.','Actual repaired GitHub frames remain mandatory for action and appearance review.'],
     'frames':[]}
scene,receipt=build_shot('S12',SimpleNamespace(samples=4,width=1080,height=1920))
actors={r['frame']:r['actors']for r in receipt['actor_frame_records']}
control=bpy.data.objects['V4 cleanup control local_mound']
objects=[control]+list(control.children_recursive)
out['mound_objects']=[o.name for o in objects if o.type=='MESH']
assert len(out['mound_objects'])==3
for frame in range(283,315):
    scene.frame_set(frame);bpy.context.view_layer.update()
    assert all(not o.hide_render for o in objects if o.type=='MESH')
    report=inspect_contours(scene,objects,max_samples_per_curve=256,depth_tolerance_m=.002)
    row={'frame':frame,'actor_records':actors[frame],'contours':report,
         'blocked_curves':[r for r in report['curves']if r['occluded_samples']>0],
         'shoe_or_sole_curves':[r for r in report['curves']if r['part']=='shoe_or_sole'],
         'occluded_samples':sum(r['occluded_samples']for r in report['curves'])}
    out['frames'].append(row)
    print('FRAME',frame,'blocked',row['occluded_samples'],[(r['shape_label'],r['occluded_samples'],r['occluders'])for r in row['blocked_curves']],flush=True)
out['source_hashes_after']=hashes();out['source_stable_during_check']=out['source_hashes_before']==out['source_hashes_after']
out['changed_source_paths']=[n for n in out['source_hashes_before']if out['source_hashes_before'][n]!=out['source_hashes_after'][n]]
out['frames_with_occluded_samples']=[r['frame']for r in out['frames']if r['occluded_samples']]
out['elapsed_seconds']=time.monotonic()-start
path=ROOT/'qa/r03/final_repair_evidence/mound_full_scope_native.json';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(out,indent=2)+'\n')
print('REPORT',path,'stable',out['source_stable_during_check'],'blocked_frames',out['frames_with_occluded_samples'],'seconds',out['elapsed_seconds'],flush=True)
