"""Pure source/selection/projection audit for the optical candidate.

No Blender import, renderer, reference image or mocked bpy is used. Native
Blender guards and image QA remain separate, mandatory execution gates.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import struct

import numpy as np


ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
MODULE = ROOT / 'car_references/video01/clean_front_optical_refinement.py'
spec = importlib.util.spec_from_file_location('r12_optical_candidate', MODULE)
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)


def camera_rotation(row):
    if row.get('rotation_mode') == 'QUATERNION':
        w, x, y, z = row['rotation_quaternion']
        return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                         [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                         [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    x, y, z = row['rotation_euler']
    rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return rz @ ry @ rx


def car_rotation(row):
    a = row['yaw_radians']
    return np.array([[math.cos(a), -math.sin(a), 0.],
                     [math.sin(a), math.cos(a), 0.], [0., 0., 1.]])


def project(points, row):
    camera, car = row['native_camera'], row['native_vehicle_transform']
    world = np.asarray(points) @ car_rotation(car).T + car['location']
    local = (world - camera['location']) @ camera_rotation(camera)
    depth = -local[:, 2]
    assert np.all(depth > 0.)
    focal = 1920. * camera['lens_mm'] / camera['sensor_height_mm']
    return np.column_stack([540. + focal*local[:, 0]/depth,
                            960. - focal*local[:, 1]/depth + 1920.*camera['shift_y']])


def ray_hits(origin, target, points, triangles):
    vector = target-origin
    vector /= np.linalg.norm(vector)
    triangle = points[triangles]
    a, e1, e2 = triangle[:, 0], triangle[:, 1]-triangle[:, 0], triangle[:, 2]-triangle[:, 0]
    h = np.cross(vector, e2)
    det = np.einsum('ij,ij->i', e1, h)
    ok = abs(det) > 1.e-12
    inv = np.zeros_like(det)
    inv[ok] = 1./det[ok]
    s = origin-a
    u = inv*np.einsum('ij,ij->i', s, h)
    q = np.cross(s, e1)
    v = inv*np.einsum('j,ij->i', vector, q)
    t = inv*np.einsum('ij,ij->i', e2, q)
    valid = ok & (u >= -1.e-8) & (v >= -1.e-8) & (u+v <= 1+1.e-8) & (t > 0.)
    return sorted(float(value) for value in t[valid])


def source_normals(mesh_index):
    blob = M.ASSET_PATH.read_bytes()
    n = struct.unpack_from('<I', blob, 12)[0]
    gltf = json.loads(blob[20:20+n])
    binary = blob[28+n:]
    primitive = gltf['meshes'][mesh_index]['primitives'][0]
    accessor = gltf['accessors'][primitive['attributes']['NORMAL']]
    view = gltf['bufferViews'][accessor['bufferView']]
    assert accessor['componentType'] == 5126 and accessor['type'] == 'VEC3'
    values = np.ndarray((accessor['count'], 3), '<f4', binary,
                        offset=view.get('byteOffset', 0)+accessor.get('byteOffset', 0),
                        strides=(view.get('byteStride', 12), 4)).copy()
    return values[:, [0, 2, 1]] * [1., -1., 1.]


def surface_audit(source):
    p, t = np.asarray(source['points']), np.asarray(source['triangles'])
    selected = t[source['face_ids']]
    tri = p[selected]
    cross = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    area = np.linalg.norm(cross, axis=1)/2
    assert np.all(area > 1.e-13)
    normal = source_normals(source['mesh_index'])[selected]
    unit = cross/(2*area[:, None])
    dots = np.einsum('ijk,ik->ij', normal, unit)
    edges = {}
    for face in selected:
        for a, b in zip(face, np.roll(face, -1)):
            edges.setdefault(tuple(sorted((int(a), int(b)))), []).append((int(a), int(b)))
    return {'role': source['role'], 'source_mesh_index': source['mesh_index'],
            'selected_faces': len(selected), 'selected_vertices': len(source['selected_vertices']),
            'selected_bounds_car_m': source['selected_bounds_car_m'],
            'selected_triangle_positions_sha256': source['selected_triangle_positions_sha256'],
            'surface_area_m2': float(area.sum()), 'minimum_triangle_area_m2': float(area.min()),
            'nonmanifold_selected_edges': sum(len(v) > 2 for v in edges.values()),
            'boundary_edges_before_position_weld': sum(len(v) == 1 for v in edges.values()),
            'source_corner_normal_opposed_to_own_face': int(np.sum(dots < -.01)),
            'source_corner_normal_face_dot_min': float(dots.min()),
            'normal_audit_limit': 'Source supplied normals only; no normal is edited by candidate'}


def run():
    inventory = M.source_role_inventory()
    by_role = {row['role']: row for row in inventory}
    assert {row['role']: len(row['face_ids']) for row in inventory} == {
        'fog_cover': 109, 'fog_bulb_envelope': 101,
        'inner_headlamp_reflector': 242, 'outer_headlamp_projector_surface': 270}
    assert len(inventory) == 4
    assert sum(len(row['face_ids']) for row in inventory) == 722
    # Pure early-return protocol tests, not fake Blender objects or an API test.
    for state in ('dirty', 'repair', 'bare_metal', None):
        answer = M.refine_clean_front_optics({'root': {'vehicle_state': state}})
        assert answer['vehicle_mutated'] is False and answer['status'] == 'SKIPPED_NON_CLEAN'
    try:
        M.refine_clean_front_optics({'root': {'vehicle_state': 'clean'}, 'source_sha256': 'wrong'})
    except RuntimeError as error:
        assert 'locked E46' in str(error)
    else:
        raise AssertionError('Wrong source asset accepted')

    tree = ast.parse(MODULE.read_text())
    forbidden = [node for node in ast.walk(tree) if isinstance(node, ast.Attribute)
                 and node.attr in {'from_pydata', 'render', 'primitive_cube_add',
                                   'transform_apply', 'vertices_add'}]
    assert not forbidden
    source_code = MODULE.read_text()
    assert 'bpy.ops' not in source_code and 'ShaderNodeTexImage' not in source_code
    assert 'bpy.data.objects.new' not in source_code and 'bpy.data.lights.new' not in source_code

    locks = json.loads((HERE/'EVIDENCE_LOCKS.json').read_text())
    observations = json.loads((HERE/'SOURCE_OBSERVATIONS.json').read_text())
    vtree = ast.parse((ROOT/'car_references/video01/vehicle.py').read_text())
    fit_node = next(node.value for node in vtree.body if isinstance(node, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == 'CLEAN_HALO_SOURCE_FITS'
                            for t in node.targets))
    fits = ast.literal_eval(fit_node)
    halo_ids = ('outer_halo_positive_x', 'outer_halo_negative_x',
                'inner_halo_positive_x', 'inner_halo_negative_x')
    halo = dict(zip(halo_ids, [row['center'] for row in fits]))
    rows_by_frame = {row['frame']: row for row in locks['current_derivative_views']}
    residuals = []
    for pin in observations['source_named_pins']:
        projected = project([halo[pin['id']]], rows_by_frame[pin['frame']])[0]
        error = projected-pin['source_xy']
        residuals.append({**pin, 'native_source_center_projection': projected.tolist(),
                          'native_minus_source_xy_px': error.tolist(),
                          'error_norm_px': float(np.linalg.norm(error)),
                          'candidate_changes_this_position': False})

    cover = by_role['fog_cover']
    bulb = by_role['fog_bulb_envelope']
    cp, ct = np.asarray(cover['points']), np.asarray(cover['triangles'])
    bp, bt = np.asarray(bulb['points']), np.asarray(bulb['triangles'])[bulb['face_ids']]
    optical_paths = []
    for frame, side in ((36, -1), (181, 1), (290, 1)):
        row = rows_by_frame[frame]
        car = row['native_vehicle_transform']
        camera_car = (np.asarray(row['native_camera']['location'])-car['location']) @ car_rotation(car)
        face_ids = np.flatnonzero(np.sign(bp[bt].mean(1)[:, 0]) == side)
        side_faces = bt[face_ids]
        points = bp[np.unique(side_faces)]
        target = (points.min(0)+points.max(0))/2
        lens_hit = ray_hits(camera_car, target, cp, ct)
        bulb_hit = ray_hits(camera_car, target, bp, side_faces)
        assert bulb_hit
        # A recessed bulb need not be directly visible through the lens at
        # the grazing F36 view. Do not invent a moved/emissive cover to make
        # that ray exist. Reflector paths and shaded visibility are native
        # canary questions; F181/F290 do have the direct cover-before-bulb ray.
        gap = bulb_hit[0]-lens_hit[0] if lens_hit else None
        if frame in (181, 290):
            assert lens_hit and .001 < gap < .08
        else:
            assert not lens_hit
        optical_paths.append({'frame': frame, 'physical_x_side': side,
                              'camera_car_m': camera_car.tolist(),
                              'bulb_target_car_m': target.tolist(),
                              'first_native_cover_distance_m': lens_hit[0] if lens_hit else None,
                              'first_native_bulb_distance_m': bulb_hit[0],
                              'cover_before_bulb_ray_gap_m': gap,
                              'direct_bulb_center_ray_crosses_cover': bool(lens_hit),
                              'claim_limit': 'Native cover/bulb ordering only. At F36 the center ray misses the cover; native reflector/occlusion behaviour must be checked, not replaced with camera-facing emission.'})
    surface = [surface_audit(row) for row in inventory]
    area = {row['role']: row['surface_area_m2'] for row in surface}
    old_area_radiance = area['fog_cover']*2.5
    new_area_radiance = area['fog_bulb_envelope']*M.MATERIAL_SPEC['fog_bulb']['emission_strength']
    result = {'schema': 'V01_R12_CLEAN_FRONT_OPTICAL_OFFLINE_AUDIT_01',
              'status': 'PURE_SOURCE_GATES_PASSED_NATIVE_AND_VISUAL_PENDING',
              'module_sha256': hashlib.sha256(MODULE.read_bytes()).hexdigest(),
              'source_asset_sha256': M.SOURCE_SHA256,
              'evidence_locks_sha256': hashlib.sha256((HERE/'EVIDENCE_LOCKS.json').read_bytes()).hexdigest(),
              'source_observations_sha256': hashlib.sha256((HERE/'SOURCE_OBSERVATIONS.json').read_bytes()).hexdigest(),
              'surface_roles': surface, 'selected_native_face_total': 722,
              'unchanged_role_scopes': {
                  'mesh5_native_fog_reflectors': [0, 170],
                  'mesh5_rear_tube_not_a_front_dish': [170, 330],
                  'mesh22_upper_indicator_and_headlamp_bulbs': [0, 233],
                  'headlamp_black_rear_housing_mesh20': 'all',
                  'headlamp_frame_mesh21': 'all',
                  'main_headlamp_cover_and_halos': 'all',
                  'body_paint_camera_sun_world_geometry': 'all'},
              'cover_native_bulb_ray_paths': optical_paths,
              'source_fog_material_provenance': 'Locked glTF mesh22 material Headlamp_bulb is originally emissive; existing vehicle.py zeros it. Candidate re-enables only the two low fog-bulb envelopes.',
              'radiance_area_comparison': {
                  'old_opaque_cover_emission_strength': 2.5,
                  'new_native_bulb_emission_strength': M.MATERIAL_SPEC['fog_bulb']['emission_strength'],
                  'old_surface_area_times_strength': old_area_radiance,
                  'new_surface_area_times_strength': new_area_radiance,
                  'new_over_old': new_area_radiance/old_area_radiance,
                  'claim_limit': 'Unweighted emitting-area diagnostic only; not flux/lux or a brightness match. Material colour, reflection, occlusion and thin-sheet transmission differ.'},
              'named_halo_position_diagnostics': residuals,
              'non_clean_noop_protocol_cases': 4, 'wrong_source_rejected_before_bpy': True,
              'no_local_blender_or_render': True,
              'native_guard_required': True, 'visual_pass': False, 'motion_pass': False,
              'required_canaries': [36, 181, 290], 'held_out_view': 52}
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = run()
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps({'output': str(args.output),
                      'faces': result['selected_native_face_total'],
                      'ray_gaps_m': [r['cover_before_bulb_ray_gap_m']
                                     for r in result['cover_native_bulb_ray_paths']],
                      'native_pending': True, 'visual_pass': False}, indent=2))


if __name__ == '__main__':
    main()
