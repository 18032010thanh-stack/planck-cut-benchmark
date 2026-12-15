"""F496 source-preserving layered art with two real native rim witnesses.

The near fingers use corrected F496 source curves with open wrist ink; the
body retains its original source projection on separate art planes.
The far hook uses three rigid source pieces and bounded native joint caps.
This is 2.5D source artwork, not a reconstructed volumetric skeleton. Only
the observed F496 camera/vehicle registration is admitted until image review.
"""
from __future__ import annotations
import copy
import hashlib
import json
import math
import os
from pathlib import Path

SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
KIND = "NATIVE_F496_LAYERED_DRIVING_CONTACT_ART"
RECIPE_PATH = Path(__file__).with_name("F496_DRIVING_CONTACT_RECIPE_R10.json")
UPPER = "M 267 501 L 218 496 L 158 485 L 155 506 L 216 523 L 262 536 Z"
FOREARM = "M 158 485 L 115 476 L 112 493 L 155 506 Z"
HAND = "M 115 476 L 89 472 C 75 472 66 479 63 488 L 64 501 L 69 505 L 72 495 L 77 487 L 84 486 L 87 490 L 85 499 L 91 504 L 99 496 L 112 493 Z"
ORIGINAL = "M 267 501 L 218 496 L 158 485 L 115 476 L 89 472 C 75 472 66 479 63 488 L 64 501 L 69 505 L 72 495 L 77 487 L 84 486 L 87 490 L 85 499 L 91 504 L 99 496 L 112 493 L 155 506 L 216 523 L 262 536 Z"
FAR_GROUPS = {"far_steering_upper", "far_steering_forearm", "far_steering_hand"}



def _source_near_hand_ink_r13(rows):
    """F496 only: source-curved fingers and an open, continuous wrist outline.

    The original source image shows folded fingers joined across the palm;
    the old polygon cut deep empty wedges between them. The native CA496
    image also exposed both closed wrist outlines. Keep the arm fill, wrist
    registration, body, far hook, and all native pressure/occlusion guards.
    """
    from .artwork_r01 import stroke
    hand_name = "S22 driving near wheel grip"
    arm_name = "S22 driving continuous near arm"
    crease_name = "S22 driving grip creases"
    old_hand = "M 137 575 L 122 563 L 107 555 L 94 552 L 83 555 L 76 564 L 81 568 L 91 564 L 106 568 L 94 568 L 82 574 L 80 580 L 89 582 L 105 577 L 94 585 L 87 596 L 94 598 L 103 590 L 114 587 L 129 594 L 142 588 Z"
    old_arm = "M 301 559 C 312 550 327 557 330 569 L 328 592 L 317 625 L 304 653 C 299 664 293 665 285 660 L 236 638 L 183 614 L 137 598 L 116 589 L 120 572 L 137 573 L 190 589 L 239 609 L 280 624 L 284 598 L 289 574 Z"
    hand = next((r for r in rows if r["name"] == hand_name), None)
    arm = next((r for r in rows if r["name"] == arm_name), None)
    if hand is None or arm is None or hand["path"] != old_hand or arm["path"] != old_arm:
        raise ValueError("F496 source wrist correction requires its exact original near hand and arm")
    # These are manually authored source observations on the existing 540x960
    # canvas, never a source-image texture, trace mask, or generated image.
    outer = "M 137 575 C 128 570 123 560 115 554 C 109 550 104 548 100 548 L 98 549 L 103 552 C 97 550 92 550 88 552 C 83 555 79 560 76.5 565 L 80.5 569 L 83 567 C 81 570 80 573 80 576 L 82 575 C 79 580 78.5 585 78.5 590 L 78.5 593 L 82 594 C 83 588 88 583 92 583 C 99 584 107 589 114 588 L 129 594"
    hand_fill = outer + " L 142 588 Z"
    arm_outer = "M 137 573 L 190 589 L 239 609 L 280 624 L 284 598 L 289 574 L 301 559 C 312 550 327 557 330 569 L 328 592 L 317 625 L 304 653 C 299 664 293 665 285 660 L 236 638 L 183 614 L 137 598 L 129 594"
    result = []
    for row in rows:
        if row["name"] == crease_name:
            continue
        if row is hand:
            result.append(dict(row, path=hand_fill, outline_width=0.))
        elif row is arm:
            result.append(dict(row, outline_width=0.))
        else:
            result.append(row)
    result.extend([
        stroke("S22 F496 source open hand contour R13", outer, hand["layer"]+.05, hand["group"], hand["outline_width"]),
        stroke("S22 F496 source continuous arm outside ink R13", arm_outer, arm["layer"]+.05, arm["group"], arm["outline_width"]),
        stroke("S22 F496 source curved folded finger creases R13",
               "M 100 550 C 106 552 111 555 115 558 M 82 570 C 88 561 99 560 109 563 M 81 577 C 86 572 96 571 104 574",
               16., "near_steering_hand", .8),
    ])
    return result

