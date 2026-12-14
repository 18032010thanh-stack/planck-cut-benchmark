"""Check candidate scope and bindings against a real native D181 graph.

This reads a receipt. It does not emulate bpy or claim native construction.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys

from car_references.video01 import sunset_shared_radiance_r13 as C
from car_references.video01.sunset_sky import CLEAR_PALETTE, CLOUD_PALETTE


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--physics', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
    d = json.loads(args.physics.read_text())
    assert d['frame'] == [181, 0.]
    nodes = {n['name']: n for n in d['world']['graph']['nodes']}
    links = d['world']['graph']['links']

    def incoming(node, socket):
        rows = [r for r in links if r[2:] == [node, socket]]
        assert len(rows) == 1, (node, socket, rows)
        return rows[0]

    def value(node, socket):
        return next(r[2] for r in nodes[node]['inputs'] if r[0] == socket)

    def close(a, b, tolerance=2e-6):
        try:
            return len(a) == len(b) and max(abs(x-y) for x, y in zip(a, b)) < tolerance
        except TypeError:
            return abs(a-b) < tolerance

    outputs = [n['name'] for n in nodes.values() if n['type'] == 'ShaderNodeOutputWorld'
               and n['properties']['is_active_output']]
    assert len(outputs) == 1
    split = incoming(outputs[0], 'Surface')[0]
    physical_link, camera_link = incoming(split, 'Shader'), incoming(split, 'Shader_001')
    assert physical_link[0] == 'Low sunset sky lighting' and camera_link[0] == 'Background'
    assert incoming(split, 'Fac')[1] == 'Is Camera Ray'
    assert value('Background', 'Strength') == 1. and close(value('Low sunset sky lighting', 'Strength'), .4)
    camera_mix = incoming('Background', 'Color')[0]
    assert nodes[camera_mix]['properties']['blend_type'] == 'MIX'
    assert incoming(camera_mix, 'Color1')[0] == 'S08 observed clear teal atmosphere'
    shade = incoming(camera_mix, 'Color2')[0]
    detail = incoming(shade, 'Color2')[0]
    assert nodes[shade]['properties']['blend_type'] == 'MULTIPLY' and value(shade, 'Fac') == 1.
    assert close([value(detail, k) for k in ('From Min', 'From Max', 'To Min', 'To Max')], [.10, .95, .88, 1.08])
    for name, palette in (('S08 observed clear teal atmosphere', CLEAR_PALETTE),
                          ('S08 observed warm cloud illumination', CLOUD_PALETTE)):
        actual = nodes[name]['color_ramp']
        assert actual['settings']['interpolation'] == 'LINEAR' and len(actual['elements']) == len(palette)
        for (z, rgba), (expected_z, rgb) in zip(actual['elements'], palette):
            assert close(z, expected_z) and close(rgba, [*rgb, 1.])
    old_color = incoming('Low sunset sky lighting', 'Color')
    assert old_color[0] == 'R12 coherent reflection physical color with unchanged lower hemisphere'[:63]
    horizon = 'R12 coherent reflection continuous preserved lower-world horizon'[:63]
    assert nodes[horizon]['properties']['interpolation_type'] == 'SMOOTHSTEP'
    assert close([value(horizon, k) for k in ('From Min', 'From Max', 'To Min', 'To Max')], [0., .1, 0., 1.])
    altitude = incoming(horizon, 'Value')
    assert altitude[1] == 'Z'
    scope = [f for f in range(623) if C.profile_for_frame(f)]
    assert scope == list(range(144, 186))
    for f in set(range(623))-set(scope):
        assert C.refine_sunset_shared_radiance(f)['scene_mutated'] is False
    for f in (True, 1.5, float('nan'), float('inf')):
        try:
            C.profile_for_frame(f)
        except ValueError:
            pass
        else:
            raise AssertionError(f)
    assert 'bpy' not in sys.modules
    tree = ast.parse(Path(C.__file__).read_text())
    assert not any(isinstance(n, ast.Call) and ast.unparse(n.func).startswith('bpy.ops') for n in ast.walk(tree))
    assert not any(isinstance(n, ast.Constant) and n.value in
                   ('Is Glossy Ray', 'Is Diffuse Ray', 'Is Transmission Ray') for n in ast.walk(tree))
    report = {'schema': 'V01_R13_SHARED_SKY_SOURCE_CONTRACT_R01',
              'status': 'PURE_SCOPE_AND_ACTUAL_GRAPH_BINDING_PASS_NATIVE_PENDING',
              'script_sha256': sha(__file__), 'candidate_sha256': sha(C.__file__),
              'actual_D181_physics_sha256': sha(args.physics),
              'existing_physical_to_split_link_to_replace': physical_link,
              'existing_camera_to_split_link_preserved': camera_link,
              'existing_camera_color_source': incoming('Background', 'Color'),
              'existing_weather_color_source': old_color,
              'existing_world_altitude_binding': altitude, 'existing_horizon_node': horizon,
              'runtime_changes': {'new_nodes': 3, 'new_images_materials_objects_lights': 0,
                                  'removed_existing_links': 1, 'existing_node_value_changes': 0,
                                  'camera_branch_mutations': 0},
              'scope': {'frames': list(C.FRAME_RANGE), 'in_scope_count': len(scope),
                        'no_op_count_without_bpy_import': 623-len(scope),
                        'invalid_frame_guards_pass': True, 'parent_hook_must_be_component_shot8': True},
              'camera_palette_and_detail_values_equal_actual_D181': True,
              'no_bpy_operator_or_ray_family_exception': True, 'upper_radiance_gain': C.RADIANCE_GAIN,
              'native_API_executed': False, 'Blender_executed': False, 'reference_pixels_used': False,
              'visual_pass': False, 'motion_pass': False,
              'remaining_gates': ['Native graph construction and preservation guards',
                                  'Packed/reopened HDR and exact source identity',
                                  'Actual F-camera181 native comparison with paint D',
                                  'Ground/front/door/glass/cabin holdouts',
                                  'S08 motion and outgoing component transitions']}
    args.output.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'status': report['status'], 'candidate_sha256': report['candidate_sha256']}))


if __name__ == '__main__':
    main()
