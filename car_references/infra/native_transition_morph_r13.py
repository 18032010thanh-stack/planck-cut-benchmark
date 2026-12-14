"""Inactive classical two-native-component transition diagnostic.

All color samples come from the two input Blender RGB images. The flow field
is an editing inference, not recovered authoring data or physical scene motion.
This module has no production callsite, file loader, reference input or model.
"""
from __future__ import annotations

import hashlib
import math
import numpy as np

PARAMETERS = {
    'schema': 'NATIVE_BIDIRECTIONAL_DIS_MORPH_R13_DIAGNOSTIC',
    'preset': 'MEDIUM', 'finest_scale': 0,
    'mean_normalization': True, 'spatial_propagation': True,
    'variational_refinement_iterations': 5,
    'roundtrip_base_px': 1.5, 'roundtrip_displacement_fraction': .02,
    'roundtrip_reject_sigma': 3., 'max_displacement_diagonal_fraction': .25,
    'transport_min_determinant': .10, 'transport_min_singular_value': .15,
    'transport_max_singular_value': 4.,
    'transport': 'NORMALIZED_BILINEAR_FORWARD_SPLAT',
    'unsupported_transport': 'ORIGINAL_NATIVE_COMPONENT_AT_SAME_PIXEL',
    'rgb_domain': 'DISPLAY_RGB_AFTER_EACH_NATIVE_SCENE_TRANSFORM',
    'reference_pixels_or_semantic_hand_masks': False,
    'learned_weights': False,
}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def array_sha(value):
    return hashlib.sha256(np.ascontiguousarray(value).tobytes()).hexdigest()


def summarize(value):
    values = np.asarray(value, dtype=np.float64)
    require(values.size and np.isfinite(values).all(), 'Diagnostic array must be finite and nonempty')
    return {'minimum': float(values.min()), 'maximum': float(values.max()),
            'mean': float(values.mean()),
            'p50_p90_p95_p99': [float(v) for v in np.percentile(values, [50, 90, 95, 99])]}


def validate_images(a, b):
    require(a.dtype == b.dtype == np.uint8 and a.shape == b.shape and a.ndim == 3 and a.shape[2] == 3,
            'Morph requires equal native uint8 RGB inputs')
    require(min(a.shape[:2]) >= 2, 'Image dimensions too small for a transport Jacobian')


def estimate_fields(a, b, cv2):
    validate_images(a, b)
    gray_a = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    gray_b = cv2.cvtColor(b, cv2.COLOR_RGB2GRAY)
    fields, actual_parameters = [], []
    for first, second in ((gray_a, gray_b), (gray_b, gray_a)):
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        dis.setFinestScale(PARAMETERS['finest_scale'])
        dis.setUseMeanNormalization(PARAMETERS['mean_normalization'])
        dis.setUseSpatialPropagation(PARAMETERS['spatial_propagation'])
        dis.setVariationalRefinementIterations(PARAMETERS['variational_refinement_iterations'])
        actual_parameters.append({name: getattr(dis, 'get' + name)() for name in (
            'FinestScale', 'PatchSize', 'PatchStride', 'GradientDescentIterations',
            'VariationalRefinementIterations', 'VariationalRefinementAlpha',
            'VariationalRefinementDelta', 'VariationalRefinementGamma',
            'UseMeanNormalization', 'UseSpatialPropagation')})
        field = dis.calc(first, second, None)
        require(field.dtype == np.float32 and field.shape == a.shape[:2] + (2,) and
                np.isfinite(field).all(), 'DIS returned invalid native flow data')
        fields.append(np.ascontiguousarray(field))
    require(actual_parameters[0] == actual_parameters[1], 'Bidirectional DIS parameter mismatch')
    return fields[0], fields[1], actual_parameters[0]


