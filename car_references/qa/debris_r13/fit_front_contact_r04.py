"""Changed contact-mode parameterization; one bounded semantic pose solve.

The reviewed F593 and F598 rigid poses are hard linear constraints in the
SO(3) chart and COM splines. They cannot be displaced by physics weights.
At F599 the actual licensed rear-right corner reaches the existing sidewalk;
the same corner then slides on that plane while the rigid fragment rotates.
No positive-gap force, size change, camera change, or hidden collider exists.
"""
from pathlib import Path
import argparse
import json
import time
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from .fit_front_aero_r03 import (Model as BaseModel, DATA, R593, OLD_COM,
    ORIGIN, PIVOT, KNOT_FRAMES, hash_file, segment_distance)

CONTACT_FRAME = 599.
MASS_SENSITIVITY_KG = (8.,12.,16.)


class Model(BaseModel):
    def __init__(self,asset):
        super().__init__(asset)
        seed,_,_=super().initial();sc,sr=super().controls(seed)
        r598=Rotation.from_euler('xyz',[-13.133591580,26.847472590,-52.490852110],degrees=True)
        self.anchors_c=np.array([
            np.array([2.9382863740555645,1.5187822394467156,2.354874434043814])+R593.apply(self.com-OLD_COM),
            ORIGIN+[1.483145558,.141428206,.416715972]+r598.apply(self.com-PIVOT)])
        self.anchors_r=np.array([[0.,0.,0.],(R593.inv()*r598).as_rotvec()])
        B=self.bs((np.array([593,598])-587)/24);A=B[:,:6];tail=B[:,6:].sum(1)
        self.A=A;self.N=np.linalg.svd(A,full_matrices=True)[2][2:].T
        projector=A.T@np.linalg.inv(A@A.T)
        self.base_c=sc[:6]+projector@(self.anchors_c-tail[:,None]*self.rest['center']-A@sc[:6])
        self.base_r=sr[:6]+projector@(self.anchors_r-tail[:,None]*self.rest_r-A@sr[:6])
        self.contact_car=self.pins['rear_right']

    def controls(self,q):
        z=np.asarray(q).reshape(2,4,3)
        return np.concatenate([self.base_c+self.N@z[0],self.centers]),np.concatenate([self.base_r+self.N@z[1],self.rotvecs])

    def _ground_z(self,R,W,AL):
        r=self.contact_car
        rp=np.einsum('nij,j->ni',R,r)
        vp=np.einsum('nij,nj->ni',R,np.cross(W,r))
        ap=np.einsum('nij,nj->ni',R,np.cross(AL,r)+np.cross(W,np.cross(W,r)))
        return .14-rp[:,2],-vp[:,2],-ap[:,2]

    def state(self,q,frames):
        frames=np.asarray(frames,float)
        C,V,A,R,W,AL=BaseModel.state(self,q,frames)
        # Contact is a geometric mode, not an external force enabled by a
        # near-ground threshold. A quintic correction joins the last airborne
        # source anchor to the actual contact curve with matching position,
        # velocity and acceleration at both ends.
        cc,vv,aa,rr,ww,al=BaseModel.state(self,q,[CONTACT_FRAME])
        gz,gv,ga=self._ground_z(rr,ww,al)
        T=(CONTACT_FRAME-598)/24
        d0=gz[0]-cc[0,2];d1=gv[0]-vv[0,2];d2=ga[0]-aa[0,2]
        c3=10*d0-4*T*d1+.5*T*T*d2
        c4=-15*d0+7*T*d1-T*T*d2
        c5=6*d0-3*T*d1+.5*T*T*d2
        blend=(frames>598)&(frames<CONTACT_FRAME)
        u=(frames[blend]-598)/(CONTACT_FRAME-598)
        C[blend,2]+=c3*u**3+c4*u**4+c5*u**5
        V[blend,2]+=(3*c3*u**2+4*c4*u**3+5*c5*u**4)/T
        A[blend,2]+=(6*c3*u+12*c4*u**2+20*c5*u**3)/(T*T)
        ground=frames>=CONTACT_FRAME
        if np.any(ground):
            z,v,a=self._ground_z(R[ground],W[ground],AL[ground])
            C[ground,2]=z;V[ground,2]=v;A[ground,2]=a
        return C,V,A,R,W,AL

    def initial(self):
        q=np.zeros(24)
        bounds=np.r_[np.tile([.9,1.8,1.4],4),np.tile([.9,.9,1.2],4)]
        return q,-bounds,bounds

    def residual(self,q):
        out=[];C,V,A,R,W,AL=self.state(q,self.frames);poses={int(f):(c,r)for f,c,r in zip(self.frames,C,R)}
        for row in self.data['semantic_points']:
            f=row['frame'];c,r=poses[f];uv,_=self.project([self.pins[row['feature']]],f,c,r)
            out.extend((uv[0]-row['pixel'])/row['uncertainty_px'])
        for fs,row in self.data['frames'].items():
            if row['role']!='fit':continue
            f=int(fs);c,r=poses[f];uv,_=self.project(self.boundary.reshape(-1,3),f,c,r)
            out.extend(segment_distance(np.array(row['body_boundary_samples_px']),uv.reshape(-1,2,2))/row['body_edge_uncertainty_px'])
        for row in self.data['component_curves']:
            f=row['frame'];c,r=poses[f];h=self.component(row['component'],f,c,r)
            out.extend(segment_distance(np.array(row['points_px']),np.stack([h,np.roll(h,-1,axis=0)],axis=1))/row['uncertainty_px'])
        frames=np.linspace(587,606,153);C,V,A,R,W,AL=self.state(q,frames)
        z=np.einsum('nij,vj->nvi',R,self.hull)[:,:,2]+C[:,None,2]
        out.extend(np.maximum(0,.139999-z.min(1))/.001)
        # Broad, explicit regularity envelope. Wrench feasibility is audited
        # after fitting over 8/12/16kg, rather than letting a single invented
        # 12kg drag budget displace the independently observed rigid poses.
        air=frames<CONTACT_FRAME
        acc_limit=np.where(air,60.,200.)
        out.extend(np.maximum(0,np.linalg.norm(A,axis=1)-acc_limit)/20.)
        out.extend(np.maximum(0,np.linalg.norm(AL,axis=1)-250.)/80.)
        out.extend(np.maximum(0,np.linalg.norm(V,axis=1)-25.)/5.)
        out.extend(np.diff(A,axis=0).ravel()/150.)
        out.extend(np.diff(AL,axis=0).ravel()/500.)
        return np.asarray(out)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--asset',required=True);parser.add_argument('--work',required=True)
    parser.add_argument('--solve',action='store_true');args=parser.parse_args();m=Model(args.asset)
    work=Path(args.work);work.mkdir(parents=True,exist_ok=True);q0,lo,hi=m.initial()
    c,r=m.controls(q0);C,_,_,R,_,_=m.state(q0,[593,598])
    anchor_error=float(np.max(np.abs(C-m.anchors_c)))
    rotation_error=float(np.max(np.abs(R-(R593*Rotation.from_rotvec(m.anchors_r)).as_matrix())))
    if max(anchor_error,rotation_error)>1e-10:raise RuntimeError('Hard semantic anchors moved')
    doc={'schema':'V01_S24_FRONT_CONTACT_MODE_R04_ONE_BOUNDED_SOLVE','dataset_sha256':hash_file(DATA),
        'script_sha256':hash_file(__file__),'q0':q0.tolist(),'lower':lo.tolist(),'upper':hi.tolist(),
        'q0_center_controls_m':c.tolist(),'q0_rotation_chart_controls_rad':r.tolist(),
        'nullspace_basis':m.N.tolist(),'base_center_controls_m':m.base_c.tolist(),'base_rotation_controls_rad':m.base_r.tolist(),
        'knots_frames':KNOT_FRAMES.tolist(),'rest_center_world_m':m.rest['center'].tolist(),
        'rest_rotation_matrix':m.rest['rotation'].as_matrix().tolist(),'rest_chart':m.rest_r.tolist(),
        'fixed_anchor_frames':[593,598],'fixed_anchor_centers_m':m.anchors_c.tolist(),
        'fixed_anchor_rotation_chart_rad':m.anchors_r.tolist(),
        'hard_anchor_max_position_error_m':anchor_error,'hard_anchor_max_rotation_matrix_error':rotation_error,
        'contact_frame_inferred':CONTACT_FRAME,'contact_source_vertex':{'object':'Object_12','source_vertex_index':1309,'car_xyz_m':(m.contact_car+m.com).tolist()},
        'ground_existing_object':'Sale sidewalk slab','ground_top_z_m':.14,
        'contact_plane_new_geometry':False,'contact_is_inferred_not_observed_in_crop':True,
        'physical_seconds_per_screen_second':1.,'mass_sensitivity_kg':list(MASS_SENSITIVITY_KG),
        'maximum_nfev':85,'optimizer_runs':0,'previous_rejected_method':'R03 had no contact until605.6 and displaced correct593/598 anchors under a fixed-mass force penalty.'}
    if not args.solve:
        (work/'R04_INITIALIZER_REVIEW.json').write_text(json.dumps(doc,indent=2)+'\n')
        print(json.dumps({'hard_anchor_position_error':anchor_error,'hard_anchor_rotation_error':rotation_error,
            'residual_rms':float(np.sqrt(np.mean(m.residual(q0)**2))),'optimizer_runs':0},indent=2));return
    with (work/'R04_ONE_SOLVE_STARTED.json').open('x')as f:json.dump(doc,f,indent=2);f.write('\n')
    np.save(work/'r04_q0.npy',q0);start=time.monotonic();calls=0;best=(float('inf'),q0.copy())
    def fun(q):
        nonlocal calls,best
        calls+=1;v=m.residual(q);cost=float(v@v)
        if cost<best[0]:best=(cost,q.copy())
        if calls%150==0:
            (work/'R04_RUNNING_CHECKPOINT.json').write_text(json.dumps({'q0':q0.tolist(),'q_best':best[1].tolist(),'sum_squared_residual':best[0],'residual_calls':calls})+'\n')
            print('residual_calls',calls,'RMS',float(np.sqrt(np.mean(v*v))),'elapsed_s',round(time.monotonic()-start,2),flush=True)
        return v
    result=least_squares(fun,q0,bounds=(lo,hi),max_nfev=85,diff_step=2e-5,
        x_scale=np.r_[np.tile([.5,1.,.8],4),np.ones(12)*.6],ftol=1e-6,xtol=1e-6,gtol=1e-6)
    np.save(work/'r04_q_result.npy',result.x)
    doc.update(optimizer_runs=1,q_result=result.x.tolist(),result_cost=float(result.cost),
        status=int(result.status),message=str(result.message),nfev=int(result.nfev),njev=int(result.njev or 0),
        residual_calls=calls,elapsed_seconds=time.monotonic()-start)
    (work/'R04_ONE_SOLVE_RESULT.json').write_text(json.dumps(doc,indent=2)+'\n')
    print(json.dumps({k:doc[k]for k in ['status','message','nfev','residual_calls','elapsed_seconds','result_cost']},indent=2),flush=True)


if __name__=='__main__':main()
