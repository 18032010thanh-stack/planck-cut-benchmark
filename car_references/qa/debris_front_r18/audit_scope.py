"""Pure counterfactual checks for the explicitly bounded R18 review route."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

from car_references.infra.front_flight_diagnostic_r18 import (
    FRAMES, REQUEST_KEY, evaluate_pose, validate_frame, validate_request_scope,
)

HERE = Path(__file__).resolve().parent


def main():
    request = json.loads((HERE/'INACTIVE_REQUEST.json').read_text())
    validate_request_scope(request)
    checks = []

    def reject(label, call):
        try:
            call()
        except (ValueError, TypeError, RuntimeError):
            checks.append({'case': label, 'rejected': True})
            return
        raise AssertionError('Unprotected diagnostic escape: '+label)

    for frame in (586, 599, 606, 622, 587., True, '587', None):
        reject('frame '+repr(frame), lambda frame=frame: validate_frame(frame))
    for stage in ('env_motion', 'env_full', 'actor_canary', 'actor_motion', 'final'):
        r = dict(request, stage=stage)
        reject('stage '+stage, lambda r=r: validate_request_scope(r))
    for value in ([], list(FRAMES[:-1]), list(FRAMES)+[599], list(reversed(FRAMES))):
        r = dict(request, **{REQUEST_KEY: value})
        reject('nonexact coverage '+str(value[:2]), lambda r=r: validate_request_scope(r))
    for key, value in (
            ('save_blend', False), ('audit_mode', True), ('native_shot_overrides', {'587':'V01_S24'}),
            ('component_probe_frames', [592]), ('s24_front_shell_diagnostic_frames', [592]),
            ('s24_metric_camera_diagnostic_frames', [598]),
            ('character_method_diagnostic_frames', [593])):
        r = dict(request, **{key: value})
        reject('substitution '+key, lambda r=r: validate_request_scope(r))
    r = dict(request, frames=list(FRAMES[:-1]))
    reject('requested coverage missing endpoint', lambda: validate_request_scope(r))
    # The next parent batch can include disjoint door, metric, and actor frames.
    mixed = copy.deepcopy(request)
    mixed['frames'] = sorted(set(mixed['frames']+[571,573,576,606,614,622]))
    mixed['s24_metric_camera_diagnostic_frames'] = [606,614,622]
    mixed['character_method_diagnostic_frames'] = [622]
    mixed['s24_door_fragments_diagnostic_frames'] = [571,573,576]
    validate_request_scope(mixed)
    poses = []
    for frame in FRAMES:
        pose = evaluate_pose(frame)
        assert pose['diagnostic_only'] is True and pose['physical_motion_pass'] is False
        assert pose['contact_active'] is False and pose['quality_pass'] is False
        assert pose['mesh_changed'] is False and pose['camera_changed'] is False
        poses.append({'frame': frame, 'location_local_m': pose['location_local_m'],
                      'rotation_matrix': pose['rotation_matrix'],
                      'contact_active': pose['contact_active']})
    output = {'schema': 'R18_FRONT_FLIGHT_PURE_SCOPE_COUNTERFACTUAL_AUDIT',
              'status': 'PASS_DIAGNOSTIC_SCOPE_ONLY', 'valid_frames': list(FRAMES),
              'counterfactual_rejections': checks, 'disjoint_mixed_batch_allowed': True,
              'selected_poses': poses, 'Blender_executed_locally': False,
              'native_visual_pass': False, 'native_motion_pass': False,
              'physical_motion_pass': False, 'ordinary_and_final_assembly_allowed': False,
              'full_video_qa_rounds': 0,
              'inactive_request_sha256': hashlib.sha256((HERE/'INACTIVE_REQUEST.json').read_bytes()).hexdigest()}
    (HERE/'PURE_SCOPE_AUDIT.json').write_text(json.dumps(output, indent=2)+'\n')
    print(json.dumps({'status': output['status'], 'valid_frame_count': len(poses),
                      'rejected_counterfactuals': len(checks)}))


if __name__ == '__main__':
    main()
