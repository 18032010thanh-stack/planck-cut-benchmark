"""Download one GitHub delivery archive before independent content verification.

Only connector-provided temporary URLs are accepted via the JSON argument;
they are never persisted or printed. This transport check does not grant a
complete-video, visual, motion, sound-listening or final PASS.
"""
import argparse
import hashlib
import json
import re
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--item-json', required=True)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--plan', type=Path, required=True)
    args = parser.parse_args()
    item = json.loads(args.item_json)
    plan = json.loads(args.plan.read_text())
    name = item['name']
    assert re.fullmatch(r'dreamhouse-delivery-' + str(int(plan['run_id'])) + r'-\d+', name)
    expected = item['digest'].removeprefix('sha256:')
    assert re.fullmatch('[a-f0-9]{64}', expected)
    assert type(item['size_in_bytes']) is int and item['size_in_bytes'] > 0
    root = args.root.resolve()
    archive = root / 'archives' / (name + '.zip')
    archive.parent.mkdir(parents=True, exist_ok=True)
    if not archive.is_file() or archive.stat().st_size != item['size_in_bytes'] or sha(archive) != expected:
        partial = archive.with_suffix('.zip.partial')
        with urllib.request.urlopen(item['download_url'], timeout=60) as response, partial.open('wb') as stream:
            while True:
                block = response.read(1024 * 1024)
                if not block:
                    break
                stream.write(block)
        assert partial.stat().st_size == item['size_in_bytes'] and sha(partial) == expected, 'Delivery archive identity mismatch'
        partial.replace(archive)
    target = root / name
    with zipfile.ZipFile(archive) as bundle:
        for member in bundle.infolist():
            path = PurePosixPath(member.filename)
            assert not path.is_absolute() and '..' not in path.parts and '\\' not in member.filename
            assert ((member.external_attr >> 16) & 0o170000) != 0o120000, 'Delivery ZIP symlink is forbidden'
        assert bundle.testzip() is None, 'Delivery ZIP CRC failed'
        names = bundle.namelist()
        assert len(names) == len(set(names)), 'Duplicate delivery ZIP member'
        bundle.extractall(target)
    receipts = list(target.rglob('delivery_receipt.json'))
    assert len(receipts) <= 1, 'Ambiguous delivery receipt'
    receipt = json.loads(receipts[0].read_text()) if receipts else None
    if receipt is not None:
        assert receipt['request_id'] == plan['request']['request_id']
        assert receipt['source_id'] == plan['source_id']
    report = {'status': 'ARCHIVE_TRANSPORT_VERIFIED_CONTENT_QA_PENDING',
              'artifact_id': item['id'], 'artifact_name': name,
              'archive_sha256': expected, 'archive_bytes': archive.stat().st_size,
              'zip_crc_verified': True, 'zip_members': len(names),
              'plan_sha256': sha(args.plan), 'run_id': plan['run_id'],
              'commit': plan['git_sha'], 'native_source_id': plan['variant_source_ids']['V2'],
              'delivery_directory': str(receipts[0].parent if receipts else target),
              'delivery_receipt_present': receipt is not None,
              'delivery_type': receipt.get('deliverable_type') if receipt else None,
              'finished_video_declared': bool(receipt and receipt.get('finished_video')),
              'independent_content_verification': 'PENDING', 'actual_visual_qa': 'NOT_ASSIGNED'}
    (target / 'DOWNLOAD_VERIFICATION.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
