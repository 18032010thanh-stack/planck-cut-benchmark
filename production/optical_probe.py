"""Small, explicitly pinned native optical/typography canaries; never a final.

Local read-only validation:
  python production/optical_probe.py validate --request production/optical_request.json \
      --collection ../analysis_runs/RUN/collected --legacy-root ../reuse_native \
      --output ../analysis_pipeline/optical-validation

GitHub Actions only:
  python production/optical_probe.py render --request production/optical_request.json \
      --output optical-probe-output

Only the selected real output positions are composed. All native inputs are
validated against exact artifact/producer/PNG/dependency pins. The module imports
bpy only after its GitHub guard; validation does not render or load Blender.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from production import finish as finish

SCHEMA = 'dream-house.optical-probe/v1'
SCOPE = 'SCOPED_CANARY_NOT_FINAL'
MAX_FRAMES = 32


def relative_path(value, label):
    finish.require(isinstance(value, str) and value and not Path(value).is_absolute()
                   and '..' not in Path(value).parts and '\\' not in value,
                   label + ' must be a safe relative path')


def vector(values, count, label, low=None, high=None):
    finish.require(isinstance(values, list) and len(values) == count, label + ' has the wrong length')
    for value in values:
        finish.finite(value, label, low, high)


def validate_effects(request):
    config = finish.effects(request)
    finish.validate_s07_color_ramp(config)
    finish.validate_s08_color_ramp(config)
    finish.validate_s10_tone_curve(config)
    finish.validate_s23_restoration(config)
    dissolve = config['dissolve']
    finish.require([dissolve['start'], dissolve['end']] == [141, 161], 'Wrong S07/S08 transition interval')
    for name in ('actor_fade', 'background_fade'):
        a, b = dissolve[name]
        finish.require(type(a) is int and type(b) is int and 140 <= a < b <= 161, 'Invalid dissolve endpoints')
    flash = config['fall_flash']
    finish.require([flash['start'], flash['end']] == [359, 367] and len(flash['strengths']) == 9,
                   'Fall flash must define F0359-F0367')
    for strength in flash['strengths']:
        finish.finite(strength, 'Flash strength', 0, 1)
    vector(flash['color_linear'], 4, 'Flash color', 0, 1)
    impact = config['highfive']
    finish.require(type(impact.get('semantic_matte', False)) is bool,
                   'semantic_matte must be a boolean')
    finish.finite(impact['threshold'], 'Impact threshold', 0, 1)
    finish.finite(impact['gray_srgb'], 'Impact gray', 0, 1)
    vector(impact['center'], 2, 'Impact center')
    coverage = []
    for profile in impact['profiles']:
        a, b = profile['frames']
        finish.require(type(a) is int and type(b) is int and 589 <= a <= b <= 597, 'Invalid impact profile interval')
        coverage.extend(range(a, b + 1))
        vector(profile['scale'], 2, 'Impact scale', .01, 50)
        finish.require(profile['burst'] in ('black', 'gray')
                       and profile['threshold_operation'] in ('LESS_THAN', 'GREATER_THAN'), 'Invalid impact operation')
        for name in ('posterize_strength', 'burst_alpha'):
            finish.finite(profile.get(name, 1.), name, 0, 1)
        finish.require(type(profile.get('preserve_actor', False)) is bool,
                       'preserve_actor must be a boolean')
        if profile.get('preserve_actor', False):
            finish.require(impact.get('semantic_matte', False),
                           'Preserving actor ink requires its native semantic matte')
        if 'preserve_regions' in profile:
            finish.require(profile.get('preserve_actor', False) and isinstance(profile['preserve_regions'], list)
                           and profile['preserve_regions'], 'Preservation regions require native actor coverage')
            for region in profile['preserve_regions']:
                vector(region, 4, 'Preservation region')
                finish.require(0 <= region[0] < region[2] <= 540 and 0 <= region[1] < region[3] <= 960,
                               'Preservation region lies outside the measured frame')
        if 'polygon' in profile:
            finish.require(isinstance(profile['polygon'], list) and len(profile['polygon']) >= 6,
                           'Invalid per-exposure impact polygon')
            for point in profile['polygon']:
                vector(point, 2, 'Per-exposure impact polygon point')
        if 'polygons' in profile:
            finish.require('polygon' not in profile and isinstance(profile['polygons'], list) and profile['polygons'],
                           'Use one nonempty impact polygon-set definition')
            for polygon in profile['polygons']:
                finish.require(isinstance(polygon, list) and len(polygon) >= 3, 'Impact component needs three vertices')
                for point in polygon:
                    vector(point, 2, 'Impact component vertex')
    finish.require(sorted(coverage) == list(range(589, 598)), 'Impact profiles must cover F0589-F0597 exactly once')
    if 'polygon' in impact:
        finish.require(isinstance(impact['polygon'], list) and len(impact['polygon']) >= 6, 'Invalid impact polygon')
        for point in impact['polygon']:
            vector(point, 2, 'Impact polygon point')
    return config


def validate_request(request):
    finish.require(request.get('schema') == SCHEMA and request.get('authorized') is True,
                   'An explicitly authorized optical-probe request is required')
    finish.require(request.get('scope') == SCOPE, 'An optical probe is never a final or full-timeline request')
    finish.require(request.get('project') == 'dream-house' and request.get('fps') == 24
                   and request.get('size') == [1080, 1920], 'Probe output must be native 1080x1920 at 24 fps')
    finish.require(isinstance(request.get('id'), str) and re.fullmatch(r'[a-z0-9-]{6,80}', request['id']), 'Invalid probe id')
    finish.require(isinstance(request.get('repository'), str)
                   and re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', request['repository']), 'Pin the source repository')
    rows = request.get('frames')
    finish.require(isinstance(rows, list) and 1 <= len(rows) <= MAX_FRAMES, 'Select 1-32 real canary positions')
    positions = [row['frame'] for row in rows]
    finish.require(all(type(frame) is int and 1 <= frame <= 599 for frame in positions)
                   and positions == sorted(set(positions)), 'Probe frames must be sorted, unique timeline positions')
    finish.require(type(request.get('frame_count')) is int and request['frame_count'] == len(rows),
                   'frame_count counts only the selected canaries')
    sources, artifact_ids = {}, set()
    finish.require(isinstance(request.get('sources'), list) and request['sources'], 'Pin the native source artifacts')
    for source in request['sources']:
        name = source['id']
        finish.require(isinstance(name, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,100}', name)
                       and name not in sources, 'Invalid/duplicate native source id')
        for key in ('artifact_id', 'run_id', 'run_attempt'):
            finish.positive(source[key], key)
        finish.require(source['artifact_id'] not in artifact_ids, 'Declare each artifact exactly once')
        artifact_ids.add(source['artifact_id'])
        finish.full_hash(source['source_commit'], 'Native producer commit', 40)
        finish.full_hash(source['zip_sha256'], 'Native artifact ZIP digest')
        finish.require(source.get('receipt_format') in ('native-v1', 'legacy-r5-row'), 'Unsupported optical source receipt format')
        if source['receipt_format'] == 'legacy-r5-row':
            finish.require(source.get('legacy_kind') == 'nonactor', 'Legacy optical sources are limited to verified nonactor scenes')
        finish.require(isinstance(source.get('artifact_name'), str) and source['artifact_name'], 'Pin the artifact name')
        relative_path(source['receipts'], 'Native receipt path')
        if source.get('state_track'):
            relative_path(source['state_track']['path'], 'Background state-track path')
            finish.full_hash(source['state_track']['sha256'], 'Background state-track digest')
        sources[name] = source
    config = validate_effects(request)
    used = set()
    for row in rows:
        finish.validate_actor_restore_row(row, config)
        from production.foreground_smear import validate_row as validate_foreground_smear
        validate_foreground_smear(row)
        kind = row.get('recipe', 'integrated')
        roles = finish.frame_bindings(row)
        finish.require(set(row) <= {'frame', 'recipe', 'native', 'background', 'foreground', 'previous', 'matte',
                                    'actor_restore', 'blur', 'foreground_alpha', 'background_mix', 'foreground_smear'}, 'Unknown frame recipe property')
        if 141 <= row['frame'] <= 161:
            finish.require(kind == 'dissolve', 'S07/S08 canaries require the real dissolve bindings')
        else:
            finish.require(kind != 'dissolve', 'Dissolve is limited to F0141-F0161')
        for role, binding in roles:
            finish.require(binding['source'] in sources, 'Unknown native source')
            used.add(binding['source'])
            source = sources[binding['source']]
            scene, frame, pass_name = finish.frame_key(binding)
            finish.require(1 <= frame <= 599, 'Native binding lies outside the Dream House timeline')
            finish.full_hash(binding['png_sha256'], 'Bound native PNG digest')
            if source['receipt_format'] == 'native-v1':
                finish.full_hash(binding['dependency_sha256'], 'Bound native dependency digest')
            else:
                own_nonactor = role == 'native' and scene in finish.NONACTOR_SCENES and frame == row['frame']
                previous_s07 = role == 'previous' and scene == 'S07' and frame == min(154, row['frame'])
                finish.require(pass_name == 'integrated' and (own_nonactor or previous_s07),
                               'Legacy input must be its own allowlisted nonactor frame or the explicit previous S07 plate')
            if role == 'native':
                finish.require(frame == row['frame'] and pass_name == 'integrated',
                               'An integrated canary must use its own actual output-frame image')
            elif role in ('foreground', 'actor_restore'):
                finish.require(frame == row['frame'] and pass_name in ('foreground', 'character'),
                               'An actor layer must use its own actual output-frame exposure')
                if role == 'actor_restore':
                    finish.require(source['receipt_format'] == 'native-v1', 'Actor restoration forbids legacy actors')
            elif role == 'matte':
                finish.require(kind == 'integrated' and (scene, frame, pass_name) == ('S23', row['frame'], 'matte')
                               and 589 <= frame <= 597, 'Matte must match its native high-five exposure')
            elif role == 'background':
                finish.require(pass_name == 'background', 'Background must be a clean native background pass')
            elif role == 'previous':
                finish.require((scene, frame, pass_name) == ('S07', min(154, row['frame']), 'integrated'),
                               'Previous dissolve plate must be the actual S07 frame or its explicit final hold')
            if role == 'background' and frame != row['frame']:
                finish.require(source.get('state_track'), 'Every held environment background needs a pinned state track')
        if kind == 'layers':
            finish.require(row['background']['scene'] == row['foreground']['scene'], 'Layer scenes differ')
        if kind == 'dissolve':
            finish.require(row['background']['scene'] == row['foreground']['scene'] == 'S08', 'Dissolve layers must be S08')
        if row.get('blur'):
            blur = row['blur']
            finish.require(kind in ('layers', 'dissolve') and blur['type'] in ('radial', 'directional'),
                           'Optical background blur requires explicit native layers')
            finish.finite(blur['amount'], 'Optical blur amount', 0, 1)
            finish.finite(blur.get('angle', 0.), 'Optical blur angle')
            vector(blur.get('center', [.5, .5]), 2, 'Optical blur center', 0, 1)
            finish.require(type(blur.get('iterations', 4)) is int and 1 <= blur.get('iterations', 4) <= 8,
                           'Optical blur iterations must be 1-8')
        for name in ('foreground_alpha', 'background_mix'):
            if name in row:
                finish.finite(row[name], name, 0, 1)
        if 589 <= row['frame'] <= 597 and finish.effects(request)['highfive'].get('semantic_matte', False):
            finish.require('matte' in row, 'Semantic treatment requires a real native matte')
    finish.require(used == set(sources), 'Declare exactly the source artifacts used by the selected positions')
    finish.require(set(request.get('fonts', {})) == {'title', 'caption'}, 'Pin both existing title and caption fonts')
    for entry in request['fonts'].values():
        relative_path(entry['path'], 'Font path')
        finish.full_hash(entry['sha256'], 'Font digest')
    covered = set()
    for a, b, text in request.get('captions', finish.CAPTIONS):
        finish.require(type(a) is int and type(b) is int and 1 <= a <= b <= 599
                       and isinstance(text, str) and text, 'Invalid caption interval/text')
        interval = set(range(a, b + 1))
        finish.require(not covered.intersection(interval), 'Overlapping captions')
        covered.update(interval)
    title = request.get('title', {})
    finish.require(isinstance(title.get('text', ''), str), 'Title must be text')
    finish.title_scale(title)
    for frame in title.get('hidden_frames', [364, 365]):
        finish.require(type(frame) is int and 1 <= frame <= 599, 'Invalid hidden title frame')
    for size in (title.get('font_size', 65), request.get('caption_font_size', 48)):
        finish.require(type(size) is int and 1 <= size <= 300, 'Invalid typography font size')
    vector(title.get('location', [.5, .831]), 2, 'Title location', 0, 1)
    vector(request.get('caption_location', [.5, .333]), 2, 'Caption location', 0, 1)
    vector(title.get('box_color', [1., .985, .009, 1.]), 4, 'Title box color', 0, 1)
    finish.finite(title.get('box_margin', .012), 'Title box margin', 0, 1)
    finish.finite(request.get('caption_outline_width', .104), 'Caption outline width', 0, 1)
    return sources


def contiguous_groups(positions):
    groups = []
    for frame in positions:
        if groups and frame == groups[-1][1] + 1:
            groups[-1][1] = frame
        else:
            groups.append([frame, frame])
    return groups


def scope_sha256(request, sources):
    return finish.canonical_sha256(dict(schema=SCHEMA, scope=SCOPE, fps=24, size=[1080, 1920],
        repository=request['repository'], sources=[sources[name] for name in sorted(sources)],
        frames=[dict(frame=row['frame'], input_bindings=finish.expected_bindings(row, sources),
                     specification=finish.frame_finish_specification(row, request)) for row in request['frames']]))


def resolve_rows(request, sources, prepared):
    resolved = {}
    cache = {}
    for row in request['frames']:
        images, ledger = {}, []
        for role, binding in finish.frame_bindings(row):
            source = sources[binding['source']]
            folder, index = prepared[binding['source']]
            key = finish.canonical_sha256(binding)
            if key not in cache:
                cache[key] = finish.resolve_binding(binding, source, folder, index)
            images[role], evidence = cache[key]
            if role == 'background':
                finish.validate_background_hold(binding, source, folder, index, row['frame'])
            ledger.append(dict(role=role, **evidence))
        finish.validate_semantic_matte(row, prepared, finish.effects(request))
        resolved[row['frame']] = images, ledger
    return resolved


def local_sources(request, sources, collections, legacy_roots=()):
    """Check recorded metadata/declarations, immutable ZIPs and native receipts.

    Legacy recovered inputs have old producer rows, not a manufactured native
    dependency closure. Their explicit recovered source declarations and bytes
    are verified separately from modern collection metadata.
    """
    available = {}
    for root in collections:
        root = root.resolve()
        selection = finish.read(root / 'selection.json')
        for item in selection['artifacts']:
            aid = item['metadata']['id']
            if aid in available:
                finish.require(available[aid][1]['metadata'] == item['metadata'], 'Conflicting local artifact metadata')
            available[aid] = root, item, selection['run']
    legacy = {}
    for root in legacy_roots:
        root = root.resolve()
        for source in finish.read(root / 'reusable_sources.json'):
            aid = source['artifact_id']
            finish.require(aid not in legacy or legacy[aid][1] == source, 'Conflicting recovered legacy declarations')
            legacy[aid] = root, source
    prepared = {}
    for name, source in sources.items():
        if source['artifact_id'] not in available and source['receipt_format'] == 'legacy-r5-row':
            finish.require(source['artifact_id'] in legacy, 'Pinned legacy artifact absent from supplied recovered roots')
            root, declared = legacy[source['artifact_id']]
            finish.require(source == declared, 'Optical source differs from its verified recovered declaration')
            folder = root / str(source['artifact_id'])
            archive = root / f'{source["artifact_id"]}.zip'
            finish.require(folder.is_dir(), 'Local legacy validation requires the existing verified extraction')
            finish.unpack_verified(archive, source['zip_sha256'], folder)
            prepared[name] = folder, finish.native_index(source, folder)
            continue
        finish.require(source['artifact_id'] in available, 'Pinned artifact absent from supplied collections')
        root, item, run = available[source['artifact_id']]
        metadata = item['metadata']
        finish.require(metadata['id'] == source['artifact_id'] and metadata['name'] == source['artifact_name']
                       and metadata['digest'] == 'sha256:' + source['zip_sha256'], 'Local artifact identity/digest mismatch')
        finish.require(metadata['workflow_run']['id'] == source['run_id']
                       and metadata['workflow_run']['head_sha'] == source['source_commit']
                       and run['id'] == source['run_id'] and run['head_sha'] == source['source_commit']
                       and item['run_attempt'] == source['run_attempt'], 'Local artifact producer mismatch')
        finish.require(metadata['url'].startswith('https://api.github.com/repos/' + request['repository'] + '/actions/artifacts/'),
                       'Local source artifact belongs to another repository')
        folder = root / 'artifacts' / str(source['artifact_id'])
        archive = root.parent / 'downloads' / f'{source["artifact_id"]}.zip'
        finish.require(folder.is_dir(), 'Local validation requires the existing verified extraction')
        finish.unpack_verified(archive, source['zip_sha256'], folder)
        prepared[name] = folder, finish.native_index(source, folder)
    return prepared


def inspect(request_path, output, collections, legacy_roots=()):
    request = finish.read(request_path)
    sources = validate_request(request)
    prepared = local_sources(request, sources, collections, legacy_roots)
    resolved = resolve_rows(request, sources, prepared)
    result = dict(schema='dream-house.optical-probe-validation/v1', scope=SCOPE,
        request_id=request['id'], request_sha256=finish.sha(request_path), scope_sha256=scope_sha256(request, sources),
        selected_positions=[row['frame'] for row in request['frames']],
        title_caption_groups=contiguous_groups([row['frame'] for row in request['frames']]),
        source_validation='PINNED_RECORDED_METADATA_OR_LEGACY_DECLARATIONS_ZIP_AND_NATIVE_RECEIPTS',
        source_validation_scopes={name: ('RECOVERED_DECLARATION_ZIP_OLD_PRODUCER_ROW_NO_POSE_CLOSURE'
            if source['receipt_format'] == 'legacy-r5-row' else 'RECORDED_GITHUB_METADATA_ZIP_NATIVE_CLOSURE')
            for name, source in sources.items()},
        render_performed=False, font_validation='PINNED_HASH_DECLARATIONS_ONLY; RENDER_CHECKS_ACTUAL_FONT_BYTES',
        visual_gate='NOT_REVIEWED', frames=[dict(frame=row['frame'], input_bindings=resolved[row['frame']][1],
            specification=finish.frame_finish_specification(row, request)) for row in request['frames']])
    finish.write(output / 'optical-validation.json', result)
    return result


def render(request_path, output):
    finish.require(os.getenv('GITHUB_ACTIONS') == 'true', 'Optical probe rendering is allowed only on GitHub Actions')
    request = finish.read(request_path)
    sources = validate_request(request)
    finish.require(os.environ.get('GITHUB_REPOSITORY') == request['repository'], 'Runner/source repository mismatch')
    for entry in request['fonts'].values():
        finish.pinned_file(entry)
    finish.full_hash(os.environ.get('GITHUB_SHA'), 'Probe producer commit', 40)
    run_id = finish.positive(int(os.environ['GITHUB_RUN_ID']), 'Probe run id')
    attempt = finish.positive(int(os.environ['GITHUB_RUN_ATTEMPT']), 'Probe run attempt')
    import bpy
    from PIL import Image
    output.mkdir(parents=True, exist_ok=True)
    finish.require(not any(output.iterdir()), 'Use an empty output directory for each immutable optical request')
    clean, graded, proof = [output / name for name in ('clean', 'frames', 'proof')]
    for folder in (clean, graded, proof):
        folder.mkdir()
    with tempfile.TemporaryDirectory(prefix='dream-house-optical-', dir=os.getenv('RUNNER_TEMP')) as temporary:
        cache, bursts = Path(temporary) / 'sources', Path(temporary) / 'bursts'
        def prepare(name):
            folder = finish.artifact(sources[name], cache)
            return name, (folder, finish.native_index(sources[name], folder))
        with ThreadPoolExecutor(max_workers=4) as pool:
            prepared = dict(pool.map(prepare, sorted(sources)))
        resolved = resolve_rows(request, sources, prepared)
        config = finish.effects(request)
        burst_paths = {}
        for row in request['frames']:
            profile = finish.highfive_profile(config['highfive'], row['frame'])
            if profile:
                burst_paths[row['frame']] = finish.render_burst(config['highfive'], profile, bursts)
        scene = finish.blender_scene('Dream House scoped native optical canary')
        for row in request['frames']:
            finish.compose_frame(scene, row, resolved[row['frame']][0], config,
                                 burst_paths.get(row['frame']), clean / f'F{row["frame"]:04d}.png')
        groups = contiguous_groups([row['frame'] for row in request['frames']])
        for start, end in groups:
            finish.title_and_captions(request, start, end, clean, graded)
        runtime = dict(blender=bpy.app.version_string, build_hash=bpy.app.build_hash.decode(),
            finish_source_sha256=finish.sha(Path(finish.__file__)), optical_probe_source_sha256=finish.sha(Path(__file__)),
            fonts={name: entry['sha256'] for name, entry in request['fonts'].items()})
        ledger = []
        for row in request['frames']:
            frame = row['frame']
            picture = graded / f'F{frame:04d}.png'
            jpeg = proof / f'F{frame:04d}.jpg'
            with Image.open(picture) as image:
                finish.require(image.format == 'PNG' and image.mode == 'RGB' and image.size == (1080, 1920),
                               'Optical canary output must be full-resolution RGB PNG')
                rgb_hash = hashlib.sha256(image.tobytes()).hexdigest()
                image.save(jpeg, quality=95)
            inputs = resolved[frame][1]
            ledger.append(dict(frame=frame, png=picture.relative_to(output).as_posix(),
                png_sha256=finish.sha(picture), jpg=jpeg.relative_to(output).as_posix(), jpg_sha256=finish.sha(jpeg),
                clean_png=(clean / picture.name).relative_to(output).as_posix(), clean_png_sha256=finish.sha(clean / picture.name),
                rgb_sha256=rgb_hash, input_bindings=inputs,
                finish_dependency_sha256=finish.finish_dependency(row, inputs, request, runtime),
                specification=finish.frame_finish_specification(row, request), visual_gate='NOT_REVIEWED'))
    result = dict(schema='dream-house.optical-probe-result/v1', scope=SCOPE, request_id=request['id'],
        request_sha256=finish.sha(request_path), scope_sha256=scope_sha256(request, sources),
        source_commit=os.environ['GITHUB_SHA'], run_id=run_id, run_attempt=attempt,
        source_repository=request['repository'], source_artifacts=request['sources'],
        selected_positions=[row['frame'] for row in request['frames']], frame_count=len(ledger), fps=24,
        size=[1080, 1920], title_caption_groups=groups, frames=ledger, runtime=runtime,
        coverage='SELECTED_POSITIONS_ONLY; NO_FULL_TIMELINE_OR_FINAL_DELIVERY_CLAIM',
        visual_gate='NOT_REVIEWED', auditory_review='NOT_PERFORMED')
    finish.write(output / 'optical-request.json', request)
    finish.write(output / 'optical-probe.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('validate', 'render'))
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--collection', type=Path, action='append', default=[],
                        help='Existing collected native artifacts, repeatable for local validation only')
    parser.add_argument('--legacy-root', type=Path, action='append', default=[],
                        help='Verified recovered nonactor sources, repeatable for local validation only')
    args = parser.parse_args()
    finish.require(args.command != 'render' or not (args.collection or args.legacy_root),
                   'Rendering must resolve source artifacts through GitHub')
    finish.require(args.command != 'validate' or args.collection or args.legacy_root,
                   'Supply actual verified sources for local validation')
    request_path, output = args.request.resolve(), args.output.resolve()
    result = inspect(request_path, output, args.collection, args.legacy_root) if args.command == 'validate' else render(request_path, output)
    print(json.dumps({key: result[key] for key in ('request_id', 'scope', 'selected_positions', 'visual_gate')}))


if __name__ == '__main__':
    main()
