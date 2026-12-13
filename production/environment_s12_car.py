"""One rigid placement correction for the existing S12 near wreck.

Call prepare_s12_car(scene, scene_id) before authoring S12 actor contacts. The
existing F1/F299 held root pose is retargeted from the near-horizontal native car
to the reference's longitudinal diagonal. The F300--305 push pose and F306 hide
cut retain their original keys. Camera, floor, child meshes, materials, uniform
scale and the second wrecked sedan are untouched. This is a native-QA candidate,
not a source-similarity certification. No render/save operation is performed.
"""

VERSION = 's12-existing-wreck-rigid-pose-01-candidate'
ROOT_NAME = 'V2 original sourced wreck 0'
OLD_LOCATION = (-1.5, 6.800000190734863, .026000000536441803)
NEW_LOCATION = (-1.58876213, 6.19880535, .026000000536441803)
OLD_YAW = -1.1200000047683716
NEW_YAW = -.38844237
PUSH_LOCATION = (-2.25, 2.799999952316284, .02500000037252903)
PUSH_YAW = -.02500000037252903


def _require(value, message):
    if not value:
        raise ValueError(message)


def _curves(root):
    action = root.animation_data.action if root.animation_data else None
    _require(action is not None, 'S12 wreck must retain its existing held action')
    return {(curve.data_path, curve.array_index): curve for curve in action.fcurves}


def _check_track(curve, frames, values):
    points = list(curve.keyframe_points)
    _require(len(points) == len(frames), 'Unexpected S12 wreck key count')
    for point, frame, value in zip(points, frames, values):
        _require(abs(point.co.x - frame) < .0001 and
                 abs(point.co.y - value) < .00001 and
                 point.interpolation == 'CONSTANT',
                 'Unexpected S12 wreck pose/timing/interpolation')


def _check_root(root, prepared=False):
    _require(root.type == 'EMPTY' and root.parent is None,
             'S12 wreck transform must belong to the original top-level root')
    _require(not root.constraints and not root.animation_data.drivers,
             'Unexpected S12 wreck constraint or driver')
    _require(all(abs(x - 1.) < .00001 for x in root.scale) and
             all(abs(x) < .00001 for x in root.delta_location) and
             all(abs(x) < .00001 for x in root.delta_rotation_euler) and
             all(abs(x - 1.) < .00001 for x in root.delta_scale),
             'S12 wreck must retain native unit scale and zero delta transform')
    children = {obj.name: obj for obj in root.children}
    _require(len(children) == 36 and all(obj.type == 'MESH' for obj in children.values()),
             'Unexpected sourced wreck hierarchy')
    for name, vertex_count in (('Object_4', 10546), ('Object_41', 824), ('Object_44', 7199)):
        _require(name in children and len(children[name].data.vertices) == vertex_count,
                 'Unexpected sourced wreck body or wheel geometry')
    curves = _curves(root)
    _require(set(curves) == {('location', i) for i in range(3)} |
             {('rotation_euler', i) for i in range(3)} |
             {('hide_render', 0), ('hide_viewport', 0)},
             'Unexpected sourced wreck action channels')
    location = NEW_LOCATION if prepared else OLD_LOCATION
    yaw = NEW_YAW if prepared else OLD_YAW
    for axis in range(3):
        _check_track(curves['location', axis], (1, 299, 300, 305),
                     (location[axis], location[axis], PUSH_LOCATION[axis], PUSH_LOCATION[axis]))
        _check_track(curves['rotation_euler', axis], (1, 299, 300, 305),
                     (yaw, yaw, PUSH_YAW, PUSH_YAW) if axis == 2 else (0., 0., 0., 0.))
    for path in ('hide_render', 'hide_viewport'):
        _check_track(curves[path, 0], (1, 305, 306, 599), (0., 0., 1., 1.))
    return curves


def prepare_s12_car(scene, scene_id):
    if scene_id != 'S12':
        return None
    root = scene.objects[ROOT_NAME]
    revision = scene.get('master_s12_car_revision')
    _require(revision in (None, VERSION), 'A different S12 car correction is already applied')
    if revision == VERSION:
        _check_root(root, prepared=True)
        return dict(version=VERSION, already_prepared=True)
    curves = _check_root(root)
    # Only the values of the original first held exposure change. In particular,
    # no key is added and no F300/F305 value, hand target or hide event is moved.
    for path, axis, value in (('location', 0, NEW_LOCATION[0]),
                              ('location', 1, NEW_LOCATION[1]),
                              ('rotation_euler', 2, NEW_YAW)):
        curve = curves[path, axis]
        for point in list(curve.keyframe_points)[:2]:
            delta = value - point.co.y
            point.co.y = value
            point.handle_left.y += delta
            point.handle_right.y += delta
        curve.update()
    root.update_tag(refresh={'OBJECT'})
    scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    _check_root(root, prepared=True)
    scene['master_s12_car_revision'] = VERSION
    scene['master_s12_car_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_QA'
    return dict(version=VERSION, root=ROOT_NAME, changed_frames=[263, 299],
                old_location=list(OLD_LOCATION), location=list(NEW_LOCATION),
                old_yaw=OLD_YAW, yaw=NEW_YAW, scale=[1., 1., 1.],
                preserved_push_frames=[300, 305], preserved_hide_frame=306,
                basis='source rear wheel center (232,578) and right silhouette x260 at 540x960; native geometry ray checks',
                visual_gate='CANDIDATE_REQUIRES_NATIVE_QA')
