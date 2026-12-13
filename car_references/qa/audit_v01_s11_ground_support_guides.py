"""S11 fixed-support projection/source checks, with no Blender execution.

Default input contains measurements and hashes only. Optionally reproduce the
NCC source-patch check with a private --reference-dir; no pixels are written
into this public report or used by the production builder.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from video01.garage_camera_motion import camera_pose
from video01.garage_support_guides import support_guides, FRAME_RANGE, SURFACE_TOLERANCE_M


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def basis(frame):
    spec = camera_pose(frame)
    origin = np.array(spec['location']); forward = np.array(spec['target'])-origin
    forward /= np.linalg.norm(forward); right = np.cross(forward, (0, 0, 1)); right /= np.linalg.norm(right)
    up = np.cross(right, forward); angle = spec['roll']
    r = right*math.cos(angle)+up*math.sin(angle); u = up*math.cos(angle)-right*math.sin(angle)
    return origin, forward, r, u, 1920*spec['lens']/36., 960+1920*spec['shift_y']


def ground(pixel, frame=226):
    origin, forward, right, up, q, cy = basis(frame)
    ray = forward+right*(pixel[0]-540)/q+up*(cy-pixel[1])/q
    if ray[2] >= 0: raise RuntimeError('Measured support does not intersect the forward Z0 floor')
    return origin+ray*(-origin[2]/ray[2])


def project(point, frame):
    origin, forward, right, up, q, cy = basis(frame); delta = np.array(point)-origin
    depth = delta@forward
    if depth <= 0: raise RuntimeError('Support is behind the existing S11 camera')
    return np.array((540+q*(delta@right)/depth, cy-q*(delta@up)/depth))


def track(images, pixel, predicted):
    from scipy.signal import fftconvolve
    from scipy.ndimage import zoom
    x, y = map(int, pixel); template = images[226][y-14:y+15, x-14:x+15]
    rows = []
    for frame, point in predicted.items():
        cx, cy = (int(round(value)) for value in point); radius = 40
        left, top = cx-radius, cy-radius; region = images[frame][top:cy+radius+1, left:cx+radius+1]
        best = None
        for scale in np.linspace(.96, 1.04, 9):
            t = zoom(template, scale, order=1); t -= t.mean(); ones = np.ones(t.shape)
            total = fftconvolve(region, ones, mode='valid')
            energy = fftconvolve(region*region, ones, mode='valid')-total*total/t.size
            ncc = fftconvolve(region, t[::-1, ::-1], mode='valid')/np.sqrt(np.maximum(energy, 1e-9)*np.sum(t*t))
            yi, xi = np.unravel_index(ncc.argmax(), ncc.shape)
            observed = np.array((left+xi+(t.shape[1]-1)/2, top+yi+(t.shape[0]-1)/2))
            row = {'frame': frame, 'matched_template_point': observed.tolist(),
                   'ncc': float(ncc[yi, xi]), 'scale': float(scale)}
            if best is None or row['ncc'] > best['ncc']: best = row
        rows.append(best)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--reference-dir', type=Path)
    parser.add_argument('--output', type=Path, default=ROOT/'qa/V01_R12_S11_GROUND_SUPPORT_NUMERIC.json')
    args = parser.parse_args()
    input_path = ROOT/'qa/V01_R12_S11_GROUND_SUPPORT_SOURCE_TRACKS.json'
    data = json.loads(input_path.read_text())
    guides = support_guides()
    measured = {row['name']: row for row in data['original_tracking']['contacts']}
    images = {}
    if args.reference_dir:
        from PIL import Image
        for row in data['source_frames']:
            path = args.reference_dir/('frame_%06d.png' % row['frame'])
            if digest(path) != row['PNG_sha256']: raise RuntimeError('Source frame hash mismatch: '+str(path))
            image = Image.open(path)
            if image.size != (1080, 1920): raise RuntimeError('Source must use its full native1080 portrait gate')
            images[row['frame']] = np.asarray(image.convert('L'), dtype=float)
    # Source-declared current floor bounds only; GitHub must raycast the actual
    # mesh. Do not fabricate a local Blender floor to claim native validation.
    floor_bounds = ((-6.5, -6.5, -.2), (12.6, 8.5, 0.))
    records = {}
    for name, guide in guides.items():
        source = measured[name]; world = np.array(guide['world_m']); pixel = np.array(guide['observed_source_pixel1080'])
        expected = ground(pixel)
        assert np.max(abs(expected-world)) < 1e-10
        assert np.max(abs(np.array(source['world_ground_metres'])-world)) < 1e-10
        assert floor_bounds[0][0] < world[0] < floor_bounds[1][0] and floor_bounds[0][1] < world[1] < floor_bounds[1][1]
        predicted = {frame: project(world, frame) for frame in range(FRAME_RANGE[0], FRAME_RANGE[1]+1)}
        tracked = track(images, pixel, predicted) if images else source['rows']
        rows = []
        for row in tracked:
            frame = row['frame']; residual = predicted[frame]-row['matched_template_point']
            rows.append({'frame': frame, 'projected1080': predicted[frame].tolist(),
                         'measured1080': row['matched_template_point'], 'ncc': row['ncc'],
                         'residual_px': float(np.linalg.norm(residual))})
        rms = math.sqrt(sum(row['residual_px']**2 for row in rows)/len(rows))
        maximum = max(row['residual_px'] for row in rows)
        assert maximum <= guide['measurement_uncertainty_px1080']
        assert abs(rms-source['rms_projection_error_px']) < 1e-10
        # Four-pixel image-disc -> local XY ellipse, conditioned on this camera
        # and assumed horizontal floor; no hidden claim of camera certainty.
        jacobian = np.column_stack([(ground(pixel+axis)-ground(pixel-axis))/2 for axis in np.eye(2)])[:2]
        singular = np.linalg.svd(jacobian, compute_uv=False)*guide['measurement_uncertainty_px1080']
        records[name] = {'fixed_world_m': world.tolist(), 'role': guide['role'],
                         'all14_frames': rows, 'projection_RMS_px1080': rms,
                         'maximum_projection_error_px1080': maximum,
                         'source_pixel_uncertainty_disc_radius_px1080': guide['measurement_uncertainty_px1080'],
                         'conditioned_floor_XY_uncertainty_ellipse_semiaxes_m': singular.tolist(),
                         'uncertainty_limit': 'Pixel measurement only; systematic camera/floor/anatomy uncertainty is additional.',
                         'static_world_displacement_m': 0., 'joint_centre_or_pressure_centre_claimed': False}
    distances = {a+'__'+b: float(np.linalg.norm(np.array(guides[a]['world_m'])-guides[b]['world_m']))
                 for a in guides for b in guides if a < b}
    module = ROOT/'video01/garage_support_guides.py'; tree = ast.parse(module.read_text())
    assert not any(isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == 'bpy' and n.attr == 'ops' for n in ast.walk(tree))
    forbidden = {'build_vehicle', 'build_actor', 'new_mesh', 'add_mesh', 'render'}
    assert not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in forbidden for n in ast.walk(tree))
    for name in ('garage_camera_motion.py', 'common.py', 'garage_refinement.py'): ast.parse((ROOT/'video01'/name).read_text())
    out = {'schema': 'V01_R12_S11_GROUND_SUPPORT_NUMERIC_AUDIT',
           'status': 'PROJECTION_AND_STATIC_SCOPE_CHECKED_NATIVE_FLOOR_GUARD_AND_ANATOMY_PENDING',
           'input_sha256': digest(input_path), 'reference_sha256': data['reference_sha256'],
           'source_modules': {name: digest(ROOT/'video01'/name) for name in
              ('garage_support_guides.py', 'garage_camera_motion.py', 'common.py', 'garage_refinement.py')},
           'reference_pixels_read_for_retracking': bool(images), 'reference_pixels_embedded_or_runtime_input': False,
           'guide_count': len(guides), 'frame_range': FRAME_RANGE, 'contacts': records,
           'inter_guide_distances_m': distances, 'source_declared_floor_bounds_m': floor_bounds,
           'native_guard': {'ray_direction': [0, 0, -1], 'ray_height_above_candidate_m': .25,
                            'ray_maximum_distance_m': .50, 'allowed_surface_gap_m': SURFACE_TOLERANCE_M,
                            'requires_visible_real_floor_polygon_and_upward_normal': True,
                            'requires_matching_existing_camera': True,
                            'preserves_existing_objects_and_floor_mesh': True,
                            'native_executed': False},
           'independent_source_interpretation': data['independent_visual_semantics'],
           'legacy_repair_kneel_replaced': False, 'new_actor_artwork': False,
           'Blender_called_locally': False, 'visual_or_anatomical_contact_pass': False,
           'required_native_checks': ['Build at least F226 on GitHub with native floor/contact guard.',
                                      'Check actual219/226/232 receipts and same-frame actor-support projection when integrated.',
                                      'Validate final limb lengths, shoe patches, weight and drill-hand contact at A/A+B stage.']}
    args.output.write_text(json.dumps(out, indent=2)+'\n')
    print(json.dumps({'output': str(args.output), 'guide_count': len(guides),
                      'RMS_px1080': {name: value['projection_RMS_px1080'] for name, value in records.items()},
                      'max_px1080': {name: value['maximum_projection_error_px1080'] for name, value in records.items()},
                      'conditioned_uncertainty_m': {name: value['conditioned_floor_XY_uncertainty_ellipse_semiaxes_m'] for name, value in records.items()},
                      'native_executed': False}, indent=2))


if __name__ == '__main__': main()
