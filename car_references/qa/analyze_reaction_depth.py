"""Offline analysis of four GitHub-native, matched-ray S24 depth captures.

This program never opens Blender and never uses reference-video pixels. Ratios
are measured in linear RGB before the display transform. A single seed gives
descriptive spatial distributions, not a Monte Carlo confidence interval.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np

from car_references.qa.clean_paint_r12.analyze_native_components import (
    decode_float32, ffmpeg_identity, probe_contract, rgb,
)

SCHEMA = 'V01_REACTION_HAZE_MATCHED_RAY_DEPTH_PROBE_01'
TAGS = ('smoke_off_A', 'smoke_off_B', 'smoke_on_A', 'smoke_on_B')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True,
        separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def stats(a):
    a = np.asarray(a, dtype=np.float64).ravel()
    if not a.size:
        return {'count': 0}
    if not np.all(np.isfinite(a)):
        raise ValueError('Nonfinite measurement; no silent replacement allowed')
    return {'count': int(a.size), 'min': float(a.min()), 'max': float(a.max()),
        'mean': float(a.mean()), 'quantiles_p01_p05_p50_p95_p99':
        np.quantile(a, [.01, .05, .5, .95, .99]).tolist()}


def polygon_mask(corners, width, height, edge_distance):
    """Pixel centers inside a convex projected quad, with signed edge margin."""
    p = np.asarray(corners, dtype=float)
    if p.shape != (4, 2) or not np.isfinite(p).all():
        raise ValueError('Expected one finite native-projected quadrilateral')
    y, x = np.mgrid[:height, :width]
    centers = np.stack((x + .5, y + .5), axis=-1)
    twice_area = np.sum(p[:, 0] * np.roll(p[:, 1], -1)
                        - p[:, 1] * np.roll(p[:, 0], -1))
    if abs(twice_area) < 1e-6:
        raise ValueError('Degenerate projected chart')
    orientation = np.sign(twice_area)
    mask = np.ones((height, width), dtype=bool)
    for start, end in zip(p, np.roll(p, -1, axis=0)):
        edge = end - start
        length = np.linalg.norm(edge)
        if length < 1e-6:
            raise ValueError('Zero projected edge length')
        relative = centers - start
        distance = orientation * (edge[0] * relative[:, :, 1]
                                  - edge[1] * relative[:, :, 0]) / length
        mask &= distance >= edge_distance
    return mask


def analyze(receipt_path, plan_path, expected_receipt_sha, expected_source,
            expected_run, output_dir, allow_isolation_anomaly=False):
    receipt_path = Path(receipt_path)
    plan_path = Path(plan_path)
    output_dir = Path(output_dir)
    if sha(receipt_path) != expected_receipt_sha:
        raise ValueError('Probe receipt does not match verified artifact bytes')
    receipt = json.loads(receipt_path.read_text())
    plan = json.loads(plan_path.read_text())
    identity = dict(plan)
    plan_id = identity.pop('plan_id')
    if digest(identity) != plan_id:
        raise ValueError('Plan identity hash mismatch')
    if (receipt['schema'] != SCHEMA or receipt['plan_id'] != plan_id
        or receipt['git_sha'] != expected_source or plan['git_sha'] != expected_source
        or str(receipt['run_id']) != str(expected_run)):
        raise ValueError('Mixed source, run, schema, or plan')
    frame = receipt['frame_zero_based']
    if frame not in (534, 546, 558) or frame not in plan['request']['frames']:
        raise ValueError('Unexpected frame')
    jobs = [j for j in plan['jobs'] if j['id'] == receipt['job_id']]
    if len(jobs) != 1 or jobs[0]['frames'] != [frame]:
        raise ValueError('Unplanned native chart job')
    if (not receipt['diagnostic_only'] or receipt['production_frame']
        or receipt['characters_included'] or receipt['source_pixels_used']
        or not receipt['production_restored']
        or not receipt['temporary_settings_readback_preserved']
        or receipt['original_scene_fingerprint'] != receipt['restored_scene_fingerprint']
        or receipt['expected_restored_settings'] != receipt['actual_restored_settings']):
        raise ValueError('Native diagnostic isolation/restore evidence failed')
    profile = receipt['profile']
    if (profile['dimensions'] != [360, 640] or profile['samples'] != 64
        or profile['adaptive_sampling'] or profile['denoising']
        or not profile['full_frame'] or profile['crop_to_border']
        or profile['seed'] != 19000 + frame):
        raise ValueError('Changed native diagnostic profile')
    if (receipt['levels_scene_linear'] != [.02, .8]
        or not receipt['same_ray_swapped_colors'] or len(receipt['chart']) != 16):
        raise ValueError('Changed matched chart contract')
    records = {r['tag']: r for r in receipt['renders']}
    if set(records) != set(TAGS) or len(receipt['renders']) != 4:
        raise ValueError('Four unique matched native captures required')
    contract = probe_contract()
    decoded = {}
    file_proofs = []
    with tempfile.TemporaryDirectory(prefix='r12r_linear_') as temp:
        for tag in TAGS:
            r = records[tag]
            path = receipt_path.parent / r['linear_file']
            display = receipt_path.parent / r['display_file']
            if path.name != tag + '_linear.exr' or display.name != tag + '_display.png':
                raise ValueError('Unexpected capture path')
            if sha(path) != r['linear_sha256'] or path.stat().st_size != r['linear_bytes']:
                raise ValueError('Native EXR bytes/hash mismatch')
            if sha(display) != r['display_sha256']:
                raise ValueError('Native display PNG hash mismatch')
            header = contract.read_exr_header(path)
            contract.validate_capture_exr_header(header, (360, 640))
            if header != r['linear_exr_header']:
                raise ValueError('Native EXR header differs from receipt')
            planes, proof = decode_float32(path, (360, 640), Path(temp) / (tag + '.raw'))
            if not np.isfinite(planes).all() or np.max(np.abs(planes[3] - 1)) > 1e-6:
                raise ValueError('Nonfinite capture or nonopaque alpha')
            decoded[tag] = rgb(planes).astype(np.float64)
            del planes
            file_proofs.append({'tag': tag, 'linear_sha256': r['linear_sha256'],
                'display_sha256': r['display_sha256'], 'header': header,
                'decoded_sha256': proof['decoded_sha256'],
                'decoded_bytes': proof['decoded_bytes'],
                'decoded_plane_order': proof['decoded_plane_order']})

    off_a, off_b, on_a, on_b = (decoded[t] for t in TAGS)
    denominator = off_a - off_b
    numerator = on_a - on_b
    off_mean = (off_a + off_b) / 2
    on_mean = (on_a + on_b) / 2
    chart_core = np.zeros((640, 360), dtype=bool)
    expanded = np.zeros_like(chart_core)
    rows = []
    bands = {i: [] for i in range(4)}
    for chart in receipt['chart']:
        if not chart['camera_only'] or chart['light_sampling'] != 'NONE':
            raise ValueError('Chart can affect scene lighting')
        core = polygon_mask(chart['pixel_corners_top_left'], 360, 640, 2.5)
        expanded |= polygon_mask(chart['pixel_corners_top_left'], 360, 640, -4.)
        if core.sum() < 20 or np.any(core & chart_core):
            raise ValueError('Too few independent interior pixels or overlapping cells')
        chart_core |= core
        expected_sign = -1 if chart['material_group'] == 0 else 1
        values_d = denominator[core]
        if np.any(values_d * expected_sign < .25):
            raise ValueError('Weak/wrong-sign chart contrast; do not divide it')
        transmission = numerator[core] / values_d
        intercept = on_mean[core] - transmission * off_mean[core]
        bands[chart['band']].append(transmission)
        row = {key: chart[key] for key in ('band', 'cell', 'world_height', 'material_group')}
        row.update({'interior_pixels': int(core.sum()),
            'normalized_smoke_off_contrast_per_RGB':
                {c: stats(np.abs(values_d[:, i]) / .78) for i, c in enumerate('RGB')},
            'transmission_per_RGB': {c: stats(transmission[:, i]) for i, c in enumerate('RGB')},
            'affine_offset_including_original_vignette_per_RGB':
                {c: stats(intercept[:, i]) for i, c in enumerate('RGB')},
            'unclamped_below_zero_values': int((transmission < 0).sum()),
            'unclamped_above_one_values': int((transmission > 1).sum())})
        rows.append(row)
    outside = ~expanded
    leakage = {
        'outside_expanded_chart_pixels': int(outside.sum()),
        'smoke_off_A_minus_B_max_abs_RGB': float(np.max(np.abs(denominator[outside]))),
        'smoke_on_A_minus_B_max_abs_RGB': float(np.max(np.abs(numerator[outside]))),
        'smoke_off_pixels_exceeding_1e_5': int(np.count_nonzero(np.max(np.abs(denominator[outside]), axis=1) > 1e-5)),
        'smoke_on_pixels_exceeding_1e_5': int(np.count_nonzero(np.max(np.abs(numerator[outside]), axis=1) > 1e-5)),
        'strict_max_abs_RGB_threshold': 1e-5,
    }
    isolation_pass = max(leakage['smoke_off_A_minus_B_max_abs_RGB'],
                         leakage['smoke_on_A_minus_B_max_abs_RGB']) <= 1e-5
    leakage['strict_isolation_pass'] = isolation_pass
    if not isolation_pass and not allow_isolation_anomaly:
        raise ValueError('Swapping camera-only chart colors changed non-chart pixels: ' + json.dumps(leakage))
    band_rows = []
    for band, values in bands.items():
        values = np.concatenate(values, axis=0)
        band_rows.append({'band': band, 'world_height': receipt['probe_heights_world_z'][band],
            'interior_pixels': int(len(values)),
            'transmission_per_RGB': {c: stats(values[:, i]) for i, c in enumerate('RGB')},
            'max_per_pixel_RGB_spread': float(np.max(np.ptp(values, axis=1)))})
    result = {'schema': 'V01_R12R_OFFLINE_MATCHED_RAY_ANALYSIS_01',
        'frame_zero_based': frame, 'source_sha': expected_source, 'run_id': expected_run,
        'plan_id': plan_id, 'receipt_sha256': expected_receipt_sha,
        'processor_sha256': sha(__file__), 'decoder_sha256': sha(Path(__file__).parent /
            'clean_paint_r12/analyze_native_components.py'),
        'ffmpeg': ffmpeg_identity('ffmpeg'), 'native_capture_proofs': file_proofs,
        'production_restore_receipt_pass': True, 'same_ray_camera_only_isolation': leakage,
        'exploratory_after_isolation_failure_explicitly_requested': bool(allow_isolation_anomaly and not isolation_pass),
        'formula': 'T_RGB = (smoke_on_A - smoke_on_B) / (smoke_off_A - smoke_off_B)',
        'pixel_selection': 'Native projected quad interiors; pixel centers 2.5 px from all four edges; no reference masks',
        'minimum_signed_denominator': .25, 'no_clamping': True,
        'bands': band_rows, 'cells': rows,
        'limits': ['Single native random seed; spatial quantiles are not confidence intervals.',
            'Sparse off-chart A/B differences remain an unresolved isolation anomaly when strict_isolation_pass is false; their cause and effect on chart contrast have not been established.',
            'Four finite-height strips span 14 cm at world Y=-0.3; they do not measure an entire actor silhouette.',
            'Ratio cancels original camera vignette multiplication; reported affine offset includes vignette additive contribution.',
            'Source-video actor transmission has not been numerically recovered; these values alone imply no similarity pass.',
            'Diagnostic charts are excluded from production and all final assemblies.'],
        'status': ('ACTUAL_LINEAR_TRANSMISSION_MEASURED_NO_VISUAL_ACCEPTANCE' if isolation_pass else
                   'EXPLORATORY_LINEAR_TRANSMISSION_WITH_OFF_CHART_ANOMALY'),
        'visual_pass': False, 'motion_pass': False, 'whole_video_qa_rounds_added': 0}
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / f'F{frame:06d}_LINEAR_DEPTH_ANALYSIS.json'
    destination.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    return result, destination


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--receipt', type=Path, required=True)
    p.add_argument('--plan', type=Path, required=True)
    p.add_argument('--receipt-sha256', required=True)
    p.add_argument('--source', required=True)
    p.add_argument('--run', type=int, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    p.add_argument('--exploratory-after-isolation-failure', action='store_true',
        help='Preserve the failed isolation flag and output exploratory ratios; never relax hash/header/finite/contrast validation')
    args = p.parse_args()
    r, path = analyze(args.receipt, args.plan, args.receipt_sha256,
        args.source, args.run, args.output_dir, args.exploratory_after_isolation_failure)
    print(json.dumps({'frame': r['frame_zero_based'], 'status': r['status'],
        'bands': [{'world_height': b['world_height'], 'pixels': b['interior_pixels'],
            'median_T_RGB': [b['transmission_per_RGB'][c]['quantiles_p01_p05_p50_p95_p99'][2]
                             for c in 'RGB']} for b in r['bands']],
        'analysis': str(path)}))


if __name__ == '__main__':
    main()
