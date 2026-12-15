"""Native method proofs on explicitly sourced V01 frames, never full-film actors.

Root request gate: character_method_diagnostic_frames in an env_canary request.
The driver calls this AFTER environment-only leakage checks and BEFORE packing.
All outputs are pose_diagnostic_only and must be excluded from assemblers.
"""
from __future__ import annotations

import hashlib
import json
import math
import os

from .artwork_r01 import POSES
from .native_candidate import (
    LAYER_DEPTH_M, _world_canvas, build_candidate, export_landmarks,
    move_group_to_camera_depth,
)
from .contact_planes_r02 import bind_group_to_contact_plane

# Directly reviewed S16 source endpoints, held-pose neighbors and light states.
# Every frame uses its own observed placement/palette; these are sparse
# method stills, never proof that the intervening animation has passed.
S16_METHOD_FRAMES = frozenset((293, 294, 308, 309, 310, 317, 331, 332))
S24_METHOD_FRAMES = frozenset((534, 546, 558, 573, 576, 622))
from .multi_role_method_r07 import FRAMES as MULTI_ROLE_METHOD_FRAMES
ALLOWED_FRAMES = {116, *S16_METHOD_FRAMES, *S24_METHOD_FRAMES, *MULTI_ROLE_METHOD_FRAMES}


def _s16_method_spec(frame):
    """Resolve the observed seated drawing without inventing hidden support."""
    from .owner_pose_library_r03 import get_pose_spec
    if frame not in S16_METHOD_FRAMES:
        raise ValueError("S16 method evidence requires an explicitly admitted source frame")
    spec = get_pose_spec("V01_S16", frame)
    if spec is None or spec.get("placement_evidence", {}).get("frame") != frame:
        raise RuntimeError("S16 method proof requires this frame's observed placement")
    if spec.get("contact_binding_status") != "NATIVE_SEATED_OUTLINE_AND_PANEL_CONTACTS":
        raise RuntimeError("S16 method proof requires the explicit outline and panel bindings")
    if len(spec.get("native_plane_contacts", [])) != 1:
        raise RuntimeError("S16 method proof requires the one observed panel-palm contact")
    return spec


def _build_s16_method(scene, frame):
    """Use the shared source library and actual pavement/door triangles."""
    import bpy
    from .production_r03 import _prepare_native_binding
    from .library_native_r03 import build_native_diagnostic
    from .seated_actor_plane_r03 import bind
    spec = _s16_method_spec(frame)
    binding = _prepare_native_binding(scene, spec)
    drawing, receipt = build_native_diagnostic(scene, frame, "owner", spec,
                                               binding["depth_m"])
    contacts = [bind(scene, drawing, spec, binding)]
    handled_contacts=set()
    if spec.get("articulated_panel_contact"):
        from .seated_panel_articulation_r04 import adapt_panel_contact
        adapted=adapt_panel_contact(scene,drawing,spec,binding)
        contacts.append(adapted)
        handled_contacts.update(adapted["handled_contact_groups"])
    for plane in binding["planes"]:
        if plane["group"] in handled_contacts:continue
        group = drawing.groups[plane["group"]]
        for obj in drawing.layers:
            if (obj.parent == group and obj.get("shape_role") == "ink stroke"
                    and "ground_art_original_bevel_depth" in obj):
                obj.data.bevel_depth = float(obj["ground_art_original_bevel_depth"])
        data = bind_group_to_contact_plane(drawing, plane["group"], plane["point"],
                                          plane["normal"], plane["clearance_m"])
        data.update({"native_surface_object": plane["mesh"].name,
                     "native_surface_polygon": plane["polygon"],
                     "surface_world_m": list(plane["point"]),
                     "surface_normal_world": list(plane["normal"]),
                     "clearance_target_m": plane["clearance_m"]})
        contacts.append(data)
    bpy.context.view_layer.update()
    receipt["landmarks"] = export_landmarks(drawing, spec, spec["measured_placement"])
    receipt["contact_bindings"] = contacts
    receipt["source_pose_library"] = "owner_pose_library_r03.get_pose_spec"
    receipt["seated_support_scope"] = {
        "visible_cloth_outline_ground_candidate": True,
        "observed_palm_on_original_door_candidate": True,
        "pelvis_or_hidden_feet_recovered": False,
        "whole_arm_or_hand_collision_pass": False,
        "anatomy_palette_and_visual_contact_pass": False,
        "native_motion_pass": False,
    }
    return drawing, receipt


