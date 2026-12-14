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

REVISION = "S24_OTHER_DEBRIS_COMPLETE_PRINTED_PLATE_SUPPORT_R21"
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
    back.hide_render = band.hide_render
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


def _support_vertices(scene, piece):
    """Read complete native plate geometry, including the actual FONT meshes.

    The shared licensed-wheel helper intentionally reads MESH only. The loose
    plate also has flat FONT children below its blank back, so the plate needs
    its own evaluated support set. No data, modifier or transform is changed.
    """
    import bpy
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    samples = []
    for obj in sorted(piece.children_recursive, key=lambda obj: obj.name):
        if obj.type != 'MESH' and not (piece.name == 'V01_CRASH_plate' and obj.type == 'FONT'):
            continue
        if obj.hide_render:
            continue
        evaluated = obj.evaluated_get(deps)
        mesh = evaluated.to_mesh()
        try:
            samples.extend((obj.name, obj.type, index, evaluated.matrix_world @ vertex.co)
                           for index, vertex in enumerate(mesh.vertices))
        finally:
            evaluated.to_mesh_clear()
    if not samples:
        raise RuntimeError('Retained debris has no visible evaluated support geometry')
    return samples


def required_support_translation(gaps, clearance=CLEARANCE_M):
    """Pure exact vertical translation; the native ray heights supply support."""
    values = [float(value) for value in gaps]
    if (not values or not all(math.isfinite(value) for value in values)
            or not math.isfinite(clearance) or clearance != CLEARANCE_M):
        raise ValueError('Complete finite native support gaps and unchanged clearance are required')
    return clearance-min(values)


def _font_states(scene, piece):
    """Bind actual converted glyph geometry and its authored child transform."""
    import bpy
    from .tire_surface_r15 import geometry_signature, material_signature
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    states = {}
    for obj in sorted(piece.children_recursive, key=lambda obj: obj.name):
        if obj.type != 'FONT':
            continue
        if obj.parent != piece or obj.parent_type != 'OBJECT' or obj.parent_bone or obj.constraints:
            raise RuntimeError('Printed plate glyph requires its original direct object parent')
        evaluated = obj.evaluated_get(deps)
        mesh = evaluated.to_mesh()
        try:
            geometry = geometry_signature(mesh)
        finally:
            evaluated.to_mesh_clear()
        states[obj.name] = {
            'converted_geometry_uv_normals_slots_sha256': geometry,
            'body': obj.data.body,
            'materials': [None if slot.material is None else
                          {'name': slot.material.name, 'signature': material_signature(slot.material)}
                          for slot in obj.material_slots],
            'matrix_basis': [list(row) for row in obj.matrix_basis],
            'matrix_parent_inverse': [list(row) for row in obj.matrix_parent_inverse],
            'parent': piece.name, 'hide_render': bool(obj.hide_render)}
    return states


def _clearance(scene, piece, ground):
    samples = _support_vertices(scene, piece)
    gaps, owners, counts, closest = [], set(), {}, None
    for name, kind, index, point in samples:
        z, surface = ground["ray"](point.x, point.y)
        gap = float(point.z-z)
        gaps.append(gap); owners.add(surface)
        counts.setdefault(name, {'type': kind, 'evaluated_vertices': 0})['evaluated_vertices'] += 1
        if closest is None or gap < closest['gap_m']:
            closest = {'object': name, 'type': kind, 'vertex_index': index,
                       'world_vertex_m': list(point), 'support_surface': surface,
                       'actual_support_z_m': z, 'gap_m': gap}
    return {"evaluated_vertex_count": len(samples), "evaluated_geometry": counts,
            "minimum_gap_m": min(gaps), "minimum_gap_witness": closest,
            "penetrating_vertices_over_2um": sum(x < -2e-6 for x in gaps),
            "penetrating_vertices_over_2mm": sum(x < -.002 for x in gaps),
            "surfaces": sorted(owners)}


