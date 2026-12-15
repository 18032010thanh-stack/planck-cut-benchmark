#!/usr/bin/env python3
"""Recover selected ordinary V01 PNGs without changing a failed job's status.

Input is an explicit local manifest of original GitHub artifact metadata/ZIPs,
the original plan identity, and selected frames. This verifies the old native
source, not its equivalence to a newer checkout. Output is evidence for an
environment review only. It cannot activate actors or admit a final video.
No Blender execution, network access, artifact mutation or scene rerendering.
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import zipfile
import zlib

REQUEST_SCHEMA = 'CAR_V01_PARTIAL_RECOVERY_REQUEST_V1'
OUTPUT_SCHEMA = 'CAR_V01_SELECTED_PARTIAL_OUTPUT_RECOVERY_V1'
STATUS = 'SELECTED_NATIVE_PNGS_VERIFIED_ORIGINAL_JOBS_REMAIN_FAILED'
USE = 'ENVIRONMENT_REVIEW_ONLY'
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
BLENDER_BINARY = '23fa8e83d8152f11246d7172819baa5a00e8e1e706dbc204cc85912db3f368c4'
BLENDER_ARCHIVE = '4da1c956673c0485e63054e563ee69198cc8f80d8157dd7592dffc8a6a5592e6'
RECEIPTS = ('job_receipt.json', 'frame_records.json', 'noble_runtime.json',
            'noble_runtime_binding.json', 'direct_plan.json', 'driver_config.json',
            'asset_preparation.json', 'asset_manifest.json')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical_sha(value):
    return sha(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode())


def digest(value, length=64):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{'+str(length)+'}', value) is not None


def json_bytes(data):
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'Duplicate JSON field: '+key)
            result[key] = value
        return result
    def bad_constant(value):
        raise ValueError('Nonfinite JSON constant: '+value)
    return json.loads(data, object_pairs_hook=unique_pairs, parse_constant=bad_constant)


def ordered_frames(value):
    return (isinstance(value, list) and bool(value)
            and all(type(frame) is int and 0 <= frame < 623 for frame in value)
            and value == sorted(set(value)))


class Artifact:
    def __init__(self, entry, kind, identity, job_id, base):
        expected = f"car-{kind}-{identity['run_id']}-{identity['run_attempt']}-{job_id}"
        require(entry.get('name') == expected, 'Artifact name/run/job mismatch')
        require(type(entry.get('id')) is int and entry['id'] > 0, 'Missing artifact ID')
        require(re.fullmatch('sha256:[0-9a-f]{64}', entry.get('digest', '')),
                'Artifact lacks its original GitHub digest')
        origin = entry.get('workflow_run', {})
        require(str(origin.get('id')) == str(identity['run_id'])
                and origin.get('head_sha') == identity['git_sha'], 'Artifact source commit mismatch')
        require(isinstance(entry.get('path'), str) and entry['path'], 'Missing local artifact ZIP')
        self.path = (base/entry['path']).resolve()
        data = self.path.read_bytes()
        require(len(data) == entry.get('size_in_bytes') and 'sha256:'+sha(data) == entry['digest'],
                'Original artifact ZIP size/hash mismatch: '+expected)
        self.zip = zipfile.ZipFile(self.path)
        names = set()
        for item in self.zip.infolist():
            path = PurePosixPath(item.filename)
            require(not path.is_absolute() and '..' not in path.parts and '\\' not in item.filename
                    and not stat.S_ISLNK(item.external_attr >> 16) and item.filename not in names,
                    'Unsafe or duplicate ZIP member')
            names.add(item.filename)
        require(self.zip.testzip() is None, 'Original artifact ZIP CRC mismatch')
        self.proof = {key: entry[key] for key in ('id', 'name', 'digest', 'size_in_bytes')}

    def read(self, name):
        require(name in self.zip.namelist(), 'Missing original artifact member: '+name)
        return self.zip.read(name)

    def close(self):
        self.zip.close()


def png_info(data):
    """Check full PNG CRC/zlib payload, not only its file extension or IHDR."""
    require(data[:8] == b'\x89PNG\r\n\x1a\n', 'Invalid PNG signature')
    offset, ihdr, payload, ended = 8, None, bytearray(), False
    while offset < len(data):
        require(offset+12 <= len(data), 'Truncated PNG chunk')
        size = struct.unpack('>I', data[offset:offset+4])[0]
        end = offset+12+size
        require(end <= len(data), 'Truncated PNG payload')
        kind, body = data[offset+4:offset+8], data[offset+8:end-4]
        require(zlib.crc32(kind+body) & 0xffffffff == struct.unpack('>I', data[end-4:end])[0],
                'PNG chunk CRC mismatch')
        if ihdr is None:
            require(kind == b'IHDR' and size == 13, 'PNG must begin with one IHDR')
            ihdr = struct.unpack('>IIBBBBB', body)
        elif kind == b'IHDR':
            raise ValueError('Duplicate PNG IHDR')
        elif kind == b'IDAT':
            payload.extend(body)
        elif kind == b'IEND':
            require(size == 0 and end == len(data), 'Malformed PNG end/trailing bytes')
            ended = True
            break
        offset = end
    require(ended and ihdr is not None and payload, 'Incomplete PNG')
    width, height, bits, color, compression, filtering, interlace = ihdr
    require(0 < width <= 7680 and 0 < height <= 7680 and bits == 8 and color in (2, 6)
            and (compression, filtering, interlace) == (0, 0, 0), 'Unsupported native PNG profile')
    channels = 3 if color == 2 else 4
    stride = 1+width*channels
    expected = stride*height
    decoder = zlib.decompressobj()
    decoded = decoder.decompress(bytes(payload), expected+1)
    require(len(decoded) == expected and decoder.eof and not decoder.unused_data
            and not decoder.unconsumed_tail and all(decoded[n] <= 4 for n in range(0, expected, stride)),
            'PNG scanline payload is incomplete or invalid')
    return {'width': width, 'height': height, 'channels': channels, 'bytes': len(data), 'sha256': sha(data)}


def verify_plan(raw, identity):
    plan = json_bytes(raw)
    require(sha(raw) == identity['plan_file_sha256'], 'Original plan file hash mismatch')
    body = dict(plan); plan_id = body.pop('plan_id', None)
    require(plan_id == identity['plan_id'] == canonical_sha(body), 'Original plan identity mismatch')
    require(plan.get('git_sha') == identity['git_sha'], 'Original plan source mismatch')
    require(plan.get('request_sha256') == identity['request_sha256'], 'Original request hash mismatch')
    catalog = plan.get('source_hashes', {})
    require(isinstance(catalog, dict) and bool(catalog)
            and all(isinstance(path, str) and not PurePosixPath(path).is_absolute()
                    and '..' not in PurePosixPath(path).parts and digest(value)
                    for path, value in catalog.items()), 'Malformed original source catalog')
    require(canonical_sha(catalog) == identity['source_catalog_sha256'], 'Original dependencies changed')
    for path in ('car_references/infra/render_job.py', 'car_references/video01/environment.py',
                 'car_references/assets/manifest.json'):
        require(path in catalog, 'Required original dependency is absent: '+path)
    request = plan.get('request', {})
    require(request.get('stage') in ('env_canary', 'env_motion', 'env_full')
            and request.get('frame_count') == 623 and ordered_frames(request.get('frames'))
            and request.get('save_blend') is True
            and not request.get('character_activation') and not plan.get('character_activation')
            and not request.get('audit_mode') and not request.get('native_shot_overrides')
            and plan.get('builder_module') == 'car_references.video01.environment',
            'Only saved ordinary V01 environment source can be recovered')
    require(plan.get('asset_manifest_sha256') == catalog['car_references/assets/manifest.json']
            and re.fullmatch('car-refs-assets-v1-[0-9a-f]{64}', plan.get('asset_cache_key', '')),
            'Original asset dependency binding is invalid')
    return plan


def unique_records(rows, key, label):
    require(isinstance(rows, list) and all(isinstance(row, dict) and key in row for row in rows),
            'Missing '+label+' records')
    result = {row[key]: row for row in rows}
    require(len(result) == len(rows), 'Duplicate '+label+' record')
    return result


def verify_job(plan, identity, job, selected, archive, images):
    raw = {name: archive.read(name) for name in RECEIPTS}
    data = {name: json_bytes(value) for name, value in raw.items()}
    receipt, runtime, binding, direct, driver, assets = (data[name] for name in
        ('job_receipt.json', 'noble_runtime.json', 'noble_runtime_binding.json',
         'direct_plan.json', 'driver_config.json', 'asset_preparation.json'))
    request = plan['request']
    for value in (receipt, runtime, binding, direct, assets):
        require(value.get('git_sha') == identity['git_sha']
                and str(value.get('run_id')) == str(identity['run_id'])
                and str(value.get('run_attempt')) == str(identity['run_attempt']), 'Native receipt identity mismatch')
    require(receipt.get('id') == runtime.get('job_id') == binding.get('job_id') == job['id']
            and direct.get('selected_job', {}).get('id') == job['id'], 'Native job identity mismatch')
    require(all(value.get('plan_id') == plan['plan_id'] for value in (receipt, runtime, direct, driver))
            and driver.get('git_sha') == identity['git_sha'] and driver.get('request') == request
            and driver.get('frames') == job['frames'] and driver.get('builder_module') == plan['builder_module'],
            'Native driver/plan/dependency identity mismatch')
    require(receipt.get('request_id') == request['request_id'] and receipt.get('stage') == request['stage']
            and receipt.get('expected_frames') == runtime.get('expected_frames') == job['frames'],
            'Native request or planned coverage mismatch')
    require(runtime.get('plan_file_sha256') == identity['plan_file_sha256']
            and runtime.get('request_sha256') == direct.get('request_sha256') == identity['request_sha256']
            and runtime.get('workflow_sha256') == direct.get('workflow_sha256') == identity['workflow_sha256'],
            'Original runtime/request/workflow hash binding mismatch')
    require(runtime.get('status') == 'NOBLE_RUNTIME_READY_NATIVE_RESULT_PENDING'
            and runtime.get('blender_binary_sha256') == BLENDER_BINARY
            and runtime.get('blender_archive_sha256') == BLENDER_ARCHIVE
            and runtime.get('quality') == {key: request[key] for key in ('width','height','samples','threads','save_blend')}
            and runtime.get('dependencies') and all(value is True for value in runtime['dependencies'].values()),
            'Original native runtime was not verified')
    require(receipt.get('status') == 'FAILED_PARTIAL_OUTPUT_PRESERVED'
            and receipt.get('error') and receipt.get('missing_frames')
            and receipt.get('blender_exit_code') != 0
            and binding.get('status') == 'FAILED_CLOSED_NO_NATIVE_SUCCESS_CLAIM'
            and binding.get('native_step_outcome') in ('failure', 'cancelled')
            and binding.get('visual_pass') is False and binding.get('motion_pass') is False,
            'Recovery requires the unchanged original failed job/binding')
    require(receipt.get('visual_status') == 'NOT_REVIEWED' and receipt.get('motion_status') == 'NOT_REVIEWED'
            and receipt.get('final_status') == 'NOT_PASS', 'Original unresolved quality flags changed')
    require(not any(receipt.get(key) for key in ('frame_receipt_error', 'scene_error')),
            'Job has an unresolved global frame/scene verification error')
    require(assets.get('status') == 'LOCKED_ASSETS_PREPARED_NOT_VISUAL_READY' and assets.get('failures') == []
            and assets.get('manifest_sha256') == plan['asset_manifest_sha256'] == sha(raw['asset_manifest.json']),
            'Original asset preparation/manifest mismatch')
    summaries = unique_records(receipt.get('frames'), 'frame_zero_based', 'frame summary')
    records = unique_records(data['frame_records.json'], 'frame_zero_based', 'native frame')
    require(set(summaries).issubset(job['frames'])
            and receipt['missing_frames'] == sorted(set(job['frames'])-set(summaries)),
            'Original missing-frame declaration is inconsistent')
    invalid = {row.get('frame_zero_based') for row in receipt.get('invalid_frames', [])}
    scenes = unique_records(receipt.get('scene_files'), 'file', 'scene')
    proofs = []
    for frame in selected:
        require(frame in job['frames'] and frame in summaries and frame in records
                and frame not in invalid and frame not in receipt['missing_frames'],
                'Selected frame is missing or invalid: '+str(frame))
        require(not any(frame in value for key, value in request.items()
                        if key.endswith('_diagnostic_frames') and value)
                and frame not in request.get('component_probe_frames', []), 'Selected frame is a diagnostic/probe')
        record, summary = records[frame], summaries[frame]
        expected_file = f'frame_{frame:06d}.png'
        require(record.get('file') == summary.get('file') == expected_file, 'Native frame filename mismatch')
        for key in ('sha256', 'bytes', 'width', 'height', 'samples', 'fps'):
            require(key in record and key in summary and record[key] == summary[key],
                    'Native frame/summary mismatch: '+key)
        require(record['fps'] == 24 and all(record[key] == request[key] for key in ('width','height','samples')),
                'Selected frame quality/timing differs from original plan')
        source = record.get('source', {})
        require(source.get('git_sha') == identity['git_sha'] and source.get('plan_id') == plan['plan_id']
                and str(source.get('run_id')) == str(identity['run_id'])
                and str(source.get('run_attempt')) == str(identity['run_attempt'])
                and source.get('builder_module') == plan['builder_module'] and not source.get('shot_override'),
                'Selected frame source provenance mismatch')
        metadata = record.get('builder_metadata', {})
        require(metadata.get('frame') == frame and metadata.get('reference_sha256') == REFERENCE_SHA256
                and metadata.get('characters_included') is False and metadata.get('quality_pass') is False
                and not metadata.get('pose_diagnostic_only'), 'Selected frame is not unaccepted ordinary environment')
        for row in (record, summary):
            require(not any(row.get(key) for key in ('pose_diagnostic_only', 'character_production',
                                                     'actor_stage_processed', 'actor_content_included')),
                    'Actor/diagnostic content cannot enter partial environment recovery')
        actual = png_info(images.read(expected_file))
        require(all(actual[key] == record[key] for key in ('sha256','bytes','width','height')),
                'Actual selected PNG size/hash/dimensions mismatch')
        snapshot = record.get('scene_snapshot', {})
        scene = scenes.get(snapshot.get('file'))
        require(scene is not None and all(snapshot.get(key) == scene.get(key) for key in ('file','bytes','sha256'))
                and digest(snapshot.get('sha256')) and digest(snapshot.get('state_sha256'))
                and snapshot.get('status') in ('PACKED_REOPENED_FRAME_SCENE_NOT_FULL_ANIMATION_PROOF',
                                               'PACKED_AND_BUNDLED_REOPENED_FRAME_SCENE_NOT_FULL_ANIMATION_PROOF'),
                'Selected frame lacks its original saved/reopened scene record')
        for phase, field in (('before','resources_before_save'), ('after','resources_after_reopen')):
            name = f"resources/F{frame:06d}_{record['shot']}.{phase}.json"
            require(json_bytes(archive.read(name)) == snapshot.get(field), 'Scene resource receipt mismatch')
        proofs.append({'frame': frame, 'file': expected_file, **actual, 'fps': record['fps'],
                       'samples': record['samples'], 'native_record_sha256': canonical_sha(record),
                       'job_summary_sha256': canonical_sha(summary), 'source': source,
                       'original_scene_record': scene, 'scene_bytes_independently_recovered': False,
                       'scene_reopen_evidence': 'ORIGINAL_RUNTIME_RECEIPT_ONLY_NO_NEW_BLENDER_EXECUTION',
                       'original_pending_quality_items': metadata.get('pending_quality_items', []),
                       'visual_pass': False, 'motion_pass': False, 'final_video_pass': False})
    failure_keys = ('status','error','blender_exit_code','missing_frames','invalid_frames',
                    'visual_status','motion_status','final_status','frame_receipt_error','scene_error')
    return {'job_id': job['id'], 'selected_frames': selected, 'original_expected_frames': job['frames'],
            'original_failure': {key: receipt[key] for key in failure_keys if key in receipt},
            'original_runtime_binding': binding,
            'original_receipt_sha256': {name: sha(value) for name, value in raw.items()}, 'frames': proofs}


def recover(manifest, base):
    require(manifest.get('schema') == REQUEST_SCHEMA and manifest.get('target_use') == USE,
            'Recovery is restricted to explicit environment-review evidence')
    require(re.fullmatch('[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', manifest.get('repository', '')),
            'Missing repository identity')
    identity = manifest.get('original', {})
    for key in ('plan_id','plan_file_sha256','request_sha256','workflow_sha256','source_catalog_sha256'):
        require(digest(identity.get(key)), 'Missing original identity: '+key)
    require(digest(identity.get('git_sha'), 40)
            and all(re.fullmatch('[1-9][0-9]*', str(identity.get(key, ''))) for key in ('run_id','run_attempt')),
            'Missing original commit/run/attempt')
    jobs = manifest.get('jobs')
    require(isinstance(jobs, list) and jobs, 'No explicitly selected recovery jobs')
    with ExitStack() as stack:
        def artifact(entry, kind, job_id):
            value = Artifact(entry, kind, identity, job_id, base)
            stack.callback(value.close)
            return value
        original = artifact(manifest['plan_artifact'], 'direct-plan', manifest['plan_job_id'])
        plan = verify_plan(original.read('car_render_plan.json'), identity)
        planned = unique_records(plan['jobs'], 'id', 'planned job')
        results, artifacts, seen, seen_jobs = [], [original.proof], set(), set()
        for item in jobs:
            job_id, frames = item.get('job_id'), item.get('selected_frames')
            require(job_id in planned and job_id not in seen_jobs and ordered_frames(frames)
                    and not seen.intersection(frames), 'Recovery job/frame scope is missing or duplicated')
            seen_jobs.add(job_id); seen.update(frames)
            receipts = artifact(item['receipt_artifact'], 'receipts', job_id)
            images = artifact(item['frame_artifact'], 'frames', job_id)
            artifacts.extend((receipts.proof, images.proof))
            results.append(verify_job(plan, identity, planned[job_id], frames, receipts, images))
        require(len({entry['id'] for entry in artifacts}) == len(artifacts), 'Duplicate artifact identity')
    result = {'schema': OUTPUT_SCHEMA, 'status': STATUS, 'allowed_use': USE,
              'repository': manifest['repository'], 'original': identity,
              'request_manifest_sha256': canonical_sha(manifest),
              'verifier_sha256': sha(Path(__file__).read_bytes()),
              'native_source_catalog_file_count': len(plan['source_hashes']),
              'native_asset_manifest_sha256': plan['asset_manifest_sha256'],
              'native_asset_cache_key': plan['asset_cache_key'],
              'selected_frames': sorted(seen), 'selected_frame_count': len(seen),
              'original_artifacts': artifacts, 'jobs': results,
              'source_equivalence_to_other_commits': 'NOT_EVALUATED_REQUIRES_SEPARATE_FRAME_SCOPED_REVIEW',
              'original_failures_preserved': True, 'entire_job_success_claimed': False,
              'visual_pass': False, 'motion_pass': False, 'environment_gate_pass': False,
              'production_actors': False, 'final_video_pass': False, 'whole_video_QA_rounds': 0}
    result['recovery_id'] = canonical_sha(result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    manifest_path = args.manifest.resolve()
    require(not args.output.exists(), 'Refusing to overwrite an existing recovery receipt')
    result = recover(json_bytes(manifest_path.read_bytes()), manifest_path.parent)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+'\n')
    print(json.dumps({'status': result['status'], 'selected_frames': result['selected_frames'],
                      'recovery_id': result['recovery_id'], 'original_jobs_remain_failed': True,
                      'environment_gate_pass': False, 'final_video_pass': False}))


if __name__ == '__main__':
    main()
