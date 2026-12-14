"""GitHub-only native Blender finishing, lossless shards, and exact Dream House mux.

CLI:
  finish.py plan   --request production/finish_request.json --output finish-plan
  finish.py render --request ... --start 1 --end 60 --output finish-output
  finish.py join   --request ... --selection finish_join.json --output finish-final

The request binds all 599 output positions to explicit native artifact receipts.
No previously finished actor reel is accepted. A shard uploads only FFV1, its
frame ledger and selected JPEG proofs. PNG intermediates remain on the runner.
Join selections list exact chunk artifact IDs; no newest-run/artifact heuristic.
Rendering and compositing execute only under GITHUB_ACTIONS=true.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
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
import tempfile
import wave

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'stage'), str(ROOT)]
from provenance import canonical_sha256, frame_key, validate_record
from production.collect import unpack_verified

FPS, COUNT, RATE = 24, 599, 48000
SAMPLES = COUNT * (RATE // FPS)
NONACTOR_SCENES = {'S07', 'S10', 'S18', 'S20', 'S21', 'S22'}
CAPTIONS = [
    [12, 24, 'Nah'], [25, 40, 'too small'], [54, 68, 'too big'],
    [86, 109, 'not my style'], [162, 181, "It's perfect"], [201, 208, 'Oh'],
    [209, 221, 'my'], [222, 241, 'God'], [249, 265, 'jackpot!'],
    [367, 376, 'BRO!'], [377, 390, 'You said'],
    [391, 413, 'you got a new house!'], [414, 431, 'what IS this?!'],
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    temporary.replace(path)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def full_hash(value, label, count=64):
    require(isinstance(value, str) and re.fullmatch(r'[0-9a-f]{' + str(count) + r'}', value),
            label + ' must be a full immutable hash')
    return value


def positive(value, label):
    require(type(value) is int and value > 0, label + ' must be a positive integer')
    return value


def finite(value, label, low=None, high=None):
    require(type(value) in (int, float) and math.isfinite(value), label + ' must be finite')
    require((low is None or value >= low) and (high is None or value <= high), label + ' is out of range')
    return value


def pinned_file(entry):
    path = Path(entry['path'])
    if not path.is_absolute():
        path = ROOT / path
    require(path.is_file() and sha(path) == full_hash(entry['sha256'], 'file hash'),
            'Pinned file is missing or changed: ' + str(path))
    return path


def source_file(folder, relative):
    require(isinstance(relative, str) and relative and not Path(relative).is_absolute()
            and '..' not in Path(relative).parts, 'Unsafe artifact-relative path')
    path = folder / relative
    require(path.is_file() and not path.is_symlink()
            and path.resolve().is_relative_to(folder.resolve()), 'Missing/unsafe artifact member')
    return path


def effects(request):
    config = dict(request.get('effects', {}))
    config.setdefault('dissolve', dict(start=141, end=161, actor_fade=[140, 150], background_fade=[150, 161]))
    config.setdefault('fall_flash', dict(start=359, end=367,
        strengths=[.27, .31, .385, .52, .765, .972, 1., .73, .23], color_linear=[1., .99, .985, 1.]))
    config.setdefault('highfive', dict(threshold=.20, gray_srgb=212/255, center=[276, 434],
        profiles=[dict(frames=[589, 591], scale=[1., 1.], burst='gray', threshold_operation='LESS_THAN'),
                  dict(frames=[592, 593], scale=[4.15, 4.15], burst='black', threshold_operation='GREATER_THAN'),
                  dict(frames=[594, 594], scale=[6.5, 7.2], burst='black', threshold_operation='GREATER_THAN'),
                  dict(frames=[595, 596], scale=[6.5, 7.2], burst='gray', threshold_operation='LESS_THAN'),
                  dict(frames=[597, 597], scale=[11., 12.], burst='gray', threshold_operation='LESS_THAN')],
        evidence_status='CANDIDATE_REQUIRES_VISUAL_QA'))
    return config


def validate_s07_color_ramp(config):
    """Finite measured S07 grade; no implicit global color treatment."""
    grade = config.get('s07_color_ramp')
    if grade is None:
        return
    require(isinstance(grade, dict) and set(grade) == {
        'scene', 'output_frames', 'measured_frames', 'hold_curve_frame', 'color_space',
        'interpolation', 'mask', 'strength', 'curves', 'measurement_sha256', 'evidence_status'},
        'S07 color ramp requires the explicit measured-grade contract')
    require(grade['scene'] == 'S07' and grade['output_frames'] == [118, 161]
            and grade['measured_frames'] == [118, 150]
            and type(grade['hold_curve_frame']) is int and grade['hold_curve_frame'] == 150,
            'S07 grade must use F0118-F0150 evidence and hold its F0150 curve through F0161')
    require(grade['color_space'] == 'SCENE_LINEAR_FROM_SRGB'
            and grade['interpolation'] == 'PIECEWISE_LINEAR', 'Unsupported S07 grade color/curve model')
    full_hash(grade['measurement_sha256'], 'S07 measurement evidence hash')
    require(isinstance(grade['evidence_status'], str) and grade['evidence_status'], 'Declare S07 grade evidence status')
    finite(grade['strength'], 'S07 grade strength', 0, 1)
    mask = grade['mask']
    require(isinstance(mask, dict) and set(mask) == {'type', 'blue_excess', 'value'}
            and mask['type'] == 'BLUE_SKY_VALUE', 'S07 grade requires its native blue/high-value mask')
    for name in ('blue_excess', 'value'):
        pair = mask[name]
        require(isinstance(pair, list) and len(pair) == 2, 'S07 mask threshold requires two values')
        for value in pair:
            finite(value, 'S07 mask threshold', 0, 1)
        require(pair[0] < pair[1], 'S07 mask smoothstep thresholds must increase')
    rows = grade['curves']
    require(isinstance(rows, list) and [item.get('frame') for item in rows] == list(range(118, 151)),
            'S07 requires exactly one measured RGB curve for every F0118-F0150')
    for item in rows:
        require(set(item) == {'frame', 'RGB'} and type(item['frame']) is int,
                'Unknown measured S07 curve property')
        require(isinstance(item['RGB'], dict) and set(item['RGB']) == {'R', 'G', 'B'},
                'Measured S07 curve must have R, G and B channels')
        for points in item['RGB'].values():
            require(isinstance(points, list) and len(points) == 4
                    and points[0] == [0, 0] and points[-1] == [1, 1],
                    'S07 curves need shadow zero, clear-sky, bright-cloud and white-one anchors')
            for point in points:
                require(isinstance(point, list) and len(point) == 2, 'Invalid S07 curve anchor')
                for value in point:
                    finite(value, 'S07 curve anchor', 0, 1)
            require(all(a[0] < b[0] and a[1] <= b[1] for a, b in zip(points, points[1:])),
                    'S07 curve anchors must have increasing inputs and nondecreasing outputs')


def s07_grade_for_row(row, config):
    """Return only this image's active curve; unrelated frames remain reusable."""
    grade = config.get('s07_color_ramp')
    frame = row['frame']
    if grade is None or not 118 <= frame <= 161 or grade['strength'] == 0:
        return None
    kind = row.get('recipe', 'integrated')
    role = 'previous' if kind == 'dissolve' else ('native' if kind == 'integrated' else None)
    if role is None or row[role]['scene'] != 'S07':
        return None
    curve_frame = min(frame, grade['hold_curve_frame'])
    measured = grade['curves'][curve_frame - 118]
    require(measured['frame'] == curve_frame, 'Missing measured S07 curve')
    return dict(role=role, curve_frame=curve_frame, RGB=measured['RGB'], mask=grade['mask'],
                strength=grade['strength'], color_space=grade['color_space'],
                interpolation=grade['interpolation'], method='s07-native-masked-rgb-curves-v1')


def validate_s08_color_ramp(config):
    """The incoming park sky keeps the measured violet-to-blue transition."""
    grade = config.get('s08_color_ramp')
    if grade is None:
        return
    require(isinstance(grade, dict) and set(grade) == {
        'scene', 'output_frames', 'measured_frames', 'color_space', 'interpolation',
        'mask', 'strength', 'curves', 'measurement_sha256', 'evidence_status'},
        'S08 sky ramp requires an explicit finite measurement contract')
    require(grade['scene'] == 'S08' and grade['output_frames'] == [141, 184]
            and grade['measured_frames'] == [150, 184], 'Invalid S08 sky grade extent')
    require(grade['color_space'] == 'SCENE_LINEAR_FROM_SRGB'
            and grade['interpolation'] == 'PIECEWISE_LINEAR', 'Unsupported S08 color model')
    full_hash(grade['measurement_sha256'], 'S08 sky measurement hash')
    require(isinstance(grade['evidence_status'], str) and grade['evidence_status'],
            'Declare S08 sky evidence status')
    finite(grade['strength'], 'S08 sky grade strength', 0, 1)
    mask = grade['mask']
    require(isinstance(mask, dict) and set(mask) == {'type', 'blue_excess', 'value'}
            and mask['type'] == 'BLUE_SKY_VALUE', 'S08 grade needs the native sky color mask')
    for name in ('blue_excess', 'value'):
        pair = mask[name]
        require(isinstance(pair, list) and len(pair) == 2, 'Invalid S08 sky mask range')
        for value in pair:
            finite(value, 'S08 mask threshold', 0, 1)
        require(pair[0] < pair[1], 'S08 mask thresholds must increase')
    require(isinstance(grade['curves'], list)
            and [r.get('frame') for r in grade['curves']] == list(range(150, 185)),
            'S08 needs every measured F0150-F0184 sky curve')
    for row in grade['curves']:
        require(set(row) == {'frame', 'RGB'} and type(row['frame']) is int
                and set(row['RGB']) == {'R', 'G', 'B'}, 'Invalid S08 curve row')
        for points in row['RGB'].values():
            require(isinstance(points, list) and len(points) == 3
                    and points[0] == [0, 0] and points[-1] == [1, 1],
                    'S08 sky curves pin zero, measured median and white')
            for point in points:
                require(isinstance(point, list) and len(point) == 2, 'Invalid S08 curve point')
                for value in point:
                    finite(value, 'S08 curve anchor', 0, 1)
            require(all(a[0] < b[0] and a[1] <= b[1] for a, b in zip(points, points[1:])),
                    'S08 sky curve must be monotone')


