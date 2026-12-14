"""Read-only metric diagnosis of current camera/old van versus source cues.

No optimizer. No image/render creation. No source state modification.
Usage: python audit_city_metric_incompatibility_r13.py DECODED_VAN_GLB
"""
from pathlib import Path
import ast,hashlib,json,math,sys
import numpy as np
import audit_city_junction_r13 as A
from car_references.video01 import departure_trajectory_r13 as M
from car_references.video01 import city_traffic_motion_r13 as T


def old_track():
    source=A.ROOT/'car_references/video01/location_city.py';tree=ast.parse(source.read_text())
    keys=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='VAN_Y_KEYS' for t in n.targets)))
    f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='sample_street_motion')
    ns={};exec(compile(ast.Module(body=[f],type_ignores=[]),str(source),'exec'),ns)
    return keys,ns['sample_street_motion']


def main():
    hull,_=A.van_hull(Path(sys.argv[1]));keys,sample=old_track();old=[];ratios=[]
    source_boxes={475:(654,578,1095,799),479:(294,578,733,799),483:(-72,575,369,815),500:(414,830,574,940),515:(285,863,411,952),530:(204,894,309,974)}
    for frame in source_boxes:
        position=(-8.3,sample(keys,frame)[0],0.);camera=M.launch_camera_pose(frame) if frame<500 else M.camera_pose(frame)
        box=A.bounds(A.vehicle_points(hull,(*position[:2],0.)),frame)
        old.append({'frame':frame,'old_current_van_root_m':position,'old_current_van_yaw_rad':0.,
                    'current_camera':camera,'source_bbox_px':source_boxes[frame],
                    'source_S22_bottom_occluded_or_cropped':frame<483,
                    'projected_old_current_asset_bbox_px':box.tolist(),
                    'projection_is_unoccluded_numeric_mesh_not_render_pixel_segmentation':True})
    for frame in (500,515,530):
        s=T.van_state(frame);newbox=A.bounds(A.vehicle_points(hull,(*s['location_m'][:2],s['yaw_radians'])),frame)
        oldbox=np.array(next(r['projected_old_current_asset_bbox_px'] for r in old if r['frame']==frame))
        source=np.array(source_boxes[frame]);sourcew=source[2]-source[0];sourceh=source[3]-source[1]
        variants={}
        for name,box in [('current_old_Y_path',oldbox),('inactive_S23_contact_anchor_path',newbox)]:
            w=box[2]-box[0];h=box[3]-box[1];rw=w/sourcew;rh=h/sourceh
            variants[name]={'bbox_px':box.tolist(),'roof_to_lowest_tire_px':float(h),'width_px':float(w),
                'native_over_source_height_ratio':float(rh),'native_over_source_width_ratio':float(rw),
                'width_ratio_divided_by_height_ratio':float(rw/rh),
                'height_width_scale_ratios_agree_within_10_percent':bool(abs(rw/rh-1)<.10),
                'native_lowest_tire_y_minus_source_px':float(box[3]-source[3]),
                'first_order_height_scale_if_ground_ray_fixed':{
                    'camera_z_now_m':M.camera_pose(frame)['location'][2],
                    'required_effective_camera_height_m':M.camera_pose(frame)['location'][2]*float(rh),
                    'equivalent_distant_ground_z_m':M.camera_pose(frame)['location'][2]*(1-float(rh)),
                    'requires_matched_ground_ray_before_interpretation':True,
                    'not_a_fitted_solution_or_evidence_of_actual_slope':True}}
        ratios.append({'frame':frame,'source_bbox_px':source.tolist(),'source_roof_to_lowest_tire_px':int(sourceh),
            'source_width_px':int(sourcew),'source_bbox_manual_uncertainty_px':8,'variants':variants})
    pose475=np.array((-8.3,sample(keys,475)[0]));pose483=np.array((-8.3,sample(keys,483)[0]));pose500=np.array((-8.3,sample(keys,500)[0]))
    contact500=np.array(T.van_state(500)['location_m'][:2]);v0=math.dist(pose475,pose483)/(8/24);v1=7.934588390658562
    dt=25/24;distance=math.dist(pose475,contact500);excess=distance-(v0+v1)*dt/2
    acceleration=(4*excess+math.sqrt(16*excess**2+4*dt*dt*(v1-v0)**2))/(2*dt*dt)
    peak=(v0+v1+acceleration*dt)/2
    contact_fit={'normal_coordinate_m':-14.85153296778387,'root_T_station500_m':20.599039693349724,'speed500_m_s':v1,'constant_acceleration_m_s2':-1.4811391470133342}
    report={'schema':'CITY_R13_CAMERA_DEPTH_TRAFFIC_INCOMPATIBILITY_READONLY_01',
      'status':'EVIDENCE_FOR_JOINT_CAMERA_STAGING_REVIEW_NOT_AN_ACTIVE_FIX',
      'active_source_unchanged':True,'current_old_van_and_camera':old,'height_width_scale_diagnosis':ratios,
      'timing_incompatibility':{
        'source_clock_seconds_475_to500':dt,'old_current_pose_displacement475_to500_m':math.dist(pose475,pose500),
        'old_current_mean_speed475_to500_m_s':math.dist(pose475,pose500)/dt,
        'old_current_S22_475_to483_model_inferred_speed_m_s':v0,
        'old475_to_S23_contact500_minimum_displacement_m':distance,
        'old475_to_S23_contact500_minimum_mean_speed_m_s':distance/dt,
        'old483_to_S23_contact500_minimum_displacement_m':math.dist(pose483,contact500),
        'S23_contact_centroid_low_order_fit':contact_fit,
        'S23_contact_fit_mean_speed500_to515_m_s':v1+.5*contact_fit['constant_acceleration_m_s2']*(15/24),
        'S23_contact_fit_mean_speed515_to530_m_s':v1+contact_fit['constant_acceleration_m_s2']*(22.5/24),
        'conditional_1D_acceleration_lower_bound_m_s2':acceleration,
        'conditional_bang_bang_peak_speed_m_s':peak,
        'bound_assumptions':'Keep old475 position and old S22 endpoint speed, S23 contact500 position and7.9346m/s endpoint, common24fps clock; straight travel is the optimistic lower bound. Neither old world pose nor fitted speed is an independent source observation.',
        'constant20m_s_distance_in475_to500_interval_m':20*dt,
        'no_hidden_clock_or_teleport_implemented':True},
      'conclusions':[
        'At500 the current old-Y-path van height ratio1.409 and width ratio1.337 agree within5.1percent: a near-uniform metric depth/relative-height error is plausible there. This does not establish a scale solution across the shot.',
        'The proposed branch-tangent yaw makes width ratios1.74–1.87 while height ratios1.41–1.52. Its width excess is21–25percent beyond height scaling, so the new travel/view direction or source-model shape adds a separate problem.',
        'Negative equivalent ground heights are algebraic depth diagnostics, not evidence that the source road slopes. A coherent real slope requires independent feet/curb/building observations.',
        'Source S22 contacts at475/479 are occluded. The repeated window corner is measured, but its world speed depends on the camera/depth calibration.',
        'Before a new traffic optimizer, jointly check camera metric scale/depth, source-model body/yaw, ground topology and cut staging against the same visible content.',
        'The8.5m/s trial misses all observed S22 van presence and remains inactive; old production traffic/source is preserved.'],
      'required_source_holdouts':[475,479,483,500,515,530],
      'source_sha256':{'van_decoded':A.VAN_DECODED_SHA,'reference':M.REFERENCE_SHA256 if hasattr(M,'REFERENCE_SHA256') else A.J.REFERENCE_SHA256,
                       'camera_module':hashlib.sha256(Path(M.__file__).read_bytes()).hexdigest(),
                       'current_location_module':hashlib.sha256((A.ROOT/'car_references/video01/location_city.py').read_bytes()).hexdigest()},
      'visual_pass':False,'motion_pass':False}
    output=Path(__file__).with_name('CITY_R13_METRIC_INCOMPATIBILITY.json');output.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'output':str(output),'timing':report['timing_incompatibility'],'scale_diagnosis':ratios},indent=2))

if __name__=='__main__':main()