def transport_jacobian(field, fraction):
    dfx_dy, dfx_dx = np.gradient(field[:, :, 0].astype(np.float64))
    dfy_dy, dfy_dx = np.gradient(field[:, :, 1].astype(np.float64))
    a, b = 1. + fraction * dfx_dx, fraction * dfx_dy
    c, d = fraction * dfy_dx, 1. + fraction * dfy_dy
    determinant = a*d - b*c
    norm_squared = a*a + b*b + c*c + d*d
    discriminant = np.sqrt(np.maximum(0., norm_squared**2 - 4.*determinant**2))
    minimum = np.sqrt(np.maximum(0., .5*(norm_squared - discriminant)))
    maximum = np.sqrt(np.maximum(0., .5*(norm_squared + discriminant)))
    allowed = ((determinant >= PARAMETERS['transport_min_determinant']) &
               (minimum >= PARAMETERS['transport_min_singular_value']) &
               (maximum <= PARAMETERS['transport_max_singular_value']))
    return allowed, determinant, minimum, maximum


def confidence(field, reverse, fraction, first, second, cv2):
    height, width = field.shape[:2]
    y, x = np.indices((height, width), dtype=np.float32)
    target_x, target_y = x + field[:, :, 0], y + field[:, :, 1]
    inside = (target_x >= 0) & (target_x <= width-1) & (target_y >= 0) & (target_y <= height-1)
    reverse_sample = cv2.remap(reverse, target_x, target_y, cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    roundtrip = np.linalg.norm(field + reverse_sample, axis=2)
    displacement = np.linalg.norm(field, axis=2)
    tolerance = PARAMETERS['roundtrip_base_px'] + PARAMETERS['roundtrip_displacement_fraction'] * displacement
    bounded = displacement <= PARAMETERS['max_displacement_diagonal_fraction'] * math.hypot(width, height)
    consistent = roundtrip <= PARAMETERS['roundtrip_reject_sigma'] * tolerance
    jacobian_ok, determinant, singular_min, singular_max = transport_jacobian(field, fraction)
    valid = inside & bounded & consistent & jacobian_ok
    weight = np.where(valid, np.exp(-.5*(roundtrip/tolerance)**2), 0.).astype(np.float32)
    # Brightness error is evidence only. It never becomes an authored or
    # learned opacity/erasure mask for the phone text or other scene details.
    sample = cv2.remap(second, target_x, target_y, cv2.INTER_LINEAR,
                      borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    rgb_error = np.abs(first.astype(np.float32) - sample.astype(np.float32)).mean(axis=2)
    return weight, {
        'inside_corresponding_component_fraction': float(inside.mean()),
        'displacement_bounded_fraction': float(bounded.mean()),
        'roundtrip_consistent_fraction': float(consistent.mean()),
        'transport_jacobian_allowed_fraction': float(jacobian_ok.mean()),
        'accepted_transport_fraction': float(valid.mean()),
        'roundtrip_error_px': summarize(roundtrip), 'displacement_px': summarize(displacement),
        'transport_determinant': summarize(determinant),
        'transport_minimum_singular_value': summarize(singular_min),
        'transport_maximum_singular_value': summarize(singular_max),
        'native_correspondence_rgb8_error': summarize(rgb_error),
        'photometric_error_used_to_erase_content': False,
    }


def forward_splat(rgb, field, confidence_weight, fraction):
    """Source-grid flow maps forward; no assumed inverse-map sign is used."""
    height, width = rgb.shape[:2]
    require(field.shape == (height, width, 2) and np.isfinite(field).all(), 'Invalid forward field')
    require(confidence_weight.shape == (height, width) and np.isfinite(confidence_weight).all() and
            confidence_weight.min() >= 0 and confidence_weight.max() <= 1, 'Invalid confidence bounds')
    y, x = np.indices((height, width), dtype=np.float64)
    target_x, target_y = x + fraction * field[:, :, 0], y + fraction * field[:, :, 1]
    floor_x, floor_y = np.floor(target_x).astype(np.int64), np.floor(target_y).astype(np.int64)
    dx, dy = target_x - floor_x, target_y - floor_y
    coverage = np.zeros(height*width, np.float64)
    color_sum = np.zeros((height*width, 3), np.float64)
    for offset_x, offset_y, weight in ((0, 0, (1-dx)*(1-dy)), (1, 0, dx*(1-dy)),
                                     (0, 1, (1-dx)*dy), (1, 1, dx*dy)):
        xx, yy = floor_x + offset_x, floor_y + offset_y
        weight = weight * confidence_weight
        valid = (xx >= 0) & (xx < width) & (yy >= 0) & (yy < height) & (weight > 0)
        ids, weights = (yy[valid]*width + xx[valid]), weight[valid]
        np.add.at(coverage, ids, weights)
        np.add.at(color_sum, ids, weights[:, None] * rgb[valid])
    coverage = coverage.reshape(height, width)
    colors = color_sum.reshape(height, width, 3) / np.maximum(coverage[:, :, None], 1e-30)
    coverage_alpha = np.minimum(coverage, 1.)
    preserved = (coverage_alpha[:, :, None] * colors +
                 (1-coverage_alpha[:, :, None]) * rgb.astype(np.float64))
    return preserved, coverage.astype(np.float32)


def morph_from_fields(a, b, forward, backward, weight_a, weight_b, alpha, baseline):
    validate_images(a, b)
    validate_images(a, baseline)
    require(isinstance(alpha, (int, float)) and math.isfinite(alpha) and 0 <= alpha <= 1,
            'Incoming fraction must be a finite unit interval value')
    if alpha == 0:
        return a.copy(), {'endpoint_identity': 'A_EXACT'}, {}
    if alpha == 1:
        return b.copy(), {'endpoint_identity': 'B_EXACT'}, {}
    warped_a, coverage_a = forward_splat(a, forward, weight_a, alpha)
    warped_b, coverage_b = forward_splat(b, backward, weight_b, 1-alpha)
    mixed = (1-alpha)*warped_a + alpha*warped_b
    require(np.isfinite(mixed).all() and mixed.min() >= -1e-8 and mixed.max() <= 255.+1e-8,
            'Convex native sample combination escaped display RGB bounds')
    result = np.rint(np.clip(mixed, 0, 255)).astype(np.uint8)
    both_unsupported = (coverage_a == 0) & (coverage_b == 0)
    result[both_unsupported] = baseline[both_unsupported]
    # The zero-transport special case is the producer's exact quantized blend.
    # This also prevents a spurious rounding-only change being called a morph.
    if not np.any(forward) and not np.any(backward):
        result = baseline.copy()
    stats = {'incoming_weight': alpha, 'original_uniform_blend_used_for_both_holes': True,
             'both_unsupported_fraction': float(both_unsupported.mean()),
             'a_destination_coverage': summarize(coverage_a),
             'b_destination_coverage': summarize(coverage_b),
             'a_partial_or_missing_destination_fraction': float((coverage_a < .999).mean()),
             'b_partial_or_missing_destination_fraction': float((coverage_b < .999).mean()),
             'difference_from_uniform_rgb8': summarize(np.abs(result.astype(np.int16)-baseline.astype(np.int16))),
             'maximum_display_quantization_error': .5,
             'visual_pass': False, 'motion_pass': False}
    return result, stats, {'coverage_a': coverage_a, 'coverage_b': coverage_b,
                           'both_unsupported': both_unsupported.astype(np.uint8)}


def run_native_morph(a, b, alpha, baseline, cv2):
    forward, backward, actual = estimate_fields(a, b, cv2)
    weight_a, proof_a = confidence(forward, backward, alpha, a, b, cv2)
    weight_b, proof_b = confidence(backward, forward, 1-alpha, b, a, cv2)
    result, stats, arrays = morph_from_fields(a, b, forward, backward, weight_a, weight_b, alpha, baseline)
    arrays.update({'forward_a_to_b': forward, 'backward_b_to_a': backward,
                   'confidence_a': weight_a, 'confidence_b': weight_b})
    return result, {'parameters': dict(PARAMETERS), 'resolved_dis_parameters': actual,
                    'a_to_b_validation': proof_a, 'b_to_a_validation': proof_b,
                    'transport': stats, 'reference_pixels_used': False,
                    'learned_weights_used': False, 'title_processed_by_flow': False,
                    'array_sha256': {key: array_sha(value) for key, value in arrays.items()},
                    'output_rgb8_sha256': array_sha(result),
                    'status': 'INACTIVE_NATIVE_ONLY_OPERATOR_DIAGNOSTIC_NOT_VISUAL_PASS'}, arrays
