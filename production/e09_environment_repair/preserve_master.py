#!/usr/bin/env python3
"""Recreate the already-reviewed E09 master from one pinned assembly artifact."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from uphill.assemble_run import api, sha

ARTIFACT = dict(id=16765145592, run_id=49307678505, attempt=1,
                zip_sha256='e082a319db56e4d39bb7ba0b42aaa8b390ed3ef3959459e37fd4b7f1eccaf1f9')
MEMBERS = {'CAMERA_REPLACEMENT_PROVENANCE.json', 'ENCODED_STREAMS.json',
           'ENVIRONMENT_CANDIDATE.json', 'UPHILL_ENVIRONMENT_CANDIDATE_SOURCE.zip',
           'UPHILL_ENVIRONMENT_REVIEW.json', 'UPHILL_ENVIRONMENT_REVIEW.mp4'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def extract(archive, target):
    """Only the six observed flat members can be written, without overwrite."""
    target.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(archive) as z:
        entries = z.infolist()
        require(len(entries) == len(MEMBERS) and {x.filename for x in entries} == MEMBERS,
                'Unexpected or duplicate assembly ZIP members')
        for item in entries:
            require(not item.is_dir() and ((item.external_attr >> 16) & 0o170000) in (0, 0o100000),
                    'Non-regular assembly ZIP member')
            with z.open(item) as src, (target/item.filename).open('xb') as dst:
                shutil.copyfileobj(src, dst, length=1024*1024)


def verify_master(path, release):
    require(path.stat().st_size == release['zip_bytes'] and sha(path) == release['zip_sha256'],
            'Recreated master ZIP differs from the released bytes')
    with zipfile.ZipFile(path) as z:
        m = json.loads(z.read('MANIFEST.json'))
        require(m['status'] == release['status'] and m['identity'] == release['identity']
                and m['actor_free'] is True and m['reference_pixels_included'] is False
                and m['review_sha256'] == release['review_sha256']
                and m['audio']['status'] == 'audio_not_auditioned', 'Master identity/review differs')
        content_sha = hashlib.sha256(json.dumps(m['files'], sort_keys=True, separators=(',', ':'),
                                               ensure_ascii=True, allow_nan=False).encode()).hexdigest()
        require(content_sha == m['content_sha256'] == release['content_sha256'],
                'Master content digest differs from the release')
        for row in m['files']:
            data = z.read(row['path'])
            require(len(data) == row['bytes'] and hashlib.sha256(data).hexdigest() == row['sha256'],
                    'Master member checksum mismatch: '+row['path'])
    require(path.with_name(path.name+'.sha256').read_text() == release['zip_sha256']+'  '+path.name+'\n',
            'Master checksum sidecar differs')


def main():
    require(os.environ.get('GITHUB_ACTIONS') == 'true', 'Preservation job runs only in GitHub Actions')
    require(os.environ.get('GITHUB_REPOSITORY') == '18032010thanh-stack/planck-cut-benchmark',
            'Unexpected repository')
    require(os.environ.get('GITHUB_REF') == 'refs/heads/pip-uphill-environment-20261214',
            'Unexpected preservation branch')
    release_path = HERE/'ENVIRONMENT_MASTER_RELEASE.json'
    review_path = HERE/'whole_film_review/WHOLE_FILM_REVIEW.json'
    release, review = read(release_path), read(review_path)
    require(release['schema'] == 'uphill.environment-frozen-release/v1'
            and release['status'] == 'FROZEN_AFTER_ACTUAL_FILM_REVIEW'
            and release['source_assembly_artifact'] == ARTIFACT
            and release['native_scene_actor_free'] is True, 'Unexpected release contract')
    require(sha(review_path) == release['review_sha256'] and review['status'] == 'PASS'
            and all(review.get(k) == v for k, v in release['identity'].items()),
            'Actual committed review differs from the release')
    identity = release['identity']
    require((identity['run_id'], identity['run_attempt']) == (ARTIFACT['run_id'], ARTIFACT['attempt']),
            'Release/assembly run pairing differs')
    meta = api('/actions/artifacts/'+str(ARTIFACT['id']))
    run = api(f"/actions/runs/{ARTIFACT['run_id']}/attempts/{ARTIFACT['attempt']}")
    name = f"uphill-environment-e09-assembly-{ARTIFACT['run_id']}-{ARTIFACT['attempt']}"
    require(meta['id'] == ARTIFACT['id'] and meta['name'] == name and meta['expired'] is False
            and meta['digest'] == 'sha256:'+ARTIFACT['zip_sha256']
            and meta['workflow_run']['id'] == ARTIFACT['run_id']
            and meta['workflow_run']['head_sha'] == identity['collector_workflow_commit'],
            'Assembly artifact metadata differs from the pinned producer')
    require(run['id'] == ARTIFACT['run_id'] and run['run_attempt'] == ARTIFACT['attempt']
            and run['status'] == 'completed' and run['conclusion'] == 'success'
            and run['head_sha'] == identity['collector_workflow_commit']
            and run['head_branch'] == 'pip-uphill-environment-20261214'
            and run['repository']['full_name'] == os.environ['GITHUB_REPOSITORY']
            and run['repository']['private'] is False,
            'Producing assembly run/repository/attempt differs or did not succeed')
    work = ROOT/'environment-master-preservation'
    work.mkdir(exist_ok=False)
    archive = work/'assembly.zip'
    api('/actions/artifacts/'+str(ARTIFACT['id'])+'/zip', archive)
    require(archive.stat().st_size == meta['size_in_bytes'] and sha(archive) == ARTIFACT['zip_sha256'],
            'Assembly artifact ZIP checksum/size mismatch')
    inputs = work/'assembly'
    extract(archive, inputs)
    output = work/'release'
    output.mkdir()
    master = output/'ENVIRONMENT_MASTER.zip'
    subprocess.run([sys.executable, str(HERE/'plumbing/freeze_environment.py'),
                    '--candidate', str(inputs/'ENVIRONMENT_CANDIDATE.json'),
                    '--source-zip', str(inputs/'UPHILL_ENVIRONMENT_CANDIDATE_SOURCE.zip'),
                    '--video', str(inputs/'UPHILL_ENVIRONMENT_REVIEW.mp4'),
                    '--assembled', str(inputs/'UPHILL_ENVIRONMENT_REVIEW.json'),
                    '--review', str(review_path), '--output', str(master)], check=True)
    verify_master(master, release)
    print(json.dumps(dict(status='VERIFIED_EXISTING_MASTER', zip_sha256=sha(master),
                          content_sha256=release['content_sha256'], source_artifact=ARTIFACT['id'],
                          render_performed=False, audio_status='audio_not_auditioned')))


if __name__ == '__main__':
    main()
