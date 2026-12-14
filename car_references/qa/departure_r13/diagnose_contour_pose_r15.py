"""One changed-method, bounded scene candidate; pure geometry, no Blender.

The one solve uses a C2 hero path/yaw, visible outer-trim curves and actual
contact regions, one camera, finite static depths, and constant-speed traffic.
Old vertex datasets/solves and all production modules remain unchanged.
"""
from pathlib import Path
import hashlib,json,math,sys,time
from functools import lru_cache
import numpy as np
from scipy.interpolate import BSpline
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull
import diagnose_joint_camera_metric_r13 as D
import diagnose_widebody_camera_metric_r14 as R14
import audit_city_traffic_r13 as AT
from car_references.video01 import widebody_rear_derivative_r13 as WB
from car_references.video01 import approach_yaris_refinement as Y

HERE=Path(__file__).parent
DATA_PATH=HERE/'VISIBLE_CONTOUR_CONTACT_DATASET_R15.json'
DATA_SHA='0c933ad039616c4c60eb58b20617ceb0217778639a68f26c06a91c3126228c7c'
DATA=json.loads(DATA_PATH.read_text())
OUT=HERE/'CONTOUR_POSE_SCENE_SINGLE_SOLVE_R15.json'
LOCK=HERE/'CONTOUR_POSE_SINGLE_SOLVE_R15.lock.json'
KNOTS=np.array((0.,0.,0.,0.,.2,.4,.6,.8,1.,1.,1.,1.))
DURATION=33/24
ORIGIN=np.array(D.M.vehicle_state(500)['location'])
VAN_BASE=32;YARIS_BASE=36;DEPTH_BASE=40
SAMPLE_FRAMES=np.linspace(500,533,35)
COLLISION_FRAMES=np.linspace(500,533,18)
CURVE_FRAMES=tuple(sorted(map(int,DATA['window_curves'])))
YARIS_SCALE=Y.UNIFORM_SCALE
FIT_COUNTS_PER_CURVE=8.
NAMES=('x515','y515','height','pitch_offset','lens','pan500_533',
       'tilt500_533','dx500_533','dy500_533','heading_offset')

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def wrap(a):return (a+math.pi)%(2*math.pi)-math.pi

def setup(e46,van,yaris):
    global WINDOW,PAINT_FRONT,ROOF,TIRE,MIRROR,EH,VH,YH,PARTS
    if sha(DATA_PATH)!=DATA_SHA:raise RuntimeError('Changed pre-solve source dataset')
    for rel,digest in DATA['protected_prior_datasets'].items():
        if sha(D.A.ROOT/rel)!=digest:raise RuntimeError('Frozen earlier dataset/result changed: '+rel)
    R14.setup(e46,van)
    PARTS,_=D.native_ego(e46)
    window=next(p['vertices']for p in PARTS if p['material']=='Window_Border')
    WINDOW=window[DATA['native_outer_trim_boundary']['closed_outer_vertex_ids']]
    paint=next(p['vertices']for p in PARTS if p['material']=='Car_Paint_-_All_Colors')
    PAINT_FRONT=paint[paint[:,1]<-1.8]
    ROOF,TIRE,MIRROR=D.ROOF,D.TIRE,D.MIRROR
    allparts=[]
    for part in PARTS:
        a=part['vertices'].copy()
        if part['wheel'] and part['wheel'].startswith('rear'):
            a[:,0]+=.12 if part['wheel'].endswith('left') else -.12
        allparts.append(a)
    # Full-height licensed source and exact inactive derivative vertices
    # supply conservative physical footprints. No screen bbox is used.
    for flare in WB.derive_flare_geometry(e46).values():
        allparts.append(np.array(flare['vertices']))
        allparts.extend(np.array(b['vertices'])for b in flare['bolts'])
    a=np.concatenate(allparts)
    EH=a[ConvexHull(a[:,:2]).vertices]
    VH=D.VAN
    YH=AT.yaris_hull(yaris)
    if abs(AT.T.YARIS_SCALE-YARIS_SCALE)>1e-12:raise RuntimeError('Yaris scale changed')

def controls(q):
    xy=np.r_[ORIGIN[None,:2],q[10:24].reshape(7,2)]
    return xy,q[24:32]

