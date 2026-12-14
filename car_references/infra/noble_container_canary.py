#!/usr/bin/env python3
"""Additional fail-closed evidence for the isolated hosted22/Noble F500 canary.

This helper neither substitutes a renderer nor edits the immutable plan, native
frame records, or their verification. Runtime execution is GitHub-only.
"""
from __future__ import annotations

import argparse
import ctypes
import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import sysconfig

ROOT = Path(__file__).resolve().parents[2]
IMAGE = 'ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391'
AMD64_MANIFEST = 'sha256:b7521181b30c566b297c6b60a0a59124213353c05552c67c76285ffef2866486'
JOB = 'v01-000-000500-000500'
REQUEST = 'car_references/infra/noble_container_canary_request.json'
RECEIPTS = ROOT / 'car_output/receipts'


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def command(argv):
    return subprocess.check_output(argv, cwd=ROOT, text=True, stderr=subprocess.STDOUT, timeout=60).strip()


def read_json(path):
    return json.loads(Path(path).read_text())


def checked_plan():
    # Reuse the production verifier without invoking its render entry point.
    sys.path.insert(0, str(ROOT))
    from car_references.infra.render_job import verify_plan
    plan = read_json(ROOT / 'car_render_plan.json')
    verify_plan(plan)
    request = plan['request']
    for key, expected in {'stage': 'env_canary', 'frames': [500], 'width': 720,
                          'height': 1280, 'samples': 32, 'threads': 4,
                          'max_parallel': 1, 'save_blend': True}.items():
        require(request.get(key) == expected, 'Canary quality/scope changed: ' + key)
    require('s23_pose_diagnostic_frames' not in request, 'Static pose opt-out is forbidden')
    require('component_probe_frames' not in request, 'Component-only frame is forbidden')
    require(len(plan['jobs']) == 1 and plan['jobs'][0]['id'] == JOB
            and plan['jobs'][0]['frames'] == [500], 'Canary must contain exactly native F500')
    require(plan['source_hashes'].get(REQUEST) == sha(ROOT / REQUEST), 'Separate request is not source-bound')
    require(os.environ.get('CAR_JOB_ID') == JOB, 'Unexpected canary job ID')
    return plan


