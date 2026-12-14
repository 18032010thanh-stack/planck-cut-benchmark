#!/usr/bin/env python3
"""Prepare a scoped request/workflow from completed measurement; never dispatch/render."""
import argparse
import collections
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

REQUEST_PATH = 'uphill/camera_repair_request.json'
MANIFEST_PATH = 'uphill/camera_repair_equivalence_manifest.json'
WORKFLOW_PATH = '.github/workflows/uphill-camera-repair.yml'
WORKERS = 2
BASELINE_SOURCE = 'ded5aa7f4ed2be0068571355abf961dcfb0b6ff0'
BASELINE_REQUEST_SHA = '06e653d558863c5e7f7128e8962a9e503af329031fbd76bfad72f94d97ebfc92'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()


def parse_ranges(value):
    frames = []
    for item in value.split(','):
        ends = [int(x) for x in item.split('-')]
        require(len(ends) in (1, 2), 'Use comma-separated inclusive frame ranges')
        lo, hi = ends[0], ends[-1]
        require(1 <= lo <= hi <= 454, 'Expected range outside 1..454')
        frames.extend(range(lo, hi + 1))
    require(len(frames) == len(set(frames)), 'Expected ranges overlap')
    return sorted(frames)


def verify_files(repo, hashes):
    for name, expected in hashes.items():
        path = (repo / name).resolve()
        require(path.is_relative_to(repo) and path.is_file(), 'Invalid source path: ' + name)
        require(sha(path.read_bytes()) == expected, 'Measured source changed: ' + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True, type=Path)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--scope', required=True, type=Path,
                        help='Completed CAMERA_SCOPE_MEASUREMENTS.json, not a planned scope list')
    parser.add_argument('--expect-ranges', required=True,
                        help='Explicit E09 authorized scope: 336-370')
    parser.add_argument('--out-dir', required=True, type=Path)
    parser.add_argument('--request-id', default='uphill-e09-u18-u19-camera-repair')
    args = parser.parse_args()
    repo, out = args.repo.resolve(), args.out_dir.resolve()
    require(not out.is_relative_to(repo), 'Output must remain outside the shared checkout')
    require(re.fullmatch('[a-z0-9-]+', args.request_id), 'Invalid request id')
    raw_manifest, raw_scope = args.manifest.read_bytes(), args.scope.read_bytes()
    audit, measurement = json.loads(raw_manifest), json.loads(raw_scope)
    require(audit['schema'] == 'uphill.native-equivalence-audit/v1', 'Unexpected audit schema')
    require(measurement['schema'] == 'uphill.camera-scope-measurements/v1'
            and measurement['status'] == 'MEASURED_PENDING_DISPATCH_BINDING',
            'Require completed camera-scope measurement')
    require(measurement['visual_status'] == 'PENDING_ACTUAL_FILM_REVIEW', 'Visual status differs')
    require(measurement['revised_audit_sha256'] == sha(raw_manifest), 'Scope belongs to another audit')
    require(measurement['measurement_commit'] == audit['source_commit'], 'Measurement/audit commit differs')
    require(re.fullmatch('[0-9a-f]{40}', audit['source_commit']), 'Invalid audited source commit')
    motion=measurement['motion_correction']
    require(motion['allowed_frames']==[] and motion['changed_frames']==[]
            and measurement['static_basis']['non_camera_changes'] is False,
            'E09 forbids motion changes')
    require(measurement['baseline_source_commit']==BASELINE_SOURCE, 'E09 baseline source differs')
    scope = measurement['replacement_frames']
    require(scope == parse_ranges(args.expect_ranges) == list(range(336,371)),
            'E09 measured scope must be exactlyF336-370')
    require(scope and all(type(f) is int for f in scope) and scope == sorted(set(scope)),
            'Scope must contain sorted unique integer frames')
    settings = audit['settings']
    require(settings['frames'] == 454 and settings['fps'] == 24
            and settings['resolution'] == [1080, 1920] and settings['samples'] == 32
            and settings['motion_blur'] is False and settings['animated_seed'] is False,
            'Render settings differ from the point-frame audit')
    measured_hashes = measurement['measurement_source_hashes']
    require(all(measured_hashes.get(n) == h for n, h in audit['source_hashes'].items()),
            'Measured source closure does not contain the exact audited source')
    verify_files(repo, measured_hashes)
    verify_files(repo, measurement['measurement_font_hashes'])
    mapping = {int(f): int(rep) for f, rep in audit['frame_to_representative'].items()}
    require(set(mapping) == set(range(1, 455)), 'Audit must cover the full 454-frame film')
    groups = collections.defaultdict(list)
    for frame, rep in sorted(mapping.items()):
        require(rep in mapping and mapping[rep] == rep, 'Invalid representative mapping')
        groups[rep].append(frame)
    require({str(rep): [f for f in frames if f != rep] for rep, frames in groups.items()}
            == audit['representative_to_aliases'], 'Audit group/index disagreement')
    wanted = set(scope)
    selected = []
    for rep, members in sorted(groups.items()):
        if wanted.intersection(members):
            require(set(members) <= wanted, 'Scope splits equivalence group at ' + str(rep))
            selected.append([rep] + [f for f in members if f != rep])
    require(selected == [list(range(336,361)),list(range(361,371))],
            'E09 must contain exactly the two indivisible native groups336 and361')
    rows = measurement['frames']
    require([r['frame'] for r in rows] == list(range(1, 455)), 'Measurement must cover all454 positions')
    changed = [];observed_motion=[]
    for row in rows:
        frame = row['frame']
        require(row['revised_native_sha256'] == audit['state_sha256_by_representative'][str(mapping[frame])],
                'Measured frame/audit disagreement at ' + str(frame))
        if row['baseline_native_sha256'] != row['revised_native_sha256']:
            require(row['baseline_non_camera_basis'] == 'REPLAYED_BASELINE', 'Missing actual baseline replay')
            if row['baseline_non_camera_sha256'] != row['revised_non_camera_sha256']:
                require(frame in motion['changed_frames'] and row.get('declared_motion_change') is True
                        and row['baseline_preserved_state_sha256']==row['revised_preserved_state_sha256'],
                        'Undeclared non-camera change or preserved-state mismatch')
                observed_motion.append(frame)
            changed.append(frame)
    require(changed == scope, 'Replacement scope differs from the actual native-state changes')
    require(observed_motion==motion['changed_frames'],'Declared motion frames differ from measured non-camera changes')
    parent_raw = (repo / 'uphill/request.json').read_bytes()
    parent = json.loads(parent_raw)
    require(sha(parent_raw)==BASELINE_REQUEST_SHA, 'E08 parent request changed')
    require(parent['authorized'] is True and parent['stage'] == 'production', 'Parent request differs')
    require(sorted(f for j in parent['jobs'] for f in j['frames']) == list(range(1, 455)),
            'Parent request must preserve all454 positions')
    jobs = [{'id': f'camera-repair-{i:02d}', 'frames': [], 'runner': 'ubuntu-24.04',
             'archive_scene': False} for i in range(1, WORKERS + 1)]
    native_counts = [0] * WORKERS
    for index, members in enumerate(selected):
        worker = index % WORKERS
        jobs[worker]['frames'].extend(members)
        native_counts[worker] += 1
    archive_index = min(range(WORKERS), key=lambda i: (native_counts[i], len(jobs[i]['frames']), -i))
    jobs[archive_index]['archive_scene'] = True
    request = {
        'schema': 'uphill.environment.request/v1', 'id': args.request_id,
        'authorized': True, 'authorization_basis': parent['authorization_basis'],
        'stage': 'scoped-repair', 'parallel': WORKERS, 'samples': 32, 'retain_native': True,
        'native_equivalence_manifest': MANIFEST_PATH,
        'native_equivalence_basis': {
            'source_commit': audit['source_commit'], 'manifest_sha256': sha(raw_manifest),
            'output_frames': len(scope), 'native_renders': len(selected),
            'audit_output_frames': 454, 'visual_status': 'PENDING_ACTUAL_FILM_REVIEW'},
        'camera_repair_basis': {
            'measurement_sha256': sha(raw_scope),
            'baseline_source_commit': measurement['baseline_source_commit'],
            'replacement_frames': scope, 'measurement_source_hashes': measured_hashes,
            'measurement_font_hashes': measurement['measurement_font_hashes'],
            'motion_correction':motion},
        'parent_request': {'id': parent['id'], 'path': 'uphill/request.json', 'sha256': sha(parent_raw)},
        'jobs': jobs, 'reference_video_sha256': parent['reference_video_sha256'],
        'review_gate': 'Replace only measured E09 camera frames336-370. Keep all454 finished output positions, '
                       'audio and all undeclared owner/control state. Actual revised-film review remains pending '
                       'before ENVIRONMENT_MASTER freeze; actor pass remains absent.'}
    raw_request = json_bytes(request)
    # Exercise the current pure runtime guard in an isolated copy. No plan.py,
    # GITHUB_SHA injection, bpy import, scene build, rendering or shared mutation.
    with tempfile.TemporaryDirectory(prefix='uphill-scoped-guard-') as temporary:
        check = Path(temporary)
        for name in audit['source_hashes']:
            target = check / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(repo / name, target)
        (check / MANIFEST_PATH).write_bytes(raw_manifest)
        spec = importlib.util.spec_from_file_location('scoped_equivalence_guard', repo / 'uphill/native_equivalence.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        checked = module.load_equivalence(check, request)
        require(checked['mapping'] == mapping and checked['manifest_sha256'] == sha(raw_manifest),
                'Current runtime guard rejected the source-bound mapping')
    template = Path(__file__).with_name('uphill-camera-repair.yml.template').read_text()
    replacements = {
        '@@REQUEST_SHA@@': sha(raw_request), '@@MANIFEST_SHA@@': sha(raw_manifest),
        '@@AUDITED_SOURCE@@': audit['source_commit'], '@@PARENT_REQUEST_SHA@@': sha(parent_raw),
        '@@SCOPE_JSON@@': json.dumps(scope, separators=(',', ':')),
        '@@NATIVE_COUNT@@': str(len(selected)),
        '@@MATRIX_IDS@@': '\n'.join('          - ' + j['id'] for j in jobs)}
    for token, value in replacements.items():
        require(token in template, 'Missing workflow token: ' + token)
        template = template.replace(token, value)
    require('@@' not in template, 'Unresolved workflow token')
    files = {REQUEST_PATH: raw_request, MANIFEST_PATH: raw_manifest, WORKFLOW_PATH: template.encode()}
    patch = ''
    for name, data in files.items():
        before=(repo/name).read_bytes()
        baseline=subprocess.check_output(['git','show',BASELINE_SOURCE+':'+name],cwd=repo)
        require(before==baseline, 'Existing dispatch target changed since E08: '+name)
        patch += f'diff --git a/{name} b/{name}\n'
        patch += ''.join(difflib.unified_diff(before.decode().splitlines(keepends=True),
            data.decode().splitlines(keepends=True),fromfile='a/'+name,tofile='b/'+name))
    # Check applicability without changing the checkout.
    checked_patch = subprocess.run(['git', 'apply', '--check', '-'], cwd=repo,
                                   input=patch, text=True, capture_output=True)
    require(checked_patch.returncode == 0, 'Patch cannot apply: ' + checked_patch.stderr.strip())
    out.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    (out / 'scoped-camera-dispatch.patch').write_text(patch)
    report = {
        'status': 'READY_FOR_SOURCE_COMMIT_NOT_DISPATCHED',
        'visual_status': 'PENDING_ACTUAL_FILM_REVIEW', 'request_id': request['id'],
        'audited_source_commit': audit['source_commit'], 'dispatch_source_commit': None,
        'measurement_sha256': sha(raw_scope), 'request_sha256': sha(raw_request),
        'manifest_sha256': sha(raw_manifest), 'workflow_sha256': sha(files[WORKFLOW_PATH]),
        'parent_request_sha256': sha(parent_raw), 'output_frames': len(scope),
        'native_renders': len(selected), 'aliased_outputs': len(scope) - len(selected),
        'workers': WORKERS, 'runner': 'ubuntu-24.04', 'retain_native': True,
        'archive_worker': jobs[archive_index]['id'], 'archive_timeline_frames': 454,
        'checks': ['Exact measured camera-change scope', 'All measured source/font bytes unchanged',
                   'Whole native groups; representative before aliases; complete unique partition',
                   'Current load_equivalence guard passed in isolated source copy', 'git apply --check passed'],
        'jobs': [{'id': j['id'], 'outputs': len(j['frames']), 'native_renders': native_counts[i],
                  'archive_scene': j['archive_scene']} for i, j in enumerate(jobs)]}
    (out / 'VALIDATION.json').write_bytes(json_bytes(report))
    require((repo / 'uphill/request.json').read_bytes() == parent_raw, 'Parent request unexpectedly changed')
    print(json.dumps({k: v for k, v in report.items() if k not in ('checks', 'jobs')}))


if __name__ == '__main__':
    main()
