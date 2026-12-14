"""One final physical-contact owner for four bounded S12 work exposures.

The underlying held drawing/view remains owned by work_views. This adapter runs
after that retarget, corrects actual apparatus contacts and two shot-specific
body problems, then calls the original native 2D draw once.
"""
import copy
import warehouse, work_views
import meshink as m
from mathutils import Vector as V

VERSION = 's12-visible-machine-contacts-01-candidate'
GROUPS = (((298, 299), 'engine'), ((312, 314), 'rear_crouch'),
          ((320, 321), 'cabinet'), ((322, 324), 'pipe'))
CHANGED_FRAMES = tuple(frame for interval, _ in GROUPS
                       for frame in range(interval[0], interval[1]+1))
PIPE_LATERAL_METRES = -.09


def _group(frame):
    return next((row for row in GROUPS if row[0][0] <= frame <= row[0][1]), None)


def _contacts(pose, target, pixels, indices):
    records = []
    for index, pixel in zip(indices, pixels):
        point, evidence = work_views._surface_pixel(target, pixel)
        pose['grips'][index] = point
        pose.setdefault('contact_targets', {})[str(index)] = evidence['object']
        # These ray coordinates select a real native surface.  A selection
        # is not automatically a measured source-pixel correspondence.
        evidence['native_binding_ray_pixel'] = evidence.pop('reference_pixel')
        evidence['inference'] = 'physical near-surface binding; source view and uncertainty reported separately'
        evidence['hand'] = index
        records.append(evidence)
    pose.setdefault('contact_evidence', {})['corrected_machine_palms'] = records
    return records


# Shot-specific candidates. These are held S12 repairs, not new general templates.
HELD_BODY_REVISION = 's12-five-held-body-repairs-01-candidate'


def _rear_squat_312(p):
    """Source-visible folded rear squat, confined to F312--314.

    The old high knee poles bent mostly in camera depth: their thighs stayed
    under the hoodie and the exposed shins painted as two straight columns.
    Retarget the whole upper body rigidly behind the fixed soles, then use
    fixed-length knee folds and the existing continuous trouser/shoe contours.
    No source image, independent limb scale or generic rig change is used.
    """
    old_axis = p.get('work_shoulder_axis', p['shoulder_axis'])
    for key in ('hip', 'chest', 'head'):
        p[key] = list(V(p[key])+V((-.10, .40, -.05)))
    soles = [work_views._floor(xy) for xy in ((258, 545), (275, 546))]
    p['feet'] = [list(row[0]) for row in soles]
    p['work_shoulder_axis'] = list(old_axis)
    p['shoulder_axis'] = [1., 0., 0.]
    p['knee_targets'] = None
    p['knee_hints'] = [
        [0.9516177656874889, 0.12263114049906298, -0.28175384896723416],
        [0.9651393619597185, 0.17707370414071794, 0.19274572705477339],
    ]
    p['foot_frames'] = [
        {'up': [0.,0.,1.], 'forward': [-1.,0.,0.]},
        {'up': [0.,0.,1.], 'forward': [1.,0.,0.]},
    ]
    p['foot_profile'] = 's12_sweep_soft.threequarter'
    p['support_points'] = ['sole0', 'sole1']
    p['derived_from'] = p['template_id']
    p['template_id'] = 'shot_specific.s12.rear_squat_312.v02'
    p['template_version'] = '0.2.2-candidate'
    p['held_body_revision'] = 's12-rear-squat-visible-02-candidate'
    p.setdefault('contact_evidence', {})['squat_soles'] = [row[1] for row in soles]
    p.setdefault('view_retarget', {})['rear_squat_312'] = {
        'source_hold': [312,314],
        'sole_bottom_targets_540': [[258,545],[275,546]],
        'observation_uncertainty_px': 3,
        'upper_body_translation_m': [-.10,.40,-.05],
        'near_knee_target_540': [280.8,532.0],
        'near_knee_projection_residual_px': .141,
        'far_knee_depth': 'partly occluded anatomical inference; unweighted knee at0.120m, not a claimed source joint',
        'garment_view': 'existing s12_sweep_soft.threequarter continuous folded contour',
        'unchanged': ['relative pelvis/chest/head offsets','girdle width/orientation',
                      'fixed limb lengths','physical soles','apparatus palms','camera'],
        'native_visual_status': 'PENDING_GITHUB',
    }
    p['observation'] = ('Held source-visible rear squat with folded trouser silhouettes; '
                        'two original floor soles, rigid upper-body retarget and fixed limb lengths. '
                        'Far-knee depth is inferred; only S12 F312-314. Native visual review pending.')
    return p


def _free_hand_320(p):
    """Let the relaxed near hand lie in front of its own thigh in 3D."""
    p['grips'][0] = list(m.cast(413,562,m.depth(V(p['chest']))-.24))
    p['hand_modes'][0] = 'loose'
    p['contact_hands'] = [1]
    work_views._pole(p,'elbow',0,(409,550))
    p['held_body_revision'] = HELD_BODY_REVISION
    p.setdefault('view_retarget', {})['free_hand_320'] = {
        'source_hold': [320,321],
        'palm_target_540': [413,562],
        'elbow_target_540': [409,550],
        'depth_from_chest_m': -.24,
        'depth_status': 'anatomical near-arm inference, not a loaded contact',
        'unchanged': ['floor soles','supported knees','pelvis','chest','head','far cabinet palm','camera'],
        'native_visual_status': 'PENDING_GITHUB',
    }
    return p


