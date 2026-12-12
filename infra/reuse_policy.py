"""Explicit, auditable exception to the default exact-source frame reuse rule.

This module never infers that a changed scene is safe to reuse. A root-approved
request must name one prior run/source, exact ranges, and a hashed dependency
proof. The proof binds the complete old/current dependency diff and declares the
affected timeline. Unknown changes, quality changes or undeclared frames fail.
"""
from pathlib import Path
import hashlib
import json
import re


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def variant_dependencies(source_hashes, variant):
    return {key:value for key,value in source_hashes.items()
            if key.startswith(variant+'/') or key.startswith('shared/')
            or key in ['infra/setup_blender.sh','infra/render_job.py']}


def scene_dependencies(source_hashes, request, variant):
    """Version2: scene/code dependencies, excluding post, fonts, reports and licenses.

    Downloaded model/image bytes are bound by the variant's own SHA-locked asset
    list. Newly authored data used by a builder must be declared in the request's
    additional_scene_dependencies when it is outside the explicit list below.
    """
    profile=request.get('dependency_profile','legacy_dual_v2')
    if profile=='foundation_v3':
        from foundation_v3 import dependencies_for_foundation
        return dependencies_for_foundation(source_hashes,request,variant)
    if profile!='legacy_dual_v2':
        raise ValueError('Unknown dependency_profile; do not fall back to a historical scene')
    builder=request.get('variant_config',{}).get(variant,{}).get('builder',variant+'/build.py')
    required=[builder,'shared/tools/asset_locks_'+variant+'.json',
              'shared/tools/prepare_assets.py','shared/tools/decode_glb.cjs',
              'shared/tools/vendor/meshopt_decoder.cjs','shared/tools/vendor/basis_transcoder.cjs',
              'shared/tools/vendor/basis_transcoder.wasm','shared/tools/render_profile.py',
              'shared/tools/blender_memory.py','infra/setup_blender.sh','infra/render_job.py']
    if variant=='V2':required+=['V2/make_face_texture.py','shared/reference_spec.json']
    additional=request.get('additional_scene_dependencies',{}).get(variant,[])
    assert isinstance(additional,list) and all(isinstance(x,str)for x in additional)
    required+=additional
    assert all(path in source_hashes for path in required), 'Missing declared scene dependency: '+str([p for p in required if p not in source_hashes])
    return {key:source_hashes[key]for key in sorted(set(required))}


def plan_dependencies(plan, variant):
    # Existing canary/foundation plans used the broader legacy definition.
    if 'variant_dependency_hashes' in plan:return plan['variant_dependency_hashes'][variant]
    return variant_dependencies(plan['source_hashes'],variant)


def quality(request, variant):
    result={key:request[key] for key in ['fps','width','height','samples']}
    result['variant_config']=request.get('variant_config',{}).get(variant,{})
    return result


def ranges_frames(ranges, maximum, allow_empty=False):
    assert isinstance(ranges,list) and (ranges or allow_empty), 'Explicit frame ranges are required'
    result=set();previous=0
    for item in ranges:
        assert isinstance(item,list) and len(item)==2, 'Use inclusive [first,last] ranges'
        first,last=item
        assert type(first) is int and type(last) is int and 1<=first<=last<=maximum, 'Invalid reuse frame range'
        assert first>previous, 'Ranges must be sorted and non-overlapping'
        result.update(range(first,last+1));previous=last
    return result


def _repo_path(value, root):
    path=Path(value)
    assert not path.is_absolute(), 'Dependency proof must use a repository-relative path'
    resolved=(root/path).resolve()
    resolved.relative_to(root.resolve())
    assert resolved.is_file(), f'Missing dependency proof: {value}'
    return resolved


