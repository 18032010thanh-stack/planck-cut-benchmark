"""Pure numeric sky radiance/solid-angle audit; never a Blender render.

Uses actual Q Position/Normal and source graph properties. Reuses the existing
RGBE reader. The Nishita quadrature follows pinned Blender4.3.2 mathematical
implementation; native LUT sampling/float32 differences remain a render gate.
No source-video pixels or reference image assets enter this program.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

LUMA = np.array([.2126,.7152,.0722])
CLOUD_SHA = '66f8fbaf7452c332d05ce607e2c785a2f99578e2b3a095a11cfe9fde7e82c275'
KLOOF_SHA = '5244534e9cf5b606f2ff513aa00ddb161b0a4826ffd88a0d3bd03ac29247d198'
Q_SHA = '6682b411b5e07eb15c18cf05691506623e4081b4'
NISHITA_SHA='a9e87e9bd7e3d7b57e10875e2cac76ba394b47b3666f7e2211bfbf129efc1510'
COMPONENT_PROCESSOR_SHA='43c0c4ae6a5988be4a24ebc54cf49ec485fc2b9c6f07f3b7e0c0a932af5053cf'
NATIVE_PNG_SHA={181:'ff894c4ae67f9499487685f9596c51cd9408e4649c234397ccf486acdd578a86',
                290:'5fe7e30d0188f01d0aa70c264df7cca8f3f9f8b3ca3bc476c05be6f68dab4359'}


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p): return json.loads(Path(p).read_text())
def inputs(node): return {row[1]:row[2] for row in node['inputs']}
def unit(x): return x / np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-12)


def stats(a):
    a=np.asarray(a);a=a[np.isfinite(a)]
    return {'count':int(a.size),'min':float(a.min()),'max':float(a.max()),
            'mean':float(a.mean()),'p05_p50_p95':np.quantile(a,[.05,.5,.95]).tolist()} if a.size else {'count':0}


def sample_hdr(image,directions,rotation_z,scale_z=1.):
    """Mapping POINT: scale then rotate; Cycles equirectangular, file top-down."""
    q=np.array(directions,dtype=float,copy=True);q[...,2]*=scale_z
    c,s=math.cos(rotation_z),math.sin(rotation_z)
    x,y=c*q[...,0]-s*q[...,1],s*q[...,0]+c*q[...,1]
    q[...,0],q[...,1]=x,y;q=unit(q)
    u=(.5-np.arctan2(q[...,1],q[...,0])/math.tau)%1
    v=.5+np.arcsin(np.clip(q[...,2],-1,1))/math.pi
    h,w=image.shape[:2]
    coords=np.array([(1-v)*h-.5,(u*w-.5)%w])
    return np.stack([map_coordinates(image[...,i],coords,order=1,mode='wrap') for i in range(3)],-1)


def palette(z,node):
    elements=node['color_ramp']['elements'];x=np.array([r[0] for r in elements]);c=np.array([r[1][:3] for r in elements])
    return np.stack([np.interp(z,x,c[:,i]) for i in range(3)],-1)


def camera_cloud_field(frame,directions,physics,cloud):
    nodes={n['name']:n for n in physics['world']['graph']['nodes']}
    q=unit(np.asarray(directions));z=q[...,2]
    sample=sample_hdr(cloud,q,.56 if frame==181 else -.55,1.2)
    maximum=sample.max(-1);minimum=sample.min(-1)
    saturation=np.where(maximum>0,(maximum-minimum)/np.maximum(maximum,1e-30),0)
    t=np.clip((saturation-.22)/(.57-.22),0,1);t=t*t*(3-2*t)
    cloud_fraction=(1-t)*np.clip((z-.10)/(.20-.10),0,1)
    if frame==181:
        clear=palette(z,nodes['S08 observed clear teal atmosphere'])
        coloured_cloud=palette(z,nodes['S08 observed warm cloud illumination'])
        detail=.88+.20*np.clip(((sample@LUMA)-.10)/(.95-.10),0,1)
        coloured_cloud=coloured_cloud*detail[...,None]
    elif frame==290:
        clear=palette(z,nodes['S15 observed teal clear atmosphere'])
        coloured_cloud=np.array([.72,.68,.49])
        cloud_fraction*=.76
    else:raise ValueError('Only audited Q181/Q290 profiles')
    field=clear*(1-cloud_fraction[...,None])+coloured_cloud*cloud_fraction[...,None]
    return field,cloud_fraction


def parse_spectral_constants(path):
    text=Path(path).read_text();out={}
    for name in ('irradiance','rayleigh_coeff','ozone_coeff','cmf_xyz','quadrature_nodes','quadrature_weights'):
        body=re.search(r'static const float '+name+r'\[\](?:\[3\])?\s*=\s*\{(.*?)\};',text,re.S).group(1)
        a=np.array([float(v) for v in re.findall(r'([-+]?\d+(?:\.\d*)?(?:[eE][-+]?\d+)?)f?',body)])
        out[name]=a.reshape(-1,3) if name=='cmf_xyz' else a
    assert all(out[x].shape==(21,) for x in ('irradiance','rayleigh_coeff','ozone_coeff'))
    assert out['cmf_xyz'].shape==(21,3) and out['quadrature_nodes'].shape==(8,)
    return out


def nishita_radiance(directions,sun,properties,coeff,xyz_matrix):
    """Numerical 32-segment/8-quadrature single scattering, upper hemisphere.

    Atmospheric constants and spectral tables come from pinned sky_nishita.cpp.
    No sun-disc term. This computes sampled radiance values, no frame/image.
    """
    d=unit(np.asarray(directions,dtype=float));sun=unit(np.asarray(sun,dtype=float))
    if np.any(d[:,2]<0) or sun[2]<=0:raise ValueError('Audit requires upper hemisphere and SUN above horizon')
    earth,outer=6360000.,6420000.;origin=np.array([0.,0.,earth+properties['altitude']])
    density_scale=np.array([properties['air_density'],properties['dust_density'],properties['ozone_density']])
    rayleigh=coeff['rayleigh_coeff'];ozone=coeff['ozone_coeff'];mie=2e-5
    def length_to_atmosphere(p,v):
        b=2*np.sum(p*v,axis=-1);c=np.sum(p*p,axis=-1)-outer*outer
        return .5*(-b+np.sqrt(np.maximum(b*b-4*c,0)))
    def density(p):
        h=np.linalg.norm(p,axis=-1)-earth
        o=np.where((h>=10000)&(h<25000),h/15000-2/3,
            np.where((h>=25000)&(h<40000),8/3-h/15000,0))
        return np.stack([np.exp(-h/8000),np.exp(-h/1200),o],-1)
    length=length_to_atmosphere(origin,d);step=length/32
    segment=d*step[:,None];p=origin+.5*segment
    optical=np.zeros((len(d),3));spectrum=np.zeros((len(d),21))
    mu=d@sun;g=.76
    phase_r=3/(16*math.pi)*(1+mu*mu)
    phase_m=3*(1-g*g)*(1+mu*mu)/(8*math.pi*(2+g*g)*(1+g*g-2*g*mu)**1.5)
    for _ in range(32):
        den=density(p)*density_scale;optical+=step[:,None]*den
        light_length=length_to_atmosphere(p,sun)
        points=p[:,None,:]+light_length[:,None,None]*coeff['quadrature_nodes'][None,:,None]*sun
        light_depth=np.sum(density(points)*coeff['quadrature_weights'][None,:,None],axis=1)*light_length[:,None]*density_scale
        total=optical+light_depth
        attenuation=np.exp(-(total[:,0,None]*rayleigh+total[:,1,None]*1.11*mie+total[:,2,None]*ozone))
        scattering=phase_r[:,None]*den[:,0,None]*rayleigh+phase_m[:,None]*den[:,1,None]*mie
        spectrum+=attenuation*scattering*coeff['irradiance']*step[:,None]
        p+=segment
    xyz=(spectrum@coeff['cmf_xyz'])*20
    return np.maximum(xyz@xyz_matrix.T,0)


def old_physical_field(frame,directions,physics,coeff,xyz_matrix,kloof):
    nodes={n['name']:n for n in physics['world']['graph']['nodes']}
    sun=next(o for o in physics['objects'] if o['name']=='Directional sunlight')
    direction=unit(np.array(sun['matrix'])[:3,2])
    sky_name='S08 physical Nishita aligned to actual SUN' if frame==181 else 'Day physical Nishita without duplicate solar disc'
    prop=nodes[sky_name]['properties'];assert not prop['sun_disc']
    sky=nishita_radiance(directions,direction,prop,coeff,xyz_matrix)
    if frame==181:return sky*.4
    hdr=np.minimum(sample_hdr(kloof,directions,1.25),1.2)*np.array([1.,.93,.82])
    return (hdr*.78+sky*.22)*np.array([2.47,1.9,1.216])*.42


def hemisphere(nz=48,na=192):
    z=(np.arange(nz)+.5)/nz;phi=(np.arange(na)+.5)/na*math.tau
    zz,pp=np.meshgrid(z,phi,indexing='ij');rad=np.sqrt(1-zz*zz)
    return np.stack([rad*np.cos(pp),rad*np.sin(pp),zz],-1).reshape(-1,3),math.tau/(nz*na)


def irradiance(field,directions,solid_angle):
    result={}
    normals={'up':[0,0,1],'east':[1,0,0],'west':[-1,0,0],'north':[0,1,0],'south':[0,-1,0]}
    for name,normal in normals.items():
        rgb=(field*np.maximum(directions@normal,0)[:,None]).sum(0)*solid_angle
        result[name]={'RGB':rgb.tolist(),'Y':float(rgb@LUMA)}
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);p.add_argument('--nishita-source',type=Path,required=True)
    p.add_argument('--kloof-hdr',type=Path,required=True);p.add_argument('--ocio-runtime',type=Path,required=True);p.add_argument('--ocio-config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    repo=a.workspace/'production';cloud_path=repo/'car_references/assets/sky/cloud_layers_2k.hdr'
    assert sha(cloud_path)==CLOUD_SHA and sha(a.kloof_hdr)==KLOOF_SHA
    assert sha(a.nishita_source)==NISHITA_SHA
    reader_path=repo/'car_references/qa/probes/audit_lookout_sky_numeric.py'
    spec=importlib.util.spec_from_file_location('existing_hdr_numeric_reader',reader_path);reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
    cloud=reader.read_hdr(cloud_path);kloof=reader.read_hdr(a.kloof_hdr)
    sys.path.insert(0,str(a.ocio_runtime));import PyOpenColorIO as ocio
    cfg=ocio.Config.CreateFromFile(str(a.ocio_config));cpu=cfg.getProcessor('Linear CIE-XYZ D65','Linear Rec.709').getDefaultCPUProcessor()
    xyz_matrix=np.array([cpu.applyRGB(x.tolist()) for x in np.eye(3)]).T
    component_path=repo/'car_references/qa/clean_paint_r12/analyze_native_components.py'
    assert sha(component_path)==COMPONENT_PROCESSOR_SHA
    spec=importlib.util.spec_from_file_location('frozen_component_math',component_path)
    component=importlib.util.module_from_spec(spec);sys.modules[spec.name]=component;spec.loader.exec_module(component)
    coeff=parse_spectral_constants(a.nishita_source)
    result={'schema':'V01_R12_CLEAN_REFLECTION_ANGULAR_ENVIRONMENT_NUMERIC_R01','baseline_source_sha':Q_SHA,
        'script_sha256':sha(__file__),'primary_Nishita_source_sha256':sha(a.nishita_source),'RGBE_reader_sha256':sha(reader_path),
        'cloud_sha256':CLOUD_SHA,'kloof_sha256':KLOOF_SHA,'xyz_matrix':xyz_matrix.tolist(),'native_colour_matrix_not_independently_dumped':True,
        'reference_pixels_used':False,'Blender_executed':False,'render_calls':0,'status':'NUMERIC_CANDIDATE_NOT_NATIVE_PROOF',
        'limits':['Radiance quadrature is float64 primary-equation evaluation, not native LUT bilinear/float32.','Hemispheric energy assumes unoccluded sky, not scene indirect transport.','RGBE probe uses inherited integer-bin reader; native OIIO is the gate.','Ideal reflected rays are orientation diagnostics; finite roughness lobes sample nearby directions.'],'frames':{}}
    grid,omega=hemisphere()
    for f,j in ((181,2),(290,5)):
        e=a.workspace/f'evidence/r12q/car-receipts-49183610489-1-v01-{j:03}-{f:06}-{f:06}/paint_components/F{f:06}'
        physics=load(e/'production_scene_fingerprint_payload.json')
        visible,coverage=camera_cloud_field(f,grid,physics,cloud);old=old_physical_field(f,grid,physics,coeff,xyz_matrix,kloof)
        original_E=irradiance(old,grid,omega);visible_E=irradiance(visible,grid,omega)
        gain=original_E['up']['Y']/visible_E['up']['Y'];candidate=visible*gain
        candidate_E=irradiance(candidate,grid,omega)
        b=a.workspace/f'research/clean_paint_r12/actual_q/F{f:06}'
        main_report=load(repo/f'car_references/qa/clean_paint_r12/actual_q/F{f:06}_COMPONENT_ANALYSIS.json')
        assert main_report['processor_sha256']==COMPONENT_PROCESSOR_SHA
        verified={};passes={}
        for name in ('position_xyz','normal_xyz','combined_pre_compositor','paint_coverage'):
            path=b/f'decoded_linear_gbrapf32le/{name}.f32';verified[name]=sha(path)
            assert verified[name]==main_report['decode_records'][name]['decoded_sha256']
            passes[name]=np.memmap(path,dtype='<f4',mode='r',shape=(4,1280,720))
        get=lambda name:component.rgb(passes[name])
        paint,_=component.validate_masks(passes)
        hood,_,hood_info=component.hood_membership(get('position_xyz'),paint,load(e/'native_hood_normals_and_contact.json'))
        assert hood_info==main_report['analysis']['hood_mask']
        angle,_,_=component.ray_geometry(get('position_xyz'),get('normal_xyz'),physics,load(e/'component_probe_receipt.json'))
        pos=get('position_xyz').astype(float);normal=unit(get('normal_xyz').astype(float));camera=np.array(physics['camera']['matrix'])[:3,3]
        view=unit(camera-pos);rays=2*np.sum(view*normal,axis=-1,keepdims=True)*normal-view
        image_path=a.workspace/f'evidence/r12q/car-frames-49183610489-1-v01-{j:03}-{f:06}-{f:06}/frame_{f:06}.png'
        assert sha(image_path)==NATIVE_PNG_SHA[f]
        image=Image.open(image_path).convert('RGB')
        rgb=np.asarray(image,dtype=float)/255;mask=hood&(rgb@LUMA>=.65)&(rgb.min(2)/np.maximum(rgb.max(2),1e-12)>=.65)&(angle>10)
        selected=rays[mask];assert np.all(selected[:,2]>0);center=unit(selected.mean(0))
        sample_new,cloud_mask=camera_cloud_field(f,selected,physics,cloud);sample_old=old_physical_field(f,selected,physics,coeff,xyz_matrix,kloof)
        radiance_ratio=(sample_new@LUMA)*gain/(sample_old@LUMA)
        result['frames'][str(f)]={'physics_sha256':sha(e/'production_scene_fingerprint_payload.json'),
            'native_PNG_sha256':NATIVE_PNG_SHA[f],
            'decoded_input_cache_shas_verified':verified,
            'broad_pale_pixels':int(mask.sum()),'reflected_ray_centroid':center.tolist(),
            'reflected_azimuth_degrees':stats(np.degrees(np.arctan2(selected[:,1],selected[:,0]))),
            'reflected_elevation_degrees':stats(np.degrees(np.arcsin(np.clip(selected[:,2],-1,1)))),
            'hemisphere_grid':{'uniform_z_count':48,'azimuth_count':192,'solid_angle_per_sample':omega},
            'baseline_upper_hemisphere_irradiance':original_E,'unscaled_visible_field_irradiance':visible_E,
            'neutral_gain_preserving_upward_photometric_irradiance':float(gain),
            'candidate_upper_hemisphere_irradiance':candidate_E,
            'vertical_holdout_Y_change_fraction':{k:candidate_E[k]['Y']/original_E[k]['Y']-1 for k in ('east','west','north','south')},
            'sky_radiance_ratio_new_over_old_all_upper_directions':stats((candidate@LUMA)/(old@LUMA)),
            'broad_reflected_ray_old_radiance_Y':stats(sample_old@LUMA),'broad_reflected_ray_candidate_radiance_Y':stats(sample_new@LUMA*gain),
            'broad_reflected_ray_radiance_ratio_candidate_over_old':stats(radiance_ratio),'broad_reflected_ray_visible_cloud_coverage':stats(cloud_mask),
            'baseline_sky_luminance_mean':float((old@LUMA).mean()),'candidate_sky_luminance_mean':float((candidate@LUMA).mean()),
            'candidate_method':'Same non-solar camera cloud angular field for all non-camera rays, one neutral whole-sky gain normalized to baseline upward Y. No glossy-only branch.',
            'candidate_not_yet_selected_or_implemented':True}
        print(json.dumps({'frame':f,'gain':gain,'old_up_E':original_E['up'],'new_up_E':candidate_E['up'],
            'vertical_change':result['frames'][str(f)]['vertical_holdout_Y_change_fraction'],'broad_ratio':stats(radiance_ratio)}))
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':main()
