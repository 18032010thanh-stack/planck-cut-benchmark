"""Bind actor production to a reviewed, unchanged V01 environment.

This validates recorded evidence and source identity. It does not perform
visual review or manufacture an environment acceptance decision.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

ACTOR_STAGES = frozenset({'actor_canary', 'actor_motion', 'final'})
MODE = 'V01_CHARACTER_PRODUCTION'
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_declaration(request):
    declaration = request.get('character_activation')
    if request.get('stage') not in ACTOR_STAGES:
        if declaration is not None:
            raise ValueError('Environment requests cannot activate production actors')
        return None
    if not isinstance(declaration, dict) or set(declaration) != {'mode', 'gate_file', 'gate_id'}:
        raise ValueError('Actor production needs its explicit environment gate declaration')
    if declaration['mode'] != MODE:
        raise ValueError('Unknown character production mode')
    if not isinstance(declaration['gate_id'], str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}', declaration['gate_id']):
        raise ValueError('Environment gate ID is invalid')
    if not isinstance(declaration['gate_file'], str):
        raise ValueError('Environment gate path must be a string')
    relative = Path(declaration['gate_file'])
    if (relative.is_absolute() or '..' in relative.parts or relative.suffix != '.json'
            or relative.parts[:2] != ('car_references', 'qa')):
        raise ValueError('Environment gate must be a repository QA JSON file')
    if request.get('frame_count') != 623 or request['frames'][-1] >= 623:
        raise ValueError('This actor pipeline is bound to the 623-frame V01 source')
    if request.get('audit_mode') or request.get('native_shot_overrides'):
        raise ValueError('Actor production cannot substitute an audit or shot-override build')
    if any(request.get(key) for key in request if key.endswith('_diagnostic_frames')):
        raise ValueError('Research-only diagnostics cannot be activated as production actors')
    if request['stage'] == 'final' and (request.get('width'), request.get('height')) != (1080, 1920):
        raise ValueError('V01 final frames must be native1080x1920')
    if request['stage'] == 'actor_canary' and request.get('save_blend') is not True:
        raise ValueError('Actor canaries require an actual packed/reopened scene')
    return dict(declaration)


def environment_dependency_paths(root):
    root = Path(root)
    paths = set()
    for subdirectory in ('car_references/video01', 'car_references/infra'):
        paths.update(p for p in (root/subdirectory).rglob('*.py') if '__pycache__' not in p.parts)
    paths.update(root/relative for relative in (
        'car_references/assets/manifest.json', 'shared/tools/render_profile.py',
        'car_references/spec/VIDEO_01_SHOTS.json'))
    return sorted(paths)


def load_verified_activation(root, request):
    declaration = validate_declaration(request)
    if declaration is None:
        return None
    root = Path(root).resolve()
    path = (root/declaration['gate_file']).resolve()
    if not path.is_relative_to(root/'car_references/qa') or not path.is_file():
        raise ValueError('The declared environment acceptance record is unavailable')
    gate = json.loads(path.read_text())
    if (gate.get('schema') != 'CAR_V01_ENVIRONMENT_GATE_V1'
            or gate.get('gate_id') != declaration['gate_id']
            or gate.get('status') != 'V01_ENVIRONMENT_PASS'
            or gate.get('reference_sha256') != REFERENCE_SHA256
            or gate.get('frame_range') != [0, 622]
            or gate.get('fps') != 24
            or gate.get('blocking_issues') != []):
        raise ValueError('Environment gate is incomplete, failed or bound to another source')
    reviews = gate.get('qa_rounds', [])
    expected = {'image', 'motion_contact', 'complete_sequence'}
    if (not isinstance(reviews, list) or len(reviews) != 3
            or {r.get('scope') for r in reviews if isinstance(r, dict)} != expected
            or any(r.get('status') != 'PASS' or not r.get('evidence') for r in reviews)):
        raise ValueError('Environment gate lacks the three recorded actual review scopes')
    # A source revision may be reviewed for only part of the timeline.  Such
    # a record must never activate actors in another, still-open scene.
    # Legacy full-timeline records retain their existing semantics.
    ranges = gate.get('reviewed_frame_ranges')
    if ranges is not None:
        allowed = set()
        previous_end = -1
        if not isinstance(ranges, list) or not ranges:
            raise ValueError('Scoped environment acceptance needs explicit frame ranges')
        for interval in ranges:
            if (not isinstance(interval, list) or len(interval) != 2
                    or any(type(v) is not int for v in interval)
                    or not 0 <= interval[0] <= interval[1] <= 622
                    or interval[0] <= previous_end):
                raise ValueError('Environment review ranges must be ordered and disjoint')
            allowed.update(range(interval[0], interval[1] + 1))
            previous_end = interval[1]
        if not set(request['frames']).issubset(allowed):
            raise ValueError('Requested actor frames exceed the actually reviewed environment scope')
    actual = {str(p.relative_to(root)): digest(p) for p in environment_dependency_paths(root)}
    if gate.get('environment_source_hashes') != actual:
        raise ValueError('Environment changed after its recorded acceptance; review the affected scope')
    if not gate.get('native_frame_manifest_sha256') or not re.fullmatch(
            r'[0-9a-f]{64}', gate['native_frame_manifest_sha256']):
        raise ValueError('Environment gate has no bound native frame manifest')
    return {'mode': MODE, 'environment_gate': 'PASS',
            'environment_gate_id': gate['gate_id'],
            'environment_gate_file': declaration['gate_file'],
            'environment_gate_sha256': digest(path),
            'reference_sha256': REFERENCE_SHA256,
            'validated_environment_dependencies': len(actual),
            'acceptance_origin': 'RECORDED_ACTUAL_REVIEW_NOT_INFERRED_FROM_RENDER_SUCCESS'}


def verify_frame_actor_record(record, activation, frame):
    """Require the actor builder's concrete coverage for this exact frame."""
    if not isinstance(record, dict) or record.get('actor_stage_processed') is not True:
        raise ValueError('Actor stage produced no explicit actor coverage receipt')
    if record.get('frame') != frame or record.get('environment_gate_id') != activation['environment_gate_id']:
        raise ValueError('Actor receipt frame or environment gate does not match')
    if record.get('pose_diagnostic_only'):
        raise ValueError('A research pose cannot masquerade as production coverage')
    if (record.get('schema') != 'CAR_V01_ACTOR_PRODUCTION_R03'
            or not isinstance(record.get('actors'), list)
            or not isinstance(record.get('actor_content_included'), bool)):
        raise ValueError('Actor coverage has an invalid schema or presence declaration')
    coverage = record.get('visible_coverage', {})
    if (coverage.get('expected_actor_roles') != len(record['actors'])
            or coverage.get('built_actor_roles') != len(record['actors'])
            or coverage.get('all_required_drawings_and_bindings_built') is not True):
        raise ValueError('The complete observed actor-role coverage was not built')
    if bool(record.get('actors')) != record.get('actor_content_included'):
        raise ValueError('Actor presence flag differs from the actual built actor list')
    if not record.get('actors') and not record.get('intentional_actor_absence'):
        raise ValueError('An empty actor frame needs an observed absence declaration')
    # S02: the source cabin is occluded in every frame15–35; this is an
    # observed visibility declaration, not an inference that the driver left.
    absent_frames = (set(range(15,36))
                     | {186,187,201,202,203,218,233,247,248,262,263,277,278,291,292,333,334}
                     | set(range(188,201)) | set(range(335,358)) | set(range(388,393)))
    if record.get('intentional_actor_absence') and (frame not in absent_frames or not record.get('absence_reason')):
        raise ValueError('Actor absence is not in the observed source intervals')
    if record.get('intentional_actor_absence') and 388 <= frame <= 392:
        if (record.get('shot_id') != 'V01_S18'
                or record.get('absence_reason') != 'SOURCE_HAND_FULLY_OCCLUDED_BY_OPAQUE_CURRENCY_WHITE_EDIT'):
            raise ValueError('The observed white-edit absence needs its exact source scope')
    return record


