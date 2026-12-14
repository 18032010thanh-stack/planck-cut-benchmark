"""Source-triangle / manifold / tire-clearance / hub-kinematics numerical audit.

No Blender, native rendering, camera fit or image-to-geometry conversion.
The source GLB is the attributed pinned asset; reference images are not read.
"""
from pathlib import Path
from collections import Counter
import hashlib
import json
import math
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.video01 import widebody_rear_derivative_r13 as W


def topology(vertices, faces):
    p = np.asarray(vertices, float); edges = Counter(); directed = Counter()
    triangles = []
    for face in faces:
        face = tuple(face)
        for a, b in zip(face, face[1:]+face[:1]):
            edges[tuple(sorted((a, b)))] += 1; directed[(a, b)] += 1
        for i in range(1, len(face)-1):
            triangles.append([face[0], face[i], face[i+1]])
    tri = p[np.asarray(triangles)]
    areas = np.linalg.norm(np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]), axis=1)/2
    volume = float(np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum()/6)
    assert np.isfinite(p).all() and np.min(areas) > 1e-12
    assert set(edges.values()) == {2}
    assert all(directed[(a, b)] == directed[(b, a)] == 1 for a, b in edges)
    assert len(p)-len(edges)+len(faces) == 2 and volume > 0.
    return {'vertices': len(p), 'faces': len(faces), 'edges': len(edges),
            'minimum_triangle_area_m2': float(areas.min()), 'oriented_volume_m3': volume,
            'closed_manifold_oriented': True, 'Euler_characteristic': 2}, tri


def radial_triangle_distance(triangle, pivot):
    p = np.asarray(triangle)[:, 1:3]-np.asarray(pivot)[1:3]
    # Exact 2D minimum to a projected triangle, including its interior.
    cross2 = lambda a, b: a[0]*b[1]-a[1]*b[0]
    cross = np.array([cross2(p[(i+1)%3]-p[i], -p[i]) for i in range(3)])
    signed_area = float(cross2(p[1]-p[0], p[2]-p[0]))
    if abs(signed_area) > 1e-14 and (np.all(cross >= -1e-12) or np.all(cross <= 1e-12)):
        return 0.
    distances = []
    for a, b in zip(p, np.roll(p, -1, axis=0)):
        d = b-a; q = float(d@d)
        t = min(1., max(0., float(-a@d/q))) if q > 1e-20 else 0.
        distances.append(np.linalg.norm(a+t*d))
    return float(min(distances))


