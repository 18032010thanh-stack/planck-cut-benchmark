"""Conservative dynamics lower bound allowing every yaw and pixel-bound corner.

For each wheel witness, backproject its whole uncertainty rectangle to its
fixed physical height. Car-root XY lies in that convex quadrilateral plus a
disk covering every orientation of the canonical wheel offset. Intersect the
outer support halfplanes from all available wheels. This RELAXES rigidity,
so a positive acceleration lower bound remains valid for every rigid pose.
"""
from pathlib import Path
import json,math
import numpy as np
from scipy.optimize import minimize,linprog,LinearConstraint
import importlib.util,types
import native_s23_rigid_projection as P
ROOT=Path(__file__).resolve().parents[2]
QA=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('optics',ROOT/'car_references/video01/departure_metric_camera.py')
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
DATA=json.loads((QA/'V01_R12_S23_VERIFIED_LANDMARK_DATASET.json').read_text())
B=types.SimpleNamespace(P=P,M=M,OBS={int(f):r['observations']for f,r in DATA['frames'].items()})
BOUND_MULTIPLIER=1.
HUB_HEIGHT_DELTA_M=0.

ANGLES=np.arange(256)*math.tau/256
NORMALS=np.c_[np.cos(ANGLES),np.sin(ANGLES)]

def root_region(frame):
    bounds=[];witnesses=[]
    for name,row in B.OBS[frame].items():
        if not(name.endswith('_cap')or name.endswith('_ground')):continue
        wheel=name.rsplit('_',1)[0];pivot=np.array(B.P.PIVOTS[wheel]);z=pivot[2]+HUB_HEIGHT_DELTA_M if name.endswith('_cap')else 0.
        x,y=row['pixel'];d=row['measurement_bound_px']*BOUND_MULTIPLIER;points=[]
        for pixel in ((x-d,y-d),(x-d,y+d),(x+d,y-d),(x+d,y+d)):
            origin,ray=B.M.pixel_ray(frame,pixel);origin,ray=np.array(origin),np.array(ray)
            if ray[2]>=0:raise RuntimeError('Uncertainty crosses horizon: this bounded polygon is invalid')
            points.append((origin+ray*(z-origin[2])/ray[2])[:2])
        points=np.array(points)
        if name.endswith('_ground'):
            radius=float(np.linalg.norm(pivot[:2]))
        elif name.startswith('rear'):
            pivot[0]+=.1025 if name.startswith('rear_left')else -.1025
            radius=float(np.linalg.norm(pivot[:2]))
        else:
            # Encloses every front-steer offset, even outside the retained
            # steering limit. Relaxation cannot exaggerate a lower bound.
            radius=float(np.linalg.norm(pivot[:2])+.1025)
        h=np.max(points@NORMALS.T,axis=0)+radius
        bounds.append(h);witnesses.append({'name':name,'source_pixel':row['pixel'],
            'manual_component_bound_px':d,'fixed_feature_z_m':z,'backprojected_quad_xy_m':points.tolist(),
            'all_yaw_offset_enclosing_radius_m':radius})
    h=np.min(bounds,axis=0)
    feasible=linprog([0.,0.],A_ub=NORMALS,b_ub=h,bounds=[(None,None)]*2,method='highs')
    if not feasible.success:raise RuntimeError('Relaxed wheel-root region empty')
    return h,witnesses,feasible.x

