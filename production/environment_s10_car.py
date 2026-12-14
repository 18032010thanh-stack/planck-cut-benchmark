"""S10-only rigid calibration of the existing near wreck; native QA pending.

The reference establishing-shot crop differs from S12. This is an explicitly
shot-specific pose, not a claim that both cameras share one fitted car transform.
Only the existing root moves during F200--248, at unit scale. All original keys
retain their values; four constant hold/boundary keys scope the correction.
The F249+ pose and F306 hide cut, geometry, camera, materials, floor and debris
stay unchanged. No render/save operation or replacement object is used.
"""

VERSION = 's10-existing-wreck-rigid-pose-01-candidate'
ROOT_NAME = 'V2 original sourced wreck 0'
LOCATION = (-2.32202426, 7.43099248, .026000000536441803)
YAW = -.52412526
ORIGINAL_LOCATION = (-1.5, 6.800000190734863, .026000000536441803)
ORIGINAL_YAW = -1.1200000047683716
PUSH_LOCATION = (-2.25, 2.799999952316284, .02500000037252903)
PUSH_YAW = -.02500000037252903


def _require(value, message):
    if not value:
        raise ValueError(message)


def _check(scene, prepared=False):
    root = scene.objects[ROOT_NAME]
    _require(root.type == 'EMPTY' and root.parent is None and not root.constraints,
             'S10 correction requires the original unconstrained top-level wreck root')
    _require(root.animation_data and root.animation_data.action and not root.animation_data.drivers,
             'S10 wreck must retain its existing held action')
    _require(all(abs(x-1.) < .00001 for x in root.scale) and
             all(abs(x) < .00001 for x in root.delta_location) and
             all(abs(x) < .00001 for x in root.delta_rotation_euler) and
             all(abs(x-1.) < .00001 for x in root.delta_scale),
             'S10 wreck unit scale/delta-transform assumption failed')
    children = {o.name: o for o in root.children}
    _require(len(children) == 36 and all(o.type == 'MESH' for o in children.values()),
             'Unexpected S10 wreck hierarchy')
    for name, count in (('Object_4',10546), ('Object_41',824), ('Object_44',7199)):
        _require(name in children and len(children[name].data.vertices) == count,
                 'Unexpected sourced wreck body or wheel')
    curves = {(c.data_path,c.array_index): c for c in root.animation_data.action.fcurves}
    _require(set(curves) == {('location',i) for i in range(3)} |
             {('rotation_euler',i) for i in range(3)} |
             {('hide_render',0), ('hide_viewport',0)}, 'Unexpected S10 root channels')
    for (path, axis), curve in curves.items():
        changed = path == 'location' and axis in (0,1) or path == 'rotation_euler' and axis == 2
        if path.startswith('hide_'):
            frames, values = (1,305,306,599), (0.,0.,1.,1.)
        else:
            old = ORIGINAL_LOCATION[axis] if path == 'location' else ORIGINAL_YAW if axis == 2 else 0.
            push = PUSH_LOCATION[axis] if path == 'location' else PUSH_YAW if axis == 2 else 0.
            new = LOCATION[axis] if path == 'location' else YAW
            frames, values = (1,299,300,305), (old,old,push,push)
            if changed and prepared:
                frames, values = (1,199,200,248,249,299,300,305), (old,old,new,new,old,old,push,push)
        points = list(curve.keyframe_points)
        _require(len(points) == len(frames), 'Unexpected S10 wreck key count')
        for point, frame, value in zip(points, frames, values):
            _require(abs(point.co.x-frame) < .0001 and abs(point.co.y-value) < .00001 and
                     point.interpolation == 'CONSTANT', 'Unexpected S10 pose/timing/interpolation')
    return root, curves


def prepare_s10_car(scene, scene_id):
    if scene_id != 'S10':
        return None
    revision = scene.get('master_s10_car_revision')
    _require(revision in (None,VERSION), 'A different S10 car correction is already applied')
    if revision == VERSION:
        _check(scene, prepared=True)
        return dict(version=VERSION, already_prepared=True)
    root, curves = _check(scene)
    for path, axis, original, value in (
            ('location',0,ORIGINAL_LOCATION[0],LOCATION[0]),
            ('location',1,ORIGINAL_LOCATION[1],LOCATION[1]),
            ('rotation_euler',2,ORIGINAL_YAW,YAW)):
        curve = curves[path,axis]
        for frame, coordinate in ((199,original),(200,value),(248,value),(249,original)):
            point = curve.keyframe_points.insert(frame,coordinate,options={'FAST'})
            point.interpolation = 'CONSTANT'
        curve.update()
    root.update_tag(refresh={'OBJECT'})
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
    _check(scene,prepared=True)
    scene['master_s10_car_revision'] = VERSION
    scene['master_s10_car_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_QA'
    return dict(version=VERSION, root=ROOT_NAME, changed_frames=[200,248],
                location=list(LOCATION), yaw=YAW, scale=[1.,1.,1.],
                calibration='S10 camera only; distinct from S12 physical pose calibration',
                reference_f224=dict(wheel_center=[148,575],right_silhouette=211,uncertainty_px=5),
                predicted_f224=dict(wheel_center=[157.88553,578.64148],right_silhouette=203.00288),
                room_clearance='minimum mesh x=-3.95; queried wall/pilaster/other car/engine clear',
                debris_gate='existing rubble field has changed contact candidates; native image review required; no debris edits',
                visual_gate='CANDIDATE_REQUIRES_NATIVE_QA')
