"""Finish short native-rate diagnostics from verified GitHub-rendered PNGs.

No Blender process or reference picture is opened. The production compositor,
title, caption specification and global-flash filter are reused at the original
frame indices. Clips are silent diagnostic excerpts, never a final video.
"""
import argparse
import copy
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'shared'))
sys.path.insert(0, str(ROOT / 'shared/tools'))
sys.path.insert(0, str(ROOT / 'infra'))
from finish_video import title_overlay, write_ass
from post_effects import CandidateEffects, flash_filters, sha256, ActorProtectedRadial
from reuse_policy import freeze_approvals, validate_prior_plan, classify_receipt


class ImpactOnly:
    """Call the production impact method without requiring unrelated plates."""
    def __init__(self, size, spec):
        self.size = size
        self.spec = spec
        self.impact_cache = None
        self.used_frames = []
        self.plate_receipt = {}
        radial=spec.get('s09_background_radial',{})
        self.radial=ActorProtectedRadial(size,radial) if radial.get('enabled') else None
        if self.radial:self.plate_receipt['s09_background_radial']=self.radial.receipt

    def process(self, picture, frame):
        if self.radial is not None and self.radial.applies(frame):
            picture=self.radial.process(picture,frame)
            self.used_frames.append(frame)
        if 589 <= frame <= 597:
            picture = CandidateEffects._impact(self, picture, frame)
            self.used_frames.append(frame)
        return picture


def checked_path(folder, entry):
    path = (folder / entry['path']).resolve()
    path.relative_to(folder.resolve())
    if path.stat().st_size != entry['bytes'] or sha256(path) != entry['sha256']:
        raise ValueError('Receipt file identity mismatch: ' + str(path))
    return path


def validated_reuse(plan, roots):
    """Use the production proof policy; retain historical source identities."""
    approvals = freeze_approvals(plan['request'], plan['source_hashes'],
                                plan['variant_source_ids'], root=ROOT,
                                dependency_hashes=plan.get('variant_dependency_hashes'))
    if approvals != plan.get('approved_reuse', []):
        raise ValueError('Current proof files/request differ from the immutable approved plan')
    prior_plans = {}
    for root in roots:
        for path in Path(root).resolve().rglob('render_plan.json'):
            prior = json.loads(path.read_text())
            key = str(prior.get('run_id'))
            identity = sha256(path)
            if key in prior_plans and prior_plans[key][1] != identity:
                raise ValueError('Ambiguous immutable prior plan for run ' + key)
            prior_plans[key] = (prior, identity)
    reports = []
    for approval in approvals:
        key = str(approval['prior_run_id'])
        if key not in prior_plans:
            raise ValueError('Missing actual prior plan for approved reuse run ' + key)
        prior, identity = prior_plans[key]
        if approval['proof'].get('prior_plan_sha256') != identity:
            raise ValueError('Prior plan bytes differ from the reviewed dependency proof')
        reports.append(validate_prior_plan(approval, prior, plan))
    return approvals, reports


