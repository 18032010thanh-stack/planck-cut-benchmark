"""Assemble explicit V02 native1080 producer frames; retain original QA limits.

Original source snapshots are inert inputs, never executable imports. Full1086
and bounded shot outputs remain technical intermediates requiring actual review.
"""
from __future__ import annotations
import argparse
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'car_references/infra'))
from car_references.video02.qa import assemble_s05_native1080 as old
from car_references.infra import assemble_video as media
from car_references.infra.assemble_github_v01 import safe_extract

require, read, sha, canonical = old.require, old.read, old.sha, old.canonical
SOURCE, REPOSITORY = old.SOURCE, old.REPO
SCHEMA = 'CAR_V02_NATIVE1080_SELECTION_R01'
ASSEMBLY_SCHEMA = 'CAR_V02_NATIVE1080_ASSEMBLY_R01'
FULL = 'FULL1086_NATIVE1080_TECHNICAL_INTERMEDIATE'
SHOT = 'NATIVE1080_SHOT_REVIEW'
FULL_STATUS = 'NATIVE1080_FULL1086_SILENT_INTERMEDIATE_QA_PENDING'
SHOT_STATUS = 'NATIVE1080_SHOT_SILENT_REVIEW_NOT_FULL_FILM'
PROFILE = {'width': 1080, 'height': 1920, 'samples': 32, 'fps': 24}
REGISTRY = 'car_references/video02/VIDEO_02_SHOTS.json'
LEGACY = Path(__file__).with_name('native1080_legacy_f126_binding.json')
CHUNK_SCHEMAS = {'V02_GITHUB_NATIVE_CHUNK_RECEIPT_R01',
                 'V02_GITHUB_NATIVE_ENTRY_CHUNK_RECEIPT_R02',
                 'V02_GITHUB_NATIVE_SEQUENCE_CHUNK_RECEIPT_R01'}
SINGLE_ROLES = {
    'CAR_V02_OPENING_NATIVE_ACTOR_CANARY_R01': 'passenger_red_hoodie',
    'CAR_V02_F126_NATIVE_DRIVER_AND_LICENSED_PROPS_R01': 'driver_anime',
    'CAR_V02_S05_NATIVE_DRIVER_AND_LICENSED_PROPS_R02': 'driver_anime',
    'V02_S07_ACTUAL_NATIVE_PASSENGER_WEBBING_R01': 'passenger_red_hoodie',
    'CAR_V02_PASSENGER_ENTRY_NATIVE_R02': 'passenger_red_hoodie',
    'CAR_V02_PASSENGER_ENTRY_NATIVE_R03': 'passenger_red_hoodie',
    'V02_S06_NATIVE_PEDAL_ACTION_R01': 'driver_anime',
}
QUALITY_FIELDS = ('source_registration_reviewed', 'environment_gate_pass',
                  'production_actors', 'visual_review_complete',
                  'motion_contact_review_complete', 'complete_sequence_review_complete',
                  'final_video_pass')


