"""Pure camera inversion and AST scope checks. No Blender or mock bpy."""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import math
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
QA=Path(__file__).resolve().parent


def audit():
    path=ROOT/'car_references/video01/departure_metric_camera.py'
    spec=importlib.util.spec_from_file_location('s23_camera',path)
    camera=importlib.util.module_from_spec(spec);spec.loader.exec_module(camera)
    errors=[]
    for frame in range(500,534):
        basis=np.array(camera.camera_basis(frame))
        assert np.max(np.abs(basis@basis.T-np.eye(3)))<1.e-12
        assert camera.camera_pose(frame)['location']==camera.LOCATION
        assert camera.camera_pose(frame)['lens']==42.
        for pixel in ((0,0),(1080,0),(0,1920),(1080,1920),(540,960)):
            origin,ray=camera.pixel_ray(frame,pixel)
            point=np.array(origin)+np.array(ray)*20
            errors.append(math.dist(camera.project_world(frame,point)[:2],pixel))
    for frame in (499,534):
        try:camera.camera_pose(frame)
        except ValueError:pass
        else:raise AssertionError('Cross-shot camera scope failure')
    poses=json.loads((QA/'V01_R12_S23_OPTICS_CANARY_POSES.json').read_text())
    assert poses['diagnostic_only'] and not poses['production_motion_callback_supplied']
    assert [r['frame']for r in poses['snapshots']]==[500,508,515,522,530]
    assert all(r['location_m'][2]==0. and r['motion_approved']is False for r in poses['snapshots'])
    files=['car_references/video01/departure_metric_camera.py',
           'car_references/video01/departure_pose_diagnostic.py',
           'car_references/qa/audit_v01_s23_metric_camera_bundle.py',
           'car_references/qa/rejected_s23_metric_pchip.py',
           'car_references/qa/audit_v01_s23_metric_candidate.py']
    for filename in files:ast.parse((ROOT/filename).read_text())
    helper=ast.parse((ROOT/files[1]).read_text())
    public={n.name for n in helper.body if isinstance(n,ast.FunctionDef)and not n.name.startswith('_')}
    assert public=={'apply_s23_pose_diagnostic'}
    return {'schema':'S23_OPTICS_DIAGNOSTIC_PURE_CHECK_01',
        'status':'PURE_CAMERA_NUMERIC_AND_SYNTAX_PASS_NATIVE_UNEXECUTED',
        'camera_ray_project_max_error_px':max(errors),'camera_world_position_focal_fixed':True,
        'only_scope500to533':True,'source_poses_have_no_production_callback':True,
        'native_actual_scene_api_check':'PENDING_GITHUB','quality_pass':False,
        'source_syntax_sha256':{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()for f in files}}


if __name__=='__main__':
    result=audit();(QA/'V01_R12_S23_OPTICS_DIAGNOSTIC_STATIC_AUDIT.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
