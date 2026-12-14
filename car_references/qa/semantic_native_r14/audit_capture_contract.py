"""Pure preflight for native semantic capture; never imports or runs Blender."""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.infra import phone_road_native_semantics_r14 as M


def source_meshes(path):
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == M.SOURCE_SHA256
    assert struct.unpack_from('<III', data) == (0x46546C67, 2, len(data))
    length, kind = struct.unpack_from('<II', data, 12)
    assert kind == 0x4E4F534A
    gltf = json.loads(data[20:20+length])
    size, kind = struct.unpack_from('<II', data, 20+length)
    assert kind == 0x004E4942
    binary = memoryview(data)[28+length:28+length+size]

    def accessor(index):
        a = gltf['accessors'][index]; view = gltf['bufferViews'][a['bufferView']]
        code, width = {5126: ('f', 4), 5125: ('I', 4), 5123: ('H', 2)}[a['componentType']]
        components = {'SCALAR': 1, 'VEC3': 3}[a['type']]
        offset = view.get('byteOffset', 0)+a.get('byteOffset', 0)
        stride = view.get('byteStride', width*components)
        return np.array([struct.unpack_from('<'+code*components, binary, offset+i*stride)
                         for i in range(a['count'])])

    result = {}
    for index in (6, 18):
        primitive = gltf['meshes'][index]['primitives'][0]
        points = accessor(primitive['attributes']['POSITION'])[:, [0, 2, 1]]*np.array((1., -1., 1.))
        faces = accessor(primitive['indices']).astype(int).reshape(-1, 3)
        result[index] = (points, faces)
    return gltf, result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--asset', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    gltf, meshes = source_meshes(args.asset)
    checks = []
    glass, faces = meshes[18]
    groups = M._components(len(glass), faces.tolist())
    source_vertices = []
    for identity, source_index, expected in M.WINDSCREEN:
        assert np.max(np.abs(glass[source_index]-expected)) < 1.e-12
        found = np.flatnonzero(np.linalg.norm(glass-expected, axis=1) <= 2.5e-5)
        assert found.tolist() == [source_index]
        component = next(group for group in groups if source_index in group)
        assert len(component) == 51
        lo, hi = glass[component].min(0), glass[component].max(0)
        assert lo[0] < 0 < hi[0]  # The actual removed driver-window predicate cannot select this island.
        source_vertices.append({'id': identity, 'source_index': source_index,
            'source_car_m': list(expected), 'source_component_vertices': len(component),
            'source_component_bounds_m': [lo.tolist(), hi.tolist()],
            'unique_match': True, 'removed_driver_window_island': False})
    owner = next(node for node in gltf['nodes'] if node.get('mesh') == 18)
    assert owner['extras']['sourcePart'] == M.GLASS_SOURCE_PART
    checks.append('Both windshield landmarks uniquely belong to the retained 51-vertex original windscreen island')

    fog, faces = meshes[6]
    assert fog.shape == (71, 3) and faces.shape == (109, 3)
    fog = fog+np.array((0., .0015, 0.))
    fog_rows, total = [], 0
    for sign, side in ((1., 'driver'), (-1., 'passenger')):
        chosen = faces[np.all(sign*fog[faces, 0] > .5, axis=1)]
        centre, area = M._triangle_centroid(fog, chosen)
        assert sign*centre[0] > .5 and centre[1] < -1.9 and .29 < centre[2] < .4
        fog_rows.append({'id': 'fog_diffuser_'+side, 'triangles': len(chosen),
                         'source_derivative_centroid_m': centre.tolist(), 'surface_area_m2': area})
        total += len(chosen)
    assert total == 109
    checks.append('The actual licensed 109 fog triangles partition into two finite diffuser centroids')

    # A known rotated/translated planar surface gives an independent affine
    # ground truth. Rounded/irregular UV sampling and duplicates stand in for
    # loop data without assuming a rectangular four-corner design.
    angle = np.linspace(0., 2*np.pi, 60, endpoint=False)
    uv = np.c_[.5+.53*np.cos(angle), .48+.59*np.sin(angle)]
    uv = np.concatenate((uv, uv[[1, 7, 25, 42]]))
    expected = np.array([[.081, .012, .017], [.002, -.041, .188], [3.101, -8.527, .596]])
    points = np.c_[uv, np.ones(len(uv))] @ expected
    coefficients, proof = M.affine_uv_plane(uv, points)
    assert np.max(np.abs(coefficients-expected)) < 1.e-13
    sample = np.array([.317, .697, 1.])
    assert np.linalg.norm(sample@coefficients-sample@expected) < 1.e-13
    checks.append('All-loop UV affine inversion recovers independent rigid world mapping, including duplicate loops')
    float_coefficients, float_proof = M.affine_uv_plane(uv.astype(np.float32), points.astype(np.float32))
    assert float_proof['all_loop_max_residual_m'] < 2.e-6
    checks.append('The same mapping tolerates native float32 UV/world coordinates without an image-space fit')
    warped = points.copy(); warped[12, 2] += .0002
    try:
        M.affine_uv_plane(uv, warped)
        raise AssertionError('A warped screen incorrectly passed')
    except RuntimeError:
        pass
    try:
        M.affine_uv_plane(np.c_[np.arange(8), np.arange(8)], np.zeros((8, 3)))
        raise AssertionError('A collinear UV screen incorrectly passed')
    except RuntimeError:
        pass
    checks.append('Warped screen and degenerate UV samples fail closed')

    path = Path(M.__file__); text = path.read_text(); tree = ast.parse(text)
    forbidden_calls = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            expression = ast.unparse(node.func)
            if (expression.startswith('bpy.ops.') or expression.endswith(('.render', '.frame_set', '.to_mesh'))
                    or expression in ('scene.update', 'scene.view_layer.update', 'bpy.context.view_layer.update')
                    or expression.endswith(('.nodes.new', '.links.new'))):
                forbidden_calls.append(expression)
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            assert all(not isinstance(target, ast.Attribute) for target in targets)
    assert not forbidden_calls
    assert len(M.LANDMARK_IDS) == len(set(M.LANDMARK_IDS)) == 8
    assert 'bpy' not in sys.modules
    checks.append('Static contract has no Blender operator, frame change, mesh edit, node creation or attribute assignment')
    output = {
        'schema': 'V01_R14_NATIVE_SEMANTIC_CAPTURE_PURE_PREFLIGHT',
        'module_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'source_asset_sha256': M.SOURCE_SHA256, 'checks_passed': checks,
        'checks_count': len(checks), 'windshield_source_identity': source_vertices,
        'fog_centroids': fog_rows, 'affine_numeric_proof': proof,
        'affine_float32_proof': float_proof, 'landmark_ids': list(M.LANDMARK_IDS),
        'Blender_imported_or_rendered_locally': False,
        'source_video_pixels_used': False, 'scene_runtime_executed': False,
        'native_capture_pass': False, 'visual_pass': False, 'motion_pass': False,
        'next_gate': 'Actual GitHub S07/S08 frame147 native capture, exact image/receipt binding and displayed transition review',
    }
    args.output.write_text(json.dumps(output, indent=2)+'\n')
    print(json.dumps({'checks_passed': len(checks), 'module_sha256': output['module_sha256'],
                      'native_capture_pass': False, 'output': str(args.output)}))


if __name__ == '__main__':
    main()
