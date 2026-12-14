"""Pure path/schema/contact-descriptor audit; this does not render artwork."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.characters import buyer_pose_library_r03 as buyer
from car_references.characters import companion_pose_library_r03 as companion

NUMBER = r"[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?"


def sampled_subpaths(path):
    """Sample each cubic only for a crossing check; no raster is generated."""
    tokens = re.findall(r"[MLCZ]|" + NUMBER, path)
    if re.sub(r"[MLCZ]|" + NUMBER + r"|\s+", "", path):
        raise AssertionError("Unsupported path syntax")
    i, subpaths, active, current, start = 0, [], [], None, None
    while i < len(tokens):
        op = tokens[i]; i += 1
        if op in ("M", "L"):
            point = tuple(map(float, tokens[i:i+2])); i += 2
            assert len(point) == 2 and all(math.isfinite(v) for v in point)
            if op == "M":
                if active:
                    subpaths.append(active)
                active, start = [], point
            assert start is not None
            current = point; active.append(point)
        elif op == "C":
            assert current is not None
            values = tuple(map(float, tokens[i:i+6])); i += 6
            assert len(values) == 6 and all(math.isfinite(v) for v in values)
            a, b, end, old = values[:2], values[2:4], values[4:], current
            for step in range(1, 25):
                t = step/24.; u = 1.-t
                active.append(tuple(u**3*old[j]+3*u*u*t*a[j]+3*u*t*t*b[j]+t**3*end[j]
                                    for j in (0, 1)))
            current = end
        elif op == "Z":
            assert start is not None
            if active[-1] != start:
                active.append(start)
            current = start
        else:
            raise AssertionError("Missing command in path")
    if active:
        subpaths.append(active)
    return subpaths


def cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def strict_crossings(points):
    findings = []
    for i in range(len(points)-1):
        for j in range(i+2, len(points)-1):
            if i == 0 and j == len(points)-2:
                continue
            a, b, c, d = points[i], points[i+1], points[j], points[j+1]
            if cross(a, b, c)*cross(a, b, d) < -1e-8 and cross(c, d, a)*cross(c, d, b) < -1e-8:
                findings.append([i, j])
    return findings


SCOPES = ((companion, "S14", 264, 276), (buyer, "S19", 393, 422),
          (buyer, "S20", 423, 455), (buyer, "S21", 456, 474),
          (buyer, "S22", 475, 499), (buyer, "S23", 500, 533))


def audit():
    results, coverage, seen_drawings, seen_paths, crossings = [], [], {}, {}, []
    for module, shot, first, last in SCOPES:
        assert module.get_pose_spec(shot, first-1) is None
        assert module.get_pose_spec(shot, last+1) is None
        assert module.get_pose_spec(shot, first+.5) is None
        frames, references = [], set()
        for frame in range(first, last+1):
            spec = module.get_pose_spec("V01_"+shot, frame)
            assert spec is not None, (shot, frame)
            assert spec["frames"][0] <= frame <= spec["frames"][1]
            assert first <= spec["reference_frame"] <= last
            assert spec["native_visual_pass"] is False and spec["native_motion_pass"] is False
            assert spec["native_parent_anchor"] == "V01_E46_ROOT"
            assert spec["source_sha256"] == module.SOURCE_SHA256
            assert spec["placement_evidence"]["source_sha256"] == module.SOURCE_SHA256
            assert spec["placement_evidence"]["all_source_frames_directly_inspected"] is True
            assert spec["placement_evidence"]["native_placement_checked"] is False
            placement = spec["measured_placement"]
            assert set(placement) == {"scale", "rotation_degrees", "translation_canvas", "pivot_canvas"}
            assert math.isfinite(placement["scale"]) and placement["scale"] > 0.
            assert math.isfinite(placement["rotation_degrees"])
            for key in ("translation_canvas", "pivot_canvas"):
                assert len(placement[key]) == 2 and all(math.isfinite(v) for v in placement[key])
            if frame == spec["reference_frame"]:
                assert abs(placement["scale"]-1.) < 1e-9
                assert abs(placement["rotation_degrees"]) < 1e-9
                assert max(map(abs, placement["translation_canvas"])) < 1e-9
            rows = spec["factory"](); assert rows
            assert len({r["name"] for r in rows}) == len(rows), (shot, frame)
            groups = {r["group"] for r in rows}
            assert "head" in groups
            if shot != "S23":
                assert "face" in groups
            else:
                assert not spec["eye_centres_canvas"] and "face" not in groups
            for key, point in spec["contact_landmarks_canvas"].items():
                assert len(point) == 2 and all(math.isfinite(v) for v in point)
                assert spec["contact_groups"][key] in groups
            contacts = spec.get("native_plane_contacts", [])
            if spec["contact_binding_status"] == "EXPLICIT_NATIVE_PLANE_CONTACTS":
                assert contacts and not spec["native_contact_binding_checked"] and not spec["contact_pass"]
                for item in contacts:
                    assert item["landmark"] in spec["contact_landmarks_canvas"]
                    assert item["group"] == spec["contact_groups"][item["landmark"]]
                    surface = item["surface"]
                    assert surface["owner_root"] == "V01_E46_ROOT"
                    if shot == "S23":
                        assert surface["source_part_contains"] == "/door_4/"
                        assert surface["topology_counts"] == [5889, 8117, 24351] and surface["triangles_only"]
                    else:
                        assert surface["source_part_contains"] == "/steering-wheel-rim_"
                    assert item["clearance_m"] == .002
            else:
                assert spec["contact_binding_status"] == "NO_VISIBLE_SURFACE_CONTACT"
                assert not spec["contact_landmarks_canvas"] and not contacts
            drawing_key = spec["drawing_id"]
            signature = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
            if drawing_key in seen_drawings:
                assert seen_drawings[drawing_key] == signature, drawing_key
            else:
                seen_drawings[drawing_key] = signature
                fills, strokes, subpaths, maximum_width = 0, 0, 0, 0.
                for row in rows:
                    assert row["color"] in spec["palette"], row["name"]
                    assert re.fullmatch(r"[0-9A-Fa-f]{6}", spec["palette"][row["color"]])
                    assert math.isfinite(row["layer"]) and math.isfinite(row["outline_width"])
                    assert row["outline_width"] >= 0.
                    maximum_width = max(maximum_width, row["outline_width"])
                    paths = sampled_subpaths(row["path"])
                    if row["stroke"]:
                        strokes += 1; subpaths += len(paths)
                        assert row["outline_width"] > 0.
                    else:
                        fills += 1
                        assert len(paths) == 1 and row["path"].endswith("Z"), row["name"]
                        assert paths[0][0] == paths[0][-1]
                        area = .5*sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(paths[0], paths[0][1:]))
                        assert abs(area) > 1e-6, row["name"]
                        if row["path"] not in seen_paths:
                            seen_paths[row["path"]] = strict_crossings(paths[0])
                        found = seen_paths[row["path"]]
                        if found:
                            crossings.append({"shot": shot, "frame": frame, "name": row["name"], "segments": found})
                results.append({"shot": shot, "first_evaluated_frame": frame,
                                "drawing_id": drawing_key, "drawing_data_sha256": signature,
                                "contours": len(rows), "fills": fills, "strokes": strokes,
                                "stroke_subpaths_requiring_native_pen_lift": subpaths,
                                "max_outline_width_canvas": maximum_width, "groups": sorted(groups),
                                "native_surface_binding_checked": False, "quality_pass": False})
            frames.append(frame); references.add(spec["reference_frame"])
        coverage.append({"shot": shot, "frames": [first, last], "frame_count": len(frames),
                         "source_reference_frames": sorted(references), "complete": True,
                         "native_visual_pass": False, "native_motion_pass": False})
    assert not crossings, json.dumps(crossings, indent=2)
    assert buyer.get_pose_spec("S21", 459)["expression"] == "small_open"
    assert buyer.get_pose_spec("S21", 460)["expression"] == "wide_toothy"
    assert buyer.get_pose_spec("S21", 464)["expression"] == "wide_toothy"
    assert buyer.get_pose_spec("S21", 465)["expression"] == "closed_smile"
    assert buyer.get_pose_spec("S19", 409)["reference_frame"] == 405
    assert buyer.get_pose_spec("S19", 410)["reference_frame"] == 418
    assert buyer.get_pose_spec("S19", 421)["reference_frame"] == 421
    assert buyer.get_pose_spec("S20", 435)["expression"] == "closed"
    assert buyer.get_pose_spec("S20", 445)["expression"] == "round"
    assert buyer.get_pose_spec("S22", 477)["expression"] == "closed_smile_blink"
    assert buyer.get_pose_spec("S22", 478)["expression"] == "closed_smile_blink"
    assert buyer.get_pose_spec("S22", 479)["expression"] == "open_peace"
    assert not buyer.get_pose_spec("S22", 499)["native_plane_contacts"]
    assert "bpy" not in sys.modules
    module_paths = [Path(m.__file__) for m in (companion, buyer)]
    module_paths += [Path(buyer.__file__).with_name(name) for name in
                     ("buyer_pose_variants_r03.py", "buyer_source_placement_r03.py", "buyer_rear_departure_r03.py")]
    return {
        "schema": "COMPANION_BUYER_R03_PURE_LIBRARY_AUDIT", "passed": True,
        "source_video_sha256": buyer.SOURCE_SHA256,
        "modules": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in module_paths},
        "source_coverage": coverage, "source_covered_frames": sum(r["frame_count"] for r in coverage),
        "unsupported_frames_fail_closed": True, "all_fills_single_closed_contour": True,
        "unique_drawing_states": len(results), "unique_filled_paths_checked": len(seen_paths),
        "sampled_fill_crossings": 0,
        "cubic_crossing_check": "24 subdivisions per cubic; detects strict sampled edge crossings, not a complete exact-curve proof",
        "custom_palette_roles_and_coloured_strokes_preserved_in_data": True,
        "native_builder_must_split_M_stroke_subpaths": True,
        "source_placement_uniform_similarity_only": True, "all_visible_cabin_art_inherits_native_carrier": True,
        "cases": results, "local_Blender_execution": False, "images_generated": False,
        "anatomy_contact_gaze_native_pass": False, "native_visual_pass": False,
        "native_motion_pass": False, "full_video_qa_rounds": 0,
    }


if __name__ == "__main__":
    result = audit()
    target = Path(__file__).with_name("PURE_AUDIT.json")
    target.write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps({"passed": result["passed"], "source_covered_frames": result["source_covered_frames"],
                      "unique_drawing_states": result["unique_drawing_states"],
                      "unique_filled_paths_checked": result["unique_filled_paths_checked"],
                      "output": str(target)}, indent=2))
