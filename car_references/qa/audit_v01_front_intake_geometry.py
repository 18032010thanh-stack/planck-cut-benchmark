"""Independent numeric gates for the static R12 front derivative; no render.

Run with Python + NumPy. Source faces are checked against the licensed GLB,
then manifold/winding/area, source seams, native contacts and multi-angle
projection are measured. Native Blender evaluated normals remain a separate
mandatory gate in the production helper and GitHub receipts.
"""
from pathlib import Path
import argparse
import ast
import hashlib
import importlib.util
import json
import math
import struct

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT/'car_references/video01/front_intake_geometry.py'
spec = importlib.util.spec_from_file_location('front_intake_candidate', MODULE)
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
ASSET = ROOT/'car_references/assets/road-bmw-m3-e46.glb'
INPUT = Path(__file__).with_name('front_intake_r12')


def glb_mesh(index):
    blob = ASSET.read_bytes()
    assert hashlib.sha256(blob).hexdigest() == M.SOURCE_SHA256
    size = struct.unpack_from('<I', blob, 12)[0]
    gltf = json.loads(blob[20:20+size]); binary = blob[28+size:]
    def accessor(index):
        a = gltf['accessors'][index]; view = gltf['bufferViews'][a['bufferView']]
        dtype = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]
        count = {'SCALAR': 1, 'VEC3': 3}[a['type']]; width = np.dtype(dtype).itemsize
        return np.ndarray((a['count'], count), dtype=dtype, buffer=binary,
                          offset=view.get('byteOffset', 0)+a.get('byteOffset', 0),
                          strides=(view.get('byteStride', width*count), width)).copy()
    primitive = gltf['meshes'][index]['primitives'][0]
    points = accessor(primitive['attributes']['POSITION'])[:, [0, 2, 1]]*[1, -1, 1]
    faces = accessor(primitive['indices']).reshape(-1, 3)
    return points, faces


def surface_metrics(vertices, faces, weld=False):
    if weld:
        unique, mapping, values = {}, [], []
        for point in vertices:
            key = tuple(np.round(point, 6))
            if key not in unique:
                unique[key] = len(values); values.append(point)
            mapping.append(unique[key])
        vertices, faces = np.asarray(values), np.asarray(mapping)[faces]
    positions = vertices[faces]
    cross = np.cross(positions[:, 1]-positions[:, 0], positions[:, 2]-positions[:, 0])
    lengths = np.linalg.norm(cross, axis=1)
    assert np.all(lengths > 1.e-14), 'Degenerate authored triangle'
    normals = cross/lengths[:, None]
    edges = {}
    for fi, face in enumerate(faces):
        for a, b in zip(face, np.roll(face, -1)):
            edges.setdefault(tuple(sorted((int(a), int(b)))), []).append((fi, int(a), int(b)))
    nonmanifold = [edge for edge, rows in edges.items() if len(rows) > 2]
    bad = [edge for edge, rows in edges.items() if len(rows) == 2 and rows[0][1:] == rows[1][1:]]
    angles = [math.degrees(math.acos(float(np.clip(normals[a[0]]@normals[b[0]], -1, 1))))
              for rows in edges.values() if len(rows) == 2 for a, b in [rows]]
    boundary = sum(len(rows) == 1 for rows in edges.values())
    volume = float(np.einsum('ij,ij->i', vertices[faces[:, 0]], cross).sum()/6)
    return {'vertices': len(vertices), 'triangles': len(faces),
            'minimum_triangle_area_m2': float(lengths.min()/2),
            'boundary_edges': boundary, 'nonmanifold_edges': len(nonmanifold),
            'inconsistent_winding_shared_edges': len(bad),
            'maximum_shared_edge_dihedral_degrees': max(angles, default=0),
            'p95_shared_edge_dihedral_degrees': float(np.percentile(angles, 95)) if angles else 0.,
            'signed_volume_m3_if_closed': volume if boundary == 0 else None,
            'bounds_car_m': [vertices.min(0).tolist(), vertices.max(0).tolist()]}


