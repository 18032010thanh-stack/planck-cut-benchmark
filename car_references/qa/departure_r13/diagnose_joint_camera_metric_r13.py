"""One bounded read-only camera/metric solve; no Blender or runtime edits.

Usage: python diagnose_joint_camera_metric_r13.py E46_GLB DECODED_VAN_GLB
This fits sparse rigid poses for identifiability. It is not a motion model.
"""
from pathlib import Path
from types import SimpleNamespace
import ast,hashlib,json,math,struct,sys,time
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull
import audit_city_junction_r13 as A
from car_references.video01 import departure_trajectory_r13 as M
from car_references.video01 import departure_wheel_motion_r13 as W
from car_references.video01 import location_rear_lookout as REAR
from car_references.video01 import city_traffic_motion_r13 as TR

QA=A.ROOT/'car_references/qa';HERE=Path(__file__).parent
DATA=json.loads((QA/'V01_R12_S23_VERIFIED_LANDMARK_DATASET.json').read_text())
SUP=json.loads((QA/'V01_R12_S23_METRIC_SOURCE_SUPPLEMENT.json').read_text())
EGO_FRAMES=(504,508,512,515,518,522,526);VAN_FRAMES=(500,515,530)
STATIC=DATA['frozen_camera_evidence']['static_tracks'];NAMES=list(STATIC)
STATIC_FRAMES=np.arange(500.,534.)
STATIC_TARGET=np.array([[STATIC[n][str(int(f))]['xy']for n in NAMES]for f in STATIC_FRAMES])
SEED=STATIC_TARGET[15]
FEET={500:{'near':(748,925),'middle':(401,897),'far':(181,878)},
      515:{'near':(815,960),'middle':(461,933),'far':(236,913)},530:{'near':(881,998)}}
VOBS={500:{'front_left':(437,934),'rear_left':(483,939),'rear_right':(551,938)},
      515:{'front_left':(301,948),'rear_left':(334,951),'rear_right':(392,950)},
      530:{'front_left':(219,969),'rear_left':(247,973),'rear_right':(295,973)}}
FLOOR_ROWS=[((640,458),(850,372)),((640,556),(850,492)),((640,623),(820,581)),((640,676),(820,644))]
FLOOR_HORIZON_TARGET=842.
# Numerical soft residual scale only. The measured endpoint perturbation
# range is substantially wider; this must not be advertised as a +/-20px
# identification bound or a confidence interval.
FLOOR_HORIZON_SOFT_SCALE=20.
THETA=math.atan2(-17.45,-6.85);BASE_PITCH=math.atan2(-1.2,math.hypot(6.85,17.45))


def floor_evidence():
    lines=np.cross(np.c_[np.array(FLOOR_ROWS)[:,0],np.ones(4)],np.c_[np.array(FLOOR_ROWS)[:,1],np.ones(4)])
    intersections=[]
    for i in range(4):
        for j in range(i+1,4):
            p=np.cross(lines[i],lines[j]);p=p/p[2]
            intersections.append({'rows':[i,j],'vanishing_xy_px':p[:2].tolist()})
    # This only propagates endpoint measurement uncertainty, not a scene fit.
    rng=np.random.default_rng(130515);xy=np.array(FLOOR_ROWS)[None,:,:,:]+rng.uniform(-2,2,(16000,4,2,2))
    l=np.cross(np.concatenate([xy[:,:,0,:],np.ones((len(xy),4,1))],axis=2),np.concatenate([xy[:,:,1,:],np.ones((len(xy),4,1))],axis=2))
    l/=np.linalg.norm(l[:,:,:2],axis=2)[:,:,None]
    aa=(l[:,:,0]**2).sum(1);ab=(l[:,:,0]*l[:,:,1]).sum(1);bb=(l[:,:,1]**2).sum(1)
    ac=(l[:,:,0]*l[:,:,2]).sum(1);bc=(l[:,:,1]*l[:,:,2]).sum(1);det=aa*bb-ab*ab
    vx=(-ac*bb+ab*bc)/det;vy=(-bc*aa+ab*ac)/det
    return {'frame':515,'same_front_face_gravity_horizontal_floor_rows':FLOOR_ROWS,
        'endpoint_manual_bound_px':2,'pairwise_vanishing_points':intersections,
        'endpoint_uniform_perturbation_95_percent_range_not_statistical_CI':{'x':np.quantile(vx,[.025,.975]).tolist(),'y':np.quantile(vy,[.025,.975]).tolist()},
        'endpoint_perturbation_median_y_px':float(np.median(vy)),
        'fit_target_y_px':FLOOR_HORIZON_TARGET,'fit_soft_residual_scale_px':FLOOR_HORIZON_SOFT_SCALE,
        'fit_scale_is_measurement_bound':False,
        'conditions':['The four identified facade edges are parallel gravity-horizontal architectural rows.',
          'Camera roll is held0; a large unobserved roll is not used to conceal horizon disagreement.',
          'Intersections extrapolate outside the image. Endpoint error is amplified; do not quote subpixel horizon precision.',
          'Wall crest/toe are a separate conditional crosscheck, not a hard road-grade constraint.']}


