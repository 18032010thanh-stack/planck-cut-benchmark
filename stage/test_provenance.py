"""Safety regressions for stale render selection and overlapping reel assembly."""

import base64
import copy
import hashlib
import tempfile
import unittest
from pathlib import Path

try:
    from . import provenance as p
except ImportError:
    import provenance as p


PNG = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jVwsAAAAASUVORK5CYII='
)
SOURCE = '1' * 40
SECOND_SOURCE = '2' * 40
ENVIRONMENT = '3' * 40


def receipt(frame=263, pass_id='beauty', **changes):
    result = dict(
        schema=p.SCHEMA, scene='S12', frame=frame, source_commit=SOURCE,
        scene_source='artifact', archive_commit=None, environment_commit=ENVIRONMENT,
        artifact_id=16681139749, scene_sha256='a' * 64, pose_sha256='b' * 64,
        camera_sha256='c' * 64, state_sha256='d' * 64, render_sha256='e' * 64,
        library_version='motion/0.2-candidate', action_version='sweep/0.2-candidate',
        dependencies={'stage/warehouse.py': 'f' * 64}, run_id=100, run_attempt=1,
        path=f'{frame:04d}.png', png_sha256=hashlib.sha256(PNG).hexdigest(),
        visual_gate='NOT_REVIEWED',
    )
    result['pass'] = pass_id
    result.update(changes)
    result['dependency_sha256'] = p.dependency_sha256(result)
    return result


def expected(record, allowed=None, **pins):
    return dict(scene=record['scene'], frame=record['frame'],
                **{'pass': record['pass']}, dependency_sha256=record['dependency_sha256'],
                source_allowlist=allowed or [SOURCE], **pins)


def reel(start, end, **changes):
    result = dict(start=start, end=end, frames=list(range(start, end + 1)),
                  path=f'{start}-{end}.mp4', video_sha256='9' * 64)
    result.update(changes)
    return result


