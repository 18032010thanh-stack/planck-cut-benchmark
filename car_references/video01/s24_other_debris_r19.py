"""Register retained non-front debris in the single fixed S24 camera basis.

The source F573 country band is on the blank side of the loose plate. Add
that observed back-side print without changing its retained flight or frame.
Airborne parts use one rigid scale-one basis map. Hidden tyre landing and
late plate pavement clearance have explicit, separate inferred bridges.
Foreground rolling tyre and front assembly are owned by separate helpers.
"""
from pathlib import Path
import copy
import hashlib
import json
import math

REVISION = "S24_OTHER_DEBRIS_SINGLE_BASIS_AND_PLATE_BACK_BAND_R19"
DECLARATION = "s24_other_debris_r19_json"
PIECES = ("door_overhead", "door_panel", "plate", "wheel_airborne")
CLEARANCE_M = .000025


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def _matrix(obj):
    return [list(row) for row in obj.matrix_world]


def _smooth(frame, start, end):
    x = max(0., min(1., (float(frame)-start)/(end-start)))
    return x*x*(3.-2.*x)


def vertical_bridge(frame, key, rigid_z_shift):
    if key == "wheel_airborne":
        return -rigid_z_shift*_smooth(frame, 588., 594.)
    if key == "plate":
        return -rigid_z_shift*_smooth(frame, 598., 602.)
    return 0.


def _back_country_band(scene, plate):
    import bpy
    from .crash_debris import _plate_rect
    name = "V01 loose plate observed back country band"
    if scene.objects.get(name):
        raise RuntimeError("Loose plate back-country band already exists")
    band = scene.objects.get("V01 authored plate blue top band")
    label = scene.objects.get("V01 plate PARAGUAY label")
    if band is None or label is None or band.parent != plate or label.parent != plate:
        raise RuntimeError("Expected original loose plate and country print")
    back = _plate_rect(name, .508, .019, -.005, band.data.materials[0], plate)
    back.location.y = .038
    back_label = label.copy()
    back_label.data = label.data.copy()
    back_label.name = "V01 loose plate observed back PARAGUAY"
    scene.collection.objects.link(back_label)
    back_label.parent = plate
    back_label.location = (0., .038, -.006)
    back_label.rotation_euler = (0., math.pi, 0.)
    back_label["source_evidence"] = "F573 readable PARAGUAY band with blank lower plate field"
    back["source_evidence"] = "F573 and prior R13F574 blank back with country band"
    return {"added_objects": [back.name, back_label.name],
            "source_frame": 573, "front_print_unchanged": True,
            "blank_back_field_unchanged": True,
            "pose_geometry_scale_camera_unchanged": True,
            "native_visual_pass": False}


def _clearance(scene, piece, ground):
    from .s24_metric_camera_r17 import _world_vertices
    points = _world_vertices(scene, piece)
    gaps, owners = [], set()
    for point in points:
        z, surface = ground["ray"](point.x, point.y)
        gaps.append(float(point.z-z)); owners.add(surface)
    return {"evaluated_vertex_count": len(points),
            "minimum_gap_m": min(gaps),
            "penetrating_vertices_over_2mm": sum(x < -.002 for x in gaps),
            "surfaces": sorted(owners)}