def native_ego(path):
    source=QA/'audit_v01_s02_physical_numeric.py';tree=ast.parse(source.read_text())
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='native_parts')
    ns={'ASSET':path,'M':SimpleNamespace(E46_SHA256=M.E46_SHA256),'hashlib':hashlib,'np':np,'struct':struct,'json':json}
    exec(compile(ast.Module(body=[fn],type_ignores=[]),str(source),'exec'),ns)
    return ns['native_parts']()


def rotate(points,angle):
    c,s=np.cos(angle),np.sin(angle);return np.asarray(points)@np.array(((c,s,0),(-s,c,0),(0,0,1)))


def setup(e46,van):
    global ROOF,TIRE,MIRROR,PINS,VAN,CONTACTS
    parts,radii=native_ego(e46)
    window=next(p['vertices']for p in parts if p['material']=='Window_Border')
    if len(window)!=686:raise RuntimeError('Changed native rear window')
    PINS={n:window[i] for n,i in {'window_top_plus':647,'window_top_minus':684,'window_bottom_plus':638,'window_bottom_minus':677}.items()}
    paint=next(p['vertices']for p in parts if p['material']=='Car_Paint_-_All_Colors')
    roof=paint[paint[:,2]>1.18];ROOF=roof[ConvexHull(roof).vertices]
    m=paint[(paint[:,0]>.82)&(paint[:,1]>-.95)&(paint[:,1]<-.35)&(paint[:,2]>.8)]
    MIRROR=(m.min(0)+m.max(0))/2
    tire=next(p['vertices']for p in parts if p['wheel']=='rear_left' and p['material']=='tire-low')
    pivot=np.array(REAR.WHEEL_PIVOTS['rear_left']);angle=W.wheel_motion_state(500)['wheels']['rear_left']['spin_rad']
    c,s=math.cos(angle),math.sin(angle)
    TIRE=(tire-pivot)@np.array(((1,0,0),(0,c,s),(0,-s,c)))+pivot
    VAN,_=A.van_hull(van)
    CONTACTS={name:(*p[:2],0.) for name,p in TR.VAN_WHEELS.items()}


# q: camera c515[x,y,z,pitch offset,lens,pan,tilt,dx,dy,heading],
# ego500yaw, seven independent ego XY/yaw poses, three van XY/yaw poses,
# four nuisance static-ray depths. No trajectory or physics is optimized.
EGO_BASE=11;VAN_BASE=EGO_BASE+3*len(EGO_FRAMES);DEPTH_BASE=VAN_BASE+9


def camera(q,frames):
    frames=np.atleast_1d(frames);d=(frames-515)/33;c=q[:10]
    loc=np.repeat(c[:3][None,:],len(frames),axis=0);loc[:,:2]+=d[:,None]*c[7:9]
    yaw=THETA+c[9]+c[5]*d;pitch=BASE_PITCH+c[3]+c[6]*d
    forward=np.c_[np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)]
    right=np.c_[np.sin(yaw),-np.cos(yaw),np.zeros(len(d))]
    up=np.c_[-np.sin(pitch)*np.cos(yaw),-np.sin(pitch)*np.sin(yaw),np.cos(pitch)]
    return loc,np.stack([right,up,forward],axis=1),c[4]


def project(q,points,frame):
    loc,b,f=camera(q,[frame]);v=(np.asarray(points)-loc[0])@b[0].T
    if np.any(v[:,2]<.2):
        # A bounded positive-depth soft penalty is returned in the image
        # residual instead of silently wrapping behind-camera points.
        z=np.maximum(v[:,2],.2)
    else:z=v[:,2]
    return np.c_[540+1920*f/36*v[:,0]/z,960-1920*f/36*v[:,1]/z]


