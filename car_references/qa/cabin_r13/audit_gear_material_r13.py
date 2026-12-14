"""Compare the bounded gear candidate to an actual retained native payload.

This runs ordinary Python only. It does not execute Blender or claim native
mutation isolation; the helper's runtime guards must pass on GitHub.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import struct


PAYLOAD_SHA256 = '2699c93e4ff54d89f054ad825ea469532dfde24fb05a864e40308e0cb39be79d'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--asset', type=Path, required=True)
    parser.add_argument('--native-payload', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    module_path = Path(__file__).resolve().parents[2] / 'video01/gear_material_r13.py'
    spec = importlib.util.spec_from_file_location('gear_material_r13_candidate', module_path)
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    assert sha(args.asset) == candidate.SOURCE_SHA256
    assert sha(args.native_payload) == PAYLOAD_SHA256
    data = args.asset.read_bytes()
    gltf = json.loads(data[20:20 + struct.unpack_from('<I', data, 12)[0]])
    nodes = [node for node in gltf['nodes'] if node.get('name') == 'Object_192']
    assert len(nodes) == 1 and nodes[0]['extras']['sourcePart'] == candidate.SOURCE_PART
    primitives = gltf['meshes'][nodes[0]['mesh']]['primitives']
    assert len(primitives) == 1
    primitive = primitives[0]
    source_material = gltf['materials'][primitive['material']]
    assert source_material['name'] == candidate.SOURCE_MATERIAL
    assert not any(name.startswith('TEXCOORD') for name in primitive['attributes'])
    material_users = [node.get('name') for node in gltf['nodes'] if 'mesh' in node
                      and any(p.get('material') == primitive['material']
                              for p in gltf['meshes'][node['mesh']]['primitives'])]
    assert material_users == ['Object_192']

    native = json.loads(args.native_payload.read_text())
    objects = native['objects']
    obj = objects['Object_192'] if isinstance(objects, dict) else next(
        item for item in objects if item['name'] == 'Object_192')
    assert obj['materials'] == [candidate.SOURCE_MATERIAL]
    graph = native['materials'][candidate.SOURCE_MATERIAL]['graph']
    assert len(graph['nodes']) == 2
    assert graph['links'] == [['Principled BSDF', 'BSDF', 'Material Output', 'Surface']]
    shaders = [node for node in graph['nodes'] if node['type'] == 'ShaderNodeBsdfPrincipled']
    assert len(shaders) == 1
    actual_inputs = {item[0]: item[2] for item in shaders[0]['inputs']}
    for key, expected in candidate.BASELINE.items():
        actual = actual_inputs[key]
        a = actual if isinstance(actual, list) else [actual]
        b = list(expected) if isinstance(expected, (tuple, list)) else [expected]
        assert len(a) == len(b) and max(abs(x-y) for x, y in zip(a, b)) <= 2e-6, key
    changes = {key: [candidate.BASELINE[key], candidate.CANDIDATE[key]]
               for key in candidate.BASELINE
               if candidate.BASELINE[key] != candidate.CANDIDATE[key]}
    assert changes == {'Metallic': [1., 0.], 'Roughness': [1., .35]}
    compile(module_path.read_text(), str(module_path), 'exec')
    report = {
        'schema': 'V01_R13_GEAR_CANDIDATE_NATIVE_BASELINE_AUDIT_R01',
        'status': 'SOURCE_AND_RETAINED_NATIVE_CONTRACT_PASS_NEW_NATIVE_CANDIDATE_PENDING',
        'candidate_revision': candidate.REVISION,
        'candidate_helper_sha256': sha(module_path),
        'source_asset_sha256': sha(args.asset),
        'actual_D181_payload_sha256': sha(args.native_payload),
        'actual_D181_object_binding_and_active_shader_match': True,
        'source_asset_has_one_gear_primitive_and_one_material_user': True,
        'source_gear_TEXCOORD_present': False,
        'new_candidate_shader_inputs': changes,
        'all_other_declared_inputs_identical': True,
        'roughness_status': 'INFERRED_035_NOT_SOURCE_MEASURED',
        'helper_python_syntax': 'PASS',
        'local_Blender_executed': False,
        'new_native_runtime_guards_executed': False,
        'native_runtime_guard_requirements': [
            'exact asset and Object_192/sourcePart',
            'one material slot and retained direct two-node baseline graph',
            'baseline active Principled inputs verified before mutation',
            'only Metallic/Roughness differ in copied shader',
            'original shader, gear geometry/normals/UV/transform/mesh slots unchanged',
            'all non-gear object material slot bindings unchanged',
        ],
        'native_canary_frames': [401, 410, 422],
        'native_visual_pass': False, 'native_motion_pass': False,
    }
    args.out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'helper_sha256': sha(module_path),
                      'audit_sha256': sha(args.out)}, indent=2))


if __name__ == '__main__':
    main()
