"""One changed late-front rigid-pose solve. No Blender or production activation.

Physical clock is explicitly one second per source second for this candidate.
Translation and one SO(3) exponential chart use cubic C2 splines. The final
three controls are a geometry-derived stable rest, not independent frame fits.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time
import numpy as np
from scipy.interpolate import BSpline
from scipy.optimize import least_squares, nnls
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(REPO))
from car_references.video01.reaction_context_refinement import camera_basis
from car_references.qa.debris_r13.front_aero_r03_geometry import read_geometry

HERE = Path(__file__).resolve().parent
DATA = HERE/'FRONT_AERO_R03_DATASET.json'
ORIGIN = np.array([2.1,3.2,.14])
PIVOT = np.array([-.00003606081008911133,-1.5167762339115143,.7347226440906525])
KNOT_FRAMES = np.array([587]*4+[590,593,596,598,601]+[606]*4,float)
KNOTS = (KNOT_FRAMES-587)/24
DEGREE = 3
R593 = Rotation.from_euler('xyz',[29.638180864197437,25.267660408606893,80.61737544846056],degrees=True)
OLD_COM = np.array([-.00010653066228960854,-1.63021349261821,.8192991832681851])


def hash_file(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def skew(v):
    v=np.asarray(v);out=np.zeros(v.shape[:-1]+(3,3))
    out[...,0,1]=-v[...,2];out[...,0,2]=v[...,1]
    out[...,1,0]=v[...,2];out[...,1,2]=-v[...,0]
    out[...,2,0]=-v[...,1];out[...,2,1]=v[...,0]
    return out


def angular(r,rd,rdd):
    theta=np.linalg.norm(r,axis=1);t=np.maximum(theta,1e-7)
    A=(1-np.cos(t))/t**2;B=(t-np.sin(t))/t**3
    Ap=np.sin(t)/t**2-2*(1-np.cos(t))/t**3
    Bp=(1-np.cos(t))/t**3-3*(t-np.sin(t))/t**4
    tiny=theta<1e-3
    A[tiny]=.5-theta[tiny]**2/24+theta[tiny]**4/720
    B[tiny]=1/6-theta[tiny]**2/120+theta[tiny]**4/5040
    Ap[tiny]=-theta[tiny]/12+theta[tiny]**3/180
    Bp[tiny]=-theta[tiny]/60+theta[tiny]**3/1260
    td=np.sum(r*rd,axis=1)/t;K=skew(r);Kd=skew(rd);K2=K@K
    J=np.eye(3)-A[:,None,None]*K+B[:,None,None]*K2
    Jd=-(Ap*td)[:,None,None]*K-A[:,None,None]*Kd+(Bp*td)[:,None,None]*K2+B[:,None,None]*(Kd@K+K@Kd)
    return np.einsum('nij,nj->ni',J,rd),np.einsum('nij,nj->ni',J,rdd)+np.einsum('nij,nj->ni',Jd,rd)


def segment_distance(points,segments):
    a=segments[:,0];delta=segments[:,1]-a
    u=np.clip(np.einsum('nsi,si->ns',points[:,None]-a,delta)/np.maximum(np.sum(delta*delta,axis=1),1e-14),0,1)
    closest=a[None]+u[:,:,None]*delta
    return np.sqrt(np.sum((points[:,None]-closest)**2,axis=2).min(1))


class Model:
    def __init__(self,asset):
        self.data=json.loads(DATA.read_text());self.g=read_geometry(asset)
        if hash_file(REPO/'car_references/video01/reaction_context_refinement.py')!=self.data['source_camera_sha256']:
            raise ValueError('Camera source changed')
        self.com=self.g['com'];self.mass=self.g['mass_kg'];self.I=self.g['inertia']
        self.hull=self.g['vertices'][ConvexHull(self.g['vertices']).vertices]-self.com
        self.pins={k:v-self.com for k,v in self.g['pins'].items()}
        self.boundary=self.g['body_boundary']-self.com
        self.frames=np.array(sorted(int(f) for f,v in self.data['frames'].items() if v['role']=='fit'))
        self.physics_frames=np.linspace(587,606,77)
        self.bs=BSpline(KNOTS,np.eye(9),3,extrapolate=False)
        self.rest=self.stable_rest()
        self.rest_r=(R593.inv()*self.rest['rotation']).as_rotvec()
        self.centers=np.array([self.rest['center']]*3)
        self.rotvecs=np.array([self.rest_r]*3)

    def stable_rest(self):
        """Nearest actual stable convex support facet, finite enumeration only."""
        v=self.g['vertices']-self.com;h=ConvexHull(v)
        old=Rotation.from_euler('xyz',[-13.440098050,1.309210880,-75.789321140],degrees=True)
        candidates=[]
        for eq,ids in zip(h.equations,h.simplices):
            normal,d=eq[:3],eq[3];tri=v[ids];point=-d*normal
            bary=np.linalg.lstsq(np.column_stack([tri[1]-tri[0],tri[2]-tri[0]]),point-tri[0],rcond=None)[0]
            weights=np.r_[1-bary.sum(),bary]
            if weights.min() < -1e-6: continue
            current=old.apply(normal);target=np.array([0.,0.,-1.]);axis=np.cross(current,target)
            angle=np.arccos(np.clip(current@target,-1,1))
            rr=Rotation.from_rotvec(axis/(np.linalg.norm(axis)+1e-30)*angle)*old
            candidates.append((angle,rr,d,ids,weights))
        angle,rr,d,ids,weights=min(candidates,key=lambda x:x[0])
        old_center=ORIGIN+[1.791018586,1.479065970,.080415817]+old.apply(self.com-PIVOT)
        center=old_center.copy();center[2]=.14-d
        return {'center':center,'rotation':rr,'source_vertex_indices':ids.tolist(),
            'static_load_barycentrics':weights.tolist(),'normal_alignment_degrees':float(np.degrees(angle)),
            'old_center':old_center,'support_plane_car_normal':(-rr.inv().apply([0,0,1])).tolist(),
            'gap_m':float((rr.apply(v)+center)[:,2].min()-.14)}

    def controls(self,q):
        q=np.asarray(q).reshape(2,6,3)
        return np.concatenate([q[0],self.centers]),np.concatenate([q[1],self.rotvecs])

    def state(self,q,frames):
        frames=np.asarray(frames,float);times=(frames-587)/24
        b=self.bs(times);bd=self.bs(times,1);bdd=self.bs(times,2)
        c,r=self.controls(q);center=b@c;velocity=bd@c;acc=bdd@c
        rv=b@r;rd=bd@r;rdd=bdd@r;rotation=(R593*Rotation.from_rotvec(rv)).as_matrix()
        omega,alpha=angular(rv,rd,rdd)
        return center,velocity,acc,rotation,omega,alpha

    def project(self,local,frame,center,rotation):
        world=np.asarray(local)@rotation.T+center;c=camera_basis(frame)
        rel=world-c['origin'];depth=rel@c['forward'];denom=np.maximum(depth,.05)
        return np.c_[540+rel@c['right']*c['focal_pixels']/denom,
                     960-rel@c['up']*c['focal_pixels']/denom],depth

    def component(self,name,frame,center,rotation):
        p=self.g['groups']['Object_53']['points'];sign=-1 if name=='kidney_negative' else 1
        uv,_=self.project(p[p[:,0]*sign>0]-self.com,frame,center,rotation)
        return uv[ConvexHull(uv).vertices]

    def physics(self,q,frames=None):
        frames=self.physics_frames if frames is None else np.asarray(frames,float)
        C,V,A,R,W,AL=self.state(q,frames)
        force=self.mass*(A-[0,0,-9.81]);tau_b=AL@self.I.T+np.cross(W,W@self.I.T)
        tau=np.einsum('nij,nj->ni',R,tau_b)
        world_rel=np.einsum('nij,vj->nvi',R,self.hull)
        world_z=world_rel[:,:,2]+C[:,None,2];minz=world_z.min(1)
        quad=self.g['aero_quadrature'];quad_velocity_body=np.einsum('nji,nj->ni',R,V)[:,None]+np.cross(W[:,None],quad)
        speed2=np.sum(quad_velocity_body**2,axis=2)
        capacity=.5*1.225*1.8*self.g['area_m2']*speed2.mean(1)
        torque_capacity=.5*1.225*1.8*self.g['area_m2']*(speed2*np.linalg.norm(quad,axis=1)).mean(1)
        aero_f=force.copy();aero_t=tau.copy();ground=[]
        for i,frame in enumerate(frames):
            # Ground force only at actual geometric touch (10 micrometre
            # numerical equality tolerance), never at a positive centimetre gap.
            contacts=np.flatnonzero(world_z[i] <= .14001) if frame>=597.5 else np.array([],int)
            item={'active':False,'contact_points_world_m':[],'normal_world':[0.,0.,1.],
                  'min_gap_m':float(minz[i]-.14),'force_world_N':[0.,0.,0.],
                  'torque_world_Nm':[0.,0.,0.]}
            if len(contacts):
                points=world_rel[i,contacts];generators=[];records=[]
                for point in points:
                    for direction in [[.7,0,1],[-.7,0,1],[0,.7,1],[0,-.7,1]]:
                        d=np.array(direction,float)
                        generators.append(np.r_[d,np.cross(point,d)/self.g['radius_m']]);records.append((point,d))
                matrix=np.array(generators).T;target=np.r_[force[i],tau[i]/self.g['radius_m']]
                # Positive normal forces and a conservative friction pyramid.
                # This is a finite force allocation, not another pose fit.
                loads,_=nnls(matrix,target,maxiter=6*matrix.shape[1])
                scale=min(1.,2500./max(float(loads.sum()),1e-12));loads*=scale
                wrench=matrix@loads;gf=wrench[:3];gt=wrench[3:]*self.g['radius_m']
                aero_f[i]-=gf;aero_t[i]-=gt
                item.update(active=True,contact_points_world_m=(points+C[i]).tolist(),
                    force_world_N=gf.tolist(),torque_world_Nm=gt.tolist(),
                    normal_force_N=float(gf[2]),positive_generator_loads_N=loads.tolist())
            ground.append(item)
        omega_world=np.einsum('nij,nj->ni',R,W)
        aero_power=np.sum(aero_f*V,axis=1)+np.sum(aero_t*omega_world,axis=1)
        return {'frames':frames,'center':C,'velocity':V,'acceleration':A,'rotation':R,'omega_body':W,
            'alpha_body':AL,'required_force_N':force,'required_torque_body_Nm':tau_b,
            'aero_force_world_N':aero_f,'aero_torque_world_Nm':aero_t,'aero_power_W':aero_power,
            'force_capacity_N':capacity,'torque_capacity_Nm':torque_capacity,
            'min_z_m':minz,'ground':ground}

    def residual(self,q):
        out=[];C,V,A,R,W,AL=self.state(q,self.frames);poses={int(f):(c,r) for f,c,r in zip(self.frames,C,R)}
        for row in self.data['semantic_points']:
            f=row['frame'];c,r=poses[f];uv,_=self.project([self.pins[row['feature']]],f,c,r)
            out.extend(((uv[0]-row['pixel'])/row['uncertainty_px']).tolist())
        for fs,row in self.data['frames'].items():
            if row['role']!='fit':continue
            f=int(fs);c,r=poses[f]
            uv,_=self.project(self.boundary.reshape(-1,3),f,c,r)
            dist=segment_distance(np.asarray(row['body_boundary_samples_px'],float),uv.reshape(-1,2,2))
            out.extend(dist/row['body_edge_uncertainty_px'])
        for row in self.data['component_curves']:
            f=row['frame'];c,r=poses[f];h=self.component(row['component'],f,c,r)
            seg=np.stack([h,np.roll(h,-1,axis=0)],axis=1)
            out.extend(segment_distance(np.asarray(row['points_px'],float),seg)/row['uncertainty_px'])
        p=self.physics(q)
        # Necessary conservative air-wrench bounds and passivity. These are
        # never called a recovered aerodynamic solution or a sufficient proof.
        fn=np.linalg.norm(p['aero_force_world_N'],axis=1);tn=np.linalg.norm(p['aero_torque_world_Nm'],axis=1)
        out.extend(np.maximum(0,fn-p['force_capacity_N'])/25.)
        out.extend(np.maximum(0,tn-p['torque_capacity_Nm'])/12.)
        out.extend(np.maximum(0,p['aero_power_W'])/150.)
        out.extend(np.maximum(0,.139-p['min_z_m'])/.002)
        # A gentle low-jerk prior is physical regularity, not extra source data.
        out.extend(np.diff(p['acceleration'],axis=0).ravel()/60.)
        out.extend(np.diff(p['alpha_body'],axis=0).ravel()/200.)
        return np.asarray(out)

    def initial(self):
        # Control-point sampling at Greville abscissae is a bounded initial
        # curve. Do not invert an ill-conditioned sparse interpolation matrix
        # and clip its oscillating controls into a physically false seed.
        t=np.array([np.mean(KNOT_FRAMES[i+1:i+4]) for i in range(6)])
        r598=Rotation.from_euler('xyz',[-13.133591580,26.847472590,-52.490852110],degrees=True)
        c593=np.array([2.9382863740555645,1.5187822394467156,2.354874434043814])+R593.apply(self.com-OLD_COM)
        c598=ORIGIN+[1.483145558,.141428206,.416715972]+r598.apply(self.com-PIVOT)
        dt=5/24;vel=(c598-c593)/dt-[0,0,-.5*9.81*dt]
        centers=[];rotvecs=[];r598v=(R593.inv()*r598).as_rotvec()
        for f in t:
            if f<=598:
                s=(f-593)/24;centers.append(c593+vel*s+[0,0,-.5*9.81*s*s])
                rotvecs.append(r598v*max(0,(f-593)/5))
            else:
                blend=min(1,(f-598)/4);centers.append(c598*(1-blend)+self.rest['center']*blend)
                rotvecs.append(r598v*(1-blend)+self.rest_r*blend)
        q=np.r_[np.asarray(centers).ravel(),np.asarray(rotvecs).ravel()]
        lo=np.r_[np.tile([.2,-3.,.05],6),np.tile([-2.6,-2.6,-3.1],6)]
        hi=np.r_[np.tile([6.,9.,7.],6),np.tile([2.6,2.6,2.6],6)]
        return np.clip(q,lo+1e-7,hi-1e-7),lo,hi


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--asset',required=True);parser.add_argument('--work',required=True)
    parser.add_argument('--solve',action='store_true');args=parser.parse_args()
    model=Model(args.asset);work=Path(args.work);work.mkdir(parents=True,exist_ok=True)
    q0,lo,hi=model.initial();initial={'schema':'S24_FRONT_AERO_R03_INITIALIZER','dataset_sha256':hash_file(DATA),
        'script_sha256':hash_file(__file__),'geometry_script_sha256':hash_file(Path(__file__).with_name('front_aero_r03_geometry.py')),
        'q0':q0.tolist(),'lower':lo.tolist(),'upper':hi.tolist(),'knots_frames':KNOT_FRAMES.tolist(),
        'component_masses_kg':model.g['component_masses_kg'],'com_car_m':model.com.tolist(),'inertia_kg_m2':model.I.tolist(),
        'rest':{k:(v.tolist() if isinstance(v,np.ndarray) else v.as_matrix().tolist() if isinstance(v,Rotation) else v) for k,v in model.rest.items()},
        'optimizer_runs':0,'maximum_nfev':85}
    if not args.solve:
        (work/'INITIALIZER_REVIEW.json').write_text(json.dumps(initial,indent=2)+'\n')
        print(json.dumps({'rest':initial['rest'],'q0_residual_rms':float(np.sqrt(np.mean(model.residual(q0)**2))),'optimizer_runs':0},indent=2));return
    lock=work/'ONE_SOLVE_STARTED.json'
    with lock.open('x') as f:json.dump(initial,f,indent=2);f.write('\n')
    # Save before any report or nonlinear work; no result can be lost to a
    # later report exception. A second invocation cannot overwrite this run.
    np.save(work/'q0.npy',q0);start=time.monotonic();calls=0;best=(float('inf'),q0.copy())
    def fun(q):
        nonlocal calls,best
        calls+=1;r=model.residual(q)
        score=float(r@r)
        if score<best[0]:best=(score,q.copy())
        if calls%150==0:
            (work/'RUNNING_BEST_CHECKPOINT.json').write_text(json.dumps({'q0':q0.tolist(),'q_best':best[1].tolist(),'sum_squared_residual':best[0],'residual_calls':calls,'elapsed_seconds':time.monotonic()-start})+'\n')
            print('residual_calls',calls,'RMS',float(np.sqrt(np.mean(r*r))),'elapsed_s',round(time.monotonic()-start,2),flush=True)
        return r
    result=least_squares(fun,q0,bounds=(lo,hi),max_nfev=85,diff_step=2e-5,
        x_scale=np.r_[np.tile([1.,2.,1.],6),np.ones(18)],ftol=1e-6,xtol=1e-6,gtol=1e-6)
    np.save(work/'q_result.npy',result.x)
    checkpoint=dict(initial,optimizer_runs=1,q_result=result.x.tolist(),result_cost=float(result.cost),
        status=int(result.status),message=str(result.message),nfev=int(result.nfev),njev=int(result.njev or 0),
        residual_calls=calls,elapsed_seconds=time.monotonic()-start)
    (work/'ONE_SOLVE_RESULT.json').write_text(json.dumps(checkpoint,indent=2)+'\n')
    print(json.dumps({k:checkpoint[k] for k in ['status','message','nfev','residual_calls','elapsed_seconds','result_cost']},indent=2),flush=True)


if __name__=='__main__':main()
