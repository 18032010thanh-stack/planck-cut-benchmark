"""Locally copy original audio onto the verified cross-run native1080 film.

The unchanged encoded video is bound to its prior GitHub actual-PNG checks.
The immutable source/record chain is rechecked here; missing original PNGs are
never claimed to have been checked again. Private source media stays local.
"""
from __future__ import annotations
import argparse
import datetime
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'car_references/infra'))
from car_references.qa import assemble_native1080 as native
from car_references.qa import assemble_actor_review as review
from car_references.infra import assemble_video as strict
from car_references.infra.assemble_github_v01 import safe_extract
from car_references.infra.finish_v01_private_audio import video_packet_hash
from car_references.infra.character_activation import verify_assembly_frame_actor

require, read, sha, canonical = review.require, review.read, review.sha, review.canonical


def validate_intermediate(receipt):
    require(receipt.get('schema') == native.ASSEMBLY_SCHEMA
            and receipt.get('status') == native.FULL_STATUS
            and receipt.get('kind') == native.FULL_KIND
            and receipt.get('profile') == native.PROFILE and receipt.get('fps') == 24
            and receipt.get('selected_frame_count') == 623
            and receipt.get('original_frame_range') == [0, 622]
            and receipt.get('complete623_actor_sequence') is True
            and receipt.get('all_selected_frames_produced_at_final_stage') is True
            and receipt.get('all_selected_frames_are_verified_native_production') is True
            and receipt.get('native_pass_pixels_verified_at_assembly') is True
            and receipt.get('reference_sha256') == native.REFERENCE
            and all(receipt.get(k) is False for k in
                    ('decoded_preview_frames_used', 'interpolation_performed', 'upscale_performed',
                     'private_reference_media_input', 'audio_present', 'final_video_pass'))
            and receipt.get('full_video_qa_rounds') == 0,
            'Only a complete verified final-stage native1080 intermediate can receive final private audio')


def verify_bundle(bundle, receipt, destination):
    destination = Path(destination)
    safe_extract(bundle, destination)
    index = read(destination / 'RECEIPT_FILE_INDEX.json')
    require(canonical(index) == receipt['immutable_receipts']['index_sha256'], 'Native receipt index changed')
    actual = {str(p.relative_to(destination)) for p in destination.rglob('*') if p.is_file()}
    require(actual == set(index) | {'RECEIPT_FILE_INDEX.json'}, 'Receipt bundle has missing or extra members')
    for relative, info in index.items():
        path = destination / relative
        require(sha(path) == info['sha256'] and path.stat().st_size == info['bytes'],
                'An immutable native receipt changed in transit')
    integration_path = destination / 'integration.json'
    require(sha(integration_path) == receipt['integration_sha256'], 'Source selection bytes changed')
    integration = read(integration_path)
    require(integration.get('kind') == native.FULL_KIND, 'A shot selection cannot become a full film')
    original_root = destination / 'original_source_copies'
    # These original source copies are inert verifier inputs, never imports.
    for group in integration['source_groups']:
        for role, relative in group['source_files'].items():
            candidate = Path(relative)
            require(not candidate.is_absolute() and '..' not in candidate.parts
                    and candidate.parts[:3] == ('car_references', 'qa', 'actor_review_sources'),
                    'Original source-copy path leaves the inert QA directory')
            source = destination / group['id'] / ('source_' + role + candidate.suffix)
            target = original_root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                require(sha(target) == sha(source), 'Original producer source copies conflict')
            else:
                shutil.copy2(source, target)
    groups = native.validate_manifest(integration, original_root)
    provenance = destination / 'NATIVE1080_FRAME_PROVENANCE.json'
    frames = read(provenance)
    require(sha(provenance) == receipt['frame_manifest_sha256']
            and canonical(frames) == receipt['native_frame_set_sha256']
            and [f.get('frame') for f in frames] == list(range(623)), 'Native623frame provenance changed')
    selected = {r['frame']: r for r in integration['frame_sources']}
    producers = review.unique(receipt['original_producer_sources'], 'source_group', 'original producer proofs')
    require(set(producers) == set(groups), 'Original producer proof set changed')
    jobs = {}
    for job in receipt['original_jobs']:
        key = (job['source_group'], job['job_id'])
        require(key not in jobs, 'Duplicate original job proof')
        jobs[key] = job
    require(set(jobs) == {(r['source_group'], r['job_id']) for r in integration['frame_sources']},
            'Original job proof set changed')
    checked = []
    for name, group in groups.items():
        plan_path = destination / name / 'car_render_plan.json'
        plan, activation, _ = review.verify_original_plan(
            plan_path, group, original_root, profile=native.PROFILE, allowed_stages=('final',))
        producer = producers[name]
        require(producer['git_sha'] == plan['git_sha'] and producer['plan_id'] == plan['plan_id']
                and producer['stage'] == 'final'
                and producer['source_catalog_sha256'] == canonical(plan['source_hashes'])
                and producer['original_activation'] == activation,
                'Original producer proof differs from its own immutable plan')
        for key, proof in jobs.items():
            if key[0] != name:
                continue
            directory = destination / name / key[1]
            require(set(proof['files']) == set(review.RECEIPTS)
                    and all(sha(directory / p) == value for p, value in proof['files'].items()),
                    'Original native job files changed since GitHub pixel verification')
            records = review.unique(read(directory / 'frame_records.json'), 'frame_zero_based', 'native frame records')
            summaries = review.unique(read(directory / 'job_receipt.json')['frames'], 'frame_zero_based', 'native frame summaries')
            chosen = [f for f in group['selected_frames'] if selected[f]['job_id'] == key[1]]
            require(proof['selected_frames'] == chosen, 'Original native job selection changed')
            for frame in chosen:
                record, summary, row = records[frame], summaries[frame], frames[frame]
                mapping = selected[frame]
                require(row['source_group'] == name and row['job_id'] == key[1]
                        and row['git_sha'] == plan['git_sha'] and row['plan_id'] == plan['plan_id']
                        and row['native_record_sha256'] == canonical(record)
                        and row['summary_sha256'] == canonical(summary)
                        and all(record[k] == summary[k] == row[k] == value for k, value in native.PROFILE.items())
                        and record['fps'] == summary['fps'] == row['fps'] == 24
                        and all(record[k] == summary[k] == row[k] == mapping[k] for k in ('file', 'sha256', 'bytes')),
                        'Original native frame/summary/provenance binding changed')
                verify_assembly_frame_actor(summary, activation, frame)
                verify_assembly_frame_actor(record['builder_metadata'], activation, frame)
                checked.append(frame)
    require(sorted(checked) == list(range(623)), 'Native chain does not cover exactly623frames')
    return {'native_frames': 623, 'source_groups': len(groups), 'native_jobs': len(jobs),
            'native_frame_set_sha256': receipt['native_frame_set_sha256'],
            'verification_scope': 'IMMUTABLE_RECORD_CHAIN_AND_PRIOR_GITHUB_PIXEL_VERIFICATION',
            'native_pngs_rechecked_locally': False}


