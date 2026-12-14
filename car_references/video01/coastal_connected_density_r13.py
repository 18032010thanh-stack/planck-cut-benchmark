"""Connected finite cloud density and two optical moments from the SAME volume.

Sparse observations delimit parent volumes; they never paint a shaded colour
mask. Coherent volume erosion and the locked licensed HDR modulate extinction.
Sunlight and camera transmission both integrate that extinction. Native volume
tables/images are constructed only inside the GitHub Blender builder.
"""
from __future__ import annotations

from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import time

import numpy as np

SCHEMA = 'V01_S16_CONNECTED_DENSITY_TWO_MOMENTS_R13_R02'
GRID_SHAPE = (320, 320, 48)  # R, F, Z; 4,915,200 cells, float32.
VIEW_STEPS = 40
GRID_BLOCK_R = 8
MAX_FIELD_SECONDS = 240.
MAX_PERSISTENT_ARRAY_BYTES = 48 * 1024 * 1024
LOBE_PARAMETERS = (0., .5, 1.)
HEIGHT_TO_MINOR_RADIUS = .30
UNION_SMOOTHNESS = .14
EROSION_RANGE = (.02, .26)
EDGE_RISE = .12
EXTINCTION_PER_PRIOR_STRENGTH = 8.
OCTAVE_WEIGHTS = (.50, .28, .15, .07)
LICENSE_GAIN_RANGE = (.65, 1.35)
SOURCE_SHA256 = '1c2433a73ea245e376f0f57471938c3f2a713c3a6101ef962fa6022389ee7e6f'
_DENSITY_CACHE = None


def _require(condition, message):
    if not condition:
        raise RuntimeError(message)


def _sha(value):
    return hashlib.sha256(np.ascontiguousarray(value).tobytes()).hexdigest()


def producer_contract():
    return {'schema': SCHEMA, 'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'grid_shape_RFZ': GRID_SHAPE, 'density_dtype': 'float32',
            'camera_quadrature_steps': VIEW_STEPS, 'solar_solver': 'DOMINANT_F_CHARACTERISTIC_BEER_LAMBERT',
            'native_field_total_budget_seconds': MAX_FIELD_SECONDS,
            'maximum_persistent_density_plus_light_bytes': MAX_PERSISTENT_ARRAY_BYTES,
            'parent_swept_lobes': LOBE_PARAMETERS, 'height_to_minor_radius': HEIGHT_TO_MINOR_RADIUS,
            'smooth_union_radius': UNION_SMOOTHNESS, 'erosion_range': EROSION_RANGE,
            'edge_rise': EDGE_RISE, 'extinction_per_prior_strength': EXTINCTION_PER_PRIOR_STRENGTH,
            'coherent_3D_octave_weights': OCTAVE_WEIGHTS,
            'licensed_density_gain': LICENSE_GAIN_RANGE,
            'independent_shaded_density_or_colour_ellipse': False,
            'source_image_pixels_or_AI': False, 'physical_scale_and_density_are_inferred': True}


def _budget(deadline):
    _require(time.monotonic() <= deadline, 'Connected cloud field exceeded its explicit 240s native bake budget')


def _hash_grid(x, y, z, seed):
    mask = np.uint64(0xffffffff)
    xx = np.asarray(x, dtype=np.int64).astype(np.uint64) & mask
    yy = np.asarray(y, dtype=np.int64).astype(np.uint64) & mask
    zz = np.asarray(z, dtype=np.int64).astype(np.uint64) & mask
    h = ((xx*np.uint64(0x8da6b343)) ^ (yy*np.uint64(0xd8163841)) ^
         (zz*np.uint64(0xcb1ab31f)) ^ np.uint64(seed)) & mask
    h = ((h ^ (h >> np.uint64(16))) * np.uint64(0x7feb352d)) & mask
    h = ((h ^ (h >> np.uint64(15))) * np.uint64(0x846ca68b)) & mask
    h ^= h >> np.uint64(16)
    return h.astype(np.float64)/4294967295.*2.-1.


def _fade(value):
    return value*value*value*(value*(value*6.-15.)+10.)


def _noise(x, y, z, seed):
    x, y, z = np.broadcast_arrays(x, y, z)
    ix, iy, iz = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64), np.floor(z).astype(np.int64)
    fx, fy, fz = _fade(x-ix), _fade(y-iy), _fade(z-iz)
    value = np.zeros(x.shape, np.float64)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                weight = (fx if dx else 1-fx)*(fy if dy else 1-fy)*(fz if dz else 1-fz)
                value += weight*_hash_grid(ix+dx, iy+dy, iz+dz, seed)
    return value