def s08_grade_for_row(row, config):
    grade = config.get('s08_color_ramp')
    frame = row['frame']
    if (grade is None or not 141 <= frame <= 184 or grade['strength'] == 0
            or row.get('recipe') not in ('layers', 'dissolve')
            or row['background']['scene'] != 'S08'):
        return None
    key = max(150, frame)
    measured = grade['curves'][key - 150]
    require(measured['frame'] == key, 'Missing measured S08 sky curve')
    return dict(role='background', curve_frame=key, RGB=measured['RGB'], mask=grade['mask'],
                strength=grade['strength'], color_space=grade['color_space'],
                interpolation=grade['interpolation'], method='s08-native-sky-transition-v1')


def validate_s10_tone_curve(config):
    grade = config.get('s10_tone_curve')
    if grade is None:
        return
    require(isinstance(grade, dict) and set(grade) == {
        'scene', 'frames', 'color_space', 'curve', 'measurement_sha256', 'evidence_status'},
        'S10 tone requires its finite measured contract')
    require(grade['scene'] == 'S10' and grade['frames'] == [200, 248]
            and grade['color_space'] == 'SCENE_LINEAR_LUMINANCE', 'Invalid S10 tone scope')
    full_hash(grade['measurement_sha256'], 'S10 tone measurement hash')
    require(isinstance(grade['evidence_status'], str) and grade['evidence_status'],
            'Declare S10 tone evidence status')
    points = grade['curve']
    require(isinstance(points, list) and len(points) == 5
            and points[0] == [0, 0] and points[-1] == [1, 1],
            'S10 curve needs black, three measured quantiles and white')
    for point in points:
        require(isinstance(point, list) and len(point) == 2, 'Invalid S10 tone point')
        for value in point:
            finite(value, 'S10 tone anchor', 0, 1)
    require(all(a[0] < b[0] and a[1] <= b[1] for a, b in zip(points, points[1:])),
            'S10 tone anchors must be monotone')


def s10_tone_for_row(row, config):
    grade = config.get('s10_tone_curve')
    if (grade is None or not 200 <= row['frame'] <= 248
            or row.get('recipe', 'integrated') != 'integrated'
            or row['native']['scene'] != 'S10'):
        return None
    return dict(curve=grade['curve'], color_space=grade['color_space'],
                method='s10-measured-global-luminance-v1')


def title_scale(settings):
    scale = settings.get('scale', [1., 1.])
    require(isinstance(scale, list) and len(scale) == 2, 'Title scale requires x/y values')
    for value in scale:
        finite(value, 'Title scale', .25, 4.)
    return scale


def frame_bindings(row):
    kind = row.get('recipe', 'integrated')
    names = {'integrated': ('native',), 'layers': ('background', 'foreground'),
             'dissolve': ('previous', 'background', 'foreground')}
    require(kind in names, 'Unknown finishing recipe')
    roles = list(names[kind])
    if 'matte' in row:
        roles.append('matte')
    if 'actor_restore' in row:
        roles.append('actor_restore')
    return [(name, row[name]) for name in roles]


S23_PARTS_CONTRACT = 's23-impact-parts-v3'
S23_PARTS_VERSION = 's23-native-semantic-matte-03-candidate'


def validate_s23_restoration(config):
    """Optional flash-only contract; old optical profiles retain their behavior."""
    impact = config['highfive']
    contract = impact.get('semantic_contract')
    if contract is not None:
        require(contract == S23_PARTS_CONTRACT and impact.get('semantic_matte') is True,
                'Unknown or unpaired S23 semantic parts contract')
    for profile in impact['profiles']:
        if 'actor_restore_regions' not in profile:
            continue
        require(contract == S23_PARTS_CONTRACT and profile.get('preserve_actor') is True
                and profile['frames'][1] <= 596,
                'Actor restoration is limited to the inspected F0589-F0596 flash profiles')
        regions = profile['actor_restore_regions']
        require(isinstance(regions, list) and regions, 'Explicit native actor restoration regions required')
        for region in regions:
            require(isinstance(region, list) and len(region) == 4, 'Actor restoration needs x0/y0/x1/y1')
            for value in region:
                finite(value, 'Actor restoration region')
            require(0 <= region[0] < region[2] <= 540 and 0 <= region[1] < region[3] <= 960,
                    'Actor restoration region lies outside the native image')


def validate_actor_restore_row(row, config):
    profile = highfive_profile(config['highfive'], row['frame'])
    needed = bool(profile and profile.get('actor_restore_regions'))
    require(('actor_restore' in row) == needed, 'Actor restoration binding and active profile disagree')
    if not needed:
        return
    require(row.get('recipe') == 'integrated' and 589 <= row['frame'] <= 596
            and 'matte' in row and row['native']['scene'] == 'S23',
            'Actor restoration requires its integrated S23 picture and semantic matte')
    require(frame_key(row['actor_restore']) == ('S23', row['frame'], 'foreground'),
            'Actor restoration must be the exact own-frame native foreground pass')


