"""S15 outward support, actual native ray and energy checks; no rendering."""
from pathlib import Path
import argparse
import copy
import importlib.util
import json
import math
import numpy as np
from PIL import Image
from car_references.video01 import campus_outward_field_r14 as C
from car_references.video01 import campus_observed_field_r13 as BASE
from car_references.video01 import campus_relative_motion as CAMERA
from car_references.video01.clean_reflection_environment_refinement import PROFILES
from car_references.qa.clean_reflection_r12 import angular_environment_audit as A
from car_references.qa.clean_paint_r12 import analyze_native_components as NATIVE


def smoothstep(value):
    value=np.clip(value,0.,1.)
    return value*value*(3.-2.*value)


def weights(directions,data,dtype=np.float64):
    d=np.asarray(directions,dtype=dtype)
    d=d/np.sqrt(np.sum(d*d,axis=1))[:,None]
    union=np.full(len(d),-1.,dtype=dtype)
    for row in data['frusta']:
        planes=np.asarray(row['planes'],dtype=dtype)
        union=np.maximum(union,np.sum(d[:,None,:]*planes[None,:,:],axis=2).min(1))
    margin=np.arcsin(np.clip(union-dtype(BASE.INSET_DOT),dtype(-1),dtype(1)))
    low=dtype(-math.radians(C.PLATEAU_PADDING_DEGREES+C.OUTWARD_APRON_DEGREES))
    high=dtype(-math.radians(C.PLATEAU_PADDING_DEGREES))
    angular=smoothstep((margin-low)/(high-low))
    horizon=smoothstep(d[:,2]/dtype(BASE.HORIZON_Z[1]))
    inward=smoothstep(margin/dtype(math.radians(BASE.FEATHER_DEGREES)))*horizon
    return angular*horizon,angular,margin,inward


def border_proof(data):
    x=np.r_[-1.,2*(np.arange(720)+.5)/720-1.,1.]
    y=np.r_[-1.,2*(np.arange(1280)+.5)/1280-1.,1.]
    xy=np.vstack([np.c_[x,-np.ones_like(x)],np.c_[x,np.ones_like(x)],
                  np.c_[-np.ones_like(y),y],np.c_[np.ones_like(y),y]])
    frames=np.arange(279.,290.0001,.125)
    failures=[0,0];minimum=[1.,1.];min_margin=1.;horizon_partial=0;max_difference=0.
    for frame in frames:
        _,fw,right,up=map(np.array,BASE.camera_basis(frame))
        ty=18./CAMERA.LENS;tx=ty*9/16;shift=2*CAMERA.SHIFT_Y*ty
        rays=A.unit(fw+xy[:,:1]*tx*right+(xy[:,1:]*ty+shift)*up)
        w,a,margin,_=weights(rays,data);w32,a32,_,_=weights(rays,data,np.float32)
        for index,value in enumerate((a,a32)):
            failures[index]+=int(np.count_nonzero(value!=1.))
            minimum[index]=min(minimum[index],float(value.min()))
        min_margin=min(min_margin,float(margin.min()));horizon_partial+=int(np.count_nonzero(w<1.))
        max_difference=max(max_difference,float(np.abs(w-w32).max()))
    assert failures==[0,0]
    speed=sum(abs(v) for v in CAMERA.VELOCITY[3:]);bound=1.5*speed
    assert bound+2e-5<math.radians(C.PLATEAU_PADDING_DEGREES)
    return {'native_gate':[720,1280],'vertical_shift':CAMERA.SHIFT_Y,'effective_shutter_offsets':[0.,0.],
            'motion_blur_disabled_native_and_runtime_guarded':True,'time_range':[279.,290.],
            'time_step_frames':.125,'time_samples':len(frames),'border_rays_each_time':len(xy),
            'total_border_rays':len(frames)*len(xy),'float64_float32_nonplateau_counts':failures,
            'float64_float32_minimum_angular_weight':minimum,'minimum_signed_margin_degrees':math.degrees(min_margin),
            'maximum_total_weight_float64_float32_difference':max_difference,
            'retained_horizon_partial_samples':horizon_partial,
            'continuous_all_rays_bound_degrees':math.degrees(bound),
            'continuous_proof':'Every fixed local shifted-frustum ray rotates at no more than the L1 sum of linear yaw/pitch/roll rates. Nearest support time is at most1.5frames away, so its signed plane margin is bounded by minus0.4291422623deg. This analytic cover includes every interior ray at every continuous time; border samples supplement it.'}


