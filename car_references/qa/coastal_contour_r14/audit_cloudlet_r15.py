"""Small analytic cloudlet/transport witnesses; no native table or image bake."""
from pathlib import Path
import hashlib
import json
import math
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.video01 import coastal_cloudlet_density_r15 as candidate
from car_references.video01 import coastal_contour_density_r14 as previous
from car_references.video01 import coastal_connected_density_r13 as transport
from car_references.video01 import layered_cloud_refinement as layers
from car_references.video01 import coastal_cloud_masses_r13 as masses
from car_references.video01.beach_camera_refinement import pixel_ray


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run():
    checks = []
    rng = np.random.default_rng(151603)
    bounds = candidate.geometry()[1]
    # Unordered sparse material points, deliberately not a volume grid/image.
    points = rng.uniform(bounds[:, 0], bounds[:, 1], size=(4096, 3))
    porosity = candidate.cloudlet_fraction(*points.T)
    repeat = candidate.cloudlet_fraction(*points.T)
    assert np.array_equal(porosity, repeat)
    assert np.isfinite(porosity).all() and 0. <= porosity.min() <= porosity.max() <= 1.
    assert np.count_nonzero(porosity == 0.) > 40
    assert np.count_nonzero(porosity == 1.) > 40
    shifted = candidate.cloudlet_fraction(*(points+np.array([1.e-7, -1.e-7, 1.e-7])).T)
    assert np.abs(porosity-shifted).max() < .001
    checks.append({'name': 'Fixed finite world porosity, real gaps and continuous neighbours',
                   'status': 'PASS', 'sparse_points': len(points),
                   'empty_points': int(np.count_nonzero(porosity == 0.)),
                   'full_points': int(np.count_nonzero(porosity == 1.)),
                   'small_world_perturbation_max_change': float(np.abs(porosity-shifted).max()),
                   'frame_specific_seed_or_source_pixels': False})

    rows = []
    for frame in (293., 300., 309., 316., 324., 329., 332.):
        new = candidate.density_points(*points.T, frame=frame)
        old = previous.density_points(*points.T, frame=frame)
        assert np.isfinite(new).all() and new.min() >= 0. and new.max() <= 40.
        # Same maximum material and a thinner subset of the old volume. This
        # bounded candidate cannot invent material outside retained contours.
        assert np.all(new <= old+1.e-12)
        assert np.array_equal(new[old == 0.], np.zeros(np.count_nonzero(old == 0.)))
        assert candidate.frame_contract(frame) == previous.frame_contract(frame)
        rows.append({'frame': frame, 'nonzero_sparse_points': int(np.count_nonzero(new)),
                     'previous_nonzero_sparse_points': int(np.count_nonzero(old)),
                     'maximum_extinction_before_licensed_detail': float(new.max()),
                     'weather_remaining': masses.weather_state(frame)['remaining_low_optical_depth_fraction']})
    assert candidate.sunlight_transmission is transport.sunlight_transmission
    assert candidate.integrate_optical is transport.integrate_optical
    checks.append({'name': 'Retained macro support, bounded density and exact scene/weather clocks',
                   'status': 'PASS', 'rows': rows,
                   'same_camera_direct_integrator_functions': True})

    # Independent solution of the conservative two-stream boundary problem.
    # Down-up flux is constant; its boundary values are exactly 1 and b.
    b = candidate.DIFFUSE_LOWER_BOUNDARY
    conservation_errors = []
    for total in (0., .01, .2, 1., 4., 20.):
        above = np.linspace(0., total, 17)
        below = total-above
        flux = 2.*(1.-b)/(2.+total)
        down = 1.-.5*flux*above
        up = down-flux
        assert abs(down[0]-1.) < 1.e-12 and abs(up[-1]-b) < 1.e-12
        assert min(down.min(), up.min()) >= 0.
        conservation_errors.append(float(np.abs(down-up-flux).max()))
        expected = np.clip((down+up)/(1.+b), 0., 1.)
        got = candidate.diffuse_column_source(above, below)
        assert np.allclose(got, expected, rtol=0., atol=1.e-12)
        assert 0. <= got.min() <= got.max() <= 1.
    assert candidate.diffuse_column_source(0., 0.) == 1.
    for invalid in (-1., math.nan, math.inf):
        try:
            candidate.diffuse_column_source(invalid, 0.)
        except RuntimeError:
            pass
        else:
            raise AssertionError('Invalid diffuse depth accepted')
    checks.append({'name': 'Conservative two-stream boundary solution, bounded normalized source',
                   'status': 'PASS', 'maximum_flux_conservation_error': max(conservation_errors),
                   'full_multiple_scattering_accuracy_claimed': False})

    # Camera-independent primary wavelength has a directly interpretable
    # screen scale. This is an audit, not a fit to reference cloud masks.
    axes = np.array((layers.WORLD_RIGHT_XY, layers.WORLD_FORWARD_XY))
    q0 = axes@layers.plane_coordinates(pixel_ray((540., 150.), 309, True), 309, 'low')
    qx = axes@layers.plane_coordinates(pixel_ray((580., 150.), 309, True), 309, 'low')
    qy = axes@layers.plane_coordinates(pixel_ray((540., 190.), 309, True), 309, 'low')
    pixel_scales = [40.*candidate.CELL_WAVELENGTH_RFZ[0]/abs(qx[0]-q0[0]),
                    40.*candidate.CELL_WAVELENGTH_RFZ[1]/abs(qy[1]-q0[1])]
    spacing = (bounds[:, 1]-bounds[:, 0])/(np.array(candidate.GRID_SHAPE)-1)
    finest = np.array(candidate.CELL_WAVELENGTH_RFZ)/2**(len(candidate.CELL_OCTAVE_WEIGHTS)-1)
    assert (finest/spacing).min() > 3.
    bytes_stored = 2*4*math.prod(candidate.GRID_SHAPE)
    assert bytes_stored <= candidate.MAX_PERSISTENT_ARRAY_BYTES
    # Same global material/box bound, same channel interval; the existing
    # radiance bound covers all legal [0,1] source values without retuning.
    tau_bound = 54.*float(np.linalg.norm(bounds[:, 1]-bounds[:, 0]))
    assert tau_bound/(1.+tau_bound) < 254.5/255.
    checks.append({'name': 'Resolved finite detail, persistent memory and unchanged R8 bounds',
                   'status': 'PASS', 'primary_wavelength_approx_px1080_F309': pixel_scales,
                   'finest_wavelength_native_cells_RFZ': (finest/spacing).tolist(),
                   'persistent_density_plus_light_bytes': bytes_stored,
                   'raw_depth_conservative_upper': tau_bound,
                   'rational_R8_upper': tau_bound/(1.+tau_bound),
                   'source_channel_interval_unchanged': [0., 1.],
                   'existing_radiance_bound_remains_applicable': True})
    result = {'schema': 'V01_S16_CLOUDLET_R15_PURE_AUDIT',
              'status': 'PURE_CONTRACT_PASS_NATIVE_VISUAL_AND_MOTION_PENDING',
              'helper_sha256': sha(candidate.__file__),
              'retained_macro_helper_sha256': sha(previous.__file__),
              'retained_direct_transport_sha256': sha(transport.__file__),
              'retained_macro_data_sha256': candidate.DATA_SHA256,
              'checks': checks,
              'source_frames_visually_inspected': [300, 309, 316],
              'native_comparison_visually_inspected': 'V_F316 at frame316; smooth brown cap still fails',
              'native_candidate_rendered': False,
              'local_Blender_or_production_table_or_image_bake': False,
              'reference_pixels_enter_production': False,
              'visual_pass': False, 'motion_pass': False,
              'next_native_canaries': [300, 309, 316]}
    target = Path(__file__).with_name('CLOUDLET_R15_PURE_AUDIT.json')
    target.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    run()
