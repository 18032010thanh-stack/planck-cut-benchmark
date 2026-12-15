"""Explicit S16 R07 production admission; diagnostics and final QA stay separate.

This is called only by the existing production entry after its environment
activation. It binds the actual BS image review and all40 native geometry proof
to the reviewed implementation. It does not create an environment gate, alter
contact limits, or accept dense production motion before that render exists.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ADMISSION_RELATIVE = 'car_references/characters/S16_R07_PRODUCTION_ADMISSION_R08.json'
ADMISSION_ID = 'V01_S16_R07_BS_REVIEWED_CONTINUOUS_CONTACT_293_332'
SOURCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
DRAWING_ID = 'owner_s16_rear_seated_touch'
IMPLEMENTATION_PATHS = frozenset(
    'car_references/characters/'+name for name in (
        'production_r03.py','s16_r07_production_admission_r08.py',
        'seated_panel_articulation_r04.py','seated_wrist_cloth_r07.py',
        'owner_seated_r03.py','owner_seated_tracks_r03.py','OWNER_SEATED_SOURCE_TRACKS_R03.json'))
EVIDENCE = {
    'car_references/qa/s16_r07_admission/BS_S16_ACTUAL_NATIVE_CANARY_REVIEW.json':
        '6e773202098afdf65767ff0cc9e733832f9b2cdf558c1833ba3e595ed2b7c570',
    'car_references/qa/s16_r07_admission/R07_HOLD_ALL40_NATIVE_GEOMETRY_PROOF.json':
        '1ba150392ef1965ee7a88f28471121c995e4f0104b91e72178bf12df6c8f8a5a',
}


def _digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def _load(root):
    root=Path(root)
    path=root/ADMISSION_RELATIVE
    data=json.loads(path.read_text())
    if (data.get('schema')!='CAR_V01_S16_R07_PRODUCTION_ADMISSION_R08'
            or data.get('admission_id')!=ADMISSION_ID
            or data.get('status')!='ADMITTED_TO_NATIVE_PRODUCTION_MOTION_RENDER_NOT_FINAL_QA'
            or data.get('source_sha256')!=SOURCE_SHA256
            or data.get('frame_range')!=[293,332] or data.get('shot_id')!='V01_S16'
            or data.get('actor_id')!='owner' or data.get('drawing_id')!=DRAWING_ID
            or data.get('evidence_sha256')!=EVIDENCE
            or set(data.get('implementation_sha256',{}))!=IMPLEMENTATION_PATHS
            or data.get('full40_rendered_motion_pass') is not False
            or data.get('final_actor_film_pass') is not False):
        raise ValueError('S16 R07 production admission is missing, changed or outside reviewed scope')
    for name,digest in {**EVIDENCE,**data['implementation_sha256']}.items():
        relative=Path(name)
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('S16 admission paths must remain inside the repository')
        if hashlib.sha256((root/relative).read_bytes()).hexdigest()!=digest:
            raise ValueError('S16 reviewed evidence or implementation changed: '+name)
    review=json.loads((root/next(iter(EVIDENCE))).read_text())
    proof=json.loads((root/list(EVIDENCE)[1]).read_text())
    if (review.get('blocking_new_visual_defects_found')!=[]
            or review.get('new_BS_full_frame_pairs_actually_viewed')!=[293,294,308,310,317,331,332]
            or proof.get('requested_frames')!=list(range(293,333))
            or proof.get('all40_strict_geometry_pass') is not True
            or proof.get('errors')!=[]):
        raise ValueError('S16 admission no longer has its actual image and all40 geometry evidence')
    return data,hashlib.sha256(path.read_bytes()).hexdigest()


def authorize(gate, frame, shot_id, actor_id, drawing_id, source_sha256, option, *, root=ROOT):
    """Pure admission check using the existing independently verified ENV gate."""
    if (type(frame) is not int or not 293<=frame<=332 or shot_id!='V01_S16'
            or actor_id!='owner' or drawing_id!=DRAWING_ID or source_sha256!=SOURCE_SHA256):
        raise ValueError('S16 R07 activation is restricted to the reviewed source actor/interval')
    data,admission_sha=_load(root)
    if _digest(option)!=data['contact_recipe_sha256']:
        raise ValueError('S16 R07 contact recipe or thresholds changed after native review')
    from ..infra.character_activation import load_verified_activation
    if (not isinstance(gate,dict) or gate.get('mode')!='V01_CHARACTER_PRODUCTION'
            or gate.get('environment_gate')!='PASS'
            or gate.get('reference_sha256')!=SOURCE_SHA256):
        raise ValueError('S16 R07 cannot substitute a diagnostic flag for production activation')
    verified=load_verified_activation(root,{
        'stage':'actor_motion','frame_count':623,'frames':[frame],
        'character_activation':{'mode':gate['mode'],'gate_file':gate.get('environment_gate_file'),
                                'gate_id':gate.get('environment_gate_id')}})
    if verified!=gate:
        raise ValueError('S16 R07 activation differs from the independently verified environment gate')
    if (verified['environment_gate_id']!=data['environment_gate_id']
            or verified['environment_gate_sha256']!=data['environment_gate_sha256']):
        raise ValueError('S16 contact admission is bound to its reviewed environment base')
    return {'schema':'CAR_S16_R07_EXPLICIT_PRODUCTION_ACTIVATION_R08',
        'admission_id':ADMISSION_ID,'admission_sha256':admission_sha,'frame':frame,
        'shot_id':shot_id,'actor_id':actor_id,'drawing_id':drawing_id,
        'source_sha256':SOURCE_SHA256,'contact_recipe_sha256':_digest(option),
        'environment_activation':verified,'native_motion_pass':False,'final_actor_film_pass':False}


def attach(scene,drawing,spec,gate,frame,shot_id,actor_id):
    """Called by legitimate production construction, never a method still."""
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('S16 production admission is attached only in genuine GitHub Blender')
    if scene.frame_current!=frame or spec.get('placement_evidence',{}).get('frame')!=frame:
        raise ValueError('S16 scene and measured source frame differ')
    if (drawing.root.get('pose_diagnostic_only') or drawing.root.get('probe_only')
            or drawing.root.get('production_status')!='ACTOR_PRODUCTION_CANDIDATE_PENDING_QA'
            or drawing.root.get('character_activation_gate_id')!=gate.get('environment_gate_id')):
        raise ValueError('A diagnostic or unactivated drawing cannot be admitted to S16 production')
    option=spec['articulated_panel_contact']['readable_rigid_hand']['method_heel_support_r07']
    record=authorize(gate,frame,shot_id,actor_id,spec['drawing_id'],spec['source_sha256'],option)
    drawing.root['s16_r07_production_admission_json']=json.dumps(record,sort_keys=True)
    return record


def validate_drawing(drawing,frame,option):
    """Recheck explicit admission at the geometry and terminal-cloth entries."""
    if (drawing.root.get('pose_diagnostic_only') or drawing.root.get('probe_only')
            or drawing.root.get('production_status')!='ACTOR_PRODUCTION_CANDIDATE_PENDING_QA'):
        raise ValueError('S16 production geometry requires an actual production drawing')
    record=json.loads(drawing.root['s16_r07_production_admission_json'])
    expected=authorize(record['environment_activation'],frame,'V01_S16',
        drawing.root.get('actor_id'),drawing.root.get('drawing_id'),SOURCE_SHA256,option)
    if (record!=expected or drawing.root.get('character_activation_gate_id')
            !=record['environment_activation']['environment_gate_id']):
        raise ValueError('S16 production contact admission does not match this native drawing')
    return record
