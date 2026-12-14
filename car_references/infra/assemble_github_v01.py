#!/usr/bin/env python3
"""Verify full V01 native artifacts and create a silent GitHub intermediate.

Uses the existing strict assembler's immutable-plan, frame, actor and timeline
checks. It never accepts private reference media or labels a silent actor
intermediate as a final video. Original audio is muxed locally afterward.
"""
from __future__ import annotations
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile

import assemble_video as strict
from character_activation import verify_assembly_actor_mode

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = 'V01_GITHUB_FULL_SILENT_INTERMEDIATE_R01'
STATUS = 'TECHNICAL_PASS_SILENT_INTERMEDIATE_NOT_FINAL'
FRAME_COUNT = 623
CRF = 12
BLENDER_ARCHIVE = '4da1c956673c0485e63054e563ee69198cc8f80d8157dd7592dffc8a6a5592e6'
BLENDER_BINARY = '23fa8e83d8152f11246d7172819baa5a00e8e1e706dbc204cc85912db3f368c4'
RECEIPT_FILES = ('job_receipt.json', 'frame_records.json', 'noble_runtime.json',
                 'noble_runtime_binding.json', 'direct_plan.json')


def validate_full_request(request):
    if (request.get('stage') not in ('env_full', 'final')
            or request.get('frames') != list(range(FRAME_COUNT))
            or any(type(frame) is not int for frame in request.get('frames', []))
            or request.get('save_blend') is not True
            or request.get('audit_mode') or request.get('native_shot_overrides')
            or request.get('component_probe_frames')
            or any(value for key, value in request.items() if key.endswith('_diagnostic_frames'))):
        raise ValueError('GitHub assembly accepts only complete saved ordinary V01 env_full/final0..622 plans')
    if (request.get('width'), request.get('height')) != (1080, 1920):
        raise ValueError('Full V01 delivery requires native1080x1920 frames')
    if request.get('stage') == 'final' and not request.get('character_activation'):
        raise ValueError('A final-stage silent intermediate still requires the verified actor activation')
    return True


def sha(path):
    return strict.sha(Path(path))


