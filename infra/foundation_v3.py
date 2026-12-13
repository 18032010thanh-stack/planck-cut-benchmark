"""Explicit dependency closure for the user's active, rebuilt single V2 scene.

This profile never imports the archived casual-walker/face-paint pipeline. It
binds authored scene source, declared data and exact downloaded asset identities.
"""
from pathlib import Path
import ast
import hashlib
import json
import re
import sys

PROFILE = 'foundation_v3'
MANIFEST = 'infra/foundation_v3_dependencies.json'
ASSET_LOCK = 'infra/foundation_v3_assets.json'
MODEL_LOCK = 'infra/foundation_v3_model_locks.json'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def repository_path(root, relative):
    p = Path(relative)
    if p.is_absolute() or '..' in p.parts:
        raise ValueError('Use a confined repository-relative dependency path: ' + str(relative))
    result = (Path(root) / p).resolve()
    result.relative_to(Path(root).resolve())
    return result


def audit_local_imports(root, manifest):
    """Catch undeclared local modules and the known rejected legacy input path."""
    root = Path(root).resolve()
    declared = set(manifest['scene_paths'])
    import_roots = [repository_path(root, p) for p in manifest['import_roots']]
    external = set(sys.stdlib_module_names) | set(manifest['allowed_external_modules'])
    findings = []
    forbidden = ['V2/build.py', 'make_face_texture', 'casual-walker',
                 'asset_locks_V2.json', 'hero_face_paint.png', 'friend_face_paint.png']
    for relative in manifest['audited_python_paths']:
        p = repository_path(root, relative)
        source = p.read_text()
        tree = ast.parse(source, filename=relative)
        docstrings = set()
        for scope in [tree] + [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]:
            if scope.body and isinstance(scope.body[0], ast.Expr) and isinstance(scope.body[0].value, ast.Constant):
                docstrings.add(id(scope.body[0].value))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
                for token in forbidden:
                    if token in node.value:
                        raise ValueError(f'Foundation source still depends on a rejected/historical input: {relative}: {token}')
            imports = []
            if isinstance(node, ast.Import):
                imports = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports = [node.module]
            for name in imports:
                candidates = [p.parent / (name.replace('.', '/') + '.py')]
                candidates += [base / (name.replace('.', '/') + '.py') for base in import_roots]
                local = next((c.resolve() for c in candidates if c.is_file()), None)
                if local is not None:
                    local_relative = str(local.relative_to(root))
                    if local_relative not in declared:
                        raise ValueError(f'Undeclared local scene import: {relative} imports {local_relative}')
                    findings.append({'importer': relative, 'module': name, 'path': local_relative})
                elif name.split('.')[0] not in external:
                    raise ValueError(f'Unresolved scene import, declare/lock it explicitly: {relative}: {name}')
    return findings


def read_manifests(root=Path('.'), require_ready=True):
    root = Path(root)
    manifest = json.loads(repository_path(root, MANIFEST).read_text())
    assets = json.loads(repository_path(root, ASSET_LOCK).read_text())
    models = json.loads(repository_path(root, MODEL_LOCK).read_text())
    for document in [manifest, assets, models]:
        if document.get('dependency_profile') != PROFILE or document.get('variant') != 'V2':
            raise ValueError('Invalid foundation profile/variant manifest')
    if require_ready and manifest.get('status') != 'READY_FOR_ROOT_REQUEST':
        raise ValueError('Foundation dependency closure is not frozen/ready: ' + manifest.get('status', 'MISSING'))
    if models.get('selection_approved_by') != 'root':
        raise ValueError('Foundation model selection needs the explicit root selection, never all historical assets')
    ids = [a['id'] for a in models['assets']]
    if len(ids) != len(set(ids)) or 'casual-walker' in ids or 'sky-cumulus-towers' in ids:
        raise ValueError('Invalid or rejected model in the new foundation closure')
    for source in assets['source_manifests']:
        p = repository_path(root, source['path'])
        if sha(p) != source['sha256']:
            raise ValueError('Source manifest changed; refresh the reviewed asset lock: ' + source['path'])
    return manifest, assets, models


