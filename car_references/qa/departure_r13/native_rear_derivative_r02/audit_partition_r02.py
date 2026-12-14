"""Pure proof of R02 ownership/maps; does not import or invoke Blender."""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
from car_references.video01 import widebody_rear_derivative_r13 as NEW
from car_references.video01 import rear_damper_partition_r02 as PART


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


def main():
    asset = Path(sys.argv[1])
    old_path = HERE / 'widebody_rear_derivative_r01_frozen.py'
    if sha(old_path) != 'ea77f287171ad559a8a9a251196506182ec95f2390bc1dff8d21bd8fa6afef69':
        raise RuntimeError('Frozen failed-Q helper changed')
    spec = importlib.util.spec_from_file_location('widebody_r01_frozen', old_path)
    OLD = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(OLD)
    _, _, positions, faces, _ = NEW._source(asset)
    roles, face_ids = PART.partition_source_faces(positions, faces)
    old_maps, new_maps = OLD.damper_maps(asset), NEW.damper_maps(asset)
    maps_equal = canonical(old_maps) == canonical(new_maps)
    flares_equal = canonical(OLD.derive_flare_geometry(asset)) == canonical(NEW.derive_flare_geometry(asset))
    pivots_equal = OLD.pivot_contract_sha256() == NEW.pivot_contract_sha256()
    matrix_checks = {}
    for role in ('rear_left', 'rear_right'):
        record = new_maps[role]
        linear, shift = np.array(record['linear_root_map']), np.array(record['translation_root_map'])
        transform = np.eye(4); transform[:3, :3] = linear; transform[:3, 3] = shift
        p = positions[sorted(roles[role])]
        direct = p @ linear.T + shift
        object_map = (np.c_[p, np.ones(len(p))] @ transform.T)[:, :3]
        a, b = np.array(record['lower_mount_source_m']), np.array(record['upper_mount_source_m'])
        matrix_checks[role] = {
            'vertex_count': len(p), 'position_equivalence_max_m': float(np.abs(direct - object_map).max()),
            'upper_mount_error_m': float(np.linalg.norm(linear @ b + shift - b)),
            'lower_mount_error_m': float(np.linalg.norm(linear @ a + shift - np.array(record['lower_mount_derivative_m']))),
            'linear_determinant': float(np.linalg.det(linear)),
            'normal_equivalence': '(A M)^(-T) = A^(-T) M^(-T); original local normals with exact object affine map equal the intended old inverse-transpose normal map',
        }
    negative = {}
    crossing = faces.copy(); crossing[0] = [min(roles['front_pair']), min(roles['rear_left']), min(roles['rear_right'])]
    try:
        PART.partition_source_faces(positions, crossing)
    except RuntimeError:
        negative['cross_partition_face_rejected'] = True
    else:
        negative['cross_partition_face_rejected'] = False
    moved = positions.copy(); moved[min(roles['rear_left']), 1] = -.2
    try:
        PART.partition_source_faces(moved, faces)
    except RuntimeError:
        negative['partition_membership_change_rejected'] = True
    else:
        negative['partition_membership_change_rejected'] = False
    new_module = ROOT / 'car_references/video01/rear_damper_partition_r02.py'
    wide_module = ROOT / 'car_references/video01/widebody_rear_derivative_r13.py'
    trees = {p.name: ast.parse(p.read_text()) for p in (new_module, wide_module)}
    setters = [node.attr for tree in trees.values() for node in ast.walk(tree)
               if isinstance(node, ast.Attribute) and node.attr == 'normals_split_custom_set']
    manifest_path = HERE.parent / 'R15_CONTOUR_SCENE_FROZEN_FILES.json'
    r15 = json.loads(manifest_path.read_text())
    protected = [row['path'] for row in r15['files'] if sha(ROOT / row['path']) != row['sha256']]
    failure_log = ROOT.parent / 'evidence/r13q/car-receipts-49252512247-1-v01-004-000515-000515/blender_tail.log'
    report = {
        'schema': 'R13_REAR_DAMPER_R02_PURE_CANDIDATE_PROOF_01',
        'status': 'PURE_PROOF_PASS_NATIVE_PENDING', 'asset_sha256': sha(asset),
        'failed_Q_revision': '6cba64626b5c70ddf5d436c60f854aea0b23bf20',
        'failed_Q_run': 49252512247, 'failed_Q_job': 151525868911, 'failed_Q_frame': 515,
        'failed_Q_log_sha256': sha(failure_log),
        'failure_message': 'Rear derivative changed front damper normals beyond native encoding tolerance',
        'actual_R01_max_error_available': False,
        'old_helper_sha256': sha(old_path), 'new_helper_sha256': sha(wide_module),
        'new_partition_module_sha256': sha(new_module), 'audit_script_sha256': sha(__file__),
        'Blender_source_evidence': [
            {'url': 'https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/mesh_normals.cc',
             'git_blob_sha': '46d461c30e6bc4d69a8b517a13becf90474b6b89',
             'finding': 'mesh_set_custom_normals clears CD_CUSTOMLOOPNORMAL across all corners, then encodes smooth-fan normals as short2; it is not a subset write.'},
            {'url': 'https://github.com/blender/blender/blob/v4.3.2/source/blender/modifiers/intern/MOD_mask.cc',
             'git_blob_sha': '5fcfbc2ad7e825c88daa5a21fbc83b5eb1a1537b',
             'finding': 'With smooth interpolation disabled, source vertex/edge/face/corner CustomData is copied to complete selected faces. R02 checks actual evaluated data instead of assuming parity.'}],
        'source_partition': {'vertices': {r: len(roles[r]) for r in PART.ROLES},
                             'faces': {r: len(face_ids[r]) for r in PART.ROLES},
                             'total_source_vertices': len(positions), 'total_source_faces': len(faces),
                             'all_faces_have_exactly_one_complete_owner': True},
        'same_rear_mount_maps': maps_equal, 'same_flare_geometry': flares_equal,
        'same_all_wheel_pivots': pivots_equal, 'pivot_contract_sha256': NEW.pivot_contract_sha256(),
        'affine_geometry_checks': matrix_checks, 'normal_vector_tolerance': PART.NORMAL_TOLERANCE,
        'normal_tolerance_increased': False, 'source_normal_setter_calls_in_R02': len(setters),
        'R15_frozen_manifest_files_checked': len(r15['files']), 'R15_frozen_file_mismatches': protected,
        'negative_pure_checks': negative,
        'native_guards': ['Original mesh positions/topology/normals/UVs/material/sharp/smooth hashes unchanged',
            'Exactly three Mask owners; every source face/corner is evaluated once',
            'Original corner/vertex integer IDs survive actual evaluated Mesh',
            'Each source face winding, material index and smooth flag retained; evaluated UVs equal their source corner exactly',
            'All evaluated local vertices <=1e-5m and corner normals <=1e-4 from their same source IDs',
            'Front actual object transform unchanged; rear actual affine matrix and parent verified',
            'Worst normal-loop IDs, before/after vectors and maximum error printed before failure',
            'Same read-only evaluated verifier must run again after saved-scene reopen'],
        'native_Blender_run_locally': False, 'native_candidate_pass': False, 'visual_pass': False,
        'no_solver_or_trajectory_changed': True,
    }
    if not all((maps_equal, flares_equal, pivots_equal, all(negative.values()), not setters, not protected)):
        raise RuntimeError('Pure R02 preservation proof failed')
    if any(x['position_equivalence_max_m'] > 1e-12 or x['upper_mount_error_m'] > 1e-12
           or x['lower_mount_error_m'] > 1e-12 or x['linear_determinant'] <= 0
           for x in matrix_checks.values()):
        raise RuntimeError('Rear affine map differs from the frozen geometric candidate')
    (HERE / 'REAR_DAMPER_PARTITION_R02_PROOF.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('status', 'source_partition', 'same_rear_mount_maps',
          'same_flare_geometry', 'same_all_wheel_pivots', 'affine_geometry_checks', 'negative_pure_checks',
          'R15_frozen_file_mismatches')}, indent=2))


if __name__ == '__main__':
    main()
