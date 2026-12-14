"""S07→S08 editorial transition from actual native geometry correspondences.

Only same-frame, title-free GitHub renders are resampled. The shared E46
landmarks are projected by Blender, including the real S07 screen UV plane.
No original footage, dense optical flow, learned model or source-image mask
is an input. The spatial dissolve is a compact inferred editing effect;
it does not deform the physical phone/car or claim recovered author timing.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import subprocess
import time

import numpy as np

SCHEMA = 'V01_S07_S08_NATIVE_SEMANTIC_EDIT_R14'
FRAME_RANGE = (144, 151)
ASPECT_Y = 1920. / 1080.
SPATIAL_PROFILE = {
    'centre_uv': [.52, .55], 'radius_uv': [.60, .24],
    'delay_floor': -.16, 'central_delay': .55,
    'lower_delay': .12, 'transition_width': .55,
    'onset_weight': .14,
    'interpretation': 'Upper and outer regions reveal the road before the central photographed car; bounded inferred edit, not source alpha recovery',
}


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _smooth(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3.-2.*x)


def spatial_alpha(width, height, weight):
    """One continuous analytic field; no frame raster or observed mask."""
    if not math.isfinite(float(weight)) or not 0. <= weight <= 1.:
        raise ValueError('Transition weight must be finite and in [0,1]')
    if weight in (0., 1.):
        return np.full((height, width), weight, dtype=np.float64)
    u, v = np.meshgrid(np.linspace(0., 1., width), np.linspace(0., 1., height))
    p = SPATIAL_PROFILE
    r2 = ((u-p['centre_uv'][0])/p['radius_uv'][0])**2 + ((v-p['centre_uv'][1])/p['radius_uv'][1])**2
    delay = p['delay_floor'] + p['central_delay']*np.exp(-r2) + p['lower_delay']*v
    alpha = _smooth((weight-delay)/p['transition_width']) * _smooth(weight/p['onset_weight'])
    # The endpoint is exact even at the most delayed region. This small
    # endpoint envelope is part of the edit, not a hidden per-frame patch.
    finish = _smooth((weight-.92)/.08)
    return alpha*(1.-finish)+finish


def _envelope(points):
    points = np.asarray(points, dtype=np.float64)
    return (np.sin(np.pi*points[..., 0])*np.sin(np.pi*points[..., 1]/ASPECT_Y))**2


def _kernel(a, b):
    r2 = np.sum((np.asarray(a)[:, None, :]-np.asarray(b)[None, :, :])**2, axis=2)
    return .5*r2*np.log(np.maximum(r2, 1.e-30))


def fit_displacement(centres, targets):
    """Boundary-zero thin-plate displacement, constrained at native points."""
    centres, targets = np.asarray(centres, float), np.asarray(targets, float)
    if centres.shape != targets.shape or centres.ndim != 2 or centres.shape[1] != 2 or len(centres) < 6:
        raise ValueError('At least six matching 2D geometry landmarks are required')
    if not np.isfinite(centres).all() or not np.isfinite(targets).all():
        raise ValueError('Nonfinite native geometry projection')
    if np.linalg.matrix_rank(np.c_[np.ones(len(centres)), centres]) < 3:
        raise ValueError('Native landmarks are collinear')
    separation = np.linalg.norm(centres[:, None]-centres[None, :], axis=2)
    separation += np.eye(len(centres))*10.
    if separation.min() < .002:
        raise ValueError('Native landmark identities collapse in projection')
    envelope = _envelope(centres)
    if np.min(envelope) < .025:
        raise ValueError('Transition car anchors approach the fixed image boundary')
    n = len(centres)
    polynomial = np.c_[np.ones(n), centres]
    system = np.block([[_kernel(centres, centres), polynomial], [polynomial.T, np.zeros((3, 3))]])
    rhs = np.vstack(((targets-centres)/envelope[:, None], np.zeros((3, 2))))
    condition = float(np.linalg.cond(system))
    if not math.isfinite(condition) or condition > 1.e12:
        raise ValueError('Native semantic interpolation is ill-conditioned')
    coefficients = np.linalg.solve(system, rhs)
    fit = {'centres': centres, 'coefficients': coefficients, 'condition': condition}
    actual = evaluate_map(fit, centres)
    error = float(np.max(np.linalg.norm(actual-targets, axis=1))*1080.)
    if error > .01:
        raise RuntimeError('Semantic warp misses its actual native anchors')
    fit['anchor_max_error_px1080'] = error
    return fit


def evaluate_map(fit, points):
    points = np.asarray(points, dtype=np.float64)
    shape = points.shape
    flat = points.reshape(-1, 2)
    basis = np.c_[_kernel(flat, fit['centres']), np.ones(len(flat)), flat]
    value = flat + _envelope(flat)[:, None]*(basis@fit['coefficients'])
    return value.reshape(shape)


def sampling_map(fit, width, height):
    field = np.empty((height, width, 2), np.float64)
    x = np.linspace(0., 1., width)
    y = np.linspace(0., ASPECT_Y, height)
    for first in range(0, height, 64):
        xx, yy = np.meshgrid(x, y[first:first+64])
        field[first:first+64] = evaluate_map(fit, np.stack((xx, yy), axis=-1))
    # The analytic envelope fixes every boundary point and its first normal
    # displacement derivative; still check the actual sampled field for folds.
    dx = 1./(width-1); dy = ASPECT_Y/(height-1)
    a = np.gradient(field[..., 0], dx, axis=1)
    b = np.gradient(field[..., 0], dy, axis=0)
    c = np.gradient(field[..., 1], dx, axis=1)
    d = np.gradient(field[..., 1], dy, axis=0)
    determinant = a*d-b*c
    trace = a*a+b*b+c*c+d*d
    discriminant = np.sqrt(np.maximum(0., trace*trace-4.*determinant*determinant))
    low = np.sqrt(np.maximum(0., .5*(trace-discriminant)))
    high = np.sqrt(np.maximum(0., .5*(trace+discriminant)))
    evidence = {'sampled_jacobian_min': float(determinant.min()),
                'sampled_singular_min': float(low.min()),
                'sampled_singular_max': float(high.max()),
                'anchor_max_error_px1080': fit['anchor_max_error_px1080'],
                'linear_system_condition': fit['condition'],
                'continuous_injectivity_proven': False}
    if not np.isfinite(field).all() or determinant.min() < .12 or low.min() < .12 or high.max() > 4.:
        raise RuntimeError('Semantic edit would fold or excessively compress the native image: '+json.dumps(evidence))
    outside = ((field[..., 0] < -1.e-9) | (field[..., 0] > 1.+1.e-9)
               | (field[..., 1] < -1.e-9) | (field[..., 1] > ASPECT_Y+1.e-9))
    if outside.any():
        raise RuntimeError('Semantic edit leaves the native image despite fixed boundaries')
    field[..., 0] = np.clip(field[..., 0], 0., 1.)*(width-1)
    field[..., 1] = np.clip(field[..., 1]/ASPECT_Y, 0., 1.)*(height-1)
    evidence['sampling_field_float32_sha256'] = hashlib.sha256(field.astype('<f4').tobytes()).hexdigest()
    return field, evidence


def bilinear(rgb, field):
    x, y = field[..., 0], field[..., 1]
    x0 = np.floor(x).astype(np.int32); y0 = np.floor(y).astype(np.int32)
    x1 = np.minimum(x0+1, rgb.shape[1]-1); y1 = np.minimum(y0+1, rgb.shape[0]-1)
    wx, wy = (x-x0)[..., None], (y-y0)[..., None]
    return ((rgb[y0, x0]*(1.-wx)+rgb[y0, x1]*wx)*(1.-wy)
            +(rgb[y1, x0]*(1.-wx)+rgb[y1, x1]*wx)*wy)


def semantic_blend(a, b, points_a, points_b, weight):
    if a.shape != b.shape or a.ndim != 3 or a.shape[2] != 3 or a.dtype != np.uint8 or b.dtype != np.uint8:
        raise ValueError('Semantic edit requires equal RGB8 native images')
    height, width = a.shape[:2]
    if abs(width/height-1080/1920) > 1.e-8:
        raise ValueError('Native semantic edit requires the retained portrait aspect')
    if weight in (0., 1.):
        return (a if weight == 0. else b).copy(), {'exact_endpoint': weight}
    if not math.isfinite(float(weight)) or not 0. < weight < 1.:
        raise ValueError('Invalid transition weight')
    pa, pb = np.asarray(points_a, float)/1080., np.asarray(points_b, float)/1080.
    if pa.shape != pb.shape:
        raise ValueError('Native geometry landmark count differs between scenes')
    middle = (1.-weight)*pa+weight*pb
    map_a, proof_a = sampling_map(fit_displacement(middle, pa), width, height)
    map_b, proof_b = sampling_map(fit_displacement(middle, pb), width, height)
    alpha = spatial_alpha(width, height, weight)
    result = bilinear(a, map_a)*(1.-alpha[..., None])+bilinear(b, map_b)*alpha[..., None]
    if not np.isfinite(result).all() or result.min() < -1.e-6 or result.max() > 255.+1.e-6:
        raise RuntimeError('Semantic RGB interpolation left the convex native range')
    result = np.clip(np.rint(result), 0, 255).astype(np.uint8)
    return result, {'outgoing_map': proof_a, 'incoming_map': proof_b,
                    'common_native_landmarks_px1080': (middle*1080.).tolist(),
                    'alpha_min_max_mean': [float(alpha.min()), float(alpha.max()), float(alpha.mean())],
                    'alpha_float32_sha256': hashlib.sha256(alpha.astype('<f4').tobytes()).hexdigest(),
                    'spatial_profile': SPATIAL_PROFILE, 'reference_pixels_used': False,
                    'dense_image_correspondence_used': False, 'physical_mesh_deformation': False,
                    'visual_pass': False, 'motion_pass': False}


def _decode(path, width, height):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-threads', '1', '-i', str(path),
                        '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-threads', '1', 'pipe:1'],
                       capture_output=True)
    if p.returncode or len(p.stdout) != width*height*3:
        raise RuntimeError('Cannot decode actual native transition PNG: '+p.stderr.decode(errors='replace')[-1500:])
    return np.frombuffer(p.stdout, np.uint8).reshape(height, width, 3)


def finish(png, recipe, components, frame, output):
    """Called only after the driver verifies both native component SHA chains."""
    start = time.monotonic()
    if type(frame) is not int or not FRAME_RANGE[0] <= frame <= FRAME_RANGE[1] or recipe.get('method') != SCHEMA:
        raise ValueError('Semantic editor requires explicit scoped request and recipe')
    a, b = components
    if [a['shot'], b['shot']] != ['V01_S07', 'V01_S08']:
        raise ValueError('Semantic edit requires ordered S07/S08 components')
    semantics = [value.get('native_transition_semantics') for value in components]
    if any(not isinstance(value, dict) or value.get('frame_zero_based') != frame for value in semantics):
        raise ValueError('Missing actual same-frame native semantic observations')
    from . import phone_road_native_semantics_r14 as native
    for component, observation in zip(components, semantics):
        if (observation.get('schema') != native.SCHEMA
                or observation.get('shot') != component['shot']
                or observation.get('coordinate_gate') != [1080, 1920]
                or observation.get('module_sha256') != _sha(native.__file__)
                or observation.get('scene_mutated') is not False):
            raise ValueError('Native semantic observation has another shot, projection gate or capture implementation')
    ids = [sorted(row['id'] for row in value['landmarks']) for value in semantics]
    if ids[0] != ids[1] or tuple(ids[0]) != native.LANDMARK_IDS:
        raise ValueError('Native semantic landmark identities differ')
    point_sets = []
    for value in semantics:
        rows = {row['id']: row for row in value['landmarks']}
        point_sets.append([rows[key]['pixel1080'] for key in ids[0]])
    width, height = a['width'], a['height']
    arrays = [_decode(Path(output)/value['file'], width, height) for value in components]
    result, proof = semantic_blend(*arrays, *point_sets, recipe['alpha'])
    p = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                        '-s', str(width)+'x'+str(height), '-i', 'pipe:0', '-frames:v', '1',
                        '-c:v', 'png', '-threads', '1', str(png)], input=result.tobytes(), capture_output=True)
    if p.returncode or not Path(png).is_file():
        raise RuntimeError('Cannot encode semantic transition: '+p.stderr.decode(errors='replace')[-1500:])
    return {'recipe': recipe, 'components': components, 'frame_zero_based': frame,
            'source_plan_id': a['source']['plan_id'], 'source_commit': a['source']['git_sha'],
            'blend_domain': 'DISPLAY_RGB_AFTER_EACH_NATIVE_SCENE_TRANSFORM',
            'blend_expression': '(1-spatial_alpha)*native_A(semantic_inverse_A)+spatial_alpha*native_B(semantic_inverse_B)',
            'title_applied_in_components': False, 'method_module_sha256': _sha(__file__),
            'landmark_ids': ids[0], 'proof': proof,
            'composite_seconds': round(time.monotonic()-start, 3),
            'mixed_png_sha256_before_title': _sha(png),
            'status': 'NATIVE_SEMANTIC_EDIT_CANDIDATE_NOT_VISUAL_OR_MOTION_PASS'}
