"""Reference-based rigid placement of the existing cleanup flywheel assembly.

Only the existing263--293 environment exposure changes. Original source cuts to
a different machine layout at294, so the previous root pose resumes at294; all
later hand-contact work and original hide keys remain untouched. No child mesh,
material, camera, light or actor depth is changed. Native visual QA is pending.
"""
VERSION = 's12-flywheel-early-layout-01-candidate'
ROOT_NAME = 'V4 cleanup control flywheel'
OLD_LOCATION = (.36959001421928406, 10.27196979522705, -.04699999839067459)
NEW_LOCATION = (-.39283046, 17.08295511, -.215623292327)
SCALE_MULTIPLIER = 1.2
OLD_SCALE = .8984299898147583
OLD_YAW = -.10377000272274017
EARLY_SCALE = OLD_SCALE * SCALE_MULTIPLIER
CHILD_NAMES = (
    'V2 rear flywheel stand', 'V2 rear lathe large flywheel',
    'V2 rear lathe large flywheel hub', 'V2 rear lathe large flywheel spoke',
    'V2 rear lathe large flywheel spoke.001', 'V2 rear lathe large flywheel spoke.002',
    'V2 rear lathe large flywheel spoke.003', 'V2 rear lathe large flywheel spoke.004',
    'V2 rear lathe large flywheel spoke.005',
)


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def prepare_s12_flywheel(scene, scene_id):
    if scene_id != 'S12':
        return None
    root = scene.objects[ROOT_NAME]
    revision = scene.get('master_s12_flywheel_revision')
    _require(revision in (None, VERSION), 'Unexpected existing S12 flywheel revision')
    if revision == VERSION:
        return dict(version=VERSION, already_prepared=True)
    _require(root.type == 'EMPTY' and root.parent is None,
             'Flywheel correction requires the original top-level assembly')
    _require({o.name for o in root.children} == set(CHILD_NAMES) and
             all(o.type == 'MESH' and not o.children for o in root.children),
             'Unexpected flywheel hierarchy; do not transform a partial assembly')
    _require(not root.constraints and root.animation_data and
             not root.animation_data.drivers, 'Unexpected flywheel driver/constraint')
    action = root.animation_data.action
    _require(action and {c.data_path for c in action.fcurves} ==
             {'hide_render', 'hide_viewport'}, 'Unexpected preexisting flywheel motion')
    _require(max(abs(root.location[i]-OLD_LOCATION[i]) for i in range(3)) < 1e-5 and
             max(abs(v-OLD_SCALE) for v in root.scale) < 1e-5 and
             max(abs(root.rotation_euler[i]-(OLD_YAW if i==2 else 0.)) for i in range(3)) < 1e-5,
             'Unexpected baseline flywheel transform')
    saved_frame, saved_subframe = scene.frame_current, scene.frame_subframe
    # One rigid, uniform assembly placement. The inferred size adjustment is
    # bounded to20%; its real stand bottom rests on the foundation atz=0.
    # The mesh, parent inverse, materials and every child track remain exact.
    for frame, location, scale in ((263, NEW_LOCATION, EARLY_SCALE),
                                    (293, NEW_LOCATION, EARLY_SCALE),
                                    (294, OLD_LOCATION, OLD_SCALE),
                                    (335, OLD_LOCATION, OLD_SCALE)):
        root.location = location
        root.scale = (scale, scale, scale)
        root.keyframe_insert('location', frame=frame)
        root.keyframe_insert('scale', frame=frame)
    for curve in action.fcurves:
        if curve.data_path in ('location', 'scale'):
            for point in curve.keyframe_points:
                point.interpolation = 'CONSTANT'
    root.update_tag(refresh={'OBJECT'})
    scene.frame_set(saved_frame, subframe=saved_subframe)
    scene['master_s12_flywheel_revision'] = VERSION
    scene['master_s12_flywheel_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_QA'
    return dict(version=VERSION, root=ROOT_NAME, children=list(CHILD_NAMES),
                changed_frames=[263, 293], restore_original_frame=294,
                location=list(NEW_LOCATION), uniform_scale=EARLY_SCALE, scale_multiplier=SCALE_MULTIPLIER,
                physical_support='V2 foundation floor; stand bottom z=0',
                source_measurements='eight sweep groups: wheel center248±3,474±3; diameter31--33px; source environment cuts at294',
                predicted_geometry='ring center248.3,477.5; diameter32.1×32.3px; native visual QA still required',
                unchanged=['camera', 'lights', 'child geometry', 'materials',
                           'hide timing', 'all294+ world transforms/hand targets'],
                visual_gate='CANDIDATE_REQUIRES_NATIVE_QA')
