"""Ordinary same-frame S07/S08 transition candidate, awaiting full motion QA.

Retains the reviewed native TPS and UV-field implementation. The complete
142..151 interval includes the source-observed early fade;139..141 remain
the original outgoing scene and152 is the original incoming scene. Actual
native components, source identity and PNG chains remain mandatory.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import time

SCHEMA = 'V01_S07_S08_NATIVE_UV_TRANSITION_R21'
FRAME_RANGE = (142,151)


def applies(frame):
    return type(frame) is int and FRAME_RANGE[0] <= frame <= FRAME_RANGE[1]


def recipe(frame):
    if not applies(frame):
        raise ValueError('Ordinary S07/S08 UV transition is scoped to142..151')
    from .s07_uv_onset_diagnostic_r18 import warp_weight,WARP_WEIGHTS
    return {'type':'crossfade','method':SCHEMA,'range':list(FRAME_RANGE),
            'from_shot':'V01_S07','to_shot':'V01_S08',
            'from_shot_override':7,'to_shot_override':8,'alpha':warp_weight(frame),
            'native_component_shots':['V01_S07','V01_S08'],
            'weights_by_frame':{str(f):WARP_WEIGHTS[f] for f in range(142,152)},
            'weight_status':'RETAINED_TPS_CORRESPONDENCE_WEIGHT_NOT_SOURCE_OPACITY',
            'spatial_edit_status':'CONTINUOUS_NATIVE_SEQUENCE_CANDIDATE_PENDING_ACTUAL_REVIEW',
            'requires_final_composite':True,'diagnostic_only':False,
            'ordinary_activation':True,'reference_pixels_used':False}


def profile():
    from . import phone_road_uv_onset_r18 as uv
    result=dict(uv.PROFILE)
    # AV145 retained the Capture caption correctly, but retained the lower
    # phone frame too strongly. Independent bottom and header timing keep
    # that caption while releasing the casing, as observed in the source.
    result.update({'header_start_left':143.10,'bottom_time':[142.0,145.0]})
    return result


def validate_completed_component_contract(transition,frame):
    declared=recipe(frame)
    if transition.get('recipe')!=declared:
        raise ValueError('Ordinary UV transition changed its frame-specific recipe')
    components=transition.get('components',[])
    if [c.get('shot') for c in components]!=declared['native_component_shots']:
        raise ValueError('Ordinary UV transition needs its two actual native components')
    if transition.get('pose_diagnostic_only') or transition.get('ordinary_activation') is not True:
        raise ValueError('Ordinary transition cannot be replaced by diagnostic footage')
    return declared['native_component_shots']


def finish(png,declared,components,frame,output):
    if (os.environ.get('GITHUB_ACTIONS')!='true' or not os.environ.get('GITHUB_RUN_ID')
            or not os.environ.get('GITHUB_SHA')):
        raise RuntimeError('Ordinary native UV finishing executes only on GitHub')
    if declared!=recipe(frame):
        raise ValueError('Ordinary native UV finishing received another recipe')
    import numpy as np
    from . import phone_road_uv_onset_r18 as uv
    from . import phone_road_semantic_transition_r14 as base
    start=time.monotonic();uv._check_pins()
    observations,points=uv._checked_components(components,frame,['V01_S07','V01_S08'])
    if frame in (142,143):
        metadata=components[1].get('builder_metadata') or {}
        cohort=metadata.get('sunset_onset_environment_r21') or {}
        persistence=metadata.get('sunset_onset_environment_r21_persistence') or {}
        if (cohort.get('actual_reference_frame')!=frame or cohort.get('static_construction_frame')!=144
                or cohort.get('paint_cohort_applied') is not True
                or persistence.get('actual_native_save_reopen_performed') is not True
                or not persistence.get('before') or persistence['before']!=persistence.get('after')):
            raise RuntimeError('Early ordinary S08 component lacks its actual saved/reopened world and camera')
    source=components[0]['source'];uv._current_producer(source)
    output=Path(output).resolve();files=[(output/c['file']).resolve() for c in components]
    if any(not p.is_relative_to(output) or p.suffix!='.png' for p in files):
        raise ValueError('Ordinary UV component left this native job output')
    hashes=[uv._sha(p) for p in files]
    if hashes!=[c['sha256'] for c in components]:
        raise RuntimeError('Ordinary native component changed before finishing')
    width,height=components[0]['width'],components[0]['height']
    if (abs(width/height-9./16.)>1.e-8 or components[0]['engine']!='CYCLES'
            or components[0]['device']!='CPU'):
        raise ValueError('Ordinary transition requires native portrait Cycles components')
    a,b=[base._decode(p,width,height) for p in files]
    weight=declared['alpha'];middle=(1.-weight)*points[0]+weight*points[1]
    map_a,proof_a=base.sampling_map(base.fit_displacement(middle,points[0]),width,height)
    map_b,proof_b=base.sampling_map(base.fit_displacement(middle,points[1]),width,height)
    aa,bb=base.bilinear(a,map_a),base.bilinear(b,map_b)
    baseline_alpha=base.spatial_alpha(width,height,weight)
    phone=components[0]['builder_metadata']['handheld_phone']
    inverse,sides,projection=uv.uv_projection(observations[0],phone)
    uv_points=uv.map_to_uv(map_a,inverse,width,height)
    selected_profile=profile()
    alpha=uv.uv_alpha(baseline_alpha,uv_points,frame,sides,profile=selected_profile)
    result=np.clip(np.rint(aa*(1.-alpha[...,None])+bb*alpha[...,None]),0,255).astype(np.uint8)
    uv._write_rgb(Path(png),result)
    if [uv._sha(p) for p in files]!=hashes:
        raise RuntimeError('Ordinary transition changed its original native components')
    proof={'outgoing_map':proof_a,'incoming_map':proof_b,'native_uv_projection':projection,
           'profile':selected_profile,'profile_sha256':uv._payload_sha(selected_profile),
           'retained_R14_TPS_module_sha256':uv.BASE_MODULE_SHA256,
           'retained_native_capture_module_sha256':uv.CAPTURE_MODULE_SHA256,
           'shared_UV_field_module_sha256':uv._sha(uv.__file__),
           'alpha_min_max_mean':[float(alpha.min()),float(alpha.max()),float(alpha.mean())],
           'alpha_float32_sha256':hashlib.sha256(alpha.astype('<f4').tobytes()).hexdigest(),
           'source_reference_pixels_or_masks_used':False,'ordinary_activation':True,
           'visual_pass':False,'motion_pass':False}
    return {'recipe':declared,'components':components,'frame_zero_based':frame,
            'source_plan_id':source['plan_id'],'source_commit':source['git_sha'],
            'blend_domain':'DISPLAY_RGB_AFTER_EACH_NATIVE_SCENE_TRANSFORM',
            'blend_expression':'Native TPS with bounded actual-screen-UV regional timing',
            'title_applied_in_components':False,'method_module_sha256':uv._sha(__file__),
            'proof':proof,'composite_seconds':round(time.monotonic()-start,3),
            'mixed_png_sha256_before_title':uv._sha(png),
            'status':'ORDINARY_NATIVE_TRANSITION_PENDING_CONTINUOUS_IMAGE_AND_MOTION_REVIEW',
            'pose_diagnostic_only':False,'ordinary_activation':True}
