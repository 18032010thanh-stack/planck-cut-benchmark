"""Copy explicitly pinned Character & Motion Master inputs into a deterministic ZIP.

No Blender, drawing, rendering, transcoding, publication, or quality inference is
performed. The only network operations are authenticated GitHub reads. A request
is supplied separately; this module never creates a request or a PASS record.

CLI: validate|build --request production/master_bundle_request.json
                   [--output master-bundle]
`validate` is an offline structural check, not a source/artifact/visual pass.
`build` requires the exact committed request in this repository's GitHub workflow.

Schemas and a complete field guide are in the private MASTER_BUNDLE_USAGE.md.
Request: pip.character-master-request/v1, id, implementation_sha256 (four exact
paths), selection {path,sha256}. Selection: pip.character-master-selection/v1,
repository, branch, version, requested_status CANDIDATE|FROZEN, source_commit,
public_name, source_files, support_documents, generated_license_file, artifacts,
native_libraries, templates, approved_template_ids, restricted_template_ids,
evidence, freeze_review. No wildcard source selection is accepted.

Review inputs use pip.character-master-review/v1. Resource review is required
even for candidate .blend copies; actual visual approval is separate. A frozen
bundle requires one supplied, byte-pinned A1 whole-result review plus every approved entry's
native review, exact subject hashes, domain and (for reusable entries) retarget
evidence. The legacy `rounds` field contains only A1; concrete fix checks may be
recorded in its evidence without inventing additional whole-result reviews.
The builder checks these attestations; it does not perform their QA.

The source catalog's original candidate/status text is copied unchanged. The
generated MASTER_CATALOG.json alone states the supplied bounded release policy.
Anything outside its explicit approved entry/symbol/domain list remains
restricted, including imported raster utilities and obsolete bindings_v02.
"""

from __future__ import annotations

import argparse
import ast
import base64
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from production import package_release as release
from stage.provenance import canonical_sha256, validate_record

require = release.require
digest = release.digest
full_hash = release.full_hash
json_bytes = release.json_bytes
read_json = release.read_json
safe_member = release.safe_member
positive = release.positive

REPOSITORY = release.REPOSITORY
BRANCH = release.BRANCH
WORKFLOW = '.github/workflows/pip-master-bundle.yml'
REQUEST = 'production/master_bundle_request.json'
IMPLEMENTATION = {'production/build_master_bundle.py', 'production/package_release.py',
                  'stage/provenance.py', WORKFLOW}
MAX_PRODUCT = 2 * 1024 ** 3 - 1
MAX_TEXT = 16 * 1024 ** 2
MAX_ARCHIVE = 16 * 1024 ** 3
GENERATED = {'MASTER_MANIFEST.json', 'MASTER_CATALOG.json', 'MASTER_README.md'}
OUTPUT_RESERVED = {'MASTER_INVENTORY.json', 'MASTER_BUILD.json', 'SHA256SUMS.txt'}
JAW = {'audio/jaw.json', 'stage/mix5/jaw5.json'}
CORE = {'ink.py', 'figure.py', 'action.py', 'test.py', 'edit.py',
        'stage/meshink.py', 'stage/build.py', 'stage/structure.py',
        'stage/warehouse.py', 'stage/pair.py', 'stage/shutter.py',
        'motion_master/library.json', 'motion_master/solve.py',
        'motion_master/action_templates.py', 'motion_master/reference_contracts.json',
        'motion_master/library_v02.json', 'MANIFEST.json', 'production/requirements.txt',
        'character_master/README.md', 'character_master/catalog.json',
        'motion_master/README.md', 'motion_master/V02_USAGE.md', *JAW}
COMMON_RUNTIME = {'ink.py', 'figure.py', 'action.py', 'test.py', 'edit.py',
                  'stage/meshink.py', 'stage/build.py', 'stage/structure.py',
                  'MANIFEST.json', 'production/requirements.txt', *JAW}
CATALOGS = {'character_master/catalog.json', 'motion_master/library.json',
            'motion_master/library_v02.json'}
RASTER = {'ink.begin', 'ink.finish', 'ink.paint', 'edit.Film', 'edit.comp',
          'edit.pan', 'edit.banner', 'edit.subtitle', 'edit.titlecard'}
OBSOLETE = {'bindings_v02.py', 'bindings_v02.json'}
TEXT_SUFFIXES = {'.py', '.json', '.md', '.txt', '.csv', '.toml', '.yaml', '.yml', '.svg'}
REVIEW_FLAGS = ('actor_only', 'native_2d_drawings', 'reference_media_excluded',
                'environment_assets_excluded', 'external_resources_absent',
                'packed_resources_checked', 'no_ai_generated_images')


def object_keys(value, required, optional=()):
    require(isinstance(value, dict), 'Expected an object')
    require(set(required) <= set(value) and set(value) <= set(required) | set(optional),
            'Missing or unsupported keys: ' + str(sorted(set(value) ^ set(required))))


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}', value),
            'Invalid identifier')
    return value


def frame_list(value):
    require(isinstance(value, list) and value and len(value) <= 599
            and all(type(f) is int and 1 <= f <= 599 for f in value)
            and value == sorted(set(value)), 'Frames must be a sorted unique bounded list')
    return value


def pin(value, path_key):
    safe_member(value[path_key])
    full_hash(value['sha256'], 'Pinned file hash')
    positive(value['bytes'], 'Pinned file size', MAX_TEXT)


def package_path(value):
    safe_member(value)
    require(value not in GENERATED, 'A selected input shadows a generated file')
    parts = PurePosixPath(value).parts
    forbidden = release.FORBIDDEN_PARTS - {'audio'} if value == 'audio/jaw.json' else release.FORBIDDEN_PARTS
    require(not any(p.casefold() in forbidden or p.startswith('.') for p in parts),
            'Reference, audio media, hidden or intermediate package path: ' + value)
    return value


def source_scope(selection):
    return canonical_sha256({x['path']: x['sha256'] for x in selection['source_files']})


def content_scope(selection):
    # Freeze evidence cannot hash itself. Bind everything that controls payload,
    # API and approval, excluding only its own separately pinned review input.
    value = {k: v for k, v in selection.items() if k != 'freeze_review'}
    freeze_id = selection.get('freeze_review')
    value['evidence'] = [x for x in value['evidence'] if x['id'] != freeze_id]
    freeze = next((x for x in selection['evidence'] if x['id'] == freeze_id), None)
    if freeze and freeze['source'] == 'artifact':
        # The freeze record's archive hash also contains the record itself.
        # Validation requires this to be a dedicated review artifact.
        value['artifacts'] = [a for a in value['artifacts'] if a['artifact_id'] != freeze['artifact_id']]
    return canonical_sha256(value)


