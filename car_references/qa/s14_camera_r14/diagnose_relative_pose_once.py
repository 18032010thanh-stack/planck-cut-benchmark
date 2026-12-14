"""One read-only S14 metric-camera diagnostic using current native geometry.

No Blender, production hook or source-image asset. This is one bounded solve,
with exact current front flare/splitter kept as geometric holdouts.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.optimize import least_squares
from scipy.signal import correlate2d

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.video01 import front_widebody_r13 as FRONT


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec); spec.loader.exec_module(value)
    return value


P = module('s14_exact_projection', ROOT/'car_references/qa/front_widebody_r13/audit_front_source_projection.py')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
IDS = ['halo_outer_driver', 'halo_outer_passenger', 'fog_diffuser_driver', 'fog_diffuser_passenger',
       'windscreen_upper_driver', 'windscreen_upper_passenger']
# F273 optics retain the previously frozen front-widebody observation values.
# The two new upper glass corners were inspected independently on the original
# 1080x1920 image; blur/trim correspondence is explicitly less certain.
OBSERVED = np.array([[859., 1194.], [297., 1196.], [888., 1345.], [270., 1346.],
                     [763., 891.], [352., 889.]])
SIGMA = np.array([3., 3., 4., 4., 10., 10.])
INNER_OBSERVED = np.array([[790., 1195.], [365., 1198.]])
INNER_SIGMA = 5.


def basis(p):
    x, distance, z, heading, pitch, roll, lens = p
    forward = np.array([math.sin(heading)*math.cos(pitch), math.cos(heading)*math.cos(pitch), math.sin(pitch)])
    right = np.array([math.cos(heading), -math.sin(heading), 0.])
    up = np.cross(right, forward)
    c, s = math.cos(roll), math.sin(roll)
    return np.array([x, -distance, z]), forward, c*right+s*up, -s*right+c*up


def project(points, p):
    origin, forward, right, up = basis(p)
    delta = np.asarray(points)-origin
    depth = delta @ forward
    if np.min(depth) <= .025:
        raise RuntimeError('Diagnostic camera crosses its exact native geometry')
    focal = 1920.*p[-1]/36.
    return np.c_[540.+focal*(delta@right)/depth, 960.-focal*(delta@up)/depth]


def source_track(reference, target, point, radius=34, search=12):
    """Source-to-source small translation measurement; never production flow."""
    x, y = np.rint(point).astype(int)
    template = reference[y-radius:y+radius+1, x-radius:x+radius+1]
    target_patch = target[y-radius-search:y+radius+search+1, x-radius-search:x+radius+search+1]
    template = template-template.mean()
    ones = np.ones(template.shape); count = template.size
    numerator = correlate2d(target_patch, template, mode='valid')
    mean = correlate2d(target_patch, ones, mode='valid')/count
    variance = np.maximum(1.e-15, correlate2d(target_patch**2, ones, mode='valid')-count*mean**2)
    score = numerator / np.sqrt(variance*np.sum(template**2))
    peak = np.unravel_index(np.argmax(score), score.shape)
    dy, dx = peak
    if dx in (0, score.shape[1]-1) or dy in (0, score.shape[0]-1):
        raise RuntimeError('Independent source feature left the bounded holdout search')
    return [float(point[0]+dx-search), float(point[1]+dy-search)], float(score[peak])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--asset', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); w = args.workspace
    receipt_path = w/'evidence/r13s/car-receipts-49261551868-1-v01-005-000273-000273/frame_records.json'
    native_png = w/'evidence/r13s/car-frames-49261551868-1-v01-005-000273-000273/frame_000273.png'
    source_png = w/'evidence/r13i/private_reference/reference_000273.png'
    record = json.loads(receipt_path.read_text())[0]
    assert record['frame_zero_based'] == 273 and record['source']['git_sha'] == '93a4b46468901eb02efbdb79498ad7e7a9a92ae0'
    assert sha(native_png) == record['sha256']
    assert record['scene_snapshot']['generated_image_reopen']['status'] == 'EXACT_GENERATED_IMAGE_REOPEN_PASS'
    assert sha(source_png) == '7217c4d1df9f1985c1d6a76b27eecd658efdd64d565104aa21f5274d39f24f29'
    parts, tires = P.source(args.asset)
    derivative, derivative_proof = FRONT.derive_geometry(args.asset)
    fog = json.loads((ROOT/'car_references/qa/semantic_native_r14/PURE_PREFLIGHT.json').read_text())['fog_centroids']
    glass = np.array([[.5134908556938171, -.2289530336856842, 1.2755894660949707],
                      [-.5134907364845276, -.2289530336856842, 1.2755894660949707]])
    # Existing primary annuli are lifted 0.3mm from the locked source planes.
    outer = P.OPTICS[:2]+.0003*np.array([[.1886468841, -.9820443687, .0011004408],
                                      [-.1774411617, -.9841245717, .0036689829]])
    points = np.concatenate([outer, [r['source_derivative_centroid_m'] for r in fog], glass])
    inner = np.array([[.4355561778, -1.9866225237, .6365824913],
                      [-.4352783259, -1.9863164303, .6368903819]])
    matrix = np.array(record['camera']['matrix_world']).reshape(4, 4)
    car_position = np.array(record['builder_metadata']['vehicle_transform']['location'])
    assert record['builder_metadata']['vehicle_transform']['yaw_radians'] == 0.
    relative_origin = matrix[:3, 3]-car_position
    forward = -matrix[:3, 2]; forward /= np.linalg.norm(forward)
    baseline = np.array([relative_origin[0], -relative_origin[1], relative_origin[2],
        math.atan2(forward[0], forward[1]), math.asin(forward[2]), 0., record['camera']['lens']])
    parity = float(np.max(np.abs(project(points, baseline)-P.camera_project(points, record))))
    assert parity < .0002
    lower = np.array([-1.5, 4., .7, -.20, -.15, -.04, 25.])
    upper = np.array([1.5, 14., 1.8, .20, .05, .04, 100.])
    # Exactly one optimization call. No rerun, random start or image-space
    # silhouette objective. Bounds are broad metric-camera plausibility limits.
    solved = least_squares(lambda p: ((project(points, p)-OBSERVED)/SIGMA[:, None]).ravel(),
        baseline, bounds=(lower, upper), x_scale='jac', loss='linear', max_nfev=150,
        ftol=1.e-10, xtol=1.e-10, gtol=1.e-10)
    candidate = solved.x
    flare_points = np.concatenate([parts['front_fender_positive_x']['points'], parts['front_fender_negative_x']['points'],
                                  derivative['front_left_flare'][0], derivative['front_right_flare'][0]])
    splitter = derivative['extended_front_splitter'][0]
    source_gray = np.asarray(Image.open(source_png).convert('L'), float)
    adjacent = []
    for frame in (270, 276):
        path = w/'research/s14_camera_r14'/f'PRIVATE_SOURCE_F{frame:06d}.png'
        image = np.asarray(Image.open(path).convert('L'), float)
        measured, scores = zip(*(source_track(source_gray, image, xy) for xy in OBSERVED[:4]))
        assert min(scores) > .90
        adjacent.append({'frame_zero_based': frame, 'source_png_sha256': sha(path),
                         'method': 'Independent bounded source-to-source zero-mean normalized patch translation; no pose refit',
                         'pixel_uncertainty_extra': 1.5, 'optical_points': list(measured),
                         'normalized_correlations': list(scores)})
    states = {}
    for label, p in [('actual_S273', baseline), ('one_bounded_metric_camera_diagnostic', candidate)]:
        xy = project(points, p); delta = xy-OBSERVED
        roof = project(parts['roof']['points'], p)
        fender = project(flare_points, p); lip = project(splitter, p)
        front_band = fender[(fender[:, 1] >= 1170)&(fender[:, 1] <= 1210)]
        near_center = lip[abs(lip[:, 0]-577.) < 30.]
        states[label] = {
            'parameters_x_distance_height_heading_pitch_roll_lens': p.tolist(),
            'camera_origin_car_m': basis(p)[0].tolist(), 'camera_forward': basis(p)[1].tolist(),
            'points_pixels': xy.tolist(), 'residual_pixels': delta.tolist(),
            'optical_coordinate_RMS_px': float(np.sqrt(np.mean(delta[:4]**2))),
            'glass_coordinate_RMS_px': float(np.sqrt(np.mean(delta[4:]**2))),
            'all_coordinate_RMS_px': float(np.sqrt(np.mean(delta**2))),
            'source_uncertainty_normalized_RMS': float(np.sqrt(np.mean((delta/SIGMA[:, None])**2))),
            'holdout_inner_halo_pixels': project(inner, p).tolist(),
            'holdout_inner_halo_residual_px': (project(inner, p)-INNER_OBSERVED).tolist(),
            'holdout_roof_y_min': float(roof[:, 1].min()), 'holdout_roof_y_source': 869., 'holdout_roof_uncertainty_px': 7.,
            'holdout_roof_y_error': float(roof[:, 1].min()-869.),
            'holdout_splitter_low_near_center': float(near_center[:, 1].max()),
            'holdout_splitter_low_source': 1454., 'holdout_splitter_uncertainty_px': 7.,
            'holdout_splitter_y_error': float(near_center[:, 1].max()-1454.),
            'holdout_front_band_x_extrema': [float(front_band[:, 0].min()), float(front_band[:, 0].max())],
            'holdout_front_source_x_extrema': [122., 1025.],
            'holdout_front_x_error': [float(front_band[:, 0].min()-122.), float(front_band[:, 0].max()-1025.)],
            'holdout_front_x_uncertainty_px': 8., 'holdout_front_y_band': [1170, 1210],
            'holdout_front_projection_is_not_a_full_visibility_render': True,
            'adjacent_frame_optic_RMS_px': {str(row['frame_zero_based']): float(np.sqrt(np.mean(
                (xy[:4]-row['optical_points'])**2))) for row in adjacent},
        }
    camera_points = np.array([[0., y, z] for y in (25., 80., 180.) for z in (0., 15., 30.)])
    prior_world = camera_points+car_position
    absolute = {}
    for name, p in [('baseline', baseline), ('candidate', candidate)]:
        absolute[name] = project(camera_points, p).tolist()
    result = {
        'schema': 'V01_R14_S14_ONE_READONLY_METRIC_CAMERA_DIAGNOSTIC',
        'status': 'INACTIVE_DIAGNOSTIC_REQUIRES_NATIVE_AND_WORLD_REVIEW',
        'source_asset_sha256': P.ASSET_SHA, 'source_video_sha256': P.REF_SHA,
        'native_frame': 273, 'native_source': record['source'],
        'actual_native_PNG_sha256': sha(native_png), 'actual_native_receipt_sha256': sha(receipt_path),
        'reference_frame_sha256': sha(source_png), 'central_native_projection_parity_max_px': parity,
        'source_landmarks': [{'id': name, 'pixel1080': xy.tolist(), 'uncertainty_px_per_coordinate': float(sigma),
                             'exact_native_car_point_m': xyz.tolist()} for name, xy, sigma, xyz in zip(IDS, OBSERVED, SIGMA, points)],
        'source_inner_halo_holdout_px': INNER_OBSERVED.tolist(), 'inner_halo_uncertainty_px': INNER_SIGMA,
        'source_glass_corner_identity_uncertainty': 'Approximate red/black upper-glass boundary correspondence, blur/trim sigma10px; no actor pixels fit',
        'source_adjacent_holdouts': adjacent, 'states': states,
        'solver': {'calls': 1, 'success': bool(solved.success), 'nfev': solved.nfev,
            'message': solved.message, 'lower_bounds': lower.tolist(), 'upper_bounds': upper.tolist(),
            'active_mask': solved.active_mask.tolist(), 'Jacobian_singular_values': np.linalg.svd(solved.jac, compute_uv=False).tolist()},
        'fixed_world_direction_projection_example': {'world_points_m': prior_world.tolist(), **absolute,
            'interpretation': 'Illustrative fixed world points, not identified source architectural landmarks; lens/pose changes affect the environment too'},
        'front_widebody_module_sha256': sha(FRONT.__file__), 'front_widebody_data_sha256': FRONT.DATA_SHA256,
        'car_scale_shape_track_wheelbase_contact_and_materials_changed': False,
        'production_source_changed': False, 'local_Blender_or_render_used': False,
        'source_pixels_as_production_asset': False, 'visual_pass': False, 'motion_pass': False,
    }
    args.output.write_text(json.dumps(result, indent=2)+'\n')
    # Projection lines are a private diagnostic over source, not a render.
    board = Image.new('RGB', (2160,1000), (24,24,24)); font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
    for panel, (name,p) in enumerate([('ACTUAL native camera geometry',baseline),('ONE diagnostic geometry | NOT RENDER',candidate)]):
        image = Image.open(source_png).convert('RGB'); draw = ImageDraw.Draw(image)
        for name2, (vertices, faces, material) in derivative.items():
            if not name2.endswith('_flare') and name2 != 'extended_front_splitter': continue
            xy = project(vertices, p)
            edges = np.unique(np.sort(np.concatenate([faces[:,[0,1]], faces[:,[1,2]], faces[:,[2,0]]]),axis=1),axis=0)
            # Sparse wireframe avoids hiding the source silhouette.
            for a,b in edges[::8]: draw.line((*xy[a], *xy[b]), fill=(40,235,235), width=1)
        for xy in project(parts['roof']['points'],p):draw.point(tuple(xy),fill=(80,255,120))
        for identity, obs, xy in zip(IDS, OBSERVED, project(points,p)):
            draw.line((*obs,*xy),fill=(255,240,0),width=2);draw.ellipse((xy[0]-5,xy[1]-5,xy[0]+5,xy[1]+5),outline=(30,255,80),width=2)
        board.paste(image.crop((0,760,1080,1720)), (panel*1080,40))
        ImageDraw.Draw(board).text((panel*1080+8,10),name,font=font,fill='white')
    private = w/'research/s14_camera_r14/PRIVATE_ONE_DIAGNOSTIC_SOURCE_PROJECTION.jpg';board.save(private,quality=94,subsampling=0)
    print(json.dumps({'solver_nfev':solved.nfev,'active_mask':solved.active_mask.tolist(),
        'states':{k:{q:v[q]for q in('optical_coordinate_RMS_px','glass_coordinate_RMS_px','holdout_roof_y_error','holdout_splitter_y_error','holdout_front_x_error','parameters_x_distance_height_heading_pitch_roll_lens')}for k,v in states.items()},
        'private_board':str(private)}))


if __name__ == '__main__':
    main()
