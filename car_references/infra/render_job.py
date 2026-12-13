#!/usr/bin/env python3
"""Run an immutable CPU Blender chunk on GitHub; retain partial valid evidence."""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import resource
import shutil
import struct
import subprocess
import time
import zlib

ROOT = Path(__file__).resolve().parents[2]


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def png_info(path: Path) -> dict:
    """Check CRCs and lossless scanline decompression without extra dependencies."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Invalid PNG signature: {path.name}")
    position, compressed, header, ended = 8, [], None, False
    while position < len(data):
        if position + 12 > len(data):
            raise ValueError("Truncated PNG chunk")
        length = struct.unpack(">I", data[position:position + 4])[0]
        kind = data[position + 4:position + 8]
        end = position + 8 + length
        if end + 4 > len(data):
            raise ValueError("Truncated PNG payload")
        payload = data[position + 8:end]
        if zlib.crc32(kind + payload) & 0xffffffff != struct.unpack(">I", data[end:end + 4])[0]:
            raise ValueError(f"PNG CRC mismatch: {kind!r}")
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", payload)
        elif kind == b"IDAT":
            compressed.append(payload)
        elif kind == b"IEND":
            ended = True
            position = end + 4
            break
        position = end + 4
    if not ended or header is None or position != len(data):
        raise ValueError("PNG is incomplete or has trailing data")
    width, height, bits, color, compression, filtering, interlace = header
    if (bits, compression, filtering, interlace) != (8, 0, 0, 0) or color not in (2, 6):
        raise ValueError("Expected noninterlaced RGB/RGBA 8-bit Blender PNG")
    channels = 3 if color == 2 else 4
    raw = zlib.decompress(b"".join(compressed))
    stride = width * channels + 1
    if len(raw) != stride * height or any(raw[row * stride] > 4 for row in range(height)):
        raise ValueError("PNG scanline data failed decoding")
    return {"width": width, "height": height, "channels": channels, "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


DRIVER = r'''"""Generated immutable per-job Blender driver; execution restricted to GitHub."""
import hashlib, importlib, json, math, os, re, shutil, subprocess, sys, time
from pathlib import Path
import bpy

if os.environ.get('GITHUB_ACTIONS') != 'true':
    raise RuntimeError('Blender rendering is restricted to GitHub Actions')
config_path = Path(sys.argv[sys.argv.index('--') + 1])
config = json.loads(config_path.read_text())
root = Path(config['root'])
sys.path.insert(0, str(root))
module = importlib.import_module(config['builder_module'])
request = config['request']
output = Path(config['output'])
records_path = output / 'receipts' / 'frame_records.json'
records = []
saved_keys = set()
title_cache = {}

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()

def record_json(value):
    return json.loads(json.dumps(value, default=lambda x: getattr(x, 'name', str(type(x))), allow_nan=False))

def camera_state(scene):
    camera = scene.camera
    if camera is None or camera.type != 'CAMERA':
        raise RuntimeError('Builder did not supply a scene camera')
    values = [float(v) for row in camera.matrix_world for v in row]
    if not all(math.isfinite(v) for v in values) or not math.isfinite(camera.data.lens) or camera.data.lens <= 0:
        raise RuntimeError('Camera contains invalid transforms or focal length')
    return {'name': camera.name, 'matrix_world': [round(v, 7) for v in values],
            'lens': round(camera.data.lens, 7), 'type': camera.data.type,
            'ortho_scale': round(camera.data.ortho_scale, 7),
            'clip_start': round(camera.data.clip_start, 7), 'clip_end': round(camera.data.clip_end, 7)}

def state_signature(scene):
    bpy.context.view_layer.update()
    objects = []
    for ob in sorted(scene.objects, key=lambda x: x.name):
        objects.append({'name': ob.name, 'type': ob.type,
                        'matrix_world': [round(float(v), 6) for row in ob.matrix_world for v in row],
                        'hide_render': bool(ob.hide_render),
                        'data': ob.data.name if ob.data is not None else None,
                        'vertices': len(ob.data.vertices) if ob.type == 'MESH' else None,
                        'polygons': len(ob.data.polygons) if ob.type == 'MESH' else None,
                        'splines': len(ob.data.splines) if ob.type == 'CURVE' else None,
                        'materials': [slot.material.name if slot.material else None for slot in ob.material_slots]})
    state = {'frame': scene.frame_current, 'range': [scene.frame_start, scene.frame_end],
             'camera': camera_state(scene), 'objects': objects,
             'resolution': [scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage],
             'fps': [scene.render.fps, scene.render.fps_base], 'engine': scene.render.engine,
             'samples': scene.cycles.samples, 'world': scene.world.name if scene.world else None}
    return hashlib.sha256(json.dumps(state, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()

def check_resources():
    if list(bpy.data.libraries):
        raise RuntimeError('Packed scene still has externally linked libraries')
    external = []
    images = 0
    for image in bpy.data.images:
        if image.source in ('FILE', 'TILED', 'SEQUENCE', 'MOVIE') and image.filepath:
            if image.packed_file or len(image.packed_files):
                images += 1
            else:
                external.append(('image', image.name, image.filepath))
    for font in bpy.data.fonts:
        if font.filepath and font.filepath != '<builtin>' and not font.packed_file:
            external.append(('font', font.name, font.filepath))
    if external:
        raise RuntimeError('Unpacked external scene resources: ' + repr(external))
    if bpy.data.sounds:
        raise RuntimeError('Environment snapshot unexpectedly contains audio')
    return {'packed_images': images, 'unpacked_external_resources': [], 'linked_libraries': 0}

def render_auxiliary(scene, frame):
    """Photograph this reconstructed scene for the phone before saving beauty."""
    keys = ('auxiliary_camera', 'auxiliary_image', 'auxiliary_exclude_prefixes')
    if not any(key in scene for key in keys):
        return None
    if not all(key in scene for key in keys):
        raise RuntimeError('Incomplete auxiliary camera/image/exclusion declaration')
    source_camera = scene.objects.get(scene['auxiliary_camera'])
    placeholder = bpy.data.images.get(scene['auxiliary_image'])
    prefixes = json.loads(scene['auxiliary_exclude_prefixes'])
    if source_camera is None or source_camera.type != 'CAMERA':
        raise RuntimeError('Declared auxiliary camera is absent or not a camera')
    if placeholder is None:
        raise RuntimeError('Declared phone screen placeholder image is missing')
    if not isinstance(prefixes, list) or not prefixes or any(not isinstance(p, str) or not p for p in prefixes):
        raise RuntimeError('Auxiliary exclusion prefixes must be a nonempty JSON list of names')
    excluded = [(ob, bool(ob.hide_render)) for ob in scene.objects if ob.name.startswith(tuple(prefixes))]
    original = {'camera': scene.camera, 'width': scene.render.resolution_x,
                'height': scene.render.resolution_y, 'percentage': scene.render.resolution_percentage,
                'use_nodes': scene.use_nodes, 'use_compositing': scene.render.use_compositing,
                'filepath': scene.render.filepath, 'film_transparent': scene.render.film_transparent}
    path = output / 'receipts' / 'auxiliary' / ('phone_capture_%06d.png' % frame)
    path.parent.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    try:
        for ob, _ in excluded:
            ob.hide_render = True
        scene.camera = source_camera
        scene.render.resolution_x = 360
        scene.render.resolution_y = 640
        scene.render.resolution_percentage = 100
        scene.render.film_transparent = False
        scene.use_nodes = False
        scene.render.use_compositing = False
        scene.render.filepath = str(path)
        bpy.context.view_layer.update()
        auxiliary_camera = camera_state(scene)
        render_start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        render_seconds = time.monotonic() - render_start
        if not path.is_file() or not path.stat().st_size:
            raise RuntimeError('Blender did not create the phone auxiliary capture')
    finally:
        for ob, hidden in excluded:
            ob.hide_render = hidden
        scene.camera = original['camera']
        scene.render.resolution_x = original['width']
        scene.render.resolution_y = original['height']
        scene.render.resolution_percentage = original['percentage']
        scene.use_nodes = original['use_nodes']
        scene.render.use_compositing = original['use_compositing']
        scene.render.filepath = original['filepath']
        scene.render.film_transparent = original['film_transparent']
        bpy.context.view_layer.update()
    image = bpy.data.images.load(str(path), check_existing=False)
    image.name = 'V01_OWN_BLENDER_PHONE_CAPTURE_F%06d' % frame
    image.pack()
    image['provenance'] = 'Own reconstructed scene rendered on GitHub; no reference pixels'
    image['source_plan_id'] = config['plan_id']
    image['source_commit'] = config['git_sha']
    image['source_frame_zero_based'] = frame
    image['source_png_sha256'] = sha(path)
    placeholder.user_remap(image)
    if image.users < 1:
        raise RuntimeError('Auxiliary image was not assigned to the phone material')
    if placeholder.users == 0:
        bpy.data.images.remove(placeholder)
    scene['auxiliary_image'] = image.name
    scene['auxiliary_png_sha256'] = image['source_png_sha256']
    scene['auxiliary_origin'] = 'OWN_GITHUB_BLENDER_RENDER'
    scene['auxiliary_source_frame_zero_based'] = frame
    record = {'file': str(path.relative_to(output)), 'sha256': image['source_png_sha256'],
              'bytes': path.stat().st_size, 'width': 360, 'height': 640,
              'samples': scene.cycles.samples, 'frame_zero_based': frame,
              'source_camera': auxiliary_camera, 'excluded_objects': [ob.name for ob, _ in excluded],
              'compositor_used': False, 'packed_image': image.name,
              'render_seconds': round(render_seconds, 3),
              'total_seconds': round(time.monotonic() - start, 3),
              'provenance': 'OWN_GITHUB_BLENDER_RENDER_NO_REFERENCE_PIXELS'}
    print('CAR_REFERENCE_AUXILIARY ' + json.dumps({'frame': frame, 'render_seconds': record['render_seconds'], 'file': record['file']}), flush=True)
    return record

def prepare_title(scene):
    """Keep title art outside scene DOF, AgX grading and black-dip exposure."""
    hidden = []
    for ob in scene.objects:
        if ob.type != 'CAMERA' and ob.name.startswith(('Title yellow', 'Reference title')):
            ob.hide_render = True
            hidden.append(ob.name)
    text = scene.get('title_text')
    if not isinstance(text, str) or not text.strip():
        scene['sharp_title_overlay_visible'] = False
        return {'visible': False, 'hidden_legacy_title_objects': hidden,
                'rendered_now': False, 'render_seconds_this_frame': 0}
    if shutil.which('ffmpeg') is None:
        raise RuntimeError('Sharp native title finishing requires FFmpeg on the GitHub runner')
    producer = importlib.import_module('car_references.video01.overlay')
    identity = producer.producer_identity()
    key = hashlib.sha256(json.dumps({'text': text, 'width': request['width'], 'height': request['height'],
                                    'producer': identity}, sort_keys=True).encode()).hexdigest()
    rendered_now = key not in title_cache
    if rendered_now:
        path = output / 'receipts' / 'overlays' / ('title_' + key[:20] + '.png')
        proof = producer.render_title_overlay(text, request['width'], request['height'], path,
                                              threads=request['threads'])
        title_cache[key] = {**proof, 'file': str(path.relative_to(output)),
                            'run_id': os.environ['GITHUB_RUN_ID'], 'run_attempt': os.environ['GITHUB_RUN_ATTEMPT']}
        print('CAR_REFERENCE_TITLE ' + json.dumps({'file': str(path.relative_to(output)),
              'render_seconds': proof['render_seconds'], 'sha256': proof['sha256']}), flush=True)
    proof = title_cache[key]
    if not (output / proof['file']).is_file() or sha(output / proof['file']) != proof['sha256']:
        raise RuntimeError('Cached native title image is missing or changed')
    scene['sharp_title_overlay_visible'] = True
    scene['sharp_title_overlay_producer'] = identity['module']
    scene['sharp_title_overlay_module_sha256'] = identity['module_sha256']
    scene['sharp_title_overlay_png_sha256'] = proof['sha256']
    scene['native_snapshot_finishing'] = 'Main beauty requires native title overlay producer and FFmpeg RGB composition after display transform'
    return {'visible': True, **proof, 'hidden_legacy_title_objects': hidden, 'rendered_now': rendered_now,
            'render_seconds_this_frame': proof['render_seconds'] if rendered_now else 0}

def composite_title(png, title):
    raw_hash = sha(png)
    if not title['visible']:
        return {**title, 'raw_beauty_sha256': raw_hash, 'final_png_sha256': raw_hash,
                'composite_seconds': 0, 'status': 'TITLE_ABSENT_BY_SCENE_DECLARATION'}
    start = time.monotonic()
    overlay_path = output / title['file']
    temporary = png.with_name(png.stem + '.title-composite.png')
    command = ['ffmpeg', '-v', 'error', '-y', '-i', str(png), '-i', str(overlay_path),
               '-filter_complex', '[0:v][1:v]overlay=0:0:format=rgb:alpha=straight[finished]',
               '-map', '[finished]', '-frames:v', '1', '-pix_fmt', 'rgb24', '-c:v', 'png',
               '-threads', '1', str(temporary)]
    completed = subprocess.run(command, capture_output=True, text=True)
    if completed.returncode or not temporary.is_file():
        raise RuntimeError('Native title RGB finishing failed: ' + completed.stderr[-3000:])
    os.replace(temporary, png)
    return {**title, 'raw_beauty_sha256': raw_hash, 'final_png_sha256': sha(png),
            'composite_seconds': round(time.monotonic()-start, 3),
            'status': 'OWN_NATIVE_TITLE_COMPOSITED_AFTER_DISPLAY_TRANSFORM_NOT_VISUAL_PASS'}

for frame in config['frames']:
    start = time.monotonic()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = module.build_scene(frame, request['width'], request['height'], request['samples'])
    if not isinstance(result, dict):
        raise TypeError('build_scene must return a dict with scene/shot metadata')
    scene = result.get('scene', bpy.context.scene)
    if scene != bpy.context.scene:
        raise RuntimeError('Builder scene must be the active scene')
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = request['samples']
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = request['threads']
    scene.render.resolution_x = request['width']
    scene.render.resolution_y = request['height']
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.use_file_extension = True
    bpy.context.view_layer.update()
    leaked = [ob.name for ob in scene.objects if 'art_actor_id' in ob or 'art_film_state' in ob]
    if leaked:
        raise RuntimeError('Old character objects leaked into environment: ' + repr(leaked))
    camera_state(scene)
    scene['car_reference_frame_zero_based'] = frame
    scene['car_reference_plan_id'] = config['plan_id']
    scene['car_reference_source_commit'] = config['git_sha']
    scene['car_reference_stage'] = request['stage']
    scene['quality_gate'] = 'ENVIRONMENT_RENDER_NOT_VISUAL_ACCEPTANCE'
    metadata = record_json({k: v for k, v in result.items() if k != 'scene'})
    title_record = prepare_title(scene)
    auxiliary_record = render_auxiliary(scene, frame)
    shot = re.sub(r'[^A-Za-z0-9_.-]', '_', str(result.get('shot_id', result.get('shot', 'snapshot'))))[:64]
    blend_record = None
    if request['save_blend'] and shot not in saved_keys:
        # The snapshot is the actual scene at this requested frame. It does
        # not certify full animation unless the builder itself has baked it.
        bpy.data.orphans_purge(do_recursive=True)
        bpy.ops.file.pack_all()
        packed_before = check_resources()
        before = state_signature(scene)
        target = output / 'scenes' / ('VIDEO_01_ENV_' + shot + '_F%06d.blend' % frame)
        bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, relative_remap=False)
        blend_sha = sha(target)
        bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False, use_scripts=False)
        scene = bpy.context.scene
        packed_after = check_resources()
        after = state_signature(scene)
        if before != after:
            raise RuntimeError('Scene transforms/camera/profile changed after save/reopen')
        blend_record = {'file': target.name, 'sha256': blend_sha, 'bytes': target.stat().st_size,
                        'state_sha256': before, 'resources_before_save': packed_before,
                        'resources_after_reopen': packed_after,
                        'status': 'PACKED_REOPENED_FRAME_SCENE_NOT_FULL_ANIMATION_PROOF',
                        'finishing': 'Native title overlay and FFmpeg RGB composition required' if title_record['visible'] else 'No title overlay declared'}
        saved_keys.add(shot)
    png = output / 'frames' / ('frame_%06d.png' % frame)
    scene.render.filepath = str(png)
    render_start = time.monotonic()
    bpy.ops.render.render(write_still=True)
    beauty_render_seconds = time.monotonic()-render_start
    if not png.is_file() or not png.stat().st_size:
        raise RuntimeError('Blender did not write the requested PNG')
    title_record = composite_title(png, title_record)
    record = {'frame_zero_based': frame, 'blender_frame': scene.frame_current, 'file': png.name,
              'sha256': sha(png), 'bytes': png.stat().st_size, 'shot': shot,
              'render_seconds': round(beauty_render_seconds, 3),
              'total_seconds': round(time.monotonic()-start, 3),
              'camera': camera_state(scene), 'objects': len(scene.objects),
              'fps': scene.render.fps / scene.render.fps_base,
              'width': scene.render.resolution_x, 'height': scene.render.resolution_y,
              'samples': scene.cycles.samples, 'engine': scene.render.engine, 'device': scene.cycles.device,
              'builder_metadata': metadata, 'scene_snapshot': blend_record,
              'auxiliary': auxiliary_record,
              'auxiliary_render_seconds': auxiliary_record['render_seconds'] if auxiliary_record else 0,
              'title_overlay': title_record,
              'title_overlay_render_seconds': title_record['render_seconds_this_frame'],
              'title_composite_seconds': title_record['composite_seconds'],
              'status': 'RENDERED_NOT_VISUALLY_REVIEWED'}
    records.append(record)
    records_path.write_text(json.dumps(records, indent=2, allow_nan=False) + '\n')
    print('CAR_REFERENCE_FRAME ' + json.dumps({'frame': frame, 'file': png.name, 'render_seconds': record['render_seconds']}), flush=True)
print('CAR_REFERENCE_CHUNK_COMPLETE ' + json.dumps({'frames': len(records), 'snapshots': len(saved_keys)}), flush=True)
'''


def verify_plan(plan: dict) -> None:
    payload = dict(plan)
    expected = payload.pop("plan_id")
    actual = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if actual != expected:
        raise ValueError("Plan content does not match its immutable identity")
    git_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if git_sha != plan["git_sha"] or git_sha != os.environ.get("GITHUB_SHA"):
        raise ValueError("Render checkout differs from the planned source commit")
    for relative, expected in plan["source_hashes"].items():
        path = (ROOT / relative).resolve()
        if not path.is_relative_to(ROOT) or digest(path) != expected:
            raise ValueError(f"Source changed after planning: {relative}")


def main() -> None:
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise SystemExit("Blender rendering is restricted to GitHub Actions; local syntax checks are permitted.")
    parser = argparse.ArgumentParser()
    parser.add_argument("--job", required=True)
    parser.add_argument("--plan", type=Path, default=ROOT / "car_render_plan.json")
    parser.add_argument("--output", type=Path, default=ROOT / "car_output")
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text())
    job = next((value for value in plan["jobs"] if value["id"] == args.job), None)
    if job is None:
        raise SystemExit("Unknown job ID")
    request = plan["request"]
    output = args.output.resolve()
    for part in ("frames", "scenes", "receipts"):
        (output / part).mkdir(parents=True, exist_ok=True)
    receipt_path = output / "receipts" / "job_receipt.json"
    receipt = {"schema": 1, "id": args.job, "request_id": request["request_id"], "stage": request["stage"],
               "plan_id": plan["plan_id"], "git_sha": plan["git_sha"], "run_id": os.environ.get("GITHUB_RUN_ID"),
               "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"), "expected_frames": job["frames"],
               "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "status": "RUNNING",
               "frames": [], "scene_files": [], "missing_frames": job["frames"],
               "visual_status": "NOT_REVIEWED", "motion_status": "NOT_REVIEWED", "final_status": "NOT_PASS"}
    started = time.monotonic()
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
    log_path = output / "receipts" / "blender_tail.log"
    try:
        verify_plan(plan)
        manifest_path = ROOT / request["asset_manifest"]
        shutil.copy2(manifest_path, output / "receipts" / "asset_manifest.json")
        if request["save_blend"]:
            credits = output / "scenes" / "ASSET_CREDITS"
            credits.mkdir(parents=True, exist_ok=True)
            shutil.copy2(manifest_path, credits / "asset_manifest.json")
            attribution_lines = []
            for asset in json.loads(manifest_path.read_text())["assets"]:
                attribution_lines.append("Asset: " + asset["id"])
                for key in ("name", "author", "license", "source_page", "attribution"):
                    if asset.get(key):
                        attribution_lines.append(key + ": " + str(asset[key]))
                attribution_lines.append("")
                for key in ("license_file", "attribution_file"):
                    if not asset.get(key):
                        continue
                    source = (ROOT / asset[key]).resolve()
                    if not source.is_relative_to(ROOT) or not source.is_file():
                        raise ValueError(f"Declared asset credit file is unavailable: {asset[key]}")
                    destination = credits / asset["id"] / source.name
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, destination)
            (credits / "ATTRIBUTIONS.txt").write_text("\n".join(attribution_lines) + "\n")
            title_license = ROOT / "shared/fonts/LuckiestGuy-LICENSE.txt"
            if title_license.is_file():
                shutil.copy2(title_license, credits / title_license.name)
        config = {"root": str(ROOT), "output": str(output), "builder_module": plan["builder_module"],
                  "request": request, "frames": job["frames"], "plan_id": plan["plan_id"], "git_sha": plan["git_sha"]}
        config_path = output / "receipts" / "driver_config.json"
        config_path.write_text(json.dumps(config, indent=2) + "\n")
        driver_path = output / "receipts" / "blender_driver.py"
        driver_path.write_text(DRIVER)
        command = ["blender", "--background", "--disable-autoexec", "--threads", str(request["threads"]),
                   "--python-exit-code", "1", "--python", str(driver_path), "--", str(config_path)]
        receipt["command"] = command
        with log_path.open("w") as log:
            process = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                       text=True, bufsize=1)
            for line in process.stdout:
                log.write(line)
                if line.startswith(("CAR_REFERENCE_", "Error:", "Traceback", "RuntimeError", "Blender ")):
                    print(line.rstrip(), flush=True)
            receipt["blender_exit_code"] = process.wait()
        if receipt["blender_exit_code"]:
            raise RuntimeError(f"Blender exited {receipt['blender_exit_code']}; inspect retained log tail")
    except Exception as error:
        receipt["error"] = repr(error)
    finally:
        frame_records_path = output / "receipts" / "frame_records.json"
        frame_records = {}
        if frame_records_path.is_file():
            try:
                frame_records = {value["frame_zero_based"]: value for value in json.loads(frame_records_path.read_text())}
            except (ValueError, KeyError) as error:
                receipt["frame_receipt_error"] = repr(error)
        for frame in job["frames"]:
            path = output / "frames" / f"frame_{frame:06d}.png"
            if not path.is_file():
                continue
            try:
                info = png_info(path)
                if (info["width"], info["height"]) != (request["width"], request["height"]):
                    raise ValueError("PNG dimensions differ from requested quality")
                record = frame_records.get(frame)
                if record is None or info["sha256"] != record["sha256"]:
                    raise ValueError("PNG lacks its matching Blender frame receipt")
                receipt["frames"].append({"frame_zero_based": frame, "file": path.name, **info,
                                          "render_seconds": record["render_seconds"], "samples": record["samples"],
                                          "fps": record["fps"], "shot": record["shot"],
                                          "auxiliary_render_seconds": record.get("auxiliary_render_seconds", 0),
                                          "title_overlay_render_seconds": record.get("title_overlay_render_seconds", 0),
                                          "title_composite_seconds": record.get("title_composite_seconds", 0),
                                          "raw_beauty_sha256": record.get("title_overlay", {}).get("raw_beauty_sha256")})
                title = record.get("title_overlay")
                if title and title.get("visible"):
                    title_path = (output / title["file"]).resolve()
                    if not title_path.is_relative_to(output):
                        raise ValueError("Title overlay path leaves this job")
                    title_info = png_info(title_path)
                    if (title_info["width"], title_info["height"], title_info["channels"]) != (request["width"], request["height"], 4):
                        raise ValueError("Title overlay is not a matching transparent RGBA image")
                    if title_info["sha256"] != title["sha256"] or title["final_png_sha256"] != info["sha256"]:
                        raise ValueError("Native title overlay or composited frame identity changed")
                    existing = {value["file"] for value in receipt.get("title_overlay_files", [])}
                    if title["file"] not in existing:
                        receipt.setdefault("title_overlay_files", []).append({"file": title["file"], **title_info,
                            "module_sha256": title["module_sha256"], "font_sha256": title["font_sha256"],
                            "render_seconds": title["render_seconds"], "provenance": title["provenance"]})
                auxiliary = record.get("auxiliary")
                if auxiliary:
                    auxiliary_path = (output / auxiliary["file"]).resolve()
                    if not auxiliary_path.is_relative_to(output):
                        raise ValueError("Auxiliary receipt path leaves this job")
                    auxiliary_info = png_info(auxiliary_path)
                    if (auxiliary_info["width"], auxiliary_info["height"]) != (360, 640):
                        raise ValueError("Auxiliary dimensions differ from phone capture contract")
                    if auxiliary_info["sha256"] != auxiliary["sha256"]:
                        raise ValueError("Auxiliary image changed after packing")
                    receipt.setdefault("auxiliary_files", []).append({"frame_zero_based": frame,
                        "file": auxiliary["file"], **auxiliary_info, "render_seconds": auxiliary["render_seconds"]})
            except Exception as error:
                receipt.setdefault("invalid_frames", []).append({"frame_zero_based": frame, "error": repr(error)})
        for path in sorted((output / "scenes").glob("*.blend")):
            receipt["scene_files"].append({"file": path.name, "bytes": path.stat().st_size, "sha256": digest(path)})
        receipt["missing_frames"] = sorted(set(job["frames"]) - {f["frame_zero_based"] for f in receipt["frames"]})
        scene_proofs = [value["scene_snapshot"] for value in frame_records.values() if value.get("scene_snapshot")]
        saved_by_name = {value["file"]: value for value in receipt["scene_files"]}
        valid_scenes = bool(scene_proofs) and all(
            proof["file"] in saved_by_name and proof["sha256"] == saved_by_name[proof["file"]]["sha256"]
            for proof in scene_proofs
        )
        if request["save_blend"] and not valid_scenes:
            receipt["scene_error"] = "Requested packed/reopened scene proof is missing or has changed"
        passed = not any(key in receipt for key in ("error", "frame_receipt_error", "invalid_frames", "scene_error"))
        passed = passed and receipt.get("blender_exit_code") == 0 and not receipt["missing_frames"]
        receipt["status"] = "TECHNICAL_PASS_VISUAL_AND_MOTION_NOT_REVIEWED" if passed else "FAILED_PARTIAL_OUTPUT_PRESERVED"
        usage = resource.getrusage(resource.RUSAGE_CHILDREN)
        receipt.update(ended_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                       wall_seconds=round(time.monotonic() - started, 3),
                       child_cpu_user_seconds=usage.ru_utime, child_cpu_system_seconds=usage.ru_stime,
                       peak_child_rss_kib=usage.ru_maxrss)
        if log_path.is_file():
            lines = log_path.read_text(errors="replace").splitlines()
            if len(lines) > 400:
                log_path.write_text("[Only the final 400 lines retained; frame metrics are in JSON.]\n" + "\n".join(lines[-400:]) + "\n")
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({"id": args.job, "status": receipt["status"], "valid_frames": len(receipt["frames"]),
                      "missing_frames": receipt["missing_frames"], "wall_seconds": receipt["wall_seconds"]}))
    raise SystemExit(0 if receipt["status"].startswith("TECHNICAL_PASS") else 1)


if __name__ == "__main__":
    main()
