#!/usr/bin/env python3
"""Reproduce the pinned small-angle quaternion failure without Blender.

This is a numerical reconstruction of the published C interpolation branch,
not a claim that SciPy and Blender matrix-to-quaternion rounding are identical.
The actual failed native F64 is retained separately; recovery remains native.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys

import numpy as np
from scipy.spatial.transform import Rotation, Slerp


def matrix_from_quaternion(q):
    # Blender quat_to_mat3_no_error uses double intermediate products and
    # float32 output. This is the same rotation algebra, in row-major form.
    x, y, z, w = map(float, q)
    return np.array([
        [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
        [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
        [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)],
    ], dtype=np.float32)


def errors(matrix):
    return {'orthogonality': float(np.max(abs(matrix.T@matrix-np.eye(3)))),
            'determinant_error': float(abs(np.linalg.det(matrix)-1.))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root))
    from car_references.video01.physical_phone_pose_data import PHONE_POSE_KEYS
    records = []
    for shot, keys in PHONE_POSE_KEYS.items():
        rotations = Rotation.from_matrix(np.asarray([key[2] for key in keys]))
        ideal = Slerp([key[0] for key in keys], rotations)
        for key in keys:
            assert max(errors(np.asarray(key[2], dtype=np.float64)).values()) < 1e-12
        for frame in range(keys[0][0], keys[-1][0]+1):
            a, b = next((a,b) for a,b in zip(keys, keys[1:]) if a[0] <= frame <= b[0])
            qa = Rotation.from_matrix(a[2]).as_quat().astype(np.float32)
            qb = Rotation.from_matrix(b[2]).as_quat().astype(np.float32)
            cosine = np.float32(qa@qb)
            if cosine < 0:
                qa = -qa
                cosine = -cosine
            t = np.float32((frame-a[0])/(b[0]-a[0]))
            fallback = abs(cosine) >= np.float32(1.-1e-4)
            if fallback:
                weights = np.array([1.-t,t], dtype=np.float32)
            else:
                omega = np.arccos(cosine).astype(np.float32)
                weights = np.sin(np.array([1.-t,t], dtype=np.float32)*omega)/np.sin(omega)
            raw = weights[0]*qa+weights[1]*qb
            normalized = raw/np.linalg.norm(raw)
            before = matrix_from_quaternion(raw)
            after = matrix_from_quaternion(normalized)
            before_errors, after_errors = errors(before), errors(after)
            assert max(after_errors.values()) <= 1e-6
            assert abs(float(np.dot(raw,raw))-1) <= 1e-4
            records.append({'shot':shot,'frame':frame,'key_interval':[a[0],b[0]],
                'endpoint_quaternion_dot':float(cosine),'small_angle_lerp_fallback':bool(fallback),
                'raw_norm_squared':float(np.dot(raw,raw)),
                'normalized_norm_squared':float(np.dot(normalized,normalized)),
                'before_matrix_errors':before_errors,'after_matrix_errors':after_errors,
                'before_exceeds_unchanged_native_guard':max(before_errors.values())>1e-6,
                'after_satisfies_unchanged_native_guard':True,
                'max_matrix_component_change':float(np.max(abs(after-before))),
                'angular_difference_from_ideal_slerp_degrees':math.degrees(
                    (ideal(frame).inv()*Rotation.from_quat(normalized)).magnitude())})
    report = {'schema':'V01_R12_PHONE_UNIT_ROTATION_ROOT_CAUSE_01',
        'actual_failure':{'source_commit':'32db8c57e7504fdb5ba210d3fb77ad794262f3d9',
            'run_id':49174104829,'job_id':151276307884,'frame':64,
            'error':'Physical-phone rotation contains scale, shear or reflection',
            'native_actual_matrix_error_not_recorded_by_old_guard':True},
        'primary_sources':[
            'https://github.com/blender/blender/blob/v4.3.2/source/blender/blenlib/intern/math_rotation.c',
            'https://github.com/blender/blender/blob/v4.3.2/source/blender/python/mathutils/mathutils_Quaternion.cc'],
        'upstream_mechanism':'Quaternion.slerp calls interp_qt_qtqt; interp_dot_slerp falls back to linear weights when |dot|>=1-1e-4. No normalization follows. Quaternion.to_matrix passes the raw quaternion to quat_to_mat3.',
        'scope':'Normalize only the S03/S05 phone wrapper output before its strict proper-rotation matrix validation; no shared prop interpolator or pose keys changed.',
        'matrix_tolerance_preserved':1e-6,'raw_quaternion_sanity_bound':1e-4,
        'local_Blender_executed':False,'local_render_performed':False,
        'numeric_method_limit':'SciPy key conversion plus float32 reconstruction of pinned C interpolation is not native Mathutils execution. Exact Blender recovery is still required.',
        'pose_keys_sha256':hashlib.sha256((root/'car_references/video01/physical_phone_pose_data.py').read_bytes()).hexdigest(),
        'main_fixed_module_sha256':hashlib.sha256((root/'car_references/video01/physical_phone.py').read_bytes()).hexdigest(),
        'records':records,'numeric_failure_frames':[r['frame'] for r in records if r['before_exceeds_unchanged_native_guard']],
        'all_normalized_samples_satisfy_original_guard':True,
        'visual_pass':False,'motion_pass':False,'native_recovery_pending':True}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'frames':len(records),'numeric_failure_frames':report['numeric_failure_frames'],
        'max_post_orthogonality':max(r['after_matrix_errors']['orthogonality'] for r in records),
        'max_post_determinant_error':max(r['after_matrix_errors']['determinant_error'] for r in records),
        'native_recovery_pending':True}))


if __name__ == '__main__':
    main()
