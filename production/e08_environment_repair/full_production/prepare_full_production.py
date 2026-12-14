#!/usr/bin/env python3
"""Prepare one-source full production, then bind its actual dispatch commit.

Writes only a new output directory. Never builds, renders, dispatches, edits the
checkout, fabricates GITHUB_SHA, or promotes visual approval.
"""
import argparse
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile

COUNT, WORKERS = 454, 20
REQUEST = 'uphill/request.json'
MANIFEST = 'uphill/native_equivalence_manifest.json'
WORKFLOW = '.github/workflows/uphill-environment.yml'
SOURCE_SUFFIXES = {'.py', '.json', '.mjs', '.txt'}
BUNDLE_SUFFIXES = SOURCE_SUFFIXES | {'.md', '.ttf'}
AUDIO = dict(id=16727563315,
    zip_sha256='134777f0379a3f87436340469090cc579a4f1e508a9f29d5a85d244663222263',
    mix_sha256='f175601761d181c6555d79a7ae739d6163926a0c0adadad7b1faa678baf4883c')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2, allow_nan=False)+'\n').encode()


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])


def blob(repo, commit, name):
    return git(repo, 'show', commit+':'+name)


def exact_commit(repo, commit):
    require(re.fullmatch('[0-9a-f]{40}', commit) is not None, 'Use a full actual commit SHA')
    require(git(repo, 'rev-parse', commit+'^{commit}').decode().strip() == commit,
            'Commit is not available locally')


def groups_from_manifest(manifest):
    require(manifest.get('schema') == 'uphill.native-equivalence-audit/v1', 'Wrong audit schema')
    settings = manifest['settings']
    require(all(settings.get(k) == v for k, v in dict(frames=454, fps=24,
            resolution=[1080,1920], samples=32, cycles_seed=414,
            animated_seed=False, motion_blur=False).items()), 'Unexpected audited picture/sampling settings')
    mapping = {int(f):int(rep) for f, rep in manifest['frame_to_representative'].items()}
    groups = {int(rep):[int(rep), *aliases]
              for rep, aliases in manifest['representative_to_aliases'].items()}
    require(set(mapping) == set(range(1,COUNT+1)), 'Audit must cover all 454 positions')
    require(sorted(f for members in groups.values() for f in members) == list(range(1,COUNT+1)),
            'Audit groups must partition all 454 positions once')
    require(all(all(type(f) is int and mapping[f] == rep for f in members)
                and min(members) == rep for rep, members in groups.items()), 'Invalid audit representative')
    require(len(groups) == manifest['counts']['native_renders'] >= WORKERS,
            'Native count differs or is too small for twenty nonempty workers')
    return mapping, dict(sorted(groups.items()))


def validate_request(request, mapping, groups):
    require(request.get('schema') == 'uphill.environment.request/v1'
            and request.get('stage') == 'production' and request.get('authorized') is True
            and request.get('retain_native') is True and request.get('parallel') == WORKERS,
            'Require an authorized full-production request with retained natives')
    jobs = request['jobs']
    require(len(jobs) == WORKERS and {j['id'] for j in jobs} ==
            {f'environment-{i:02d}' for i in range(1,WORKERS+1)}, 'Unexpected twenty-worker matrix')
    require(sorted(f for j in jobs for f in j['frames']) == list(range(1,COUNT+1)),
            'Production must output each of 454 frames once')
    require(sum(j.get('archive_scene') is True for j in jobs) == 1, 'Require one complete scene owner')
    for job in jobs:
        positions = {f:i for i, f in enumerate(job['frames'])}
        require(bool(positions), 'Empty worker')
        for frame in positions:
            rep = mapping[frame]
            require(set(groups[rep]) <= set(positions) and positions[rep] <= positions[frame],
                    'Keep each complete group in one worker, representative before aliases')


