"""One changed-representation, constant-principal-axis door hypothesis.

Pure geometry only. No Blender, mesh changes, render, production hook or source
raster. The early door may spin around its fixed inferred thin-surface long
principal axis while its centroid follows one ballistic trajectory. This is
not a search over hidden bounces, opacity or multiple identities.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from car_references.qa.debris_door_r14 import fit_early_door_once as prior

FPS = 24.0
ANCHOR = 572.0
G = np.array((0., 0., -9.81))
PALE = {
    571: {'points': [[906,110],[911,143],[928,178],[946,218],
                      [970,264],[995,311],[1022,358],[1048,398]],
          'sigma': 15.,
          'identity': 'Conditional continuation into572; exterior left/bottom pale edge, not red/beige seam'},
    573: {'points': [[290,132],[323,159],[366,188],[408,212],
                      [449,230],[486,245],[520,255]],
          'sigma': 18.,
          'identity': 'Pale lower outline under housing; haze/black lower strip make exact boundary uncertain'},
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def border_segments(item):
    # Weld coincident source positions only for topological QA. The original
    # mesh is never edited; UV seams must not become false silhouette curves.
    points = item['vertices']; faces = item['faces']
    used, inverse = np.unique(np.round(points, 7), axis=0, return_inverse=True)
    faces = inverse[faces]
    edges = np.sort(np.concatenate((faces[:,[0,1]], faces[:,[1,2]], faces[:,[2,0]])), axis=1)
    edges, counts = np.unique(edges, axis=0, return_counts=True)
    return used[edges[counts == 1]]


def segment_distances(segments, observed):
    a=segments[:,0];edge=segments[:,1]-a
    q=np.asarray(observed)[:,None,:]-a[None,:,:]
    t=np.clip(np.sum(q*edge[None,:,:],axis=2)/np.maximum(np.sum(edge*edge,axis=1),1e-12),0.,1.)
    near=a[None,:,:]+t[:,:,None]*edge[None,:,:]
    return np.sqrt(np.min(np.sum((np.asarray(observed)[:,None,:]-near)**2,axis=2),axis=1))


def project(points,frame):
    b=prior.asset.camera.camera_basis(frame);d=points-np.asarray(b['origin'])
    z=d@b['forward'];safe=np.maximum(z,.2)
    return np.column_stack((540+b['focal_pixels']*(d@b['right'])/safe,
                            960-b['focal_pixels']*(d@b['up'])/safe)),z


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--asset',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    selected,records,mirror,centre=prior.geometry(args.asset)
    triangles=np.concatenate([x['vertices'][x['faces']] for x in selected])
    area=np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]),axis=1)*.5
    v=triangles-centre;s=v.sum(axis=1)
    covariance=(np.einsum('ti,tj,t->ij',s,s,area)+np.einsum('tvi,tvj,t->ij',v,v,area))/(12*area.sum())
    eigenvalues,axes=np.linalg.eigh(covariance);axis=axes[:,-1]*np.sign(axes[1,-1])
    mc=(mirror.min(0)+mirror.max(0))*.5;arm=mc-centre
    radius=float(np.linalg.norm(arm-axis*(arm@axis)))
    old_path=Path(prior.__file__).with_name('EARLY_DOOR_SINGLE_FIT_R14.json')
    old=json.loads(old_path.read_text())
    old_r=Rotation.from_quat(old['trajectory']['orientation_xyzw_anchor'])
    perpendicular=arm-axis*(arm@axis)
    phase=float(np.arctan2(old_r.apply(np.cross(axis,perpendicular))[0],old_r.apply(perpendicular)[0]))
    initial_r=old_r*Rotation.from_rotvec(axis*phase)
    all_vertices=np.concatenate([x['vertices'][np.unique(x['faces'])] for x in selected])
    skin=next(x for x in selected if x['role']=='red_door_source' and len(x['faces'])==231)
    skin_vertices=skin['vertices'][np.unique(skin['faces'])]
    inner=next(x for x in selected if x['role']=='inner_trim')
    segments=border_segments(inner)
    # u,v,forward depth at572; quaternion-anchor rotvec correction; constant
    # COM velocity; constant long-principal-axis angular speed in rad/s.
    x0=np.array([915.,170.,2.8,0.,0.,0.,.5,0.,4.7,24*np.pi])
    lower=np.array([850.,100.,2.1,-1.6,-1.6,-1.6,-4.,0.,-6.,32.])
    upper=np.array([980.,240.,5.2,1.6,1.6,1.6,8.,22.,8.,96.])

    def state(x):
        r=Rotation.from_rotvec(x[3:6])*initial_r
        c=prior.ray_point(*x[:3],572)-r.apply(arm)
        return c,r,x[6:9],x[9]

    def at(x,frame):
        c,r,velocity,omega=state(x);t=(float(frame)-ANCHOR)/FPS
        return c+velocity*t+.5*G*t*t,r*Rotation.from_rotvec(axis*omega*t)

    def place(points,x,frame):
        c,r=at(x,frame);return r.apply(points-centre)+c

    def residual(x):
        values=[]
        for f in (572,573):
            pp,_=project(place(mirror,x,f),f);o=prior.OBS[f]
            values.extend(prior.hull_distances(pp,o['clear'])/o['clear_sigma'])
            values.extend(prior.hull_distances(pp,o['hazy'])/o['hazy_sigma'])
            values.extend((np.r_[pp.min(0),pp.max(0)]-o['box'])/o['box_sigma'])
        for f,o in PALE.items():
            pp,_=project(place(segments.reshape(-1,3),x,f),f)
            values.extend(segment_distances(pp.reshape(-1,2,2),o['points'])/o['sigma'])
        # Finite continuous trajectory guards; no source-derived occlusion
        # masks. Late-panel pixels are deliberately not optimizer targets.
        for f in (571,574,578,584,590):
            ww=place(all_vertices,x,f);_,depth=project(ww,f)
            values.append(max(0.,.6-float(depth.min()))*10.)
            c,_=at(x,f);values.append(max(0.,.45-float(c[2]))*3.)
        values.extend(x[3:6]/1.6*.10)
        values.append(max(0.,float(np.linalg.norm(x[6:9]))-25.)/5.)
        return np.asarray(values)

    args.output.parent.mkdir(parents=True,exist_ok=True)
    declaration={'single_start':True,'no_optimizer_multistart':True,'fixed_axis':axis.tolist(),
      'parameters':'u572,v572,depth572,anchor_delta_rotvec_xyz,velocity_world_xyz,omega_body_axis',
      'initial':x0.tolist(),'lower':lower.tolist(),'upper':upper.tolist(),'maximum_nfev':160,
      'method':'Constant quaternion exponential about one inferred principal axis plus ballistic COM',
      'explicit_branch_scope':'COM X velocity -4..8 and Y0..22m/s tests a bounded alternative to old -20m/s leftward drift; not a universal impossibility search',
      'pale_boundary_uncertainty':PALE,'late584plus_fitted':False,'visibility575579_fitted':False}
    declaration_path=args.output.with_name('PREDECLARED_SINGLE_BRANCH.json')
    if declaration_path.exists() or args.output.exists():
        raise RuntimeError('One-shot diagnostic already exists; do not silently rerun/refit')
    declaration_path.write_text(json.dumps(declaration,indent=2)+'\n')
    start=time.monotonic()
    solution=least_squares(residual,x0,bounds=(lower,upper),loss='soft_l1',f_scale=1.,
      max_nfev=160,ftol=1e-8,xtol=1e-8,gtol=1e-8,
      x_scale=np.array([50.,50.,1.,.7,.7,.7,5.,8.,5.,30.]))
    x=solution.x;c0,r0,velocity,omega=state(x);frames={}
    for f in range(570,591):
        c,r=at(x,f);world=place(all_vertices,x,f);pp,depth=project(world,f)
        mp,_=project(place(mirror,x,f),f);sp,_=project(place(skin_vertices,x,f),f)
        ip,_=project(place(segments.reshape(-1,3),x,f),f)
        row={'centroid_world_m':c.tolist(),'orientation_xyzw':r.as_quat().tolist(),
             'whole_bbox_px':np.r_[pp.min(0),pp.max(0)].tolist(),
             'mirror_bbox_px':np.r_[mp.min(0),mp.max(0)].tolist(),
             'skin_bbox_px':np.r_[sp.min(0),sp.max(0)].tolist(),
             'minimum_camera_depth_m':float(depth.min()),'minimum_vertex_world_z':float(world[:,2].min())}
        if f in prior.OBS:row['housing_clear_residual_px']=prior.hull_distances(mp,prior.OBS[f]['clear']).tolist()
        if f in PALE:row['pale_boundary_residual_px']=segment_distances(ip.reshape(-1,2,2),PALE[f]['points']).tolist()
        frames[str(f)]=row
    output={'schema':'S24_DOOR_SINGLE_FAST_LONG_AXIS_BRANCH_R15','status':'NUMERIC_ONLY_REQUIRES_HOLDOUT_REVIEW',
      'asset_sha256':sha(args.asset),'camera_sha256':sha(prior.asset.camera.__file__),
      'fit_script_sha256':sha(__file__),'old_fit_sha256':sha(old_path),'declaration_sha256':sha(declaration_path),
      'mesh_changed':False,'scale_changed':False,'camera_changed':False,'local_Blender':False,
      'principal_axis_body':axis.tolist(),'centroid_body':centre.tolist(),'mirror_arm_body':arm.tolist(),
      'mirror_axis_radius_m':radius,'maximum_fixed_axis_mirror_sweep_m':2*radius,
      'specific_axis_moment_m2':float(np.trace(covariance)-axis@covariance@axis),
      'specific_rotational_energy_J_kg':float(.5*(np.trace(covariance)-axis@covariance@axis)*omega**2),
      'uniform_triangle_area_mass_distribution_is_inference':True,
      'fit':{'nfev':solution.nfev,'max_nfev':160,'success':bool(solution.success),'message':str(solution.message),
             'cost':float(solution.cost),'elapsed_seconds':time.monotonic()-start,'solution':x.tolist(),
             'initial_RMS':float(np.sqrt(np.mean(residual(x0)**2))),
             'solution_RMS':float(np.sqrt(np.mean(residual(x)**2))),
             'active_bounds':solution.active_mask.tolist()},
      'trajectory':{'anchor_frame':572,'fps':24,'centroid_world_anchor_m':c0.tolist(),
        'orientation_xyzw_anchor':r0.as_quat().tolist(),'velocity_world_anchor_m_s':velocity.tolist(),
        'angular_speed_rad_s':float(omega),'angular_increment_rad_per_frame':float(omega/24),
        'fixed_body_principal_axis':axis.tolist(),'gravity_world_m_s2':G.tolist()},
      'frames':frames,'activation':False,'render_requested':False,'visual_pass':False,'motion_pass':False,
      'limits':['One bounded fixed-axis branch only, not exclusion of every torque-driven/C1 path.',
        'Pale source witnesses are uncertain contour evidence, not exact vertex correspondences.',
        'The separate lower-right red region at573 is excluded from the fitted identity.',
        'No late identity or full-shot physical launch/landing continuity is assumed.',
        'No source raster is consumed by production; no source mesh/material/UV/scale was changed.']}
    args.output.write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps({'nfev':solution.nfev,'success':bool(solution.success),'rms':output['fit']['solution_RMS'],
      'velocity':velocity.tolist(),'omega':float(omega),'seconds':output['fit']['elapsed_seconds']}))


if __name__=='__main__':
    main()