def apply_canary(scene, result, frame):
    import bpy
    from mathutils import Matrix
    from .s24_camera_basis_r18 import rigid_matrix
    from .s24_single_camera_r18 import verify_scene as verify_camera
    from . import s24_metric_camera_r17 as proof
    from .reaction_context_refinement import project_native
    verify_camera(scene, required=True)
    if scene.get(DECLARATION):
        raise RuntimeError("Other-debris basis already applied")
    if type(frame) is not int or not 534 <= frame <= 622:
        raise ValueError("Other-debris diagnostic requires an integer S24 frame")
    from .door_rail_fracture_r20 import prepare_canary as prepare_rail
    rail = prepare_rail(scene,frame) if frame >= 564 else None
    matrix = Matrix(rigid_matrix())
    z_shift = float(matrix[2][3])
    ground = proof._ground(scene)
    before = {obj.name: _matrix(obj) for obj in scene.objects}
    records, changed = {}, set()
    debris = result.get("crash_debris", {})
    for key in PIECES:
        piece = scene.objects.get("V01_CRASH_"+key)
        if piece is None:
            if frame >= 564:
                raise RuntimeError("Retained debris missing: " + key)
            continue
        family = [piece, *piece.children_recursive]
        original_meshes = proof._mesh_states(family)
        old_world = _matrix(piece)
        sample = piece.matrix_world.translation.copy()
        try:
            before_pixel = project_native(sample, frame)[:2]
        except ValueError:
            before_pixel = None
        piece.matrix_world = matrix @ piece.matrix_world
        anchor = scene.objects.get("V01_CRASH_ANCHOR_"+key)
        if anchor is not None:
            anchor.matrix_world = matrix @ anchor.matrix_world
        bpy.context.view_layer.update()
        projected_error = None
        if before_pixel is not None:
            after_pixel = proof._project(scene, scene.camera, piece.matrix_world.translation)
            projected_error = math.dist(before_pixel, after_pixel)
            if projected_error > .025:
                raise RuntimeError("Rigid debris basis lost source registration: " + key)
        preserved = proof._require_mesh_states(original_meshes,
                    proof._mesh_states(family), "r19_rigid_metric_registration")
        drop = vertical_bridge(frame, key, z_shift)
        if drop:
            world = piece.matrix_world.copy(); world.translation.z += drop
            piece.matrix_world = world
        settled = (key == "wheel_airborne" and frame >= 594
                   or key == "plate" and frame >= 602)
        if settled:
            points = proof._world_vertices(scene, piece)
            correction = max(ground["ray"](p.x, p.y)[0]-p.z for p in points)+CLEARANCE_M
            world = piece.matrix_world.copy(); world.translation.z += correction
            piece.matrix_world = world
        if anchor is not None:
            world = anchor.matrix_world.copy(); world.translation = piece.matrix_world.translation
            anchor.matrix_world = world
        addition = _back_country_band(scene, piece) if key == "plate" else None
        bpy.context.view_layer.update()
        contact = _clearance(scene, piece, ground) if settled else None
        if contact and not -2e-6 <= contact["minimum_gap_m"] <= .001:
            raise RuntimeError("Settled R19 retained debris missed actual pavement: " + key)
        family = [piece, *piece.children_recursive]
        changed.update(obj.name for obj in family)
        if anchor is not None:
            changed.add(anchor.name)
        row = {"object": piece.name, "before_world": old_world,
               "after_world": _matrix(piece), "anchor": anchor.name if anchor else None,
               "anchor_after_world": _matrix(anchor) if anchor else None,
               "rigid_scale": 1., "registered_origin_error_px1080": projected_error,
               "original_mesh_preservation": preserved, "vertical_bridge_delta_m": drop,
               "settled_actual_pavement": contact, "plate_back_print": addition,
               "saved_mesh_states": proof._mesh_states(family),
               "saved_family_world": {obj.name: _matrix(obj) for obj in family},
               "hidden_motion_or_foliage_support_inferred": key in ("door_overhead", "door_panel", "wheel_airborne"),
               "native_visual_pass": False, "native_motion_pass": False}
        records[key] = row
        inherited = debris.get("pieces", {}).get(key)
        if inherited is not None:
            legacy = copy.deepcopy(inherited)
            inherited.update({"position": list(piece.location),
                              "rotation_xyz_radians": list(piece.rotation_euler),
                              "r19_inherited_record": legacy,
                              "r19_registered_world": _matrix(piece),
                              "r19_ground_contact": contact})
    for name, value in before.items():
        if name not in changed and proof._matrix_error(value, _matrix(scene.objects[name])) > 2e-6:
            raise RuntimeError("Other-debris helper moved protected object: " + name)
    if changed:
        proof._interaction_records(scene, result, changed)
    state = {"schema": REVISION, "frame": frame, "diagnostic_only": True,
             "module_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             "native_ground_sha256": ground["sha256"], "pieces": records,
             "door_rail_fracture_candidate": rail,
             "foreground_rolling_wheel_changed": False, "front_assembly_changed": False,
             "source_raster_used": False, "native_visual_pass": False,
             "native_motion_pass": False, "whole_video_QA_rounds": 0}
    state["state_sha256"] = _sha(state)
    scene[DECLARATION] = json.dumps(state, sort_keys=True)
    result["s24_other_debris_r19"] = state
    return state


def verify_scene(scene, required=False):
    from . import s24_metric_camera_r17 as proof
    if not scene.get(DECLARATION):
        if required:
            raise RuntimeError("Required other-debris declaration missing")
        return None
    state = json.loads(scene[DECLARATION]); digest = state.pop("state_sha256")
    if state.get("schema") != REVISION or _sha(state) != digest:
        raise RuntimeError("Other-debris state binding changed")
    if state["module_sha256"] != hashlib.sha256(Path(__file__).read_bytes()).hexdigest():
        raise RuntimeError("Other-debris helper source changed after application")
    if state.get("door_rail_fracture_candidate") is not None:
        from .door_rail_fracture_r20 import verify_record
        verify_record(state["door_rail_fracture_candidate"])
    ground = proof._ground(scene)
    if ground["sha256"] != state["native_ground_sha256"]:
        raise RuntimeError("Other-debris actual support geometry changed")
    contacts = {}
    for key, row in state["pieces"].items():
        piece = scene.objects.get(row["object"])
        if piece is None:
            raise RuntimeError("Other-debris object disappeared")
        proof._require_mesh_states(row["saved_mesh_states"],
            proof._mesh_states([piece, *piece.children_recursive]), "r19_saved_mesh_identity")
        for name, matrix in row["saved_family_world"].items():
            if name not in scene.objects or proof._matrix_error(matrix, _matrix(scene.objects[name])) > 2e-6:
                raise RuntimeError("Other-debris world pose changed: " + name)
        if row["anchor"]:
            anchor = scene.objects.get(row["anchor"])
            if anchor is None or proof._matrix_error(row["anchor_after_world"], _matrix(anchor)) > 2e-6:
                raise RuntimeError("Other-debris saved interaction anchor changed")
        if row["settled_actual_pavement"] is not None:
            contacts[key] = _clearance(scene, piece, ground)
            if not -2e-6 <= contacts[key]["minimum_gap_m"] <= .001:
                raise RuntimeError("Other-debris saved pavement contact failed")
    return {"schema": REVISION, "frame": state["frame"],
            "state_sha256": digest, "actual_pavement_contacts": contacts,
            "original_mesh_identity_checked": True, "native_visual_pass": False}