def native_rays(w):
    ev=w/'evidence/r13l_campus';base=ev/'car-receipts-49240592650-1-v01-006-000290-000290/paint_components/F000290'
    ap=ev/'component_analysis/NATIVE_COMPONENT_ANALYSIS.json';analysis=A.load(ap)
    assert analysis['frame']==290 and analysis['native_probe_sha256']=='3e2c51c8762f9e9fca93014fe8280516f360f8ede025dfd8dfb97f4d4f4902f9'
    passes={};hashes={}
    for name in ('position_xyz','normal_xyz','paint_coverage','combined_pre_compositor'):
        path=ev/'component_analysis/decoded_linear_gbrapf32le'/(name+'.f32')
        hashes[name]=A.sha(path);assert hashes[name]==analysis['decode_records'][name]['decoded_sha256']
        passes[name]=np.memmap(path,mode='r',dtype='<f4',shape=(4,1280,720))
    physics=A.load(base/'production_scene_fingerprint_payload.json');hood=A.load(base/'native_hood_normals_and_contact.json')
    pp=A.load(base/'component_probe_receipt.json');core,_=NATIVE.validate_masks(passes)
    pos=NATIVE.rgb(passes['position_xyz']);normal=NATIVE.rgb(passes['normal_xyz'])
    mask,_,membership=NATIVE.hood_membership(pos,core,hood)
    assert membership==analysis['analysis']['hood_mask'] and mask.sum()==17310
    nn=A.unit(normal[mask].astype(float));view=A.unit(np.array(physics['camera']['matrix'])[:3,3]-pos[mask])
    reflected=A.unit(2*np.sum(nn*view,axis=1)[:,None]*nn-view)
    angle,_,_=NATIVE.ray_geometry(pos,normal,physics,pp)
    d_png=w/'evidence/r13d/car-frames-49224353182-1-v01-002-000290-000290/frame_000290.png'
    display=np.asarray(Image.open(d_png).convert('RGB'),dtype=float)/255
    broad=mask & (display@A.LUMA>=.65) & (display.min(2)/np.maximum(display.max(2),1e-12)>=.65) & (angle>10.)
    assert broad.sum()==683
    return reflected,reflected[broad[mask]],physics,{'run_id':49240592650,
        'source_commit':'09eb41dea3cf7898c94769bb95dac40ebeed34a1','frame':290,
        'analysis_sha256':A.sha(ap),'capture_receipt_sha256':A.sha(base/'component_probe_receipt.json'),
        'physics_sha256':A.sha(base/'production_scene_fingerprint_payload.json'),
        'hood_geometry_sha256':A.sha(base/'native_hood_normals_and_contact.json'),'decoded_hashes':hashes,
        'native_hood_count':17310,'fixed_D_display_pale_native_hood_count':683,
        'D_PNG_sha256':A.sha(d_png),'position_normal_are_native_not_camera_inferred':True,
        'limits':'Central first-sample Position/sample-averaged Normal ideal rays; these do not integrate the rough BRDF or predict beauty pixels.'}