@lru_cache(maxsize=1)
def geometry():
    from .coastal_cloud_masses_r13 import world_recipes
    parents, extents, scales = [], [], []
    for source in world_recipes():
        # Former 'sunlit'/'shaded' observations now only delimit the SAME
        # connected physical parent. Their old lighting labels are ignored.
        first, last = source['sunlit'], source['shaded']
        lobes = []
        for t in LOBE_PARAMETERS:
            centre = (1-t)*np.asarray(first['center_RF']) + t*np.asarray(last['center_RF'])
            metric = (1-t)*np.asarray(first['metric']) + t*np.asarray(last['metric'])
            minor = float(np.linalg.svd(metric, compute_uv=False).min())
            vertical = HEIGHT_TO_MINOR_RADIUS*minor
            lobes.append({'center': centre, 'inverse': np.linalg.inv(metric), 'height': vertical})
            horizontal = np.linalg.norm(metric, axis=1)*1.10
            extents.append((centre[0]-horizontal[0], centre[0]+horizontal[0],
                            centre[1]-horizontal[1], centre[1]+horizontal[1], 1-1.10*vertical, 1+1.10*vertical))
            scales.append(math.sqrt(abs(float(np.linalg.det(metric)))))
        parents.append({'id': source['id'], 'lobes': tuple(lobes), 'strength': source['strength']})
    bounds = np.array(((min(v[0] for v in extents)-.015, max(v[1] for v in extents)+.015),
                       (min(v[2] for v in extents)-.015, max(v[3] for v in extents)+.015),
                       (min(v[4] for v in extents)-.005, max(v[5] for v in extents)+.005)), np.float64)
    return tuple(parents), bounds, float(np.median(scales))


def _smooth_min(first, second, width):
    h = np.maximum(width-np.abs(first-second), 0.)/width
    return np.minimum(first, second) - .25*width*h*h


def density_points(r, f, z, licensed_gain=1.):
    """Pure finite extinction samples; no image generation or native imports."""
    r, f, z = np.broadcast_arrays(np.asarray(r, np.float64), np.asarray(f, np.float64), np.asarray(z, np.float64))
    _require(np.isfinite(r).all() and np.isfinite(f).all() and np.isfinite(z).all(), 'Finite volume coordinates required')
    parents, bounds, scale = geometry()
    noise = np.zeros(r.shape, np.float64)
    for octave, weight in enumerate(OCTAVE_WEIGHTS):
        wavelength = scale/(2**octave)
        noise += weight*_noise(r/wavelength, f/wavelength, (z-1.)/(.40*wavelength), 14713+7919*octave)
    erosion = EROSION_RANGE[0] + (EROSION_RANGE[1]-EROSION_RANGE[0])*(.5+.5*noise)
    grain = .72 + .28*(.5+.5*noise)
    numerator, denominator = np.zeros(r.shape, np.float64), np.zeros(r.shape, np.float64)
    for parent in parents:
        distance = None
        for lobe in parent['lobes']:
            dr, df = r-lobe['center'][0], f-lobe['center'][1]
            inverse = lobe['inverse']
            xx = inverse[0, 0]*dr + inverse[0, 1]*df
            yy = inverse[1, 0]*dr + inverse[1, 1]*df
            radius = np.sqrt(xx*xx + yy*yy + ((z-1.)/lobe['height'])**2)
            distance = radius if distance is None else _smooth_min(distance, radius, UNION_SMOOTHNESS)
        interior = np.clip((1.-distance-erosion)/EDGE_RISE, 0., 1.)
        shape = interior*interior*(3.-2.*interior)
        extinction = EXTINCTION_PER_PRIOR_STRENGTH*parent['strength']*shape*grain
        # A bounded smooth union of density observations, not overlapping
        # independent lit/shaded layers. Duplicate lobes do not double mass.
        weight = extinction**3
        numerator += weight*extinction
        denominator += weight
    density = np.divide(numerator, denominator, out=np.zeros_like(numerator), where=denominator > 1e-18)
    gain = np.asarray(licensed_gain, np.float64)
    _require(np.isfinite(gain).all() and np.all((gain >= LICENSE_GAIN_RANGE[0]) & (gain <= LICENSE_GAIN_RANGE[1])),
             'Licensed density detail exceeds its unchanged bounded gain')
    return density*gain