@lru_cache(maxsize=8)
def _curves(values):
    a=np.array(values);xy=np.r_[ORIGIN[None,:2],a[:14].reshape(7,2)];yaw=a[14:]
    c=BSpline(KNOTS,xy,3);r=BSpline(KNOTS,yaw,3)
    return c,c.derivative(1),c.derivative(2),c.derivative(3),r,r.derivative(1),r.derivative(2)

def motion(q,frames):
    frames=np.atleast_1d(frames);u=(frames-500)/33
    c,d1,d2,d3,r,r1,r2=_curves(tuple(q[10:32]))
    return {'location':np.c_[c(u),np.zeros(len(u))],
        'velocity':np.c_[d1(u)/DURATION,np.zeros(len(u))],
        'acceleration':np.c_[d2(u)/DURATION**2,np.zeros(len(u))],
        'jerk':np.c_[d3(u)/DURATION**3,np.zeros(len(u))],
        'yaw':r(u),'yaw_rate':r1(u)/DURATION,
        'yaw_acceleration':r2(u)/DURATION**2}

def ego(q,frame):
    s=motion(q,[frame]);return s['location'][0],s['yaw'][0]

def wheel(q,frame,name):
    s=motion(q,[frame]);pos,yaw,vel,rate=s['location'][0],s['yaw'][0],s['velocity'][0],s['yaw_rate'][0]
    p=np.array(WB.candidate_pivots()[name]);hub=D.rotate(p,yaw)+pos
    hv=vel+D.rotate((-p[1]*rate,p[0]*rate,0.),yaw)
    local=D.rotate(hv,-yaw)
    steer=float(np.clip(math.atan2(local[0],-local[1]),-.6,.6)) if name.startswith('front') else 0.
    roll=np.array((math.sin(yaw+steer),-math.cos(yaw+steer),0.))
    across=np.array((math.cos(yaw+steer),math.sin(yaw+steer),0.))
    return {'hub':hub,'velocity':hv,'steer':steer,'longitudinal':float(hv@roll),
        'lateral':float(hv@across),'cap':hub+D.rotate(((1 if name.endswith('left')else-1)*.1025,0.,0.),yaw+steer),
        'ground':np.r_[hub[:2],0.]}

def traffic(q,kind,frame):
    i=VAN_BASE if kind=='van'else YARIS_BASE
    x,y,speed,heading=q[i:i+4];velocity=np.array((speed*math.sin(heading),-speed*math.cos(heading),0.))
    return np.array((x,y,0.))+velocity*((frame-515)/24),heading,velocity

def background(q):
    old=np.zeros(44);old[:10]=q[:10];old[D.DEPTH_BASE:]=q[DEPTH_BASE:]
    return R14.static_pixels(old)

def closest_polyline(samples,poly):
    a,b=poly[:-1],poly[1:];delta=b-a;den=np.maximum((delta*delta).sum(1),1e-12)
    t=np.clip(((samples[:,None,:]-a)*delta).sum(2)/den,0,1)
    close=a+t[:,:,None]*delta;dist=np.linalg.norm(samples[:,None,:]-close,axis=2)
    idx=dist.argmin(1);return dist[np.arange(len(samples)),idx],close[np.arange(len(samples)),idx],idx

def curve_rows(q):
    rows=[]
    for f in CURVE_FRAMES:
        src=DATA['window_curves'][str(f)];use=[p for p in src['points']if p['usable_for_tight_fit']]
        samples=np.array([p['pixel']for p in use]);bounds=np.array([p['manual_bound_px']for p in use])
        pos,yaw=ego(q,f);pix=D.project(q,D.rotate(WINDOW,yaw)+pos,f)
        errors,closest,segments=closest_polyline(samples,pix)
        rows.append({'frame':f,'source_points':samples.tolist(),'bounds_px':bounds.tolist(),
            'error_distance_px':errors.tolist(),'nearest_native_points_px':closest.tolist(),
            'native_outer_curve_px':pix.tolist(),'native_segment_ids':segments.tolist(),
            'normalization_weight':math.sqrt(FIT_COUNTS_PER_CURVE/len(samples)),
            'source_point_count':len(samples),'within_manual_bound_count':int((errors<=bounds).sum()),
            'RMS_distance_px':float(np.sqrt(np.mean(errors**2))),'max_distance_px':float(errors.max())})
    return rows

