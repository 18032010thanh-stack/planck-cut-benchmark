"""Pure coverage, authored-path, landmark and source-evidence checks.

No Blender or local artwork renderer is imported. These checks cannot
award anatomy, native occlusion, glass, motion or final-film acceptance.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.characters import owner_cabin_library_r03 as library
from car_references.characters import owner_cabin_tracks_r03 as tracks
from car_references.characters.artwork_r01 import PALETTE
from car_references.characters.native_candidate import _point

NUMBER = r"[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?"


def _path(path):
    assert not re.sub(r"[MLCZ]|"+NUMBER+r"|\s+", "", path)
    tokens = re.findall(r"[MLCZ]|"+NUMBER, path)
    i, points, current, start = 0, [], None, None
    while i < len(tokens):
        op = tokens[i]; i += 1
        if op in ("M", "L"):
            p = tuple(map(float, tokens[i:i+2])); i += 2
            assert len(p) == 2 and all(map(math.isfinite, p))
            if op == "M":
                assert start is None, "Filled/stroked compound subpath not used in this library"
                start = p
            assert start is not None
            points.append(p); current = p
        elif op == "C":
            assert current is not None
            p = tuple(map(float, tokens[i:i+6])); i += 6
            assert len(p) == 6 and all(map(math.isfinite, p))
            first, second, last, old = p[:2], p[2:4], p[4:], current
            for sample in range(1, 33):
                t = sample/32.; u = 1.-t
                points.append(tuple(u**3*old[j]+3*u*u*t*first[j]+3*u*t*t*second[j]+t**3*last[j]
                                    for j in (0, 1)))
            current = last
        elif op == "Z":
            assert start is not None
            if points[-1] != start:
                points.append(start)
            current = start
        else:
            raise AssertionError("Unsupported authored contour operator")
    return points


def _cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def _crossings(points):
    found = []
    for i in range(len(points)-1):
        for j in range(i+2, len(points)-1):
            if i == 0 and j == len(points)-2:
                continue
            a, b, c, d = points[i], points[i+1], points[j], points[j+1]
            if _cross(a, b, c)*_cross(a, b, d) < -1e-8 and _cross(c, d, a)*_cross(c, d, b) < -1e-8:
                found.append([i, j])
    return found


def _inside(point, polygon):
    x, y = point
    inside = False
    for a, b in zip(polygon, polygon[1:]):
        if (a[1] > y) != (b[1] > y):
            hit = a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1])
            if x < hit:
                inside = not inside
    return inside


def audit():
    source = json.loads(Path(__file__).with_name("S13_SOURCE_PLACEMENT_MEASUREMENTS.json").read_text())
    absence = json.loads(Path(__file__).with_name("S02_SOURCE_OBSERVED_OCCLUSION.json").read_text())
    assert hashlib.sha256(Path(__file__).with_name("S13_SOURCE_PLACEMENT_MEASUREMENTS.json").read_bytes()).hexdigest() == tracks.PLACEMENT_EVIDENCE_SHA256
    assert hashlib.sha256(Path(__file__).with_name("S02_SOURCE_OBSERVED_OCCLUSION.json").read_bytes()).hexdigest() == tracks.ABSENCE_EVIDENCE_SHA256
    assert source["source_video_sha256"] == absence["source_video_sha256"] == library.SOURCE_SHA256
    assert absence["unique_source_frames_reviewed"] == 21
    assert set(source["source_frames_reviewed"]) == set(range(249, 262))
    assert {r["frame"] for r in absence["frames"]} == set(range(15, 36))
    records, signatures, fills, strokes = [], {}, 0, 0
    for frame in range(15, 36):
        assert library.get_pose_spec("V01_S02", frame) is None
        row = library.get_absence_spec("V01_S02", frame)
        assert row and row["frame"] == frame and row["drawing_required"] is False
        assert row["absence_kind"] == "SOURCE_OBSERVED_OCCLUSION"
        assert not row["physical_driver_absence_inferred"]
        assert row["source_jpeg_sha256"] == absence["frames"][frame-15]["source_jpeg_sha256"]
    for frame in range(249, 262):
        assert library.get_absence_spec("V01_S13", frame) is None
        spec = library.get_pose_spec("V01_S13", frame)
        assert spec and spec["frames"][0] <= frame <= spec["frames"][1]
        assert spec["reference_frame"] in library.AVAILABLE_CANONICAL_FRAMES
        assert spec["native_parent_anchor"] == "V01_E46_ROOT" and spec["depth_anchor"] == "driver_seat"
        assert spec["contact_binding_status"] == "NO_VISIBLE_SURFACE_CONTACT"
        assert not spec["native_plane_contacts"] and not spec["contact_landmarks_canvas"]
        for key in ("native_visual_pass", "native_motion_pass", "native_occlusion_checked", "native_contact_binding_checked", "contact_pass", "production_activation"):
            assert spec[key] is False
        p = spec["measured_placement"]
        assert set(p) == {"scale", "rotation_degrees", "translation_canvas", "pivot_canvas"}
        assert math.isfinite(p["scale"]) and p["scale"] > 0 and math.isfinite(p["rotation_degrees"])
        assert all(len(p[k]) == 2 and all(map(math.isfinite, p[k])) for k in ("translation_canvas", "pivot_canvas"))
        if frame == spec["reference_frame"]:
            assert p["scale"] == 1 and p["rotation_degrees"] == 0 and p["translation_canvas"] == [0., 0.]
        evidence = spec["placement_evidence"]
        assert evidence["frame"] == frame and evidence["source_sha256"] == library.SOURCE_SHA256
        assert evidence["all_source_frames_directly_inspected"] and not evidence["native_placement_checked"]
        measured = source["measurements"][str(frame)]
        assert measured["source_jpeg_sha256"] == evidence["source_jpeg_sha256"]
        errors = []
        for name, point in measured["canonical_landmarks"].items():
            projected = _point(point, p)
            assert math.dist(projected, measured["predicted_landmarks"][name]) < 1e-8
            errors.append(math.dist(projected, measured["observed_landmarks"][name]))
        assert abs(math.sqrt(sum(v*v for v in errors)/len(errors))-evidence["landmark_rms_canvas"]) < 1e-8
        rows = spec["factory"]()
        assert rows and len({r["name"] for r in rows}) == len(rows)
        assert {r["group"] for r in rows} == {"body", "neck", "head", "face"}
        assert all(r["color"] in PALETTE for r in rows)
        signature = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
        drawing_id = spec["drawing_id"]
        if drawing_id in signatures:
            assert signatures[drawing_id] == signature
        else:
            signatures[drawing_id] = signature
            head_fills = []
            for row in rows:
                points = _path(row["path"])
                assert math.isfinite(row["layer"]) and math.isfinite(row["outline_width"]) and row["outline_width"] >= 0
                if row["stroke"]:
                    strokes += 1
                    assert row["outline_width"] > 0
                else:
                    fills += 1
                    assert points[0] == points[-1] and row["path"].endswith("Z")
                    area = .5*sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(points, points[1:]))
                    assert abs(area) > 1e-6 and not _crossings(points), row["name"]
                    if row["group"] == "head" and row["color"] == "skin":
                        head_fills.append(points)
            for eye, point in spec["eye_centres_canvas"].items():
                assert any(_inside(point, polygon) for polygon in head_fills), (drawing_id, eye)
        records.append({"frame": frame, "drawing_id": drawing_id, "canonical_frame": spec["reference_frame"],
                        "artwork_sha256": signature, "placement": p,
                        "source_landmark_rms_canvas": evidence["landmark_rms_canvas"],
                        "source_landmark_max_error_canvas": evidence["landmark_max_error_canvas"],
                        "head_pivot_canvas_after_placement": _point(spec["head_pivot"], p),
                        "source_occluders": evidence["source_observed_occluders"]})
    negatives = 0
    for bad in (True, False, float("nan"), float("inf"), "251", None, 250.5, -1, 14, 36, 248, 262):
        for shot in ("V01_S02", "V01_S13"):
            assert library.get_pose_spec(shot, bad) is None
            assert library.get_absence_spec(shot, bad) is None
            negatives += 2
    assert library.get_pose_spec("V01_S14", 251) is None
    assert library.get_absence_spec("V01_S14", 15) is None
    negatives += 2
    # Returned containers are independent: callers cannot silently rewrite
    # subsequent source frames by mutating a placement or evidence list.
    p = tracks.placement_at("V01_S13", 251); p["translation_canvas"][0] = 900
    assert tracks.placement_at("V01_S13", 251)["translation_canvas"] == [0., 0.]
    e = tracks.receipt_at("V01_S13", 251); e["source_observed_occluders"].clear()
    assert tracks.receipt_at("V01_S13", 251)["source_observed_occluders"]
    assert "bpy" not in sys.modules
    module_files = [Path(library.__file__), Path(tracks.__file__)]
    return {
        "schema": "CAR_OWNER_CABIN_S02_S13_PURE_PREFLIGHT_R03", "passed": True,
        "source_video_sha256": library.SOURCE_SHA256,
        "modules": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in module_files},
        "total_unique_source_frames_reviewed": 34, "intentional_occlusion_frames": 21,
        "visible_actor_drawing_frames": 13, "unique_view_drawings": len(signatures),
        "canonical_frames": library.AVAILABLE_CANONICAL_FRAMES,
        "filled_paths_checked": fills, "stroke_paths_checked": strokes, "sampled_self_crossings": 0,
        "eyes_within_authored_skin_contours": True,
        "crossing_check_limit": "32 segments per cubic, strict sampled crossings only; not an exact curve simplicity proof",
        "unsupported_input_checks": negatives, "returned_evidence_isolated_from_mutation": True,
        "uniform_similarity_only": True, "runtime_external_source_or_provenance_files_required": False,
        "maximum_source_landmark_rms_canvas": max(r["source_landmark_rms_canvas"] for r in records),
        "maximum_source_landmark_residual_canvas": max(r["source_landmark_max_error_canvas"] for r in records),
        "landmark_fit_is_not_contour_or_anatomy_accuracy": True,
        "view_exposure_frames": records, "native_frames_built_or_rendered": 0,
        "local_Blender_execution": False, "local_artwork_raster_render": False, "AI_generated_images": False,
        "anatomy_contact_gaze_native_pass": False, "native_visual_pass": False,
        "native_motion_pass": False, "production_activation": False, "full_video_qa_rounds": 0,
    }


if __name__ == "__main__":
    result = audit()
    target = Path(__file__).with_name("PURE_PREFLIGHT.json")
    target.write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps({"passed": result["passed"], "visible_frames": result["visible_actor_drawing_frames"],
                      "source_occluded_frames": result["intentional_occlusion_frames"],
                      "view_drawings": result["unique_view_drawings"], "filled_paths": result["filled_paths_checked"],
                      "source_landmark_max_residual_canvas": result["maximum_source_landmark_residual_canvas"],
                      "output": str(target)}, indent=2))
