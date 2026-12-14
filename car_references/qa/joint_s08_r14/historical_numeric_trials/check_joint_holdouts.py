"""Independent temporal/structural holdouts; no optimizer or production edit."""
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import sys

import numpy as np
sys.path.insert(0, '/workspace/scratch/402d7626200e/research/currency_r13/vision_runtime')
import cv2
from PIL import Image, ImageDraw
from scipy.spatial import ConvexHull

import fit_joint_static_camera as M

HERE = Path(__file__).resolve().parent
TRIAL = json.loads((HERE / 'JOINT_STATIC_CAMERA_TRIAL_02.json').read_text())
P = np.array(TRIAL['candidate']['params'])
M.BODY = np.load(HERE / 'PRIVATE_CURRENT_PAINT_FRONT_HULL.npz')['vertices']


def camera_keys(p):
    cams = M.cameras(p)
    rows = []
    for frame in (156, 166, 181):
        value = cams[frame].copy()
        value[:3] -= M.car(p, frame)[0]
        rows.append((frame, value))
    first = rows[0][1] - 12. / 10. * (rows[1][1] - rows[0][1])
    last = rows[-1][1] + 4. / 15. * (rows[-1][1] - rows[-2][1])
    return [(144, first), *rows, (185, last)]


KEYS = camera_keys(P)
CHANNELS = [tuple((f, float(v[i])) for f, v in KEYS) for i in range(6)]


def camera_values(frame):
    values = np.array([M.OLD._sample(c, frame) for c in CHANNELS])
    values[:3] += M.car(P, frame)[0]
    return values


def baseline_values(frame):
    state = M.F.sunset_road_state(frame)
    fw = np.asarray(state[5]) - state[4]
    fw /= np.linalg.norm(fw)
    return np.r_[state[4], math.atan2(fw[1], fw[0]), math.asin(fw[2]), state[6]]


def source_path(frame):
    if frame in (156, 166):
        return M.BASE / f'evidence/r13f/PRIVATE_REFERENCE_F{frame:06d}.png'
    if frame == 181:
        return M.BASE / 'evidence/r12y/reference_000181.png'
    return HERE / f'PRIVATE_SOURCE_F{frame:06d}.png'


