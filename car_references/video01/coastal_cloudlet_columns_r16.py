"""S16 cloud columns: preserve optical mass while exposing coherent clear gaps.

AC R15 rendered a faint veil. Its unchanged-extinction cap contraction and
three-dimensional porosity removed most material on visible rays. This bounded
revision keeps the exact RF noise, thresholds, scale and seed at the central
height, extends that material pattern through each finite cap, and pushes the
old cap's mass into its retained 0.65 thickness. It does not multiply an image
opacity or change a light/colour endpoint. The same density still drives view,
direct-sun and diffuse transport. The failed R15 remains intact for A/B.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
import time

import numpy as np

from . import coastal_cloudlet_density_r15 as baseline
from . import coastal_contour_density_r14 as macro
from . import coastal_connected_density_r13 as transport

SCHEMA = 'V01_S16_COLUMN_CLOUDLETS_MASS_PRESERVING_R16_R01'
BASELINE_SHA256 = '82b242488efa0dc5df0bc2862953be4e15007209bce8fb46e0f3a1ea060289fa'
GRID_SHAPE = baseline.GRID_SHAPE
GRID_BLOCK_R = baseline.GRID_BLOCK_R
VIEW_STEPS = baseline.VIEW_STEPS
MAX_FIELD_SECONDS = baseline.MAX_FIELD_SECONDS
MAX_PERSISTENT_ARRAY_BYTES = baseline.MAX_PERSISTENT_ARRAY_BYTES
SOURCE_SHA256 = baseline.SOURCE_SHA256
LICENSE_GAIN_RANGE = baseline.LICENSE_GAIN_RANGE
DATA_SHA256 = baseline.DATA_SHA256
CAP_THICKNESS_SCALE = baseline.CAP_THICKNESS_SCALE
EXTINCTION_UPPER = 40./CAP_THICKNESS_SCALE
CELL_WAVELENGTH_RF = baseline.CELL_WAVELENGTH_RFZ[:2]
CELL_OCTAVE_WEIGHTS = baseline.CELL_OCTAVE_WEIGHTS
CELL_SEED = baseline.CELL_SEED
POROSITY_INTERVAL = baseline.POROSITY_INTERVAL
_DENSITY_CACHE = None

_require = transport._require
_sha = transport._sha
_budget = transport._budget
geometry = macro.geometry
footprint_distance = macro.footprint_distance
formation_state = macro.formation_state
formation_fraction = macro.formation_fraction
frame_contract = macro.frame_contract
integrate_optical = transport.integrate_optical
sunlight_transmission = transport.sunlight_transmission
add_diffuse_sky_in_place = baseline.add_diffuse_sky_in_place


def cloudlet_fraction(r, f, z):
    """Fixed RF material columns; gaps do not refill at another cap height."""
    r, f, z = np.broadcast_arrays(np.asarray(r, np.float64), np.asarray(f, np.float64),
                                np.asarray(z, np.float64))
    _require(np.isfinite(z).all(), 'Finite cloud-column heights required')
    return baseline.cloudlet_fraction(r, f, np.ones_like(z))


def original_height(z):
    return 1.+(np.asarray(z, np.float64)-1.)/CAP_THICKNESS_SCALE


def _compressed_cap(distance, z, cloud):
    # Change of variables: rho_new(z)=rho_old(1+(z-1)/s)/s. Thus integral
    # rho_new dz equals integral rho_old dz for every retained RF column.
    return macro._volume_from_distance(distance, original_height(z), cloud)/CAP_THICKNESS_SCALE


def density_points(r, f, z, licensed_gain=1., *, frame):
    """Sparse pure witnesses only. A constant supplied gain is transported mass."""
    r, f, z = np.broadcast_arrays(np.asarray(r, np.float64), np.asarray(f, np.float64),
                                np.asarray(z, np.float64))
    value = np.zeros(r.shape, np.float64)
    for cloud in geometry()[0]:
        value = np.maximum(value, _compressed_cap(footprint_distance(r, f, cloud), z, cloud))
    gain = np.asarray(licensed_gain, np.float64)
    _require(np.isfinite(gain).all() and np.all((gain >= LICENSE_GAIN_RANGE[0]) &
                                               (gain <= LICENSE_GAIN_RANGE[1])),
             'Licensed cloud detail exceeds retained gain bounds')
    return value*gain*formation_fraction(r, f, frame)*cloudlet_fraction(r, f, z)


def producer_contract():
    _require(hashlib.sha256(Path(baseline.__file__).read_bytes()).hexdigest() == BASELINE_SHA256,
             'The failed AC baseline changed; refuse an unreviewed A/B dependency')
    proof = baseline.producer_contract()
    proof.pop('fixed_world_cloudlet_wavelength_RFZ_over_H')
    proof.update(schema=SCHEMA, module_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                 retained_AC_baseline_sha256=BASELINE_SHA256,
                 fixed_world_cloudlet_wavelength_RF_over_H=CELL_WAVELENGTH_RF,
                 material_porosity_constant_through_cap_height=True,
                 column_mass_before_porosity_preserved_by_change_of_variables=True,
                 column_mass_rule='rho_new(R,F,z)=rho_old(R,F,1+(z-1)/s)/s * fixed_RF_porosity; s=0.65',
                 licensed_detail_coordinates_compressed_with_material=True,
                 extinction_global_upper_before_detail=EXTINCTION_UPPER,
                 extinction_upper_is_derived_from_column_mass_not_fitted=True,
                 source_function_and_radiance_endpoints_unchanged=True,
                 alpha_postprocessing_or_image_contrast_boost=False)
    return proof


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
    fraction = cloudlet_fraction(rr2, ff2, 1.)*formation_fraction(rr2, ff2, frame)
    density = np.zeros(GRID_SHAPE, np.float32)
    for first in range(0, GRID_SHAPE[0], GRID_BLOCK_R):
        _budget(deadline)
        last = min(first+GRID_BLOCK_R, GRID_SHAPE[0])
        rr, ff, zz = np.meshgrid(axes[0][first:last], axes[1], axes[2], indexing='ij')
        value = np.zeros(rr.shape, np.float64)
        for cloud, distance in zip(clouds, distances):
            value = np.maximum(value, _compressed_cap(distance[first:last, :, None], zz, cloud))
        # The licensed small-scale material detail follows the same vertical
        # change of variables; leaving its Z coordinate fixed would break
        # the claimed column-mass preservation when its value varies with Z.
        gain = transport._licensed_gain(licensed_coverage, rr, ff, original_height(zz))
        density[first:last] = (value*gain*fraction[first:last, :, None]).astype(np.float32)
    material_bound = EXTINCTION_UPPER*LICENSE_GAIN_RANGE[1]
    _require(np.isfinite(density).all() and density.min() >= 0. and density.max() <= material_bound,
             'Column cloud extinction exceeds its mass-derived finite bound')
    for axis in range(3):
        _require(np.count_nonzero(np.take(density, (0, density.shape[axis]-1), axis=axis)) == 0,
                 'Column material touches a table boundary; refuse clipping')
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
    _require(stored <= MAX_PERSISTENT_ARRAY_BYTES, 'Column density/light tables exceed explicit memory bound')
    tau_bound = float(density.max())*float(np.linalg.norm(bounds[:, 1]-bounds[:, 0]))
    _require(tau_bound/(1.+tau_bound) < 254.5/255., 'Column field cannot guarantee invertible rational R8')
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
             'sparse_fixed_macro_geometry_with_fixed_column_porosity': True,
             'reference_pixels_or_per_pixel_geometry': False,
             'source_images_or_AI': False, 'visual_pass': False, 'motion_pass': False}
    return transport.NativeField(density, illumination, bounds, camera, moisture, deadline, proof)
