"""Download pinned rights-checked originals and decode them for Blender.

Usage: python -m uphill.prepare_assets --asset-dir /path/to/assets
The small decoder dependency is pinned; source GLBs are SHA256 verified before use.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import urllib.request


def prepare(asset_dir):
    here = Path(__file__).resolve().parent
    manifest = json.loads((here / 'asset_manifest.json').read_text())
    target = Path(asset_dir).resolve()
    target.mkdir(parents=True, exist_ok=True)
    runtime = target / '_decoder'
    version = manifest['decoder']['version']
    pkg = runtime / 'node_modules/meshoptimizer/package.json'
    if not pkg.exists() or json.loads(pkg.read_text())['version'] != version:
        subprocess.run(['npm', 'install', '--prefix', str(runtime), '--no-audit', '--no-fund',
                        'meshoptimizer@' + version], check=True)
    receipt = {'manifest': str(here / 'asset_manifest.json'), 'assets': []}
    for asset in manifest['assets']:
        source = target / asset['source_file']
        if not source.exists() or hashlib.sha256(source.read_bytes()).hexdigest() != asset['sha256']:
            req = urllib.request.Request(asset['download_url'], headers={'User-Agent': 'UphillEnvironmentAssetPreparer/1'})
            with urllib.request.urlopen(req, timeout=60) as response:
                data = response.read()
            if len(data) != asset['bytes'] or hashlib.sha256(data).hexdigest() != asset['sha256']:
                raise ValueError('Downloaded bytes failed pinned identity check: ' + asset['id'])
            temp = source.with_suffix('.download')
            temp.write_bytes(data)
            temp.replace(source)
        decoded = target / asset['decoded_file']
        subprocess.run([os.environ.get('CODEX_PRIMARY_RUNTIME_NODE') or shutil.which('node') or 'node',
                        str(here / 'decode_meshopt.mjs'), str(source), str(decoded), str(runtime)], check=True)
        receipt['assets'].append({'id': asset['id'], 'source_sha256': asset['sha256'],
                                  'decoded_sha256': hashlib.sha256(decoded.read_bytes()).hexdigest(),
                                  'decoded_file': decoded.name})
    (target / 'asset_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    shutil.copy2(here / 'asset_manifest.json', target / 'asset_manifest.json')
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--asset-dir', default='outputs/uphill/assets')
    args = parser.parse_args()
    print(prepare(args.asset_dir))
