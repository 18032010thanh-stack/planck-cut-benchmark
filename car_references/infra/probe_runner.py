"""Read-only hosted-runner availability evidence; never runs Blender."""
import ctypes
import json
import os
import platform
from pathlib import Path
import shutil
import sys

if os.environ.get('GITHUB_ACTIONS') != 'true':
    raise RuntimeError('Runner availability probe belongs on GitHub only')

release = dict(line.split('=', 1) for line in Path('/etc/os-release').read_text().splitlines() if '=' in line)
libraries = {}
for name in ('libEGL.so.1', 'libOpenGL.so.0'):
    try:
        ctypes.CDLL(name)
        libraries[name] = True
    except OSError:
        libraries[name] = False
record = {
    'schema': 'CAR_HOSTED_RUNNER_AVAILABILITY_01',
    'source_commit': os.environ.get('GITHUB_SHA'),
    'run_id': os.environ.get('GITHUB_RUN_ID'),
    'runner_os': os.environ.get('RUNNER_OS'),
    'distribution': {k: release.get(k, '').strip('"') for k in ('ID', 'VERSION_ID', 'VERSION_CODENAME')},
    'machine': platform.machine(), 'python': list(sys.version_info[:3]),
    'cpu_count': os.cpu_count(), 'libc': list(platform.libc_ver()),
    'tools': {name: bool(shutil.which(name)) for name in ('ffmpeg', 'docker', 'python3', 'sudo')},
    'render_libraries_present': libraries,
    'packages_installed': False, 'blender_executed': False,
    'production_environment_changed': False,
    'production_compatibility_verified': False,
    'purpose': 'Distinguish delayed ubuntu-24.04 allocation from an alternative hosted Linux pool; no quality or ABI claim',
}
path = Path('runner-availability.json')
path.write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record, indent=2))
