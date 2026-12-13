"""Collect explicitly selected native artifacts without newest-file heuristics.

Usage: python production/collect.py --selection selection.json --output collected

The selection is supplied by the coordinator from the pinned request, manifest,
GitHub run response and exact artifact responses. It has this shape:
  request: {path: ..., sha256: ...}
  manifest: {path: ..., sha256: ...}
  run: {id: ..., head_sha: ..., run_attempt: ...}
  artifacts: [{job_id: ..., run_attempt: ..., archive_path: ...,
               metadata: <GitHub artifact object including id/name/digest/workflow_run>}]
  reviewed_dependencies: [<optional independent expected frame entries>]

Input paths are absolute or relative to the selection file. ZIPs are downloaded
separately by explicit artifact ID; this collector never searches or downloads a
latest run. Extracted data stays under artifacts/<artifact-id>. The pinned request
defines every expected scene/frame/pass and the run defines the only allowed
producing commit. Worker expected.json is not used as independent evidence.

For a first canary, pose/camera/state closure receives consistency checks only.
Optional reviewed_dependencies supplies independent closure hashes for reuse or
regression checks. The output labels this distinction and always remains
NOT_REVIEWED. A valid collection does not claim visual acceptance.

Verified partial results are preserved with a missing/error report. CLI exit 2
means incomplete or invalid collection, even when some useful frames were saved.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import stat
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'stage'))
from provenance import (ProvenanceError, canonical_sha256, frame_key,
                        select_records, validate_record)


def require(condition, message):
    if not condition:
        raise ProvenanceError(message)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n',
                         encoding='utf-8')
    temporary.replace(path)


def full_sha(value, label, length=64):
    require(isinstance(value, str) and re.fullmatch(r'[0-9a-f]{' + str(length) + r'}', value),
            label + ' must be a full immutable hash')
    return value


def positive(value, label):
    require(type(value) is int and value > 0, label + ' must be a positive integer')
    return value


def pinned_json(entry, base, label):
    path = Path(entry['path'])
    if not path.is_absolute():
        path = base / path
    require(sha(path) == full_sha(entry['sha256'], label + ' hash'), label + ' byte hash mismatch')
    return read(path)


def unpack_verified(archive, digest, target):
    require(sha(archive) == digest, 'GitHub artifact ZIP digest mismatch')
    marker = target / '.archive-sha256'
    if target.exists():
        require(not target.is_symlink() and marker.is_file() and not marker.is_symlink()
                and marker.read_text().strip() == digest,
                'Existing artifact directory has a different or missing ZIP identity')
        # Verify cached metadata as well as image bytes against the immutable ZIP.
        # Otherwise a stale receipt and stale PNG could agree with each other.
        expected_files = set()
        with zipfile.ZipFile(archive) as bundle:
            for info in bundle.infolist():
                name = PurePosixPath(info.filename)
                require(not name.is_absolute() and '..' not in name.parts and '\\' not in info.filename,
                        'Unsafe cached artifact ZIP path')
                require(not stat.S_ISLNK(info.external_attr >> 16), 'Artifact ZIP contains a symlink')
                if info.is_dir():
                    continue
                normalized = name.as_posix()
                require(normalized not in expected_files, 'Duplicate cached artifact ZIP entry')
                expected_files.add(normalized)
                cached = target.joinpath(*name.parts)
                require(cached.resolve().is_relative_to(target.resolve()) and cached.is_file()
                        and not cached.is_symlink(), 'Missing or unsafe cached artifact file')
                with bundle.open(info) as source:
                    expected_hash = hashlib.file_digest(source, 'sha256').hexdigest()
                require(sha(cached) == expected_hash, 'Cached artifact bytes differ from the immutable ZIP')
        actual_files = {p.relative_to(target).as_posix() for p in target.rglob('*') if p.is_file()}
        require(actual_files == expected_files | {'.archive-sha256'}, 'Unexpected cached artifact files')
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=target.name + '.tmp-', dir=target.parent))
    try:
        with zipfile.ZipFile(archive) as bundle:
            seen = set()
            for info in bundle.infolist():
                name = PurePosixPath(info.filename)
                require(not name.is_absolute() and '..' not in name.parts and '\\' not in info.filename,
                        'Unsafe artifact ZIP path')
                normalized = name.as_posix()
                require(normalized not in seen, 'Duplicate artifact ZIP entry')
                seen.add(normalized)
                require(not stat.S_ISLNK(info.external_attr >> 16), 'Artifact ZIP contains a symlink')
                destination = temporary.joinpath(*name.parts)
                require(destination.resolve().is_relative_to(temporary.resolve()), 'Escaping ZIP entry')
                if info.is_dir():
                    destination.mkdir(parents=True, exist_ok=True)
                    continue
                destination.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(info) as source, destination.open('wb') as out:
                    shutil.copyfileobj(source, out)
        (temporary / '.archive-sha256').write_text(digest + '\n')
        temporary.rename(target)
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)


def collect(selection_path, output):
    selection_path = Path(selection_path).resolve()
    selection = read(selection_path)
    base = selection_path.parent
    request = pinned_json(selection['request'], base, 'request')
    manifest = pinned_json(selection['manifest'], base, 'manifest')
    run = selection['run']
    run_id = positive(run['id'], 'run id')
    source_commit = full_sha(run['head_sha'], 'run source commit', 40)
    maximum_attempt = positive(run['run_attempt'], 'latest run attempt')
    require(request.get('authorized') is True, 'Request was not authorized')
    require(isinstance(request.get('jobs'), list) and request['jobs'], 'Missing request jobs')
    expected_scope = {}
    jobs = {}
    for job in request['jobs']:
        require(job['id'] not in jobs, 'Duplicate request job id')
        jobs[job['id']] = job
        require(job['scene'] in manifest, 'Unknown requested scene')
        mode = job.get('mode', 'integrated')
        require(mode in ('integrated', 'foreground', 'background', 'matte'), 'Unknown requested pass')
        frames = job['frames']
        require(isinstance(frames, list) and frames and all(type(f) is int for f in frames)
                and frames == sorted(set(frames)), 'Invalid request frame list')
        start, end = manifest[job['scene']]['frames']
        if job['scene'] == 'S08':
            start = 141
        for frame in frames:
            require(start <= frame <= end, 'Requested frame is outside its scene')
            key = frame_key(dict(scene=job['scene'], frame=frame, **{'pass': mode}))
            require(key not in expected_scope, 'Duplicate request scene/frame/pass')
            expected_scope[key] = job['id']
    reviewed = {}
    for entry in selection.get('reviewed_dependencies', []):
        key = frame_key(entry)
        require(key in expected_scope and key not in reviewed, 'Unknown or duplicate reviewed dependency key')
        full_sha(entry['dependency_sha256'], 'reviewed dependency hash')
        reviewed[key] = entry
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    write(output / 'selection.json', selection)
    selected_artifacts = set()
    selected_jobs = set()
    frames = {}
    errors = []
    artifact_results = []
    for entry in selection['artifacts']:
        artifact_id = None
        try:
            job_id = entry['job_id']
            require(job_id in jobs and job_id not in selected_jobs, 'Unknown or multiply selected job')
            selected_jobs.add(job_id)
            job = jobs[job_id]
            attempt = positive(entry['run_attempt'], 'selected artifact attempt')
            require(attempt <= maximum_attempt, 'Artifact claims an unobserved future attempt')
            metadata = entry['metadata']
            artifact_id = positive(metadata['id'], 'artifact id')
            require(artifact_id not in selected_artifacts, 'Artifact ID selected more than once')
            selected_artifacts.add(artifact_id)
            require(metadata['name'] == f'native-master-{run_id}-{job_id}-{attempt}',
                    'Artifact name does not match exact run/job/attempt')
            require(metadata['workflow_run']['id'] == run_id
                    and metadata['workflow_run']['head_sha'] == source_commit,
                    'Artifact belongs to a different run or source commit')
            digest = metadata['digest']
            require(isinstance(digest, str) and digest.startswith('sha256:'),
                    'An authoritative GitHub artifact SHA-256 digest is required')
            digest = full_sha(digest[7:], 'artifact ZIP digest')
            archive = Path(entry['archive_path'])
            if not archive.is_absolute():
                archive = base / archive
            folder = output / 'artifacts' / str(artifact_id)
            unpack_verified(archive, digest, folder)
            header = read(folder / 'metadata/job.json')
            require(header['source_commit'] == source_commit, 'Worker job source commit mismatch')
            require(header['request'] == request['id'], 'Worker request id mismatch')
            require(header['request_sha256'] == selection['request']['sha256'],
                    'Worker did not read the independently pinned request bytes')
            require(header['job'] == job, 'Worker job scope differs from pinned request')
            scene_info = manifest[job['scene']]
            environment = header['environment']
            require(environment['id'] == scene_info['pack']
                    and environment['workflow_run']['id'] == scene_info['run'],
                    'Worker loaded a different environment artifact')
            first, last = scene_info['frames']
            if job['scene'] == 'S08':
                first = 141
            require(header['full_shot_authoring'] == [first, last], 'Full-shot preparation range mismatch')
            receipt_path = folder / 'metadata/receipts.json'
            receipts = read(receipt_path) if receipt_path.is_file() else []
            require(isinstance(receipts, list), 'Receipts must be an explicit list')
            expected_entries = []
            valid_receipts = []
            job_keys = {key for key, owner in expected_scope.items() if owner == job_id}
            for receipt in receipts:
                key = frame_key(receipt)
                require(key in job_keys, 'Worker produced a frame/pass outside its exact job scope')
                expected = dict(scene=key[0], frame=key[1], **{'pass': key[2]},
                                dependency_sha256=receipt['dependency_sha256'],
                                source_allowlist=[source_commit], run_id=run_id, run_attempt=attempt,
                                scene_source='artifact', archive_commit=None,
                                artifact_id=scene_info['pack'], scene_sha256=scene_info['sha'],
                                environment_commit=environment['workflow_run']['head_sha'])
                if key in reviewed:
                    # This is the only independent expected closure. The worker's
                    # expected.json never supplies it.
                    expected['dependency_sha256'] = reviewed[key]['dependency_sha256']
                    if 'source_allowlist' in reviewed[key]:
                        expected['source_allowlist'] = reviewed[key]['source_allowlist']
                checked = validate_record(receipt, expected, folder)
                valid_receipts.append(checked)
                expected_entries.append(expected)
            # Duplicate worker rows are accepted only for identical bytes and closure.
            unique_expected = {frame_key(e): e for e in expected_entries}
            chosen = select_records(valid_receipts, unique_expected) if valid_receipts else {}
            for key, receipt in chosen.items():
                require(key not in frames, 'Two selected artifacts claim the same frame/pass')
                frames[key] = dict(artifact_id=artifact_id, job_id=job_id,
                                   file=(Path('artifacts') / str(artifact_id) / receipt['path']).as_posix(),
                                   receipt=receipt,
                                   dependency_validation=('independent_expected_hash' if key in reviewed
                                                          else 'receipt_consistency_only'))
            missing = sorted(job_keys.difference(chosen))
            artifact_results.append(dict(artifact_id=artifact_id, job_id=job_id,
                                         archive_sha256=digest, verified_frames=len(chosen),
                                         missing_keys=missing))
        except (KeyError, TypeError, OSError, ValueError) as error:
            errors.append(dict(artifact_id=artifact_id, job_id=entry.get('job_id'),
                               error=f'{type(error).__name__}: {error}'))
    missing = sorted(set(expected_scope).difference(frames))
    report = dict(schema='dream-house.collection/v1', request_id=request['id'],
                  request_sha256=selection['request']['sha256'],
                  manifest_sha256=selection['manifest']['sha256'],
                  source_commit=source_commit, run_id=run_id,
                  complete=not missing and not errors, visual_gate='NOT_REVIEWED',
                  expected_positions=len(expected_scope), verified_positions=len(frames),
                  missing_keys=missing, artifacts=artifact_results, errors=errors,
                  frames=[frames[key] for key in sorted(frames)],
                  dependency_note='Only supplied reviewed_dependencies are independent expected closures; '
                                  'first-canary closures have consistency checks, not visual approval.')
    report['collection_sha256'] = canonical_sha256(report)
    write(output / 'collection.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selection', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    report = collect(args.selection, args.output)
    print(json.dumps({key: report[key] for key in ('complete', 'expected_positions',
                                                  'verified_positions', 'missing_keys', 'errors')}, indent=2))
    raise SystemExit(0 if report['complete'] else 2)


if __name__ == '__main__':
    main()