def validate_request(request):
    require(request.get('schema') == 'dream-house.finish/v1' and request.get('authorized') is True,
            'Explicit authorized finishing request required')
    require(request.get('project') == 'dream-house' and request.get('fps') == FPS
            and request.get('frame_count') == COUNT and request.get('size') == [1080, 1920],
            'Dream House finish contract is 599 frames, 24 FPS, 1080x1920')
    require(re.fullmatch(r'[a-z0-9-]{6,80}', request['id']), 'Invalid finish request id')
    chunk = request.get('chunk_frames', 60)
    require(type(chunk) is int and 40 <= chunk <= 80, 'Use 40-80 frames per finishing shard')
    parallel = request.get('parallel', 8)
    require(type(parallel) is int and 1 <= parallel <= 20, 'Invalid finishing runner count')
    planned_chunks(request)
    rows = request['frames']
    require(all(type(row['frame']) is int for row in rows), 'Output frame numbers must be integers')
    require([r['frame'] for r in rows] == list(range(1, COUNT + 1)), 'Finish request must bind all 599 positions exactly once')
    sources, artifact_ids = {}, set()
    for source in request['sources']:
        require(isinstance(source['id'], str) and re.fullmatch(r'[a-zA-Z0-9_-]{1,100}', source['id']),
                'Invalid native source id')
        require(source['id'] not in sources, 'Duplicate native source id')
        sources[source['id']] = source
        for key in ('artifact_id', 'run_id', 'run_attempt'):
            positive(source[key], key)
        require(source['artifact_id'] not in artifact_ids, 'Declare each native artifact once to avoid ambiguous extraction')
        artifact_ids.add(source['artifact_id'])
        full_hash(source['source_commit'], 'native source commit', 40)
        full_hash(source['zip_sha256'], 'native ZIP hash')
        require(source['receipt_format'] in ('native-v1', 'legacy-r5-row'), 'Unsupported native receipt format')
        require(isinstance(source['artifact_name'], str) and source['artifact_name'], 'Artifact name must be pinned')
        require(isinstance(source['receipts'], str) and source['receipts'], 'Receipt path must be pinned')
        if source.get('state_track'):
            full_hash(source['state_track']['sha256'], 'background state-track hash')
        if source['receipt_format'] == 'legacy-r5-row':
            require(source.get('legacy_kind') in ('nonactor', 'background'), 'Legacy actor reels/receipts are not accepted')
            if source['legacy_kind'] == 'background':
                require(source.get('unchanged_state_evidence'), 'Legacy background reuse requires explicit unchanged-state evidence')
    config = effects(request)
    validate_s07_color_ramp(config)
    validate_s08_color_ramp(config)
    validate_s10_tone_curve(config)
    validate_s23_restoration(config)
    dissolve = config['dissolve']
    require([dissolve['start'], dissolve['end']] == [141, 161], 'S07/S08 transition must explicitly cover F0141-F0161')
    for name in ('actor_fade', 'background_fade'):
        a, b = dissolve[name]
        require(type(a) is int and type(b) is int and 140 <= a < b <= 161, 'Invalid transition fade endpoints')
    flash = config['fall_flash']
    require([flash['start'], flash['end']] == [359, 367] and len(flash['strengths']) == 9,
            'Fall flash must explicitly cover F0359-F0367')
    for value in flash['strengths']:
        finite(value, 'Flash opacity', 0, 1)
    require(len(flash['color_linear']) == 4, 'Flash requires linear RGBA')
    for value in flash['color_linear']:
        finite(value, 'Flash color', 0, 1)
    impact = config['highfive']
    require(type(impact.get('semantic_matte', False)) is bool, 'Semantic matte switch must be boolean')
    finite(impact['threshold'], 'Impact threshold', 0, 1)
    finite(impact['gray_srgb'], 'Impact gray level', 0, 1)
    require(len(impact['center']) == 2, 'Impact center requires reference x/y')
    for value in impact['center']:
        finite(value, 'Impact center')
    effect_frames = []
    for profile in impact['profiles']:
        a, b = profile['frames']
        require(type(a) is int and type(b) is int and 589 <= a <= b <= 597, 'Invalid high-five profile interval')
        effect_frames.extend(range(a, b + 1))
        require(len(profile['scale']) == 2, 'Impact scale requires x/y')
        for value in profile['scale']:
            finite(value, 'Impact scale', .01, 50)
        require(profile['burst'] in ('black', 'gray') and profile['threshold_operation'] in ('LESS_THAN', 'GREATER_THAN'),
                'Invalid high-five ink/threshold operation')
        for key in ('posterize_strength', 'burst_alpha'):
            finite(profile.get(key, 1.), key, 0, 1)
        require(type(profile.get('preserve_actor', False)) is bool, 'Actor preservation switch must be boolean')
        if profile.get('preserve_actor', False):
            require(impact.get('semantic_matte', False), 'Actor preservation requires native semantic coverage')
        if 'preserve_regions' in profile:
            require(profile.get('preserve_actor', False) and isinstance(profile['preserve_regions'], list)
                    and profile['preserve_regions'], 'Preservation regions require native actor coverage')
            for region in profile['preserve_regions']:
                require(isinstance(region, list) and len(region) == 4, 'Preservation region requires x0/y0/x1/y1')
                for value in region:
                    finite(value, 'Preservation region coordinate')
                require(0 <= region[0] < region[2] <= 540 and 0 <= region[1] < region[3] <= 960,
                        'Preservation region lies outside the measured frame')
        if 'polygon' in profile:
            require(isinstance(profile['polygon'], list) and len(profile['polygon']) >= 6, 'Profile needs six polygon points')
            for point in profile['polygon']:
                require(len(point) == 2, 'Profile polygon needs x/y pairs')
                for value in point:
                    finite(value, 'Profile polygon point')
        if 'polygons' in profile:
            require('polygon' not in profile and isinstance(profile['polygons'], list) and profile['polygons'],
                    'Use one nonempty native polygon-set definition')
            for polygon in profile['polygons']:
                require(isinstance(polygon, list) and len(polygon) >= 3, 'Impact component needs three vertices')
                for point in polygon:
                    require(isinstance(point, list) and len(point) == 2, 'Impact component needs x/y vertices')
                    for value in point:
                        finite(value, 'Impact component point')
    require(sorted(effect_frames) == list(range(589, 598)), 'High-five profiles must cover F0589-F0597 exactly once')
    if 'polygon' in impact:
        require(isinstance(impact['polygon'], list) and len(impact['polygon']) >= 6, 'Impact polygon needs six or more points')
        for point in impact['polygon']:
            require(len(point) == 2, 'Impact polygon point requires x/y')
            for value in point:
                finite(value, 'Impact polygon coordinate')
    for row in rows:
        validate_actor_restore_row(row, config)
        from production.foreground_smear import validate_row as validate_foreground_smear
        validate_foreground_smear(row)
        if 141 <= row['frame'] <= 161:
            require(row.get('recipe') == 'dissolve', 'Missing explicit S07/S08 dissolve layers')
        elif row.get('recipe') == 'dissolve':
            raise ValueError('S07/S08 dissolve recipe is outside its approved interval')
        for name, binding in frame_bindings(row):
            require(binding['source'] in sources, 'Unknown bound native source')
            key = frame_key(binding)
            full_hash(binding['png_sha256'], 'bound PNG hash')
            source = sources[binding['source']]
            if source['receipt_format'] == 'native-v1':
                full_hash(binding['dependency_sha256'], 'bound native dependency hash')
            if name in ('foreground', 'actor_restore'):
                require(key[2] in ('foreground', 'character'), 'Foreground binding is not an actor pass')
                require(key[1] == row['frame'], 'Foreground exposure belongs to a different output frame')
                if name == 'actor_restore':
                    require(source['receipt_format'] == 'native-v1', 'Actor restoration forbids legacy actor inputs')
            if name == 'native':
                require(key[1] == row['frame'] and key[2] == 'integrated', 'Integrated exposure must match the output frame')
            if name == 'matte':
                require(row.get('recipe') == 'integrated' and key == ('S23', row['frame'], 'matte')
                        and 589 <= row['frame'] <= 597, 'Semantic matte is limited to the actual impact exposure')
            if name == 'background':
                require(key[2] == 'background', 'Background binding is not a clean native pass')
                if key[1] != row['frame'] and source['receipt_format'] == 'native-v1':
                    require(source.get('state_track'), 'Held background requires a pinned native camera/state track')
            if row.get('recipe') == 'dissolve':
                if name == 'previous':
                    require(key[:2] == ('S07', min(154, row['frame'])), 'Wrong S07 dissolve source/hold')
                elif name == 'foreground':
                    require(key[:2] == ('S08', row['frame']), 'Dissolve requires current S08 actor exposure')
                else:
                    require(key[0] == 'S08' and key[2] == 'background', 'Dissolve requires clean S08 background')
        if row.get('recipe') == 'layers':
            require(row['background']['scene'] == row['foreground']['scene'], 'Foreground/background scenes differ')
        if row.get('blur'):
            require(row.get('recipe') in ('layers', 'dissolve'), 'Background-only blur requires explicit foreground/background layers')
            blur = row['blur']
            require(blur['type'] in ('radial', 'directional'), 'Unknown optical blur type')
            finite(blur['amount'], 'Optical blur amount', 0, 1)
            finite(blur.get('angle', 0.), 'Optical blur angle')
            require(type(blur.get('iterations', 4)) is int and 1 <= blur.get('iterations', 4) <= 8,
                    'Optical blur iteration count must be 1-8')
        for key in ('foreground_alpha', 'background_mix'):
            if key in row:
                finite(row[key], key, 0, 1)
        if 589 <= row['frame'] <= 597 and config['highfive'].get('semantic_matte', False):
            require('matte' in row, 'Semantic high-five treatment requires its own native geometry matte')
    caption_frames = set()
    for a, b, text in request.get('captions', CAPTIONS):
        require(type(a) is int and type(b) is int and 1 <= a <= b <= COUNT
                and isinstance(text, str) and text, 'Invalid caption interval/text')
        covered = set(range(a, b + 1))
        require(not covered.intersection(caption_frames), 'Caption intervals overlap')
        caption_frames.update(covered)
    for frame in request.get('title', {}).get('hidden_frames', [364, 365]):
        require(type(frame) is int and 1 <= frame <= COUNT, 'Invalid hidden title frame')
    title_scale(request.get('title', {}))
    require(request['audio'].get('mode') == 'mix5_stem_remix', 'Use explicit separate stems, not an old baked actor reel mix')
    require(set(request['audio']['stems']) >= {'score', 'sfx', 'voices', 'foley'}, 'Missing pinned audio stems')
    require(set(request['fonts']) == {'title', 'caption'}, 'Pin title and caption fonts')
    for entry in [*request['audio']['stems'].values(), *request['fonts'].values()]:
        full_hash(entry['sha256'], 'audio/font hash')
    return sources


def picture_request_sha256(request):
    """Audio-only revisions can reuse immutable pictures without recompositing."""
    omitted = {'id', 'audio', 'parallel', 'chunk_frames', 'proof_frames', 'encoding', 'mode', 'join_selection', 'render_ranges'}
    return canonical_sha256({key: value for key, value in request.items() if key not in omitted})


def planned_chunks(request):
    count = request.get('chunk_frames', 60)
    chunks = [dict(id=f'{start:04d}-{min(COUNT, start+count-1):04d}', start=start,
                   end=min(COUNT, start+count-1)) for start in range(1, COUNT + 1, count)]
    if 'render_ranges' in request:
        ranges = request['render_ranges']
        require(isinstance(ranges, list) and ranges and all(isinstance(pair, list) and len(pair) == 2
                and all(type(value) is int for value in pair) for pair in ranges), 'Invalid repair render ranges')
        selected = {tuple(pair) for pair in ranges}
        require(len(selected) == len(ranges) and selected.issubset({(chunk['start'], chunk['end']) for chunk in chunks}),
                'Repair ranges must select unique complete shards from the fixed chunk plan')
        chunks = [chunk for chunk in chunks if (chunk['start'], chunk['end']) in selected]
    return chunks


