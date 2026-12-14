"""Read actual Q graph receipts and check the bounded candidate contract.

This does not emulate bpy or claim native API success. It catches stale
source-node bindings and scope/parameter mistakes before a paid native job.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text())


def check_actual(frame, path, candidate):
    d = load(path)
    profile = candidate.profile_for_frame(frame)
    nodes = {n['name']: n for n in d['world']['graph']['nodes']}
    links = d['world']['graph']['links']
    def value(node, identifier):
        return next(row[2] for row in nodes[node]['inputs'] if row[0] == identifier)
    def incoming(node, socket):
        found = [r for r in links if r[2:] == [node, socket]]
        assert len(found) == 1, (node, socket, found)
        return found[0]
    clear = profile['clear_palette']
    mixes = [r[2] for r in links if r[0] == clear and r[3] == 'Color1'
             and nodes[r[2]]['type'] == 'ShaderNodeMixRGB'
             and nodes[r[2]]['properties']['blend_type'] == 'MIX']
    assert len(mixes) == 1
    coverage = incoming(mixes[0], 'Fac')[0]
    assert nodes[coverage]['properties']['operation'] == 'MULTIPLY'
    a = incoming(coverage, 'Value')[0]
    b = incoming(coverage, 'Value_001')[0]
    mask, horizon = sorted((a, b), key=lambda n: value(n, 'From Min'), reverse=True)
    for node, expected in ((mask, (.22, .57, profile['cloud_coverage_max'], 0.)),
                           (horizon, (.10, .20, 0., 1.))):
        assert candidate._close([value(node, k) for k in ('From Min', 'From Max', 'To Min', 'To Max')], expected)
    assert nodes[mask]['properties']['interpolation_type'] == 'SMOOTHSTEP'
    assert nodes[horizon]['properties']['interpolation_type'] == 'LINEAR'
    hsv = incoming(mask, 'Value')[0]
    assert nodes[hsv]['properties']['mode'] == 'HSV'
    env = incoming(hsv, 'Color')[0]
    mapping = incoming(env, 'Vector')[0]
    assert candidate._close(value(mapping, 'Location'), (0, 0, 0))
    assert candidate._close(value(mapping, 'Rotation'), (0, 0, profile['cloud_rotation_z']))
    assert candidate._close(value(mapping, 'Scale'), (1, 1, 1.2))
    direction = incoming(mapping, 'Vector')
    altitude = incoming(horizon, 'Value')
    assert altitude[1] == 'Z'
    assert incoming(altitude[0], 'Vector')[:2] == direction[:2]
    coordinates = direction
    if frame == 290:
        assert nodes[direction[0]]['type'] == 'ShaderNodeVectorMath'
        assert nodes[direction[0]]['properties']['operation'] == 'NORMALIZE'
        coordinates = incoming(direction[0], 'Vector')
    assert nodes[coordinates[0]]['type'] == 'ShaderNodeTexCoord' and coordinates[1] == 'Generated'
    assert nodes[env]['image'][2] == 'Linear Rec.709'
    assert Path(nodes[env]['image'][1]).name == 'cloud_layers_2k.hdr'
    sky = nodes[profile['sky']]['properties']
    for key, expected in (('dust_density', profile['old_dust']), ('air_density', profile['air']),
                          ('altitude', 50), ('ozone_density', 1)):
        assert candidate._close(sky[key], expected), (key, sky[key], expected)
    assert sky['sky_type'] == 'NISHITA' and sky['sun_disc'] is False
    assert candidate._close(value(profile['physical_background'], 'Strength'), profile['physical_strength'])
    sun = next(o for o in d['objects'] if o['name'] == 'Directional sunlight')
    source = np.array(sun['matrix'])[:3, 2]
    source /= np.linalg.norm(source)
    assert candidate._close(source, profile['sun_direction'])
    light = next(l['data'] for l in d['lights'] if l['object'] == 'Directional sunlight')
    assert candidate._close(light['energy'], profile['sun_energy'])
    assert candidate._close(light['color'], profile['sun_color'])
    assert candidate._close(light['angle'], math.radians(1))
    physical_link = incoming(profile['physical_background'], 'Color')
    if frame == 181:
        assert physical_link[0] == profile['sky']
    else:
        assert physical_link[0] == 'S15 bounded warm non-solar environment'
        assert candidate._close(value('Day physical bounded ambient sky', 'Fac'), .22)
        assert candidate._close(value('S15 bounded warm non-solar environment', 'Color2'), (2.47, 1.9, 1.216, 1.))
        tint = incoming('Day physical bounded ambient sky', 'Color1')[0]
        cap = incoming(tint, 'Color1')[0]
        hdr = incoming(cap, 'Vector')[0]
        hdr_mapping = incoming(hdr, 'Vector')[0]
        assert candidate._close(value(tint, 'Color2'), (1., .93, .82, 1.))
        assert nodes[cap]['properties']['operation'] == 'MINIMUM'
        assert candidate._close(value(cap, 'Vector_001'), (1.2,)*3)
        assert candidate._close(value(hdr_mapping, 'Location'), (0, 0, 0))
        assert candidate._close(value(hdr_mapping, 'Rotation'), (0, 0, 1.25))
        assert candidate._close(value(hdr_mapping, 'Scale'), (1, 1, 1))
        assert nodes[hdr]['image'][2] == 'Linear Rec.709'
    return {'frame': frame, 'actual_Q_physics_sha256': sha(path),
            'actual_cloud_binding': {'mix': mixes[0], 'coverage': coverage, 'mask': mask,
                'horizon': horizon, 'environment': env, 'mapping': mapping},
            'expected_single_link_replacement': physical_link,
            'baseline_graph_and_sun_parameters_match': True}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--workspace', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    module_path = args.workspace/'production/car_references/video01/clean_reflection_environment_refinement.py'
    spec = importlib.util.spec_from_file_location('candidate', module_path)
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    assert 'bpy' not in sys.modules
    in_scope = []
    for f in range(623):
        profile = candidate.profile_for_frame(f)
        if profile:
            in_scope.append(f)
        else:
            r = candidate.refine_clean_reflection_environment(f)
            assert r['applied'] is False and r['scene_mutated'] is False
    assert in_scope == list(range(144, 186))+list(range(279, 291))
    assert 'bpy' not in sys.modules
    for invalid in (True, 1.5, float('nan'), float('inf')):
        try:
            candidate.profile_for_frame(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid frame accepted')
    energy = load(HERE/'CANDIDATE_ENERGY_AUDIT.json')
    parameters = energy['parameters']
    assert candidate.NEW_DUST_DENSITY == parameters['new_dust_density']
    assert candidate.CLEAR_FACTOR == parameters['clear_scalar']
    assert candidate.CLOUD_ADDITION == parameters['cloud_scalar_addition']
    assert list(candidate.HORIZON_Z) == parameters['horizon_old_to_new_z_smoothstep']
    records = []
    for f, job in ((181, 2), (290, 5)):
        path = args.workspace/f'evidence/r12q/car-receipts-49183610489-1-v01-{job:03}-{f:06}-{f:06}/paint_components/F{f:06}/production_scene_fingerprint_payload.json'
        record = check_actual(f, path, candidate)
        fine = energy['frames'][str(f)]['convergence'][-1]
        for mode, key in (('coherent', 'neutral_gain'), ('aerosol_only', 'dust_only_gain')):
            gain = candidate.profile_for_frame(f, mode)['neutral_gain']
            assert gain == fine[key]
            record[mode+'_float32_gain_relative_rounding'] = float(np.float32(gain))/gain-1
        records.append(record)
    t = np.linspace(-1, 1, 10001)
    g = np.clip((t-candidate.HORIZON_Z[0])/(candidate.HORIZON_Z[1]-candidate.HORIZON_Z[0]), 0, 1)
    h = g*g*(3-2*g)
    assert np.all(h[t <= 0] == 0) and np.all(h[t >= .1] == 1)
    assert np.isfinite(h).all() and h.min() == 0 and h.max() == 1 and np.min(np.diff(h)) >= 0
    tree = ast.parse(module_path.read_text())
    assert not any(isinstance(n, ast.Call) and ast.unparse(n.func).startswith('bpy.ops') for n in ast.walk(tree))
    assert not any(isinstance(n, ast.Constant) and n.value in ('Is Glossy Ray', 'Is Diffuse Ray', 'Is Transmission Ray') for n in ast.walk(tree))
    result = {'schema': 'V01_R12_CLEAN_REFLECTION_SOURCE_CONTRACT_R01',
        'status': 'PURE_SCOPE_AND_ACTUAL_GRAPH_CONTRACT_PASS_NATIVE_PENDING',
        'script_sha256': sha(__file__), 'candidate_module_sha256': sha(module_path),
        'energy_audit_sha256': sha(HERE/'CANDIDATE_ENERGY_AUDIT.json'),
        'in_scope_frame_count': len(in_scope), 'no_op_frame_count_no_bpy_import': 623-len(in_scope),
        'exact_ranges': [[144, 185], [279, 290]], 'actual_Q_graph_bindings': records,
        'lower_world_gate_exact_zero_below_horizon': True,
        'finite_monotonic_continuous_transition': True,
        'no_render_operator_or_glossy_only_condition_in_module': True,
        'reference_pixels_used': False, 'native_API_executed': False,
        'independent_peer_review': 'Not performed; smoke agent explicitly unavailable, not a pass',
        'remaining_gates': ['Actual native graph/API construction', 'Packed/reopened resource and state checks',
                            'Beauty plus component passes', 'Door/glass/road/background holdouts', 'Temporal sequence']} 
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
