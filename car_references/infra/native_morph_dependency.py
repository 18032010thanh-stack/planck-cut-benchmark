"""Isolated, SHA-locked classical OpenCV runtime. GitHub execution only.

No pip dependency resolver, system package mutation, renderer or model loader.
The wheel is unpacked below RUNNER_TEMP; system NumPy/OpenVDB stay untouched.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import stat
import sys
import sysconfig
import urllib.request
import zipfile

CONTAINER = 'ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391'
WHEEL_NAME = 'opencv_python_headless-4.10.0.84-cp37-abi3-manylinux_2_17_x86_64.manylinux2014_x86_64.whl'
WHEEL_URL = ('https://files.pythonhosted.org/packages/d1/09/'
             '248f86a404567303cdf120e4a301f389b68e3b18e5c0cc428de327da609c/' + WHEEL_NAME)
WHEEL_SHA256 = '377d08a7e48a1405b5e84afcbe4798464ce7ee17081c1c23619c8b398ff18295'


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def runtime_contract():
    require(os.environ.get('GITHUB_ACTIONS') == 'true', 'Morph runtime is GitHub-only')
    require(Path('/.dockerenv').is_file(), 'Pinned job container required')
    require(os.environ.get('CAR_CONTAINER_IMAGE') == CONTAINER, 'Noble container digest changed')
    release = dict(line.split('=', 1) for line in Path('/etc/os-release').read_text().splitlines() if '=' in line)
    release = {key: value.strip('"') for key, value in release.items()}
    require((release.get('ID'), release.get('VERSION_ID'), release.get('VERSION_CODENAME')) ==
            ('ubuntu', '24.04', 'noble'), 'Exact Noble userspace required')
    require(platform.machine() == 'x86_64', 'Pinned wheel requires x86_64')
    require(sys.version_info[:2] == (3, 12), 'Use Noble CPython3.12')
    require(Path(sys.executable).resolve() == Path('/usr/bin/python3').resolve(), 'Use the system interpreter')
    require(sysconfig.get_config_var('SOABI') == 'cpython-312-x86_64-linux-gnu', 'System Python ABI changed')
    import numpy as np
    numpy_path = Path(np.__file__).resolve()
    require(np.__version__ == '1.26.4', 'Locked system NumPy1.26.4 required; do not upgrade it')
    require(numpy_path.is_relative_to(Path('/usr/lib/python3/dist-packages')), 'NumPy must remain a Noble system package')
    return {'userspace': release, 'container_image': CONTAINER,
            'python': sys.version, 'python_path': str(Path(sys.executable).resolve()),
            'python_soabi': sysconfig.get_config_var('SOABI'),
            'numpy_version': np.__version__, 'numpy_path': str(numpy_path),
            'numpy_init_sha256': sha(numpy_path), 'machine': platform.machine(),
            'glibc': platform.libc_ver(), 'system_environment_modified': False}


def safe_zip_entries(archive, *, maximum_bytes=512 * 1024 * 1024):
    infos = archive.infolist()
    names = [item.filename for item in infos]
    require(len(names) == len(set(names)), 'Duplicate ZIP members are forbidden')
    require(sum(item.file_size for item in infos) <= maximum_bytes, 'ZIP expansion exceeds bounded input size')
    for item in infos:
        path = PurePosixPath(item.filename)
        require(not path.is_absolute() and '..' not in path.parts and '\\' not in item.filename,
                'Unsafe ZIP path')
        kind = stat.S_IFMT(item.external_attr >> 16)
        require(kind in (0, stat.S_IFREG, stat.S_IFDIR), 'Non-regular ZIP member is forbidden')
        require(not item.flag_bits & 1, 'Encrypted ZIP member is forbidden')
    require(archive.testzip() is None, 'ZIP CRC verification failed')
    return infos


def prepare_runtime(target_dir):
    """Return (cv2, receipt), loading only the exact wheel below RUNNER_TEMP."""
    before = runtime_contract()
    require('cv2' not in sys.modules, 'A preloaded cv2 module bypasses dependency provenance')
    target = Path(target_dir).resolve()
    temp = Path(os.environ['RUNNER_TEMP']).resolve()
    require(target != temp and target.is_relative_to(temp), 'Runtime target must be below RUNNER_TEMP')
    require(not target.exists(), 'Use a fresh isolated runtime directory')
    target.mkdir(parents=True)
    wheel = target / WHEEL_NAME
    request = urllib.request.Request(WHEEL_URL, headers={'User-Agent': 'car-native-morph-locked-runtime'})
    with urllib.request.urlopen(request, timeout=60) as response, wheel.open('xb') as stream:
        size = 0
        while block := response.read(1024 * 1024):
            size += len(block)
            require(size < 64 * 1024 * 1024, 'Wheel download exceeds expected size bound')
            stream.write(block)
    require(sha(wheel) == WHEEL_SHA256, 'OpenCV wheel SHA256 mismatch')
    package = target / 'package'
    package.mkdir()
    omitted = []
    with zipfile.ZipFile(wheel) as archive:
        infos = safe_zip_entries(archive)
        metadata = archive.read('opencv_python_headless-4.10.0.84.dist-info/METADATA').decode('utf-8')
        require('\nName: opencv-python-headless\n' in '\n' + metadata and
                '\nVersion: 4.10.0.84\n' in '\n' + metadata, 'Wheel metadata identity mismatch')
        for item in infos:
            # Haar classifiers are unrelated bundled examples, not dependencies
            # of DIS. Do not even retain them in this diagnostic runtime.
            if item.filename.startswith('cv2/data/') and item.filename.endswith('.xml'):
                omitted.append(item.filename)
                continue
            if item.is_dir():
                (package / item.filename).mkdir(parents=True, exist_ok=True)
                continue
            destination = package / item.filename
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(archive.read(item))
    sys.path.insert(0, str(package))
    cv2 = importlib.import_module('cv2')
    module_path = Path(cv2.__file__).resolve()
    require(module_path.is_relative_to(package), 'cv2 imported outside the verified wheel')
    require(cv2.__version__ == '4.10.0', 'OpenCV binary version changed')
    native = sorted((package / 'cv2').glob('cv2*.so'))
    require(len(native) == 1 and native[0].name == 'cv2.abi3.so', 'Unexpected OpenCV extension layout')
    cv2.ocl.setUseOpenCL(False)
    cv2.setNumThreads(1)
    cv2.setUseOptimized(False)
    require(not cv2.ocl.useOpenCL() and cv2.getNumThreads() == 1 and not cv2.useOptimized(),
            'OpenCV CPU determinism controls were not applied')
    require(hasattr(cv2, 'DISOpticalFlow_create'), 'Core DIS optical flow is missing')
    after = runtime_contract()
    require(after == before, 'System interpreter/NumPy changed during isolated dependency preparation')
    build = cv2.getBuildInformation()
    return cv2, {**after, 'wheel_name': WHEEL_NAME, 'wheel_url': WHEEL_URL,
                 'wheel_sha256': WHEEL_SHA256, 'wheel_bytes': wheel.stat().st_size,
                 'cv2_version': cv2.__version__, 'cv2_module': str(module_path),
                 'cv2_module_sha256': sha(module_path), 'cv2_extension': str(native[0]),
                 'cv2_extension_sha256': sha(native[0]),
                 'build_information_sha256': hashlib.sha256(build.encode()).hexdigest(),
                 'opencl': False, 'opencv_threads': 1, 'optimized_dispatch': False,
                 'unused_bundled_classifier_files_omitted': omitted,
                 'learned_weights_loaded': False, 'pip_invoked': False,
                 'dependency_status': 'SHA_LOCKED_NATIVE_CPU_RUNTIME_NOT_VISUAL_PASS'}