def plan(request_path, output):
    request = read(request_path)
    validate_request(request)
    output.mkdir(parents=True, exist_ok=True)
    lock = dict(request_id=request['id'], request_sha256=sha(request_path), chunks=planned_chunks(request),
                source_commit=os.getenv('GITHUB_SHA'), visual_gate='NOT_REVIEWED')
    write(output / 'finish-plan.json', lock)
    if os.getenv('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as stream:
            print('matrix=' + json.dumps({'include': lock['chunks']}, separators=(',', ':')), file=stream)
            print('parallel=' + str(request.get('parallel', 8)), file=stream)
            print('request_id=' + request['id'], file=stream)
    return lock


def artifact(source, cache):
    repo = os.environ['GITHUB_REPOSITORY']
    aid = source['artifact_id']
    metadata = json.loads(subprocess.check_output(['gh', 'api', f'repos/{repo}/actions/artifacts/{aid}']))
    require(metadata['id'] == aid and metadata['name'] == source['artifact_name'], 'Artifact identity/name mismatch')
    require(metadata['workflow_run']['id'] == source['run_id']
            and metadata['workflow_run']['head_sha'] == source['source_commit'], 'Artifact source run/commit mismatch')
    require(metadata.get('digest') == 'sha256:' + source['zip_sha256'], 'Artifact API digest differs from the request')
    archive = cache / f'{aid}.zip'
    cache.mkdir(parents=True, exist_ok=True)
    if not archive.exists():
        temporary = archive.with_suffix('.part')
        with temporary.open('wb') as stream:
            subprocess.run(['gh', 'api', f'repos/{repo}/actions/artifacts/{aid}/zip'],
                           stdout=stream, check=True, timeout=600)
        temporary.replace(archive)
    folder = cache / str(aid)
    unpack_verified(archive, source['zip_sha256'], folder)
    return folder


def native_index(source, folder):
    rows = read(source_file(folder, source['receipts']))
    require(isinstance(rows, list), 'Native receipts must be an explicit array')
    index = {}
    if source['receipt_format'] == 'legacy-r5-row' and source['legacy_kind'] == 'background':
        pinned_file(source['unchanged_state_evidence'])
    for row in rows:
        if source['receipt_format'] == 'native-v1':
            record = row
            key = frame_key(record)
        else:
            require(isinstance(row, list) and len(row) >= 9, 'Unrecognized legacy row')
            scene = row[0].split()[0]
            background = 'Background' in row[0]
            if source['legacy_kind'] == 'background':
                if not background:
                    continue
                pass_name, prefix = 'background', 'B'
            else:
                require(scene in NONACTOR_SCENES and not background, 'Legacy actor content is forbidden in this final')
                pass_name, prefix = 'integrated', ''
            require(row[3] == source['source_commit'] and int(row[4]) == source['run_id']
                    and int(row[5]) == source['run_attempt'], 'Legacy receipt producer mismatch')
            record = dict(scene=scene, frame=row[1], **{'pass': pass_name},
                          png_sha256=row[2], source_commit=row[3], run_id=int(row[4]), run_attempt=int(row[5]),
                          path=f'{prefix}{row[1]:04d}.png', legacy_camera=row[6:9],
                          validation_scope='LEGACY_BYTES_PRODUCER_ONLY_NO_POSE_CLOSURE')
            key = frame_key(record)
        require(key not in index or index[key] == record, 'Conflicting records within a selected native artifact')
        index[key] = record
    return index


def resolve_binding(binding, source, folder, index):
    from PIL import Image
    key = frame_key(binding)
    require(key in index, 'Bound native scene/frame/pass does not exist in selected artifact')
    record = index[key]
    require(record['png_sha256'] == binding['png_sha256'], 'Native PNG differs from immutable finishing binding')
    if source['receipt_format'] == 'native-v1':
        expected = dict(scene=key[0], frame=key[1], **{'pass': key[2]},
                        png_sha256=binding['png_sha256'], dependency_sha256=binding['dependency_sha256'],
                        source_allowlist=[source['source_commit']], run_id=source['run_id'], run_attempt=source['run_attempt'])
        validate_record(record, expected, folder)
    path = source_file(folder, record['path'])
    require(sha(path) == binding['png_sha256'], 'Native PNG bytes changed')
    with Image.open(path) as image:
        require(image.format == 'PNG' and image.size == (1080, 1920), 'Native input must be full-resolution PNG; no probe upscale')
        if key[2] in ('foreground', 'character'):
            require(image.mode == 'RGBA', 'Foreground layer needs native alpha')
        image.verify()
    return path, dict(binding, native_artifact_id=source['artifact_id'],
                      native_source_commit=source['source_commit'], native_run_id=source['run_id'],
                      native_run_attempt=source['run_attempt'],
                      provenance_scope=('FULL_NATIVE_CLOSURE' if source['receipt_format'] == 'native-v1'
                                        else record['validation_scope']))


def validate_background_hold(binding, source, folder, index, output_frame):
    if binding['frame'] == output_frame or source['receipt_format'] != 'native-v1':
        return
    pin = source['state_track']
    path = source_file(folder, pin['path'])
    require(sha(path) == pin['sha256'], 'Held-background state-track bytes changed')
    data = read(path)
    record = index[frame_key(binding)]
    require(data['source_commit'] == source['source_commit'] and data['scene_sha256'] == record['scene_sha256'],
            'Background state track describes a different source/scene')
    track = {row['frame']: row for row in data['track']}
    require(len(track) == len(data['track']), 'Duplicate frame in background state track')
    require(binding['frame'] in track and output_frame in track, 'Background hold lies outside measured state track')
    proof = data.get('appearance_evidence', {})
    require(proof.get('path') and proof.get('sha256'), 'Background hold lacks a static appearance dependency audit')
    audit_path = source_file(folder, proof['path'])
    require(sha(audit_path) == proof['sha256'], 'Background appearance audit bytes changed')
    audit = read(audit_path)
    require(audit['source_commit'] == source['source_commit']
            and audit['source_scene_sha256'] == record['scene_sha256'], 'Appearance audit belongs to another source')
    require(audit['appearance_dependency_status'] == 'NO_UNTRACKED_TIME_DEPENDENCIES_FOUND'
            and not audit['unproven'], 'Background contains unproven time-dependent appearance')
    require(audit['state_track']['complete']
            and audit['state_track']['track_sha256'] == canonical_sha256(data['track']),
            'Appearance audit does not cover the complete exact state track')
    require(any(run['frames'][0] <= min(binding['frame'], output_frame)
                and max(binding['frame'], output_frame) <= run['frames'][1]
                for run in audit['metadata_hold_candidates']), 'Background changes during held interval')
    for name in ('camera_sha256', 'state_sha256'):
        require(track[binding['frame']][name] == record[name] == track[output_frame][name],
                f'Held background {name} changes at output F{output_frame:04d}')


def validate_semantic_matte(row, prepared, config=None):
    if 'matte' not in row:
        return
    def record(binding):
        return prepared[binding['source']][1][frame_key(binding)]
    picture, matte = record(row['native']), record(row['matte'])
    require(picture['scene_sha256'] == matte['scene_sha256'], 'Matte belongs to a different scene input')
    basis = matte.get('semantic_matte_basis', {})
    for field in ('camera_sha256', 'pose_sha256', 'state_sha256'):
        require(basis.get(field) == picture[field], 'Matte differs from picture geometry/state: ' + field)
    contract = (config or {}).get('highfive', {}).get('semantic_contract')
    if contract == S23_PARTS_CONTRACT or matte.get('semantic_matte_version') == S23_PARTS_VERSION:
        require(contract == S23_PARTS_CONTRACT
                and matte.get('semantic_matte_version') == S23_PARTS_VERSION
                and matte.get('semantic_channel_contract') == S23_PARTS_CONTRACT,
                'S23 R&B sleeve overlap requires its executed versioned semantic contract')
    if 'actor_restore' in row:
        foreground = record(row['actor_restore'])
        for field in ('scene_sha256', 'camera_sha256', 'pose_sha256'):
            require(foreground[field] == picture[field], 'Restoration FG differs from integrated actor basis: ' + field)
        # The actor-only renderer deliberately removes environment objects.
        # Its state hash must not be presented as an integrated-state match.


def frame_finish_specification(row, request):
    """Only active image operations belong to this frame's reusable closure."""
    frame = row['frame']
    config = effects(request)
    active = {}
    if row.get('foreground_smear'):
        from production import foreground_smear
        foreground_smear.validate_row(row)
        active['foreground_smear'] = dict(version=foreground_smear.VERSION,
            profile=foreground_smear.PROFILES[frame], samples=foreground_smear.SAMPLES,
            source_sha256=sha(Path(foreground_smear.__file__)))
    s07_grade = s07_grade_for_row(row, config)
    if s07_grade is not None:
        active['s07_color_ramp'] = s07_grade
    s08_grade = s08_grade_for_row(row, config)
    if s08_grade is not None:
        active['s08_color_ramp'] = s08_grade
    s10_tone = s10_tone_for_row(row, config)
    if s10_tone is not None:
        active['s10_tone_curve'] = s10_tone
    if row.get('recipe') == 'dissolve':
        active['dissolve'] = config['dissolve']
    flash = config['fall_flash']
    if flash['start'] <= frame <= flash['end']:
        active['fall_flash'] = dict(strength=flash['strengths'][frame - flash['start']], color_linear=flash['color_linear'])
    impact = highfive_profile(config['highfive'], frame)
    if impact:
        highfive = config['highfive']
        active['highfive'] = dict(threshold=highfive['threshold'], gray_srgb=highfive['gray_srgb'],
            center=highfive['center'], polygon=highfive.get('polygon', burst_polygon()),
            profile={key: value for key, value in impact.items() if key != 'frames'})
        if highfive.get('semantic_matte', False):
            active['highfive']['semantic_matte'] = True
        if highfive.get('semantic_contract'):
            active['highfive']['semantic_contract'] = highfive['semantic_contract']
    settings = request.get('title', {})
    title, caption, fonts = None, None, {}
    text = settings.get('text', "GUY'S DREAM HOUSE:")
    if text and frame not in settings.get('hidden_frames', [364, 365]):
        title = dict(text=text, font_size=settings.get('font_size', 65),
            location=settings.get('location', [.5, .831]), box_margin=settings.get('box_margin', .012),
            box_color=settings.get('box_color', [1., .985, .009, 1.]))
        scale = title_scale(settings)
        if scale != [1., 1.]:
            title['scale'] = scale
        fonts['title'] = request['fonts']['title']['sha256']
    values = [value for a, b, value in request.get('captions', CAPTIONS) if a <= frame <= b]
    require(len(values) <= 1, 'Overlapping caption text intervals')
    if values:
        caption = dict(text=values[0], font_size=request.get('caption_font_size', 48),
            location=request.get('caption_location', [.5, .333]), outline_width=request.get('caption_outline_width', .104))
        fonts['caption'] = request['fonts']['caption']['sha256']
    return dict(recipe=row, effects=active, title=title, caption=caption, fonts=fonts)


def finish_dependency(row, input_bindings, request, runtime):
    return canonical_sha256(dict(input_bindings=input_bindings,
                                specification=frame_finish_specification(row, request), runtime=runtime))


def expected_bindings(row, sources):
    result = []
    for role, binding in frame_bindings(row):
        source = sources[binding['source']]
        result.append(dict(role=role, **binding, native_artifact_id=source['artifact_id'],
            native_source_commit=source['source_commit'], native_run_id=source['run_id'],
            native_run_attempt=source['run_attempt'],
            provenance_scope=('FULL_NATIVE_CLOSURE' if source['receipt_format'] == 'native-v1'
                              else 'LEGACY_BYTES_PRODUCER_ONLY_NO_POSE_CLOSURE')))
    return result


def finish_scope_sha256(request, start, end):
    sources = {source['id']: source for source in request['sources']}
    rows = request['frames'][start - 1:end]
    used = {binding['source'] for row in rows for _, binding in frame_bindings(row)}
    return canonical_sha256(dict(schema='dream-house.finish-scope/v1', fps=FPS, size=[1080, 1920],
        frames=[dict(frame=row['frame'], input_bindings=expected_bindings(row, sources),
                     specification=frame_finish_specification(row, request)) for row in rows],
        sources=[sources[key] for key in sorted(used)]))


def smooth(value):
    value = max(0., min(1., value))
    return value * value * (3 - 2 * value)


def srgb_linear(value):
    return value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4


def blender_scene(name, transparent=False):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = name
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 0
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    scene.render.image_settings.compression = 15
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.render.dither_intensity = .5
    camera = bpy.data.objects.new('Finish.Camera', bpy.data.cameras.new('Finish.Camera'))
    scene.collection.objects.link(camera)
    camera.location = (540, 960, 10)
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 1920
    scene.camera = camera
    return scene


def burst_polygon():
    """Authored vector spikes in 540x960 reference coordinates, no source pixels."""
    outside = [(-150, -1), (-150, -87), (-83, -90), (-6, -90), (53, -90),
               (104, -61), (154, -35), (93, 31), (66, 75), (20, 126),
               (-24, 84), (-134, 118)]
    points = []
    for index, point in enumerate(outside):
        points.append(point)
        a = math.atan2(point[1], point[0])
        next_point = outside[(index + 1) % len(outside)]
        b = math.atan2(next_point[1], next_point[0])
        while b <= a:
            b += math.tau
        radius = [37, 35, 32, 33, 38, 42, 35, 32, 31, 34, 33, 39][index]
        points.append((math.cos((a + b) / 2) * radius, math.sin((a + b) / 2) * radius))
    return points


def highfive_profile(config, frame):
    matches = [p for p in config['profiles'] if p['frames'][0] <= frame <= p['frames'][1]]
    require(len(matches) <= 1, 'Overlapping high-five effect profiles')
    return matches[0] if matches else None


def render_burst(config, profile, directory):
    import bpy
    definition = dict(center=config['center'], scale=profile['scale'], burst=profile['burst'],
                      gray_srgb=config['gray_srgb'], polygons=profile.get('polygons',
                          [profile.get('polygon', config.get('polygon', burst_polygon()))]))
    key = canonical_sha256(definition)
    path = directory / (key + '.png')
    if path.exists():
        return path
    scene = blender_scene('Native vector impact burst', transparent=True)
    cx, cy = definition['center']
    sx, sy = definition['scale']
    vertices, faces = [], []
    for polygon in definition['polygons']:
        start = len(vertices)
        vertices.extend((2 * (cx + x * sx), 2 * (960 - cy - y * sy), 0.) for x, y in polygon)
        faces.append(tuple(range(start, len(vertices))))
    mesh = bpy.data.meshes.new('Impact.VectorPolygon')
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new('Impact.VectorPolygon', mesh)
    scene.collection.objects.link(obj)
    material = bpy.data.materials.new('Impact.Ink')
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    shader = nodes.new('ShaderNodeEmission')
    level = 0. if profile['burst'] == 'black' else srgb_linear(config['gray_srgb'])
    shader.inputs['Color'].default_value = (level, level, level, 1.)
    material.node_tree.links.new(shader.outputs[0], nodes.new('ShaderNodeOutputMaterial').inputs[0])
    obj.data.materials.append(material)
    directory.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return path


def compose_frame(scene, row, images, config, burst, destination):
    import bpy
    frame = row['frame']
    kind = row.get('recipe', 'integrated')
    fall = config['fall_flash']
    impact = highfive_profile(config['highfive'], frame)
    s07_grade = s07_grade_for_row(row, config)
    s08_grade = s08_grade_for_row(row, config)
    s10_tone = s10_tone_for_row(row, config)
    optical = (fall['start'] <= frame <= fall['end'] or impact is not None
               or s07_grade is not None or s10_tone is not None)
    if kind == 'integrated' and not optical:
        shutil.copyfile(images['native'], destination)
        return
    scene.use_nodes = True
    scene.render.use_compositing = True
    scene.render.use_sequencer = False
    tree = scene.node_tree
    tree.nodes.clear()
    def node(name):
        return tree.nodes.new('CompositorNode' + name)
    def connect(target, index, value):
        if hasattr(value, 'node'):
            tree.links.new(value, target.inputs[index])
        else:
            target.inputs[index].default_value = value
    def read_image(path, color_space=None):
        item = node('Image')
        item.image = bpy.data.images.load(str(Path(path).resolve()), check_existing=True)
        if color_space:
            item.image.colorspace_settings.name = color_space
        return item.outputs[0]
    def mix(left, right, factor, over=False):
        item = node('AlphaOver' if over else 'MixRGB')
        for index, value in enumerate((factor, left, right)):
            connect(item, index, value)
        return item.outputs[0]
    def math_value(operation, left, right):
        item = node('Math')
        item.operation = operation
        connect(item, 0, left)
        connect(item, 1, right)
        return item.outputs[0]
    def clipped(value):
        return math_value('MINIMUM', math_value('MAXIMUM', value, 0.), 1.)
    def smooth_range(value, pair):
        t = clipped(math_value('DIVIDE', math_value('SUBTRACT', value, pair[0]), pair[1] - pair[0]))
        return math_value('MULTIPLY', math_value('MULTIPLY', t, t),
                          math_value('SUBTRACT', 3., math_value('MULTIPLY', 2., t)))
    def measured_grade(image, specification):
        # Native compositor Math nodes implement exact piecewise-linear RGB
        # curves. This avoids Bezier overshoot and keeps every measured anchor.
        split = node('SeparateColor')
        split.mode = 'RGB'
        connect(split, 0, image)
        combined = node('CombineColor')
        combined.mode = 'RGB'
        for channel, name in enumerate(('R', 'G', 'B')):
            points = specification['RGB'][name]
            slopes = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(points, points[1:])]
            mapped = math_value('MULTIPLY', split.outputs[channel], slopes[0])
            for index in range(1, len(slopes)):
                hinge = math_value('MAXIMUM', math_value('SUBTRACT', split.outputs[channel], points[index][0]), 0.)
                mapped = math_value('ADD', mapped, math_value('MULTIPLY', hinge, slopes[index] - slopes[index - 1]))
            connect(combined, channel, clipped(mapped))
        connect(combined, 3, split.outputs[3])
        rg_max = math_value('MAXIMUM', split.outputs[0], split.outputs[1])
        blue = math_value('SUBTRACT', split.outputs[2], rg_max)
        value = math_value('MAXIMUM', split.outputs[2], rg_max)
        mask = math_value('MULTIPLY', smooth_range(blue, specification['mask']['blue_excess']),
                          smooth_range(value, specification['mask']['value']))
        mask = math_value('MULTIPLY', mask, specification['strength'])
        return mix(image, combined.outputs[0], mask)
    if kind == 'integrated':
        film = read_image(images['native'], 'sRGB' if s07_grade else None)
        if s07_grade is not None:
            film = measured_grade(film, s07_grade)
    else:
        background = read_image(images['background'], 'sRGB' if s08_grade else None)
        if s08_grade is not None:
            background = measured_grade(background, s08_grade)
        if kind == 'dissolve':
            a, b = config['dissolve']['background_fade']
            amount = row.get('background_mix', smooth((frame - a) / (b - a)))
            previous = read_image(images['previous'], 'sRGB' if s07_grade else None)
            if s07_grade is not None:
                previous = measured_grade(previous, s07_grade)
            background = mix(previous, background, amount)
        if row.get('blur'):
            specification = row['blur']
            blur = node('DBlur')
            blur.iterations = int(specification.get('iterations', 4))
            blur.center_x, blur.center_y = specification.get('center', [.5, .5])
            if specification['type'] == 'radial':
                blur.zoom = float(specification['amount'])
            elif specification['type'] == 'directional':
                blur.distance = float(specification['amount'])
                blur.angle = float(specification.get('angle', 0.))
            else:
                raise ValueError('Unknown optical blur type')
            connect(blur, 0, background)
            background = blur.outputs[0]
        alpha = row.get('foreground_alpha', 1.)
        if kind == 'dissolve' and 'foreground_alpha' not in row:
            a, b = config['dissolve']['actor_fade']
            alpha = smooth((frame - a) / (b - a))
        foreground = read_image(images['foreground'])
        if row.get('foreground_smear'):
            from production.foreground_smear import compose as compose_foreground_smear
            foreground = compose_foreground_smear(tree, foreground, frame)
        film = mix(background, foreground, alpha, over=True)
    if s10_tone is not None:
        luminance = node('RGBToBW')
        connect(luminance, 0, film)
        value = luminance.outputs[0]
        points = s10_tone['curve']
        slopes = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(points, points[1:])]
        mapped = math_value('MULTIPLY', value, slopes[0])
        for index in range(1, len(slopes)):
            hinge = math_value('MAXIMUM', math_value('SUBTRACT', value, points[index][0]), 0.)
            mapped = math_value('ADD', mapped, math_value('MULTIPLY', hinge, slopes[index] - slopes[index - 1]))
        ratio = math_value('DIVIDE', clipped(mapped), math_value('MAXIMUM', value, 1e-6))
        multiplier = node('MixRGB')
        multiplier.blend_type = 'MULTIPLY'
        connect(multiplier, 0, 1.)
        connect(multiplier, 1, film)
        connect(multiplier, 2, ratio)
        film = multiplier.outputs[0]
    if fall['start'] <= frame <= fall['end']:
        film = mix(film, tuple(fall['color_linear']), fall['strengths'][frame - fall['start']])
    if impact:
        luminance = node('RGBToBW')
        connect(luminance, 0, film)
        threshold = node('Math')
        threshold.operation = impact['threshold_operation']
        connect(threshold, 0, luminance.outputs[0])
        threshold.inputs[1].default_value = config['highfive']['threshold']
        shade = node('Math')
        shade.operation = 'MULTIPLY'
        connect(shade, 0, threshold.outputs[0])
        shade.inputs[1].default_value = srgb_linear(config['highfive']['gray_srgb'])
        film = mix(film, shade.outputs[0], float(impact.get('posterize_strength', 1.)))
        if config['highfive'].get('semantic_matte', False):
            require('matte' in images, 'Missing native semantic matte')
            channels = node('SeparateColor')
            channels.mode = 'RGB'
            connect(channels, 0, read_image(images['matte'], 'sRGB'))
            pale = srgb_linear(config['highfive']['gray_srgb'])
            floor_value, cloth_value = (0., pale) if impact['burst'] == 'gray' else (pale, 0.)
            film = mix(film, (floor_value, floor_value, floor_value, 1.), channels.outputs[0])
            film = mix(film, (cloth_value, cloth_value, cloth_value, 1.), channels.outputs[1])
        before_burst = film
        film = mix(film, read_image(burst), float(impact.get('burst_alpha', 1.)), over=True)
        if 'actor_restore' in images:
            require(config['highfive'].get('semantic_contract') == S23_PARTS_CONTRACT
                    and impact.get('actor_restore_regions'), 'Unscoped actor-only flash restoration')
            foreground = read_image(images['actor_restore'], 'sRGB')
            alpha = foreground.node.outputs['Alpha']
            straight = node('PremulKey')
            straight.mapping = 'PREMUL_TO_STRAIGHT'
            connect(straight, 0, foreground)
            fg_luminance = node('RGBToBW')
            connect(fg_luminance, 0, straight.outputs[0])
            fg_threshold = node('Math')
            fg_threshold.operation = impact['threshold_operation']
            connect(fg_threshold, 0, fg_luminance.outputs[0])
            fg_threshold.inputs[1].default_value = config['highfive']['threshold']
            fg_shade = math_value('MULTIPLY', fg_threshold.outputs[0], pale)
            restored = mix(straight.outputs[0], fg_shade, float(impact.get('posterize_strength', 1.)))
            # R&B labels only the existing Host sleeve fills in contract v3.
            # Do not apply the prop/floor R mask to a shoe recovered behind a
            # bench: its alpha comes from the actual actor-only native pass.
            sleeve = math_value('MINIMUM', channels.outputs[0], channels.outputs[2])
            restored = mix(restored, (floor_value, floor_value, floor_value, 1.), sleeve)
            restored = mix(restored, (cloth_value, cloth_value, cloth_value, 1.), channels.outputs[1])
            union = None
            for x0, y0, x1, y1 in impact['actor_restore_regions']:
                box = node('BoxMask')
                box.x, box.y = (x0 + x1) / 1080., 1. - (y0 + y1) / 1920.
                # Generic Node.width/height size the editor UI. BoxMask uses
                # mask_width/mask_height, both normalized to the image width.
                box.mask_width, box.mask_height = (x1 - x0) / 540., (y1 - y0) / 540.
                union = box.outputs[0] if union is None else math_value('MAXIMUM', union, box.outputs[0])
            film = mix(film, restored, math_value('MULTIPLY', alpha, union))
        elif config['highfive'].get('semantic_matte', False) and impact.get('preserve_actor', False):
            coverage = channels.outputs[2]
            if impact.get('preserve_regions'):
                union = None
                for x0, y0, x1, y1 in impact['preserve_regions']:
                    box = node('BoxMask')
                    box.x, box.y = (x0 + x1) / 1080., 1. - (y0 + y1) / 1920.
                    # BoxMask height is aspect-corrected in image-width units.
                    box.mask_width, box.mask_height = (x1 - x0) / 540., (y1 - y0) / 540.
                    union = box.outputs[0] if union is None else math_value('MAXIMUM', union, box.outputs[0])
                coverage = math_value('MULTIPLY', coverage, union)
            film = mix(film, before_burst, coverage)
    connect(node('Composite'), 0, film)
    scene.frame_set(frame)
    scene.render.filepath = str(destination)
    bpy.ops.render.render(write_still=True)
    tree.nodes.clear()
    for item in list(bpy.data.images):
        if item.source == 'FILE' and item.users == 0:
            bpy.data.images.remove(item)


