#!/usr/bin/env python3
"""Materialize only a returned GitHub artifact file reference; do not guess URLs."""
import argparse
import hashlib
import json
import stat
import urllib.request
import zipfile
from pathlib import Path


def find_reference(obj):
    if isinstance(obj, dict):
        if isinstance(obj.get('download_url'), str) and obj['download_url'].startswith('https://'):
            return obj
        for value in obj.values():
            found = find_reference(value)
            if found:
                return found
    elif isinstance(obj, list):
        for value in obj:
            found = find_reference(value)
            if found:
                return found
    return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--receipt', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--expected-sha256')
    a = p.parse_args()
    reference = find_reference(json.loads(a.receipt.read_text()))
    if not reference:
        raise ValueError('No verified tool-returned download_url in receipt')
    a.out.mkdir(parents=True, exist_ok=True)
    archive = a.out / 'artifact.zip'
    temporary = a.out / 'artifact.zip.part'
    h = hashlib.sha256()
    with urllib.request.urlopen(reference['download_url'], timeout=120) as src, temporary.open('wb') as dst:
        while True:
            chunk = src.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
            dst.write(chunk)
    digest = h.hexdigest()
    if a.expected_sha256 and digest != a.expected_sha256.removeprefix('sha256:'):
        raise ValueError('Artifact ZIP digest differs from GitHub metadata')
    temporary.replace(archive)
    members = []
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            target = (a.out / info.filename).resolve()
            if not target.is_relative_to(a.out.resolve()):
                raise ValueError('Unsafe archive path')
            if stat.S_ISLNK(info.external_attr >> 16):
                raise ValueError('Unexpected symlink in artifact')
            members.append(info.filename)
        z.extractall(a.out)
    result = {'archive_sha256': digest, 'bytes': archive.stat().st_size,
              'destination': str(a.out.resolve()), 'files': members}
    (a.out / 'download_receipt.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
