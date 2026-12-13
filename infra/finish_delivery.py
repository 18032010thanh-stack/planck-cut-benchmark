"""Finish a verified full GitHub picture master without claiming visual PASS.

The supplied reference contributes only its losslessly retained AAC soundtrack.
All scene pixels, transition plates, title and captions come from this project.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    plan = json.loads(Path('render_plan.json').read_text())
    request = plan['request']
    if request['stage'] == 'probe':
        raise ValueError('Sparse probes are not a full video and cannot be finished')
    if request['variants'] != ['V2']:
        raise ValueError('Only the active V2 is authorized for finishing')
    if request.get('auxiliary_render') is not True:
        raise ValueError('Full finishing requires current-source native transition plates')
    if (request['total_frames'], request['fps']) != (599, 24):
        raise ValueError('The reviewed reference timeline is exactly 599 frames at 24 FPS')
    delivery = Path('delivery')
    report = json.loads((delivery / 'delivery_receipt.json').read_text())
    variant = report['variants']['V2']
    if not variant.get('complete') or variant.get('frame_count') != 599:
        raise ValueError('Assembly has not verified all 599 picture frames and auxiliary passes')
    master = delivery / variant['picture_master']['name']
    if sha(master) != variant['picture_master']['sha256']:
        raise ValueError('Picture master changed after verified assembly')
    radial=json.loads(Path('shared/reference_effects.json').read_text()).get('s09_background_radial',{})
    if radial.get('enabled') and radial['native_source_id']!=plan['variant_source_ids']['V2']:
        raise ValueError('Native actor coverage does not belong to this final source')
    audio_manifest_path = Path('shared/audio/SOURCE_AUDIO.json')
    audio_manifest = json.loads(audio_manifest_path.read_text())
    source_identity = json.loads(Path('shared/source_identity.json').read_text())
    if audio_manifest['source_sha256'] != source_identity['source_sha256']:
        raise ValueError('The supplied soundtrack belongs to a different reference')
    audio = Path(audio_manifest['audio_path'])
    if sha(audio) != audio_manifest['audio_sha256'] or audio.stat().st_size != audio_manifest['bytes']:
        raise ValueError('The lossless supplied soundtrack is missing or changed')
    preview = request['stage'] == 'preview'
    output = delivery / ('DREAM_HOUSE_V2_PREVIEW.mp4' if preview else 'DREAM_HOUSE_V2_FINAL_CANDIDATE.mp4')
    plates = delivery / 'V2'
    command = [sys.executable, 'shared/finish_video.py', '--picture-master', str(master),
               '--reference-audio', str(audio), '--output', str(output), '--variant', 'V2',
               '--hero-plates', str(plates / 'hero_plates'),
               '--park-plate', str(plates / 'park_plate_0155.png'),
               '--warehouse-plates', str(plates / 'warehouse_plates'),
               '--crf', '16']
    if preview:
        command.append('--preview')
    subprocess.run(command, check=True)
    finish = json.loads(output.with_suffix('.receipt.json').read_text())
    if finish['audio_packet_hash'] != audio_manifest['packet_payload_hash']:
        raise ValueError('Finished soundtrack differs from the original supplied AAC payload')
    finish['source_commit'] = plan.get('git_sha')
    finish['source_id'] = plan['variant_source_ids']['V2']
    finish['run_id'] = plan.get('run_id')
    finish['original_reference_sha256'] = audio_manifest['source_sha256']
    finish['source_audio_manifest_sha256'] = sha(audio_manifest_path)
    finish['postproduction_source_hashes'] = {
        path: sha(path) for path in (
            'infra/finish_delivery.py',
            'shared/finish_video.py',
            'shared/tools/post_effects.py',
            'shared/tools/actor_protected_radial.py',
            'shared/finishing/s09_native_actor_masks.json',
            'shared/reference_effects.json',
            'shared/reference_spec.json',
            'shared/fonts/LuckiestGuy-Regular.ttf',
            'shared/fonts/Montserrat_700Bold.ttf',
        )
    }
    finish['visual_review'] = 'PENDING_DIRECT_THREE_ROUND_QA'
    output.with_suffix('.receipt.json').write_text(json.dumps(finish, indent=2) + '\n')
    report['finished_video'] = {'path': output.name, 'sha256': sha(output),
                                'receipt': output.with_suffix('.receipt.json').name,
                                'status': 'TECHNICAL_PASS_REQUIRES_VISUAL_AND_AUDIO_QA'}
    report['deliverable_type'] = 'FINISHED_VIDEO_CANDIDATE_REQUIRES_DIRECT_QA'
    (delivery / 'delivery_receipt.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report['finished_video'], indent=2))


if __name__ == '__main__':
    main()
