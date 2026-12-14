"""Pure mesh/clock/contact verification; no optimizer and no Blender.

Usage: python audit_city_traffic_r13.py DECODED_VAN_GLB PREPARED_YARIS_GLB
"""
from pathlib import Path
import hashlib,json,math,struct,sys
import numpy as np
from scipy.spatial import ConvexHull
import audit_city_junction_r13 as A
from car_references.video01 import city_traffic_motion_r13 as T
from car_references.video01 import city_street_junction_r13 as J
from car_references.video01 import approach_yaris_refinement as Y
from car_references.video01 import departure_trajectory_r13 as M

YARIS_PREPARED_SHA='e5b0269e52212e43c4cbd38879a8776aa9109b81e355397c3b823bd81ad7cac2'
VOBS={500:{'front_left':(437,934),'rear_left':(483,939),'rear_right':(551,938)},
      515:{'front_left':(301,948),'rear_left':(334,951),'rear_right':(392,950)},
      530:{'front_left':(219,969),'rear_left':(247,973),'rear_right':(295,973)}}
YOBS={508:{'bbox':(None,871,101,944),'contacts':{'front_left':(None,944),'front_right':(None,941)}},
      515:{'bbox':(56,882,211,983),'contacts':{'front_right':(95,982),'front_left':(201,980),'rear_right':(66,974)}},
      522:{'bbox':(157,905,358,1027),'contacts':{'front_right':(230,1024),'front_left':(347,1020),'rear_right':(170,1013)}},
      530:{'bbox':(331,944,630,1110),'contacts':{'front_right':(422,1111),'front_left':(613,1108),'rear_right':(350,1091)}},
      533:{'bbox':(427,951,790,None),'contacts':{}}}


def yaris_hull(path):
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=YARIS_PREPARED_SHA:raise RuntimeError('Changed prepared Yaris')
    n=struct.unpack_from('<I',data,12)[0];doc=json.loads(data[20:20+n]);blob=data[28+n:]
    types={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
    def access(i):
        a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];dt=np.dtype(types[a['componentType']]);size={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        p=np.ndarray((a['count'],size),dtype=dt,buffer=blob,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*size),dt.itemsize)).astype(float)
        if a.get('normalized') and dt.kind in 'iu':p=np.maximum(-1.,p/np.iinfo(dt).max)
        return p
    points=[]
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        if node.get('children') or 'matrix' in node or 'rotation' in node:raise RuntimeError('Changed prepared axis convention')
        for prim in doc['meshes'][node['mesh']]['primitives']:
            points.append(access(prim['attributes']['POSITION'])*node.get('scale',(1,1,1))+node.get('translation',(0,0,0)))
    p=(np.concatenate(points)-Y.SOURCE_ORIGIN)*np.array((-1,-1,1))*Y.NORMALIZATION_SCALE*T.YARIS_SCALE
    if max(abs(np.ptp(p,axis=0)-np.array(Y.NOMINAL_DIMENSIONS_M)*T.YARIS_SCALE))>1e-5:raise RuntimeError('Changed Yaris normalization')
    return p[ConvexHull(p).vertices]


def xy_hull(points):return points[ConvexHull(points[:,:2]).vertices,:2]


def transformed(hull,state):
    return A.vehicle_points(hull,(*state['location_m'][:2],state['yaw_radians']))


def sat_gap(a,b):
    """Positive separation, negative overlapping conservative convex hulls."""
    gaps=[]
    for polygon in (a,b):
        for p,q in zip(polygon,np.roll(polygon,-1,axis=0)):
            d=q-p;axis=np.array((-d[1],d[0]));axis/=np.linalg.norm(axis)
            pa,pb=a@axis,b@axis;gaps.append(max(pb.min()-pa.max(),pa.min()-pb.max()))
    return max(gaps)


def project_record(kind,frame,hull):
    s=T.traffic_state(kind,frame);world=transformed(hull,s);box=A.bounds(world,frame)
    projected={name:A.camera_project([(*motion['centre_world_m'][:2],0.)],frame)[0].tolist() for name,motion in s['wheels'].items()}
    obs=VOBS.get(frame,{}) if kind=='van' else YOBS.get(frame,{}).get('contacts',{})
    bb=A.VAN_OBSERVATIONS.get(frame) if kind=='van' else YOBS.get(frame,{}).get('bbox')
    residual={name:[None if value is None else projected[name][i]-value for i,value in enumerate(point)] for name,point in obs.items()}
    if kind=='van' and frame in(475,479,483):
        bb={475:(654,578,1095,799),479:(294,578,733,799),483:(-72,575,369,815)}[frame]
    if kind=='van' and frame==483:
        obs={'front_left':(16,814)}
        residual={'front_left':[projected['front_left'][0]-16,projected['front_left'][1]-814]}
    return {'frame':frame,'location_m':s['location_m'],'yaw_radians':s['yaw_radians'],
        'projected_bbox_px':box.tolist(),'observed_bbox_px':bb,
        'bbox_residual_px':[None if value is None else float(box[i]-value) for i,value in enumerate(bb)] if bb else None,
        'contacts_projected_px':projected,'contacts_observed_px':obs,'contact_residual_px':residual,
        'outside_frame':bool(box[2]<0 or box[0]>1080 or box[3]<0 or box[1]>1920),
        'S22_bbox_lower_edge_occluded_not_fit_truth':kind=='van' and frame<483,
        'tire_contact_uncertainty_px':8 if frame<530 else 12}


