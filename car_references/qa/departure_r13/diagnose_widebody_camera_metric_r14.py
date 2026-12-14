"""One authorized bounded camera/true-pose diagnostic with fixed rear width.

No Blender, native render, runtime hook, trajectory interpolation or asset edit.
The exact inactive derivative pivot contract is shared with its native owner.
Run --preflight first, then --solve once. An existing result blocks a rerun.
"""
from pathlib import Path
import hashlib
import json
import math
import sys
import time
import numpy as np
from scipy.optimize import least_squares
from scipy.optimize._numdiff import approx_derivative
from scipy.spatial import ConvexHull
import diagnose_joint_camera_metric_r13 as D
from car_references.video01 import widebody_rear_derivative_r13 as WB

HERE = Path(__file__).parent
OUT = HERE/'WIDEBODY_CAMERA_METRIC_SINGLE_SOLVE.json'
PIVOT_CONTRACT = '1015207f7574604ce77a53c8d2c13b570017bbe7882163a36d4a97a528144a5e'
STATIC_FIT_FRAMES = (500, 508, 515, 522, 530, 533)
STATIC_INDICES = np.array([f-500 for f in STATIC_FIT_FRAMES])
TEAL_VANISHING_X = -300.
DEPTH_BOUNDS_M = ((25., 180.), (20., 140.), (35., 250.))
DEPTH_CENTRES_M = (70., 70., 120.)
CAMERA_TRANSLATION_SOFT_SCALE_M = 1.
FLOOR_SOFT_SCALE_PX = 30.
TIRE_SOURCE = np.array(((595,1720), (599,1740), (603,1760),
                       (609,1780), (616,1800), (626,1820)), float)
TIRE_MANUAL_BOUND_PX = 4.


def setup(e46, van):
    if WB.pivot_contract_sha256() != PIVOT_CONTRACT or WB.REAR_DELTA_M != .12:
        raise RuntimeError('The fixed derivative pivot contract changed')
    D.setup(e46, van)
    D.TIRE = D.TIRE + np.array((WB.REAR_DELTA_M, 0., 0.))


def ego_points(q, frame):
    pos, yaw = D.ego(q, frame)
    points = dict(D.PINS)
    steer = D.M.vehicle_state(frame)['steer']
    for name, pivot in WB.candidate_pivots().items():
        side = 1. if name.endswith('_left') else -1.
        angle = steer if name.startswith('front') else 0.
        points[name+'_cap'] = np.array(pivot)+D.rotate((side*.1025,0,0),angle)
        points[name+'_ground'] = np.array(pivot)*(1,1,0)
    return {name:D.rotate(p,yaw)+pos for name,p in points.items()}


def static_pixels(q):
    """Three plausible depth nuisances; both teal points share one plane.

    The plane is vertical. Its horizontal direction is independently read
    from facade floor rows. Its distance is free, never inherited from the
    former scene or from the rejected 165m/76m independent depths.
    """
    loc, basis, lens = D.camera(q,[515])
    focal = 1920*lens/36
    rays = np.c_[(D.SEED[:,0]-540)/focal,
                 (960-D.SEED[:,1])/focal,np.ones(4)] @ basis[0]
    pitch = D.BASE_PITCH+q[3]
    horizon = 960+focal*math.tan(pitch)
    along = np.array(((TEAL_VANISHING_X-540)/focal,
                      (960-horizon)/focal,1.)) @ basis[0]
    along[2] = 0.
    along /= np.linalg.norm(along)
    normal = np.array((-along[1],along[0],0.))
    ratio = float((rays[0]@normal)/(rays[3]@normal))
    depths = np.exp(q[D.DEPTH_BASE:])
    depths = np.array((depths[0],depths[1],depths[2],depths[0]*ratio))
    points = loc[0]+rays*depths[:,None]
    camera, axes, _ = D.camera(q,D.STATIC_FRAMES)
    coords = np.einsum('fpi,fji->fpj',points[None,:,:]-camera[:,None,:],axes)
    pixels = np.stack((540+focal*coords[:,:,0]/coords[:,:,2],
                       960-focal*coords[:,:,1]/coords[:,:,2]),axis=-1)
    return pixels, points, depths, ratio


