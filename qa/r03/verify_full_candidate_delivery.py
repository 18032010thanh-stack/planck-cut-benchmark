"""Independent read-only checks on downloaded full-candidate delivery bytes.

No render, effect generation, pixel replacement, source mutation, visual PASS or
audio-listening PASS is performed. Run once the GitHub delivery archive has
passed its API SHA256/size and ZIP checks.
"""
import argparse
import ast
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def local_file(root, relative, expected):
    path = (root / relative).resolve()
    path.relative_to(root.resolve())
    assert path.is_file() and sha(path) == expected, str(path)
    return path


def command_json(command):
    return json.loads(subprocess.check_output(command))


def finishing_paths(source):
    """Read the committed finisher's declared closure without executing its code."""
    tree = ast.parse(source)
    matches = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        if any(isinstance(target, ast.Subscript)
               and isinstance(target.slice, ast.Constant)
               and target.slice.value == 'postproduction_source_hashes'
               for target in node.targets):
            matches.append(node.value)
    assert len(matches) == 1 and isinstance(matches[0], ast.DictComp), 'Unrecognized committed postproduction closure'
    assert len(matches[0].generators) == 1
    expression = matches[0].generators[0].iter
    if isinstance(expression, ast.Name):
        literals = [node.value for node in tree.body if isinstance(node, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == expression.id for t in node.targets)]
        assert len(literals) == 1, 'Postproduction path constant must be an explicit top-level literal'
        expression = literals[0]
    paths = ast.literal_eval(expression)
    assert isinstance(paths, (tuple, list)) and paths
    assert all(isinstance(p, str) and not Path(p).is_absolute() and '..' not in Path(p).parts for p in paths)
    assert len(set(paths)) == len(paths) and 'infra/finish_delivery.py' in paths
    return set(paths)


