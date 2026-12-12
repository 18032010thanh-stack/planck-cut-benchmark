#!/usr/bin/env python3
"""Read-only V1 native-film audit; never imports or executes the scene builder."""
import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--scene", required=True)
parser.add_argument("--expected-builder", required=True)
parser.add_argument("--used-manifest", required=True)
parser.add_argument("--output", required=True)
parser.add_argument("--replay", action="store_true")
parser.add_argument("--replay-dir")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
scene_path = Path(args.scene).resolve()


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def action_info(ob):
    action = ob.animation_data.action if ob and ob.animation_data else None
    if not action:
        return None
    return {"name": action.name, "frame_range": list(action.frame_range),
            "fcurves": len(action.fcurves), "keyframes": sum(len(f.keyframe_points) for f in action.fcurves),
            "muted_fcurves": sum(bool(f.mute) for f in action.fcurves)}


def descendants(ob):
    result = []
    for child in ob.children:
        result.append(child)
        result.extend(descendants(child))
    return result


def vector(v):
    return [round(float(x), 7) for x in v]


def visible_geometry(ob):
    return ob.type in {"MESH", "CURVE"} and not ob.hide_render and max(abs(v) for v in ob.matrix_world.to_scale()) > .005


def group_state(root, phrase):
    matches = [ob for ob in descendants(root) if phrase in ob.name and ob.type == "EMPTY"]
    return [{"name": ob.name, "local_scale": vector(ob.scale), "world_scale": vector(ob.matrix_world.to_scale()),
             "hide_render": bool(ob.hide_render), "visible_geometry": sum(visible_geometry(child) for child in descendants(ob))} for ob in matches]


def actor_snapshot(root):
    return {"root": root.name, "location": vector(root.matrix_world.translation),
            "visible_geometry": sum(visible_geometry(ob) for ob in descendants(root)),
            "groups": {phrase: group_state(root, phrase) for phrase in [" head", "side profile", "crossed arm pose", "folded kneeling", "smile", "squeezed eyes"]},
            "hands": [{"name": ob.name, "location": vector(ob.matrix_world.translation),
                       "palm_point": vector(ob.matrix_world @ Vector((0, 0, -.06)))} for ob in descendants(root) if ob.type == "EMPTY" and " hand " in ob.name],
            "root_action": action_info(root)}


before = sha256(scene_path)
bpy.context.preferences.filepaths.use_scripts_auto_execute = False
bpy.ops.wm.open_mainfile(filepath=str(scene_path), use_scripts=False, load_ui=False)
scene = bpy.context.scene
text = bpy.data.texts.get("build.py")
text_string = text.as_string() if text else ""
source_sha = hashlib.sha256(text_string.encode()).hexdigest() if text else None
normalized_sha = hashlib.sha256((text_string.rstrip("\n") + "\n").encode()).hexdigest() if text else None
source_matches = args.expected_builder in {source_sha, normalized_sha}
used = {row["slug"] for row in json.loads(Path(args.used_manifest).read_text())["assets"]}
imported = [ob for ob in scene.objects if ob.get("provenance")]
source_ids = {ob["provenance"] for ob in imported}
rig_names = ["HERO_OUTDOOR", "HERO_BACK", "HERO_RENOVATE", "HERO_RENOVATE_BACK", "HERO_AT_DOOR", "HERO_AT_DOOR_BACK", "FRIEND_AT_DOOR", "HERO_FINAL", "FRIEND_FINAL"]
rigs = [scene.objects.get(name) for name in rig_names]
missing_rigs = [name for name, ob in zip(rig_names, rigs) if ob is None]
rigs = [ob for ob in rigs if ob is not None]
unpacked = [im.name for im in bpy.data.images if im.source != "GENERATED" and im.type not in {"RENDER_RESULT", "COMPOSITING"} and not im.packed_file and not im.packed_files]
handler_names = {name: [getattr(fn, "__module__", "") + "." + getattr(fn, "__name__", repr(fn)) for fn in getattr(bpy.app.handlers, name)] for name in ["frame_change_pre", "frame_change_post", "depsgraph_update_pre", "depsgraph_update_post", "render_pre", "render_post"]}
snapshots = []
for frame in [24, 194, 287, 489, 588]:
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    actors = [actor_snapshot(root) for root in rigs]
    camera = scene.camera
    snapshots.append({"frame": frame, "camera": {"name": camera.name, "location": vector(camera.matrix_world.translation), "rotation": vector(camera.matrix_world.to_euler()), "lens": float(camera.data.lens)},
                      "visible_scene_geometry": sum(visible_geometry(ob) for ob in scene.objects),
                      "active_actor_names": [row["root"] for row in actors if row["visible_geometry"]], "actors": actors,
                      "broom": {"location": vector(scene.objects["broom sweep controller"].matrix_world.translation), "visible_geometry": sum(visible_geometry(ob) for ob in descendants(scene.objects["broom sweep controller"]))}})

motion = []
for frame in [588, 589, 598]:
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    left = scene.objects["HERO_FINAL hand 1"]
    right = scene.objects["FRIEND_FINAL hand -1"]
    pleft, pright = left.matrix_world @ Vector((0, 0, -.06)), right.matrix_world @ Vector((0, 0, -.06))
    red, green = scene.objects["HERO_FINAL"], scene.objects["FRIEND_FINAL"]
    motion.append({"frame": frame, "palm_gap": (pleft-pright).length,
                   "red_palm": vector(pleft), "green_palm": vector(pright),
                   "root_gap": (red.matrix_world.translation-green.matrix_world.translation).length,
                   "red_root": vector(red.matrix_world.translation), "green_root": vector(green.matrix_world.translation)})

