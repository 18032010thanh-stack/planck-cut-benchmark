"""Reproduce the real standalone planner import mode, with no Blender."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
FAILED_COMMIT='1d56a5fb49dbc9453224f3185e220d9f1758dc5c'
request_bytes=subprocess.check_output(['git','show',FAILED_COMMIT+':car_references/direct_render_request.json'],cwd=ROOT)
request_path=HERE/'AT_REQUEST_REPRO.json';request_path.write_bytes(request_bytes)
env=dict(os.environ);env.pop('PYTHONPATH',None)
with tempfile.TemporaryDirectory(prefix='car-pure-planner-entry-')as temporary:
 output=Path(temporary)/'plan.json'
 cli=[sys.executable,'-s','car_references/infra/plan.py','--request',str(request_path.relative_to(ROOT)),'--output',str(output)]
 run=subprocess.run(cli,cwd=ROOT,env=env,text=True,capture_output=True)
 if run.returncode:raise RuntimeError(run.stderr)
 plan=json.loads(output.read_text());assert len(plan['request']['frames'])==17 and len(plan['jobs'])==7
 probe='''
import json,sys
from pathlib import Path
root=Path.cwd()
sys.path=[str(root/'car_references/infra')]+[p for p in sys.path if p and Path(p).resolve()!=root]
import direct_plan
request=json.loads(Path('car_references/qa/planner_entry_r01/AT_REQUEST_REPRO.json').read_text())
validated=direct_plan.validate_request(request)
assert len(direct_plan.matrix_for(validated)['include'])==7
assert not any(n=='car_references' or n.startswith('car_references.') or n in ('numpy','bpy') for n in sys.modules)
bad=dict(request);bad['save_blend']=False
try:direct_plan.validate_request(bad)
except ValueError:pass
else:raise AssertionError('save/reopen gate weakened')
bad=dict(request);bad['stage']='env_motion'
try:direct_plan.validate_request(bad)
except ValueError:pass
else:raise AssertionError('diagnostic motion gate weakened')
print(json.dumps({'direct_entry_import_and_admission':True,'native_package_or_numpy_or_bpy_imported':False,'negative_gates':2}))
'''
 admitted=subprocess.run([sys.executable,'-s','-c',probe],cwd=ROOT,env=env,text=True,capture_output=True)
 if admitted.returncode:raise RuntimeError(admitted.stderr)
 direct=json.loads(admitted.stdout)
 native='''
import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from car_references.infra import front_bridge_diagnostic_r19 as front,foreground_wheel_bridge_diagnostic_r19 as wheel
assert front._candidate().PAYLOAD_SHA256
assert wheel._candidate().DECLARATION==wheel.PROPERTY
print('Native lazy module identities resolved without executing Blender')
'''
 native_loaded=subprocess.run([sys.executable,'-s','-c',native],cwd=ROOT,env=env,text=True,capture_output=True)
 if native_loaded.returncode:raise RuntimeError(native_loaded.stderr)
out={'schema':'AT_STANDALONE_PLANNER_IMPORT_RECOVERY','failed_run_id':49372239022,
 'failed_git_sha':FAILED_COMMIT,'failed_before_Blender':True,'native_frames_produced':0,
 'exact_error':'front_bridge_diagnostic_r19.py:16 top-level car_references import raised ModuleNotFoundError in direct_plan.py/plan.py standalone mode',
 'cause':'The entry script adds infra, not the repository root, to sys.path. Package-context pure tests had hidden the top-level native-wrapper import.',
 'repair':'Only front/wheel native imports are delayed until native entry points. Request admission remains standard-library-only; no sys.path widening or ordinary helper change.',
 'PYTHONPATH_unset':True,'standalone_plan_cli_exit':run.returncode,'plan_summary':json.loads(run.stdout),
 'direct_entry_probe':direct,'native_lazy_module_import_probe':native_loaded.stdout.strip(),
 'request_sha256':hashlib.sha256(request_bytes).hexdigest(),'expected_request_sha256':'e5819a7e1386a06df75fb8b2792b6031be2e23726a591e08e4de282cbeacec83',
 'ordinary_helpers_changed':False,'native_geometry_pose_shading_tolerances_changed':False,
 'previous_failures_retained':True,'native_canary_recovery_still_required':True}
assert out['request_sha256']==out['expected_request_sha256']
(HERE/'STANDALONE_PREFLIGHT.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
