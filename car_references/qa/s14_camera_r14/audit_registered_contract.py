"""Pure math/data preflight of the isolated S14 adapter; no Blender import."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from car_references.video01 import neon_registered_context_r14 as N
spec=importlib.util.spec_from_file_location('s14_world_prepare',Path(__file__).with_name('prepare_registered_world.py'))
W=importlib.util.module_from_spec(spec);spec.loader.exec_module(W)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--palm',type=Path,required=True);args=parser.parse_args()
    data=N.profile();maximum=0.
    for frame in np.linspace(263.5,276.5,105):
        p=N.camera_pose(frame);origin,fw,right,up=W.camera(frame)
        direction=np.array(p['target'])-p['location'];direction/=np.linalg.norm(direction)
        rr=np.cross(direction,[0,0,1.]);rr/=np.linalg.norm(rr);uu=np.cross(rr,direction)
        c,s=math.cos(p['roll']),math.sin(p['roll']);rr,uu=c*rr+s*uu,-s*rr+c*uu
        maximum=max(maximum,float(np.max(np.abs(np.r_[np.array(p['location'])-origin,direction-fw,rr-right,uu-up]))))
    assert maximum<1.e-12
    expected={*[f'shop_{i}'for i in range(6)],*[f'tower_{i}'for i in range(3)],*[f'annex_{i}'for i in range(5)],*[f'palm_{i}'for i in range(6)],*[f'lamp_{i}'for i in range(4)],'left_walk','left_curb','left_seams','right_walk'}
    assert set(data['groups'])==expected
    determinants={k:float(np.linalg.det(np.array(v['matrix_world_delta'])[:3,:3]))for k,v in data['groups'].items()}
    assert min(determinants.values())>0.
    points,height=W.palm_points(args.palm);contacts=[]
    for i,row in enumerate(data['palms']):
        group=data['groups'][f'palm_{i}'];yaw=group['yaw_radians'];c,s=math.cos(yaw),math.sin(yaw);rotation=np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
        p=points['PWA_Trunk']@rotation.T*(group['height_m']/height)+row['root_m'];foot=p[p[:,2]<p[:,2].min()+.002]
        if i<3:
            low=[data['curb']['center_x_m']-6.,-50.];high=[data['curb']['center_x_m'],350.];top=data['curb']['top_z_m']
        else:low=[8.2,-50.];high=[34.,350.];top=.18
        margin=float(np.minimum(foot[:,:2]-low,high-foot[:,:2]).min());gap=float(foot[:,2].min()-top)
        assert margin>.03 and abs(gap)<1.e-10
        contacts.append({'index':i,'minimum_floor_footprint_margin_m':margin,'trunk_floor_gap_m':gap})
    # The paired curb edges are independent measured evidence, not exact fits.
    def boundary_error(pixels,height):
        origin,fw,right,up=W.camera(273);f=1920*data['camera_parameters'][-1]/36.;out=[]
        for pixel in pixels:
            k=f*right-(pixel[0]-540.)*fw
            fixed=np.array([data['curb']['road_face_x_m'],0.,height]);fixed[1]=-np.dot(k,fixed-origin)/k[1]
            pred=W.project([fixed])[0];out.append((pred-pixel).tolist())
        return out
    errors={'top':boundary_error(data['curb']['source_top_pixels'],data['curb']['top_z_m']),
            'toe':boundary_error(data['curb']['source_toe_pixels'],-.01)}
    frozen=json.loads(Path(__file__).with_name('DIAGNOSTIC_FROZEN_FILES.json').read_text())
    # The frozen diagnostic remains unchanged; no optimizer is called here.
    result={'schema':'V01_R14_S14_REGISTERED_CONTRACT_PREFLIGHT','status':'PURE_CONTRACT_PASS_NATIVE_PENDING',
        'helper_sha256':sha(N.__file__),'data_sha256':N.DATA_SHA256,'baseline_neon_sha256':N.BASE_SHA256,
        'camera_basis_parity_max':maximum,'continuous_camera_samples':105,'fixed_world_group_count':len(expected),
        'positive_transform_determinants':determinants,'exact_asset_palm_support':contacts,
        'curb_edge_projection_residual_px':errors,'curb_edge_source_sigma_px':4.,
        'curb_max_coordinate_residual_px':max(abs(x)for rows in errors.values()for row in rows for x in row),
        'camera_fit_repeated':False,'local_Blender_or_render_used':False,
        'native_API_execution':'NOT_EXECUTED_LOCAL_BLENDER_FORBIDDEN',
        'source_pixel_assets':False,'visual_pass':False,'motion_pass':False,
        'remaining_camera_shape_residuals':'Frozen roof -13.58px, splitter +12.63px, both beyond 7px source uncertainty; not repaired by world registration.'}
    output=Path(__file__).with_name('REGISTERED_CONTRACT_PREFLIGHT.json');output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'camera_max_error':maximum,'groups':len(expected),'contacts':contacts,'curb_max_error':result['curb_max_coordinate_residual_px'],'output':str(output)},indent=2))


if __name__=='__main__':main()