def ego(q,frame):
    if frame==500:return np.array(M.vehicle_state(500)['location']),q[10]
    i=EGO_FRAMES.index(frame);r=q[EGO_BASE+3*i:EGO_BASE+3*i+3]
    return np.r_[r[:2],0.],r[2]


def ego_points(q,frame):
    pos,yaw=ego(q,frame);points=dict(PINS);steer=M.vehicle_state(frame)['steer']
    for name,pivot in REAR.WHEEL_PIVOTS.items():
        outward=1 if name.endswith('_left') else -1
        st=steer if name.startswith('front') else 0.
        points[name+'_cap']=np.array(pivot)+rotate((outward*.1025,0,0),st)
        points[name+'_ground']=np.array(pivot)*(1,1,0)
    return {n:rotate(p,yaw)+pos for n,p in points.items()}


def van(q,frame):
    i=VAN_FRAMES.index(frame);r=q[VAN_BASE+3*i:VAN_BASE+3*i+3]
    return np.r_[r[:2],0.],r[2]


def static_pixels(q):
    loc,b,f=camera(q,[515]);rays=np.c_[(SEED[:,0]-540)/(1920*f/36),(960-SEED[:,1])/(1920*f/36),np.ones(4)]
    points=loc[0]+(rays@b[0])*np.exp(q[DEPTH_BASE:])[:,None]
    allc,allb,_=camera(q,STATIC_FRAMES);v=np.einsum('fpi,fji->fpj',points[None,:,:]-allc[:,None,:],allb)
    pixels=np.stack([540+1920*f/36*v[:,:,0]/v[:,:,2],960-1920*f/36*v[:,:,1]/v[:,:,2]],axis=-1)
    return pixels,points


def foot_points(q):
    loc,b,f=camera(q,[515]);result={}
    for name,p in FEET[515].items():
        ray=np.array(((p[0]-540)/(1920*f/36),(960-p[1])/(1920*f/36),1.))@b[0]
        distance=(.14-loc[0,2])/ray[2]
        result[name]=loc[0]+distance*ray
    return result


def tire_errors(q):
    pos,yaw=ego(q,500);pix=project(q,rotate(TIRE,yaw)+pos,500)
    hull=pix[ConvexHull(pix).vertices];a=hull;b=np.roll(hull,-1,axis=0);d=b-a
    contour=np.array(SUP['F500_rear_tire_visible_lower_contour']['points_px']);delta=contour[:,None,:]-a[None,:,:]
    u=np.clip((delta*d[None,:,:]).sum(2)/(d*d).sum(1)[None,:],0,1)
    close=a[None,:,:]+u[:,:,None]*d[None,:,:]
    return np.linalg.norm(contour[:,None,:]-close,axis=2).min(1),float(pix[:,1].min())


def observations(q):
    rows=[]
    for frame in EGO_FRAMES:
        pins=ego_points(q,frame)
        for name,r in DATA['frames'][str(frame)]['observations'].items():
            if name.startswith('window_') and not r.get('rigid_fit_eligible'):continue
            if not name.startswith('window_') and not name.endswith(('_cap','_ground')):continue
            p=project(q,[pins[name]],frame)[0]
            rows.append({'kind':'ego','frame':frame,'name':name,'observed':r['pixel'],'predicted':p.tolist(),
                         'error':(p-r['pixel']).tolist(),'bound':r['measurement_bound_px'],
                         'rescope_from_original_holdout_to_this_diagnostic_constraint':bool(r.get('independent_holdout'))})
    for f in(500,508,512,515,518,522):
        pos,yaw=ego(q,f);y=float(project(q,rotate(ROOF,yaw)+pos,f)[:,1].min());r=SUP['roof_upper_envelope'][str(f)]
        rows.append({'kind':'ego','frame':f,'name':'roof_y','observed':[r['source_y_px']],'predicted':[y],'error':[y-r['source_y_px']],'bound':r['manual_bound_px']})
    pos,yaw=ego(q,500);p=project(q,[rotate(MIRROR,yaw)+pos],500)[0]
    rows.append({'kind':'ego','frame':500,'name':'mirror','observed':[492,1239],'predicted':p.tolist(),'error':(p-[492,1239]).tolist(),'bound':12})
    for frame in VAN_FRAMES:
        pos,yaw=van(q,frame);points=project(q,rotate(VAN,yaw)+pos,frame);box=np.r_[points.min(0),points.max(0)];obs=np.array(A.VAN_OBSERVATIONS[frame])
        rows.append({'kind':'van','frame':frame,'name':'bbox','observed':obs.tolist(),'predicted':box.tolist(),'error':(box-obs).tolist(),'bound':8})
        for name,obs in VOBS[frame].items():
            p=project(q,[rotate(CONTACTS[name],yaw)+pos],frame)[0]
            rows.append({'kind':'van','frame':frame,'name':name,'observed':obs,'predicted':p.tolist(),'error':(p-obs).tolist(),'bound':8 if frame<530 else 12})
    points=foot_points(q)
    for frame in(500,530):
        for name,obs in FEET[frame].items():
            p=project(q,[points[name]],frame)[0]
            rows.append({'kind':'foot','frame':frame,'name':name,'observed':obs,'predicted':p.tolist(),'error':(p-obs).tolist(),'bound':5})
    return rows


