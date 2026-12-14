"""Reproduce S07 geometry/contact/optical contracts without invoking Blender.

Uses the locked CC0 decoded Tevy mesh and frozen measurement coordinates.
No supplied film pixels are read or written by this numeric audit.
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

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'qa')]
from native_photo_phone_projection import native_geometry, contour_residual
from audit_v01_photo_phone_numeric import ray_surface
from video01 import listing_phone_motion_refinement as phone
from video01 import photo_phone_refinement as shared_ui


def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def ast_digest(node): return hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()


def normalized_shared_case(text):
    tree = ast.parse(text)
    tree.body[0].value.value = 'DOC'
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'PHONE_INTERVALS' for t in node.targets):
            values = ast.literal_eval(node.value); values.pop(7, None)
            node.value = ast.parse(repr(values), mode='eval').body
        if isinstance(node, ast.FunctionDef) and node.name == 'build_physical_phone_case':
            exact = 'shot == 7 and (interval != PHONE_INTERVALS[7] or not 125 <= frame <= 151)'
            node.body = [row for row in node.body if not (isinstance(row, ast.If) and ast.unparse(row.test) == exact)]
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and node.value in (
                'The shared physical phone is scoped to S03–S06 and S17/S18',
                'The shared physical phone is scoped to S03–S07 and S17/S18'):
            node.value = 'SCOPE_MESSAGE'
    return ast_digest(tree)


def rounded(cx, cy, width, height, radius):
    left, top = cx-width/2, cy-height/2
    points = []
    for x, y, angle in ((left+width-radius, top+radius, -90),
                         (left+width-radius, top+height-radius, 0),
                         (left+radius, top+height-radius, 90),
                         (left+radius, top+radius, 180)):
        for k in range(13):
            a = math.radians(angle+k*90/12)
            points.append((x+radius*math.cos(a), y+radius*math.sin(a)))
    return np.array(points)


def ui_points(points, front=0.):
    return np.array([shared_ui.ui_local(p, front) for p in points])*(4/3)


def project(points, frame): return np.array(phone.project_native(points, frame))
def bounds(points): return [*np.min(points, axis=0).tolist(), *np.max(points, axis=0).tolist()]


def line_distances(points, ends):
    a, b = ends; d = b-a
    delta = np.asarray(points)-a
    return (d[0]*delta[:, 1]-d[1]*delta[:, 0])/np.linalg.norm(d)


def range_guard_from_production(text):
    """Execute the actual guard prefix, with no Blender imports/construction."""
    module = ast.parse(text)
    interval = next(n for n in module.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'PHONE_INTERVALS' for t in n.targets))
    fn = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == 'build_physical_phone_case')
    rows = []
    for node in fn.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id == '_validate_pose': break
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.Expr)): continue
        rows.append(node)
    rows.append(ast.Return(value=ast.Name(id='interval', ctx=ast.Load())))
    probe = ast.FunctionDef(name='production_guard', args=fn.args, body=rows, decorator_list=[])
    scope = {}; exec(compile(ast.fix_missing_locations(ast.Module(body=[interval, probe], type_ignores=[])), '<actual S07 guard prefix>', 'exec'), scope)
    accepted, rejected = [], []
    for frame, shot, requested in [(f, 7, None) for f in range(125, 152)]+[(125, 7, (125, 151)), (63, 3, None), (95, 5, None), (335, 17, None), (358, 18, None)]:
        value = scope['production_guard'](frame, shot, None, None, interval=requested)
        accepted.append({'frame': frame, 'shot': shot, 'interval': list(value)})
    for frame, shot, requested in [(124, 7, None), (152, 7, None), (124, 7, (124, 151)), (125, 7, (124, 151)), (125.5, 7, None), (125, 2, None)]:
        try: scope['production_guard'](frame, shot, None, None, interval=requested)
        except ValueError as error: rejected.append({'frame': frame, 'shot': shot, 'interval': requested, 'error': str(error)})
        else: raise RuntimeError('Production scope guard accepted an invalid S07 request')
    return {'accepted': accepted, 'rejected': rejected, 'actual_production_guard_AST_used': True}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--phone', type=Path, default=ROOT/'assets/decoded/smartphone.glb')
    parser.add_argument('--output', type=Path, default=ROOT/'qa/V01_R12_S07_RIGID_PHONE_NUMERIC.json')
    args = parser.parse_args()
    input_path = ROOT/'qa/V01_R12_S07_RIGID_PHONE_FIT_INPUT.json'
    data = json.loads(input_path.read_text())
    native = native_geometry(args.phone); vertices = native['body']['vertices']
    shared_path = ROOT/'video01/physical_phone.py'; shared_text = shared_path.read_text()
    normalized = normalized_shared_case(shared_text)
    expected = '975a2e3d71d8c085393a1c9e91dbaa1462c90352687d3384093ea414fc05b301'
    if normalized != expected: raise RuntimeError('Protected Q shared phone logic changed beyond explicit S07 extension')
    function = next(n for n in ast.parse(shared_text).body if isinstance(n, ast.FunctionDef) and n.name == 'build_s03_s05_phone')
    if ast_digest(function) != data['physical_existing_build_s03_s05_AST_sha256']:
        raise RuntimeError('Q S03/S05 unit normalization or builder changed')
    for relative, names in data['protected_factory_function_AST_sha256'].items():
        tree = ast.parse((ROOT.parent/relative).read_text())
        for name, expected_hash in names.items():
            function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
            if ast_digest(function) != expected_hash: raise RuntimeError('Protected UI factory changed: '+name)
    guards = range_guard_from_production(shared_text)
    observed = {row['frame']: row for row in data['straight_edge_observations_and_A_B_quad_tradeoff']+data['unfit_intermediate_holdout_observations']}
    rows = []; matrices = []
    for frame in range(125, 152):
        state = phone.phone_pose(frame); matrix = np.array(state['rotation'])
        world = vertices@matrix.T+state['position']; pixels = project(vertices, frame)
        origin, right, up, forward = map(np.array, phone.camera_basis(frame)); depths = (world-origin)@forward
        ortho = float(np.max(abs(matrix.T@matrix-np.eye(3)))); determinant = float(np.linalg.det(matrix))
        if ortho > 1e-12 or abs(determinant-1.) > 1e-12 or depths.min() < .10:
            raise RuntimeError('Rigid phone matrix or observer clearance failed')
        row = {'frame': frame, 'world_position_m': state['position'], 'world_rotation_matrix': state['rotation'],
               'camera_relative_CV_position_m': state['camera_relative_cv_position_m'],
               'camera_relative_rotvec': state['camera_relative_cv_rotvec'],
               'camera_depth_range_m': [float(depths.min()), float(depths.max())],
               'native_case_bounds1080': bounds(pixels), 'ground_clearance_m': float(world[:, 2].min()),
               'rotation_orthogonality_max_error': ortho, 'rotation_determinant': determinant,
               'inferred_continuation_under_transition': frame > 141}
        if frame in observed:
            points = sum((v['points'] for v in observed[frame]['lines'].values()), [])
            error, hull = contour_residual(pixels, points)
            row.update(measurement_fit_key=frame in (125, 129, 135, 141),
                       contour_component_RMS_px1080=float(np.sqrt(np.mean(error*error))),
                       contour_maxpoint_distance_px1080=float(np.linalg.norm(error, axis=1).max()),
                       observed_points_count=len(points), projected_native_hull1080=hull.tolist())
        rows.append(row); matrices.append(matrix)
    continuity = []
    for frame in (129., 135., 141., 143.):
        epsilon = 1e-5
        v0 = np.r_[phone._sample(frame-epsilon, 1), phone._sample(frame-epsilon, 2)]
        v1 = np.r_[phone._sample(frame, 1), phone._sample(frame, 2)]
        v2 = np.r_[phone._sample(frame+epsilon, 1), phone._sample(frame+epsilon, 2)]
        mismatch = abs((v1-v0)/epsilon-(v2-v1)/epsilon)
        continuity.append({'absolute_frame': frame, 'left_right_derivative_position_max_m_per_frame': float(mismatch[:3].max()),
                           'left_right_derivative_rotvec_max_rad_per_frame': float(mismatch[3:].max()), 'finite_difference_half_step_frames': epsilon})
    ui_rows = []
    for key, obs in data['secondary_UI_hard_landmarks1080'].items():
        frame = int(key); item = {'frame': frame, 'fixed_layout_calibration': frame < 141}
        for name, old, new, box in (
                ('notch', rounded(557.5, 435.5, 215, 65, 29), rounded(*phone.NOTCH_DESIGN), obs['notch_bbox1080']),
                ('selected_blue', rounded(491.5, 1634, 163, 64, 31), rounded(491.5+phone.SELECTOR_SHIFT_DESIGN[0], 1634+phone.SELECTOR_SHIFT_DESIGN[1], 163, 64, 31), obs['Photo_bbox1080'])):
            before = np.array(bounds(project(ui_points(old), frame))); after = np.array(bounds(project(ui_points(new), frame)))
            item[name] = {'observed_bbox1080': box, 'baseline_bbox1080': before.tolist(), 'candidate_bbox1080': after.tolist(),
                          'baseline_bbox_component_RMS_px': float(np.sqrt(np.mean((before-box)**2))),
                          'candidate_bbox_component_RMS_px': float(np.sqrt(np.mean((after-box)**2)))}
        for version, centre in (('baseline', (574., 1444.)), ('candidate', phone.SHUTTER_CENTER_DESIGN)):
            ry = 65.*(.0725898/668.)/(.15/1346.)
            points = [(centre[0]+65.*math.cos(k*math.tau/64), centre[1]+ry*math.sin(k*math.tau/64)) for k in range(64)]
            error, hull = contour_residual(project(ui_points(points), frame), obs['shutter_outer_arc1080'])
            item['shutter_'+version] = {'fixed_design_centre': centre, 'physical_radius_m': 65.*.0725898/668.*4/3,
                'outer_arc_distance_RMS_px1080': float(np.sqrt(np.mean(np.sum(error*error, axis=1)))),
                'outer_arc_maxpoint_px1080': float(np.linalg.norm(error, axis=1).max())}
        for version, bottom in (('baseline', 1587.), ('candidate', phone.CAPTURE_RECT_DESIGN[3])):
            points = ui_points([(246., bottom), (886., bottom)])
            points[:, 1] = float(native['screen']['vertices'][0, 1])
            error = line_distances(obs['capture_lower_edge1080'], project(points, frame))
            item['capture_bottom_'+version] = {'fixed_design_y': bottom, 'line_RMS_px1080': float(np.sqrt(np.mean(error*error))), 'line_max_px1080': float(np.max(abs(error)))}
        ui_rows.append(item)
    native_contacts = {}
    shutter = np.array(shared_ui.ui_local(phone.SHUTTER_CENTER_DESIGN)); shutter[1] = -.10
    requests = [('phone_hold', 'body', (.10, .0005, -.022), (-1., 0., 0.), (0., 0., 1.)),
                ('phone_shutter', 'screen', shutter, (0., 1., 0.), (1., 0., 0.)),
                ('phone_bottom_support', 'body', (0., .0005, -.10), (0., 0., 1.), (1., 0., 0.))]
    for name, mesh, origin, direction, tangent in requests:
        hit = ray_surface(native[mesh]['vertices'], native[mesh]['triangles'], np.array(origin)*4/3, direction)
        n = np.array(hit['normal']); t = np.array(tangent); t -= n*(t@n); t /= np.linalg.norm(t)
        hit['surface_source_mesh'] = mesh; hit['tangent_local'] = t.tolist(); hit['transformed_canaries'] = []
        for frame in (125, 129, 135, 141, 147):
            state = phone.phone_pose(frame); matrix = np.array(state['rotation']); point = np.array(hit['point_physical_local_m'])
            hit['transformed_canaries'].append({'frame': frame, 'world_m': (matrix@point+state['position']).tolist(),
                'pixel1080': phone.project_native([point], frame)[0], 'normal_world': (matrix@n).tolist(),
                'tangent_world': (matrix@t).tolist(), 'normal_tangent_dot': float((matrix@n)@(matrix@t))})
        hit['anatomical_contact_pass'] = False
        hit['Blender_evaluated_polygon_index_still_required'] = True
        native_contacts[name] = hit
    camera = []
    for actual in data['H_actual_camera_receipts']:
        frame = actual['frame']; origin, right, up, forward = phone.camera_basis(frame)
        expected = np.eye(4); expected[:3, :3] = np.array([right, up, np.negative(forward)]).T; expected[:3, 3] = origin
        difference = float(np.max(abs(expected-np.array(actual['camera']['matrix_world']).reshape(4, 4))))
        if difference > 5e-6 or actual['camera']['lens'] != 52.: raise RuntimeError('Actual H camera does not support the numeric fit')
        camera.append({'frame': frame, 'H_camera_matrix_max_difference': difference, 'receipt_sha256': actual['receipt_sha256'], 'same_52mm_vertical36_gate': True})
    legacy_height = .55*36/52*1346/1920
    speed = np.linalg.norm(np.diff([row['world_position_m'] for row in rows], axis=0), axis=1)*24
    output = {'schema': 'V01_R12_S07_RIGID_PHONE_NUMERIC_R01',
              'status': 'PURE_NUMERIC_CONTRACTS_CHECKED_NATIVE_BEAUTY_AND_24FPS_QA_PENDING',
              'input_sha256': digest(input_path), 'source_reference_sha256': phone.REFERENCE_SHA256,
              'module_sha256': {str(p.relative_to(ROOT)): digest(p) for p in (ROOT/'video01/listing_phone_motion_refinement.py', shared_path, ROOT/'video01/photo_phone_refinement.py', ROOT/'video01/phone.py')},
              'native_case': {'decoded_SHA256': digest(args.phone), 'body_vertices': len(vertices), 'source_body_triangles': len(native['body']['triangles']),
                              'metric_owner': 'physical_phone.build_physical_phone_case', 'uniform_scale': 4/3,
                              'physical_width_m': float(np.ptp(vertices[:, 0])), 'physical_height_m': float(np.ptp(vertices[:, 2])),
                              'native_screen_width_m': float(np.ptp(native['screen']['vertices'][:, 0])), 'adaptation': native['adaptation']},
              'option_A_metric_correction': {'formula': '.55*36/52*1346/1920', 'legacy_height_m': legacy_height, 'constant_whole_device_20cm_factor': .2/legacy_height,
                  'earlier_26_652cm_number_was_arithmetic_error': True, 'option_B_fit_independent_of_that_number': True},
              'protected_Q_shared_logic_normalized_AST_sha256': normalized,
              'existing_S03_S05_builder_AST_unchanged': True, 'existing_S17_S18_factory_AST_unchanged': True,
              'production_scope_guards': guards, 'actual_H_camera_optics_proof': camera,
              'rigid_phone_frames': rows, 'C1_numeric_checks': continuity, 'maximum_world_frame_step_speed_m_per_second': float(speed.max()),
              'secondary_fixed_UI_rows': ui_rows, 'native_triangle_contact_bindings': native_contacts,
              'Photo_clearance_m': .0001, 'Photo_clearance_camera_relative_UI_or_case_warp': False,
              'candidate_native_frames': [125, 129, 135, 141, 147], 'required_motion_scope': [125, 151],
              'Blender_called_locally': False, 'quality_pass': False, 'character_contact_pass': False,
              'residuals': ['The native Tevy glass is narrower than the source capture area; keep the authentic mesh and review exact native side borders.',
                            'F141 upper edge/notch distort optically; no rigid geometry or static UI is claimed to reproduce that deformation.',
                            'F142..151 pose is a C1 bounded continuation under the existing transition, not a solved transparent source pose.',
                            'Native UI material/occlusion, auxiliary capture sharpness/packing, final anatomy and continuous24FPS remain unverified.']}
    args.output.write_text(json.dumps(output, indent=2)+'\n')
    print(json.dumps({'output': str(args.output), 'SHA256': digest(args.output),
                      'case_fit_RMS': {r['frame']: r.get('contour_component_RMS_px1080') for r in rows if 'contour_component_RMS_px1080' in r},
                      'contact_source_triangles': {k: v['triangle'] for k, v in native_contacts.items()},
                      'max_world_speed_m_s': float(speed.max()), 'native_quality_pass': False}, indent=2))


if __name__ == '__main__': main()
