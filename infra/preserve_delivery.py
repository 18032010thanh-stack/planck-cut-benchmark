"""Preserve an already-reviewed V2 final on GitHub; never render a picture.

The archive request is deliberately separate from render_request.json. No
request is supplied with this helper. Publication requires exact native/post
identities, the final movie hash, three committed full-film verdicts, and the
technical AAC report. A conflicting existing release asset is never replaced.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

REPOSITORY = '18032010thanh-stack/planck-cut-benchmark'
BRANCH = 'refs/heads/dream-house-dual-20261212'
MAX_RELEASE_ASSET_BYTES = 2 * 1024 ** 3
POST_PATHS = {
    'infra/finish_delivery.py', 'shared/finish_video.py',
    'shared/tools/post_effects.py', 'shared/reference_effects.json',
    'shared/tools/actor_protected_radial.py', 'shared/finishing/s09_native_actor_masks.json',
    'shared/reference_spec.json', 'shared/fonts/LuckiestGuy-Regular.ttf',
    'shared/fonts/Montserrat_700Bold.ttf',
}


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def hex_hash(value, length=64):
    assert isinstance(value, str) and re.fullmatch('[a-f0-9]{' + str(length) + '}', value), 'Invalid exact hash'
    return value


def release_size_ok(size):
    assert type(size) is int and 0 < size < MAX_RELEASE_ASSET_BYTES, 'Release asset must be nonempty and below 2 GiB; split deliberately, never drop files'


def safe_path(root, relative):
    value = PurePosixPath(relative)
    assert not value.is_absolute() and '..' not in value.parts and '\\' not in relative
    path = (root / relative).resolve()
    path.relative_to(root.resolve())
    return path


def checked(root, row, path_key='path'):
    path = safe_path(root, row[path_key])
    assert path.is_file() and path.stat().st_size == row['bytes'] and sha(path) == hex_hash(row['sha256']), str(path)
    return path


def git_bytes(commit, path):
    hex_hash(commit, 40)
    safe_path(Path('.').resolve(), path)
    return subprocess.check_output(['git', 'show', commit + ':' + path])


def ci_only():
    assert os.environ.get('GITHUB_ACTIONS') == 'true', 'Publication helpers run only in the authorized CI job'
    assert os.environ.get('GITHUB_REPOSITORY') == REPOSITORY
    assert os.environ.get('GITHUB_REF') == BRANCH and os.environ.get('GITHUB_EVENT_NAME') == 'push'


def api(path, method='GET', payload=None, optional=False):
    command = ['gh', 'api', '--method', method, '-H', 'Accept: application/vnd.github+json', path]
    if payload is not None:
        command += ['--input', '-']
    result = subprocess.run(command, input=canonical(payload) if payload is not None else None,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if optional and result.returncode and b'404' in result.stderr:
        return None
    if result.returncode:
        raise RuntimeError('GitHub API rejected ' + method + ' ' + path + ': ' + result.stderr.decode(errors='replace')[:600])
    return json.loads(result.stdout)


def download_artifact(spec, target):
    assert type(spec['artifact_id']) is int and type(spec['run_id']) is int
    metadata = api(f'repos/{REPOSITORY}/actions/artifacts/{spec["artifact_id"]}')
    assert metadata['expired'] is False
    assert metadata['workflow_run']['id'] == spec['run_id']
    assert metadata['digest'] == 'sha256:' + hex_hash(spec['sha256'])
    assert metadata['size_in_bytes'] == spec['bytes']
    target.mkdir(parents=True, exist_ok=True)
    archive = target / 'original_artifact.zip'
    with archive.open('wb') as stream:
        subprocess.run(['gh', 'api', f'repos/{REPOSITORY}/actions/artifacts/{spec["artifact_id"]}/zip'], stdout=stream, check=True)
    assert archive.stat().st_size == spec['bytes'] and sha(archive) == spec['sha256']
    with zipfile.ZipFile(archive) as bundle:
        for item in bundle.infolist():
            safe_path(target, item.filename)
            assert ((item.external_attr >> 16) & 0o170000) != 0o120000, 'Archive symlink forbidden'
        assert bundle.testzip() is None
        bundle.extractall(target)
    return {'artifact_id': spec['artifact_id'], 'run_id': spec['run_id'],
            'archive_sha256': sha(archive), 'bytes': archive.stat().st_size,
            'api_digest_verified': True, 'zip_crc_verified': True}


def verdict_ok(verdict, number, request):
    assert verdict['schema'] == 1 and verdict['round'] == number
    assert verdict['verdict'] == 'PASS', 'A full-film QA round has not passed'
    assert verdict['source_id'] == request['native_source_id']
    assert verdict['video_sha256'] == request['final_video']['sha256']
    assert verdict['frame_count'] == 599 and verdict['shot_count'] == 23
    assert verdict['material_failures'] == []
    assert isinstance(verdict['evidence'], list) and verdict['evidence']
    assert isinstance(verdict['reviewers'], list) and verdict['reviewers']


def committed_evidence(row, commit, work):
    data = git_bytes(commit, row['path'])
    assert hashlib.sha256(data).hexdigest() == hex_hash(row['sha256']), row['path']
    destination = safe_path(work / 'committed_evidence', row['path'])
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    return json.loads(data)


def load_request(path):
    request = json.loads(path.read_text())
    assert request['schema'] == 1 and request['authorized'] is True
    assert request['purpose'] == 'DREAM_HOUSE_V2_FINAL_PRESERVATION'
    assert request['approved_by'] == 'root' and request['publication'] == 'FINAL_RELEASE'
    assert request['repository'] == REPOSITORY
    for key in ['native_render_commit', 'postproduction_commit', 'qa_checkpoint_commit']:
        hex_hash(request[key], 40)
    hex_hash(request['native_source_id'])
    hex_hash(request['final_video']['sha256'])
    assert request['final_video']['release_name'] == 'DREAM_HOUSE_V2_FINAL.mp4'
    assert re.fullmatch('dream-house-v2-r03-final-[a-z0-9-]+', request['release']['tag'])
    assert len(request['qa_verdicts']) == 3
    assert [row['round'] for row in request['qa_verdicts']] == [1, 2, 3]
    assert set(request['postproduction_source_hashes']) == POST_PATHS
    required_helpers = {'infra/preserve_delivery.py', 'qa/r03/archive_character_library.py',
                        '.github/workflows/dream-house-preserve.yml'}
    assert set(request['preservation_helper_hashes']) == required_helpers
    for file, expected in request['preservation_helper_hashes'].items():
        assert sha(Path(file)) == hex_hash(expected), 'Preservation helper changed: ' + file
    return request


def verify_frozen_sources(request, plan):
    assert plan['request']['variants'] == ['V2']
    assert plan['git_sha'] == request['native_render_commit']
    assert int(plan['run_id']) == request['plan_artifact']['run_id']
    assert plan['variant_source_ids']['V2'] == request['native_source_id']
    quality = {k: plan['request'][k] for k in ['fps', 'width', 'height', 'samples']}
    assert quality == {'fps': 24, 'width': 1080, 'height': 1920, 'samples': 32}
    quality['variant_config'] = plan['request']['variant_config']['V2']
    dependencies = plan['variant_dependency_hashes']['V2']
    identity = hashlib.sha256(json.dumps({'files': dependencies, 'quality': quality}, sort_keys=True).encode()).hexdigest()
    assert identity == request['native_source_id']
    for file, expected in dependencies.items():
        assert hashlib.sha256(git_bytes(request['native_render_commit'], file)).hexdigest() == expected
        assert sha(Path(file)) == expected, 'Current native working bytes differ from frozen movie: ' + file
    for file, expected in request['postproduction_source_hashes'].items():
        assert hashlib.sha256(git_bytes(request['postproduction_commit'], file)).hexdigest() == expected
        assert sha(Path(file)) == expected, 'Current finishing bytes differ from reviewed movie: ' + file


def validate_manifest_additions(old, new, declaration, final_dependencies, old_sha, new_sha):
    """Allow declared authored modules without weakening the asset/prep closure."""
    assert declaration['audited_manifest_sha256'] == old_sha
    assert declaration['final_manifest_sha256'] == new_sha
    assert set(old) == set(new), 'Unknown manifest keys require a separate audit'
    editable = {'scene_paths', 'audited_python_paths'}
    for key in set(old) - editable:
        assert old[key] == new[key], 'Unreviewed asset/preparation manifest change: ' + key
    added = {}
    for key in editable:
        assert len(old[key]) == len(set(old[key])) and len(new[key]) == len(set(new[key]))
        assert set(old[key]) <= set(new[key]), 'Manifest removals require a separate audit'
        assert [path for path in new[key] if path in old[key]] == old[key], 'Existing manifest order changed'
        added[key] = sorted(set(new[key]) - set(old[key]))
        assert declaration['added_' + key] == added[key]
        for path in added[key]:
            safe_path(Path('.'), path)
            assert path.startswith('V2/foundation/art_v3/')
            assert path in final_dependencies, 'Added authored module missing from final native closure'
            if key == 'audited_python_paths':
                assert path.endswith('.py')
    assert set(added['audited_python_paths']) <= set(added['scene_paths'])
    assert {p for p in added['scene_paths'] if p.endswith('.py')} <= set(added['audited_python_paths'])
    return added


def validate_rights_binding(rights, request, work, plan):
    exact = (rights['native_variant_source_sha256'] == request['native_source_id']
             and rights['native_render_commit'] == request['native_render_commit']
             and rights['plan_sha256'] == request['plan_artifact']['plan_sha256'])
    if exact:
        return {'mode': 'EXACT_AUDITED_ASSET_CONTEXT', 'original_audit_sha256': request['rights_manifest']['sha256']}
    row = request.get('rights_reuse_proof')
    assert row, 'A later native revision needs an explicit unchanged-asset proof; do not relabel the historical audit'
    proof = committed_evidence(row, request['qa_checkpoint_commit'], work)
    assert proof['schema'] == 1 and proof['approved'] is True and proof['approved_by'] == 'root'
    assert proof['rights_manifest_sha256'] == request['rights_manifest']['sha256']
    assert proof['audited_native_source_id'] == rights['native_variant_source_sha256']
    assert proof['audited_native_commit'] == rights['native_render_commit']
    assert proof['final_native_source_id'] == request['native_source_id']
    assert proof['final_native_commit'] == request['native_render_commit']
    old_bytes = git_bytes(rights['native_render_commit'], 'infra/foundation_v3_dependencies.json')
    new_bytes = git_bytes(request['native_render_commit'], 'infra/foundation_v3_dependencies.json')
    old, new = json.loads(old_bytes), json.loads(new_bytes)
    added = validate_manifest_additions(
        old, new, proof['dependency_manifest_change'], plan['variant_dependency_hashes']['V2'],
        hashlib.sha256(old_bytes).hexdigest(), hashlib.sha256(new_bytes).hexdigest())
    required = (set(old['preparation_paths']) | set(new['preparation_paths'])
                | {'infra/foundation_v3_assets.json', 'infra/foundation_v3_model_locks.json'})
    assert set(proof['unchanged_preparation_hashes']) == required
    for path, expected in proof['unchanged_preparation_hashes'].items():
        assert hashlib.sha256(git_bytes(rights['native_render_commit'], path)).hexdigest() == expected
        assert hashlib.sha256(git_bytes(request['native_render_commit'], path)).hexdigest() == expected
        assert sha(Path(path)) == expected
    members = {item['path']: {'sha256': item['sha256'], 'bytes': item['bytes']}
               for item in rights['files'] + rights['support_files']}
    assert proof['unchanged_archive_members'] == members
    assert len(proof['evidence'].strip()) >= 80
    return {'mode': 'EXPLICIT_UNCHANGED_ASSET_REUSE_FROM_HISTORICAL_AUDIT',
            'original_audit_source_id': rights['native_variant_source_sha256'],
            'original_audit_sha256': request['rights_manifest']['sha256'],
            'final_native_source_id': request['native_source_id'],
            'asset_reuse_proof_sha256': row['sha256'], 'member_count': len(members),
            'dependency_manifest_change': proof['dependency_manifest_change'],
            'declared_authored_additions': added,
            'note': 'This preserves the original asset audit identity; it does not claim that the older audit reviewed the new character drawings.'}


def recover_same_run_package(request, work):
    """A CI rerun reuses the exact package uploaded before its prior publish step."""
    run = int(os.environ['GITHUB_RUN_ID']); attempt = int(os.environ.get('GITHUB_RUN_ATTEMPT', '1'))
    if attempt <= 1:
        return None
    pages = json.loads(subprocess.check_output([
        'gh', 'api', f'repos/{REPOSITORY}/actions/runs/{run}/artifacts', '--paginate', '--slurp']))
    prefix = f'dreamhouse-preservation-package-{run}-'
    candidates = []
    for page in pages:
        for item in page['artifacts']:
            suffix = item['name'].removeprefix(prefix)
            if (item['name'].startswith(prefix) and suffix.isdigit()
                    and int(suffix) < attempt and not item['expired']):
                candidates.append((int(suffix), item))
    if not candidates:
        return None
    item = max(candidates, key=lambda pair: (pair[0], pair[1]['id']))[1]
    assert item['workflow_run']['head_sha'] == os.environ['GITHUB_SHA']
    spec = {'artifact_id': item['id'], 'run_id': run, 'bytes': item['size_in_bytes'],
            'sha256': item['digest'].removeprefix('sha256:')}
    recovered = work / 'recovered_same_run_package'
    receipt = download_artifact(spec, recovered)
    old_gate = json.loads((recovered / 'PUBLICATION_INPUT_VERIFICATION.json').read_text())
    assert old_gate['request'] == request
    manifest = json.loads((recovered / 'release_files/PRESERVATION_MANIFEST.json').read_text())
    assert manifest['request_sha256'] == old_gate['request_sha256']
    assert manifest['native_source_id'] == request['native_source_id']
    assert manifest['final_video_sha256'] == request['final_video']['sha256']
    assert manifest['qa_checkpoint_commit'] == request['qa_checkpoint_commit']
    assert manifest['preservation_workflow_commit'] == os.environ['GITHUB_SHA']
    for row in manifest['files']:
        checked(recovered / 'release_files', {**row, 'path': row['name']})
    shutil.copytree(recovered / 'release_files', work / 'release_files', dirs_exist_ok=True)
    if (recovered / 'character_archive_build.log').exists():
        shutil.copy2(recovered / 'character_archive_build.log', work / 'character_archive_build.log')
    write_json(work / 'REUSED_EXACT_PACKAGE_ARTIFACT.json', receipt)
    return receipt


def prepare(args):
    ci_only()
    request = load_request(args.request)
    work = args.work.resolve(); work.mkdir(parents=True, exist_ok=True)
    evidence = []
    for number, row in enumerate(request['qa_verdicts'], 1):
        verdict = committed_evidence(row, request['qa_checkpoint_commit'], work)
        verdict_ok(verdict, number, request)
        evidence.append(row)
    technical = committed_evidence(request['technical_verification'], request['qa_checkpoint_commit'], work)
    assert technical['status'] == 'TECHNICAL_DELIVERY_PASS_VISUAL_AND_LISTENING_QA_SEPARATE'
    assert technical['source_id'] == request['native_source_id']
    assert technical['video_sha256'] == request['final_video']['sha256']
    assert (technical['frames'], technical['fps'], technical['resolution']) == (599, 24, [1080, 1920])
    assert technical['full_decode_success'] is True
    assert technical['audio_timing']['packet_count'] == 1077
    assert technical['audio_timing']['all_packet_pts_dts_duration_and_sizes_identical'] is True
    assert technical['audio_timing']['priming_side_data_identical'] is True
    assert technical['audio_listening_qa'] == 'NOT_ASSIGNED_BY_THIS_SCRIPT'
    audio = json.loads(Path('shared/audio/SOURCE_AUDIO.json').read_text())
    assert technical['audio_packet_payload_hash'] == audio['packet_payload_hash']
    assert technical['audio_timing'] == audio['timing_verification']
    rights = committed_evidence(request['rights_manifest'], request['qa_checkpoint_commit'], work)
    assert rights['files'] and all(row['public_redistribution_allowed'] is True for row in rights['files'])
    for row in rights['support_files']:
        historical = row.get('preserved_copy_path', row['path'])
        data = git_bytes(request['qa_checkpoint_commit'], historical)
        assert len(data) == row['bytes'] and hashlib.sha256(data).hexdigest() == row['sha256']
        destination = safe_path(work / 'historical_support', row['path'])
        destination.parent.mkdir(parents=True, exist_ok=True); destination.write_bytes(data)
    plan_download = download_artifact(request['plan_artifact'], work / 'plan')
    plan_path = work / 'plan/render_plan.json'
    assert sha(plan_path) == request['plan_artifact']['plan_sha256']
    plan = json.loads(plan_path.read_text()); verify_frozen_sources(request, plan)
    rights_binding = validate_rights_binding(rights, request, work, plan)
    delivery_download = download_artifact(request['delivery_artifact'], work / 'delivery')
    delivery = work / 'delivery'
    movie = checked(delivery, request['final_video'])
    report = json.loads((delivery / 'delivery_receipt.json').read_text())
    assert report['variants']['V2']['complete'] is True and report['variants']['V2']['frame_count'] == 599
    assert report['variants']['V2']['missing_frames'] == [] and report['variants']['V2']['missing_auxiliary_files'] == []
    assert report['finished_video']['sha256'] == request['final_video']['sha256']
    finish = json.loads((delivery / report['finished_video']['receipt']).read_text())
    assert finish['sha256'] == sha(movie) and finish['source_id'] == request['native_source_id']
    assert finish['source_commit'] == request['postproduction_commit']
    assert finish['postproduction_source_hashes'] == request['postproduction_source_hashes']
    assert finish['audio_packet_hash'] == audio['packet_payload_hash']
    assert finish['audio_timing_verification'] == audio['timing_verification']
    gate = {'schema': 1, 'status': 'EXACT_FINAL_PUBLICATION_INPUTS_VERIFIED',
            'request_sha256': sha(args.request), 'request': request,
            'native_plan_download': plan_download, 'delivery_download': delivery_download,
            'three_actual_full_film_verdicts': evidence,
            'audio_status': 'EXACT_ORIGINAL_AAC_TECHNICAL_PASS_LISTENING_NOT_CLAIMED',
            'qa_checkpoint_commit': request['qa_checkpoint_commit'],
            'native_render_commit': request['native_render_commit'],
            'rights_audit_binding': rights_binding,
            'workflow_commit': os.environ['GITHUB_SHA']}
    write_json(work / 'PUBLICATION_INPUT_VERIFICATION.json', gate)
    recovered_package = recover_same_run_package(request, work)
    sys.path.insert(0, 'infra')
    from foundation_v3 import asset_cache_key
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as stream:
            stream.write('assets_cache_key=' + asset_cache_key() + '\n')
            stream.write('package_ready=' + str(bool(recovered_package)).lower() + '\n')
    print(json.dumps({'status': gate['status'], 'final_sha256': sha(movie), 'source_id': request['native_source_id']}))


def zip_exact(path, members):
    assert len(members) == len(set(members))
    expected = {}
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_STORED) as archive:
        for name in sorted(members):
            safe_path(Path('/'), name)
            item = members[name]
            data = item.read_bytes() if isinstance(item, Path) else item
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3; info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
            expected[name] = hashlib.sha256(data).hexdigest()
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == set(expected)
        for name, expected_sha in expected.items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == expected_sha
    return {'members': len(members), 'bytes': path.stat().st_size, 'sha256': sha(path)}


def build(args):
    ci_only(); request = load_request(args.request); work = args.work.resolve()
    gate = json.loads((work / 'PUBLICATION_INPUT_VERIFICATION.json').read_text())
    assert gate['request_sha256'] == sha(args.request)
    plan_path = work / 'plan/render_plan.json'; plan = json.loads(plan_path.read_text())
    verify_frozen_sources(request, plan)
    rights_path = safe_path(work / 'committed_evidence', request['rights_manifest']['path'])
    rights = json.loads(rights_path.read_text())
    members = {}
    for row in rights['files']:
        assert row['public_redistribution_allowed'] is True
        assert row['path'] not in members
        members[row['path']] = checked(Path('.'), row)
    for row in rights['support_files']:
        assert row['path'] not in members
        members[row['path']] = checked(work / 'historical_support', row)
    assert not set(members).intersection(row['path'] for row in rights['excluded_files'] if 'path' in row)
    members['R03_ASSET_PRESERVATION_MANIFEST.json'] = rights_path
    notice = ['Dream House V2 reusable asset attribution', '']
    for row in sorted(rights['files'], key=lambda r: r['path']):
        notice.extend([row['path'], row['attribution'], 'License: ' + row['license'], 'Source: ' + row['source_url'], ''])
    members['ATTRIBUTION.txt'] = ('\n'.join(notice) + '\n').encode()
    output = work / 'release_files'; output.mkdir(exist_ok=True)
    assert not any(output.iterdir()), 'Build into an empty package directory; reuse verified prior package bytes on a CI retry'
    asset_report = zip_exact(output / 'DREAM_HOUSE_V2_R03_REUSABLE_ASSETS.zip', members)
    archive_output = work / 'character_libraries'
    command = ['blender', '-b', '--threads', '4', '--python', 'qa/r03/archive_character_library.py',
               '--', '--output', str(archive_output), '--dependency-template', str(plan_path)]
    with (work / 'character_archive_build.log').open('w') as log:
        subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
    library = json.loads((archive_output / 'ARCHIVE_RECEIPT.json').read_text())
    assert library['source_variant_id'] == request['native_source_id'] and library['rendered'] is False
    assert library['main_shots'] == 23 and library['complete_main_shot_coverage'] is True
    character_zip = archive_output / 'DREAM_HOUSE_V2_R03_CHARACTER_LIBRARIES.zip'
    assert sha(character_zip) == library['sha256'] and character_zip.stat().st_size == library['bytes']
    shutil.copy2(character_zip, output / character_zip.name)
    delivery = work / 'delivery'; report = json.loads((delivery / 'delivery_receipt.json').read_text()); variant = report['variants']['V2']
    movie = checked(delivery, request['final_video'])
    shutil.copy2(movie, output / request['final_video']['release_name'])
    for row, name in [(variant['picture_master'], 'DREAM_HOUSE_V2_RGB_LOSSLESS_MASTER.mp4'),
                      (variant['scene'], 'DREAM_HOUSE_V2_NATIVE_SCENE.blend')]:
        relative = row.get('path', row.get('name'))
        source = checked(delivery, {**row, 'path': relative})
        shutil.copy2(source, output / name)
    auxiliary = {row['path']: checked(delivery, row) for row in variant['auxiliary_files']}
    assert len(auxiliary) == 29
    auxiliary_report = zip_exact(output / 'DREAM_HOUSE_V2_NATIVE_TRANSITION_PLATES.zip', auxiliary)
    evidence = {'archive_request.json': args.request, 'render_plan.json': plan_path,
                'delivery_receipt.json': delivery / 'delivery_receipt.json',
                'finish.receipt.json': delivery / report['finished_video']['receipt'],
                'frame_manifest.json': delivery / variant['frame_manifest']['path'],
                'CHARACTER_LIBRARY_MANIFEST.json': archive_output / 'CHARACTER_LIBRARY_MANIFEST.json',
                'CHARACTER_ARCHIVE_RECEIPT.json': archive_output / 'ARCHIVE_RECEIPT.json',
                'PUBLICATION_INPUT_VERIFICATION.json': work / 'PUBLICATION_INPUT_VERIFICATION.json'}
    for path in (work / 'committed_evidence').rglob('*'):
        if path.is_file():
            evidence['committed_evidence/' + path.relative_to(work / 'committed_evidence').as_posix()] = path
    evidence_report = zip_exact(output / 'DREAM_HOUSE_V2_FINAL_QA_EVIDENCE.zip', evidence)
    verify_frozen_sources(request, plan)
    files = [{'name': p.name, 'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.iterdir()) if p.is_file()]
    for row in files:
        release_size_ok(row['bytes'])
    manifest = {'schema': 1, 'status': 'REVIEWED_FINAL_PRESERVATION_PACKAGE',
                'request_sha256': sha(args.request), 'native_render_commit': request['native_render_commit'],
                'native_source_id': request['native_source_id'], 'qa_checkpoint_commit': request['qa_checkpoint_commit'],
                'postproduction_commit': request['postproduction_commit'],
                'postproduction_source_hashes': request['postproduction_source_hashes'],
                'final_video_sha256': request['final_video']['sha256'],
                'rights_manifest_sha256': request['rights_manifest']['sha256'],
                'rights_audit_binding': gate['rights_audit_binding'],
                'qa_verdicts': request['qa_verdicts'], 'technical_verification': request['technical_verification'],
                'native_dependency_hashes': plan['variant_dependency_hashes']['V2'],
                'source_code_location': f'https://github.com/{REPOSITORY}/tree/{request["native_render_commit"]}',
                'qa_code_location': f'https://github.com/{REPOSITORY}/tree/{request["qa_checkpoint_commit"]}',
                'preservation_workflow_commit': os.environ['GITHUB_SHA'],
                'preservation_workflow_run_id': os.environ['GITHUB_RUN_ID'],
                'character_libraries': library, 'reusable_assets': asset_report,
                'auxiliary_plates': auxiliary_report, 'qa_evidence': evidence_report,
                'files': files, 'audio_status': gate['audio_status'],
                'movie_promoted_without_reencoding': True,
                'native_scene_note': f'One packed actual production scene plus the complete 23-shot source builders and {library["actor_archives"]} character archives; this is not a claim of 23 full-environment blend files.'}
    write_json(output / 'PRESERVATION_MANIFEST.json', manifest)
    release_size_ok((output / 'PRESERVATION_MANIFEST.json').stat().st_size)
    print(json.dumps({'status': manifest['status'], 'release_file_count': len(files) + 1,
                      'total_bytes': sum(x['bytes'] for x in files), 'rendered': False}))


def release_asset_equal(metadata, expected):
    assert metadata['name'] == expected['name'] and metadata['state'] == 'uploaded'
    assert metadata['size'] == expected['bytes'], 'Existing same-name release asset size conflicts; no overwrite'
    assert metadata.get('digest') == 'sha256:' + expected['sha256'], 'Existing same-name release asset SHA conflicts; no overwrite'


def verify_remote_asset(metadata, expected, directory):
    release_asset_equal(metadata, expected)
    destination = directory / expected['name']
    with destination.open('wb') as stream:
        subprocess.run(['gh', 'api', '-H', 'Accept: application/octet-stream',
                        f'repos/{REPOSITORY}/releases/assets/{metadata["id"]}'], stdout=stream, check=True)
    assert destination.stat().st_size == expected['bytes'] and sha(destination) == expected['sha256']
    destination.unlink()
    return {'asset_id': metadata['id'], **expected, 'downloaded_bytes_verified': True,
            'url': metadata['browser_download_url']}


def publish(args):
    ci_only(); request = load_request(args.request); work = args.work.resolve()
    gate = json.loads((work / 'PUBLICATION_INPUT_VERIFICATION.json').read_text())
    assert gate['request_sha256'] == sha(args.request)
    output = work / 'release_files'; manifest_path = output / 'PRESERVATION_MANIFEST.json'
    manifest = json.loads(manifest_path.read_text())
    assert manifest['request_sha256'] == sha(args.request)
    assert manifest['final_video_sha256'] == request['final_video']['sha256']
    expected = manifest['files'] + [{'name': manifest_path.name, 'bytes': manifest_path.stat().st_size, 'sha256': sha(manifest_path)}]
    assert len(expected) == len({row['name'] for row in expected})
    for row in expected:
        release_size_ok(row['bytes'])
        checked(output, {**row, 'path': row['name']})
    tag = request['release']['tag']
    reference = api(f'repos/{REPOSITORY}/git/ref/tags/{tag}', optional=True)
    if reference is None:
        reference = api(f'repos/{REPOSITORY}/git/refs', 'POST', {'ref': 'refs/tags/' + tag, 'sha': request['native_render_commit']})
    obj = reference['object']
    for unused in range(4):
        if obj['type'] == 'commit':
            break
        assert obj['type'] == 'tag'
        obj = api(f'repos/{REPOSITORY}/git/tags/{obj["sha"]}')['object']
    assert obj['type'] == 'commit' and obj['sha'] == request['native_render_commit'], 'Release tag points elsewhere; never move it'
    body = ('Dream House V2 final: 599 frames, 24 FPS, 1080 × 1920.\n\n'
            + 'Native render commit: ' + request['native_render_commit'] + '\n'
            + 'QA checkpoint commit: ' + request['qa_checkpoint_commit'] + '\n'
            + 'Native source ID: ' + request['native_source_id'] + '\n'
            + 'Final video SHA256: ' + request['final_video']['sha256'] + '\n'
            + 'Preservation request SHA256: ' + sha(args.request) + '\n\n'
            + 'Three committed full-film review verdicts and the exact original AAC technical report are included. '
            + 'Audio listening approval is not inferred from technical identity. '
            + 'The final movie is promoted without re-encoding. Third-party asset licenses and attribution remain included.\n')
    pages = subprocess.check_output(['gh', 'api', f'repos/{REPOSITORY}/releases', '--paginate', '--slurp'])
    matches = [release for page in json.loads(pages) for release in page if release['tag_name'] == tag]
    assert len(matches) <= 1
    release = matches[0] if matches else api(f'repos/{REPOSITORY}/releases', 'POST', {
        'tag_name': tag, 'target_commitish': request['native_render_commit'],
        'name': request['release']['title'], 'body': body, 'draft': True,
        'prerelease': False, 'make_latest': 'false'})
    assert release['body'] == body and release['name'] == request['release']['title'], 'Existing release metadata differs; no overwrite'
    verified = []
    with tempfile.TemporaryDirectory(prefix='release-readback-') as temp:
        for row in expected:
            release = api(f'repos/{REPOSITORY}/releases/{release["id"]}')
            existing = [asset for asset in release['assets'] if asset['name'] == row['name']]
            assert len(existing) <= 1
            if not existing:
                assert release['draft'] is True, 'An already-published release is incomplete; no silent asset addition'
                subprocess.run(['gh', 'release', 'upload', tag, str(output / row['name']), '--repo', REPOSITORY], check=True)
                release = api(f'repos/{REPOSITORY}/releases/{release["id"]}')
                existing = [asset for asset in release['assets'] if asset['name'] == row['name']]
                assert len(existing) == 1
            verified.append(verify_remote_asset(existing[0], row, Path(temp)))
        readback_path = output / 'RELEASE_ASSET_READBACK.json'
        write_json(readback_path, {
            'schema': 1, 'status': 'ALL_PRESERVATION_PAYLOADS_READBACK_VERIFIED',
            'release_id': release['id'], 'tag': tag,
            'native_render_commit': request['native_render_commit'],
            'qa_checkpoint_commit': request['qa_checkpoint_commit'],
            'native_source_id': request['native_source_id'],
            'final_video_sha256': request['final_video']['sha256'],
            'request_sha256': sha(args.request), 'payload_assets': verified,
            'audio_status': gate['audio_status'],
            'publication_order': 'Publish only after this receipt asset itself has also passed byte readback.'})
        readback = {'name': readback_path.name, 'bytes': readback_path.stat().st_size,
                    'sha256': sha(readback_path)}
        release_size_ok(readback['bytes'])
        release = api(f'repos/{REPOSITORY}/releases/{release["id"]}')
        existing = [asset for asset in release['assets'] if asset['name'] == readback['name']]
        assert len(existing) <= 1
        if not existing:
            assert release['draft'] is True, 'Published release lacks its verification receipt; no blind addition'
            subprocess.run(['gh', 'release', 'upload', tag, str(readback_path), '--repo', REPOSITORY], check=True)
            release = api(f'repos/{REPOSITORY}/releases/{release["id"]}')
            existing = [asset for asset in release['assets'] if asset['name'] == readback['name']]
            assert len(existing) == 1
        verified.append(verify_remote_asset(existing[0], readback, Path(temp)))
    # Publication is the final mutation, after every exact-byte readback succeeds.
    if release['draft']:
        release = api(f'repos/{REPOSITORY}/releases/{release["id"]}', 'PATCH', {'draft': False, 'make_latest': 'false'})
    assert release['draft'] is False and release['tag_name'] == tag
    write_json(work / 'GITHUB_PRESERVATION_RECEIPT.json', {
        'schema': 1, 'status': 'FINAL_RELEASE_ASSETS_DOWNLOADED_AND_VERIFIED',
        'release_id': release['id'], 'release_url': release['html_url'], 'tag': tag,
        'native_render_commit': request['native_render_commit'],
        'qa_checkpoint_commit': request['qa_checkpoint_commit'],
        'request_sha256': sha(args.request), 'assets': verified,
        'native_rendered': False, 'same_name_asset_overwrite_allowed': False,
        'audio_status': gate['audio_status']})
    print(json.dumps({'release_url': release['html_url'], 'verified_assets': len(verified), 'published': True}))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=['prepare', 'build', 'publish'])
    parser.add_argument('--request', type=Path, default=Path('infra/archive_request.json'))
    parser.add_argument('--work', type=Path, default=Path('preservation'))
    args = parser.parse_args()
    {'prepare': prepare, 'build': build, 'publish': publish}[args.phase](args)


if __name__ == '__main__':
    main()