def observations(q):
    rows = []
    for frame in D.EGO_FRAMES:
        points = ego_points(q,frame)
        for name, r in D.DATA['frames'][str(frame)]['observations'].items():
            if name.startswith('window_') and not r.get('rigid_fit_eligible'):
                continue
            if not name.startswith('window_') and not name.endswith(('_cap','_ground')):
                continue
            observed = list(r['pixel'])
            bounds = [r['measurement_bound_px']]*2
            fit = name.startswith('window_') or name.startswith('rear_') and name.endswith('_cap')
            role = 'Original verified contour/centre with original identification bound'
            if frame == 508 and name == 'rear_right_cap':
                observed, bounds, fit = [774.,1320.],[8.,18.],False
                role = 'Model-blind inferred dark-rim centre; diagnostic holdout, not measured cap'
            elif frame == 518 and name == 'rear_right_cap':
                fit = False
                role = 'Dark-rim inferred centre; diagnostic holdout'
            elif frame == 512 and name == 'rear_right_cap':
                observed, bounds = [699.,1185.],[8.,8.]
                role = 'New model-blind moderate-precision rim centre; original dataset preserved'
            elif name.startswith('front_'):
                fit = False
                role = 'Front track unresolved; point retained as diagnostic only'
            predicted = D.project(q,[points[name]],frame)[0]
            rows.append({'kind':'ego','frame':frame,'name':name,
                'observed':observed,'predicted':predicted.tolist(),
                'error':(predicted-observed).tolist(),'bounds':bounds,
                'fitted':fit,'role':role,
                'original_observed':r['pixel'],'original_bound_px':r['measurement_bound_px']})
    for frame in (500,508,512,515,518,522):
        pos,yaw = D.ego(q,frame)
        predicted = float(D.project(q,D.rotate(D.ROOF,yaw)+pos,frame)[:,1].min())
        r = D.SUP['roof_upper_envelope'][str(frame)]
        rows.append({'kind':'ego','frame':frame,'name':'roof_y',
            'observed':[r['source_y_px']],'predicted':[predicted],
            'error':[predicted-r['source_y_px']],'bounds':[r['manual_bound_px']],
            'fitted':True,'role':'Visible painted-roof envelope; actor excluded'})
    pos,yaw = D.ego(q,500)
    p = D.project(q,[D.rotate(D.MIRROR,yaw)+pos],500)[0]
    rows.append({'kind':'ego','frame':500,'name':'mirror','observed':[492.,1239.],
        'predicted':p.tolist(),'error':(p-[492,1239]).tolist(),'bounds':[12.,12.],
        'fitted':True,'role':'Unchanged original mirror structure'})
    for frame in D.VAN_FRAMES:
        pos,yaw = D.van(q,frame)
        points = D.project(q,D.rotate(D.VAN,yaw)+pos,frame)
        box = np.r_[points.min(0),points.max(0)]
        target = np.array(D.A.VAN_OBSERVATIONS[frame])
        rows.append({'kind':'van','frame':frame,'name':'bbox','observed':target.tolist(),
            'predicted':box.tolist(),'error':(box-target).tolist(),'bounds':[8.]*4,
            'fitted':True,'role':'Original metric van, unchanged scale'})
        for name,target in D.VOBS[frame].items():
            p = D.project(q,[D.rotate(D.CONTACTS[name],yaw)+pos],frame)[0]
            rows.append({'kind':'van','frame':frame,'name':name,'observed':list(target),
                'predicted':p.tolist(),'error':(p-target).tolist(),
                'bounds':[8. if frame<530 else 12.]*2,'fitted':True,
                'role':'Visible van wheel/floor witness, same physical asset'})
    points = D.foot_points(q)
    for frame in (500,530):
        for name,target in D.FEET[frame].items():
            p = D.project(q,[points[name]],frame)[0]
            rows.append({'kind':'foot','frame':frame,'name':name,
                'observed':list(target),'predicted':p.tolist(),'error':(p-target).tolist(),
                'bounds':[5.,5.],'fitted':True,'role':'Same fixed ground point atZ.14'})
    return rows


