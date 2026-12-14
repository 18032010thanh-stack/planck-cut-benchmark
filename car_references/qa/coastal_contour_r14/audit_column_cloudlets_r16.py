"""Analytic column conservation and sparse ray witnesses; no production bake."""
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.video01 import coastal_cloudlet_columns_r16 as candidate
from car_references.video01 import coastal_cloudlet_density_r15 as failed_ac
from car_references.video01 import coastal_contour_density_r14 as macro
from car_references.video01 import coastal_connected_density_r13 as transport
from car_references.video01 import layered_cloud_refinement as layers
from car_references.video01 import coastal_radiance_refinement as radiance
from car_references.video01.beach_camera_refinement import pixel_ray


def integral(values, z):
    return np.sum(.5*(values[..., 1:]+values[..., :-1])*np.diff(z), axis=-1)


def summary(values):
    values = np.asarray(values)
    return {'n': len(values), 'min': float(values.min()), 'median': float(np.median(values)),
            'p90': float(np.percentile(values, 90)), 'max': float(values.max())}


def run():
    rng = np.random.default_rng(1615300)
    clouds, bounds = candidate.geometry()
    rf = rng.uniform(bounds[:2, 0], bounds[:2, 1], (4096, 2))
    center_density = macro.density_points(rf[:, 0], rf[:, 1], 1., frame=316)
    rf = rf[center_density > 0.]
    fraction = candidate.cloudlet_fraction(rf[:, 0], rf[:, 1], 1.)
    assert (fraction == 0.).sum() > 10 and (fraction == 1.).sum() > 10
    for z in (.97, .985, 1., 1.015, 1.03):
        assert np.array_equal(fraction, candidate.cloudlet_fraction(rf[:, 0], rf[:, 1], z))
    empty = rf[fraction == 0.][:24]
    zz = np.linspace(.97, 1.03, 2001)
    empty_density = candidate.density_points(empty[:, 0:1], empty[:, 1:2], zz, frame=316)
    assert np.count_nonzero(empty_density) == 0

    # Independent analytic integral of (1-(z/h)^2)^2 is 16h/15.
    # All macro caps have the same rho=40, so their union at fixed RF is
    # the cap with the largest half-height, not a sum of overlapping caps.
    selected = rf[:48]
    max_h = np.zeros(len(selected))
    for cloud in clouds:
        distance = macro.footprint_distance(selected[:, 0], selected[:, 1], cloud)
        max_h = np.maximum(max_h, np.minimum(cloud['max_half_height'], .65*np.maximum(distance, 0.)))
    selected_fraction = candidate.cloudlet_fraction(selected[:, 0], selected[:, 1], 1.)
    target = (16./15.)*max_h*40.*selected_fraction
    # Integrate on each cap's own support. A shared coarse Z grid can miss
    # a legitimate very thin boundary column and is not a conservation test.
    ordinates, weights = np.polynomial.legendre.leggauss(64)
    new_half = max_h*candidate.CAP_THICKNESS_SCALE
    new_z = 1.+new_half[:, None]*ordinates
    old_z = 1.+max_h[:, None]*ordinates
    values = candidate.density_points(selected[:, 0:1], selected[:, 1:2], new_z, frame=316)
    measured = (values@weights)*new_half
    error = float(np.max(np.abs(measured-target)))
    assert error < 1.e-6
    # License gain is transported with the compressed material coordinate.
    # A nonconstant analytic gain witnesses the Jacobian rule independently
    # of the native licensed texture and without building a table.
    material_z = candidate.original_height(new_z)
    new_gain = 1.+.2*np.sin(61.*material_z)
    old_gain = 1.+.2*np.sin(61.*old_z)
    transported = ((values*new_gain)@weights)*new_half
    old_values = macro.density_points(selected[:, 0:1], selected[:, 1:2], old_z, frame=316)
    expected_licensed = ((old_values*old_gain)@weights)*max_h*selected_fraction
    licensed_error = float(np.max(np.abs(transported-expected_licensed)))
    assert licensed_error < 1.e-6

    points = rng.uniform(bounds[:, 0], bounds[:, 1], (4096, 3))
    for frame in (293., 300., 309., 316., 324., 329., 332.):
        old = macro.density_points(*points.T, frame=frame)
        new = candidate.density_points(*points.T, frame=frame)
        assert np.isfinite(new).all() and 0. <= new.min() <= new.max() <= candidate.EXTINCTION_UPPER
        assert np.count_nonzero(new[old == 0.]) == 0
        assert candidate.frame_contract(frame) == macro.frame_contract(frame)
    assert candidate.integrate_optical is transport.integrate_optical
    assert candidate.sunlight_transmission is transport.sunlight_transmission
    assert candidate.add_diffuse_sky_in_place is failed_ac.add_diffuse_sky_in_place

    # The same unordered, no-image ray set diagnoses visibility. Values are
    # reports, never a fitted objective or a rendered pass gate.
    rng = np.random.default_rng(1615300)
    pixels = np.column_stack((rng.uniform(0., 1080., 96), rng.uniform(0., 265., 96)))
    axes = np.asarray([layers.WORLD_RIGHT_XY, layers.WORLD_FORWARD_XY])
    rays = []
    z = np.linspace(.97, 1.03, 193)
    for frame in (300, 309, 316):
        dirs = np.asarray([pixel_ray(tuple(p), frame, True) for p in pixels])
        q = layers.plane_coordinates(dirs, frame, 'low')
        target_rf = q @ axes.T
        camera = np.asarray(candidate.frame_contract(frame)['camera_intrinsic_RFZ'])
        t = (z-camera[2])/(1.-camera[2])
        rr = camera[0]+(target_rf[:, 0:1]-camera[0])*t
        ff = camera[1]+(target_rf[:, 1:2]-camera[1])*t
        length = np.sqrt(np.sum((np.column_stack((target_rf, np.ones(len(q))))-camera)**2, axis=1))/(1.-camera[2])
        row = {'frame': frame}
        tau = {}
        for name, producer in (('old_macro', macro), ('AC_failed', failed_ac), ('candidate', candidate)):
            tau[name] = integral(producer.density_points(rr, ff, z, frame=frame), z)*length
        active = tau['old_macro'] > .15
        for name in tau:
            row[name] = summary(tau[name][active])
            row[name]['rays_with_tau_over_1_5'] = int((tau[name] > 1.5).sum())
            row[name]['rays_with_tau_below_0_03_inside_macro'] = int((tau[name][active] < .03).sum())
        row['candidate_over_old_depth_on_macro_active'] = summary(tau['candidate'][active]/tau['old_macro'][active])
        rays.append(row)

    derived_peak = candidate.EXTINCTION_UPPER*candidate.LICENSE_GAIN_RANGE[1]
    tau_bound = derived_peak*float(np.linalg.norm(bounds[:, 1]-bounds[:, 0]))
    encoded_bound = tau_bound/(1.+tau_bound)
    assert encoded_bound < 254.5/255.
    assert 2*4*math.prod(candidate.GRID_SHAPE) <= candidate.MAX_PERSISTENT_ARRAY_BYTES
    finest = np.asarray(candidate.CELL_WAVELENGTH_RF)/2**(len(candidate.CELL_OCTAVE_WEIGHTS)-1)
    spacing = (bounds[:2, 1]-bounds[:2, 0])/(np.asarray(candidate.GRID_SHAPE[:2])-1)
    assert min(finest/spacing) > 3.
    bound = radiance.radiance_bound()
    assert bound['camera_value_upper'] < 9.99
    proof = {
        'schema': 'V01_S16_R16_COLUMN_CLOUDLET_PURE_AUDIT',
        'status': 'PURE_MASS_AND_CONTRACT_PASS_NATIVE_VISUAL_AND_MOTION_PENDING',
        'helper_sha256': hashlib.sha256(Path(candidate.__file__).read_bytes()).hexdigest(),
        'failed_AC_baseline_sha256_unchanged': candidate.BASELINE_SHA256,
        'fixed_height_coherent_porosity': True,
        'tested_empty_columns': len(empty),
        'empty_column_nonzero_cells': 0,
        'analytic_cap_mass_maximum_absolute_error': error,
        'transported_nonconstant_license_gain_mass_maximum_absolute_error': licensed_error,
        'geometry_support_never_expands_outside_old_macro': True,
        'macro_camera_sun_advection_formation_drying_contracts_exact': True,
        'direct_view_and_diffuse_transport_functions_exact': True,
        'noise_scale_threshold_octaves_seed_unchanged': True,
        'peak_extinction_before_license_derived_from_40_divided_by_0_65': candidate.EXTINCTION_UPPER,
        'peak_extinction_with_license_derived': derived_peak,
        'rational_R8_global_upper_bound': encoded_bound,
        'rational_R8_unchanged_limit': 254.5/255.,
        'same_grid_shape': list(candidate.GRID_SHAPE),
        'persistent_density_light_bytes': 2*4*math.prod(candidate.GRID_SHAPE),
        'radiance_interval_bound_unchanged': bound['camera_value_upper'],
        'glare_threshold_unchanged': bound['threshold_preserved'],
        'sparse_ray_witnesses_not_rendered': rays,
        'local_Blender_or_production_table_or_image_bake': False,
        'source_image_pixels_enter_production': False,
        'visual_pass': False,
        'motion_pass': False,
        'native_canaries_required': [300, 309, 316],
        'continuous_range_after_visible_improvement_only': [293, 332]
    }
    candidate.producer_contract()
    Path(__file__).with_name('COLUMN_CLOUDLET_R16_PURE_AUDIT.json').write_text(json.dumps(proof, indent=2, allow_nan=False)+'\n')
    print(json.dumps(proof, indent=2, allow_nan=False))


if __name__ == '__main__':
    run()
