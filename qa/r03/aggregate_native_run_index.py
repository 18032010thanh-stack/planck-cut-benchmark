"""Atomically index verified current-run PNGs without assigning visual PASS."""
import argparse
import json
from pathlib import Path


def write_atomic(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args(); root = args.root.resolve()
    plan = json.loads((root / 'plan/render_plan.json').read_text())
    expected = {frame for job in plan['jobs'] for frame in job['frames']}
    frames, reports = {}, []
    for path in sorted(root.glob('dreamhouse-frames-*/DOWNLOAD_VERIFICATION.json')):
        record = json.loads(path.read_text())
        assert str(record['run_id']) == str(plan['run_id'])
        assert record['commit'] == plan['git_sha']
        assert record['source_id'] == plan['variant_source_ids']['V2']
        assert record['zip_crc_verified'] and not record['missing_frames']
        assert record['receipt_status'] == 'TECHNICAL_PASS_VISUAL_NOT_REVIEWED'
        reports.append(record)
        for row in record['verified_frames']:
            assert row['frame'] in expected
            previous = frames.get(row['frame'])
            assert previous is None or previous['sha256'] == row['sha256']
            frames[row['frame']] = {**row, 'artifact_id': record['artifact_id'], 'job_id': record['job_id']}
    ordered = [frames[frame] for frame in sorted(frames)]
    write_atomic(root / 'VERIFIED_FRAME_INDEX.json', ordered)
    write_atomic(root / 'ARTIFACT_VERIFICATION_SUMMARY.json', {
        'run_id': plan['run_id'], 'commit': plan['git_sha'],
        'source_id': plan['variant_source_ids']['V2'], 'artifacts': reports,
        'verified_frame_count': len(frames), 'expected_new_frame_count': len(expected),
        'missing_new_frames': sorted(expected - set(frames)),
        'visual_status': 'NOT_ASSIGNED_BY_DOWNLOAD_VERIFIER',
    })
    print(json.dumps({'verified_new_frames': len(frames), 'expected_new_frames': len(expected),
                      'frames': sorted(frames), 'artifacts': [row['artifact_id'] for row in reports]}))


if __name__ == '__main__':
    main()
