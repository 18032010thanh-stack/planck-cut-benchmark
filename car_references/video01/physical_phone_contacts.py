"""Hidden contact metadata for the separate S03/S05 physical-phone candidate.

No visible geometry, material, camera or light is changed. Existing canonical
world Empty aliases retain their object identities. S05's photo_crouch alias
becomes the actual visible nearer-sole floor guide, not an inferred pelvis.
Only the measured69 structural sample is bound in S03; partially occluded
earlier heel/sole contacts remain explicitly unresolved.
"""
import json
import math

from .physical_phone import PHONE_UNIFORM_SCALE, _linear_sample
from .physical_phone_pose_data import (
    S05_SOLE_KEYS, S05_SOLE_SOURCE_PIXELS, S03_F69_ENVELOPE,
    S05_F101_ENVELOPE,
)

SCHEMA = 'V01_PHYSICAL_PHONE_CONTACT_CANDIDATE_R02'
STATUS = 'NATIVE_PROP_SURFACE_CANDIDATE_PENDING_CHARACTER_POSE_CONTACT_QA'


def _hidden_world_guide(extras, key, position, interval, role, provenance):
    import bpy
    existing = extras.get(key)
    created = existing is None
    if existing is None:
        existing = bpy.data.objects.new('V01_INTERACTION_'+key, None)
        bpy.context.scene.collection.objects.link(existing)
        existing.empty_display_type = 'PLAIN_AXES'
        existing.empty_display_size = .025
        existing.hide_render = True
        extras[key] = existing
    if existing.type != 'EMPTY' or existing.parent is not None or existing.children:
        raise RuntimeError('Physical-phone guide is not an independent world-space leaf Empty: '+key)
    before = list(existing.location)
    existing.location = position
    existing.hide_render = True
    existing['interaction_id'] = key
    existing['object_id'] = key
    existing['coordinate_space'] = 'world'
    existing['coordinate_system'] = 'WORLD_Z_UP_METRES'
    existing['reference_frame_start'], existing['reference_frame_end'] = interval
    existing['role'] = role
    existing['contact_inference'] = provenance
    existing['calibration_status'] = STATUS
    existing['status'] = STATUS
    return {'interaction_id': key, 'object_name': existing.name, 'object_identity_preserved': not created,
            'created_hidden_guide': created,
            'before_world_xyz_m': before, 'after_world_xyz_m': list(position),
            'frame_range': list(interval), 'role': role, 'basis': provenance, 'status': STATUS}


