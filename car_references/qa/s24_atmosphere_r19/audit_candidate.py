"""Pure transport and integration checks; does not import or execute Blender."""
from pathlib import Path
import ast
import hashlib
import json
import math
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.video01 import s24_atmosphere_r19 as haze
from car_references.video01 import s24_other_debris_r19 as debris
from car_references.video01 import s24_camera_basis_r18 as basis
from car_references.infra.render_job import DRIVER
from car_references.characters import method_canary
from car_references.infra.s24_single_camera_diagnostic_r18 import METHOD_FRAMES

haze.verify_sources()
states = [haze.preimpact_state(534 + i / 10) for i in range(251)]
for state in states:
    for lobe in state['lobes']:
        assert all(math.isfinite(v) for v in lobe['center_world_m'])
        assert all(math.isfinite(v) and v > 0 for v in lobe['sigma_m'])
        assert math.isfinite(lobe['peak_per_m']) and lobe['peak_per_m'] > 0
for a, b in zip(states, states[1:]):
    assert b['lobes'][0]['center_world_m'][0] >= a['lobes'][0]['center_world_m'][0] - 1e-10
    assert b['lobes'][0]['center_world_m'][2] >= a['lobes'][0]['center_world_m'][2] - 1e-10
    if a['frame'] >= 542:
        assert b['transport']['primary_gaussian_mass_proxy'] <= a['transport']['primary_gaussian_mass_proxy'] + 1e-10
for frame in (533, 623, float('nan'), float('inf')):
    try:
        haze.preimpact_state(frame)
    except ValueError:
        pass
    else:
        raise AssertionError('Invalid frame admitted')
near = [haze.upper_near_state(560 + i / 10) for i in range(260)]
assert all(s['peak_per_m'] >= 0 and s['near_start_full_y'][0] > -.3 for s in near)
assert haze.upper_near_state(586) is None and haze.preimpact_state(560) is None

shift = basis.rigid_matrix()[2][3]
for key, start, end in [('wheel_airborne', 588, 594), ('plate', 598, 602)]:
    assert debris.vertical_bridge(start - 1, key, shift) == 0
    assert debris.vertical_bridge(start, key, shift) == 0
    assert debris.vertical_bridge(end, key, shift) == -shift
    h = 1e-4
    assert abs((debris.vertical_bridge(start+h, key, shift) - debris.vertical_bridge(start, key, shift))/h) < 1e-5
    assert abs((debris.vertical_bridge(end, key, shift) - debris.vertical_bridge(end-h, key, shift))/h) < 1e-5
assert not {'wheel_foreground', 'front_assembly'} & set(debris.PIECES)

tree = ast.parse(DRIVER)
compile(DRIVER, '<native-github-driver>', 'exec')
render = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'render_native_scene')
calls = {}
for node in ast.walk(render):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        calls.setdefault(node.func.id, []).append(node.lineno)
assert min(calls['apply_single_camera']) < min(calls['apply_s24_atmosphere']) < min(calls['apply_other_debris']) < min(calls['apply_method_canary'])
assert len(calls['verify_s24_atmosphere']) >= 5 and len(calls['verify_other_debris']) >= 2
assert 's24_refinements_r19_persistence' in DRIVER
assert method_canary.S24_METHOD_FRAMES == set(METHOD_FRAMES)
method_specs = {}
for frame in METHOD_FRAMES:
    spec = method_canary._s24_method_spec(frame)
    assert spec['placement_evidence']['frame'] == frame
    method_specs[frame] = spec['measured_placement']
assert all(method_specs[f]['scale'] < 1 for f in METHOD_FRAMES if f != 622)
assert method_specs[622]['scale'] == 1
for frame in (533, 535, 571, 623):
    try:
        method_canary._s24_method_spec(frame)
    except ValueError:
        pass
    else:
        raise AssertionError('Unadmitted method frame accepted')
env = ast.parse((ROOT/'car_references/video01/environment.py').read_text())
node = next(n for n in env.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '_FRAME_OWNED_SCENE_ID_PROPERTIES' for t in n.targets))
props = ast.literal_eval(node.value.args[0])
assert {'s24_atmosphere_r19', 's24_other_debris_r19_json', 'r19_front_bridge_native_json'} <= props

paths = [Path(haze.__file__), Path(debris.__file__), haze.DATA_PATH,
         Path(method_canary.__file__),
         ROOT/'car_references/infra/render_job.py', ROOT/'car_references/video01/environment.py']
report = {
    'schema': 'S24_ATMOSPHERE_AND_OTHER_DEBRIS_R19_PURE_PREFLIGHT',
    'source_pins_pass': True, 'continuous_preimpact_samples': len(states),
    'positive_finite_ellipsoids': True, 'center_right_up_monotone': True,
    'primary_mass_nonincreasing_after542': True,
    'upper_near_samples': len(near), 'upper_near_cohort_behind_declared_actor_anchor': True,
    'airborne_tyre_and_plate_bridge_C1_endpoints': True,
    'foreground_wheel_and_front_assembly_excluded': True,
    'actual_driver_order_and_reopen_gates_verified': True,
    'actual_method_builder_resolves_all_six_frame_specific_placements': method_specs,
    'new_scene_properties_reset_per_frame': True,
    'prior_R15_dust_proof_kept_as_history_before_deliberate_graph_change': True,
    'known_limit': 'Display contrast is a broad proxy, not recovered optical alpha. Actual native visual, actor separation, ground contact and complete motion are still pending.',
    'native_visual_pass': False, 'native_motion_pass': False,
    'full_current_video_QA_rounds': 0, 'local_Blender_execution': False,
    'source_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
}
out = Path(__file__).with_name('PURE_PREFLIGHT.json')
out.write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps({'report': str(out), 'preimpact_samples': len(states), 'near_samples': len(near), 'status': 'PURE_PASS_NATIVE_PENDING'}))
