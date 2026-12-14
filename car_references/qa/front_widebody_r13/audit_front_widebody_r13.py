"""Pure numerical preflight of one fixed-track front geometry candidate.

No Blender or beauty render. Private wireframe projections use actual saved
camera/vehicle receipts and must not be presented as native candidate renders.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.video01 import front_widebody_r13 as C
import audit_front_source_projection as P


def minimum_triangle_distance(point, vertices, triangles):
    tri = vertices[triangles]; a = tri[:, 0]; u = tri[:, 1]-a; v = tri[:, 2]-a
    normal = np.cross(u, v); lengths = np.linalg.norm(normal, axis=1)
    normal /= lengths[:, None]; distance = np.einsum('ij,ij->i', point-a, normal)
    projected = point-distance[:, None]*normal; q = projected-a
    uu = np.einsum('ij,ij->i', u, u); vv = np.einsum('ij,ij->i', v, v)
    uv = np.einsum('ij,ij->i', u, v); qu = np.einsum('ij,ij->i', q, u); qv = np.einsum('ij,ij->i', q, v)
    den = uu*vv-uv*uv; b = (qu*vv-qv*uv)/den; c = (qv*uu-qu*uv)/den
    inside = (b >= 0) & (c >= 0) & (b+c <= 1)
    best = float(np.min(abs(distance[inside]))) if np.any(inside) else float('inf')
    for i, j in [(0, 1), (1, 2), (2, 0)]:
        left, right = tri[:, i], tri[:, j]; edge = right-left
        t = np.clip(np.einsum('ij,ij->i', point-left, edge)/np.einsum('ij,ij->i', edge, edge), 0., 1.)
        best = min(best, float(np.min(np.linalg.norm(left+t[:, None]*edge-point, axis=1))))
    return best


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--asset', required=True)
    parser.add_argument('--case', action='append', default=[])
    parser.add_argument('--output', required=True)
    parser.add_argument('--private-overlays')
    args = parser.parse_args()
    parts, proof = C.derive_geometry(args.asset); profile = C.load_profile()
    baseline, tires = P.source(args.asset)
    from car_references.video01 import widebody_rear_derivative_r13 as shared
    from car_references.video01 import front_intake_geometry as intake
    body, body_faces, _, _, _ = shared._source(args.asset)
    triangle_points = body[body_faces]; ea = triangle_points[:, 1]-triangle_points[:, 0]
    eb = triangle_points[:, 2]-triangle_points[:, 0]
    removed = set(intake.load_design()['removed_source_face_ids'])
    mounting = {}
    for name, side in [('front_left', 1), ('front_right', -1)]:
        vertices = parts[name+'_flare'][0]; nr = profile['flare']['radial_samples']
        count = proof['front_flare'][name]['outer_vertex_count']; distances = []; crossings = []
        for i, mount in enumerate(proof['front_flare'][name]['mounts']):
            triangle = body[body_faces[mount['source_triangle']]]
            normal = np.cross(triangle[1]-triangle[0], triangle[2]-triangle[0]); normal /= np.linalg.norm(normal)
            if side*normal[0] < 0:
                normal = -normal
            point = np.array(mount['source_point_m'])
            distances.append([float((vertices[i*nr]-point)@normal),
                              float((vertices[count+i*nr]-point)@normal)])
            origin = vertices[i*nr]; direction = vertices[count+i*nr]-origin
            cross = np.cross(direction, eb); det = np.einsum('ij,ij->i', ea, cross)
            good = abs(det) > 1e-12; divisor = np.where(good, det, 1.)
            rel = origin-triangle_points[:, 0]
            u = np.einsum('ij,ij->i', rel, cross)/divisor; q = np.cross(rel, ea)
            v = q@direction/divisor; t = np.einsum('ij,ij->i', eb, q)/divisor
            hits = np.flatnonzero(good & (u >= -1e-9) & (v >= -1e-9) &
                                 (u+v <= 1.+1e-9) & (t >= 0) & (t <= 1))
            hits = [int(x) for x in hits if int(x) not in removed]
            assert hits, 'Shell mount segment does not intersect retained source paint'
            crossings.append(hits)
        distances = np.asarray(distances)
        assert np.all(distances[:, 0] > 0) and np.all(distances[:, 1] < 0)
        mounting[name] = {'source_surface_mount_count': len(distances),
            'every_mount_outer_inner_segment_straddles_exact_source_face_plane': True,
            'every_mount_segment_intersects_retained_source_triangle': True,
            'source_contact_triangle_indices': crossings,
            'outside_surface_distance_range_m': [float(distances[:, 0].min()), float(distances[:, 0].max())],
            'inside_surface_distance_range_m': [float(distances[:, 1].min()), float(distances[:, 1].max())],
            'actual_evaluated_face_presence_guard_runs_only_on_GitHub': True}
    records = {}
    for name, (vertices, faces, material) in parts.items():
        all_edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
        undirected, counts = np.unique(np.sort(all_edges, axis=1), axis=0, return_counts=True)
        directed_balance = {}
        for a, b in all_edges:
            key = tuple(sorted((int(a), int(b))))
            directed_balance[key] = directed_balance.get(key, 0)+(1 if a < b else -1)
        tri = vertices[faces]; cross = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
        area = np.linalg.norm(cross, axis=1)/2
        volume = float(np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum()/6)
        assert np.all(counts == 2) and all(v == 0 for v in directed_balance.values())
        assert float(area.min()) > 1e-12 and volume > 1e-12
        records[name] = {'vertices': len(vertices), 'triangles': len(faces),
            'bounds_car_m': [vertices.min(0).tolist(), vertices.max(0).tolist()],
            'closed_two_manifold_edges': True, 'consistent_winding': True,
            'signed_volume_m3': volume, 'minimum_triangle_area_m2': float(area.min()),
            'material_role_reuses_existing': material}
    clearance = {}
    for name, pivot in profile['front_pivots_car_m'].items():
        pivot = np.asarray(pivot); tire_radius = float(np.linalg.norm(tires[name], axis=1).max())
        shell = parts[name+'_flare'][0]
        # Any rigid wheel rotation preserves this sphere. Its YZ projection
        # cannot exceed the sphere, so this bound includes all spin/steer angles.
        aperture = float(np.linalg.norm((shell-pivot)[:, 1:], axis=1).min())
        splitter_vertices, splitter_faces, _ = parts['extended_front_splitter']
        split_distance = minimum_triangle_distance(pivot, splitter_vertices, splitter_faces)
        assert aperture > tire_radius and split_distance > tire_radius
        clearance[name] = {'unchanged_pivot_m': pivot.tolist(),
            'native_tire_circumsphere_m': tire_radius, 'shell_minimum_YZ_radius_m': aperture,
            'flare_clearance_lower_bound_any_rigid_spin_steer_m': aperture-tire_radius,
            'splitter_minimum_triangle_distance_from_hub_m': split_distance,
            'splitter_clearance_lower_bound_any_rigid_spin_steer_m': split_distance-tire_radius,
            'suspension_travel_not_inferred_or_tested': True,
            'wheel_outward_offset_m': 0.}
    rows = []
    for value in args.case:
        frame, receipt, png = value.split(',', 2); frame = int(frame)
        rec = json.loads(Path(receipt).read_text())[0]
        assert rec['frame_zero_based'] == frame
        expected = rec['sha256']
        if frame == 141:
            expected = rec['auxiliary']['preview']['sha256']
            rec = dict(rec, camera=rec['auxiliary']['source_camera'])
        assert hashlib.sha256(Path(png).read_bytes()).hexdigest() == expected
        combined = np.concatenate([v for n, (v, f, m) in parts.items() if n.endswith('_flare')])
        optics = P.camera_project(P.OPTICS, rec); span = abs(optics[0, 0]-optics[1, 0])
        uv = P.camera_project(combined, rec); bounds = P.bbox(uv)
        row = {'frame': frame, 'timestamp_seconds': frame/24, 'native_source': rec['source'],
            'actual_receipt_sha256': hashlib.sha256(Path(receipt).read_bytes()).hexdigest(),
            'actual_PNG_sha256': expected, 'candidate_front_flare_bounds_pixels': bounds,
            'candidate_flare_over_optical_span': (bounds[2]-bounds[0])/span,
            'candidate_splitter_bounds_pixels': P.bbox(P.camera_project(parts['extended_front_splitter'][0], rec)),
            'candidate_is_numeric_wireframe_not_native_render': True,
            'source_front_tire_track_recovered': False}
        body_xmin = {156: 207., 166: 190., 181: 154.}.get(frame)
        if body_xmin is not None:
            row['source_entire_red_body_xmin_lower_confidence'] = body_xmin
            row['flare_xmin_minus_source_body_xmin_pixels'] = bounds[0]-body_xmin
            row['body_xmin_is_not_a_recovered_fender_vertex'] = True
        if frame == 141:
            row['phone_panel_coordinates_not_registered_to_capture'] = True
        rows.append(row)
        if args.private_overlays:
            from PIL import Image, ImageDraw
            path = Path(args.private_overlays); path.mkdir(parents=True, exist_ok=True)
            im = Image.open(png).convert('RGB').resize((1080, 1920)); draw = ImageDraw.Draw(im)
            for name in ('front_fender_positive_x', 'front_fender_negative_x'):
                for edge in baseline[name]['boundary']:
                    draw.line([tuple(p) for p in P.camera_project(edge, rec)], fill='#00bbbb', width=1)
            for name in ('front_left_flare', 'front_right_flare'):
                v = parts[name][0]; n = profile['flare']['angular_samples']; nr = profile['flare']['radial_samples']
                grid = v[:n*nr].reshape(n, nr, 3)
                for ri in (0, nr//2, nr-1):
                    draw.line([tuple(p) for p in P.camera_project(grid[:, ri], rec)], fill='#ffdf00', width=2)
                for ai in range(0, n, 7):
                    draw.line([tuple(p) for p in P.camera_project(grid[ai], rec)], fill='#ffdf00', width=1)
            v = parts['extended_front_splitter'][0]; n = len(v)//6
            for rownum in (0, 2):
                draw.line([tuple(p) for p in P.camera_project(v[rownum*n:(rownum+1)*n], rec)], fill='#ff8800', width=2)
            draw.text((15, 770), f'F{frame}: cyan original; yellow candidate shell; orange splitter. NUMERIC ONLY', fill='white')
            im.crop((0, 760, 1080, 1580)).save(path/f'PRIVATE_FRONT_CANDIDATE_F{frame:06d}.png')
    report = {'schema': 'V01_R13_FRONT_FLARE_FIXED_TRACK_NUMERIC_PREFLIGHT',
        'status': 'TOPOLOGY_AND_CLEARANCE_PASS_NATIVE_VISUAL_MOTION_OPEN',
        'candidate_module_sha256': hashlib.sha256(Path(C.__file__).read_bytes()).hexdigest(),
        'profile_sha256': C.DATA_SHA256, 'source_asset_sha256': C.SOURCE_SHA256,
        'geometry_proof': proof, 'closed_parts': records, 'fixed_tire_clearance': clearance,
        'source_surface_mounting': mounting,
        'actual_camera_projection_rows': rows,
        'calibration': 'F273 normalized arch/optics width plus bounded S08 body-width observations; F141 panel is not registered. No camera fit.',
        'limits': ['All meshes are new derivatives; originals remain unchanged at runtime.',
            'Front track remains unmeasured and unchanged. Source tire exposure is not solved by this shell.',
            'F181 far red outline remains approximately16px wider than the lower-confidence source body bound.',
            'Current camera errors, existing hood/roof differences and source blur remain separate.',
            'Native import/mount/material preservation guards have not run locally; native canaries are required.',
            'Closed manifold and tire separation do not by themselves certify every trim occlusion or visual match.'],
        'native_execution': False, 'visual_pass': False, 'motion_pass': False}
    Path(args.output).write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'status': report['status'], 'parts': len(records),
        'clearance': clearance, 'projection_frames': [r['frame'] for r in rows]}))


if __name__ == '__main__':
    main()
