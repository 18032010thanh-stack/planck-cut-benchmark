"""One bounded, native-camera rigid-door fit; no Blender or image-based geometry.

Sparse source housing contours are image observations, never production pixels.
The selected licensed mesh is immutable. Hazy panel edges and later visibility
are held out because their semantic correspondence is not established.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

from car_references.qa.debris_r13 import audit_same_door_rigid_r13 as asset

FPS = 24.0
ANCHOR = 572.0
G = np.array([0., 0., -9.81])
PRIOR = Rotation.from_euler('xyz', [210.387283, 44.652738, 156.211235], degrees=True)
OBS = {
    572: {
        'clear': [[864,163],[861,192],[880,216],[903,232],[923,237],
                  [941,216],[952,190],[960,154],[946,115]],
        'clear_sigma': 9.,
        'hazy': [[925,103],[904,106],[885,124]], 'hazy_sigma': 15.,
        'box': [858., 103., 965., 240.], 'box_sigma': [10.,15.,10.,12.],
        'centre': [915.,170.], 'centre_sigma': 20.,
    },
    573: {
        'clear': [[402,135],[405,172],[435,188],[466,190],[484,169],[493,143]],
        'clear_sigma': 9.,
        'hazy': [[486,81],[454,58],[423,73]], 'hazy_sigma': 15.,
        'box': [400.,55.,496.,195.], 'box_sigma': [12.,25.,12.,15.],
        'centre': [450.,145.], 'centre_sigma': 20.,
    },
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def projected(points, frame):
    b = asset.camera.camera_basis(frame)
    rel = points - np.array(b['origin'])
    depth = rel @ b['forward']
    if np.any(depth <= .1):
        raise ValueError('Early door reached the camera/near plane')
    return np.column_stack((540 + b['focal_pixels'] * (rel @ b['right']) / depth,
                           960 - b['focal_pixels'] * (rel @ b['up']) / depth)), depth


def ray_point(u, v, depth, frame):
    b = asset.camera.camera_basis(frame)
    return np.array(b['origin']) + depth * (
        np.array(b['forward']) + (u - 540) / b['focal_pixels'] * np.array(b['right'])
        + (960 - v) / b['focal_pixels'] * np.array(b['up']))


def hull_distances(pixels, observations):
    hull = pixels[ConvexHull(pixels).vertices]
    a = hull
    edge = np.roll(hull, -1, axis=0) - a
    delta = np.asarray(observations)[:, None, :] - a[None, :, :]
    t = np.clip(np.sum(delta * edge[None, :, :], axis=2)
                / np.sum(edge * edge, axis=1)[None, :], 0., 1.)
    nearest = a[None, :, :] + t[:, :, None] * edge[None, :, :]
    return np.sqrt(np.min(np.sum((np.asarray(observations)[:, None, :] - nearest)**2,
                                axis=2), axis=1))


def geometry(path):
    parts, _ = asset.load_parts(path)
    selected, records, mirror = asset.exact_door(parts)
    triangles = np.concatenate([g['vertices'][g['faces']] for g in selected])
    area = np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0],
                                  triangles[:,2]-triangles[:,0]), axis=1) * .5
    # The actual mass distribution is unknown; this one fixed thin-surface
    # centroid is a documented inference. It is not the old animation pivot.
    centre = np.sum(triangles.mean(axis=1) * area[:,None], axis=0) / area.sum()
    return selected, records, mirror, centre


def trajectory(x, mirror_centre, centre):
    r0 = Rotation.from_rotvec(x[6:9]) * PRIOR
    delta = Rotation.from_rotvec(x[9:12])
    r1 = delta * r0
    m0 = ray_point(*x[:3], 572)
    m1 = ray_point(*x[3:6], 573)
    c0 = m0 - r0.apply(mirror_centre-centre)
    c1 = m1 - r1.apply(mirror_centre-centre)
    dt = 1/FPS
    velocity = (c1-c0-.5*G*dt*dt)/dt
    omega = x[9:12]*FPS
    return c0, velocity, r0, omega


def at_frame(state, frame):
    c0, velocity, r0, omega = state
    t = (float(frame)-ANCHOR)/FPS
    return c0+velocity*t+.5*G*t*t, Rotation.from_rotvec(omega*t)*r0


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--asset',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    selected,records,mirror,centre=geometry(args.asset)
    mc=(mirror.min(0)+mirror.max(0))*.5
    x0=np.array([915.,170.,4.3,450.,145.,4.3,0.,0.,0.,0.,0.,0.])
    lower=np.array([855.,110.,2.5,390.,85.,2.5,-1.,-1.,-1.,-.35,-.35,-.35])
    upper=np.array([975.,230.,6.,510.,205.,6.,1.,1.,1.,.35,.35,.35])

    def residual(x):
        state=trajectory(x,mc,centre)
        values=[]
        for f in (572,573):
            c,r=at_frame(state,f)
            pp,_=projected(r.apply(mirror-centre)+c,f)
            o=OBS[f]
            values.extend(hull_distances(pp,o['clear'])/o['clear_sigma'])
            values.extend(hull_distances(pp,o['hazy'])/o['hazy_sigma'])
            box=np.r_[pp.min(0),pp.max(0)]
            values.extend((box-o['box'])/o['box_sigma'])
            centroid,_=projected((r.apply(mc-centre)+c)[None,:],f)
            values.extend((centroid[0]-o['centre'])/o['centre_sigma']*.35)
        # Weak, explicit priors resolve underdetermined view/rotation; never
        # force the old world path or use later absent pixels as fit targets.
        values.extend(x[6:9]/.7*.20)
        values.extend(x[9:12]/.12*.20)
        values.extend((x[[2,5]]-4.3)*.1)
        values.append(max(0.,float(np.linalg.norm(state[1]))-35.)/10.)
        return np.array(values)

    start=time.monotonic()
    result=least_squares(residual,x0,bounds=(lower,upper),loss='soft_l1',f_scale=1.,
                         max_nfev=180,ftol=1e-9,xtol=1e-9,gtol=1e-9,
                         x_scale=np.array([50,50,1,50,50,1,.5,.5,.5,.2,.2,.2]))
    state=trajectory(result.x,mc,centre)
    _,constants=asset.constants();pivot=np.array(constants['DOOR_ANIMATION_PIVOT'])
    vertices=np.concatenate([g['vertices'][np.unique(g['faces'])] for g in selected])
    skin=next(g for g in selected if g['role']=='red_door_source' and len(g['faces'])==231)
    sv=skin['vertices'][np.unique(skin['faces'])]
    frames={}
    for f in range(571,585):
        c,r=at_frame(state,f);mw=r.apply(mirror-centre)+c;pp,depth=projected(mw,f)
        allp,alld=projected(r.apply(vertices-centre)+c,f)
        sp,_=projected(r.apply(sv-centre)+c,f)
        row={'centre_world_m':c.tolist(),'rotation_quaternion_xyzw':r.as_quat().tolist(),
             'native_pivot_position_relative_origin_m':(c+r.apply(pivot-centre)-asset.ORIGIN).tolist(),
             'native_rotation_xyz_degrees':r.as_euler('xyz',degrees=True).tolist(),
             'mirror_bbox_source_px':np.r_[pp.min(0),pp.max(0)].tolist(),
             'main_skin_bbox_source_px':np.r_[sp.min(0),sp.max(0)].tolist(),
             'whole_bbox_source_px':np.r_[allp.min(0),allp.max(0)].tolist(),
             'minimum_camera_forward_depth_m':float(alld.min()),
             'whole_mesh_world_z_min':float((r.apply(vertices-centre)+c)[:,2].min()),
             'completely_outside_horizontal_FOV':bool(allp[:,0].max()<0 or allp[:,0].min()>1080)}
        if f in OBS:
            row['clear_housing_distances_px']=hull_distances(pp,OBS[f]['clear']).tolist()
            row['hazy_housing_distances_px']=hull_distances(pp,OBS[f]['hazy']).tolist()
        frames[str(f)]=row
    out={'schema':'S24_EARLY_DOOR_SINGLE_BOUNDED_RIGID_FIT_R14',
         'status':'NUMERIC_FIT_ONLY_PENDING_HOLDOUT_REVIEW',
         'asset_sha256':sha(args.asset),'camera_sha256':sha(Path(asset.camera.__file__)),
         'fit_script_sha256':sha(__file__),'source_observations':OBS,
         'mesh_selection':records,'centre_inference':'Uniform triangle-area thin-surface centroid; actual mass distribution unmeasured',
         'centroid_car_local_m':centre.tolist(),'animation_pivot_car_local_m':pivot.tolist(),
         'mirror_bbox_centre_car_local_m':mc.tolist(),
         'fit':{'single_start':True,'optimizer':'scipy.optimize.least_squares soft_l1',
                'nfev':result.nfev,'maximum_nfev':180,'success':bool(result.success),
                'message':str(result.message),'cost':float(result.cost),
                'elapsed_seconds':time.monotonic()-start,'initial':x0.tolist(),
                'solution':result.x.tolist(),'lower_bounds':lower.tolist(),'upper_bounds':upper.tolist(),
                'initial_normalized_residual_rms':float(np.sqrt(np.mean(residual(x0)**2))),
                'fit_normalized_residual_rms':float(np.sqrt(np.mean(residual(result.x)**2)))},
         'trajectory':{'frame_anchor':ANCHOR,'fps':FPS,'centre_world_anchor_m':state[0].tolist(),
                       'velocity_world_anchor_m_s':state[1].tolist(),'gravity_world_m_s2':G.tolist(),
                       'orientation_xyzw_anchor':state[2].as_quat().tolist(),
                       'angular_velocity_world_rad_s':state[3].tolist(),
                       'constant_angular_velocity_is_authored_inference_not_rigid_body_simulation':True},
         'frames':frames,'unchanged':['camera','mesh','UV','materials','scale','front shell','production code'],
         'visibility_fitted':False,'late584plus_fitted':False,'rendered':False,'source_pixels_in_production':False}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({'output':str(args.output),'nfev':result.nfev,'success':bool(result.success),
        'initial_rms':out['fit']['initial_normalized_residual_rms'],'final_rms':out['fit']['fit_normalized_residual_rms'],
        'velocity':state[1].tolist(),'omega':state[3].tolist()}))


if __name__=='__main__':
    main()
