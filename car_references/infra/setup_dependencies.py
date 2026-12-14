#!/usr/bin/env python3
"""Install render-only Ubuntu packages without updating unrelated vendor feeds."""
from pathlib import Path
import argparse
import ctypes
import json
import os
import shutil
import subprocess
import tempfile
import time


def requires_openvdb(plan_path=Path('car_render_plan.json'),job_id=None):
    """Only the actual S23 frame jobs need the system OpenVDB converter."""
    job_id=job_id or os.environ.get('CAR_JOB_ID')
    if not job_id:
        raise RuntimeError('Explicit render job ID required for dependency selection')
    plan=json.loads(Path(plan_path).read_text())
    jobs=[job for job in plan['jobs'] if job['id']==job_id]
    if len(jobs)!=1:
        raise RuntimeError('Render job not found uniquely in immutable plan')
    return any(500<=int(frame)<=533 for frame in jobs[0]['frames'])


def requires_asset_codecs(plan_path=Path('car_render_plan.json')):
    plan=json.loads(Path(plan_path).read_text())
    manifest=json.loads(Path(plan['request']['asset_manifest']).read_text())
    return any(asset.get('converter')=='approach_yaris_png' for asset in manifest['assets'])


def available(openvdb=False,asset_codecs=False,render_libraries=True):
    result={'ffmpeg':bool(shutil.which('ffmpeg'))} if render_libraries else {}
    for library in (('libEGL.so.1','libOpenGL.so.0') if render_libraries else ()):
        try:
            ctypes.CDLL(library);result[library]=True
        except OSError:result[library]=False
    if openvdb:
        # Ubuntu's CPython extension must stay with Ubuntu's Python ABI;
        # never load it into the private Blender Python runtime.
        try:
            probe=subprocess.run(['/usr/bin/python3','-c',
                'import sys,numpy,pyopenvdb; assert sys.version_info[:2]==(3,12); '
                'assert hasattr(pyopenvdb.FloatGrid,"copyFromArray"); '
                'assert hasattr(pyopenvdb,"createLinearTransform")'],
                capture_output=True,text=True,timeout=20)
            result['system_python3_openvdb_numpy']=probe.returncode==0
        except (OSError,subprocess.TimeoutExpired):
            result['system_python3_openvdb_numpy']=False
    if asset_codecs:
        try:
            probe=subprocess.run(['/usr/bin/python3','-c',
                'from PIL import Image,features; assert features.check("webp")'],
                capture_output=True,text=True,timeout=20)
            result['system_python3_pillow_webp']=probe.returncode==0
        except (OSError,subprocess.TimeoutExpired):
            result['system_python3_pillow_webp']=False
    return result


def _run_apt_phase(phase, command, timings):
    """Expose actual metadata/download-install time without changing APT checks."""
    started = time.monotonic()
    print(json.dumps({'status': 'APT_PHASE_STARTED', 'phase': phase}), flush=True)
    try:
        subprocess.run(command, check=True)
    except (OSError, subprocess.SubprocessError):
        timings[phase] = round(time.monotonic() - started, 6)
        print(json.dumps({'status': 'APT_PHASE_FAILED', 'phase': phase,
                          'seconds': timings[phase]}), flush=True)
        raise
    timings[phase] = round(time.monotonic() - started, 6)
    print(json.dumps({'status': 'APT_PHASE_COMPLETE', 'phase': phase,
                      'seconds': timings[phase]}), flush=True)


def main():
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('System package installation is restricted to the GitHub runner')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--asset-preparation',action='store_true')
    args=parser.parse_args()
    openvdb=False if args.asset_preparation else requires_openvdb()
    asset_codecs=requires_asset_codecs()
    render_libraries=not args.asset_preparation
    total_started=time.monotonic();phase_seconds={}
    probe_started=time.monotonic()
    before=available(openvdb,asset_codecs,render_libraries)
    phase_seconds['initial_probe']=round(time.monotonic()-probe_started,6)
    if all(before.values()):
        print(json.dumps({'status':'ALREADY_PRESENT','dependencies':before,
                          'openvdb_required_for_selected_frames':openvdb,
                          'asset_codecs_required':asset_codecs,
                          'phase_seconds':phase_seconds,
                          'total_seconds':round(time.monotonic()-total_started,6)}),flush=True);return
    release=dict(line.split('=',1) for line in Path('/etc/os-release').read_text().splitlines() if '=' in line)
    if release.get('ID','').strip('"')!='ubuntu' or release.get('VERSION_CODENAME','').strip('"')!='noble':
        raise RuntimeError('Expected pinned ubuntu-24.04 runner before dependency installation')
    keyring=Path('/usr/share/keyrings/ubuntu-archive-keyring.gpg')
    if not keyring.is_file():raise RuntimeError('Official Ubuntu archive keyring missing')
    # APT keeps signature checks enabled. These job-local source settings
    # never change the runner's vendor repositories or trust configuration.
    # R03 F466 failed on an unrelated packages.microsoft.com feed during a
    # global update; only the two authenticated Ubuntu archives are required.
    # Match the existing Noble bootstrap's official HTTP transport. APT still
    # verifies the Signed-By archive signatures and package hashes. AG309 spent
    # 402s downloading HTTPS packages; the same job's HTTP bootstrap took 3s.
    # This is a measured candidate improvement, not a guaranteed speedup.
    with tempfile.TemporaryDirectory(prefix='car-reference-apt-') as directory:
        source=Path(directory)/'ubuntu.sources'
        source.write_text('Types: deb\nURIs: http://archive.ubuntu.com/ubuntu\n'
                          'Suites: noble noble-updates\nComponents: main universe\n'
                          f'Signed-By: {keyring}\n\n'
                          'Types: deb\nURIs: http://security.ubuntu.com/ubuntu\n'
                          'Suites: noble-security\nComponents: main universe\n'
                          f'Signed-By: {keyring}\n')
        options=['-o','Dir::Etc::sourcelist='+str(source),'-o','Dir::Etc::sourceparts=-']
        _run_apt_phase('apt_update',['sudo','apt-get',*options,'update','-qq'],phase_seconds)
        packages=['libegl1','libopengl0','ffmpeg'] if render_libraries else []
        if openvdb:packages+=['python3-openvdb','python3-numpy']
        if asset_codecs:packages+=['python3-pil']
        _run_apt_phase('apt_install',['sudo','apt-get',*options,'install','-y',
                                     '--no-install-recommends',*packages],phase_seconds)
    probe_started=time.monotonic()
    after=available(openvdb,asset_codecs,render_libraries)
    phase_seconds['final_probe']=round(time.monotonic()-probe_started,6)
    if not all(after.values()):raise RuntimeError('Dependencies still missing: '+json.dumps(after))
    print(json.dumps({'status':'UBUNTU_RENDER_DEPENDENCIES_VERIFIED','before':before,'after':after,
                      'openvdb_required_for_selected_frames':openvdb,
                      'asset_codecs_required':asset_codecs,
                      'phase_seconds':phase_seconds,
                      'total_seconds':round(time.monotonic()-total_started,6)}),flush=True)


if __name__=='__main__':main()