def tire_errors(q):
    pos,yaw = D.ego(q,500)
    pix = D.project(q,D.rotate(D.TIRE,yaw)+pos,500)
    hull = pix[ConvexHull(pix).vertices]
    a,b = hull,np.roll(hull,-1,axis=0)
    delta = b-a
    u = np.clip(((TIRE_SOURCE[:,None,:]-a)*delta).sum(2)/(delta*delta).sum(1),0,1)
    closest = a+u[:,:,None]*delta
    errors = np.linalg.norm(TIRE_SOURCE[:,None,:]-closest,axis=2).min(1)
    return errors,float(pix[:,1].min())


def late_direction_error(q):
    # A weak relative direction observation supplies F526 yaw. It does not
    # pretend that the unchanged front track is a measured widebody track.
    points = ego_points(q,526)
    p = D.project(q,[points['rear_left_cap'],points['front_left_cap']],526)
    a,b = np.array((742.,1008.)),np.array((635.,995.))
    angle = math.atan2(*(p[1]-p[0])[::-1])-math.atan2(*(b-a)[::-1])
    return (angle+math.pi)%(2*math.pi)-math.pi


def residual(q, include_priors=True):
    result = []
    for row in observations(q):
        if row['fitted']:
            result.extend(np.array(row['error'])/row['bounds'])
    errors,top = tire_errors(q)
    result.extend(errors/TIRE_MANUAL_BOUND_PX)
    result.append(max(0.,top-1542.)/7.)
    # +/-14deg comes from propagating the two9px manual cap tolerances
    # into a107px baseline; it is not a new precise yaw measurement.
    result.append(late_direction_error(q)/math.radians(14.))
    horizon = 960+1920*q[4]/36*math.tan(D.BASE_PITCH+q[3])
    result.append((horizon-D.FLOOR_HORIZON_TARGET)/FLOOR_SOFT_SCALE_PX)
    pixels,points,depths,ratio = static_pixels(q)
    result.extend(((pixels[STATIC_INDICES]-D.STATIC_TARGET[STATIC_INDICES])/1.5).ravel())
    if include_priors:
        # Physical priors are explicit and kept separate from source data.
        result.extend(q[7:9]/CAMERA_TRANSLATION_SOFT_SCALE_M)
        result.append(max(0.,float(np.linalg.norm(q[7:9]))-4.)/.25)
        result.extend((q[D.DEPTH_BASE:]-np.log(DEPTH_CENTRES_M))/.65)
        for z,lo,hi,scale in ((points[0,2],3.8,12.,.8),
                              (points[1,2],2.,5.,.5),
                              (points[2,2],3.5,18.,1.5)):
            result.append(max(0.,lo-z,z-hi)/scale)
    return np.array(result)


def initial_bounds():
    previous = json.loads((HERE/'JOINT_CAMERA_METRIC_SINGLE_SOLVE.json').read_text())
    q = np.array(previous['params'][:D.DEPTH_BASE]+list(np.log(DEPTH_CENTRES_M)))
    _,lo,hi = D.initial_bounds()
    lo,hi = lo[:D.DEPTH_BASE].tolist(),hi[:D.DEPTH_BASE].tolist()
    lo[2],hi[2] = 1.4,3.8
    lo[7:9],hi[7:9] = [-4.,-4.],[4.,4.]
    q[7:9] = 0.
    lo += list(np.log([p[0]for p in DEPTH_BOUNDS_M]))
    hi += list(np.log([p[1]for p in DEPTH_BOUNDS_M]))
    return q,np.array(lo),np.array(hi)


