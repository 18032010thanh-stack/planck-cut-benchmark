"""Exact-source triangle intersection probe for one bounded rear travel study.

No optimizer, Blender, changed asset or runtime hookup. The segment/triangle
test follows the existing repository currency numeric intersection routine.
"""
from pathlib import Path
import importlib.util
import json
import math
import sys
import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).parent))
import compare_early_curb_options_r15 as AB
from car_references.video01 import widebody_rear_derivative_r13 as W
from car_references.video01 import departure_wheel_motion_r13 as PHASE
from car_references.video01 import departure_physical_clock_r15 as CLOCK


def triangulate(faces):
    return np.asarray([(face[0], face[i], face[i+1]) for face in faces for i in range(1, len(face)-1)], int)


def crossings(ta, tb):
    amin, amax = ta.min(axis=1), ta.max(axis=1)
    bmin, bmax = tb.min(axis=1), tb.max(axis=1)
    pairs = np.argwhere(np.all(amax[:, None, :] >= bmin[None, :, :]-1e-10, axis=2) &
                        np.all(bmax[None, :, :] >= amin[:, None, :]-1e-10, axis=2))
    if not len(pairs):
        return {'candidate_triangle_pairs': 0, 'intersecting_edge_tests': 0, 'witnesses': []}
    aa, bb = ta[pairs[:, 0]], tb[pairs[:, 1]]
    hits = 0; witnesses = []
    for label, source, target in (('tire_edge', aa, bb), ('fixed_surface_edge', bb, aa)):
        e1 = target[:, 1]-target[:, 0]; e2 = target[:, 2]-target[:, 0]
        for k in range(3):
            start = source[:, k]; direction = source[:, (k+1) % 3]-start
            h = np.cross(direction, e2); det = np.einsum('ij,ij->i', e1, h)
            valid = abs(det) > 1e-14; inv = np.zeros(len(det)); inv[valid] = 1/det[valid]
            s = start-target[:, 0]; u = np.einsum('ij,ij->i', s, h)*inv
            q = np.cross(s, e1); v = np.einsum('ij,ij->i', direction, q)*inv
            t = np.einsum('ij,ij->i', e2, q)*inv
            found = np.flatnonzero(valid & (u >= -1e-9) & (v >= -1e-9) &
                (u+v <= 1+1e-9) & (t >= -1e-9) & (t <= 1+1e-9))
            hits += len(found)
            for i in found[:max(0, 3-len(witnesses))]:
                witnesses.append({'kind': label, 'tire_triangle': int(pairs[i, 0]),
                    'fixed_triangle': int(pairs[i, 1]), 'point_body_local_m': (start[i]+t[i]*direction[i]).tolist()})
    return {'candidate_triangle_pairs': len(pairs), 'intersecting_edge_tests': hits, 'witnesses': witnesses,
            'coplanar_distance_not_a_positive_clearance_certificate': True}


def setup():
    path = REPO/'car_references/qa/audit_v01_s02_physical_numeric.py'
    spec = importlib.util.spec_from_file_location('exact_suspension_decoder', path)
    D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
    parts, radii = D.native_parts()
    tire = np.concatenate([p['vertices'] for p in parts if p['wheel'] == 'rear_left' and p['spin'] and p['material'] == 'tire-low'])
    tire_faces = AB.tire_indices(D.ASSET)
    body, faces, _, _, _ = W._source(D.ASSET)
    # Complete exact source paint faces in a generous rear-left local region.
    triangles = body[faces]
    selected = ((triangles.max(1)[:, 0] > .45) & (triangles.min(1)[:, 0] < 1.1) &
                (triangles.max(1)[:, 1] > .6) & (triangles.min(1)[:, 1] < 1.9) &
                (triangles.min(1)[:, 2] < 1.0))
    source_triangles = triangles[selected]
    recipe = W.derive_flare_geometry(D.ASSET)['rear_left']
    flare = np.asarray(recipe['vertices'])[triangulate(recipe['faces'])]
    bolts = np.concatenate([np.asarray(row['vertices'])[triangulate(row['faces'])] for row in recipe['bolts']])
    target = {'stock_paint_body': source_triangles, 'finite_derivative_flare': flare, 'finite_bolt_heads': bolts}
    base = PHASE.wheel_motion_state(500)['wheels']['rear_left']['distance_m']/radii['rear_left']
    def tire_local(frame):
        angle = base+CLOCK.wheel_motion_state(frame)['wheels']['rear_left']['distance_from500_m']/radii['rear_left']
        return D.rotate_x(tire-np.array(W.SOURCE_PIVOTS['rear_left']), angle)+np.array(W.candidate_pivots()['rear_left'])
    return D, tire_faces, target, tire_local, np.flatnonzero(selected).tolist()


def main():
    D, faces, targets, tire_local, original_body_face_ids = setup()
    frame = 505.125; base = tire_local(frame); rows = []
    for lift in (0., .02, .04, .06, .08, .10, .12, .14):
        points = base+(0, 0, lift)
        tests = {name: crossings(points[faces], target) for name, target in targets.items()}
        for witness in tests['stock_paint_body']['witnesses']:
            witness['original_body_source_triangle_id'] = original_body_face_ids[witness['fixed_triangle']]
        rows.append({'relative_vertical_travel_m': lift, 'tests': tests,
                     'any_surface_crossing': any(x['intersecting_edge_tests'] for x in tests.values())})
    report = {'schema': 'V01_R15_REAR_SUSPENSION_SURFACE_PROBE_01', 'frame': frame,
        'source_sha256': AB.sha(D.ASSET), 'stock_body_region_source_triangles': len(targets['stock_paint_body']),
        'stock_body_region_source_triangle_ids': original_body_face_ids,
        'stock_body_selected_source_object': W.BODY_PART,
        'flared_source_tire_pose_and_spin_preserved': True,
        'relative_vertical_travel_scan_is_geometry_not_a_new_image_fit': True, 'rows': rows,
        'native_motion_pass': False, 'positive_clearance_or_fender_deformation_not_proven': True}
    path = Path(__file__).parent/'REAR_SUSPENSION_R15_SURFACE_PROBE.json'
    path.write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    print(json.dumps({'rows': [{'travel': r['relative_vertical_travel_m'],
        'hits': {k: v['intersecting_edge_tests'] for k, v in r['tests'].items()}} for r in rows],
        'report_sha256': AB.sha(path)}, indent=2))


if __name__ == '__main__':
    main()
