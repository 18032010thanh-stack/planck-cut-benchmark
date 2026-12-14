#!/usr/bin/env python3
"""Locally attach the authorized original audio to a verified silent V01.

No source media is uploaded. Both video and audio packets are copied and
verified. Technical integrity never stands in for the three full-film QA
rounds, visual acceptance, interaction review or listening.
"""
from __future__ import annotations
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import tempfile

import assemble_video as strict
from assemble_github_v01 import (SCHEMA, STATUS, RECEIPT_FILES, frame_set_hash,
                                 safe_extract, validate_full_request, verify_runtime_binding)
from character_activation import verify_assembly_actor_mode, verify_assembly_frame_actor

REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'


def validate_intermediate(manifest):
    if (manifest.get('schema') != SCHEMA or manifest.get('status') != STATUS
            or manifest.get('stage') != 'final' or manifest.get('native_kind') != 'final'
            or manifest.get('private_reference_media_input') is not False
            or manifest.get('final_video_pass') is not False
            or manifest.get('video', {}).get('frames') != 623
            or manifest.get('video', {}).get('dimensions') != [1080, 1920]
            or manifest.get('video', {}).get('fps') != '24/1'
            or manifest.get('audio', {}).get('status') != 'PRIVATE_LOCAL_MUX_PENDING'):
        raise ValueError('Only a verified full final-stage actor intermediate may receive final private audio')


def video_packet_hash(path):
    value = strict.command(['ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:v:0',
                            '-c:v', 'copy', '-f', 'hash', '-hash', 'sha256', '-']).strip()
    if not value.startswith('SHA256=') or len(value) != 71:
        raise ValueError('Video packet hash is unavailable')
    return value[7:]


def verify_bundle(bundle, manifest, destination):
    safe_extract(bundle, destination)
    plan_path = Path(destination)/'car_render_plan.json'
    if strict.sha(plan_path) != manifest['plan_file_sha256']:
        raise ValueError('Immutable native plan bytes changed in transit')
    plan = strict.load_plan(plan_path); validate_full_request(plan['request'])
    activation = verify_assembly_actor_mode(plan, 'final')
    if (plan['plan_id'] != manifest['plan_id'] or plan['git_sha'] != manifest['git_sha']
            or activation != manifest['verified_actor_activation']):
        raise ValueError('Intermediate actor/source identity differs from its immutable native plan')
    records = []; runtime_proofs = []
    for job in plan['jobs']:
        directory = Path(destination)/job['id']
        runtime_proofs.append(verify_runtime_binding(directory, plan, plan_path,
            manifest['run_id'], manifest['run_attempt'], job,
            manifest['request_sha256'], manifest['workflow_sha256']))
        receipt = json.loads((directory/'job_receipt.json').read_text())
        for row in receipt['frames']:
            verify_assembly_frame_actor(row, activation, row['frame_zero_based'])
            if row.get('pose_diagnostic_only') or row.get('builder_metadata', {}).get('pose_diagnostic_only'):
                raise ValueError('Diagnostic frame appeared in the final native chain')
            records.append({**row, 'job_id': job['id'], 'run_id': str(receipt['run_id']),
                            'run_attempt': int(receipt['run_attempt'])})
    records.sort(key=lambda row: row['frame_zero_based'])
    if [row['frame_zero_based'] for row in records] != list(range(623)):
        raise ValueError('Final native receipts do not cover each frame exactly once')
    selected = [{key: row[key] for key in ('frame_zero_based', 'file', 'sha256', 'bytes',
                                         'width', 'height', 'samples', 'fps', 'job_id',
                                         'run_id', 'run_attempt')} for row in records]
    if (selected != manifest['frame_sources'] or frame_set_hash(records) != manifest['frame_set_sha256']
            or runtime_proofs != manifest['runtime_bindings']):
        raise ValueError('The downloaded native frame/runtime chain differs from the GitHub assembly proof')
    return {'plan_id': plan['plan_id'], 'git_sha': plan['git_sha'],
            'frame_set_sha256': frame_set_hash(records), 'native_frames': 623,
            'native_jobs': len(plan['jobs']), 'verified_actor_activation': activation}


def finish(video, receipt, bundle, audio, output):
    if os.environ.get('GITHUB_ACTIONS') == 'true':
        raise RuntimeError('Private audio finishing must remain local to the authorized workspace')
    video, receipt, bundle, audio, output = map(Path, (video, receipt, bundle, audio, output))
    if output.exists() or output.resolve() in {path.resolve() for path in (video, receipt, bundle, audio)}:
        raise ValueError('Final output must be a new file separate from every input')
    manifest = json.loads(receipt.read_text()); validate_intermediate(manifest)
    if (strict.sha(video) != manifest['video']['sha256']
            or strict.sha(bundle) != manifest['immutable_receipts']['sha256']
            or strict.sha(audio) != REFERENCE_SHA256):
        raise ValueError('Silent video, native receipt bundle or authorized private source identity differs')
    if strict.sha(Path(strict.__file__)) != manifest['strict_assembler_sha256']:
        raise ValueError('Use the frozen native run assembler for the private audio verification')
    metadata = strict.verify_timeline(video, 1080, 1920)
    if strict.audio_stream(metadata) is not None:
        raise ValueError('Expected the original silent GitHub intermediate')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='v01-private-audio-proof-', dir=output.parent) as temporary:
        native = verify_bundle(bundle, manifest, Path(temporary)/'receipts')
        original_audio = strict.probe(audio)
        if strict.audio_stream(original_audio) is None:
            raise ValueError('Authorized private source has no intended audio stream')
        target = Path(temporary)/'final.mp4'
        strict.mux_original_audio(video, audio, target)
        final_metadata = strict.verify_timeline(target, 1080, 1920)
        audio_proof = strict.verify_audio_copy(audio, target, original_audio, final_metadata)
        video_before, video_after = video_packet_hash(video), video_packet_hash(target)
        if video_before != video_after:
            raise ValueError('Private mux altered the original native encoded video packets')
        target.replace(output)
    result = {'schema': 'V01_PRIVATE_ORIGINAL_AUDIO_FINISH_R01',
              'status': 'TECHNICAL_PASS_NATIVE_VIDEO_AND_ORIGINAL_AUDIO_NOT_FINAL_QA',
              'intermediate_receipt_sha256': strict.sha(receipt),
              'immutable_receipts_bundle_sha256': strict.sha(bundle),
              'native_source_chain': native,
              'video': strict.output_summary(output, final_metadata),
              'video_packet_sha256_before_after': video_after,
              'video_reencoding_performed': False, 'audio': audio_proof,
              'private_source_uploaded': False,
              'visual_pass': False, 'motion_pass': False, 'perceptual_audio_qa': 'NOT_PERFORMED',
              'full_video_qa_rounds': 0, 'final_video_pass': False,
              'completed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    output.with_suffix('.receipt.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ('video', 'receipt', 'bundle', 'audio', 'output'):
        parser.add_argument('--'+argument, type=Path, required=True)
    args = parser.parse_args()
    result = finish(args.video, args.receipt, args.bundle, args.audio, args.output)
    print(json.dumps({'status': result['status'], 'video': result['video'],
                      'private_source_uploaded': False, 'final_video_pass': False}))


if __name__ == '__main__':
    main()
