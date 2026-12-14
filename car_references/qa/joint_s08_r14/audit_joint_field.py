"""Shared field coverage/radiance audit for the frozen joint camera.

Pure numeric analysis of existing licensed HDR and verified old native AOVs.
No Blender, source reference raster, production image, or optimization.
"""
from pathlib import Path
import argparse
import copy
import hashlib
import importlib.util
import json
import math
import sys

import numpy as np

REPO=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(REPO))
from car_references.video01 import sunset_joint_field_r14 as C
from car_references.video01 import sunset_joint_camera_r14 as CAMERA
from car_references.video01 import sunset_outward_field_r13 as OLD
from car_references.qa.outward_sky_r13 import audit_outward_field as O
from car_references.qa.shared_sky_r13.audit_energy_and_native_risk import fields,directional_irradiance
A=O.A


def border_proof(data):
    x=np.r_[-1.,2*(np.arange(720)+.5)/720-1.,1.]
    y=np.r_[-1.,2*(np.arange(1280)+.5)/1280-1.,1.]
    xy=np.vstack([np.c_[x,-np.ones_like(x)],np.c_[x,np.ones_like(x)],
                  np.c_[-np.ones_like(y),y],np.c_[np.ones_like(y),y]])
    frames=sorted(set(np.r_[np.arange(143.825,185.175,.125),185.175,data['support_key_frames']].tolist()))
    failures=[0,0];minimum=[1.,1.];min_margin=1.;total=0;parity=0.
    for frame in frames:
        _,fw,right,up=map(np.asarray,CAMERA.camera_basis(frame))
        ty=18./CAMERA.LENS_MM;tx=ty*9./16.
        directions=A.unit(fw+xy[:,:1]*tx*right+xy[:,1:]*ty*up)
        w,angular,margin=O.weights(directions,data)
        w32,angular32,_=O.weights(directions,data,np.float32)
        for i,weight in enumerate((angular,angular32)):
            failures[i]+=int(np.count_nonzero(weight!=1.));minimum[i]=min(minimum[i],float(weight.min()))
        min_margin=min(min_margin,float(margin.min()));total+=len(directions)
        parity=max(parity,float(abs(w-w32).max()))
    assert failures==[0,0]
    return {'native_gate':[720,1280],'frames_checked':len(frames),'step_frames':.125,
            'scope_with_shutter':[143.825,185.175],'direction_checks':total,
            'float64_float32_nonplateau_border_counts':failures,
            'float64_float32_min_angular_weight':minimum,
            'minimum_signed_margin_degrees':math.degrees(min_margin),
            'total_weight_float64_float32_max_difference':parity,
            'continuous_cover_bound_degrees':math.degrees(data['continuous_camera_rotation_cover_bound_rad']),
            'continuous_basis':'All monotone Hermite camera intervals are represented in the support. Half of each Euler-channel total variation bounds distance to one endpoint; edge shutter intervals use their full variation.',
            'lower_world_horizon_is_separate':True}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--workspace',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    data,colour_data=C.load_profile();_,old_data=OLD.load_profile()
    border=border_proof(data)
    anchors=np.array([x['world_direction'] for x in colour_data['anchors']])
    anchor_weights=[O.weights(anchors,data,dtype)[0].tolist() for dtype in (np.float64,np.float32)]
    assert all(all(w==1. for w in row) for row in anchor_weights)
    rng=np.random.default_rng(1431);rays=A.unit(rng.normal(size=(1024,3)))
    scalar=np.array([C.support_weight(x,data) for x in rays]);vector=O.weights(rays,data)[0]
    scalar_error=float(abs(scalar-vector).max());assert scalar_error<1e-12
    upper,omega=A.hemisphere(96,384);weight,angular,margin=O.weights(upper,data)
    far=margin<=-math.radians(4.2);assert np.all(weight[far]==0.)
    old_rays,provenance=O.native_K_hood_witnesses(args.workspace)
    old_w=O.weights(old_rays,old_data)[0];new_w=O.weights(old_rays,data)[0]

    physics_path=args.workspace/'evidence/r13d/car-receipts-49224353182-1-v01-001-000181-000181/paint_components/F000181/production_scene_fingerprint_payload.json'
    assert A.sha(physics_path)=='2699c93e4ff54d89f054ad825ea469532dfde24fb05a864e40308e0cb39be79d'
    physics=A.load(physics_path);adjusted=copy.deepcopy(physics)
    nodes={x['name']:x for x in adjusted['world']['graph']['nodes']}
    for category,name in [('clear','S08 observed clear teal atmosphere'),('cloud','S08 observed warm cloud illumination')]:
        nodes[name]['color_ramp']['elements']=[[z,[*rgb,1.]]for z,rgb in colour_data['palettes'][category]]
    primary=REPO/'car_references/qa/clean_reflection_r12/upstream/sky_nishita.cpp'
    assert A.sha(primary)==A.NISHITA_SHA
    coeff=A.parse_spectral_constants(primary)
    xyz=np.array(A.load(REPO/'car_references/qa/clean_reflection_r12/ANGULAR_ENVIRONMENT_NUMERIC.json')['xyz_matrix'])
    hdr=args.workspace/'research/clean_reflection_r13/cloud_layers_2k.hdr'
    assert A.sha(hdr)==A.CLOUD_SHA
    spec=importlib.util.spec_from_file_location('licensed_hdr_reader',REPO/'car_references/qa/probes/audit_lookout_sky_numeric.py')
    reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);cloud=reader.read_hdr(hdr)
    root=next(x for x in physics['objects']if x['name']=='V01_R12_BODY_NORMAL_REFERENCE_ONLY')
    basis=np.array(root['matrix'])[:3,:3]
    normals={'up':np.array([0.,0.,1.]),'front':-basis[:,1],'rear':basis[:,1],
             'driver_side':basis[:,0],'passenger_side':-basis[:,0]}
    energy=[]
    for nz,na in ((48,192),(96,384)):
        rays,omega=A.hemisphere(nz,na)
        prior,_,_=fields(rays,physics,cloud,coeff,xyz)
        colour,_=A.camera_cloud_field(181,rays,adjusted,cloud)
        w=O.weights(rays,data)[0];ow=O.weights(rays,old_data)[0]
        old=prior*(1-ow[:,None])+colour*ow[:,None]
        new=prior*(1-w[:,None])+colour*w[:,None]
        assert np.array_equal(new[w==0.],prior[w==0.])
        values={name:directional_irradiance(field,rays,omega,normals)for name,field in [('S_outward',old),('joint_support',new)]}
        energy.append({'grid':[nz,na],'irradiance':values,
                       'Y_fraction_change_vs_S':{n:values['joint_support'][n]['Y']/values['S_outward'][n]['Y']-1 for n in normals},
                       'far_prior_RGB_delta_max':float(abs(new[w==0.]-prior[w==0.]).max())})
    report={'schema':'V01_S08_R14_JOINT_FIELD_NUMERIC_PREFLIGHT',
            'status':'CONTRACT_PASS_PENDING_NATIVE_EDGE_HOOD_ROAD_AND_MOTION',
            'camera_module_sha256':A.sha(CAMERA.__file__),'camera_profile_sha256':CAMERA.DATA_SHA256,
            'field_module_sha256':A.sha(C.__file__),'field_profile_sha256':C.DATA_SHA256,
            'full_image_border':border,'all_ten_anchors_weights_float64_float32':anchor_weights,
            'RGB_F166_palette_cloud_horizon_prior_SUN_parameters_unchanged':True,
            'scalar_shader_formula_max_error':scalar_error,
            'upper_grid_far_prior_direction_count':int(far.sum()),'prior_exact_outside_apron':True,
            'historical_K181_ideal_hood_directions':{'count':len(old_rays),
                'S_full_weight_count':int(np.count_nonzero(old_w==1.)),
                'joint_field_full_weight_count':int(np.count_nonzero(new_w==1.)),
                'max_weight_delta_on_same_world_directions':float(abs(new_w-old_w).max()),
                'provenance':provenance,
                'limit':'These are the same historical K rays, not a current-camera visibility mask or a prediction of new beauty.'},
            'upper_unoccluded_irradiance':energy,
            'irradiance_limits':'Common world field units and fixed receiver normals. Does not predict occluded scene radiance, BRDF response, exposure, or pixel similarity.',
            'world_fixed_and_same_for_every_ray_family':True,
            'native_execution':False,'native_visual_pass':False,'motion_pass':False}
    args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'border':border,'energy_vs_S':energy[-1]['Y_fraction_change_vs_S'],
                      'historical_hood_weights':{k:v for k,v in report['historical_K181_ideal_hood_directions'].items()if k not in ('provenance','limit')}},indent=2))


if __name__=='__main__':
    main()
