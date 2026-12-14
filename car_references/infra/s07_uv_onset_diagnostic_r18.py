"""Lightweight declaration gate for the isolated native S07 onset experiment.

No NumPy, Blender or image library is imported by this planner-side module.
The candidate is not an ordinary transition and cannot authorize final footage.
"""
from __future__ import annotations

import math

SCHEMA = 'V01_S07_S08_NATIVE_UV_ONSET_DIAGNOSTIC_R18'
FLAG = 's07_uv_onset_diagnostic_frames'
CANARY_FRAMES = (141, 143, 145, 147, 149, 151)
EVALUATION_RANGE = (139, 152)
# Existing integer-frame TPS weights144..151 are retained exactly. Only the
# preceding, previously unrendered two-component interval is extended.
WARP_WEIGHTS = {139:0., 140:0., 141:0., 142:.025, 143:.055, 144:.10,
                145:.24, 146:.43, 147:.64, 148:.80, 149:.90,
                150:.96, 151:.99, 152:1.}


def validate_request(request):
    if FLAG not in request:
        return False
    frames = request[FLAG]
    if (not isinstance(frames, list) or not frames
            or any(type(v) is not int for v in frames)
            or frames != sorted(set(frames))
            or not set(frames).issubset(CANARY_FRAMES)
            or not set(frames).issubset(request.get('frames', []))
            or request.get('stage') != 'env_canary'
            or request.get('save_blend') is not True
            or request.get('character_activation')
            or request.get('audit_mode') or request.get('native_shot_overrides')):
        raise ValueError('R18 UV onset requires explicit saved141/143/145/147/149/151 environment canaries')
    for key, values in request.items():
        if key != FLAG and (key.endswith('_diagnostic_frames')
                            or key in ('s07_semantic_transition_frames', 'component_probe_frames')):
            if not isinstance(values, list) or set(frames).intersection(values):
                raise ValueError('R18 UV onset cannot share a frame with another diagnostic or transition operator')
    return True


def warp_weight(frame):
    """Monotone C1 interpolation of retained keys, not a scalar opacity edit."""
    if isinstance(frame, bool) or not isinstance(frame, (int, float)) or not math.isfinite(frame):
        raise ValueError('R18 frame must be finite')
    if not EVALUATION_RANGE[0] <= frame <= EVALUATION_RANGE[1]:
        raise ValueError('R18 frame outside the declared139..152 evaluation range')
    lo = int(math.floor(frame))
    if frame == lo:
        return WARP_WEIGHTS[lo]
    hi = lo+1
    def slope(index):
        if index in (EVALUATION_RANGE[0], EVALUATION_RANGE[1]):
            return 0.
        left = WARP_WEIGHTS[index]-WARP_WEIGHTS[index-1]
        right = WARP_WEIGHTS[index+1]-WARP_WEIGHTS[index]
        return 0. if left*right <= 0 else 2.*left*right/(left+right)
    t = frame-lo
    value = ((2*t**3-3*t*t+1)*WARP_WEIGHTS[lo]
             +(t**3-2*t*t+t)*slope(lo)
             +(-2*t**3+3*t*t)*WARP_WEIGHTS[hi]
             +(t**3-t*t)*slope(hi))
    if not WARP_WEIGHTS[lo]-1.e-12 <= value <= WARP_WEIGHTS[hi]+1.e-12:
        raise RuntimeError('R18 monotone warp interpolation escaped its keys')
    return value


def recipe(frame):
    if type(frame) is not int or frame not in CANARY_FRAMES:
        raise ValueError('R18 native recipe is restricted to its six declared canaries')
    return {
        'type':'crossfade', 'method':SCHEMA,
        'range':list(EVALUATION_RANGE), 'from_shot':'V01_S07', 'to_shot':'V01_S08',
        'from_shot_override':7, 'to_shot_override':8,
        'alpha':warp_weight(frame),
        'native_component_shots':['V01_S07'] if frame == 141 else ['V01_S07','V01_S08'],
        'zero_alpha_outgoing_identity':frame == 141,
        'early_incoming_static_cohort':{'actual_frame':143,'construction_frame':144}
            if frame == 143 else None,
        'weights_by_frame':{str(k):v for k,v in WARP_WEIGHTS.items()},
        'weight_status':'RETAINED_TPS_CORRESPONDENCE_WEIGHT_NOT_SOURCE_OPACITY',
        'spatial_edit_status':'DIAGNOSTIC_NATIVE_UV_FIELD_PENDING_ACTUAL_SOURCE_REVIEW',
        'requires_final_composite':True, 'diagnostic_only':True,
        'ordinary_activation':False, 'reference_pixels_used':False,
    }


def validate_completed_component_contract(transition, frame, request):
    """Outer receipt check, including the exact-zero single-component holdout.

    This does not relax source, PNG, native runtime or save/reopen checks in
    the caller. It only declares the correct number of native components.
    """
    validate_request(request)
    declared=recipe(frame)
    if frame not in request[FLAG] or transition.get('recipe') != declared:
        raise ValueError('Completed UV transition differs from the explicit saved diagnostic')
    components=transition.get('components',[])
    if [value.get('shot') for value in components] != declared['native_component_shots']:
        raise ValueError('Completed UV transition has the wrong native component order/count')
    if frame == 141:
        proof=transition.get('proof') or {}
        sha=components[0].get('sha256')
        if (not isinstance(sha,str) or len(sha)!=64 or any(c not in '0123456789abcdef' for c in sha)
                or proof.get('zero_alpha_exact') is not True
                or proof.get('native_component_count') != 1
                or proof.get('incoming_component_built') is not False
                or proof.get('TPS_resampling_performed') is not False
                or proof.get('before_title_applied') is not False
                or proof.get('native_png_identity_sha256') != sha
                or proof.get('before_png_sha256') != sha
                or transition.get('mixed_png_sha256_before_title') != sha
                or proof.get('before_file') != 'receipts/transition_comparisons/frame_000141_R14_BEFORE.png'):
            raise ValueError('F141 singleton requires exact same native PNG identity and zero-alpha proof')
    return declared['native_component_shots']