def _bilinear(array, first, second):
    """Bounded index-space sample with zero outside, used for volume transport."""
    a, b = np.broadcast_arrays(np.asarray(first, np.float64), np.asarray(second, np.float64))
    inside = (a >= 0) & (a <= array.shape[0]-1) & (b >= 0) & (b <= array.shape[1]-1)
    a, b = np.clip(a, 0, array.shape[0]-1), np.clip(b, 0, array.shape[1]-1)
    ia, ib = np.minimum(a.astype(np.int64), array.shape[0]-2), np.minimum(b.astype(np.int64), array.shape[1]-2)
    fa, fb = a-ia, b-ib
    value = ((1-fa)*(1-fb)*array[ia, ib] + fa*(1-fb)*array[ia+1, ib] +
             (1-fa)*fb*array[ia, ib+1] + fa*fb*array[ia+1, ib+1])
    return np.where(inside, value, 0.)


def _trilinear(array, bounds, r, f, z):
    r, f, z = np.broadcast_arrays(r, f, z)
    coords = [(value-bounds[axis, 0])/(bounds[axis, 1]-bounds[axis, 0])*(array.shape[axis]-1)
              for axis, value in enumerate((r, f, z))]
    inside = np.ones(r.shape, bool)
    indices, fractions = [], []
    for axis, value in enumerate(coords):
        inside &= (value >= 0) & (value <= array.shape[axis]-1)
        value = np.clip(value, 0, array.shape[axis]-1)
        index = np.minimum(value.astype(np.int64), array.shape[axis]-2)
        indices.append(index); fractions.append(value-index)
    output = np.zeros(r.shape, np.float64)
    for dr in (0, 1):
        for df in (0, 1):
            for dz in (0, 1):
                weight = ((fractions[0] if dr else 1-fractions[0])*
                          (fractions[1] if df else 1-fractions[1])*
                          (fractions[2] if dz else 1-fractions[2]))
                output += weight*array[indices[0]+dr, indices[1]+df, indices[2]+dz]
    return np.where(inside, output, 0.)


def _licensed_gain(coverage, r, f, z):
    from . import layered_cloud_refinement as layers
    wx = layers.WORLD_RIGHT_XY[0]*r + layers.WORLD_FORWARD_XY[0]*f
    wy = layers.WORLD_RIGHT_XY[1]*r + layers.WORLD_FORWARD_XY[1]*f
    u = (.5 - np.arctan2(wy, wx)/math.tau) % 1.
    v = .5 + np.arctan2(z, np.sqrt(wx*wx+wy*wy))/math.pi
    # The finite bank is far from the HDR seam; fail rather than invent a
    # wrapped sample if a future field moves there without a reviewed map.
    xx, yy = u*coverage.shape[1]-.5, v*coverage.shape[0]-.5
    _require(xx.min() >= 0 and xx.max() <= coverage.shape[1]-1 and yy.min() >= 0 and yy.max() <= coverage.shape[0]-1,
             'Finite density detail left its reviewed licensed HDR domain')
    detail = _bilinear(coverage, yy, xx)
    return LICENSE_GAIN_RANGE[0] + (LICENSE_GAIN_RANGE[1]-LICENSE_GAIN_RANGE[0])*detail


