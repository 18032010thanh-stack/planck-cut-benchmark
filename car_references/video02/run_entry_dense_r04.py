"""Run the explicitly requested S04 native exposure chunk on GitHub Actions.

Successful images survive a neighbouring timeout. Every attempt receives a
record; workflow success alone never admits image, contact, or motion quality.
"""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    root = Path.cwd().resolve()
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('This dispatcher records actual GitHub execution only')
    video = root / 'car_references/video02'
    request_name = 'passenger_entry_request_r04.json'
    request_relative = 'car_references/video02/' + request_name
    dispatch = json.loads((video / 'entry_dense_dispatch_r04.json').read_text())
    frames = [int(item) for item in os.environ['V02_FRAME_LIST'].split(',')]
    if frames not in dispatch['chunks'] or len(set(frames)) != len(frames):
        raise ValueError('Chunk differs from its explicit dispatch')
    if sha(video / request_name) != dispatch['request_sha256']:
        raise ValueError('Native request changed after dispatch preparation')
    if any(not 83 <= frame <= 101 for frame in frames):
        raise ValueError('This native entry dispatcher only covers S04')
    (video / 'fonts').mkdir(exist_ok=True)
    for name in ['LuckiestGuy-Regular.ttf', 'LuckiestGuy-LICENSE.txt',
                 'Montserrat_700Bold.ttf', 'Montserrat-OFL.txt']:
        shutil.copy2(root / 'shared/fonts' / name, video / 'fonts' / name)
    prepare = [sys.executable, str(video / 'prepare_assets.py'),
               '--project-root', str(root), '--request', request_relative]
    for frame in frames:
        prepare += ['--frame', str(frame)]
    subprocess.run(prepare, check=True, timeout=600)
    output = root / 'v02_entry_dense_r04_output'
    output.mkdir(exist_ok=True)
    started = time.monotonic()
    rows = []
    for frame in frames:
        target = output / f'F{frame:06d}'
        target.mkdir(exist_ok=False)
        row = {'frame': frame, 'process_exit_code': None}
        frame_start = time.monotonic()
        command = ['blender', '-b', '--factory-startup', '-t', '4',
                   '--python-exit-code', '1', '--python', str(video / 'render_canary.py'), '--',
                   '--project-root', str(root), '--request', request_relative,
                   '--frame', str(frame), '--out', str(target),
                   '--executor-label', 'github_actions_cpu']
        with (target / 'native.log').open('w') as log:
            try:
                result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, timeout=650)
                row['process_exit_code'] = result.returncode
            except subprocess.TimeoutExpired:
                row.update(process_exit_code=124, status='FRAME_TIMEOUT_PARTIAL_OUTPUTS_PRESERVED')
        record = target / 'frame_record.json'
        row['native_record_sha256'] = sha(record) if record.exists() else None
        if record.exists():
            detail = json.loads(record.read_text())
            row['native_status'] = detail.get('status')
            row['native_png_sha256'] = detail.get('png', {}).get('sha256')
            if row['process_exit_code'] == 0 and detail.get('technical_render_complete') is not True:
                row.update(process_exit_code=1, status='PROCESS_SUCCESS_WITHOUT_NATIVE_COMPLETION')
        elif row['process_exit_code'] == 0:
            row.update(process_exit_code=1, status='PROCESS_SUCCESS_WITHOUT_NATIVE_RECORD')
        row['elapsed_seconds'] = round(time.monotonic() - frame_start, 6)
        rows.append(row)
        receipt = {'schema': 'V02_GITHUB_NATIVE_ENTRY_CHUNK_RECEIPT_R04', 'frames': frames,
                   'results': rows, 'git_sha': os.environ['GITHUB_SHA'],
                   'run_id': os.environ['GITHUB_RUN_ID'], 'run_attempt': os.environ['GITHUB_RUN_ATTEMPT'],
                   'job_id': os.environ['V02_CHUNK_ID'], 'request_sha256': dispatch['request_sha256'],
                   'elapsed_seconds': round(time.monotonic() - started, 6),
                   'visual_or_motion_pass': False, 'final_video_pass': False}
        (output / 'chunk_record.json').write_text(json.dumps(receipt, indent=2) + '\n')
    return 1 if any(row['process_exit_code'] for row in rows) else 0


if __name__ == '__main__':
    raise SystemExit(main())