def validate_finishing_paths(source, receipt_hashes):
    expected = finishing_paths(source)
    assert set(receipt_hashes) == expected, 'Finishing receipt omits or adds a committed dependency'
    return expected


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plan', required=True)
    parser.add_argument('--delivery', required=True)
    parser.add_argument('--repo', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    repo, delivery = Path(args.repo).resolve(), Path(args.delivery).resolve()
    plan_path = Path(args.plan).resolve()
    plan = json.loads(plan_path.read_text())
    request = plan['request']
    assert request['variants'] == ['V2'] and not request.get('production_partition')
    assert (request['total_frames'], request['fps'], request['width'], request['height'], request['samples']) == (599, 24, 1080, 1920, 32)
    assert plan['active_scope_decision']['mode'] == 'V2_FULL_CANDIDATE_PRODUCTION'
    dependencies = plan['variant_dependency_hashes']['V2']
    quality = {key: request[key] for key in ('fps', 'width', 'height', 'samples')}
    quality['variant_config'] = request['variant_config']['V2']
    source_id = hashlib.sha256(json.dumps({'files': dependencies, 'quality': quality}, sort_keys=True).encode()).hexdigest()
    assert source_id == plan['variant_source_ids']['V2']
    for path, expected in dependencies.items():
        blob = subprocess.check_output(['git', '-C', str(repo), 'show', plan['git_sha'] + ':' + path])
        assert hashlib.sha256(blob).hexdigest() == expected, path

    report = json.loads((delivery / 'delivery_receipt.json').read_text())
    assert report['source_id'] == plan['source_id']
    assert report['deliverable_type'] == 'FINISHED_VIDEO_CANDIDATE_REQUIRES_DIRECT_QA'
    variant = report['variants']['V2']
    assert variant['complete'] is True and variant['frame_count'] == 599
    assert variant['missing_frames'] == [] and variant['missing_auxiliary_files'] == []
    master = local_file(delivery, variant['picture_master']['name'], variant['picture_master']['sha256'])
    assert variant['picture_master']['rgb_lossless_verified_frames'] == 599
    ledger_path = local_file(delivery, variant['frame_manifest']['path'], variant['frame_manifest']['sha256'])
    ledger = json.loads(ledger_path.read_text())
    assert [row['frame'] for row in ledger] == list(range(1, 600))
    approvals = {str(a['prior_run_id']): a for a in plan['approved_reuse']}
    counts = Counter()
    rendered = {frame for job in plan['jobs'] for frame in job['frames']}
    for row in ledger:
        origin = str(row['run_id'])
        counts[origin] += 1
        if row['reuse_mode'] == 'EXACT_SOURCE':
            assert origin == str(plan['run_id'])
            assert row['source_id'] == source_id and row['git_sha'] == plan['git_sha']
            assert row['frame'] in rendered and row['dependency_proof_sha256'] is None
        else:
            assert row['reuse_mode'] == 'APPROVED_RANGE_REUSE'
            approval = approvals[origin]
            assert row['source_id'] == approval['prior_source_id']
            assert row['frame'] in approval['frames']
            assert row['dependency_proof_sha256'] == approval['dependency_proof_sha256']
    assert counts[str(plan['run_id'])] == len(rendered)
    for origin, approval in approvals.items():
        assert counts[origin] == len(approval['frames'])
    expected_aux = ({f'hero_plates/frame_{f:04d}.png' for f in range(141, 162)}
                    | {f'warehouse_plates/frame_{f:04d}.png' for f in range(155, 162)}
                    | {'park_plate_0155.png'})
    assert {str(Path(row['path']).relative_to('V2')) for row in variant['auxiliary_files']} == expected_aux
    for row in variant['auxiliary_files']:
        local_file(delivery, row['path'], row['sha256'])
        approval = approvals[str(row['run_id'])]
        assert approval['include_auxiliary'] is True
        assert row['source_id'] == approval['prior_source_id']
        assert row['dependency_proof_sha256'] == approval['dependency_proof_sha256']
    scene = variant['scene']
    local_file(delivery, scene['path'], scene['sha256'])
    assert scene['source_id'] == source_id and str(scene['run_id']) == str(plan['run_id'])

    video = local_file(delivery, report['finished_video']['path'], report['finished_video']['sha256'])
    finish = json.loads((delivery / report['finished_video']['receipt']).read_text())
    assert finish['sha256'] == sha(video) and finish['picture_master_sha256'] == sha(master)
    assert finish['source_commit'] == plan['git_sha'] and finish['source_id'] == source_id
    assert str(finish['run_id']) == str(plan['run_id'])
    assert finish['visual_review'] == 'PENDING_DIRECT_THREE_ROUND_QA'
    committed_finisher = subprocess.check_output(['git', '-C', str(repo), 'show', plan['git_sha'] + ':infra/finish_delivery.py'])
    expected_post_paths = validate_finishing_paths(committed_finisher, finish['postproduction_source_hashes'])
    for path, expected in finish['postproduction_source_hashes'].items():
        blob = subprocess.check_output(['git', '-C', str(repo), 'show', plan['git_sha'] + ':' + path])
        assert hashlib.sha256(blob).hexdigest() == expected, path
    info = command_json(['ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', str(video)])
    videos = [s for s in info['streams'] if s['codec_type'] == 'video']
    audios = [s for s in info['streams'] if s['codec_type'] == 'audio']
    assert len(videos) == len(audios) == 1
    v, audio = videos[0], audios[0]
    assert (v['width'], v['height'], int(v['nb_read_frames']), v['avg_frame_rate']) == (1080, 1920, 599, '24/1')
    assert abs(float(v['duration']) - 599 / 24) < 1e-5
    assert (audio['codec_name'], audio['sample_rate'], audio['channels']) == ('aac', '44100', 2)
    subprocess.run(['ffmpeg', '-v', 'error', '-i', str(video), '-f', 'null', '-'], check=True)
    audio_manifest = json.loads((repo / 'shared/audio/SOURCE_AUDIO.json').read_text())
    reference_audio = local_file(repo, audio_manifest['audio_path'], audio_manifest['audio_sha256'])
    packet_hash = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(video), '-map', '0:a:0', '-c:a', 'copy', '-f', 'hash', '-hash', 'sha256', '-'], text=True).strip()
    assert packet_hash == audio_manifest['packet_payload_hash'] == finish['audio_packet_hash']
    sys.path.insert(0, str(repo / 'shared'))
    from finish_video import verify_audio_timing
    timing = verify_audio_timing(reference_audio, video)
    assert timing == audio_manifest['timing_verification'] == finish['audio_timing_verification']
    result = {
        'schema': 1, 'status': 'TECHNICAL_DELIVERY_PASS_VISUAL_AND_LISTENING_QA_SEPARATE',
        'run_id': plan['run_id'], 'commit': plan['git_sha'], 'source_id': source_id,
        'plan_sha256': sha(plan_path), 'native_dependency_count': len(dependencies),
        'video': str(video), 'video_sha256': sha(video), 'bytes': video.stat().st_size,
        'frames': 599, 'fps': 24, 'resolution': [1080, 1920],
        'video_duration': float(v['duration']), 'audio_duration': float(audio['duration']),
        'full_decode_success': True, 'frame_origin_counts': dict(counts),
        'exact_leaf_provenance_verified': True, 'auxiliary_count': 29,
        'postproduction_committed_bytes_verified': finish['postproduction_source_hashes'],
        'postproduction_declared_closure_verified': sorted(expected_post_paths),
        'audio_packet_payload_hash': packet_hash, 'audio_timing': timing,
        'visual_qa': 'NOT_ASSIGNED_BY_THIS_SCRIPT', 'audio_listening_qa': 'NOT_ASSIGNED_BY_THIS_SCRIPT',
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