def main():
    setup(Path(sys.argv[1]),Path(sys.argv[2]))
    q0,lo,hi = initial_bounds()
    if np.any(q0<=lo) or np.any(q0>=hi):
        raise RuntimeError('Preflight start is not strictly within bounds')
    preflight = {'parameters':len(q0),'residuals':len(residual(q0)),
        'initial_rms':float(np.sqrt(np.mean(residual(q0)**2))),
        'all_finite':bool(np.isfinite(residual(q0)).all()),
        'pivot_contract_sha256':PIVOT_CONTRACT,
        'depth_bounds_m':DEPTH_BOUNDS_M,'camera_translation_soft_scale_m':CAMERA_TRANSLATION_SOFT_SCALE_M,
        'static_fit_frames':STATIC_FIT_FRAMES,'fixed_rear_per_side_m':WB.REAR_DELTA_M,
        'source_dimensions_unchanged':['rim/tire diameter','wheelbase','roof','windows'],
        'camera_only_activation_allowed':False}
    print(json.dumps({'phase':'preflight','result':preflight},indent=2),flush=True)
    if '--solve' not in sys.argv:
        return
    if OUT.exists():
        raise RuntimeError('An existing one-solve result blocks accidental rerun')
    start = time.monotonic()
    answer = least_squares(residual,q0,bounds=(lo,hi),max_nfev=100,
        x_scale='jac',ftol=2e-7,xtol=2e-7,gtol=1e-6,loss='linear')
    q = answer.x
    rows = observations(q)
    static,points,depths,ratio = static_pixels(q)
    errors,top = tire_errors(q)
    data_jac = approx_derivative(lambda x:residual(x,False),q,method='2-point')
    nuisance = np.delete(data_jac,[7,8],axis=1)
    u,s,v = np.linalg.svd(nuisance,full_matrices=False)
    u = u[:,s>max(s)*1e-9]
    translation = data_jac[:,[7,8]]
    marginal = translation-u@(u.T@translation)
    cameras = {}
    for frame in (500,515,530,533):
        c,b,l = D.camera(q,[frame])
        cameras[frame] = {'location_m':c[0].tolist(),'target_m':(c[0]+10*b[0,2]).tolist(),
            'lens_mm':float(l),'horizon_y_px':float(960+1920*l/36*math.tan(D.BASE_PITCH+q[3]+q[6]*(frame-515)/33))}
    groups = {}
    for kind in ('ego','van','foot'):
        rr = [r for r in rows if r['kind']==kind and r['fitted']]
        er = [e/b for r in rr for e,b in zip(r['error'],r['bounds'])]
        groups[kind] = {'scalar_count':len(er),'within_bound_scalar_count':sum(abs(e)<=1 for e in er),
            'weighted_rms':float(np.sqrt(np.mean(np.square(er)))),
            'maximum_abs_normalized_error':float(max(map(abs,er)))}
    singular = np.linalg.svd(data_jac,compute_uv=False)
    report = {'schema':'R14_FIXED_REAR_WIDTH_JOINT_CAMERA_METRIC_SINGLE_SOLVE_01',
        'status':'INACTIVE_SPARSE_GEOMETRY_CANDIDATE_NOT_MOTION_OR_WORLD_APPROVAL',
        'one_optimizer_call_only':True,'success':bool(answer.success),'message':answer.message,
        'function_evaluations':answer.nfev,'elapsed_seconds':time.monotonic()-start,
        'preflight':preflight,'initial_params':q0.tolist(),'params':q.tolist(),
        'camera_parameters':q[:10].tolist(),'camera_records':cameras,
        'camera_total_translation500_533_m':float(np.linalg.norm(q[7:9])),
        'camera_translation_speed_m_per_s':float(np.linalg.norm(q[7:9])/(33/24)),
        'marginal_translation_data_only_singular_values':np.linalg.svd(marginal,compute_uv=False).tolist(),
        'data_only_jacobian_singular_values':singular.tolist(),
        'data_only_jacobian_condition_number':float(singular.max()/singular.min()),
        'active_bound_indices':np.flatnonzero((q-lo)<1e-4).tolist()+np.flatnonzero((hi-q)<1e-4).tolist(),
        'rear_track_contract_sha256':PIVOT_CONTRACT,'candidate_wheel_pivots_m':WB.candidate_pivots(),
        'ego_sparse_poses':{f:{'location_m':D.ego(q,f)[0].tolist(),'yaw_rad':float(D.ego(q,f)[1])}for f in (500,*D.EGO_FRAMES)},
        'van_sparse_poses':{f:{'location_m':D.van(q,f)[0].tolist(),'yaw_rad':float(D.van(q,f)[1])}for f in D.VAN_FRAMES},
        'fitted_source_groups':groups,'observations':rows,
        'F500_new_tire_source_points':TIRE_SOURCE.tolist(),'F500_new_tire_manual_bound_px':TIRE_MANUAL_BOUND_PX,
        'F500_tire_contour_errors_px':errors.tolist(),'F500_tire_full_upper_y_px':top,
        'F526_weak_relative_cap_direction_error_degrees':math.degrees(late_direction_error(q)),
        'static_track_rms_all34_frames_px':float(np.sqrt(np.mean((static-D.STATIC_TARGET)**2))),
        'static_track_fit_frames':STATIC_FIT_FRAMES,
        'static_track_unfitted_frames_rms_px':float(np.sqrt(np.mean((static[np.setdiff1d(np.arange(34),STATIC_INDICES)]-D.STATIC_TARGET[np.setdiff1d(np.arange(34),STATIC_INDICES)])**2))),
        'static_world_points_inferred':dict(zip(D.NAMES,points.tolist())),
        'static_depths_m_inferred':dict(zip(D.NAMES,depths.tolist())),
        'teal_same_facade_depth_ratio':ratio,
        'fixed_ground_foot_points_m_inferred':{n:p.tolist()for n,p in D.foot_points(q).items()},
        'input_sha256':{name:hashlib.sha256((HERE/name).read_bytes()).hexdigest()for name in(
            'EGO_OUTLIER_SEMANTIC_AUDIT.json','EGO_F508_F512_SOURCE_ONLY_AUDIT.json',
            'WIDEBODY_FIXED_TRACK_PRE_SOLVE.json','CAMERA_STATIC_IDENTIFIABILITY_PRE_SOLVE.json')},
        'limits':['One fixed symmetric rear track+.12m; original front track remains an unverified limitation.',
            'Roof/window/rim diameter/wheelbase and source GLB are unchanged. New tyre edge samples replace only the new diagnostic input; old dataset remains immutable.',
            'F508/F518 inferred centres and all absolute front contacts/caps are reported, not used as tight fitting anchors. F526 uses only a broad relative-cap direction in addition to its rear centre.',
            'Plausible depth ranges, facade-plane coupling and small-translation regularization are explicit physical inference, not recovered author metadata.',
            'The previous near-curb worldX anchor and rejected3km depths are excluded.',
            'Sparse true poses are not a continuous path. No physics, no-slip, smoke/history, S22 continuity or final visual acceptance follows from this fit.',
            'Unfitted timestamps share the same optical-flow tracker; they are temporal checks, not an independent dataset.',
            'No runtime source, original asset, old native receipt or guard was changed.'],
        'native_canary_required':True,'visual_pass':False,'motion_pass':False}
    OUT.write_text(json.dumps(report,indent=2,sort_keys=True,default=lambda v:v.item())+'\n')
    print(json.dumps({k:report[k]for k in ('status','success','message','function_evaluations',
        'elapsed_seconds','camera_parameters','camera_records','fitted_source_groups',
        'F500_tire_contour_errors_px','static_track_rms_all34_frames_px',
        'static_depths_m_inferred','camera_total_translation500_533_m',
        'marginal_translation_data_only_singular_values','active_bound_indices')},indent=2),flush=True)


if __name__ == '__main__':
    main()
