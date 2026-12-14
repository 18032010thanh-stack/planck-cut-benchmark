#!/usr/bin/env python3
"""One GitHub-only F147 postprocess job. Never invokes Blender.

Input is an explicit immutable native receipt artifact. Source reference media
are neither accepted nor read. Legacy R12S and later Noble producers retain
their own identities; the legacy allowance is pinned to one reviewed archive.
"""
from __future__ import annotations

import argparse
import base64
import datetime
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from car_references.infra.native_morph_dependency import (
    CONTAINER, prepare_runtime, require, runtime_contract, safe_zip_entries, sha)

REPOSITORY = '18032010thanh-stack/planck-cut-benchmark'
WEIGHTS = {'144': .10, '145': .24, '146': .43, '147': .64,
           '148': .80, '149': .90, '150': .96, '151': .99}
LEGACY = ('49186658948', '3b80dc760484dd9f44ae23bbf8b2c34fb05eabcf',
          '7c02a8be0d5a2253c53a17d9ff19e406b98549a63431b4ae769d08e886dda45a')


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n')


def read_json(path):
    return json.loads(Path(path).read_text())


def command(argv, *, timeout=60):
    result = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    require(result.returncode == 0, 'Command failed: ' + argv[0] + ': ' + result.stderr[-2000:])
    return result.stdout.strip()


def api(path, token):
    require(path.startswith('/repos/' + REPOSITORY + '/'), 'GitHub API repository scope changed')
    request = urllib.request.Request('https://api.github.com' + path, headers={
        'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'car-native-morph-audit'})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


def download_archive(producer, destination, token):
    artifact_id = producer['artifact']['id']
    prefix = '/repos/' + REPOSITORY + '/actions/'
    metadata = api(prefix + 'artifacts/' + str(artifact_id), token)
    expected = producer['artifact']
    require((metadata['id'], metadata['name'], metadata['size_in_bytes'], metadata['digest']) ==
            (artifact_id, expected['name'], expected['bytes'], 'sha256:' + expected['sha256']),
            'Native artifact metadata differs from the immutable manifest')
    require(not metadata['expired'] and metadata['workflow_run']['id'] == int(producer['run_id']) and
            metadata['workflow_run']['head_sha'] == producer['git_sha'], 'Artifact producer identity mismatch')
    run = api(prefix + 'runs/' + str(producer['run_id']) + '/attempts/' + str(producer['run_attempt']), token)
    require(run['id'] == int(producer['run_id']) and run['head_sha'] == producer['git_sha'] and
            run['run_attempt'] == int(producer['run_attempt']), 'Producer run/attempt mismatch')
    job = api(prefix + 'jobs/' + str(producer['job_id']), token)
    require(job['run_id'] == int(producer['run_id']) and job['name'] == producer['job_name'] and
            job['status'] == 'completed' and job['conclusion'] == 'success', 'Producer job did not finish successfully')
    if 'run_attempt' in job:
        require(job['run_attempt'] == int(producer['run_attempt']), 'Producer job attempt mismatch')
    url = 'https://api.github.com' + prefix + 'artifacts/' + str(artifact_id) + '/zip'
    request = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + token,
            'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28',
            'User-Agent': 'car-native-morph-audit'})
    # Never forward the API bearer token to the signed artifact host.
    opener = urllib.request.build_opener(NoRedirect)
    try:
        opener.open(request, timeout=60)
        raise RuntimeError('Expected GitHub artifact signed-download redirect')
    except urllib.error.HTTPError as error:
        require(error.code in (301, 302, 303, 307, 308), 'GitHub artifact download was not authorized')
        signed_url = error.headers.get('Location')
    parsed = urllib.parse.urlparse(signed_url or '')
    require(parsed.scheme == 'https' and parsed.hostname and not parsed.username and not parsed.password,
            'Artifact redirect must be an HTTPS URL without credentials')
    try:
        with urllib.request.urlopen(signed_url, timeout=60) as response, destination.open('xb') as stream:
            size = 0
            while block := response.read(1024*1024):
                size += len(block)
                require(size <= expected['bytes'], 'Artifact transfer exceeds its immutable size')
                stream.write(block)
    except (urllib.error.URLError, OSError) as error:
        raise RuntimeError('Signed artifact transfer failed; no URL or credential is logged') from None
    require(destination.stat().st_size == expected['bytes'] and sha(destination) == expected['sha256'],
            'Native artifact size/SHA256 verification failed')
    return {'artifact': metadata, 'job': {key: job[key] for key in
            ('id', 'run_id', 'name', 'status', 'conclusion', 'started_at', 'completed_at')},
            'run_id': run['id'], 'run_attempt': run['run_attempt'], 'head_sha': run['head_sha'],
            'archive_sha256': sha(destination), 'archive_bytes': destination.stat().st_size}