def driving_rows(rows):
    """Retain the far outer commands; add only internal section cuts."""
    from .artwork_r01 import shape, stroke
    original = [r for r in rows if r["group"] == "far_steering_arm"]
    if len(original) != 1 or original[0]["path"] != ORIGINAL:
        raise ValueError("F496 rigid sections require the exact observed original contour")
    result = _source_near_hand_ink_r13([r for r in rows if r["group"] != "far_steering_arm"])
    for name, path, group in (("upper", UPPER, "far_steering_upper"),
                              ("forearm", FOREARM, "far_steering_forearm"),
                              ("hook", HAND, "far_steering_hand")):
        result.append(shape("S22 rigid far "+name+" skin", path, "buyer_skin", 4., group))
    for name, path, group in (
        ("upper outside top", "M 267 501 L 218 496 L 158 485", "far_steering_upper"),
        ("upper outside bottom", "M 155 506 L 216 523 L 262 536 L 267 501", "far_steering_upper"),
        ("forearm outside top", "M 158 485 L 115 476", "far_steering_forearm"),
        ("forearm outside bottom", "M 112 493 L 155 506", "far_steering_forearm"),
        ("hook outside", HAND.removesuffix(" Z"), "far_steering_hand")):
        result.append(stroke("S22 far "+name, path, 4.1, group, 2.6))
    return result


def prepare(scene, spec, placement):
    from mathutils import Vector
    from .production_r03 import _anchor, _surface_hit, _depth
    if (spec.get("placement_evidence", {}).get("frame") != 496
            or spec.get("reference_frame") != 496
            or spec.get("source_sha256") != SOURCE_SHA256
            or spec.get("drawing_id") != "buyer_s22_f496_profile_grin_driving"
            or placement.get("scale") != 1. or placement.get("rotation_degrees") != 0.
            or list(placement.get("translation_canvas", [])) != [0., 0.]):
        raise ValueError("Driving contact art is scoped to the exact F496 source registration")
    contacts = {r["landmark"]: r for r in spec.get("native_plane_contacts", [])}
    if set(contacts) != {"wheel_hand_far", "wheel_hand_near"}:
        raise ValueError("F496 must explicitly prepare both observed steering contacts")
    recipe = json.loads(RECIPE_PATH.read_text())
    if recipe.get("source_sha256") != SOURCE_SHA256 or recipe.get("frame") != 496:
        raise ValueError("F496 contact recipe has the wrong source scope")
    far = _surface_hit(scene, contacts["wheel_hand_far"]["surface"], recipe["far"]["target_requested_canvas"])
    near = _surface_hit(scene, contacts["wheel_hand_near"]["surface"], recipe["near"]["pad_canvas"])
    if far["mesh"] != near["mesh"]:
        raise RuntimeError("Two F496 hand witnesses resolved to different native rims")
    if ((far["point"]-Vector(recipe["far"]["actual_panel_point_world_m"])).length > .00002
            or far["normal"].dot(Vector(recipe["far"]["panel_normal_world"])) < .99999):
        raise RuntimeError("F496 native rim registration changed after the bounded geometry proof")
    depth = _depth(scene, _anchor(scene, "driver_seat").matrix_world.translation)
    if abs(depth-recipe["source_art_depth_m"]) > .00002:
        raise RuntimeError("F496 source art depth differs from its observed recipe")
    vehicle = scene.objects.get("V01_E46_ROOT")
    if vehicle is None:
        raise RuntimeError("F496 has no original licensed car")
    return {"kind": KIND, "depth_m": depth, "planes": [], "native_vehicle": vehicle,
            "native_rim": far["mesh"], "far_native_hit": far, "near_native_hit": near,
            "recipe": recipe, "prepared_contact_landmarks": sorted(contacts)}


