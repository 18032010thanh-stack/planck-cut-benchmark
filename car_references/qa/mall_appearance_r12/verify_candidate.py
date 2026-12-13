import importlib.util,hashlib,json,math,sys
from pathlib import Path
import numpy as np
from PIL import Image
root=Path('/workspace/scratch/59542b6d7087');modpath=root/'production/car_references/video01/mall_appearance_refinement.py'
spec=importlib.util.spec_from_file_location('mall_candidate',modpath);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
active=[f for f in range(623) if m.shot_for_frame(f) is not None]
assert active==list(range(188,201))+list(range(202,218))
for f in (0,187,201,218,219,534,622):
 assert m.refine_mall_appearance(None,f)['applied'] is False
 assert m.finish_mall_display('/does/not/exist.png',f,pass_role='main_beauty')['applied'] is False
for role in ('auxiliary_phone','mask','title','scene_linear_capture'):
 assert m.finish_mall_display('/does/not/exist.png',195,pass_role=role)['applied'] is False
v=np.array([m.display_tone(x) for x in np.linspace(0,1,10001)])
assert v[0]==0 and v[-1]==1 and np.all(np.diff(v)>0)
assert m.vignette_transmission(.5,.5)==1
V=[m.vignette_transmission(x,y) for x in np.linspace(0,1,101) for y in np.linspace(0,1,101)]
assert min(V)>0 and max(V)==1
sky=[]
for z in np.linspace(-1,1,101):
 radius=math.sqrt(max(0,1-z*z))
 for a in np.linspace(0,math.tau,101):
  g=m.sky_world_gain((radius*math.cos(a),radius*math.sin(a),z));assert all(math.isfinite(x) and .25<=x<=3.2 for x in g);sky.append(g)
assert [m.film_streak_state(f) for f in active]==[m.film_streak_state(f) for f in active[::-1]][::-1]
maxfilm=max(t['opacity'] for f in active for t in m.film_streak_state(f))
assert maxfilm<=.06
paving=np.array(m.PAVING_ORIGINAL_RAMP)[:,:3]*np.array(m.PAVING_GAIN_RGB)
assert paving.min()>=0 and paving.max()<=m.PAVING_DIFFUSE_MAX
# Only a synthetic numeric colour/alpha fixture is processed locally.
# No actual native render or reference image is modified by these tests.
area=root/'mall_appearance_numeric/verification';area.mkdir(exist_ok=True)
height,width=129,73
rows,cols=np.indices((height,width));rgb=np.stack(((cols*3+rows)%256,(rows*5)%256,(cols*7)%256),axis=-1).astype(np.uint8)
alpha=((cols+3*rows)%256).astype(np.uint8);rgba=np.dstack((rgb,alpha));rgba[height//2,width//2,:3]=255;rgba[0,0,:3]=0
path=area/'synthetic_rgba.png';Image.fromarray(rgba,'RGBA').save(path);sidecar=path.with_suffix('.mall_display.json')
if sidecar.exists():sidecar.unlink()
first=m.finish_mall_display(path,195,pass_role='main_beauty');after=np.array(Image.open(path));assert np.array_equal(after[...,3],alpha)
assert np.all(after[height//2,width//2,:3]==255) and np.all(after[0,0,:3]==0)
sha=hashlib.sha256(path.read_bytes()).hexdigest();second=m.finish_mall_display(path,195,pass_role='main_beauty');assert second['idempotent_existing_output'] and sha==hashlib.sha256(path.read_bytes()).hexdigest()
changed=after.copy();changed[3,3,0]^=1;Image.fromarray(changed,'RGBA').save(path)
try:
 m.finish_mall_display(path,195,pass_role='main_beauty')
 raise AssertionError('Downstream-processed image was wrongly accepted')
except RuntimeError:
 rejected_changed_stage=True
# Independent coordinate observations, not output-image similarity.
obsA={194:283,195:242,196:198,197:168,198:128,199:94}
obsB={210:341,211:328,212:307,213:280}
def residual(observations,track_id):
 rows=[]
 for f,x in observations.items():
  t=next(t for t in m.film_streak_state(f) if t['id']==track_id)
  rows.append({'frame':f,'observed_column_px1080':x,'candidate_column_px1080':t['centre_x']*1080,'residual_px':t['centre_x']*1080-x})
 return {'rows':rows,'rms_px':float(np.sqrt(np.mean([r['residual_px']**2 for r in rows])))}
report={'schema':'V01_R12_MALL_APPEARANCE_PURE_VALIDATION','module_sha256':hashlib.sha256(modpath.read_bytes()).hexdigest(),'active_frames':active,'no_blender_execution':True,'no_actual_native_or_reference_image_processed_locally':True,'synthetic_rgba_alpha_hash_unchanged':first['alpha_sha256_before']==first['alpha_sha256_after'],'idempotent_output_byte_exact':True,'downstream_changed_stage_rejected':rejected_changed_stage,'outside_shot_and_nonbeauty_exit_before_file_access':True,'display_tone_endpoints':[float(v[0]),float(v[-1])],'minimum_discrete_tone_increment':float(np.min(np.diff(v))),'vignette_range': [min(V),max(V)],'dense_sphere_sky_gain_range_rgb':[np.min(sky,axis=0).tolist(),np.max(sky,axis=0).tolist()],'paving_ramp_after':paving.tolist(),'film_max_opacity':maxfilm,'film_reverse_order_state_identical':True,'film_S09_observation_residual':residual(obsA,'source_observed_S09_band'),'film_S10_observation_residual':residual(obsB,'source_observed_S10_late_band'),'synthetic_finishing_receipt':first,'visual_pass':False,'motion_pass':False}
out=root/'mall_appearance_numeric/verification.json';out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ['active_frames','synthetic_finishing_receipt','film_S09_observation_residual','film_S10_observation_residual']},indent=2));print('Film X RMS',report['film_S09_observation_residual']['rms_px'],report['film_S10_observation_residual']['rms_px'])