def collect(roots, plan):
    approvals, reuse_reports = validated_reuse(plan, roots)
    source_id = plan['variant_source_ids']['V2']
    frames, auxiliary, origins = {}, {}, []
    audit = {'target_source_id': source_id, 'validated_reuse': reuse_reports,
             'skipped_mismatched_artifacts': [], 'excluded_unapproved_frames': [],
             'excluded_unapproved_auxiliary': []}
    for root in roots:
        for verification in sorted(Path(root).resolve().rglob('DOWNLOAD_VERIFICATION.json')):
            verified = json.loads(verification.read_text())
            if verified.get('zip_crc_verified') is not True:
                raise ValueError('Artifact archive was not independently verified')
            paths = list(verification.parent.rglob('receipt.json'))
            if len(paths) != 1:
                raise ValueError('Ambiguous render receipt: ' + str(verification.parent))
            receipt = json.loads(paths[0].read_text())
            policy = classify_receipt(receipt, 'V2', plan, approvals)
            if policy is None:
                audit['skipped_mismatched_artifacts'].append(verified['artifact_name'])
                continue
            if (receipt['source_id'] != verified['source_id'] or receipt['variant'] != 'V2'
                    or str(receipt['run_id']) != str(verified['run_id'])
                    or receipt['git_sha'] != verified['commit']
                    or receipt['status'] != 'TECHNICAL_PASS_VISUAL_NOT_REVIEWED'
                    or [receipt['width'], receipt['height'], receipt['fps'], receipt['samples']] != [1080, 1920, 24, 32]):
                raise ValueError('Artifact receipt does not match verified native source')
            folder = paths[0].parent
            proof_hash = (policy['approval']['dependency_proof_sha256']
                          if policy['approval'] else None)
            for entry in receipt['frames']:
                frame = entry['frame']
                if frame not in policy['allowed_frames']:
                    audit['excluded_unapproved_frames'].append(
                        {'run_id': receipt['run_id'], 'frame': frame})
                    continue
                if frame in frames:
                    old = frames[frame]
                    if old['reuse_mode'] == 'EXACT_SOURCE' and policy['mode'] != 'EXACT_SOURCE':
                        continue
                    if old['reuse_mode'] == policy['mode'] and old['sha256'] != entry['sha256']:
                        raise ValueError(f'Conflicting accepted frame bytes: {frame}')
                frames[frame] = {**entry, 'path': folder / entry['path'], 'folder': folder,
                                 'run_id': receipt['run_id'], 'commit': receipt['git_sha'],
                                 'job_id': receipt['id'], 'source_id': receipt['source_id'],
                                 'reuse_mode': policy['mode'], 'dependency_proof_sha256': proof_hash}
            for entry in receipt.get('auxiliary_files', []):
                if not policy['allow_auxiliary']:
                    audit['excluded_unapproved_auxiliary'].append(
                        {'run_id': receipt['run_id'], 'path': entry['path']})
                    continue
                if entry['path'] in auxiliary and auxiliary[entry['path']]['sha256'] != entry['sha256']:
                    raise ValueError('Conflicting accepted auxiliary bytes: ' + entry['path'])
                auxiliary[entry['path']] = {**entry, 'folder': folder,
                                          'run_id': receipt['run_id'], 'commit': receipt['git_sha'],
                                          'source_id': receipt['source_id'], 'reuse_mode': policy['mode'],
                                          'dependency_proof_sha256': proof_hash}
            origins.append({'artifact_id': verified['artifact_id'],
                            'archive_sha256': verified['archive_sha256'],
                            'run_id': receipt['run_id'], 'commit': receipt['git_sha'],
                            'job_id': receipt['id'], 'source_id': receipt['source_id'],
                            'reuse_mode': policy['mode'], 'dependency_proof_sha256': proof_hash})
    return frames, auxiliary, origins, audit


def make_processor(first, last, auxiliary, spec):
    if first <= 161 and last >= 141:
        names = ([f'hero_plates/frame_{f:04d}.png' for f in range(141, 162)]
                 + ['park_plate_0155.png']
                 + [f'warehouse_plates/frame_{f:04d}.png' for f in range(155, 162)])
        missing = sorted(set(names) - auxiliary.keys())
        if missing:
            raise ValueError('Missing verified native auxiliary images: ' + ', '.join(missing))
        paths = {name: checked_path(auxiliary[name]['folder'], auxiliary[name]) for name in names}
        processor = CandidateEffects(1080, 1920, spec,
                                     hero_plates=paths[names[0]].parent,
                                     park_plate=paths['park_plate_0155.png'],
                                     warehouse_plates=paths['warehouse_plates/frame_0155.png'].parent)
        return processor
    return ImpactOnly((1080, 1920), spec)


