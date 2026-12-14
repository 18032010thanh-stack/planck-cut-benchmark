#!/usr/bin/env python3
"""Actual Q PNG/receipt audit and read-only image measurements; no Blender.

Reference witnesses are private evidence, never production textures. This
probe only reads existing renders/images and produces numbers and an optional
scientific profile chart. It does not create a candidate sky or call a renderer.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import zipfile

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
from scipy.signal import find_peaks, peak_widths


FRAMES = (300, 309, 329)
SUN_CENTRES = {300: (480., 572.), 309: (570., 700.)}
RUN = '49183610489'
COMMIT = '6682b411b5e07eb15c18cf05691506623e4081b4'
REFERENCE_SHA = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
UPPER = (80, 24, 1000, 250)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def array_sha(array):
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def roi(array, rect):
    k = np.array([array.shape[1]/1080., array.shape[0]/1920.]*2)
    x0, y0, x1, y1 = np.rint(np.asarray(rect)*k).astype(int)
    return array[y0:y1, x0:x1]


def stats(array):
    a = np.asarray(array).reshape(-1, 3).astype(float)
    return {'median_RGB8': np.median(a, axis=0).tolist(),
            'p10_RGB8': np.percentile(a, 10, axis=0).tolist(),
            'p90_RGB8': np.percentile(a, 90, axis=0).tolist()}


def archive_check(folder, required_names):
    integrity_path = folder/'DOWNLOAD_INTEGRITY.json'
    receipt = json.loads(integrity_path.read_text())
    archive = Path(receipt['archive_path'])
    assert archive.exists() and sha(archive) == receipt['archive_sha256']
    assert archive.stat().st_size == receipt['archive_bytes']
    assert receipt['github_digest_matched'] and receipt['archive_size_matched']
    members = {row['file']: row for row in receipt['members']}
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for name in required_names:
            data = (folder/name).read_bytes()
            assert hashlib.sha256(data).hexdigest() == members[name]['sha256']
            assert z.read(name) == data
    return {'artifact': receipt['artifact_name'], 'archive_sha256': sha(archive),
            'archive_bytes': archive.stat().st_size, 'CRC_rechecked': True,
            'github_digest_match_from_download_receipt': True,
            'selected_extracted_members_exact': required_names,
            'download_receipt_sha256': sha(integrity_path)}


def horizontal_solar_profile(image, center):
    """Observed display samples; not optical depth or a geometric sun radius."""
    x, y = center
    scale = np.array([image.shape[1]/1080., image.shape[0]/1920.])
    offsets = np.arange(-200., 201.)
    rows = np.arange(-4., 5.)
    xx, yy = np.meshgrid(x+offsets, y+rows)
    native_x = xx*scale[0]-.5*(1.-scale[0])
    native_y = yy*scale[1]-.5*(1.-scale[1])
    sampled = np.stack([map_coordinates(image[..., k].astype(float),
                         [native_y, native_x], order=1, mode='nearest')
                        for k in range(3)], axis=-1)
    profile = np.median(sampled, axis=0)
    blue = gaussian_filter1d(profile[:, 2], 1.5, mode='nearest')
    tail = np.abs(offsets) >= 150.
    baseline = float(np.median(blue[tail]))
    central = np.flatnonzero(np.abs(offsets) <= 20.)
    peak = int(central[np.argmax(blue[central])])
    level = baseline+(float(blue[peak])-baseline)*.5
    left, right = peak, peak
    while left > 0 and blue[left] >= level:
        left -= 1
    while right < len(blue)-1 and blue[right] >= level:
        right += 1
    def cross(i, j):
        return float(offsets[i]+(level-blue[i])/(blue[j]-blue[i])*(offsets[j]-offsets[i]))
    edges = [cross(left, left+1), cross(right-1, right)]
    return {'source_coordinate_centre': list(center),
            'profile_strip_height_source_px': 9,
            'offset_source_px': offsets.tolist(), 'median_display_RGB8': profile.tolist(),
            'blue_tail_median_at_abs_offset_150_200': baseline,
            'blue_central_peak_after_1_5px_smoothing': float(blue[peak]),
            'blue_excess_half_height': level,
            'half_excess_edges_source_px': edges,
            'blue_excess_FWHM_source_px': edges[1]-edges[0],
            'definition_limit': 'Horizontal display-blue excess relative to two same-row outer tails; not radiance, tau, or physical solar-disc diameter'}


def late_cross_profiles(image):
    """Common-resolution cross-streak measurements on existing image pixels."""
    # Both inputs must use the actual Q 720x1280 sampling.
    assert image.shape[:2] == (1280, 720)
    luma = image.astype(float)@np.array((.2126, .7152, .0722))
    detail = luma-gaussian_filter(luma, 16., mode='reflect')
    detail = gaussian_filter(detail, 1.2, mode='reflect')
    theta = math.radians(-16.7)
    normal = np.array([-math.sin(theta), math.cos(theta)])
    t = np.arange(-130., 130.001, .5)
    widths, prominences, spacings = [], [], []
    records = []
    for x in np.linspace(160., 920., 9):
        xy = np.array([x, 137.])[None, :]+t[:, None]*normal
        keep = ((xy[:, 0] >= UPPER[0]) & (xy[:, 0] < UPPER[2])
                & (xy[:, 1] >= UPPER[1]+4) & (xy[:, 1] < UPPER[3]-4))
        xy, ts = xy[keep], t[keep]
        values = map_coordinates(detail, [xy[:, 1]*2/3, xy[:, 0]*2/3],
                                 order=1, mode='nearest')
        row = {'centre_source_px': [float(x), 137.], 'signs': []}
        for sign in (1., -1.):
            indices, props = find_peaks(sign*values, prominence=1.0, distance=4)
            pw = peak_widths(sign*values, indices, rel_height=.5)[0]*.5
            widths.extend(pw.tolist()); prominences.extend(props['prominences'].tolist())
            if len(indices) > 1:
                spacings.extend(np.diff(ts[indices]).tolist())
            row['signs'].append({'bright_if_1_dark_if_minus1': sign,
                                 'peak_offsets_source_px': ts[indices].tolist(),
                                 'half_prominence_widths_source_px': pw.tolist(),
                                 'prominence_RGB8_luma': props['prominences'].tolist()})
        records.append(row)
    return {'tangent_degrees_image_y_down': -16.7,
            'rectangle_source_px': list(UPPER), 'common_resolution': [720, 1280],
            'minimum_prominence_RGB8_luma': 1., 'sample_step_source_px': .5,
            'profile_count': 9, 'feature_count_both_signs': len(widths),
            'half_prominence_width_p10_p50_p90_source_px': np.percentile(widths, [10, 50, 90]).tolist(),
            'prominence_p10_p50_p90_RGB8_luma': np.percentile(prominences, [10, 50, 90]).tolist(),
            'same_sign_spacing_p10_p50_p90_source_px': np.percentile(spacings, [10, 50, 90]).tolist(),
            'profiles': records,
            'limits': 'Descriptive signed-luma feature widths at fixed common smoothing and prominence; not a segmentation or exact physical cloud thickness'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[3])
    p.add_argument('--evidence', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--chart', type=Path)
    args = p.parse_args()
    sys.path.insert(0, str(args.repo))
    from car_references.video01 import layered_cloud_refinement as cloud
    old_path = args.repo/'car_references/qa/V01_R12F_S16_SKY_PIPELINE_AUDIT.json'
    old = json.loads(old_path.read_text())
    assert old['reference_sha256'] == REFERENCE_SHA
    witnesses = {row['frame']: row for row in old['frames']}
    descriptor = load_module(args.repo/'car_references/qa/probes/audit_r12f_s16_sky_pipeline.py',
                             'coastal_actual_old_descriptor').morphology
    result = {'schema': 'V01_R12Q_COASTAL_ACTUAL_AUDIT_R01',
              'scope': 'Existing GitHub PNGs/receipts, exact private source witnesses, pure measurements; no Blender or candidate render',
              'probe_sha256': sha(__file__), 'run_id': RUN, 'git_sha': COMMIT,
              'reference_sha256': REFERENCE_SHA,
              'inherited_source_decode_audit_sha256': sha(old_path),
              'source_witness_revalidation': 'PNG hash and decoded RGB hash must both equal the previously independently decoded exact frame',
              'visual_pass': False, 'motion_pass': False,
              'physical_camera_or_lighting_changed': False, 'frames': []}
    expected_modules = {'coastal_atmosphere.py': sha(args.repo/'car_references/video01/coastal_atmosphere.py'),
                        'layered_cloud_refinement.py': sha(args.repo/'car_references/video01/layered_cloud_refinement.py'),
                        'coastal_palette.py': sha(args.repo/'car_references/video01/coastal_palette.py'),
                        'beach_camera_refinement.py': sha(args.repo/'car_references/video01/beach_camera_refinement.py')}
    result['source_modules_read'] = expected_modules
    for frame in FRAMES:
        receipts = next(args.evidence.glob(f'car-receipts-*-{frame:06d}-{frame:06d}'))
        frames = next(args.evidence.glob(f'car-frames-*-{frame:06d}-{frame:06d}'))
        receipt_path = receipts/'frame_records.json'
        record = json.loads(receipt_path.read_text())[0]
        assert record['frame_zero_based'] == frame and record['fps'] == 24
        assert record['source']['git_sha'] == COMMIT and record['source']['run_id'] == RUN
        path = frames/f'frame_{frame:06d}.png'
        assert sha(path) == record['sha256']
        source_path = Path(witnesses[frame]['source_file'])
        source = np.asarray(Image.open(source_path).convert('RGB'))
        native = np.asarray(Image.open(path).convert('RGB'))
        assert source.shape == (1920, 1080, 3) and native.shape == (1280, 720, 3)
        assert sha(source_path) == witnesses[frame]['source_png_sha256']
        assert array_sha(source) == witnesses[frame]['source_decoded_RGB_sha256']
        atmosphere = record['builder_metadata']['coastal_atmosphere']
        layers = atmosphere['cloud_layer_provenance']
        assert atmosphere['module_sha256'] == expected_modules['coastal_atmosphere.py']
        assert layers['module_sha256'] == expected_modules['layered_cloud_refinement.py']
        assert layers['recipe_sha256'] == cloud.RECIPE_SHA256
        snapshot = record['scene_snapshot']
        native_images = []
        for key in ('high_image', 'low_image'):
            im = layers[key]
            ri = next(x for x in snapshot['generated_image_reopen']['images']
                      if x['name'] == im['native_image'])
            assert ri['decoded_pixels_exact'] and ri['packed_payloads_exact']
            assert im['colorspace'] == 'Non-Color' and im['alpha_mode'] == 'STRAIGHT'
            native_images.append({k: im[k] for k in ('native_image', 'dimensions', 'colorspace',
                                  'alpha_mode', 'encoded_RGBA8_sha256', 'packed_image_sha256')}
                                 | {'reopen_decoded_float32_sha256': ri['decoded_float32_sha256'],
                                    'decoded_pixels_exact': True, 'packed_payloads_exact': True})
        source_native = np.asarray(Image.fromarray(source).resize((720, 1280), Image.Resampling.LANCZOS))
        rois = []
        for rect in ([80, 24, 1000, 250], [500, 842, 580, 859], [500, 892, 580, 909]):
            rois.append({'rectangle_source_px': list(rect), 'source': stats(roi(source, rect)),
                         'native': stats(roi(native, rect))})
        row = {'frame': frame, 'timestamp_seconds': frame/24,
               'native_png_sha256': sha(path), 'native_path': str(path),
               'source_png_sha256': sha(source_path), 'source_RGB_sha256': array_sha(source),
               'source_path': str(source_path), 'receipt_sha256': sha(receipt_path),
               'archive_checks': [archive_check(receipts, ['frame_records.json', 'job_receipt.json']),
                                  archive_check(frames, [path.name])],
               'dimensions': [record['width'], record['height']], 'fps': record['fps'],
               'engine': record['engine'], 'samples': record['samples'], 'device': record['device'],
               'camera': record['camera'], 'glare_isolation': atmosphere['glare_isolation'],
               'native_generated_images': native_images,
               'native_snapshot_sha256': snapshot['sha256'],
               'source_asset': layers['low_image']['source'], 'ROIs': rois,
               'upper_morphology': {'rectangle_source_px': list(UPPER), 'common_resolution': [720, 1280],
                                    'source': descriptor(source_native, UPPER),
                                    'native': descriptor(native, UPPER)},
               'limits': 'Three actual stills only; frame-independent packing does not prove motion or final 1080 detail'}
        if frame in SUN_CENTRES:
            row['solar_profile'] = {'observed_source_centre': list(SUN_CENTRES[frame]),
                                    'fitted_native_centre': atmosphere['fitted_native_pixel'],
                                    'source': horizontal_solar_profile(source, SUN_CENTRES[frame]),
                                    'native': horizontal_solar_profile(native, SUN_CENTRES[frame])}
        if frame == 329:
            row['late_profile_features'] = {'source': late_cross_profiles(source_native),
                                            'native': late_cross_profiles(native)}
        result['frames'].append(row)
    recipes = np.asarray(cloud.FILAMENTS)
    dv = np.diff(recipes[:, 1])
    result['analytic_recipe_spacing'] = {
        'filament_count': len(recipes), 'same_number_of_side_branches_per_filament': 2,
        'V_centre_deltas_min_median_max_over_H': [float(dv.min()), float(np.median(dv)), float(dv.max())],
        'V_centre_delta_coefficient_of_variation': float(dv.std()/dv.mean()),
        'V_order_strictly_increasing': bool((dv > 0).all()),
        'core_sigma_min_median_max_over_H': np.percentile(recipes[:, 3], [0, 50, 100]).tolist(),
        'branch_base_separation_over_H': .025,
        'interpretation': 'Regular world-field construction contributes repeated groups; a global tensor descriptor cannot certify natural morphology'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.chart:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
        for ax, row in zip(axes, result['frames'][:2]):
            for key, color in [('source', '#ce6b16'), ('native', '#26769c')]:
                p = row['solar_profile'][key]
                ax.plot(p['offset_source_px'], np.asarray(p['median_display_RGB8'])[:, 2],
                        color=color, label=f'{key}: half-excess width {p["blue_excess_FWHM_source_px"]:.1f} px')
                ax.axhline(p['blue_tail_median_at_abs_offset_150_200'], color=color, ls=':', lw=.8)
            ax.set_title(f'F{row["frame"]} / {row["timestamp_seconds"]:.3f}s')
            ax.set_xlabel('Horizontal offset from observed sun centre (1080-source pixels)')
            ax.grid(alpha=.18); ax.legend(fontsize=8)
        axes[0].set_ylabel('Display blue channel (RGB8), median of 9-pixel strip')
        fig.suptitle('Actual source versus Q: localized glow and same-row baseline\nImage measurements only; not solar diameter, scene-linear radiance, or a simulated render')
        fig.tight_layout()
        args.chart.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(args.chart, dpi=160)
        plt.close(fig)
        result['solar_profile_chart'] = {'path': str(args.chart), 'sha256': sha(args.chart)}
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps({'output': str(args.output), 'sha256': sha(args.output),
                      'frames': FRAMES, 'no_Blender_called': True,
                      'visual_pass': False, 'motion_pass': False}, indent=2))


if __name__ == '__main__':
    main()
