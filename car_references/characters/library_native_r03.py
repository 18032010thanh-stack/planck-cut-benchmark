"""Generic native vector actor builder for the gated V01 production stage.

This accepts explicit library pose specs, custom palettes, and hand-only
drawings. It reuses art_v3.Drawing and the reviewed frustum/group/contact
primitives. It never fills a missing view or state automatically. The
production entry requires its environment gate. The separate diagnostic
entry has no gate ID and marks every output as method-only evidence.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re

from .artwork_r01 import PALETTE
from .native_candidate import _foundation, _point, transform_path, export_landmarks, LAYER_DEPTH_M
from .palette_calibration_r02 import calibrate_palette
from .support_math import check_uniform_scale


def _expand_stroke_subpaths(rows):
    """Preserve authored pen lifts without changing the retained primitive.

    art_v3.parse_path has one spline per call. Passing a second M would
    silently connect separate finger creases or glasses rims. A filled
    compound path has an unspecified fill rule here and is rejected.
    """
    expanded = []
    for row in rows:
        paths = [part.strip() for part in re.findall(r"M[^M]*",row["path"])]
        if not paths or not row["path"].lstrip().startswith("M"):
            raise ValueError("An authored contour must start with M: "+row["name"])
        if len(paths)>1 and not row["stroke"]:
            raise ValueError("Filled compound contour needs explicit native fill design: "+row["name"])
        for index,path in enumerate(paths):
            item = dict(row,path=path)
            if len(paths)>1:
                item["name"] = row["name"]+" subpath "+str(index+1)
                item["semantic_parent"] = row["name"]
            expanded.append(item)
    return expanded


def _material(role, colors, signature):
    import bpy
    name = "CAR_LIB_R03_" + signature[:10] + "_" + role
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    color = colors[role]
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.diffuse_color = (*(min(1.0,max(0.0,v)) for v in color),1.0)
    nodes = material.node_tree.nodes
    nodes.clear()
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (*color,1.0)
    emission.inputs["Strength"].default_value = 1.0
    output = nodes.new("ShaderNodeOutputMaterial")
    material.node_tree.links.new(emission.outputs[0],output.inputs["Surface"])
    material["character_palette_signature"] = signature
    material["palette_role"] = role
    material["native_visual_pass"] = False
    return material


def build_native_pose(scene, frame, actor_id, drawing_id, spec, depth_m,
                      placement, activation_id):
    """Build a production candidate only with the supplied environment gate.

    Contact bindings are applied by the production orchestrator afterward.
    This public entry never accepts or creates a diagnostic substitute gate.
    """
    return _build_native_pose(scene, frame, actor_id, drawing_id, spec, depth_m,
                              placement, activation_id, diagnostic=False)


def build_native_diagnostic(scene, frame, actor_id, spec, depth_m):
    """Build one explicitly sourced method proof without production activation.

    The caller must bind the native support/contact planes and set the scene
    result's pose_diagnostic_only flag before packing. Every created object
    already carries that flag, and the receipt contains no environment gate.
    """
    if not isinstance(spec,dict) or spec.get("placement_evidence",{}).get("frame")!=frame:
        raise ValueError("A method proof requires this frame's source placement evidence")
    if not spec.get("drawing_id") or not spec.get("source_sha256"):
        raise ValueError("A method proof needs an explicit source drawing and reference hash")
    return _build_native_pose(scene, frame, actor_id, spec["drawing_id"], spec, depth_m,
                              spec["measured_placement"], None, diagnostic=True)


def _build_native_pose(scene, frame, actor_id, drawing_id, spec, depth_m,
                       placement, activation_id, *, diagnostic):
    """Shared native construction; public entries keep their distinct gates."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Native actors are constructed only in GitHub Blender")
    if diagnostic:
        if activation_id is not None:
            raise ValueError("A method proof must not receive a production gate ID")
    elif not activation_id:
        raise ValueError("An environment quality gate ID is required")
    if int(frame) != frame or not spec["frames"][0] <= frame <= spec["frames"][1]:
        raise ValueError("Actor pose evaluated outside its source action")
    if not math.isfinite(depth_m) or depth_m <= 0:
        raise ValueError("Native actor depth must be finite and positive")
    required = {"scale","rotation_degrees","translation_canvas","pivot_canvas"}
    if not isinstance(placement,dict) or set(placement) != required:
        raise ValueError("An explicit measured similarity placement is required")
    check_uniform_scale((placement["scale"],)*3)
    semantic_rows = spec["factory"]()
    if not semantic_rows or len({r["name"] for r in semantic_rows}) != len(semantic_rows):
        raise ValueError("A library drawing needs nonempty uniquely named contours")
    rows = _expand_stroke_subpaths(semantic_rows)
    palette = dict(PALETTE)
    palette.update(spec.get("palette",{}))
    used = {row["color"] for row in rows}|{"ink"}
    if not used <= palette.keys():
        raise ValueError("Missing palette roles: "+repr(sorted(used-palette.keys())))
    colors,color_receipt = calibrate_palette(scene,{role:palette[role] for role in used})
    import bpy
    from mathutils import Matrix,Vector
    base = _foundation()
    name = "CAR ACTOR R03 "+actor_id+" "+drawing_id+" F"+str(int(frame))
    if bpy.data.collections.get(name):
        raise ValueError("Duplicate actor drawing in native frame")
    drawing = base.Drawing(scene,name,depth_m,int(frame))
    corners = [v*(depth_m/-v.z) for v in scene.camera.data.view_frame(scene=scene)]
    xmin,xmax = min(v.x for v in corners),max(v.x for v in corners)
    ymin,ymax = min(v.y for v in corners),max(v.y for v in corners)
    ux,uy = (xmax-xmin)/540.0,(ymax-ymin)/960.0
    if abs(ux-uy)>1e-6*max(ux,uy):
        raise ValueError("Native actor expects the square-pixel portrait canvas")
    drawing.unit = uy
    drawing.root.matrix_world = scene.camera.matrix_world @ Matrix.Translation(
        Vector(((xmin+xmax)/2,(ymin+ymax)/2,-depth_m)))
    native_parent_name=spec.get("native_parent_anchor")
    if native_parent_name:
        parent=scene.objects.get(native_parent_name)
        if parent is None:
            raise RuntimeError("Authored actor requires its existing native carrier: "+native_parent_name)
        # Keep the source-aligned centre-time projection. Native vehicle
        # shutter keys then move the actor with the cabin, avoiding a static
        # world card while the car and camera move during the exposure.
        world=drawing.root.matrix_world.copy()
        drawing.root.parent=parent
        drawing.root.matrix_world=world
    drawing.root["actor_content_included"] = True
    drawing.root["actor_id"] = actor_id
    drawing.root["drawing_id"] = drawing_id
    if not diagnostic:
        drawing.root["character_activation_gate_id"] = activation_id
    else:
        drawing.root["pose_diagnostic_only"] = True
        drawing.root["diagnostic_kind"] = "SOURCE_METHOD_LIBRARY_CANARY"
    drawing.root["source_reference_frame"] = spec["reference_frame"]
    drawing.root["native_visual_pass"] = False
    drawing.root["native_motion_pass"] = False
    drawing.root["probe_only"] = bool(diagnostic)
    drawing.root["world_units_per_canvas_unit"] = uy
    drawing.root["production_status"] = ("NATIVE_METHOD_DIAGNOSTIC_PENDING_QA" if diagnostic
                                         else "ACTOR_PRODUCTION_CANDIDATE_PENDING_QA")
    flags = {"visible_transmission":True}
    flags.update(spec.get("native_visibility_flags",{}))
    for row in rows:
        pivot = _point(spec["head_pivot"] if row["group"] in {"head","face"}
                       else spec["body_pivot"],placement)
        before = len(drawing.layers)
        # The retained primitive creates a temporary base material before
        # assigning the role-specific native material. Unknown new actor
        # roles use an ordinary base placeholder, never a missing color key.
        primitive_color = row["color"] if row["color"] in base.PALETTE else "skin"
        drawing.shape(row["name"],transform_path(row["path"],**placement),
                      primitive_color,row["layer"],row["group"],tuple(pivot),
                      outline=row["outline_width"]*placement["scale"],stroke=row["stroke"])
        for obj in drawing.layers[before:]:
            ink = obj["shape_role"] == "ink stroke"
            obj.location.z = row["layer"]*LAYER_DEPTH_M+(LAYER_DEPTH_M*.2 if ink else 0.0)
            obj.data.materials.clear()
            # A stroke-only chain, cap seam or skin crease can use its own
            # role. Only an outline around a filled shape defaults to ink.
            material_role = row["color"] if row["stroke"] else "ink" if ink else row["color"]
            obj.data.materials.append(_material(material_role,colors,color_receipt["signature"]))
            obj["actor_content_included"] = True
            if diagnostic:
                obj["pose_diagnostic_only"] = True
                obj["native_candidate_only"] = True
            obj["actor_id"] = actor_id
            obj["drawing_id"] = drawing_id
            obj["character_part"] = row["group"]
            obj["source_semantic_label"] = row.get("semantic_parent",row["name"])
            obj["exclude_from_phone_capture"] = bool(spec.get("exclude_from_phone_capture",False))
            for flag,value in flags.items():
                if hasattr(obj,flag):
                    setattr(obj,flag,bool(value))
    if "face" in drawing.groups:
        if "head" not in drawing.groups:
            raise ValueError("Facial contours require an authored head group")
        face = drawing.groups["face"]
        face.parent = drawing.groups["head"]
        face.matrix_parent_inverse = Matrix.Identity(4)
        face.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    cabin_head_pose = None
    if spec.get("native_cabin_head_roof_fit_r13"):
        from .cabin_head_roof_fit_r13 import fit_geometry
        cabin_head_pose = fit_geometry(scene, drawing, spec)
    receipt = {
        "schema":"CAR_V01_NATIVE_ACTOR_DIAGNOSTIC_R03" if diagnostic else "CAR_V01_NATIVE_ACTOR_LIBRARY_R03",
        "frame":int(frame),
        "actor_id":actor_id,"drawing_id":drawing_id,"view":spec["view"],
        "expression":spec["expression"],"source_reference_frame":spec["reference_frame"],
        "source_video_sha256":spec.get("source_sha256","f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"),
        "artwork_sha256":hashlib.sha256(json.dumps(semantic_rows,sort_keys=True).encode()).hexdigest(),
        "placement":placement,"native_depth_m":depth_m,
        "semantic_contours":len(semantic_rows),"native_path_components":len(rows),
        "native_curve_objects":len(drawing.layers),
        "landmarks":export_landmarks(drawing,spec,placement),
        "native_dependencies":spec.get("native_dependencies",[]),
        "support_status":spec["support_status"],"gaze_status":spec["gaze_status"],
        "display_palette_calibration":color_receipt,
        "actor_content_included":True,
        "native_parent_anchor":native_parent_name,
        "native_shutter_carrier_attachment":bool(native_parent_name),
        "exclude_from_phone_capture":bool(spec.get("exclude_from_phone_capture",False)),
        "native_visual_pass":False,"native_motion_pass":False,
        "status":("SOURCE_METHOD_DIAGNOSTIC_PENDING_NATIVE_QA" if diagnostic
                  else "ACTOR_PRODUCTION_CANDIDATE_PENDING_IMAGE_AND_MOTION_QA"),
    }
    if cabin_head_pose is not None:
        receipt["native_cabin_head_roof_fit_r13"] = cabin_head_pose
    if diagnostic:
        receipt["pose_diagnostic_only"] = True
        receipt["production_activation"] = False
        receipt["source_placement_evidence"] = spec["placement_evidence"]
    else:
        receipt["environment_gate_id"] = activation_id
    return drawing,receipt
