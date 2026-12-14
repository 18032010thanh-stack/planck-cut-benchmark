"""Sparse geometry/transport-contract audit; no production table or image bake."""
from pathlib import Path
import hashlib
import json
import math
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.video01 import coastal_contour_density_r14 as field
from car_references.video01 import coastal_connected_density_r13 as transport
from car_references.video01 import coastal_cloud_masses_r13 as masses
from car_references.video01 import layered_cloud_refinement as layers
from car_references.video01 import coastal_radiance_refinement as radiance
from car_references.video01.beach_camera_refinement import pixel_ray, project_native


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def area(loop):
    other = np.roll(loop, -1, axis=0)
    return abs(float(np.sum(loop[:, 0]*other[:, 1]-loop[:, 1]*other[:, 0])))/2.


def convex_hull(points):
    # Small scalar geometry check; no external geometry/raster dependency.
    points = sorted(set(map(tuple, points)))
    def cross(o, a, b):
        return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lower, upper = [], []
    for point in points:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= 0:
            lower.pop()
        lower.append(point)
    for point in reversed(points):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= 0:
            upper.pop()
        upper.append(point)
    return np.array(lower[:-1]+upper[:-1])


def segment_intersections(first, second, same=False):
    output = []
    def cross(a, b):
        return a[0]*b[1]-a[1]*b[0]
    n, m = len(first), len(second)
    for i in range(n):
        a, u = first[i], first[(i+1) % n]-first[i]
        for j in range(m):
            if same and (j <= i or j == (i+1) % n or i == (j+1) % n):
                continue
            b, v = second[j], second[(j+1) % m]-second[j]
            denominator = cross(u, v)
            if abs(denominator) < 1e-15:
                continue
            t, q = cross(b-a, v)/denominator, cross(b-a, u)/denominator
            if 1e-10 < t < 1.-1e-10 and 1e-10 < q < 1.-1e-10:
                output.append((i, j))
    return output


def sparse_ray_depth(frame, pixel):
    """A few analytic density witnesses, not a production volume or image."""
    axes = np.array((layers.WORLD_RIGHT_XY, layers.WORLD_FORWARD_XY))
    point = axes@layers.plane_coordinates(pixel_ray(pixel, frame, True), frame, 'low')
    camera = np.array(field.frame_contract(frame)['camera_intrinsic_RFZ'])
    bounds = field.geometry()[1]
    z = np.linspace(bounds[2, 0], bounds[2, 1], 65)
    slope = (point-camera[:2])/(1-camera[2])
    rf = camera[:2]+(z-camera[2])[:, None]*slope
    rho = field.density_points(rf[:, 0], rf[:, 1], z, frame=frame)
    # Trapezoidal quadrature with NumPy-version-neutral scalar operations.
    tau = float(np.sum((rho[:-1]+rho[1:])*.5)*float(z[1]-z[0])*math.sqrt(1+float(slope@slope)))
    return point, tau, float(field.formation_fraction(*point, frame))


