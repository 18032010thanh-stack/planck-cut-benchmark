"""Source-coherent layouts of the existing cleanup flywheel assembly.

The verified early263--293 root placement stays exact. At the source layout cut
294, the existing ring, spokes and hub use one radial-proportion adjustment;
the existing stand reaches the new axle and the real foundation. This later
profile is held through323 and restored at the original hidden cut324.
No mesh data, materials, camera, lighting, hide keys or actor is modified.
Component transforms are a bounded A+B asset interpretation, not a measurement
of invisible machinery. Native visual and actor-contact gates are required.
"""
VERSION = 's12-flywheel-source-layout-02-candidate'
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

# These affine transforms were fitted to the visible outer ring, excluding the
# offset front casing: source centers approximately(290.8,475.3) at296,
# (294.6,476.4) at308 and(295.5,475.9) at312; diameter25.4--26.5px,
# interpretation uncertainty2px. The held profile deliberately does not animate
# the machine to absorb that small reference camera drift.
# The ring plane scales uniformly by0.5408913; axial thickness is retained.
LATE_RING_AFFINE = (
    (.5458173733123719, .047300435719483065, -3.8655576709627206e-9, -.024321722330247986),
    (.047300435719483065, .9950739392310726, -3.711739881261149e-8, .026454464552866597),
    (-3.8655576709627206e-9, -3.711739881261149e-8, .5408913125434505, .8212313559698725),
    (0., 0., 0., 1.),
)
# One coherent stand profile: preserve its mesh/material; broaden the narrow
# column1.6x and extend its height1.261149x from the original floating base so
# the new minimumz is0 and its upper bearing reaches the new axle height.
LATE_STAND_AFFINE = (
    (1.6, 0., 0., .07193156099820319),
    (0., 1.6, 0., -6.169846043662808),
    (0., 0., 1.261149085295524, -.1673369265928043),
    (0., 0., 0., 1.),
)


def _component_profile(root):
    """Compute guarded local profiles before mutating any animation data."""
    from mathutils import Matrix
    profiles = []
    ring = next(ob for ob in root.children if ob.name == 'V2 rear lathe large flywheel')
    points = [ring.matrix_world @ vertex.co for vertex in ring.data.vertices]
    center = [sum(point[i] for point in points)/len(points) for i in range(3)]
    _require(max(abs(center[i]-value) for i, value in enumerate(
                 (.355630524, 10.137929925, 1.372519360))) < 2e-5,
             'Unexpected baseline flywheel ring geometry')
    for child in sorted(root.children, key=lambda ob: ob.name):
        _require(not child.constraints and
                 (not child.animation_data or not child.animation_data.drivers),
                 'Unexpected flywheel component driver/constraint')
        action = child.animation_data.action if child.animation_data else None
        _require(not action or {curve.data_path for curve in action.fcurves} <=
                 {'hide_render', 'hide_viewport'},
                 'Unexpected preexisting flywheel component motion')
        _require(child.rotation_mode in ('XYZ', 'XZY', 'YXZ', 'YZX', 'ZXY', 'ZYX'),
                 'Unexpected flywheel component rotation mode')
        _require(all(abs(v) < 1e-8 for v in child.delta_location) and
                 all(abs(v) < 1e-8 for v in child.delta_rotation_euler) and
                 all(abs(v-1.) < 1e-8 for v in child.delta_scale),
                 'Unexpected flywheel component delta transform')
        original = (child.location.copy(), child.rotation_euler.copy(), child.scale.copy())
        affine = Matrix(LATE_STAND_AFFINE if child.name == 'V2 rear flywheel stand'
                        else LATE_RING_AFFINE)
        desired_world = affine @ child.matrix_world
        desired = (root.matrix_world @ child.matrix_parent_inverse).inverted() @ desired_world
        location, rotation, scale = desired.decompose()
        recomposed = Matrix.LocRotScale(location, rotation, scale)
        _require(max(abs(recomposed[i][j]-desired[i][j])
                     for i in range(4) for j in range(4)) < 3e-6,
                 'Flywheel component profile would introduce unsupported shear')
        _require(min(scale) > 0., 'Flywheel component profile inverted an axis')
        later = (location, rotation.to_euler(child.rotation_mode, child.rotation_euler), scale)
        profiles.append((child, original, later))
    return profiles


def _key_component_profiles(profiles):
    for child, original, later in profiles:
        for frame, channels in ((263, original), (293, original),
                              (294, later), (323, later),
                              (324, original), (335, original)):
            child.location, child.rotation_euler, child.scale = channels
            for path in ('location', 'rotation_euler', 'scale'):
                child.keyframe_insert(path, frame=frame)
        for curve in child.animation_data.action.fcurves:
            if curve.data_path in ('location', 'rotation_euler', 'scale'):
                for point in curve.keyframe_points:
                    point.interpolation = 'CONSTANT'
        child.update_tag(refresh={'OBJECT'})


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
    profiles = _component_profile(root)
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
    _key_component_profiles(profiles)
    root.update_tag(refresh={'OBJECT'})
    scene.frame_set(saved_frame, subframe=saved_subframe)
    scene['master_s12_flywheel_revision'] = VERSION
    scene['master_s12_flywheel_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_QA'
    return dict(version=VERSION, root=ROOT_NAME, children=list(CHILD_NAMES),
                early_root_frames=[263, 293], later_component_frames=[294, 323],
                restore_original_components_frame=324,
                location=list(NEW_LOCATION), uniform_scale=EARLY_SCALE, scale_multiplier=SCALE_MULTIPLIER,
                physical_support='V2 foundation floor; early and later stand bottom z=0',
                source_measurements='early wheel center248±3,474±3,diameter31--33px; later outer ring approximately295,476,diameter26px; source layout cuts294,removed324',
                predicted_geometry='early ring248.3,477.5/32.1x32.3px unchanged; later ring295,476/26.56x26.52px; source camera drift retained as residual',
                contact_rebind_required_frames=[296, 297, 308, 309],
                unchanged=['camera', 'lights', 'mesh data', 'materials',
                           'parent hierarchy', 'hide timing', 'early263--293 world geometry',
                           'original324+ world geometry', 'actor transforms'],
                visual_gate='CANDIDATE_REQUIRES_NATIVE_QA')