def preflight(plan):
    require(Path('/.dockerenv').is_file(), 'Expected the GitHub job container')
    require(os.geteuid() == 0, 'Official job container must retain its default root user')
    release = dict(line.split('=', 1) for line in Path('/etc/os-release').read_text().splitlines() if '=' in line)
    release = {key: value.strip('"') for key, value in release.items()}
    require((release.get('ID'), release.get('VERSION_ID'), release.get('VERSION_CODENAME'))
            == ('ubuntu', '24.04', 'noble'), 'Expected exact Noble userspace')
    require(platform.machine() == 'x86_64', 'Expected x86_64 userspace')
    require(sys.version_info[:2] == (3, 12), 'Expected CPython3.12 system ABI')
    require(Path(sys.executable).resolve() == Path('/usr/bin/python3').resolve(), 'Use the Ubuntu system Python')
    require(os.environ.get('CAR_OPENVDB_PYTHON') == '/usr/bin/python3', 'OpenVDB interpreter is not locked')
    require(os.environ.get('CAR_REQUESTED_HOST_LABEL') == 'ubuntu-22.04', 'Unexpected host runner label')
    require(os.environ.get('CAR_CONTAINER_IMAGE') == IMAGE, 'Container digest changed')
    require(os.environ.get('LIBGL_ALWAYS_SOFTWARE') == '1'
            and os.environ.get('MESA_GL_VERSION_OVERRIDE') == '4.5', 'Existing GL settings changed')
    import numpy as np
    import pyopenvdb as vdb
    from PIL import features
    require(features.check('webp'), 'System Pillow lacks WebP')
    require(hasattr(vdb.FloatGrid, 'copyFromArray') and hasattr(vdb.FloatGrid, 'copyToArray')
            and hasattr(vdb, 'createLinearTransform'), 'Required OpenVDB ABI is unavailable')
    extension = Path(vdb.__file__).resolve()
    require(extension.is_relative_to(Path('/usr/lib/python3/dist-packages'))
            and 'cpython-312' in extension.name, 'OpenVDB extension is outside the Ubuntu CPython3.12 ABI')
    for library in ('libEGL.so.1', 'libOpenGL.so.0'):
        ctypes.CDLL(library)
    binary = Path(shutil.which('blender') or '/missing-blender').resolve()
    require(binary.is_file(), 'Pinned Blender missing')
    expected_binary = (Path.home() / '.cache/dreamhouse/blender-4.3.2-linux-x64/blender').resolve()
    require(binary == expected_binary, 'Blender executable does not use the existing pinned setup path')
    linked = {str(path): command(['ldd', str(path)]) for path in (binary, extension)}
    require(all('not found' not in result for result in linked.values()), 'Unresolved Blender/OpenVDB shared library')
    blender_version = command([str(binary), '--version'])
    require(blender_version.splitlines()[0] == 'Blender 4.3.2', 'Blender version changed')
    require('32f5fdce0a0a' in blender_version, 'Blender build hash changed')
    package_rows = command(['dpkg-query', '-W', '-f=${Package}\t${Version}\t${Architecture}\n'])
    return {
        'status': 'NOBLE_ABI_READY_NATIVE_F500_NOT_YET_PROVEN',
        'requested_host_label': os.environ['CAR_REQUESTED_HOST_LABEL'],
        'host_image_os_if_exposed': os.environ.get('ImageOS'),
        'host_image_version_if_exposed': os.environ.get('ImageVersion'),
        'kernel': platform.release(), 'machine': platform.machine(),
        'userspace': release, 'container_image': IMAGE, 'amd64_manifest': AMD64_MANIFEST,
        'job_container_id': os.environ.get('CAR_JOB_CONTAINER_ID'),
        'glibc': platform.libc_ver(), 'system_python': sys.version,
        'system_python_executable': str(Path(sys.executable).resolve()),
        'system_python_soabi': sysconfig.get_config_var('SOABI'),
        'numpy_version': np.__version__, 'numpy_path': np.__file__,
        'openvdb_extension': str(extension), 'openvdb_extension_sha256': sha(extension),
        'openvdb_extension_ldd': linked[str(extension)],
        'blender_binary': str(binary), 'blender_binary_sha256': sha(binary),
        'blender_version': blender_version, 'blender_ldd': linked[str(binary)],
        'blender_archive_sha256': '4da1c956673c0485e63054e563ee69198cc8f80d8157dd7592dffc8a6a5592e6',
        'node_version': command(['node', '--version']),
        'ffmpeg_version': command(['ffmpeg', '-version']).splitlines()[0],
        'installed_packages': [row.split('\t') for row in package_rows.splitlines()],
        'paths': {name: os.environ.get(name) for name in ('GITHUB_WORKSPACE', 'RUNNER_TEMP', 'HOME')},
        'quality': {key: plan['request'][key] for key in ('width', 'height', 'samples', 'threads', 'save_blend')},
        'renderer_or_visual_equivalence_claimed': False,
    }


