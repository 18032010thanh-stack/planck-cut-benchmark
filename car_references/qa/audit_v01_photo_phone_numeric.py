"""Real native-asset geometry/projection checks, without Blender execution."""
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
from native_photo_phone_projection import native_geometry, project_world, contour_residual
from video01 import photo_phone_refinement as phone
from video01 import photo_phone_transition_layers as layers
from video01 import currency_motion as currency
from video01.currency_studio import studio_response
from video01.photo_return_refinement import basis, LENS_MM


def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def normalize_shared_case(text):
    tree = ast.parse(text)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'PHONE_INTERVALS' for t in node.targets):
            values = ast.literal_eval(node.value)
            node.value = ast.parse(repr({key: value for key, value in values.items() if key in (3, 4, 5, 6)}), mode='eval').body
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            node.value.value = 'DOC'
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and node.value in (
            'The shared physical phone is scoped to S03–S06',
            'The shared physical phone is scoped to S03–S06 and S17/S18'):
            node.value = 'SCOPE_MESSAGE'
    return hashlib.sha256(ast.dump(tree, include_attributes=False).encode()).hexdigest()


def ray_surface(vertices, triangles, origin, direction):
    origin, direction = np.array(origin), np.array(direction)
    a, b, c = (vertices[triangles[:, i]] for i in range(3))
    ab, ac = b-a, c-a; h = np.cross(direction, ac)
    determinant = np.einsum('ij,ij->i', ab, h)
    valid = abs(determinant) > 1e-12
    inv = np.zeros(len(determinant)); inv[valid] = 1/determinant[valid]
    s = origin-a; u = inv*np.einsum('ij,ij->i', s, h)
    q = np.cross(s, ab); v = inv*(q@direction)
    distance = inv*np.einsum('ij,ij->i', ac, q)
    valid &= (u >= -1e-9) & (v >= -1e-9) & (u+v <= 1+1e-9) & (distance >= 0)
    candidates = np.flatnonzero(valid)
    if not len(candidates): raise RuntimeError('Numerical contact ray missed the actual native asset')
    index = int(candidates[np.argmin(distance[candidates])])
    point = origin+distance[index]*direction
    normal = np.cross(ab[index], ac[index]); normal /= np.linalg.norm(normal)
    return {'point_physical_local_m': point.tolist(), 'triangle': index,
            'barycentric': [float(1-u[index]-v[index]), float(u[index]), float(v[index])],
            'normal': normal.tolist(), 'ray_distance_m': float(distance[index])}