def finish(video, receipt_path, bundle, source, output):
    require(os.environ.get('GITHUB_ACTIONS') != 'true', 'Private audio must remain in the authorized local workspace')
    video, receipt_path, bundle, source, output = map(Path, (video, receipt_path, bundle, source, output))
    require(not output.exists() and output.resolve() not in
            {p.resolve() for p in (video, receipt_path, bundle, source)}, 'Output must be a new file separate from all inputs')
    receipt = read(receipt_path)
    validate_intermediate(receipt)
    require(sha(video) == receipt['video_sha256'] == receipt['video']['sha256']
            and sha(bundle) == receipt['immutable_receipts']['sha256']
            and sha(source) == native.REFERENCE, 'Native video, proof bundle or authorized source changed')
    require(sha(native.__file__) == receipt['assembler_sha256']
            and sha(review.__file__) == receipt['shared_actor_verifier_sha256']
            and sha(strict.__file__) == receipt['strict_media_verifier_sha256'],
            'Use the frozen verifiers recorded by the original native1080 assembly')
    metadata = native.verify_timeline(video, list(range(623)))
    require(strict.audio_stream(metadata) is None, 'Expected the unchanged silent native intermediate')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='car-native1080-private-finish-') as temporary:
        temporary = Path(temporary)
        chain = verify_bundle(bundle, receipt, temporary / 'proofs')
        source_metadata = strict.probe(source)
        require(strict.audio_stream(source_metadata) is not None, 'Authorized original audio is missing')
        target = temporary / 'with_original_audio.mp4'
        strict.mux_original_audio(video, source, target)
        finished = native.verify_timeline(target, list(range(623)))
        audio = strict.verify_audio_copy(source, target, source_metadata, finished)
        before, after = video_packet_hash(video), video_packet_hash(target)
        require(before == after, 'Audio mux changed the native encoded video packets')
        shutil.copy2(target, output)
    result = {'schema': 'CAR_V01_NATIVE1080_PRIVATE_AUDIO_FINISH_V1',
              'status': 'TECHNICAL_PASS_NATIVE1080_AND_ORIGINAL_AUDIO_FULL_QA_PENDING',
              'intermediate_receipt_sha256': sha(receipt_path), 'immutable_receipts_bundle_sha256': sha(bundle),
              'native_source_chain': chain, 'video': strict.output_summary(output, finished), 'audio': audio,
              'video_packet_sha256_before_after': after, 'video_reencoding_performed': False,
              'private_source_uploaded': False, 'visual_pass': False, 'motion_pass': False,
              'perceptual_audio_qa': 'NOT_PERFORMED', 'full_video_qa_rounds': 0, 'final_video_pass': False,
              'completed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    output.with_suffix('.receipt.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('video', 'receipt', 'bundle', 'source', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    result = finish(args.video, args.receipt, args.bundle, args.source, args.output)
    print(json.dumps({'status': result['status'], 'video': result['video'],
                      'private_source_uploaded': False, 'final_video_pass': False}))


if __name__ == '__main__':
    main()
