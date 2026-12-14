"""Pure AST/sampling proof for the one-line S24 pre-impact dust gate."""
from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
H_SOURCE = '32db8c57e7504fdb5ba210d3fb77ad794262f3d9'
H_CRASH_FUNCTION_AST_SHA = '367a40ac84469f234962276bfac0bb89754676af3e9ad60bbbe58ab52fbc9d09'
H_UNCHANGED_BLOBS = {
    'reaction_context_refinement.py': 'b3381f4d63ff651c25e35f386a5ef6549c5c8f84',
    'crash_atmosphere_refinement.py': '14684c4f318e43fbe00f6ca77ba88450083a4c7d',
    'crash_debris.py': '4bc3dc3c111598bb32a8159b0bad81139fba189b',
    'crash_preimpact_smoke.py': '2c46c0a7ab38dddd04a5403d1d506b9488c6d835',
    'day_light_refinement.py': 'af3ad86cba61fba46b073426a01e5fe6914f7421',
}


def function(text, name):
    return next(node for node in ast.parse(text).body
                if isinstance(node, ast.FunctionDef) and node.name == name)


def assignment(node, name):
    return next(row for row in node.body if isinstance(row, ast.Assign)
                and isinstance(row.targets[0], ast.Name) and row.targets[0].id == name)


def ast_sha(node):
    return hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()


def blob_sha(path):
    data = path.read_bytes()
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--candidate', type=Path, default=ROOT / 'car_references/video01/environment.py')
    parser.add_argument('--output', type=Path, default=ROOT / 'car_references/qa/r13_recovery/S24_DUST_ONSET_F559_FIX.json')
    args = parser.parse_args()
    source_dir = ROOT / 'car_references/video01'
    candidate = args.candidate.read_text()
    crash = function(candidate, '_crash_atmosphere')
    density = assignment(crash, 'density')
    expected = ast.parse('sample_street_motion(dust_keys,frame)[0] if frame>=560 else 0.', mode='eval').body
    assert ast.dump(density.value, include_attributes=False) == ast.dump(expected, include_attributes=False)
    normalized = copy.deepcopy(crash)
    assignment(normalized, 'density').value = copy.deepcopy(expected.body)
    assert ast_sha(normalized) == H_CRASH_FUNCTION_AST_SHA, 'Change exceeds the one density gate'

    sampler = function((source_dir / 'location_city.py').read_text(), 'sample_street_motion')
    namespace = {}
    exec(compile(ast.Module(body=[sampler], type_ignores=[]), 'pure_sampler', 'exec'), namespace)
    keys = ast.literal_eval(assignment(crash, 'dust_keys').value)
    namespace['dust_keys'] = keys
    expression = compile(ast.Expression(body=density.value), 'dust_gate', 'eval')
    old = lambda frame: namespace['sample_street_motion'](keys, frame)[0]
    new = lambda frame: eval(expression, {**namespace, 'frame': frame})
    before = [534. + i / 8. for i in range(208)] + [559.999999]
    after = [560. + i / 8. for i in range(497)]
    assert all(new(frame) == 0. for frame in before)
    assert all(new(frame) == old(frame) for frame in after)
    blobs = {name: blob_sha(source_dir / name) for name in H_UNCHANGED_BLOBS}
    assert blobs == H_UNCHANGED_BLOBS, 'An allegedly unchanged H module differs'
    result = {
        'schema': 'V01_R13_S24_DUST_ONSET_F559_GATE_R01',
        'status': 'PURE_SCOPE_AND_SAMPLING_PASS_PENDING_NATIVE_559_560',
        'candidate_environment_sha256': hashlib.sha256(candidate.encode()).hexdigest(),
        'historical_H_source': H_SOURCE,
        'historical_H_environment_git_blob': '0a31dfa69674816f6f8b34e0bca4205f6e9b7429',
        'pre_gate_crash_function_AST_identical_to_H': True,
        'normalized_crash_function_AST_sha256': ast_sha(normalized),
        'exact_change': 'Density is zero for all frame<560; same original sampler and keys otherwise',
        'H_and_current_identical_module_git_blobs': blobs,
        'camera_dust_debris_preimpact_daylight_were_already_in_H': True,
        'flash_vignette_and_all_other_crash_function_AST_unchanged': True,
        'tested_preimpact_fractional_samples': len(before),
        'tested_postimpact_fractional_samples': len(after),
        'maximum_post560_density_difference': max(abs(new(frame)-old(frame)) for frame in after),
        'density_witnesses': [{'frame': frame, 'H_and_pre_gate_density': old(frame),
                              'candidate_density': new(frame)}
                             for frame in (558., 559., 559.5, 559.999999, 560., 560.5, 564., 576., 594., 606., 622.)],
        'reason': 'The legacy warm volume was constructed at F559 because interpolation558->560 yields density .15. The post-impact replacement starts560, and the pre-impact helper only retires rear-tire puffs.',
        'not_an_assembly_or_timestamp_diagnosis': True,
        'native_visual_pass': False, 'motion_pass': False, 'Blender_loaded_or_rendered': False,
        'native_canaries': [559, 560, 576, 594, 622],
        'remaining_risks': ['Flash shape/energy at560', 'Early plate/panel rigid orientation at576',
                            'Hood/wheel/plate flight at594', 'Support/layout and haze at622',
                            'Actor depth, contact and source-fps motion remain open'],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'output': str(args.output), 'F559': new(559.), 'F560': new(560.),
        'post560_max_difference': result['maximum_post560_density_difference'],
        'unchanged_H_modules': len(blobs), 'native_visual_pass': False}, indent=2))


if __name__ == '__main__':
    main()
