"""Reassemble exact licensed source bytes from immutable, hash-bound raw parts."""
from pathlib import Path
import hashlib
import os
import urllib.request


def recover_parts(root, asset):
    from environment import project_file, sha256_file
    original = asset.get('original_download', asset)
    target = project_file(root, original['path'])
    parts = asset.get('source_parts')
    if not isinstance(parts, list) or not parts:
        raise ValueError('Explicit source parts are required')
    target.parent.mkdir(parents=True, exist_ok=True)
    pending = target.with_name(target.name + '.verified-parts.tmp')
    total, combined = 0, hashlib.sha256()
    try:
        with pending.open('wb') as output:
            for index, part in enumerate(parts, 1):
                if part.get('part') != index or part.get('byte_offset') != total:
                    raise ValueError('Source part order or byte offset differs')
                local = project_file(root, part['path'])
                if not local.is_file() or local.stat().st_size != part['bytes'] or sha256_file(local) != part['sha256']:
                    url = part['url']
                    if not url.startswith('https://raw.githubusercontent.com/'):
                        raise ValueError('Source parts require explicit immutable HTTPS repository URLs')
                    data = urllib.request.urlopen(url, timeout=60).read()
                    if len(data) != part['bytes'] or hashlib.sha256(data).hexdigest() != part['sha256']:
                        raise ValueError('Downloaded source part differs from declared bytes')
                    local.parent.mkdir(parents=True, exist_ok=True)
                    local.write_bytes(data)
                with local.open('rb') as source:
                    for block in iter(lambda: source.read(1024 * 1024), b''):
                        output.write(block)
                        combined.update(block)
                        total += len(block)
        if total != original['bytes'] or combined.hexdigest() != original['sha256']:
            raise ValueError('Reconstructed source asset size or SHA256 mismatch')
        os.replace(pending, target)
    finally:
        if pending.exists():
            pending.unlink()
    return target