def residual(q):
    out=[]
    for r in observations(q):out.extend(np.array(r['error'])/r['bound'])
    tire,top=tire_errors(q);out.extend(tire/7);out.append(max(0.,top-1542)/7)
    horizon=960+1920*q[4]/36*math.tan(BASE_PITCH+q[3])
    out.append((horizon-FLOOR_HORIZON_TARGET)/FLOOR_HORIZON_SOFT_SCALE)
    pixels,_=static_pixels(q);out.extend(((pixels-STATIC_TARGET)/1.5).ravel())
    curb=project(q,((1.05,-40.,.14),(1.05,0.,.14)),500)
    line=np.cross(np.r_[curb[0],1],np.r_[curb[1],1]);line/=np.linalg.norm(line[:2])
    for p in ((267,1470,1),(391,1700,1),(494,1910,1)):out.append(line@p/12)
    return np.array(out)


def initial_bounds():
    c=np.array(M.CAMERA_PARAMETERS);q=list(c[:9])+[c[10]]+[M.vehicle_state(500)['yaw']]
    low=[.5,.5,1.1,-.10,24.,.01,.005,-5.,-5.,-.30,-.25]
    high=[5.5,12.,4.5,.06,65.,.16,.13,5.,5.,.30,.25]
    for f in EGO_FRAMES:
        s=M.vehicle_state(f);q.extend([*s['location'][:2],s['yaw']]);low.extend([-24,-60,s['yaw']-.4]);high.extend([3,2,s['yaw']+.4])
    for f,xy in [(500,(-5,-25)),(515,(-3,-30)),(530,(-1,-35))]:
        q.extend([*xy,.10]);low.extend([-25,-150,-.25]);high.extend([15,-10,.4])
    # Free nuisance depths, with no reuse of old fitted8/15/150m values.
    q.extend(np.log([70,40,120,70]));low.extend(np.log([10]*4));high.extend(np.log([3000]*4))
    return np.array(q),np.array(low),np.array(high)