def _s24_method_spec(frame):
    """Resolve the actual source exposure and measured placement for this frame.

    Each admitted S24 frame reuses the source-observed held drawing with its
    own measured similarity, never F622's identity placement or hand point.
    The diagnostic builder currently supports this retained pose; if the
    library later changes its artwork, fail instead of silently ignoring it.
    """
    from .owner_pose_library_r03 import get_pose_spec
    if frame not in S24_METHOD_FRAMES:
        raise ValueError("S24 method evidence requires an explicitly admitted source frame")
    spec = get_pose_spec("V01_S24", frame)
    if spec is None or spec.get("placement_evidence", {}).get("frame") != frame:
        raise RuntimeError("S24 method canary requires this frame's source placement evidence")
    retained = POSES.get(spec["drawing_id"])
    if retained is None or any(spec.get(key) != retained.get(key) for key in (
            "factory", "palette", "head_pivot", "body_pivot", "head_landmarks_canvas",
            "eye_centres_canvas", "contact_landmarks_canvas", "contact_groups", "contact_layers")):
        raise RuntimeError("S24 diagnostic builder no longer matches the source library artwork")
    if spec["depth_policy"] != "SHARED_S24_SOURCE_CROP_PAVEMENT_BOUND":
        raise RuntimeError("S24 method canary requires the shared actor/cash depth policy")
    return spec


def _anchor(scene, name):
    hits = [obj for obj in scene.objects
            if obj.get("interaction_id") == name or obj.get("object_id") == name]
    if len(hits) != 1:
        raise RuntimeError("Expected one native interaction anchor: " + name)
    return hits[0]


def _matrix(obj):
    return [list(row) for row in obj.matrix_world]


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _depth(scene, point):
    return -(scene.camera.matrix_world.inverted() @ point).z


def _phone_ray_hit(scene, canvas):
    import bpy
    from mathutils import Vector
    from ..video01.physical_phone import BODY_NAME
    body = scene.objects.get(BODY_NAME)
    if body is None or body.type != "MESH":
        raise RuntimeError("Method canary needs the real preserved S06 phone body")
    corners = scene.camera.data.view_frame(scene=scene)
    xs = [v.x / -v.z for v in corners]
    ys = [v.y / -v.z for v in corners]
    sx, sy = canvas[0] / 540.0, 1.0 - canvas[1] / 960.0
    ray = scene.camera.matrix_world.to_3x3() @ Vector(
        (min(xs) + sx * (max(xs) - min(xs)), min(ys) + sy * (max(ys) - min(ys)), -1.0))
    origin = scene.camera.matrix_world.translation
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    inv = evaluated.matrix_world.inverted()
    hit, point, normal, polygon = evaluated.ray_cast(inv @ origin, (inv.to_3x3() @ ray).normalized())
    if not hit:
        raise RuntimeError("Authored finger contact ray misses native phone; do not move the phone to fake contact")
    world = evaluated.matrix_world @ point
    normal = (evaluated.matrix_world.inverted().transposed().to_3x3() @ normal).normalized()
    return body, world, normal, int(polygon)