def native_member(name):
    path = PurePosixPath(name)
    require(not path.is_absolute() and '..' not in path.parts and '\\' not in name, 'Unsafe native receipt member')
    require(path.parts and path.parts[0] == 'receipts', 'Native input must belong to the receipt artifact')
    return str(PurePosixPath(*path.parts[1:]))


def checked_inputs(archive_path, producer, destination):
    destination.mkdir()
    required = {'frame_records.json', 'job_receipt.json', 'driver_config.json'}
    contract = producer['runtime_contract']
    if contract == 'NOBLE_BOUND_NATIVE':
        required |= {'noble_runtime.json', 'noble_runtime_binding.json'}
    else:
        require(contract == 'EXACT_REVIEWED_R12S_ARCHIVE' and
                (str(producer['run_id']), producer['git_sha'], producer['artifact']['sha256']) == LEGACY,
                'Legacy runtime exception is restricted to the reviewed immutable R12S147 archive')
    require(set(producer['receipt_file_sha256']) == required, 'Every selected native receipt must have a frozen hash')
    with zipfile.ZipFile(archive_path) as archive:
        safe_zip_entries(archive, maximum_bytes=128*1024*1024)
        for member in sorted(required):
            data = archive.read(member)
            require(hashlib.sha256(data).hexdigest() == producer['receipt_file_sha256'][member],
                    'Native metadata SHA mismatch: ' + member)
            (destination / member).write_bytes(data)
        job, records, config = (read_json(destination / name) for name in
                                 ('job_receipt.json', 'frame_records.json', 'driver_config.json'))
        require(job['status'] == 'TECHNICAL_PASS_VISUAL_AND_MOTION_NOT_REVIEWED' and
                job['expected_frames'] == [147] and job['missing_frames'] == [] and job['blender_exit_code'] == 0,
                'Native producer receipt did not pass the exact single frame')
        require(job['id'] == producer['matrix_job_id'], 'Native matrix job identity mismatch')
        for key in ('git_sha', 'run_id', 'run_attempt', 'plan_id'):
            require(str(job[key]) == str(producer[key]), 'Native producer mismatch: ' + key)
        require(config['git_sha'] == producer['git_sha'] and config['plan_id'] == producer['plan_id'] and
                config['frames'] == [147], 'Native driver config identity mismatch')
        require(len(records) == 1, 'Unexpected native frame record count')
        record = records[0]
        require(record['frame_zero_based'] == record['blender_frame'] == 147, 'Wrong native absolute frame')
        require(tuple(record[key] for key in ('width', 'height', 'samples', 'fps', 'engine', 'device')) ==
                (720, 1280, 32, 24., 'CYCLES', 'CPU'), 'Native quality changed')
        transition = record['transition']
        recipe = transition['recipe']
        require(recipe['type'] == 'crossfade' and recipe['range'] == [144, 151] and
                recipe['weights_by_frame'] == WEIGHTS and recipe['alpha'] == .64 and
                (recipe['from_shot'], recipe['to_shot'], recipe['from_shot_override'], recipe['to_shot_override']) ==
                ('V01_S07', 'V01_S08', 7, 8), 'Existing transition identity/weights changed')
        require(transition['source_commit'] == producer['git_sha'] and
                transition['source_plan_id'] == producer['plan_id'] and
                transition['frame_zero_based'] == 147 and transition['title_applied_in_components'] is False,
                'Transition source/frame/title provenance mismatch')
        require(transition['blend_domain'] == 'DISPLAY_RGB_AFTER_EACH_NATIVE_SCENE_TRANSFORM', 'RGB domain changed')
        require(record.get('mall_display_finishing') is None and record.get('currency_display_wipe_finishing') is None and
                record['display_fade_finishing']['applied'] is False and
                record['display_fade_finishing']['alpha'] == 1., 'Unexpected additional frame finishing')
        components = transition['components']
        require(len(components) == 2 and [value['shot'] for value in components] == ['V01_S07', 'V01_S08'],
                'Two ordered native components required')
        selected = []
        for component in components:
            require(component['frame_zero_based'] == component['blender_frame'] == 147 and
                    component['title_composited'] is False and not (component.get('title_occlusion') or {}).get('enabled'),
                    'Native component is the wrong frame or already includes the title')
            for key in ('git_sha', 'run_id', 'run_attempt', 'plan_id'):
                require(str(component['source'][key]) == str(producer[key]), 'Native component source mismatch')
            require(tuple(component[key] for key in ('width', 'height', 'samples', 'fps', 'engine', 'device')) ==
                    (720, 1280, 32, 24., 'CYCLES', 'CPU'), 'Component quality mismatch')
            require(component['file'] == 'receipts/transitions/frame_000147_' + component['shot'] + '.png',
                    'Unexpected component path')
            selected.append(component)
        title = record['title_overlay']
        require(record['title_composited'] is True and title['visible'] is True and
                title['provenance'] == 'NATIVE_BLENDER_FONT_AND_MESH_RENDER_NO_REFERENCE_PIXELS' and
                title['alpha_rule'] == 'native_title_alpha' and not title.get('occlusion_mask') and
                not title.get('display_white_overlay') and not title.get('approved_currency_finish_chain'),
                'Title is not the unchanged independent native RGBA overlay')
        require((title['width'], title['height'], title['title_samples'], title['engine'], title['device'],
                 title['blender_version'], title['color_transform'], title['display_device']) ==
                (720, 1280, 32, 'CYCLES', 'CPU', '4.3.2', 'Standard', 'sRGB'), 'Title quality changed')
        require(title['module_sha256'] == producer['title_module_sha256'] and
                title['font_sha256'] == producer['font_sha256'], 'Title source identity mismatch')
        require(title['raw_beauty_sha256'] == transition['mixed_png_sha256_before_title'] ==
                record['native_main_beauty_sha256'] and title['final_png_sha256'] == record['sha256'],
                'Native finishing SHA chain is broken')
        require(record['sha256'] == producer['native_final_png_sha256'], 'Frozen native final differs')
        selected.append(title)
        for value in selected:
            member = native_member(value['file'])
            data = archive.read(member)
            require(hashlib.sha256(data).hexdigest() == value['sha256'] and len(data) == value['bytes'],
                    'Selected native PNG failed its source SHA/size guard')
            target = destination / member
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    runtime = None
    if contract == 'NOBLE_BOUND_NATIVE':
        runtime = read_json(destination / 'noble_runtime.json')
        binding = read_json(destination / 'noble_runtime_binding.json')
        require(binding['status'] == 'NATIVE_TECHNICAL_PASS_RUNTIME_BOUND_NOT_VISUAL_OR_MOTION_PASS' and
                binding['native_step_outcome'] == 'success', 'Native Noble runtime binding failed')
        for key in ('git_sha', 'run_id', 'run_attempt', 'plan_id'):
            require(str(binding[key]) == str(runtime[key]) == str(producer[key]), 'Noble runtime identity mismatch')
        for field, member in (('runtime_sha256', 'noble_runtime.json'),
                              ('frame_records_sha256', 'frame_records.json'), ('job_receipt_sha256', 'job_receipt.json')):
            require(binding[field] == sha(destination / member), 'Noble receipt binding mismatch')
        require(runtime['container_image'] == CONTAINER, 'Native producer used a different container')
    return record, [destination / native_member(value['file']) for value in selected], runtime