def rect_error(p,rect):
    lo,hi=np.asarray(rect[:2]),np.asarray(rect[2:]);return np.minimum(p-lo,0)+np.maximum(p-hi,0)

def observations(q):
    rows=[]
    def point(kind,f,name,p,obs,bounds,fit=True,role=''):
        p=np.asarray(p);o=np.array(obs);b=np.array(bounds if hasattr(bounds,'__len__')else[bounds]*len(o))
        rows.append({'kind':kind,'frame':f,'name':name,'predicted':p.tolist(),'observed':o.tolist(),
            'error':(p-o).tolist(),'bounds_px':b.tolist(),'fitted':fit,'residual_mode':'point','role':role})
    def region(kind,f,name,p,rect,scale,role=''):
        p=np.asarray(p);e=rect_error(p,rect)
        rows.append({'kind':kind,'frame':f,'name':name,'predicted':p.tolist(),'observed_region_px':list(rect),
            'error_outside_region_px':e.tolist(),'bounds_px':[scale,scale],'fitted':True,'residual_mode':'region','role':role})
    for sf,r in DATA['front_ground_regions'].items():
        f=int(sf);p=D.project(q,[wheel(q,f,'front_right')['ground']],f)[0]
        region('ego',f,'front_right_ground_region',p,r['rectangle_px'],r['boundary_uncertainty_px'],r.get('region_kind','Visible tread includes actual contact, not an exact axle centre'))
    for sf,r in DATA['moderate_rear_caps'].items():
        f=int(sf);name='rear_right'if f<522 else'rear_left';p=D.project(q,[wheel(q,f,name)['cap']],f)[0]
        point('ego',f,name+'_cap',p,r['pixel'],r['bounds_px'],role='Visible moderate-precision rim/cap centre')
    for sf,r in DATA['inferred_rear_rim_regions'].items():
        f=int(sf);p=D.project(q,[wheel(q,f,'rear_right')['cap']],f)[0];o=np.array(r['pixel']);b=np.array(r['bounds_px'])
        region('ego',f,'rear_right_inferred_rim',p,np.r_[o-b,o+b],np.mean(b),'Inferred ellipse/rim region; no exact cap claim')
    for sf,r in DATA['late_front_cap_regions'].items():
        f=int(sf);p=D.project(q,[wheel(q,f,'front_left')['cap']],f)[0];o=np.array(r['pixel']);b=np.array(r['bounds_px'])
        region('ego',f,'front_left_cap_region',p,np.r_[o-b,o+b],float(np.mean(b)),'Original front-rim observation reused as a bounded region; front track remains fixed')
    pos,yaw=ego(q,500)
    p=D.project(q,[D.rotate(MIRROR,yaw)+pos],500)[0];point('ego',500,'mirror',p,[492,1239],12)
    roof=float(D.project(q,D.rotate(ROOF,yaw)+pos,500)[:,1].min());point('ego',500,'roof_calibration',[roof],[1120],6)
    for sf,(y,b)in DATA['held_out_checks']['painted_roof_y'].items():
        f=int(sf);pos,yaw=ego(q,f);p=float(D.project(q,D.rotate(ROOF,yaw)+pos,f)[:,1].min())
        point('holdout',f,'roof_y',[p],[y],b,False,'Painted roof envelope; actor excluded, not in objective')
    for sf,r in DATA['held_out_checks']['painted_front_max_x'].items():
        f=int(sf);pos,yaw=ego(q,f);p=D.project(q,D.rotate(PAINT_FRONT,yaw)+pos,f)
        point('holdout',f,'painted_front_max_x',[float(p[:,0].max())],[r['x']],r['bound_px'],False,'Original painted front section Y<-1.8m; no tire, rod or mirror')
    for kind,frames,hull in(('van',(500,515,530),VH),('yaris',(508,515,522,530,533),YH)):
        for f in frames:
            pos,yaw,_=traffic(q,kind,f);world=D.rotate(hull,yaw)+pos;pix=D.project(q,world,f);box=np.r_[pix.min(0),pix.max(0)]
            observed=D.A.VAN_OBSERVATIONS[f]if kind=='van'else AT.YOBS[f]['bbox']
            ids=[i for i,v in enumerate(observed)if v is not None]
            point(kind,f,'bbox',box[ids],[observed[i]for i in ids],10 if kind=='van'else 12,role='Fixed licensed source shape and scale; no per-frame scaling')
            contacts=D.VOBS[f]if kind=='van'else AT.YOBS[f]['contacts']
            for name,obs in contacts.items():
                pivot=D.CONTACTS[name]if kind=='van'else np.array(Y.WHEELS[name]['centre'])*YARIS_SCALE
                pivot=np.array((*pivot[:2],0.));p=D.project(q,[D.rotate(pivot,yaw)+pos],f)[0]
                bound=8 if f<=522 else 12;ids=[i for i,v in enumerate(obs)if v is not None]
                if len(ids)==2:
                    o=np.array(obs);region(kind,f,name+'_ground',p,np.r_[o-bound,o+bound],bound,'Original visible tire-contact region, not precise speed evidence')
                else:point(kind,f,name+'_ground_y',[p[1]],[obs[1]],bound,role='Only visible contact height; offscreen X excluded')
    feet=D.foot_points(q)
    for f in(500,530):
        for name,target in D.FEET[f].items():point('feet',f,name,D.project(q,[feet[name]],f)[0],target,5)
    return rows

