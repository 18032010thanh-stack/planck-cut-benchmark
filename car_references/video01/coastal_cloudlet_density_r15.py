"""S16 porous cloudlets with direct and diffuse transport through one density.

R14 native F316 preserves broad placement but presents smooth brown caps.
This bounded candidate retains its fixed contours, world advection, humidity
front and drying clock. Fixed three-dimensional porosity breaks those caps
into thin cloudlets. A conservative two-stream diffuse-sky approximation
fills their undersides using the same extinction as direct sun and view rays.
No image, colour mask, camera-following shape or per-frame random seed enters
the field. Production tables and images are GitHub Blender only.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
import time

import numpy as np

from . import coastal_contour_density_r14 as macro
from . import coastal_connected_density_r13 as transport

SCHEMA = 'V01_S16_POROUS_CLOUDLET_SHARED_TRANSPORT_R15_R01'
GRID_SHAPE = transport.GRID_SHAPE
GRID_BLOCK_R = transport.GRID_BLOCK_R
VIEW_STEPS = transport.VIEW_STEPS
MAX_FIELD_SECONDS = transport.MAX_FIELD_SECONDS
MAX_PERSISTENT_ARRAY_BYTES = transport.MAX_PERSISTENT_ARRAY_BYTES
SOURCE_SHA256 = transport.SOURCE_SHA256
LICENSE_GAIN_RANGE = transport.LICENSE_GAIN_RANGE
DATA_SHA256 = macro.DATA_SHA256

# World lengths divided by retained H=2000 m. The ~51px horizontal / ~43px
# vertical primary scale near F309 comes from the existing camera; it is an
# inferred texture scale, not a recovered source-image mask. Three octaves
# remain resolved by the unchanged 320x320x48 native table.
CELL_WAVELENGTH_RFZ = (.065, .110, .018)
CELL_OCTAVE_WEIGHTS = (.55, .30, .15)
CELL_SEED = 151603
POROSITY_INTERVAL = (.40, .58)
CAP_THICKNESS_SCALE = .65

# Bounded sky fill approximates conservative scattering in one vertical
# column. g is the inferred cloud-droplet transport asymmetry, not a fit to
# a source shadow mask. Upper/lower boundary illumination and this mix are
# declared modelling assumptions; the native images must judge the result.
DIFFUSE_ASYMMETRY = .80
DIFFUSE_ORDINATE_MU = 1./math.sqrt(3.)
DIFFUSE_LOWER_BOUNDARY = .20
DIFFUSE_SOURCE_WEIGHT = .65
_DENSITY_CACHE = None

_require = transport._require
_sha = transport._sha
_budget = transport._budget
load_data = macro.load_data
geometry = macro.geometry
footprint_distance = macro.footprint_distance
formation_state = macro.formation_state
formation_fraction = macro.formation_fraction
frame_contract = macro.frame_contract
integrate_optical = transport.integrate_optical
sunlight_transmission = transport.sunlight_transmission


def cloudlet_fraction(r, f, z):
    """Fixed smooth 3D material porosity in the advected world coordinates."""
    r, f, z = np.broadcast_arrays(np.asarray(r, np.float64), np.asarray(f, np.float64),
                                np.asarray(z, np.float64))
    _require(np.isfinite(r).all() and np.isfinite(f).all() and np.isfinite(z).all(),
             'Finite cloudlet coordinates required')
    noise = np.zeros(r.shape, np.float64)
    for octave, weight in enumerate(CELL_OCTAVE_WEIGHTS):
        frequency = 2.**octave
        noise += weight*transport._noise(
            frequency*r/CELL_WAVELENGTH_RFZ[0],
            frequency*f/CELL_WAVELENGTH_RFZ[1],
            frequency*(z-1.)/CELL_WAVELENGTH_RFZ[2],
            CELL_SEED+7919*octave)
    value = .5+.5*noise
    t = np.clip((value-POROSITY_INTERVAL[0]) /
                (POROSITY_INTERVAL[1]-POROSITY_INTERVAL[0]), 0., 1.)
    return t*t*t*(t*(t*6.-15.)+10.)


def _thin_cap(distance, z, cloud):
    slope = load_data()['thickness_from_positive_horizontal_distance_slope']
    half_height = CAP_THICKNESS_SCALE*np.minimum(
        cloud['max_half_height'], slope*np.maximum(distance, 0.))
    active = half_height > 0.
    ratio = np.abs(np.asarray(z)-1.)/np.where(active, half_height, 1.)
    cap = np.maximum(1.-ratio*ratio, 0.)**2
    return np.where(active, cap*cloud['extinction'], 0.)


def density_points(r, f, z, licensed_gain=1., *, frame):
    """Sparse pure witnesses; native-only bake constructs the production table."""
    r, f, z = np.broadcast_arrays(np.asarray(r, np.float64), np.asarray(f, np.float64),
                                np.asarray(z, np.float64))
    value = np.zeros(r.shape, np.float64)
    for cloud in geometry()[0]:
        value = np.maximum(value, _thin_cap(footprint_distance(r, f, cloud), z, cloud))
    gain = np.asarray(licensed_gain, np.float64)
    _require(np.isfinite(gain).all() and np.all((gain >= LICENSE_GAIN_RANGE[0]) &
                                               (gain <= LICENSE_GAIN_RANGE[1])),
             'Licensed cloud detail exceeds retained extinction-gain bounds')
    return value*gain*formation_fraction(r, f, frame)*cloudlet_fraction(r, f, z)


def diffuse_column_source(tau_above, tau_below):
    """Conservative two-stream column mean, normalized to its empty-column mean.

    With upper incident intensity 1, lower incident intensity b and transport
    depth T, the constant net flux is 2(1-b)/(2+T). The two-stream mean at a
    point is (1+b+tau_below+b*tau_above)/(2+T). It uses the SAME material
    column as the view/direct-sun integrals; no independent light/shade mask.
    Values above the empty-sky normalization are capped at its reviewed source
    endpoint, preserving the existing radiance interval bound.
    """
    above, below = np.broadcast_arrays(np.asarray(tau_above, np.float64),
                                      np.asarray(tau_below, np.float64))
    _require(np.isfinite(above).all() and np.isfinite(below).all() and
             np.all(above >= 0.) and np.all(below >= 0.),
             'Diffuse cloud transport requires finite nonnegative depths')
    b = DIFFUSE_LOWER_BOUNDARY
    mean = (1.+b+below+b*above)/(2.+above+below)
    return np.clip(mean/((1.+b)/2.), 0., 1.)


def add_diffuse_sky_in_place(sunlight, density, bounds, moisture, deadline):
    """Combine direct solar and diffuse column transport, retaining two tables."""
    _require(sunlight.shape == density.shape and density.shape == GRID_SHAPE and
             0. <= moisture <= 1., 'Cloudlet native table/weather shape changed')
    dz = float(bounds[2, 1]-bounds[2, 0])/(GRID_SHAPE[2]-1)
    transport_factor = moisture*(1.-DIFFUSE_ASYMMETRY)/DIFFUSE_ORDINATE_MU
    direct_min, direct_max = float(sunlight.min()), float(sunlight.max())
    diffuse_min, diffuse_max = math.inf, -math.inf
    for first in range(0, GRID_SHAPE[0], GRID_BLOCK_R):
        _budget(deadline)
        last = min(first+GRID_BLOCK_R, GRID_SHAPE[0])
        block = density[first:last].astype(np.float64)
        segments = .5*(block[..., 1:]+block[..., :-1])*dz*transport_factor
        below = np.zeros_like(block)
        below[..., 1:] = np.cumsum(segments, axis=2)
        total = below[..., -1:]
        above = np.maximum(total-below, 0.)
        diffuse = diffuse_column_source(above, below)
        diffuse_min = min(diffuse_min, float(diffuse.min()))
        diffuse_max = max(diffuse_max, float(diffuse.max()))
        sunlight[first:last] = ((1.-DIFFUSE_SOURCE_WEIGHT)*sunlight[first:last]+
                                DIFFUSE_SOURCE_WEIGHT*diffuse).astype(np.float32)
    _require(np.isfinite(sunlight).all() and sunlight.min() >= 0. and sunlight.max() <= 1.,
             'Combined cloudlet illumination left the retained optical source bounds')
    return {'method': 'DIRECT_SUN_PLUS_CONSERVATIVE_TWO_STREAM_DIFFUSE_FROM_SAME_DENSITY',
            'transport_asymmetry_inferred': DIFFUSE_ASYMMETRY,
            'ordinate_mu': DIFFUSE_ORDINATE_MU,
            'lower_upper_boundary_intensity_ratio_inferred': DIFFUSE_LOWER_BOUNDARY,
            'diffuse_source_weight_inferred': DIFFUSE_SOURCE_WEIGHT,
            'direct_sun_fraction_min_max': [direct_min, direct_max],
            'normalized_diffuse_source_min_max': [diffuse_min, diffuse_max],
            'combined_source_min_max': [float(sunlight.min()), float(sunlight.max())],
            'uses_same_material_extinction_and_weather': True,
            'source_function_endpoint_limit_retained': [0., 1.],
            'full_multiple_scattering_solve': False,
            'independent_colour_or_shade_mask': False}


def producer_contract():
    return {'schema': SCHEMA, 'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'sparse_geometry_data_sha256': DATA_SHA256,
            'retained_macro_producer': macro.producer_contract(),
            'unchanged_direct_transport_module_sha256': hashlib.sha256(Path(transport.__file__).read_bytes()).hexdigest(),
            'grid_shape_RFZ': GRID_SHAPE, 'density_dtype': 'float32',
            'camera_quadrature_steps': VIEW_STEPS,
            'solar_solver': 'UNCHANGED_DOMINANT_F_BEER_LAMBERT_PLUS_SAME_DENSITY_DIFFUSE_COLUMN',
            'native_field_total_budget_seconds': MAX_FIELD_SECONDS,
            'maximum_persistent_density_plus_light_bytes': MAX_PERSISTENT_ARRAY_BYTES,
            'macro_geometry_front_advection_drying_unchanged': True,
            'fixed_world_cloudlet_wavelength_RFZ_over_H': CELL_WAVELENGTH_RFZ,
            'cloudlet_octave_weights': CELL_OCTAVE_WEIGHTS,
            'cloudlet_seed': CELL_SEED, 'frame_or_camera_dependent_randomness': False,
            'porosity_smooth_transition': POROSITY_INTERVAL,
            'finite_cap_thickness_scale': CAP_THICKNESS_SCALE,
            'extinction_global_upper_before_detail': 40.,
            'licensed_density_gain': LICENSE_GAIN_RANGE,
            'diffuse_asymmetry': DIFFUSE_ASYMMETRY,
            'diffuse_ordinate_mu': DIFFUSE_ORDINATE_MU,
            'diffuse_lower_boundary': DIFFUSE_LOWER_BOUNDARY,
            'diffuse_source_weight': DIFFUSE_SOURCE_WEIGHT,
            'same_density_for_view_direct_and_diffuse': True,
            'source_image_pixels_or_AI': False,
            'physical_scale_density_and_diffuse_parameters_are_inferred': True,
            'visual_pass': False, 'motion_pass': False}


def build_density_grid(licensed_coverage, deadline, frame):
    from . import layered_cloud_refinement as layers
    layers._native_only()
    _require(licensed_coverage.shape == (2048, 4096) and np.isfinite(licensed_coverage).all() and
             licensed_coverage.min() >= 0. and licensed_coverage.max() <= 1.,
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
    for first in range(0, GRID_SHAPE[0], GRID_BLOCK_R):
        _budget(deadline)
        last = min(first+GRID_BLOCK_R, GRID_SHAPE[0])
        rr, ff, zz = np.meshgrid(axes[0][first:last], axes[1], axes[2], indexing='ij')
        value = np.zeros(rr.shape, np.float64)
        for cloud, distance in zip(clouds, distances):
            value = np.maximum(value, _thin_cap(distance[first:last, :, None], zz, cloud))
        gain = transport._licensed_gain(licensed_coverage, rr, ff, zz)
        density[first:last] = (value*gain*formation[first:last, :, None]*
                               cloudlet_fraction(rr, ff, zz)).astype(np.float32)
    _require(np.isfinite(density).all() and density.min() >= 0. and density.max() <= 54.,
             'Cloudlet extinction left its unchanged finite material bound')
    for axis in range(3):
        _require(np.count_nonzero(np.take(density, (0, density.shape[axis]-1), axis=axis)) == 0,
                 'Cloudlet material touches a table boundary; refuse clipping')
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
    illumination = sunlight_transmission(density, bounds, contract['solar_RFZ_direction'], moisture, deadline)
    direct_built = time.monotonic()
    diffuse_proof = add_diffuse_sky_in_place(illumination, density, bounds, moisture, deadline)
    lit = time.monotonic()
    camera = np.asarray(contract['camera_intrinsic_RFZ'])
    stored = density.nbytes+illumination.nbytes
    _require(stored <= MAX_PERSISTENT_ARRAY_BYTES, 'Cloudlet density/light tables exceed explicit memory bound')
    tau_bound = float(density.max())*float(np.linalg.norm(bounds[:, 1]-bounds[:, 0]))
    _require(tau_bound/(1.+tau_bound) < 254.5/255., 'Cloudlet field cannot guarantee invertible rational R8')
    proof = {'producer': producer_contract(), 'frame_contract': contract,
             'density_grid_shape_RFZ': list(density.shape), 'bounds_RFZ_over_height': bounds.tolist(),
             'density_grid_float32_sha256': _sha(density), 'sunlight_grid_float32_sha256': _sha(illumination),
             'sunlight_grid_semantics': 'BOUNDED_DIRECT_PLUS_DIFFUSE_SOURCE_FROM_SAME_DENSITY',
             'density_grid_cache_reused': cache_hit, 'persistent_array_bytes': stored,
             'density_min_max': [float(density.min()), float(density.max())],
             'density_nonzero_cells': int(np.count_nonzero(density)),
             'licensed_coverage_float_sha256': _sha(licensed_coverage), 'licensed_asset_sha256': SOURCE_SHA256,
             'raw_material_depth_global_upper_bound': tau_bound,
             'rational_R8_global_upper_bound': tau_bound/(1.+tau_bound),
             'density_build_seconds': built-start, 'sunlight_solve_seconds': direct_built-built,
             'diffuse_solve_seconds': lit-direct_built, 'diffuse_transport': diffuse_proof,
             'source_moment_from_same_density_only': True, 'independent_shadow_colour_mask': False,
             'sparse_fixed_macro_geometry_with_fixed_3D_porosity': True,
             'reference_pixels_or_per_pixel_geometry': False,
             'source_images_or_AI': False, 'visual_pass': False, 'motion_pass': False}
    return transport.NativeField(density, illumination, bounds, camera, moisture, deadline, proof)
