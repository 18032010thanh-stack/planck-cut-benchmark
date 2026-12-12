"""Bounded integrity/preparation regression, no network, Blender or source writes."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

from foundation_v3 import audit_local_imports, repository_path

WORKSPACE = Path(__file__).resolve().parents[1]


def local(relative):
    return WORKSPACE / relative if relative.startswith('infra/') else WORKSPACE / 'project' / relative


def main():
    manifest = json.loads(local('infra/foundation_v3_dependencies.json').read_text())
    assets = json.loads(local('infra/foundation_v3_assets.json').read_text())
    models = json.loads(local('infra/foundation_v3_model_locks.json').read_text())
    paths = set(manifest['scene_paths'] + manifest['preparation_paths'])
    paths |= {'infra/foundation_v3.py', 'infra/foundation_v3_dependencies.json',
              'infra/foundation_v3_assets.json', 'infra/foundation_v3_model_locks.json',
              'infra/plan.py', 'infra/reuse_policy.py', 'infra/scope_policy.py',
              'shared/production_scope.json'}
    paths |= {a['path'] for a in assets['source_manifests'] + assets['authored_inputs'] + assets['derived_inputs']}
    for asset in assets['downloads'] + models['assets']:
        paths.add(asset['path'])
        paths |= {m['path'] for m in asset.get('extract_members', [])}
        if asset.get('decoded_path'):
            paths |= {asset['decoded_path'], asset['decoded_path'] + '.conversion.json'}
    report = {'status': 'RUNNING', 'render_started': False, 'network_used': False,
              'tests': {}, 'scope': 'Infrastructure/integrity only; not a scene or visual approval'}
    with tempfile.TemporaryDirectory(prefix='foundation_test_', dir=WORKSPACE / 'infra') as tmp:
        root = Path(tmp)
        for relative in paths:
            source = local(relative)
            if not source.is_file():
                continue
            dest = root / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            if source.suffix in {'.py', '.json', '.txt', '.sh', '.cjs', '.md'}:
                shutil.copyfile(source, dest)  # Freeze editable source at test start.
            else:
                os.link(source, dest)  # Immutable asset inputs; no binary duplication.
        command = [sys.executable, str(root / 'infra/prepare_foundation_v3.py'),
                   '--root', str(root), '--verify-only', '--allow-draft',
                   '--receipt', 'infra/TEST_PREPARATION_RECEIPT.json']
        result = subprocess.run(command, capture_output=True, text=True)
        report['tests']['existing_asset_integrity'] = {'returncode': result.returncode,
            'stdout': result.stdout[-4000:], 'stderr': result.stderr[-4000:]}
        report['tests']['existing_asset_integrity']['pass'] = result.returncode == 0
        if (root / 'infra/TEST_PREPARATION_RECEIPT.json').exists():
            report['preparation_receipt'] = json.loads((root / 'infra/TEST_PREPARATION_RECEIPT.json').read_text())
        for bad in ['../escape', '/tmp/escape', 'V2/../../escape']:
            try:
                repository_path(root, bad)
                report['tests']['confined_path_' + bad] = False
            except (ValueError, AssertionError):
                report['tests']['confined_path_' + bad] = True
        missing = [p for p in manifest['scene_paths'] if not (root / p).is_file()]
        report['scene_closure_missing'] = missing
        audited = dict(manifest)
        audited['audited_python_paths'] = [p for p in manifest['audited_python_paths'] if (root / p).is_file()]
        try:
            imports = audit_local_imports(root, audited)
            report['scene_import_audit'] = {'pass': True, 'imports': imports}
        except Exception as exc:
            report['scene_import_audit'] = {'pass': False, 'blocker': repr(exc)}
        from prepare_foundation_v3 import valid
        cloth = assets['authored_inputs'][0]
        corrupt_identity = dict(cloth, sha256='0' * 64)
        report['tests']['wrong_authored_hash_rejected'] = not valid(root / cloth['path'], corrupt_identity)
        # The scanned glTF must reference only explicitly locked local bytes.
        gltf_rel = 'V2/foundation/ruin_assets/bark_debris_01/bark_debris_01_2k.gltf'
        gltf = json.loads((root / gltf_rel).read_text())
        locked = {a['path'] for a in assets['downloads']}
        external = [str(Path(gltf_rel).parent / item['uri']) for group in ['buffers', 'images']
                    for item in gltf.get(group, []) if 'uri' in item and not item['uri'].startswith('data:')]
        report['tests']['gltf_external_closure'] = {'pass': all(p in locked for p in external), 'paths': external}
        if not missing and report['scene_import_audit']['pass'] and manifest['status'] == 'READY_FOR_ROOT_REQUEST':
            # Plan before preparation, as on a clean GitHub checkout: downloaded
            # binary inputs must not be needed to determine scene identity.
            for asset in assets['downloads'] + models['assets']:
                (root / asset['path']).unlink(missing_ok=True)
                for member in asset.get('extract_members', []):
                    (root / member['path']).unlink(missing_ok=True)
                if asset.get('decoded_path'):
                    (root / asset['decoded_path']).unlink(missing_ok=True)
                    (root / (asset['decoded_path'] + '.conversion.json')).unlink(missing_ok=True)
            for asset in assets['derived_inputs']:
                (root / asset['path']).unlink(missing_ok=True)
            request = {'authorized': True, 'request_id': 'local-foundation-planner-integrity-test',
                       'dependency_profile': 'foundation_v3', 'variants': ['V2'], 'stage': 'probe',
                       'total_frames': 599, 'fps': 24, 'width': 1080, 'height': 1920, 'samples': 32,
                       'frames': [7, 24, 45, 80, 135, 194, 220, 358, 489, 516, 588],
                       'chunk_frames': 20, 'probe_frames_per_job': 1, 'max_parallel': 3,
                       'render_timeout_minutes': 15, 'save_blend_once': False,
                       'foundation_scope': 'Read-only local planner integrity test for the rebuilt V2 source closure.',
                       'evidence_targets': ['No render or dispatch; test exact dependency/asset binding only'],
                       'variant_config': {'V2': {'builder': 'V2/foundation/build_v3.py',
                           'prepare_commands': [['python', 'infra/prepare_foundation_v3.py', '--workers', '4']]}}}
            request_path = root / 'infra/local_test_request.json'
            request_path.write_text(json.dumps(request))
            result = subprocess.run([sys.executable, 'infra/plan.py', 'infra/local_test_request.json'],
                                    cwd=root, capture_output=True, text=True)
            report['tests']['cold_checkout_planner'] = {'pass': result.returncode == 0,
                'stdout': result.stdout[-2500:], 'stderr': result.stderr[-4000:], 'render_dispatched': False}
            if result.returncode == 0:
                plan = json.loads((root / 'render_plan.json').read_text())
                report['tests']['cold_checkout_planner']['scene_dependency_count'] = len(plan['variant_dependency_hashes']['V2'])
                report['tests']['cold_checkout_planner']['source_id'] = plan['variant_source_ids']['V2']
                # An unrelated archived V1/post-only change must not invalidate
                # the current V2's scene dependency fingerprint.
                (root / 'V1').mkdir(exist_ok=True)
                (root / 'V1/build.py').write_text('# archived unrelated data\n')
                (root / 'shared/POSTPRODUCTION.md').write_text('Post-only documentation changed\n')
                repeat = subprocess.run([sys.executable, 'infra/plan.py', 'infra/local_test_request.json'],
                                        cwd=root, capture_output=True, text=True)
                second = json.loads((root / 'render_plan.json').read_text())
                report['tests']['unrelated_archived_source_excluded'] = repeat.returncode == 0 and plan['variant_source_ids']['V2'] == second['variant_source_ids']['V2']
    report['status'] = 'INTEGRITY_CHECKS_COMPLETE_SCENE_CLOSURE_NOT_FROZEN'
    (WORKSPACE / 'infra/FOUNDATION_V3_PREPARATION_TEST.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k not in ['preparation_receipt', 'tests']}, indent=2))
    assert report['tests']['existing_asset_integrity']['pass'], report['tests']['existing_asset_integrity']
    assert report['tests']['gltf_external_closure']['pass']
    assert report['tests']['wrong_authored_hash_rejected']
    if 'cold_checkout_planner' in report['tests']:
        assert report['tests']['cold_checkout_planner']['pass'], report['tests']['cold_checkout_planner']
        assert report['tests']['unrelated_archived_source_excluded']


if __name__ == '__main__':
    main()
