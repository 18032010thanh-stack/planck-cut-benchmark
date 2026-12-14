"""Select the pinned wheel's FFmpeg and validate capabilities before image work."""
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import imageio_ffmpeg


def main():
    assert os.environ.get('GITHUB_ACTIONS') == 'true', 'Production runtime belongs on GitHub'
    assert importlib.metadata.version('imageio-ffmpeg') == '0.6.0'
    executable = Path(imageio_ffmpeg.get_ffmpeg_exe()).resolve()
    assert executable.is_file()
    output = lambda args: subprocess.check_output(args, stderr=subprocess.STDOUT, text=True)
    help_text = output([str(executable), '-hide_banner', '-h', 'full'])
    assert '-fps_mode' in help_text, 'Selected FFmpeg lacks required frame timing option'
    encoders = output([str(executable), '-hide_banner', '-encoders'])
    for codec in ('ffv1', 'libx264', 'aac'):
        assert any(codec in line.split() for line in encoders.splitlines()), 'Missing encoder: ' + codec
    probe = shutil.which('ffprobe')
    assert probe, 'ffprobe must be installed before this preflight'
    probe_version = output([probe, '-version']).splitlines()[0]
    bin_dir = Path(os.environ['RUNNER_TEMP']) / 'dream-video-bin'
    bin_dir.mkdir(parents=True, exist_ok=True)
    link = bin_dir / 'ffmpeg'
    if link.is_symlink():
        link.unlink()
    assert not link.exists(), 'Unexpected file at runtime symlink destination'
    link.symlink_to(executable)
    with open(os.environ['GITHUB_PATH'], 'a') as stream:
        stream.write(str(bin_dir) + '\n')
    report = dict(schema='dream.video-runtime/v1', source_commit=os.environ['GITHUB_SHA'],
                  run_id=int(os.environ['GITHUB_RUN_ID']), imageio_ffmpeg='0.6.0',
                  ffmpeg_version=output([str(executable), '-version']).splitlines()[0],
                  ffmpeg_sha256=hashlib.sha256(executable.read_bytes()).hexdigest(),
                  ffprobe_version=probe_version, fps_mode=True,
                  required_encoders=['ffv1', 'libx264', 'aac'])
    Path('video-runtime.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