def _apply(scene, result, frame, mode):
    from car_references.infra import s24_execution_mode_r22 as execution
    import bpy
    from mathutils import Matrix
    from .s24_camera_basis_r18 import rigid_matrix
    from .s24_single_camera_r18 import verify_scene as verify_camera
    from . import s24_metric_camera_r17 as proof
    from . import s24_rigid_registration_r23 as registration
    from .reaction_context_refinement import project_native
    execution.require(scene,frame,mode)
    verify_camera(scene, required=True,mode=mode)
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
        original_fonts = _font_states(scene, piece) if key == "plate" else None
        old_world = _matrix(piece)
        anchor = scene.objects.get("V01_CRASH_ANCHOR_"+key)
        registration_before = registration.capture(scene, piece, anchor)
        sample = piece.matrix_world.translation.copy()
        try:
            before_pixel = project_native(sample, frame)[:2]
        except ValueError:
            before_pixel = None
        piece.matrix_world = matrix @ piece.matrix_world
        if anchor is not None:
            anchor.matrix_world = matrix @ anchor.matrix_world
        bpy.context.view_layer.update()
        projected_error = None
        if before_pixel is not None:
            after_pixel = proof._project(scene, scene.camera, piece.matrix_world.translation)
            projected_error = math.dist(before_pixel, after_pixel)
        registration_proof = registration.native_record(
            scene, key, frame, registration_before,
            registration.capture(scene, piece, anchor), projected_error)
        preserved = proof._require_mesh_states(original_meshes,
                    proof._mesh_states(family), "r19_rigid_metric_registration")
        if original_fonts is not None and _font_states(scene, piece) != original_fonts:
            raise RuntimeError('Rigid plate registration changed original glyph geometry or child data')
        # Finalize the same observed back print before measuring support. AW
        # measured the old blank back at-.004, then added a band at-.005 and
        # glyphs at-.006 after settlement. That changed the underside after
        # its contact solve and correctly tripped the unchanged gap guard.
        addition = _back_country_band(scene, piece) if key == "plate" else None
        drop = vertical_bridge(frame, key, z_shift)
        if drop:
            world = piece.matrix_world.copy(); world.translation.z += drop
            piece.matrix_world = world
        settled = (key == "wheel_airborne" and frame >= 594
                   or key == "plate" and frame >= 602)
        support_before = None
        correction = 0.
        if settled:
            support_before = _clearance(scene, piece, ground)
            correction = required_support_translation([support_before['minimum_gap_m']])
            world = piece.matrix_world.copy(); world.translation.z += correction
            piece.matrix_world = world
        if anchor is not None:
            world = anchor.matrix_world.copy(); world.translation = piece.matrix_world.translation
            anchor.matrix_world = world
        bpy.context.view_layer.update()
        contact = _clearance(scene, piece, ground) if settled else None
        if key == 'plate' and settled:
            print('R21_COMPLETE_PLATE_SUPPORT '+json.dumps({
                'frame': frame, 'support_before': support_before,
                'vertical_translation_m': correction, 'support_after': contact,
                'clearance_m': CLEARANCE_M, 'camera_or_mesh_changed': False}, sort_keys=True),flush=True)
        if contact and not -2e-6 <= contact["minimum_gap_m"] <= .001:
            print('R21_COMPLETE_DEBRIS_CONTACT_FAILURE '+json.dumps(contact,sort_keys=True),flush=True)
            raise RuntimeError("Settled R19 retained debris missed actual pavement: " + key)
        family = [piece, *piece.children_recursive]
        changed.update(obj.name for obj in family)
        if anchor is not None:
            changed.add(anchor.name)
        row = {"object": piece.name, "before_world": old_world,
               "after_world": _matrix(piece), "anchor": anchor.name if anchor else None,
               "anchor_after_world": _matrix(anchor) if anchor else None,
               "rigid_scale": 1., "registered_origin_error_px1080": projected_error,
               "rigid_registration_r23": registration_proof,
               "original_mesh_preservation": preserved, "vertical_bridge_delta_m": drop,
               "original_font_geometry_preserved": original_fonts is not None,
               "complete_support_before_translation": support_before,
               "complete_support_translation_z_m": correction,
               "support_geometry_finalized_before_settlement": True,
               "settled_actual_pavement": contact, "plate_back_print": addition,
               "saved_mesh_states": proof._mesh_states(family),
               "saved_font_states": _font_states(scene, piece) if key == "plate" else None,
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
    state = {"schema": execution.schema(REVISION,mode), "frame": frame, "diagnostic_only": mode == execution.DIAGNOSTIC,
             **execution.state_fields(scene,frame,mode),
             "module_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             "native_ground_sha256": ground["sha256"], "pieces": records,
             "door_rail_fracture_candidate": rail,
             "foreground_rolling_wheel_changed": False, "front_assembly_changed": False,
             "source_raster_used": False, "native_visual_pass": False,
             "native_motion_pass": False, "whole_video_QA_rounds": 0}
    state["state_sha256"] = _sha(state)
    scene[DECLARATION] = json.dumps(state, sort_keys=True)
    execution.complete(scene,frame,mode,'other_debris',state["state_sha256"])
    result["s24_other_debris_r19"] = state
    return state


def apply_canary(scene, result, frame):
    from car_references.infra.s24_execution_mode_r22 import DIAGNOSTIC
    return _apply(scene,result,frame,DIAGNOSTIC)


def apply_production(scene, result, frame):
    from car_references.infra.s24_execution_mode_r22 import ORDINARY
    return _apply(scene,result,frame,ORDINARY)


def verify_scene(scene, required=False, *, mode=None):
    from . import s24_metric_camera_r17 as proof
    from . import s24_rigid_registration_r23 as registration
    if not scene.get(DECLARATION):
        if required:
            raise RuntimeError("Required other-debris declaration missing")
        return None
    state = json.loads(scene[DECLARATION]); digest = state.pop("state_sha256")
    if _sha(state) != digest:
        raise RuntimeError("Other-debris state binding changed")
    if state["module_sha256"] != hashlib.sha256(Path(__file__).read_bytes()).hexdigest():
        raise RuntimeError("Other-debris helper source changed after application")
    from car_references.infra import s24_execution_mode_r22 as execution
    mode = execution.verify_state(scene,state["frame"],state,digest,"other_debris",REVISION,mode)
    if state.get("door_rail_fracture_candidate") is not None:
        from .door_rail_fracture_r20 import verify_record
        verify_record(state["door_rail_fracture_candidate"])
    ground = proof._ground(scene)
    if ground["sha256"] != state["native_ground_sha256"]:
        raise RuntimeError("Other-debris actual support geometry changed")
    contacts = {}
    for key, row in state["pieces"].items():
        registration.verify_record(row['rigid_registration_r23'])
        piece = scene.objects.get(row["object"])
        if piece is None:
            raise RuntimeError("Other-debris object disappeared")
        proof._require_mesh_states(row["saved_mesh_states"],
            proof._mesh_states([piece, *piece.children_recursive]), "r19_saved_mesh_identity")
        if row.get('saved_font_states') is not None and _font_states(scene, piece) != row['saved_font_states']:
            raise RuntimeError('Saved printed plate glyph geometry/material/authored transform changed')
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
    return {"schema": execution.schema(REVISION,mode), "frame": state["frame"],
            "execution_mode":mode,"execution_identity_sha256":state["execution_identity_sha256"],
            "state_sha256": digest, "actual_pavement_contacts": contacts,
            "original_mesh_identity_checked": True, "native_visual_pass": False}