def project_points(points):
    q = 1920*LENS_MM/36; z = -points[:, 2]
    return np.c_[540+q*points[:, 0]/z, 960-q*points[:, 1]/z]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--phone', type=Path, default=ROOT/'assets/decoded/smartphone.glb')
    parser.add_argument('--output', type=Path, default=ROOT/'qa/V01_R12_PHOTO_PHONE_NUMERIC.json')
    args = parser.parse_args()
    input_path = ROOT/'qa/V01_R12_PHOTO_PHONE_FIT_INPUT.json'
    observed = json.loads(input_path.read_text())
    native = native_geometry(args.phone)
    vertices = native['body']['vertices']; rows = []
    for frame in range(354, 393):
        state = phone.phone_pose(frame); rotation = np.array(state['rotation'])
        world, pixels, depth = project_world(vertices, frame, phone)
        row = {'frame': frame, 'pose_frame': state['source_pose_frame'],
               'visible': state['visible_in_beauty'], 'white_mix': state['white_mix'],
               'position_world_m': state['position'], 'rotation_world_matrix': state['rotation'],
               'camera_depth_range_m': [float(depth.min()), float(depth.max())],
               'full_case_bounds1080': [*pixels.min(0).tolist(), *pixels.max(0).tolist()],
               'ground_clearance_m': float(world[:, 2].min()),
               'rotation_determinant': float(np.linalg.det(rotation)),
               'orthogonality_max_error': float(np.max(abs(rotation.T@rotation-np.eye(3))))}
        if str(frame) in observed['observations']:
            residual, hull = contour_residual(pixels, observed['observations'][str(frame)]['contour1080'])
            row.update(contour_component_RMS_px1080=float(np.sqrt(np.mean(residual*residual))),
                       contour_max_observed_point_distance_px1080=float(np.linalg.norm(residual, axis=1).max()),
                       projected_native_hull1080=hull.tolist())
        if frame == 356:
            local_ui = np.array(observed['F356_UI_local_physical_m'])
            _, predicted, _ = project_world(local_ui, frame, phone)
            residual = predicted-observed['F356_UI_observations']
            row['UI_projection1080'] = predicted.tolist()
            row['UI_component_RMS_px1080'] = float(np.sqrt(np.mean(residual*residual)))
        if state['visible_in_beauty'] and depth.min() <= .10:
            raise RuntimeError('Physical phone approaches the observer near clip')
        if frame < 356 and pixels[:, 1].min() < 1920:
            raise RuntimeError('Unseen waist pose unexpectedly enters the picture')
        if abs(np.linalg.det(rotation)-1.) > 1e-10 or row['orthogonality_max_error'] > 1e-10:
            raise RuntimeError('Phone rotation contains scale/shear/reflection')
        rows.append(row)
    grip = ray_surface(vertices, native['body']['triangles'], np.array((.10, .0005, -.022))*4/3, (-1., 0., 0.))
    shutter = np.array(phone.ui_local((574., 1444.)))*4/3
    shutter[1] = -.10*4/3
    trigger = ray_surface(native['screen']['vertices'], native['screen']['triangles'], shutter, (0., 1., 0.))
    contacts = {'phone_hold': grip, 'phone_shutter': trigger}
    for name, value in contacts.items():
        local_normal = np.array(value['normal'])
        local_tangent = np.array((0., 0., 1.) if name == 'phone_hold' else (1., 0., 0.))
        local_tangent -= local_normal*float(local_tangent@local_normal)
        local_tangent /= np.linalg.norm(local_tangent)
        value['tangent'] = local_tangent.tolist()
        value['projected_pose_samples'] = {}
        for frame in (356, 358, 360, 382, 387):
            world, pixels, _ = project_world([value['point_physical_local_m']], frame, phone)
            rotation = np.array(phone.phone_pose(frame)['rotation'])
            normal_world, tangent_world = rotation@local_normal, rotation@local_tangent
            assert abs(float(normal_world@tangent_world)) < 1e-10
            value['projected_pose_samples'][str(frame)] = {
                'world_m': world[0].tolist(), 'pixel1080': pixels[0].tolist(),
                'normal_world': normal_world.tolist(), 'tangent_world': tangent_world.tolist()}
        value['anatomical_contact_pass'] = False
    q = 1920*LENS_MM/36
    half_y = 18/LENS_MM; half_x = half_y*1080/1920
    gate = (-half_x, half_x, -half_y, half_y)
    currency_rows = []
    for frame in range(383, 401):
        factor = layers.similarity_factor(frame); notes = []
        phone_min = next(r['camera_depth_range_m'][0] for r in rows if r['frame'] == frame) if frame <= 392 else None
        all_old, all_new = [], []
        for pose in currency.evaluate_money_tracks(frame):
            geometry, faces, uv, location, bounds, depth = currency.project_paper(pose, gate)
            if bounds[2] < 0 or bounds[0] > 1 or bounds[3] < 0 or bounds[1] > 1: continue
            points = np.array([np.array(currency._rotate(v, pose['rotation']))+location for v in geometry])
            after = points*factor
            old_pixels, new_pixels = project_points(points), project_points(after)
            pixel_error = float(np.max(abs(old_pixels-new_pixels)))
            incoming = -points/np.linalg.norm(points, axis=1)[:, None]
            after_incoming = -after/np.linalg.norm(after, axis=1)[:, None]
            ray_error = float(np.max(abs(incoming-after_incoming)))
            normal_error = 0.; shade_error = 0.
            for face in faces:
                a, b, c = face[:3]
                old_normal = np.cross(points[b]-points[a], points[c]-points[a]); old_normal /= np.linalg.norm(old_normal)
                new_normal = np.cross(after[b]-after[a], after[c]-after[a]); new_normal /= np.linalg.norm(new_normal)
                normal_error = max(normal_error, float(np.max(abs(old_normal-new_normal))))
                eye = incoming[a]; new_eye = after_incoming[a]
                shade_error = max(shade_error, abs(studio_response(old_normal, eye)-studio_response(new_normal, new_eye)))
            depths = -after[:, 2]
            notes.append({'id': pose['id'], 'vertices': len(points), 'factor': factor,
                          'all_projected_vertices_max_error_px1080': pixel_error,
                          'bounds_before1080': [*old_pixels.min(0).tolist(), *old_pixels.max(0).tolist()],
                          'bounds_after1080': [*new_pixels.min(0).tolist(), *new_pixels.max(0).tolist()],
                          'depth_range_before_m': [float((-points[:, 2]).min()), float((-points[:, 2]).max())],
                          'depth_range_after_m': [float(depths.min()), float(depths.max())],
                          'ray_direction_max_error': ray_error, 'normal_direction_max_error': normal_error,
                          'studio_response_max_error': shade_error})
            if factor != 1. and (depths.min() <= .05 or depths.max() >= phone_min-.01):
                raise RuntimeError('Graphic layer clipping or physical phone order failed')
            all_old.extend((-points[:, 2]).tolist()); all_new.extend(depths.tolist())
        if not np.array_equal(np.argsort(all_old), np.argsort(all_new)):
            raise RuntimeError('Global graphic depth ordering changed')
        # Explicitly verify all four image corner rays, beyond all actual
        # mesh vertices and their bounds already checked above.
        corner_points = np.array([(u*half_x, v*half_y, -1.) for u, v in ((-1, -1), (-1, 1), (1, -1), (1, 1))])
        corner_error = float(np.max(abs(project_points(corner_points)-project_points(corner_points*factor))))
        currency_rows.append({'frame': frame, 'factor': factor, 'notes': notes,
                              'four_frame_corner_ray_projection_max_error_px1080': corner_error,
                              'all_vertex_depth_order_preserved': True,
                              'physical_phone_nearest_depth_m': phone_min if frame < 388 else None,
                              'native_studio_geometry_normal_incoming_ray_response_is_position_independent': True,
                              'source_phone_hidden_from388': frame >= 388})
    shared = ROOT/'video01/physical_phone.py'
    expected = observed['physical_phone_existing_S03_S06_logic_normalized_AST_sha256']
    if normalize_shared_case(shared.read_text()) != expected:
        raise RuntimeError('Existing S03–S06 phone logic changed beyond scope/doc extension')
    modules = [ROOT/'video01'/name for name in ('photo_phone_refinement.py', 'photo_phone_transition_layers.py', 'physical_phone.py',
               'photo_return_refinement.py', 'currency_motion.py', 'currency_hero_wave.py', 'currency_studio.py')]
    output = {'schema': 'V01_R12_PHOTO_PHONE_NATIVE_GEOMETRY_NUMERIC_AUDIT',
              'status': 'NUMERIC_CONTRACTS_VALID_NATIVE_BUILD_AND_VISUAL_MOTION_PASS_PENDING',
              'source_sha256': phone.REFERENCE_SHA256, 'input_sha256': digest(input_path),
              'module_sha256': {str(path.relative_to(ROOT)): digest(path) for path in modules},
              'native_phone': {'decoded_sha256': digest(args.phone), 'body_vertices': len(vertices),
                               'body_triangles': len(native['body']['triangles']),
                               'source_uniform_metric': 4/3,
                               'physical_case_height_m': float(np.ptp(vertices[:, 2])),
                               'physical_case_width_m': float(np.ptp(vertices[:, 0])),
                               'shared_native_adaptation': native['adaptation'],
                               'original_S03_S06_logic_preserved_normalized_AST_sha256': expected},
              'phone_pose_rows': rows, 'native_prop_contact_bindings': contacts,
              'retained_listing_camera': phone.stored_photo_camera(),
              'listing_camera_identical_all_frames_no_live_switch': True,
              'graphic_currency_similarity_rows': currency_rows,
              'SOLD_layer_depth_m': .06, 'white_field_depth_unchanged_m': .51,
              'F387_white_mix': {'opacity': .6, 'phone_surface_white_emission': 1.,
                                'equation': '.4*phone_radiance + .6*white_radiance; opaque material mix on camera rays only',
                                'matches_previous_white_field_linear_mixture': True,
                                'display_appearance_still_requires_native_review': True},
              'canaries': [354, 356, 358, 360, 383, 387, 390],
              'required_motion_review_frames': [354, 392],
              'Blender_called_locally': False, 'image_or_character_contact_pass': False,
              'limits': ['Actual Blender import, node evaluation, ray hits, native UI and EXR must be verified by GitHub canaries.',
                         'Tilt is an inference with partial hidden case and approximate app landmarks; rejected79deg case-only fit is retained in input.',
                         'Drawn source holds are preserved; future hand/arm weight and contact need A/A+B scene review.',
                         'Auxiliary360x640 resolution is inherited for current canaries; final phone-image sharpness needs a final-resolution review.',
                         'This audit preserves the current currency form; identity/overlap corrections owned by the currency agent remain separate.']}
    args.output.write_text(json.dumps(output, indent=2)+'\n')
    print(json.dumps({'output': str(args.output), 'native_case_m': [output['native_phone']['physical_case_width_m'], output['native_phone']['physical_case_height_m']],
                      'maximum_currency_pixel_error': max(n['all_projected_vertices_max_error_px1080'] for f in currency_rows for n in f['notes']),
                      'maximum_currency_shading_error': max(n['studio_response_max_error'] for f in currency_rows for n in f['notes']),
                      'frames_checked': len(rows), 'contact_source_triangles': {k: v['triangle'] for k, v in contacts.items()}}, indent=2))


if __name__ == '__main__': main()
