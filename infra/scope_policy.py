"""Enforce the user's active V2-only foundation scope for newly planned renders."""
import hashlib
import json
import re
from pathlib import Path


def validate_production_scope(request, scope_path=Path('shared/production_scope.json'), operation='render'):
    if operation in {'read_only_archive', 'read_only_assembly'}:
        return {'mode': operation, 'new_render_jobs_authorized': False}
    if operation != 'render':
        raise ValueError('Unknown operation; archive labels cannot authorize render jobs')
    path = Path(scope_path)
    if not path.is_file():
        raise ValueError('Active production scope file is missing; refuse to infer historical dual-render authorization')
    scope = json.loads(path.read_text())
    active = scope['active_variants']
    if active != ['V2'] or scope.get('archived_variants') != ['V1']:
        raise ValueError('This policy implements the current single-V2 user instruction; update policy deliberately if scope changes')
    if request.get('variants') != ['V2']:
        raise ValueError('V1 is archived. New render requests must contain only V2; old dual manifests are historical evidence.')
    decision = {'scope_file': str(path), 'scope_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                'active_variants': active, 'custom_geometry_allowed': bool(scope.get('custom_geometry_allowed')),
                'new_render_jobs_authorized': True}
    if type(scope.get('foundation_stage_only')) is not bool:
        raise ValueError('Foundation phase must be explicitly true or false')
    if scope['foundation_stage_only'] or request.get('stage') == 'probe':
        if request.get('stage') != 'probe':
            raise ValueError('Foundation overhaul is active: full preview/final requests are blocked until the visual phase gate changes')
        if scope['foundation_stage_only'] and request.get('dependency_profile') != 'foundation_v3':
            raise ValueError('The rejected foundation is archived: new foundation probes require dependency_profile foundation_v3')
        frames = request.get('frames')
        maximum = scope['maximum_foundation_frames_per_request']
        if type(maximum) is not int or not 1 <= maximum <= 48:
            raise ValueError('Foundation frame budget must remain bounded to1..48')
        if not isinstance(frames, list) or not frames or len(set(frames)) > maximum:
            raise ValueError(f'Foundation request needs an explicit bounded frame list, at most{maximum} unique frames')
        if any(type(frame) is not int or not 1 <= frame <= request['total_frames'] for frame in frames):
            raise ValueError('Foundation probe frame lies outside the declared source timeline')
        if len(request.get('foundation_scope', '').strip()) < 30:
            raise ValueError('Describe the concrete character, camera, layout, car or motion question in foundation_scope')
        targets = request.get('evidence_targets')
        if not isinstance(targets, list) or not targets or any(not isinstance(t, str) or len(t.strip()) < 5 for t in targets):
            raise ValueError('Specify the actual visual/motion evidence targets for this bounded probe')
        decision.update({'mode': 'V2_FOUNDATION_PROBE', 'frame_count': len(set(frames)),
                         'foundation_scope': request['foundation_scope'], 'evidence_targets': targets})
        return decision
    if scope.get('foundation_stage_only') is not False:
        raise ValueError('Foundation phase must be explicitly true or false')
    gate_path = Path(scope['foundation_visual_gate_path'])
    gate = json.loads(gate_path.read_text())
    entry = gate['V2']
    if entry.get('graphics') != 'PASS' or entry.get('motion') != 'PASS' or not entry.get('evidence'):
        raise ValueError('Full production needs actual passing V2 graphics and motion evidence, not a phase toggle alone')
    source_id = entry.get('source_id')
    if not isinstance(source_id, str) or not re.fullmatch(r'[a-f0-9]{64}', source_id):
        raise ValueError('Passing foundation evidence must bind the current V2 variant source ID')
    decision.update({'mode': 'V2_AFTER_FOUNDATION_GATE', 'gate_path': str(gate_path),
                     'gate_sha256': hashlib.sha256(gate_path.read_bytes()).hexdigest(),
                     'required_source_ids': {'V2': source_id}})
    return decision


def validate_scope_source_bindings(decision, source_ids):
    for variant, required in decision.get('required_source_ids', {}).items():
        if source_ids.get(variant) != required:
            raise ValueError('Visual gate belongs to a different scene/source revision; do not carry approval forward silently')