def title_and_captions(request, start, end, clean, graded):
    import bpy
    scene = blender_scene('Dream House native title and captions')
    scene.render.use_sequencer = True
    scene.render.use_compositing = False
    sequences = scene.sequence_editor_create().sequences
    strip = sequences.new_image('Native picture', str(clean / f'F{start:04d}.png'), 1, start)
    for frame in range(start + 1, end + 1):
        strip.elements.append(f'F{frame:04d}.png')
    strip.frame_final_duration = end - start + 1
    scene.frame_start, scene.frame_end = start, end
    fonts = {name: bpy.data.fonts.load(str(pinned_file(entry))) for name, entry in request['fonts'].items()}
    for font in fonts.values():
        font.pack()
    title = request.get('title', {})
    title_text = title.get('text', "GUY'S DREAM HOUSE:")
    hide_title = set(title.get('hidden_frames', [364, 365]))
    captions = request.get('captions', CAPTIONS)
    def caption(frame):
        values = [text for a, b, text in captions if a <= frame <= b]
        require(len(values) <= 1, 'Overlapping caption text intervals')
        return values[0] if values else None
    def add_text(a, b, value, heading):
        if not value or b <= a:
            return
        item = sequences.new_effect(value, 'TEXT', 2 if heading else 3, a, frame_end=b)
        item.text = value
        item.font = fonts['title' if heading else 'caption']
        item.font_size = int(title.get('font_size', 65)) if heading else int(request.get('caption_font_size', 48))
        item.color = (0, 0, 0, 1) if heading else (1, 1, 1, 1)
        item.location = tuple(title.get('location', [.5, .831])) if heading else tuple(request.get('caption_location', [.5, .333]))
        item.align_x = item.align_y = 'CENTER'
        if heading:
            item.use_box = True
            item.box_margin = float(title.get('box_margin', .012))
            item.box_color = tuple(title.get('box_color', [1., .985, .009, 1.]))
            scale = title_scale(title)
            if scale != [1., 1.]:
                # Blender 4.3 render.cc multiplies normalized origin by input
                # image dimensions before transform_pivot_set_m4. Keep the
                # title's center fixed while refining only its aspect ratio.
                item.transform.origin = tuple(item.location)
                item.transform.scale_x, item.transform.scale_y = scale
        else:
            item.use_outline = True
            item.outline_width = float(request.get('caption_outline_width', .104))
            item.outline_color = (0, 0, 0, 1)
            item.use_bold = False
        item.blend_type = 'ALPHA_OVER'
    for heading in (True, False):
        previous, since = None, start
        for frame in range(start, end + 2):
            if frame > end:
                value = None
            elif heading:
                value = title_text if frame not in hide_title else None
            else:
                value = caption(frame)
            if value != previous:
                add_text(since, frame, previous, heading)
                previous, since = value, frame
    scene.render.filepath = str(graded / 'F####.png')
    bpy.ops.render.render(animation=True)


