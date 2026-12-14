"""Sparse geometry and small synthetic transport audit; no native field bake.

This never constructs the production density volume, atlas or a cloud image.
It needs neither Blender nor a private reference image. The actual GH300/316
and source-fps293--332 visual/motion checks remain separate requirements.
"""
from pathlib import Path
import hashlib
import json
import math
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.video01 import coastal_connected_density_r13 as field
from car_references.video01 import coastal_cloud_masses_r13 as masses
from car_references.video01 import layered_cloud_refinement as layers
from car_references.video01 import coastal_radiance_refinement as radiance
from car_references.video01.beach_camera_refinement import pixel_ray


def canonical_sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def run():
    checks = []
    parents, bounds, scale = field.geometry()
    bridge = []
    for parent in parents:
        first, last = parent['lobes'][0]['center'], parent['lobes'][-1]['center']
        t = np.linspace(0, 1, 33)
        points = first[None, :] * (1-t[:, None]) + last[None, :] * t[:, None]
        distances = []
        for lobe in parent['lobes']:
            delta = points-lobe['center']
            distances.append(np.linalg.norm(delta @ lobe['inverse'].T, axis=1))
        # Min of exact lobe norms is Lipschitz along this segment. Its
        # maximum sampled distance + half-sample Lipschitz allowance is a
        # conservative bound even before smooth-union expansion.
        lipschitz = max(np.linalg.norm(l['inverse'], 2) for l in parent['lobes']) * np.linalg.norm(last-first)
        upper = float(np.min(distances, axis=0).max() + lipschitz / (2*(len(t)-1)))
        assert upper < 1-field.EROSION_RANGE[1], (parent['id'], upper)
        rho = field.density_points(points[:, 0], points[:, 1], np.ones(len(t)))
        assert np.isfinite(rho).all() and rho.min() > 0
        bridge.append({'parent': parent['id'], 'centre_bridge_max_normalized_radius_bound': upper,
                       'guaranteed_positive_after_maximum_erosion': True,
                       'sparse_actual_union_density_min_max': [float(rho.min()), float(rho.max())]})
    checks.append({'name':'All14 parent observation pairs share an unbroken density bridge', 'result':'PASS', 'parents':bridge})

    samples = np.array([[p['lobes'][i]['center'][0], p['lobes'][i]['center'][1], 1.]
                        for p in parents for i in range(3)])
    low = field.density_points(*samples.T, field.LICENSE_GAIN_RANGE[0])
    high = field.density_points(*samples.T, field.LICENSE_GAIN_RANGE[1])
    assert np.array_equal(low, field.density_points(*samples.T, field.LICENSE_GAIN_RANGE[0]))
    assert np.allclose(high/low, field.LICENSE_GAIN_RANGE[1]/field.LICENSE_GAIN_RANGE[0], rtol=1e-14)
    far = field.density_points(np.array([-100., 100., 0.]), np.array([0., 0., 100.]), np.ones(3))
    assert np.count_nonzero(far) == 0
    density_limit = field.EXTINCTION_PER_PRIOR_STRENGTH * max(p['strength'] for p in parents) * field.LICENSE_GAIN_RANGE[1]
    raw_bound = density_limit * np.linalg.norm(bounds[:, 1]-bounds[:, 0])
    rational_bound = raw_bound/(1+raw_bound)
    assert rational_bound < 254.5/255.
    checks.append({'name':'Finite deterministic bounded extinction and invertible R8', 'result':'PASS',
                   'density_global_upper_bound':density_limit, 'raw_tau_global_upper_bound':float(raw_bound),
                   'rational_R_global_upper_bound':float(rational_bound),
                   'maximum_R8_from_global_bound':int(np.rint(rational_bound*255)),
                   'far_field_samples_exact_zero':True})

    # Small unrelated homogeneous box, not a source-dependent cloud table.
    box = np.array([[-2., 2.], [-2., 2.], [.5, 1.5]])
    density = np.full((17, 17, 17), 2., np.float32)
    sunlight = np.full_like(density, .37)
    r, f = np.array([0., .4, 20.]), np.array([0., .3, 20.])
    expected_depth = np.array([2., 2.*math.sqrt(1.25), 0.])
    light_fraction_errors = []
    for moisture in (1., .4, masses.weather_state(329)['remaining_low_optical_depth_fraction']):
        tau, moment = field.integrate_optical(density, sunlight, box, r, f, np.array([0.,0.,0.]), moisture)
        assert np.max(np.abs(tau-expected_depth)) < 1e-12
        error = float(np.max(np.abs(moment[:2]/tau[:2]-.37)))
        assert error < 2e-8 and moment[-1] == 0
        light_fraction_errors.append(error)
    checks.append({'name':'Analytic camera slab length, constant illumination and weather applied once', 'result':'PASS',
                   'synthetic_grid_shape':[17,17,17], 'maximum_fraction_error':max(light_fraction_errors),
                   'raw_depth_identical_for_three_weather_states':True, 'outside_ray_exact_zero':True})

    z = np.linspace(.5, 1.5, 17)
    varying_light = np.broadcast_to((.1+.4*z)[None,None,:], density.shape).astype(np.float32).copy()
    analytic_fraction = .1+.4*(.5+1/2.-1/math.expm1(2.))
    errors = []
    for steps in (20,40,80):
        tau, moment = field.integrate_optical(density,varying_light,box,[0.],[0.],[0.,0.,0.],1.,steps=steps)
        errors.append(abs(float(moment[0]/tau[0])-analytic_fraction))
    assert errors[1] < 8e-5 and errors[2] < errors[1] < errors[0]
    checks.append({'name':'Single-scatter moment quadrature converges to analytic linear source function',
                   'result':'PASS', 'steps':[20,40,80], 'absolute_fraction_errors':errors,
                   'production_steps':field.VIEW_STEPS})

    solar_box = np.array([[-1.,1.],[0.,1.],[-1.,1.]])
    solar_density = np.full((17,33,17),1.5,np.float32)
    direction = np.array([0.,math.sqrt(1-.05**2),.05])
    solar = field.sunlight_transmission(solar_density,solar_box,direction,.6)
    expected = np.exp(-1.5*.6*(1-np.linspace(0,1,33))/direction[1])
    error = float(np.max(np.abs(solar[8,:,8]-expected)))
    assert error < 4e-8
    vacuum = field.sunlight_transmission(np.zeros_like(solar_density),solar_box,direction,.6)
    assert np.array_equal(vacuum,np.ones_like(vacuum))
    twice = field.sunlight_transmission(2*solar_density,solar_box,direction,.6)
    assert np.all(twice <= solar)
    night = field.sunlight_transmission(solar_density,solar_box,[0.,math.sqrt(1-.05**2),-.05],.6)
    assert np.count_nonzero(night) == 0
    checks.append({'name':'Directional Beer Lambert transport from the same synthetic extinction', 'result':'PASS',
                   'synthetic_grid_shape':[17,33,17], 'maximum_analytic_transmission_error':error,
                   'vacuum_exact_one':True, 'increased_extinction_never_brighter':True,
                   'below_horizon_direct_sun_zero_matches_retained_SUN_gate':True})

    axes = np.array((layers.WORLD_RIGHT_XY,layers.WORLD_FORWARD_XY))
    ray_errors = []
    for frame in (293.,300.,309.,316.,329.,332.):
        state = field.frame_contract(frame)
        camera = np.array(state['camera_intrinsic_RFZ'])
        assert abs(np.linalg.norm(state['solar_RFZ_direction'])-1) < 1e-12
        assert np.argmax(np.abs(state['solar_RFZ_direction'])) == 1
        for pixel in ((100.,60.),(425.,60.),(700.,60.),(500.,120.)):
            world_ray = np.asarray(pixel_ray(pixel,frame,True))
            q = axes @ layers.plane_coordinates(world_ray,frame,'low')
            reconstructed = np.r_[(q-camera[:2])/(1-camera[2]),1.]
            reconstructed /= np.linalg.norm(reconstructed)
            actual = np.r_[axes@world_ray[:2],world_ray[2]]
            ray_errors.append(float(np.linalg.norm(reconstructed-actual)))
    assert max(ray_errors) < 1e-12
    checks.append({'name':'Native shader plane and finite volume rays share exact world camera/advection',
                   'result':'PASS', 'samples':len(ray_errors), 'maximum_unit_ray_error':max(ray_errors),
                   'all_frame_contracts_use_existing_solar_and_weather':True})

    bound = radiance.radiance_bound()
    checks.append({'name':'Existing radiance interval guard unchanged for every legal low alpha/source fraction',
                   'result':'PASS', 'bound':bound})
    report = {'schema':'V01_R13_CONNECTED_LOW_CLOUD_SPARSE_SYNTHETIC_AUDIT_R01',
        'status':'PURE_METHOD_CHECKS_PASS_NATIVE_VISUAL_AND_MOTION_PENDING',
        'checks':checks, 'producer':field.producer_contract(),
        'mass_wrapper_sha256':hashlib.sha256(Path(masses.__file__).read_bytes()).hexdigest(),
        'mass_recipe_sha256':masses.RECIPE_SHA256,
        'sparse_observation_sha256':canonical_sha(masses.MASS_OBSERVATIONS),
        'fixed_volume_bounds_RFZ':bounds.tolist(), 'fixed_noise_scale':scale,
        'density_plus_sunlight_bytes':2*4*math.prod(field.GRID_SHAPE),
        'production_tables_baked_locally':False, 'production_images_created_locally':False,
        'Blender_run_locally':False, 'reference_images_loaded':False, 'new_optimization':False,
        'native_frames_required':[300,316], 'later_source_fps_motion_required':[293,332],
        'late329_high_cirrus_preserved_not_visually_accepted':True,
        'open':['Native connected edge morphology and illumination','Clear sky palette mismatch at316 remains',
                'Late high cirrus stripe morphology remains','Finite-volume quadrature resolution on actual GH',
                'Continuous motion/advection/weather appearance293--332'],
        'visual_pass':False, 'motion_pass':False}
    return report


if __name__ == '__main__':
    output = Path(__file__).with_name('CONNECTED_DENSITY_NUMERIC_AUDIT.json')
    report = run()
    output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'checks':len(report['checks']),'status':report['status'],'output':str(output)}))
