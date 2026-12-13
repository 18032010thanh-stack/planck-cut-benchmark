#!/usr/bin/env python3
"""Read-only R12F sky audit: existing PNGs, scalar OCIO, no Blender/rendering.

The supplied private reference MP4 is decoded for identity only. No source
image becomes an asset. Numerical colour predictions are ROI scalars, never
a substitute rendered image. Dependencies: NumPy, Pillow, SciPy, PyOpenColorIO.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rgb_stats(values):
    a=np.asarray(values).reshape(-1,3)
    return {'median':np.median(a,axis=0).tolist(),
            'mean':a.mean(axis=0).tolist(),
            'p10':np.percentile(a,10,axis=0).tolist(),
            'p90':np.percentile(a,90,axis=0).tolist()}


def source_rect(image,rectangle):
    scale=np.array([image.shape[1]/1080,image.shape[0]/1920]*2)
    x0,y0,x1,y1=np.rint(np.asarray(rectangle)*scale).astype(int)
    return image[y0:y1,x0:x1]


def morphology(image,rectangle):
    a=source_rect(image,rectangle).astype(float)
    luma=a@np.array([.2126,.7152,.0722])
    records=[]
    for sigma in (8.,16.,32.):
        detail=luma-gaussian_filter(luma,sigma=sigma,mode='reflect')
        dy,dx=np.gradient(gaussian_filter(detail,1.2,mode='reflect'))
        covariance=np.array([[np.mean(dx*dx),np.mean(dx*dy)],
                             [np.mean(dx*dy),np.mean(dy*dy)]])
        eigenvalues,eigenvectors=np.linalg.eigh(covariance)
        # The weaker-gradient eigenvector lies along the prevalent streak.
        tangent=eigenvectors[:,0]
        angle=math.degrees(math.atan2(tangent[1],tangent[0]))
        angle=(angle+90)%180-90
        records.append({'highpass_sigma_native_px':sigma,
                        'gradient_energy':float(eigenvalues.sum()),
                        'global_orientation_coherence':float(
                            (eigenvalues[1]-eigenvalues[0])/(eigenvalues.sum()+1e-12)),
                        'dominant_tangent_degrees_image_y_down':angle,
                        'detail_rms_rgb8_luma':float(np.sqrt(np.mean(detail**2)))})
    return records


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[3])
    p.add_argument('--evidence',type=Path,required=True)
    p.add_argument('--reference',type=Path,required=True)
    p.add_argument('--ocio-config',type=Path,required=True)
    p.add_argument('--ocio-runtime',type=Path)
    p.add_argument('--official-config',type=Path)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    sys.path.insert(0,str(args.repo))
    if args.ocio_runtime:sys.path.insert(0,str(args.ocio_runtime))
    from car_references.infra.fit_display_color import make_processor
    from car_references.video01.coastal_palette import palette_for_frame
    from car_references.video01.cloud_structure_refinement import remap_palette_altitudes
    from car_references.video01.beach_camera_refinement import pixel_ray
    processor=make_processor(args.ocio_config)
    module=args.repo/'car_references/video01/coastal_atmosphere.py'
    # Extract only the deliberately pure function; importing this scene module
    # would require bpy. This never imports or invokes Blender.
    tree=ast.parse(module.read_text())
    definitions=[n for n in tree.body if isinstance(n,ast.FunctionDef)
                 and n.name=='sky_glare_radiance_bound']
    namespace={'math':math,'__package__':'car_references.video01'}
    exec(compile(ast.Module(body=definitions,type_ignores=[]),str(module),'exec'),namespace)
    glare_bound=namespace['sky_glare_radiance_bound']()
    source_bytes=subprocess.check_output([
        'ffmpeg','-v','error','-i',str(args.reference),'-vf',
        'select=eq(n\\,300)+eq(n\\,309)+eq(n\\,329)',
        '-fps_mode','vfr','-f','rawvideo','-pix_fmt','rgb24','pipe:1'])
    decoded=np.frombuffer(source_bytes,np.uint8).reshape(3,1920,1080,3)
    frame_receipts={}
    for path in args.evidence.glob('car-receipts-*/frame_records.json'):
        for r in json.loads(path.read_text()):
            if r['frame_zero_based'] in (300,309,329):
                frame_receipts[r['frame_zero_based']]=(r,path)
    result={'schema':'V01_R12F_S16_SKY_PIPELINE_AUDIT_R01',
            'scope':'Existing actual images and pure scalar analysis; no local Blender or render',
            'visual_pass':False,'motion_pass':False,
            'reference_sha256':digest(args.reference),
            'ocio_config_sha256':digest(args.ocio_config),
            'official_config_text_match_ignoring_final_newline':(
                args.ocio_config.read_text().rstrip()==args.official_config.read_text().rstrip()
                if args.official_config else None),
            'candidate_module_sha256':digest(module),
            'probe_sha256':digest(__file__),
            'glare_bound':glare_bound,'frames':[],
            'uniform_glow_model':{
                'threshold':1.7,'mix':0.,
                'formula':'L_out=L + L*max(0,1-threshold/max(L)); normalized kernel on a constant local field',
                'limits':'No native pre-compositor AOV is available. Spatial convolution, sun and geometry spill are omitted.',
                'neutral_early_cloud_scalar':.97},
            'primary_sources':[
                'https://raw.githubusercontent.com/blender/blender/v4.3.2/source/blender/compositor/operations/COM_GlareThresholdOperation.cc',
                'https://raw.githubusercontent.com/blender/blender/v4.3.2/source/blender/compositor/operations/COM_MixOperation.cc',
                'https://raw.githubusercontent.com/blender/blender/v4.3.2/source/blender/compositor/operations/COM_GlareFogGlowOperation.cc',
                'https://raw.githubusercontent.com/blender/blender/v4.3.2/source/blender/nodes/composite/nodes/node_composite_glare.cc',
                'https://raw.githubusercontent.com/blender/blender/v4.3.2/release/datafiles/colormanagement/config.ocio']}
    for index,frame in enumerate((300,309,329)):
        record,receipt_path=frame_receipts[frame]
        path=next(args.evidence.glob('car-frames-*/frame_%06d.png'%frame))
        srcpath=args.evidence/'preview'/('source_%06d.png'%frame)
        source=np.asarray(Image.open(srcpath).convert('RGB'))
        native=np.asarray(Image.open(path).convert('RGB'))
        assert np.array_equal(source,decoded[index]),'Existing source witness is not exact decoded frame'
        assert digest(path)==record['sha256']
        assert tuple(native.shape[:2])==(record['height'],record['width'])
        assert record['fps']==24 and record['source']['run_id']=='49172426522'
        atmosphere=record['builder_metadata']['coastal_atmosphere']
        palette=remap_palette_altitudes(palette_for_frame(frame))
        rows=[]
        sun=np.array(atmosphere['fitted_native_pixel'])
        for y in (40,140,220,430,520,610,700,780,850,900):
            rectangle=[500,y-8,580,y+9]
            z=pixel_ray((540,y),frame,normalize=True)[2]
            linear=np.array([np.interp(z,[r[0] for r in palette],
                [r[1][channel] for r in palette]) for channel in range(3)])
            neutral_scalar=.97 if frame<=309 else 1.
            neutral=linear*neutral_scalar
            glow=neutral*(1+max(0.,1-1.7/max(neutral)))
            display=lambda rgb:(np.asarray(processor.applyRGB(rgb.tolist()))*255).tolist()
            source_roi=rgb_stats(source_rect(source,rectangle))
            native_roi=rgb_stats(source_rect(native,rectangle))
            rows.append({'rect_source_px':rectangle,'center_direction_z':z,
                         'source':source_roi,'native':native_roi,
                         'unobstructed_sky':True,
                         'sun_within_120px':bool(frame<329 and np.linalg.norm(np.array([540,y])-sun)<120),
                         'palette_scene_linear':linear.tolist(),
                         'palette_OCIO_RGB255':display(linear),
                         'neutral_cloud_scalar':neutral_scalar,
                         'neutral_cloud_OCIO_RGB255':display(neutral),
                         'neutral_cloud_uniform_glow_OCIO_RGB255':display(glow),
                         'neutral_cloud_forced_by_horizon_gate':bool(frame<329 and z<=.10),
                         'max_channel_pre_glare':float(max(neutral))})
        sky_roi=[80,24,1000,250]
        source_native=np.asarray(Image.fromarray(source).resize(
            (native.shape[1],native.shape[0]),Image.Resampling.LANCZOS))
        snapshot=record['scene_snapshot']
        resource={}
        if snapshot:
            for key in ('resources_before_save','resources_after_reopen'):
                resource[key]=next(im for im in snapshot[key]['generated_images']['images']
                    if im['name']=='S16 Belfast licensed cloud-detail scalar R12')
            resource['reopen']=next(im for im in snapshot['generated_image_reopen']['images']
                if im['name']=='S16 Belfast licensed cloud-detail scalar R12')
        result['frames'].append({
            'frame':frame,'timestamp_seconds':frame/24.,
            'native_file':str(path),'native_sha256':digest(path),
            'source_file':str(srcpath),'source_png_sha256':digest(srcpath),
            'source_decoded_RGB_sha256':hashlib.sha256(decoded[index].tobytes()).hexdigest(),
            'exact_reference_frame_verified':True,
            'receipt_file':str(receipt_path),'receipt_sha256':digest(receipt_path),
            'source':record['source'],'fps':record['fps'],
            'dimensions':[record['width'],record['height']],
            'samples':record['samples'],'engine':record['engine'],
            'atmosphere_module_sha256':atmosphere['module_sha256'],
            'cloud_detail_provenance':atmosphere['cloud_detail_provenance'],
            'display_fade_finishing':record['display_fade_finishing'],
            'raw_pre_title_beauty_is_not_a_pre_compositor_AOV':True,
            'native_image_reopen_evidence':resource or None,
            'roi_scalars':rows,
            'morphology':{'rect_source_px':sky_roi,
                'comparison_resolution':[native.shape[1],native.shape[0]],
                'source':morphology(source_native,sky_roi),
                'native':morphology(native,sky_roi),
                'limits':'Global gradient orientation descriptor, not perceptual similarity or proof of cloud type.'}})
    result['integer_frame_radiance_bounds']=[]
    for frame in range(293,333):
        dusk=min(1.,max(0.,((frame-293)/39.-.55)/.30))
        maximum=max(c for _,rgb in palette_for_frame(frame) for c in rgb)*(1.27+.08*dusk)
        assert maximum<glare_bound['threshold_candidate']
        result['integer_frame_radiance_bounds'].append([frame,maximum])
    result['angular_sampling']=[]
    def uv(pixel):
        x,y,z=pixel_ray(pixel,309,normalize=True)
        return np.array([.5-math.atan2(y,x)/math.tau,.5+math.asin(z)/math.pi])
    for y in (40.,430.,700.,900.):
        center=uv((540.,y))
        # R12F native is 2/3 the reference dimensions; one native pixel is
        # 1.5 reference pixels. Longitudinal rotation does not change this.
        dx=uv((541.5,y))-center;dy=uv((540.,y+1.5))-center
        jacobian=np.stack((dx,dy),axis=1)*np.array([1024,512])[:,None]
        singular=np.linalg.svd(jacobian,compute_uv=False)
        result['angular_sampling'].append({
            'native_image_size':[720,1280],'reference_center_px':[540.,y],
            'late_mask_size':[1024,512],
            'native_px_per_late_texel_singular':(1/singular).tolist(),
            'final1080_px_per_late_texel_singular':(1.5/singular).tolist(),
            'early2048_px_per_texel_native':(.5/singular).tolist(),
            'limits':'Angular texel footprint only; interpolation/denoising may add softness.'})
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'output':str(args.output),'sha256':digest(args.output),
                      'frames_verified':[r['frame'] for r in result['frames']],
                      'candidate_module_sha256':digest(module),'bound':glare_bound,
                      'visual_pass':False,'motion_pass':False},indent=2))


if __name__=='__main__':
    main()