def build_density_grid(licensed_coverage, deadline):
    """Native-only finite volume bake; old observers never become textures."""
    from . import layered_cloud_refinement as layers
    layers._native_only()
    _require(licensed_coverage.shape == (2048, 4096) and np.isfinite(licensed_coverage).all() and
             licensed_coverage.min() >= 0 and licensed_coverage.max() <= 1, 'Exact licensed4K native detail required')
    global _DENSITY_CACHE
    key = (_sha(licensed_coverage), hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    if _DENSITY_CACHE is not None and _DENSITY_CACHE[0] == key:
        return _DENSITY_CACHE[1], _DENSITY_CACHE[2], True
    _, bounds, _ = geometry()
    axes = [np.linspace(bounds[i, 0], bounds[i, 1], GRID_SHAPE[i]) for i in range(3)]
    density = np.zeros(GRID_SHAPE, np.float32)
    for start in range(0, GRID_SHAPE[0], GRID_BLOCK_R):
        _budget(deadline)
        end = min(start+GRID_BLOCK_R, GRID_SHAPE[0])
        rr, ff, zz = np.meshgrid(axes[0][start:end], axes[1], axes[2], indexing='ij')
        gain = _licensed_gain(licensed_coverage, rr, ff, zz)
        density[start:end] = density_points(rr, ff, zz, gain).astype(np.float32)
    _require(np.isfinite(density).all() and density.min() >= 0, 'Nonfinite or negative volume extinction')
    for axis in range(3):
        _require(np.count_nonzero(np.take(density, (0, density.shape[axis]-1), axis=axis)) == 0,
                 'Finite cloud density touches a table boundary; refuse clipping')
    _DENSITY_CACHE = key, density, bounds
    return density, bounds, False


def sunlight_transmission(density, bounds, source_rf_z, moisture, deadline=None):
    """Same-density directional Beer–Lambert integration along the F axis.

    Characteristics advance one F cell with bilinear R/Z interpolation. The
    actual retained solar trajectory has F as its positive dominant axis.
    No alternate colour/support field enters this calculation.
    """
    direction = np.asarray(source_rf_z, np.float64)
    _require(direction.shape == (3,) and np.isfinite(direction).all() and abs(np.linalg.norm(direction)-1.) < 1e-6,
             'A normalized retained solar direction is required')
    _require(0 <= moisture <= 1, 'Weather optical depth fraction is out of bounds')
    output = np.zeros_like(density)
    if direction[2] <= 0 or moisture == 0:
        return output
    _require(direction[1] > 0 and int(np.argmax(np.abs(direction))) == 1, 'Solar trajectory left the bounded F-characteristic solver')
    delta = (bounds[:, 1]-bounds[:, 0])/(np.array(density.shape)-1)
    distance = delta[1]/direction[1]
    rr, zz = np.indices((density.shape[0], density.shape[2]), dtype=np.float64)
    next_r = rr + distance*direction[0]/delta[0]
    next_z = zz + distance*direction[2]/delta[2]
    # Node locations span the closed finite box. At its source-facing F
    # boundary the remaining in-box path is zero, not another half cell.
    previous_depth = np.zeros((density.shape[0], density.shape[2]), np.float64)
    output[:, -1, :] = 1.
    for index in range(density.shape[1]-2, -1, -1):
        if deadline is not None and index % 16 == 0:
            _budget(deadline)
        depth = (_bilinear(previous_depth, next_r, next_z) + .5*distance*moisture*
                 (density[:, index, :] + _bilinear(density[:, index+1, :], next_r, next_z)))
        output[:, index, :] = np.exp(-depth).astype(np.float32)
        previous_depth = depth
    _require(np.isfinite(output).all() and output.min() >= 0 and output.max() <= 1, 'Solar transmission left physical bounds')
    return output


def integrate_optical(density, sunlight, bounds, r, f, camera_intrinsic_rf_z, moisture, *, steps=VIEW_STEPS):
    """Return raw material tau and its illumination moment along each ray.

    Weather affects the light and scattering weights, while returned raw tau
    remains unevolved so the existing shader applies its weather factor once.
    """
    r, f = np.broadcast_arrays(np.asarray(r, np.float64), np.asarray(f, np.float64))
    shape = r.shape
    r, f = r.ravel(), f.ravel()
    camera = np.asarray(camera_intrinsic_rf_z, np.float64)
    _require(camera.shape == (3,) and camera[2] < bounds[2, 0] and 0 < moisture <= 1 and steps >= 2,
             'Camera/weather cannot traverse this finite cloud layer')
    slopes = ((r-camera[0])/(1-camera[2]), (f-camera[1])/(1-camera[2]))
    lower, upper = np.full(r.shape, bounds[2, 0]), np.full(r.shape, bounds[2, 1])
    for axis, slope in enumerate(slopes):
        moving = np.abs(slope) > 1e-12
        safe = np.where(moving, slope, 1.)
        first = camera[2] + (bounds[axis, 0]-camera[axis])/safe
        last = camera[2] + (bounds[axis, 1]-camera[axis])/safe
        within = bounds[axis, 0] <= camera[axis] <= bounds[axis, 1]
        lower = np.maximum(lower, np.where(moving, np.minimum(first, last), -np.inf if within else np.inf))
        upper = np.minimum(upper, np.where(moving, np.maximum(first, last), np.inf if within else -np.inf))
    active = upper > lower
    raw_tau, moment = np.zeros(r.shape), np.zeros(r.shape)
    if not active.any():
        return raw_tau.reshape(shape), moment.reshape(shape)
    sr, sf = slopes[0][active], slopes[1][active]
    step_z = (upper[active]-lower[active])/steps
    step_length = step_z*np.sqrt(1+sr*sr+sf*sf)
    tau = np.zeros(step_z.shape)
    transmission, weighted_light = np.ones(step_z.shape), np.zeros(step_z.shape)
    for index in range(steps):
        zz = lower[active] + (index+.5)*step_z
        rr = camera[0] + sr*(zz-camera[2])
        ff = camera[1] + sf*(zz-camera[2])
        extinction = _trilinear(density, bounds, rr, ff, zz)
        direct = _trilinear(sunlight, bounds, rr, ff, zz)
        delta_tau = extinction*step_length
        alpha = -np.expm1(-moisture*delta_tau)
        weighted_light += transmission*alpha*direct
        transmission *= 1-alpha
        tau += delta_tau
    coverage = -np.expm1(-moisture*tau)
    fraction = np.divide(weighted_light, coverage, out=np.zeros_like(weighted_light), where=coverage > 1e-14)
    _require(np.isfinite(tau).all() and np.isfinite(fraction).all() and tau.min() >= 0 and
             fraction.min() >= -1e-12 and fraction.max() <= 1+1e-12, 'Integrated cloud moments violate physical bounds')
    raw_tau[active] = tau
    moment[active] = tau*np.clip(fraction, 0, 1)
    return raw_tau.reshape(shape), moment.reshape(shape)


class NativeField:
    def __init__(self, density, sunlight, bounds, camera, moisture, deadline, proof):
        self.density, self.sunlight, self.bounds = density, sunlight, bounds
        self.camera, self.moisture, self.deadline = camera, moisture, deadline
        self.proof = proof

    def optical_channels(self, r, f):
        _budget(self.deadline)
        depth, moment = integrate_optical(self.density, self.sunlight, self.bounds, r, f, self.camera, self.moisture)
        encoded = depth/(1+depth)
        fraction = np.divide(moment, depth, out=np.zeros_like(moment), where=depth > 1e-12)
        return encoded, fraction


def frame_contract(frame):
    """Exact retained camera, solar, weather and world transport for the bake."""
    from . import layered_cloud_refinement as layers
    from .coastal_cloud_masses_r13 import weather_state
    from .coastal_radiance_refinement import radiance_state
    layer = layers.cloud_state(frame)
    axes = np.array((layers.WORLD_RIGHT_XY, layers.WORLD_FORWARD_XY), np.float64)
    world_sun = np.asarray(radiance_state(frame)['solar_direction'])
    solar = np.r_[axes@world_sun[:2], world_sun[2]]
    moisture = weather_state(frame)['remaining_low_optical_depth_fraction']
    camera_world = np.asarray(layer['camera_origin_world'])/layers.LOW_HEIGHT_M
    # Same camera and advection as the existing plane lookup: use intrinsic
    # cloud coordinates; at Z=1 the ray passes through the shader's RF point.
    offset = np.asarray(layer['low']['offset_XY_over_H'])
    camera = np.r_[axes@(camera_world[:2]-offset), camera_world[2]]
    return {'frame_zero_based': float(frame),
            'solar_source': 'Unchanged coastal_radiance_refinement.radiance_state(frame).solar_direction',
            'solar_world_direction': world_sun.tolist(), 'solar_RFZ_direction': solar.tolist(),
            'camera_intrinsic_RFZ': camera.tolist(), 'camera_world_origin': list(layer['camera_origin_world']),
            'retained_world_advection_XY_over_H': list(offset), 'weather_remaining_depth': moisture}


def prepare_native_field(licensed_coverage, frame):
    from . import layered_cloud_refinement as layers
    layers._native_only()
    start = time.monotonic()
    deadline = start+MAX_FIELD_SECONDS
    contract = frame_contract(frame)
    density, bounds, cache_hit = build_density_grid(licensed_coverage, deadline)
    built = time.monotonic()
    moisture = contract['weather_remaining_depth']
    sunlight = sunlight_transmission(density, bounds, contract['solar_RFZ_direction'], moisture, deadline)
    lit = time.monotonic()
    camera = np.asarray(contract['camera_intrinsic_RFZ'])
    stored = density.nbytes+sunlight.nbytes
    _require(stored <= MAX_PERSISTENT_ARRAY_BYTES, 'Connected density/light tables exceed explicit memory bound')
    tau_bound = float(density.max())*float(np.linalg.norm(bounds[:, 1]-bounds[:, 0]))
    _require(tau_bound/(1+tau_bound) < 254.5/255., 'Connected volume cannot guarantee invertible rational R8')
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
             'source_images_or_AI': False, 'visual_pass': False, 'motion_pass': False}
    return NativeField(density, sunlight, bounds, camera, moisture, deadline, proof)
