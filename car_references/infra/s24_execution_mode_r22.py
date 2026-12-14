"""Pure admission and immutable native execution identity for S24 shared cores.

A fresh ordinary candidate and an explicit diagnostic run the same geometry
functions. Their authority is bound before mutation, never converted after
rendering. This module imports no Blender or numerical package.
"""
from __future__ import annotations

import hashlib
import json
import os
import re

SCHEMA = 'V01_S24_FRESH_NATIVE_EXECUTION_R22'
KEY = 's24_execution_mode_r22'
PROFILE_KEY = 's24_production_profile_r22_json'
DIAGNOSTIC = 'EXPLICIT_NATIVE_DIAGNOSTIC'
ORDINARY = 'FRESH_ORDINARY_CONTINUOUS_CANDIDATE'
STAGES = frozenset({'env_canary', 'env_motion', 'env_full',
                    'actor_canary', 'actor_motion', 'final'})


def sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def frame_value(frame):
    if type(frame) is not int or not 534 <= frame <= 622:
        raise ValueError('S24 execution requires an integer reference frame534..622')
    return frame


def schema(diagnostic_schema, mode):
    if mode not in (DIAGNOSTIC, ORDINARY):
        raise ValueError('Unknown S24 native execution mode')
    return (diagnostic_schema if mode == DIAGNOSTIC else
            diagnostic_schema.removesuffix('_DIAGNOSTIC') + '_ORDINARY_CANDIDATE_R22')


def enabled_for(request, frame, transition=None, shot_override=None):
    """Select ordinary S24; keep every explicit same-frame diagnostic separate."""
    if type(frame) is not int:
        raise ValueError('An ordinary native frame must be an integer')
    if not 534 <= frame <= 622:
        return False
    if not isinstance(request, dict):
        raise ValueError('S24 ordinary execution requires its native request')
    for key, values in request.items():
        if key.endswith('_diagnostic_frames') or key == 'component_probe_frames':
            if values is None:
                continue
            if (not isinstance(values, list) or any(type(f) is not int for f in values)
                    or len(values) != len(set(values))):
                raise ValueError('Malformed explicit diagnostic/probe frame selection')
            if frame in values:
                return False
    frames = request.get('frames')
    if (request.get('stage') not in STAGES or request.get('save_blend') is not True
            or request.get('frame_count') != 623 or request.get('fps', 24) != 24
            or not isinstance(frames, list) or any(type(f) is not int for f in frames)
            or frames != sorted(set(frames)) or frame not in frames
            or request.get('audit_mode') or request.get('native_shot_overrides')
            or transition is not None or shot_override is not None):
        raise ValueError('Ordinary S24 requires a saved same-frame V01 request without audit, override or transition')
    return True


def expected_stages(frame):
    frame_value(frame)
    return ['camera', 'atmosphere', 'other_debris'] + (['front'] if frame >= 587 else []) + (['wheel'] if frame >= 592 else [])


def producer():
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('S24 shared native cores execute only in GitHub Blender')
    values = {key: os.environ.get(env, '') for key, env in
              (('git_sha', 'GITHUB_SHA'), ('run_id', 'GITHUB_RUN_ID'),
               ('run_attempt', 'GITHUB_RUN_ATTEMPT'))}
    if (not re.fullmatch('[0-9a-f]{40}', values['git_sha'])
            or any(not re.fullmatch('[1-9][0-9]*', values[key]) for key in ('run_id', 'run_attempt'))):
        raise RuntimeError('S24 native execution lacks its actual GitHub producer identity')
    return values


def _store(scene, record):
    value = dict(record)
    value['record_sha256'] = sha(record)
    scene[KEY] = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def begin(scene, result, frame, mode, request=None):
    """Bind the mode on fresh same-frame world state, before any core mutates it."""
    frame_value(frame); schema('', mode)
    if (scene.get(KEY) or scene.get(PROFILE_KEY)
            or scene.get('s24_single_camera_r18_json') or scene.get('s24_metric_camera_r17_json')
            or scene.get('s24_atmosphere_r19') or scene.get('s24_other_debris_r19_json')
            or scene.get('pose_diagnostic_only') or result.get('pose_diagnostic_only')
            or result.get('actor_content_included') or result.get('characters_included')
            or scene.get('characters_included') or scene.get('actor_content_included')
            or scene.get('character_method_canary_json') or scene.get('character_production_json')
            or result.get('character_method_canary') or result.get('character_activation')
            or result.get('transition_component') is not None or scene.get('transition_component_shot_override') is not None
            or result.get('native_shot_override') is not None or result.get('shot_override') is not None
            or result.get('shot_id') != 'V01_S24' or result.get('frame') != frame
            or scene.get('shot_id') != 'V01_S24' or scene.get('reference_frame') != frame
            or any(value for key, value in result.items() if key.endswith('_native_diagnostic'))):
        raise RuntimeError('S24 mode can only bind a fresh ordinary same-frame environment before any actor or diagnostic')
    if mode == ORDINARY and not enabled_for(request, frame):
        raise RuntimeError('An explicit diagnostic cannot bind ordinary production mode')
    identity = {'schema': SCHEMA, 'execution_mode': mode, 'frame_zero_based': frame,
                'producer': producer(), 'source_reference_frame_count': 623,
                'request_stage': request['stage'] if mode == ORDINARY else 'env_canary',
                'request_id': request.get('request_id') if mode == ORDINARY else None,
                'request_payload_sha256': sha(request) if mode == ORDINARY else None,
                'fresh_native_scene_before_any_core': True,
                'historical_diagnostic_render_relabel_allowed': False}
    record = {'identity': identity, 'identity_sha256': sha(identity), 'completed_stages': []}
    _store(scene, record)
    return record