def freeze_approvals(request, source_hashes, source_ids, root=Path('.'), dependency_hashes=None):
    """Validate current bindings before any GitHub render jobs are created."""
    approved=[];claimed={variant:set() for variant in request['variants']};prior_keys=set()
    entries=request.get('approved_reuse',[])
    assert isinstance(entries,list), 'approved_reuse must be an explicit list'
    for entry in entries:
        assert entry.get('approved') is True and entry.get('approved_by')=='root', 'Selective reuse requires explicit root approval'
        variant=entry['variant'];assert variant in request['variants']
        run_id=entry['prior_run_id'];assert type(run_id) is int and run_id>0
        source_id=entry['prior_source_id'];assert re.fullmatch('[a-f0-9]{64}',source_id)
        prior_key=(variant,run_id,source_id)
        assert prior_key not in prior_keys, 'Combine ranges for one prior source into one approval entry'
        prior_keys.add(prior_key)
        assert source_id!=source_ids[variant], 'Exact-source reuse uses reuse_run_ids, not a selective exception'
        frames=ranges_frames(entry['frame_ranges'],request['total_frames'])
        assert not claimed[variant].intersection(frames), 'Selective approvals overlap'
        claimed[variant].update(frames)
        assert len(entry.get('rationale','').strip())>=30, 'Write the concrete change and why these frames are unaffected'
        proof_path=_repo_path(entry['dependency_proof_path'],Path(root))
        proof_hash=digest(proof_path)
        assert proof_hash==entry.get('dependency_proof_sha256'), 'Dependency proof hash changed'
        proof=json.loads(proof_path.read_text())
        assert proof.get('schema')==1 and proof.get('variant')==variant
        assert proof.get('prior_run_id')==run_id and proof.get('prior_source_id')==source_id
        assert proof.get('current_source_id')==source_ids[variant], 'Proof does not bind the current variant source'
        current_dependencies=dependency_hashes[variant] if dependency_hashes is not None else variant_dependencies(source_hashes,variant)
        assert proof.get('current_dependency_hashes')==current_dependencies, 'Current scene dependencies differ from reviewed proof'
        assert proof.get('quality')==quality(request,variant), 'Render quality/config differs from reviewed proof'
        assert proof.get('unchanged_frame_ranges')==entry['frame_ranges']
        affected=ranges_frames(proof.get('affected_frame_ranges'),request['total_frames'],allow_empty=True)
        assert not frames.intersection(affected), 'An approved reuse range overlaps the declared changed component visibility'
        changes=proof.get('changed_dependency_files')
        assert isinstance(changes,list) and changes and changes==sorted(set(changes)), 'Declare the complete changed dependency file list'
        assert len(proof.get('dependency_evidence','').strip())>=60, 'Explain object visibility, material sharing, light/shadow and camera dependencies'
        assert len(proof.get('change_rationale','').strip())>=30
        include_auxiliary=entry.get('include_auxiliary',False)
        assert type(include_auxiliary) is bool
        if include_auxiliary:
            assert proof.get('auxiliary_passes_unchanged') is True
            assert len(proof.get('auxiliary_dependency_evidence','').strip())>=60
            assert not set(range(141,162)).intersection(affected), 'Changed dependencies affect the transition auxiliary passes'
        approved.append({**entry,'frames':sorted(frames),'dependency_proof_sha256':proof_hash,
                         'proof':proof,'include_auxiliary':include_auxiliary})
    return approved


def validate_prior_plan(approval, prior_plan, current_plan):
    """Check the downloaded prior plan, not just an unverified receipt claim."""
    variant=approval['variant'];proof=approval['proof']
    assert str(prior_plan.get('run_id'))==str(approval['prior_run_id']), 'Prior plan run does not match approval'
    assert prior_plan['variant_source_ids'].get(variant)==approval['prior_source_id'], 'Prior plan source does not match approval'
    assert quality(prior_plan['request'],variant)==quality(current_plan['request'],variant), 'Selective reuse cannot change dimensions, fps, samples or render configuration'
    old=plan_dependencies(prior_plan,variant)
    new=plan_dependencies(current_plan,variant)
    changed=sorted(key for key in old.keys()|new.keys() if old.get(key)!=new.get(key))
    assert changed==proof['changed_dependency_files'], 'Actual dependency diff contains unreviewed or missing changes'
    assert proof.get('prior_dependency_hashes')==old, 'Prior dependency snapshot differs from reviewed proof'
    return {'prior_run_id':approval['prior_run_id'],'prior_source_id':approval['prior_source_id'],
            'frame_ranges':approval['frame_ranges'],'dependency_proof_sha256':approval['dependency_proof_sha256'],
            'changed_dependency_files':changed,'rationale':approval['rationale'],
            'include_auxiliary':approval['include_auxiliary']}


def classify_receipt(receipt, variant, current_plan, validated_approvals):
    """Return allowed frame set and provenance; mismatched sources default to none."""
    request=current_plan['request']
    if receipt.get('variant')!=variant:return None
    if receipt.get('source_id')==current_plan['variant_source_ids'][variant]:
        for key in ['width','height','fps','samples']:
            assert receipt.get(key)==request[key], f'Current-source receipt quality mismatch: {key}'
        return {'mode':'EXACT_SOURCE','allowed_frames':set(range(1,request['total_frames']+1)),
                'allow_auxiliary':True,'approval':None}
    for approval in validated_approvals:
        if (approval['variant']==variant and str(receipt.get('run_id'))==str(approval['prior_run_id'])
                and receipt.get('source_id')==approval['prior_source_id']):
            for key in ['width','height','fps','samples']:
                assert receipt.get(key)==request[key], f'Selective receipt quality mismatch: {key}'
            return {'mode':'APPROVED_RANGE_REUSE','allowed_frames':set(approval['frames']),
                    'allow_auxiliary':approval.get('include_auxiliary',False),'approval':approval}
    return None