def dump(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def digest(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None


def frame_list(values):
    require(isinstance(values, list) and values
            and all(type(f) is int and 0 <= f < 1086 for f in values)
            and values == sorted(set(values)), 'Frame list is empty, duplicated or outside V02')
    return values


def source_path(relative):
    p = Path(relative)
    require(not p.is_absolute() and '..' not in p.parts and '\\' not in relative
            and p.parts[:2] == ('car_references', 'video02'), 'Source path leaves independent V02')
    return p


def registry_frames(registry):
    require(registry.get('schema') == 'CAR_VIDEO_02_SHOTS_R01'
            and registry.get('source_sha256') == SOURCE
            and (registry.get('frame_count'), registry.get('fps'), registry.get('width'), registry.get('height'))
            == (1086, 24, 1080, 1920), 'V02 source/shot registry changed')
    result = {}
    for shot in registry['shots']:
        start, end = shot['frame_start'], shot['frame_end']
        require(type(start) is int and type(end) is int and 0 <= start <= end < 1086, 'Invalid shot bounds')
        require(len(shot['roles']) == len(set(shot['roles'])), 'Duplicated shot roles')
        for frame in range(start, end + 1):
            require(frame not in result, 'Overlapping shot bounds')
            result[frame] = shot
    require(sorted(result) == list(range(1086)), 'Shot registry does not cover all1086 frames')
    return result


def validate_selection(request, registry):
    require(request.get('schema') == SCHEMA and request.get('source_sha256') == SOURCE
            and request.get('profile') == PROFILE and request.get('source_frame_count') == 1086
            and request.get('admission') == 'EXACT_NATIVE1080_PRODUCERS_FOR_TECHNICAL_REVIEW'
            and request.get('final_video_pass') is False, 'Native1080 selection identity differs')
    frames = frame_list(request['frames']); shots = registry_frames(registry)
    require(frames == list(range(frames[0], frames[-1] + 1)), 'Timeline contains missing frames')
    if request['kind'] == FULL:
        require(frames == list(range(1086)), 'Full V02 requires every exact frame0..1085')
    else:
        require(request['kind'] == SHOT and len({shots[f]['id'] for f in frames}) == 1,
                'A bounded shot review must stay inside one source shot')
    groups, selected, artifacts = {}, [], set()
    for g in request['source_groups']:
        require(isinstance(g['id'], str) and re.fullmatch('[A-Za-z0-9_-]+', g['id'])
                and g['id'] not in groups, 'Invalid or duplicated producer group')
        require(type(g['run_id']) is int and g['run_id'] > 0
                and re.fullmatch('[0-9a-f]{40}', g['git_sha']), 'Producer run/commit is not immutable')
        attempt = g.get('run_attempt')
        require(attempt is None or (type(attempt) is int and attempt > 0), 'Invalid producer attempt')
        frame_list(g['frames']); selected.extend(g['frames'])
        for key in ('record_artifact_ids', 'image_artifact_ids'):
            ids = g[key]
            require(isinstance(ids, list) and ids and all(type(i) is int and i > 0 for i in ids)
                    and len(ids) == len(set(ids)) and not artifacts.intersection(ids),
                    'Artifact IDs must be explicit, unique and unambiguous')
            artifacts.update(ids)
        groups[g['id']] = g
    require(sorted(selected) == frames and len(selected) == len(set(selected)),
            'Producer selection duplicates or omits timeline frames')
    return groups, shots


def fetch_artifact(identifier, group, token):
    require(token, 'Read-only GitHub artifact token is missing')
    url = f'https://api.github.com/repos/{REPOSITORY}/actions/artifacts/{identifier}'
    headers = {'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
               'X-GitHub-Api-Version': '2022-11-28'}
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as response:
        info = json.load(response)
    require(info['id'] == identifier and info.get('expired') is False
            and info['workflow_run']['id'] == group['run_id']
            and info['workflow_run']['head_sha'] == group['git_sha']
            and re.fullmatch('sha256:[0-9a-f]{64}', info.get('digest', '')),
            'Artifact ID belongs to another producer or lacks an immutable digest')
    return {**{k: info[k] for k in ('id', 'name', 'size_in_bytes', 'digest')},
            'run_id': group['run_id'], 'git_sha': group['git_sha']}


def only(paths, message):
    candidates = list(paths)
    require(len(candidates) == 1, message)
    return candidates[0]


def verify_legacy_binding(row, actual_request_sha, proof_path):
    """The exact historical F126 runner deliberately selected a second request."""
    require((row['run_id'], row['git_sha'], row['frame'], row['record_artifact_id'], row['image_artifact_id'])
            == (49544438129, '86ce237b837057ca394e90157a9c42d2c519c575', 126, 16882450871, 16882670700),
            'Unknown dispatch/render request mismatch')
    proof = read(proof_path)
    require((proof['run_id'], proof['git_sha'], proof['frame'])
            == (row['run_id'], row['git_sha'], row['frame']), 'Historical request proof producer differs')
    expected = {'car_references/video02/driver_s05_dispatch_r02.json': '03f065bb39637c90b0501e7104c23d321318ed19',
                'car_references/video02/run_driver_s05_canary_r02.py': '9440715b39a629ee1848633472a559cb781997b5'}
    require({f['path'] for f in proof['files']} == set(expected), 'Historical source proof incomplete')
    for f in proof['files']:
        data = f['content'].encode()
        git_blob = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        require(git_blob == expected[f['path']] == f['git_blob_sha'], 'Historical exact Git source bytes differ')
    dispatch = json.loads(next(f['content'] for f in proof['files'] if f['path'].endswith('.json')))
    require(dispatch['request_sha256'] == row['request_sha256']
            and dispatch['f126_request_sha256'] == actual_request_sha and [126] in dispatch['chunks'],
            'F126 dispatch does not bind both original request hashes')
    return 'EXACT_F126_HISTORICAL_RUNNER_SECOND_REQUEST'


def verify_actor(actor, frame, roles):
    if not actor:
        require(not roles, 'A shot with authored actor roles has no native actor receipt')
        return []
    if actor.get('schema') == 'CAR_V02_COMPOSITE_ACTORS_R01':
        actors = actor.get('actors', [])
        actual_roles = [a.get('role') for a in actors]
        require(actor.get('frame') == frame and actor.get('source_sha256') == SOURCE
                and sorted(actor.get('required_roles', [])) == sorted(roles)
                and sorted(actor.get('constructed_roles', [])) == sorted(actual_roles)
                and len(actual_roles) == len(set(actual_roles)), 'Composite actor role evidence differs')
    else:
        require(actor.get('schema') in SINGLE_ROLES, 'Unrecognized native actor schema needs explicit verification')
        actors, actual_roles = [actor], [SINGLE_ROLES[actor['schema']]]
    require(sorted(actual_roles) == sorted(roles), 'One native actor cannot satisfy other required shot roles')
    for a in actors:
        require(a.get('frame') == frame and a.get('source_sha256') == SOURCE
                and isinstance(a.get('drawing_id'), str) and a['drawing_id']
                and digest(a.get('artwork_sha256')) and type(a.get('native_curve_objects')) is int
                and a['native_curve_objects'] > 0, 'Native authored drawing identity is incomplete')
        source_image_key = ('scene_source_images_or_traces'
                            if a.get('schema') == 'CAR_V02_OPENING_NATIVE_ACTOR_CANARY_R01'
                            else 'source_images_in_scene')
        require(a.get(source_image_key) is False, 'Source images cannot enter native actor production')
        contacts = a.get('native_surface_contacts', [])
        require(isinstance(contacts, list), 'Native surface contact evidence is malformed')
        for contact in contacts:
            require(contact.get('object') and type(contact.get('polygon')) is int and contact['polygon'] >= 0,
                    'Native contact does not identify an actual mesh surface')
            if 'actual_reprojection_error_canvas_px' in contact:
                error = contact['actual_reprojection_error_canvas_px']
                require(math.isfinite(error) and 0 <= error < .05, 'Native contact reprojection differs')
        if a.get('schema') in {'CAR_V02_F126_NATIVE_DRIVER_AND_LICENSED_PROPS_R01',
                               'CAR_V02_S05_NATIVE_DRIVER_AND_LICENSED_PROPS_R02'}:
            support = a['native_seat_support_receipt']
            require(len(contacts) == 5 and len({c['landmark'] for c in contacts}) == 5
                    and all('actual_reprojection_error_canvas_px' in c for c in contacts)
                    and support['schema'] == 'V02_NATIVE_SEAT_TROUSER_SUPPORT_R03'
                    and support['seat_before_trousers_after'] == 0
                    and support['seat_geometry_or_visibility_changed'] is False
                    and support['source_path_changed'] is False
                    and support['source_projection_preserved'] is True,
                    'Historical S05 prop/seat evidence differs')
    return actual_roles


def verify_original(row, record_path, chunk_path, source_resolver, shots, png=None, legacy_path=LEGACY):
    """Check original record/source bytes, authorship and optional actual PNG."""
    require(sha(record_path) == row['record_sha256'] and sha(chunk_path) == row['chunk_record_sha256'],
            'Original frame/chunk record bytes changed')
    r, chunk, frame = read(record_path), read(chunk_path), row['frame']
    require(chunk.get('schema') in CHUNK_SCHEMAS and chunk['git_sha'] == row['git_sha']
            and str(chunk['run_id']) == str(row['run_id']) and chunk['job_id'] == row['job_id']
            and chunk['request_sha256'] == row['request_sha256'], 'Original chunk producer/request differs')
    frame_list(chunk['frames'])
    results = chunk['results']; result_frames = [x['frame'] for x in results]
    require(len(result_frames) == len(set(result_frames)) and set(result_frames) <= set(chunk['frames'])
            and chunk['frames'] == row['chunk_frames'], 'Original chunk partition is duplicated or inconsistent')
    attempt = chunk.get('run_attempt')
    if attempt is None:
        require(chunk['schema'] == 'V02_GITHUB_NATIVE_CHUNK_RECEIPT_R01' and row['run_attempt'] is None,
                'Missing native attempt must remain unknown, not invented')
    else:
        require(re.fullmatch('[1-9][0-9]*', str(attempt)) and int(attempt) == row['run_attempt'],
                'Selected native run attempt differs')
    result = only((x for x in results if x['frame'] == frame), 'Selected frame result missing or ambiguous')
    require(result['process_exit_code'] == 0 and result['native_status'] == 'NATIVE_CANARY_RENDERED_UNREVIEWED'
            and result['native_record_sha256'] == row['record_sha256']
            and result['native_png_sha256'] == row['png_sha256'], 'Selected native frame did not complete')
    require(r.get('schema') == 'CAR_VIDEO_02_NATIVE_CANARY_RECEIPT_R01'
            and r.get('status') == 'NATIVE_CANARY_RENDERED_UNREVIEWED'
            and r.get('video') == 'V02' and r.get('frame') == frame and r.get('source_sha256') == SOURCE
            and r.get('source_frame_count') == 1086 and r.get('fps') == 24
            and r.get('shot_id') == shots[frame]['id'] and r.get('technical_render_complete') is True
            and r.get('actual_individual_scene_save_reopen') is True
            and r.get('execution_environment') == 'GITHUB_ACTIONS_CPU'
            and str(r.get('github_actions_run_id')) == str(row['run_id'])
            and r.get('blender_build_hash') == '32f5fdce0a0a', 'Native source/executor/frame identity differs')
    profile = r['render_profile']
    require(tuple(profile.get(k) for k in ('engine', 'device', 'samples', 'threads', 'width', 'height', 'denoiser'))
            == ('CYCLES', 'CPU', 32, 4, 1080, 1920, 'OPENIMAGEDENOISE'),
            'Only actual native1080 pinned Cycles/OIDN frames are admitted; no720 upscale')
    declared = r['png']
    require(declared.get('source') == 'ACTUAL_BLENDER_NATIVE_RENDER'
            and declared.get('file') == f'frame_{frame:06d}.png'
            and (declared.get('sha256'), declared.get('bytes'), declared.get('width'), declared.get('height'))
            == (row['png_sha256'], row['png_bytes'], 1080, 1920), 'Original PNG declaration differs')
    inputs, checked = r['input_sha256'], {}
    require(inputs == row['input_sha256'], 'Original input catalog changed')
    for relative, expected in inputs.items():
        source_path(relative); require(digest(expected), 'Invalid source input digest')
        if '/assets/' in relative: continue
        path = Path(source_resolver(relative, expected))
        require(path.is_file() and sha(path) == expected, 'Original snapshot differs: ' + relative)
        checked[relative] = path
    require('car_references/video02/render_canary.py' in checked and REGISTRY in checked,
            'Original renderer or shot registry snapshot missing')
    original_shots = registry_frames(read(checked[REGISTRY]))
    require({k: original_shots[frame][k] for k in ('id', 'frame_start', 'frame_end', 'roles')}
            == {k: shots[frame][k] for k in ('id', 'frame_start', 'frame_end', 'roles')},
            'Historical producer disagrees with the selected source shot/roles')
    requests = []
    for relative, path in checked.items():
        if Path(relative).suffix == '.json':
            value = read(path)
            if isinstance(value, dict) and value.get('schema') == 'CAR_VIDEO_02_CANARY_REQUEST_R01':
                requests.append((relative, value))
    request_path, request = only(requests, 'Actual native render request is missing or ambiguous')
    require(request.get('source_sha256') == SOURCE and request.get('frame_count') == 1086
            and frame in frame_list(request['frames'])
            and tuple(request.get(k) for k in ('fps', 'width', 'height', 'samples', 'threads')) == (24, 1080, 1920, 32, 4),
            'Actual producer request does not authorize this native1080 frame')
    render_request_sha = inputs[request_path]
    binding = ('EXACT_REQUEST_HASH' if chunk['request_sha256'] == render_request_sha
               else verify_legacy_binding(row, render_request_sha, legacy_path))
    manifest_path = request['asset_manifest']; source_path(manifest_path)
    manifest = read(checked[manifest_path]); assets = {a['id']: a for a in manifest['assets']}
    require(len(assets) == len(manifest['assets']), 'Duplicated original licensed asset identity')
    for imported in r['imported_assets']:
        asset = assets.get(imported['asset_id'])
        require(asset is not None and imported['sha256'] == asset['sha256'] == inputs.get(asset['path'])
                and imported['mesh_objects'] > 0 and imported['uniform_scale'] > 0
                and asset.get('license') and asset.get('source_page'), 'Native imported asset is not bound to its original manifest')
    roles = verify_actor(r.get('native_actor'), frame, shots[frame]['roles'])
    if roles: require(r.get('actor_content_included') is True, 'Native actor content missing from frame')
    typo = r.get('native_typography', {})
    require(typo.get('schema') == 'CAR_V02_NATIVE_TYPOGRAPHY_R01' and typo.get('frame') == frame
            and typo.get('objects') and all(x.get('source') == 'NATIVE_EDITABLE_FONT' for x in typo['objects']),
            'Native editable typography is missing or changed')
    missing = r.get('missing_layers', [])
    require(not set(missing).intersection({'actors', 'production actors', 'title', 'dialogue',
            'title and dialogue', 'title and dialogue overlays'}), 'Rendered frame declares missing production layers')
    if png is not None:
        actual = old.png_info(png)
        require(actual['sha256'] == row['png_sha256'] and actual['bytes'] == row['png_bytes'],
                'Actual native1080 PNG bytes differ from original receipt')
    return {'frame': frame, 'shot_id': r['shot_id'], 'source_group': row['source_group'],
            'producer_run_id': row['run_id'], 'producer_git_sha': row['git_sha'], 'producer_job_id': row['job_id'],
            'producer_run_attempt': row['run_attempt'], 'run_attempt_recorded': attempt is not None,
            'record_sha256': row['record_sha256'], 'chunk_record_sha256': row['chunk_record_sha256'],
            'png_sha256': row['png_sha256'], 'png_bytes': row['png_bytes'], 'native_status': r['status'],
            'original_purpose': r['purpose'], 'original_quality_flags': {k: r.get(k) for k in QUALITY_FIELDS},
            'original_missing_layers': missing, 'original_input_catalog_sha256': canonical(inputs),
            'render_request': {'path': request_path, 'sha256': render_request_sha,
                               'chunk_request_sha256': row['request_sha256'], 'binding': binding},
            'original_actor_receipt_sha256': canonical(r.get('native_actor')),
            'constructed_roles': roles, 'visible_roles_or_acting_quality_inferred': False,
            'original_typography_receipt_sha256': canonical(typo),
            'original_chunk_quality_flags': {k: chunk.get(k) for k in ('visual_or_motion_pass', 'final_video_pass')},
            'original_chunk_incomplete_or_failed': result_frames != chunk['frames']
                or any(x.get('process_exit_code') != 0 for x in results),
            'selected_frame_promotes_entire_chunk': False,
            'copied_source_files_verified': len(checked), 'new_render_or_quality_acceptance': False}


def verify_timeline(path, frames):
    frame_list(frames)
    require(frames == list(range(frames[0], frames[-1] + 1)), 'Output timeline is missing frames')
    metadata = media.probe(Path(path)); video = media.video_stream(metadata)
    require((video['width'], video['height']) == (1080, 1920)
            and int(video.get('nb_read_frames', -1)) == len(frames)
            and Fraction(video['r_frame_rate']) == Fraction(video['avg_frame_rate']) == 24
            and abs(float(video['duration']) - len(frames) / 24) < 2e-6, 'Encoded native1080 timeline differs')
    timestamps = json.loads(media.command(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_frames',
        '-show_entries', 'frame=best_effort_timestamp_time', '-of', 'json', str(path)]))['frames']
    require(len(timestamps) == len(frames) and all(abs(float(p['best_effort_timestamp_time']) - i / 24) < 2e-6
            for i, p in enumerate(timestamps)), 'Output has duplicate, dropped or drifting frame timestamps')
    media.command(['ffmpeg', '-v', 'error', '-xerror', '-i', str(path), '-map', '0:v:0', '-map', '0:a:0?', '-f', 'null', '-'])
    return metadata


def put_object(path, directory):
    digest_value = sha(path); destination = directory / digest_value
    if destination.exists():
        require(sha(destination) == digest_value, 'Conflicting deduplicated source bytes')
    else:
        shutil.copy2(path, destination)
    return digest_value


def assemble(selection_path, expected_sha, output, work, registry_path=ROOT / REGISTRY):
    require(os.environ.get('GITHUB_ACTIONS') == 'true', 'Assembly requires its honest GitHub executor')
    require(sha(selection_path) == expected_sha, 'Source-controlled native frame selection changed')
    request = read(selection_path)
    require(sha(registry_path) == request['shot_registry_sha256'], 'Selected current shot registry changed')
    groups, shots = validate_selection(request, read(registry_path))
    output, work = Path(output), Path(work)
    require(not output.exists() and not work.exists(), 'Use fresh native assembly and work directories')
    output.mkdir(parents=True); work.mkdir(parents=True)
    inputs, proof, sequence = work / 'inputs', work / 'proof', work / 'frames'
    for p in (inputs, proof, sequence, proof / 'objects', proof / 'chunks', proof / 'frames'):
        p.mkdir(exist_ok=True)
    shutil.copy2(selection_path, proof / 'selection_request.json')
    shutil.copy2(registry_path, proof / 'shot_registry.json')
    shutil.copy2(LEGACY, proof / LEGACY.name)
    paths, artifacts, rows, evidence = {}, [], [], []
    token = os.environ.get('GH_TOKEN')
    for group in groups.values():
        for identifier in group['record_artifact_ids'] + group['image_artifact_ids']:
            pin = fetch_artifact(identifier, group, token)
            paths[identifier] = old.archive(pin, inputs, token); artifacts.append(pin)
        for frame in group['frames']:
            record_id, record_path = only(((i, p) for i in group['record_artifact_ids']
                for p in paths[i].glob(f'**/F{frame:06d}/frame_record.json')), 'Native record missing or duplicated')
            image_id, png = only(((i, p) for i in group['image_artifact_ids']
                for p in paths[i].glob(f'**/frame_{frame:06d}.png')), 'Native PNG missing or duplicated')
            chunk_path = only(paths[record_id].rglob('chunk_record.json'), 'Original chunk record missing or ambiguous')
            r, chunk = read(record_path), read(chunk_path)
            recorded_attempt = chunk.get('run_attempt')
            require((int(recorded_attempt) if recorded_attempt is not None else None) == group.get('run_attempt'),
                    'Request must select the actual recorded attempt or legacy null')
            row = {'frame': frame, 'source_group': group['id'], 'run_id': group['run_id'],
                   'git_sha': group['git_sha'], 'run_attempt': group.get('run_attempt'),
                   'job_id': chunk['job_id'], 'chunk_frames': chunk['frames'],
                   'request_sha256': chunk['request_sha256'], 'record_artifact_id': record_id,
                   'image_artifact_id': image_id, 'record_sha256': sha(record_path),
                   'chunk_record_sha256': sha(chunk_path), 'png_sha256': r['png']['sha256'],
                   'png_bytes': r['png']['bytes'], 'input_sha256': r['input_sha256']}
            source_root = record_path.parent / 'source_snapshot'
            resolver = lambda relative, expected: source_root / source_path(relative)
            evidence.append(verify_original(row, record_path, chunk_path, resolver, shots, png))
            for relative, expected in row['input_sha256'].items():
                if '/assets/' not in relative:
                    require(put_object(resolver(relative, expected), proof / 'objects') == expected,
                            'Original source changed during proof preparation')
            target = proof / 'frames' / f'F{frame:06d}'; target.mkdir()
            shutil.copy2(record_path, target / 'frame_record.json')
            shutil.copy2(chunk_path, proof / 'chunks' / (row['chunk_record_sha256'] + '.json'))
            shutil.copy2(png, sequence / f'frame_{frame:06d}.png')
            rows.append(row)
    rows.sort(key=lambda x: x['frame']); evidence.sort(key=lambda x: x['frame'])
    require([r['frame'] for r in rows] == request['frames'], 'Verified frame coverage differs')
    integration = {'schema': 'CAR_V02_NATIVE1080_DERIVED_INTEGRATION_R01', 'request_sha256': expected_sha,
                   'artifact_pins': artifacts, 'frame_sources': rows}
    dump(proof / 'integration.json', integration)
    dump(proof / 'FRAME_PROVENANCE.json', evidence)
    shutil.copy2(proof / 'FRAME_PROVENANCE.json', output / 'FRAME_PROVENANCE.json')
    first, last = request['frames'][0], request['frames'][-1]
    name = ('VIDEO_02_NATIVE1080_FULL1086_SILENT.mp4' if request['kind'] == FULL
            else f'VIDEO_02_{shots[first]["id"]}_F{first:06d}_F{last:06d}_NATIVE1080_SILENT.mp4')
    movie = output / name
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-n', '-framerate', '24', '-start_number', str(first),
        '-i', str(sequence / 'frame_%06d.png'), '-map', '0:v:0', '-frames:v', str(len(rows)),
        '-c:v', 'libx264', '-threads', '4', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p',
        '-an', '-map_metadata', '-1', '-map_chapters', '-1', '-movflags', '+faststart', str(movie)],
        check=True, timeout=1800)
    metadata = verify_timeline(movie, request['frames'])
    require(len(metadata['streams']) == 1 and media.audio_stream(metadata) is None, 'Expected silent native video only')
    index = {str(p.relative_to(proof)): {'sha256': sha(p), 'bytes': p.stat().st_size}
             for p in sorted(proof.rglob('*')) if p.is_file()}
    dump(proof / 'FILE_INDEX.json', index)
    bundle = output / 'IMMUTABLE_NATIVE_PROOFS.zip'
    with zipfile.ZipFile(bundle, 'x', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in sorted(proof.rglob('*')):
            if p.is_file(): z.write(p, p.relative_to(proof))
    receipt = {'schema': ASSEMBLY_SCHEMA, 'status': FULL_STATUS if request['kind'] == FULL else SHOT_STATUS,
               'kind': request['kind'], 'profile': PROFILE, 'source_sha256': SOURCE, 'source_frame_count': 1086,
               'original_frame_range': [first, last], 'selected_frame_count': len(rows),
               'complete1086_sequence': request['kind'] == FULL, 'selection_request_sha256': expected_sha,
               'integration_sha256': sha(proof / 'integration.json'), 'frame_provenance_sha256': sha(proof / 'FRAME_PROVENANCE.json'),
               'native_frame_set_sha256': canonical(evidence), 'video': media.output_summary(movie, metadata),
               'immutable_proofs': {'file': bundle.name, 'sha256': sha(bundle), 'bytes': bundle.stat().st_size,
                                    'index_sha256': canonical(index)},
               'verifiers': {'assembler_sha256': sha(__file__), 'native_png_helper_sha256': sha(old.__file__),
                             'strict_media_sha256': sha(media.__file__), 'legacy_binding_sha256': sha(LEGACY)},
               'repository': REPOSITORY, 'assembly_run_id': os.environ['GITHUB_RUN_ID'],
               'assembly_run_attempt': os.environ['GITHUB_RUN_ATTEMPT'], 'assembly_commit': os.environ['GITHUB_SHA'],
               'actual_native_pngs_verified': True, 'original_snapshots_verified': True,
               'source_specific_status_flags_retained': True, 'asset_manifest_bindings_checked': True,
               'asset_payloads_rechecked_locally': False, 'original_packed_scenes_downloaded': False,
               'decoded_preview_frames_used': False, 'upscale_performed': False, 'interpolation_performed': False,
               'new_render_calls': 0, 'private_reference_media_input': False, 'audio_present': False,
               'constructed_roles_verified_not_visibility': True, 'visual_pass': False, 'motion_pass': False,
               'full_video_qa_rounds': 0, 'final_video_pass': False}
    dump(output / 'ASSEMBLY_RECEIPT.json', receipt)
    return receipt


def verify_bundle(bundle, receipt, destination):
    destination = Path(destination); safe_extract(bundle, destination)
    index = read(destination / 'FILE_INDEX.json')
    require(canonical(index) == receipt['immutable_proofs']['index_sha256'], 'Immutable proof index changed')
    require({str(p.relative_to(destination)) for p in destination.rglob('*') if p.is_file()}
            == set(index) | {'FILE_INDEX.json'}, 'Native proof members missing or extra')
    for relative, pin in index.items():
        p = destination / relative
        require(p.is_file() and sha(p) == pin['sha256'] and p.stat().st_size == pin['bytes'],
                'Immutable native proof changed in transit')
    request = read(destination / 'selection_request.json')
    require(sha(destination / 'selection_request.json') == receipt['selection_request_sha256']
            and sha(destination / 'shot_registry.json') == request['shot_registry_sha256'], 'Original selection changed')
    groups, shots = validate_selection(request, read(destination / 'shot_registry.json'))
    require(request['kind'] == receipt['kind'] and len(request['frames']) == receipt['selected_frame_count']
            and [request['frames'][0], request['frames'][-1]] == receipt['original_frame_range'],
            'Receipt promotes another native selection')
    integration = read(destination / 'integration.json')
    require(sha(destination / 'integration.json') == receipt['integration_sha256']
            and integration['request_sha256'] == receipt['selection_request_sha256']
            and [r['frame'] for r in integration['frame_sources']] == request['frames'], 'Native integration changed')
    pins = {a['id']: a for a in integration['artifact_pins']}
    require(len(pins) == len(integration['artifact_pins']), 'Duplicate immutable artifact pin')
    expected_ids = {i for g in groups.values() for k in ('record_artifact_ids', 'image_artifact_ids') for i in g[k]}
    require(set(pins) == expected_ids, 'Original artifact set changed')
    actual = []
    for row in integration['frame_sources']:
        g = groups[row['source_group']]
        require(row['frame'] in g['frames'] and (row['run_id'], row['git_sha'], row['run_attempt'])
                == (g['run_id'], g['git_sha'], g.get('run_attempt')), 'Native producer group changed')
        for key, allowed in (('record_artifact_id', 'record_artifact_ids'), ('image_artifact_id', 'image_artifact_ids')):
            pin = pins[row[key]]
            require(row[key] in g[allowed] and (pin['run_id'], pin['git_sha']) == (g['run_id'], g['git_sha']),
                    'Original image or record archive belongs to another producer')
        actual.append(verify_original(row, destination / 'frames' / f'F{row["frame"]:06d}' / 'frame_record.json',
            destination / 'chunks' / (row['chunk_record_sha256'] + '.json'),
            lambda relative, expected: destination / 'objects' / expected, shots,
            legacy_path=destination / LEGACY.name))
    original = read(destination / 'FRAME_PROVENANCE.json')
    require(sha(destination / 'FRAME_PROVENANCE.json') == receipt['frame_provenance_sha256']
            and canonical(actual) == canonical(original) == receipt['native_frame_set_sha256'],
            'Original native record/source evidence no longer matches GitHub pixel verification')
    return {'native_frames': len(actual), 'source_groups': len(groups),
            'native_frame_set_sha256': canonical(actual), 'native_pngs_rechecked_locally': False,
            'scope': 'ORIGINAL_RECORD_AND_SOURCE_CHAIN_WITH_PRIOR_GITHUB_PNG_VERIFICATION'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selection', type=Path, required=True)
    parser.add_argument('--expected-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    result = assemble(args.selection, args.expected_sha256, args.output, args.work)
    print(json.dumps({'status': result['status'], 'video': result['video'], 'final_video_pass': False}))


if __name__ == '__main__':
    main()
