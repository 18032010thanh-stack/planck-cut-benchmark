"""Bounded R13 city candidate proof; no local Blender or render execution."""
from pathlib import Path
import ast
import hashlib
import json
import math
import subprocess
import sys
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from car_references.video01 import departure_trajectory_r13 as motion
from car_references.video01 import city_facade_refinement as facade
from car_references.video01 import city_surface_r13 as surface

BASELINE='40329f3cf9b72c92e68cf6056b5bc34881186468'
map_path=Path(sys.argv[1])
if hashlib.sha256(map_path.read_bytes()).hexdigest()!=surface.DIFFUSE_SHA256:
    raise SystemExit('Wrong locked road map')
pixels=np.asarray(Image.open(map_path),dtype=np.float64)/255.
linear=np.where(pixels<=.04045,pixels/12.92,((pixels+.055)/1.055)**2.4)
weights=np.asarray((.2126,.7152,.0722))
luminance=linear@weights
old=np.asarray((.19,.19,.185))+np.clip((luminance-.02)/.38,0.,1.)[...,None]*np.asarray((.18,.16,.135))
new=np.minimum(luminance[...,None]/surface.SOURCE_MEDIAN_LINEAR_LUMINANCE*np.asarray(surface.MEDIAN_ALBEDO),surface.ALBEDO_LIMIT)
old_y,new_y=old@weights,new@weights
mapping={'source_sha256':surface.DIFFUSE_SHA256,
 'source_median_linear_rec709':float(np.median(luminance)),
 'source_std_over_mean':float(luminance.std()/luminance.mean()),
 'old_mapped_std_over_mean':float(old_y.std()/old_y.mean()),
 'new_mapped_std_over_mean':float(new_y.std()/new_y.mean()),
 'old_median_linear_rgb':np.median(old,axis=(0,1)).tolist(),
 'new_median_linear_rgb':np.median(new,axis=(0,1)).tolist(),
 'new_clamped_channel_fraction':float((new>=surface.ALBEDO_LIMIT).mean()),
 'native_shading_and_display_colour_prediction':False}

checks={}
checks['measured_linear_median_matches_runtime_constant']=abs(mapping['source_median_linear_rec709']-surface.SOURCE_MEDIAN_LINEAR_LUMINANCE)<1e-12
checks['source_texture_relative_variation_restored']=abs(mapping['source_std_over_mean']-mapping['new_mapped_std_over_mean'])<.0001
checks['albedo_finite_bounded_and_nonnegative']=bool(np.isfinite(new).all() and new.min()>=0 and new.max()<=surface.ALBEDO_LIMIT)

# Same observed base corners; other timestamps are independent manual source
# witnesses. Five-pixel bounds cover edge occlusion/antialiasing, not geometry
# or frame-clock uncertainty. Upper floor and glazing appearance remain open.
observations={500:((525.,650.),(812.,602.)),515:((584.,685.),(874.,633.)),
              530:((641.,721.),(937.,667.))}
projections={}
for frame,observed in observations.items():
    projected=[motion.project_world(frame,p)[:2] for p in (facade.FRONT_A,facade.FRONT_B)]
    errors=np.asarray(projected)-observed
    projections[str(frame)]={'observed_px1080':observed,'observed_manual_bound_px':5,
                            'projected_px1080':projected,'error_px':errors.tolist()}
checks['F515_two_measured_base_corners_match']=np.max(np.abs(projections['515']['error_px']))<1e-8
checks['F500_F530_base_corner_holdout_within_8px']=max(np.max(np.abs(projections[str(f)]['error_px'])) for f in (500,530))<8.
layout=facade.frontage_layout();a=np.asarray(facade.FRONT_A);b=np.asarray(facade.FRONT_B);n=np.asarray(layout['outward_normal'])
footprint=np.asarray([a,b,b-n*facade.DEPTH_M,a-n*facade.DEPTH_M])
checks['closed_frontage_stays_behind_existing_opposite_road_edge']=float(footprint[:,0].max())< -17.15-.5
checks['window_floors_metric_horizontal_and_depth_prior_kept']=facade.DEPTH_M==22. and facade.FLOOR_M==3.8 and a[2]==b[2]==6.2
checks['cream_closed_volume_grounded_outside_carriageway']=facade.CREAM_TOWER['x_max']<-17.15-.5 and facade.CREAM_TOWER['depth_m']==20.
checks['palm_roots_above_ground_outside_carriageway']=all(spec['curve'][0][2]==.14 and spec['curve'][0][0]<-17.15-.5 for spec in facade.PALMS)
checks['all_city_caster_roots_inside_original_owner_walk']=all(1.5<spec['root'][0]<5.0 and -89.<spec['root'][1]<89. and spec['root'][2]==.14 for spec in surface.CASTERS)
checks['S23_exterior_inactive_outside_shot']=all(facade.refine_city_facade(None,f)['scene_mutated'] is False for f in (393,401,475,499,534,606,622))

baseline_location=subprocess.check_output(['git','show',BASELINE+':car_references/video01/location_city.py'],cwd=ROOT).decode()
current_location=(ROOT/'car_references/video01/location_city.py').read_text()
def calls_in(source,function,method):
    tree=ast.parse(source);body=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==function)
    return [ast.dump(n,include_attributes=False) for n in ast.walk(body)
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
            and isinstance(n.func.value,ast.Name) and n.func.value.id=='C' and n.func.attr==method]
