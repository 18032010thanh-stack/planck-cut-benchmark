"""Full-resolution source NCC and native receipt audit for S09 optical motion.

Only numeric JSON is written. No Blender execution, production-image warp,
reference asset export, stochastic grain generation, or scene edit occurs.
"""
import argparse, ast, hashlib, importlib.util, json, pathlib, subprocess
import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.signal import correlate, find_peaks
from PIL import Image

REFERENCE_SHA='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
H_COMMIT='32db8c57e7504fdb5ba210d3fb77ad794262f3d9'
H_RUN='49174104829'
ANCHOR=195
HOLDOUT_NAMES={'bg_statue_head','bg_red_roof_right','bg_right_sign','bg_far_lamp',
 'car_left_headlight','car_front_wheel_hub','car_side_mirror','car_fog_port',
 'ground_parking_corner','ground_texture_bottom'}
PTS=[
 ('bg_lamp_junction','background',(518,414),23),
 ('bg_lamp_right_tip','background',(586,396),17),
 ('bg_statue_head','background',(190,629),25),
 ('bg_statue_base','background',(151,704),24),
 ('bg_gold_dome','background',(263,645),23),
 ('bg_left_roof','background',(54,682),24),
 ('bg_left_curb','background',(74,738),24),
 ('bg_utility_cap','background',(308,611),21),
 ('bg_red_roof_left','background',(793,654),23),
 ('bg_red_roof_right','background',(901,642),23),
 ('bg_right_sign','background',(1024,699),24),
 ('bg_right_lamp','background',(963,560),24),
 ('bg_far_lamp','background',(393,610),21),
 ('ground_parking_corner','ground',(500,1261),30),
 ('ground_white_chip','ground',(432,1450),25),
 ('ground_paint_left','ground',(40,1090),21),
 ('ground_texture_right','ground',(841,1530),28),
 ('ground_texture_bottom','ground',(570,1760),32),
 ('car_grille','car',(234,962),25),
 ('car_left_headlight','car',(147,938),23),
 ('car_right_headlight','car',(515,982),25),
 ('car_front_wheel_hub','car',(638,1056),28),
 ('car_rear_wheel_hub','car',(951,931),22),
 ('car_roof_wind_corner','car',(702,713),25),
 ('car_wind_bottom_corner','car',(697,826),25),
 ('car_side_mirror','car',(797,813),22),
 ('car_door_handle','car',(886,835),18),
 ('car_side_vent','car',(716,906),25),
 ('car_fog_port','car',(398,1093),25),
 ('car_bumper_left','car',(112,1033),20),
 ('car_rear_window_corner','car',(927,790),25),
 ('title_left','title',(172,323),22),
 ('title_right','title',(902,325),22),
]

def sums(a,n):
 z=np.pad(np.asarray(a,dtype=np.float64),((1,0),(1,0))).cumsum(0).cumsum(1)
 return z[n:,n:]-z[:-n,n:]-z[n:,:-n]+z[:-n,:-n]

def ncc(anchor,target,center,radius,search=25):
 x,y=map(int,center);r=int(radius);s=min(search,x-r,y-r,target.shape[1]-1-x-r,target.shape[0]-1-y-r)
 a=anchor[y-r:y+r+1,x-r:x+r+1].astype(np.float64)
 b=target[y-r-s:y+r+s+1,x-r-s:x+r+s+1].astype(np.float64)
 a-=a.mean();n=a.shape[0]
 numerator=correlate(b,a,mode='valid',method='fft')
 variance=np.maximum(1e-12,sums(b*b,n)-sums(b,n)**2/a.size)
 response=numerator/np.sqrt(variance*(a*a).sum())
 iy,ix=np.unravel_index(np.argmax(response),response.shape)
 if ix in (0,response.shape[1]-1) or iy in (0,response.shape[0]-1):
  return dict(dx=float(ix-s),dy=float(iy-s),ncc=float(response[iy,ix]),at_boundary=True)
 c=response[iy,ix];l=response[iy,ix-1];rr=response[iy,ix+1];u=response[iy-1,ix];d=response[iy+1,ix]
 dx=float(.5*(l-rr)/(l-2*c+rr));dy=float(.5*(u-d)/(u-2*c+d))
 return dict(dx=float(ix-s+dx),dy=float(iy-s+dy),ncc=float(c),at_boundary=False,
             peak_curvature_xy=[float(2*c-l-rr),float(2*c-u-d)])