def validate_selection(s):
    object_keys(s, ('schema', 'repository', 'branch', 'version', 'requested_status',
                   'source_commit', 'public_name', 'source_files', 'support_documents',
                   'generated_license_file', 'artifacts', 'native_libraries', 'templates',
                   'approved_template_ids', 'restricted_template_ids', 'evidence', 'freeze_review'))
    require(s['schema'] == 'pip.character-master-selection/v1', 'Unknown selection schema')
    require(s['repository'] == REPOSITORY and s['branch'] == BRANCH, 'Wrong repository or branch')
    full_hash(s['source_commit'], 'Master source commit', 40)
    identifier(s['version'])
    release.public_name(s['public_name'])
    require(s['public_name'].endswith('.zip'), 'The master product must be a ZIP')
    require(s['requested_status'] in ('CANDIDATE', 'FROZEN'), 'Unknown requested status')
    files, paths = {}, set()
    require(isinstance(s['source_files'], list) and len(s['source_files']) <= 512, 'Too many source files')
    for item in s['source_files']:
        object_keys(item, ('path', 'sha256', 'bytes', 'role', 'origin', 'license_file'))
        name = package_path(item['path'])
        require(name.casefold() not in paths, 'Duplicate/case-conflicting source path')
        paths.add(name.casefold())
        full_hash(item['sha256'], 'Source file hash')
        positive(item['bytes'], 'Source file size', MAX_TEXT)
        require(PurePosixPath(name).suffix.lower() in TEXT_SUFFIXES, 'Source media/binary input forbidden')
        require(item['role'] in ('source', 'metadata', 'documentation', 'license'), 'Invalid source role')
        require(item['origin'] in ('project', 'licensed_asset'), 'Unknown origin')
        require(item['role'] == 'source' if name.endswith('.py') else True, 'Python must retain source role')
        require(item['role'] == 'metadata' if name in JAW else True, 'Jaw JSON is metadata only')
        release.public_name(item['license_file'])
        files[name] = item
    require(CORE <= files.keys(), 'Missing runtime/documentation closure: ' + str(sorted(CORE - files.keys())))
    support, roles = {}, set()
    for item in s['support_documents']:
        object_keys(item, ('path', 'public_name', 'role'))
        require(item['path'] in files, 'Support document missing from pinned source list')
        name = release.public_name(item['public_name'])
        require(name.casefold() not in support, 'Duplicate support document name')
        require(name.casefold() not in {p.casefold() for p in OUTPUT_RESERVED | {s['public_name']}},
                'Support filename collides with a generated output/product')
        require(item['role'] in ('license', 'credits'), 'Unsupported support document role')
        require(PurePosixPath(item['path']).suffix.lower() in ('.txt', '.md', '.json'), 'Support document must be text')
        if item['role'] == 'license':
            require(files[item['path']]['role'] == 'license', 'License document has wrong source role')
        support[name.casefold()] = item
        roles.add(item['role'])
    require(roles == {'license', 'credits'}, 'Explicit rights/license and credits documents are required')
    licenses = {x['public_name'] for x in s['support_documents'] if x['role'] == 'license'}
    require(s['generated_license_file'] in licenses, 'Generated metadata needs an explicit rights notice')
    require(all(x['license_file'] in licenses for x in files.values()), 'Source file lacks its pinned rights/license document')
    artifacts = {}
    for a in s['artifacts']:
        object_keys(a, ('artifact_id', 'name', 'sha256', 'bytes', 'run_id', 'run_attempt',
                        'head_sha', 'head_branch', 'workflow_path', 'producer_job_id'))
        key = positive(a['artifact_id'], 'Artifact ID')
        require(key not in artifacts, 'Duplicate artifact ID')
        release.label(a['name'], 'Artifact name')
        full_hash(a['sha256'], 'Artifact archive hash')
        positive(a['bytes'], 'Artifact archive size', MAX_ARCHIVE)
        positive(a['run_id'], 'Run ID'); positive(a['run_attempt'], 'Run attempt')
        positive(a['producer_job_id'], 'Producing job ID')
        full_hash(a['head_sha'], 'Artifact head SHA', 40)
        require(a['head_branch'] == BRANCH and re.fullmatch(r'\.github/workflows/[\w-]+\.ya?ml', a['workflow_path']),
                'Wrong native artifact branch or workflow path')
        artifacts[key] = a
    require(artifacts, 'No native artifact allowlist')
    evidence = {}
    for item in s['evidence']:
        common = ('id', 'kind', 'source', 'sha256', 'bytes')
        object_keys(item, common + (('path',) if item['source'] == 'repository' else ('artifact_id', 'member')))
        identifier(item['id'])
        require(item['id'] not in evidence and item['kind'] in ('resource', 'entry', 'freeze'), 'Duplicate/unknown evidence')
        require(item['source'] in ('repository', 'artifact'), 'Unknown evidence source')
        pin(item, 'path' if item['source'] == 'repository' else 'member')
        if item['source'] == 'repository':
            require(item['path'].startswith('production/master_bundles/') and item['path'].endswith('.json'),
                    'Repository reviews must be explicit JSON under production/master_bundles')
        else:
            require(item['artifact_id'] in artifacts and item['member'].endswith('.json'), 'Unlisted evidence artifact')
        evidence[item['id']] = item
    native, total = {}, sum(x['bytes'] for x in files.values())
    for n in s['native_libraries']:
        object_keys(n, ('id', 'artifact_id', 'member', 'path', 'sha256', 'bytes', 'role', 'origin',
                        'license_file', 'scene', 'frames', 'job_id', 'request', 'manifest_sha256',
                        'receipts', 'job_metadata', 'expected', 'source_dependencies',
                        'source_relation', 'resource_review'))
        identifier(n['id']); identifier(n['job_id'])
        require(n['id'] not in native and n['artifact_id'] in artifacts, 'Duplicate/unlisted native library')
        require(artifacts[n['artifact_id']]['workflow_path'] == '.github/workflows/pip-master.yml', 'Library must originate in the native master workflow')
        require(re.fullmatch(r'S\d{2}', n['scene']) and n['scene'] not in ('S07', 'S10', 'S18', 'S20', 'S21', 'S22'), 'Non-actor/unknown shot')
        require(n['member'] == n['scene'] + '_EDITABLE_CHARACTER_CANDIDATE.blend', 'Only actor-only export members may be copied')
        name = package_path(n['path'])
        require(name.startswith('native/') and name.endswith('.blend') and name.casefold() not in paths, 'Invalid/duplicate native member path')
        paths.add(name.casefold())
        full_hash(n['sha256'], 'Native member hash'); positive(n['bytes'], 'Native member size', MAX_PRODUCT)
        require(n['role'] == 'model' and n['origin'] == 'project' and n['license_file'] in licenses, 'Invalid native role/origin/license')
        require(isinstance(n['frames'], list) and len(n['frames']) == 2
                and all(type(v) is int for v in n['frames']) and 1 <= n['frames'][0] <= n['frames'][1] <= 599, 'Invalid full-shot interval')
        object_keys(n['request'], ('path', 'sha256', 'bytes')); pin(n['request'], 'path')
        require(n['request']['path'] == 'production/request.json', 'Native request path must be exact')
        full_hash(n['manifest_sha256'], 'Native MANIFEST hash')
        for field, member in (('receipts', 'metadata/receipts.json'), ('job_metadata', 'metadata/job.json')):
            object_keys(n[field], ('member', 'sha256', 'bytes')); pin(n[field], 'member')
            require(n[field]['member'] == member, 'Native metadata path must be exact')
        expected = n['expected']; require(isinstance(expected, list) and expected, 'Independent expected native frame pins are required')
        frame_list([x['frame'] for x in expected])
        for x in expected:
            object_keys(x, ('frame', 'pass', 'dependency_sha256', 'png_sha256', 'bytes'))
            require(n['frames'][0] <= x['frame'] <= n['frames'][1] and x['pass'] in ('integrated', 'foreground'), 'Invalid actor evidence frame/pass')
            full_hash(x['dependency_sha256'], 'Expected frame closure'); full_hash(x['png_sha256'], 'Expected PNG hash')
            positive(x['bytes'], 'Expected PNG bytes', MAX_PRODUCT)
        require(isinstance(n['source_dependencies'], dict) and n['source_dependencies'], 'Native source dependency pins required')
        for path, sha in n['source_dependencies'].items():
            require(path in files, 'Native source dependency missing from bundle closure: ' + path)
            full_hash(sha, 'Native source dependency hash')
        require(n['source_relation'] in ('EXACT_SOURCE', 'ARCHIVED_SAMPLE'), 'Native source relation must be explicit')
        require(n['resource_review'] in evidence and evidence[n['resource_review']]['kind'] == 'resource', 'Missing native packed-resource review')
        native[n['id']] = n; total += n['bytes']
    require(native and total < MAX_PRODUCT - 8 * 1024 ** 2, 'Empty native set or payload exceeds the sub-2GiB product budget')
    ids = []
    for t in s['templates']:
        object_keys(t, ('id', 'catalog_path', 'json_pointer', 'domain', 'reuse_scope', 'api', 'native_libraries', 'evidence_ids', 'restriction'))
        identifier(t['id']); require(t['id'] not in ids, 'Duplicate template ID'); ids.append(t['id'])
        require(t['catalog_path'] in CATALOGS and isinstance(t['json_pointer'], str) and t['json_pointer'].startswith('/'), 'Template needs an explicit source catalog pointer')
        release.label(t['domain'], 'Template domain', 1600)
        require(t['reuse_scope'] in ('shot_specific', 'reusable'), 'Unknown reuse scope')
        require(isinstance(t['restriction'], str) and len(t['restriction']) <= 2000, 'Invalid restriction')
        require(isinstance(t['api'], list) and t['api'] and len(set(t['api'])) == len(t['api']), 'Explicit API symbols required')
        for api in t['api']:
            require(isinstance(api, str) and re.fullmatch(r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+', api), 'Invalid API symbol')
            module, symbol = api.rsplit('.', 1)
            path = module.replace('.', '/') + '.py'
            require(path in files and PurePosixPath(path).name not in OBSOLETE and api not in RASTER, 'Unbundled/obsolete/raster API is forbidden')
            require(not symbol.startswith('_') and (module != 'edit' or symbol == 'mouth')
                    and (module != 'test' or symbol in ('close', 'rear'))
                    and (module != 'action' or symbol in ('say', 'opening'))
                    and not module.startswith('production.'), 'Raster/support entrypoint cannot become approved API')
        require(isinstance(t['native_libraries'], list) and len(set(t['native_libraries'])) == len(t['native_libraries'])
                and set(t['native_libraries']) <= native.keys(), 'Unknown/duplicate template native library')
        require(isinstance(t['evidence_ids'], list) and len(set(t['evidence_ids'])) == len(t['evidence_ids'])
                and all(e in evidence and evidence[e]['kind'] == 'entry' for e in t['evidence_ids']), 'Unknown/duplicate template review')
    require(ids, 'No explicit library template entries')
    approved, restricted = s['approved_template_ids'], s['restricted_template_ids']
    require(isinstance(approved, list) and isinstance(restricted, list)
            and len(set(approved)) == len(approved) and len(set(restricted)) == len(restricted)
            and not set(approved) & set(restricted) and set(approved) | set(restricted) == set(ids),
            'Approved/restricted template IDs must be an explicit disjoint partition')
    require(all(t['restriction'] for t in s['templates'] if t['id'] in restricted), 'Restricted entries need an actual reason/domain limit')
    if s['requested_status'] == 'CANDIDATE':
        require(not approved and s['freeze_review'] is None, 'Candidate construction cannot grant template approval')
    else:
        require(approved and s['freeze_review'] in evidence and evidence[s['freeze_review']]['kind'] == 'freeze', 'Frozen status needs a pinned freeze review and approved entries')
        freeze = evidence[s['freeze_review']]
        if freeze['source'] == 'artifact':
            other_inputs = {n['artifact_id'] for n in native.values()} | {
                e['artifact_id'] for e in evidence.values() if e['source'] == 'artifact' and e['id'] != freeze['id']}
            require(freeze['artifact_id'] not in other_inputs, 'Freeze review must use a dedicated artifact to avoid a self-hash cycle')
    used = {n['artifact_id'] for n in native.values()} | {e['artifact_id'] for e in evidence.values() if e['source'] == 'artifact'}
    require(used == artifacts.keys(), 'Artifact allowlist contains unused sources')
    require({e['id'] for e in s['evidence'] if e['kind'] == 'freeze'} == ({s['freeze_review']} if s['freeze_review'] else set()), 'Unexpected freeze review')
    return files, artifacts, native, evidence


def checked_bytes(data, item, name):
    require(len(data) == item['bytes'] and hashlib.sha256(data).hexdigest() == item['sha256'], 'Pinned bytes differ: ' + name)
    return data


def committed(path, expected_hash=None):
    safe_member(path)
    local = ROOT / path
    require(local.is_file() and not local.is_symlink(), 'Missing/linked committed input: ' + path)
    data = local.read_bytes()
    if expected_hash is not None:
        require(hashlib.sha256(data).hexdigest() == expected_hash, 'Implementation/input hash differs: ' + path)
    result = subprocess.run(['git', 'show', 'HEAD:' + path], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    require(result.stdout == data, 'Uncommitted input differs from exact workflow checkout: ' + path)
    return data


def load_request(path, online):
    require(path == REQUEST, 'Request path is fixed for this workflow')
    r = read_json(ROOT / path)
    object_keys(r, ('schema', 'id', 'implementation_sha256', 'selection'))
    require(r['schema'] == 'pip.character-master-request/v1', 'Unknown request schema')
    identifier(r['id'])
    require(set(r['implementation_sha256']) == IMPLEMENTATION, 'Implementation closure must pin all four files')
    for name, sha in r['implementation_sha256'].items():
        full_hash(sha, 'Implementation hash')
        require(digest(ROOT / name) == sha, 'Pinned implementation changed: ' + name)
        if online:
            committed(name, sha)
    object_keys(r['selection'], ('path', 'sha256'))
    selection_path = safe_member(r['selection']['path'])
    require(selection_path.startswith('production/master_bundles/') and selection_path.endswith('.json'), 'Selection must be an explicit bundle JSON')
    full_hash(r['selection']['sha256'], 'Selection hash')
    require(digest(ROOT / selection_path) == r['selection']['sha256'], 'Selection hash mismatch')
    if online:
        committed(path); committed(selection_path, r['selection']['sha256'])
    s = read_json(ROOT / selection_path)
    validate_selection(s)
    return r, s


class GitFiles:
    """Read only explicit regular blobs at full commit IDs; no checkout of inputs."""
    def __init__(self):
        self.trees, self.blobs = {}, {}

    def read(self, commit, path):
        full_hash(commit, 'Git input commit', 40); safe_member(path)
        if commit not in self.trees:
            obj = release.api(f'repos/{REPOSITORY}/git/commits/{commit}')
            require(obj['sha'] == commit, 'Git commit differs')
            tree = release.api(f'repos/{REPOSITORY}/git/trees/{obj["tree"]["sha"]}?recursive=1')
            require(not tree.get('truncated'), 'Git tree is truncated; use an explicit complete source tree')
            self.trees[commit] = {x['path']: x for x in tree['tree']}
        item = self.trees[commit].get(path)
        require(item and item['type'] == 'blob' and item['mode'] in ('100644', '100755') and item['size'] <= MAX_TEXT,
                'Missing, linked, non-regular or oversized source blob: ' + path)
        sha = item['sha']
        if sha not in self.blobs:
            blob = release.api(f'repos/{REPOSITORY}/git/blobs/{sha}')
            require(blob['sha'] == sha and blob['encoding'] == 'base64', 'Unexpected Git blob encoding')
            data = base64.b64decode(blob['content'])
            require(len(data) == item['size'] == blob['size']
                    and hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == sha,
                    'Git blob identity differs')
            self.blobs[sha] = data
        return self.blobs[sha]


class Artifacts:
    def __init__(self, entries, directory):
        self.entries, self.directory = entries, directory
        self.paths, self.producers = {}, {}

    def path(self, artifact_id):
        if artifact_id in self.paths:
            path = self.paths[artifact_id]
            require(digest(path) == self.entries[artifact_id]['sha256'], 'Cached archive bytes changed')
            return path
        a = self.entries[artifact_id]
        base = 'repos/' + REPOSITORY
        meta = release.api(base + '/actions/artifacts/' + str(artifact_id))
        require(meta['id'] == artifact_id and meta['name'] == a['name'] and not meta['expired']
                and meta['size_in_bytes'] == a['bytes'] and release.github_digest(meta.get('digest')) == a['sha256'], 'Artifact metadata/digest changed')
        origin = meta['workflow_run']
        require(origin['id'] == a['run_id'] and origin['head_sha'] == a['head_sha'] and origin['head_branch'] == a['head_branch'], 'Artifact producer differs')
        run = release.api(base + f'/actions/runs/{a["run_id"]}/attempts/{a["run_attempt"]}')
        job = release.api(base + '/actions/jobs/' + str(a['producer_job_id']))
        require(run['id'] == a['run_id'] and run['run_attempt'] == a['run_attempt'] and run['head_sha'] == a['head_sha']
                and run['head_branch'] == BRANCH and run['path'] == a['workflow_path']
                and run['repository']['full_name'] == REPOSITORY and run['head_repository']['full_name'] == REPOSITORY,
                'Producer attempt/repository/workflow differs')
        require(job['id'] == a['producer_job_id'] and job['run_id'] == a['run_id'] and job['run_attempt'] == a['run_attempt']
                and job['head_sha'] == a['head_sha'] and job['status'] == 'completed' and job['conclusion'] == 'success',
                'Actor/library evidence must come from an exact successful producing job')
        stamp = lambda v: dt.datetime.fromisoformat(v.replace('Z', '+00:00'))
        require(stamp(job['started_at']) <= stamp(meta['created_at']) <= stamp(job['completed_at']), 'Artifact creation is outside the successful producing job')
        path = self.directory / (str(artifact_id) + '.zip')
        release.download(base + '/actions/artifacts/' + str(artifact_id) + '/zip', path, a['sha256'], a['bytes'])
        with zipfile.ZipFile(path) as bundle:
            release.zip_index(bundle)
        self.paths[artifact_id] = path
        # A successful export job can be retained while another shard is still
        # pending or fails. Do not put mutable whole-run status in ZIP identity.
        self.producers[artifact_id] = dict(a, producer_job_name=job['name'], producer_job_conclusion=job['conclusion'])
        return path

    def read(self, artifact_id, item):
        with zipfile.ZipFile(self.path(artifact_id)) as bundle:
            info = release.zip_index(bundle).get(item['member'])
            require(info and info.file_size == item['bytes'] <= MAX_TEXT, 'Missing/oversized pinned metadata member')
            return checked_bytes(bundle.read(info), item, item['member'])


def parse(data):
    return json.loads(data.decode('utf-8'), object_pairs_hook=release.unique_json,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Non-finite JSON number')))


def validate_review_record(obj):
    common = ('schema', 'id', 'kind', 'status', 'reviewer', 'reviewed_at_utc', 'evidence_sha256')
    required = {
        'resource': ('native_libraries', *REVIEW_FLAGS),
        'entry': ('template_ids', 'source_commit', 'source_files_sha256', 'domains', 'native_libraries',
                  'native_frames', 'native_sequence_reviewed', 'anatomy_contacts_motion_checked',
                  'reference_comparison_performed', 'native_2d_drawings'),
        'freeze': ('source_commit', 'content_scope_sha256', 'approved_template_ids', 'final_video_sha256', 'rounds')}
    optional = ('source_native_relationship_reviewed', 'held_out_retarget_reviewed', 'held_out_retarget_evidence_sha256')
    require(obj.get('kind') in required, 'Unknown review kind')
    object_keys(obj, common + required[obj['kind']], optional if obj['kind'] == 'entry' else ())
    require(obj['schema'] == 'pip.character-master-review/v1', 'Unknown review schema')
    identifier(obj['id'])
    require(obj['status'] in ('PASS', 'FAIL', 'NOT_REVIEWED'), 'Unsupported supplied review status')
    release.label(obj['reviewer'], 'Reviewer'); full_hash(obj['evidence_sha256'], 'Private underlying evidence hash')
    require(isinstance(obj['reviewed_at_utc'], str) and obj['reviewed_at_utc'].endswith('Z'), 'Review needs an explicit UTC timestamp')
    dt.datetime.fromisoformat(obj['reviewed_at_utc'].replace('Z', '+00:00'))
    for key in ('source_commit', 'source_files_sha256', 'content_scope_sha256', 'final_video_sha256', 'held_out_retarget_evidence_sha256'):
        if key in obj: full_hash(obj[key], 'Review ' + key, 40 if key == 'source_commit' else 64)
    for key in REVIEW_FLAGS + ('native_sequence_reviewed', 'anatomy_contacts_motion_checked', 'reference_comparison_performed',
                               'source_native_relationship_reviewed', 'held_out_retarget_reviewed'):
        if key in obj: require(type(obj[key]) is bool, 'Review decision must be boolean: ' + key)
    for key in ('template_ids', 'approved_template_ids'):
        if key in obj:
            require(isinstance(obj[key], list) and len(obj[key]) <= 512 and len(set(obj[key])) == len(obj[key]), 'Invalid review ID list')
            for value in obj[key]: identifier(value)
    if 'native_libraries' in obj:
        require(isinstance(obj['native_libraries'], dict) and len(obj['native_libraries']) <= 128, 'Invalid review native subject map')
        for name, sha in obj['native_libraries'].items(): identifier(name); full_hash(sha, 'Reviewed native subject hash')
    if obj['kind'] == 'entry':
        require(isinstance(obj['domains'], dict) and set(obj['domains']) == set(obj['template_ids']), 'Entry domains must bind every reviewed ID')
        for domain in obj['domains'].values(): release.label(domain, 'Review domain', 1600)
        require(isinstance(obj['native_frames'], list) and len(obj['native_frames']) <= 2000, 'Invalid native review position list')
        for row in obj['native_frames']:
            object_keys(row, ('library_id', 'frame', 'pass', 'png_sha256', 'dependency_sha256'))
            identifier(row['library_id']); frame_list([row['frame']])
            require(row['pass'] in ('integrated', 'foreground'), 'Review position is not a visible actor pass')
            full_hash(row['png_sha256'], 'Reviewed PNG hash'); full_hash(row['dependency_sha256'], 'Reviewed dependency closure')
    if obj['kind'] == 'freeze':
        require(isinstance(obj['rounds'], dict) and set(obj['rounds']) == {'A1'}, 'Freeze review needs exactly one actual A whole-result review (A1)')
        for row in obj['rounds'].values():
            object_keys(row, ('status', 'reviewer', 'evidence_sha256', 'final_video_sha256', 'source_commit'))
            require(row['status'] in ('PASS', 'FAIL', 'NOT_REVIEWED'), 'Invalid A-review status')
            release.label(row['reviewer'], 'A-review reviewer')
            for key in ('evidence_sha256', 'final_video_sha256', 'source_commit'):
                full_hash(row[key], 'A-review ' + key, 40 if key == 'source_commit' else 64)


def read_evidence(entries, artifacts, git, request_commit):
    result = {}
    for item in entries:
        data = (checked_bytes(git.read(request_commit, item['path']), item, item['path'])
                if item['source'] == 'repository' else artifacts.read(item['artifact_id'], item))
        obj = parse(data)
        validate_review_record(obj)
        require(obj['schema'] == 'pip.character-master-review/v1' and obj['id'] == item['id'] and obj['kind'] == item['kind'], 'Review identity/schema differs')
        result[item['id']] = obj
    return result


def runtime_paths(scene):
    paths = set(COMMON_RUNTIME)
    if scene in ('S11', 'S12', 'S13'):
        paths.update(('stage/warehouse.py', 'motion_master/library.json', 'motion_master/solve.py',
                      'motion_master/action_templates.py', 'motion_master/reference_contracts.json'))
    elif scene == 'S17':
        paths.add('stage/shutter.py')
    elif int(scene[1:]) >= 14:
        paths.add('stage/pair.py')
    return paths


def inspect_native(n, a, artifacts, git, files, evidence, payload):
    resource = evidence[n['resource_review']]
    require(resource['status'] == 'PASS' and resource['native_libraries'].get(n['id']) == n['sha256']
            and all(resource.get(flag) is True for flag in REVIEW_FLAGS), 'Native resources have not been explicitly reviewed: ' + n['id'])
    request = parse(checked_bytes(git.read(a['head_sha'], n['request']['path']), n['request'], n['request']['path']))
    require(request['authorized'] is True and request['project'] == 'dream-house', 'Native producer request was not authorized Dream House work')
    jobs = [x for x in request['jobs'] if x['id'] == n['job_id']]
    require(len(jobs) == 1, 'Native job is not unique in its immutable request')
    job = jobs[0]
    require(job['scene'] == n['scene'] and job.get('export_actor_library') is True
            and job.get('mode', 'integrated') in ('integrated', 'foreground'), 'This job did not export the authored actor library')
    require(a['name'] == f'native-master-{a["run_id"]}-{n["job_id"]}-{a["run_attempt"]}', 'Native artifact/job name binding differs')
    manifest_data = git.read(a['head_sha'], 'MANIFEST.json')
    require(hashlib.sha256(manifest_data).hexdigest() == n['manifest_sha256'], 'Native environment manifest changed')
    scene = parse(manifest_data)[n['scene']]
    interval = [141 if n['scene'] == 'S08' else scene['frames'][0], scene['frames'][1]]
    require(n['frames'] == interval, 'Actor library full-shot interval differs from producer manifest')
    meta = parse(artifacts.read(n['artifact_id'], n['job_metadata']))
    require(meta['job'] == job and meta['source_commit'] == a['head_sha']
            and meta['request_sha256'] == n['request']['sha256'] and meta['request'] == request['id']
            and meta['full_shot_authoring'] == interval, 'Worker metadata differs from independent request/producer')
    rows = parse(artifacts.read(n['artifact_id'], n['receipts']))
    expected = {x['frame']: x for x in n['expected']}
    require(sorted(expected) == job['frames'] and len(rows) == len(expected), 'Native receipt set is not exactly the requested job frames')
    required = runtime_paths(n['scene'])
    require(required <= n['source_dependencies'].keys(), 'Native actor dependency closure omitted required imports')
    differences, record_out, seen = {}, [], set()
    with zipfile.ZipFile(artifacts.path(n['artifact_id'])) as bundle:
        index = release.zip_index(bundle)
        for row in rows:
            fr = row['frame']; require(fr in expected and fr not in seen, 'Unexpected/duplicate native receipt'); seen.add(fr)
            e = expected[fr]
            require(e['pass'] == job.get('mode', 'integrated'), 'Expected pass conflicts with native job')
            validated = validate_record(row, dict(e, scene=n['scene'], source_allowlist=[a['head_sha']]))
            require(validated['run_id'] == a['run_id'] and validated['run_attempt'] == a['run_attempt']
                    and validated['scene_sha256'] == scene['sha'] and validated['artifact_id'] == scene['pack'], 'Receipt producer/environment differs')
            info = index.get(row['path'])
            require(info and info.file_size == e['bytes'] == row['bytes'] and row['png_sha256'] == e['png_sha256'], 'Native proof PNG size/hash pin differs')
            with bundle.open(info) as stream:
                header = stream.read(24)
                require(header[:8] == b'\x89PNG\r\n\x1a\n' and header[12:16] == b'IHDR'
                        and struct.unpack('>II', header[16:24]) == (1080, 1920), 'Native proof lacks expected PNG dimensions')
                h = hashlib.sha256(header)
                for chunk in iter(lambda: stream.read(1 << 20), b''): h.update(chunk)
                require(h.hexdigest() == e['png_sha256'], 'Native proof PNG bytes differ')
            for path, sha in n['source_dependencies'].items():
                actual = row['dependencies'].get(path)
                if actual is None:
                    actual = hashlib.sha256(git.read(a['head_sha'], path)).hexdigest()
                require(actual == sha, 'Native source dependency differs: ' + path)
                if files[path]['sha256'] != sha:
                    differences[path] = dict(native_sha256=sha, bundled_sha256=files[path]['sha256'])
            # Relevant packaged dependencies cannot be silently omitted from the declaration.
            require(set(row['dependencies']) & files.keys() <= n['source_dependencies'].keys(), 'Native packaged dependency omitted from explicit closure')
            record_out.append({k: row[k] for k in ('scene', 'frame', 'pass', 'source_commit', 'dependency_sha256',
                                                    'png_sha256', 'pose_sha256', 'camera_sha256', 'state_sha256',
                                                    'render_sha256', 'run_id', 'run_attempt')})
        require((not differences) if n['source_relation'] == 'EXACT_SOURCE' else bool(differences), 'Declared native/source relationship differs from measured hashes')
        info = index.get(n['member'])
        require(info and info.file_size == n['bytes'], 'Actor library member is missing or has changed size')
        destination = payload / n['path']; destination.parent.mkdir(parents=True, exist_ok=True)
        with bundle.open(info) as source, destination.open('xb') as target:
            shutil.copyfileobj(source, target, length=1 << 20)
        require(digest(destination) == n['sha256'], 'Copied actor library bytes differ')
        with destination.open('rb') as stream: header = stream.read(12)
        require(header.startswith((b'BLENDER', b'\x1f\x8b', b'\x28\xb5\x2f\xfd')), 'Actor library lacks a Blender/compressed-Blender container signature')
    return dict(id=n['id'], path=n['path'], sha256=n['sha256'], bytes=n['bytes'], scene=n['scene'],
                full_shot_interval=interval, native_receipts=sorted(record_out, key=lambda x: x['frame']),
                source_relation=n['source_relation'], source_differences=differences,
                source_dependencies=n['source_dependencies'], producer=artifacts.producers[n['artifact_id']],
                source_member=n['member'], request=n['request'], manifest_sha256=n['manifest_sha256'],
                receipt_input=n['receipts'], job_metadata_input=n['job_metadata'], resource_review=n['resource_review'],
                limitation='Full authored cels are copied; only listed native positions are byte-verified here. Visual/sequence/retarget claims belong to the supplied review records.')


def lookup_pointer(value, pointer):
    for part in pointer[1:].split('/'):
        part = part.replace('~1', '/').replace('~0', '~')
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def validate_templates(s, payload, native, reviews):
    approved = set(s['approved_template_ids'])
    result = []
    for t in s['templates']:
        original = lookup_pointer(read_json(payload / t['catalog_path']), t['json_pointer'])
        require(original['id'] == t['id'], 'Template ID does not match pinned source catalog pointer')
        if t['id'] in approved:
            require(not any(v in str(original.get('status', '')).upper() for v in ('DEPRECATED', 'SUPERSEDED')),
                    'An obsolete source template cannot be promoted')
        for api in t['api']:
            module, symbol = api.rsplit('.', 1)
            tree = ast.parse((payload / (module.replace('.', '/') + '.py')).read_text())
            require(symbol in {node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))},
                    'API symbol is not defined in its pinned module: ' + api)
        if t['id'] in approved:
            require(t['native_libraries'] and t['evidence_ids'], 'Approved entries require actual native libraries and reviews')
            covered, retarget = set(), False
            for key in t['evidence_ids']:
                e = reviews[key]
                require(e['status'] == 'PASS' and t['id'] in e['template_ids'] and e['source_commit'] == s['source_commit']
                        and e['source_files_sha256'] == source_scope(s) and e['domains'][t['id']] == t['domain']
                        and e['native_sequence_reviewed'] is True and e['anatomy_contacts_motion_checked'] is True
                        and e['reference_comparison_performed'] is True and e['native_2d_drawings'] is True,
                        'Approved template review is stale, incomplete or not PASS: ' + t['id'])
                for library in t['native_libraries']:
                    if e['native_libraries'].get(library) == native[library]['sha256']:
                        positions = [x for x in e['native_frames'] if x['library_id'] == library]
                        pins = {(x['frame'], x['pass']): x for x in native[library]['native_receipts']}
                        require(positions, 'Native template review has no bound observed positions')
                        for x in positions:
                            y = pins.get((x['frame'], x['pass']))
                            require(y and x['png_sha256'] == y['png_sha256'] and x['dependency_sha256'] == y['dependency_sha256'], 'Entry review names an unverified native position')
                        if native[library]['source_relation'] == 'ARCHIVED_SAMPLE':
                            require(e.get('source_native_relationship_reviewed') is True, 'Archived example/source difference lacks explicit review')
                        covered.add(library)
                if e.get('held_out_retarget_reviewed') is True:
                    full_hash(e['held_out_retarget_evidence_sha256'], 'Actual retarget evidence hash')
                    retarget = True
            require(covered == set(t['native_libraries']), 'A native example lacks entry review coverage')
            require(t['reuse_scope'] != 'reusable' or retarget, 'General reuse needs a reviewed held-out retarget')
        result.append(dict(t, status='APPROVED_WITHIN_DECLARED_DOMAIN' if t['id'] in approved else 'RESTRICTED',
                           source_catalog_status=original.get('status', 'UNSPECIFIED')))
    if s['requested_status'] == 'FROZEN':
        e = reviews[s['freeze_review']]
        require(e['status'] == 'PASS' and e['source_commit'] == s['source_commit']
                and e['content_scope_sha256'] == content_scope(s)
                and set(e['approved_template_ids']) == approved, 'Freeze review differs from the exact content/approval scope')
        full_hash(e['final_video_sha256'], 'Reviewed final Dream House video hash')
        require(set(e['rounds']) == {'A1'}, 'Frozen Master needs one actual A whole-result review (A1)')
        for key, review in e['rounds'].items():
            require(review['status'] == 'PASS' and review['final_video_sha256'] == e['final_video_sha256']
                    and review['source_commit'] == s['source_commit'], 'The A review does not bind the exact final subjects: ' + key)
            release.label(review['reviewer'], 'A reviewer'); full_hash(review['evidence_sha256'], 'A review evidence hash')
    return result


def inventory_record(item):
    return {k: item[k] for k in ('path', 'sha256', 'bytes', 'role', 'origin', 'license_file')}


def evidence_summary(pin, review):
    result = dict(pin=pin, supplied_status=review['status'], reviewer=review['reviewer'],
                  reviewed_at_utc=review['reviewed_at_utc'], evidence_sha256=review['evidence_sha256'])
    # Copy bounded subject/decision metadata, never an arbitrary report body.
    fields = {'resource': ('native_libraries', *REVIEW_FLAGS),
              'entry': ('template_ids', 'source_commit', 'source_files_sha256', 'domains',
                        'native_libraries', 'native_frames', 'native_sequence_reviewed',
                        'anatomy_contacts_motion_checked', 'reference_comparison_performed',
                        'native_2d_drawings', 'source_native_relationship_reviewed',
                        'held_out_retarget_reviewed', 'held_out_retarget_evidence_sha256'),
              'freeze': ('source_commit', 'content_scope_sha256', 'approved_template_ids', 'final_video_sha256')}
    result['subject_bindings'] = {key: review[key] for key in fields[pin['kind']] if key in review}
    if pin['kind'] == 'freeze':
        result['subject_bindings']['rounds'] = {
            name: {key: row[key] for key in ('status', 'reviewer', 'evidence_sha256', 'final_video_sha256', 'source_commit')}
            for name, row in review['rounds'].items()}
    return result


def write_bundle(selection, request, payload, output, natives, reviews, context):
    templates = validate_templates(selection, payload, natives, reviews)
    inventory = [inventory_record(x) for x in selection['source_files'] + selection['native_libraries']]
    status = 'CANDIDATE' if selection['requested_status'] == 'CANDIDATE' else 'FROZEN_VERIFIED_BOUNDED'
    evidence = [evidence_summary(e, reviews[e['id']]) for e in selection['evidence']]
    catalog = dict(schema='pip.character-master-catalog/v1', version=selection['version'], status=status,
                   approved_template_ids=selection['approved_template_ids'], restricted_template_ids=selection['restricted_template_ids'],
                   entries=templates, approved_api=sorted({a for t in templates if t['id'] in selection['approved_template_ids'] for a in t['api']}),
                   default_policy='All unlisted source functions, parameters, catalog IDs and domains are restricted. Original catalog text is preserved, not promoted.',
                   excluded_api=sorted(RASTER | {'bindings_v02.py', 'bindings_v02.json', 'all module __main__ raster drivers'}))
    manifest = dict(schema='pip.character-master-manifest/v1', version=selection['version'], status=status,
                    repository=REPOSITORY, source_commit=selection['source_commit'],
                    source_files_sha256=source_scope(selection), content_scope_sha256=content_scope(selection),
                    implementation_sha256=request['implementation_sha256'], selection_sha256=request['selection']['sha256'],
                    request_sha256=context['request_sha256'], request_commit=context['request_commit'],
                    native_producers=[natives[k] for k in sorted(natives)], evidence_inventory=evidence,
                    approved_template_ids=selection['approved_template_ids'], restricted_template_ids=selection['restricted_template_ids'],
                    support_documents=selection['support_documents'], payload_members=sorted(inventory, key=lambda x: x['path']),
                    inventory_scope='payload_members excludes the three generated files to avoid self-hash cycles. MASTER_INVENTORY.json alongside this ZIP hashes every member, including generated files.',
                    review_limit='Supplied QA attestations are checked for subject binding; the builder neither performs QA nor grants public redistribution. The release publisher requires separate exact-ZIP approval.',
                    drawing_method='Unchanged native 2D vector geometry and source; no 3D character/NPR, generated image, reference media or raster-rendered actor output is added by this builder.')
    readme = ('# Character & Motion Master\n\n'
              f'Version: {selection["version"]}\n\nStatus: **{status}**\n\n'
              f'Exact source commit: `{selection["source_commit"]}`. Native examples retain their separately recorded producer commits.\n\n'
              'Read `character_master/README.md`, `character_master/catalog.json`, `motion_master/V02_USAGE.md`, and the generated `MASTER_CATALOG.json` before reuse. '
              'Only explicitly approved symbols, templates and domains carry the supplied bounded approval; all other entries remain restricted. '
              'Candidate or geometry-only source labels are never converted into a visual pass.\n\n'
              'Keep the package root as the working directory and add its `stage` directory to the Python import path for the original native adapters. '
              'Install the separately licensed dependencies pinned in `production/requirements.txt` in the supported GitHub Blender environment. '
              'This package does not bundle those dependencies, environments, reference pixels/audio, rendered frames, fonts, or film plates. '
              'The actor-only `.blend` files contain actual shot cels/camera/support metadata and are copied unchanged; they are not complete environments. '
              'Physical contacts still need the target environment and reference-led retarget review.\n\n'
              '`audio/jaw.json` and `stage/mix5/jaw5.json` are numeric mouth-timing metadata only. '
              'Imported `edit.py`, `test.py`, `action.py` and `ink.py` retain legacy utility code to preserve imports; their raster entrypoints are not approved production APIs. '
              'Obsolete `bindings_v02` files, when explicitly preserved as historical source, are never an approved API.\n\n'
              'Use A or A+B according to the new reference. A validated Dream House identity does not replace an Uphill identity. '
              'Render Blender only on GitHub; this builder does not render or rebuild actors.\n\n'
              'The exact member inventory and ZIP checksum are supplied beside this ZIP. Preserve the pinned rights notices and credits. '
              'This bundle does not grant rights to the reference film and does not authorize publication.\n')
    generated = {'MASTER_MANIFEST.json': json_bytes(manifest), 'MASTER_CATALOG.json': json_bytes(catalog), 'MASTER_README.md': readme.encode()}
    for name, data in generated.items():
        (payload / name).write_bytes(data)
        inventory.append(dict(path=name, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data),
                              role='documentation' if name.endswith('.md') else 'metadata', origin='project', license_file=selection['generated_license_file']))
    inventory.sort(key=lambda x: x['path'])
    require(sum(x['bytes'] for x in inventory) + 512 * len(inventory) < MAX_PRODUCT, 'Generated ZIP would exceed the sub-2GiB budget')
    output.mkdir(parents=True, exist_ok=False)
    destination = output / selection['public_name']
    with zipfile.ZipFile(destination, 'w', compression=zipfile.ZIP_STORED, allowZip64=False) as bundle:
        for item in inventory:
            local = payload / item['path']
            require(local.stat().st_size == item['bytes'] and digest(local) == item['sha256'], 'Staged payload changed before packaging')
            info = zipfile.ZipInfo(item['path'], date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED; info.create_system = 3
            info.external_attr = 0o100644 << 16
            with bundle.open(info, 'w') as stream, local.open('rb') as source:
                shutil.copyfileobj(source, stream, length=1 << 20)
    require(destination.stat().st_size <= MAX_PRODUCT, 'ZIP exceeds the product limit')
    product = dict(kind='character_master', public_name=selection['public_name'], member=selection['public_name'],
                   sha256=digest(destination), bytes=destination.stat().st_size,
                   credits=[x['public_name'] for x in selection['support_documents'] if x['role'] == 'credits'],
                   licenses=[x['public_name'] for x in selection['support_documents'] if x['role'] == 'license'], members=inventory)
    for item in inventory: release.inventory_entry(item, product)
    release.verify_master(destination, product)
    support = []
    for item in selection['support_documents']:
        target = output / item['public_name']
        require(not target.exists(), 'Support output collides with ZIP')
        shutil.copyfile(payload / item['path'], target)
        support.append(dict(role=item['role'], public_name=item['public_name'], member=item['public_name'],
                            sha256=digest(target), bytes=target.stat().st_size))
    (output / 'MASTER_INVENTORY.json').write_bytes(json_bytes(dict(schema='pip.character-master-inventory/v1', product=product, support_files=support,
        binding_note='Supply the actual successful bundle workflow upload artifact ID/run/head/archive digest to package_release. This is an inventory, not a release selection or approval.')))
    (output / 'MASTER_BUILD.json').write_bytes(json_bytes(dict(schema='pip.character-master-build/v1', status=status,
        context=context, source_commit=selection['source_commit'], product_sha256=product['sha256'], product_bytes=product['bytes'],
        native_producers=manifest['native_producers'], content_scope_sha256=content_scope(selection),
        approved_template_ids=selection['approved_template_ids'], restricted_template_ids=selection['restricted_template_ids'],
        publication_authorized=False, generated_review=False)))
    names = sorted(x.name for x in output.iterdir() if x.is_file())
    (output / 'SHA256SUMS.txt').write_text(''.join(digest(output / x) + '  ' + x + '\n' for x in names), encoding='utf-8')
    return dict(status=status, product=product['public_name'], sha256=product['sha256'], bytes=product['bytes'],
                source_files=len(selection['source_files']), native_libraries=len(natives), approved_templates=len(selection['approved_template_ids']),
                restricted_templates=len(selection['restricted_template_ids']))


def build(s, r, output, context):
    files, entries, _, _ = validate_selection(s)
    require(not output.exists(), 'Output directory already exists; choose a new staging target')
    git = GitFiles()
    with tempfile.TemporaryDirectory(prefix='master-bundle-') as temp:
        temporary = Path(temp); payload = temporary / 'payload'; payload.mkdir()
        archives = temporary / 'archives'; archives.mkdir()
        artifacts = Artifacts(entries, archives)
        for item in s['source_files']:
            data = checked_bytes(git.read(s['source_commit'], item['path']), item, item['path'])
            text = data.decode('utf-8'); require('\0' not in text, 'Source is not plain UTF-8 text')
            if item['path'].endswith('.svg'):
                require(not re.search(rb'<\s*(?:[\w.-]+:)?image\b|data:image/', data, re.I), 'Linked/embedded raster source forbidden')
            if item['path'] in JAW:
                jaw = parse(data)
                require(isinstance(jaw, dict) and jaw and all(re.fullmatch(r'[1-9]\d*', k) and isinstance(v, (int, float))
                        and not isinstance(v, bool) and 0 <= v <= 1 for k, v in jaw.items()), 'Jaw metadata must be positive frame-to-[0,1] numbers only')
            target = payload / item['path']; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
        reviews = read_evidence(s['evidence'], artifacts, git, context['request_commit'])
        natives = {}
        for n in s['native_libraries']:
            natives[n['id']] = inspect_native(n, entries[n['artifact_id']], artifacts, git, files, reviews, payload)
        return write_bundle(s, r, payload, output, natives, reviews, context)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('validate', 'build'))
    parser.add_argument('--request', default=REQUEST)
    parser.add_argument('--output', default='master-bundle')
    args = parser.parse_args()
    online = args.command == 'build'
    if online:
        require(os.environ.get('GITHUB_ACTIONS') == 'true' and os.environ.get('GITHUB_REPOSITORY') == REPOSITORY
                and os.environ.get('GITHUB_REF') == 'refs/heads/' + BRANCH and os.environ.get('GITHUB_EVENT_NAME') == 'push',
                'Build runs only on the existing request-driven GitHub branch/workflow')
        head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        require(head == os.environ['GITHUB_SHA'], 'Runtime checkout is not the exact event source commit')
        require(os.environ.get('GITHUB_WORKFLOW_REF') == REPOSITORY + '/' + WORKFLOW + '@refs/heads/' + BRANCH,
                'Unexpected executing workflow identity')
    r, s = load_request(args.request, online)
    if not online:
        print(json.dumps(dict(status='STRUCTURE_ONLY_NOT_QA', source_files_sha256=source_scope(s),
                              content_scope_sha256=content_scope(s), requested_status=s['requested_status'])))
        return
    context = dict(request_commit=head, request_sha256=digest(ROOT / args.request),
                   run_id=int(os.environ['GITHUB_RUN_ID']), run_attempt=int(os.environ['GITHUB_RUN_ATTEMPT']),
                   workflow_path=WORKFLOW, repository=REPOSITORY)
    result = build(s, r, Path(args.output).resolve(), context)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
