"""Optional read-only Kaggle authentication probe; never print credential data."""
import datetime
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys


def probe():
    token = bool(os.environ.get('KAGGLE_API_TOKEN', '').strip())
    legacy = bool(os.environ.get('KAGGLE_USERNAME', '').strip() and
                  os.environ.get('KAGGLE_KEY', '').strip())
    result = {'schema': 'CAR_OPTIONAL_KAGGLE_AUTH_PROBE_V1',
              'git_sha': os.environ.get('GITHUB_SHA'),
              'run_id': os.environ.get('GITHUB_RUN_ID'),
              'credential_presence': {'api_token': token, 'legacy_pair': legacy},
              'operation': 'READ_ONLY_OWN_KERNEL_LIST_NOT_PUBLISHED',
              'source_media_uploaded': False, 'notebook_created': False,
              'gpu_session_started': False, 'gpu_access_verified': False,
              'production_pipeline_blocked': False,
              'checked_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    if not (token or legacy):
        return {**result, 'status': 'OPTIONAL_SETUP_NEEDED_NO_CREDENTIALS'}
    # Install the official version checked on PyPI. Installation/auth output is
    # captured and never copied into the public workflow log or artifact.
    try:
        install = subprocess.run([sys.executable, '-m', 'pip', 'install',
                                  '--disable-pip-version-check', 'kaggle==2.2.5'],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=150)
        if install.returncode:
            return {**result, 'status': 'OPTIONAL_CLI_INSTALL_FAILED', 'exit_code': install.returncode}
        # A new user-site directory may not be on this already-running Python's
        # sys.path after pip installs it. Resolve metadata in a fresh interpreter.
        version = subprocess.run([sys.executable, '-c',
            'import importlib.metadata; print(importlib.metadata.version("kaggle"))'],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=15)
        if version.returncode:
            return {**result, 'status': 'OPTIONAL_CLI_METADATA_UNAVAILABLE'}
        result['kaggle_version'] = version.stdout.strip()
        response = subprocess.run(['kaggle', 'kernels', 'list', '--mine', '--page-size', '1', '--csv'],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=45)
        return {**result, 'status': ('AUTHENTICATED_READ_ONLY_GPU_NOT_TESTED' if response.returncode == 0
                                    else 'AUTHENTICATION_OR_API_FAILED'),
                'exit_code': response.returncode}
    except subprocess.TimeoutExpired:
        return {**result, 'status': 'OPTIONAL_PROBE_TIMEOUT'}
    except Exception as error:
        return {**result, 'status': 'OPTIONAL_PROBE_EXCEPTION',
                'exception_type': type(error).__name__}


if __name__ == '__main__':
    result = probe()
    target = Path('kaggle_probe/KAGGLE_AUTH_PROBE.json')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result))
