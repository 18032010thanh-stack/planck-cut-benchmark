"""Pure source-state, contact and opening-router audit; no Blender renders."""
from __future__ import annotations
import ast,hashlib,json,math,subprocess
from pathlib import Path
from collections import Counter
from car_references.characters import owner_wheel_library_r04 as library
from car_references.characters import owner_opening_library_r04 as opening
from car_references.characters.owner_pose_library_r03 import get_pose_spec as routed
from car_references.characters.owner_repair_r03 import wheel241
from car_references.characters.owner_wheel_tracks_r04 import row_at,DATA_SHA256
from car_references.characters.production_r03 import inspect_frame_coverage
from car_references.characters.timeline_r03 import expected_full_timeline
from car_references.characters.native_candidate import _point
from car_references.qa.companion_buyer_r03.audit_libraries import sampled_subpaths,strict_crossings

def inside(point,polygon):
 x,y=point;flag=False
 for (ax,ay),(bx,by)in zip(polygon,polygon[1:]):
  if (ay>y)!=(by>y)and x<(bx-ax)*(y-ay)/(by-ay)+ax:flag=not flag
 return flag

def audit():
 root=Path(__file__).resolve().parents[3];c=root/'car_references/characters'
 assert hashlib.sha256((c/'S12_SOURCE_EXPOSURE_R04.json').read_bytes()).hexdigest()==DATA_SHA256
 fills=set();count=0;holdmax=0.;states=set();heads=set();policies=Counter()
 for f in range(234,247):
  s=library.get_pose_spec('V01_S12',f);r=row_at(f);drawings=s['factory']();count+=len(drawings)
  assert len({v['name']for v in drawings})==len(drawings)
  assert all(s[k]is False for k in ('native_visual_pass','native_motion_pass','native_contact_binding_checked'))
  assert s['measured_placement']=={'scale':1.,'rotation_degrees':0.,'translation_canvas':[0.,0.],'pivot_canvas':[0.,0.]}
  assert 'native_parent_anchor'not in s and len(s['native_plane_contacts'])==2
  assert {v['landmark']for v in s['native_plane_contacts']}=={'wheel_far_grip','wheel_near_grip'}
  assert all(v['mesh_name']=='V01_REPAIR_DETACHED_WHEEL'and v['clearance_m']==.0015 for v in s['native_plane_contacts'])
  groups={v['group']for v in drawings}
  for name,group in s['contact_groups'].items():assert group in groups and name in s['contact_landmarks_canvas']and name in s['contact_layers']
  if f<=235:
   assert s['contact_binding_status']=='EXPLICIT_NATIVE_PLANE_CONTACTS'and 'near_shoe'not in groups
   assert s['ground_source_evidence']['both_feet']['support_contact_claimed']is False
  else:
   assert s['contact_binding_status']=='NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE'and s['single_visible_sole']['group']=='near_shoe'
   assert s['ground_source_evidence']['far_leg']['support_contact_claimed']is False
  if f==241:assert drawings==wheel241()
  if f>=241:assert [v for v in drawings if v['group']in {'near_shoe','near_leg'}]==[v for v in wheel241()if v['group']in {'near_shoe','near_leg'}]
  skin=[]
  for v in drawings:
   assert v['color']in s['palette'];p=sampled_subpaths(v['path'])
   if v['group']=='head'and v['color']=='skin'and not v['stroke']:skin.extend(p)
   if not v['stroke']and v['path']not in fills:
    assert len(p)==1 and p[0][0]==p[0][-1]and not strict_crossings(p[0]),v['name'];fills.add(v['path'])
  for eye in s['eye_centres_canvas'].values():assert any(inside(eye,poly)for poly in skin),(f,eye)
  track={k:r['head_hold_measurement'][k]for k in ('scale','rotation_degrees','translation_canvas','pivot_canvas')}
  for point in ((300,180),(350,240),(400,280),(500,250)):holdmax=max(holdmax,math.dist(_point(point,track),point))
  assert not inspect_frame_coverage(f,'V01_S12')['missing'];states.add(r['arm_state']);heads.add(r['head_state']);policies[s['contact_binding_status']]+=1
 assert holdmax<.125
 for f in (233,247,234.2,True):assert library.get_pose_spec('V01_S12',f)is None
 assert library.get_pose_spec('V01_S11',241)is None
 old=subprocess.check_output(['git','show','HEAD:car_references/characters/owner_repair_r03.py'],cwd=root,text=True)
 new=(c/'owner_repair_r03.py').read_text()
 def preserved(txt):return {n.name:ast.dump(n,include_attributes=False)for n in ast.parse(txt).body if isinstance(n,ast.FunctionDef)and n.name in ('kneel226','wheel241')}
 assert preserved(old)==preserved(new)
 for f in range(15):
  a=opening.get_pose_spec('V01_S01',f);b=routed('V01_S01',f)
  assert a['factory']()==b['factory']() and a['measured_placement']==b['measured_placement']
  assert b['measured_placement']['scale']==1 and b['measured_placement']['translation_canvas']==[0.,0.]
  assert b['native_parent_anchor']=='V01_E46_ROOT'and not inspect_frame_coverage(f,'V01_S01')['missing']
 coverage=[inspect_frame_coverage(v['frame'],v['shot_id'])for v in expected_full_timeline()];missing=[v for v in coverage if v['missing']]
 assert len(coverage)==633 and not missing
 timeline=expected_full_timeline();roles=sum(len(v['roles'])for v in timeline);absence=sum(v['intentional_actor_absence']for v in timeline)
 return {'schema':'CAR_S12_SOURCE_LIBRARY_PREFLIGHT_R04','pure_checks_passed':True,'source_frames':list(range(234,247)),
  'skull_source_views':sorted(heads),'arm_body_states':sorted(states),'contours_across13frames':count,
  'unique_closed_fills':len(fills),'sampled_fill_crossings':0,'curve_check':'24 samples per cubic, not analytic proof',
  'head_hold_independent_registration_max_canvas':holdmax,'F241_factory_and_S11_foundation_unchanged':True,
  'first_two_frames_no_visible_feet_or_ground_claim':True,'both_native_tread_hand_bindings_required_every_frame':True,
  'binding_policies':dict(policies),'S01_routed15_of15_without_double_head_placement':True,
  'native_shot_components':len(coverage),'source_ready_components':len(coverage),'source_actor_roles':roles,
  'intentional_absence_components':absence,'missing_by_shot':{},'native_visual_pass':False,'native_contact_pass':False,
  'native_motion_pass':False,'production_activation':False,'local_Blender_execution':False,
  'source_raster_or_generated_image_embedded':False,'source_data_sha256':DATA_SHA256}

if __name__=='__main__':
 result=audit();Path(__file__).with_name('PURE_AUDIT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
