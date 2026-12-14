"""Offline analysis of the 26 same-render R12 clean-paint EXRs.

This program never imports bpy, invokes Blender, changes production files, or
applies a display transform.  FFmpeg is used only as an EXR FLOAT32 decoder.
The diagnostic fixture is an independently authored, tiny ZIP16 EXR, not a
render.  Actual scene conclusions require a captured native receipt.
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zlib

import numpy as np

HERE = Path(__file__).resolve().parent
SCHEMA = 'V01_R12_OFFLINE_NATIVE_PAINT_COMPONENT_ANALYSIS_R01'
PROBE_SCHEMA = 'V01_R12_SAME_RENDER_CLEAN_PAINT_COMPONENT_PROBE_R01'
PROBE_SHA = '8f5ef0dade3e0cd37d887a70a2071269b7f5d08fe6564d4356ae800231abcf56'
# Original captures keep their exact producer identity and original frame scope.
CAPTURE_PRODUCERS = {
    '3e2c51c8762f9e9fca93014fe8280516f360f8ede025dfd8dfb97f4d4f4902f9': (181, 290),
    PROBE_SHA: (181, 290, 515),
}
ASSET_SHA = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float64)
STEMS = (
    'combined_pre_compositor', 'noisy_image', 'denoising_normal_xyz',
    'denoising_albedo', 'normal_xyz', 'position_xyz',
    'diffuse_direct', 'diffuse_indirect', 'diffuse_color',
    'glossy_direct', 'glossy_indirect', 'glossy_color',
    'transmission_direct', 'transmission_indirect', 'transmission_color',
    'volume_direct', 'volume_indirect', 'emission',
    'environment_camera_background', 'lightgroup_world', 'lightgroup_sun',
    'lightgroup_other', 'sample_count_fraction', 'glare_input',
    'glare_output', 'paint_coverage',
)
SIDECARS = ('native_hood_normals_and_contact.json',
            'production_scene_fingerprint_payload.json',
            'native_clean_paint_graph.json', 'preparation.json')
FORMULA = ('DiffuseColor*(DiffuseDirect+DiffuseIndirect) + '
           'GlossyColor*(GlossyDirect+GlossyIndirect) + '
           'TransmissionColor*(TransmissionDirect+TransmissionIndirect) + '
           'VolumeDirect+VolumeIndirect+Emission+Environment')
LIMITS = [
    'Diagnostic statistics are not a visual pass or a reference-similarity score.',
    'Linear Rec.709 values are retained; no AgX, exposure, gamma, clipping, or alpha unpremultiply is applied.',
    'Glossy includes the base and coat together. It cannot independently identify coat energy.',
    'Light-group and BSDF components are separate marginal decompositions, never added or multiplied together.',
    'Environment is the directly visible background, not all WORLD illumination on paint.',
    'Noisy pass reconstruction is compared with Noisy Image, not treated as equal to denoised Combined.',
    'Position is the unfiltered first-sample hit; Normal is sample-averaged. Motion blur can separate that hit from the recorded central hood; the mask rejects off-surface points.',
    'Bright/low-chroma and SUN-aligned labels are explicit numerical candidates, not declarations that a highlight is wrong or legitimate.',
    'SUN alignment uses the recorded central camera/light transforms and the recorded Normal pass. It is not a BRDF-lobe fit.',
    'The capture receipt is self-describing; an optional externally verified receipt SHA anchors artifact identity.',
]


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True,
        separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def load_json(path):
    return json.loads(Path(path).read_text(),
        parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON: ' + value)))


def probe_contract():
    path = HERE / 'native_component_probe.py'
    if sha256(path) != PROBE_SHA:
        raise ValueError('Reviewed pure EXR-header contract changed; review the dependency before analysis')
    spec = importlib.util.spec_from_file_location('_r12_pure_exr_header_contract', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # bpy only exists inside native-only functions, never called here.
    return module


def primary_sources():
    index_path = HERE / 'analysis_primary' / 'SOURCE_INDEX.json'
    index = load_json(index_path)
    for row in index['files']:
        path = index_path.parent / row['file']
        if path.parent != index_path.parent or sha256(path) != row['sha256']:
            raise ValueError('Pinned primary-source file changed: ' + row['file'])
    return {'index_sha256': sha256(index_path), **index}


def validate_bundle(receipt_path, expected_receipt_sha=None):
    path = Path(receipt_path).resolve()
    actual_sha = sha256(path)
    if expected_receipt_sha and actual_sha != expected_receipt_sha:
        raise ValueError('Capture receipt SHA does not match the external artifact witness')
    receipt = load_json(path)
    if (receipt.get('schema') != PROBE_SCHEMA or receipt.get('frame') not in CAPTURE_PRODUCERS.get(receipt.get('module_sha256'), ())
            or receipt.get('blender_version') != [4, 3, 2]
            or receipt.get('status') != 'CAPTURED_NATIVE_COMPONENT_DATA_NOT_VISUAL_PASS'
            or receipt.get('module_sha256') not in CAPTURE_PRODUCERS
            or receipt.get('source_asset_sha256') != ASSET_SHA
            or receipt.get('format') != 'OPEN_EXR_RGBA_FLOAT32_ZIP_SCENE_LINEAR_REC709_NO_VIEW_TRANSFORM'
            or receipt.get('additional_render_calls') != 0
            or not receipt.get('render_capture_completed')
            or not receipt.get('temporary_diagnostics_restored')
            or not receipt.get('production_Composite_preserved')):
        raise ValueError('Not the reviewed, completed, restored native component capture')
    dims = receipt['dimensions']
    if len(dims) != 2 or any(type(v) is not int or v <= 0 or v > 16384 for v in dims):
        raise ValueError('Invalid full-frame capture dimensions')
    if receipt['production_scene_fingerprint_after_restore'] != receipt['production_scene_fingerprint_sha256']:
        raise ValueError('Native receipt does not attest unchanged production physics')
    specs = receipt['capture_files']
    if len(specs) != 26 or [r['stem'] for r in specs] != list(STEMS):
        raise ValueError('The exact ordered 26-pass capture contract is required')
    for i, row in enumerate(specs):
        if (row['input_socket_index'] != i or row['file_slot_rna'] != 'NodeOutputFileSlotFile'
                or row['file_slot_path'] != row['stem'] + '_'
                or row['file'] != 'receipts/paint_components/F%06d/%s_%04d.exr' %
                    (receipt['frame'], row['stem'], receipt['frame'])):
            raise ValueError('Unexpected native output-slot ownership')
    files = receipt['files']
    if len(files) != 30 or len({r['file'] for r in files}) != 30:
        raise ValueError('Expected 26 EXRs and four unique JSON sidecars')
    paths, verified = {}, []
    contract = probe_contract()
    for row in files:
        name = row['file']
        if Path(name).name != name:
            raise ValueError('Capture file must be local to its receipt directory')
        file = path.parent / name
        if not file.is_file() or file.stat().st_size != row['bytes'] or sha256(file) != row['sha256']:
            raise ValueError('Capture hash/size mismatch: ' + name)
        if name.endswith('.exr'):
            stem = row.get('stem')
            if stem not in STEMS or name != '%s_%04d.exr' % (stem, receipt['frame']) or stem in paths:
                raise ValueError('Unexpected or duplicate EXR identity: ' + name)
            header = contract.read_exr_header(file)
            contract.validate_capture_exr_header(header, dims)
            if header != row['header']:
                raise ValueError('EXR header differs from its native receipt: ' + name)
            paths[stem] = file
        elif name not in SIDECARS:
            raise ValueError('Unknown diagnostic sidecar: ' + name)
        verified.append({'file': name, 'bytes': row['bytes'], 'sha256': row['sha256']})
    if set(paths) != set(STEMS):
        raise ValueError('A required EXR is missing')
    physics = load_json(path.parent / 'production_scene_fingerprint_payload.json')
    if digest(physics) != receipt['production_scene_fingerprint_sha256']:
        raise ValueError('Production physics payload does not match its native fingerprint')
    prepared = load_json(path.parent / 'preparation.json')
    for key, value in prepared.items():
        if key != 'status' and receipt.get(key) != value:
            raise ValueError('Preparation/capture metadata changed: ' + key)
    return receipt, paths, physics, {
        'receipt_file': str(path), 'receipt_sha256': actual_sha,
        'external_receipt_sha_verified': bool(expected_receipt_sha),
        'complete_native_file_hashes_verified': verified,
        'production_scene_fingerprint_verified': True,
        'source_hashes_are_native_receipt_values_not_a_claim_about_current_worktree': receipt['source_file_sha256'],
    }


def ffmpeg_identity(binary):
    command = shutil.which(binary)
    if not command:
        raise FileNotFoundError('FFmpeg is required; no dependency is installed automatically')
    result = subprocess.run([command, '-version'], capture_output=True, text=True, check=True)
    return {'executable': command, 'executable_sha256': sha256(command),
            'version': result.stdout.splitlines()[0], 'version_output_sha256': hashlib.sha256(result.stdout.encode()).hexdigest()}


def decode_float32(path, dimensions, destination, ffmpeg='ffmpeg'):
    """Decode without scale/color filters into native G,B,R,A float planes.

    apply_trc=gamma selects FFmpeg's null TRC function. With gamma=1, its
    FLOAT path copies each uint32 bit pattern (pinned exr.c). The leading +
    disables pixel-format auto conversion. No NaN/Inf replacement occurs.
    """
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError('Do not reuse an unverified decoded cache: ' + str(destination))
    command = [ffmpeg, '-hide_banner', '-v', 'error', '-nostdin', '-xerror',
        '-err_detect', 'explode', '-threads', '2', '-c:v', 'exr',
        '-apply_trc', 'gamma', '-gamma', '1', '-i', str(path),
        '-map', '0:v:0', '-frames:v', '1', '-an', '-sn', '-dn',
        '-pix_fmt', '+gbrapf32le', '-c:v', 'rawvideo', '-f', 'rawvideo', 'pipe:1']
    with destination.open('xb') as stream:
        result = subprocess.run(command, stdout=stream, stderr=subprocess.PIPE)
    if result.returncode:
        raise RuntimeError('EXR full decode failed: ' + result.stderr.decode(errors='replace'))
    width, height = dimensions
    expected_bytes = width * height * 4 * 4
    if destination.stat().st_size != expected_bytes:
        raise ValueError('Raw float32 byte count mismatch, including missing alpha or truncated pixels')
    planes = np.memmap(destination, dtype='<f4', mode='r', shape=(4, height, width))
    return planes, {'command': command, 'decoded_format': 'gbrapf32le',
        'decoded_plane_order': ['G', 'B', 'R', 'A'], 'decoded_bytes': expected_bytes,
        'decoded_sha256': sha256(destination),
        'stderr': result.stderr.decode(errors='replace'), 'color_or_resize_filters': []}


def rgb(planes):
    return np.moveaxis(planes[[2, 0, 1]], 0, -1)


def finite_stats(values):
    values = np.asarray(values)
    finite = values[np.isfinite(values)].astype(np.float64)
    result = {'count': int(values.size), 'finite': int(finite.size),
        'nan': int(np.count_nonzero(np.isnan(values))),
        'positive_inf': int(np.count_nonzero(np.isposinf(values))),
        'negative_inf': int(np.count_nonzero(np.isneginf(values)))}
    if finite.size:
        result.update({'min': float(finite.min()), 'max': float(finite.max()),
            'mean': float(finite.mean()), 'sum': float(finite.sum()),
            'negative_count': int(np.count_nonzero(finite < 0)),
            'above_one_count': int(np.count_nonzero(finite > 1)),
            'quantiles_p01_p05_p50_p95_p99': np.quantile(finite, [.01, .05, .5, .95, .99]).tolist()})
    return result


def pass_statistics(planes):
    return {channel: finite_stats(planes[index]) for channel, index in zip('RGBA', [2, 0, 1, 3])}


def validate_masks(passes):
    coverage = rgb(passes['paint_coverage'])
    alpha = passes['combined_pre_compositor'][3]
    if not np.isfinite(coverage).all() or not np.isfinite(alpha).all():
        raise ValueError('Paint coverage / beauty alpha must be finite; cannot silently form a mask')
    if np.max(np.abs(coverage - coverage[..., :1])) > 1e-6:
        raise ValueError('Packed material Cryptomatte coverage RGB channels disagree')
    matte = coverage[..., 0]
    if matte.min() < -1e-6 or matte.max() > 1 + 1e-6 or alpha.min() < -1e-6 or alpha.max() > 1 + 1e-6:
        raise ValueError('Coverage/beauty alpha outside its physical [0,1] domain')
    # The packed value pass's A plane is not its coverage. Do not use it as a mask.
    core = (matte >= .99) & (alpha >= .99)
    return core, {'coverage_source': 'paint_coverage RGB, NOT its packed A plane',
        'core_coverage_min': .99, 'core_combined_alpha_min': .99,
        'coverage': finite_stats(matte), 'combined_alpha': finite_stats(alpha),
        'packed_coverage_alpha': finite_stats(passes['paint_coverage'][3]),
        'edge_or_mixed_pixels_excluded': int(np.count_nonzero((matte > 0) & ~core))}


def hood_membership(position_world, paint_core, hood, tolerance_m=.005):
    """Select native Position-pass hits on the central native hood triangles.

    This is point-to-recorded-triangle membership, not a raster render or a
    source image mask. The unfiltered first-sample Position can differ from the
    central native mesh under motion blur; points farther than 5 mm are rejected.
    """
    rows = [row for row in hood['native_faces'] if row['source_face'] != hood['protected_contact_face']]
    triangles = np.asarray([row['positions_car_m'] for row in rows], dtype=np.float64)
    root_inverse = np.linalg.inv(np.asarray(hood['root_to_world'], dtype=np.float64))
    points = np.asarray(position_world, dtype=np.float64)
    local = points @ root_inverse[:3, :3].T + root_inverse[:3, 3]
    lo, hi = triangles.min(axis=(0, 1)), triangles.max(axis=(0, 1))
    candidates = (paint_core & np.isfinite(local).all(axis=2)
        & np.all(local >= lo - tolerance_m, axis=2) & np.all(local <= hi + tolerance_m, axis=2))
    indices = np.flatnonzero(candidates)
    selected = local.reshape(-1, 3)[indices]
    distance = np.full(len(selected), np.inf)
    face_index = np.full(len(selected), -1, dtype=np.int32)
    for i, triangle in enumerate(triangles):
        nearby = np.flatnonzero(np.all(selected >= triangle.min(axis=0) - tolerance_m, axis=1)
            & np.all(selected <= triangle.max(axis=0) + tolerance_m, axis=1))
        if not len(nearby):
            continue
        a, b, c = triangle
        e1, e2 = b - a, c - a
        n = np.cross(e1, e2)
        norm = np.linalg.norm(n)
        if norm <= 1e-14:
            continue
        n /= norm
        q = selected[nearby] - a
        plane_distance = q @ n
        aa, ab, bb = e1 @ e1, e1 @ e2, e2 @ e2
        divisor = aa * bb - ab * ab
        if divisor <= 1e-20:
            continue
        u = (bb * (q @ e1) - ab * (q @ e2)) / divisor
        v = (aa * (q @ e2) - ab * (q @ e1)) / divisor
        match = ((u >= -1e-5) & (v >= -1e-5) & (u + v <= 1 + 1e-5)
            & (np.abs(plane_distance) <= tolerance_m) & (np.abs(plane_distance) < distance[nearby]))
        at = nearby[match]
        distance[at] = np.abs(plane_distance[match])
        face_index[at] = i
    mask = np.zeros(paint_core.shape, dtype=bool)
    matched = face_index >= 0
    mask.flat[indices[matched]] = True
    selected_faces = np.full(paint_core.shape, -1, dtype=np.int32)
    selected_faces.flat[indices[matched]] = face_index[matched]
    return mask, selected_faces, {'method': 'finite actual Position pass in original native hood triangle interiors',
        'central_native_triangle_count': len(rows), 'surface_distance_tolerance_m': tolerance_m,
        'barycentric_edge_tolerance': 1e-5, 'car_bounds_m': [lo.tolist(), hi.tolist()],
        'native_bounds_candidates': int(len(indices)), 'hood_core_pixels': int(matched.sum()),
        'position_candidates_rejected_as_off_surface_or_outside_triangles': int((~matched).sum()),
        'matched_plane_distance_m': finite_stats(distance[matched]),
        'position_mask_is_central_time_and_can_reject_motion_blurred_pixels': True}


def ray_geometry(position, normal, physics, receipt):
    camera = np.asarray(physics['camera']['matrix'], dtype=np.float64)[:3, 3]
    sun_name = receipt['lightgroup_assignment']['SUN']
    objects = [o for o in physics['objects'] if o['name'] == sun_name and o['type'] == 'LIGHT']
    lights = [light for light in physics['lights'] if light['object'] == sun_name]
    if len(objects) != 1 or len(lights) != 1 or lights[0]['data']['type'] != 'SUN':
        raise ValueError('Cannot identify the unique recorded physical SUN')
    sun = np.asarray(objects[0]['matrix'], dtype=np.float64)[:3, 2]
    sun /= np.linalg.norm(sun)  # Blender light emits along -Z, toward source is +Z.
    n, view = normal.astype(np.float64), camera - position.astype(np.float64)
    nl, vl = np.linalg.norm(n, axis=2), np.linalg.norm(view, axis=2)
    valid = np.isfinite(n).all(axis=2) & np.isfinite(view).all(axis=2) & (nl > 1e-8) & (vl > 1e-8)
    angle = np.full(valid.shape, np.nan)
    nn, vv = n[valid] / nl[valid, None], view[valid] / vl[valid, None]
    reflection = 2 * np.sum(nn * vv, axis=1, keepdims=True) * nn - vv
    # Clipping only the dot product guards arccos rounding. It never clips EXR radiance.
    angle[valid] = np.degrees(np.arccos(np.clip(reflection @ sun, -1, 1)))
    diameter = math.degrees(float(lights[0]['data']['angle']))
    return angle, nl, {'toward_recorded_SUN_world': sun.tolist(),
        'camera_origin_world_m': camera.tolist(), 'SUN_angular_diameter_degrees': diameter,
        'alignment_cone_degrees': max(2., diameter * .5 + .25),
        'cone_is_a_diagnostic_threshold_not_a_recovered_BRDF_lobe': True,
        'invalid_position_or_normal_pixels': int((~valid).sum())}


def bsdf_radiance(get_rgb):
    components = {}
    for name in ('diffuse', 'glossy', 'transmission'):
        color = get_rgb(name + '_color').astype(np.float64)
        components[name] = (get_rgb(name + '_direct').astype(np.float64)
            + get_rgb(name + '_indirect').astype(np.float64)) * color
    components['volume'] = get_rgb('volume_direct').astype(np.float64) + get_rgb('volume_indirect').astype(np.float64)
    components['emission'] = get_rgb('emission').astype(np.float64)
    components['environment'] = get_rgb('environment_camera_background').astype(np.float64)
    return components


def energy_components(components, mask):
    rows = {}
    for name, values in components.items():
        pixels = values[mask]
        finite = np.isfinite(pixels).all(axis=1)
        valid = pixels[finite].astype(np.float64)
        rows[name] = {'valid_pixels': int(finite.sum()), 'nonfinite_pixels': int((~finite).sum()),
            'sum_linear_RGB': valid.sum(axis=0).tolist(), 'sum_linear_Y': float(np.sum(valid @ LUMA)),
            'negative_RGB_values': int(np.count_nonzero(valid < 0))}
    energies = {k: row['sum_linear_Y'] for k, row in rows.items()}
    total = sum(energies.values())
    shares_valid = total > 1e-12 and min(energies.values(), default=0) >= 0 and all(not r['nonfinite_pixels'] for r in rows.values())
    return {'components': rows, 'summed_linear_Y': total,
        'fraction_domain_valid': shares_valid,
        'linear_Y_fraction': {k: v / total for k, v in energies.items()} if shares_valid else None,
        'dominant_component_by_linear_Y': max(energies, key=energies.get) if shares_valid else None}


def residual_stats(actual, target, mask):
    a, b = np.asarray(actual[mask], dtype=np.float64), np.asarray(target[mask], dtype=np.float64)
    finite = np.isfinite(a).all(axis=1) & np.isfinite(b).all(axis=1)
    difference = a[finite] - b[finite]
    if not len(difference):
        return {'valid_pixels': 0, 'nonfinite_pixels': int((~finite).sum())}
    abs_error = np.abs(difference)
    denominator = float(np.sum(np.abs(b[finite])))
    return {'valid_pixels': int(finite.sum()), 'nonfinite_pixels': int((~finite).sum()),
        'signed_mean_RGB': difference.mean(axis=0).tolist(),
        'signed_Y_sum_difference': float(np.sum(difference @ LUMA)),
        'absolute_RGB_mean': float(abs_error.mean()), 'absolute_RGB_max': float(abs_error.max()),
        'absolute_RGB_p95': float(np.quantile(abs_error, .95)),
        'RGB_RMSE': float(np.sqrt(np.mean(difference * difference))),
        'relative_RGB_L1_to_target': float(abs_error.sum() / denominator) if denominator > 1e-12 else None}


def mask_extent(mask):
    yy, xx = np.where(mask)
    return {'pixels': int(mask.sum()), 'bbox_xyxy_exclusive':
        [int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1] if len(xx) else None}


def analyze_arrays(passes, receipt, physics, hood):
    get = lambda name: rgb(passes[name])
    core, mask_info = validate_masks(passes)
    position, normal = get('position_xyz'), get('normal_xyz')
    hood_core, hood_faces, hood_info = hood_membership(position, core, hood)
    angle, normal_length, rays = ray_geometry(position, normal, physics, receipt)
    combined, noisy, before, after = [get(name) for name in
        ('combined_pre_compositor', 'noisy_image', 'glare_input', 'glare_output')]
    groups = {name: get('lightgroup_' + name).astype(np.float64) for name in ('world', 'sun', 'other')}
    lobes = bsdf_radiance(get)
    lobe_sum = sum(lobes.values())
    group_sum = sum(groups.values())
    before_Y, sun_Y, group_Y = before @ LUMA, groups['sun'] @ LUMA, group_sum @ LUMA
    maximum, minimum = np.max(before, axis=2), np.min(before, axis=2)
    chroma_ratio = np.full(maximum.shape, np.nan)
    positive = np.isfinite(before).all(axis=2) & (maximum > 1e-8)
    chroma_ratio[positive] = minimum[positive] / maximum[positive]
    sun_fraction = np.full(group_Y.shape, np.nan)
    positive_energy = np.isfinite(group_Y) & np.isfinite(sun_Y) & (group_Y > 1e-8)
    sun_fraction[positive_energy] = sun_Y[positive_energy] / group_Y[positive_energy]
    bright_pale = hood_core & (before_Y >= 1.) & (chroma_ratio >= .4)
    glint = (hood_core & (before_Y >= 1.) & (angle <= rays['alignment_cone_degrees']) & (sun_fraction >= .75))
    masks = {'paint_core': core, 'hood_core': hood_core,
        'hood_bright_low_chroma_candidate': bright_pale,
        'hood_SUN_aligned_glint_candidate': glint,
        'hood_bright_low_chroma_outside_SUN_cone': bright_pale & (angle > rays['alignment_cone_degrees'])}
    results = {}
    for name, mask in masks.items():
        row = {**mask_extent(mask), 'fraction_of_paint_core': float(mask.sum() / max(1, core.sum())),
            'fraction_of_hood_core': (float(mask.sum() / hood_core.sum())
                if hood_core.any() and not np.any(mask & ~hood_core) else None),
            'pre_glare_linear_Y': finite_stats(before_Y[mask]),
            'pre_glare_linear_minRGB_over_maxRGB': finite_stats(chroma_ratio[mask]),
            'normal_pass_length_before_normalization': finite_stats(normal_length[mask]),
            'reflected_ray_angle_to_SUN_degrees': finite_stats(angle[mask]),
            'SUN_alignment_pixel_counts_degrees': {str(d): int(np.count_nonzero(mask & (angle <= d))) for d in (.5, 1, 2, 5, 10)},
            'sample_count_fraction': finite_stats(passes['sample_count_fraction'][2][mask]),
            'BSDF_marginal': energy_components(lobes, mask),
            'light_origin_marginal': energy_components(groups, mask),
            'noisy_BSDF_reconstruction_residual': residual_stats(lobe_sum, noisy, mask),
            'noisy_lightgroup_reconstruction_residual': residual_stats(group_sum, noisy, mask),
            'glare_output_minus_input': residual_stats(after, before, mask),
            'denoised_Combined_minus_Noisy': residual_stats(combined, noisy, mask),
            'glare_input_minus_Combined_link_check': residual_stats(before, combined, mask)}
        results[name] = row
    full = np.ones(core.shape, dtype=bool)
    diagnostic_nonfinite = {name: int(np.count_nonzero(~np.isfinite(p))) for name, p in passes.items()}
    native_normal_error = np.full(core.shape, np.nan)
    rows = [row for row in hood['native_faces'] if row['source_face'] != hood['protected_contact_face']]
    valid_hood = hood_core & (normal_length > 1e-8) & np.isfinite(normal).all(axis=2)
    if valid_hood.any():
        geometric = np.asarray([r['geometric_normal_world'] for r in rows], dtype=np.float64)[hood_faces[valid_hood]]
        geometric /= np.linalg.norm(geometric, axis=1, keepdims=True)
        shading = normal[valid_hood] / normal_length[valid_hood, None]
        native_normal_error[valid_hood] = np.degrees(np.arccos(np.clip(np.sum(geometric * shading, axis=1), -1, 1)))
    return {'status': ('ACTUAL_COMPONENT_DATA_ANALYZED_NOT_VISUAL_PASS' if not any(diagnostic_nonfinite.values())
                      else 'ACTUAL_COMPONENT_DATA_HAS_NONFINITE_VALUES_REVIEW_REQUIRED'),
        'paint_mask': mask_info, 'hood_mask': hood_info, 'reflection_geometry': rays,
        'candidate_thresholds': {'scene_linear_Y_min': 1., 'linear_minRGB_over_maxRGB_min': .4,
            'SUN_fraction_min_for_glint_candidate': .75,
            'not_perceptual_whiteness_and_not_a_similarity_metric': True},
        'nonfinite_values_by_pass_all_RGBA': diagnostic_nonfinite,
        'hood_shading_Normal_pass_vs_nearest_geometric_triangle_degrees': finite_stats(native_normal_error[valid_hood]),
        'regions': results,
        'full_frame_noisy_BSDF_reconstruction_residual': residual_stats(lobe_sum, noisy, full),
        'full_frame_noisy_lightgroup_reconstruction_residual': residual_stats(group_sum, noisy, full),
        'empty_hood_requires_mask_or_motion_review': not bool(hood_core.any()),
        'formula': FORMULA,
        'reconstruction_is_diagnostic_not_assumed_exact_with_shadow_catchers_or_transparency': True,
        'recorded_film_transparent': physics['render'].get('film_transparent'),
        'recorded_motion_blur': receipt['motion_blur_preserved']}


def analyze_capture(receipt_path, output_dir, expected_receipt_sha=None, ffmpeg='ffmpeg', keep_decoded=False):
    output = Path(output_dir).resolve()
    output.mkdir(parents=True, exist_ok=True)
    receipt, paths, physics, integrity = validate_bundle(receipt_path, expected_receipt_sha)
    hood = load_json(Path(receipt_path).resolve().parent / 'native_hood_normals_and_contact.json')
    if (hood['source_counts'] != [5889, 8117, 24351] or hood['hood_vertices'] != 531
            or hood['hood_faces'] != 693 or len(hood['native_faces']) != 694 or hood['protected_contact_face'] != 5479):
        raise ValueError('Reviewed original hood/contact readback contract changed')
    decoder = ffmpeg_identity(ffmpeg)
    sources = primary_sources()
    if keep_decoded:
        cache = output / 'decoded_linear_gbrapf32le'
        cache.mkdir(exist_ok=False)
        context = nullcontext(str(cache))
    else:
        context = tempfile.TemporaryDirectory(prefix='r12_linear_decode_', dir=output)
    with context as temporary:
        passes, decodes, stats = {}, {}, {}
        for stem in STEMS:
            planes, record = decode_float32(paths[stem], receipt['dimensions'], Path(temporary) / (stem + '.f32'), ffmpeg)
            passes[stem] = planes
            decodes[stem] = record
            stats[stem] = pass_statistics(planes)
        analysis = analyze_arrays(passes, receipt, physics, hood)
        result = {'schema': SCHEMA, 'frame': receipt['frame'], 'dimensions': receipt['dimensions'],
            'processor_sha256': sha256(__file__), 'native_probe_sha256': receipt['module_sha256'],
            'local_reviewed_contract_sha256': PROBE_SHA,
            'native_source_asset_sha256': receipt['source_asset_sha256'],
            'integrity': integrity, 'decoder': decoder, 'decode_records': decodes,
            'linear_float32_statistics': stats, 'primary_source_proof': sources,
            'analysis': analysis, 'limits': LIMITS,
            'decoded_float_files_retained': keep_decoded, 'production_changes': False,
            'Blender_executed': False, 'additional_render_calls': 0}
        write_json(output / 'NATIVE_COMPONENT_ANALYSIS.json', result)
    return result


def write_fixture_exr(path, rgba):
    """Independent tiny flat FLOAT32 ZIP16 EXR writer for decoder QA only.

    Pixel bytes are authored in A,B,G,R channel order. ZIP predictor/interleave
    is implemented from the format, independent of FFmpeg's encoder.
    """
    rgba = np.asarray(rgba, dtype='<f4')
    height, width, channels = rgba.shape
    if channels != 4:
        raise ValueError('Fixture requires RGBA')
    def attr(name, kind, data):
        return name.encode() + b'\0' + kind.encode() + b'\0' + struct.pack('<I', len(data)) + data
    chlist = b''.join(c.encode() + b'\0' + struct.pack('<iB3xii', 2, 0, 1, 1) for c in 'ABGR') + b'\0'
    window = struct.pack('<4i', 0, 0, width - 1, height - 1)
    header = struct.pack('<II', 20000630, 2)
    header += attr('channels', 'chlist', chlist) + attr('compression', 'compression', b'\3')
    header += attr('dataWindow', 'box2i', window) + attr('displayWindow', 'box2i', window)
    header += attr('lineOrder', 'lineOrder', b'\0') + attr('pixelAspectRatio', 'float', struct.pack('<f', 1.))
    header += attr('screenWindowCenter', 'v2f', struct.pack('<2f', 0., 0.))
    header += attr('screenWindowWidth', 'float', struct.pack('<f', 1.)) + b'\0'
    chunks = []
    for y in range(0, height, 16):
        raw = b''.join(np.ascontiguousarray(rgba[row, :, c]).tobytes()
            for row in range(y, min(y + 16, height)) for c in (3, 2, 1, 0))
        reordered = np.frombuffer(raw[::2] + raw[1::2], dtype=np.uint8).astype(np.int16)
        predicted = reordered.copy()
        predicted[1:] = reordered[1:] - reordered[:-1] + 128
        packed = zlib.compress((predicted & 255).astype(np.uint8).tobytes())
        if len(packed) >= len(raw):
            packed = raw
        chunks.append(struct.pack('<iI', y, len(packed)) + packed)
    offset = len(header) + 8 * len(chunks)
    offsets = []
    for chunk in chunks:
        offsets.append(offset)
        offset += len(chunk)
    Path(path).write_bytes(header + struct.pack('<' + 'Q' * len(offsets), *offsets) + b''.join(chunks))


def selftest(output_dir, ffmpeg='ffmpeg'):
    """Substantive decoder/math checks, without creating scene results."""
    output = Path(output_dir).resolve()
    output.mkdir(parents=True, exist_ok=True)
    expected = np.empty((17, 8, 4), dtype='<f4')
    values = np.array([-.25, .5, 1., 4., -.125, .25, 2., 8.], dtype='<f4')
    for y in range(17):
        expected[y, :, 0] = np.roll(values, y % 8)
        expected[y, :, 1] = np.roll(values, (y + 1) % 8)
        expected[y, :, 2] = np.roll(values, (y + 3) % 8)
        expected[y, :, 3] = np.roll(np.array([0., .125, .25, .5, .625, .75, .875, 1.]), y % 8)
    bits = expected.view('<u4')
    bits[16, 0, 0] = 0x7fc12345  # Quiet NaN with a non-default payload.
    bits[16, 1, 1] = 0x7f800000  # +Inf.
    bits[16, 2, 2] = 0xff800000  # -Inf.
    bits[16, 3, 0] = 0x80000000  # -0.
    bits[16, 4, 1] = 0x00000001  # Smallest positive FLOAT32 subnormal.
    bits[16, 5, 2] = 0x80000001  # Negative subnormal.
    fixture = output / 'HDR_LINEAR_RGBA_FLOAT32_ZIP16_FIXTURE.exr'
    write_fixture_exr(fixture, expected)
    contract = probe_contract()
    header = contract.read_exr_header(fixture)
    contract.validate_capture_exr_header(header, [8, 17])
    with tempfile.TemporaryDirectory(prefix='r12_fixture_decode_') as temporary:
        planes, decode = decode_float32(fixture, [8, 17], Path(temporary) / 'fixture.f32', ffmpeg)
        decoded = np.concatenate((rgb(planes), planes[3, ..., None]), axis=2)
        differing = int(np.count_nonzero(decoded.view('<u4') != bits))
        if differing:
            raise AssertionError('HDR decoder changed %d float bit patterns' % differing)
        if not np.isfinite(decoded[..., 3]).all():
            raise AssertionError('Fixture alpha must remain finite')
        decode_stats = pass_statistics(planes)
    # Exact primary-source reconstruction tested against independently chosen
    # unnormalized component radiances. A naive sum of normalized passes fails.
    toy = {}
    radiance = {}
    for i, name in enumerate(('diffuse', 'glossy', 'transmission')):
        color = np.array([.25, .5, .75]) / (i + 1)
        direct, indirect = np.array([1., .25, .125]) * (i + 1), np.array([.5, .75, .25])
        toy[name + '_color'], toy[name + '_direct'], toy[name + '_indirect'] = color, direct / color, indirect / color
        radiance[name] = direct + indirect
    toy.update(volume_direct=np.array([.125, .25, .5]), volume_indirect=np.array([.25, .5, 1.]),
        emission=np.array([.2, .4, .6]), environment_camera_background=np.array([.1, .2, .3]))
    target = sum(radiance.values()) + toy['volume_direct'] + toy['volume_indirect'] + toy['emission'] + toy['environment_camera_background']
    reconstructed = sum(bsdf_radiance(toy.__getitem__).values())
    math_error = float(np.max(np.abs(reconstructed - target)))
    naive = sum(toy[n + s] for n in ('diffuse', 'glossy', 'transmission') for s in ('_direct', '_indirect'))
    naive += toy['volume_direct'] + toy['volume_indirect'] + toy['emission'] + toy['environment_camera_background']
    if math_error > 1e-12 or np.max(np.abs(naive - target)) < 1:
        raise AssertionError('Pass normalization fixture is not discriminative')
    toy_hood = {'root_to_world': np.eye(4).tolist(), 'protected_contact_face': 5479,
        'native_faces': [{'source_face': 0, 'positions_car_m': [[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]]}]}
    toy_positions = np.array([[[.2, .2, .003], [.2, .2, .02], [.8, .8, 0.], [.2, .2, 0.]]])
    toy_mask, _, toy_metadata = hood_membership(toy_positions, np.ones((1, 4), dtype=bool), toy_hood)
    if toy_mask.tolist() != [[True, False, False, True]]:
        raise AssertionError('Native surface membership includes off-surface/outside points')
    def pack(values, alpha=1.):
        values = np.asarray(values, dtype='<f4')
        planes = np.empty((4,) + values.shape[:-1], dtype='<f4')
        planes[:3] = np.moveaxis(values[..., [1, 2, 0]], -1, 0)
        planes[3] = alpha
        return planes
    mask_passes = {'paint_coverage': pack(np.repeat(np.array([[[0.], [1.], [1.], [.75]]]), 3, axis=2)),
        'combined_pre_compositor': pack(np.ones((1, 4, 3)), np.array([[1., 1., .5, 1.]]))}
    mask_core, _ = validate_masks(mask_passes)
    if mask_core.tolist() != [[False, True, False, False]]:
        raise AssertionError('Packed alpha was confused with Cryptomatte coverage')
    mask_passes['combined_pre_compositor'][3, 0, 0] = np.nan
    nonfinite_alpha_rejected = False
    try:
        validate_masks(mask_passes)
    except ValueError:
        nonfinite_alpha_rejected = True
    if not nonfinite_alpha_rejected:
        raise AssertionError('Nonfinite mask alpha was silently accepted')
    # Exercise the entire numeric analysis path with four abstract samples,
    # not a scene capture. This catches channel, shape, empty-region and
    # marginal-decomposition mistakes without manufacturing native evidence.
    sample = {name: pack(np.zeros((1, 4, 3))) for name in STEMS}
    for name in ('diffuse', 'glossy', 'transmission'):
        for suffix in ('_color', '_direct', '_indirect'):
            sample[name + suffix] = pack(np.broadcast_to(toy[name + suffix], (1, 4, 3)))
    for name in ('volume_direct', 'volume_indirect', 'emission', 'environment_camera_background'):
        sample[name] = pack(np.broadcast_to(toy[name], (1, 4, 3)))
    for name in ('noisy_image', 'combined_pre_compositor', 'glare_input'):
        sample[name] = pack(np.broadcast_to(target, (1, 4, 3)))
    sample['glare_output'] = pack(np.broadcast_to(target + .125, (1, 4, 3)))
    for name, fraction in (('world', .7), ('sun', .2), ('other', .1)):
        sample['lightgroup_' + name] = pack(np.broadcast_to(target * fraction, (1, 4, 3)))
    sample['paint_coverage'] = pack(np.ones((1, 4, 3)))
    sample['position_xyz'] = pack(toy_positions)
    sample['normal_xyz'] = pack(np.broadcast_to([0., 0., 1.], (1, 4, 3)))
    sample['sample_count_fraction'] = pack(np.ones((1, 4, 3)))
    toy_hood['native_faces'][0]['geometric_normal_world'] = [0., 0., 1.]
    camera = np.eye(4);camera[2, 3] = 2.
    toy_physics = {'camera': {'matrix': camera.tolist()},
        'objects': [{'name': 'fixture_sun', 'type': 'LIGHT', 'matrix': np.eye(4).tolist()}],
        'lights': [{'object': 'fixture_sun', 'data': {'type': 'SUN', 'angle': .01}}],
        'render': {'film_transparent': False}}
    toy_receipt = {'lightgroup_assignment': {'SUN': 'fixture_sun'}, 'motion_blur_preserved': False}
    end_to_end = analyze_arrays(sample, toy_receipt, toy_physics, toy_hood)
    paint_result = end_to_end['regions']['paint_core']
    if (end_to_end['hood_mask']['hood_core_pixels'] != 2
            or paint_result['light_origin_marginal']['dominant_component_by_linear_Y'] != 'world'
            or abs(paint_result['light_origin_marginal']['linear_Y_fraction']['world'] - .7) > 1e-6
            or paint_result['noisy_BSDF_reconstruction_residual']['absolute_RGB_max'] > 2e-6
            or abs(paint_result['glare_output_minus_input']['signed_mean_RGB'][0] - .125) > 1e-6):
        raise AssertionError('Synthetic numeric path failed attribution, reconstruction or glare difference')
    end_to_end['status'] = 'SYNTHETIC_NUMERIC_PATH_ONLY_NO_NATIVE_CAPTURE'
    fixture_receipt = {'schema': SCHEMA + '_FIXTURE_PROOF',
        'status': 'OFFLINE_DECODER_AND_MATH_PROOF_ONLY_AWAITING_ACTUAL_F181_F290_DATASETS',
        'fixture_sha256': sha256(fixture), 'fixture_bytes': fixture.stat().st_size,
        'fixture_generator': 'stdlib/NumPy independent ZIP16 writer; no Blender and no FFmpeg encoder',
        'fixture_dimensions': [8, 17], 'two_scanline_chunks': True,
        'first_R_values': [-.25, .5, 1., 4.], 'float32_bits_RGBA': bits.tolist(),
        'decoded_bit_pattern_differences': differing,
        'negative_above_one_nan_payload_infinities_signed_zero_subnormal_preserved': True,
        'alpha_finite': True, 'gamma_or_clipping_or_channel_swaps_would_fail': True,
        'decoder': ffmpeg_identity(ffmpeg), 'decode': decode, 'statistics': decode_stats,
        'reconstruction_formula': FORMULA, 'reconstruction_max_error': math_error,
        'incorrect_naive_addition_max_error': float(np.max(np.abs(naive - target))),
        'native_triangle_membership_fixture': toy_metadata,
        'packed_coverage_not_alpha_fixture': mask_core.tolist(),
        'nonfinite_alpha_rejected': nonfinite_alpha_rejected,
        'synthetic_numeric_path_not_scene_capture': end_to_end,
        'processor_sha256': sha256(__file__), 'primary_source_proof': primary_sources(),
        'production_files_changed': False, 'Blender_executed': False,
        'scene_results': {'F181': 'AWAITING_ACTUAL_DATA', 'F290': 'AWAITING_ACTUAL_DATA'}}
    write_json(output / 'HDR_DECODER_AND_RECONSTRUCTION_PROOF.json', fixture_receipt)
    return fixture_receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    fixture = sub.add_parser('selftest', help='Create independent HDR fixture and prove decoder/math only')
    fixture.add_argument('--output-dir', type=Path, default=HERE / 'analysis_fixtures')
    fixture.add_argument('--ffmpeg', default='ffmpeg')
    analysis = sub.add_parser('analyze', help='Verify and analyze one actual native 26-EXR receipt')
    analysis.add_argument('receipt', type=Path)
    analysis.add_argument('--output-dir', type=Path, required=True)
    analysis.add_argument('--receipt-sha256')
    analysis.add_argument('--ffmpeg', default='ffmpeg')
    analysis.add_argument('--keep-decoded', action='store_true')
    args = parser.parse_args()
    if args.command == 'selftest':
        result = selftest(args.output_dir, args.ffmpeg)
        print(json.dumps({'status': result['status'], 'float_bit_changes': result['decoded_bit_pattern_differences'],
            'formula_error': result['reconstruction_max_error'], 'output_dir': str(args.output_dir)}))
    else:
        result = analyze_capture(args.receipt, args.output_dir, args.receipt_sha256, args.ffmpeg, args.keep_decoded)
        print(json.dumps({'status': result['analysis']['status'], 'frame': result['frame'],
            'hood_core_pixels': result['analysis']['hood_mask']['hood_core_pixels'], 'output_dir': str(args.output_dir)}))


if __name__ == '__main__':
    main()
