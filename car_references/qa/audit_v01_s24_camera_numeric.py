"""S24 camera/track numeric receipt only; no Blender execution or render."""
from pathlib import Path
import importlib.util,json,math,hashlib
ROOT=Path(__file__).resolve().parents[2];QA=Path(__file__).parent
spec=importlib.util.spec_from_file_location('s24',ROOT/'car_references/video01/reaction_context_refinement.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
data=json.loads((QA/'V01_R12_S24_CAMERA_SOURCE_TRACKS.json').read_text())
principal=(540.,960.);seeds={r['feature']:r['source_px']for r in data['features']if r['frame']==534}
rows=[];depths={'signal_head':28.7,'right_light_elbow':18.6,'right_light_base':18.6,'right_palm_bark':25.}
for row in data['features']:
 if not row['accepted_for_camera_fit']:continue
 name=row['feature'];anchor_px=tuple(principal[i]+(seeds[name][i]-principal[i])*m.image_zoom(606)for i in range(2))
 b=m.camera_basis(606);ray=m.pixel_ray(anchor_px,606);distance=(depths[name]-b['origin'][1])/ray[1]
 world=tuple(b['origin'][i]+distance*ray[i]for i in range(3))
 old=m.project_native(world,row['frame'],legacy=True);new=m.project_native(world,row['frame'])
 rows.append({'feature':name,'frame':row['frame'],'source_px':row['source_px'],'legacy_px':old[:2],'candidate_px':new[:2],
              'legacy_error_px':[old[i]-row['source_px'][i]for i in range(2)],'candidate_error_px':[new[i]-row['source_px'][i]for i in range(2)],
              'inferred_fixed_depth_y_m_for_legacy_motion_comparison_only':depths[name],'not_a_recovered_source_world_landmark':True})
def rms(key):return math.sqrt(sum(x*x for r in rows for x in r[key])/(2*len(rows)))
anchor_new=m.camera_pose(606);anchor_old=m.legacy_camera_pose(606)
anchor_errors={key:max(abs(a-b)for a,b in zip(anchor_new[key],anchor_old[key]))for key in ['location','target']}
anchor_errors['lens_mm']=abs(anchor_new['lens']-anchor_old['lens']);assert max(anchor_errors.values())==0.
base=m.camera_basis(606);maxround=0.
for frame in range(534,623):
 b=m.camera_basis(frame);assert b['origin']==base['origin'] and b['forward']==base['forward'] and b['right']==base['right'] and b['up']==base['up']
 for px in [(0,0),(540,960),(1080,1920),(310,674),(796,1049)]:
  ray=m.pixel_ray(px,frame);world=tuple(b['origin'][i]+12.3*ray[i]for i in range(3));back=m.project_native(world,frame)
  maxround=max(maxround,max(abs(a-c)for a,c in zip(px,back[:2])))
for frame in [533,623,float('nan')]:
 try:m.camera_pose(frame)
 except ValueError:pass
 else:raise AssertionError('Out-of-scope camera frame was accepted')
# Rounded actual GitHub R12A F534 matrix copied from its receipt. The legacy
# formula reproduces this observed pose; the new F606 anchor is exactly the
# current production expression, whose native result is pending in R12G.
r12a_matrix=[1.,0.,0.,2.0999999,0.,.0270171,-.999635,-4.,0.,.999635,.0270171,1.59,0.,0.,0.,1.]
b=m.camera_basis(534,legacy=True);analytic=[v for row in zip(b['right'],b['up'],tuple(-v for v in b['forward']),b['origin'])for v in row]+[0.,0.,0.,1.]
receipt_error=max(abs(a-c)for a,c in zip(r12a_matrix,analytic));assert receipt_error<2e-6
secondary=[]
for row in data['features']:
 if row['feature']in depths or row['frame']==534 or row['ncc']<.65:continue
 pred=[principal[i]+(seeds[row['feature']][i]-principal[i])*m.image_zoom(row['frame'])for i in range(2)]
 secondary.append({**row,'candidate_zoom_prediction_px':pred,'residual_px':[pred[i]-row['source_px'][i]for i in range(2)]})
result={'schema':m.CAMERA_REVISION,'status':'NUMERIC_CANDIDATE_ONLY_NO_IMAGE_MOTION_OR_ENVIRONMENT_PASS',
 'module_sha256':hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest(),'reference_sha256':m.REFERENCE_SHA256,
 'accepted_source_matches':len(rows),'source_fit_component_RMS_px':data['camera_fit']['component_RMS_px'],
 'legacy_component_RMS_px_at_inferred_static_depths':rms('legacy_error_px'),'candidate_component_RMS_px':rms('candidate_error_px'),
 'anchor_F606_exact_current_expression_error':anchor_errors,'actual_R12A_F534_legacy_matrix_max_abs_error':receipt_error,
 'camera_translation_rotation_static_all89frames':True,'native_ray_projection_roundtrip_max_px':maxround,
 'canary_poses':{str(f):m.camera_contract(f)for f in [534,546,558,578,606,622]},
 'primary_rows':rows,'secondary_correspondences_not_used_to_force_camera':secondary,
 'retained_ambiguities':['Far tower edge and cap mast do not follow the dominant near-scene zoom exactly; preserve their residuals for context/depth review.',
 'The source actor grows independently of the background. No final actor geometry or foot contact has been approved.',
 'Static-depth legacy comparison is an inferred motion illustration, not a full inverse reconstruction of source geometry.',
 'No native render or new effects transport under the new camera was evaluated by this script.'],
 'required_native_checks':['F534/F546/F558/F606 same-frame comparisons','All89frames at24FPS; zoom continuity, actor support, sky and border coverage','Preimpact haze, flash, dust/debris/contact at existing timings remain separate native checks']}
(QA/'V01_R12_S24_CAMERA_NUMERIC.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items()if k not in ['canary_poses','primary_rows','secondary_correspondences_not_used_to_force_camera']},indent=2))