checks['all_existing_road_walk_curbs_and_lane_box_geometry_unchanged']=calls_in(baseline_location,'_road_and_walk','box')==calls_in(current_location,'_road_and_walk','box')
checks['all_existing_city_palm_calls_unchanged']=calls_in(baseline_location,'_palms_and_garden','palm')==calls_in(current_location,'_palms_and_garden','palm')
protected={
 'departure_trajectory_r13.py':'5738d448eea09964d63e41ba0627713f5b79b65c24921d8477b0b912c5a444bf',
 'departure_smoke_refinement.py':'4db897db8e9ed77b826ace04a9b0c9ca5c29531eadaea5d9f3b508981befe66e',
 'departure_smoke_eddies.py':'a08355fb9c6d14ea1f85acfede5c96531bc0bd0d0c47f5ab1533d7b843ab3afb'}
checks['frozen_launch_path_and_smoke_history_bytes_unchanged']=all(hashlib.sha256((ROOT/'car_references/video01'/name).read_bytes()).hexdigest()==sha for name,sha in protected.items())

feet={500:{'near':(748.,925.),'middle':(401.,897.),'far':(181.,878.)},
      515:{'near':(815.,960.),'middle':(461.,933.),'far':(236.,913.)},530:{'near':(881.,998.)}}
ground={};groups={}
for frame,items in feet.items():
    ground[str(frame)]={}
    for name,pixel in items.items():
        origin,ray=motion.pixel_ray(frame,pixel);origin,ray=np.asarray(origin),np.asarray(ray)
        point=origin+ray*(.14-origin[2])/ray[2]
        ground[str(frame)][name]={'source_foot_pixel1080':pixel,'manual_pixel_bound':5,'ground_world_m':point.tolist()}
        groups.setdefault(name,[]).append(point)
means={name:np.mean(points,axis=0) for name,points in groups.items()}
centres=np.asarray(list(means.values()))[:,:2]
_,_,vh=np.linalg.svd(centres-centres.mean(axis=0));t=vh[0]
if t[1]>0:t=-t
normal=np.array((-t[1],t[0]));offset=float(np.mean(centres@normal))
axis={'tangent_xy':t.tolist(),'normal_xy':normal.tolist(),'foot_line_normal_offset_m':offset,
      'feet_grounded_z_m':.14,'mean_ground_points':{k:v.tolist() for k,v in means.items()},
      'maximum_cross_frame_world_spread_m':max(float(np.max(np.linalg.norm(np.asarray(v)-means[k],axis=1))) for k,v in groups.items()),
      'hypothesis':'Two street axes / corner or flared parking edge; parallel curbs are not assumed.',
      'geometry_implemented':False,
      'reason':'Complete junction requires coherent opposite curb, roadside plants and van paths. A partial curb shift could cut through native traffic or positive-Y architecture.',
      'camera_error_claimed':False,'topology_or_ground_world_acceptance':False}

files=[ROOT/'car_references/video01'/name for name in ('city_surface_r13.py','city_facade_refinement.py','location_city.py')]
for path in files:compile(path.read_text(),str(path),'exec')
report={'schema':'V01_R13_BOUNDED_CITY_STATIC_CANDIDATE_01',
 'status':'NUMERIC_SOURCE_CHECKS_ONLY_PENDING_NATIVE_CANARIES',
 'reference_sha256':motion.REFERENCE_SHA256,'native_baseline_run':49223444001,'native_baseline_commit':BASELINE,
 'checks':{k:bool(v) for k,v in checks.items()},'all_numeric_checks_pass':all(checks.values()),
 'material_map':mapping,'facade_world_layout':layout,'facade_holdout_projections':projections,
 'cream_tower_world':facade.CREAM_TOWER,'distant_grid_fixed_transform':facade.GRID_REGISTRATION,
 'complete_shadow_casters_all_city_shots':surface.CASTERS,
 'ground_foot_observations':ground,'two_axis_street_hypothesis':axis,
 'scope':{'exterior_geometry_frames':[500,533],'shared_surface_and_full_caster_frames':[393,622],
          'road_mesh_support_curbs_and_existing_traffic_changed':False,
          'camera_path_smoke_lights_changed':False,'no_reference_raster_or_AI_material':True},
 'native_canary_request':{'frames':[401,475,500,515,530],'width':720,'height':1280,'samples':32,
                         'same_source_timestamps':True,'no_static_motion_opt_out':True},
 'open':['Opposite ground-world / junction topology and moving van need a coherent separate implementation.',
         'The present wall crest and old front-row palms retain ground-registration residuals; do not mark the full environment accepted.',
         'Crown occlusion, floor rhythm, cool wall colour and road caster coverage need native evidence.',
         'Shared road and two real sidewalk palms require cabin401 and side-view475 holdouts.',
         'New mapped texture contrast is an albedo measurement, not a rendered source similarity score.'],
 'file_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
 'production_visual_pass':False,'production_motion_pass':False,'ground_world_pass':False}
(HERE/'CITY_R13_STATIC_CANDIDATE_PROOF.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'all_numeric_checks_pass':report['all_numeric_checks_pass'],'checks':report['checks'],
                  'facade_holdouts':projections,'far_axis':axis},indent=2))
if not report['all_numeric_checks_pass']:raise SystemExit(1)
