#!/usr/bin/env python3
"""Two-frame diagnostic from the saved scene alone. Never invokes build/stage.

Launch Blender with --disable-autoexec. This script changes only temporary
render resolution/sample/output settings and never saves the scene file.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--scene", required=True)
p.add_argument("--output", required=True)
p.add_argument("--frames", default="194,589")
p.add_argument("--width", type=int, default=360)
p.add_argument("--height", type=int, default=640)
p.add_argument("--samples", type=int, default=8)
args = p.parse_args(argv)
scene_path = Path(args.scene).resolve()
out = Path(args.output).resolve()
out.mkdir(parents=True, exist_ok=True)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


before = digest(scene_path)
properties = bpy.ops.wm.open_mainfile.get_rna_type().properties.keys()
kwargs = {"filepath": str(scene_path)}
if "use_scripts" in properties:
    kwargs["use_scripts"] = False
bpy.ops.wm.open_mainfile(**kwargs)
source = bpy.data.texts.get("V2_BUILD_SOURCE.py")
handlers = {
    name: [{"module": getattr(callback, "__module__", None), "name": getattr(callback, "__name__", str(callback))} for callback in getattr(bpy.app.handlers, name)]
    for name in ["frame_change_pre", "frame_change_post"]
}
assert not any(handlers.values()), "Unexpected frame-change handlers; do not claim standalone baked replay"
s = bpy.context.scene
native_settings = {"resolution": [s.render.resolution_x, s.render.resolution_y], "resolution_percentage": s.render.resolution_percentage, "engine": s.render.engine, "samples": s.cycles.samples if s.render.engine == "CYCLES" else None}
s.render.resolution_x = args.width
s.render.resolution_y = args.height
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.threads_mode = "FIXED"
s.render.threads = 4
if s.render.engine == "CYCLES":
    s.cycles.samples = args.samples
    s.cycles.adaptive_min_samples = min(args.samples, s.cycles.adaptive_min_samples)
    s.render.use_persistent_data = True
report = {
    "schema": 1, "scope": "Saved-scene replay without executing builder/stage/text or frame-change handlers. Actual image review still required.",
    "scene": str(scene_path), "scene_sha256": before,
    "embedded_builder_sha256": hashlib.sha256(source.as_string().encode()).hexdigest() if source else None,
    "native_settings": native_settings, "diagnostic_settings": {"resolution": [args.width, args.height], "samples": args.samples},
    "frame_change_handlers": handlers, "frames": [], "visual_review": "pending",
}
for frame in [int(value) for value in args.frames.split(",") if value.strip()]:
    started = time.monotonic()
    s.frame_set(frame)
    bpy.context.view_layer.update()
    destination = out / f"replay_{frame:04d}.png"
    s.render.filepath = str(destination)
    visible_by_source = {}
    for ob in s.objects:
        if ob.type != "MESH" or ob.hide_render or all(col.hide_render for col in ob.users_collection):
            continue
        source_id = ob.get("source_asset", "MISSING")
        visible_by_source[source_id] = visible_by_source.get(source_id, 0) + 1
    face_values = {}
    for material in bpy.data.materials:
        if "hand repainted face" not in material.name or not material.use_nodes:
            continue
        for node in material.node_tree.nodes:
            if node.type == "VECT_MATH" and node.operation == "ADD":
                face_values[material.name] = list(node.inputs[1].default_value)
    bpy.ops.render.render(write_still=True)
    report["frames"].append({"frame": frame, "path": str(destination), "sha256": digest(destination), "seconds": time.monotonic() - started, "visible_mesh_objects_by_source": visible_by_source, "face_atlas_offsets": face_values, "camera_location": list(s.camera.matrix_world.translation), "camera_lens": s.camera.data.lens})
    (out / "REPLAY_REPORT.json").write_text(json.dumps(report, indent=2))
report["scene_file_unchanged"] = digest(scene_path) == before
assert report["scene_file_unchanged"]
(out / "REPLAY_REPORT.json").write_text(json.dumps(report, indent=2))
print("SAVED_SCENE_REPLAY_COMPLETE", json.dumps({"frames": len(report["frames"]), "source_file_unchanged": report["scene_file_unchanged"]}), flush=True)