def _mesh_proof(scene, drawing, car, owners):
    import bpy
    from mathutils.bvhtree import BVHTree
    from .window_lean_art_r08 import _geometry
    origin = scene.camera.matrix_world.translation
    deps = bpy.context.evaluated_depsgraph_get()
    records, witnesses = [], {}
    for obj in drawing.layers:
        if obj.hide_render:
            continue
        vertices, faces, samples = _geometry(obj, deps)
        if not faces:
            continue
        intersections = car.overlap(BVHTree.FromPolygons(vertices, faces, all_triangles=True))
        occlusions = 0
        for point in samples:
            ray = point-origin
            hit, _, face, distance = car.ray_cast(origin, ray.normalized(), ray.length+.001)
            if hit is not None and distance < ray.length-.00005:
                occlusions += 1
            group = obj.get("character_part")
            if group in {"near_steering_hand", "far_steering_hand"}:
                surface, normal, index, gap = car.find_nearest(point)
                if group not in witnesses or gap < witnesses[group][0]:
                    witnesses[group] = (gap, point, surface, normal, owners[index], obj)
        records.append({"label": obj.get("shape_label"), "role": obj.get("shape_role"),
                        "group": obj.get("character_part"), "vertices": len(vertices),
                        "triangles": len(faces), "samples": len(samples),
                        "car_intersections": len(intersections), "car_camera_occlusions": occlusions})
    return records, witnesses