def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True)
    p.add_argument('--kloof-hdr',type=Path,required=True);args=p.parse_args();w=args.workspace;repo=w/'planck-cut-benchmark'
    profile,data=C.load_profile();border=border_proof(data)
    rays,broad,physics,native=native_rays(w)
    app=data['appearance_profile_without_frame'];reduced=copy.deepcopy(physics)
    for node in reduced['world']['graph']['nodes']:
        if node['name']=='Day physical Nishita without duplicate solar disc':node['properties']['dust_density']=1.
    primary=repo/'car_references/qa/clean_reflection_r12/upstream/sky_nishita.cpp'
    assert A.sha(primary)==A.NISHITA_SHA
    coef=A.parse_spectral_constants(primary)
    xyz=np.array(A.load(repo/'car_references/qa/clean_reflection_r12/ANGULAR_ENVIRONMENT_NUMERIC.json')['xyz_matrix'])
    reader_path=repo/'car_references/qa/probes/audit_lookout_sky_numeric.py'
    spec=importlib.util.spec_from_file_location('existing_HDR_reader',reader_path);reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
    cloud_path=w/'research/clean_reflection_r13/cloud_layers_2k.hdr'
    assert A.sha(cloud_path)==A.CLOUD_SHA and A.sha(args.kloof_hdr)==A.KLOOF_SHA
    cloud=reader.read_hdr(cloud_path);kloof=reader.read_hdr(args.kloof_hdr)
    sun=np.array(app['source_direction'])

    def fields(directions):
        old=A.old_physical_field(290,directions,physics,coef,xyz,kloof)
        low_dust=A.old_physical_field(290,directions,reduced,coef,xyz,kloof)
        base,coverage=A.camera_cloud_field(290,directions,physics,cloud)
        horizon=smoothstep(directions[:,2]/.1)
        prior=old*(1-horizon[:,None])+low_dust*((.5+coverage)*PROFILES[15]['gains']['coherent']*horizon)[:,None]
        cosine=np.maximum(directions@sun,0.)
        observed=base+cosine[:,None]**app['solar_halo_power']*np.array(app['solar_halo_color'])+cosine[:,None]**app['solar_core_power']*np.array(app['solar_core_color'])
        new,_,_,oldw=weights(directions,data)
        return prior,observed,prior*(1-oldw[:,None])+observed*oldw[:,None],prior*(1-new[:,None])+observed*new[:,None]

    grid,solid=A.hemisphere(192,768);new,angular,margin,old=weights(grid,data)
    new32,_,_,_=weights(grid,data,np.float32);far=margin<=-math.radians(C.PLATEAU_PADDING_DEGREES+C.OUTWARD_APRON_DEGREES)-2e-5
    assert np.all(new[far]==0) and np.all(new32[far]==0)
    rng=np.random.default_rng(1415);random=A.unit(rng.normal(size=(12000,3)))
    scalar=np.array([C.support_weight(row,data) for row in random]);vector=weights(random,data)[0]
    assert np.max(np.abs(scalar-vector))<1e-12
    assert np.all(weights(random[random[:,2]<=0],data)[0]==0)
    native_rows={}
    for name,directions in [('entire_L_hood',rays),('fixed_D_broad_display_pale',broad)]:
        wn,an,marg,wo=weights(directions,data)
        native_rows[name]={'count':len(directions),'new_weight_one':int((wn==1).sum()),
            'new_weight_zero':int((wn==0).sum()),'L_inward_weight_one':int((wo==1).sum()),
            'L_inward_weight_zero':int((wo==0).sum()),'weight_change_max':float(np.abs(wn-wo).max())}
    root=next(o for o in physics['objects'] if o['name']=='V01_R12_BODY_NORMAL_REFERENCE_ONLY')
    basis=np.array(root['matrix'])[:3,:3]
    normals={'up':[0,0,1],'car_front':-basis[:,1],'car_rear':basis[:,1],
             'car_driver':basis[:,0],'car_passenger':-basis[:,0]}
    def irradiance(field,directions,omega):
        return {name:float((np.sum(field*np.maximum(directions@A.unit(normal),0.)[:,None],axis=0)*omega)@A.LUMA)
                for name,normal in normals.items()}
    energy=[]
    for nz,na in ((48,192),(96,384)):
        d,omega=A.hemisphere(nz,na);prior,observed,inward,outward=fields(d);wn,_,marg,_=weights(d,data)
        untouched=wn==0.;assert np.array_equal(prior[untouched],outward[untouched])
        assert np.isfinite(outward).all() and np.all(outward>=0)
        assert np.all(outward>=np.minimum(prior,observed)-1e-12) and np.all(outward<=np.maximum(prior,observed)+1e-12)
        e={k:irradiance(v,d,omega) for k,v in [('prior',prior),('L_inward',inward),('outward',outward)]}
        energy.append({'grid':[nz,na],'unoccluded_upper_hemisphere_irradiance_Y':e,
            'fraction_change_outward_vs_L':{n:e['outward'][n]/e['L_inward'][n]-1 for n in normals},
            'fraction_change_outward_vs_prior':{n:e['outward'][n]/e['prior'][n]-1 for n in normals},
            'outside_apron_RGB_delta_max':float(np.abs(prior[untouched]-outward[untouched]).max())})
        print('Energy grid complete',nz,na,flush=True)
    observed_bound=(np.maximum(np.max(np.array([r[1] for r in app['clear_sky_palette']]),axis=0),app['cloud_color'])+np.array(app['solar_halo_color'])+np.array(app['solar_core_color'])).tolist()
    result={'schema':'S15_OUTWARD_APRON_NUMERIC_AUDIT_R14','status':'PURE_NUMERIC_PASS_PENDING_NATIVE279_290',
        'helper_sha256':A.sha(C.__file__),'profile_sha256':A.sha(C.DATA_PATH),'audit_sha256':A.sha(__file__),
        'profile':profile,'complete_visible_border_proof':border,
        'support':{'grid':[192,768],'inward_nonzero_solid_angle_sr':float(np.count_nonzero(old>0)*solid),
            'outward_angular_plateau_solid_angle_sr':float(np.count_nonzero(angular==1)*solid),
            'outward_nonzero_solid_angle_sr':float(np.count_nonzero(new>0)*solid),
            'far_prior_weight_max64':float(new[far].max()),'far_prior_weight_max32':float(new32[far].max()),
            'float64_float32_total_weight_difference_max':float(np.abs(new-new32).max()),
            'scalar_vector_difference_max':float(np.abs(scalar-vector).max()),'lower_world_correction_exactly_zero':True},
        'actual_native_ray_provenance':native,'actual_native_ray_support':native_rows,
        'observed_componentwise_radiance_upper_bound_retained':observed_bound,
        'bound_scope':'Retained observed branch only. Whole field is a nonnegative convex mixture with the old physical prior, not a global analytic Nishita bound.',
        'energy':energy,'fine_coarse_outward_irradiance_relative_difference':{n:energy[0]['unoccluded_upper_hemisphere_irradiance_Y']['outward'][n]/energy[1]['unoccluded_upper_hemisphere_irradiance_Y']['outward'][n]-1 for n in normals},
        'licensed_HDR_sha256':{'cloud_layers':A.sha(cloud_path),'kloofendal':A.sha(args.kloof_hdr)},
        'primary_Nishita_sha256':A.sha(primary),'angular_evaluator_sha256':A.sha(A.__file__),
        'native_images_or_scene_rendered_locally':False,'source_pixels_used_for_field':False,
        'production_hook_changed':False,'visual_pass':False,'motion_pass':False,
        'limits':['Native shader edge behaviour still needs the two stated GitHub canaries.',
            'Additional apron support is inferred; current campus RGB remains approximate.',
            'Energy integrals exclude visibility, finite scene geometry, explicit SUN, lower world and interreflection; they are not pixel predictions.',
            'Actual L central normal reflection rays do not account for rough BRDF or claim similarity.',
            'No camera, palette, SUN, paint, coat, IOR, road, exposure, cloud morphology or motion-blur change.']}
    target=repo/'car_references/qa/campus_outward_r14/OUTWARD_NUMERIC_AUDIT.json';target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'file':str(target),'sha256':A.sha(target),'border':border,'native':native_rows,'energy':energy[-1]},indent=2))


if __name__=='__main__':main()
