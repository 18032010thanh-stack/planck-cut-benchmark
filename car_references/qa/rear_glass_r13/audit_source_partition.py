#!/usr/bin/env python3
"""Read locked glTF and actual native camera; never execute Blender."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import struct

import numpy as np


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--asset', type=Path, required=True)
    parser.add_argument('--native-receipts', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    helper_path = root/'car_references/video01/rear_glass_tint_r13.py'
    spec = importlib.util.spec_from_file_location('rear_glass_pure', helper_path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    raw = args.asset.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    # Obtain the exact existing lock rather than trusting an asset filename.
    import ast
    constants = ast.parse((root/'car_references/video01/vehicle.py').read_text())
    locked = next(ast.literal_eval(node.value) for node in constants.body
                  if isinstance(node, ast.Assign)
                  and any(isinstance(target, ast.Name) and target.id == 'ASSET_SHA256'
                          for target in node.targets))
    assert digest == locked
    size = struct.unpack_from('<I', raw, 12)[0]
    document = json.loads(raw[20:20+size])
    binary = raw[28+size:]

    def accessor(index):
        value = document['accessors'][index]
        view = document['bufferViews'][value['bufferView']]
        width = {'SCALAR': 1, 'VEC3': 3}[value['type']]
        dtype = np.dtype({5123: '<u2', 5125: '<u4', 5126: '<f4'}[value['componentType']])
        return np.ndarray((value['count'], width), dtype=dtype, buffer=binary,
                          offset=view.get('byteOffset', 0)+value.get('byteOffset', 0),
                          strides=(view.get('byteStride', width*dtype.itemsize), dtype.itemsize)).copy()

    node = next(node for node in document['nodes']
                if node.get('extras', {}).get('sourcePart') == helper.SOURCE_PART)
    primitive = document['meshes'][node['mesh']]['primitives'][0]
    points = accessor(primitive['attributes']['POSITION']).astype(float)[:, [0, 2, 1]]
    normals = accessor(primitive['attributes']['NORMAL']).astype(float)[:, [0, 2, 1]]
    points[:, 1] *= -1
    normals[:, 1] *= -1
    faces = accessor(primitive['indices']).astype(int).reshape(-1, 3)
    edges = set(tuple(sorted(pair)) for face in faces for pair in
                ((face[0], face[1]), (face[1], face[2]), (face[2], face[0])))
    selected = helper.rear_components(points, edges)
    rows, all_faces = [], []
    actual = next(row for row in json.loads(args.native_receipts.read_text())
                  if row['frame_zero_based'] == 500)
    native_transform = actual['builder_metadata']['vehicle_transform']
    yaw = native_transform['yaw_radians']
    rotation = np.array([[np.cos(yaw), -np.sin(yaw), 0],
                         [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])
    camera = np.array(actual['camera']['matrix_world']).reshape(4, 4)[:3, 3]
    for role, item in selected.items():
        mask = np.all(np.isin(faces, list(item['vertices'])), axis=1)
        assert mask.sum() == helper.EXPECTED[role][1]
        chosen = faces[mask]
        centre = points[chosen].mean(axis=1) @ rotation.T + native_transform['location']
        normal = normals[chosen].mean(axis=1) @ rotation.T
        normal /= np.linalg.norm(normal, axis=1)[:, None]
        ray = camera-centre
        ray /= np.linalg.norm(ray, axis=1)[:, None]
        cosine = np.abs(np.sum(normal*ray, axis=1))
        ct = np.sqrt(1-(1-cosine*cosine)/1.45**2)
        reflectance = .5*(((cosine-1.45*ct)/(cosine+1.45*ct))**2 +
                         ((1.45*cosine-ct)/(1.45*cosine+ct))**2)
        rows.append({'role': role, 'vertices': len(item['vertices']), 'faces': int(mask.sum()),
                     'bounds_car_local': item['bounds'],
                     'F500_unweighted_triangle_fresnel_p05_p50_p95': np.percentile(reflectance, [5, 50, 95]).tolist()})
        all_faces.extend(np.flatnonzero(mask).tolist())
    assert len(all_faces) == len(set(all_faces)) == 132
    selected_centres = points[faces[all_faces]].mean(axis=1)
    assert np.all(selected_centres[:, 1] > .46) and np.all(selected_centres[:, 2] > .92)
    report = {'status': 'SOURCE_PARTITION_PASS_NATIVE_OPTICAL_EFFECT_UNMEASURED',
              'asset_sha256': digest, 'helper_sha256': hashlib.sha256(helper_path.read_bytes()).hexdigest(),
              'source_glass_vertices_faces': [len(points), len(faces)],
              'rear_selected_vertices_faces': [sum(len(value['vertices']) for value in selected.values()), 132],
              'components': rows, 'transmission_before': helper.SOURCE_TINT,
              'transmission_candidate': helper.CANDIDATE_TINT,
              'fresnel_note': 'Geometry diagnostic, not pixel visibility or separation of actual reflected and transmitted energy. Native root floor correction is omitted, so these values are approximate.',
              'candidate_numeric_coefficients_inferred_not_measured': True,
              'front_glass_headlamp_and_removed_driver_window_excluded': True,
              'production_hook_changed': False, 'visual_pass': False, 'motion_pass': False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
