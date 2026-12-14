"""One bounded numeric proposal; no Blender and no production mutation."""
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import sys

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull

BASE = Path('/workspace/scratch/402d7626200e')
REPO = BASE / 'planck-cut-benchmark'
sys.path.insert(0, str(REPO))
from car_references.video01 import sunset_camera_r13 as F
from car_references.video01 import location_sunset_context as OLD
from car_references.video01 import front_widebody_r13 as FRONT

spec = importlib.util.spec_from_file_location('observations', REPO / 'car_references/qa/audit_v01_s08_joint_numeric.py')
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)
A.ASSET = Path('/workspace/scratch/3b41a2ea166a/research/assets/road-bmw-m3-e46.glb')

DATA = json.loads((REPO / 'car_references/qa/s08_world_motion_r13/SOURCE_STATIC_MATCHES.json').read_text())
GLASS = np.array([[.5134908557, -.2289530337, 1.2755894661],
                  [-.5134907365, -.2289530337, 1.2755894661]])
TIRES = np.array([[.740274191, -1.454773903, 0.], [.737875938, 1.249244213, 0.]])
EXTRA = {156: [[689, 850], [457, 865], [718, 1185], [823, 1054]],
         166: [[701, 853], [461, 874], [755, 1214], [836, 1075]],
         181: [[708, 875], [445, 893], [762, 1300], [843, 1125]]}
POINTS = np.concatenate([A.OPTICS, GLASS, TIRES])
SIGMA = np.array([6, 6, 7, 7, 8, 8, 10, 10, 15, 15])
OBS = {f: np.concatenate([A.OBSERVED_OPTICS[f], EXTRA[f]]) for f in EXTRA}
FOCAL = 1920 * F.LENS_MM / 36
ANCHOR_CAR = np.array(F.sunset_road_state(166)[0])
ANCHOR_YAW = F.sunset_road_state(166)[1]
REAR = np.array(OLD.S08_REAR_CENTER)
BASE_CAM = {f: np.r_[F.sunset_road_state(f)[4], next(v for k, v in F.CAMERA_KEYS if k == f)[3:]]
            for f in (156, 166, 181)}
GL_NODES, GL_WEIGHTS = np.polynomial.legendre.leggauss(12)
BODY = None


def rot(yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])


ANCHOR_REAR = ANCHOR_CAR + REAR @ rot(ANCHOR_YAW)


def camera_axes(values):
    x, y, z, heading, pitch, roll = values
    forward = np.array([math.cos(pitch) * math.cos(heading),
                        math.cos(pitch) * math.sin(heading), math.sin(pitch)])
    right = np.cross(forward, [0., 0., 1.])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    return np.array([x, y, z]), forward, right * math.cos(roll) + up * math.sin(roll), up * math.cos(roll) - right * math.sin(roll)


def cameras(p):
    return {156: BASE_CAM[156] + p[:6], 166: BASE_CAM[166],
            181: BASE_CAM[181] + p[6:12]}


def car(p, frame):
    # A single rear-axle no-slip trajectory, not independent image pose keys.
    coeff = np.r_[ANCHOR_YAW, np.array(OLD.S08_YAW_COEFFICIENTS[1:]) + p[14:17]]
    v0, acceleration = OLD.S08_REAR_SPEED_M_PER_FRAME * 24 + p[12], p[13]
    dt = (frame - 166) / 24
    times = .5 * dt * (GL_NODES + 1.)
    t = times * 24 / 20
    yaws = coeff[0] + t * (coeff[1] + t * (coeff[2] + t * coeff[3]))
    speed = v0 + acceleration * times
    displacement = .5 * dt * np.array([np.sum(GL_WEIGHTS * speed * np.sin(yaws)),
                                       -np.sum(GL_WEIGHTS * speed * np.cos(yaws)), 0.])
    tt = (frame - 166) / 20
    yaw = coeff[0] + tt * (coeff[1] + tt * (coeff[2] + tt * coeff[3]))
    position = ANCHOR_REAR + displacement - REAR @ rot(yaw)
    return position, yaw


def project_world(points, values):
    origin, fw, right, up = camera_axes(values)
    delta = np.asarray(points) - origin
    depth = delta @ fw
    return np.column_stack([540 + FOCAL * (delta @ right) / depth,
                            960 - FOCAL * (delta @ up) / depth])


