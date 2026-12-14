"""Pure math/source checks only; no Blender or image finishing is executed."""
from pathlib import Path
import ast,hashlib,json,math,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from car_references.infra import phone_road_transition_r21 as transition
from car_references.infra import phone_road_uv_onset_r18 as uv
from car_references.infra.s07_uv_onset_diagnostic_r18 import warp_weight
from car_references.video01 import sunset_onset_motion_r21 as motion
from car_references.video01.sunset_onset_environment_r21 import cover_proof
u,v=np.meshgrid(np.linspace(-.2,1.2,61),np.linspace(-.2,1.2,61));points=np.stack((u,v),axis=-1)
last=None;max_backstep=0.;finite=True;default_unchanged=True
for frame in np.linspace(139,152,261):
 base=np.full(u.shape,warp_weight(float(frame)))
 values=uv.uv_alpha(base,points,float(frame),[-.04,1.04],profile=transition.profile())
 finite &= np.isfinite(values).all() and values.min()>=0. and values.max()<=1.
 if last is not None:max_backstep=max(max_backstep,float(np.max(last-values)))
 last=values
 default_unchanged &= np.array_equal(uv.uv_alpha(base,points,float(frame),[-.04,1.04]),uv.uv_alpha(base,points,float(frame),[-.04,1.04],profile=uv.PROFILE))
assert finite and max_backstep<=1.e-12 and default_unchanged
for f in range(142,152):assert transition.recipe(f)['native_component_shots']==['V01_S07','V01_S08']
for f in (141,152,True,142.5):
 try:transition.recipe(f)
 except ValueError:pass
 else:raise AssertionError('Invalid recipe frame admitted')
for f in np.linspace(142.825,185.175,201):
 assert motion.sunset_road_state(float(f))==motion.retained.sunset_road_state(float(f))
flat=lambda s:np.array([*s[0],s[1],s[2],s[3],*s[4],*s[5],s[6]])
h=1.e-4;anchor=motion.ANCHOR_FRAME
left,centre,right=[flat(motion.sunset_road_state(anchor+d)) for d in (-h,0.,h)]
join_error=float(np.max(np.abs((centre-left)/h-(right-centre)/h)))
assert join_error<1.e-5
rear=motion.retained.load_profile()['rear_center_car_m'];lateral_error=0.
for f in np.linspace(141.826,142.824,101):
 before,at,after=[motion._state(float(f+d)) for d in (-h,0.,h)]
 def axle(s):return np.array(s[0])+np.array(motion.retained._rotate(rear,s[1]))
 velocity=(axle(after)-axle(before))/(2*h)*24.
 side=np.array([math.cos(at[1]),math.sin(at[1]),0.])
 lateral_error=max(lateral_error,abs(float(np.dot(velocity,side))))
assert lateral_error<1.e-6
paths=['car_references/infra/render_job.py','car_references/video01/environment.py',
       'car_references/infra/phone_road_transition_r21.py','car_references/infra/phone_road_uv_onset_r18.py',
       'car_references/video01/sunset_onset_motion_r21.py','car_references/video01/sunset_onset_environment_r21.py']
embedded=[]
for path in paths:
 tree=ast.parse((ROOT/path).read_text())
 for node in ast.walk(tree):
  if isinstance(node,ast.Constant) and isinstance(node.value,str) and 'def render_native_scene' in node.value:
   ast.parse(node.value);embedded.append(len(node.value))
report={'schema':'V01_PHONE_ROAD_PRODUCTION_CANDIDATE_PURE_R21','frames':list(range(142,152)),
 'old_default_uv_math_unchanged':bool(default_unchanged),'field_finite_convex':bool(finite),
 'field_maximum_backstep':max_backstep,'field_samples':61*61*261,
 'profile':transition.profile(),'retained_143_and_later_trajectory_exact':True,
 'join_first_derivative_max':join_error,'early_rear_axle_lateral_velocity_max_m_s':lateral_error,
 'early_world_cover':[cover_proof(f) for f in (142,143)],'embedded_driver_parsed_lengths':embedded,
 'native_render_executed':False,'native_visual_pass':False,'native_motion_pass':False,
 'historical_diagnostics_kept_excluded':True}
path=Path(__file__).with_name('PURE_AUDIT.json');path.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ('schema','field_finite_convex','field_maximum_backstep','join_first_derivative_max','early_rear_axle_lateral_velocity_max_m_s','native_render_executed')}))
