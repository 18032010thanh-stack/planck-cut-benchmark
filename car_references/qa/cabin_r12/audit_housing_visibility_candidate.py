"""Offline native-source geometry proof; never invokes or mocks Blender.

Use the actual G/H camera records embedded in ACTUAL_EVIDENCE_LOCKS.json.
Original GLB and existing pure geometry helpers remain hash locked. This
does not produce pixels, substitute for native raycasts, or assess appearance.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np

from car_references.video01 import cabin_housing_visibility_refinement as C
from car_references.qa.cabin_r12 import audit_cabin_rays as A

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mesh_proof(geometry):
    v = np.array(geometry[0], float)
    f = [tuple(face) for face in geometry[1]]
    edges = Counter(tuple(sorted((a, b))) for face in f
                    for a, b in zip(face, face[1:] + face[:1]))
    oriented = Counter((a, b) for face in f for a, b in zip(face, face[1:] + face[:1]))
    triangles = A.triangulate(f)
    p = v[triangles]
    cross = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    areas = np.linalg.norm(cross, axis=1) / 2
    volume = np.einsum('ij,ij->i', p[:, 0], np.cross(p[:, 1], p[:, 2])).sum() / 6
    winding_mismatch = sum(oriented[a, b] != oriented[b, a] for a, b in edges)
    if set(edges.values()) != {2} or areas.min() <= 1.e-12 or volume <= 0 or winding_mismatch:
        raise ValueError('Candidate closed-solid topology/winding invalid')
    return {'vertices': len(v), 'polygons': len(f), 'triangles': len(triangles),
            'edge_incidence_counts': dict(Counter(edges.values())),
            'mismatched_directed_edges': winding_mismatch,
            'minimum_triangle_area_m2': float(areas.min()),
            'signed_closed_volume_m3': float(volume),
            'bounds_car_m': [v.min(0).tolist(), v.max(0).tolist()]}


def projected_bounds(camera, geometry):
    points = np.array([A.project(camera, point) for point in geometry[0]])
    return np.array([points.min(0), points.max(0)])


def candidate_objects(baseline):
    objects = dict(baseline)
    for name in C.REPLACED_NAMES:
        objects.pop(name)
    parts = {'HOUSING': C.housing_geometry(), 'RIM': C.rim_geometry(),
             'SUPPORT': C.support_geometry()}
    for name, geometry in parts.items():
        objects[C.PREFIX + name] = {'v': np.array(geometry[0]),
                                   'f': A.triangulate(geometry[1]),
                                   'domain': 'fixed_candidate_assembly'}
    return objects, parts


def candidate_visibility(camera, objects, housing):
    v, f, roles = housing
    v = np.array(v)
    triangle_roles = [roles[i] for i, face in enumerate(f) for _ in range(1, len(face) - 1)]
    origin = np.array(camera['matrix_world']).reshape(4, 4)[:3, 3]
    rows = []
    for polygon, face in enumerate(f):
        if roles[polygon] != 'RECESS_FLOOR':
            continue
        point = v[list(face)].mean(0)
        direction = point - origin
        distance = np.linalg.norm(direction)
        direction /= distance
        hit = A.hits(objects, origin, direction)[0]
        role = (triangle_roles[hit['triangle_index']] if hit['object'] == C.PREFIX + 'HOUSING'
                else hit['object'])
        rows.append({'floor_polygon': polygon, 'first_object': hit['object'],
                     'first_physical_role': role, 'target_pixel_native_1080': A.project(camera, point),
                     'occluder_ahead_of_target_m': float(distance - hit['distance_m'])})
    count = sum(row['first_physical_role'] == 'RECESS_FLOOR' for row in rows)
    if len(rows) != 64 or count < 16:
        raise ValueError('Candidate floor visibility is below its declared native guard')
    return {'tested_floor_centroids': len(rows), 'visible_floor_centroids': count,
            'role_counts': dict(Counter(row['first_physical_role'] for row in rows)),
            'floor_center_pixel_native_1080': A.project(camera, v[-1]),
            'witnesses': rows}


def support_overlap_proof(parts):
    objects = {}
    for name, geometry in [('SUPPORT', parts['SUPPORT']), ('HOUSING', parts['HOUSING']),
                           ('PAD', C.O.pad_geometry())]:
        objects[name] = {'v': np.array(geometry[0]), 'f': A.triangulate(geometry[1]),
                         'domain': 'fixed_candidate_support'}
    points = np.array(C.support_points())
    rows = []
    for label, end, inward, other in [('ROOF_PAD', points[0], points[1], 'PAD'),
                                      ('HOUSING', points[-1], points[-2], 'HOUSING')]:
        direction = inward - end
        point = end + direction / np.linalg.norm(direction) * .002
        witnesses = []
        for name in ('SUPPORT', other):
            for sign in (-1., 1.):
                direction = np.array((0., 0., sign))
                # A.hits intentionally ignores camera near-clipped hits below
                # 6mm. Support contact requires all positive hits, so use the
                # triangle formula directly with a 1nm numeric origin epsilon.
                p = objects[name]['v'][objects[name]['f']]
                e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
                h = np.cross(direction, e2)
                det = np.einsum('ij,ij->i', e1, h)
                inv = np.divide(1., det, out=np.zeros_like(det), where=abs(det) > 1.e-12)
                diff = point - p[:, 0]
                u = inv * np.einsum('ij,ij->i', diff, h)
                q = np.cross(diff, e1)
                w = inv * (q @ direction)
                t = inv * np.einsum('ij,ij->i', e2, q)
                valid = (abs(det) > 1.e-12) & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 1.e-9)
                ids = np.flatnonzero(valid)
                if not len(ids):
                    raise ValueError('Support endpoint missed solid ' + name)
                index = int(ids[np.argmin(t[ids])])
                normal = np.cross(e1[index], e2[index]); normal /= np.linalg.norm(normal)
                dot = float(normal @ direction)
                if not (.00005 < t[index] < .25 and dot > 1.e-5):
                    raise ValueError('Support endpoint is not inside both closed solids')
                witnesses.append({'object': name, 'Z_sign': sign, 'exit_triangle': index,
                                  'distance_m': float(t[index]), 'outward_normal_dot_ray': dot})
        rows.append({'end': label, 'shared_interior_point_car_m': point.tolist(),
                     'positive_and_negative_Z_exit_rays': witnesses})
    return rows


def uncertain_feature_diagnostic(cameras, visibility):
    # Visible dark-region centres read at full native source resolution.
    # Identity across views is unresolved. These are diagnostics, not fit pins.
    marks = {410: (408., 443.), 456: (743., 229.)}
    c1, d1 = A.camera_ray(cameras[410], marks[410])
    c2, d2 = A.camera_ray(cameras[456], marks[456])
    distance = np.linalg.lstsq(np.column_stack((d1, -d2)), c2 - c1, rcond=None)[0]
    p1, p2 = c1 + d1 * distance[0], c2 + d2 * distance[1]
    midpoint = (p1 + p2) / 2
    return {'status': 'UNCONFIRMED_HOMOLOGOUS_FEATURES_NOT_USED_AS_FIT_CONSTRAINTS',
            'manual_source_dark_region_centres_px1080': marks,
            'descriptive_read_uncertainty_px': 10.,
            'closest_two_ray_separation_m': float(np.linalg.norm(p1 - p2)),
            'closest_midpoint_car_m': midpoint.tolist(),
            'midpoint_projections': {str(f): A.project(cameras[f], midpoint) for f in marks},
            'candidate_floor_center_residuals_px': {
                str(f): (np.array(visibility[f]['floor_center_pixel_native_1080']) - marks[f]).tolist()
                for f in marks},
            'interpretation': 'Feature identity and current camera calibration remain unresolved. '
                              'Do not duplicate holes, change the camera, or claim correspondence from this pair.'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', type=Path, default=HERE / 'HOUSING_VISIBILITY_CANDIDATE_NUMERIC.json')
    args = ap.parse_args()
    evidence = json.loads((HERE / 'ACTUAL_EVIDENCE_LOCKS.json').read_text())
    cases = [row for row in evidence['cases'] if (row['checkpoint'] == 'G' and row['frame'] in (410, 456))
             or (row['checkpoint'] == 'H' and row['frame'] == 466)]
    if len(cases) != 3:
        raise ValueError('Need exact G410/G456 and independent H466 camera records')
    baseline, source_proof = A.geometry()
    candidate, parts = candidate_objects(baseline)
    geometry = {name: mesh_proof(mesh) for name, mesh in parts.items()}
    vertices = np.array(parts['HOUSING'][0])
    local = (vertices - np.array(C.O.HOUSING_CENTER)) @ np.array(C.O.HOUSING_ROTATION)
    ellipsoid_radius = np.linalg.norm(local / (np.array(C.O.HOUSING_SIZE) / 2), axis=1)
    if ellipsoid_radius.max() > 1. + 1.e-10:
        raise ValueError('Housing escaped the original metric envelope')
    rows, cameras, visibility = [], {}, {}
    for case in cases:
        frame, camera = case['frame'], case['camera']
        cameras[frame] = camera
        visibility[frame] = candidate_visibility(camera, candidate, parts['HOUSING'])
        old_bounds = projected_bounds(camera, C.O.housing_geometry())
        new_bounds = projected_bounds(camera, parts['HOUSING'])
        rows.append({'frame': frame, 'checkpoint_camera': case['checkpoint'],
                     'native_existing_png_sha256': case['native_png_sha256'],
                     'native_existing_dimensions': case['native_dimensions'],
                     'camera': camera, 'reported_pixel_space': [1080, 1920],
                     'baseline_housing_bounds_px': old_bounds.tolist(),
                     'candidate_housing_bounds_px': new_bounds.tolist(),
                     'maximum_housing_bounds_shift_px': float(abs(new_bounds - old_bounds).max()),
                     'recess_visibility': visibility[frame],
                     'status': 'OFFLINE_TRIANGLES_ONLY_NATIVE_BUILD_AND_APPEARANCE_PENDING'})
    no_op = [392, 423, 455, 475]
    for frame in no_op:
        if C.refine_cabin_housing_visibility(frame, None)['applied']:
            raise ValueError('Housing candidate escaped S19/S21')
    result = {'schema': 'V01_R12_CABIN_HOUSING_VISIBILITY_PURE_AUDIT_01',
              'processor_sha256': sha(Path(__file__)),
              'candidate_module_sha256': sha(ROOT / 'video01/cabin_housing_visibility_refinement.py'),
              'evidence_locks_sha256': sha(HERE / 'ACTUAL_EVIDENCE_LOCKS.json'),
              'geometry_sha256': C.fixed_geometry_digest(), 'source_geometry': source_proof,
              'baseline_dependencies': A.LOCKED, 'closed_meshes': geometry,
              'maximum_original_ellipsoid_normalized_radius': float(ellipsoid_radius.max()),
              'original_rear_seam_geometry_bit_identical': C.rim_geometry() == C.O.ring_geometry(),
              'same_fixed_geometry_for_frames': [[393, 422], [456, 474]],
              'off_scope_no_ops_checked_without_bpy': no_op,
              'actual_camera_cases': rows,
              'support_native_pad_overlap_pure_witnesses': support_overlap_proof(parts),
              'uncertain_feature_identity': uncertain_feature_diagnostic(cameras, visibility),
              'material_nodes_modified': False, 'protected_source_geometry_mutations': 0,
              'camera_world_contact_changes': 0, 'local_Blender_execution': False,
              'native_guard_execution': 'PENDING_GITHUB', 'visual_pass': False, 'motion_pass': False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    print(json.dumps({'output': str(args.output), 'geometry_sha256': C.fixed_geometry_digest(),
                      'visibility': {f: v['visible_floor_centroids'] for f, v in visibility.items()},
                      'max_projected_envelope_shift_px': max(r['maximum_housing_bounds_shift_px'] for r in rows),
                      'native_guard_execution': 'PENDING_GITHUB'}))


if __name__ == '__main__':
    main()