def bind_physical_phone_contacts(frame, shot, phone, extras):
    """Call after old canonical extras exist, before export/interaction registry.

    New phone anchors are added to ``extras``. No old scene builder is invoked.
    S04/S06 remain the coupled bundle's responsibility and are returned no-op.
    """
    import bpy
    if shot not in (3, 5) or phone.get('root') is None:
        return {'schema': SCHEMA, 'applied': False, 'frame_zero_based': int(frame),
                'shot': shot, 'reason': 'Only observed S03/S05 physical-phone frames are owned here'}
    root = phone['root']
    if (root.parent is not None or any(abs(x-PHONE_UNIFORM_SCALE) > 1e-6 for x in root.scale)
            or phone['diagnostics'].get('source_metric_applied_once') is not True):
        raise RuntimeError('Contact binding requires the unscaled-again world20cm phone')
    # These snapshots are cheap: this function only changes hidden EMPTY
    # objects. References/matrices on all existing non-Empty objects must stay.
    bpy.context.view_layer.update()
    protected = {ob.as_pointer(): (ob.name, ob.data.as_pointer() if ob.data else None,
                                   tuple(value for row in ob.matrix_world for value in row),
                                   bool(ob.hide_render))
                 for ob in bpy.context.scene.objects if ob.type != 'EMPTY'}
    extras.update(phone['anchors'])
    changes = []
    pending = []
    if shot == 5:
        floor = _linear_sample(S05_SOLE_KEYS, frame)
        if abs(floor[2]) > 1e-12:
            raise RuntimeError('Observed S05 floor guide must remain on Z0')
        changes.append(_hidden_world_guide(
            extras, 'photo_crouch', floor, (95, 107),
            'Visible nearer shoe outer-sole support guide; this legacy root alias is NOT pelvis',
            'Source95/96/101/107 lower dark sole-edge pixels projected onto actual horizontal Z0 floor; shoe anatomy/ground support still requires pose QA'))
        # Additional semantic alias preserves the original canonical object.
        extras['owner_s05_visible_sole'] = extras['photo_crouch']
        if frame == 101:
            for key in ('knee', 'hip', 'shoulder', 'elbow', 'head_top'):
                changes.append(_hidden_world_guide(
                    extras, 'owner_s05_reference_'+key,
                    S05_F101_ENVELOPE['points_world_m'][key], (101, 101),
                    'F101 observed2D '+key+' at inferred feasible structural depth; reference sample only',
                    'Frozen20cm feasible envelope; not a final skeleton or approved contact. Sole has separately improved outer-edge measurement; other joints are not translated with phone motion.'))
        pending += [
            'F101 structural sample remains a feasible inferred envelope; recheck limb pose against updated exact outer-sole support during character staging',
            'Thumb and edge anchors are native surface candidates, not a solved anatomical hand',
            'No camera-space actor translation is derived from the fast95→96 phone lowering',
        ]
    elif frame == 69:
        points = S03_F69_ENVELOPE['points_world_m']
        changes.append(_hidden_world_guide(
            extras, 'front_bumper_owner_path', points['foot'], (69, 69),
            'Visible F69 shoe-floor support guide outside the native car nose',
            'Source pixel720,1450 projected onto actual Z0; exact shoe silhouette/ground contact remains pose QA'))
        changes.append(_hidden_world_guide(
            extras, 'owner_s03_head_guide', points['head_top'], (69, 69),
            'Observed F69 head-top ray at inferred bent-step body depth',
            'Coupled20cm hand/foot envelope; height1.59053 is this bent-step sample, not a universal character height'))
        for key in ('knee', 'hip', 'shoulder', 'elbow'):
            changes.append(_hidden_world_guide(
                extras, 'owner_s03_reference_'+key, points[key], (69, 69),
                'Observed F69 '+key+' ray at inferred feasible structural depth',
                'Numeric structural candidate only; no character drawing, anatomical approval or collision pass'))
    else:
        pending += [
            'F63/F66 shoe toe is visible but heel/lowest sole is partly hidden by the splitter; exact support is not established',
            'Earlier S03 legacy head/floor guides remain inferred and are not silently certified by the corrected phone scale',
        ]

    bpy.context.view_layer.update()
    after = {ob.as_pointer(): (ob.name, ob.data.as_pointer() if ob.data else None,
                               tuple(value for row in ob.matrix_world for value in row),
                               bool(ob.hide_render))
             for ob in bpy.context.scene.objects if ob.type != 'EMPTY'}
    if protected != after:
        raise RuntimeError('Hidden phone-contact binding altered a non-Empty scene object')
    result = {'schema': SCHEMA, 'applied': True, 'frame_zero_based': int(frame),
              'shot': shot, 'source_phone_root': root.name,
              'physical_phone_height_m': .20, 'canonical_aliases_preserved': True,
              'render_objects_cameras_material_bindings_and_transforms_unchanged': True,
              'updated_hidden_guides': changes,
              'physical_surface_anchor_ids': sorted(phone['anchors']),
              'observed_S05_sole_pixel_keys': list(S05_SOLE_SOURCE_PIXELS) if shot == 5 else None,
              'unresolved': pending,
              'expected_pose': ('Standing/walking owner around nose; measured bent-step69 sample'
                                if shot == 3 else 'Crouching owner with front camera screen; nearest hand/thumb in front of phone glass'),
              'occlusion': ('Phone rear/front side follows actual source pose; near fingers over case, far fingers behind; hood/splitter may occlude body and feet'
                            if shot == 3 else 'Near thumb over lower screen; phone case can occlude far fingers; actor body remains in front/left of car'),
              'quality_pass': False, 'status': STATUS}
    bpy.context.scene['physical_phone_contact_diagnostics_json'] = json.dumps(result, sort_keys=True)
    return result
