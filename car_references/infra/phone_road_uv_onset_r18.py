"""Bounded S07/S08 onset candidate using the actual native screen UV plane.

The renderer supplies two fresh, title-free native components at one absolute
frame. Existing TPS math and144..151 warp keys stay unchanged. A continuous
analytic UV field tests the observed order of region disappearance. It does
not alter the physical phone, camera, material, screen capture or mesh.

Only GitHub may run finish(). Pure projection/field checks are available
without opening images or running Blender. Reference video pixels and masks
are never runtime inputs. This module is diagnostic until actual review.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

import numpy as np

from . import phone_road_semantic_transition_r14 as base
from .s07_uv_onset_diagnostic_r18 import SCHEMA, CANARY_FRAMES, EVALUATION_RANGE, recipe, warp_weight

BASE_MODULE_SHA256 = '91598141836568ccea8516968d35e5802485bd7df4f4fe62d78aeb039e6c0bf3'
CAPTURE_MODULE_SHA256 = '7d92add9aae3ee3a926cfd8feed216fb30d7045415d60cb09a1764dd6e9d49b8'
PROFILE = {
    'upper_right_centre_uv_top':[1.02,.08], 'upper_right_width_uv':[.23,.22],
    'upper_right_time':[141.4,144.8],
    'header_y_top':.14, 'header_halfwidth':.095,
    'header_start_left':143.60, 'header_start_right':145.40, 'header_duration':1.85,
    'bottom_q_range':[.64,.94], 'bottom_time':[143.0,146.6],
    'capture_q':.72, 'capture_halfwidth':.105, 'capture_time':[145.0,147.0],
    'notch_centre_uv_top':[.4958,.0341], 'notch_halfwidth_uv':[.165,.038],
    'notch_release_time':[144.25,147.0],
    'side_sigma_uv':.020, 'side_vertical_start':[.28,.43],
    'side_vertical_end':[1.00,1.12], 'side_release_time':[146.2,149.4],
    'interpretation':'Sparse regional visibility order, not recovered source alpha or author editing parameters',
}


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _payload_sha(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def _hex_identity(value, length=64):
    return isinstance(value,str) and re.fullmatch(r'[0-9a-f]{'+str(length)+'}',value) is not None


def _producer(component):
    source = component.get('source')
    if (not isinstance(source,dict) or not _hex_identity(source.get('plan_id'))
            or not _hex_identity(source.get('git_sha'),40)):
        raise ValueError('R18 native component lacks a valid immutable producer identity')
    for key in ('run_id','run_attempt'):
        value = source.get(key)
        if (isinstance(value,bool) or not isinstance(value,(str,int))
                or re.fullmatch(r'[1-9][0-9]*',str(value)) is None):
            raise ValueError('R18 native component lacks a positive producer '+key)
    return source


def _current_producer(source):
    if source['git_sha'] != os.environ['GITHUB_SHA'] or str(source['run_id']) != os.environ['GITHUB_RUN_ID']:
        raise ValueError('R18 component producer is not this actual GitHub run/commit')
    attempt = os.environ.get('GITHUB_RUN_ATTEMPT')
    if attempt is not None and str(source['run_attempt']) != attempt:
        raise ValueError('R18 component producer is not this actual GitHub run attempt')


def _finite(value, shape, label):
    value = np.asarray(value,dtype=np.float64)
    if value.shape != shape or not np.isfinite(value).all():
        raise ValueError('Invalid finite R18 '+label)
    return value


def _smooth(value):
    value = np.clip(value,0.,1.)
    return value*value*(3.-2.*value)


def _ramp(value, span):
    return _smooth((value-span[0])/(span[1]-span[0]))


def _check_pins():
    from . import phone_road_native_semantics_r14 as capture
    if _sha(base.__file__) != BASE_MODULE_SHA256 or _sha(capture.__file__) != CAPTURE_MODULE_SHA256:
        raise RuntimeError('R18 requires the reviewed unchanged R14 TPS and native-capture modules')


def uv_projection(observation, phone):
    """Derive image-normalized <-> actual UV homography and recheck landmarks."""
    if (observation.get('shot') != 'V01_S07'
            or observation.get('coordinate_gate') != [1080,1920]
            or observation.get('scene_mutated') is not False
            or not _hex_identity(observation.get('scene_state_sha256_before'))
            or not _hex_identity(observation.get('scene_state_sha256_after'))
            or observation.get('scene_state_sha256_before') != observation.get('scene_state_sha256_after')):
        raise ValueError('R18 UV field requires unchanged actual S07 observations')
    mapping = observation.get('screen_mapping') or {}
    camera = observation.get('main_camera') or {}
    if (camera.get('type') != 'PERSP' or mapping.get('screen_object') != 'V01 HANDHELD PHONE screen'
            or mapping.get('pixels_read') is not False
            or mapping.get('reference_bounds_or_source_pixels_used') is not False
            or not 0. <= mapping.get('all_loop_max_residual_m', math.inf) <= 2.e-6):
        raise ValueError('R18 requires the existing native affine screen and perspective camera proof')
    affine = _finite(mapping.get('matrix_uv1_to_world_m'),(3,3),'UV world affine')
    camera_world = _finite(camera.get('world_matrix'),(4,4),'camera matrix')
    view = _finite(camera.get('view_frame_local'),(4,3),'camera view frame')
    if np.max(view[:,2]) >= -1.e-8 or np.max(np.abs(view[:,2]-view[0,2])) > 1.e-7:
        raise ValueError('R18 camera plane is not a finite forward perspective gate')
    slopes = view[:,:2]/(-view[:,2,None])
    left,right = float(slopes[:,0].min()),float(slopes[:,0].max())
    bottom,top = float(slopes[:,1].min()),float(slopes[:,1].max())
    if right-left < 1.e-8 or top-bottom < 1.e-8:
        raise ValueError('Collapsed R18 camera image gate')
    world_columns = np.vstack((affine.T,[0.,0.,1.]))
    local = np.linalg.solve(camera_world,world_columns)
    depth = -local[2]
    homography = np.vstack(((local[0]-left*depth)/(right-left),
                            (top*depth-local[1])/(top-bottom),depth))
    condition = float(np.linalg.cond(homography))
    if not math.isfinite(condition) or condition > 1.e7:
        raise ValueError('Unstable R18 native UV homography')
    inverse = np.linalg.inv(homography)
    uv = np.asarray([row['auxiliary_uv_and_depth_m'][:2] for row in observation['landmarks']],float)
    pixels = np.asarray([row['pixel1080'] for row in observation['landmarks']],float)
    if uv.shape != pixels.shape or uv.ndim != 2 or uv.shape[1] != 2 or len(uv) != 8:
        raise ValueError('R18 native UV witnesses have changed identity or size')
    if not np.isfinite(uv).all() or not np.isfinite(pixels).all():
        raise ValueError('Nonfinite R18 native UV witnesses')
    projected = np.c_[uv,np.ones(len(uv))] @ homography.T
    if np.min(projected[:,2]) <= 1.e-8:
        raise ValueError('R18 screen witnesses lie behind the actual camera')
    predicted = projected[:,:2]/projected[:,2,None]*np.array([1080.,1920.])
    errors = np.linalg.norm(predicted-pixels,axis=1)
    if float(errors.max()) > .01:
        raise RuntimeError('R18 UV homography misses actual Blender native projections')
    lengths = _finite(mapping.get('uv_unit_edge_lengths_m'),(2,),'UV unit lengths')
    if np.max(np.abs(np.linalg.norm(affine[:2],axis=1)-lengths)) > 2.e-6:
        raise ValueError('R18 screen lengths disagree with actual affine geometry')
    width = phone.get('physical_case_width_m')
    if isinstance(width,bool) or not isinstance(width,(int,float)) or not .05 < width < .15:
        raise ValueError('R18 physical case width is unavailable')
    normalized_width = width/lengths[0]
    if not 1. <= normalized_width <= 1.15:
        raise ValueError('R18 case/screen ratio is outside the reviewed native phone')
    side_u = [(1.-normalized_width)/2.,(1.+normalized_width)/2.]
    proof = {
        'matrix_uv1_to_image_normalized':homography.tolist(),
        'matrix_image_normalized_to_uv1':inverse.tolist(),
        'condition':condition,'landmark_reprojection_errors_px1080':errors.tolist(),
        'landmark_max_error_px1080':float(errors.max()),
        'all_loop_plane_max_error_m':mapping['all_loop_max_residual_m'],
        'physical_case_width_m':width,'actual_uv_unit_width_m':float(lengths[0]),
        'native_case_side_u':side_u,
        'source_observation_sha256':_payload_sha(observation),
        'camera_and_screen_geometry_mutated':False,
        'source_mask_or_reference_pixels_used':False,
    }
    return inverse,side_u,proof


def map_to_uv(outgoing_map, inverse, width, height):
    points = np.asarray(outgoing_map,float)
    if points.shape != (height,width,2) or not np.isfinite(points).all():
        raise ValueError('R18 requires the checked outgoing TPS sampling map')
    homogeneous = np.concatenate((points/np.array([width-1.,height-1.]),
                                   np.ones((height,width,1))),axis=-1) @ inverse.T
    if not np.isfinite(homogeneous).all() or np.min(np.abs(homogeneous[...,2])) < 1.e-8:
        raise ValueError('R18 inverse UV projection crosses its horizon')
    return homogeneous[...,:2]/homogeneous[...,2,None]


def uv_alpha(base_alpha, uv, frame, side_u, *, profile=None):
    """One continuous, monotone-in-time field attached to the native phone."""
    warp_weight(frame)  # finite/range gate, separate from opacity.
    alpha = np.asarray(base_alpha,float)
    uv = np.asarray(uv,float)
    if uv.shape != alpha.shape+(2,) or not np.isfinite(uv).all() or not np.isfinite(alpha).all():
        raise ValueError('R18 alpha/UV shape or finite check failed')
    if float(alpha.min()) < 0. or float(alpha.max()) > 1.:
        raise ValueError('R18 baseline alpha is not a convex fraction')
    if frame <= 141.:
        return np.zeros_like(alpha)
    if frame >= 152.:
        return np.ones_like(alpha)
    u,q = uv[...,0],1.-uv[...,1]
    p = PROFILE if profile is None else profile
    ur = np.exp(-((u-p['upper_right_centre_uv_top'][0])/p['upper_right_width_uv'][0])**2
                -((q-p['upper_right_centre_uv_top'][1])/p['upper_right_width_uv'][1])**2)
    ur *= _ramp(frame,p['upper_right_time'])
    phone_band = _ramp(u,[-.12,0.])*(1.-_ramp(u,[1.,1.12]))
    header = np.exp(-((q-p['header_y_top'])/p['header_halfwidth'])**4)*phone_band
    header_start = p['header_start_left']+(p['header_start_right']-p['header_start_left'])*np.clip(u,0.,1.)
    header *= _smooth((frame-header_start)/p['header_duration'])
    lower = _ramp(q,p['bottom_q_range'])*phone_band*_ramp(frame,p['bottom_time'])
    capture = np.exp(-((q-p['capture_q'])/p['capture_halfwidth'])**4)*phone_band*_ramp(frame,p['capture_time'])
    reveal = 1.-(1.-ur)*(1.-header)*(1.-lower)*(1.-capture)
    alpha = 1.-(1.-alpha)*(1.-reveal)
    notch = np.exp(-((u-p['notch_centre_uv_top'][0])/p['notch_halfwidth_uv'][0])**4
                   -((q-p['notch_centre_uv_top'][1])/p['notch_halfwidth_uv'][1])**4)
    notch *= 1.-_ramp(frame,p['notch_release_time'])
    side = np.maximum(np.exp(-((u-side_u[0])/p['side_sigma_uv'])**2),
                      np.exp(-((u-side_u[1])/p['side_sigma_uv'])**2))
    side *= _ramp(q,p['side_vertical_start'])*(1.-_ramp(q,p['side_vertical_end']))
    side *= 1.-_ramp(frame,p['side_release_time'])
    hold = 1.-(1.-notch)*(1.-side)
    alpha *= 1.-hold
    if not np.isfinite(alpha).all() or float(alpha.min()) < -1.e-12 or float(alpha.max()) > 1.+1.e-12:
        raise RuntimeError('R18 analytic field escaped the convex range')
    return np.clip(alpha,0.,1.)


def _checked_components(components,frame,expected_shots):
    from . import phone_road_native_semantics_r14 as native
    if [x.get('shot') for x in components] != expected_shots:
        raise ValueError('R18 native component identities differ from the explicit contract')
    observations = []
    points = []
    for component in components:
        observation = component.get('native_transition_semantics') or {}
        if (component.get('frame_zero_based') != frame or component.get('blender_frame') != frame
                or component.get('title_composited') is not False
                or observation.get('frame_zero_based') != frame
                or observation.get('schema') != native.SCHEMA
                or observation.get('shot') != component['shot']
                or observation.get('module_sha256') != CAPTURE_MODULE_SHA256
                or observation.get('coordinate_gate') != [1080,1920]
                or observation.get('scene_mutated') is not False
                or not _hex_identity(observation.get('scene_state_sha256_before'))
                or not _hex_identity(observation.get('scene_state_sha256_after'))
                or observation.get('scene_state_sha256_before') != observation.get('scene_state_sha256_after')):
            raise ValueError('R18 same-frame native semantic identity/state check failed')
        rows = {r['id']:r for r in observation.get('landmarks',[])}
        if tuple(sorted(rows)) != native.LANDMARK_IDS:
            raise ValueError('R18 actual geometry landmark identities differ')
        observations.append(observation)
        points.append(np.asarray([rows[k]['pixel1080'] for k in native.LANDMARK_IDS],float)/1080.)
    sources = [_producer(component) for component in components]
    for index in range(1,len(components)):
        for key in ('plan_id','git_sha','run_id','run_attempt'):
            if sources[0][key] != sources[index][key]:
                raise ValueError('R18 native components have different immutable producers')
        if any(components[0].get(k) != components[index].get(k) for k in ('width','height','samples','engine','device')):
            raise ValueError('R18 native components use different render profiles')
    return observations,points


def _pair(components,frame):
    result=_checked_components(components,frame,['V01_S07','V01_S08'])
    if frame == 143:
        metadata=components[1].get('builder_metadata') or {}
        static=metadata.get('sunset_early_transition_r19') or {}
        persistence=metadata.get('sunset_early_transition_r19_persistence') or {}
        if (static.get('actual_reference_frame') != frame or static.get('static_construction_frame') != 144
                or static.get('paint_cohort_applied') is not True
                or persistence.get('actual_native_save_reopen_performed') is not True
                or not persistence.get('before') or persistence.get('before') != persistence.get('after')):
            raise RuntimeError('F143 incoming component lacks its explicit static-cohort and actual-camera reopen proof')
    return result


def _identity_component(components,frame):
    if frame != 141 or recipe(frame)['alpha'] != 0.:
        raise ValueError('Only the declared exact-zero F141 holdout may omit its unused incoming scene')
    return _checked_components(components,frame,['V01_S07'])


def _write_rgb(path,rgb):
    path.parent.mkdir(parents=True,exist_ok=True)
    height,width = rgb.shape[:2]
    result = subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24',
        '-s',f'{width}x{height}','-i','pipe:0','-frames:v','1','-c:v','png','-threads','1',str(path)],
        input=rgb.tobytes(),capture_output=True)
    if result.returncode or not path.is_file():
        raise RuntimeError('R18 PNG encoding failed: '+result.stderr.decode(errors='replace')[-1500:])


def finish(png,declared,components,frame,output):
    """GitHub-only paired comparison; both outputs use the same actual beauty."""
    start = time.monotonic()
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or not os.environ.get('GITHUB_RUN_ID')
            or not os.environ.get('GITHUB_SHA')):
        raise RuntimeError('R18 image finishing is restricted to the native GitHub job')
    if declared != recipe(frame):
        raise ValueError('R18 native recipe differs from the frozen diagnostic contract')
    _check_pins()
    identity = frame == 141
    observations,points = (_identity_component(components,frame) if identity else _pair(components,frame))
    source = components[0]['source']
    _current_producer(source)
    output = Path(output).resolve()
    files = [(output/x['file']).resolve() for x in components]
    if any(not p.is_relative_to(output) or p.suffix != '.png' for p in files):
        raise ValueError('R18 component image leaves the native job output')
    hashes = [_sha(p) for p in files]
    if hashes != [x['sha256'] for x in components]:
        raise RuntimeError('R18 native component PNG changed before finishing')
    width,height = components[0]['width'],components[0]['height']
    if abs(width/height-9./16.) > 1.e-8 or components[0]['engine'] != 'CYCLES' or components[0]['device'] != 'CPU':
        raise ValueError('R18 requires portrait native CPU Cycles components')
    if identity:
        phone=components[0]['builder_metadata']['handheld_phone']
        _,sides,projection_proof=uv_projection(observations[0],phone)
        witness_uv=np.asarray([r['auxiliary_uv_and_depth_m'][:2] for r in observations[0]['landmarks']],float)
        if np.any(uv_alpha(np.ones(len(witness_uv)),witness_uv,frame,sides)):
            raise RuntimeError('F141 analytic opacity must remain exactly zero')
        before=output/'receipts/transition_comparisons'/f'frame_{frame:06d}_R14_BEFORE.png'
        before.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(files[0],before);shutil.copyfile(files[0],Path(png))
        if _sha(before)!=hashes[0] or _sha(png)!=hashes[0] or _sha(files[0])!=hashes[0]:
            raise RuntimeError('F141 native outgoing identity bytes changed')
        return {'recipe':declared,'components':components,'frame_zero_based':frame,
            'source_plan_id':source['plan_id'],'source_commit':source['git_sha'],
            'blend_domain':'EXACT_NATIVE_PNG_IDENTITY_ZERO_ALPHA',
            'blend_expression':'One fresh outgoing S07, exact native PNG bytes before/after',
            'title_applied_in_components':False,'method_module_sha256':_sha(__file__),
            'proof':{'native_uv_projection':projection_proof,'zero_alpha_exact':True,
                'native_component_count':1,'incoming_component_built':False,'TPS_resampling_performed':False,
                'same_native_components_before_after':True,'additional_beauty_renders':0,
                'before_file':str(before.relative_to(output)),'before_png_sha256':hashes[0],
                'before_title_applied':False,'native_png_identity_sha256':hashes[0],
                'source_reference_pixels_or_masks_used':False,'ordinary_activation':False,
                'visual_pass':False,'motion_pass':False},
            'composite_seconds':round(time.monotonic()-start,3),'mixed_png_sha256_before_title':_sha(png),
            'status':'R19_ZERO_ALPHA_NATIVE_OUTGOING_IDENTITY_NOT_VISUAL_OR_MOTION_PASS',
            'pose_diagnostic_only':True,'ordinary_activation':False}
    a,b = [base._decode(p,width,height) for p in files]
    weight = declared['alpha']
    middle = (1.-weight)*points[0]+weight*points[1]
    map_a,proof_a = base.sampling_map(base.fit_displacement(middle,points[0]),width,height)
    map_b,proof_b = base.sampling_map(base.fit_displacement(middle,points[1]),width,height)
    aa,bb = base.bilinear(a,map_a),base.bilinear(b,map_b)
    baseline_alpha = base.spatial_alpha(width,height,weight)
    phone = components[0]['builder_metadata']['handheld_phone']
    inverse,sides,projection_proof = uv_projection(observations[0],phone)
    uv = map_to_uv(map_a,inverse,width,height)
    alpha = uv_alpha(baseline_alpha,uv,frame,sides)
    result = np.clip(np.rint(aa*(1.-alpha[...,None])+bb*alpha[...,None]),0,255).astype(np.uint8)
    if frame <= 141:
        if not np.array_equal(result,a):
            raise RuntimeError('R18 clean holdout must be the exact native outgoing image')
        baseline = a.copy()
    elif frame < 144:
        baseline = a.copy()  # Original ordinary pipeline was one clean S07 frame.
    else:
        baseline = np.clip(np.rint(aa*(1.-baseline_alpha[...,None])+bb*baseline_alpha[...,None]),0,255).astype(np.uint8)
    before = output/'receipts/transition_comparisons'/f'frame_{frame:06d}_R14_BEFORE.png'
    _write_rgb(before,baseline)
    _write_rgb(Path(png),result)
    if [_sha(p) for p in files] != hashes:
        raise RuntimeError('R18 comparison altered an original native component')
    evidence = {
        'outgoing_map':proof_a,'incoming_map':proof_b,'native_uv_projection':projection_proof,
        'retained_R14_TPS_module_sha256':BASE_MODULE_SHA256,
        'retained_native_capture_module_sha256':CAPTURE_MODULE_SHA256,
        'same_native_components_before_after':True,'additional_beauty_renders':0,
        'alpha_min_max_mean':[float(alpha.min()),float(alpha.max()),float(alpha.mean())],
        'baseline_alpha_min_max_mean':[float(baseline_alpha.min()),float(baseline_alpha.max()),float(baseline_alpha.mean())],
        'alpha_float32_sha256':hashlib.sha256(alpha.astype('<f4').tobytes()).hexdigest(),
        'profile':PROFILE,'profile_sha256':_payload_sha(PROFILE),
        'before_file':str(before.relative_to(output)),'before_png_sha256':_sha(before),
        'before_title_applied':False,
        'baseline_basis':'Original clean S07 before144; unchanged R14 semantic result from144 onward',
        'reference_pixels_or_masks_used':False,'scene_camera_phone_mesh_material_changed':False,
        'visual_pass':False,'motion_pass':False,'ordinary_activation':False,
    }
    return {'recipe':declared,'components':components,'frame_zero_based':frame,
        'source_plan_id':source['plan_id'],'source_commit':source['git_sha'],
        'blend_domain':'DISPLAY_RGB_AFTER_EACH_NATIVE_SCENE_TRANSFORM',
        'blend_expression':'Native TPS sampling with bounded actual-screen-UV temporal reveal/hold field',
        'title_applied_in_components':False,'method_module_sha256':_sha(__file__),
        'proof':evidence,'composite_seconds':round(time.monotonic()-start,3),
        'mixed_png_sha256_before_title':_sha(png),
        'status':'R18_NATIVE_UV_ONSET_DIAGNOSTIC_NOT_VISUAL_OR_MOTION_PASS',
        'pose_diagnostic_only':True,'ordinary_activation':False}