def source_matches(frame):
    source = cv2.imread(str(source_path(166)), cv2.IMREAD_GRAYSCALE)
    target = cv2.imread(str(source_path(frame)), cv2.IMREAD_GRAYSCALE)
    assert source.shape == target.shape == (1920, 1080)
    mask = np.zeros_like(source); mask[720:1040, :440] = 255
    sift = cv2.SIFT_create(nfeatures=3000, contrastThreshold=.015, edgeThreshold=12)
    ka, da = sift.detectAndCompute(source, mask)
    kb, db = sift.detectAndCompute(target, mask)
    matcher = cv2.BFMatcher(cv2.NORM_L2)
    ab = [a for a, b in matcher.knnMatch(da, db, k=2) if a.distance < .7 * b.distance]
    ba = {a.queryIdx: a.trainIdx for a, b in matcher.knnMatch(db, da, k=2) if a.distance < .7 * b.distance}
    matches = [a for a in ab if ba.get(a.trainIdx) == a.queryIdx]
    a = np.array([ka[m.queryIdx].pt for m in matches])
    b = np.array([kb[m.trainIdx].pt for m in matches])
    h, selected = cv2.findHomography(a, b, cv2.USAC_MAGSAC, 3., maxIters=2000, confidence=.999)
    mask = selected[:, 0].astype(bool)
    projected = np.column_stack([a, np.ones(len(a))]) @ h.T
    projected = projected[:, :2] / projected[:, 2:]
    result = {'frame': frame, 'opencv_version': cv2.__version__,
              'source_166_png_sha256': hashlib.sha256(source_path(166).read_bytes()).hexdigest(),
              'target_png_sha256': hashlib.sha256(source_path(frame).read_bytes()).hexdigest(),
              'mutual_ratio_matches': len(matches), 'robust_inliers': int(mask.sum()),
              'homography_diagnostic_rms_px': M.rms((projected - b)[mask]),
              'matches': [{'source_166_xy': x.tolist(), 'target_xy': y.tolist()} for x, y in zip(a[mask], b[mask])],
              'all_identities_automatic_not_manually_confirmed': True}
    (HERE / f'PRIVATE_HOLDOUT_MATCHES_F{frame:06d}.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


def main():
    rows, static = [], []
    for frame in (152, 156, 160, 166, 171, 176, 181, 185):
        if frame not in M.A.OBSERVED_OPTICS:
            continue
        row = {'frame': frame, 'is_endpoint_fit_frame': frame in (156, 181),
               'is_held_fixed_anchor': frame == 166}
        for name, parameters, values in [('baseline', np.zeros(17), baseline_values(frame)),
                                         ('candidate', P, camera_values(frame))]:
            optics = M.project_car(M.A.OPTICS, parameters, frame, values)
            body = M.project_car(M.BODY, parameters, frame, values)
            box = np.r_[body.min(0), body.max(0)]
            row[name] = {'optics_rms_px': M.rms(optics - M.A.OBSERVED_OPTICS[frame]),
                         'body_bbox_error_px': (box - M.A.OBSERVED_BODY[frame]).tolist(),
                         'body_bbox_coordinate_rms_px': M.rms(box - M.A.OBSERVED_BODY[frame]),
                         'road_rms_px': M.rms(M.road(values) - M.A.OBSERVED_ROAD[frame]),
                         'camera_xyz_heading_pitch_roll': values.tolist()}
        rows.append(row)
    for frame in (160, 171, 176):
        matched = source_matches(frame)
        record = {k: v for k, v in matched.items() if k != 'matches'}
        for name, values in [('baseline', baseline_values(frame)), ('candidate', camera_values(frame))]:
            err = M.epipolar(matched['matches'], values)
            record[name] = {'epipolar_rms_px': M.rms(err),
                            'abs_p5_median_p95_px': np.percentile(abs(err), [5,50,95]).tolist()}
        static.append(record)
    epsilon = 1e-3
    physical = []
    for f in np.arange(143.825, 185.176, .125):
        position, yaw = M.car(P, f)
        def rear(t):
            p, y = M.car(P, t)
            return p + M.REAR @ M.rot(y)
        velocity = (rear(f+epsilon)-rear(f-epsilon)) / (2*epsilon/24)
        lateral = np.array([math.cos(yaw),math.sin(yaw),0.])
        yawr = (M.car(P,f+epsilon)[1]-M.car(P,f-epsilon)[1])/(2*epsilon/24)
        speed = np.linalg.norm(velocity)
        steer = []
        for point in M.OLD.S08_FRONT_CENTERS:
            dx,dy = point[0]-M.REAR[0],point[1]-M.REAR[1]
            steer.append(math.atan2(-yawr*dy,speed-yawr*dx))
        physical.append([f,position[2],float(velocity@lateral),speed,yawr,
                         speed*yawr,np.mean(steer),camera_values(f)[2]])
    v = np.array(physical)
    report = {'schema': 'S08_JOINT_STATIC_STRUCTURE_INDEPENDENT_HOLDOUTS',
              'status': 'READ_ONLY_NUMERIC_AND_PRIVATE_WIREFRAME_REVIEW',
              'source_of_candidate': 'JOINT_STATIC_CAMERA_TRIAL_02.json',
              'camera_offset_keys': [(f, value.tolist()) for f, value in KEYS],
              'rows': rows, 'temporal_static_source_holdouts': static,
              'physical_sample_range_with_shutter': [float(v[0,0]),float(v[-1,0])],
              'physical_ranges': {'car_z': [float(v[:,1].min()),float(v[:,1].max())],
                                  'rear_lateral_velocity_absolute_max_m_s': float(abs(v[:,2]).max()),
                                  'rear_speed_m_s': [float(v[:,3].min()),float(v[:,3].max())],
                                  'yaw_rate_rad_s': [float(v[:,4].min()),float(v[:,4].max())],
                                  'lateral_acceleration_m_s2': [float(v[:,5].min()),float(v[:,5].max())],
                                  'mean_steer_degrees': np.degrees([v[:,6].min(),v[:,6].max()]).tolist(),
                                  'camera_height_m': [float(v[:,7].min()),float(v[:,7].max())]},
              'native_pass': False, 'motion_pass': False}
    (HERE / 'JOINT_CAMERA_TEMPORAL_HOLDOUTS.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

    # Exact source crops with mathematical paint hulls and optical points.
    board = Image.new('RGB',(1500,1180),'#202020');draw = ImageDraw.Draw(board)
    for i,frame in enumerate((156,166,181)):
        im=Image.open(source_path(frame)).convert('RGB'); ink=ImageDraw.Draw(im)
        for name,params,values,color in [('baseline',np.zeros(17),baseline_values(frame),'magenta'),('candidate',P,camera_values(frame),'cyan')]:
            projected=M.project_car(M.BODY,params,frame,values)
            hull=projected[ConvexHull(projected).vertices]
            ink.line([tuple(x) for x in np.vstack([hull,hull[0]])],fill=color,width=2)
            pts=M.project_car(M.POINTS,params,frame,values)
            for j,(x,y) in enumerate(pts):
                ink.ellipse((x-4,y-4,x+4,y+4),outline=color,width=2)
        for j,(x,y) in enumerate(M.OBS[frame]):
            ink.line((x-5,y,x+5,y),fill='yellow',width=2);ink.line((x,y-5,x,y+5),fill='yellow',width=2)
        crop=im.crop((100,740,900,1360)).resize((750,581))
        board.paste(crop,(i%2*750,18+i//2*590))
        draw.text((i%2*750+4,i//2*590+3),f'Source F{frame}: magenta F baseline, cyan trial 2, yellow observations. Numerical projection only.',fill='white')
    board.save(HERE/'PRIVATE_TRIAL2_PAINT_HOLDOUT_OVERLAY.jpg',quality=94)


if __name__=='__main__':
    main()
