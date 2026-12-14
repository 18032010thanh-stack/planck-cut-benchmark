"""Two reference-led S12 prop interactions, preserving native drawn actors.

Car-push303--305 turns the shoulder girdle independently of planted legs.
Drum-push310--311 calibrates the supported lower-body stance rigidly, leans
the chest at the same spine length, and binds re-measured real back-shell palms.
No source raster, arbitrary foreground depth, or limb scaling is used.
"""
import copy
import math
from mathutils import Vector as V
import warehouse
import work_views
import meshink as m

VERSION = 's12-prop-work-views-02-candidate'
DRUM_ROOT = 'EnvironmentMaster.CleanupDrum'
DRUM_SHELL = DRUM_ROOT + '.Shell'
CHANGED_FRAMES = (303, 304, 305, 310, 311)


def _back_shell_contact(pixel):
    """The source palms lie behind the upper rim, partly occluded by metal.

    Return the rear outer-shell intersection, not the camera-near surface.
    Both contacts are actual evaluated polygons on the rigid environment mesh.
    """
    obj = m.scene.objects[DRUM_SHELL]
    if obj.hide_render:
        raise ValueError('Drum contact requested while the physical shell is hidden')
    inv = obj.matrix_world.inverted_safe()
    direction = (m.cast(*pixel, 1)-m.eye).normalized()
    origin = m.eye.copy()
    hits = []
    for _ in range(4):
        okay, local, normal, polygon = obj.ray_cast(
            inv@origin, (inv.to_3x3()@direction).normalized())
        if not okay:
            break
        point = obj.matrix_world@local
        world_normal = (inv.to_3x3().transposed()@normal).normalized()
        hits.append((point, world_normal, polygon))
        origin = point+direction*.0005
    if len(hits) != 2:
        raise ValueError(('Expected front and back physical drum-shell hits', pixel, len(hits)))
    point, normal, polygon = hits[-1]
    if normal.y <= 0 or math.dist(m.screen(point), pixel) > .001:
        raise ValueError(('Drum back-palm binding is not on the outward back surface', pixel))
    return list(point), {'object': DRUM_SHELL, 'point': list(point),
                         'normal': list(normal), 'polygon': polygon,
                         'reference_contact_pixel': list(pixel),
                         'source_uncertainty_px': 4,
                         'role': 'back upper shell; palm partly source-occluded',
                         'method': 'second actual outer-shell camera-ray intersection',
                         'native_visual_gate': 'PENDING_GITHUB'}


def _drum_tools(frame, notes):
    contract = warehouse.exposure(frame)
    pose = warehouse.rotated(warehouse.sample_action('machine.kneel_handwork.v02'),
                             -math.pi/2, look='front')
    pose = warehouse.placed(pose, (1.465, 8.94, 0))
    old_chest = list(pose['chest'])
    old_spine = math.dist(pose['hip'], old_chest)
    pose['chest'] = [1.3833348073548029, 8.68017590344851, 0.7910017107458572]
    if abs(math.dist(pose['hip'], pose['chest'])-old_spine) > 1e-7:
        raise ValueError('Drum lean changed the preserved torso structural length')
    angle = math.radians(0)
    pose['work_shoulder_axis'] = [math.cos(angle), math.sin(angle), 0]
    contacts = [_back_shell_contact(pixel) for pixel in ((362, 544.5), (347, 545))]
    pose['grips'] = [row[0] for row in contacts]
    pose['contact_hands'] = [0, 1]
    pose['hand_modes'] = ['press', 'press']
    pose['contact_targets'] = {'0': DRUM_SHELL, '1': DRUM_SHELL}
    pose['contact_evidence'] = {'back_drum_palms': [row[1] for row in contacts]}
    pose['derived_from'] = pose['template_id']
    pose['template_id'] = 'machine.kneel_drum_push.v01'
    pose['template_version'] = '0.2.0-candidate'
    pose['sweep_contact_surface'] = True
    pose['elbow_hints'] = [(0, -1, -1), (0, -1, -1)]
    pose['view_retarget'] = {
        'version': VERSION, 'source_hold': [310, 311],
        'previous_wrong_target': 'rectangular cleanup tub',
        'unchanged': ['bone lengths', 'hip axes', 'lower-body joint shape', 'floor support', 'camera'],
        'root_calibration_m': [-.025, -.16, 0],
        'source_head_pixel_residual_px': 1.1,
        'spine_length_m': old_spine,
        'chest_before': old_chest, 'chest_after': pose['chest'],
        'shoulder_girdle': 'independent worldX horizontal axis, fixed296mm width',
        'palms': 'real rear-upper shell; source permits partial rim occlusion',
        'native_visual_gate': 'PENDING_GITHUB'}
    pose['observation'] = ('Held kneeling push on the observed horizontal open metal drum; '
                           'rigidly calibrated supported lower body, fixed torso length, forward chest lean, '
                           'two partly occluded back-shell palms, fixed arms.')
    return warehouse.library_pose(frame, notes, pose, contract['action_id'], DRUM_ROOT)


def act(frame, notes):
    if frame not in CHANGED_FRAMES:
        return work_views.act(frame, notes)
    original_tools = warehouse.tools
    original_family = work_views._family
    original_retarget = work_views._retarget

    def family(pose, key):
        result = original_family(pose, key)
        if key != 'push303':
            return result
        angle = math.radians(117)
        result['work_shoulder_axis'] = [math.cos(angle), math.sin(angle), 0]
        work_views._pole(result, 'elbow', 0, (35, 565))
        result.setdefault('view_retarget', {})['arm0_face_obstruction_repair'] = {
            'method': 'independent shoulder-girdle turn and actual fixed-bone elbow fit',
            'axis_degrees': 117, 'source_far_elbow': [35, 565],
            'unchanged': ['head', 'hip', 'hip axes', 'legs', 'soles', 'chest', 'car palms'],
            'native_visual_gate': 'PENDING_GITHUB'}
        return result

    def retarget(fr, pose):
        result = original_retarget(fr, pose)
        if 310 <= fr <= 311:
            # Re-measured near sleeve bends across the body toward the right
            # palm; the earlier left-to-left assignment was the wrong action.
            work_views._pole(result, 'elbow', 0, (340, 536))
            work_views._pole(result, 'elbow', 1, (360, 535))
            result['view_retarget']['arm_semantics'] = {
                'near_arm': 'left shoulder/elbow to source-right drum palm',
                'far_arm': 'right shoulder/elbow to smaller source-left palm',
                'source_contacts': [[362, 544.5], [347, 545]],
                'source_joint_uncertainty_px': 3,
                'method': 'fixed bones, real back-shell contacts, corrected whole-body stance'}
        return result

    try:
        work_views._retarget = retarget
        if 303 <= frame <= 305:
            work_views._family = family
        else:
            warehouse.tools = _drum_tools
        return work_views.act(frame, notes)
    finally:
        warehouse.tools = original_tools
        work_views._family = original_family
        work_views._retarget = original_retarget
