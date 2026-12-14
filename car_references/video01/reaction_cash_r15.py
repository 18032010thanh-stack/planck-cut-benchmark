"""Restore the source-observed hanging cash in the S24 editorial actor layer.

The existing verified USD100 bundle supplies every mesh, UV and material.
Only its rigid placement and uniform editorial scale change.  The source's
actor enlarges independently of the background zoom; this prop follows the
same authored similarity transform rather than inventing a walking action.
The metric depth and whole-hand collision remain candidate assumptions.
"""
from __future__ import annotations

import hashlib
import json
import math
import os

SCHEMA = 'CAR_V01_S24_HANGING_CASH_R15'
CANONICAL_FRAME = 622
CANONICAL_PINCH = (145.0, 814.0)
CANONICAL_UNIFORM_SCALE = 1.8
IN_PLANE_TILT_DEGREES = 24.0
FACE_CLEARANCE_M = 0.0015


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True,
        separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def _camera_signature(camera):
    return {'matrix': [list(row) for row in camera.matrix_world],
            'lens': camera.data.lens, 'shift': [camera.data.shift_x, camera.data.shift_y],
            'sensor': [camera.data.sensor_fit, camera.data.sensor_width, camera.data.sensor_height]}


def build_reaction_cash(frame, scene):
    """Build the retained licensed prop with the actor's shared source track.

    No camera parenting, frame-image texture, emissive replacement, arbitrary
    anisotropic scaling, or environment/lighting change is introduced.
    """
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Cash construction executes in GitHub Blender only')
    if not math.isfinite(float(frame)) or not 534 <= float(frame) <= 622:
        raise ValueError('Hanging cash is scoped to the observed S24 interval')
    import bpy
    from mathutils import Matrix, Vector
    from bpy_extras.object_utils import world_to_camera_view
    from .remaining_hand_props import build_reaction_cash_template, CASH_WIDTH, CASH_THICKNESS
    from .reaction_context_refinement import camera_pose
    from ..characters.s24_editorial_placement_r01 import placement_at
    from ..characters.s24_actor_depth_r03 import prepare as prepare_actor_depth

    # The environment has just created its real structural locators. Resolve
    # their dependency-graph matrices before recording or reading the depth.
    bpy.context.view_layer.update()
    camera = scene.camera
    camera_before = _camera_signature(camera)
    existing = {obj.name: [list(row) for row in obj.matrix_world] for obj in scene.objects}
    stands = [obj for obj in scene.objects
              if obj.get('interaction_id') == 'seller_reaction_stand']
    if len(stands) != 1:
        raise RuntimeError('S24 cash requires the original seller stand depth guide')
    if any(obj.get('object_id') == 'seller_cash_bundle' for obj in scene.objects):
        raise RuntimeError('Refusing a duplicate seller cash bundle')
    placement = placement_at(float(frame))
    scale = float(placement['scale'])
    angle = math.radians(float(placement.get('rotation_degrees', 0.0)))
    pivot = placement['pivot_canvas']
    translation = placement['translation_canvas']
    dx, dy = CANONICAL_PINCH[0] - pivot[0], CANONICAL_PINCH[1] - pivot[1]
    pinch = (pivot[0] + scale * (math.cos(angle)*dx - math.sin(angle)*dy) + translation[0],
             pivot[1] + scale * (math.sin(angle)*dx + math.cos(angle)*dy) + translation[1])
    actor_depth = prepare_actor_depth(scene, frame)
    depth = actor_depth['actor_depth_m']
    plane = [v * (depth / -v.z) for v in camera.data.view_frame(scene=scene)]
    xmin, xmax = min(v.x for v in plane), max(v.x for v in plane)
    ymin, ymax = min(v.y for v in plane), max(v.y for v in plane)
    unit = (ymax-ymin)/960.0
    if abs((xmax-xmin)/540.0-unit) > unit*1e-6:
        raise RuntimeError('Cash expects the same square-pixel portrait canvas as the actor')
    # This is the source's independent editorial scale, shared with the actor.
    # A varying focal length changes metres-per-canvas-unit; keep the note's
    # ratio to the authored hand constant instead of using background zoom.
    focal_ratio = camera_pose(CANONICAL_FRAME)['lens'] / camera.data.lens
    uniform_scale = (CANONICAL_UNIFORM_SCALE * scale * focal_ratio *
                     actor_depth['depth_ratio_from_stand'])
    local_pinch = Vector((CASH_WIDTH/2+.0002, CASH_THICKNESS/2+.00017, -.016))
    right = camera.matrix_world.to_3x3() @ Vector((1,0,0))
    up = camera.matrix_world.to_3x3() @ Vector((0,1,0))
    toward_camera = camera.matrix_world.to_3x3() @ Vector((0,0,1))
    theta = math.radians(IN_PLANE_TILT_DEGREES) - angle
    local_x = -(right*math.cos(theta)-up*math.sin(theta))
    local_z = right*math.sin(theta)+up*math.cos(theta)
    local_y = local_z.cross(local_x).normalized()
    rotation = Matrix((local_x, local_y, local_z)).transposed()
    if abs(rotation.determinant()-1.0) > 1e-6:
        raise RuntimeError('Cash pose is not a proper rigid rotation')
    # The paper surface sits behind the flat visible fingers by1.5mm.  The
    # body/hand layer depth is tiny but included to keep the authored landmark.
    hand_depth = depth-3.0*0.00001
    surface_depth = hand_depth+FACE_CLEARANCE_M
    sx, sy = pinch[0]/540.0, 1.0-pinch[1]/960.0
    ray_local = Vector(((xmin+sx*(xmax-xmin))/depth,
                        (ymin+sy*(ymax-ymin))/depth,-1.0))
    surface = camera.matrix_world @ (ray_local*surface_depth)

    result = build_reaction_cash_template(frame)
    root = result['root']
    root.name = 'V01_S24_SELLER_CASH_ROOT'
    root.rotation_mode = 'QUATERNION'
    root.rotation_quaternion = rotation.to_quaternion()
    root.scale = (uniform_scale,)*3
    root.location = surface-rotation @ (local_pinch*uniform_scale)
    root['reference_frame_start'] = 534
    root['reference_frame_end'] = 622
    grip = result['anchors']['seller_cash_grip_left']
    grip.location = local_pinch
    for anchor in result['anchors'].values():
        anchor['reference_frame_start'] = 534
        anchor['reference_frame_end'] = 622
        anchor['coordinate_system'] = root.name
    bpy.context.view_layer.update()
    uv = world_to_camera_view(scene, camera, grip.matrix_world.translation)
    projection_error = math.hypot(uv.x*540.0-pinch[0], (1.0-uv.y)*960.0-pinch[1])
    if projection_error > 0.02:
        raise RuntimeError('Retained cash pinch diverged from the shared actor placement')
    if _sha(camera_before) != _sha(_camera_signature(camera)):
        raise RuntimeError('Cash placement modified the environment camera')
    changed = [name for name,matrix in existing.items()
               if name not in scene.objects or matrix != [list(row) for row in scene.objects[name].matrix_world]]
    if changed:
        raise RuntimeError('Cash restoration moved existing native objects: '+repr(changed[:8]))
    diagnostics = dict(result['diagnostics'])
    diagnostics.update({'schema':SCHEMA, 'frame_zero_based':float(frame),
        'construction_seed_shot':19, 'pose':placement,
        'canonical_uniform_scale':CANONICAL_UNIFORM_SCALE,
        'uniform_editorial_scene_scale':uniform_scale,
        'source_crop_actor_depth':actor_depth,
        'uniform_depth_compensation':actor_depth['depth_ratio_from_stand'],
        'cash_pinch_canvas_540x960':pinch,
        'cash_pinch_world_m':list(grip.matrix_world.translation),
        'world_pose':list(root.location),
        'obverse_normal_world':list(rotation @ Vector((0,1,0))),
        'surface_clearance_behind_fingers_m':FACE_CLEARANCE_M,
        'pinch_projection_error_canvas_px':projection_error,
        'camera_parenting':False, 'existing_environment_transforms_unchanged':True,
        'depth_guide_object':stands[0].name,
        'depth_guide_semantic_id':stands[0]['interaction_id'],
        'source_geometry_uv_and_materials_reused':True,
        'metric_body_support_validated':False,'whole_hand_collision_pass':False,
        'visual_pass':False,'motion_pass':False,
        'uncertainties':['Canonical cash tilt and stylized uniform size inferred from partially hidden note.',
                        'Shared editorial actor scale does not establish a metric human skeleton.',
                        'Finger wrap, note edges, dust occlusion and temporal grip require native review.'],
        'status':'S24_RETAINED_CASH_CANDIDATE_PENDING_NATIVE_AND_CHARACTER_CONTACT_QA'})
    diagnostics['anchors'] = {name:{'position_world':list(obj.matrix_world.translation),
        'parent_object_id':root.name,'matrix_world':[list(row) for row in obj.matrix_world],
        'role':obj['role']} for name,obj in result['anchors'].items()}
    result['diagnostics'] = diagnostics
    root['seller_cash_diagnostics_json'] = json.dumps(diagnostics,sort_keys=True)
    return result