def render(request_path, start, end, output):
    require(os.getenv('GITHUB_ACTIONS') == 'true', 'Native Blender finishing runs only on GitHub Actions')
    from PIL import Image
    import bpy
    request = read(request_path)
    sources = validate_request(request)
    chunk = next((c for c in planned_chunks(request) if (c['start'], c['end']) == (start, end)), None)
    require(chunk, 'Render shard does not match the immutable request plan')
    output.mkdir(parents=True, exist_ok=True)
    rows = request['frames'][start - 1:end]
    needed = sorted({binding['source'] for row in rows for _, binding in frame_bindings(row)})
    with tempfile.TemporaryDirectory(prefix='dream-house-finish-', dir=os.getenv('RUNNER_TEMP')) as temporary:
        work = Path(temporary)
        cache, clean, graded, bursts = [work / name for name in ('sources', 'clean', 'graded', 'bursts')]
        clean.mkdir(); graded.mkdir(); bursts.mkdir()
        def prepare(source_id):
            folder = artifact(sources[source_id], cache)
            return source_id, folder, native_index(sources[source_id], folder)
        with ThreadPoolExecutor(max_workers=4) as pool:
            prepared = {source_id: (folder, index) for source_id, folder, index in pool.map(prepare, needed)}
        config = effects(request)
        burst_paths = {}
        for row in rows:
            profile = highfive_profile(config['highfive'], row['frame'])
            if profile:
                burst_paths[row['frame']] = render_burst(config['highfive'], profile, bursts)
        scene = blender_scene('Dream House native optical compositor')
        bindings_by_frame = {}
        binding_cache = {}
        for row in rows:
            images, ledger = {}, []
            for name, binding in frame_bindings(row):
                key = canonical_sha256(binding)
                if key not in binding_cache:
                    folder, index = prepared[binding['source']]
                    binding_cache[key] = resolve_binding(binding, sources[binding['source']], folder, index)
                images[name], evidence = binding_cache[key]
                if name == 'background':
                    folder, index = prepared[binding['source']]
                    validate_background_hold(binding, sources[binding['source']], folder, index, row['frame'])
                ledger.append(dict(role=name, **evidence))
            validate_semantic_matte(row, prepared, config)
            bindings_by_frame[row['frame']] = ledger
            compose_frame(scene, row, images, config, burst_paths.get(row['frame']), clean / f'F{row["frame"]:04d}.png')
        title_and_captions(request, start, end, clean, graded)
        runtime = dict(blender=bpy.app.version_string, build_hash=bpy.app.build_hash.decode(),
                       ffmpeg=subprocess.check_output(['ffmpeg', '-version'], text=True).splitlines()[0],
                       finish_source_sha256=sha(Path(__file__)), fonts={name: entry['sha256'] for name, entry in request['fonts'].items()})
        proof_frames = set(request.get('proof_frames', [])) | {start, (start + end) // 2, end}
        proof = output / 'proof'
        proof.mkdir(exist_ok=True)
        ledger = []
        for row in rows:
            frame = row['frame']
            path = graded / f'F{frame:04d}.png'
            with Image.open(path) as image:
                require(image.size == (1080, 1920) and image.mode == 'RGB', 'Wrong graded frame dimensions or channels')
                rgb_hash = hashlib.sha256(image.tobytes()).hexdigest()
                if frame in proof_frames:
                    image.save(proof / f'F{frame:04d}.jpg', quality=95)
            ledger.append(dict(frame=frame, rgb_sha256=rgb_hash, graded_png_sha256=sha(path),
                               finish_dependency_sha256=finish_dependency(row, bindings_by_frame[frame], request, runtime),
                               input_bindings=bindings_by_frame[frame]))
        clip = output / f'chunk-{start:04d}-{end:04d}.mkv'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-start_number', str(start),
                        '-i', str(graded / 'F%04d.png'), '-frames:v', str(end - start + 1),
                        '-an', '-c:v', 'ffv1', '-level', '3', '-coder', '1', '-context', '1',
                        '-g', '1', '-slicecrc', '1', '-pix_fmt', 'bgr0', str(clip)], check=True)
        result = dict(schema='dream-house.finish-chunk/v1', request_id=request['id'], request_sha256=sha(request_path),
                      picture_request_sha256=picture_request_sha256(request),
                      scope_sha256=finish_scope_sha256(request, start, end),
                      source_commit=os.environ['GITHUB_SHA'], run_id=int(os.environ['GITHUB_RUN_ID']),
                      run_attempt=int(os.environ['GITHUB_RUN_ATTEMPT']), start=start, end=end,
                      fps=FPS, size=[1080, 1920], clip=clip.name, clip_sha256=sha(clip),
                      frames=ledger, runtime=runtime, visual_gate='NOT_REVIEWED',
                      highfive_effect_status=config['highfive'].get('evidence_status', 'CANDIDATE'))
        write(output / 'chunk.json', result)
        return result


