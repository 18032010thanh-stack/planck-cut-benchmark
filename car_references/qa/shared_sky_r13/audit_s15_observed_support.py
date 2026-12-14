"""Read-only Q290 reflected-ray support against the current S15 camera path.

Decodes four already rendered native EXRs with the frozen analysis helper.
No Blender, reference raster input, fitting, source edits or rendering.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import sys

import numpy as np
from PIL import Image


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def unit(value):
    value = np.asarray(value, dtype=np.float64)
    return value/np.maximum(np.linalg.norm(value, axis=-1, keepdims=True), 1e-30)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--workspace', type=Path, required=True)
    args = p.parse_args()
    root = args.workspace/'planck-cut-benchmark'
    sys.path.insert(0, str(root))
    from car_references.video01.campus_relative_motion import camera_pose
    from car_references.video01.location_campus import campus_appearance_profile

    old = root/'car_references/qa/clean_paint_r12/actual_q'
    analysis = json.loads((old/'F000290_COMPONENT_ANALYSIS.json').read_text())
    spatial = json.loads((old/'SPATIAL_COMPONENT_ANALYSIS.json').read_text())['frames']['290']
    evidence = args.workspace/'evidence/r12q290_selective'
    spec = importlib.util.spec_from_file_location('frozen_Q290_analysis', evidence/'analyze_native_components_frozen_Q.py')
    C = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(C)
    assert sha(C.__file__) == analysis['processor_sha256']
    base = evidence/'receipts/paint_components/F000290'
    receipt_path = base/'component_probe_receipt.json'
    assert sha(receipt_path) == 'efa758a9e1b2966b4a966062e741b132ca177002e1d1da676c86ff0e3d316ccf'
    receipt = json.loads(receipt_path.read_text())
    rows = {v['file']: v for v in receipt['files']}
    native = json.loads((base/'production_scene_fingerprint_payload.json').read_text())
    hood = json.loads((base/'native_hood_normals_and_contact.json').read_text())
    for name in ('production_scene_fingerprint_payload.json', 'native_hood_normals_and_contact.json'):
        assert sha(base/name) == rows[name]['sha256']
    png = evidence/'frames/frame_000290.png'
    assert sha(png) == spatial['native_PNG_sha256']

    decoded = evidence/'decoded_linear_gbrapf32le'
    decoded.mkdir(exist_ok=True)
    passes, verified = {}, {}
    for name in ('position_xyz', 'normal_xyz', 'paint_coverage', 'combined_pre_compositor'):
        source = base/(name+'_0290.exr')
        row = rows[source.name]
        assert source.stat().st_size == row['bytes'] and sha(source) == row['sha256']
        header = C.probe_contract().read_exr_header(source)
        C.probe_contract().validate_capture_exr_header(header, (720, 1280))
        assert header == row['header']
        target = decoded/(name+'.f32')
        if not target.exists():
            C.decode_float32(source, (720, 1280), target)
        digest = sha(target)
        assert digest == analysis['decode_records'][name]['decoded_sha256']
        passes[name] = np.memmap(target, dtype='<f4', mode='r', shape=(4, 1280, 720))
        verified[name] = {'native_sha256': row['sha256'], 'decoded_sha256': digest}
    paint, _ = C.validate_masks(passes)
    position, normal = C.rgb(passes['position_xyz']), C.rgb(passes['normal_xyz'])
    hood_mask, _, hood_info = C.hood_membership(position, paint, hood)
    assert hood_info == analysis['analysis']['hood_mask']
    angle, _, _ = C.ray_geometry(position, normal, native, receipt)
    pixels = np.asarray(Image.open(png).convert('RGB'), dtype=np.float64)/255
    luma = np.array([.2126, .7152, .0722])
    broad = (hood_mask & (pixels@luma >= .65)
             & (pixels.min(2)/np.maximum(pixels.max(2), 1e-12) >= .65)
             & (angle > 10.))
    assert int(broad.sum()) == spatial['regions']['native_display_pale_outside_10deg']['pixels'] == 2110
    assert int(hood_mask.sum()) == 17310
    camera_native = np.asarray(native['camera']['matrix'])
    view = unit(camera_native[:3, 3]-position)
    nn = unit(normal)
    rays = unit(2*np.sum(view*nn, axis=-1, keepdims=True)*nn-view)

    def basis(frame):
        c = camera_pose(frame)
        forward = unit(np.asarray(c['target'])-c['location'])
        r = unit([forward[1], -forward[0], 0.])
        u = np.cross(r, forward)
        roll = c['roll']
        return forward, r*math.cos(roll)+u*math.sin(roll), u*math.cos(roll)-r*math.sin(roll)

    def planes(frame):
        c = camera_pose(frame)
        forward, right, up = basis(frame)
        ty = 18./c['lens']
        tx = ty*9./16.
        sy = 2*c['shift_y']*ty
        # Vertical shift is essential: the S15 frustum is asymmetric.
        return unit([forward*tx+right, forward*tx-right,
                     forward*(ty+sy)-up, forward*(ty-sy)+up])

    def margin(ds, frames):
        best = np.full(len(ds), -1.)
        for frame in frames:
            best = np.maximum(best, (ds@planes(float(frame)).T).min(1))
        return np.degrees(np.arcsin(np.clip(best, -1, 1)))

    def stats(values):
        return {'count': int(len(values)), 'min': float(values.min()),
                'max': float(values.max()), 'mean': float(values.mean()),
                'p05_p50_p95': np.quantile(values, [.05, .5, .95]).tolist()}

    def measure(ds, frames):
        m = margin(ds, frames)
        return {'pixels': int(len(ds)), 'inside': int((m >= 0).sum()),
                'inside_fraction': float((m >= 0).mean()),
                'margin_degrees': stats(m),
                'interior_sensitivity': {str(t): {'count': int((m >= t).sum()),
                                                'fraction': float((m >= t).mean())}
                                         for t in (1., 3., 5.)}}

    frames = {'five': [279, 282, 285, 288, 290],
              'all_integer': list(range(279, 291)),
              'quarter_frame_diagnostic': np.arange(279., 290.00001, .25).tolist()}
    current = camera_pose(290)
    forward, right, up = basis(290)
    matrix = np.eye(4)
    matrix[:3, :3] = np.stack([right, up, -forward], axis=1)
    matrix[:3, 3] = current['location']
    max_error = float(np.abs(matrix-camera_native).max())
    assert max_error < 1e-6
    # Independent point projection through the recorded native matrix checks
    # the asymmetric shifted-frustum classification at the recovered frame.
    broad_rays = rays[broad]
    q_local = broad_rays@camera_native[:3, :3]
    depth = -q_local[:, 2]
    focal = 1920*native['camera']['data']['lens']/native['camera']['data']['sensor_height']
    px = 540+focal*q_local[:, 0]/depth
    py = 960+1920*native['camera']['data']['shift_y']-focal*q_local[:, 1]/depth
    projected_inside = (depth > 0)&(px >= 0)&(px <= 1080)&(py >= 0)&(py <= 1920)
    plane_inside = margin(broad_rays, [290]) >= 0
    assert np.array_equal(projected_inside, plane_inside)
    profile = campus_appearance_profile(290)
    nodes = {n['name']: n for n in native['world']['graph']['nodes']}
    native_clear = nodes['S15 observed teal clear atmosphere']['color_ramp']['elements']
    intended = [[z, [*rgb, 1.]] for z, rgb in profile['clear_sky_palette']]
    assert np.allclose(np.array([x[0] for x in native_clear]), np.array([x[0] for x in intended]), atol=1e-7, rtol=0.)
    assert np.allclose(np.array([x[1] for x in native_clear]), np.array([x[1] for x in intended]), atol=1e-7, rtol=0.)
    source_path = root/'car_references/video01/location_campus.py'
    assert sha(source_path) == receipt['source_file_sha256']['car_references/video01/location_campus.py']
    out = args.workspace/'research/clean_reflection_r13'
    out.mkdir(exist_ok=True)
    cache = out/'private_Q290_broad_reflected_directions.npz'
    np.savez_compressed(cache, rays=rays[broad], positions=position[broad], normals=nn[broad],
                        broad_pixel_indices=np.flatnonzero(broad))
    result = {
        'schema': 'S15_CURRENT_CAMERA_OBSERVED_SUPPORT_READONLY_R01',
        'source_of_rays': {'run_id': 49183610489, 'source_sha': '6682b411b5e07eb15c18cf05691506623e4081b4',
                           'receipt_sha256': sha(receipt_path), 'PNG_sha256': sha(png),
                           'not_current_D_AOV': True},
        'script_sha256': sha(__file__),
        'archive_verification': json.loads((evidence/'SELECTIVE_EXTRACTION_PROOF.json').read_text()),
        'recovered_decoded_hashes_equal_frozen_Q_analysis': verified,
        'frozen_analysis_processor_sha256': sha(C.__file__),
        'frozen_EXR_contract_sha256': sha(evidence/'native_component_probe.py'),
        'native_hood_count': int(hood_mask.sum()), 'native_broad_count': int(broad.sum()),
        'broad_selection': 'actual Q native PNG displayY>=.65, min/maxRGB>=.65, native hood, reflected SUN angle>10 degrees',
        'frames': frames,
        'broad_mask_support': {k: measure(rays[broad], f) for k, f in frames.items()},
        'entire_hood_support': {k: measure(rays[hood_mask], f) for k, f in frames.items()},
        'broad_per_frame': {str(f): measure(rays[broad], [f]) for f in range(279, 291)},
        'current_camera_Q290_native_matrix_max_abs_error': max_error,
        'native_Q290_direct_projection_check': {
            'inside_pixels': int(projected_inside.sum()),
            'all_classifications_equal_shifted_plane_method': True,
            'method': 'Recorded native camera matrix, focal length and shifted image principal point; no camera refit'},
        'shift_y_included': current['shift_y'],
        'five_frusta_inward_world_planes': {str(f): planes(f).tolist() for f in frames['five']},
        'palette': {
            'current_module_SHA_equals_native_Q': sha(source_path),
            'current_relative_camera_module_SHA': sha(root/'car_references/video01/campus_relative_motion.py'),
            'native_clear_palette_matches_current': True,
            'fixed_world_altitude_palette': profile['clear_sky_palette'],
            'camera_following_or_frame_specific_palette': False,
            'profile_per_frame_difference_except_frame': any({k: v for k, v in campus_appearance_profile(f).items() if k != 'frame'} != {k: v for k, v in profile.items() if k != 'frame'} for f in range(279, 291)),
            'independent_source_pixel_to_world_anchor_table_exists': False,
            'limit': 'Original campus appearance notes record approximate RGB patches but no pixel XY-to-worldZ table. Camera/module identity excludes a newly stale camera anchor; it does not prove source radiometry or cloud morphology.'},
        'private_ray_cache_sha256': sha(cache),
        'limits': [
            'Counts use actual recovered Q per-pixel rays and masks, not separate angular percentile products.',
            'Frusta denote camera angular coverage, not source-confirmed unoccluded sky at every interior direction.',
            'Q is the historical material/lighting state; current D exact component fractions require a new native probe.',
            'Ideal rays do not describe the full finite-roughness lobe.',
            'Five and integer frame unions are finite samples. Quarter-frame union is a finer motion diagnostic, not a symbolic proof of continuous-path support.',
            'No support expansion, production candidate, field gain, hook, Blender invocation or render is made by this audit.'],
    }
    target = root/'car_references/qa/shared_sky_r13/S15_CURRENT_CAMERA_OBSERVED_SUPPORT.json'
    target.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps({'output': str(target), 'sha256': sha(target),
                      'broad': result['broad_mask_support'],
                      'hood': result['entire_hood_support']['all_integer'],
                      'camera_error': max_error}, indent=2))


if __name__ == '__main__':
    main()