def dependency_paths(root=Path('.'), require_ready=True):
    manifest, assets, _ = read_manifests(root, require_ready)
    paths = set(manifest['scene_paths']) | set(manifest['preparation_paths'])
    paths |= {MANIFEST, ASSET_LOCK, MODEL_LOCK, 'infra/foundation_v3.py'}
    paths |= {a['path'] for a in assets['source_manifests']}
    paths |= {a['path'] for a in assets.get('authored_inputs', [])}
    return sorted(paths), manifest, assets


def dependencies_for_foundation(source_hashes, request, variant, root=Path('.')):
    if variant != 'V2' or request.get('variants') != ['V2']:
        raise ValueError('The new foundation profile only supports the active V2 variant')
    config = request.get('variant_config', {}).get('V2', {})
    if config.get('builder') != 'V2/foundation/build_v3.py':
        raise ValueError('foundation_v3 requires the new coherent-scene adapter')
    if request.get('auxiliary_render') and request.get('stage') == 'probe':
        auxiliary = request.get('auxiliary_probe', {})
        families = {'hero_plates': [141, 161], 'park_plate': [155, 155],
                    'warehouse_plates': [155, 161]}
        if (not isinstance(auxiliary, dict)
                or auxiliary.get('mode') != 'NATIVE_DISSOLVE_141_161'
                or auxiliary.get('expected_images') != 29
                or auxiliary.get('families') != families):
            raise ValueError('Auxiliary probes must declare exactly the 21 hero, 1 park and 7 warehouse images')
        reason = auxiliary.get('reason')
        evidence = request.get('evidence_targets')
        if (not isinstance(reason, str) or len(reason.strip()) < 60
                or not isinstance(evidence, list) or not evidence
                or any(not isinstance(item, str) or len(item.strip()) < 20 for item in evidence)):
            raise ValueError('Auxiliary probes require a concrete reason and actual visual/motion evidence targets')
        frames = request.get('frames', [])
        rendered = request.get('render_frames', {}).get('V2', frames)
        if not set(range(141, 162)).issubset(frames) or 155 not in rendered:
            raise ValueError('Native dissolve probes must request beauty141–161 and newly render155 to create all29 auxiliary images')
    # The user requires real motion/effect evidence before full599 production.
    # scope_policy retains the48-beauty-frame probe cap; the explicit exception
    # above admits only build_v3's existing29 native dissolve images. It changes
    # neither the phase nor source-bound graphics/motion/full-preview gates.
    # No legacy character pipeline is used.
    commands = config.get('prepare_commands', [])
    if not commands or any(c[:2] != ['python', 'infra/prepare_foundation_v3.py'] for c in commands):
        raise ValueError('Use only the foundation preparation entry point; no legacy face or builder fallback')
    required, manifest, assets = dependency_paths(root)
    extras = request.get('additional_scene_dependencies', {}).get(variant, [])
    if extras:
        raise ValueError('Declare new foundation inputs in its reviewed dependency manifest, not an unreviewed request extension')
    missing = [p for p in required if p not in source_hashes]
    if missing:
        raise ValueError('Missing foundation dependency: ' + ', '.join(missing))
    for item in assets.get('authored_inputs', []):
        if source_hashes[item['path']] != item['sha256']:
            raise ValueError('Authored input changed: ' + item['path'])
        if repository_path(root, item['path']).stat().st_size != item['bytes']:
            raise ValueError('Authored input size changed: ' + item['path'])
    audit_local_imports(root, manifest)
    return {p: source_hashes[p] for p in required}


def asset_cache_key(root=Path('.')):
    manifest, _, _ = read_manifests(root)
    paths = sorted(set(manifest['preparation_paths']) | {ASSET_LOCK, MODEL_LOCK})
    identity = {p: sha(repository_path(root, p)) for p in paths}
    return 'dreamhouse-foundation-v3-assets-' + hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
