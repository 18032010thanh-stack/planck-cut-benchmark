"""Second bounded method: six shared 3D tracks, not pairwise epipolar alone."""
from pathlib import Path
import hashlib
import json

import numpy as np
from scipy.optimize import least_squares

import fit_joint_static_camera as M

HERE = Path(__file__).resolve().parent
MAPS = [{tuple(m['source_166_xy']): m['target_xy'] for m in item['matches']} for item in M.DATA['sets']]
COMMON = sorted(set(MAPS[0]) & set(MAPS[1]))
SELECTED = [0, 6, 10, 11, 12, 15]
FIT_POINTS = [COMMON[i] for i in SELECTED]
ORIGIN, FW, RIGHT, UP = M.camera_axes(M.BASE_CAM[166])
RAYS = np.array([FW + (a[0] - 540) / M.FOCAL * RIGHT - (a[1] - 960) / M.FOCAL * UP for a in FIT_POINTS])
RAYS /= np.linalg.norm(RAYS, axis=1)[:, None]
REMAINING_PAIR_FIT = {}
for item in M.DATA['sets']:
    frame = item['to_frame']
    REMAINING_PAIR_FIT[frame] = [item['matches'][i] for i in M.FIT[frame]
                                if tuple(item['matches'][i]['source_166_xy']) not in FIT_POINTS]


def ray(pixel, values):
    o, f, r, u = M.camera_axes(values)
    d = f + (pixel[0] - 540) / M.FOCAL * r - (pixel[1] - 960) / M.FOCAL * u
    return o, d / np.linalg.norm(d)


def triangulate(first, second, cameras):
    o, a = ray(first, cameras[166])
    p, b = ray(second, cameras[156])
    depths = np.linalg.lstsq(np.column_stack([a, -b]), p-o, rcond=None)[0]
    return o + depths[0] * a, depths


def residual(p):
    core = M.residual(p[:17])
    assert len(core) == 105
    rows = [core[:76], core[-5:]]  # Car, road, bounds and weak priors.
    cams = M.cameras(p[:17])
    world = ORIGIN + np.exp(p[17:])[:, None] * RAYS
    for j, frame in enumerate((156, 181)):
        observed = np.array([MAPS[j][a] for a in FIT_POINTS])
        rows.append(((M.project_world(world, cams[frame]) - observed) / 4.).ravel())
        rows.append(M.epipolar(REMAINING_PAIR_FIT[frame], cams[frame]) / 4.)
    rows.append((p[17:] - np.log(150.)) / 2.)
    return np.concatenate(rows)


def three_view_report(p):
    cams = M.cameras(p[:17]); rows = []
    for i, a in enumerate(COMMON):
        point, depths = triangulate(a, MAPS[0][a], cams)
        projected = M.project_world([point], cams[181])[0]
        rows.append({'common_index': i, 'source_166_xy': list(a),
                     'source_156_xy': MAPS[0][a], 'source_181_xy': MAPS[1][a],
                     'is_shared_structure_fit_point': i in SELECTED,
                     'triangulated_156_166_depths_m': depths.tolist(),
                     'held_target_181_error_xy_px': (projected - MAPS[1][a]).tolist()})
    return rows


def main():
    M.BODY = np.load(HERE / 'PRIVATE_CURRENT_PAINT_FRONT_HULL.npz')['vertices']
    first = json.loads((HERE / 'JOINT_STATIC_CAMERA_TRIAL_01.json').read_text())
    p0 = np.array(first['candidate']['params'])
    cams = M.cameras(p0)
    depth0 = [triangulate(a, MAPS[0][a], cams)[1][0] for a in FIT_POINTS]
    start = np.r_[p0, np.log(depth0)]
    lower, upper = [], []
    for frame in (156, 181):
        z = M.BASE_CAM[frame][2]
        lower.extend([-4., -4., .65-z, -.12, -.12, -.06])
        upper.extend([4., 4., 1.45-z, .12, .12, .06])
    speed = M.OLD.S08_REAR_SPEED_M_PER_FRAME * 24
    lower.extend([6.-speed, -3., -.15, -.15, -.15] + [np.log(40.)] * len(SELECTED))
    upper.extend([18.-speed, 3., .15, .15, .15] + [np.log(450.)] * len(SELECTED))
    fit = least_squares(residual, start, bounds=(lower, upper),
                        x_scale=np.r_[np.tile([1.,1.,.2,.04,.04,.04], 2),2.,2.,.05,.05,.05, np.ones(len(SELECTED))],
                        loss='soft_l1', f_scale=1., max_nfev=100,
                        ftol=1e-7, xtol=1e-8, gtol=1e-7, verbose=1)
    result = {'schema': 'S08_JOINT_STATIC_STRUCTURE_SECOND_METHOD',
              'status': 'NUMERIC_CANDIDATE_PENDING_HOLDOUTS_AND_NATIVE',
              'fit_success': bool(fit.success), 'fit_message': fit.message,
              'fit_nfev': fit.nfev, 'fit_cost': fit.cost,
              'bounds_active': fit.active_mask.tolist(),
              'source_file_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'full_params': fit.x.tolist(), 'candidate': M.report(fit.x[:17]),
              'shared_structure_points': [
                  {'common_index': index, 'source_166_xy': list(FIT_POINTS[k]),
                   'inferred_depth_m': float(np.exp(fit.x[17+k])),
                   'inferred_world_point': (ORIGIN + np.exp(fit.x[17+k]) * RAYS[k]).tolist()}
                  for k, index in enumerate(SELECTED)],
              'first_method_three_view': three_view_report(start),
              'candidate_three_view': three_view_report(fit.x),
              'unchanged_bounds': True, 'production_modified': False,
              'source_correspondence_uncertainty_not_relaxed': True,
              'fixed_structure_point_depths_are_inferred_not_scene_metadata': True}
    (HERE / 'JOINT_STATIC_CAMERA_TRIAL_02.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('fit_success','fit_nfev','fit_cost','bounds_active')},indent=2))
    for row in result['candidate']['rows']:
        print({k:row[k] for k in ('frame','optics_rms','glass_rms','tires_rms','body_bbox_error','road_rms')})
    for name in ('first_method_three_view','candidate_three_view'):
        rows = [r for r in result[name] if not r['is_shared_structure_fit_point']]
        err = np.array([r['held_target_181_error_xy_px'] for r in rows])
        print(name,'holdouts',len(rows),'coordinate_rms',M.rms(err),'pointnorm P5/50/95',np.percentile(np.linalg.norm(err,axis=1),[5,50,95]).tolist())


if __name__ == '__main__':
    main()
