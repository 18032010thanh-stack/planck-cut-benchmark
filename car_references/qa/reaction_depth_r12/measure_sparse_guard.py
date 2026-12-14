"""Offline R12R chart guard investigation; never changes the production guard.

Exact artifact locks and all basic numeric/isolation checks remain mandatory.
The original 1e-5 isolation test is reported verbatim, including a failure.
Any chart ratio is exploratory when that guard fails. No Blender import/render.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np

from car_references.qa.analyze_reaction_depth import polygon_mask, stats
from car_references.qa.clean_paint_r12.analyze_native_components import (
    decode_float32, ffmpeg_identity, probe_contract, rgb,
)

HERE = Path(__file__).resolve().parent
TAGS = ('smoke_off_A', 'smoke_off_B', 'smoke_on_A', 'smoke_on_B')
THRESHOLDS = (0., 1e-8, 1e-7, 1e-6, 1e-5, 1e-4, 1e-3, .01, .1)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True,
        separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def point_quad_distance(point, quad):
    """Euclidean distance from an exterior pixel center to a convex quad."""
    q = np.asarray(quad, dtype=float)
    answer = float('inf')
    for a, b in zip(q, np.roll(q, -1, axis=0)):
        edge = b-a
        t = np.clip(np.dot(point-a, edge)/np.dot(edge, edge), 0., 1.)
        answer = min(answer, float(np.linalg.norm(point-a-t*edge)))
    return answer


def describe_difference(a, b, outside, cells):
    d = a-b
    magnitude = np.max(np.abs(d), axis=2)
    values = magnitude[outside]
    ys, xs = np.where(outside & (magnitude > 0))
    order = np.argsort(-magnitude[ys, xs])
    locations = []
    for k in order:
        x, y = int(xs[k]), int(ys[k])
        channel = int(np.argmax(np.abs(d[y, x])))
        spacing = abs(float(np.spacing(np.float32(a[y, x, channel]))))
        locations.append({'xy': [x, y], 'max_abs_RGB': float(magnitude[y, x]),
            'signed_RGB': d[y, x].tolist(), 'A_RGB': a[y, x].tolist(),
            'B_RGB': b[y, x].tolist(),
            'maximum_channel_float32_ULP_steps': float(magnitude[y, x]/spacing),
            'distance_to_nearest_projected_chart_px': min(point_quad_distance(
                np.array([x+.5, y+.5]), c['pixel_corners_top_left']) for c in cells)})
    out = {'outside_expanded_chart_pixels': int(outside.sum()),
        'exactly_identical_pixels': int(np.count_nonzero(values == 0)),
        'fraction_exactly_identical': float(np.mean(values == 0)),
        'max_abs_RGB': float(values.max()), 'mean_abs_RGB_max_per_pixel': float(values.mean()),
        'rms_abs_RGB_max_per_pixel': float(np.sqrt(np.mean(values**2))),
        'counts_above': {str(t): int(np.count_nonzero(values > t)) for t in THRESHOLDS},
        'strict_original_threshold': 1e-5,
        'strict_original_guard_pass': bool(values.max() <= 1e-5),
        'nonzero_locations': locations}
    if locations:
        out['nonzero_bbox_xyxy'] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    return out


def inspect(receipt_path, lock, expected_source, expected_run):
    if sha(receipt_path) != lock['receipt_sha256']:
        raise ValueError('Locked receipt bytes differ')
    receipt = json.loads(receipt_path.read_text())
    plan_path = receipt_path.parents[2]/'car_render_plan.json'
    plan = json.loads(plan_path.read_text())
    identity = dict(plan); plan_id = identity.pop('plan_id')
    if digest(identity) != plan_id or plan_id != receipt['plan_id']:
        raise ValueError('Plan digest/identity differs')
    if receipt['schema'] != 'V01_REACTION_HAZE_MATCHED_RAY_DEPTH_PROBE_01':
        raise ValueError('Wrong diagnostic schema')
    if (receipt['git_sha'] != expected_source or plan['git_sha'] != expected_source
            or str(receipt['run_id']) != str(expected_run)):
        raise ValueError('Wrong source/run')
    frame = receipt['frame_zero_based']
    if frame != lock['frame'] or frame not in (534, 546, 558):
        raise ValueError('Unexpected frame')
    jobs = [j for j in plan['jobs'] if j['id'] == receipt['job_id']]
    if len(jobs) != 1 or jobs[0]['frames'] != [frame]:
        raise ValueError('Unplanned capture')
    if (not receipt['diagnostic_only'] or receipt['production_frame']
            or receipt['characters_included'] or receipt['source_pixels_used']
            or not receipt['production_restored']
            or not receipt['temporary_settings_readback_preserved']
            or receipt['original_scene_fingerprint'] != receipt['restored_scene_fingerprint']
            or receipt['expected_restored_settings'] != receipt['actual_restored_settings']):
        raise ValueError('Isolation/restoration receipt differs')
    profile = receipt['profile']
    if (profile['dimensions'] != [360, 640] or profile['samples'] != 64
            or profile['adaptive_sampling'] or profile['denoising']
            or profile['seed'] != 19000+frame or not profile['full_frame']
            or profile['crop_to_border']):
        raise ValueError('Changed diagnostic profile')
    if (receipt['levels_scene_linear'] != [.02, .8]
            or not receipt['same_ray_swapped_colors'] or len(receipt['chart']) != 16):
        raise ValueError('Changed chart')
    records = {r['tag']: r for r in receipt['renders']}
    if set(records) != set(TAGS) or len(receipt['renders']) != 4:
        raise ValueError('Missing or duplicate capture')
    contract = probe_contract(); images = {}; proofs = []
    with tempfile.TemporaryDirectory(prefix='r12r_guard_') as temp:
        for tag in TAGS:
            r = records[tag]; path = receipt_path.parent/r['linear_file']
            display = receipt_path.parent/r['display_file']
            if path.name != tag+'_linear.exr' or display.name != tag+'_display.png':
                raise ValueError('Unexpected path')
            if sha(path) != r['linear_sha256'] or path.stat().st_size != r['linear_bytes']:
                raise ValueError('EXR hash/bytes differ')
            if sha(display) != r['display_sha256']:
                raise ValueError('PNG hash differs')
            header = contract.read_exr_header(path)
            contract.validate_capture_exr_header(header, (360, 640))
            if header != r['linear_exr_header']:
                raise ValueError('EXR header differs')
            planes, proof = decode_float32(path, (360, 640), Path(temp)/(tag+'.raw'))
            if not np.isfinite(planes).all() or np.max(abs(planes[3]-1)) > 1e-6:
                raise ValueError('Nonfinite or nonopaque actual EXR')
            images[tag] = rgb(planes).astype(np.float64)
            del planes
            proofs.append({'tag': tag, 'linear_sha256': r['linear_sha256'],
                'display_sha256': r['display_sha256'],
                'decoded_sha256': proof['decoded_sha256'],
                'decoded_bytes': proof['decoded_bytes']})
    denominator = images['smoke_off_A']-images['smoke_off_B']
    numerator = images['smoke_on_A']-images['smoke_on_B']
    expanded = np.zeros((640, 360), bool); cores = expanded.copy()
    band_values = {b: [] for b in range(4)}; min_contrast = float('inf')
    for cell in receipt['chart']:
        if not cell['camera_only'] or cell['light_sampling'] != 'NONE':
            raise ValueError('Changed chart visibility/light sampling')
        core = polygon_mask(cell['pixel_corners_top_left'], 360, 640, 2.5)
        expanded |= polygon_mask(cell['pixel_corners_top_left'], 360, 640, -4.)
        if core.sum() < 20 or np.any(core & cores):
            raise ValueError('Invalid or overlapping native core')
        cores |= core
        sign = -1 if cell['material_group'] == 0 else 1
        if np.min(sign*denominator[core]) < .25:
            raise ValueError('Weak/wrong-sign denominator')
        min_contrast = min(min_contrast, float(np.min(abs(denominator[core]))))
        band_values[cell['band']].append(numerator[core]/denominator[core])
    differences = {state: describe_difference(images['smoke_'+state+'_A'],
        images['smoke_'+state+'_B'], ~expanded, receipt['chart']) for state in ('off', 'on')}
    e_off = differences['off']['max_abs_RGB']; e_on = differences['on']['max_abs_RGB']
    all_t = np.concatenate([v for b in band_values.values() for v in b])
    t_max = float(np.max(abs(all_t)))
    sensitivity = (e_on+t_max*e_off)/(min_contrast-e_off)
    return {'frame': frame, 'receipt_sha256': lock['receipt_sha256'], 'plan_id': plan_id,
        'native_file_proofs': proofs, 'hash_header_finite_alpha_restore_checks_pass': True,
        'original_strict_off_chart_guard_pass': all(d['strict_original_guard_pass'] for d in differences.values()),
        'outside_differences': differences, 'native_chart_core_pixels': int(cores.sum()),
        'minimum_abs_core_denominator_RGB': min_contrast,
        'observed_chart_core_minimum_T': float(all_t.min()),
        'observed_chart_core_maximum_T': float(all_t.max()),
        'observed_max_core_per_pixel_RGB_T_spread': float(np.max(np.ptp(all_t, axis=1))),
        'conditional_sensitivity_T_absolute': sensitivity,
        'conditional_sensitivity_definition': '(e_on + max(abs(T))*e_off)/(min(abs(D))-e_off), ONLY IF core errors were bounded by observed off-chart maxima; neither an established core bound nor a Monte Carlo confidence interval',
        'exploratory_bands': [{'band': b, 'world_height': receipt['probe_heights_world_z'][b],
            'interior_pixels': int(len(np.concatenate(values))),
            'T_RGB': {c: stats(np.concatenate(values)[:, i]) for i, c in enumerate('RGB')}}
            for b, values in band_values.items()],
        'status': 'EXPLORATORY_ACTUAL_LINEAR_RATIOS_WITH_ISOLATION_ANOMALY',
        'visual_pass': False, 'motion_pass': False, 'guard_threshold_changed': False}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--artifact-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    locks = json.loads((HERE/'CAPTURE_LOCKS.json').read_text())
    results = [inspect(args.artifact_root/item['receipt_relative_path'], item,
        locks['source_sha'], locks['run_id']) for item in locks['captures']]
    result = {'schema': 'V01_R12R_SPARSE_GUARD_INVESTIGATION_01',
        'source_sha': locks['source_sha'], 'run_id': locks['run_id'],
        'processor_sha256': sha(__file__), 'locks_sha256': sha(HERE/'CAPTURE_LOCKS.json'),
        'decoder_sha256': sha(HERE.parent/'clean_paint_r12/analyze_native_components.py'),
        'polygon_and_stats_helper_sha256': sha(HERE.parent/'analyze_reaction_depth.py'),
        'ffmpeg': ffmpeg_identity('ffmpeg'), 'frames': results,
        'local_blender_used': False, 'reference_pixels_used': False,
        'production_source_modified': False, 'original_guard_modified': False,
        'additional_qa_rounds_claimed': 0, 'causal_nondeterminism_proved': False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    for row in results:
        print(json.dumps({'frame': row['frame'], 'strict_guard_pass': row['original_strict_off_chart_guard_pass'],
            'difference_summary': {k: {p: v[p] for p in ('outside_expanded_chart_pixels',
                'exactly_identical_pixels', 'max_abs_RGB', 'counts_above')} for k, v in row['outside_differences'].items()},
            'minimum_denominator': row['minimum_abs_core_denominator_RGB'],
            'conditional_T_sensitivity': row['conditional_sensitivity_T_absolute']}))


if __name__ == '__main__':
    main()
