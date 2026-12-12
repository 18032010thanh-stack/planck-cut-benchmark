#!/usr/bin/env python3
"""Prepare only the pinned assets of the rebuilt single-V2 foundation.

Originals, decoded GLBs, safely extracted material maps and the deterministic
sky derivative remain separate. No old character or face texture is generated.
"""
from pathlib import Path
import argparse
import concurrent.futures
import datetime
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
import zipfile

from foundation_v3 import read_manifests, repository_path, sha


def valid(path, record):
    return path.is_file() and path.stat().st_size == record['bytes'] and sha(path) == record['sha256']


def extract_members(root, archive, receipt):
    source = repository_path(root, archive['path'])
    with zipfile.ZipFile(source) as z:
        names = z.namelist()
        for member in archive['extract_members']:
            name = member['member']
            if names.count(name) != 1:
                raise ValueError('Missing/duplicate locked archive member: ' + name)
            dest = repository_path(root, member['path'])
            cache_hit = valid(dest, member)
            if not cache_hit:
                data = z.read(name)
                if len(data) != member['bytes'] or hashlib.sha256(data).hexdigest() != member['sha256']:
                    raise ValueError('Extracted texture identity mismatch: ' + name)
                dest.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=dest.parent, suffix='.partial', delete=False) as stream:
                    temporary = Path(stream.name)
                    stream.write(data)
                try:
                    os.replace(temporary, dest)
                finally:
                    temporary.unlink(missing_ok=True)
            receipt['extracted'].append({**member, 'archive_sha256': archive['sha256'], 'cache_hit': cache_hit})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path('.'))
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--verify-only', action='store_true')
    parser.add_argument('--receipt', default='V2/foundation/preparation_receipt.json')
    parser.add_argument('--allow-draft', action='store_true', help='Local read-only integrity audit only; cannot download or render')
    args = parser.parse_args()
    if args.allow_draft and not args.verify_only:
        parser.error('--allow-draft is restricted to --verify-only')
    root = args.root.resolve()
    _, assets, models = read_manifests(root, require_ready=not args.allow_draft)
    target = repository_path(root, args.receipt)
    target.parent.mkdir(parents=True, exist_ok=True)
    receipt = {'dependency_profile': 'foundation_v3', 'variant': 'V2',
               'started_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
               'status': 'RUNNING', 'downloads': [], 'extracted': [], 'authored_inputs': [],
               'failures': [], 'model_count': len(models['assets'])}
    receipt['dependency_manifest_sha256'] = sha(repository_path(root, 'infra/foundation_v3_dependencies.json'))
    receipt['asset_lock_sha256'] = sha(repository_path(root, 'infra/foundation_v3_assets.json'))
    receipt['model_lock_sha256'] = sha(repository_path(root, 'infra/foundation_v3_model_locks.json'))
    receipt['python_version'] = platform.python_version()
    receipt['decoder_source_sha256'] = sha(repository_path(root, 'shared/tools/decode_glb.cjs'))
    started = time.monotonic()
    sys.path.insert(0, str(repository_path(root, 'shared/tools')))
    from prepare_assets import fetch
    try:
        for item in assets.get('authored_inputs', []):
            path = repository_path(root, item['path'])
            if not valid(path, item):
                raise ValueError('Missing or altered authored input; publish the exact bytes: ' + item['path'])
            receipt['authored_inputs'].append(item)
        records = assets['downloads']
        if args.verify_only:
            for item in records:
                p = repository_path(root, item['path'])
                # Archives are disposable caches if every required member is valid.
                extracted_ok = item.get('extract_members') and all(valid(repository_path(root, m['path']), m) for m in item['extract_members'])
                if not valid(p, item) and not extracted_ok:
                    raise ValueError('Missing/altered locked download: ' + item['path'])
                receipt['downloads'].append({'id': item['id'], 'sha256': item['sha256'], 'verified_existing': True})
            for item in models['assets']:
                p = repository_path(root, item['path'])
                if not valid(p, item):
                    raise ValueError('Missing/altered model original: ' + item['path'])
                if item.get('decoded_path'):
                    decoded = repository_path(root, item['decoded_path'])
                    proof = json.loads(Path(str(decoded) + '.conversion.json').read_text())
                    if proof['input_sha256'] != item['sha256'] or sha(decoded) != proof['output_sha256']:
                        raise ValueError('Decoded model is not bound to its original: ' + item['id'])
            for item in assets['derived_inputs']:
                if not valid(repository_path(root, item['path']), item):
                    raise ValueError('Missing/altered sky derivative: ' + item['path'])
        else:
            command = [sys.executable, str(repository_path(root, 'shared/tools/prepare_assets.py')),
                       '--variant', 'V2', '--root', str(root), '--lock', str(repository_path(root, 'infra/foundation_v3_model_locks.json')),
                       '--workers', str(max(1, min(4, args.workers)))]
            t = time.monotonic()
            subprocess.run(command, check=True, cwd=root)
            receipt['model_preparation_seconds'] = time.monotonic() - t
            with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(4, args.workers))) as pool:
                futures = {}
                for item in records:
                    if item.get('extract_members') and all(valid(repository_path(root, m['path']), m) for m in item['extract_members']):
                        receipt['downloads'].append({'id': item['id'], 'downloaded': False, 'reason': 'All exact archive members already verified'})
                    else:
                        futures[pool.submit(fetch, item, root, 'V2')] = item
                for future in concurrent.futures.as_completed(futures):
                    item = futures[future]
                    try:
                        receipt['downloads'].append(future.result())
                    except Exception as exc:
                        receipt['failures'].append({'id': item['id'], 'url': item['url'], 'error': repr(exc), 'elapsed_seconds': time.monotonic() - started})
                    target.write_text(json.dumps(receipt, indent=2) + '\n')
            if receipt['failures']:
                raise RuntimeError('Pinned foundation downloads failed; see failures with exact URL/id')
            for item in records:
                if item.get('extract_members'):
                    if not all(valid(repository_path(root, m['path']), m) for m in item['extract_members']):
                        extract_members(root, item, receipt)
                    else:
                        receipt['extracted'].extend({**m, 'cache_hit': True} for m in item['extract_members'])
            # Uses the root-reviewed original/derivative manifest, Pillow13.0.0,
            # and exact output SHA. It does not synthesize or substitute imagery.
            subprocess.run([sys.executable, str(repository_path(root, 'V2/foundation/exterior_assets/fetch_sky.py'))], check=True, cwd=root)
            for item in assets['derived_inputs']:
                if not valid(repository_path(root, item['path']), item):
                    raise ValueError('Generated sky derivative identity mismatch: ' + item['path'])
        receipt['status'] = 'VERIFIED_EXISTING' if args.verify_only else 'PREPARED_VERIFIED_FOUNDATION_ASSETS'
    except Exception as exc:
        receipt['status'] = 'FAILED'
        receipt['error'] = repr(exc)
        raise
    finally:
        receipt['ended_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        receipt['wall_seconds'] = time.monotonic() - started
        target.write_text(json.dumps(receipt, indent=2) + '\n')
        print(json.dumps({'status': receipt['status'], 'model_count': receipt['model_count'],
                          'wall_seconds': receipt['wall_seconds'], 'receipt': str(target)}, indent=2))


if __name__ == '__main__':
    main()