def tire_errors(q):
    pos,yaw=ego(q,500);pix=D.project(q,D.rotate(TIRE,yaw)+pos,500);hull=pix[ConvexHull(pix).vertices];hull=np.r_[hull,hull[:1]]
    errors,_,_=closest_polyline(R14.TIRE_SOURCE,hull);return errors,float(pix[:,1].min())

def _sat_gap(a,b):
    e=np.concatenate((np.roll(a,-1,axis=0)-a,np.roll(b,-1,axis=0)-b))
    axes=np.c_[-e[:,1],e[:,0]];axes/=np.linalg.norm(axes,axis=1)[:,None]
    pa,pb=a@axes.T,b@axes.T
    return float(np.maximum(pb.min(0)-pa.max(0),pa.min(0)-pb.max(0)).max())

def footprints(q,frames):
    rows=[]
    for f in frames:
        pos,yaw=ego(q,float(f));e=D.rotate(EH,yaw)+pos
        polygons={'ego':AT.xy_hull(e)}
        for kind,hull in(('van',VH),('yaris',YH)):
            pos,yaw,_=traffic(q,kind,float(f));polygons[kind]=AT.xy_hull(D.rotate(hull,yaw)+pos)
        gaps={a+'_'+b:_sat_gap(polygons[a],polygons[b])for a,b in(('ego','yaris'),('ego','van'),('van','yaris'))}
        rows.append({'frame':float(f),'sat_axis_gaps_m':gaps,'footprints_xy_m':{k:v.tolist()for k,v in polygons.items()}})
    return rows

def residual(q,priors=True):
    out=[]
    for r in curve_rows(q):out.extend(np.array(r['error_distance_px'])/r['bounds_px']*r['normalization_weight'])
    for r in observations(q):
        if r['fitted']:
            e=r.get('error',r.get('error_outside_region_px'));out.extend(np.array(e)/r['bounds_px'])
    tire,top=tire_errors(q);out.extend(tire/4);out.append(max(0.,top-1542)/7.)
    horizon=960+1920*q[4]/36*math.tan(D.BASE_PITCH+q[3]);out.append((horizon-842)/30)
    pix,points,depths,ratio=background(q);out.extend(((pix[R14.STATIC_INDICES]-D.STATIC_TARGET[R14.STATIC_INDICES])/1.5).ravel())
    if priors:
        out.extend(q[7:9]);out.append(max(0.,np.linalg.norm(q[7:9])-4)/.25)
        out.extend((q[DEPTH_BASE:]-np.log(R14.DEPTH_CENTRES_M))/.65)
        for z,lo,hi,scale in((points[0,2],3.8,12.,.8),(points[1,2],2.,5.,.5),(points[2,2],3.5,18.,1.5)):
            out.append(max(0.,lo-z,z-hi)/scale)
        m=motion(q,SAMPLE_FRAMES);v=m['velocity'][:,:2];a=m['acceleration'][:,:2];speed=np.linalg.norm(v,axis=1);acc=np.linalg.norm(a,axis=1)
        # These are declared cinematic-physics regularizers, not observed
        # tolerances or an ordinary-road pass. Report actual extrema.
        weight=math.sqrt(8/len(SAMPLE_FRAMES))
        out.extend(np.maximum(acc-18,0)/8*weight)
        out.extend(np.maximum(speed-35,0)/5*weight)
        out.extend(np.maximum(np.abs(m['yaw_rate'])-3,0)/1*weight)
        out.extend(np.maximum(np.abs(m['yaw_acceleration'])-15,0)/8*weight)
        out.extend(np.linalg.norm(m['jerk'],axis=1)/240*weight)
        out.append((speed[0]-7.5)/3.)
        forward=np.c_[np.sin(m['yaw']),-np.cos(m['yaw'])]
        out.extend(np.minimum((v*forward).sum(1),0)/2*weight)
        # Traffic is rigidly aligned with its constant world velocity.
        # Planted feet supply only a broad shared-road direction prior.
        feet=D.foot_points(q);along=feet['far']-feet['near'];axis=math.atan2(along[0],-along[1])
        out.append(wrap(q[VAN_BASE+3]-axis)/math.radians(15))
        out.append(wrap(q[YARIS_BASE+3]-axis-math.pi)/math.radians(15))
        # Separation is checked on actual ground footprints, never a screen
        # bounding-box overlap. No artificial lateral displacement is added.
        for r in footprints(q,COLLISION_FRAMES):
            out.extend(min(0.,v)/.25*math.sqrt(4/len(COLLISION_FRAMES))for v in r['sat_axis_gaps_m'].values())
    return np.array(out)

