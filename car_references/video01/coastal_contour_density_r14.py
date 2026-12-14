"""Sparse nonconvex world cloud volumes, with one extinction for both rays.

Actual R300 retained smooth lobe silhouettes. This changes the footprint to
a few measured contours, concave branches and explicit clear holes. The
contours are backprojected once, not generated from a frame mask. A finite
thickness cap makes each footprint a three-dimensional volume. Its material
density supplies the unchanged camera and sunlight transport integrals.
Production tables and images may be constructed only in GitHub Blender.
"""
from __future__ import annotations

from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import time

import numpy as np

from . import coastal_connected_density_r13 as transport

SCHEMA = 'V01_S16_SPARSE_CONTOUR_VOLUME_TWO_MOMENTS_R14_R01'
DATA_PATH = Path(__file__).with_name('data') / 'coastal_contour_density_r14.json'
DATA_SHA256 = 'b669c73cd118e2879b3e2402faf5f1d6f7a2c49c2e0fd1940526e3b57f1134ee'
GRID_SHAPE = transport.GRID_SHAPE
GRID_BLOCK_R = transport.GRID_BLOCK_R
VIEW_STEPS = transport.VIEW_STEPS
MAX_FIELD_SECONDS = transport.MAX_FIELD_SECONDS
MAX_PERSISTENT_ARRAY_BYTES = transport.MAX_PERSISTENT_ARRAY_BYTES
SOURCE_SHA256 = transport.SOURCE_SHA256
LICENSE_GAIN_RANGE = transport.LICENSE_GAIN_RANGE
_DENSITY_CACHE = None

_require = transport._require
_sha = transport._sha
_budget = transport._budget
sunlight_transmission = transport.sunlight_transmission
integrate_optical = transport.integrate_optical


@lru_cache(maxsize=1)
def load_data():
    raw = DATA_PATH.read_bytes()
    _require(hashlib.sha256(raw).hexdigest() == DATA_SHA256,
             'Sparse cloud contour data differs from its reviewed SHA256')
    data = json.loads(raw)
    _require(data['schema'] == 'V01_S16_SPARSE_NONCONVEX_CLOUD_CONTOURS_R14' and
             data['source_pixels_used_as_texture'] is False and data['per_pixel_geometry'] is False and
             data['same_density_for_camera_and_sunlight'] is True and data['world_transport_preserved'] is True,
             'Sparse cloud data lost the physical/source-use contract')
    _require(0 < data['corner_round_fraction'] <= .15 and
             data['bezier_steps_per_corner'] == 4 and
             data['thickness_from_positive_horizontal_distance_slope'] == .65 and
             data['height_anchor_over_H'] == 1., 'Sparse contour geometric inference changed')
    for cloud in data['clouds']:
        for loop in [cloud['outer_RF'], *cloud['holes_RF']]:
            points = np.asarray(loop, np.float64)
            _require(points.ndim == 2 and points.shape[1] == 2 and len(points) >= 3 and
                     np.isfinite(points).all(), 'Finite sparse cloud contours required')
        _require(0 < cloud['thickness_half_over_H'] <= .025 and cloud['extinction_per_H'] == 40.,
                 'Sparse cloud physical thickness/extinction leaves reviewed bounds')
    return data


def rounded_contour(points, fraction, subdivisions=4):
    """A closed piecewise quadratic Bezier curve; points are sparse controls.

    Each corner is rounded within a fixed fraction of its two incident
    edges. The remaining connecting edge stays straight. No photographed
    pixels or target shadow pattern enter this construction.
    """
    points = np.asarray(points, np.float64)
    output = []
    for index, middle in enumerate(points):
        before, after = points[index-1], points[(index+1) % len(points)]
        first = middle + fraction*(before-middle)
        last = middle + fraction*(after-middle)
        for t in np.linspace(0., 1., subdivisions+1):
            output.append((1-t)**2*first + 2*t*(1-t)*middle + t*t*last)
    return np.asarray(output, np.float64)


@lru_cache(maxsize=1)
def geometry():
    data = load_data()
    clouds, all_points = [], []
    for source in data['clouds']:
        loops = [rounded_contour(loop, data['corner_round_fraction'], data['bezier_steps_per_corner'])
                 for loop in [source['outer_RF'], *source['holes_RF']]]
        all_points.append(loops[0])
        clouds.append({'id': source['id'], 'outer': loops[0], 'holes': tuple(loops[1:]),
                       'max_half_height': float(source['thickness_half_over_H']),
                       'extinction': float(source['extinction_per_H'])})
    points = np.concatenate(all_points)
    height = max(c['max_half_height'] for c in clouds)
    bounds = np.array([[points[:, 0].min()-.015, points[:, 0].max()+.015],
                       [points[:, 1].min()-.015, points[:, 1].max()+.015],
                       [1.-height-.005, 1.+height+.005]], np.float64)
    return tuple(clouds), bounds


