"""Run the S23 pure QA in a minimal fresh tree, with prepared licensed asset."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import numpy
import scipy

ROOT=Path(__file__).resolve().parents[2]
QA=Path(__file__).resolve().parent
EXISTING_DEPENDENCIES=(
 'car_references/qa/audit_v01_s02_physical_numeric.py',
 'car_references/video01/location_rear_lookout.py',
 'car_references/video01/location_city.py',
 'car_references/video01/environment.py',
 'car_references/video01/departure_contact_history.py',
)
ASSET='car_references/assets/road-bmw-m3-e46.glb'

def audit():
    manifest=json.loads((QA/'V01_R12_S23_OPTICS_DIAGNOSTIC_FROZEN_FILES.json').read_text())
    files=list(manifest['files'])+list(EXISTING_DEPENDENCIES)+[ASSET]
    for path,digest in manifest['files'].items():
        if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=digest:
            raise RuntimeError('Frozen diagnostic input changed: '+path)
    commands=[
      ['car_references/qa/audit_v01_s23_optics_diagnostic_static.py'],
      ['car_references/qa/audit_v01_s23_metric_camera_bundle.py','--lens','42','--camera-travel','0','--output','fixed42.json'],
      ['car_references/qa/audit_v01_s23_metric_candidate.py'],
    ]
    records=[]
    with tempfile.TemporaryDirectory(prefix='s23-minimal-pure-qa-') as directory:
        dst=Path(directory)
        for path in files:
            target=dst/path;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/path,target)
        for command in commands:
            result=subprocess.run([sys.executable,*command],cwd=dst,text=True,capture_output=True,timeout=60)
            if result.returncode:raise RuntimeError('Minimal-tree QA failed: '+repr(command)+'\n'+result.stderr)
            records.append({'arguments':command,'exit_code':result.returncode,
                            'stdout_sha256':hashlib.sha256(result.stdout.encode()).hexdigest()})
        profile=json.loads((dst/'fixed42.json').read_text())
        frozen=json.loads((QA/'V01_R12_S23_METRIC_CAMERA_PROFILE.json').read_text())['selected_fixed42_reproduction']
        if profile['camera_parameters']!=frozen['camera_parameters']:
            raise RuntimeError('Minimal-tree camera reproduction changed')
        failed=json.loads((dst/'car_references/qa/V01_R12_S23_METRIC_CANDIDATE_AUDIT.json').read_text())
        if failed['status']!='REJECTED_ACCELERATION_MODEL_DO_NOT_INTEGRATE':
            raise RuntimeError('Rejected motion lost its rejection status')
    return {'schema':'V01_R12_S23_MINIMAL_TREE_REPRODUCTION_DEPENDENCIES_01',
       'status':'PASS_PURE_PYTHON_NO_BLENDER','native_visual_pass':False,
       'python':sys.version,'numpy':numpy.__version__,'scipy':scipy.__version__,
       'ordinary_python_packages':['numpy','scipy'],
       'new_source_and_json_files_covered_by_frozen_manifest':list(manifest['files']),
       'additional_already_tracked_source_dependencies':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()for p in EXISTING_DEPENDENCIES},
       'prepared_asset_required':{'path':ASSET,'sha256':hashlib.sha256((ROOT/ASSET).read_bytes()).hexdigest(),
          'not_tracked_binary':'Use existing assets/manifest.json + asset-preparation workflow; do not add duplicate GLB to git.'},
       'no_private_analysis_files_or_reference_frame_pixels_required':True,
       'commands':records,'fixed42_camera_vector_exactly_reproduced':True,
       'rejected_motion_status_preserved':True}

if __name__=='__main__':
    result=audit();(QA/'V01_R12_S23_REPRODUCTION_DEPENDENCIES.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k]for k in ('status','python','numpy','scipy','additional_already_tracked_source_dependencies',
          'prepared_asset_required','fixed42_camera_vector_exactly_reproduced','rejected_motion_status_preserved')},indent=2))