def runtime_guard(repo, request, audit_bytes, source_files):
    """Use the existing pure guard; no plan.py or fake GitHub environment."""
    with tempfile.TemporaryDirectory(prefix='uphill-full-dispatch-') as folder:
        checkout = Path(folder)
        for name, data in source_files.items():
            p = checkout/name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        (checkout/MANIFEST).write_bytes(audit_bytes)
        (checkout/REQUEST).write_bytes(encoded(request))
        spec = importlib.util.spec_from_file_location('dispatch_equivalence', checkout/'uphill/native_equivalence.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        result = module.load_equivalence(checkout, request)
        require(result['manifest_sha256'] == digest(audit_bytes), 'Runtime manifest guard differs')


def prepare(args):
    repo, out = Path(args.repo).resolve(), Path(args.output).resolve()
    exact_commit(repo, args.audited_commit)
    require(git(repo, 'rev-parse', 'HEAD').decode().strip() == args.audited_commit,
            'Prepare against the actual audited checkout HEAD')
    audit_bytes = Path(args.audit).read_bytes()
    manifest = json.loads(audit_bytes)
    require(manifest['source_commit'] == args.audited_commit, 'Audit source commit differs')
    mapping, groups = groups_from_manifest(manifest)
    sources = {}
    for name, expected in manifest['source_hashes'].items():
        data = blob(repo, args.audited_commit, name)
        require(digest(data) == expected and (repo/name).read_bytes() == data,
                'Audited source is not the committed checkout bytes: '+name)
        sources[name] = data
    runners = ['ubuntu-22.04','ubuntu-24.04','ubuntu-26.04'] if args.runner == 'mixed-standard' else [args.runner]
    jobs = [dict(id=f'environment-{i+1:02d}', frames=[], runner=runners[i % len(runners)],
                 archive_scene=False) for i in range(WORKERS)]
    for index, members in enumerate(groups.values()):
        jobs[index % WORKERS]['frames'].extend(members)
    for job in jobs:
        job['frames'].sort()
    archive = min(jobs, key=lambda j:(len({mapping[f] for f in j['frames']}),len(j['frames']),j['id']))
    archive['archive_scene'] = True
    prior = json.loads(blob(repo, args.audited_commit, REQUEST))
    request = dict(schema='uphill.environment.request/v1', id=args.request_id,
        authorized=True, authorization_basis=prior['authorization_basis'],
        stage='production', parallel=WORKERS, samples=32, retain_native=True,
        native_equivalence_manifest=MANIFEST,
        native_equivalence_basis=dict(source_commit=args.audited_commit,
            source_tree=git(repo, 'rev-parse', args.audited_commit+'^{tree}').decode().strip(),
            native_renders=len(groups), output_frames=COUNT, visual_status='NOT_REVIEWED'),
        jobs=jobs, audio_artifact=AUDIO,
        review_gate='Actual corrected-source canaries must be reviewed before dispatch. Full-film review is required before environment freeze.',
        reference_video_sha256=prior['reference_video_sha256'])
    require(request['id'] != prior['id'], 'Use a fresh production request ID')
    validate_request(request, mapping, groups)
    runtime_guard(repo, request, audit_bytes, sources)
    request_bytes = encoded(request)
    template = Path(args.template).read_text()
    require(template.count('__RUNNER__') == WORKERS, 'Require one runner token per worker')
    for job in jobs:
        template = template.replace('__RUNNER__', job['runner'], 1)
    replacements = dict(__REQUEST_SHA__=digest(request_bytes),
        __AUDITED_COMMIT__=args.audited_commit, __MANIFEST_SHA__=digest(audit_bytes))
    for token, value in replacements.items():
        require(token in template, 'Missing workflow template token: '+token)
        template = template.replace(token, value)
    require(re.search(r'__[A-Z_]+__', template) is None, 'Unbound workflow token')
    changes = {REQUEST:request_bytes, MANIFEST:audit_bytes, WORKFLOW:template.encode()}
    patch = ''.join(''.join(difflib.unified_diff((repo/name).read_text().splitlines(True),
        data.decode().splitlines(True), fromfile='a/'+name, tofile='b/'+name))
        for name, data in changes.items())
    require(not out.exists(), 'Use a new output directory')
    out.mkdir(parents=True)
    for name, data in [('production_request.json', request_bytes),
            ('native_equivalence_manifest.json', audit_bytes),
            ('uphill-environment.production.yml', template.encode()),
            ('production_preparation.patch', patch.encode())]:
        (out/name).write_bytes(data)
    subprocess.run(['git', '-C', str(repo), 'apply', '--check', str(out/'production_preparation.patch')], check=True)
    report = dict(status='PREPARED_NOT_DISPATCHED_NOT_VISUALLY_APPROVED',
        audited_source_commit=args.audited_commit, counts=manifest['counts'],
        request_sha256=digest(request_bytes), manifest_sha256=digest(audit_bytes),
        workflow_sha256=digest(template.encode()), archive_worker=archive['id'],
        workers=[dict(id=j['id'], runner=j['runner'], output_frames=len(j['frames']),
                      native_renders=len({mapping[f] for f in j['frames']}),
                      archive_scene=j['archive_scene']) for j in jobs],
        checks=['Exact committed audit sources', 'Complete 454-frame group partition',
                'Existing load_equivalence guard', 'git apply --check'],
        pending=['Actual canary review', 'Real dispatch commit/run binding', 'Actual whole-film review'])
    (out/'production_preparation_report.json').write_bytes(encoded(report))
    print(json.dumps(report))


def bind(args):
    repo, out = Path(args.repo).resolve(), Path(args.output).resolve()
    exact_commit(repo, args.source_commit)
    require(args.run_id > 0, 'Use the actual full-render run ID')
    names = git(repo, 'ls-tree', '-r', '-z', '--name-only', args.source_commit, '--', 'uphill', 'fonts').decode().split('\0')
    files = {name:blob(repo, args.source_commit, name) for name in names if name
             and len(PurePosixPath(name).parts) == 2 and PurePosixPath(name).suffix in BUNDLE_SUFFIXES}
    request, manifest = json.loads(files[REQUEST]), json.loads(files[MANIFEST])
    mapping, groups = groups_from_manifest(manifest)
    validate_request(request, mapping, groups)
    require(request['native_equivalence_manifest'] == MANIFEST
            and request['native_equivalence_basis']['source_commit'] == manifest['source_commit'],
            'Committed request/audit pairing differs')
    require(all(digest(files[name]) == expected for name, expected in manifest['source_hashes'].items()),
            'Dispatch changed audited native/finish source')
    workflow = blob(repo, args.source_commit, WORKFLOW)
    for pin in (digest(files[REQUEST]), digest(files[MANIFEST]), manifest['source_commit']):
        require(pin.encode() in workflow, 'Committed workflow lacks the exact source/request/manifest pin')
    contract = dict(schema='uphill.render-source-contract/v1',
        status='SOURCE_BOUND_RENDER_AND_VISUAL_APPROVAL_PENDING',
        render_source_commit=args.source_commit, run_id=args.run_id,
        request_id=request['id'], request_sha256=digest(files[REQUEST]),
        audited_source_commit=manifest['source_commit'],
        native_equivalence_manifest_sha256=digest(files[MANIFEST]),
        source_hashes={name:digest(data) for name, data in files.items()
                       if name.startswith('uphill/') and PurePosixPath(name).suffix in SOURCE_SUFFIXES},
        bundle_files={name:digest(data) for name, data in files.items()},
        workflow_sha256=digest(workflow),
        audio={**request['audio_artifact'], 'label':'uphill-adapted-audio-a01', 'audio_auditioned':False})
    require(not out.exists(), 'Use a new sidecar output directory')
    out.mkdir(parents=True)
    data = encoded(contract)
    (out/'render_source_contract.json').write_bytes(data)
    (out/'render_source_contract.json.sha256').write_text(digest(data)+'  render_source_contract.json\n')
    print(json.dumps(dict(status=contract['status'], source_commit=args.source_commit,
                         run_id=args.run_id, source_files=len(contract['source_hashes']),
                         contract_sha256=digest(data))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    prep = commands.add_parser('prepare')
    for name in ('repo','audit','audited-commit','request-id','output'):
        prep.add_argument('--'+name, required=True)
    prep.add_argument('--runner', choices=['ubuntu-22.04','ubuntu-24.04','ubuntu-26.04','mixed-standard'], default='ubuntu-24.04')
    prep.add_argument('--template', default=str(Path(__file__).with_name('uphill-environment.yml.template')))
    binding = commands.add_parser('bind')
    for name in ('repo','source-commit','output'):
        binding.add_argument('--'+name, required=True)
    binding.add_argument('--run-id', type=int, required=True)
    args = parser.parse_args()
    (prepare if args.command == 'prepare' else bind)(args)


if __name__ == '__main__':
    main()