def ffmpeg_blend(first, second, destination, alpha):
    expression = 'A*%.17g+B*%.17g' % (1-alpha, alpha)
    graph = ("[0:v]format=gbrp[outgoing];[1:v]format=gbrp[incoming];"
             "[outgoing][incoming]blend=all_expr='" + expression + "',format=rgb24[finished]")
    command(['ffmpeg', '-v', 'error', '-y', '-filter_complex_threads', '1', '-i', str(first), '-i', str(second),
             '-filter_complex', graph, '-map', '[finished]', '-frames:v', '1', '-pix_fmt', 'rgb24',
             '-c:v', 'png', '-threads', '1', str(destination)])


def ffmpeg_title(raw, title, destination):
    command(['ffmpeg', '-v', 'error', '-y', '-filter_complex_threads', '1', '-i', str(raw), '-i', str(title),
             '-filter_complex', '[0:v][1:v]overlay=0:0:format=rgb:alpha=straight[finished]',
             '-map', '[finished]', '-frames:v', '1', '-pix_fmt', 'rgb24', '-c:v', 'png',
             '-threads', '1', str(destination)])


def verify_source(request_path, request):
    require(os.environ.get('GITHUB_REPOSITORY') == REPOSITORY, 'GitHub repository mismatch')
    current = command(['git', 'rev-parse', 'HEAD'])
    require(current == os.environ['GITHUB_SHA'] and re.fullmatch('[0-9a-f]{40}', current), 'Postprocess checkout is not immutable')
    relative = str(request_path.resolve().relative_to(ROOT))
    committed = subprocess.check_output(['git', 'show', current + ':' + relative], cwd=ROOT)
    require(hashlib.sha256(committed).hexdigest() == sha(request_path), 'Postprocess request differs from committed source')
    for name, expected in request['postprocess_source_sha256'].items():
        path = (ROOT / name).resolve()
        require(path.is_relative_to(ROOT) and sha(path) == expected, 'Postprocess source SHA mismatch: ' + name)
        committed = subprocess.check_output(['git', 'show', current + ':' + name], cwd=ROOT)
        require(hashlib.sha256(committed).hexdigest() == expected, 'Postprocess helper is not the committed file')
    return current