def project_car(points, p, frame, values):
    position, yaw = car(p, frame)
    return project_world(points @ rot(yaw) + position, values)


def road(values):
    result = []
    for x in OLD.YELLOW_LINE_X:
        points = [F.road_to_world((x, y, .008)) for y in (-30, 120)]
        a, b = project_world(points, values)
        result.append([a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0])
                       for y in A.ROAD_SAMPLE_Y])
    return np.asarray(result).T


def epipolar(matches, values):
    a = np.array([m['source_166_xy'] for m in matches])
    b = np.array([m['target_xy'] for m in matches])
    origin, fw, right, up = camera_axes(BASE_CAM[166])
    ray = fw + (a[:, :1] - 540) / FOCAL * right - (a[:, 1:] - 960) / FOCAL * up
    ray /= np.linalg.norm(ray, axis=1)[:, None]
    x = np.column_stack([project_world(origin + 20 * ray, values), np.ones(len(a))])
    y = np.column_stack([project_world(origin + 200 * ray, values), np.ones(len(a))])
    line = np.cross(x, y)
    line /= np.linalg.norm(line[:, :2], axis=1)[:, None]
    return np.einsum('ij,ij->i', line, np.column_stack([b, np.ones(len(b))]))


def choose_fit(matches):
    selected = [i for i, m in enumerate(matches) if m['manually_reviewed_identity']]
    xy = np.array([m['source_166_xy'] for m in matches])
    while len(selected) < 12:
        distance = np.min(np.linalg.norm(xy[:, None] - xy[np.array(selected)][None], axis=2), axis=1)
        distance[selected] = -1
        selected.append(int(np.argmax(distance)))
    return selected


FIT = {item['to_frame']: choose_fit(item['matches']) for item in DATA['sets']}


def residual(p):
    rows = []
    cams = cameras(p)
    for frame in (156, 181):
        values = cams[frame]
        image = project_car(POINTS, p, frame, values)
        rows.extend(((image - OBS[frame]) / SIGMA[:, None]).ravel())
        rows.extend(((road(values) - A.OBSERVED_ROAD[frame]) / 12.).ravel())
        body = project_car(BODY, p, frame, values)
        box = np.r_[body.min(0), body.max(0)]
        delta = box - A.OBSERVED_BODY[frame]
        # Existing bounded whole-red-body observation: no vertex identity.
        rows.extend(np.sign(delta) * np.maximum(abs(delta) - 10., 0.) / 10.)
        baseline_offset = BASE_CAM[frame][:3] - np.array(F.sunset_road_state(frame)[0])
        offset = values[:3] - car(p, frame)[0]
        rows.extend((offset - baseline_offset) / np.array([1., 1., .3]))
        rows.extend((values[3:] - BASE_CAM[frame][3:]) / np.array([.10, .10, .08]))
    for item in DATA['sets']:
        frame = item['to_frame']
        rows.extend(epipolar([item['matches'][i] for i in FIT[frame]], cams[frame]) / 4.)
    rows.extend(p[12:] / np.array([4., 3., .15, .15, .15]))
    return np.array(rows)


def rms(x):
    return float(np.sqrt(np.mean(np.asarray(x) ** 2)))