snapshot_map = {r["frame"]: r for r in snapshots}
def actor_at(frame, name):
    return next(a for a in snapshot_map[frame]["actors"] if a["root"] == name)

def group_scale(frame, actor, phrase):
    groups = actor_at(frame, actor)["groups"][phrase]
    return max((max(abs(x) for x in g["local_scale"]) for g in groups), default=0)

camera_action = action_info(scene.camera)
actions = list(bpy.data.actions)
checks = {
    "embedded_builder_matches_release": source_matches,
    "frame_range_1_599": scene.frame_start == 1 and scene.frame_end == 599,
    "fps24": scene.render.fps == 24 and abs(scene.render.fps_base - 1) < 1e-8,
    "native1080x1920": scene.render.resolution_x == 1080 and scene.render.resolution_y == 1920 and scene.render.resolution_percentage == 100,
    "cycles32": scene.render.engine == "CYCLES" and scene.cycles.samples == 32,
    "used_model_inventory16": source_ids == used and len(used) == 16,
    "imported_instances236": len(imported) == 236,
    "nine_authored_rig_instances_present": not missing_rigs,
    "all_rig_instances_have_baked_actions": all(action_info(root) and action_info(root)["fcurves"] > 0 for root in rigs),
    "camera_baked1_599": camera_action is not None and camera_action["frame_range"][0] <= 1 and camera_action["frame_range"][1] >= 599,
    "film_actions_present_unmuted": len(actions) > 0 and all(not f.mute for action in actions for f in action.fcurves),
    "all_external_images_packed": not unpacked,
    "no_linked_libraries": len(bpy.data.libraries) == 0,
    "no_animation_or_render_handlers": not any(handler_names.values()),
    "portrait24_only_hero": snapshot_map[24]["active_actor_names"] == ["HERO_OUTDOOR"],
    "portrait24_crossed_arms_and_smile": group_scale(24, "HERO_OUTDOOR", "crossed arm pose") > .5 and group_scale(24, "HERO_OUTDOOR", "smile") > .5,
    "grimace194_active": snapshot_map[194]["active_actor_names"] == ["HERO_RENOVATE"] and group_scale(194, "HERO_RENOVATE", "squeezed eyes") > .5,
    "jump287_back_actor_broom_visible": snapshot_map[287]["active_actor_names"] == ["HERO_RENOVATE_BACK"] and snapshot_map[287]["broom"]["visible_geometry"] > 0,
    "showcase489_no_actors": not snapshot_map[489]["active_actor_names"],
    "highfive588_both_profiles": set(snapshot_map[588]["active_actor_names"]) == {"HERO_FINAL", "FRIEND_FINAL"} and all(group_scale(588, name, "side profile") > .5 for name in ["HERO_FINAL", "FRIEND_FINAL"]),
    "palms_approach589_from588": motion[1]["palm_gap"] < motion[0]["palm_gap"],
    "roots_approach589_from588": motion[1]["root_gap"] < motion[0]["root_gap"],
    "recoil_motion598_differs_from_contact": motion[2]["red_palm"] != motion[1]["red_palm"],
}
replay = []
if args.replay and all(checks.values()):
    output = Path(args.replay_dir or Path(args.output).parent / "replay_diagnostics")
    output.mkdir(parents=True, exist_ok=True)
    scene.render.resolution_x, scene.render.resolution_y = 360, 640
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 16
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    for frame in [24, 589]:
        scene.frame_set(frame)
        scene.render.filepath = str(output / f"native_replay_{frame:04d}.png")
        started = time.time()
        bpy.ops.render.render(write_still=True)
        path = Path(scene.render.filepath)
        replay.append({"frame": frame, "path": str(path), "sha256": sha256(path), "seconds": round(time.time()-started, 3), "width": 360, "height": 640, "samples": 16})
checks["scene_file_unchanged"] = sha256(scene_path) == before
report = {
    "schema": 1,
    "scope": "Read-only native scene identity and baked camera/rig/expression/visibility evaluation at five keyframes plus high-five contact/recoil sampling. No builder or embedded Text is executed; no visual equivalence is certified by these numeric checks.",
    "scene_path": str(scene_path), "scene_sha256": before, "scene_bytes": scene_path.stat().st_size,
    "embedded_builder_sha256": source_sha,
    "embedded_builder_terminal_newline_normalized_sha256": normalized_sha,
    "blender": bpy.app.version_string, "unique_source_models": sorted(source_ids),
    "imported_instances": len(imported), "missing_rigs": missing_rigs,
    "camera_action": camera_action, "actions": len(actions),
    "images": len(bpy.data.images), "unpacked_images": unpacked, "handlers": handler_names,
    "snapshots": snapshots, "highfive_motion": motion, "replay_renders": replay,
    "checks": checks, "eligible_for_packaging": all(checks.values()),
}
Path(args.output).parent.mkdir(parents=True, exist_ok=True)
Path(args.output).write_text(json.dumps(report, indent=2) + "\n")
print("V1_NATIVE_PACK_AUDIT", json.dumps({"eligible": report["eligible_for_packaging"], "checks": checks}), flush=True)
if not report["eligible_for_packaging"]:
    raise SystemExit(2)