def main(request_path, output):
    runtime_contract()
    request = read_json(request_path)
    require(request['schema'] == 'NATIVE_TRANSITION_MORPH_F147_REQUEST_R13' and request['frame_zero_based'] == 147 and
            request['incoming_weight'] == .64 and request['production_activation'] is False,
            'Only the inactive F147 operator diagnostic is authorized by this request')
    current = verify_source(request_path, request)
    require(output.resolve().is_relative_to(ROOT) and not output.exists(), 'Use a fresh repo-local diagnostic output directory')
    output.mkdir(parents=True)
    producer = request['producer']
    token = os.environ.get('GITHUB_TOKEN')
    require(token, 'Read-only GitHub Actions token required for immutable artifact retrieval')
    source_checks = {}
    for name, expected in producer['phone_source_sha256'].items():
        result = api('/repos/' + REPOSITORY + '/contents/' + name + '?ref=' + producer['git_sha'], token)
        require(result['encoding'] == 'base64', 'Producer source encoding changed')
        digest = hashlib.sha256(base64.b64decode(result['content'], validate=False)).hexdigest()
        require(digest == expected, 'Producer phone module SHA mismatch: ' + name)
        require(sha(ROOT / name) == expected, 'The phone helper changed since operator request freeze: ' + name)
        source_checks[name] = digest
    archive = output / 'producer_receipts.zip'
    transfer = download_archive(producer, archive, token)
    inputs = output / 'native_inputs'
    record, (first, second, title), producer_runtime = checked_inputs(archive, producer, inputs)
    ffmpeg_version = command(['ffmpeg', '-version']).splitlines()[0]
    if producer_runtime:
        require(ffmpeg_version == producer_runtime['ffmpeg_version'], 'Native FFmpeg runtime changed')
    else:
        require(ffmpeg_version == request['postprocess_ffmpeg_version'], 'Locked diagnostic FFmpeg version changed')
    baseline_raw, baseline = output / 'baseline_before_title.png', output / 'baseline_native_final.png'
    ffmpeg_blend(first, second, baseline_raw, request['incoming_weight'])
    require(sha(baseline_raw) == record['transition']['mixed_png_sha256_before_title'],
            'Actual native uniform blend did not replay byte-exactly; do not morph a different pipeline')
    ffmpeg_title(baseline_raw, title, baseline)
    require(sha(baseline) == record['sha256'], 'Actual native title finishing did not replay byte-exactly')
    cv2, dependency = prepare_runtime(Path(os.environ['RUNNER_TEMP']) / ('native-morph-' + os.environ['GITHUB_RUN_ID']))
    import numpy as np
    from PIL import Image
    from car_references.infra.native_transition_morph_r13 import run_native_morph, array_sha
    images = []
    for path in (first, second, baseline_raw):
        with Image.open(path) as image:
            require(image.mode == 'RGB' and image.size == (720, 1280), 'Native component is not exact opaque RGB720x1280')
            images.append(np.asarray(image).copy())
    with Image.open(title) as image:
        require(image.mode == 'RGBA' and image.size == (720, 1280), 'Native title is not exact RGBA720x1280')
    result, proof, arrays = run_native_morph(images[0], images[1], .64, images[2], cv2)
    replay, replay_proof, replay_arrays = run_native_morph(images[0], images[1], .64, images[2], cv2)
    require(np.array_equal(result, replay) and proof == replay_proof and
            all(np.array_equal(value, replay_arrays[key]) for key, value in arrays.items()),
            'Classical native morph is not deterministic in the pinned runtime')
    field_dir = output / 'native_fields'
    field_dir.mkdir()
    field_files = {}
    for name, value in arrays.items():
        path = field_dir / (name + '.npy')
        np.save(path, value, allow_pickle=False)
        field_files[name] = {'file': str(path.relative_to(output)), 'shape': list(value.shape),
                             'dtype': str(value.dtype), 'npy_sha256': sha(path), 'array_sha256': array_sha(value)}
    candidate_raw, candidate = output / 'morph_before_title.png', output / 'morph_native_final.png'
    Image.fromarray(result, mode='RGB').save(candidate_raw)
    ffmpeg_title(candidate_raw, title, candidate)
    review = Image.new('RGB', (1440, 1280))
    with Image.open(baseline) as image:
        review.paste(image, (0, 0))
    with Image.open(candidate) as image:
        review.paste(image, (720, 0))
    review.save(output / 'NATIVE_BASELINE_LEFT_MORPH_RIGHT_F147.png')
    receipt = {'schema': request['schema'], 'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'diagnostic_run_id': os.environ['GITHUB_RUN_ID'], 'diagnostic_run_attempt': os.environ['GITHUB_RUN_ATTEMPT'],
        'postprocess_source_commit': current, 'request_sha256': sha(request_path),
        'postprocess_source_sha256': request['postprocess_source_sha256'], 'producer': producer,
        'producer_artifact_verification': transfer, 'producer_phone_module_sha256': source_checks,
        'ffmpeg_version': ffmpeg_version, 'dependency': dependency,
        'baseline_raw_sha256': sha(baseline_raw), 'baseline_final_sha256': sha(baseline),
        'baseline_exact_native_replay': True, 'morph': proof, 'deterministic_replay': True,
        'native_fields': field_files, 'morph_raw_sha256': sha(candidate_raw), 'morph_final_sha256': sha(candidate),
        'title_sha256': sha(title), 'title_application_count_after_transition': 1,
        'reference_pixels_read': False, 'additional_blender_renders': 0,
        'renderer_executed': False, 'production_activated': False,
        'producer_is_current_L': producer['git_sha'] == '09eb41dea3cf7898c94769bb95dac40ebeed34a1',
        'visual_pass': False, 'motion_pass': False,
        'status': 'NATIVE_ONLY_MORPH_OPERATOR_DIAGNOSTIC_REQUIRES_VISUAL_AND_MOTION_REVIEW'}
    write_json(output / 'morph_receipt.json', receipt)
    # Keep only selected immutable native inputs plus metadata, not unused EXRs.
    archive.unlink()
    print(json.dumps({'status': receipt['status'], 'producer_source': producer['git_sha'],
                      'frame': 147, 'output_sha256': sha(candidate), 'visual_pass': False}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--request', type=Path, default=ROOT / 'car_references/infra/native_transition_morph_request.json')
    parser.add_argument('--output', type=Path, default=ROOT / 'car_morph_output')
    args = parser.parse_args()
    try:
        main(args.request, args.output)
    except Exception as error:
        # Preserve the concrete failure on GitHub; no token/signed URL is logged.
        args.output.mkdir(parents=True, exist_ok=True)
        write_json(args.output / 'morph_failure.json', {'status': 'FAILED_CLOSED',
            'error_type': type(error).__name__, 'error': str(error),
            'visual_pass': False, 'motion_pass': False})
        raise
