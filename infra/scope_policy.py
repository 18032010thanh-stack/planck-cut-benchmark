"""Enforce the user's active V2-only foundation scope for newly planned renders."""
import hashlib
import json
import re
from pathlib import Path


def partition_frames(ranges, total):
    if not isinstance(ranges, list) or not ranges:
        raise ValueError('Production partitions require explicit inclusive ranges')
    frames = set()
    previous = 0
    for item in ranges:
        if (not isinstance(item, list) or len(item) != 2
                or any(type(value) is not int for value in item)):
            raise ValueError('Invalid production partition range')
        first, last = item
        if not previous < first <= last <= total:
            raise ValueError('Partition ranges must be ordered, bounded and disjoint')
        frames.update(range(first, last + 1))
        previous = last
    return frames


def validate_partition(request, scope, decision):
    partition = request.get('production_partition')
    if partition is None:
        return None
    if not isinstance(partition, dict):
        raise ValueError('production_partition must be an explicit object')
    if (request.get('stage') != 'preview'
            or request.get('dependency_profile') != 'foundation_v3'
            or [request.get(k) for k in ('total_frames', 'fps', 'width', 'height', 'samples')]
               != [599, 24, 1080, 1920, 32]):
        raise ValueError('Partition production retains the exact native599/24/1080x1920/32 profile')
    identifier = partition.get('id')
    authorization = scope.get('production_partitions', {}).get(identifier, {})
    if authorization.get('authorized') is not True:
        raise ValueError('This production partition has no explicit current authorization')
    if len(authorization.get('user_instruction', '').strip()) < 60:
        raise ValueError('Record the concrete user instruction authorizing independent production')
    for key in ('frame_ranges', 'pending_frame_ranges'):
        if partition.get(key) != authorization.get(key):
            raise ValueError('Partition coverage differs from the reviewed authorized scope')
    ready = partition_frames(partition['frame_ranges'], request['total_frames'])
    pending = partition_frames(partition['pending_frame_ranges'], request['total_frames'])
    if ready & pending or ready | pending != set(range(1, request['total_frames'] + 1)):
        raise ValueError('Ready and pending partitions must cover599 exactly once')
    if request.get('frames') != sorted(ready):
        raise ValueError('Explicit requested frames must equal the authorized ready partition')
    source_id = authorization.get('source_id')
    if not isinstance(source_id, str) or not re.fullmatch('[a-f0-9]{64}', source_id):
        raise ValueError('Partition authorization must bind one native scene source')
    evidence = authorization.get('evidence', [])
    if not evidence:
        raise ValueError('A production partition requires actual evidence references')
    for item in evidence:
        path = Path(item['path'])
        if path.is_absolute() or '..' in path.parts or not path.is_file():
            raise ValueError('Partition evidence must be a present repository file')
        if hashlib.sha256(path.read_bytes()).hexdigest() != item.get('sha256'):
            raise ValueError('Partition evidence changed after review')
    decision.update({'mode': 'V2_PARTITIONED_PRODUCTION', 'partition_id': identifier,
                     'frame_count': len(ready), 'pending_frame_count': len(pending),
                     'frame_ranges': partition['frame_ranges'],
                     'pending_frame_ranges': partition['pending_frame_ranges'],
                     'global_final_video_ready': False,
                     'required_source_ids': {'V2': source_id}, 'evidence': evidence})
    return decision


def validate_full_candidate(request, scope, decision):
    candidate = request.get('full_candidate')
    if candidate is None:
        return None
    if not isinstance(candidate, dict) or request.get('production_partition'):
        raise ValueError('A full candidate is distinct from a partial production partition')
    if (request.get('stage') != 'preview'
            or request.get('dependency_profile') != 'foundation_v3'
            or [request.get(k) for k in ('total_frames', 'fps', 'width', 'height', 'samples')]
               != [599, 24, 1080, 1920, 32]):
        raise ValueError('Full candidate production retains the exact native599/24/1080x1920/32 profile')
    identifier = candidate.get('id')
    authorization = scope.get('full_candidate_authorizations', {}).get(identifier, {})
    if authorization.get('authorized') is not True:
        raise ValueError('This full candidate lacks explicit current user authorization')
    if len(authorization.get('user_instruction', '').strip()) < 60:
        raise ValueError('Record the latest instruction authorizing full candidate production')
    for key in ('new_frame_ranges', 'reused_frame_ranges'):
        if candidate.get(key) != authorization.get(key):
            raise ValueError('Candidate coverage differs from the authorized production split')
    new = partition_frames(candidate['new_frame_ranges'], request['total_frames'])
    reused = partition_frames(candidate['reused_frame_ranges'], request['total_frames'])
    whole = set(range(1, request['total_frames'] + 1))
    if new & reused or new | reused != whole:
        raise ValueError('New and reused candidate coverage must form all599 frames exactly once')
    if request.get('frames') != sorted(whole) or request.get('render_frames', {}).get('V2') != sorted(new):
        raise ValueError('Full candidate must request599 and render exactly the authorized corrective scope')
    approved_ranges = set()
    for entry in request.get('approved_reuse', []):
        approved_ranges.update(partition_frames(entry['frame_ranges'], request['total_frames']))
    if approved_ranges != reused or request.get('reuse_run_ids', []):
        raise ValueError('Candidate reuse must name the exact reviewed leaf-origin frame ranges')
    if candidate.get('final_qa_status') != 'PENDING_THREE_ROUNDS':
        raise ValueError('Producing the candidate cannot grant visual/audio/final PASS')
    source_id = authorization.get('source_id')
    if not isinstance(source_id, str) or not re.fullmatch('[a-f0-9]{64}', source_id):
        raise ValueError('Full candidate authorization must bind the frozen native scene')
    evidence = authorization.get('evidence', [])
    if not evidence:
        raise ValueError('Full candidate requires current source/native and reviewed prior evidence')
    for item in evidence:
        path = Path(item['path'])
        if path.is_absolute() or '..' in path.parts or not path.is_file():
            raise ValueError('Candidate evidence must be a present repository file')
        if hashlib.sha256(path.read_bytes()).hexdigest() != item.get('sha256'):
            raise ValueError('Candidate evidence changed after review')
    decision.update({'mode': 'V2_FULL_CANDIDATE_PRODUCTION', 'candidate_id': identifier,
                     'frame_count': 599, 'new_frame_count': len(new),
                     'reused_frame_count': len(reused), 'global_final_video_ready': False,
                     'final_qa_status': 'PENDING_THREE_ROUNDS',
                     'required_source_ids': {'V2': source_id}, 'evidence': evidence})
    return decision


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
    candidate_decision = validate_full_candidate(request, scope, decision)
    if candidate_decision is not None:
        return candidate_decision
    partition_decision = validate_partition(request, scope, decision)
    if partition_decision is not None:
        return partition_decision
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