def filter_path(path):
    # Paths are passed to subprocess as separate argv values, then quoted for
    # FFmpeg's filter grammar. No shell is involved.
    return str(path).replace('\\', '\\\\').replace(':', '\\:').replace("'", "\\'")


def encode_clip(first, last, frames, auxiliary, origins, plan, plan_path, output_dir, collection_audit=None):
    wanted = list(range(first, last + 1))
    missing = sorted(set(wanted) - frames.keys())
    if missing:
        raise ValueError('Missing approved actual consecutive frames: ' + ', '.join(map(str, missing)))
    spec_path = ROOT / 'shared/reference_effects.json'
    spec = json.loads(spec_path.read_text())
    processor = make_processor(first, last, auxiliary, spec)
    # Production needs the true outgoing endpoint when an excerpt begins after154.
    if first > 154 and first <= 161:
        if 154 not in frames:
            raise ValueError('Actual F154 endpoint is required for a partial dissolve excerpt')
        item = frames[154]
        path = checked_path(item['folder'], {**item, 'path': item['path'].name})
        with Image.open(path) as picture:
            processor.outgoing = picture.convert('RGB')
    stem = f'V2_F{first:04d}_F{last:04d}_FINISHED_DIAGNOSTIC'
    output = output_dir / (stem + '.mp4')
    work = output_dir / (stem + '_evidence')
    work.mkdir(parents=True, exist_ok=True)
    title, captions = work / 'title.png', work / 'captions.ass'
    title_overlay(title, 1080, 1920)
    write_ass(captions, json.loads((ROOT / 'shared/reference_spec.json').read_text()))
    shifted = copy.deepcopy(spec)
    shifted['renovation_flash']['alpha'] = {
        str(int(frame) - first + 1): value
        for frame, value in spec['renovation_flash']['alpha'].items()
        if first <= int(frame) <= last}
    filters = (f"[0:v][1:v]overlay=shortest=1,setpts=PTS+{first - 1}/(24*TB),"
               f"ass=filename='{filter_path(captions)}':fontsdir='{filter_path(ROOT / 'shared/fonts')}',"
               'setpts=PTS-STARTPTS')
    flash = flash_filters(shifted)
    if flash:
        filters += ',' + flash
    filters += '[picture]'
    command = ['ffmpeg', '-v', 'warning', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
               '-s', '1080x1920', '-r', '24', '-i', 'pipe:0',
               '-loop', '1', '-framerate', '24', '-i', str(title),
               '-filter_complex', filters, '-map', '[picture]', '-an',
               '-c:v', 'libx264', '-preset', 'medium', '-threads', '4', '-crf', '16',
               '-pix_fmt', 'yuv420p', '-r', '24', '-frames:v', str(len(wanted)),
               '-movflags', '+faststart', '-y', str(output)]
    inputs = []
    with (work / 'encode.log').open('w') as log:
        encoder = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=log)
        try:
            for frame in wanted:
                item = frames[frame]
                path = checked_path(item['folder'], {**item, 'path': item['path'].name})
                with Image.open(path) as source:
                    source.load()
                    if source.size != (1080, 1920):
                        raise ValueError('Native image dimensions changed')
                    picture = processor.process(source.convert('RGB'), frame)
                encoder.stdin.write(picture.tobytes())
                inputs.append({'frame': frame, 'png_sha256': item['sha256'],
                               'scene_after_effects_rgb_sha256': hashlib.sha256(picture.tobytes()).hexdigest(),
                               'run_id': item['run_id'], 'commit': item['commit'], 'job_id': item['job_id'],
                               'source_id': item['source_id'], 'reuse_mode': item['reuse_mode'],
                               'dependency_proof_sha256': item['dependency_proof_sha256']})
            encoder.stdin.close()
            if encoder.wait() != 0:
                raise RuntimeError('Diagnostic encoder failed; inspect ' + str(work / 'encode.log'))
        finally:
            if encoder.poll() is None:
                encoder.terminate()
                encoder.wait()
    info = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', str(output)]))
    video = next(s for s in info['streams'] if s['codec_type'] == 'video')
    if (int(video['nb_read_frames']) != len(wanted)
            or [video['width'], video['height']] != [1080, 1920]
            or video['avg_frame_rate'] != '24/1'
            or any(s['codec_type'] == 'audio' for s in info['streams'])):
        raise ValueError('Diagnostic clip is not the exact silent native-rate excerpt')
    subprocess.run(['ffmpeg', '-v', 'error', '-i', str(output), '-f', 'null', '-'], check=True)
    source_files = ['shared/tools/post_effects.py', 'shared/finish_video.py',
                    'shared/reference_effects.json', 'shared/reference_spec.json',
                    'shared/fonts/LuckiestGuy-Regular.ttf', 'shared/fonts/Montserrat_700Bold.ttf',
                    'qa/r03/finish_diagnostic_clips.py']
    if processor.radial:
        source_files += ['shared/tools/actor_protected_radial.py', 'shared/finishing/s09_native_actor_masks.json']
    receipt = {'status': 'TECHNICAL_PASS_REQUIRES_DIRECT_MOTION_EFFECT_REVIEW',
               'deliverable_type': 'SILENT_FINISHED_DIAGNOSTIC_EXCERPT_NOT_FINAL',
               'source_id': plan['variant_source_ids']['V2'],
               'plan_sha256': sha256(plan_path), 'source_frame_range': [first, last],
               'source_time_seconds': [(first - 1) / 24, last / 24],
               'frame_count': len(wanted), 'fps': 24, 'dimensions': [1080, 1920],
               'output': output.name, 'sha256': sha256(output), 'bytes': output.stat().st_size,
               'input_frames': inputs, 'artifact_origins': origins,
               'collection_audit': collection_audit,
               'auxiliary_source_records': [
                   {k: item[k] for k in ['path', 'sha256', 'run_id', 'commit', 'source_id',
                                         'reuse_mode', 'dependency_proof_sha256']}
                   for item in auxiliary.values()] if first <= 161 and last >= 141 else [],
               'effect_plate_provenance': processor.plate_receipt,
               'post_modified_scene_frames': processor.used_frames,
               'global_flash_frames': [int(f) for f in spec['renovation_flash']['alpha'] if first <= int(f) <= last],
               'finishing_source_hashes': {p: sha256(ROOT / p) for p in source_files},
               'method': 'Original frame indices; production effects, title, ASS captions, then global flash; no reference picture pixels.',
               'audio': 'Absent in this diagnostic. Full-final AAC identity is verified separately.',
               'visual_approval': 'NONE'}
    output.with_suffix('.receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({'output': str(output), 'frames': len(wanted), 'source_frame_range': [first, last],
                      'sha256': receipt['sha256'], 'status': receipt['status']}), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plan', required=True)
    parser.add_argument('--artifact-root', action='append', required=True)
    parser.add_argument('--ranges', required=True, help='Consecutive source ranges, e.g.141-161,299-310,335-345,582-599')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    plan_path = Path(args.plan).resolve()
    plan = json.loads(plan_path.read_text())
    if plan['request']['variants'] != ['V2']:
        raise ValueError('Only the active V2 source is accepted')
    frames, auxiliary, origins, collection_audit = collect(args.artifact_root, plan)
    ranges = []
    for token in args.ranges.split(','):
        if not re.fullmatch(r'\d+-\d+', token):
            raise ValueError('Use inclusive first-last ranges')
        first, last = map(int, token.split('-'))
        if not 1 <= first <= last <= 599:
            raise ValueError('Excerpt outside the original599-frame timeline')
        ranges.append((first, last))
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    for first, last in ranges:
        encode_clip(first, last, frames, auxiliary, origins, plan, plan_path, output, collection_audit)


if __name__ == '__main__':
    main()