def _skin_joint(drawing, name, first, second, normal, reference, ink_reference):
    import bpy
    import bmesh
    from mathutils import Matrix
    from .seated_panel_articulation_r04 import _copy_flags
    bm = bmesh.new()
    for point in [*first, *second]:
        for sign in (-1., 1.):
            bm.verts.new(point+normal*(sign*.0002))
    bm.verts.ensure_lookup_table()
    bmesh.ops.convex_hull(bm, input=list(bm.verts), use_existing_faces=False)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(drawing.name+" "+name+" skin")
    bm.to_mesh(mesh)
    bm.free()
    objects = [(mesh, reference, "flat authored fill")]
    # Only the two outside boundaries connect the rigid sections. No black
    # closing stroke is drawn across either new internal section cut.
    for side, (start, end) in enumerate(zip(first, second)):
        curve = bpy.data.curves.new(drawing.name+" "+name+" outer ink "+str(side), "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = 2.6*drawing.unit/2.
        curve.bevel_resolution = 3
        curve.use_fill_caps = True
        spline = curve.splines.new("POLY")
        spline.points.add(1)
        spline.points[0].co, spline.points[1].co = (*start, 1.), (*end, 1.)
        objects.append((curve, ink_reference, "ink stroke"))
    for data, source, role in objects:
        obj = bpy.data.objects.new(data.name, data)
        drawing.collection.objects.link(obj)
        obj.parent = drawing.root
        obj.matrix_world = Matrix.Identity(4)
        _copy_flags(source, obj)
        obj.data.materials.append(source.data.materials[0])
        obj["shape_label"] = "S22 native "+name+" section join"
        obj["shape_role"] = role
        obj["character_part"] = "far_steering_joint"
        obj["source_semantic_label"] = "F496 bounded source section join; no recovered anatomy"
        obj["source_path"] = "NATIVE_JOIN_OF_ORIGINAL_SECTION_ENDPOINTS"
        obj["authored_curve"] = False
        drawing.layers.append(obj)


def bind_geometry(scene, drawing, spec, binding):
    """Pure geometry entry for honest Cloud inspection; no producer identity."""
    import bpy
    from mathutils import Matrix, Vector
    from bpy_extras.object_utils import world_to_camera_view
    from .contact_planes_r02 import _canvas_ray, bind_group_to_contact_plane
    from .grounded_actor_plane_r03 import _project_groups
    from .seated_panel_articulation_r04 import _rigid_group
    from .window_lean_art_r08 import _car_bvh
    recipe = binding["recipe"]
    origin = scene.camera.matrix_world.translation
    vehicle = binding["native_vehicle"]
    car, owners, _, native_objects = _car_bvh(scene, vehicle)
    # Evaluate the same native curve resolution used by beauty rendering.
    for obj in drawing.layers:
        if obj.type == "CURVE" and obj.data.render_resolution_u:
            obj.data.resolution_u = obj.data.render_resolution_u
    body = copy.copy(drawing)
    body.groups = {k: v for k, v in drawing.groups.items() if k not in FAR_GROUPS|{"near_steering_hand"}}
    body.layers = [o for o in drawing.layers if o.get("character_part") in body.groups]
    normal = (vehicle.matrix_world.to_3x3()@Vector((1., 0., 0.))).normalized()
    body_records = _project_groups(body, vehicle.matrix_world@Vector((.86, .05, .86)), normal)
    far = recipe["far"]
    S, E, EE, H, T = [Vector(far[k]) for k in ("source_shoulder_world_m", "source_elbow_world_m",
        "candidate_elbow_world_m", "source_hook_world_m", "target_hook_world_m")]
    RU, RF, RH = [Matrix(far[k]) for k in ("upper_rotation_world", "forearm_rotation_world", "hand_rotation_world")]
    for rotation in (RU, RF, RH):
        if abs(rotation.determinant()-1.) > .00001:
            raise RuntimeError("F496 rigid articulation contains a scale or reflection")
    deltas = {"far_steering_upper": Matrix.Translation(S)@RU.to_4x4()@Matrix.Translation(-S),
              "far_steering_forearm": Matrix.Translation(EE)@RF.to_4x4()@Matrix.Translation(-E),
              "far_steering_hand": Matrix.Translation(T)@RH.to_4x4()@Matrix.Translation(-H)}
    for name, delta in deltas.items():
        _rigid_group(drawing, name, delta)
    def world(point):
        return origin+_canvas_ray(scene, point)*drawing.depth
    normal = (scene.camera.matrix_world.to_3x3()@Vector((0., 0., 1.))).normalized()
    skin = next(o for o in drawing.layers if o.get("character_part") == "far_steering_upper" and o.get("shape_role") != "ink stroke")
    ink = next(o for o in drawing.layers if o.get("character_part") == "far_steering_upper" and o.get("shape_role") == "ink stroke")
    _skin_joint(drawing, "elbow", [S+RU@(world(p)-S) for p in ((158, 485), (155, 506))],
                [EE+RF@(world(p)-E) for p in ((158, 485), (155, 506))], normal, skin, ink)
    _skin_joint(drawing, "wrist", [EE+RF@(world(p)-E) for p in ((115, 476), (112, 493))],
                [T+RH@(world(p)-H) for p in ((115, 476), (112, 493))], normal, skin, ink)
    near = recipe["near"]
    pad = Vector(near["pad_canvas"])
    a, b = near["inverse_depth_grad_per_canvas"]
    q0 = near["inverse_depth_at_pad"]
    def art_point(p):
        return origin+_canvas_ray(scene, p)/(q0+a*(p[0]-pad.x)+b*(p[1]-pad.y))
    point = art_point(pad)
    normal = (art_point(pad+Vector((10., 0.)))-point).cross(art_point(pad+Vector((0., 10.)))-point).normalized()
    if normal.dot(origin-point) < 0:
        normal.negate()
    hand = copy.copy(drawing)
    hand.layers = [o for o in drawing.layers if o.get("character_part") == "near_steering_hand"]
    bevels = {o.name: o.data.bevel_depth for o in hand.layers if o.get("shape_role") == "ink stroke"}
    def evaluate(offset):
        for obj in hand.layers:
            if obj.name in bevels:
                obj.data.bevel_depth = bevels[obj.name]
        conversion = bind_group_to_contact_plane(drawing, "near_steering_hand", point+normal*(offset-.002), normal, .002)
        records, witnesses = _mesh_proof(scene, hand, car, owners)
        witness = witnesses["near_steering_hand"]
        valid = all(r["car_intersections"] == 0 and r["car_camera_occlusions"] == 0 for r in records) and witness[0] >= .0015
        return valid, conversion
    low, high = 0., .03
    if not evaluate(high)[0]:
        raise RuntimeError("F496 source near hand has no bounded clear support plane")
    for _ in range(11):
        middle = (low+high)/2.
        if evaluate(middle)[0]:
            high = middle
        else:
            low = middle
    valid, near_record = evaluate(high)
    if not valid:
        raise RuntimeError("F496 near support failed after its bounded solve")
    records, witnesses = _mesh_proof(scene, drawing, car, owners)
    failures = [r for r in records if r["car_intersections"] or r["car_camera_occlusions"]]
    if failures:
        raise RuntimeError("F496 source art intersects or is hidden by the unchanged car: "+json.dumps(failures))
    pressure = {}
    for group, witness in witnesses.items():
        distance, actor, surface, normal, owner, obj = witness
        ray = surface-origin
        hit, _, face, near_distance = car.ray_cast(origin, ray.normalized(), ray.length+.0005)
        signed = (actor-surface).dot(normal)
        if (owner != binding["native_rim"].name or not .0015 <= distance <= .003
                or signed <= 0 or hit is None or owners[face] != owner
                or abs(near_distance-ray.length) > .00005):
            raise RuntimeError("F496 lacks actual visible native rim support for "+group)
        def canvas(p):
            uv = world_to_camera_view(scene, scene.camera, p)
            return [uv.x*540., (1.-uv.y)*960.]
        pressure[group] = {"native_object": owner, "actual_shape_label": obj.get("shape_label"),
            "actual_shape_role": obj.get("shape_role"), "actor_world_m": list(actor),
            "native_surface_world_m": list(surface), "normal_clearance_m": signed,
            "surface_distance_m": distance, "actor_canvas": canvas(actor),
            "native_surface_canvas": canvas(surface), "surface_first_visible": True,
            "screen_gap_canvas": math.dist(canvas(actor), canvas(surface))}
    if set(pressure) != {"near_steering_hand", "far_steering_hand"}:
        raise RuntimeError("F496 lost an observed hand witness")
    near_record["method"] = "SOURCE_HAND_ART_PLANE_WITH_SEPARATELY_MEASURED_NATIVE_RIM_PRESSURE"
    near_record["art_plane_parameter_world_m"] = near_record.pop("native_surface_world_m")
    near_record["art_plane_normal_world"] = near_record.pop("native_surface_normal_world")
    near_record["art_plane_parameter_offset_m"] = near_record.pop("normal_clearance_m")
    for obj in hand.layers:
        obj["contact_plane_projection"] = "SOURCE_HAND_ART_PLANE_WITH_MEASURED_NATIVE_RIM_PRESSURE"
    for record in body_records:
        record["method"] = "SOURCE_BODY_OUTSIDE_CAR_ART_PLANE_NO_SUPPORT_CLAIM"
        record["art_plane_parameter_world_m"] = record.pop("native_surface_world_m")
        record["art_plane_normal_world"] = record.pop("native_surface_normal_world")
        record["art_plane_parameter_offset_m"] = record.pop("normal_clearance_m")
    for obj in body.layers:
        obj["contact_plane_projection"] = "SOURCE_BODY_OUTSIDE_CAR_ART_PLANE_NO_SUPPORT_CLAIM"
    return {"schema": "CAR_F496_SOURCE_LAYERED_DRIVING_CONTACT_R10", "frame": 496,
            "recipe_sha256": hashlib.sha256(RECIPE_PATH.read_bytes()).hexdigest(),
            "source_sha256": SOURCE_SHA256, "native_car_meshes_checked": len(native_objects),
            "actual_actor_meshes_checked": len(records), "mesh_proof": records,
            "car_intersections": 0, "car_camera_occlusions": 0,
            "near_hand_projection": near_record, "body_projection": body_records,
            "near_hand_outward_plane_adjustment_m": high, "actual_native_pressure_witnesses": pressure,
            "far_hook_source_displacement_canvas": far["hook_delta_canvas"],
            "far_elbow_source_displacement_canvas": far["elbow_delta_canvas"],
            "far_projected_hand_area_ratio": far["palm_signed_area_ratio"],
            "far_rigid_link_lengths_m": far["actual_arm_link_lengths_m"],
            "far_original_link_lengths_m": far["fixed_arm_link_lengths_m"],
            "two_dimensional_depth_layering_used": True, "whole_metric_skeleton_recovered": False,
            "hidden_wrist_depth_continuity_claimed": False, "source_near_hand_head_body_contours_changed": True,
            "source_near_hand_ink_revision": "F496_SOURCE_CURVED_FINGERS_OPEN_WRIST_R13",
            "source_head_body_contours_changed": False, "source_near_arm_fill_changed": False,
            "native_environment_changed": False, "native_visual_pass": False, "native_motion_pass": False,
            "contact_visual_pass": False}


def bind(scene, drawing, spec, binding):
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Driving actor construction requires genuine GitHub Blender")
    return bind_geometry(scene, drawing, spec, binding)
