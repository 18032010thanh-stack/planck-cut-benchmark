"""Correct the existing left wall pilaster's observed S12 projection.

Only its protrusion from the left wall changes. The wall-side face, front/back
planes, floor and beam contacts remain in place. A narrow pilaster facing on a
continuous structural wall is physically distinct from moving a character card
in front of a solid column. Source and native evidence must still be reviewed.
"""
VERSION = 's12-left-pilaster-projection-01-candidate'
OBJECT_NAME = 'RESTORED V2 structural pilaster.004'
OLD_LOCATION = (-3.859999895095825, 9.25, 2.4000000953674316)
NEW_LOCATION = (-3.95, 9.25, 2.4000000953674316)
SCALE_X = .10/.28


def prepare_s12_structure(scene, scene_id):
    if scene_id != 'S12':
        return None
    revision = scene.get('master_s12_structure_revision')
    if revision == VERSION:
        return dict(version=VERSION, already_prepared=True)
    if revision is not None:
        raise ValueError('A different S12 column correction is already applied')
    column = scene.objects[OBJECT_NAME]
    if column.type != 'MESH' or column.parent or column.constraints:
        raise ValueError('Unexpected S12 wall-pilaster structure')
    if max(abs(column.location[i]-OLD_LOCATION[i]) for i in range(3)) > 1e-5:
        raise ValueError('Unexpected S12 wall-pilaster location')
    if max(abs(x-1) for x in column.scale) > 1e-5:
        raise ValueError('Unexpected S12 wall-pilaster scale')
    if column.animation_data:
        if column.animation_data.drivers:
            raise ValueError('Unexpected animated S12 wall-pilaster geometry')
        action = column.animation_data.action
        if action and any(c.data_path not in ('hide_render', 'hide_viewport') for c in action.fcurves):
            raise ValueError('Unexpected S12 wall-pilaster motion channels')
    # Original X bounds [-4.00,-3.72] become [-4.00,-3.90]. Both original
    # Y planes9.10/9.40 and original Z planes0/4.80 remain exactly unchanged.
    # Only this object instance scales; shared mesh data and materials are intact.
    column.location = NEW_LOCATION
    column.scale.x = SCALE_X
    column.update_tag(refresh={'OBJECT'})
    scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    scene['master_s12_structure_revision'] = VERSION
    scene['master_s12_structure_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_QA'
    return dict(version=VERSION, object=OBJECT_NAME,
                old_location=list(OLD_LOCATION), location=list(NEW_LOCATION),
                scale=[SCALE_X, 1., 1.],
                unchanged=['camera', 'wall plane', 'front planeY9.10',
                           'back planeY9.40', 'floorZ0', 'beam contactZ4.80',
                           'visibility keys', 'all other scene objects'],
                source_edge_540x960=[37, 39], source_uncertainty_px=3,
                predicted_visible_right_edge_540x960=39.93,
                actor_policy='retain real floor soles; rebind hand on actual corrected surface',
                visual_gate='CANDIDATE_REQUIRES_NATIVE_QA')