def run():
    data = field.load_data()
    geometry, bounds = field.geometry()
    checks = []
    axes = np.array((layers.WORLD_RIGHT_XY, layers.WORLD_FORWARD_XY))

    # The stored world geometry is fixed; its camera projection is a proof
    # of the one-time backprojection, not an independently measured fit.
    errors, shapes = [], []
    for source, cloud in zip(data['clouds'], geometry):
        frame = source['anchor_frame']
        offset = np.array(layers.cloud_state(frame)['low']['offset_XY_over_H'])
        for xy_loop, rf_loop in zip([source['outer_xy'], *source['holes_xy']],
                                   [source['outer_RF'], *source['holes_RF']]):
            for pixel, rf in zip(xy_loop, rf_loop):
                world = np.r_[(axes.T@rf+offset)*layers.LOW_HEIGHT_M, layers.LOW_HEIGHT_M]
                errors.append(float(np.linalg.norm(np.array(project_native(world, frame)[:2])-pixel)))
        loops = (cloud['outer'], *cloud['holes'])
        assert all(not segment_intersections(loop, loop, same=True) for loop in loops)
        intersections = [segment_intersections(cloud['outer'], hole) for hole in cloud['holes']]
        ratios = area(cloud['outer'])/area(convex_hull(cloud['outer']))
        shapes.append({'id': cloud['id'], 'source_anchor': frame,
                       'sparse_outer_controls': len(source['outer_xy']),
                       'sparse_void_controls': list(map(len, source['holes_xy'])),
                       'outer_area_over_convex_hull': ratios,
                       'void_outer_intersections': list(map(len, intersections)),
                       'all_loops_without_self_intersection': True,
                       'intersecting_void_is_declared_open_bay': bool(source.get('void_topology')),
                       'max_half_thickness_m_inferred': layers.LOW_HEIGHT_M*cloud['max_half_height']})
    assert max(errors) < 1e-9
    assert shapes[0]['outer_area_over_convex_hull'] < .80 and shapes[1]['outer_area_over_convex_hull'] < .90
    assert shapes[1]['void_outer_intersections'] == [2]
    checks.append({'name': 'Sparse nonconvex fixed world geometry and explicit open bay', 'status': 'PASS',
                   'controls': data['source_control_count'], 'maximum_anchor_reprojection_error_px': max(errors),
                   'anchor_reprojection_is_not_holdout_accuracy': True, 'shapes': shapes})

    square = np.array(((0., 0.), (2., 0.), (2., 2.), (0., 2.)))
    distances = field.signed_loop_distance([1., 3., 0., .25], [1., 1., 1., .25], square)
    assert np.array_equal(distances, [1., -1., 0., .25])
    hole = np.array(((.5, .5), (1.5, .5), (1.5, 1.5), (.5, 1.5)))
    empty = field.footprint_distance([1., .25, 3.], [1., 1., 1.], {'outer': square, 'holes': (hole,)})
    assert np.allclose(empty, [-.5, .25, -1.], atol=0., rtol=0.)
    checks.append({'name': 'Analytic signed distance, solid support and subtractive clear void', 'status': 'PASS'})

    witnesses = [(300, (200., 150.), 'early_clear_bank', False),
                 (300, (250., 220.), 'early_clear_bank', False),
                 (300, (50., 350.), 'early_low_left_cloud', True),
                 (300, (425., 60.), 'early_white_fork', True),
                 (300, (562., 60.), 'early_brown_cloud_is_not_cut_out', True),
                 (309, (215., 70.), 'middle_left_cloud_holdout', True),
                 (309, (460., 230.), 'middle_cloud_holdout', True),
                 (316, (450., 258.), 'late_long_left_branch', True),
                 (316, (650., 130.), 'late_brown_cloud_is_not_cut_out', True),
                 (316, (700., 130.), 'late_large_clear_channel', False),
                 (316, (750., 110.), 'late_large_clear_channel', False),
                 (316, (865., 215.), 'late_right_shaded_branch', True),
                 (316, (250., 150.), 'late_open_left_sky', False)]
    rays = []
    for frame, pixel, label, occupied in witnesses:
        point, tau, formation = sparse_ray_depth(frame, pixel)
        assert (tau > .01) if occupied else (tau < .005), (frame, pixel, tau)
        rays.append({'frame': frame, 'source_pixel': pixel, 'semantic_witness': label,
                     'intrinsic_RF': point.tolist(), 'geometric_density_ray_depth_65_sparse_steps': tau,
                     'formation_fraction_at_midplane': formation,
                     'observed_cloud_support': occupied, 'illumination_and_color_not_tested': True})
    checks.append({'name': 'Sparse same-world rays preserve long branches and real clear gaps', 'status': 'PASS',
                   'not_a_local_render_or_native_grid': True, 'witnesses': rays})

    # Each world material point follows a continuous humidity front. Geometry,
    # camera and the global drying law remain independent and unchanged.
    points = np.array([r['intrinsic_RF'] for r in rays])
    frames = np.linspace(293., 332., 157)
    values = np.array([field.formation_fraction(points[:, 0], points[:, 1], f) for f in frames])
    assert np.isfinite(values).all() and values.min() >= 0 and values.max() <= 1
    assert np.diff(values, axis=0).min() >= -1e-12
    recipe = data['formation_front']
    derivative_bound = 1.875*recipe['advance_F_over_H_per_output_frame']/recipe['transition_width_F_over_H']
    assert np.diff(values, axis=0).max()/(frames[1]-frames[0]) <= derivative_bound+1e-12
    moisture = []
    for frame in (293., 300., 309., 316., 329., 332.):
        new, old = field.frame_contract(frame), transport.frame_contract(frame)
        assert {k: v for k, v in new.items() if k != 'formation_front'} == old
        assert new['weather_remaining_depth'] == masses.weather_state(frame)['remaining_low_optical_depth_fraction']
        moisture.append([frame, new['weather_remaining_depth']])
    checks.append({'name': 'Continuous monotone world formation; exact retained dry weather/camera/solar/advection',
                   'status': 'PASS', 'material_points': len(points), 'weather_samples': len(frames),
                   'global_fraction_derivative_bound_per_output_frame': derivative_bound,
                   'global_dry_weather_fractions': moisture, 'weather_real_elapsed_seconds_unmeasured': True})

    density_upper = 40.*max(field.LICENSE_GAIN_RANGE)
    depth_upper = density_upper*float(np.linalg.norm(bounds[:, 1]-bounds[:, 0]))
    rational_upper = depth_upper/(1.+depth_upper)
    assert rational_upper < 254.5/255.
    assert 2*4*math.prod(field.GRID_SHAPE) <= field.MAX_PERSISTENT_ARRAY_BYTES
    assert field.integrate_optical is transport.integrate_optical
    assert field.sunlight_transmission is transport.sunlight_transmission
    checks.append({'name': 'Same unchanged light/view integrators and analytic native resource/radiance bounds',
                   'status': 'PASS', 'fixed_volume_bounds_RFZ': bounds.tolist(),
                   'density_upper': density_upper, 'raw_material_depth_global_bound': depth_upper,
                   'rational_R8_global_bound': rational_upper,
                   'maximum_R8_after_rounding': int(np.rint(255*rational_upper)),
                   'persistent_density_plus_sunlight_bytes': 2*4*math.prod(field.GRID_SHAPE),
                   'transient_2D_footprint_distance_bytes': len(geometry)*field.GRID_SHAPE[0]*field.GRID_SHAPE[1]*8,
                   'retained_native_field_budget_seconds': field.MAX_FIELD_SECONDS,
                   'radiance_bound': radiance.radiance_bound(),
                   'unchanged_transport_module_sha256': sha(transport.__file__)})

    return {'schema': 'SPARSE_NONCONVEX_CLOUD_NUMERIC_QA_R14_R01',
            'status': 'SPARSE_METHOD_CHECKS_PASS_NATIVE_VISUAL_AND_MOTION_PENDING',
            'producer': field.producer_contract(), 'checks': checks,
            'no_Blender_locally': True, 'no_production_density_grid_or_image_locally': True,
            'no_reference_image_pixels_in_audit_or_production': True,
            'native_canaries': [300, 309, 316], 'source_fps_motion_after_improvement': [293, 332],
            'open': ['Native macro silhouette, finite thickness and low-grid sampling',
                     'Native sunlight moment/contrast with new volume shape',
                     'Unmeasured continuation beyond image and behind title',
                     'Source309 internal cloud gaps are not all represented by sparse boundary',
                     'Weather formation clock is inferred, not measured meteorology',
                     'Clear-sky palette mismatch316 and high-cirrus stripe morphology remain'],
            'visual_pass': False, 'motion_pass': False}


if __name__ == '__main__':
    out = Path(__file__).with_name('CONTOUR_DENSITY_NUMERIC_AUDIT.json')
    result = run()
    out.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({'status': result['status'], 'checks': len(result['checks']), 'output': str(out)}))
