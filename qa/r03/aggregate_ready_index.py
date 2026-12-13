"""Aggregate already-verified ready-run receipts; no downloads or visual verdicts."""
import json
from pathlib import Path

ROOT = Path('/workspace/scratch/231011631f2a/r03_ready01')
RUN = 49093945263
COMMIT = 'c7f1f11f05d5cdc1946878e73012817adbfdcb1c'
SOURCE = 'c73b6673df3ee8ab9752801a152e6b84a181d34b0f38283b7e5748c1d2659b93'

reports, frames = [], {}
for path in sorted(ROOT.glob('dreamhouse-frames-*/DOWNLOAD_VERIFICATION.json')):
    report = json.loads(path.read_text())
    assert int(report['run_id']) == RUN
    assert report['commit'] == COMMIT and report['source_id'] == SOURCE
    assert report['zip_crc_verified'] and not report['missing_frames']
    reports.append(report)
    for entry in report['verified_frames']:
        row = dict(entry, artifact_id=report['artifact_id'], job_id=report['job_id'])
        old = frames.get(row['frame'])
        assert old is None or old['sha256'] == row['sha256'], row['frame']
        frames[row['frame']] = row
ordered = [frames[f] for f in sorted(frames)]
(ROOT/'VERIFIED_FRAME_INDEX.json').write_text(json.dumps(ordered, indent=2)+'\n')
(ROOT/'ARTIFACT_VERIFICATION_SUMMARY.json').write_text(json.dumps({
    'run_id': RUN, 'commit': COMMIT, 'source_id': SOURCE,
    'artifacts': reports, 'verified_frame_count': len(ordered),
    'visual_status': 'QA_IN_PROGRESS_NO_GLOBAL_PASS',
}, indent=2)+'\n')
ledger_path = Path(__file__).with_name('full599_character_qa_ledger.json')
if ledger_path.exists():
    ledger = json.loads(ledger_path.read_text())
    reused = json.loads((ROOT/'APPROVED_REUSE_FRAME_INDEX.json').read_text())
    verified = set(frames) | {r['frame'] for r in reused}
    ledger['verified_new_ready_frames'] = len(frames)
    ledger['verified_approved_reuse_frames'] = len(reused)
    for row in ledger['rows']:
        a, b = row['range']
        row['verified_frames'] = sorted(verified.intersection(range(a,b+1)))
        row['provenance_coverage_complete'] = len(row['verified_frames']) == b-a+1
    ledger_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2)+'\n')
print(json.dumps({'new_native_frames': len(frames), 'frames': sorted(frames),
                  'artifacts': [r['artifact_id'] for r in reports]}))
