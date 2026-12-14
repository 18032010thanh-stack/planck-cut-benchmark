"""Pure numeric guard for the R13 finite S16 cloud-field candidate.

No Blender, images, source masks, or candidate raster is created by this audit.
The source contrast input contains only scalar observations.  Native image
packing, saved-scene reopen, visual comparison, and motion remain separate gates.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from car_references.video01 import coastal_cloud_masses_r13 as M
from car_references.video01 import layered_cloud_refinement as L
from car_references.video01 import coastal_radiance_refinement as R
from car_references.video01.beach_camera_refinement import camera_basis, pixel_ray

HIGH_CONTRACT_SHA256 = '0f43f5e963db0a4ecb7e9fa1f1c728bdaa80156b1ef9394f71fd49e0fb4b4204'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def high_contract():
    names = ['HIGH_IMAGE_NAME', 'HIGH_IMAGE_SIZE', 'HIGH_U_BOUNDS', 'HIGH_V_BOUNDS',
             'HIGH_TAU_ENCODING_MAX', 'HIGH_AXIS_SLOPE_RF', 'HIGH_DENSITY_DETAIL_FREQUENCY',
             'HIGH_HEIGHT_M', 'HIGH_REFERENCE_FRAME', 'HIGH_DISPLACEMENT_OVER_HEIGHT_PER_FRAME',
             'HIGH_SOURCE_RATIO_RANGE', 'WORLD_FORWARD_XY', 'WORLD_RIGHT_XY', 'FILAMENTS']
    functions = ['world_to_filament_uv', '_filament_components', 'optical_depth_uv',
                 'high_optical_state', 'build_high_image']
    tree = ast.parse(Path(L.__file__).read_text())
    return {
        'constants': {name: getattr(L, name) for name in names},
        'functions': {name: ast.dump(next(node for node in tree.body
                       if isinstance(node, ast.FunctionDef) and node.name == name),
                       include_attributes=False) for name in functions},
        'sample_high_states': {str(f): L.cloud_state(f)['high'] for f in (293., 309., 332.)},
    }


def grid_rays(frame, x, y):
    basis = camera_basis(frame)
    xx, yy = np.meshgrid(x, y)
    rays = (np.asarray(basis['forward'])
            + ((xx - 540.) / basis['focal_pixels'])[..., None] * np.asarray(basis['right'])
            + ((960. - yy) / basis['focal_pixels'])[..., None] * np.asarray(basis['up']))
    return rays / np.linalg.norm(rays, axis=-1)[..., None]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=REPO / 'car_references/qa/V01_R13_S16_FINITE_MASSES_NUMERIC.json')
    args = parser.parse_args()
    assert 'bpy' not in sys.modules
    high_sha = digest(high_contract())
    assert high_sha == HIGH_CONTRACT_SHA256, 'Preserved high cirrus contract changed'
    assert L.LOW_OPACITY_MAX == .9
    assert L.LOW_BANK_CENTER_RF == (.35, 2.20)
    assert L.LOW_BANK_HALF_WIDTH_RF == (.90, 1.25)
    assert L.LOW_TEXTURE_ROTATION_Z == 0.

    # For 0<=body,cap<=1, body*exp(-3.5*cap)+cap is bounded by
    # max(endpoint values)=1+exp(-3.5); this follows from convexity in cap.
    # This is a global analytical upper bound, not the sampled field maximum.
    raw_upper = sum(row[-1] for row in M.MASS_OBSERVATIONS) * (1. + math.exp(-3.5))
    detailed_upper = raw_upper * max(M.DENSITY_DETAIL_RANGE)
    encoded_upper = detailed_upper / (1. + detailed_upper)
    encoded_u8_upper = int(np.rint(encoded_upper * 255.))
    assert encoded_u8_upper < 255, 'Rational R8 depth encoding can become singular'
    assert min(M.DENSITY_DETAIL_RANGE) > 0., 'Licensed detail must not erase macro support'

    rr, ff = np.meshgrid(np.linspace(-4., 4., 401), np.linspace(.1, 6., 301))
    depth, moment = M.raw_optical_state_rf(rr, ff)
    assert np.isfinite(depth).all() and np.isfinite(moment).all()
    assert depth.min() >= 0. and np.all(moment >= 0.) and np.all(moment <= depth + 1e-12)
    assert float(depth.max()) <= raw_upper + 1e-10
    channel_extrema = []
    for detail in (0., .5, 1.):
        for fraction_detail in (0., .5, 1.):
            encoded, fraction = M.optical_channels_rf(rr, ff, detail, fraction_detail)
            assert encoded.min() >= 0. and encoded.max() <= encoded_upper + 1e-12
            assert fraction.min() >= 0. and fraction.max() <= 1.
            channel_extrema.append({'licensed_density': detail, 'licensed_source': fraction_detail,
                'encoded_depth_min_max': [float(encoded.min()), float(encoded.max())],
                'source_fraction_min_max': [float(fraction.min()), float(fraction.max())]})

    # Follow the same fixed cloud material points in the world at distinct
    # frames. Camera dolly is included; only the weather clock changes depth.
    axes = np.array((L.WORLD_RIGHT_XY, L.WORLD_FORWARD_XY))
    transport_errors = []
    for recipe in M.world_recipes():
        q = axes.T @ np.asarray(recipe['sunlit']['center_RF'])
        for frame in (293., 300., 309., 316., 324., 329., 332.):
            state = L.cloud_state(frame)
            height = state['low']['height_m_inferred']
            point = np.r_[height * (q + state['low']['offset_XY_over_H']), height]
            direction = point - np.asarray(state['camera_origin_world'])
            direction /= np.linalg.norm(direction)
            recovered = L.plane_coordinates(direction, frame, 'low')
            transport_errors.append(float(np.max(np.abs(q - recovered))))
    assert max(transport_errors) < 2e-12
    weather = [M.weather_state(float(f)) for f in np.arange(293., 332.001, .25)]
    remaining = np.array([row['remaining_low_optical_depth_fraction'] for row in weather])
    assert np.isfinite(remaining).all() and remaining.min() > 0. and remaining.max() <= 1.
    assert np.all(np.diff(remaining) <= 1e-15)
    assert M.weather_state(M.DRY_FRONT_START_FRAME)['drying_rate_per_output_frame'] == 0.

    x, y = np.arange(24., 1061., 12.), np.arange(24., 701., 12.)
    rows = []
    every_frame_maximum = 0.
    minimum_ceiling_margin = 1.
    for frame in range(293, 333):
        direction = grid_rays(frame, x, y)
        alpha, fraction = M.optical_state(direction, frame)
        ceiling = L.LOW_OPACITY_MAX * L.low_bank_envelope(L.plane_coordinates(direction, frame, 'low'))
        assert np.isfinite(alpha).all() and alpha.min() >= 0.
        assert np.all(alpha <= ceiling + 1e-12)
        every_frame_maximum = max(every_frame_maximum, float(alpha.max()))
        minimum_ceiling_margin = min(minimum_ceiling_margin, float(np.min(ceiling - alpha)))
        if frame in (293, 300, 309, 316, 320, 324, 326, 329, 332):
            rows.append({'frame': frame,
                'remaining_low_depth': M.weather_state(frame)['remaining_low_optical_depth_fraction'],
                'sample_alpha_above_point2_fraction': float(np.mean(alpha > .2)),
                'sample_alpha_max': float(alpha.max()), 'sample_alpha_p90': float(np.quantile(alpha, .9))})

    witness_definitions = [(300, 425, 60), (300, 562, 60), (309, 566, 120),
        (309, 638, 120), (316, 700, 60), (316, 500, 120), (329, 1000, 100)]
    witnesses = []
    for frame, px, py in witness_definitions:
        alpha, fraction = M.optical_state(pixel_ray((px, py), frame, True), frame)
        witnesses.append({'frame': frame, 'pixel_1080x1920': [px, py],
                          'low_alpha': float(alpha), 'sunlit_fraction': float(fraction)})
    horizon_max = max(float(M.optical_state(grid_rays(f, np.arange(0., 1081., 20.),
                                np.array((850., 900., 950.))), f)[0].max())
                      for f in range(293, 333))
    assert horizon_max < 1e-12, 'New macro field leaked into the protected horizon'

    # The existing interval proof already permits ANY bounded low channels.
    # Rational decode + positive density erosion keeps exactly that domain.
    bound = R.radiance_bound()
    assert bound['camera_value_upper'] < 9.99 and bound['threshold_preserved'] == 10.
    contrast_path = REPO / 'car_references/qa/data/V01_R13_S16_SOURCE_COARSE_CLOUD_CONTRAST.json'
    contrast = json.loads(contrast_path.read_text())
    assert contrast['source_sha256'] == M.REFERENCE_SHA256

    result = {
        'schema': 'V01_R13_S16_FINITE_MASSES_NUMERIC_R01',
        'status': M.STATUS, 'pure_numeric_guards_passed': True,
        'native_visual_pass': False, 'motion_pass': False,
        'candidate_module_sha256': hashlib.sha256(Path(M.__file__).read_bytes()).hexdigest(),
        'candidate_recipe_sha256': M.RECIPE_SHA256,
        'current_layer_module_sha256': hashlib.sha256(Path(L.__file__).read_bytes()).hexdigest(),
        'high_cirrus_semantic_contract_sha256': high_sha,
        'high_cirrus_preserved_constants_functions_and_sample_states': True,
        'source_video_sha256': M.REFERENCE_SHA256,
        'semantic_body_pairs': len(M.MASS_OBSERVATIONS),
        'licensed_source_contract': L.CLOUD_LAYERS_4K,
        'analytical_depth_upper': raw_upper,
        'analytical_detailed_depth_upper': detailed_upper,
        'analytical_encoded_depth_upper': encoded_upper,
        'analytical_R8_channel_upper': encoded_u8_upper,
        'sample_raw_depth_max': float(depth.max()),
        'optical_channel_extrema': channel_extrema,
        'transport_material_point_max_RF_error': max(transport_errors),
        'weather_ODE': M.recipe_contract()['weather_evolution'],
        'weather_positive_monotone_and_C1_at_front': True,
        'weather_elapsed_real_time_and_humidity_measured': False,
        'sky_grid': {'x_pixels': [24, 1060, 12], 'y_pixels': [24, 700, 12],
                     'frames_inclusive': [293, 332], 'licensed_density_and_source_neutral': .5,
                     'sample_maximum_alpha': every_frame_maximum,
                     'minimum_sample_alpha_ceiling_margin': minimum_ceiling_margin,
                     'rows': rows},
        'source_support_witnesses': witnesses,
        'protected_horizon_sample_alpha_max': horizon_max,
        'retained_radiance_interval_bound': bound,
        'radiance_proof_applicability': 'Same bank and low opacity <=.9; low source fraction in[0,1]; all-channel interval remains conservative.',
        'source_coarse_contrast_observations': contrast,
        'open_gates': [
            'Native low-image packing and saved-scene reopen; graph R8 decode and weather coefficient binding',
            'Exact actual native canaries F300/F316/F329 against source at n/24',
            'F293--F332 contiguous source-fps clip; fixed advection of macro support is an inference, not a recovered identity track',
            'F316 color endpoint limitation is separate; no endpoint/clear-palette/lighting change in this candidate',
            'F316(500,120) lit mass may be too strong; sparse support/neutral-detail probes are not image matching',
            'Full cloud shape/detail and source conformity remain unaccepted until actual native review',
        ],
        'source_pixels_or_candidate_images_written': False,
        'bpy_loaded': 'bpy' in sys.modules,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + '\n')
    print(json.dumps({'output': str(args.output), 'pure_guards': True,
        'native_visual_pass': False, 'motion_pass': False, 'depth_R8_upper': encoded_u8_upper,
        'radiance_upper': bound['camera_value_upper'], 'high_contract': high_sha}, indent=2))


if __name__ == '__main__':
    main()