def report(p):
    cams = cameras(p)
    rows = []
    for frame in (156, 166, 181):
        image = project_car(POINTS, p, frame, cams[frame])
        body = project_car(BODY, p, frame, cams[frame])
        box = np.r_[body.min(0), body.max(0)]
        rows.append({'frame': frame, 'camera_absolute_xyz_heading_pitch_roll': cams[frame].tolist(),
                     'car_position': car(p, frame)[0].tolist(), 'car_yaw': car(p, frame)[1],
                     'optics_rms': rms(image[:6] - OBS[frame][:6]),
                     'glass_rms': rms(image[6:8] - OBS[frame][6:8]),
                     'tires_rms': rms(image[8:] - OBS[frame][8:]),
                     'semantic_coordinate_errors': (image - OBS[frame]).tolist(),
                     'body_bbox': box.tolist(), 'body_bbox_error': (box - A.OBSERVED_BODY[frame]).tolist(),
                     'road_rms': rms(road(cams[frame]) - A.OBSERVED_ROAD[frame]),
                     'road_errors': (road(cams[frame]) - A.OBSERVED_ROAD[frame]).tolist()})
    static = []
    for item in DATA['sets']:
        frame = item['to_frame']; e = epipolar(item['matches'], cams[frame]); fit = FIT[frame]
        holdout = [i for i in range(len(e)) if i not in fit]
        static.append({'target_frame': frame, 'fit_match_indices': fit,
                       'fit_rms_px': rms(e[fit]), 'holdout_count': len(holdout),
                       'holdout_rms_px': rms(e[holdout]),
                       'holdout_abs_p5_median_p95_px': np.percentile(abs(e[holdout]), [5, 50, 95]).tolist(),
                       'all_epipolar_signed_errors_px': e.tolist()})
    return {'params': p.tolist(), 'rows': rows, 'static': static,
            'rear_speed_at_166_m_s': OLD.S08_REAR_SPEED_M_PER_FRAME * 24 + p[12],
            'rear_acceleration_m_s2': p[13],
            'yaw_coefficients': np.r_[ANCHOR_YAW, np.array(OLD.S08_YAW_COEFFICIENTS[1:]) + p[14:17]].tolist()}


def main():
    global BODY
    parts, proof = FRONT.derive_geometry(A.ASSET)
    points = np.concatenate([A.body_points(), *[v[0] for k, v in parts.items() if k.endswith('_flare')]])
    BODY = points[ConvexHull(points).vertices]
    np.savez(Path(__file__).with_name('PRIVATE_CURRENT_PAINT_FRONT_HULL.npz'), vertices=BODY)
    zero = np.zeros(17)
    lower, upper = [], []
    for frame in (156, 181):
        z = BASE_CAM[frame][2]
        lower.extend([-4., -4., .65 - z, -.12, -.12, -.06])
        upper.extend([4., 4., 1.45 - z, .12, .12, .06])
    speed = OLD.S08_REAR_SPEED_M_PER_FRAME * 24
    lower.extend([6. - speed, -3., -.15, -.15, -.15])
    upper.extend([18. - speed, 3., .15, .15, .15])
    initial = report(zero)
    fit = least_squares(residual, zero, bounds=(lower, upper),
                        x_scale=np.r_[np.tile([1., 1., .2, .04, .04, .04], 2), 2., 2., .05, .05, .05],
                        loss='soft_l1', f_scale=1., max_nfev=100,
                        ftol=1e-7, xtol=1e-8, gtol=1e-7, verbose=1)
    result = {'schema': 'S08_JOINT_STATIC_CAMERA_ONE_NUMERIC_TRIAL',
              'status': 'NUMERIC_TRIAL_NOT_PRODUCTION_OR_NATIVE_PASS',
              'method': 'Fixed F166 anchor, bounded camera endpoints, one no-slip rigid car trajectory, independent source static matches, measured car/road semantics',
              'fixed_lens_mm': F.LENS_MM, 'fixed_world_road_yaw': F.ROAD_YAW,
              'asset_sha256': A.ASSET_SHA,
              'source_file_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'fit_success': bool(fit.success), 'fit_message': fit.message,
              'fit_nfev': fit.nfev, 'fit_cost': fit.cost,
              'baseline': initial, 'candidate': report(fit.x),
              'bounds_active': fit.active_mask.tolist(),
              'production_modified': False, 'native_rendered': False,
              'car_scale_changed': False, 'car_z': 0., 'car_rear_axle_no_slip_by_construction': True}
    path = Path(__file__).with_name('JOINT_STATIC_CAMERA_TRIAL_01.json')
    path.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('fit_success', 'fit_nfev', 'fit_cost', 'bounds_active')}, indent=2))
    for name in ('baseline', 'candidate'):
        print(name, json.dumps({'rows': [{k: row[k] for k in ('frame','optics_rms','glass_rms','tires_rms','body_bbox_error','road_rms')} for row in result[name]['rows']],
                                'static': [{k: s[k] for k in ('target_frame','fit_rms_px','holdout_rms_px','holdout_abs_p5_median_p95_px')} for s in result[name]['static']]}, indent=2))


if __name__ == '__main__':
    main()
