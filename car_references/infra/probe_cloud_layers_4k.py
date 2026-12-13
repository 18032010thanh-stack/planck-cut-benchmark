#!/usr/bin/env python3
"""Fetch one specified higher-resolution CC0 source and establish its SHA256.

This acquisition is evidence, not a manifest approval or a rendered image.
The production asset lock is changed only after the receipt is reviewed.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import re
import urllib.request


URL = 'https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/cloud_layers_4k.hdr'
EXPECTED_BYTES = 27763254
EXPECTED_MD5 = 'c93c30e5984e723157c411f32fc9c3e5'


def main():
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('This bounded acquisition probe is scheduled on GitHub')
    root = Path(__file__).resolve().parents[2]
    request = json.loads((root/'car_references/native_audit_request.json').read_text())
    if request.get('asset_probe') == 'retain_verified_R12N_cloud_layers_4k':
        source = root/'car_references/qa/native_r12n/cloud_layers_4k_receipt.json'
        receipt = json.loads(source.read_text())
        if (receipt['run_id'] != '49179572027' or receipt['official_bytes'] != EXPECTED_BYTES or
                receipt['official_MD5'] != EXPECTED_MD5 or receipt['measured_sha256'] !=
                '1c2433a73ea245e376f0f57471938c3f2a713c3a6101ef962fa6022389ee7e6f'):
            raise RuntimeError('Retained previously verified asset identity differs')
        folder=root/'car_native_audit/assets';folder.mkdir(parents=True,exist_ok=True)
        (folder/'retained_asset_evidence.json').write_text(json.dumps({
            'status':'PREVIOUS_GITHUB_ASSET_VERIFICATION_RETAINED_NO_REDUNDANT_DOWNLOAD',
            'source_receipt_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'source_receipt':receipt,'current_run_id':os.environ['GITHUB_RUN_ID'],
            'downloaded_in_current_run':False},indent=2)+'\n')
        print('Retained exact verified CloudLayers4K evidence; no second asset download')
        return
    if request.get('asset_probe') != 'cloud_layers_4k_official_CC0':
        raise RuntimeError('No explicit matching asset-resolution request')
    folder = root/'car_native_audit/assets';folder.mkdir(parents=True, exist_ok=True)
    target = folder/'cloud_layers_4k.hdr'
    fetch = urllib.request.Request(URL, headers={'User-Agent': 'CAR-References-production-asset-verification/1.0'})
    temporary = target.with_suffix('.partial')
    sha = hashlib.sha256();md5 = hashlib.md5();count = 0
    with urllib.request.urlopen(fetch, timeout=120) as response, temporary.open('wb') as output:
        while True:
            block = response.read(1024*1024)
            if not block:
                break
            count += len(block)
            if count > EXPECTED_BYTES:
                raise RuntimeError('Unexpected asset size; refusing unbounded download')
            output.write(block);sha.update(block);md5.update(block)
    if count != EXPECTED_BYTES or md5.hexdigest() != EXPECTED_MD5:
        raise RuntimeError('Downloaded HDR differs from the official file metadata')
    with temporary.open('rb') as stream:
        header = stream.read(4096)
    if not header.startswith((b'#?RADIANCE', b'#?RGBE')):
        raise RuntimeError('Expected a Radiance HDR asset')
    dimensions = re.search(rb'(?:\r?\n)([+-])Y\s+(\d+)\s+([+-])X\s+(\d+)(?:\r?\n)', header)
    if not dimensions or (int(dimensions[4]), int(dimensions[2])) != (4096, 2048):
        raise RuntimeError('Expected4096x2048 equirectangular source')
    temporary.replace(target)
    receipt = {'schema': 'CAR_SINGLE_CC0_ASSET_RESOLUTION_PROBE_01',
               'source_url': URL, 'source_page': 'https://polyhaven.com/a/cloud_layers',
               'license': 'CC0-1.0', 'license_page': 'https://polyhaven.com/license',
               'author': 'Greg Zaal', 'redistribution': True,
               'official_bytes': EXPECTED_BYTES, 'official_MD5': EXPECTED_MD5,
               'measured_sha256': sha.hexdigest(), 'dimensions': [4096, 2048],
               'file': target.name, 'git_sha': os.environ['GITHUB_SHA'],
               'run_id': os.environ['GITHUB_RUN_ID'],
               'purpose': 'Higher-resolution version of existing verified Cloud Layers, only if angular detail requires it; no new unrelated sky collection.',
               'production_manifest_changed': False, 'native_render_or_visual_pass': False}
    (folder/'cloud_layers_4k_receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    (folder/'CREDITS.md').write_text('# Cloud Layers\n\nGreg Zaal / Poly Haven. CC0-1.0.\n\nSource: https://polyhaven.com/a/cloud_layers\n\nLicense and redistribution statement: https://polyhaven.com/license\n\nThe source file is acquired for native reconstructed sky detail. It contains no reference-video image. This is a resolution probe, not an approved final texture assignment.\n')
    print(json.dumps({'asset': target.name, 'bytes': count, 'sha256': sha.hexdigest(), 'license': 'CC0-1.0'}))


if __name__ == '__main__':
    main()