def bind_native_result(plan):
    pre_path = RECEIPTS / 'noble_container_preflight.json'
    before = read_json(pre_path)
    require(before.get('status') == 'NOBLE_ABI_READY_NATIVE_F500_NOT_YET_PROVEN'
            and before.get('plan_id') == plan['plan_id']
            and before.get('git_sha') == plan['git_sha'], 'Missing or inconsistent runtime preflight')
    job_path = RECEIPTS / 'job_receipt.json'
    records_path = RECEIPTS / 'frame_records.json'
    receipt, records = read_json(job_path), read_json(records_path)
    require(receipt['status'] == 'TECHNICAL_PASS_VISUAL_AND_MOTION_NOT_REVIEWED'
            and receipt['id'] == JOB and receipt['expected_frames'] == [500]
            and receipt['missing_frames'] == [] and receipt['blender_exit_code'] == 0,
            'The production driver did not pass native F500')
    require(receipt['plan_id'] == plan['plan_id'] and receipt['git_sha'] == plan['git_sha']
            and receipt['run_id'] == os.environ['GITHUB_RUN_ID']
            and receipt['run_attempt'] == os.environ['GITHUB_RUN_ATTEMPT'], 'Native receipt identity mismatch')
    require(len(records) == 1 and records[0]['frame_zero_based'] == 500, 'Native frame coverage differs')
    frame = records[0]
    require((frame['width'], frame['height'], frame['samples'], frame['fps'], frame['engine'], frame['device'])
            == (720, 1280, 32, 24.0, 'CYCLES', 'CPU'), 'Native render settings differ')
    png = ROOT / 'car_output/frames/frame_000500.png'
    require(sha(png) == frame['sha256'] == receipt['frames'][0]['sha256'], 'Native PNG identity mismatch')
    metadata = frame['builder_metadata']
    smoke = metadata['departure_smoke_refinement']
    conversion = smoke['conversion']
    require(conversion['frame_zero_based'] == 500 and conversion['roundtrip_max_abs_error'] == 0.0
            and conversion['active_voxels'] > 0
            and conversion['field_xyz_sha256'] == smoke['field']['field_xyz_sha256'], 'Native VDB conversion is not exact')
    require(conversion['python_vdb_module'] == before['openvdb_extension'], 'Native converter used another Python ABI')
    require(metadata['departure_contact_history']['frame_zero_based'] == 500
            and metadata['departure_individual_wheel_motion']['frame_zero_based'] == 500,
            'Native wheel/contact proof missing')
    snapshot = frame['scene_snapshot']
    require(snapshot['resources_after_reopen']['packed_volumes'], 'Reopened scene lacks its native volume')
    require(snapshot['bundled_volume_sidecars'], 'Native scene lacks its disk sidecar proof')
    scene_path = ROOT / 'car_output/scenes' / snapshot['file']
    require(sha(scene_path) == snapshot['sha256'], 'Reopened scene artifact differs')
    for sidecar in snapshot['bundled_volume_sidecars']:
        require(sha(ROOT / 'car_output/scenes' / sidecar['file']) == sidecar['sha256'], 'Bundled VDB identity mismatch')
    require(any(sidecar['sha256'] == conversion['vdb_sha256'] for sidecar in snapshot['bundled_volume_sidecars']),
            'Converted VDB does not match bundled scene data')
    return {
        'status': 'NOBLE_CONTAINER_F500_NATIVE_COMPATIBILITY_PASS_NOT_VISUAL_OR_MOTION_PASS',
        'preflight_sha256': sha(pre_path), 'job_receipt_sha256': sha(job_path),
        'frame_records_sha256': sha(records_path), 'png_sha256': sha(png),
        'scene_sha256': snapshot['sha256'], 'vdb_sha256': conversion['vdb_sha256'],
        'field_xyz_sha256': conversion['field_xyz_sha256'],
        'vdb_roundtrip_max_abs_error': conversion['roundtrip_max_abs_error'],
        'native_ground_contact_gap_m': metadata['departure_contact_history']['native_maximum_contact_gap_m'],
        'wheel_no_slip_pass': metadata['departure_individual_wheel_motion']['wheel_no_slip_pass'],
        'visual_pass': False, 'motion_pass': False,
        'bit_identical_hosted24_render_proven': False,
    }


def main():
    require(os.environ.get('GITHUB_ACTIONS') == 'true', 'Runtime evidence may only run on GitHub Actions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('pre', 'post'))
    args = parser.parse_args()
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    output = RECEIPTS / ('noble_container_preflight.json' if args.phase == 'pre' else 'noble_container_result.json')
    evidence = {'schema': 'CAR_NOBLE_CONTAINER_CANARY_V1', 'phase': args.phase,
                'run_id': os.environ.get('GITHUB_RUN_ID'), 'run_attempt': os.environ.get('GITHUB_RUN_ATTEMPT'),
                'git_sha': os.environ.get('GITHUB_SHA'),
                'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                'helper_sha256': sha(__file__),
                'workflow_sha256': sha(ROOT / '.github/workflows/car-noble-container-canary.yml')}
    try:
        plan = checked_plan()
        evidence.update(plan_id=plan['plan_id'], plan_file_sha256=sha(ROOT / 'car_render_plan.json'),
                        request_sha256=sha(ROOT / REQUEST))
        evidence.update(preflight(plan) if args.phase == 'pre' else bind_native_result(plan))
    except Exception as error:
        evidence.update(status='FAILED_CLOSED', error=repr(error))
        output.write_text(json.dumps(evidence, indent=2, sort_keys=True, allow_nan=False) + '\n')
        raise
    output.write_text(json.dumps(evidence, indent=2, sort_keys=True, allow_nan=False) + '\n')
    print(json.dumps({'status': evidence['status'], 'evidence': str(output), 'sha256': sha(output)}))


if __name__ == '__main__':
    main()