def initial_bounds():
    old=np.array(json.loads((HERE/'WIDEBODY_CAMERA_METRIC_SINGLE_SOLVE.json').read_text())['params'])
    frames=np.array((500,*D.EGO_FRAMES,533.));positions=[];angles=[]
    for f in frames[:-1]:
        p,yaw=D.ego(old,int(f));positions.append(p[:2]);angles.append(yaw)
    # Initial end-point uses only the existing eligible F533 cap witness;
    # this is algebraic backprojection, not a second nonlinear optimizer.
    f=533;loc,b,l=D.camera(old,[f]);p=np.array((347.,987.));z=WB.candidate_pivots()['front_left'][2]
    ray=np.array(((p[0]-540)/(1920*l/36),(960-p[1])/(1920*l/36),1.))@b[0]
    hub=loc[0]+ray*((z-loc[0,2])/ray[2]);yaw=.65
    cap=np.array(WB.candidate_pivots()['front_left'])+np.array((.1025,0.,0.));root=hub-D.rotate(cap,yaw)
    positions.append(root[:2]);angles.append(yaw)
    B=BSpline(KNOTS,np.eye(8),3)((frames-500)/33)
    rhs=np.array(positions)-B[:,0,None]*ORIGIN[:2]
    xy=np.linalg.lstsq(B[:,1:],rhs,rcond=None)[0];yc=np.linalg.lstsq(B,np.array(angles),rcond=None)[0]
    q=np.r_[old[:10],xy.ravel(),yc,(-4.54,-39.56,12.8,.2),(-1.80785,-28.53335,20.0,3.25),np.log(R14.DEPTH_CENTRES_M)]
    lo=np.array([.5,.5,1.4,-.10,24.,.01,.005,-4.,-4.,-.30]+[-30.,-90.]*7+[-1.6]*8+[-25.,-120.,3.,-.30]+[-25.,-100.,3.,2.60]+list(np.log([x[0]for x in R14.DEPTH_BOUNDS_M])))
    hi=np.array([5.5,12.,3.8,.06,65.,.16,.13,4.,4.,.30]+[10.,2.]*7+[1.6]*8+[15.,-10.,30.,.70]+[15.,-8.,35.,3.85]+list(np.log([x[1]for x in R14.DEPTH_BOUNDS_M])))
    lo[24],hi[24]=-.25,.25
    q=np.maximum(lo+1e-5,np.minimum(hi-1e-5,q))
    return q,lo,hi

