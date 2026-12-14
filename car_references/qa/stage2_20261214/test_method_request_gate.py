"""Reject accidental expansion of unaccepted character-method snapshots."""
from copy import deepcopy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from car_references.infra.plan import validate_request

BASE = {'request_id': 'character_method_gate_test', 'stage': 'env_canary',
        'frames': [116, 622], 'character_method_diagnostic_frames': [116, 622],
        'width': 720, 'height': 1280, 'samples': 32, 'max_parallel': 2,
        'save_blend': True, 'chunk_size': 2}


def main():
    assert validate_request(BASE)['character_method_diagnostic_frames'] == [116, 622]
    rejected = 0
    for mutation in ({'stage': 'env_full'}, {'stage': 'env_motion'},
                     {'save_blend': False}, {'audit_mode': True},
                     {'native_shot_overrides': {'116': 6}},
                     {'character_method_diagnostic_frames': [622, 116]},
                     {'character_method_diagnostic_frames': [116, 116]},
                     {'character_method_diagnostic_frames': [True]},
                     {'character_method_diagnostic_frames': [115]},
                     {'frames': [116]}, {'character_method_diagnostic_frames': []}):
        request = deepcopy(BASE); request.update(mutation)
        try:
            validate_request(request)
        except ValueError:
            rejected += 1
        else:
            raise AssertionError('Unaccepted method snapshot escaped its gate: ' + str(mutation))
    print({'canonical_request_valid': True, 'invalid_requests_rejected': rejected,
           'native_execution': False, 'visual_or_motion_pass': False})


if __name__ == '__main__':
    main()