def signed_loop_distance(r, f, loop):
    """Exact signed segment distance to a closed contour, positive inside.

    The native grid approximates this piecewise Bezier boundary. This is a
    world-space distance calculation, not a reference-image raster sampler.
    """
    r, f = np.broadcast_arrays(np.asarray(r, np.float64), np.asarray(f, np.float64))
    _require(np.isfinite(r).all() and np.isfinite(f).all(), 'Finite cloud sample positions required')
    inside = np.zeros(r.shape, bool)
    distance2 = np.full(r.shape, np.inf)
    for first, last in zip(loop, np.roll(loop, -1, axis=0)):
        delta = last-first
        length2 = float(delta @ delta)
        _require(length2 > 1e-20, 'Degenerate sparse cloud boundary segment')
        t = np.clip(((r-first[0])*delta[0] + (f-first[1])*delta[1])/length2, 0., 1.)
        distance2 = np.minimum(distance2, (r-first[0]-t*delta[0])**2 + (f-first[1]-t*delta[1])**2)
        crosses = (first[1] > f) != (last[1] > f)
        if delta[1] != 0.:
            crossing_r = first[0] + (f-first[1])*delta[0]/delta[1]
            inside ^= crosses & (r < crossing_r)
    return np.sqrt(distance2) * np.where(inside, 1., -1.)


def footprint_distance(r, f, cloud):
    distance = signed_loop_distance(r, f, cloud['outer'])
    for hole in cloud['holes']:
        distance = np.minimum(distance, -signed_loop_distance(r, f, hole))
    return distance


def _volume_from_distance(distance, z, cloud):
    slope = load_data()['thickness_from_positive_horizontal_distance_slope']
    half_height = np.minimum(cloud['max_half_height'], slope*np.maximum(distance, 0.))
    active = half_height > 0
    ratio = np.abs(np.asarray(z)-1.)/np.where(active, half_height, 1.)
    cap = np.maximum(1.-ratio*ratio, 0.)**2
    return np.where(active, cap*cloud['extinction'], 0.)


def formation_state(frame):
    frame = float(frame)
    _require(math.isfinite(frame) and 293. <= frame <= 332., 'S16 humidity clock requires F293--332')
    front = load_data()['formation_front']
    threshold = front['base_threshold_F_over_H'] - front['advance_F_over_H_per_output_frame']*(
        frame-front['reference_frame'])
    return {'recipe': front, 'threshold_F_over_H': threshold, 'frame_zero_based': frame}


def formation_fraction(r, f, frame):
    """A smooth front passing through the world volume, not an image mask."""
    state = formation_state(frame)
    recipe = state['recipe']
    r, f = np.broadcast_arrays(np.asarray(r, np.float64), np.asarray(f, np.float64))
    epsilon = recipe['positive_R_smoothing_over_H']
    positive_r = .5*(r+np.sqrt(r*r+epsilon*epsilon))
    coordinate = f+recipe['positive_R_curvature']*positive_r*positive_r
    t = np.clip((coordinate-state['threshold_F_over_H'])/recipe['transition_width_F_over_H'], 0., 1.)
    return t*t*t*(t*(t*6.-15.)+10.)


def frame_contract(frame):
    return {**transport.frame_contract(frame), 'formation_front': formation_state(frame)}


def density_points(r, f, z, licensed_gain=1., *, frame):
    """Sparse pure geometry witnesses only; no native bake or image output."""
    r, f, z = np.broadcast_arrays(np.asarray(r, np.float64), np.asarray(f, np.float64),
                                np.asarray(z, np.float64))
    _require(np.isfinite(z).all(), 'Finite cloud height required')
    value = np.zeros(r.shape, np.float64)
    for cloud in geometry()[0]:
        value = np.maximum(value, _volume_from_distance(footprint_distance(r, f, cloud), z, cloud))
    gain = np.asarray(licensed_gain, np.float64)
    _require(np.isfinite(gain).all() and np.all((gain >= LICENSE_GAIN_RANGE[0]) &
                                               (gain <= LICENSE_GAIN_RANGE[1])),
             'Licensed cloud detail exceeds retained extinction-gain bounds')
    return value*gain*formation_fraction(r, f, frame)


def producer_contract():
    data = load_data()
    return {'schema': SCHEMA, 'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'sparse_geometry_data_sha256': DATA_SHA256,
            'unchanged_transport_module_sha256': hashlib.sha256(Path(transport.__file__).read_bytes()).hexdigest(),
            'grid_shape_RFZ': GRID_SHAPE, 'density_dtype': 'float32',
            'camera_quadrature_steps': VIEW_STEPS, 'solar_solver': 'DOMINANT_F_CHARACTERISTIC_BEER_LAMBERT',
            'native_field_total_budget_seconds': MAX_FIELD_SECONDS,
            'maximum_persistent_density_plus_light_bytes': MAX_PERSISTENT_ARRAY_BYTES,
            'footprint': 'Fixed sparse nonconvex quadratic-Bezier contours with explicit holes',
            'sparse_source_control_count': data['source_control_count'],
            'shape_from_ellipses_or_lobes': False, 'footprint_noise': False,
            'fixed_geometry_continuous_material_formation': data['formation_front'],
            'physical_thickness': 'Finite rounded cap proportional to positive horizontal boundary distance',
            'extinction_global_upper_before_detail': 40., 'licensed_density_gain': LICENSE_GAIN_RANGE,
            'independent_shaded_density_or_colour_ellipse': False,
            'source_image_pixels_or_AI': False, 'per_pixel_reference_geometry': False,
            'physical_scale_and_density_are_inferred': True}


