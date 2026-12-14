"""Rejected source-only experiment: metric Bezier route + arc-length speed.

No Blender, no source mutation. Do not force inferred XY keys. Fit only the
locked source pixel witnesses and report violations/holdouts explicitly.
"""
from pathlib import Path
import importlib.util,json,math,sys,time
import numpy as np
from scipy.optimize import minimize
import native_s23_rigid_projection as P

ROOT=Path(__file__).resolve().parents[2]
QA=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('optics',ROOT/'car_references/video01/departure_metric_camera.py')
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
DATA=json.loads((QA/'V01_R12_S23_VERIFIED_LANDMARK_DATASET.json').read_text())
OBS={int(f):r['observations']for f,r in DATA['frames'].items()}
ROOF=next(p['vertices']for p in P.PARTS if p['material']=='Car_Paint_-_All_Colors')
ROOF=ROOF[ROOF[:,2]>1.18]
SUPPLEMENT=json.loads((QA/'V01_R12_S23_METRIC_SOURCE_SUPPLEMENT.json').read_text())
SOURCE_ROOF={int(f):(r['source_y_px'],r['manual_bound_px'])for f,r in SUPPLEMENT['roof_upper_envelope'].items()}
T=33/24;START=np.array([0.,-.72]);GRID=np.linspace(0,1,1025)
FRAMES=np.array([508,512,515,518,522,526,533])
PHYSICAL_FRAMES=np.linspace(500,533,133)
BODYYAW_ACCEL_LIMIT=8.0
SLIP_LIMIT=math.radians(45.)
FRONT_AXLE_Y=(P.PIVOTS['front_left'][1]+P.PIVOTS['front_right'][1])/2

def curve(q,u):
    u=np.asarray(u);a,b,c=q[:6].reshape(3,2);one=1-u
    p=one[:,None]**3*START+3*one[:,None]**2*u[:,None]*a+3*one[:,None]*u[:,None]**2*b+u[:,None]**3*c
    d=3*one[:,None]**2*(a-START)+6*one[:,None]*u[:,None]*(b-a)+3*u[:,None]**2*(c-b)
    dd=6*one[:,None]*(b-2*a+START)+6*u[:,None]*(c-2*b+a)
    return p,d,dd

def states(q,frames):
    frames=np.atleast_1d(frames);t=(frames-500)/24;vtime=t/T
    _,d,_=curve(q,GRID);speed=np.linalg.norm(d,axis=1)
    cumulative=np.r_[0,np.cumsum((speed[:-1]+speed[1:])*.5*np.diff(GRID))]
    length=cumulative[-1];a=q[6];v0=length/T-.5*a*T
    distance=v0*t+.5*a*t*t;spatial=np.interp(distance,cumulative,GRID)
    p,d,dd=curve(q,spatial);speed=v0+a*t;norm=np.linalg.norm(d,axis=1);tangent=d/norm[:,None]
    curvature=(d[:,0]*dd[:,1]-d[:,1]*dd[:,0])/norm**3
    velocity=tangent*speed[:,None]
    normal=np.c_[-tangent[:,1],tangent[:,0]]
    acceleration=tangent*a+normal*(speed*speed*curvature)[:,None]
    b,c,e=q[7:10];u=vtime;one=1-u
    yaw=3*one*one*u*b+3*one*u*u*c+u**3*e
    yawrate=(3*one*one*b+6*one*u*(c-b)+3*u*u*(e-c))/T
    yawacc=(6*one*(c-2*b)+6*u*(e-2*c+b))/T**2
    cs,sn=np.cos(yaw),np.sin(yaw)
    local_vx=velocity[:,0]*cs+velocity[:,1]*sn
    local_vy=-velocity[:,0]*sn+velocity[:,1]*cs
    frontvx=local_vx-yawrate*FRONT_AXLE_Y
    steering=np.clip(np.arctan2(frontvx,-local_vy),-.48,.48)
    rear_slips=[]
    for name in ('rear_left','rear_right'):
        px,py,_=P.PIVOTS[name];vx=local_vx-yawrate*py;vy=local_vy+yawrate*px
        rear_slips.append(np.arctan2(vx,-vy))
    return {'positions':p,'velocity':velocity,'acceleration':acceleration,'speed':speed,
            'yaw':yaw,'yaw_rate':yawrate,'yaw_acc':yawacc,'steer':steering,'rear_slip':np.array(rear_slips),
            'length':length,'initial_speed':v0,'distance':distance,'arc_parameter':spatial,
            'curvature':curvature,'tangential_acceleration':a}

def project(points,frame):
    basis=np.array(M.camera_basis(frame));q=(np.asarray(points)-M.LOCATION)@basis.T;f=1920*42/36
    return np.c_[540+f*q[:,0]/q[:,2],960-f*q[:,1]/q[:,2]]

def state(frame,q):
    s=states(q,[frame]);return {'position':np.r_[s['positions'][0],0.],
               'yaw':s['yaw'][0],'steer':s['steer'][0],'travel':.72+s['distance'][0]}