def lower_bound(frames):
    f0,f1,f2=frames
    if f0!=500:raise ValueError('This probe uses the known F500 position gauge')
    h1,w1,x1=root_region(f1);h2,w2,x2=root_region(f2)
    dt1=(f1-f0)/24;dt2=(f2-f1)/24
    a2=2/(dt2*(dt1+dt2));a1=-2*(1/dt1+1/dt2)/(dt1+dt2);a0=2/(dt1*(dt1+dt2))
    A=np.block([[NORMALS,np.zeros_like(NORMALS)],[np.zeros_like(NORMALS),NORMALS]])
    h=np.r_[h1,h2];G=np.c_[a1*np.eye(2),a2*np.eye(2)];offset=a0*np.array([0.,-.72])
    result=minimize(lambda x:.5*np.linalg.norm(G@x+offset)**2,np.r_[x1,x2],
        jac=lambda x:G.T@(G@x+offset),method='SLSQP',
        constraints=[LinearConstraint(A,-np.inf,h)],options={'ftol':1.e-10,'maxiter':500})
    acc=G@result.x+offset;direction=acc/np.linalg.norm(acc)
    linear=linprog(G.T@direction,A_ub=A,b_ub=h,bounds=[(None,None)]*4,method='highs')
    if not linear.success:raise RuntimeError('Supporting directional LP failed')
    bound=float(linear.fun+direction@offset)
    return {'frames':frames,'conditional_global_lower_bound_m_per_s2':max(0.,bound),
        'qp_minimum_norm_for_outer_regions':float(np.linalg.norm(acc)),
        'qp_success':bool(result.success),'qp_message':str(result.message),
        'directional_lp_status':linear.message,'direction':direction.tolist(),
        'linear_support_certificate_gap':float(np.linalg.norm(acc)-bound) if bound>0 else None,
        'dual_stationarity_inf_norm':float(np.max(np.abs(A.T@linear.ineqlin.marginals-G.T@direction))),
        'dual_multipliers_max':float(linear.ineqlin.marginals.max()),
        'dual_objective_m_per_s2':float(h@linear.ineqlin.marginals+direction@offset),
        'pixel_bound_multiplier':BOUND_MULTIPLIER,'counterfactual_hub_height_delta_m':HUB_HEIGHT_DELTA_M,
        'max_outer_region_constraint_error':float(np.max(A@linear.x-h)),
        'relaxed_root_positions_m':linear.x.reshape(2,2).tolist(),
        'frame_witnesses':{str(f1):w1,str(f2):w2},
        'assumptions':['Fixed42 camera hypothesis','Canonical native wheel offset and hub height; roadZ0',
                       'Published manual pixel rectangles contain the correct named source features','F500 root(0,-.72)',
                       'No body scaling, pitch/roll or changed ground height'],
        'relaxations':['Every body yaw allowed independently','Every front steer allowed by enclosing radius',
                       'Wheel constraints intersected without enforcing a common rigid orientation',
                       'Every twice-differentiable route/timing allowed; no spline family assumed']}

if __name__=='__main__':
    rows=[lower_bound((500,508,f))for f in (512,515,518,522,526,533)]
    sensitivity=[]
    for factor in (1.,1.25,1.5,2.,3.):
        BOUND_MULTIPLIER=factor;HUB_HEIGHT_DELTA_M=0.
        sensitivity.append(lower_bound((500,508,522)))
    for height in (-.03,.03):
        BOUND_MULTIPLIER=1.;HUB_HEIGHT_DELTA_M=height
        sensitivity.append(lower_bound((500,508,522)))
    result={'schema':'S23_CONVEX_WHEEL_UNCERTAINTY_ACCELERATION_BOUND_01',
        'status':'CONDITIONAL_FEASIBILITY_CONFLICT_NO_PRODUCTION_CANDIDATE',
        'production_motion_approved':False,'source_pixel_bounds_retained':True,
        'world_region_representation':'256 circumscribing unit-normal support inequalities per frame',
        'interpretation':'Conditional mathematical lower bound, not proof of original camera or source/asset identity. A low bound does not prove a complete physically valid motion exists.',
        'sensitivity_does_not_modify_locked_observations_or_geometry':True,
        'sensitivity_height_meaning':'Counterfactual measurement-plane height only; not an approved wheel-radius/body-scale derivative.',
        'rows':rows,'sensitivity':sensitivity}
    (QA/'V01_R12_S23_PHYSICAL_FEASIBILITY.json').write_text(json.dumps(result,indent=2)+'\n')
    for row in rows:print(row['frames'],row['conditional_global_lower_bound_m_per_s2'],'gap',row['linear_support_certificate_gap'])
    for row in sensitivity:print('sensitivity',row['pixel_bound_multiplier'],row['counterfactual_hub_height_delta_m'],row['conditional_global_lower_bound_m_per_s2'])