def build_density_grid(licensed_coverage, deadline, frame):
    from . import layered_cloud_refinement as layers
    layers._native_only()
    _require(licensed_coverage.shape == (2048, 4096) and np.isfinite(licensed_coverage).all() and
             licensed_coverage.min() >= 0 and licensed_coverage.max() <= 1,
             'Exact licensed4K native detail required')
    global _DENSITY_CACHE
    key = (_sha(licensed_coverage), DATA_SHA256, float(frame),
           hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    if _DENSITY_CACHE is not None and _DENSITY_CACHE[0] == key:
        return _DENSITY_CACHE[1], _DENSITY_CACHE[2], True
    clouds, bounds = geometry()
    axes = [np.linspace(bounds[i, 0], bounds[i, 1], GRID_SHAPE[i]) for i in range(3)]
    rr2, ff2 = np.meshgrid(axes[0], axes[1], indexing='ij')
    distances = []
    for cloud in clouds:
        _budget(deadline)
        distances.append(footprint_distance(rr2, ff2, cloud))
    formation = formation_fraction(rr2, ff2, frame)
    density = np.zeros(GRID_SHAPE, np.float32)
    for start in range(0, GRID_SHAPE[0], GRID_BLOCK_R):
        _budget(deadline)
        end = min(start+GRID_BLOCK_R, GRID_SHAPE[0])
        rr, ff, zz = np.meshgrid(axes[0][start:end], axes[1], axes[2], indexing='ij')
        value = np.zeros(rr.shape, np.float64)
        for cloud, distance in zip(clouds, distances):
            value = np.maximum(value, _volume_from_distance(distance[start:end, :, None], zz, cloud))
        gain = transport._licensed_gain(licensed_coverage, rr, ff, zz)
        density[start:end] = (value*gain*formation[start:end, :, None]).astype(np.float32)
    _require(np.isfinite(density).all() and density.min() >= 0, 'Nonfinite or negative sparse-volume extinction')
    for axis in range(3):
        _require(np.count_nonzero(np.take(density, (0, density.shape[axis]-1), axis=axis)) == 0,
                 'Sparse cloud volume touches a table boundary; refuse clipping')
    _DENSITY_CACHE = key, density, bounds
    return density, bounds, False


def prepare_native_field(licensed_coverage, frame):
    from . import layered_cloud_refinement as layers
    layers._native_only()
    start = time.monotonic()
    deadline = start+MAX_FIELD_SECONDS
    contract = frame_contract(frame)
    density, bounds, cache_hit = build_density_grid(licensed_coverage, deadline, frame)
    built = time.monotonic()
    moisture = contract['weather_remaining_depth']
    sunlight = sunlight_transmission(density, bounds, contract['solar_RFZ_direction'], moisture, deadline)
    lit = time.monotonic()
    camera = np.asarray(contract['camera_intrinsic_RFZ'])
    stored = density.nbytes+sunlight.nbytes
    _require(stored <= MAX_PERSISTENT_ARRAY_BYTES, 'Sparse density/light tables exceed explicit memory bound')
    tau_bound = float(density.max())*float(np.linalg.norm(bounds[:, 1]-bounds[:, 0]))
    _require(tau_bound/(1+tau_bound) < 254.5/255., 'Sparse cloud volume cannot guarantee invertible rational R8')
    proof = {'producer': producer_contract(), 'frame_contract': contract,
             'density_grid_shape_RFZ': list(density.shape), 'bounds_RFZ_over_height': bounds.tolist(),
             'density_grid_float32_sha256': _sha(density), 'sunlight_grid_float32_sha256': _sha(sunlight),
             'density_grid_cache_reused': cache_hit, 'persistent_array_bytes': stored,
             'density_min_max': [float(density.min()), float(density.max())],
             'density_nonzero_cells': int(np.count_nonzero(density)),
             'licensed_coverage_float_sha256': _sha(licensed_coverage), 'licensed_asset_sha256': SOURCE_SHA256,
             'raw_material_depth_global_upper_bound': tau_bound,
             'rational_R8_global_upper_bound': tau_bound/(1+tau_bound),
             'density_build_seconds': built-start, 'sunlight_solve_seconds': lit-built,
             'source_moment_from_same_density_only': True, 'independent_shadow_colour_mask': False,
             'sparse_fixed_geometry': True, 'reference_pixels_or_per_pixel_geometry': False,
             'source_images_or_AI': False, 'visual_pass': False, 'motion_pass': False}
    return transport.NativeField(density, sunlight, bounds, camera, moisture, deadline, proof)
