#!/usr/bin/env python3
"""Lookout sky evidence and pure masks; never imports or runs Blender.

Reference frames are decoded privately for sparse statistics and identity.
No source pixels are written into the repository. The optional grayscale
board contains the candidate's numerical covering fraction, not a render.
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
import time

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, label, find_objects, map_coordinates

REFERENCE_SHA = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
H_COMMIT = '32db8c57e7504fdb5ba210d3fb77ad794262f3d9'
FRAMES = (0, 14, 32, 52, 82, 114, 137, 343, 382)
SHOTS = {0:1, 14:1, 32:2, 52:3, 82:4, 114:6, 137:7, 343:17, 382:18}
ROI = {0:[20,20,1060,260], 14:[20,20,1060,260], 32:[20,390,1060,630],
       52:[120,20,980,260], 82:[250,10,850,240], 114:[30,10,700,260],
       137:[20,40,1060,270], 343:[20,20,900,270], 382:[20,20,700,270]}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_hdr(path):
    """Pure RGBE readback for numerical probes; native OIIO remains the gate."""
    with open(path, 'rb') as stream:
        while stream.readline().strip():
            pass
        parts = stream.readline().split()
        assert parts[0] == b'-Y' and parts[2] == b'+X'
        height, width = int(parts[1]), int(parts[3])
        data = np.empty((height, width, 4), dtype=np.uint8)
        for y in range(height):
            header = stream.read(4)
            assert header[:2] == b'\x02\x02' and header[2]*256+header[3] == width
            for channel in range(4):
                x = 0
                while x < width:
                    count = stream.read(1)[0]
                    if count > 128:
                        count -= 128
                        data[y, x:x+count, channel] = stream.read(1)[0]
                    else:
                        data[y, x:x+count, channel] = np.frombuffer(stream.read(count), np.uint8)
                    x += count
                assert x == width
        return data[:, :, :3].astype(np.float32)*np.exp2(data[:, :, 3].astype(np.float32)-136.)[..., None]


def rays(camera, x, y):
    matrix = np.asarray(camera['matrix_world']).reshape(4,4)
    q = 1920.*camera['lens']/36.
    x, y = np.broadcast_arrays(x, y)
    result = (-matrix[:3,2]+((x-540.)/q)[...,None]*matrix[:3,0]
              +((960.-y+1920.*camera['shift_y'])/q)[...,None]*matrix[:3,1])
    return result/np.linalg.norm(result, axis=-1)[...,None]


def original_alpha(directions, rgb):
    d = np.asarray(directions); cosine, sine = math.cos(1.25), math.sin(1.25)
    x, y = cosine*d[...,0]-sine*d[...,1], sine*d[...,0]+cosine*d[...,1]
    u = (.5-np.arctan2(y,x)/math.tau)%1.
    v = .5+np.arcsin(np.clip(d[...,2],-1,1))/math.pi
    height, width = rgb.shape[:2]
    coordinates = np.array([(1.-v)*height-.5, (u*width-.5)%width])
    sample = np.stack([map_coordinates(rgb[...,c], coordinates, order=1, mode='wrap')
                       for c in range(3)], -1)
    luminance = np.minimum(sample,1.2)@np.array((.2126,.7152,.0722))
    return np.clip((luminance-.32)/.63,0,1)*.42


def covering_stats(alpha):
    positive, count = label(alpha>.10)
    spans = []
    for slices in find_objects(positive):
        if slices is None:
            continue
        sy, sx = slices
        spans.append([sx.stop-sx.start, sy.stop-sy.start])
    return {'maximum':float(alpha.max()), 'mean':float(alpha.mean()),
            'fraction_exact_zero':float((alpha==0).mean()),
            'fraction_gt_0_05':float((alpha>.05).mean()),
            'fraction_gt_0_10':float((alpha>.10).mean()),
            'fraction_gt_0_20':float((alpha>.20).mean()),
            'connected_components_at_0_10':int(count),
            'largest_bounds_sample_px':max(spans,key=lambda a:a[0]*a[1]) if spans else [0,0]}


def warm_detail_stats(rgb):
    # This is a color-detail descriptor, not a cloud alpha estimate.
    chroma = rgb[...,0].astype(float)-rgb[...,2].astype(float)
    detail = chroma-gaussian_filter(chroma, 18., mode='reflect')
    return {'warm_highpass_R_minus_B_rms':float(np.sqrt(np.mean(detail**2))),
            'fraction_excess_gt_7':float((detail>7).mean()),
            'fraction_excess_gt_10':float((detail>10).mean()),
            'fraction_excess_gt_14':float((detail>14).mean()),
            'gaussian_sigma_common_540px':18.,
            'not_alpha_or_similarity':True}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[3])
    p.add_argument('--evidence',type=Path,required=True)
    p.add_argument('--reference',type=Path,required=True)
    p.add_argument('--ocio-config',type=Path,required=True)
    p.add_argument('--ocio-runtime',type=Path,required=True)
    p.add_argument('--old-hdr',type=Path,help='Existing hash-verified Kloofendal2K cache, if not in assets')
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--mask-board',type=Path)
    args=p.parse_args();sys.path.insert(0,str(args.repo));sys.path.insert(0,str(args.ocio_runtime))
    from car_references.video01 import lookout_sky_refinement as model
    from car_references.infra.fit_display_color import make_processor
    from car_references.video01.opening_atmosphere import SOLAR_DIRECTION,sky_radiance
    from car_references.video01.photo_return_refinement import ray as return_ray
    cpu=make_processor(args.ocio_config)
    display=lambda rgb:np.asarray(cpu.applyRGB(np.asarray(rgb).tolist()))*255.
    inputs_path=args.repo/'car_references/qa/V01_R12_LOOKOUT_SKY_SPARSE_INPUT.json'
    inputs=json.loads(inputs_path.read_text())
    assert inputs['world_fields']==model.CLOUD_FIELDS
    assert digest(args.reference)==REFERENCE_SHA
    source_path=args.repo/'car_references/assets'/model.SOURCE['path']
    assert digest(source_path)==model.SOURCE['sha256'] and source_path.stat().st_size==model.SOURCE['bytes']
    source_rgb=read_hdr(source_path)
    components=model.isolate_source_components(source_rgb)
    old_path=args.old_hdr or args.repo/'car_references/assets/sky/kloofendal_48d_partly_cloudy_puresky_2k.hdr'
    assert digest(old_path)=='5244534e9cf5b606f2ff513aa00ddb161b0a4826ffd88a0d3bd03ac29247d198'
    original_rgb=read_hdr(old_path)
    selector='+'.join('eq(n\\,%d)'%f for f in FRAMES)
    decoded=subprocess.check_output(['ffmpeg','-v','error','-i',str(args.reference),'-vf','select='+selector,
                                     '-fps_mode','vfr','-f','rawvideo','-pix_fmt','rgb24','pipe:1'])
    source_frames=np.frombuffer(decoded,np.uint8).reshape(len(FRAMES),1920,1080,3)
    records={}
    for path in args.evidence.glob('car-receipts-*/frame_records.json'):
        for record in json.loads(path.read_text()):
            if record['frame_zero_based'] in FRAMES:
                records[record['frame_zero_based']]=(record,path)
    result={'schema':'V01_R12_LOOKOUT_SKY_NUMERIC_AND_ACTUAL_BASELINE_AUDIT',
            'status':'CANDIDATE_NOT_NATIVE_RENDERED','visual_pass':False,'motion_pass':False,
            'reference_sha256':REFERENCE_SHA,'probe_sha256':digest(__file__),
            'module_sha256':digest(model.__file__),'sparse_input_sha256':digest(inputs_path),
            'source_asset':model.SOURCE,'ocio_config_sha256':digest(args.ocio_config),
            'baseline_commit':H_COMMIT,'baseline_run_id':'49174104829',
            'source_video_pixels_in_production':False,'frames':[],'encoded_atlases':[],
            'graph_contract':{'install_last':'After opening/portrait/return overrides',
                'old_surface':'Unmodified old source drives input1 of IsCameraRay MixShader',
                'new_surface':'New Background drives input2; Strength1',
                'world_volume':'Original output Volume links unchanged',
                'camera_and_physical_graph_guard':'Runtime snapshots must match exactly before/after',
                'S04_S06':'No new nodes, images, lights, materials, or optics',
                'native_guard_unexecuted':True},
            'color_transfer':'L=(1-alpha)*clear_base + moment*cloud_RGB(z) + foreground_solar_halo; alpha and moment decoded Non-Color',
            'native_grading_limit':'Scalar OCIO does not model finite native glare, atmosphere, DOF, or auxiliary capture',
            'mask_limits':'Numeric angular masks are not rendered footage or a similarity score'}
    board=Image.new('RGB',(1080,4*430),(24,24,27));draw=ImageDraw.Draw(board);board_index=0
    for index,frame in enumerate(FRAMES):
        record,path=records[frame];assert record['fps']==24. and record['source']['git_sha']==H_COMMIT
        assert record['source']['run_id']=='49174104829'
        native_path=args.evidence/'recovered/frames'/('frame_%06d.png'%frame)
        assert digest(native_path)==record['sha256']
        native=np.asarray(Image.open(native_path).convert('RGB'))
        assert native.shape==(960,540,3)
        src=source_frames[index];source_small=np.asarray(Image.fromarray(src).resize((540,960),Image.Resampling.LANCZOS))
        x0,y0,x1,y1=ROI[frame];sr=source_small[y0//2:y1//2,x0//2:x1//2];nr=native[y0//2:y1//2,x0//2:x1//2]
        entry={'frame':frame,'timestamp_seconds':frame/24.,'shot':SHOTS[frame],
               'native_sha256':digest(native_path),'native_dimensions':[540,960],
               'receipt_sha256':digest(path),'source':record['source'],
               'reference_decoded_RGB_sha256':hashlib.sha256(src.tobytes()).hexdigest(),
               'reference_rect_px':ROI[frame],
               'warm_detail':{'reference':warm_detail_stats(sr),'native_H':warm_detail_stats(nr)}}
        context=model.scope(frame,SHOTS[frame]);entry['scope']=context
        if context['active']:
            y,x=np.mgrid[y0:y1:2,x0:x1:2];directions=rays(record['camera'],x,y)
            alpha,moment=model.cloud_field(directions,context['epoch'],components)
            entry['candidate_numeric_coverage']=covering_stats(alpha)
            if SHOTS[frame] in (2,3,7,17,18):
                entry['old_numeric_luma_mask']=covering_stats(original_alpha(directions,original_rgb))
            # Unobstructed scalar field only, with no source or native pixels.
            yy,xx=np.mgrid[0:800:4,0:1080:4]
            aa,_=model.cloud_field(rays(record['camera'],xx,yy),context['epoch'],components)
            if args.mask_board:
                x=board_index%2*540;y=board_index//2*430
                im=Image.fromarray(np.rint(aa*255.).astype(np.uint8)).resize((540,400))
                board.paste(im.convert('RGB'),(x,y+28));draw.text((x+8,y+7),f'F{frame}: NUMERIC CLOUD ALPHA; NOT A RENDER',fill='white');board_index+=1
        result['frames'].append(entry)
    if args.mask_board:
        args.mask_board.parent.mkdir(parents=True,exist_ok=True);board.crop((0,0,1080,math.ceil(board_index/2)*430)).save(args.mask_board)
        result['numeric_mask_board_sha256']=digest(args.mask_board)
    result['sparse_clear_fit']=inputs['clear_profile_fit']
    result['old_pipeline_crosscheck']=[]
    errors=[]
    for row in inputs['clear_profile_fit']['rows']:
        if row['frame'] not in (32,52):continue
        d=np.array(row['direction']);alpha=float(original_alpha(d[None,:],original_rgb)[0])
        z=(0.,.075,.20,.48,1.);colors=np.array(((.55,.52,.43),(.28,.38,.46),(.18,.31,.44),(.16,.29,.43),(.12,.24,.39)))
        clear=np.array([np.interp(d[2],z,colors[:,c]) for c in range(3)])
        predicted=display(((1-alpha)*clear+alpha*np.array((.70,.67,.57)))*.85)
        error=predicted-np.array(row['native_rgb']);errors.extend(error)
        result['old_pipeline_crosscheck'].append({'frame':row['frame'],'pixel':row['pixel'],
            'old_mask_alpha':alpha,'scalar_old_model_rgb':predicted.tolist(),'actual_H_rgb':row['native_rgb'],
            'residual_rgb':error.tolist()})
    result['old_pipeline_crosscheck_MAE_RGB8']=float(np.abs(errors).mean())
    result['clear_pixel_candidate_effects']=[]
    for row in inputs['clear_profile_fit']['rows']:
        frame=row['frame'];shot={32:2,52:3,101:5,137:7,343:17}[frame]
        d=np.asarray(row['direction']);a,m=model.cloud_field(d,'return' if frame>=335 else 'early',components)
        clear=model.clear_radiance(d,row['sun'],shot);z=np.clip((d[2]-.12)/.5,0,1)
        cloud=np.asarray(model.CLOUD_LOW_RGB)*(1-z)+np.asarray(model.CLOUD_HIGH_RGB)*z
        result['clear_pixel_candidate_effects'].append({'frame':frame,'pixel':row['pixel'],
            'alpha_at_clear_ROI':float(a),'clear_only_rgb':display(clear).tolist(),
            'candidate_with_cloud_rgb':display(model.candidate_radiance(d,row['sun'],shot,a,m)).tolist(),
            'source_rgb':row['source_rgb']})
    # Exact S01 base preservation is independently checkable without Blender.
    solar=np.array(SOLAR_DIRECTION);directions=np.array([[0,1,0],[-.9,-.2,.3],[.2,.4,.8],solar])
    directions/=np.linalg.norm(directions,axis=1)[:,None]
    assert np.max(np.abs(model.clear_radiance(directions,solar,1)-np.array([sky_radiance(d) for d in directions])))<1e-12
    result['S01_clear_radiance_matches_inherited_exactly']=True
    for frame,shot in ((144,8),(300,16),(393,19)):
        try:model.scope(frame,shot)
        except ValueError:continue
        raise AssertionError('Sky helper accepts a forbidden shot')
    assert not model.scope(82,4)['active'] and not model.scope(114,6)['active']
    assert model.scope(147,7)['active'] and model.scope(392,18)['active']
    result['explicit_scope_guard_checked']=True
    # Approximate RGBE midpoint convention sensitivity. This is not native proof.
    steps=np.exp2(np.floor(np.log2(np.maximum(source_rgb.max(-1),1e-10)))-7.)
    alternate=model.isolate_source_components(source_rgb+.5*steps[...,None])
    result['RGBE_half_bin_robustness']={k:{'integer_decode_pixels':v['licensed_source_pixels'],
        'half_bin_decode_pixels':alternate[k]['licensed_source_pixels'],
        'both_crop_borders_clear':v['clear_crop_border'] and alternate[k]['clear_crop_border']} for k,v in components.items()}
    for epoch in ('early','return'):
        start=time.perf_counter();atlas=model.encode_world_field(epoch,components)
        result['encoded_atlases'].append({'epoch':epoch,'recipe_sha256':model._hash(model.recipe_contract(epoch)),
            'dimensions':list(model.IMAGE_SIZE),'RGBA8_bottom_up_numeric_sha256':hashlib.sha256(atlas.tobytes()).hexdigest(),
            'numeric_encoding_seconds':time.perf_counter()-start,
            'is_native_Blender_hash':False,'native_hash_and_float32_reopen_required':True,
            'quantization_alpha_max_error':.5/255.,'native_expected_name':model.IMAGE_NAMES[epoch],
            'no_frame_or_camera_argument':True})
    result['protected_module_sha256']={name:digest(args.repo/'car_references/video01'/name) for name in (
        'golden_camera_sky.py','opening_atmosphere.py','portrait_lookout_refinement.py',
        'lookout_phone_bundle.py','sunset_sky.py','coastal_atmosphere.py','layered_cloud_refinement.py',
        'photo_return_refinement.py','physical_phone.py','listing_phone_motion_refinement.py')}
    result['known_return_camera_residual']={'observation':'Source F360→370 zooms around the image principal point; native lens41/pose hold afterF357',
        'three_landmark_scale':.91067202,'principal_px':[538.22157104,964.88331266],
        'similarity_residual_RMS_px':.2887893457,'source_cloud_382_NCC':.9955129991,
        'source_cloud_382_scale_from360':.81,'native_camera_change_in_this_candidate':False,
        'status':'Independent camera helper is required; do not animate cloud field to compensate'}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'output':str(args.output),'old_pipeline_MAE':result['old_pipeline_crosscheck_MAE_RGB8'],
                      'fit_clear_MAE':inputs['clear_profile_fit']['fit_mae'],
                      'native_pass':False,'atlas_hashes':result['encoded_atlases']},indent=2))


if __name__=='__main__':main()