def safe_extract(archive, destination):
    destination = Path(destination)
    if destination.exists() and any(destination.iterdir()):
        raise ValueError('Artifact destination is not empty')
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as zipped:
        names = set()
        for member in zipped.infolist():
            path = Path(member.filename)
            if (path.is_absolute() or '..' in path.parts or '\\' in member.filename
                    or (destination/path).resolve() in names or stat.S_ISLNK(member.external_attr >> 16)
                    or not (destination/path).resolve().is_relative_to(destination.resolve())):
                raise ValueError('Unsafe or duplicate artifact member')
            names.add((destination/path).resolve())
        if zipped.testzip() is not None:
            raise ValueError('GitHub artifact ZIP CRC failed')
        zipped.extractall(destination)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class GitHubArtifacts:
    """Read only this run's metadata; never forward the token to blob storage."""
    def __init__(self, repository, run_id, attempt, token):
        if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repository):
            raise ValueError('Invalid repository identity')
        if any(not re.fullmatch(r'[1-9][0-9]*', str(value)) for value in (run_id, attempt)):
            raise ValueError('Missing GitHub run/attempt identity')
        if not token:
            raise ValueError('Read-only artifact token is missing')
        self.base = 'https://api.github.com/repos/'+repository
        self.run_id, self.attempt = str(run_id), str(attempt)
        self.headers = {'Authorization': 'Bearer '+token, 'Accept': 'application/vnd.github+json',
                        'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'car-v01-native-assembly'}
        self.opener = urllib.request.build_opener(NoRedirect)

    def request(self, suffix):
        if not suffix.startswith('/') or suffix.startswith('//'):
            raise ValueError('Artifact API path must be local to this repository')
        return self.opener.open(urllib.request.Request(self.base+suffix, headers=self.headers), timeout=90)

    def list(self):
        output = []
        for page in range(1, 101):
            with self.request('/actions/runs/'+self.run_id+'/artifacts?per_page=100&page='+str(page)) as response:
                data = json.load(response)
            output.extend(data['artifacts'])
            if len(data['artifacts']) < 100:
                return output
        raise RuntimeError('Unexpectedly large artifact pagination')

    def download(self, artifact, destination):
        if (artifact.get('expired') or not re.fullmatch(r'sha256:[0-9a-f]{64}', artifact.get('digest', ''))
                or not isinstance(artifact.get('size_in_bytes'), int)):
            raise ValueError('Artifact is expired or lacks exact digest/size')
        try:
            response = self.request('/actions/artifacts/'+str(artifact['id'])+'/zip')
        except urllib.error.HTTPError as error:
            if error.code != 302:
                raise
            location = error.headers.get('Location', '')
            if urllib.parse.urlsplit(location).scheme != 'https':
                raise ValueError('Artifact download did not redirect to HTTPS')
            # This request intentionally has no Authorization header.
            response = urllib.request.urlopen(location, timeout=90)
        archive = Path(destination).with_suffix('.download.zip')
        archive.parent.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256(); size = 0
        try:
            with response, archive.open('wb') as stream:
                while block := response.read(1024*1024):
                    size += len(block); digest.update(block); stream.write(block)
            if size != artifact['size_in_bytes'] or 'sha256:'+digest.hexdigest() != artifact['digest']:
                raise ValueError('GitHub artifact archive size/digest mismatch')
            safe_extract(archive, destination)
        finally:
            archive.unlink(missing_ok=True)
        return {key: artifact[key] for key in ('id', 'name', 'digest', 'size_in_bytes', 'expires_at')}


def verify_runtime_binding(directory, plan, plan_path, run_id, attempt, job, request_sha, workflow_sha):
    directory = Path(directory)
    data = {name: json.loads((directory/name).read_text()) for name in RECEIPT_FILES}
    job_receipt, records = data['job_receipt.json'], data['frame_records.json']
    runtime, binding, direct = (data[name] for name in ('noble_runtime.json', 'noble_runtime_binding.json', 'direct_plan.json'))
    for record in (job_receipt, runtime, binding, direct):
        if (record.get('git_sha') != plan['git_sha'] or record.get('plan_id') != plan['plan_id']
                or str(record.get('run_id')) != str(run_id) or str(record.get('run_attempt')) != str(attempt)):
            raise ValueError('Native artifact identity differs from this run/plan/attempt/source')
    if (job_receipt.get('id') != job['id'] or runtime.get('job_id') != job['id']
            or binding.get('job_id') != job['id'] or direct.get('selected_job', {}).get('id') != job['id']
            or job_receipt.get('status') != 'TECHNICAL_PASS_VISUAL_AND_MOTION_NOT_REVIEWED'
            or job_receipt.get('blender_exit_code') != 0 or job_receipt.get('missing_frames') != []
            or job_receipt.get('expected_frames') != job['frames'] or runtime.get('expected_frames') != job['frames']
            or binding.get('status') != 'NATIVE_TECHNICAL_PASS_RUNTIME_BOUND_NOT_VISUAL_OR_MOTION_PASS'
            or binding.get('native_step_outcome') != 'success'
            or runtime.get('status') != 'NOBLE_RUNTIME_READY_NATIVE_RESULT_PENDING'
            or runtime.get('blender_archive_sha256') != BLENDER_ARCHIVE
            or runtime.get('blender_binary_sha256') != BLENDER_BINARY
            or runtime.get('plan_file_sha256') != sha(plan_path)
            or direct.get('request_sha256') != request_sha or direct.get('workflow_sha256') != workflow_sha):
        raise ValueError('Native result, runtime, pinned Blender or direct-plan workflow binding failed')
    for field, name in (('runtime_sha256', 'noble_runtime.json'), ('job_receipt_sha256', 'job_receipt.json'),
                        ('frame_records_sha256', 'frame_records.json')):
        if binding.get(field) != sha(directory/name):
            raise ValueError('Native runtime-bound receipt bytes changed: '+name)
    if ([row.get('frame_zero_based') for row in records] != job['frames']
            or [row.get('frame_zero_based') for row in job_receipt['frames']] != job['frames']):
        raise ValueError('Native frame records differ from the successful job coverage')
    # Job summaries intentionally omit builder_metadata and scene_snapshot;
    # both complete files remain independently bound by the runtime receipt.
    fields = ('frame_zero_based', 'file', 'sha256', 'bytes', 'width', 'height', 'samples', 'fps')
    for record, summary in zip(records, job_receipt['frames']):
        if any(record.get(key) != summary.get(key) for key in fields):
            raise ValueError('Native frame bytes/profile differ from the successful job summary')
    return {'job_id': job['id'], 'frames': job['frames'], 'run_id': str(run_id), 'run_attempt': str(attempt),
            'file_sha256': {name: sha(directory/name) for name in RECEIPT_FILES}}


def frame_set_hash(records):
    return hashlib.sha256(json.dumps([{'frame': row['frame_zero_based'], 'sha256': row['sha256']} for row in records],
                                     sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def contact_sheet(sequence, destination):
    selected = list(range(0, FRAME_COUNT, 24))
    expression = '+'.join('eq(n\\,'+str(frame)+')' for frame in selected)
    filters = "select='"+expression+"',scale=180:320:flags=lanczos,setsar=1,tile=7x4:padding=4:margin=4"
    strict.command(['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-start_number', '0',
                    '-i', str(sequence/'frame_%06d.png'), '-vf', filters, '-frames:v', '1', '-q:v', '2', str(destination)])
    return {'file': destination.name, 'sha256': sha(destination), 'source_frames': selected,
            'use': 'NATIVE_CONTACT_SHEET_ONLY_NOT_FULL_MOTION_REVIEW'}


def assemble(request_path, work, output):
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Artifact collection and native full assembly run on GitHub only')
    request_path = Path(request_path).resolve(); request = json.loads(request_path.read_text())
    validate_full_request(request)
    expected_sha = os.environ.get('GITHUB_SHA', '')
    if not re.fullmatch(r'[0-9a-f]{40}', expected_sha):
        raise ValueError('Missing GitHub source SHA')
    if subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() != expected_sha:
        raise ValueError('Assembly checkout differs from the native run')
    if sha(request_path) != os.environ.get('CAR_DIRECT_REQUEST_SHA256'):
        raise ValueError('Assembly request differs from the direct workflow binding')
    output = Path(output); work = Path(work)
    if any(path.exists() and any(path.iterdir()) for path in (output, work)):
        raise ValueError('Assembly outputs/work directory must be fresh')
    output.mkdir(parents=True, exist_ok=True); work.mkdir(parents=True, exist_ok=True)
    api = GitHubArtifacts(os.environ['GITHUB_REPOSITORY'], os.environ['GITHUB_RUN_ID'],
                          os.environ['GITHUB_RUN_ATTEMPT'], os.environ.get('CAR_ASSEMBLY_TOKEN'))
    artifacts = api.list()
    prefix = 'car-direct-plan-'+api.run_id+'-'+api.attempt+'-'
    plans = sorted([row for row in artifacts if row['name'].startswith(prefix)], key=lambda row: row['name'])
    if not plans:
        raise ValueError('This exact run/attempt has no native plans')
    artifact_records = [api.download(plans[0], work/'first_plan')]
    plan_path = work/'first_plan'/'car_render_plan.json'
    plan = strict.load_plan(plan_path); validate_full_request(plan['request'])
    from plan import validate_request
    if plan['git_sha'] != expected_sha or plan['request'] != validate_request(request):
        raise ValueError('Native immutable plan differs from current source/request')
    kind = 'final' if request['stage'] == 'final' else 'environment'
    activation = verify_assembly_actor_mode(plan, kind)
    for name in ('car_references/infra/assemble_video.py', 'car_references/infra/assemble_github_v01.py',
                 'car_references/infra/character_activation.py'):
        if plan['source_hashes'].get(name) != sha(ROOT/name):
            raise ValueError('Assembler or actor verifier is not bound to the native plan')
    names = {}
    for artifact in artifacts:
        names.setdefault(artifact['name'], []).append(artifact)
    expected_plan_names = {prefix+job['id'] for job in plan['jobs']}
    if {row['name'] for row in plans} != expected_plan_names:
        raise ValueError('Native plan artifacts do not cover exactly the complete matrix')
    receipt_directories = []; runtime_proofs = []
    workflow_sha = sha(ROOT/'.github/workflows/car-references-direct.yml')
    for job in plan['jobs']:
        for kind_name in ('direct-plan', 'receipts', 'frames'):
            name = 'car-'+kind_name+'-'+api.run_id+'-'+api.attempt+'-'+job['id']
            if len(names.get(name, [])) != 1:
                raise ValueError('Missing or ambiguous exact native artifact: '+name)
            artifact = names[name][0]
            if artifact.get('workflow_run', {}).get('head_sha') != expected_sha:
                raise ValueError('Native artifact belongs to a different source commit')
            if artifact['id'] == plans[0]['id']:
                destination = work/'first_plan'
            else:
                destination = work/kind_name/job['id']
                artifact_records.append(api.download(artifact, destination))
            if kind_name == 'direct-plan' and (destination/'car_render_plan.json').read_bytes() != plan_path.read_bytes():
                raise ValueError('Matrix jobs did not share identical immutable plan bytes')
            if kind_name == 'receipts':
                receipt_directories.append(destination)
                runtime_proofs.append(verify_runtime_binding(destination, plan, plan_path, api.run_id, api.attempt,
                                                             job, sha(request_path), workflow_sha))
    records, sources, images = strict.verify_inputs(plan, strict.receipt_paths(receipt_directories), work/'frames')
    sequence = work/'sequence'; sequence.mkdir()
    for frame, image in images.items():
        (sequence/f'frame_{frame:06d}.png').symlink_to(image)
    video = output/'VIDEO_01_SILENT_INTERMEDIATE.mp4'
    strict.encode_video(sequence, video, None, CRF)
    metadata = strict.verify_timeline(video, request['width'], request['height'])
    if strict.audio_stream(metadata) is not None:
        raise ValueError('Private/unexpected audio appeared in the GitHub intermediate')
    sheet = contact_sheet(sequence, output/'VIDEO_01_CONTACT_SHEET.jpg')
    bundle = output/'VIDEO_01_IMMUTABLE_RECEIPTS.zip'
    with zipfile.ZipFile(bundle, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zipped:
        zipped.write(plan_path, 'car_render_plan.json')
        for directory in receipt_directories:
            for name in RECEIPT_FILES:
                zipped.write(directory/name, directory.name+'/'+name)
    manifest = {'schema': SCHEMA, 'status': STATUS, 'stage': request['stage'],
                'native_kind': kind, 'final_video_pass': False,
                'plan_id': plan['plan_id'], 'git_sha': plan['git_sha'],
                'run_id': api.run_id, 'run_attempt': api.attempt,
                'repository': os.environ['GITHUB_REPOSITORY'],
                'request_sha256': sha(request_path), 'workflow_sha256': workflow_sha,
                'plan_file_sha256': sha(plan_path), 'assembler_sha256': sha(Path(__file__)),
                'strict_assembler_sha256': sha(Path(strict.__file__)),
                'verified_actor_activation': activation,
                'source_artifacts': artifact_records, 'runtime_bindings': runtime_proofs,
                'frame_set_sha256': frame_set_hash(records),
                'frame_sources': [{key: row[key] for key in ('frame_zero_based', 'file', 'sha256', 'bytes',
                                                           'width', 'height', 'samples', 'fps', 'job_id',
                                                           'run_id', 'run_attempt')} for row in records],
                'immutable_receipts': {'file': bundle.name, 'sha256': sha(bundle), 'bytes': bundle.stat().st_size},
                'video': strict.output_summary(video, metadata), 'contact_sheet': sheet,
                'encoding': {'codec': 'libx264', 'crf': CRF, 'pixel_format': 'yuv420p',
                             'fps': 24, 'interpolation': False, 'compression_visual_qa': 'NOT_REVIEWED'},
                'assembly_runtime': {'python_version': platform.python_version(),
                                     'ffmpeg_version': strict.command(['ffmpeg', '-hide_banner', '-version']).splitlines()[0],
                                     'ffmpeg_binary_sha256': sha(shutil.which('ffmpeg')),
                                     'ffprobe_binary_sha256': sha(shutil.which('ffprobe'))},
                'private_reference_media_input': False, 'audio': {'status': 'PRIVATE_LOCAL_MUX_PENDING'},
                'visual_pass': False, 'motion_pass': False, 'full_video_qa_rounds': 0,
                'completed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    manifest_path = output/'VIDEO_01_SILENT_INTERMEDIATE.receipt.json'
    manifest_path.write_text(json.dumps(manifest, indent=2)+'\n')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-request', type=Path)
    parser.add_argument('--request', type=Path)
    parser.add_argument('--work-dir', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.check_request:
        validate_full_request(json.loads(args.check_request.read_text()))
        print(json.dumps({'full_v01_request_admitted': True, 'private_media_inputs': False}))
        return
    if any(value is None for value in (args.request, args.work_dir, args.output)):
        parser.error('request/work-dir/output are required')
    try:
        result = assemble(args.request, args.work_dir, args.output)
    except Exception as error:
        args.output.mkdir(parents=True, exist_ok=True)
        # Keep a bounded useful error; never serialize a signed URL or token.
        safe_message = (str(error) if isinstance(error, (ValueError, RuntimeError))
                        and 'http' not in str(error).lower() else type(error).__name__)
        failure = {'schema': SCHEMA, 'status': 'FAILED_CLOSED_NO_FULL_VIDEO_CLAIM',
                   'exception_type': type(error).__name__, 'error': safe_message,
                   'private_media_inputs': False}
        (args.output/'ASSEMBLY_FAILED.json').write_text(json.dumps(failure, indent=2)+'\n')
        raise SystemExit('Assembly failed closed: '+safe_message) from None
    print(json.dumps({'status': result['status'], 'video': result['video'],
                      'receipts': result['immutable_receipts'], 'private_audio_stays_local': True}))


if __name__ == '__main__':
    main()