def fit(rows):
 if len(rows)<3:return {'status':'INSUFFICIENT_LANDMARKS','count':len(rows)}
 pos=np.array([x['point'] for x in rows]); disp=np.array([[x['dx'],x['dy']] for x in rows]);v=pos-[540,960]
 A=np.zeros((2*len(rows),4));A[::2,0]=1;A[1::2,1]=1;A[::2,2]=v[:,0];A[1::2,2]=v[:,1];A[::2,3]=-v[:,1];A[1::2,3]=v[:,0]
 b=disp.ravel();coef=np.linalg.lstsq(A,b,rcond=None)[0];err=(b-A@coef).reshape(-1,2)
 return dict(count=len(rows),tx=coef[0],ty=coef[1],scale=np.hypot(1+coef[2],coef[3]),roll_deg=np.degrees(np.arctan2(coef[3],1+coef[2])),rms=np.sqrt(np.mean(err**2)),maxerr=np.max(np.linalg.norm(err,axis=1)),residuals=err.tolist(),coef=coef.tolist())

def sha(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()

def design(rows,kind='zoom_vertical'):
 n=len(rows);t=np.array([r['frame']-ANCHOR for r in rows],float)
 xy=np.array([r['point'] for r in rows],float)-[540,960]
 x,y=xy.T;target=np.array([[r['dx'],r['dy']] for r in rows]).ravel()
 if kind=='static':A=np.zeros((n*2,0))
 elif kind=='translation':
  A=np.zeros((n*2,2));A[::2,0]=t;A[1::2,1]=t
 elif kind=='zoom_vertical':
  A=np.zeros((n*2,2));A[::2,0]=t*x;A[1::2,0]=t*y;A[1::2,1]=t
 elif kind=='similarity':
  A=np.zeros((n*2,4));A[::2,0]=t;A[1::2,1]=t;A[::2,2]=t*x;A[1::2,2]=t*y;A[::2,3]=-t*y;A[1::2,3]=t*x
 elif kind=='affine':
  A=np.zeros((n*2,6));A[::2,0]=t;A[::2,1]=t*x;A[::2,2]=t*y;A[1::2,3]=t;A[1::2,4]=t*x;A[1::2,5]=t*y
 else:raise ValueError(kind)
 sigma=np.array([max(.15,r['spread']) for r in rows])
 return A,target,sigma

def fit_time(rows,kind='zoom_vertical'):
 A,b,sigma=design(rows,kind);weights=np.repeat(1/sigma**2,2)
 for _ in range(6):
  coef=np.linalg.lstsq(A*np.sqrt(weights[:,None]),b*np.sqrt(weights),rcond=None)[0]
  errors=(b-A@coef).reshape(-1,2);length=np.linalg.norm(errors,axis=1)
  weights=np.repeat((1/sigma**2)*np.minimum(1.,.45/np.maximum(length,1e-12)),2)
 return {'kind':kind,'coefficients':coef.tolist(),'observation_count':len(rows),
         'component_rms_pixels':float(np.sqrt(np.mean(errors**2))),
         'median_vector_error_pixels':float(np.median(length)),
         'p95_vector_error_pixels':float(np.quantile(length,.95)),
         'max_vector_error_pixels':float(np.max(length))}

def evaluate(rows,fit):
 A,b,_=design(rows,fit['kind']);errors=(b-A@fit['coefficients']).reshape(-1,2)
 lengths=np.linalg.norm(errors,axis=1)
 return {'count':len(rows),'component_rms_pixels':float(np.sqrt(np.mean(errors**2))),
         'median_vector_pixels':float(np.median(lengths)),
         'p95_vector_pixels':float(np.quantile(lengths,.95)),
         'max_vector_pixels':float(np.max(lengths))}

def native_receipts(evidence):
 result=[];images={}
 for folder in sorted(evidence.glob('car-receipts-*')):
  source=folder/'frame_records.json'
  if not source.exists():continue
  for record in json.loads(source.read_text()):
   f=record['frame_zero_based']
   if not 188<=f<=201:continue
   image_path=evidence/folder.name.replace('car-receipts','car-frames')/record['file']
   image=Image.open(image_path).convert('RGB');actual_sha=sha(image_path)
   assert actual_sha==record['sha256']
   assert image.size==(540,960) and record['fps']==24 and record['samples']==24
   assert record['source']['git_sha']==H_COMMIT and str(record['source']['run_id'])==H_RUN
   m=record['builder_metadata'];light=m.get('mall_lighting_refinement',{})
   images[f]=np.asarray(image)
   result.append({'frame':f,'png_sha256':actual_sha,'decoded_rgb_sha256':hashlib.sha256(images[f].tobytes()).hexdigest(),
    'dimensions':[540,960],'fps':record['fps'],'samples':record['samples'],'source':record['source'],
    'record_file_sha256':sha(source),'camera':record['camera'],'vehicle_transform':m.get('vehicle_transform'),
    'lighting':{k:light.get(k) for k in ['module_sha256','physical_background_strength','hdr_weight','key_after']},
    'mall_appearance_present':'mall_appearance_refinement' in m,'fade_alpha':record['display_fade_finishing']['alpha'],
    'intentional_black_transition':m.get('intentional_black_transition',False)})
 result.sort(key=lambda q:q['frame']);assert [r['frame'] for r in result]==list(range(188,202))
 assert len({r['png_sha256'] for r in result if 193<=r['frame']<=200})==1
 d=images[192].astype(int)-images[193].astype(int)
 return {'records':result,'frames193_200_png_and_pixels_identical':True,
         'frame192_vs193':{'changed_pixels':int(np.sum(np.any(d!=0,axis=2))),'maximum_channel_change':int(np.max(np.abs(d))),
         'mean_absolute_channel_change':float(np.mean(np.abs(d)))}}

def pure_camera_proof(path):
 ast.parse(path.read_text())
 spec=importlib.util.spec_from_file_location('s09_optical_candidate',path)
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 base=module.camera_pose(195)
 assert base['location']==(3.992,-6.973,1.463) and base['target']==(.205,-1.122,.508)
 assert base['lens']==38. and base['shift_y']==0. and base['roll']==0.
 basis=module.camera_basis(195);focal=basis['focal_pixels'];maximum=0.;count=0
 for depth in [2.,5.,25.,100.,500.]:
  for x in [80.,540.,1000.]:
   for y in [400.,960.,1700.]:
    world=tuple(basis['origin'][i]+depth*(basis['forward'][i]+basis['right'][i]*(x-540)/focal+basis['up'][i]*(960-y)/focal) for i in range(3))
    for frame in [188+i*.125 for i in range(97)]:
     pose=module.camera_pose(frame);actual=module.project_native(world,frame)
     expected=(540+(x-540)*pose['relative_scale'],960+(y-960)*pose['relative_scale']+module.VERTICAL_NATIVE_PIXELS_PER_FRAME*(frame-195))
     maximum=max(maximum,max(abs(a-b) for a,b in zip(actual[:2],expected)));count+=1
 assert maximum<1e-8
 for frame in range(623):
  if not 188<=frame<=200:assert not module.apply_camera_motion(None,frame)['applied']
 return {'schema':'V01_S09_OPTICAL_CAMERA_PURE_SCOPE_PROOF_R01','module_sha256':sha(path),
         'F195_source_pose_exact_baseline':True,'fixed_world_projection_samples':count,
         'max_native_pixel_projection_error':maximum,'outside_scope_count_early_no_blender':610,
         'camera_pose_before_after':{str(f):module.camera_pose(f) for f in [188,195,200]},
         'syntax_import_ok':True,'native_camera_readout_pending':True,
         'local_Blender_used':False,'visual_pass':False,'motion_pass':False}

def main(args):
 reference=pathlib.Path(args.reference);evidence=pathlib.Path(args.evidence)
 assert sha(reference)==REFERENCE_SHA
 raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(reference),'-vf',"select='between(n,188,201)'",'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','gray','-'])
 all_images=np.frombuffer(raw,np.uint8).reshape(14,1920,1080).astype(np.float32)
 images=all_images[:13]
 anchor=gaussian_filter(images[7],.65);anchor_hp=anchor-gaussian_filter(anchor,6)
 result=[]
 for f,img in enumerate(images,188):
  target=gaussian_filter(img,.65);target_hp=target-gaussian_filter(target,6);rows=[]
  for name,group,point,r in PTS:
   variants=[]
   for radius,meth in [(r,'gray'),(max(14,r-6),'gray'),(r+6,'gray'),(r,'highpass')]:
    a,b=(anchor,target) if meth=='gray' else (anchor_hp,target_hp)
    q=ncc(a,b,point,radius);q.update(radius=radius,method=meth);variants.append(q)
   good=[q for q in variants if q['ncc']>.80 and not q['at_boundary']]
   motion=np.median([[q['dx'],q['dy']] for q in good],axis=0) if good else np.array([np.nan,np.nan])
   spread=np.max(np.linalg.norm(np.array([[q['dx'],q['dy']] for q in good])-motion,axis=1)) if good else 999
   rows.append(dict(name=name,group=group,point=list(point),dx=float(motion[0]),dy=float(motion[1]),spread=float(spread),good_variants=len(good),variants=variants))
  scene=[q for q in rows if q['group']!='title' and q['spread']<1 and q['good_variants']>=3]
  initial=fit(scene); keep=[q for q,e in zip(scene,initial['residuals']) if np.linalg.norm(e)<1.5]
  summary=fit(keep);summary['accepted']=[q['name'] for q in keep]
  groups={g:fit([q for q in scene if q['group']==g]) for g in ['background','car','ground']}
  result.append(dict(frame=f,tracks=rows,similarity=summary,groups=groups))
 # Remove each track's tiny parabolic self-registration offset. The anchor
 # is exact and is excluded from all fitted velocity/uncertainty samples.
 base={q['name']:q for q in result[7]['tracks']}
 observed=[]
 for frame in result:
  for p in frame['tracks']:
   if p['group']=='title' or p['good_variants']<3 or p['spread']>.75:continue
   observed.append({'frame':frame['frame'],**{k:p[k] for k in ['name','group','point','spread']},
                    'dx':p['dx']-base[p['name']]['dx'],'dy':p['dy']-base[p['name']]['dy']})
 stable=[q for q in observed if 192<=q['frame']<=200 and q['frame']!=195 and q['group'] in ('background','car')]
 fit_result=fit_time(stable)
 models={kind:fit_time(stable,kind) for kind in ['static','translation','zoom_vertical','similarity','affine']}
 spatial_train=[q for q in stable if q['name'] not in HOLDOUT_NAMES]
 spatial_test=[q for q in stable if q['name'] in HOLDOUT_NAMES]
 spatial_model=fit_time(spatial_train)
 temporal_train=[q for q in stable if q['frame'] not in (193,197,199)]
 temporal_test=[q for q in stable if q['frame'] in (193,197,199)]
 temporal_model=fit_time(temporal_train)
 groups={g:{'fit':fit_time([q for q in stable if q['group']==g]),
             'cross_model_test':evaluate([q for q in stable if q['group']!=g],fit_time([q for q in stable if q['group']==g]))}
         for g in ['background','car']}
 rng=np.random.default_rng(913200);by_name={}
 for q in stable:by_name.setdefault(q['name'],[]).append(q)
 names=sorted(by_name);boots=[]
 for _ in range(400):
  selected=rng.choice(names,len(names),replace=True)
  boots.append(fit_time([q for n in selected for q in by_name[n]])['coefficients'])
 interval=np.quantile(boots,[.025,.5,.975],axis=0)
 zoom_rate,vertical_rate=fit_result['coefficients']
 desired=[]
 for frame in range(188,201):
  dt=frame-195;scale=1+zoom_rate*dt;shift_y=vertical_rate*dt/1920
  desired.append({'frame':frame,'relative_scale':scale,'vertical_translation_native_pixels':vertical_rate*dt,
                  'lens_mm':38*scale,'shift_x':0.,'shift_y':shift_y,'sensor_shift_mm':36*shift_y,
                  'location':[3.992,-6.973,1.463],'target':[.205,-1.122,.508],'roll':0.})
 title=[]
 for frame in result:
  for p in frame['tracks']:
   if p['group']=='title':title.append({'frame':frame['frame'],'name':p['name'],
     'relative_to_self_anchor_dx':p['dx']-base[p['name']]['dx'],
     'relative_to_self_anchor_dy':p['dy']-base[p['name']]['dy']})
 streaks=[]
 for frame,img in enumerate(images,188):
  profile=np.median(np.log(np.maximum(img[40:250],1)),axis=0)
  response=gaussian_filter1d(profile,1.5)-gaussian_filter1d(profile,35.)
  peaks,props=find_peaks(-response[35:500],prominence=.0025,distance=24)
  candidates=sorted([{'x_native':int(x+35),'prominence_log_luma':float(prom),'negative_highpass_log_luma':float(-response[x+35])}
                    for x,prom in zip(peaks,props['prominences'])],key=lambda q:q['prominence_log_luma'],reverse=True)
  streaks.append({'frame':frame,'upper_sky_y_range':[40,250],'candidate_band_columns':candidates[:4]})
 black=all_images[13].copy();black[260:390,120:960]=0
 camera_path=pathlib.Path(args.camera_module) if args.camera_module else pathlib.Path(__file__).resolve().parents[2]/'video01/mall_camera_motion_refinement.py'
 camera_proof=pure_camera_proof(camera_path)
 output={
  'schema':'V01_R12H_S09_OPTICAL_MOTION_AUDIT_R01','status':'NUMERIC_CANDIDATE_NO_NATIVE_IMAGE_OR_MOTION_PASS',
  'reference':{'sha256':REFERENCE_SHA,'frames':[188,201],'dimensions':[1080,1920],'fps':24,
               'source_frames_visually_inspected_at_native24FPS_sampling':True,'F201_outside_title_mean_luma':float(black.mean()),
               'source_pixels_exported':False},
  'source_tracking':{'anchor':195,'patches':PTS,'full_resolution':True,'search_radius_pixels':25,
    'methods':'Normalized cross-correlation, three patch sizes plus highpass, quadratic subpixel peak; median accepted displacement.',
    'quality_filter':'At least3 variants NCC>0.80, off search boundary, max spread<=0.75px; primary fit uses background+car192–200.',
    'uncertainty':'400 cluster bootstraps over whole landmark IDs, seed913200;95% interval conditional on the selected model and registration. Not physical camera calibration confidence.',
    'tracks_and_per_frame_unconstrained_fits':result,'accepted_motion_observations':observed},
  'time_model':fit_result,'model_comparison':models,
  'coefficient_bootstrap_025_50_975':interval.tolist(),
  'zoom_centre_equivalent_native_pixels':[540.,960.-vertical_rate/zoom_rate],
  'holdouts':{'spatial':{'withheld_landmarks':sorted(HOLDOUT_NAMES),'fit':spatial_model,'test':evaluate(spatial_test,spatial_model)},
              'temporal':{'withheld_frames':[193,197,199],'fit':temporal_model,'test':evaluate(temporal_test,temporal_model)},
              'ground_outside_primary_fit':evaluate([q for q in observed if 192<=q['frame']<=200 and q['frame']!=195 and q['group']=='ground'],fit_result),
              'fade_frames_outside_primary_fit':evaluate([q for q in observed if q['frame']<192],fit_result),
              'background_vs_car':groups},
  'title_control':title,'film_band_detection':streaks,'desired_optical_camera':desired,
  'native_H':native_receipts(evidence),'probe_sha256':sha(__file__),'camera_candidate_pure_proof':camera_proof,
  'limits':['Uniform image scaling alone cannot distinguish an original optical zoom from a digital editorial zoom.',
            'A fixed physical camera with focal length and small sensor shift reproduces this supported projective motion without moving the environment.',
            'No independent parallax or coherent nonrigid car deformation is established at the measured residual level.',
            'Film-band candidates are brightness changes, not geometric tracks. Existing frozen L appearance already owns these events.',
            'Compressed fine residual noise is not proof of a separate deliberate film-grain layer; no new random grain is proposed.',
            'Early fade frames have worse feature precision; they validate but do not drive the final motion fit.',
            'No local Blender, image warp for production, material/world/vehicle edit or render was performed.'],
  'visual_pass':False,'motion_pass':False}
 path=pathlib.Path(args.output);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(output,indent=2)+'\n')
 (path.parent/'V01_R12_S09_OPTICAL_CAMERA_PURE_PROOF.json').write_text(json.dumps(camera_proof,indent=2)+'\n')
 print(json.dumps({'output':str(path),'sha256':sha(path),'fit':fit_result,'bootstrap95':interval.tolist(),
                   'spatial_holdout':output['holdouts']['spatial']['test'],'temporal_holdout':output['holdouts']['temporal']['test']},indent=2))

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--reference',required=True);parser.add_argument('--evidence',required=True);parser.add_argument('--output',required=True);parser.add_argument('--camera-module')
 main(parser.parse_args())