def main():
    start=time.monotonic();setup(Path(sys.argv[1]),Path(sys.argv[2]));q0,lo,hi=initial_bounds()
    floor=floor_evidence();print(json.dumps({'phase':'review_complete_before_single_solve','parameters':len(q0),'floor_evidence':floor,'initial_weighted_rms':float(np.sqrt(np.mean(residual(q0)**2)))},indent=2),flush=True)
    result=least_squares(residual,q0,bounds=(lo,hi),max_nfev=80,x_scale='jac',ftol=2e-7,xtol=2e-7,gtol=1e-6,loss='linear')
    q=result.x;rows=observations(q);static,points=static_pixels(q);tires,top=tire_errors(q);horizon=960+1920*q[4]/36*math.tan(BASE_PITCH+q[3])
    kinds={}
    for kind in('ego','van','foot'):
        group=[r for r in rows if r['kind']==kind];errors=[e/r['bound']for r in group for e in r['error']]
        kinds[kind]={'weighted_RMS':float(np.sqrt(np.mean(np.square(errors)))),'max_abs_normalized_error':float(max(map(abs,errors))),'scalar_measurements':len(errors),'within_own_bound_scalar_count':sum(abs(e)<=1 for e in errors)}
    cameras={}
    for f in(500,515,530):
        c,b,l=camera(q,[f]);cameras[f]={'location_m':c[0].tolist(),'target_m':(c[0]+10*b[0,2]).tolist(),'lens_mm':float(l),'horizon_y_px':float(960+1920*l/36*math.tan(BASE_PITCH+q[3]+q[6]*(f-515)/33)),'roll_rad':0.,'shift_y':0.}
    singular=np.linalg.svd(result.jac,compute_uv=False)
    report={'schema':'R13_JOINT_CAMERA_METRIC_SINGLE_SOLVE_DIAGNOSTIC_01','status':'READ_ONLY_IDENTIFIABILITY_RESULT_NOT_RUNTIME_CAMERA_OR_MOTION_APPROVAL',
        'one_solver_call_only':True,'optimizer':'scipy least_squares, bounded, linear loss, max_nfev80','success':bool(result.success),'message':result.message,'function_evaluations':result.nfev,'elapsed_seconds':time.monotonic()-start,
        'floor_evidence':floor,'initial_params':q0.tolist(),'params':q.tolist(),'camera_parameter_names':['x515','y515','height','pitch_offset','lens','pan500_533','tilt500_533','dx500_533','dy500_533','heading_offset'],
        'camera_parameters':q[:10].tolist(),'camera_records':cameras,'ego500_world_position_fixed_to_current':M.vehicle_state(500)['location'],'ego500_yaw':float(q[10]),
        'ego_sparse_poses':{f:{'location_m':ego(q,f)[0].tolist(),'yaw_rad':float(ego(q,f)[1])}for f in EGO_FRAMES},
        'van_sparse_poses':{f:{'location_m':van(q,f)[0].tolist(),'yaw_rad':float(van(q,f)[1])}for f in VAN_FRAMES},
        'source_measurement_groups':kinds,'observations':rows,'tire_contour_errors_px':tires.tolist(),'tire_upper_y_px':top,
        'horizon_error_px':horizon-FLOOR_HORIZON_TARGET,'static_track_rms_px':float(np.sqrt(np.mean((static-STATIC_TARGET)**2))),
        'static_depths_m_inferred':np.exp(q[DEPTH_BASE:]).tolist(),'static_world_points_inferred':points.tolist(),
        'fixed_level_ground_foot_points_m_inferred':{n:p.tolist()for n,p in foot_points(q).items()},
        'weighted_jacobian_singular_values':singular.tolist(),'weighted_jacobian_condition_number':float(singular.max()/singular.min()),
        'active_bound_indices':np.flatnonzero((q-lo)<1e-4).tolist()+np.flatnonzero((hi-q)<1e-4).tolist(),
        'protected_source_hashes':{n:hashlib.sha256((A.ROOT/'car_references/video01'/n).read_bytes()).hexdigest()for n in('departure_trajectory_r13.py','location_city.py','city_facade_refinement.py','environment.py')},
        'limits':['This is one sparse geometric diagnosis, not an interpolated traffic/hero trajectory. No acceleration or native motion claim follows from sparse fit.',
          'Existing cap/ground holdouts are explicitly reused as constraints for this new camera diagnostic; they are not reported as untouched independent holdouts.',
          'Late rejected rear-window points and plate glyph/carrier size are excluded. Their model differences are not absorbed into larger uncertainty bounds.',
          'F500 world position is a retained gauge, not an independent source metric observation. F500 yaw is allowed to change within the small source-view range.',
          'The far road is Z0 in this hypothesis. Floor-horizon evidence favors testing camera calibration before introducing an unsupported grade.',
          'Static depths are nuisance estimates, not recovered building locations. Near-bound depths/ill-conditioning must be assessed before any scene implementation.',
          'No production file, camera, trajectory, road, asset geometry or guard was changed. Inactive prior road/traffic candidates remain inactive.'],
        'visual_pass':False,'motion_pass':False}
    out=HERE/'JOINT_CAMERA_METRIC_SINGLE_SOLVE.json';out.write_text(json.dumps(report,indent=2,sort_keys=True,default=lambda v:v.item())+'\n')
    print(json.dumps({k:report[k]for k in('status','success','message','function_evaluations','elapsed_seconds','camera_parameters','camera_records','source_measurement_groups','tire_contour_errors_px','horizon_error_px','static_track_rms_px','static_depths_m_inferred','weighted_jacobian_condition_number','active_bound_indices')},indent=2),flush=True)

if __name__=='__main__':main()
