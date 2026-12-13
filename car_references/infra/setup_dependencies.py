#!/usr/bin/env python3
"""Install render-only Ubuntu packages without updating unrelated vendor feeds."""
from pathlib import Path
import ctypes
import json
import os
import shutil
import subprocess
import tempfile


def available():
    result={'ffmpeg':bool(shutil.which('ffmpeg'))}
    for library in ('libEGL.so.1','libOpenGL.so.0'):
        try:
            ctypes.CDLL(library);result[library]=True
        except OSError:result[library]=False
    return result


def main():
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('System package installation is restricted to the GitHub runner')
    before=available()
    if all(before.values()):
        print(json.dumps({'status':'ALREADY_PRESENT','dependencies':before}));return
    release=dict(line.split('=',1) for line in Path('/etc/os-release').read_text().splitlines() if '=' in line)
    if release.get('ID','').strip('"')!='ubuntu' or release.get('VERSION_CODENAME','').strip('"')!='noble':
        raise RuntimeError('Expected pinned ubuntu-24.04 runner before dependency installation')
    keyring=Path('/usr/share/keyrings/ubuntu-archive-keyring.gpg')
    if not keyring.is_file():raise RuntimeError('Official Ubuntu archive keyring missing')
    # APT keeps signature checks enabled. These job-local source settings
    # never change the runner's vendor repositories or trust configuration.
    # R03 F466 failed on an unrelated packages.microsoft.com feed during a
    # global update; only the two authenticated Ubuntu archives are required.
    with tempfile.TemporaryDirectory(prefix='car-reference-apt-') as directory:
        source=Path(directory)/'ubuntu.sources'
        source.write_text('Types: deb\nURIs: https://archive.ubuntu.com/ubuntu\n'
                          'Suites: noble noble-updates\nComponents: main universe\n'
                          f'Signed-By: {keyring}\n\n'
                          'Types: deb\nURIs: https://security.ubuntu.com/ubuntu\n'
                          'Suites: noble-security\nComponents: main universe\n'
                          f'Signed-By: {keyring}\n')
        options=['-o','Dir::Etc::sourcelist='+str(source),'-o','Dir::Etc::sourceparts=-']
        subprocess.run(['sudo','apt-get',*options,'update','-qq'],check=True)
        subprocess.run(['sudo','apt-get',*options,'install','-y','--no-install-recommends',
                        'libegl1','libopengl0','ffmpeg'],check=True)
    after=available()
    if not all(after.values()):raise RuntimeError('Dependencies still missing: '+json.dumps(after))
    print(json.dumps({'status':'UBUNTU_RENDER_DEPENDENCIES_VERIFIED','before':before,'after':after}))


if __name__=='__main__':main()
