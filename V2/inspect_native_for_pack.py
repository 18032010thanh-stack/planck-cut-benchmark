#!/usr/bin/env python3
"""Read-only eligibility check before a designated native scene is packaged."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--scene", required=True)
p.add_argument("--expected-builder", required=True)
p.add_argument("--used-manifest", required=True)
p.add_argument("--output", required=True)
args = p.parse_args(argv)
scene_path = Path(args.scene).resolve()


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def action_info(action):
    if not action:
        return None
    return {"name": action.name, "range": list(action.frame_range), "fcurves": len(action.fcurves)}


before = sha(scene_path)
bpy.ops.wm.open_mainfile(filepath=str(scene_path))
s = bpy.context.scene
text = bpy.data.texts.get("V2_BUILD_SOURCE.py")
source_sha = hashlib.sha256(text.as_string().encode()).hexdigest() if text else None
used = {r["id"] for r in json.loads(Path(args.used_manifest).read_text())["assets"]}
mesh_objects = [ob for ob in s.objects if ob.type == "MESH"]
source_ids = {ob.get("source_asset") for ob in mesh_objects}
missing = [ob.name for ob in mesh_objects if not ob.get("source_asset") or not ob.get("asset_source") or not ob.get("asset_license")]
source_actions = [a for a in bpy.data.actions if a.name.startswith("SOURCE_")]
film_actions = [a for a in bpy.data.actions if not a.name.startswith("SOURCE_")]
armatures = [ob for ob in s.objects if ob.type == "ARMATURE"]
rigs = [{"object": ob.name, "bones": len(ob.data.bones), "action": action_info(ob.animation_data.action if ob.animation_data else None)} for ob in armatures]
camera_action = action_info(s.camera.animation_data.action if s.camera and s.camera.animation_data else None)
unpacked = [im.name for im in bpy.data.images if im.source != "GENERATED" and not im.packed_file and not im.packed_files]


def spans_full(action):
    return action is not None and action["range"][0] <= 1 and action["range"][1] >= 599


checks = {
    "embedded_builder_matches_release": source_sha == args.expected_builder,
    "frame_range_1_599": s.frame_start == 1 and s.frame_end == 599,
    "fps24": s.render.fps == 24 and abs(s.render.fps_base - 1) < 1e-8,
    "native1080x1920": s.render.resolution_x == 1080 and s.render.resolution_y == 1920 and s.render.resolution_percentage == 100,
    "source_inventory_matches39": source_ids == used and len(used) == 39,
    "all_mesh_provenance_present": not missing,
    "two_deform_rigs_55bones": len(rigs) == 2 and all(r["bones"] == 55 for r in rigs),
    "both_rig_actions_baked1_599": all(spans_full(r["action"]) for r in rigs),
    "camera_action_baked1_599": spans_full(camera_action),
    "nine_source_actions_preserved": len(source_actions) == 9 and all(a.use_fake_user for a in source_actions),
    "film_actions_present": len(film_actions) > 0,
    "all_external_images_packed": not unpacked,
    "scene_file_unchanged": sha(scene_path) == before,
}
report = {
    "schema": 1, "scope": "Read-only native-scene identity, provenance and animation eligibility; not a visual quality or render replay pass.",
    "scene_path": str(scene_path), "scene_sha256": before, "scene_bytes": scene_path.stat().st_size,
    "embedded_builder_sha256": source_sha, "blender": bpy.app.version_string,
    "frames": [s.frame_start, s.frame_end], "resolution": [s.render.resolution_x, s.render.resolution_y],
    "fps": s.render.fps / s.render.fps_base, "mesh_objects": len(mesh_objects),
    "unique_source_models": sorted(source_ids), "missing_provenance": missing,
    "rigs": rigs, "camera_action": camera_action, "source_actions": len(source_actions),
    "film_actions": len(film_actions), "images": len(bpy.data.images), "unpacked_images": unpacked,
    "checks": checks, "eligible_for_packaging": all(checks.values()),
}
Path(args.output).write_text(json.dumps(report, indent=2))
print("NATIVE_PACK_CHECK", json.dumps({"eligible": report["eligible_for_packaging"], "checks": checks}), flush=True)
if not report["eligible_for_packaging"]:
    raise SystemExit(2)
