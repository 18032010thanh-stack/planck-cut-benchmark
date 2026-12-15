"""Gated, fail-closed V01 actor production entry point.

Call build_actors(scene,result,frame) after the environment leakage check,
before native auxiliary scenes/save/pack. The caller supplies its verified
environment QA gate in result['character_activation']. This does not reuse
the method-canary flag: actor production is a separate stage with explicit
coverage receipts and pending visual/motion QA.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import math
import os

from .timeline_r03 import resolve_visible_roles


class IncompleteActorFrame(RuntimeError):
    def __init__(self,frame,shot_id,missing):
        self.frame,self.shot_id,self.missing = frame,shot_id,missing
        super().__init__("Incomplete V01 actor frame: "+json.dumps(
            {"frame":frame,"shot_id":shot_id,"missing":missing},sort_keys=True))


def _library_spec(actor,shot_id,frame):
    name = "."+actor+"_pose_library_r03"
    try:
        module = importlib.import_module(name,__package__)
    except ModuleNotFoundError as error:
        if error.name == __package__+name:
            return None
        raise
    return module.get_pose_spec(shot_id,frame)


def inspect_frame_coverage(frame,shot_id):
    """Pure preflight for planning; never generates a fallback character."""
    timeline = resolve_visible_roles(frame,shot_id)
    entries,missing = [],[]
    for role in timeline["roles"]:
        spec = _library_spec(role["actor_id"],shot_id,frame)
        issues = []
        if spec is None:
            issues.append("AUTHORED_DRAWING_OR_STATE_MISSING")
        else:
            if not spec.get("measured_placement") or not spec.get("placement_evidence"):
                issues.append("SOURCE_PLACEMENT_TRACK_MISSING")
            binding = spec.get("contact_binding_status")
            supported = {"NATIVE_PHONE_PLANE_CANDIDATE_R02",
                         "NATIVE_RETAINED_CASH_ANCHOR_COMPARISON_REQUIRED",
                         "NO_VISIBLE_SURFACE_CONTACT",
                         "NATIVE_GROUNDED_VERTICAL_ART_PLANE",
                         "NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE",
                         "NATIVE_KNEELING_GROUND_AND_TOOL_PLANES",
                         "NATIVE_SEATED_OUTLINE_AND_PANEL_CONTACTS",
                         "NATIVE_S20_LEANING_WINDOW_ART_PLANE",
                         "NATIVE_S22_OUTSIDE_WINDOW_GESTURE_LAYERS",
                         "NATIVE_F496_LAYERED_DRIVING_CONTACT_ART",
                         "EXPLICIT_NATIVE_PLANE_CONTACTS"}
            if binding not in supported:
                issues.append("CONTACT_BINDING_MISSING_OR_UNRESOLVED")
            if binding == "EXPLICIT_NATIVE_PLANE_CONTACTS" and not spec.get("native_plane_contacts"):
                issues.append("NATIVE_PLANE_CONTACT_DESCRIPTORS_MISSING")
            if not spec.get("depth_anchor") and spec.get("depth_policy")!="BEHIND_REAL_PHONE_CASE_FOR_SOURCE_DOF":
                issues.append("NATIVE_DEPTH_BINDING_MISSING")
        entry = {"actor_id":role["actor_id"],"drawing_family":role["drawing_family"],
                 "drawing_id":spec.get("drawing_id") if spec else None,
                 "missing":issues,"visible_part_scope":role["visible_part_scope"]}
        entries.append(entry)
        if issues:
            missing.append(entry)
    return {"frame":int(frame),"shot_id":shot_id,"timeline":timeline,
            "roles":entries,"missing":missing,"source_coverage_ready":not missing,
            "native_scene_bindings_checked":False,"quality_pass":False}


def _anchor(scene,name):
    # These are the explicit aliases retained by environment.py, not new
    # locators. Cabin anchors are owned by the licensed native vehicle.
    aliases = {"driver_seat":"seat_driver","passenger_seat":"seat_passenger",
               "steering_wheel":"steering_center","driver_window":"door_window_driver"}
    names = {name,aliases.get(name,name)}
    matches = [obj for obj in scene.objects if obj.get("interaction_id") in names
               or obj.get("object_id") in names or obj.name in names]
    if len(matches)!=1:
        raise RuntimeError("Expected one existing native anchor: "+name)
    return matches[0]


def _depth(scene,point):
    return -(scene.camera.matrix_world.inverted() @ point).z


def _surface_mesh(scene,descriptor):
    if isinstance(descriptor,str):
        matches = [scene.objects.get(descriptor)]
    elif descriptor.get("source_part_contains") and descriptor.get("owner_root"):
        owner = scene.objects.get(descriptor["owner_root"])
        if owner is None:
            raise RuntimeError("Required native surface owner is missing: "+descriptor["owner_root"])
        matches = [obj for obj in owner.children_recursive if obj.type=="MESH"
                   and descriptor["source_part_contains"] in str(obj.get("sourcePart",""))]
        counts=descriptor.get("topology_counts")
        if counts is not None:
            if (not isinstance(counts,(list,tuple)) or len(counts)!=3
                    or any(isinstance(v,bool) or int(v)!=v or v<=0 for v in counts)):
                raise ValueError("A native surface topology selector needs vertex, polygon and loop counts")
            matches=[obj for obj in matches
                     if (len(obj.data.vertices),len(obj.data.polygons),len(obj.data.loops))==tuple(counts)]
            if descriptor.get("triangles_only",False):
                matches=[obj for obj in matches if all(len(p.vertices)==3 for p in obj.data.polygons)]
    else:
        raise ValueError("Contact surface needs an exact mesh name or owned sourcePart selector")
    if len(matches)!=1 or matches[0] is None or matches[0].type!="MESH":
        raise RuntimeError("Required unique native contact mesh is missing or ambiguous: "+str(descriptor))
    return matches[0]


def _surface_hit(scene,surface,canvas):
    import bpy
    from .contact_planes_r02 import _canvas_ray
    mesh = _surface_mesh(scene,surface)
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    inverse = evaluated.matrix_world.inverted()
    ray = _canvas_ray(scene,canvas)
    hit,point,normal,polygon = evaluated.ray_cast(
        inverse @ scene.camera.matrix_world.translation,
        (inverse.to_3x3() @ ray).normalized())
    if not hit:
        raise RuntimeError("Authored contact ray misses the native surface: "+mesh.name)
    return {"mesh":mesh,"point":evaluated.matrix_world @ point,
            "normal":(inverse.transposed().to_3x3() @ normal).normalized(),
            "polygon":int(polygon)}


def _prepare_native_binding(scene,spec):
    from mathutils import Vector
    from .native_candidate import _point
    binding = {"kind":spec["contact_binding_status"],"planes":[]}
    placement = spec["measured_placement"]
    if binding["kind"]=="NATIVE_GROUNDED_VERTICAL_ART_PLANE":
        from .grounded_actor_plane_r03 import prepare
        binding=prepare(scene,spec,placement)
    elif binding["kind"]=="NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE":
        from .single_sole_actor_plane_r03 import prepare
        binding=prepare(scene,spec,placement)
    elif binding["kind"]=="NATIVE_KNEELING_GROUND_AND_TOOL_PLANES":
        from .kneeling_actor_plane_r03 import prepare
        binding=prepare(scene,spec,placement)
    elif binding["kind"]=="NATIVE_SEATED_OUTLINE_AND_PANEL_CONTACTS":
        from .seated_actor_plane_r03 import prepare
        binding=prepare(scene,spec,placement)
    elif binding["kind"]=="NATIVE_F496_LAYERED_DRIVING_CONTACT_ART":
        from .driving_contact_art_r10 import prepare
        binding=prepare(scene,spec,placement)
    elif binding["kind"]=="NATIVE_S22_OUTSIDE_WINDOW_GESTURE_LAYERS":
        from .s22_window_layers_r15 import prepare
        binding=prepare(scene,spec,placement)
    elif binding["kind"]=="NATIVE_S20_LEANING_WINDOW_ART_PLANE":
        from .window_lean_art_r08 import prepare
        binding=prepare(scene,spec,placement)
    elif spec.get("vertical_native_art_plane"):
        from .vertical_actor_plane_r03 import prepare
        binding=prepare(scene,spec,placement)
    elif spec.get("depth_policy")=="BEHIND_REAL_PHONE_CASE_FOR_SOURCE_DOF":
        from ..video01.physical_phone import BODY_NAME
        point = _point(spec["contact_landmarks_canvas"]["phone_finger_back"],placement)
        hit = _surface_hit(scene,BODY_NAME,point)
        binding["depth_m"] = max(_depth(scene,hit["mesh"].matrix_world @ Vector(v))
                                 for v in hit["mesh"].bound_box)+.006
        binding["planes"].append(dict(hit,group="phone_fingers_near",clearance_m=.0015))
    elif spec.get("depth_policy")=="S23_SOURCE_CROPPED_OWNER_ACTUAL_PAVEMENT_BOUND_R17":
        from .s23_owner_crop_depth_r17 import prepare
        record=prepare(scene,spec)
        binding["depth_m"]=record["actor_depth_m"]
        binding["source_crop_actor_depth"]=record
    elif spec.get("depth_policy")=="SHARED_S24_SOURCE_CROP_PAVEMENT_BOUND":
        from .s24_actor_depth_r03 import prepare
        record=prepare(scene,spec["placement_evidence"]["frame"])
        binding["depth_m"]=record["actor_depth_m"]
        binding["source_crop_actor_depth"]=record
    else:
        stand = _anchor(scene,spec["depth_anchor"])
        binding["depth_m"] = _depth(scene,stand.matrix_world.translation)
        binding["depth_anchor"] = stand.name
    if spec.get("depth_policy") == "BODY_BEHIND_ACTUAL_HELD_CASH":
        from .held_cash_actor_depth_r08 import prepare
        record = prepare(scene, spec, binding["depth_m"])
        binding["depth_m"] = record["actor_depth_m"]
        binding["held_cash_actor_depth"] = record
    if binding["depth_m"]<=0:
        raise RuntimeError("Source actor depth anchor is behind the camera")
    if binding["kind"]=="NATIVE_RETAINED_CASH_ANCHOR_COMPARISON_REQUIRED":
        binding["cash_anchor"] = _anchor(scene,"seller_cash_grip_left")
    # A supported floor/airborne construction must not silently drop an
    # additional tool or wheel grip. Prepare every declared contact before
    # constructing any curve, regardless of the body's depth policy.
    if spec.get("native_plane_contacts"):
        for item in spec["native_plane_contacts"]:
            if item["landmark"] in binding.get("prepared_contact_landmarks", []):
                continue
            canvas = _point(spec["contact_landmarks_canvas"][item["landmark"]],placement)
            surface = item.get("surface") or item.get("mesh_name")
            hit = _surface_hit(scene,surface,canvas)
            binding["planes"].append(dict(hit,group=item["group"],clearance_m=item["clearance_m"]))
    return binding


def _matrix(obj):
    return [list(row) for row in obj.matrix_world]


def _camera_signature(scene):
    camera = scene.camera
    return {"matrix":_matrix(camera),"lens":camera.data.lens,
            "shift":[camera.data.shift_x,camera.data.shift_y],
            "dof":[camera.data.dof.use_dof,camera.data.dof.focus_distance,
                   camera.data.dof.aperture_fstop]}


def build_actors(scene,result,frame):
    """Build all source-visible actors for one native shot component.

    Missing states, placements and mandatory contacts fail before creating
    artwork. Scene-dependent surfaces are also resolved before construction.
    Black dips, S09 and pre-entry S17 receive explicit absence receipts.
    Actor image/motion quality remains pending after a successful build.
    """
    if os.environ.get("GITHUB_ACTIONS")!="true":
        raise RuntimeError("Actor production executes in GitHub Blender only")
    gate = result.get("character_activation",{})
    if (gate.get("mode")!="V01_CHARACTER_PRODUCTION" or gate.get("environment_gate")!="PASS"
            or not gate.get("environment_gate_id")):
        raise RuntimeError("V01 actor production requires the verified environment QA gate")
    if result.get("pose_diagnostic_only"):
        raise RuntimeError("A method diagnostic cannot be relabelled as actor production")
    shot_id = result.get("shot_id")
    if not shot_id:
        raise RuntimeError("Actor production requires the actual native shot_id")
    if int(result.get("frame",frame))!=int(frame):
        raise RuntimeError("Actor source frame differs from the native environment")
    coverage = inspect_frame_coverage(frame,shot_id)
    if coverage["missing"]:
        raise IncompleteActorFrame(frame,shot_id,coverage["missing"])
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    from .library_native_r03 import build_native_pose
    from .contact_planes_r02 import bind_group_to_contact_plane
    from .native_candidate import export_landmarks
    bpy.context.view_layer.update()
    camera_before = _camera_signature(scene)
    existing = {obj.name:_matrix(obj) for obj in scene.objects}
    prepared = []
    for role in coverage["roles"]:
        spec = _library_spec(role["actor_id"],shot_id,frame)
        prepared.append((role,spec,_prepare_native_binding(scene,spec)))
    receipts = []
    for role,spec,binding in prepared:
        drawing,receipt = build_native_pose(scene,frame,role["actor_id"],spec["drawing_id"],
            spec,binding["depth_m"],spec["measured_placement"],gate["environment_gate_id"])
        if shot_id == "V01_S16":
            from .s16_r07_production_admission_r08 import attach
            receipt["s16_r07_production_admission"] = attach(
                scene,drawing,spec,gate,frame,shot_id,role["actor_id"])
        contacts = []
        if binding["kind"]=="NATIVE_GROUNDED_VERTICAL_ART_PLANE":
            from .grounded_actor_plane_r03 import bind
            contacts.append(bind(scene,drawing,spec,binding))
        elif binding["kind"]=="NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE":
            from .single_sole_actor_plane_r03 import bind
            contacts.append(bind(scene,drawing,spec,binding))
        elif binding["kind"]=="NATIVE_KNEELING_GROUND_AND_TOOL_PLANES":
            from .kneeling_actor_plane_r03 import bind
            contacts.append(bind(scene,drawing,spec,binding))
        elif binding["kind"]=="NATIVE_SEATED_OUTLINE_AND_PANEL_CONTACTS":
            from .seated_actor_plane_r03 import bind
            contacts.append(bind(scene,drawing,spec,binding))
        elif binding["kind"]=="NATIVE_AIRBORNE_VERTICAL_ART_PLANE":
            from .vertical_actor_plane_r03 import bind
            contacts.append(bind(scene,drawing,spec,binding))
        if binding["kind"]=="NATIVE_F496_LAYERED_DRIVING_CONTACT_ART":
            from .driving_contact_art_r10 import bind
            contacts.append(bind(scene,drawing,spec,binding))
        if binding["kind"]=="NATIVE_S22_OUTSIDE_WINDOW_GESTURE_LAYERS":
            from .s22_window_layers_r15 import bind
            contacts.append(bind(scene,drawing,spec,binding))
        if binding["kind"]=="NATIVE_S20_LEANING_WINDOW_ART_PLANE":
            from .window_lean_art_r08 import bind
            contacts.append(bind(scene,drawing,spec,binding))
        handled_contacts=set()
        if spec.get("articulated_panel_contact"):
            from .seated_panel_articulation_r04 import adapt_panel_contact
            adapted_contact=adapt_panel_contact(scene,drawing,spec,binding)
            contacts.append(adapted_contact)
            handled_contacts.update(adapted_contact["handled_contact_groups"])
        for plane in binding["planes"]:
            if plane["group"] in handled_contacts:continue
            # Ground conversion already scaled ink from the original art
            # depth. Restore that baseline before the second projection so
            # a hand's bevel does not get scaled twice by two target depths.
            group=drawing.groups[plane["group"]]
            for obj in drawing.layers:
                if (obj.parent==group and obj.get("shape_role")=="ink stroke"
                        and "ground_art_original_bevel_depth" in obj):
                    obj.data.bevel_depth=float(obj["ground_art_original_bevel_depth"])
            data = bind_group_to_contact_plane(drawing,plane["group"],plane["point"],
                                              plane["normal"],plane["clearance_m"])
            data.update({"native_surface_object":plane["mesh"].name,"native_surface_polygon":plane["polygon"]})
            contacts.append(data)
        if shot_id == "V01_S08" and spec.get("native_s08_source_registration_r16"):
            from .s08_source_head_r16 import fit_geometry as fit_s08_geometry
            receipt["native_s08_source_registration_r16"] = fit_s08_geometry(scene,drawing,spec)
        if spec.get("depth_policy")=="S23_SOURCE_CROPPED_OWNER_ACTUAL_PAVEMENT_BOUND_R17":
            from .s23_owner_crop_depth_r17 import verify_geometry
            receipt["s23_visible_owner_pavement_guard_r17"] = verify_geometry(scene,drawing,spec)
        receipt["landmarks"] = export_landmarks(drawing,spec,spec["measured_placement"])
        if "cash_anchor" in binding:
            point = binding["cash_anchor"].matrix_world.translation
            hand = Vector(receipt["landmarks"]["cash_pinch"]["world_m"])
            uv = world_to_camera_view(scene,scene.camera,point)
            hand_uv = receipt["landmarks"]["cash_pinch"]["image_uv_top_left"]
            error = math.hypot((uv.x-hand_uv[0])*540.0,(1.0-uv.y-hand_uv[1])*960.0)
            if error>.05:
                raise RuntimeError("Source cash pinch and native bundle diverge in projection")
            contacts.append({"kind":"NATIVE_CASH_ANCHOR_TO_AUTHORED_HAND",
                "native_anchor":binding["cash_anchor"].name,"projection_error_canvas":error,
                "native_cash_point_world_m":list(point),"authored_hand_point_world_m":list(hand),
                "cash_behind_hand_camera_depth_m":_depth(scene,point)-_depth(scene,hand),
                "surface_triangle_verified":False,"contact_pass":False})
        receipt["contact_bindings"] = contacts
        if spec.get("post_binding_source_layers")=="S22_F497_F498_F496_OUTSIDE_BODY_LAYERS_R17":
            from .s22_departure_layers_r17 import bind
            contacts.append(bind(scene,drawing,spec))
        if binding.get("held_cash_actor_depth"):
            receipt["held_cash_actor_depth"] = binding["held_cash_actor_depth"]
        if binding.get("source_crop_actor_depth"):
            receipt["source_crop_actor_depth"] = binding["source_crop_actor_depth"]
        if spec.get("ground_source_evidence"):
            receipt["ground_source_observations"] = spec["ground_source_evidence"]
            receipt["visible_ground_contact_pass"] = False
        receipt["visible_part_scope"] = role["visible_part_scope"]
        receipt["placement_evidence"] = spec["placement_evidence"]
        receipt["native_visibility_quality_pass"] = False
        drawing.root["actor_receipt_json"] = json.dumps(receipt,sort_keys=True)
        receipts.append(receipt)
    bpy.context.view_layer.update()
    if _camera_signature(scene)!=camera_before:
        raise RuntimeError("Actor production modified the native environment camera")
    changed = [name for name,matrix in existing.items()
               if name not in scene.objects or _matrix(scene.objects[name])!=matrix]
    if changed:
        raise RuntimeError("Actor production moved an existing native object: "+repr(changed[:8]))
    timeline = coverage["timeline"]
    receipt = {"schema":"CAR_V01_ACTOR_PRODUCTION_R03","frame":int(frame),"shot_id":shot_id,
        "environment_gate_id":gate["environment_gate_id"],"actors":receipts,
        "visible_coverage":{"expected_actor_roles":len(coverage["roles"]),"built_actor_roles":len(receipts),
                            "all_required_drawings_and_bindings_built":True,"native_visual_coverage_pass":False},
        "intentional_actor_absence":timeline["intentional_actor_absence"],
        "absence_reason":timeline.get("absence_reason"),
        "transition_component":timeline.get("transition_component"),
        "transition_alpha_owner":timeline["transition_alpha_owner"],
        "environment_transforms_unchanged":True,
        "environment_camera_sha256":hashlib.sha256(json.dumps(camera_before,sort_keys=True).encode()).hexdigest(),
        "actor_content_included":bool(receipts),"actor_stage_processed":True,
        "native_visual_pass":False,"native_motion_pass":False,
        "status":"ACTOR_FRAME_BUILT_PENDING_IMAGE_MOTION_AND_FULL_FILM_QA"}
    result["actor_content_included"] = bool(receipts)
    result["actor_stage_processed"] = True
    result["character_production"] = receipt
    scene["character_production_json"] = json.dumps(receipt,sort_keys=True)
    return receipt