def _retarget(frame, pose):
    group = _group(frame)
    if group is None:
        return pose
    p = copy.deepcopy(pose)
    kind = group[1]
    if kind in ('engine', 'cabinet'):
        if m.scene.get('master_s12_machine_contacts_revision') != 's12-machine-contact-layout-01-candidate':
            raise ValueError('Machine contact pose requires its exact physical apparatus calibration')
    if kind == 'engine':
        _contacts(p, 'V4 cleanup control engine', ((440, 548), (464, 564)), (0, 1))
        p['arm_order'] = 'behind_torso'
        p['source_hidden_hands'] = [0, 1]
        p['contact_evidence']['hand_observation'] = (
            'Source hands mostly hidden by the rear torso/machinery; these are '
            'explicit physical near-face inferences, not measured visible palms.')
        work_views._pole(p, 'elbow', 0, (446, 562))
        work_views._pole(p, 'elbow', 1, (472, 561))
    elif kind == 'rear_crouch':
        p = _rear_squat_312(p)
        p['sweep_contact_surface'] = True
        _contacts(p, 'body.001', ((284, 519), (283, 518)), (0, 1))
        work_views._pole(p, 'elbow', 0, (278, 519))
        work_views._pole(p, 'elbow', 1, (280, 518))
    elif kind == 'cabinet':
        _contacts(p, 'R03 window machine cast lower cabinet', ((426, 551),), (1,))
        work_views._pole(p, 'elbow', 1, (419, 548))
        p = _free_hand_320(p)
    elif kind == 'pipe':
        offset = V((PIPE_LATERAL_METRES, 0., 0.))
        for key in ('hip', 'chest', 'head', 'origin'):
            if key in p:
                p[key] = list(V(p[key])+offset)
        p['feet'] = [list(V(point)+offset) for point in p['feet']]
        # One real lateral stance adjustment for the entire held exposure,
        # not a camera-depth or per-frame drawing offset.
        floor = m.scene.objects['V2 foundation floor']
        inv = floor.matrix_world.inverted_safe()
        supports = []
        for point in map(V, p['feet']):
            okay, co, normal, _ = floor.ray_cast(inv@(point+V((0, 0, 1))),
                                                (inv.to_3x3()@V((0, 0, -1))).normalized())
            actual = floor.matrix_world@co
            normal = (inv.to_3x3().transposed()@normal).normalized()
            if not okay or normal.z < .9 or (actual-point).length > 1e-5:
                raise ValueError('Pipe stance lost its actual upward floor support')
            supports.append({'object': floor.name, 'point': list(actual),
                             'pixel': list(m.screen(actual)), 'normal': list(normal)})
        p.setdefault('contact_evidence', {})['pipe_stance'] = {
            'constant_world_offset_m': list(offset), 'source_hold': [322, 324],
            'source_red_silhouette_x_bounds_px': [177, 194],
            'prior_clipped_native_red_bounds_px': [180, 191],
            'supports': supports, 'native_shoe_tip_residual':
            'Far drawn toe has a small contact/occlusion at lower pipe; exact native canary review required.'}
        p['sweep_contact_surface'] = True
        _contacts(p, 'EnvironmentMaster.PipeRiser', ((192, 491), (192, 487)), (0, 1))
        work_views._pole(p, 'elbow', 0, (188, 494))
        work_views._pole(p, 'elbow', 1, (188, 489))
    p['contact_evidence']['final_contact_owner'] = {
        'version': p.get('held_body_revision', VERSION), 'source_hold': list(group[0]), 'family': kind,
        'hips_chest_head_soles_preserved': kind not in ('pipe','rear_crouch'),
        'relative_body_anatomy_preserved': True,
        'fixed_bone_lengths_preserved': True,
        'geometry_status': 'CANDIDATE_NATIVE_VISUAL_QA_REQUIRED'}
    p['observation'] += '; final contact adapter binds actual visible near surfaces and clears real apparatus solids'
    return p


def act(frame, notes):
    # Parent-owned adapter retains its303--305/310--311 repairs and delegates
    # everything else to the same source-held work_views implementation.
    from prop_work_views import act as previous_act
    group = _group(frame)
    if group is None:
        return previous_act(frame, notes)
    original_library = warehouse.library_pose
    original_bind = warehouse.bind_grips
    before = len(notes)

    def seed_bind(pose, target, indices=None):
        # The inner held-view adapter solves fixed arms before invoking our
        # final library hook.  Give it the same real target first; an obsolete
        # nearest-surface seed must not fail that strict solve prematurely.
        if group[1] == 'engine' and target == 'V2 near engine block':
            _contacts(pose, 'V4 cleanup control engine',
                      ((440, 548), (464, 564)), (0, 1))
            return pose
        result = original_bind(pose, target, indices)
        if group[1] == 'cabinet' and target == 'R03 window machine cast lower cabinet':
            _contacts(result, target, ((426, 551),), (1,))
        return result

    def final_library(f, ns, pose, *args, **kwargs):
        answer = original_library(f, ns, _retarget(f, pose), *args, **kwargs)
        ns[-1]['final_machine_contact_owner'] = {
            'version': ('s12-rear-squat-visible-02-candidate' if group[1]=='rear_crouch' else
                        HELD_BODY_REVISION if group[1]=='cabinet' else VERSION), 'family': group[1],
            'source_hold': list(group[0]), 'native_visual_status': 'PENDING'}
        return answer

    try:
        warehouse.library_pose = final_library
        warehouse.bind_grips = seed_bind
        answer = previous_act(frame, notes)
        if len(notes) != before+1:
            raise ValueError('Exactly one final native actor pose is required')
        return answer
    finally:
        warehouse.library_pose = original_library
        warehouse.bind_grips = original_bind
