"""GitHub-only Blender bridge for the explicitly unaccepted R01 actor artwork.

It reuses art_v3.Drawing, native Bézier splines and its fill/ink construction.
It does not import the old film's timing, 599-frame animation, pose placement,
or make_shape_key() helper (which contains Dream House-specific frame numbers).
Nothing is rendered, composited, or attached to a production job automatically.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re

from .artwork_r01 import PALETTE, POSES
from .support_math import check_uniform_scale

_FOUNDATION = None
_NUMBER = re.compile(r"[MLCQZ]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?")
LAYER_DEPTH_M = 0.00001


def _foundation():
    global _FOUNDATION
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Character construction/rendering runs in GitHub Blender only")
    if _FOUNDATION is None:
        root = Path(__file__).resolve().parents[2]
        path = root / "V2/foundation/art_v3/drawing.py"
        spec = importlib.util.spec_from_file_location("car_references_characters_art_v3_drawing", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _FOUNDATION = module
    return _FOUNDATION


def _material(key, calibrated_colors, signature):
    import bpy
    if key not in calibrated_colors:
        raise ValueError("Undefined character palette role: " + key)
    name = "CAR_CHAR_R02_" + signature[:10] + "_" + key
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    linear = calibrated_colors[key]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*(min(1.0, max(0.0, value)) for value in linear), 1.0)
    nodes = mat.node_tree.nodes
    nodes.clear()
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (*linear, 1.0)
    emission.inputs["Strength"].default_value = 1.0
    output = nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(emission.outputs[0], output.inputs["Surface"])
    mat["palette_source"] = "V01 manual flat-colour observation; no raster texture"
    mat["display_calibration_signature"] = signature
    mat["native_appearance_reviewed"] = False
    return mat


def transform_path(path, scale=1.0, rotation_degrees=0.0,
                   translation_canvas=(0.0, 0.0), pivot_canvas=(0.0, 0.0)):
    """One similarity transform for the complete authored pose; never XY squash."""
    scale = check_uniform_scale((scale, scale, scale))
    angle = math.radians(float(rotation_degrees))
    if not math.isfinite(angle):
        raise ValueError("Non-finite artwork angle")
    cosine, sine = math.cos(angle), math.sin(angle)
    px, py = (float(v) for v in pivot_canvas)
    dx, dy = (float(v) for v in translation_canvas)
    tokens = _NUMBER.findall(path)
    result, i = [], 0
    while i < len(tokens):
        command = tokens[i]
        i += 1
        count = {"M": 2, "L": 2, "C": 6, "Q": 4, "Z": 0}[command]
        values = [float(v) for v in tokens[i:i + count]]
        if len(values) != count or not all(math.isfinite(v) for v in values):
            raise ValueError("Incomplete/non-finite authored path")
        i += count
        result.append(command)
        for j in range(0, count, 2):
            x, y = values[j] - px, values[j + 1] - py
            result.extend((format(px + scale * (cosine * x - sine * y) + dx, ".9g"),
                           format(py + scale * (sine * x + cosine * y) + dy, ".9g")))
    return " ".join(result)


def _point(point, placement):
    # The same similarity transform as the contour, exported independently.
    px, py = placement["pivot_canvas"]
    x, y = point[0] - px, point[1] - py
    a = math.radians(placement["rotation_degrees"])
    c, s, z = math.cos(a), math.sin(a), placement["scale"]
    dx, dy = placement["translation_canvas"]
    return [px + z * (c * x - s * y) + dx, py + z * (s * x + c * y) + dy]


def move_group_to_camera_depth(drawing, group_name, depth_m):
    """Place a separately authored part at native prop depth, holding its image.

    This is a camera-centred uniform homothety, not limb-width deformation.
    It establishes one part's depth only.  A separate metric arm construction,
    wrist continuity and whole-hand collision review are still compulsory.
    """
    from mathutils import Matrix
    import bpy
    if not math.isfinite(depth_m) or depth_m <= 0:
        raise ValueError("Part depth must be finite and in front of the camera")
    obj = drawing.groups[group_name]
    bpy.context.view_layer.update()
    camera = drawing.scene.camera.matrix_world.copy()
    inverse = camera.inverted()
    actual = -(inverse @ obj.matrix_world.translation).z
    if actual <= 0:
        raise ValueError("Authored group is behind the camera")
    ratio = depth_m / actual
    obj.matrix_world = camera @ Matrix.Scale(ratio, 4) @ inverse @ obj.matrix_world
    obj["native_depth_candidate_m"] = depth_m
    obj["uniform_depth_compensation"] = ratio
    obj["contact_pass"] = False
    bpy.context.view_layer.update()
    return {"group": group_name, "old_depth_m": actual, "new_depth_m": depth_m,
            "projection_preserved_by_uniform_scale": ratio,
            "metric_arm_validated": False, "contact_pass": False}


def _world_canvas(drawing, point, group="head", layer=0.0):
    from mathutils import Vector
    obj = drawing.groups[group]
    if obj.get("canvas_bound_to_contact_plane"):
        from .contact_planes_r02 import point_on_bound_plane
        original=point_on_bound_plane(drawing,point,group,layer)
        if obj.get("surface_conform_native_object"):
            from .seated_panel_articulation_r04 import conformed_landmark
            return conformed_landmark(drawing,group,original,layer)
        if obj.get("rigid_source_art_transform"):
            from mathutils import Matrix
            values=list(obj["rigid_source_art_transform"])
            matrix=Matrix([values[i:i+4] for i in range(0,16,4)])
            return matrix@original
        return original
    pivot = obj["drawing_pivot"]
    local = Vector(((point[0] - pivot[0]) * drawing.unit,
                    (pivot[1] - point[1]) * drawing.unit, layer * LAYER_DEPTH_M))
    return obj.matrix_world @ local


def export_landmarks(drawing,pose,placement):
    from bpy_extras.object_utils import world_to_camera_view
    output={};points=dict(pose["head_landmarks_canvas"])
    points.update({"eye_"+key:value for key,value in pose["eye_centres_canvas"].items()})
    groups={name:"head" for name in points}
    points.update(pose["contact_landmarks_canvas"]);groups.update(pose["contact_groups"])
    for name,source_point in points.items():
        source_canvas=_point(source_point,placement)
        world=_world_canvas(drawing,source_canvas,groups[name],pose["contact_layers"].get(name,0.))
        uv=world_to_camera_view(drawing.scene,drawing.scene.camera,world)
        group=drawing.groups[groups[name]]
        contact_adapted=bool(group.get("rigid_source_art_transform") or group.get("surface_conform_native_object"))
        head_pose_adapted=bool(group.get("native_cabin_head_roof_fit_r13"))
        adapted=contact_adapted or head_pose_adapted
        canvas=[float(uv.x*540.),float((1.-uv.y)*960.)] if adapted else source_canvas
        output[name]={"canvas":canvas,"world_m":list(world),
                      "image_uv_top_left":[uv.x,1.-uv.y],"camera_depth_m":uv.z,
                      "part_group":groups[name],"basis":"AUTHORED_ARTWORK_LANDMARK_NOT_METRIC_ANATOMY"}
        if adapted:
            output[name].update(source_canvas=source_canvas,native_contact_adapted=contact_adapted,
                                source_deviation_canvas=math.dist(canvas,source_canvas))
        if head_pose_adapted:
            output[name]["native_head_pose_adapted"] = True
    return output


def build_candidate(scene, frame, pose_id, depth_m, *, diagnostic=False,
                    placement=None, group_depths=None):
    """Build an explicit native canary without changing camera or environment.

    Canonical frames can use their authored canvas directly.  Other frames
    require an explicit whole-pose placement, preventing accidental frozen
    artwork from being expanded across an unmeasured shot.  ``diagnostic=True``
    is mandatory until image, temporal and environment-integration QA complete.
    """
    if not diagnostic:
        raise ValueError("R01 artwork is diagnostic only; native QA has not accepted production")
    if pose_id not in POSES:
        raise ValueError("No authored pose for " + str(pose_id))
    pose = POSES[pose_id]
    frame = int(frame)
    if not pose["frames"][0] <= frame <= pose["frames"][1]:
        raise ValueError("Authored pose evaluated outside its observed action")
    if not math.isfinite(depth_m) or depth_m <= 0:
        raise ValueError("Actor depth must be finite and positive")
    if placement is None:
        if frame != pose["reference_frame"]:
            raise ValueError("A non-canonical frame requires an explicit source placement")
        placement = {"scale": 1.0, "rotation_degrees": 0.0,
                     "translation_canvas": [0.0, 0.0], "pivot_canvas": pose["head_pivot"]}
    else:
        placement = dict(placement)
        placement.setdefault("scale", 1.0)
        placement.setdefault("rotation_degrees", 0.0)
        placement.setdefault("translation_canvas", [0.0, 0.0])
        placement.setdefault("pivot_canvas", pose["head_pivot"])
    check_uniform_scale((placement["scale"],) * 3)
    base = _foundation()
    import bpy
    from mathutils import Matrix
    drawing_name = "CAR CHAR R01 " + pose_id + " F" + str(frame)
    if bpy.data.collections.get(drawing_name):
        raise ValueError("This candidate already exists in the native scene")
    drawing = base.Drawing(scene, drawing_name, depth_m, frame)
    # The old convenience root assumes zero lens shift.  S06 has a real
    # non-zero shift; use the actual native frustum without modifying it.
    from mathutils import Vector
    plane = [v * (depth_m / -v.z) for v in scene.camera.data.view_frame(scene=scene)]
    xmin, xmax = min(p.x for p in plane), max(p.x for p in plane)
    ymin, ymax = min(p.y for p in plane), max(p.y for p in plane)
    ux, uy = (xmax - xmin) / 540.0, (ymax - ymin) / 960.0
    if abs(ux - uy) > 1e-6 * max(ux, uy):
        raise ValueError("Actor canvas expects a 1080:1920 portrait image with square pixels")
    drawing.unit = uy
    drawing.root.matrix_world = scene.camera.matrix_world @ Matrix.Translation(
        Vector(((xmin + xmax) / 2, (ymin + ymax) / 2, -depth_m)))
    drawing.root["world_units_per_canvas_unit"] = uy
    drawing.root["canvas_camera_shift_accounted"] = True
    drawing.root["probe_only"] = True
    drawing.root["pose_diagnostic_only"] = True
    drawing.root["car_character_revision"] = "CAR_CHARACTER_METHOD_R01"
    drawing.root["source_video_sha256"] = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
    drawing.root["pose_id"] = pose_id
    drawing.root["head_view"] = pose["view"]
    drawing.root["expression_id"] = pose["expression"]
    drawing.root["reference_frame_observed"] = pose["reference_frame"]
    drawing.root["support_status"] = pose["support_status"]
    drawing.root["gaze_status"] = pose["gaze_status"]
    drawing.root["visual_pass"] = False
    drawing.root["motion_pass"] = False
    rows = pose["factory"]()
    from .palette_calibration_r02 import calibrate_palette
    used_colors = {row["color"] for row in rows} | {"ink"}
    palette = dict(PALETTE)
    palette.update(pose.get("palette", {}))
    calibrated_colors, palette_receipt = calibrate_palette(scene, {key: palette[key] for key in used_colors})
    names = [row["name"] for row in rows]
    if len(names) != len(set(names)):
        raise ValueError("Semantic contour labels must be unique within a pose")
    for row in rows:
        path = transform_path(row["path"], **placement)
        pivot = _point(pose["head_pivot"] if row["group"] in {"head", "face"}
                       else pose["body_pivot"], placement)
        before = len(drawing.layers)
        primitive_color = row["color"] if row["color"] in base.PALETTE else "skin"
        drawing.shape(row["name"], path, primitive_color, row["layer"],
                      row["group"], tuple(pivot),
                      outline=row["outline_width"] * placement["scale"], stroke=row["stroke"])
        for obj in drawing.layers[before:]:
            is_ink = obj["shape_role"] == "ink stroke"
            obj.location.z = row["layer"] * LAYER_DEPTH_M + (LAYER_DEPTH_M * .2 if is_ink else 0.0)
            obj.data.materials.clear()
            obj.data.materials.append(_material("ink" if is_ink else row["color"],
                                                calibrated_colors, palette_receipt["signature"]))
            obj["pose_id"] = pose_id
            obj["character_part"] = row["group"]
            obj["native_candidate_only"] = True
            # Actual glazing must transmit the camera ray to native artwork.
            # Reflection/shadow participation remains a per-shot QA question.
            if hasattr(obj, "visible_transmission"):
                obj.visible_transmission = True
    # Facial features inherit every head transform.  Their local pivot is
    # identical, so parenting with an identity basis preserves all coordinates.
    face, head = drawing.groups["face"], drawing.groups["head"]
    face.parent = head
    face.matrix_parent_inverse = Matrix.Identity(4)
    face.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    depth_records = [move_group_to_camera_depth(drawing, key, float(value))
                     for key, value in (group_depths or {}).items()]
    bpy.context.view_layer.update()
    receipt = {
        "display_palette_calibration": palette_receipt,
        "schema": "CAR_CHARACTER_NATIVE_CANARY_R01", "frame": frame,
        "pose_id": pose_id, "pose_diagnostic_only": True,
        "authored_source_frame": pose["reference_frame"], "placement": placement,
        "curve_objects": len(drawing.layers), "semantic_contours": len(rows),
        "artwork_sha256": hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
        "layer_spacing_m": LAYER_DEPTH_M,
        "native_curve_topology": [{"name": obj.name,
            "semantic_label": obj["shape_label"], "role": obj["shape_role"],
            "cyclic": obj.data.splines[0].use_cyclic_u,
            "point_count": len(obj.data.splines[0].bezier_points)} for obj in drawing.layers],
        "landmarks": export_landmarks(drawing, pose, placement),
        "part_depths": depth_records, "required_native_anchors": pose["native_dependencies"],
        "unresolved": [pose["warning"], pose["support_status"], pose["gaze_status"],
            "Native source-aligned image/pose/line review is not yet complete.",
            "Metric joint lengths, anatomical handedness and full hand/body collision need integration proof."],
        "visual_pass": False, "motion_pass": False, "contact_pass": False,
    }
    drawing.root["canary_receipt_json"] = json.dumps(receipt, sort_keys=True)
    return drawing, receipt


def key_state_visibility(objects, frame_start, frame_end_inclusive, visible_intervals):
    """Author held drawings/expression replacements as exact native states."""
    import bpy  # Establish that this entry point is used inside native Blender.
    del bpy
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Native character keys must be authored on GitHub")
    keys = {frame_start - 1: False, frame_start: False, frame_end_inclusive + 1: False}
    previous_end = frame_start - 1
    for start, end in sorted(visible_intervals):
        if start < frame_start or end > frame_end_inclusive or end < start or start <= previous_end:
            raise ValueError("Overlapping/out-of-scope expression exposure")
        keys[start] = True
        keys[end + 1] = False
        previous_end = end
    for obj in objects:
        if obj.animation_data and obj.animation_data.action:
            for curve in list(obj.animation_data.action.fcurves):
                if curve.data_path in {"hide_render", "hide_viewport"}:
                    obj.animation_data.action.fcurves.remove(curve)
        for frame, visible in sorted(keys.items()):
            obj.hide_render = not visible
            obj.hide_viewport = not visible
            obj.keyframe_insert(data_path="hide_render", frame=frame)
            obj.keyframe_insert(data_path="hide_viewport", frame=frame)
        for curve in obj.animation_data.action.fcurves:
            if curve.data_path in {"hide_render", "hide_viewport"}:
                for key in curve.keyframe_points:
                    key.interpolation = "CONSTANT"


def add_morph_target(drawing, semantic_label, target_name, target_path,
                     observed_values, *, source_view, target_view,
                     source_contact_state, target_contact_state):
    """Native local contour morph, allowed only within the same view/contact.

    A different head view, grip or topological state requires a replacement
    drawing.  Both fill and ink receive the same authored target.  Unlike the
    preserved Dream House helper, this function contains no film frame numbers.
    """
    if source_view != target_view or source_contact_state != target_contact_state:
        raise ValueError("View/contact change requires separately authored artwork")
    if not observed_values:
        raise ValueError("Morph requires explicit source-derived exposure values")
    previous_frame = None
    for frame, value in observed_values:
        if not math.isfinite(float(frame)) or not math.isfinite(float(value)) or not 0 <= value <= 1:
            raise ValueError("Invalid morph exposure value")
        if previous_frame is not None and frame <= previous_frame:
            raise ValueError("Morph exposure frames must be strictly increasing")
        previous_frame = frame
    base = _foundation()
    rows, closed = base.parse_path(target_path)
    family = [obj for obj in drawing.layers if obj.get("shape_label") == semantic_label]
    if not family:
        raise KeyError(semantic_label)
    # Validate all members before writing any native target.
    for obj in family:
        spline = obj.data.splines[0]
        if len(rows) != len(spline.bezier_points) or closed != spline.use_cyclic_u:
            raise ValueError("Semantic contour topology changed; replace the drawing")
        if drawing.root.get("head_view") != source_view:
            raise ValueError("Morph view does not match its drawing")
        if obj.data.shape_keys and obj.data.shape_keys.key_blocks.get(target_name):
            raise ValueError("Duplicate native morph target")
    for obj in family:
        if obj.data.shape_keys is None:
            obj.shape_key_add(name="Basis", from_mix=False)
        key = obj.shape_key_add(name=target_name, from_mix=False)
        px, py = obj.parent["drawing_pivot"]
        for target, row in zip(key.data, rows):
            for attr, field in (("co", "p"), ("handle_left", "l"), ("handle_right", "r")):
                x, y = row[field]
                z = getattr(target, attr).z
                setattr(target, attr, ((x - px) * drawing.unit, (py - y) * drawing.unit, z))
        for frame, value in observed_values:
            key.value = value
            key.keyframe_insert(data_path="value", frame=frame)
        for curve in obj.data.shape_keys.animation_data.action.fcurves:
            if curve.data_path == 'key_blocks["' + target_name + '"].value':
                for point in curve.keyframe_points:
                    point.interpolation = "LINEAR"
    return [obj.name for obj in family]