def report(q,result,start,initial):
    rows=observations(q);curves=curve_rows(q);pix,points,depths,ratio=background(q);tires,top=tire_errors(q)
    frames=np.linspace(500,533,529);m=motion(q,frames);v=m['velocity'];a=m['acceleration'];speed=np.linalg.norm(v,axis=1)
    forward=np.c_[np.sin(m['yaw']),-np.cos(m['yaw']),np.zeros(len(frames))]
    longitudinal=(a*forward).sum(1);lateral=(a*np.c_[np.cos(m['yaw']),np.sin(m['yaw']),np.zeros(len(frames))]).sum(1)
    fp=footprints(q,np.linspace(500,533,133));minrow=min(fp,key=lambda r:min(r['sat_axis_gaps_m'].values()))
    cameras={};states={};traffic_states={}
    for f in range(500,534):
        loc,b,l=D.camera(q,[f]);s=motion(q,[f]);states[str(f)]={k:(v[0].tolist()if isinstance(v[0],np.ndarray)else float(v[0]))for k,v in s.items()}
        cameras[str(f)]={'location_m':loc[0].tolist(),'target_m':(loc[0]+10*b[0,2]).tolist(),'lens_mm':float(l),'roll_rad':0.,'shift_y':0.}
        traffic_states[str(f)]={}
        for kind in('van','yaris'):
            pos,yaw,vel=traffic(q,kind,f);traffic_states[str(f)][kind]={'location_m':pos.tolist(),'yaw_rad':float(yaw),'velocity_world_m_per_s':vel.tolist(),'speed_m_per_s':float(np.linalg.norm(vel))}
    c2=[]
    for u in(.2,.4,.6,.8):
        eps=1e-8;s=motion(q,[500+33*(u-eps),500+33*(u+eps)])
        c2.append({'frame':500+33*u,'two_sided_epsilon_frames':33*eps,'position_difference_m':float(np.linalg.norm(np.diff(s['location'],axis=0))),
            'velocity_difference_m_s':float(np.linalg.norm(np.diff(s['velocity'],axis=0))),
            'acceleration_difference_m_s2':float(np.linalg.norm(np.diff(s['acceleration'],axis=0))),
            'yaw_difference_rad':float(abs(np.diff(s['yaw'])[0])),'yaw_rate_difference':float(abs(np.diff(s['yaw_rate'])[0])),
            'yaw_acceleration_difference':float(abs(np.diff(s['yaw_acceleration'])[0]))})
    group={}
    for kind in('ego','van','yaris','feet','holdout'):
        rs=[r for r in rows if r['kind']==kind];errors=[e/b for r in rs for e,b in zip(r.get('error',r.get('error_outside_region_px')),r['bounds_px'])]
        group[kind]={'scalar_count':len(errors),'normalized_RMS':float(np.sqrt(np.mean(np.square(errors)))),'max_abs_normalized':float(max(map(abs,errors))),
            'within_point_bound_or_region_slack_count':sum(abs(e)<=1 for e in errors),'not_a_similarity_score':True}
    active=np.flatnonzero((q-initial[1])<1e-4).tolist()+np.flatnonzero((initial[2]-q)<1e-4).tolist()
    return {'schema':'V01_R15_CHANGED_CONTOUR_COMMON_CLOCK_SCENE_DIAGNOSTIC_01','status':'INACTIVE_NATIVE_DIAGNOSTIC_CANDIDATE_NOT_VISUAL_OR_MOTION_PASS',
        'one_authorized_nonlinear_solve':True,'solver_success':bool(result.success),'solver_message':result.message,'function_evaluations':result.nfev,'elapsed_seconds':time.monotonic()-start,
        'params':q.tolist(),'initial_params':initial[0].tolist(),'camera_parameter_names':NAMES,'camera_parameters':q[:10].tolist(),
        'spline_degree':3,'knots_normalized':KNOTS.tolist(),'hero_xy_control_points_m':controls(q)[0].tolist(),'hero_yaw_control_points_rad':controls(q)[1].tolist(),
        'camera_records':cameras,'ego_all_frame_states':states,'traffic_all_frame_states':traffic_states,
        'traffic_parameters':{'van':q[VAN_BASE:VAN_BASE+4].tolist(),'yaris':q[YARIS_BASE:YARIS_BASE+4].tolist()},
        'traffic_parameter_names':['x_at515_m','y_at515_m','constant_speed_m_s','heading_rad'],
        'traffic_fixed_scale':{'van':list(AT.T.VAN_SCALE),'yaris':YARIS_SCALE},'traffic_actual_dimensions_m':{'yaris':[float(x*YARIS_SCALE)for x in Y.NOMINAL_DIMENSIONS_M]},
        'curves':curves,'observations':rows,'measurement_groups':group,'tire_errors_px':tires.tolist(),'tire_top_y_px':top,
        'static_track_rms_all34frames_px':float(np.sqrt(np.mean((pix-D.STATIC_TARGET)**2))),
        'static_world_points_inferred_m':points.tolist(),'static_depths_inferred_m':depths.tolist(),'teal_shared_plane_depth_ratio':ratio,
        'fixed_ground_points_m':{k:v.tolist()for k,v in D.foot_points(q).items()},
        'c2_boundary_checks':c2,'kinematics':{'speed_range_m_s':[float(speed.min()),float(speed.max())],
            'acceleration_max_m_s2':float(np.linalg.norm(a,axis=1).max()),'body_longitudinal_acceleration_abs_max_m_s2':float(abs(longitudinal).max()),
            'body_lateral_acceleration_abs_max_m_s2':float(abs(lateral).max()),'yaw_rate_abs_max_rad_s':float(abs(m['yaw_rate']).max()),
            'yaw_acceleration_abs_max_rad_s2':float(abs(m['yaw_acceleration']).max()),'forward_velocity_min_m_s':float((v*forward).sum(1).min()),
            'initial_and_final_world_velocity_m_s':[v[0].tolist(),v[-1].tolist()]},
        'footprint_checks':{'scope_frames':[500,533],'sample_count':len(fp),'subframe_stride':.25,'minimum_sat_axis_gap_m':min(min(r['sat_axis_gaps_m'].values())for r in fp),
            'minimum_record':minrow,'all_positive_separation':all(min(r['sat_axis_gaps_m'].values())>0 for r in fp),
            'frames':fp,'screen_bbox_overlap_used_as_collision':False,'ego_footprint_includes_exact_derivative_flare_and_bolt_vertices':True,
            'full_height_convex_footprint_overlap_is_conservative_not_triangle_collision_proof':True},
        'active_bound_indices':active,'dataset_sha256':DATA_SHA,'pivot_contract_sha256':WB.pivot_contract_sha256(),
        'protected_runtime_sha256':{n:sha(D.A.ROOT/'car_references/video01'/n)for n in('departure_trajectory_r13.py','departure_wheel_motion_r13.py','departure_contact_history.py','environment.py','location_city.py','city_facade_refinement.py')if (D.A.ROOT/'car_references/video01'/n).exists()},
        'preserved_prior_sha256':DATA['protected_prior_datasets'],'visual_pass':False,'motion_pass':False,'ordinary_road_physics_pass':False,
        'known_scope_limits':['Source outer curves and region constraints replace the old vertex-pair method; old failures are preserved and not overwritten.',
            'This candidate covers500..533 with one C2 hero path and constant common-clock traffic. S22 continuity and source staging before500 remain OPEN; no isolated clock shift or spatial teleport was introduced.',
            'The500 root position is a world gauge retained from production, not a measured author coordinate.',
            'Finite static depths remain nuisance estimates, not recovered architectural locations; current city placement must be reevaluated under the candidate camera.',
            'Old road/traffic candidates remain inactive. Ground-lane/topology and source-silhouette quality require native diagnosis; positive vehicle separation alone is not road acceptance.',
            'Acceleration penalties are explicit cinematic priors, not a guarantee of ordinary-road physics. Actual extrema are reported without relabeling.',
            'Rear-track derivative stays+.12m per side; front track, rim diameter, wheelbase, roof/window anatomy and all asset scales are fixed.',
            'No Blender run, image generation, production hook, native guard bypass, commit or GitHub dispatch occurred in this diagnostic.']}

