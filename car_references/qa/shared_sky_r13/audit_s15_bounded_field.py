"""Numeric energy/support audit for the isolated S15 field, never Blender.

Reads two licensed HDRs and actual historical native rays as diagnostics.
No original video pixels, image generation or production hook is used.
"""
from pathlib import Path
import argparse
import copy
import importlib.util
import json
import math
import sys

import numpy as np


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--kloof-hdr', type=Path, required=True)
    args = parser.parse_args()
    repo = args.workspace/'planck-cut-benchmark'
    sys.path.insert(0, str(repo))
    from car_references.video01 import campus_observed_field_r13 as C
    from car_references.qa.clean_reflection_r12 import angular_environment_audit as A
    data = C.load_frozen_data()
    app = data['appearance_profile_without_frame']
    source = args.workspace/'evidence/r12q290_selective/receipts/paint_components/F000290/production_scene_fingerprint_payload.json'
    assert A.sha(source) == '31723d4d6308b6caedeb1fbb04e62a2a276eca7ba4c769dce6aaec404522d896'
    physics = A.load(source)
    reduced = copy.deepcopy(physics)
    for node in reduced['world']['graph']['nodes']:
        if node['name'] == 'Day physical Nishita without duplicate solar disc':
            node['properties']['dust_density'] = 1.
    primary = repo/'car_references/qa/clean_reflection_r12/upstream/sky_nishita.cpp'
    assert A.sha(primary) == A.NISHITA_SHA
    coefficients = A.parse_spectral_constants(primary)
    xyz = np.array(A.load(repo/'car_references/qa/clean_reflection_r12/ANGULAR_ENVIRONMENT_NUMERIC.json')['xyz_matrix'])
    reader_path = repo/'car_references/qa/probes/audit_lookout_sky_numeric.py'
    spec = importlib.util.spec_from_file_location('existing_licensed_HDR_reader', reader_path)
    reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(reader)
    cloud_path = args.workspace/'research/clean_reflection_r13/cloud_layers_2k.hdr'
    assert A.sha(cloud_path) == A.CLOUD_SHA and A.sha(args.kloof_hdr) == A.KLOOF_SHA
    cloud = reader.read_hdr(cloud_path)
    kloof = reader.read_hdr(args.kloof_hdr)

    def smoothstep(x):
        t = np.clip(x, 0., 1.)
        return t*t*(3.-2.*t)

    def signed_dot(directions, dtype=np.float64):
        d = np.asarray(directions, dtype=dtype)
        d = d/np.sqrt(np.sum(d*d, axis=1))[:, None]
        value = np.full(len(d), -1., dtype=dtype)
        for frustum in data['frusta']:
            planes = np.asarray(frustum['planes'], dtype=dtype)
            dot = np.sum(d[:, None, :]*planes[None, :, :], axis=2)
            value = np.maximum(value, dot.min(1))
        return value, d

    def weight(directions, dtype=np.float64):
        value, d = signed_dot(directions, dtype)
        angle = np.arcsin(np.clip(value-dtype(C.INSET_DOT), dtype(-1.), dtype(1.)))
        return smoothstep(angle/dtype(math.radians(C.FEATHER_DEGREES)))*smoothstep(d[:, 2]/dtype(.1))

    sun = np.array(app['source_direction'])
    def fields(directions):
        old = A.old_physical_field(290, directions, physics, coefficients, xyz, kloof)
        low_dust = A.old_physical_field(290, directions, reduced, coefficients, xyz, kloof)
        base, coverage = A.camera_cloud_field(290, directions, physics, cloud)
        horizon = smoothstep(directions[:, 2]/.1)
        prior = old*(1.-horizon[:, None])+low_dust*((.5+coverage)*1.296915172681241*horizon)[:, None]
        cosine = np.maximum(directions@sun, 0.)
        halo = cosine[:, None]**app['solar_halo_power']*np.array(app['solar_halo_color'])
        core = cosine[:, None]**app['solar_core_power']*np.array(app['solar_core_color'])
        observed = base+halo+core
        w = weight(directions)
        result = prior*(1.-w[:, None])+observed*w[:, None]
        return prior, observed, result, halo, core, w

    # The floating-point support must never leak outside the fixed union.
    grid, solid = A.hemisphere(192, 768)
    signed, _ = signed_dot(grid)
    w64, w32 = weight(grid), weight(grid, np.float32)
    outside = signed < 0.
    assert np.all(w64[outside] == 0.) and np.all(w32[outside] == 0.)
    rng = np.random.default_rng(1315)
    random = A.unit(rng.normal(size=(12000, 3)))
    scalar = np.array([C.support_weight(row, data) for row in random])
    assert np.max(np.abs(scalar-weight(random))) < 1e-12
    assert np.all(weight(random[random[:, 2] <= 0.]) == 0.)
    # Guard the true outer boundary, rather than relying only on a coarse grid.
    boundary, inward = [], []
    for frustum in data['frusta']:
        _, fw, _, _ = map(np.array, C.camera_basis(frustum['frame']))
        planes = np.array(frustum['planes'])
        for plane in planes:
            center = A.unit(fw-(fw@plane)*plane)
            tangent = A.unit(np.cross(plane, center))
            angles = np.linspace(-.9, .9, 601)
            edge = center[None, :]*np.cos(angles[:, None])+tangent[None, :]*np.sin(angles[:, None])
            own = (edge@planes.T).min(1)
            union, _ = signed_dot(edge)
            selected = (own >= -1e-12)&(union <= 1e-12)
            boundary.extend(edge[selected]); inward.extend(np.tile(plane, (int(selected.sum()), 1)))
    boundary, inward = np.array(boundary), np.array(inward)
    assert len(boundary) > 0
    continuity = []
    for epsilon in (1e-3, 1e-4, 1e-5, 1e-6):
        outer = A.unit(boundary-epsilon*inward)
        inner = A.unit(boundary+epsilon*inward)
        out64, out32, inside = weight(outer), weight(outer, np.float32), weight(inner)
        assert np.all(out64 == 0.) and np.all(out32 == 0.)
        continuity.append({'offset_norm': epsilon, 'outer_weight_max64': float(out64.max()),
                           'outer_weight_max32': float(out32.max()), 'inner_weight_max': float(inside.max())})

    native_root = next(o for o in physics['objects'] if o['name'] == 'V01_R12_BODY_NORMAL_REFERENCE_ONLY')
    basis = np.asarray(native_root['matrix'])[:3, :3]
    normals = {'up': [0., 0., 1.], 'east': [1., 0., 0.], 'west': [-1., 0., 0.],
               'north': [0., 1., 0.], 'south': [0., -1., 0.],
               'car_front': -basis[:, 1], 'car_rear': basis[:, 1],
               'car_driver': basis[:, 0], 'car_passenger': -basis[:, 0]}
    def irradiance(field, directions, omega):
        result = {}
        for name, normal in normals.items():
            rgb = np.sum(field*np.maximum(directions@A.unit(normal), 0.)[:, None], axis=0)*omega
            result[name] = {'RGB': rgb.tolist(), 'Y': float(rgb@A.LUMA)}
        return result

    energy = []
    for nz, na in ((48, 192), (96, 384)):
        directions, omega = A.hemisphere(nz, na)
        prior, observed, candidate, halo, core, w = fields(directions)
        untouched = w == 0.
        assert np.array_equal(prior[untouched], candidate[untouched])
        assert np.isfinite(candidate).all() and np.all(candidate >= 0.)
        assert np.all(candidate >= np.minimum(prior, observed)-1e-12)
        assert np.all(candidate <= np.maximum(prior, observed)+1e-12)
        values = {k: irradiance(v, directions, omega) for k, v in
                  [('prior_current_physical', prior), ('bounded_candidate', candidate),
                   ('same_support_without_circumsolar_diagnostic', candidate-(halo+core)*w[:, None]),
                   ('retained_halo_contribution', halo*w[:, None]), ('retained_core_contribution', core*w[:, None])]}
        row = {'grid': [nz, na], 'irradiance': values,
               'Y_fraction_change_vs_prior': {k: values['bounded_candidate'][k]['Y']/values['prior_current_physical'][k]['Y']-1. for k in normals},
               'retained_circumsolar_fraction_of_candidate_Y': {k: (values['retained_halo_contribution'][k]['Y']+values['retained_core_contribution'][k]['Y'])/values['bounded_candidate'][k]['Y'] for k in normals},
               'sampled_candidate_max_RGB': candidate.max(0).tolist(),
               'sampled_prior_max_RGB': prior.max(0).tolist(),
               'outside_support_max_RGB_delta': float(np.abs(prior[untouched]-candidate[untouched]).max())}
        energy.append(row)
        print('Energy grid complete', nz, na, flush=True)
    support_path = repo/'car_references/qa/shared_sky_r13/S15_CURRENT_CAMERA_OBSERVED_SUPPORT.json'
    support = A.load(support_path)
    cache = args.workspace/'research/clean_reflection_r13/private_Q290_broad_reflected_directions.npz'
    assert A.sha(cache) == support['private_ray_cache_sha256']
    rays = np.load(cache)['rays']
    assert len(rays) == 2110
    prior, observed, candidate, halo, core, w = fields(rays)
    inside, _ = signed_dot(rays)
    assert int((inside >= 0.).sum()) == 2102
    witnesses = {'count': len(rays), 'inside': int((inside >= 0.).sum()),
                 'weight_one': int((w == 1.).sum()), 'weight_zero': int((w == 0.).sum()),
                 'weight': A.stats(w), 'prior_Y': A.stats(prior@A.LUMA),
                 'candidate_Y': A.stats(candidate@A.LUMA),
                 'candidate_over_prior_Y': A.stats((candidate@A.LUMA)/(prior@A.LUMA)),
                 'retained_circumsolar_Y': A.stats((halo+core)@A.LUMA),
                 'not_current_D_energy_or_pixel_prediction': True}
    sun_prior, sun_observed, sun_candidate, halo, core, sun_w = fields(sun[None, :])
    result = {
        'schema': 'V01_R13_S15_BOUNDED_CURRENT_PALETTE_NUMERIC_AUDIT_R01',
        'status': 'PURE_NUMERIC_PASS_CANDIDATE_NOT_HOOKED_PENDING_K_AND_NATIVE_S15',
        'helper_sha256': A.sha(C.__file__), 'data_sha256': A.sha(C.DATA_PATH), 'audit_sha256': A.sha(__file__),
        'source_Q_physics_sha256': A.sha(source), 'support_audit_sha256': A.sha(support_path),
        'licensed_HDR_SHA256': {'cloud_layers': A.sha(cloud_path), 'kloofendal': A.sha(args.kloof_hdr)},
        'primary_Nishita_SHA256': A.sha(primary), 'angular_evaluator_SHA256': A.sha(A.__file__),
        'support': {'frames': C.SUPPORT_FRAMES, 'vertical_shift': -.1909,
                    'inward_feather_degrees': C.FEATHER_DEGREES, 'inset_dot': C.INSET_DOT,
                    'upper_union_solid_angle_sr': float(np.count_nonzero(signed >= 0.)*solid),
                    'grid': [192, 768], 'outside_union_positive_float32_weights': 0,
                    'float64_float32_max_weight_delta': float(np.max(np.abs(w64-w32))),
                    'scalar_vector_max_weight_delta': float(np.max(np.abs(scalar-weight(random)))),
                    'boundary_witnesses': len(boundary), 'boundary_continuity': continuity,
                    'zero_correction_on_lower_hemisphere': True},
        'palette': {'reanchored': False, 'values_preserved': True,
                    'independent_source_XY_anchors': False, 'radiometry': 'Approximate current campus hypothesis'},
        'observed_field_global_componentwise_RGB_upper_bound': (np.maximum(np.max(np.array([r[1] for r in app['clear_sky_palette']]), axis=0), app['cloud_color'])+np.array(app['solar_halo_color'])+np.array(app['solar_core_color'])).tolist(),
        'observed_bound_scope': 'Exact componentwise bound on retained nonnegative camera palette plus analytic halo/core. Whole candidate is a convex mixture with current physical prior; finite-grid prior maximum is not claimed as a global analytic bound.',
        'energy': energy,
        'fine_coarse_candidate_relative_Y': {k: energy[0]['irradiance']['bounded_candidate'][k]['Y']/energy[1]['irradiance']['bounded_candidate'][k]['Y']-1. for k in normals},
        'historical_broad_native_directions': witnesses,
        'entire_hood_support_from_native_Q': support['entire_hood_support']['all_integer'],
        'solar_direction_diagnostic': {'direction': sun.tolist(), 'support_weight': float(sun_w[0]),
                                      'prior_world_RGB': sun_prior[0].tolist(), 'candidate_world_RGB': sun_candidate[0].tolist(),
                                      'existing_camera_RGB': sun_observed[0].tolist(),
                                      'SUN_lamp_energy_color_direction_and_angle_changed': False,
                                      'compositor_glare_changed': False},
        'production_hook_changed': False, 'Blender_executed': False, 'render_calls': 0,
        'visual_pass': False, 'motion_pass': False,
        'limits': ['Actual historical Q rays are geometric diagnostics; current D exact energy fractions are not available.',
                   'Native runtime graph, float32 nodes, packing/reopening, sky-edge seams and same-frame appearance still require GitHub canaries.',
                   'Camera-frustum support is not a source sky segmentation or a recovered HDR.',
                   'Unoccluded upper-hemisphere irradiance excludes lower sky, finite geometry, visibility and interreflection; it is not predicted road/facade RGB.',
                   'SUN-aligned analytic halo/core replace prior circumsolar world radiance inside support. Their added physical contribution is separately reported, not hidden in a gain.',
                   'Approximate authored sky colours remain uncalibrated source radiometry; no new colour fit is performed.']}
    target = repo/'car_references/qa/shared_sky_r13/S15_BOUNDED_FIELD_NUMERIC_AUDIT.json'
    target.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps({'path': str(target), 'sha256': A.sha(target), 'energy_fine': energy[1]['Y_fraction_change_vs_prior'],
                      'circumsolar_share': energy[1]['retained_circumsolar_fraction_of_candidate_Y'],
                      'broad': witnesses, 'solar': result['solar_direction_diagnostic']}, indent=2))


if __name__ == '__main__':
    main()
