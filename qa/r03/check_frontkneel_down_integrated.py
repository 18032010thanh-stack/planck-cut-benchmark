import sys,json,hashlib,importlib.util
from pathlib import Path
from types import SimpleNamespace
import bpy
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'V2/foundation'))
import build_v3,film_actors
spec=importlib.util.spec_from_file_location('baseline_tub_poses',sys.argv[sys.argv.index('--baseline-module')+1]);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
files=['V2/foundation/art_v3/poses_ab.py','V2/foundation/art_v3/pose_support.json','V2/foundation/art_v3/film_actors.py'];sha={x:hashlib.sha256((root/x).read_bytes()).hexdigest() for x in files}
rows=[]
def sig(d,head=False):
 return {(o['shape_label'],o['shape_role']):(o['source_path'],o['drawing_layer'],round(o.data.bevel_depth/d.unit,6)) for o in d.layers if head or (o.parent!=d.groups.get('head') and o['shape_label']!='AB front kneel neck')}
for shot,frames,key in [('S12',[310,311],'S12_KNEEL_TUB'),('S13',[352,353],'S13_FLOOR_REPAIR')]:
 scene,meta=build_v3.build_shot(shot,SimpleNamespace(samples=1,width=1080,height=1920));arts=film_actors._SYSTEMS[scene.as_pointer()][key];assert len(arts)==1;d=arts[0]
 for f in frames:
  scene.frame_set(f);bpy.context.view_layer.update();expected='right3_down_work_tub' if f in (310,311) else 'left3_high';assert d.root['head_view']==expected
  active=[o for o in d.layers if not o.hide_render];assert active
  if f in (310,311):assert len([o for o in active if o.get('shape_role')=='flat authored fill' and o['shape_label'].endswith(' eye') and 'downward' in o['shape_label']])==2
  before=base.authored_pose(scene,3.15,'frontkneel',f);old_bounds=film_actors._authored_actor_bounds(before);new_bounds=film_actors._authored_actor_bounds(d)
  assert sig(before)==sig(d),'Unrelated body contour changed'
  if f in (352,353):assert sig(before,True)==sig(d,True),'Unrelated frontkneel head changed'
  assert abs(old_bounds[3]-new_bounds[3])<.001
  assert max(abs(old_bounds[i]-new_bounds[i]) for i in [0,2])<.001
  assert list(d.root['grip_canvas_anchors'])==list(before.root['grip_canvas_anchors'])==[81,225,171,236]
  assert list(d.root['sole_canvas_anchor'])==list(before.root['sole_canvas_anchor'])==[145,323]
  rows.append({'shot':shot,'frame':f,'cached_state':key,'cached_root':d.root.name,'head_view':expected,'active_curve_count':len(active),'old_native_bounds':old_bounds,'new_native_bounds':new_bounds,'max_height_difference_native':abs(old_bounds[3]-new_bounds[3]),'body_paths_and_ink_unchanged':True,'all_paths_and_ink_unchanged':sig(before,True)==sig(d,True),'grips':[81,225,171,236],'sole':[145,323]})
assert sha=={x:hashlib.sha256((root/x).read_bytes()).hexdigest() for x in files}
result={'status':'INTEGRATED_PRODUCTION_CACHE_AND_BAKE_PASS_ACTUAL_RENDER_PENDING','rendered':False,'baseline_commit':'0f4a3a15b4caa5a8d93c88d8a16f4353bcce56ed','source_sha256':sha,'rows':rows};(root/'qa/r03/frontkneel_down_310_311_integrated.json').write_text(json.dumps(result,indent=2)+'\n');print('INTEGRATED_TUB_GAZE',json.dumps(result))