def main():
    setup(*map(Path,sys.argv[1:4]));q,lo,hi=initial_bounds();r=residual(q)
    pre={'parameters':len(q),'residuals':len(r),'initial_weighted_rms':float(np.sqrt(np.mean(r*r))),
        'finite':bool(np.isfinite(r).all()),'strictly_in_bounds':bool(np.all(q>lo)&np.all(q<hi)),
        'dataset_sha256':DATA_SHA,'continuous_cubic_knots':KNOTS.tolist(),
        'source_outer_samples':sum(sum(p['usable_for_tight_fit']for p in f['points'])for f in DATA['window_curves'].values()),
        'one_solve_lock_exists':LOCK.exists(),'heldout_used_in_objective':False,'traffic_scale_fixed':{'van':AT.T.VAN_SCALE,'yaris':YARIS_SCALE}}
    print(json.dumps({'preflight':pre},indent=2),flush=True)
    if '--solve'not in sys.argv:return
    recovery='--authorized-identical-io-recovery' in sys.argv
    previous=json.loads(LOCK.read_text()) if LOCK.exists() else None
    if OUT.exists():raise RuntimeError('Existing completed result prevents rerun')
    if LOCK.exists() and (not recovery or previous.get('state')!='STARTED' or previous.get('recovery_started')):
        raise RuntimeError('One-solve lock prevents an unapproved or repeated execution')
    if recovery and not LOCK.exists():raise RuntimeError('Recovery requires the preserved failed-run lock')
    if not pre['finite']or not pre['strictly_in_bounds']:raise RuntimeError('Preflight failed')
    initial_record={'q0':[float(v) for v in q],'lower_bounds':[float(v) for v in lo],
        'upper_bounds':[float(v) for v in hi],'dataset_sha256':DATA_SHA,'max_nfev':85}
    (HERE/'CONTOUR_POSE_R15_INITIAL_CHECKPOINT.json').write_text(json.dumps(initial_record,indent=2)+'\n')
    np.save(HERE/'CONTOUR_POSE_R15_Q0.npy',q,allow_pickle=False)
    current={'schema':'ONE_NONLINEAR_SOLVE_LOCK','script_sha256':sha(__file__),
        'dataset_sha256':DATA_SHA,'state':'STARTED','prior_results_immutable':True}
    if recovery:current.update(recovery_started=True,original_failed_run=previous,
        recovery_reason='Original optimizer finished but report JSON failed on numpy.int64 before q was persisted; root authorized one exact execution with unchanged objective/initial/bounds and immediate q checkpoint')
    LOCK.write_text(json.dumps(current,indent=2)+'\n')
    start=time.monotonic();result=least_squares(residual,q,bounds=(lo,hi),max_nfev=85,x_scale='jac',ftol=2e-6,xtol=2e-6,gtol=2e-5,loss='linear')
    np.save(HERE/'CONTOUR_POSE_R15_Q_RESULT.npy',result.x,allow_pickle=False)
    numeric={'params':[float(v) for v in result.x],'initial_params':[float(v) for v in q],
        'residual':[float(v) for v in result.fun],'success':bool(result.success),
        'message':str(result.message),'nfev':int(result.nfev),'cost':float(result.cost),
        'optimality':float(result.optimality),'elapsed_seconds_before_report':float(time.monotonic()-start),
        'dataset_sha256':DATA_SHA,'recovery_execution':recovery}
    (HERE/'CONTOUR_POSE_R15_NUMERIC_CHECKPOINT.json').write_text(json.dumps(numeric,indent=2)+'\n')
    rec=report(result.x,result,start,(q,lo,hi))
    rec['technical_recovery_execution']=recovery
    rec['technical_recovery_reason']=current.get('recovery_reason')
    serializer=lambda value:value.tolist() if isinstance(value,np.ndarray) else value.item()
    OUT.write_text(json.dumps(rec,indent=2,sort_keys=True,default=serializer)+'\n')
    lock=json.loads(LOCK.read_text());lock.update(state='COMPLETED',result_sha256=sha(OUT));LOCK.write_text(json.dumps(lock,indent=2)+'\n')
    print(json.dumps({k:rec[k]for k in('status','solver_success','solver_message','function_evaluations','elapsed_seconds','measurement_groups','tire_errors_px','camera_parameters','static_track_rms_all34frames_px','kinematics','active_bound_indices')},indent=2,default=serializer),flush=True)
    print(json.dumps({'curves':[{k:r[k]for k in('frame','source_point_count','within_manual_bound_count','RMS_distance_px','max_distance_px')}for r in rec['curves']],
        'footprint_min_m':rec['footprint_checks']['minimum_sat_axis_gap_m'],'heldouts':[r for r in rec['observations']if r['kind']=='holdout']},indent=2,default=serializer),flush=True)
if __name__=='__main__':main()