def residual(q):
    rows=[]
    for f in FRAMES:
        s=state(f,q);pins=P.world_pins(s)
        for name,row in OBS[int(f)].items():
            if not(name.endswith('_cap')or name.endswith('_ground')):continue
            error=(project([pins[name]],f)[0]-row['pixel'])/row['measurement_bound_px']
            if f in (512,518)and name.startswith('front'):rows.append(error[0])
            else:rows.extend(error)
    # The roof is a physical non-plate scale/depth witness, not a fixed corner.
    s=state(522,q);roof=project(P.rotate(ROOF,s['yaw'])+s['position'],522)
    rows.append((roof[:,1].min()-926)/4)
    # The occluded final orientation is weak prior only.
    rows.append((q[9]-1.1074)/.3*.25)
    return np.array(rows)

def constraints(q,accel_limit):
    s=states(q,PHYSICAL_FRAMES)
    # Keep route monotone along street, bound yaw dynamics and intentional
    # rear slip. No wheel is asserted no-slip or fitted by scaling its axle.
    values=[q[1]-q[3]-1.,q[3]-q[5]-1.]
    values.extend((s['speed']-.5)/10)
    values.extend((35.-s['speed'])/10)
    values.extend((accel_limit-np.linalg.norm(s['acceleration'],axis=1))/accel_limit)
    values.extend((BODYYAW_ACCEL_LIMIT-np.abs(s['yaw_acc']))/BODYYAW_ACCEL_LIMIT)
    values.extend(((SLIP_LIMIT-np.abs(s['rear_slip']))/SLIP_LIMIT).ravel())
    return np.array(values)

def fit(accel_limit=12.,initial=None,maxiter=350):
    # Initial velocity is solved from length/constant tangential acceleration;
    # it is never assumed zero. The whole route's shape and end depth are free.
    initial=np.array(initial if initial is not None else[-.3,-5.,-7.,-14.,-8.,-25.,5.,-.5,-.7,.7])
    bounds=[(-8,3),(-15,-1),(-20,1),(-35,-5),(-16,1),(-45,-14),(-10,12),(-2.5,1),(-2.5,2),(.25,1.5)]
    tick=time.time()
    result=minimize(lambda q:float(residual(q)@residual(q)),initial,method='SLSQP',bounds=bounds,
                    constraints=[{'type':'ineq','fun':lambda q:constraints(q,accel_limit)}],
                    options={'maxiter':maxiter,'ftol':1.e-8,'disp':False})
    q=result.x;dense=states(q,np.linspace(500,533,1057));rows=[]
    for f in (500,504,508,512,515,518,522,526,530,533):
        s=state(f,q);pins=P.world_pins(s);features={}
        for name,obs in OBS.get(f,{}).items():
            uv=project([pins[name]],f)[0];features[name]={'source':obs['pixel'],'predicted':uv.tolist(),
                 'error_px':(uv-obs['pixel']).tolist(),'bound':obs['measurement_bound_px'],
                 'used':name.endswith('_cap')or name.endswith('_ground')}
        roof=project(P.rotate(ROOF,s['yaw'])+s['position'],f)[:,1].min()
        rows.append({'frame':f,'position':s['position'].tolist(),'yaw':s['yaw'],'steer':s['steer'],
             'features':features,'roof_y':float(roof),'roof_error':float(roof-SOURCE_ROOF[f][0])if f in SOURCE_ROOF else None})
    return {'schema':'S23_BOUNDED_BEZIER_ARCLENGTH_EXPERIMENT','approved':False,'status':'REJECTED_SOURCE_RESIDUALS_DYNAMICS_TRADEOFF_ONLY',
            'acceleration_limit_m_per_s2':accel_limit,'yaw_acceleration_limit_rad_per_s2':BODYYAW_ACCEL_LIMIT,
            'rear_slip_bound_degrees':math.degrees(SLIP_LIMIT),'parameters':q.tolist(),'success':bool(result.success),
            'solver_message':str(result.message),'iterations':int(result.nit),'seconds':time.time()-tick,
            'objective':float(result.fun),'min_constraint':float(constraints(q,accel_limit).min()),
            'initial_speed_m_per_s':float(dense['initial_speed']),'length_m':float(dense['length']),
            'peak_speed_m_per_s':float(dense['speed'].max()),
            'peak_acceleration_m_per_s2':float(np.linalg.norm(dense['acceleration'],axis=1).max()),
            'peak_yaw_acceleration_rad_per_s2':float(np.abs(dense['yaw_acc']).max()),
            'peak_rear_slip_degrees':float(np.degrees(np.abs(dense['rear_slip']).max())),
            'rows':rows}

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--limit',type=float,default=12.);parser.add_argument('--initial-json');args=parser.parse_args()
    initial=json.loads(Path(args.initial_json).read_text())['parameters']if args.initial_json else None
    result=fit(args.limit,initial)
    path=Path(__file__).parent/('V01_R12_S23_BOUNDED_ARC_%02d.json'%round(args.limit));path.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items()if k!='rows'},indent=2))
    print('holds',[(r['frame'],r['roof_error'], {n:x['error_px']for n,x in r['features'].items()if n.endswith('_cap')or n.endswith('_ground')})for r in result['rows']])