def main():
    raw = (ROOT/'car_references/assets/road-bmw-m3-e46.glb').read_bytes()
    length = struct.unpack_from('<I', raw, 12)[0]
    gltf = json.loads(raw[20:20+length]); hierarchy = []
    for physical, parent_id, children in [('rear_left', 42, [41, 29]), ('rear_right', 44, [43, 30])]:
        node = gltf['nodes'][parent_id]
        assert node['children'] == children
        assert node['name'] == W.REAR_BINDINGS[physical]['steer']
        assert gltf['nodes'][children[0]]['name'] == W.REAR_BINDINGS[physical]['spin']
        assert gltf['nodes'][children[1]]['extras']['sourcePart'] == W.REAR_BINDINGS[physical]['caliper']
        hierarchy.append({'physical_side': physical, 'native_steer_node': parent_id,
                          'native_steer_name': node['name'], 'spin_node': children[0],
                          'caliper_node': children[1], 'caliper_is_spin_sibling': True})
    body, source_faces, shocks, _, _ = W._source()
    recipes = W.derive_flare_geometry(); maps = W.damper_maps()
    pivots = W.candidate_pivots(); rows = []
    for name, recipe in recipes.items():
        p = np.asarray(recipe['vertices']); side = W.REAR_BINDINGS[name]['side']
        mesh, triangles = topology(p, recipe['faces'])
        clearance = min(radial_triangle_distance(t, pivots[name]) for t in triangles)-.320332
        assert clearance > .025
        for bolt in recipe['bolts']:
            topology(bolt['vertices'], bolt['faces'])
        mount_error = []; outer_distance = []; inner_distance = []
        for ai, mount in enumerate(recipe['mounts']):
            tri = body[mount['source_vertex_indices']]
            bary = np.asarray(mount['barycentric_weights']); expected = np.asarray(mount['source_point_m'])
            mount_error.append(np.linalg.norm(bary@tri-expected))
            normal = np.cross(tri[1]-tri[0], tri[2]-tri[0]); normal /= np.linalg.norm(normal)
            if normal[0]*side < 0:
                normal = -normal
            vi = ai*W.FLARE['radial_samples']
            outer_distance.append(float((p[vi]-expected)@normal))
            inner_distance.append(float((p[vi+recipe['outer_vertex_count']]-expected)@normal))
        assert max(mount_error) < 1e-12
        assert min(outer_distance) > 0. and max(inner_distance) < 0.
        # The physical sheet straddles the actual source support plane; no
        # detached floating bar or camera-space attachment is accepted.
        record = maps[name]; linear = np.asarray(record['linear_root_map']); shift = np.asarray(record['translation_root_map'])
        upper = np.asarray(record['upper_mount_source_m']); lower = np.asarray(record['lower_mount_source_m'])
        assert np.linalg.norm(linear@upper+shift-upper) < 1e-14
        assert np.linalg.norm(linear@lower+shift-np.asarray(record['lower_mount_derivative_m'])) < 1e-14
        singular = np.linalg.svd(linear, compute_uv=False)
        assert np.max(np.abs(singular[1:]-1.)) < 1e-14 and np.linalg.det(linear) > 1.
        # Native body/wheel vertices are inputs, never warped by this recipe.
        rows.append({'physical_side': name, 'mesh': mesh, 'bolts': len(recipe['bolts']),
            'bounds_m': [p.min(0).tolist(), p.max(0).tolist()],
            'minimum_triangle_to_tire_cylinder_radial_clearance_m': clearance,
            'maximum_exact_source_barycentric_error_m': float(max(mount_error)),
            'outer_sheet_source_plane_distance_range_m': [min(outer_distance), max(outer_distance)],
            'inner_sheet_source_plane_distance_range_m': [min(inner_distance), max(inner_distance)],
            'mount_sheet_straddles_source_surface': True,
            'damper_map': record, 'damper_singular_values': singular.tolist()})
    for name, old in W.SOURCE_PIVOTS.items():
        new = pivots[name]
        assert old[1:] == new[1:]
        assert (abs(new[0]-old[0]) == W.REAR_DELTA_M if name in W.REAR_BINDINGS else new == old)
    # Independent velocity identity over a turning translating rigid body.
    errors = []
    for yaw in np.linspace(-2., 2., 17):
        for omega in [-3., -.7, .0, 1.1, 4.]:
            rotation = np.array([[math.cos(yaw), -math.sin(yaw)], [math.sin(yaw), math.cos(yaw)]])
            forward = np.array([math.sin(yaw), -math.cos(yaw)])
            for name in W.REAR_BINDINGS:
                old = rotation@np.asarray(W.SOURCE_PIVOTS[name][:2]); new = rotation@np.asarray(pivots[name][:2])
                old_velocity = np.array([2.5-omega*old[1], -1.7+omega*old[0]])
                new_velocity = np.array([2.5-omega*new[1], -1.7+omega*new[0]])
                measured = float((new_velocity-old_velocity)@forward)
                delta = pivots[name][0]-W.SOURCE_PIVOTS[name][0]
                errors.append(abs(measured+delta*omega))
    assert max(errors) < 1e-14
    assert all(np.isfinite(v) for v in W.rear_rolling_correction(1.7, -.3).values())
    source = ROOT/'car_references/video01/widebody_rear_derivative_r13.py'
    report = {'schema': 'V01_R13_INACTIVE_REAR_DERIVATIVE_PURE_AUDIT',
        'status': 'NUMERIC_GEOMETRY_AND_BINDING_PLAN_PASS_NATIVE_PENDING',
        'module_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'source_asset_sha256': W.SOURCE_SHA256, 'source_author': W.AUTHOR, 'license': W.LICENSE,
        'candidate_pivots_m': pivots, 'candidate_cap_centres_m': W.candidate_cap_centres(),
        'pivot_contract_sha256': W.pivot_contract_sha256(),
        'source_GLTF_rear_hierarchy': hierarchy,
        'rear_track_m': pivots['rear_left'][0]-pivots['rear_right'][0],
        'flare_parameters': W.FLARE, 'side_reports': rows,
        'independent_hub_velocity_correction_max_error_m_per_s': max(errors),
        'same_path_rear_rolling_correction_example_yaw_minus0p3_to1p7_m': W.rear_rolling_correction(1.7, -.3),
        'native_blender_executed_locally': False, 'production_hook_installed': False,
        'reference_pixels_read_by_audit': False, 'visual_pass': False, 'motion_pass': False,
        'ordinary_road_suspension_kinematics_pass': False,
        'limits': ['Track +.12m/side is a conditional source-supported hypothesis, not an independently measured physical dimension.',
                   'Root/camera must be jointly recalibrated; standalone activation conflicts with the opposite-side F500 holdout.',
                   'Rear upper/lower damper mount centres are inferred from the licensed source component ends. Unobserved control-arm hardpoints are not reconstructed.',
                   'Surface mounting and clearance are proved against locked source triangles; native importer/guard/shading/save-reopen still require GitHub execution.',
                   'Front track, clean crosscut appearance and dirty/repair widebody applicability remain OPEN.',
                   'Old original-pivot wheel-motion guard is intentionally unchanged and incompatible; widened wheels require the joint pivot-aware rolling path.']}
    path = Path(__file__).with_name('INACTIVE_REAR_DERIVATIVE_NUMERIC_AUDIT.json')
    path.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'status': report['status'], 'rear_track_m': report['rear_track_m'],
                      'sides': [{'side': r['physical_side'], 'clearance_m': r['minimum_triangle_to_tire_cylinder_radial_clearance_m']} for r in rows],
                      'report': str(path)}))


if __name__ == '__main__':
    main()