def gaussian_reflect(values, sigma):
    """Same half-sample symmetric boundary convention used by mix5's Gaussian duck."""
    import numpy as np
    radius = int(4 * sigma + .5)
    positions = np.arange(-radius, radius + 1, dtype=np.float64)
    weights = np.exp(-.5 * (positions / sigma) ** 2)
    weights /= weights.sum()
    return np.convolve(np.pad(values, (radius, radius), mode='symmetric'), weights, mode='valid')


def remix_audio(request, output):
    import numpy as np
    from production.final_checks import read_pcm16, pcm_metrics
    config = request['audio']
    paths = {name: pinned_file(entry) for name, entry in config['stems'].items()}
    stems = {name: read_pcm16(path) for name, path in paths.items()}
    require(all(len(data) == SAMPLES for data in stems.values()),
            'Every audio stem must have exactly 1,198,000 stereo samples; no implicit trim/pad')
    arrays = {name: data.astype(np.float64) / 32768 for name, data in stems.items()}
    foley = arrays['foley'].copy()
    edits = []
    removals = config.get('foley_remove', [dict(frame=353, samples=7104), dict(frame=357, samples=7104)])
    for event in removals:
        start = (positive(event['frame'], 'Foley removal frame') - 1) * 2000
        length = positive(event['samples'], 'Foley removal samples')
        require(start + length <= SAMPLES, 'Foley removal exceeds the timeline')
        edits.append(dict(kind='remove_broom_cue', frame=event['frame'], samples=length,
                          removed_peak=float(np.max(np.abs(foley[start:start + length])))))
        foley[start:start + length] = 0
    shifts = config.get('foley_shift', [dict(from_frame=590, to_frame=589, samples=14304)])
    for event in shifts:
        first = (positive(event['from_frame'], 'Foley source frame') - 1) * 2000
        target = (positive(event['to_frame'], 'Foley target frame') - 1) * 2000
        length = positive(event['samples'], 'Foley shift samples')
        require(first + length <= SAMPLES and target + length <= SAMPLES, 'Foley shift exceeds timeline')
        sound = foley[first:first + length].copy()
        foley[first:first + length] = 0
        foley[target:target + length] += sound
        edits.append(dict(kind='retime_impact', **event))
    sfx = arrays['sfx'].copy()
    for region in config.get('sfx_gain_regions', []):
        a, b = region['frames']
        require(type(a) is int and type(b) is int and 1 <= a <= b <= COUNT, 'Invalid SFX gain region')
        gain = float(region['gain'])
        require(0 <= gain <= 1, 'SFX gain must be between zero and one')
        start, end = (a - 1) * 2000, b * 2000
        fade = min(int(region.get('fade_samples', 240)), (end - start) // 2)
        require(fade >= 0, 'Invalid SFX gain fade')
        weights = np.full(end - start, gain)
        if fade:
            weights[:fade] = np.linspace(1, gain, fade)
            weights[-fade:] = np.linspace(gain, 1, fade)
        sfx[start:end] *= weights[:, None]
        edits.append(dict(kind='explicit_base_sfx_gain', **region))
    voices = arrays['voices']
    loudness = gaussian_reflect(np.abs(voices).reshape(-1, 400, 2).mean((1, 2)), 9)
    duck = np.repeat(1 - .66 * np.clip(loudness * 9.3, 0, 1), 400)[:, None]
    def mix(foley_data, effects_data):
        combined = (arrays['score'] + effects_data + foley_data) * duck + voices * 1.035
        result = .692 * np.tanh(combined * 1.54)
        result[-7200:] *= np.linspace(1, 0, 7200)[:, None]
        return result
    result = mix(foley, sfx)
    pcm = (np.clip(result, -.999, .999) * 32767).astype('<i2')
    audio_dir = output / 'audio'
    audio_dir.mkdir(parents=True, exist_ok=True)
    destination = audio_dir / 'Dream-House-Mix.wav'
    with wave.open(str(destination), 'wb') as stream:
        stream.setnchannels(2); stream.setsampwidth(2); stream.setframerate(RATE)
        stream.writeframes(pcm.tobytes())
    report = dict(path=destination.relative_to(output).as_posix(), sha256=sha(destination),
                  sample_rate=RATE, samples=SAMPLES, duration_fraction=str(Fraction(SAMPLES, RATE)),
                  stems={name: dict(path=config['stems'][name]['path'], sha256=sha(path)) for name, path in paths.items()},
                  edits=edits, metrics=pcm_metrics(pcm), auditory_review='NOT_PERFORMED',
                  unresolved_cue_review=['Base sfx stem includes an editorial whoosh beginning at F0357 and generic montage noises near F0353; these were not called broom sounds or silently removed.'])
    if config.get('reference_mix'):
        original = read_pcm16(pinned_file(config['reference_mix']))
        require(len(original) == SAMPLES, 'Reference mix length differs')
        reconstructed = mix(arrays['foley'], arrays['sfx'])
        difference = reconstructed - original.astype(np.float64) / 32768
        report['baseline_reconstruction'] = dict(max_abs_difference=float(np.max(np.abs(difference))),
            rms_difference=float(np.sqrt(np.mean(difference * difference))),
            interpretation='Technical PCM comparison only; quantized stems cannot recover an earlier nonlinear mix bit-for-bit.')
    write(output / 'audio/cue_audit.json', report)
    return report


def join(request_path, selection_path, output):
    require(os.getenv('GITHUB_ACTIONS') == 'true', 'Production finishing and mux run on GitHub Actions')
    request = read(request_path)
    sources = validate_request(request)
    selection = read(selection_path)
    entries = selection['artifacts']
    require(isinstance(entries, list) and entries, 'Explicit finishing artifact IDs required')
    output.mkdir(parents=True, exist_ok=True)
    cache = output / 'chunk-sources'
    occupied, manifests = set(), []
    def fetch(entry):
        for key in ('artifact_id', 'run_id', 'run_attempt'):
            positive(entry[key], key)
        full_hash(entry['source_commit'], 'chunk source commit', 40)
        full_hash(entry['zip_sha256'], 'chunk artifact digest')
        return entry, artifact(entry, cache)
    require(len({e['artifact_id'] for e in entries}) == len(entries), 'Duplicate selected chunk artifact')
    with ThreadPoolExecutor(max_workers=4) as pool:
        prepared = list(pool.map(fetch, entries))
    for entry, folder in prepared:
        record = read(source_file(folder, 'chunk.json'))
        require(record['schema'] == 'dream-house.finish-chunk/v1', 'Not a native finish shard')
        require(record['source_commit'] == entry['source_commit'] and record['run_id'] == entry['run_id']
                and record['run_attempt'] == entry['run_attempt'], 'Chunk producer differs from explicit selection')
        a, b = record['start'], record['end']
        require((a, b) == (entry['start'], entry['end']) and 1 <= a <= b <= COUNT, 'Chunk range differs from selection')
        require(record['scope_sha256'] == finish_scope_sha256(request, a, b),
                'Chunk native inputs or active image operations differ from this request scope')
        require(record['visual_gate'] == 'NOT_REVIEWED', 'Native finish receipts cannot assert visual approval')
        require(record['fps'] == FPS and record['size'] == [1080, 1920], 'Chunk picture format differs')
        require([r['frame'] for r in record['frames']] == list(range(a, b + 1)), 'Chunk frame ledger is incomplete or unordered')
        for row in record['frames']:
            specification = request['frames'][row['frame'] - 1]
            expected = expected_bindings(specification, sources)
            require(row['input_bindings'] == expected, 'Chunk native bindings differ from request')
            active_fonts = frame_finish_specification(specification, request)['fonts']
            require(all(record['runtime']['fonts'][name] == digest for name, digest in active_fonts.items()),
                    'Chunk active font bytes differ from request')
            require(row['finish_dependency_sha256'] == finish_dependency(
                specification, expected, request, record['runtime']),
                'Chunk finishing dependency closure differs from request')
            full_hash(row['rgb_sha256'], 'graded RGB hash')
            full_hash(row['graded_png_sha256'], 'graded PNG hash')
        require(not occupied.intersection(range(a, b + 1)), 'Overlapping finish shards cannot overwrite each other')
        occupied.update(range(a, b + 1))
        clip = source_file(folder, record['clip'])
        require(sha(clip) == record['clip_sha256'], 'Lossless chunk bytes differ from receipt')
        manifests.append(dict(start=a, end=b, path=clip.relative_to(output).as_posix(),
                              sha256=record['clip_sha256'], artifact_id=entry['artifact_id'],
                              run_id=entry['run_id'], run_attempt=entry['run_attempt'],
                              source_commit=entry['source_commit'], request_sha256=record['request_sha256'],
                              picture_request_sha256=record['picture_request_sha256'], scope_sha256=record['scope_sha256'],
                              runtime=record['runtime'], frames=record['frames']))
    require(occupied == set(range(1, COUNT + 1)), 'Finish shard coverage is not exactly 599 frames')
    manifests.sort(key=lambda row: row['start'])
    ledger = [frame for chunk in manifests for frame in chunk['frames']]
    require([r['frame'] for r in ledger] == list(range(1, COUNT + 1)), 'Joined frame order differs')
    audio = remix_audio(request, output)
    lines = []
    for chunk in manifests:
        filename = str((output / chunk['path']).resolve()).replace("'", "'\\''")
        lines += [f"file '{filename}'", f"duration {(chunk['end'] - chunk['start'] + 1) / FPS:.12f}"]
    listing = output / 'concat.txt'
    listing.write_text('\n'.join(lines) + '\n')
    movie = output / 'DREAM_HOUSE_FINAL_CANDIDATE.mp4'
    encoding = request.get('encoding', {})
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(listing),
                    '-i', str(output / audio['path']), '-map', '0:v:0', '-map', '1:a:0',
                    '-vf', 'setpts=N/(24*TB)', '-r', '24', '-fps_mode', 'cfr', '-frames:v', str(COUNT),
                    '-c:v', 'libx264', '-preset', encoding.get('preset', 'medium'),
                    '-crf', str(encoding.get('crf', 14)), '-pix_fmt', 'yuv420p',
                    '-video_track_timescale', '12288', '-movie_timescale', '48000',
                    '-c:a', 'aac', '-b:a', encoding.get('audio_bitrate', '240k'), '-ar', str(RATE), '-ac', '2',
                    '-movflags', '+faststart', str(movie)], check=True)
    result = dict(schema='dream-house.finish-result/v1', request_id=request['id'], request_sha256=sha(request_path),
                  picture_request_sha256=picture_request_sha256(request), source_commit=os.environ['GITHUB_SHA'],
                  run_id=int(os.environ['GITHUB_RUN_ID']), run_attempt=int(os.environ['GITHUB_RUN_ATTEMPT']),
                  fps=FPS, frame_count=COUNT, size=[1080, 1920], frames=ledger, chunks=manifests,
                  audio=audio, video=dict(path=movie.name, sha256=sha(movie)),
                  visual_gate='NOT_REVIEWED', auditory_review='NOT_PERFORMED')
    write(output / 'finish_manifest.json', result)
    write(output / 'chunk_selection.json', selection)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('plan', 'render', 'join'):
        command = commands.add_parser(name)
        command.add_argument('--request', required=True)
        command.add_argument('--output', required=True, type=Path)
        if name == 'render':
            command.add_argument('--start', required=True, type=int)
            command.add_argument('--end', required=True, type=int)
        if name == 'join':
            command.add_argument('--selection', required=True)
    args = parser.parse_args()
    args.output = args.output.resolve()
    request_path = Path(args.request).resolve()
    if args.command == 'plan':
        result = plan(request_path, args.output)
    elif args.command == 'render':
        result = render(request_path, args.start, args.end, args.output)
    else:
        result = join(request_path, args.selection, args.output)
    print(json.dumps({key: result[key] for key in ('request_id', 'start', 'end', 'visual_gate') if key in result}))


if __name__ == '__main__':
    main()