def normal_function():
    path = ROOT/'car_references/video01/vehicle.py'
    tree = ast.parse(path.read_text())
    node = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and
                node.name == '_connected_crease_corner_normals')
    namespace = {'math': math}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), 'exec'), namespace)
    return namespace[node.name]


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
    return rz@ry@rx


def project(points, record):
    camera, vehicle = record['camera'], record['vehicle_transform']
    yaw = vehicle['yaw_radians']; c, s = math.cos(yaw), math.sin(yaw)
    transform = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    world = np.asarray(points)@transform.T+vehicle['location']
    local = (world-camera['location'])@camera_rotation(camera)
    focal = 1920*camera['lens_mm']/camera['sensor_height_mm']; depth = -local[:, 2]
    assert np.all(depth > 0), 'Front component behind tested camera'
    return np.column_stack([540+focal*local[:, 0]/depth,
                            960-focal*local[:, 1]/depth+1920*camera['shift_y']])


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--output', required=True)
    args = parser.parse_args()
    data = M.load_design(); source, source_faces = glb_mesh(4)
    selected = set(data['removed_source_face_ids'])
    assert len(source) == 5889 and len(source_faces) == 8117 and len(selected) == 182
    assert not selected.intersection(M.PROTECTED_SOURCE_TRIANGLES)
    max_source_error = 0.
    for row in data['removed_source_faces']:
        assert source_faces[row['face']].tolist() == row['vertices']
        max_source_error = max(max_source_error, float(np.max(np.linalg.norm(
            source[source_faces[row['face']]]-row['positions_car_m'], axis=1))))
    for row in data['apron_source_boundary']+data['splitter_source_profile']:
        assert np.linalg.norm(source[row['source_vertex']]-row['position']) < 1.e-10
    assert max_source_error < 1.e-10
    parts, geometry = M.geometry_components(data)
    normals = normal_function(); metrics = {}
    for name, (vertices, faces, _) in parts.items():
        row = surface_metrics(vertices, faces)
        assert row['nonmanifold_edges'] == row['inconsistent_winding_shared_edges'] == 0, name
        if row['boundary_edges'] == 0:
            assert row['signed_volume_m3_if_closed'] > 0, name+' winding inside-out'
        crease = 55. if name == 'painted_intake_and_tunnel' or 'splitter' in name else 35.
        _, normal_proof = normals(vertices, faces, crease_degrees=crease)
        assert normal_proof['opposed_corners'] == 0, name
        row['authored_corner_normal_proof_before_native_encoding'] = normal_proof
        metrics[name] = row
    front = np.array(data['front_vertices']); faces = np.array(data['front_triangles'])
    seam_error = float(np.max(np.linalg.norm(front[data['front_outer_indices']]-
                                           data['source_boundary_positions'], axis=1)))
    assert seam_error == 0.
    front_cross = np.cross(front[faces[:, 1]]-front[faces[:, 0]], front[faces[:, 2]]-front[faces[:, 0]])
    assert np.all(front_cross[:, 1] < 0), 'New front graph has folded faces'
    surface = np.load(INPUT/'bumper_welded.npz')
    surviving = surface['triangles'][~np.isin(surface['source_faces'], list(selected))]
    original_vertices = surface['vertices']
    new_vertices, new_faces, _ = parts['painted_intake_and_tunnel']
    combined = surface_metrics(np.vstack([original_vertices, new_vertices]),
        np.vstack([surviving, new_faces+len(original_vertices)]), weld=True)
    assert combined['nonmanifold_edges'] == combined['inconsistent_winding_shared_edges'] == 0
    assert combined['boundary_edges'] == 76+len(data['front_hole_indices'])

    # Native top-deck ray contacts: the added apron and both lower stay pads
    # have to hit the actual plate triangles at the stated plane.
    plate_v, plate_f, _ = parts['grounded_front_splitter']
    top = [tri for tri in plate_f if np.max(abs(plate_v[tri, 2]-.143)) < 1.e-10]
    def top_contact(point):
        for tri in top:
            a, b, c = plate_v[tri, :2]
            uv = np.linalg.solve(np.column_stack([b-a, c-a]), np.asarray(point)[:2]-a)
            if min(1-uv.sum(), *uv) >= -1.e-7:
                return True
        return False
    for point in geometry['apron_splitter_contact_car_m']:
        assert top_contact(point), 'Apron missed the physical splitter top deck'
    for contact in geometry['stays_and_mounts']:
        point = np.asarray(contact['upper_surface_point_car_m'])
        native = front[faces[contact['upper_front_patch_triangle']]]
        reconstructed = np.asarray(contact['upper_barycentric'])@native
        assert np.linalg.norm(point-reconstructed) < 1.e-10
        center = np.asarray(contact['lower_splitter_surface_point_car_m'])
        assert top_contact(center)
        for angle in np.linspace(0, 2*math.pi, 33):
            edge = center+np.array([.009*math.cos(angle), .009*math.sin(angle), 0.])
            assert top_contact(edge), 'Lower stay mount overhangs its actual plate contact'

    camera_rows = json.loads((INPUT/'native_camera_receipt_extracts.json').read_text())
    projections = []
    for record in camera_rows:
        hole = new_vertices[data['front_hole_indices']]
        candidate = project(hole, record)
        # These two original source positions are the observed central lip
        # vertices, not an invented old rectangular opening.
        old_center = np.array([[5.372901767941585e-08, -2.2400529384613037, .4108770191669464],
                               [5.362428368016481e-08, -2.2221522331237793, .21428097784519196]])
        new_center = np.array([[0, data['shape']['front_y_upper_center'], data['shape']['upper_z']],
                               [0, data['shape']['front_y_floor_center'], data['shape']['floor_z']]])
        projections.append({'frame': record['frame'], 'native_camera_source': record['source'],
                            'pixel_space': [1080, 1920],
                            'new_front_aperture_bbox': np.r_[candidate.min(0), candidate.max(0)].tolist(),
                            'old_center_lip_top_and_floor': project(old_center, record).tolist(),
                            'new_center_lip_top_and_floor': project(new_center, record).tolist(),
                            'center_lip_delta_pixels': (project(new_center, record)-project(old_center, record)).tolist(),
                            'new_full_splitter_bbox': np.r_[project(plate_v, record).min(0),
                                                           project(plate_v, record).max(0)].tolist(),
                            'no_camera_or_vehicle_pose_refit': True})
    result = {'schema': 'V01_R12_FRONT_GEOMETRY_NUMERIC_AUDIT_V1',
              'module_sha256': hashlib.sha256(MODULE.read_bytes()).hexdigest(),
              'design_data_sha256': hashlib.sha256(M.DATA_PATH.read_bytes()).hexdigest(),
              'source_glb_sha256': M.SOURCE_SHA256,
              'source_body_original_counts': [5889, 8117, 24351],
              'source_face_scope': len(selected), 'source_face_guard_max_error_m': max_source_error,
              'source_contact_triangle_5479_preserved_in_original_and_survivor_map': True,
              'outer_seam_exact_coordinate_max_error_m': seam_error,
              'front_graph_face_folds': 0,
              'front_panel': surface_metrics(front, faces),
              'combined_source_bumper_and_replacement_surface': combined,
              'component_metrics': metrics, 'geometry': geometry,
              'all_apron_and_stay_contact_points_hit_native_authored_triangles': True,
              'projected_native_pose_checks': projections,
              'native_blender_evaluated_mesh_normal_guard': 'PENDING_GITHUB_EXECUTION',
              'visual_pass': False, 'motion_pass': False,
              'claim_limit': 'Arithmetic/topology gates only; no Blender render run locally and no visual similarity score'}
    Path(args.output).write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps({'output': args.output, 'selected_original_faces': len(selected),
                      'new_front_panel': [len(front), len(faces)],
                      'seam_error_m': seam_error, 'native_pending': True}, indent=2))


if __name__ == '__main__':
    main()
