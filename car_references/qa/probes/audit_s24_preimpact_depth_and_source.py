"""Read-only S24 source/receipt/depth audit; never constructs a Blender image.

The only output is numeric JSON. Reference pixels are decoded transiently for
ROI measurements and are never exported as an asset. The envelope integrals
are explicitly not Cycles radiance, shader-noise evaluation, or source alpha.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image


REFERENCE_SHA = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
FX_SHA = '368ceca129c1dfe4ec87f29a48731f17ab4ebbe81a4aa7d8b1f0c1cc99a5be69'
G_COMMIT = '33c333e0321d4af6748cdf200135451bd624a9bc'
RUN_ID = '49173772206'
LUMA = np.array((.2126, .7152, .0722), dtype=np.float64)
SOURCE_ROIS = {
    'eye_left': (447, 850, 518, 897),
    'eye_right': (568, 850, 639, 897),
    'upper_clear_sky': (345, 130, 420, 220),
    'left_road_mid': (70, 1150, 220, 1280),
    'left_road_low': (50, 1510, 210, 1640),
    'right_background': (950, 1010, 1040, 1140),
    'hoodie_center': (475, 1140, 610, 1250),
}
PROBE_CENTERS = {
    'lower_torso': (2.1, -.3, .75),
    'chest': (2.1, -.3, 1.15),
    'eye_height': (2.1, -.3, 1.60),
    'head_top': (2.1, -.3, 1.87),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def rounded(value):
    if isinstance(value, np.ndarray):
        return np.round(value.astype(float), 9).tolist()
    return round(float(value), 9)


def rgb_summary(array):
    rgb = np.asarray(array, dtype=np.float64).reshape(-1, 3)
    return {'mean_display_rgb_0_255': rounded(rgb.mean(axis=0)),
            'mean_display_luma_0_255': rounded((rgb @ LUMA).mean())}


def eye_summary(array):
    rgb = np.asarray(array, dtype=np.float64).reshape(-1, 3)
    luma = rgb @ LUMA
    dark = rgb[luma <= np.quantile(luma, .12)].mean(axis=0)
    skin = rgb[luma >= np.quantile(luma, .85)].mean(axis=0)
    return {'dark_12_percent_rgb': rounded(dark),
            'light_15_percent_rgb': rounded(skin),
            'display_luma_contrast': rounded((skin-dark) @ LUMA)}


def smooth(values, lo, hi):
    u = np.clip((values-lo)/(hi-lo), 0., 1.)
    return u*u*(3.-2.*u)


def envelope(points, state):
    """Actual node envelope at noise factor 1, no claim of a shader noise mean."""
    low, high = np.asarray(state['bounds_world_m'], dtype=float)
    fields = []
    for lobe in state['lobes']:
        center, sigma = np.asarray(lobe['center_world_m']), np.asarray(lobe['sigma_m'])
        fields.append(lobe['peak_per_m']*np.exp(-.5*np.sum(((points-center)/sigma)**2, axis=-1)))
    density = np.max(fields, axis=0)
    for axis in range(3):
        density *= smooth(points[..., axis], low[axis], low[axis]+.22)
        density *= 1.-smooth(points[..., axis], high[axis]-.22, high[axis])
    density *= 1.-smooth(points[..., 2], *state['height_full_clear_m'])
    density *= np.all((points >= low) & (points <= high), axis=-1)
    return density


def ray_integral(origin, direction, end, state, steps=2048):
    distances = (np.arange(steps, dtype=float)+.5)*(float(end)/steps)
    points = np.asarray(origin)+distances[:, None]*np.asarray(direction)
    values = envelope(points, state)
    delta = float(end)/steps
    integral = float(values.sum()*delta)
    squared_integral = float((values*values).sum()*delta)
    return {'unit_noise_envelope_integral': rounded(integral),
            'floor_factor_0_1_lower_bound': rounded(.10*integral),
            'factor_1_55_upper_bound': rounded(1.55*integral),
            'effective_integrating_length_m': rounded(integral**2/squared_integral)
                if squared_integral else 0.,
            'ray_end_distance_m': rounded(end)}


def far_exit(origin, direction, state):
    low, high = np.asarray(state['bounds_world_m'], dtype=float)
    ends = []
    for i, d in enumerate(direction):
        if abs(d) > 1e-12:
            value = ((high[i] if d > 0 else low[i])-origin[i])/d
            if value > 0:
                ends.append(value)
    return min(ends)


def run(args):
    repo, evidence = Path(args.repo).resolve(), Path(args.evidence).resolve()
    source = Path(args.reference).resolve()
    if sha(source) != REFERENCE_SHA:
        raise ValueError('Unexpected source reference SHA256')
    fx_path = repo/'car_references/video01/crash_preimpact_smoke.py'
    camera_path = repo/'car_references/video01/reaction_context_refinement.py'
    if sha(fx_path) != FX_SHA:
        raise ValueError('This audit is for the frozen R12B/G preimpact producer only')
    fx = module(fx_path, 'audited_s24_fx')
    camera = module(camera_path, 'audited_s24_camera')
    meta = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_streams', '-of', 'json', str(source)
    ]))['streams'][0]
    if (meta['width'], meta['height'], meta['r_frame_rate'], meta['nb_frames']) != (1080, 1920, '24/1', '623'):
        raise ValueError('Unexpected source format')
    raw = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-i', str(source), '-vf', "select='between(n,534,559)'",
        '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'
    ])
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(26, 1920, 1080, 3)
    source_rows = []
    for i, pixels in enumerate(frames):
        rois = {}
        for name, (x0, y0, x1, y1) in SOURCE_ROIS.items():
            tile = pixels[y0:y1, x0:x1]
            rois[name] = rgb_summary(tile)
            if name.startswith('eye_'):
                rois[name].update(eye_summary(tile))
        source_rows.append({'frame': 534+i, 'timestamp_seconds': (534+i)/24., 'rois': rois})
    for row in source_rows:
        for name in ('eye_left', 'eye_right'):
            row['rois'][name]['display_contrast_relative_to_F534'] = rounded(
                row['rois'][name]['display_luma_contrast']/source_rows[0]['rois'][name]['display_luma_contrast'])

    native_rows = []
    receipts_dir = evidence/'car-receipts-49173772206-1-v01-004-000546-000558'
    records_path = receipts_dir/'frame_records.json'
    records = json.loads(records_path.read_text())
    job = json.loads((receipts_dir/'job_receipt.json').read_text())
    for record in records:
        frame = record['frame_zero_based']
        if frame not in (546, 558):
            continue
        frame_path = evidence/'car-frames-49173772206-1-v01-004-000546-000558'/record['file']
        picture = Image.open(frame_path)
        actual_sha = sha(frame_path)
        builder = record['builder_metadata']
        if actual_sha != record['sha256'] or picture.size != (720, 1280):
            raise ValueError('Native PNG identity mismatch')
        if record['source']['git_sha'] != G_COMMIT or str(record['source']['run_id']) != RUN_ID:
            raise ValueError('Unexpected native producer')
        if record['fps'] != 24 or record['engine'] != 'CYCLES' or record['samples'] != 32:
            raise ValueError('Unexpected render parameters')
        native_fx = builder['crash_preimpact_smoke']
        if native_fx['module_sha256'] != FX_SHA or native_fx['state'] != fx.smoke_state(frame):
            raise ValueError('Native receipt FX state differs from frozen source')
        native = np.asarray(picture.convert('RGB'))
        context_rois = {}
        for name, (x0, y0, x1, y1) in SOURCE_ROIS.items():
            if name.startswith('eye_') or name == 'hoodie_center':
                continue  # Native contains no actor: never compare actor patches to native paving.
            context_rois[name] = rgb_summary(native[round(y0*2/3):round(y1*2/3), round(x0*2/3):round(x1*2/3)])
        snapshot = record.get('scene_snapshot') or {}
        native_rows.append({
            'frame': frame, 'png_sha256': actual_sha, 'bytes': frame_path.stat().st_size,
            'dimensions': list(picture.size), 'fps': record['fps'], 'samples': record['samples'],
            'engine': record['engine'], 'device': record['device'], 'source': record['source'],
            'camera_lens_mm': record['camera']['lens'], 'camera_matrix_world': record['camera']['matrix_world'],
            'fx_source_sha256': FX_SHA, 'fx_state_exactly_matches_frozen_source': True,
            'characters_included': builder['characters_included'],
            'reaction_world_details_present': 'reaction_world_details' in builder,
            'later_world_revision_in_this_image': False,
            'actor_pose_status': builder['interaction_registry']['pose_status'],
            'actor_anchor_names': [a['interaction_id'] for a in builder['interaction_registry']['anchors']],
            'actor_occlusion_rules': builder['interaction_registry']['occlusion']['rules'],
            'crash_flash_opacity': builder['crash_atmosphere']['brief_impact_scattering_opacity'],
            'postimpact_dust_density': builder['crash_atmosphere']['density_candidate'],
            'display_fade_finishing_applied': record['display_fade_finishing']['applied'],
            'context_only_rois_not_albedo_or_transmittance': context_rois,
            'saved_scene_status': snapshot.get('status'),
            'resource_external_missing_before_save': (snapshot.get('resources_before_save') or {}).get('unpacked_external_resources'),
        })

    envelope_rows = []
    for frame in (534, 542, 546, 550, 554, 558, 559):
        state = fx.smoke_state(frame)
        origin = np.asarray(camera.camera_basis(frame)['origin'])
        actor_probes = {}
        for label, point in PROBE_CENTERS.items():
            vec = np.asarray(point)-origin
            distance = float(np.linalg.norm(vec))
            direction = vec/distance
            total_end = far_exit(origin, direction, state)
            foreground = ray_integral(origin, direction, distance, state)
            full = ray_integral(origin, direction, total_end, state)
            foreground['pixel1080'] = rounded(np.asarray(camera.project_native(point, frame)[:2]))
            foreground['world_center_m'] = list(point)
            foreground['full_field_no_scene_occluders_integral'] = full['unit_noise_envelope_integral']
            foreground['envelope_fraction_before_actor_plane'] = rounded(
                foreground['unit_noise_envelope_integral']/full['unit_noise_envelope_integral'])
            actor_probes[label] = foreground
        ray_rois = {}
        for label in ('upper_clear_sky', 'left_road_mid', 'left_road_low', 'right_background'):
            x0, y0, x1, y1 = SOURCE_ROIS[label]
            pixel = ((x0+x1)/2, (y0+y1)/2)
            direction = np.asarray(camera.pixel_ray(pixel, frame, normalize=True))
            ray_rois[label] = ray_integral(origin, direction, far_exit(origin, direction, state), state)
            ray_rois[label]['pixel1080'] = list(pixel)
            ray_rois[label]['end_kind'] = 'FIELD_BOUNDARY_WITHOUT_SCENE_OCCLUDERS'
        main = state['lobes'][0]
        envelope_rows.append({
            'frame': frame, 'camera': camera.camera_pose(frame), 'actor_probes': actor_probes,
            'context_envelope_probes': ray_rois,
            'primary_lobe_center_m': main['center_world_m'],
            'primary_lobe_sigma_m': main['sigma_m'],
            'primary_depth_FWHM_m': rounded(2*math.sqrt(2*math.log(2))*main['sigma_m'][1]),
            'primary_depth_FWHM_in_coarse_noise_base_units': rounded(2*math.sqrt(2*math.log(2))*main['sigma_m'][1]*.85),
            'primary_depth_FWHM_in_fine_noise_base_units': rounded(2*math.sqrt(2*math.log(2))*main['sigma_m'][1]*3.1),
            'primary_center_in_advected_noise_coordinates_m': rounded(np.asarray(main['center_world_m'])-state['noise_drift_world_m']),
        })

    anchor = next(row for row in envelope_rows if row['frame'] == 542)
    for row in envelope_rows:
        row['primary_relative_noise_displacement_from_F542_m'] = rounded(
            np.asarray(row['primary_center_in_advected_noise_coordinates_m'])-
            anchor['primary_center_in_advected_noise_coordinates_m'])

    result = {
        'schema': 'V01_R12G_S24_PREIMPACT_READONLY_DEPTH_MORPHOLOGY_AUDIT_R01',
        'status': 'READONLY_EVIDENCE_AND_PROBE_SPEC_NOT_VISUAL_OR_MOTION_PASS',
        'reference': {'sha256': REFERENCE_SHA, 'frames': [534, 559], 'count': 26,
                      'dimensions': [1080, 1920], 'fps': 24, 'timestamp_basis': 'ZERO_BASED_SOURCE_FRAME_DIVIDED_BY_24',
                      'all_26_frames_visually_inspected_through_video_tool': True,
                      'pixels_exported': False},
        'producer': {'run_id': RUN_ID, 'commit': G_COMMIT, 'job_receipt_sha256': sha(receipts_dir/'job_receipt.json'),
                     'frame_records_sha256': sha(records_path), 'native_status': job['status'],
                     'fx_sha256': sha(fx_path), 'camera_sha256': sha(camera_path),
                     'script_sha256': sha(__file__)},
        'roi_coordinates': {k: list(v) for k, v in SOURCE_ROIS.items()},
        'roi_method': 'RGB uint8 decoded by FFmpeg; fixed native-source rectangles; eye dark/light quantile tails of display luma.',
        'roi_limits': [
            'Display contrast is not source alpha, transmittance, tau, or similarity.',
            'The source actor grows independently of the fitted background camera; small patch membership changes remain.',
            'Context patches do not share identical geometry/material in source and native; means are context diagnostics only.',
            'The source has a dark vignette; road RGB cannot isolate smoke from material, shadow, or finishing.',
        ],
        'source_measurements': source_rows, 'native_receipts': native_rows,
        'numeric_envelope': envelope_rows,
        'numeric_limits': [
            'No Blender execution, shader-noise sampling, mesh ray intersection, radiative transfer, or local image construction.',
            'The node Gaussian/bounds/height envelope is integrated at factor 1.0; .1 and 1.55 are shader multiplier bounds, not confidence intervals.',
            'The actor plane at Y=-.3 inherits the stand depth; anatomical heights are diagnostic placements, not approved actor anatomy.',
            'Full-field rays stop at the volume boundary without scene occluders; background depth is an upper-path approximation.',
            'Noise base units across the Gaussian FWHM are not an exact number of independent samples or a noise correlation measurement.',
        ],
        'proposed_native_probe': {
            'scope': 'SEPARATE_QA_SCENE_OR_EXPLICIT_AUDIT_MODE_NEVER_BEAUTY',
            'frames': [546, 558], 'world_centers_m': PROBE_CENTERS,
            'patch_pair_geometry': 'Two adjacent 0.06m wide x 0.05m tall neutral emissive quads in fixed XZ plane Y=-.3; centers X=2.065 and2.135 at each listed Z.',
            'emission_linear_values': [.02, .80],
            'visibility': 'Camera only; exclude from shadow, diffuse, glossy, transmission and volume-scatter lighting. Native validation must prove no noncamera contribution.',
            'on_off_comparison': 'Same camera/world/field/seed: smoke-on vs smoke-off audit twins. Use scene-linear pre-AgX/pre-glare EXR for patch contrasts; also inspect final display output.',
            'four_rows_role': ['lower-torso-height extinction', 'chest-height extinction', 'source-eye-height extinction', 'hair/head-height extinction'],
            'depth_limit': 'Fixed inherited actor stand depth is a measurement plane, not a final 3D actor or a new character method.',
            'beauty_preservation': 'No probe collection, material, light, API hook or changed render flag may enter production beauty; compare before/after scene/object/resource signatures.',
            'followup': 'Final A/A+B artwork must itself participate in world volume depth; a native diagnostic chart cannot approve final acting or occlusion.',
        },
        'production_modified': False, 'local_blender_used': False,
        'visual_pass': False, 'motion_pass': False,
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n')
    print(json.dumps({'output': str(output), 'sha256': sha(output), 'native_frames_verified': [v['frame'] for v in native_rows],
                      'source_count': len(source_rows), 'envelope_frames': len(envelope_rows)}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    parser.add_argument('--evidence', required=True)
    parser.add_argument('--reference', required=True)
    parser.add_argument('--output', required=True)
    run(parser.parse_args())