def apply_method_canary(scene, result, frame):
    """Add only the current frame's authored diagnostic and return its receipt.

    The environment camera, phone transforms, atmosphere and lights stay exact.
    Hand-plane placement binds an actual phone triangle; it is still not a
    full 3D hand/arm solve, which is explicitly reported as unresolved.
    """
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Method canaries execute in Blender on GitHub only")
    if int(frame) != frame or int(frame) not in ALLOWED_FRAMES:
        raise ValueError("Method proof requires an explicitly admitted source frame")
    frame = int(frame)
    if frame in MULTI_ROLE_METHOD_FRAMES:
        from .multi_role_method_r07 import apply_scoped_method
        return apply_scoped_method(scene, result, frame)
    if int(result.get("frame", frame)) != frame:
        raise ValueError("Actor and environment source frame disagree")
    import bpy
    from mathutils import Vector
    bpy.context.view_layer.update()
    camera_before = {"matrix": _matrix(scene.camera), "lens": scene.camera.data.lens,
                     "shift": [scene.camera.data.shift_x, scene.camera.data.shift_y],
                     "dof": [scene.camera.data.dof.use_dof, scene.camera.data.dof.focus_distance,
                             scene.camera.data.dof.aperture_fstop]}
    native_before = {obj.name: _matrix(obj) for obj in scene.objects}
    if frame == 116:
        pose_id = "owner_s06_worried_phone"
        pose = POSES[pose_id]
        body, surface, normal, polygon = _phone_ray_hit(scene, pose["contact_landmarks_canvas"]["phone_finger_back"])
        guide = _anchor(scene, "owner_s06_head_top")
        support_depth = _depth(scene, guide.matrix_world.translation)
        # V01 is a layered 2D figure with a real phone.  Its visible flat art
        # sits just behind the whole native case; the hidden anatomical guide
        # remains separate.  This keeps the source's sharp line art under the
        # existing phone-focused DOF without changing the background camera.
        phone_depths = [_depth(scene, body.matrix_world @ Vector(v))
                        for v in body.bound_box]
        art_depth = max(phone_depths) + .006
        drawing, receipt = build_candidate(scene, frame, pose_id, art_depth, diagnostic=True)
        # AC revealed the ring finger intersecting the oblique phone when
        # only one camera depth was solved. Bind the whole fan to its real
        # tangent plane, retaining native Bezier controls and their image.
        depth_record = bind_group_to_contact_plane(
            drawing, "phone_fingers_near", surface, normal, clearance_m=.0015)
        bpy.context.view_layer.update()
        point = _world_canvas(drawing, pose["contact_landmarks_canvas"]["phone_finger_back"],
                              "phone_fingers_near", pose["contact_layers"]["phone_finger_back"])
        delta = point - surface
        receipt["phone_contact_candidate"] = {
            "native_object": body.name, "evaluated_polygon_index": polygon,
            "surface_world_m": list(surface), "surface_normal_world": list(normal),
            "authored_contact_world_m": list(point), "signed_normal_gap_m": delta.dot(normal),
            "surface_normal_clearance_target_m": .0015, "group_surface_plane": depth_record,
            "reference_contact_canvas": pose["contact_landmarks_canvas"]["phone_finger_back"],
            "anatomical_guide_depth_m": support_depth, "visible_art_plane_depth_m": art_depth,
            "visible_plane_is_metric_skeleton": False, "contact_pass": False,
            "whole_hand_collision_pass": False,
            "unresolved": "Whole wrist/sleeve reach, individual fingers, thumb wrap and temporal grip require native QA.",
        }
        receipt["landmarks"] = export_landmarks(drawing, pose, receipt["placement"])
    elif frame in S16_METHOD_FRAMES:
        if result.get("shot_id") != "V01_S16":
            raise ValueError("S16 source method proof requires the matching native shot")
        drawing, receipt = _build_s16_method(scene, frame)
    else:
        spec = _s24_method_spec(frame)
        if result.get("shot_id", "V01_S24") != "V01_S24":
            raise ValueError("S24 source method proof requires the matching native shot")
        pose_id = spec["drawing_id"]
        stand = _anchor(scene, "seller_reaction_stand")
        from .s24_actor_depth_r03 import prepare as prepare_actor_depth
        actor_depth = prepare_actor_depth(scene, frame)
        drawing, receipt = build_candidate(scene, frame, pose_id,
                                           actor_depth["actor_depth_m"], diagnostic=True,
                                           placement=spec["measured_placement"])
        receipt["source_crop_actor_depth"] = actor_depth
        receipt["source_placement_evidence"] = spec["placement_evidence"]
        receipt["source_pose_library"] = "owner_pose_library_r03.get_pose_spec"
        cash_grips = [obj for obj in scene.objects
                      if obj.get("interaction_id") == "seller_cash_grip_left"
                      or obj.get("object_id") == "seller_cash_grip_left"]
        cash_contact = {"status": "NATIVE_CASH_ANCHOR_MISSING", "contact_pass": False}
        if len(cash_grips) == 1:
            from bpy_extras.object_utils import world_to_camera_view
            cash_point = cash_grips[0].matrix_world.translation
            hand_point = Vector(receipt["landmarks"]["cash_pinch"]["world_m"])
            cash_uv = world_to_camera_view(scene, scene.camera, cash_point)
            hand_uv = receipt["landmarks"]["cash_pinch"]["image_uv_top_left"]
            cash_image_uv = [cash_uv.x, 1.0 - cash_uv.y]
            projection_delta = [(cash_image_uv[0] - hand_uv[0]) * 540.0,
                                (cash_image_uv[1] - hand_uv[1]) * 960.0]
            cash_contact = {
                "status": "MEASURED_NATIVE_PROP_ANCHOR_TO_AUTHORED_HAND",
                "cash_anchor": cash_grips[0].name,
                "cash_anchor_world_m": list(cash_point),
                "authored_hand_world_m": list(hand_point),
                "cash_image_uv_top_left": cash_image_uv,
                "hand_image_uv_top_left": hand_uv,
                "projection_delta_canvas": projection_delta,
                "projection_error_canvas": math.hypot(*projection_delta),
                "cash_behind_hand_camera_depth_m": _depth(scene, cash_point) - _depth(scene, hand_point),
                "point_separation_world_m": (cash_point - hand_point).length,
                "surface_triangle_verified": False,
                "contact_pass": False,
                "whole_hand_collision_pass": False,
            }
        cash_canvas = receipt["landmarks"]["cash_pinch"]["canvas"]
        receipt["editorial_staging"] = {
            "source_frame": frame,
            "authored_drawing_source_frame": spec["reference_frame"],
            "whole_pose_placement": "SOURCE_OBSERVED_HELD_DRAWING_WITH_FRAME_SPECIFIC_MEASURED_SIMILARITY",
            "actor_depth_anchor": stand.name, "feet_visible": False,
            "metric_height_or_support_pass": False,
            "cash_grip_canvas_540x960": cash_canvas,
            "cash_grip_uv_top_left": [cash_canvas[0] / 540.0, cash_canvas[1] / 960.0],
            "cash_persistence_required": True,
            "shared_source_track": spec["placement_evidence"],
            "cash_native_present": len(cash_grips) == 1,
            "cash_contact_candidate": cash_contact,
        }
    bpy.context.view_layer.update()
    camera_after = {"matrix": _matrix(scene.camera), "lens": scene.camera.data.lens,
                    "shift": [scene.camera.data.shift_x, scene.camera.data.shift_y],
                    "dof": [scene.camera.data.dof.use_dof, scene.camera.data.dof.focus_distance,
                            scene.camera.data.dof.aperture_fstop]}
    if _sha(camera_before) != _sha(camera_after):
        raise RuntimeError("Character method probe changed the native environment camera")
    changed = [name for name, matrix in native_before.items()
               if name not in scene.objects or _matrix(scene.objects[name]) != matrix]
    if changed:
        raise RuntimeError("Character method probe moved existing native objects: " + repr(changed[:8]))
    receipt["environment_transforms_unchanged"] = True
    receipt["environment_camera_sha256"] = _sha(camera_after)
    receipt["protected_native_object_count"] = len(native_before)
    receipt["foundation_status"] = "NATIVE_METHOD_CANARY_NOT_ENVIRONMENT_OR_CHARACTER_ACCEPTANCE"
    result["pose_diagnostic_only"] = True
    result["character_method_canary"] = receipt
    result["character_method_pass"] = False
    drawing.root["canary_receipt_json"] = json.dumps(receipt, sort_keys=True)
    scene["character_method_canary_json"] = json.dumps(receipt, sort_keys=True)
    return receipt
