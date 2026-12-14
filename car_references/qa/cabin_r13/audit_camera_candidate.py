"""Numerical S19 camera research from exact GLB triangles and actual receipts.

Run from the repository root with --asset, --records, --native-png and --out.
This is a projection/ray audit, never a Blender render or visual/motion pass.
Reference pixels are not read, embedded, reconstructed or redistributed.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull

from car_references.video01 import cabin_camera_r13 as C
from car_references.video01 import cabin_overhead_refinement as O
from car_references.video01 import cabin_housing_visibility_refinement as H
from car_references.video01 import cabin_inner_trim_refinement as T
from car_references.qa.cabin_r12 import audit_cabin_rays as R

ROOT = Path(__file__).resolve().parents[3]
LOCKED = {
    'cabin_overhead_refinement.py': 'd05c07a87755730ee7f705457ad7fccf3e6f66bdecb707be34d76254ab503016',
    'cabin_housing_visibility_refinement.py': '1914dadfb6d629fd34d633765314b4f94296a5499b88656d707f14d4409cb1db',
    'cabin_inner_trim_refinement.py': 'd0145db8a8c5c757589c35faefa84a878dd3ae6b76e0db4f3b0b659f959a48d8',
}

# Hand readings of visible source contours at exact decoded frame indices.
# The rim is partly obscured by actors. These are uncertain contour samples,
# not assertions that an occluded rim centre or contact has been recovered.
SOURCE_READINGS = {
    401: {'rim_top_x': 870., 'rim_top_y': 875., 'rim_right_x': 909.,
          'gear_left': 501., 'gear_right': 625., 'gear_top': 1706.,
          'housing_left': 180., 'housing_right': 626., 'housing_bottom': 604.,
          'rim_left_at950': 800., 'rim_right_at950': 903.,
          'rim_left_at1000': 754., 'rim_right_at1000': 895.,
          'rim_left_at1050': 716., 'rim_right_at1050': 875.},
    410: {'rim_top_x': 878., 'rim_top_y': 872., 'rim_right_x': 918.,
          'gear_left': 500., 'gear_right': 628., 'gear_top': 1744.,
          'housing_left': 165., 'housing_right': 629., 'housing_bottom': 587.,
          'rim_left_at950': 810., 'rim_right_at950': 913.,
          'rim_left_at1000': 763., 'rim_right_at1000': 904.,
          'rim_left_at1050': 722., 'rim_right_at1050': 884.},
    # These later frames were inspected after the seed; not optimised.
    418: {'rim_top_x': 885., 'rim_top_y': 870., 'rim_right_x': 928.,
          'gear_left': 496., 'gear_right': 634., 'gear_top': 1778.,
          'housing_left': 150., 'housing_right': 633., 'housing_bottom': 571.},
    422: {'rim_top_x': 890., 'rim_top_y': 868., 'rim_right_x': 934.,
          'gear_left': 493., 'gear_right': 637., 'gear_top': 1799.,
          'housing_left': 143., 'housing_right': 635., 'housing_bottom': 563.},
}
READING_UNCERTAINTY_PX = {
    'rim_top_x': 12., 'rim_top_y': 8., 'rim_right_x': 10.,
    'gear_left': 8., 'gear_right': 8., 'gear_top': 6.,
    'housing_left': 15., 'housing_right': 10., 'housing_bottom': 8.,
    'rim_left_at950': 12., 'rim_right_at950': 12.,
    'rim_left_at1000': 12., 'rim_right_at1000': 12.,
    'rim_left_at1050': 14., 'rim_right_at1050': 14.,
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def basis(pose):
    origin = np.array(pose['location'], float)
    forward = np.array(pose['target'], float) - origin
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0., 0., 1.])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    co, si = math.cos(pose['roll']), math.sin(pose['roll'])
    return origin, forward, right * co + up * si, -right * si + up * co


def project(points, pose):
    origin, forward, right, up = basis(pose)
    p = np.array(points) - origin
    depth = p @ forward
    if np.min(depth) <= .006:
        raise ValueError('A fitted physical component crosses the camera near plane')
    focal = 1920. * pose['lens'] / 36.
    return np.column_stack((540. + focal * (p @ right) / depth,
                            960. - focal * (p @ up) / depth))


def horizontal_span(points, y):
    hull = points[ConvexHull(points).vertices]
    xs = []
    for a, b in zip(hull, np.roll(hull, -1, axis=0)):
        if min(a[1], b[1]) <= y <= max(a[1], b[1]) and abs(b[1] - a[1]) > 1e-10:
            xs.append(a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]))
    if len(xs) < 2:
        raise ValueError('Rim contour does not cross the observed source row')
    return min(xs), max(xs)


def source_geometry(asset):
    for name, digest in LOCKED.items():
        if sha(ROOT / 'car_references/video01' / name) != digest:
            raise ValueError('Audited native cabin dependency changed: ' + name)
    path = ROOT / 'car_references/qa/fit_v01_s24_debris_numeric.py'
    spec = importlib.util.spec_from_file_location('cabin_licensed_glb_decoder', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ASSET = asset
    meshes, digest = module.source_meshes()
    if digest != C.E46_SHA256:
        raise ValueError('Licensed GLB hash differs')
    return meshes


def components(meshes):
    wheel = meshes['Object_186'][0]
    cx = (wheel[:, 0].min() + wheel[:, 0].max()) / 2.
    centre = np.array([cx, -.370643, .884175])
    n = np.array([0., 1., .408]); n /= np.linalg.norm(n)
    u = np.array([0., -n[2], n[1]])
    radius = np.sqrt((wheel[:, 0] - cx) ** 2 + ((wheel - centre) @ u) ** 2)
    rim = wheel[(radius > .16) & (wheel[:, 1] > -.5)]
    gear = meshes['Object_192'][0]
    gear = gear[gear[:, 2] > .638]
    return {'rim': rim, 'gear': gear, 'housing': np.array(H.housing_geometry()[0])}


def features(parts, pose):
    w, g, h = (project(parts[k], pose) for k in ('rim', 'gear', 'housing'))
    top = w[w[:, 1].argmin()]
    out = {'rim_top_x': top[0], 'rim_top_y': top[1],
           'rim_right_x': w[:, 0].max(), 'rim_bottom_y_weak_occluded': w[:, 1].max(),
           'gear_left': g[:, 0].min(), 'gear_right': g[:, 0].max(),
           'gear_top': g[:, 1].min(), 'housing_left': h[:, 0].min(),
           'housing_right': h[:, 0].max(), 'housing_bottom': h[:, 1].max()}
    for y in (950, 1000, 1050):
        left, right = horizontal_span(w, y)
        out['rim_left_at' + str(y)] = left
        out['rim_right_at' + str(y)] = right
    return {k: float(v) for k, v in out.items()}


def rim_plane(meshes):
    """Robust upper torus fit, with finite tube thickness kept explicit."""
    vertices = meshes['Object_186'][0]
    cx = (vertices[:, 0].min() + vertices[:, 0].max()) / 2.
    centre = np.array([cx, -.370643, .884175])
    n = np.array([0., 1., .408]); n /= np.linalg.norm(n)
    up = np.array([0., -n[2], n[1]])
    radius = np.sqrt((vertices[:, 0] - cx) ** 2 + ((vertices - centre) @ up) ** 2)
    points = vertices[(radius > .145) & (vertices[:, 1] > -.5) & (vertices[:, 2] > .91)]

    def residual(values):
        cy, cz, theta, major, tube = values
        delta = points - np.array([cx, cy, cz])
        normal = np.array([0., math.cos(theta), math.sin(theta)])
        vertical = np.array([0., -math.sin(theta), math.cos(theta)])
        radial = np.sqrt(delta[:, 0] ** 2 + (delta @ vertical) ** 2)
        return np.sqrt((delta @ normal) ** 2 + (radial - major) ** 2) - tube

    fit = least_squares(residual, [-.37, .884, math.atan(.408), .178, .02],
                        bounds=([-.4, .86, .2, .16, .01], [-.34, .91, .6, .19, .03]),
                        loss='soft_l1', f_scale=.0005, max_nfev=1000)
    cy, cz, theta, major, tube = fit.x
    normal = np.array([0., math.cos(theta), math.sin(theta)])
    centre = np.array([cx, cy, cz])
    neck = vertices[vertices[:, 1] < -.52].mean(0)
    axis = centre - neck
    views = {}
    for label, pose in [('baseline401', C.baseline_pose(401)), ('candidate401', C.camera_pose(401)),
                        ('candidate422', C.camera_pose(422))]:
        v = np.array(pose['location']) - centre; v /= np.linalg.norm(v)
        cosine = abs(float(v @ normal))
        views[label] = {'absolute_view_dot_normal': cosine,
                        'angle_from_rim_plane_degrees': math.degrees(math.asin(cosine))}
    return {'method': 'Robust torus fit to upper actual GLB rim; not the actor anchor',
            'source_object': 'Object_186', 'fit_vertices': len(points),
            'centre_car_m': centre.tolist(), 'normal_car': normal.tolist(),
            'axis_rake_degrees_above_horizontal': math.degrees(theta),
            'torus_major_radius_m': float(major), 'torus_tube_radius_m': float(tube),
            'fit_absolute_residual_median_m': float(np.median(abs(residual(fit.x)))),
            'fit_absolute_residual_p95_m': float(np.percentile(abs(residual(fit.x)), 95)),
            'native_shaft_endpoint_cloud_centroid_m': neck.tolist(),
            'shaft_endpoint_to_rim_rake_degrees': math.degrees(math.atan2(axis[2], axis[1])),
            'view_incidence': views,
            'limit': 'Finite irregular rim and lower flat region; this is not an exact mechanical CAD recovery.'}


def ray_geometry(meshes):
    objects = {name: {'v': v.copy(), 'f': f.copy(), 'domain': 'licensed_source_car',
                      'transparent_sheet': name == 'Object_129'} for name, (v, f) in meshes.items()}
    glass = objects['Object_129']; keep = np.ones(len(glass['v']), bool)
    for ids in R.connected_components(glass['v'], glass['f']):
        lo, hi = glass['v'][ids].min(0), glass['v'][ids].max(0)
        if lo[0] > .45 and hi[0] < .82 and lo[1] > -.87 and hi[1] < .65 and lo[2] > .84:
            keep[ids] = False
    glass['f'] = glass['f'][np.all(keep[glass['f']], axis=1)]
    body = objects['Object_12']; polygons = body['f'].tolist()
    selected = T.select_upper_frame(body['v'].tolist(), polygons)
    v, f = T.trim_geometry(body['v'].tolist(), polygons, selected)
    objects['native_inner_trim'] = {'v': np.array(v), 'f': R.triangulate(f), 'domain': 'native_derived_trim'}
    # These are the exact current pure geometry builders, not camera-fit proxies.
    for name, data in [('housing', H.housing_geometry()), ('housing_seam', H.rim_geometry()),
                       ('housing_support', H.support_geometry()), ('roof_pad', O.pad_geometry())]:
        objects[name] = {'v': np.array(data[0]), 'f': R.triangulate(data[1]), 'domain': 'native_authored_overhead'}
    return objects


def ray_checks(objects, pose, pillar=False):
    origin, forward, right, up = basis(pose)
    cardinal = {}
    for label, direction in [('front_minusY', (0., -1., 0.)), ('rear_plusY', (0., 1., 0.)),
                             ('driver_plusX', (1., 0., 0.)), ('passenger_minusX', (-1., 0., 0.)),
                             ('up_plusZ', (0., 0., 1.)), ('down_minusZ', (0., 0., -1.))]:
        first = R.hits(objects, origin, np.array(direction))[0]
        cardinal[label] = {key: first[key] for key in ('object', 'distance_m', 'world_xyz_m', 'transparent_sheet')}
    result = {'cardinal_first_hits': cardinal,
              'limit': 'Geometric clearances, not a full collision/optical/lighting pass; near-wall boxes are only fallback rays.'}
    if pillar:
        profiles = {}
        for x in (850, 950):
            ys = []
            for y in range(600, 901, 2):
                d = forward + (x - 540.) / (1920. * pose['lens'] / 36.) * right - (y - 960.) / (1920. * pose['lens'] / 36.) * up
                d /= np.linalg.norm(d)
                opaque = next((h for h in R.hits(objects, origin, d) if not h['transparent_sheet']), None)
                if opaque and opaque['distance_m'] < 2. and opaque['world_xyz_m'][2] > .90 and opaque['object'] in ('Object_12', 'Object_141', 'native_inner_trim'):
                    ys.append(y)
            groups = []
            for y in ys:
                if not groups or y > groups[-1][-1] + 2:
                    groups.append([y])
                else:
                    groups[-1].append(y)
            profiles[str(x)] = [[group[0], group[-1]] for group in groups]
        result['all_pillar_coverage_intervals_y_native1080'] = profiles
        result['pillar_limit'] = '2px ray steps; disconnected mirror/trim bands retained, no appearance score.'
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--asset', type=Path, required=True)
    parser.add_argument('--records', type=Path, required=True)
    parser.add_argument('--native-png', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    records = json.loads(args.records.read_text())
    actual = next(row for row in records if row['frame_zero_based'] == 401)
    if actual['source']['git_sha'] != '2e08be8296743076966b79fed4ead8dcd316d611' or actual['source']['run_id'] != '49221066081':
        raise ValueError('Need the reviewed actual R13 F401 source and run')
    if sha(args.native_png) != actual['sha256']:
        raise ValueError('Actual PNG does not bind to its native receipt')
    if actual['builder_metadata']['camera']['sensor_fit'] != 'VERTICAL' or actual['builder_metadata']['camera']['sensor_height_mm'] != 36.:
        raise ValueError('Actual portrait sensor differs')
    if actual['builder_metadata']['cabin_housing_visibility']['module_sha256'] != LOCKED['cabin_housing_visibility_refinement.py']:
        raise ValueError('Native housing producer differs')
    if actual['builder_metadata']['cabin_inner_trim']['module_sha256'] != LOCKED['cabin_inner_trim_refinement.py']:
        raise ValueError('Native trim producer differs')
    meshes = source_geometry(args.asset); parts = components(meshes)
    native_matrix = np.array(actual['camera']['matrix_world']).reshape(4, 4)
    origin, forward, right, up = basis(C.baseline_pose(401))
    matrix = np.eye(4); matrix[:3, 0] = right; matrix[:3, 1] = up; matrix[:3, 2] = -forward; matrix[:3, 3] = origin
    error = float(np.max(abs(matrix - native_matrix)))
    if error > 2e-6:
        raise ValueError('Pure camera basis fails the actual native matrix')
    rows = []
    for frame in (393, 401, 410, 418, 422):
        observed = SOURCE_READINGS.get(frame, {})
        base = features(parts, C.baseline_pose(frame)); candidate = features(parts, C.camera_pose(frame))
        rows.append({'frame_zero_based': frame, 'timestamp_seconds': frame / 24.,
                     'source_readings_native1080': observed,
                     'baseline_features_native1080': base, 'candidate_features_native1080': candidate,
                     'baseline_residual_px': {k: base[k] - v for k, v in observed.items()},
                     'candidate_residual_px': {k: candidate[k] - v for k, v in observed.items()},
                     'candidate_pose': C.camera_pose(frame),
                     'status': 'NUMERIC_PROJECTION_ONLY_VISUAL_AND_MOTION_OPEN'})
    differential = {}
    c401 = features(parts, C.camera_pose(401)); c410 = features(parts, C.camera_pose(410))
    for key in SOURCE_READINGS[401]:
        observed = SOURCE_READINGS[410][key] - SOURCE_READINGS[401][key]
        predicted = c410[key] - c401[key]
        differential[key] = {'source_401_to410_px': observed, 'candidate_401_to410_px': predicted,
                             'residual_px': predicted - observed}
    objects = ray_geometry(meshes)
    rays = {'baseline401': ray_checks(objects, C.baseline_pose(401), pillar=True)}
    for frame in (393, 401, 422):
        rays['candidate' + str(frame)] = ray_checks(objects, C.camera_pose(frame), pillar=frame == 401)
    # Analytic constant velocity; subframe calls are absolute and state-free.
    poses = [C.camera_pose(f) for f in (393., 393.5, 401., 410.25, 418., 422.)]
    expected_velocity = np.array(basis(C.camera_pose(401))[1]) * C.DOLLY_M_PER_NINE_FRAMES / 9.
    velocity_errors = []
    for a, b in zip(poses, poses[1:]):
        velocity = (np.array(b['location']) - np.array(a['location'])) / (b['frame_zero_based'] - a['frame_zero_based'])
        velocity_errors.append(float(np.max(abs(velocity - expected_velocity))))
    result = {
        'schema': 'V01_R13_CABIN_RIGID_CAMERA_NUMERIC_PROOF_01', 'date_local': '2026-12-14 Asia/Bangkok',
        'status': 'CAMERA_CANDIDATE_ONLY_NO_NATIVE_RENDER_YET',
        'reference_sha256': C.REFERENCE_SHA256, 'source_asset_sha256': C.E46_SHA256,
        'source_reading_method': 'Manual exact-frame contour readings at1080x1920; explicit uncertainties; no actor silhouette used as a geometric fit anchor.',
        'reading_uncertainty_px': READING_UNCERTAINTY_PX,
        'source_frame_roles': {'401': 'joint seed; visible rim/gear/housing', '410': 'same-shot differential dolly observation',
                               '418': 'later projection check, not optimised', '422': 'end-of-shot projection check, not optimised'},
        'actual_baseline': {'run_id': actual['source']['run_id'], 'source_sha': actual['source']['git_sha'],
                            'frame_zero_based': 401, 'png_sha256': actual['sha256'], 'records_sha256': sha(args.records),
                            'camera_matrix_max_abs_error': error, 'actual_png_resolution': [actual['width'], actual['height']]},
        'protected_dependencies': LOCKED,
        'helper_sha256': sha(Path(C.__file__)), 'processor_sha256': sha(Path(__file__)),
        'native_component_selection': {k: len(v) for k, v in parts.items()},
        'steering_geometry_and_view': rim_plane(meshes), 'frame_projections': rows,
        'observed_differential_motion': differential, 'geometric_ray_witnesses': rays,
        'trajectory_proof': {'fixed_lens_mm': C.LENS_MM, 'fixed_roll_radians': C.ROLL,
                             'fixed_azimuth_radians': C.AZIMUTH, 'fixed_pitch_radians': C.PITCH,
                             'dolly_m_per_nine_frames': C.DOLLY_M_PER_NINE_FRAMES,
                             'speed_m_s': C.DOLLY_M_PER_NINE_FRAMES * 24. / 9.,
                             'total_travel_393_422_m': C.DOLLY_M_PER_NINE_FRAMES * 29. / 9.,
                             'absolute_subframe_velocity_error_max_m_per_frame': max(velocity_errors),
                             'no_zoom_no_orbit_no_per_frame_geometry': True},
        'open_limits': ['Housing upper silhouette is substantially taller in source; matching its lower envelope is not a shape pass.',
                        'Gear-head left extent remains about20px wrong; source/mesh silhouette semantics and optics need native comparison.',
                        'Lower rim is partly actor-occluded; candidate projected bottom is about50px below the weak F401 reading.',
                        'F393--400 uses a short constant-velocity extrapolation through the existing wipe.',
                        'Only geometric source observations, no source movie motion acceptance or native candidate rendering yet.',
                        'S21 remains unchanged; an S19 camera delta cannot establish an S21 correction.',
                        'No steering rim deformation, assembly relocation, contact-anchor edit, actor rescaling or camera-derived world pin.'],
        'local_blender_executed': False, 'visual_pass': False, 'motion_pass': False, 'quality_percentage': None,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'output': str(args.out), 'native_camera_matrix_error': error,
                      'candidate_speed_m_s': result['trajectory_proof']['speed_m_s'],
                      'maximum_differential_residual_px': max(abs(x['residual_px']) for x in differential.values()),
                      'visual_pass': False, 'motion_pass': False}, indent=2))


if __name__ == '__main__':
    main()
