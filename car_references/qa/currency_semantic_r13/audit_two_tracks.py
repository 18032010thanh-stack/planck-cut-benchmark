"""Pure native-builder geometry/isolation audit; no Blender/render call."""
import argparse
import ast
import hashlib
import json
from unittest.mock import patch
from pathlib import Path

import numpy as np

from car_references.video01 import currency_motion as M
from car_references.video01 import currency_semantic_tracks_r13 as S
from car_references.video01.currency_optical_layer import source_optics
from car_references.qa.audit_v01_currency_pair_numeric import gate, project, triangle_intersections


def packed(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def visibility(selected, meshes):
    """First-hit ordering of native paper triangles, not a rendered mask."""
    cam = selected['cam']
    faces = selected['triangles'][::4]
    targets = cam[faces].mean(1)
    triangles = np.concatenate([m['cam'][m['triangles']] for m in meshes.values()])
    ids = np.concatenate([np.full(len(m['triangles']), i) for i, m in meshes.items()])
    e1, e2 = triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0]
    h = np.cross(targets[:, None, :], e2[None, :, :])
    det = np.einsum('tij,ij->ti', h, e1)
    valid = np.abs(det) > 1e-14
    inv = np.where(valid, 1./np.where(valid, det, 1.), 0.)
    source = -triangles[:, 0]
    u = np.einsum('tij,ij->ti', h, source)*inv
    q = np.cross(source, e1)
    v = np.einsum('ti,ji->tj', targets, q)*inv
    t = np.sum(e2*q, axis=1)[None, :]*inv
    hits = valid&(u >= -1e-8)&(v >= -1e-8)&(u+v <= 1.+1e-8)&(t > 1e-8)
    distances = np.where(hits, t, np.inf)
    index = np.argmin(distances, axis=1)
    winners = ids[index]
    return {'sampled_native_triangle_centroids': len(targets),
            'first_hit_id_counts': {str(i): int(np.count_nonzero(winners == i)) for i in np.unique(winners)},
            'scope': 'Native camera-space paper-only triangle order; includes offscreen centroids, excludes SOLD and transparency. Not a rendered silhouette.'}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    rows, protected, held = [], [], {}
    arc_error = short_error = 0.
    lowest_depth = float('inf')
    lowest_declared_depth = float('inf')
    for frame in range(383, 401):
        evaluated = M.evaluate_money_tracks(frame)
        integrated = any('semantic_tracks_r13' in pose for pose in evaluated)
        if integrated:
            # Evaluate the immediately preceding stage without changing production source.
            with patch.object(S, 'override_tracks', lambda poses: poses):
                old = M.evaluate_money_tracks(frame)
        else:
            old = evaluated
        new = S.override_tracks(old)
        if integrated:
            assert packed(new) == packed(evaluated)
        other = [p for p in old if p['id'] not in S.SELECTED_IDS]
        assert packed(other) == packed([p for p in new if p['id'] not in S.SELECTED_IDS])
        old_meshes = {p['id']: project(p, frame) for p in old}
        meshes = {p['id']: project(p, frame) for p in new}
        matrix = np.array(source_optics(frame)['matrix_world'])
        optical_factor = .5 if frame <= 387 else 1.
        signatures = []
        for index in range(38):
            if index in S.SELECTED_IDS:
                continue
            before, after = old_meshes[index], meshes[index]
            for key in ('vertices', 'faces', 'uv', 'bounds', 'depth'):
                assert packed(before[key]) == packed(after[key])
            assert np.array_equal(before['cam'], after['cam']) and np.array_equal(before['xy'], after['xy'])
            before_world = (before['cam']*optical_factor)@matrix[:3, :3].T+matrix[:3, 3]
            after_world = (after['cam']*optical_factor)@matrix[:3, :3].T+matrix[:3, 3]
            assert np.array_equal(before_world, after_world)
            signatures.append({'id': index, 'native_geometry_uv_camera_xyz_sha256': hashlib.sha256(packed({
                key: after[key].tolist() if isinstance(after[key], np.ndarray) else after[key]
                for key in ('vertices', 'faces', 'uv', 'cam', 'xy', 'bounds', 'depth')})).hexdigest(),
                'declared_world_xyz_after_optical_factor_sha256': hashlib.sha256(after_world.tobytes()).hexdigest()})
        protected.append({'frame': frame, 'other36_pose_sha256': hashlib.sha256(packed(other)).hexdigest(),
                          'other36_native_projection_records_sha256': hashlib.sha256(packed(signatures)).hexdigest(),
                          'all_other36_camera_space_vertices_UV_topology_bounds_depth_exact': True,
                          'all_other36_evaluated_world_xyz_after_inherited_optical_factor_exact': True,
                          'support_children_evaluated_after_parent_corrections': True})
        selected_rows = {}
        for pose in new:
            index = pose['id']
            if index not in S.SELECTED_IDS:
                continue
            mesh = meshes[index]
            unit, faces, uv = M._unit_paper(pose['curl'], pose['curl_phase'], pose['twist'], pose['paper_profile'])
            unit = np.array(unit).reshape(25, 3, 3)
            arc = np.linalg.norm(np.diff(unit, axis=0), axis=-1).sum(axis=0)
            short = np.linalg.norm(unit[:, -1]-unit[:, 0], axis=-1)
            arc_error = max(arc_error, float(np.max(np.abs(arc-1.))))
            short_error = max(short_error, float(np.max(np.abs(short-1./M.ASPECT_RATIO))))
            assert min(u for u, v in uv) == 0. and max(u for u, v in uv) == 1.
            assert min(v for u, v in uv) == 0. and max(v for u, v in uv) == 1.
            lowest_depth = min(lowest_depth, mesh['depth'][0])
            lowest_declared_depth = min(lowest_declared_depth, mesh['depth'][0]*optical_factor)
            assert mesh['depth'][0]*optical_factor > .025*2.
            collisions = []
            for other_id, other_mesh in meshes.items():
                if other_id == index:
                    continue
                hit = triangle_intersections(mesh, other_mesh)
                if hit['intersecting_edge_tests']:
                    collisions.append({'id': other_id, **hit})
            actual_long = (gate(frame)[1]-gate(frame)[0])*pose['distance']*pose['width']*optical_factor
            row = {'id': index, 'actual_declared_long_arc_length_m': actual_long,
                   'actual_declared_short_length_m': actual_long/M.ASPECT_RATIO,
                   'physical_dimensions_inferred_not_preserved': True, 'bounds_uv': mesh['bounds'], 'depth_range_m': mesh['depth'],
                   'declared_optical_factor': optical_factor,
                   'declared_depth_range_m': [v*optical_factor for v in mesh['depth']],
                   'new_paper_intersections_with_other_ids': collisions,
                   'camera_space_native_vertices_sha256': hashlib.sha256(mesh['cam'].tobytes()).hexdigest(),
                   'visibility_order_sample': visibility(mesh, meshes) if frame in (390, 392, 393, 396, 398, 399) else None}
            hold_key = (index, pose['pose_frame'], 41 if frame <= 392 else 24)
            signature = hashlib.sha256(packed([mesh['vertices'], mesh['uv'], mesh['cam'].tolist()])).hexdigest()
            if hold_key in held:
                assert signature == held[hold_key]
            held[hold_key] = signature
            selected_rows[str(index)] = row
        rows.append({'frame': frame, 'pose_frame': new[0]['pose_frame'], 'notes': selected_rows})
    assert arc_error < 1e-12 and short_error < 1e-12
    assert S.override_tracks(M.evaluate_money_tracks(401)) == []
    assert S.override_tracks(M.evaluate_money_tracks(402)) == []
    module = Path(M.__file__)
    tree = ast.parse(module.read_text())
    sold_functions = [ast.dump(n, include_attributes=False) for n in tree.body
                      if isinstance(n, ast.FunctionDef) and n.name in ('evaluate_sold', '_build_sold', '_stamp_shapes', '_fade_material')]
    report = {'schema': 'V01_R13_TWO_SEMANTIC_TRACKS_NATIVE_MATH_AUDIT_R01',
              'status': 'MATH_AND_ISOLATION_CHECK_COMPLETE_NATIVE_OCCLUSION_VISUAL_PENDING',
              'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'candidate_module_sha256': hashlib.sha256(Path(S.__file__).read_bytes()).hexdigest(),
              'candidate_data_sha256': S.DATA_SHA256,
              'evaluated_currency_motion_sha256': hashlib.sha256(module.read_bytes()).hexdigest(),
              'protected_SOLD_and_opacity_AST_sha256': hashlib.sha256(packed(sold_functions)).hexdigest(),
              'semantic_hook_integrated_during_audit': integrated,
              'selected_ids': list(S.SELECTED_IDS), 'protected_other_count': 36,
              'all_other36_evaluated_native_xyz_uv_topology_bounds_depth_exact_all18frames': True,
              'all_other36_evaluated_world_xyz_after_optical_factor_exact_all18frames': True,
              'intrinsic_unit_long_arc_length_max_error': arc_error,
              'intrinsic_unit_short_length_max_error': short_error,
              'minimum_selected_near_clip_distance_m': lowest_depth,
              'minimum_selected_declared_depth_after_optical_factor_m': lowest_declared_depth,
              'selected_sheet_intersection_free_all18frames': not any(
                  n['new_paper_intersections_with_other_ids'] for r in rows for n in r['notes'].values()),
              'six_held_pose_camera_projection_geometry_checks_exact': True, 'F401_F402_clear': True,
              'protected_by_frame': protected, 'selected_by_frame': rows,
              'Blender_executed': False, 'render_calls': 0, 'reference_pixels_used': False,
              'visual_pass': False, 'motion_pass': False,
              'limits': ['Pure numerical intersections and first-hit samples are not an actual opacity/antialiasing render.',
                         'The other36 geometries are preserved, but their visible coverage can change when a selected sheet moves in front. Hero2 visibility requires actual early holdouts.',
                         'Source particle IDs, unobserved poses and E late trajectory remain authored inference.',
                         'The unchanged native two-sided scans, common studio response and actual FX compositor still need PNG/EXR validation.',
                         'Only intrinsic unit aspect and arc length are preserved; actual metre dimensions vary with screen width, gate and inherited factor. Depth/scale are inferred optical-card authoring, not recovered 3D physics.',
                         'The held projection at387/388 is exact, but inherited optical factor changes .5 to1; world metre dimensions are consequently not held.']}
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    print(json.dumps({'depth_min': lowest_depth, 'arc_error': arc_error,
                      'frames_with_selected_intersections': [r['frame'] for r in rows if any(
                          n['new_paper_intersections_with_other_ids'] for n in r['notes'].values())]}))


if __name__ == '__main__':
    main()