def verify_assembly_actor_mode(plan, kind=None):
    """Keep environment videos and final actor videos distinguishable.

    Assembly checks immutable render-plan evidence, not the current checkout's
    potentially newer files. The runner already checked the concrete gate.
    """
    request = plan['request']
    declaration = validate_declaration(request)
    activation = plan.get('character_activation')
    if declaration is None:
        if activation is not None:
            raise ValueError('Environment plan unexpectedly contains actor activation')
    elif (not isinstance(activation, dict) or activation.get('mode') != MODE
          or activation.get('environment_gate') != 'PASS'
          or activation.get('environment_gate_id') != declaration['gate_id']
          or activation.get('environment_gate_file') != declaration['gate_file']
          or not isinstance(activation.get('environment_gate_sha256'), str)
          or not re.fullmatch(r'[0-9a-f]{64}', activation['environment_gate_sha256'])):
        raise ValueError('Actor plan has no verified, source-bound environment activation')
    if kind == 'final' and (request.get('stage') != 'final' or activation is None):
        raise ValueError('Final assembly requires native final-stage actor frames')
    if kind == 'environment' and activation is not None:
        raise ValueError('Actor frames cannot be labelled an environment-only video')
    return activation


def verify_assembly_frame_actor(entry, activation, frame):
    record = entry.get('character_production')
    if activation is None:
        if record is not None or entry.get('actor_stage_processed') or entry.get('actor_content_included'):
            raise ValueError('Environment frame unexpectedly contains production actors')
    else:
        verify_frame_actor_record(record, activation, frame)
        if (entry.get('actor_stage_processed') is not True
                or entry.get('actor_content_included') != record['actor_content_included']):
            raise ValueError('Frame summary differs from its actual actor coverage receipt')
