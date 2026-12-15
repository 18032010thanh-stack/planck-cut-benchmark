"""Copy private original V02 audio onto a verified complete native1080 film.

This verifies all1086 original frame/source chains and unchanged encoded video.
It preserves original audio packets and timing without truncating the audio tail.
The result still requires actual full-film visual, motion and listening review.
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

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'car_references/infra'))
from car_references.video02.qa import assemble_native1080 as native
from car_references.infra import assemble_video as media
from car_references.infra.finish_v01_private_audio import video_packet_hash

require, sha, read = native.require, native.sha, native.read


def validate_intermediate(receipt):
    require(receipt.get('schema') == native.ASSEMBLY_SCHEMA
            and receipt.get('status') == native.FULL_STATUS and receipt.get('kind') == native.FULL
            and receipt.get('source_sha256') == native.SOURCE and receipt.get('source_frame_count') == 1086
            and receipt.get('profile') == native.PROFILE and receipt.get('selected_frame_count') == 1086
            and receipt.get('original_frame_range') == [0, 1085]
            and receipt.get('complete1086_sequence') is True
            and receipt.get('actual_native_pngs_verified') is True
            and receipt.get('original_snapshots_verified') is True
            and receipt.get('source_specific_status_flags_retained') is True
            and receipt.get('constructed_roles_verified_not_visibility') is True
            and all(receipt.get(k) is False for k in ('decoded_preview_frames_used', 'upscale_performed',
                'interpolation_performed', 'private_reference_media_input', 'audio_present', 'final_video_pass'))
            and receipt.get('full_video_qa_rounds') == 0,
            'Private full-film audio requires an exact complete native1086 technical intermediate')


def finish(video, receipt_path, bundle, source, output):
    require(os.environ.get('GITHUB_ACTIONS') != 'true', 'Private source audio must remain in the authorized local workspace')
    video, receipt_path, bundle, source, output = map(Path, (video, receipt_path, bundle, source, output))
    require(not output.exists() and not output.with_suffix('.receipt.json').exists()
            and output.resolve() not in {p.resolve() for p in (video, receipt_path, bundle, source)},
            'Output and receipt must be new files separate from all inputs')
    receipt = read(receipt_path); validate_intermediate(receipt)
    require(sha(video) == receipt['video']['sha256'] and sha(bundle) == receipt['immutable_proofs']['sha256']
            and sha(source) == native.SOURCE, 'Native video, proof bundle or original private V02 source changed')
    verifiers = receipt['verifiers']
    require(sha(native.__file__) == verifiers['assembler_sha256']
            and sha(native.old.__file__) == verifiers['native_png_helper_sha256']
            and sha(media.__file__) == verifiers['strict_media_sha256']
            and sha(native.LEGACY) == verifiers['legacy_binding_sha256'],
            'Use the exact frozen verifiers from the actual native1080 assembly')
    frames = list(range(1086)); before_metadata = native.verify_timeline(video, frames)
    require(len(before_metadata['streams']) == 1 and media.audio_stream(before_metadata) is None,
            'Expected unchanged silent1086 native intermediate')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='car-v02-private-audio-') as directory:
        temporary = Path(directory)
        chain = native.verify_bundle(bundle, receipt, temporary / 'proofs')
        source_metadata = media.probe(source)
        require(media.audio_stream(source_metadata) is not None, 'Original V02 audio is absent')
        target = temporary / 'native1086_original_audio.mp4'
        media.mux_original_audio(video, source, target)
        after_metadata = native.verify_timeline(target, frames)
        audio = media.verify_audio_copy(source, target, source_metadata, after_metadata)
        before, after = video_packet_hash(video), video_packet_hash(target)
        require(before == after, 'Original-audio mux altered native encoded video packets')
        shutil.copy2(target, output)
    result = {'schema': 'CAR_V02_NATIVE1080_PRIVATE_AUDIO_FINISH_R01',
              'status': 'TECHNICAL_PASS_NATIVE1086_ORIGINAL_AUDIO_FULL_QA_PENDING',
              'intermediate_receipt_sha256': sha(receipt_path),
              'immutable_proofs_sha256': sha(bundle), 'finisher_sha256': sha(__file__),
              'native_source_chain': chain, 'video': media.output_summary(output, after_metadata),
              'audio': audio, 'video_packet_sha256_before_after': after,
              'video_reencoding_performed': False, 'private_source_uploaded': False,
              'perceptual_audio_qa': 'NOT_PERFORMED', 'visual_pass': False, 'motion_pass': False,
              'full_video_qa_rounds': 0, 'final_video_pass': False,
              'completed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    native.dump(output.with_suffix('.receipt.json'), result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('video', 'receipt', 'bundle', 'source', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    result = finish(args.video, args.receipt, args.bundle, args.source, args.output)
    print(json.dumps({'status': result['status'], 'video': result['video'], 'final_video_pass': False}))


if __name__ == '__main__':
    main()
