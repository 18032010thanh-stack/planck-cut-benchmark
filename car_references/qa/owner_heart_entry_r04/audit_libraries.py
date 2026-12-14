"""Source/path/contact schema audit for three early S10 frames, no Blender."""
from __future__ import annotations
import json,hashlib,math,ast,subprocess
from pathlib import Path
from collections import Counter
from car_references.characters import owner_heart_entry_r04 as lib
from car_references.characters.owner_heart_entry_tracks_r04 import DATA_SHA256,row_at,CANONICAL_HEAD_FROM209
from car_references.characters.owner_heart_graduate_r03 import heart209
from car_references.characters.native_candidate import _point,transform_path
from car_references.characters.production_r03 import inspect_frame_coverage
from car_references.characters.timeline_r03 import expected_full_timeline
from car_references.qa.companion_buyer_r03.audit_libraries import sampled_subpaths,strict_crossings

def audit():
 root=Path(__file__).resolve().parents[3];c=root/'car_references/characters'
 assert hashlib.sha256((c/'S10_EARLY_SOURCE_TRACKS_R04.json').read_bytes()).hexdigest()==DATA_SHA256
 paths=set();count=0;max_disagreement=0.
 original_head=[r for r in heart209(204)if r['group'] in {'head','face','neck','collar','temple_hand_far','temple_hand_near'}]
 current=lib.canonical204();lookup={r['name']:r for r in current}
 for r in original_head:
  actual=lookup[r['name']+' entry204 reuse'];assert actual['path']==transform_path(r['path'],**CANONICAL_HEAD_FROM209)
  assert math.isclose(actual['outline_width'],r['outline_width']*CANONICAL_HEAD_FROM209['scale'])
 for f in range(204,207):
  spec=lib.get_pose_spec('V01_S10',f);r=row_at(f);assert spec and not inspect_frame_coverage(f,'V01_S10')['missing']
  assert all(spec[k] is False for k in ('native_visual_pass','native_motion_pass','native_contact_binding_checked'))
  assert spec['single_visible_sole']=={'landmark':'visible_far_sole','group':'far_shoe'}
  assert spec['ground_source_evidence']['near_sole']['support_contact_claimed'] is False
  assert spec['ground_surface']=='Open lot continuous paving' and 'native_parent_anchor' not in spec
  for point in ((375,275),(425,185),(468,260),(423,305)):
   max_disagreement=max(max_disagreement,math.dist(_point(point,r['placement']),_point(point,r['head_independent_placement'])))
  rows=spec['factory']();assert len({v['name']for v in rows})==len(rows);groups={v['group']for v in rows}
  assert {'head','face','body','near_leg','far_leg','near_shoe','far_shoe','temple_hand_far','temple_hand_near'}<=groups
  for name,g in spec['contact_groups'].items():assert g in groups and name in spec['contact_landmarks_canvas'] and name in spec['contact_layers']
  for v in rows:
   assert v['color']in spec['palette'];sub=sampled_subpaths(v['path'])
   if not v['stroke']and v['path']not in paths:
    assert len(sub)==1 and sub[0][0]==sub[0][-1]and not strict_crossings(sub[0]),v['name'];paths.add(v['path'])
  count+=len(rows)
 assert max_disagreement<.3,max_disagreement
 for f in (203,207,204.1,True):assert lib.get_pose_spec('V01_S10',f)is None
 assert lib.get_pose_spec('V01_S15',204)is None
 # Only the stale missing-state warning changed in the old library. Preserve both
 # existing source factories and all previously exposed S10/S15 geometry.
 old=subprocess.check_output(['git','show','HEAD:car_references/characters/owner_heart_graduate_r03.py'],cwd=root,text=True)
 now=(c/'owner_heart_graduate_r03.py').read_text()
 def factories(txt):return {n.name:ast.dump(n,include_attributes=False)for n in ast.parse(txt).body if isinstance(n,ast.FunctionDef)and n.name in ('heart209','graduate285','heart_mouth_state')}
 assert factories(old)==factories(now)
 timeline=expected_full_timeline();coverage=[inspect_frame_coverage(v['frame'],v['shot_id'])for v in timeline];missing=[v for v in coverage if v['missing']]
 return {'schema':'CAR_S10_ENTRY_SOURCE_PREFLIGHT_R04','pure_checks_passed':True,'source_frames':[204,205,206],
  'new_body_reference_frame':204,'retained_head_temple_component_reference_frame':209,'contours_across3frames':count,
  'unique_filled_paths':len(paths),'sampled_fill_crossings':0,'curve_check':'24 subdivisions per cubic, not analytic proof',
  'whole_pose_vs_independent_head_registration_max_canvas':max_disagreement,'old_later_S10_and_S15_factories_unchanged':True,
  'native_shot_components':len(coverage),'source_ready_components':len(coverage)-len(missing),
  'missing_by_shot':dict(Counter(v['shot_id']for v in missing)),
  'ground_binding_one_observed_far_sole_only':True,'near_sole_cropped_no_support_claim':True,
  'native_anatomy_visual_pass':False,'native_motion_pass':False,'native_support_contact_checked':False,
  'production_activation':False,'local_Blender_execution':False,'source_raster_or_generated_image_embedded':False,'source_data_sha256':DATA_SHA256}

if __name__=='__main__':
 result=audit();Path(__file__).with_name('PURE_AUDIT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