class FrameProvenanceTests(unittest.TestCase):
    def test_old_pose_fails_even_when_receipt_and_png_are_self_consistent(self):
        new = receipt(pose_sha256='0' * 64)
        old = receipt()
        with self.assertRaisesRegex(p.ProvenanceError, 'stale dependency'):
            p.select_records([old], [expected(new)])

    def test_corrupt_declared_closure_fails(self):
        record = receipt()
        want = expected(record)
        record['camera_sha256'] = '7' * 64
        with self.assertRaisesRegex(p.ProvenanceError, 'corrupt dependency'):
            p.validate_record(record, want)

    def test_unrelated_commit_can_reuse_only_when_explicitly_allowed(self):
        original = receipt()
        reused = receipt(source_commit=SECOND_SOURCE)
        self.assertEqual(original['dependency_sha256'], reused['dependency_sha256'])
        with self.assertRaisesRegex(p.ProvenanceError, 'not allowlisted'):
            p.validate_record(reused, expected(original))
        result = p.validate_record(reused, expected(original, [SOURCE, SECOND_SOURCE]))
        self.assertEqual(result['source_commit'], SECOND_SOURCE)

    def test_equivalent_attempts_deduplicate_independent_of_input_order(self):
        early = receipt(run_id=100, run_attempt=1)
        later = receipt(run_id=100, run_attempt=2, path='retry/0263.png')
        want = [expected(early)]
        forward = p.select_records([early, later], want)
        reverse = p.select_records([later, early], want)
        self.assertEqual(forward, reverse)
        self.assertEqual(next(iter(forward.values()))['run_attempt'], 1)

    def test_same_key_different_png_bytes_is_a_hard_conflict(self):
        first = receipt()
        other = receipt(png_sha256='6' * 64, run_attempt=2)
        with self.assertRaisesRegex(p.ProvenanceError, 'Conflicting receipts'):
            p.select_records([first, other], [expected(first)])

    def test_existing_cache_bytes_must_match_before_any_deduplication(self):
        record = receipt()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / record['path']
            path.write_bytes(PNG)
            p.select_records([record], [expected(record)], directory)
            path.write_bytes(PNG + b'stale-cache')
            with self.assertRaisesRegex(p.ProvenanceError, 'byte hash mismatch'):
                p.select_records([record], [expected(record)], directory)

    def test_missing_character_layer_is_not_satisfied_by_background(self):
        background = receipt(pass_id='background')
        character = receipt(pass_id='character')
        with self.assertRaisesRegex(p.ProvenanceError, 'Missing required frame/pass'):
            p.select_records([background], [expected(background), expected(character)])

    def test_same_frame_scene_and_pass_are_separate_identities(self):
        a = receipt(frame=141, scene='S07')
        b = receipt(frame=141, scene='S08', pass_id='character')
        selected = p.select_records([b, a], [expected(a), expected(b)])
        self.assertEqual(len(selected), 2)

    def test_unexpected_layer_and_duplicate_expected_entry_fail(self):
        a = receipt()
        with self.assertRaisesRegex(p.ProvenanceError, 'Unexpected frame/pass'):
            p.select_records([receipt(pass_id='character')], [expected(a)])
        with self.assertRaisesRegex(p.ProvenanceError, 'Duplicate expected'):
            p.select_records([a], [expected(a), expected(a)])

    def test_source_mode_cannot_claim_unloaded_archive(self):
        record = receipt(archive_commit='4' * 40)
        with self.assertRaisesRegex(p.ProvenanceError, 'must not claim an archive'):
            p.validate_record(record, expected(record))
        archive = receipt(scene_source='archive', archive_commit='4' * 40, artifact_id=None)
        p.validate_record(archive, expected(archive))
        archive['archive_commit'] = None
        with self.assertRaises(p.ProvenanceError):
            p.validate_record(archive, expected(archive))

    def test_raw_receipt_cannot_self_approve(self):
        approved = receipt(visual_gate='APPROVED')
        with self.assertRaisesRegex(p.ProvenanceError, 'cannot promote'):
            p.validate_record(approved, expected(approved))

    def test_mapping_key_and_explicit_pins_are_enforced(self):
        record = receipt()
        with self.assertRaisesRegex(p.ProvenanceError, 'mapping key disagrees'):
            p.select_records([record], {('S12', 264, 'beauty'): expected(record)})
        with self.assertRaisesRegex(p.ProvenanceError, 'pin mismatch for artifact_id'):
            p.validate_record(record, expected(record, artifact_id=1))

    def test_unsafe_paths_and_symlink_cache_are_rejected(self):
        for path in ('../0263.png', '/tmp/0263.png', 'sub\\0263.png'):
            record = receipt(path=path)
            with self.assertRaises(p.ProvenanceError):
                p.validate_record(record, expected(record))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'real.png').write_bytes(PNG)
            (root / '0263.png').symlink_to(root / 'real.png')
            record = receipt()
            with self.assertRaisesRegex(p.ProvenanceError, 'Symlink'):
                p.validate_record(record, expected(record), root)

    def test_legacy_short_rows_and_nonfinite_data_are_rejected(self):
        with self.assertRaises(p.ProvenanceError):
            p.frame_key(['S12', 263, 'a' * 64])
        with self.assertRaises(p.ProvenanceError):
            p.canonical_sha256({'camera': float('nan')})


class ReelProvenanceTests(unittest.TestCase):
    def test_shuffled_valid_reels_assemble_in_exact_order(self):
        checked = p.validate_reels([reel(3, 4), reel(1, 2)], [1, 2, 3, 4])
        self.assertEqual([r['start'] for r in checked], [1, 3])

    def test_overlap_is_not_silently_overwritten(self):
        with self.assertRaisesRegex(p.ProvenanceError, 'overlapping'):
            p.validate_reels([reel(1, 3), reel(3, 4)], [1, 2, 3, 4])

    def test_gap_and_wrong_frame_order_are_rejected(self):
        with self.assertRaisesRegex(p.ProvenanceError, 'Missing reel frames'):
            p.validate_reels([reel(1, 2), reel(4, 4)], [1, 2, 3, 4])
        with self.assertRaisesRegex(p.ProvenanceError, 'unordered frame indices'):
            p.validate_reels([reel(1, 3, frames=[1, 3, 2])], [1, 2, 3])

    def test_cached_reel_hash_is_checked(self):
        with tempfile.TemporaryDirectory() as directory:
            record = reel(1, 2, video_sha256=hashlib.sha256(b'video-bytes').hexdigest())
            (Path(directory) / record['path']).write_bytes(b'video-bytes')
            p.validate_reels([record], [1, 2], directory)
            (Path(directory) / record['path']).write_bytes(b'changed-video')
            with self.assertRaisesRegex(p.ProvenanceError, 'byte hash mismatch'):
                p.validate_reels([record], [1, 2], directory)


if __name__ == '__main__':
    unittest.main()