def main():
    vh,_=A.van_hull(Path(sys.argv[1]));yh=yaris_hull(Path(sys.argv[2]));hulls={'van':vh,'yaris':yh}
    road=J.surface_geometry()[J.ROAD_NAME];checks={};physics={};failures=[];min_vehicle_gap=1e9;gap_frame=None
    polygons=np.array([[road['vertices'][i][:2] for i in face] for face in road['faces'][:road['top_face_count']]])
    edges=np.roll(polygons,-1,axis=1)-polygons
    def supported(points):
        relative=np.asarray(points)[:,:2,None,None].transpose(0,2,3,1)-polygons[None,:,:,:]
        cross=edges[None,:,:,0]*relative[:,:,:,1]-edges[None,:,:,1]*relative[:,:,:,0]
        return np.any(np.all(cross>=-1e-8,axis=2),axis=1)
    for kind in ('van','yaris'):
        frames=np.linspace(475 if kind=='van' else 500,533,465 if kind=='van' else 265)
        speeds=[];accels=[];lateral=[];longitudinal=[];root_accels=[];steers=[];min_clear=1e9;max_rear_slip=0.;min_rolling_speed=1e9
        for f in frames:
            sec=T.physical_clock_time(kind,f);rear,v,a,root,yaw,rate=T._rigid_state_physical(kind,sec)
            speed=math.hypot(*v);speeds.append(speed);accels.append(math.hypot(*a))
            longitudinal.append(sum(x*y for x,y in zip(v,a))/speed);lateral.append((v[0]*a[1]-v[1]*a[0])/speed)
            eps=1e-4
            pp=np.asarray(T._rigid_state_physical(kind,sec+eps)[3]);pm=np.asarray(T._rigid_state_physical(kind,sec-eps)[3])
            root_accels.append(float(np.linalg.norm((pp-2*np.asarray(root)+pm)/eps**2)))
            state={'location_m':root,'yaw_radians':yaw};points=transformed(hulls[kind],state)
            min_clear=min(min_clear,min(J.road_clearance(point[:2]) for point in points))
            for point in points[~supported(points)]:
                failures.append({'kind':kind,'frame':float(f),'type':'full_height_source_hull_outside_road','point':point.tolist()})
            for name in T.VAN_WHEELS if kind=='van' else T.YARIS_WHEELS:
                wheel=T._wheel_motion_physical(kind,name,sec);steers.append(abs(wheel['steer_about_car_z_radians']))
                min_rolling_speed=min(min_rolling_speed,wheel['signed_rolling_speed_m_s'])
                if name.startswith('rear'):max_rear_slip=max(max_rear_slip,abs(wheel['rear_axle_side_slip_m_s']))
                if not J.point_on_top(wheel['centre_world_m'][:2],road):failures.append({'kind':kind,'frame':float(f),'type':'wheel_hub_outside_road'})
        physics[kind]={'speed_min_max_m_s':[min(speeds),max(speeds)],'rear_acceleration_max_m_s2':max(accels),
            'longitudinal_acceleration_min_max_m_s2':[min(longitudinal),max(longitudinal)],
            'lateral_acceleration_abs_max_m_s2':max(map(abs,lateral)),
            'root_acceleration_max_numeric_m_s2':max(root_accels),
            'front_steer_abs_max_rad':max(steers),'full_height_source_hull_min_curb_clearance_m':min_clear,
            'rear_kinematic_side_slip_abs_max_m_s':max_rear_slip,'wheel_rolling_speed_min_m_s':min_rolling_speed,
            'tire_shape_and_native_contact_still_require_render_proof':True}
        checks[kind+'_no_reverse']=min_rolling_speed>0
        checks[kind+'_rear_kinematic_lateral_slip_zero']=max_rear_slip<1e-8
        checks[kind+'_full_actual_source_hull_inside_real_road']=not any(x['kind']==kind for x in failures)
    for f in np.linspace(500,533,265):
        polygons={kind:xy_hull(transformed(hulls[kind],T.traffic_state(kind,f))) for kind in hulls}
        ego=M.vehicle_state(f)
        ego_points=A.vehicle_points(np.array(((-.96,-2.25,0),(.96,-2.25,0),(.96,2.35,0),(-.96,2.35,0))),(*ego['location'][:2],ego['yaw']))[:,:2]
        for a,b in [('van','yaris'),('van','ego'),('yaris','ego')]:
            pa=polygons[a];pb=ego_points if b=='ego' else polygons[b];gap=sat_gap(pa,pb)
            if gap<min_vehicle_gap:min_vehicle_gap=gap;gap_frame={'frame':float(f),'pair':[a,b]}
    checks['traffic_and_frozen_ego_convex_footprints_separate']=min_vehicle_gap>0
    checks['van_speed_in_7_to_10_m_s']=7<=min(physics['van']['speed_min_max_m_s'])<=max(physics['van']['speed_min_max_m_s'])<=10
    checks['shared_clock_no_gap_at_cut']=abs(T.physical_clock_time('van',500)-T.physical_clock_time('van',499)-1/24)<1e-12
    checks['all_traffic_same_clock_origin']=T.physical_clock_time('van',500)==T.physical_clock_time('yaris',500)
    checks['van_lateral_acceleration_below_4_2']=physics['van']['lateral_acceleration_abs_max_m_s2']<4.2
    phase_checks=[]
    for kind in ('van','yaris'):
        for name in T.VAN_WHEELS if kind=='van' else T.YARIS_WHEELS:
            for f in ((479,499.5,515,530) if kind=='van' else(508,515,530)):
                epsilon=.001;before=T.traffic_state(kind,f-epsilon)['wheels'][name]['travel_m'];after=T.traffic_state(kind,f+epsilon)['wheels'][name]['travel_m']
                error=abs((after-before)/(2*epsilon/24)-T.wheel_motion(kind,name,f)['signed_rolling_speed_m_s'])
                phase_checks.append(error)
    checks['phase_derivative_matches_own_hub_speed']=max(phase_checks)<1e-5
    records={kind:[project_record(kind,f,hulls[kind]) for f in ((475,479,483,500,508,515,522,530,533) if kind=='van' else(500,508,515,522,530,533))] for kind in hulls}
    report={'schema':'V01_CITY_R13_COMMON_CLOCK_PROOF_02','status':'INACTIVE_S22_CONTENT_MISMATCH_REQUIRES_JOINT_RECONCILIATION',
        'checks':checks,'all_physical_geometry_checks_pass':all(checks.values()),'physics':physics,
        'traffic_source_hull_road_failures':failures[:100],'traffic_source_hull_road_failure_count':len(failures),
        'minimum_vehicle_convex_separation_m':min_vehicle_gap,'minimum_gap_frame':gap_frame,
        'wheel_phase_derivative_max_error_m_s':max(phase_checks),'projections_and_explicit_source_residuals':records,
        'clock':{'origin_frame':475,'source_fps':24,'hidden_elapsed_seconds':0,'pose_reset_at_499_500':False,'hero_path_changed':False},
        'van_path':{'speed_m_s':T.VAN_SPEED_M_S,'route':T._van_route_geometry(),'turn_length_m':T.VAN_TURN_LENGTH,
                    'heading_policy':'Fixed physical arc length; cubic smooth heading; continuous position/velocity/acceleration.',
                    'S23_single_position_anchor':'Approximate contact centroid at500 only; not an inferred velocity measurement.'},
        'unchanged_asset_scale':{'van':T.VAN_SCALE,'yaris':T.YARIS_SCALE},
        'source_files_sha256':{str(p.relative_to(A.ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(T.__file__),Path(J.__file__),Path(__file__))},
        'independent_S22_measurements_file':'VAN_S22_INDEPENDENT_READONLY_POINTS.json',
        'limitations':['S22 van exits the frame too early under the frozen camera; the 8.5m/s candidate deliberately does not mimic old20.47m/s keys.',
            'Visible S22 window displacement and source483 contact remain incompatible with the S23 metric position at moderate speed; camera/geometry/timing need joint review.',
            'S23 realistic-size van roof/width and Yaris roof/width retain large pixel residuals. Native canaries must not be called visual acceptance.',
            'Yaris acceleration is5.85m/s2 and the source-derived uniform size is4.70m, not Toyota nominal3.995m. Both remain open.',
            'Van existing anisotropic scale gives elliptical tires; the stated tangent rolling convention is not a recovered exact circular no-slip tire.',
            'Pure source-hull checks do not replace actual native Blender tire BVH, mesh/readback, save/reopen or source/material guards.'],
        'native_canary_plan':[475,500,515,530,401,606],'visual_pass':False,'motion_pass':False}
    out=Path(__file__).with_name('CITY_TRAFFIC_R13_COMMON_CLOCK_PROOF.json');out.write_text(json.dumps(report,indent=2,sort_keys=True,default=lambda value:value.item())+'\n')
    print(json.dumps({'output':str(out),'checks':checks,'physics':physics,'minimum_vehicle_gap_m':min_vehicle_gap,'minimum_gap_frame':gap_frame,
                      'max_phase_derivative_error':max(phase_checks),'van_bboxes':[{k:r[k] for k in ('frame','projected_bbox_px','bbox_residual_px','outside_frame')} for r in records['van']]},indent=2,default=lambda value:value.item()))
    if not all(checks.values()):raise SystemExit(2)


if __name__=='__main__':main()
