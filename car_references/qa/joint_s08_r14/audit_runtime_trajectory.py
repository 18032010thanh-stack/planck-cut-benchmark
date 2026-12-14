"""Replay the independent frozen numerical witnesses through the native API.

No optimization, source imagery, Blender, or render is needed. This compares
the pure production evaluator with the independent SciPy/quadrature records.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
sys.path.insert(0,str(REPO))
from car_references.video01 import sunset_joint_camera_r14 as C


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();data=C.load_profile()
    witness=HERE/'TRAJECTORY_RUNTIME_WITNESSES.json';records=json.loads(witness.read_text())
    maxima={'car_position_m':0.,'car_yaw_rad':0.,'spin_rad':0.,'steer_rad':0.,'camera_position_m':0.,'camera_axes':0.}
    for row in records['rows']:
        frame=row['frame'];position,yaw,spin,steer,location,target,roll=C.sunset_road_state(frame)
        xyz,heading,pitch,reference_roll=row['camera_xyz_heading_pitch_roll'][:3],*row['camera_xyz_heading_pitch_roll'][3:]
        forward=(math.cos(pitch)*math.cos(heading),math.cos(pitch)*math.sin(heading),math.sin(pitch))
        right=C.BASE._unit(C.BASE._cross(forward,(0.,0.,1.)));up=C.BASE._cross(right,forward)
        right,up=(tuple(a*math.cos(reference_roll)+b*math.sin(reference_roll)for a,b in zip(right,up)),
                  tuple(b*math.cos(reference_roll)-a*math.sin(reference_roll)for a,b in zip(right,up)))
        axes=C.camera_basis(frame)[1:]
        maxima['car_position_m']=max(maxima['car_position_m'],max(abs(a-b)for a,b in zip(position,row['car_position'])))
        maxima['car_yaw_rad']=max(maxima['car_yaw_rad'],abs(yaw-row['car_yaw']))
        maxima['spin_rad']=max(maxima['spin_rad'],abs(spin-row['wheel_spin']))
        maxima['steer_rad']=max(maxima['steer_rad'],abs(steer-row['steer']))
        maxima['camera_position_m']=max(maxima['camera_position_m'],max(abs(a-b)for a,b in zip(location,xyz)))
        maxima['camera_axes']=max(maxima['camera_axes'],max(abs(a-b)for p,q in zip(axes,(forward,right,up))for a,b in zip(p,q)))
    assert max(maxima.values())<1e-10
    old=C.BASE.sunset_road_state(166);new=C.sunset_road_state(166)
    anchor={'root_position_max_delta_m':max(abs(a-b)for a,b in zip(old[0],new[0])),
            'root_yaw_delta_rad':abs(old[1]-new[1]),'camera_position_max_delta_m':max(abs(a-b)for a,b in zip(old[4],new[4])),
            'wheel_phase_delta_rad':abs(old[2]-new[2]),'front_steer_old_new_rad':[old[3],new[3]],
            'world_root_pose_equal':C.world_root_pose()==C.BASE.world_root_pose(),
            'F166_authoring_function_identical':C.pixel_at_height is C.BASE.pixel_at_height}
    assert max(anchor[k]for k in ('root_position_max_delta_m','root_yaw_delta_rad','camera_position_max_delta_m','wheel_phase_delta_rad'))<1e-12
    assert anchor['world_root_pose_equal'] and anchor['F166_authoring_function_identical']
    report={'schema':'V01_S08_R14_RUNTIME_PROFILE_PREFLIGHT','status':'PURE_RUNTIME_PARITY_PASS_NATIVE_PENDING',
            'module_sha256':hashlib.sha256(Path(C.__file__).read_bytes()).hexdigest(),'profile_sha256':C.DATA_SHA256,
            'witness_sha256':hashlib.sha256(witness.read_bytes()).hexdigest(),'witness_count':len(records['rows']),
            'scope_with_transition_shutter':[records['rows'][0]['frame'],records['rows'][-1]['frame']],
            'runtime_vs_independent_numeric_max_errors':maxima,'F166_preservation':anchor,
            'bank_geometry_and_data_changed':False,'camera_drift_is_world_geometry_following':False,
            'native_render_or_visual_pass':False,'motion_pass':False}
    args.output.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