def require(scene, frame, mode=None, allow_unmarked_diagnostic=False):
    frame_value(frame)
    raw = scene.get(KEY)
    if not raw:
        raise RuntimeError('S24 shared core has no pre-bound native execution identity')
    record = json.loads(raw); digest = record.pop('record_sha256', None)
    identity = record.get('identity', {})
    actual_mode = identity.get('execution_mode')
    schema('', actual_mode)
    if (digest != sha(record) or record.get('identity_sha256') != sha(identity)
            or identity.get('schema') != SCHEMA or identity.get('frame_zero_based') != frame
            or identity.get('producer') != producer() or mode is not None and mode != actual_mode
            or identity.get('historical_diagnostic_render_relabel_allowed') is not False):
        raise RuntimeError('S24 native mode, frame, producer or immutable execution identity changed')
    if actual_mode == ORDINARY and scene.get('pose_diagnostic_only'):
        raise RuntimeError('A diagnostic scene cannot acquire ordinary authority')
    if actual_mode == DIAGNOSTIC and not allow_unmarked_diagnostic and scene.get('pose_diagnostic_only') is not True:
        raise RuntimeError('Explicit S24 diagnostic lost its assembly exclusion')
    rows = record.get('completed_stages')
    if (not isinstance(rows, list) or any(not isinstance(row, dict)
            or set(row) != {'stage', 'state_sha256'} or not re.fullmatch('[0-9a-f]{64}', row.get('state_sha256', '')) for row in rows)
            or len({row['stage'] for row in rows}) != len(rows)
            or any(row['stage'] not in expected_stages(frame) for row in rows)):
        raise RuntimeError('S24 native component chain is malformed')
    if actual_mode == ORDINARY and [row['stage'] for row in rows] != expected_stages(frame)[:len(rows)]:
        raise RuntimeError('Ordinary S24 native components executed out of order')
    return record


def complete(scene, frame, mode, stage, digest):
    record = require(scene, frame, mode, allow_unmarked_diagnostic=(stage == 'camera'))
    rows = record['completed_stages']
    expected = expected_stages(frame)
    if (stage not in expected or not re.fullmatch('[0-9a-f]{64}', digest)
            or any(row['stage'] == stage for row in rows)
            or mode == ORDINARY and (len(rows) >= len(expected) or expected[len(rows)] != stage)
            or stage != 'camera' and (not rows or rows[0]['stage'] != 'camera')):
        raise RuntimeError('S24 core is duplicate, out of scope or executed without its required camera')
    rows.append({'stage': stage, 'state_sha256': digest})
    _store(scene, record)


def state_fields(scene, frame, mode):
    record = require(scene, frame, mode, allow_unmarked_diagnostic=True)
    return {'execution_mode': mode, 'execution_identity_sha256': record['identity_sha256'],
            'ordinary_candidate_render_allowed': mode == ORDINARY,
            'native_visual_pass': False, 'native_motion_pass': False,
            'final_video_pass': False}


def verify_state(scene, frame, state, digest, stage, diagnostic_schema, mode=None):
    bound = require(scene, frame, mode)
    actual_mode = bound['identity']['execution_mode']
    if (state.get('schema') != schema(diagnostic_schema, actual_mode)
            or state.get('execution_mode') != actual_mode
            or state.get('execution_identity_sha256') != bound['identity_sha256']
            or state.get('ordinary_candidate_render_allowed') is not (actual_mode == ORDINARY)
            or state.get('native_visual_pass') is not False
            or state.get('native_motion_pass') is not False or state.get('final_video_pass') is not False
            or any(state[key] is not (actual_mode == DIAGNOSTIC)
                   for key in ('diagnostic_only', 'pose_diagnostic_only') if key in state)
            or 'ordinary_activation' in state and state['ordinary_activation'] is not (actual_mode == ORDINARY)
            or {'stage': stage, 'state_sha256': digest} not in bound['completed_stages']):
        raise RuntimeError('S24 saved component changed its pre-bound mode, source stage or quality authority')
    return actual_mode
