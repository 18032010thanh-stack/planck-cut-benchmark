#!/usr/bin/env python3
"""Run an immutable CPU Blender chunk on GitHub; retain partial valid evidence."""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import resource
import shutil
import signal
import struct
import subprocess
import sys
import threading
import time
import zlib

ROOT = Path(__file__).resolve().parents[2]


def job_render_deadline(job: dict, request: dict, now: float | None = None) -> dict:
    """Reserve output recovery time before the hosted job's hard deadline."""
    now = time.time() if now is None else now
    raw = os.environ.get("CAR_JOB_STARTED_EPOCH")
    start = float(raw) if raw is not None else now - 300
    if not math.isfinite(start) or start > now + 5 or start < now - 21600:
        raise ValueError("Invalid render-job deadline clock")
    timeout = int(job.get("timeout_minutes", request["render_timeout_minutes"]))
    if not 10 <= timeout <= 350:
        raise ValueError("Invalid render-job timeout")
    deadline = start + timeout * 60 - 300
    if deadline <= now:
        raise RuntimeError("Render budget exhausted during setup; preserve time for receipts/uploads")
    return {"job_started_epoch": start, "timeout_minutes": timeout,
            "upload_reserve_seconds": 300, "render_deadline_epoch": deadline,
            "clock_source": "FIRST_WORKFLOW_STEP" if raw is not None else "CONSERVATIVE_STEP_FALLBACK"}


def run_with_deadline(command: list[str], log_path: Path, deadline_epoch: float) -> int:
    """Bound a hung render as well as orderly between-frame stopping.

    A process group includes Blender's auxiliary FFmpeg processes. The normal
    finally verifier still checks saved PNGs/records after a timeout; this
    function never turns partial output into a successful receipt.
    """
    remaining = deadline_epoch - time.time()
    if remaining <= 0:
        raise TimeoutError("No remaining render budget")
    timed_out = threading.Event()
    completed = threading.Event()
    timers = []
    with log_path.open("w") as log:
        process = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, bufsize=1,
                                   start_new_session=True)

        def kill_group(sig):
            # The leader can exit while a child still holds stdout or renders.
            # Its session/PGID remains valid until every descendant has gone.
            try:
                os.killpg(process.pid, sig)
            except ProcessLookupError:
                pass

        def terminate():
            if completed.is_set():
                return
            timed_out.set()
            kill_group(signal.SIGTERM)
            force = threading.Timer(10, kill_group, args=(signal.SIGKILL,))
            force.daemon = True
            timers.append(force)
            force.start()

        watchdog = threading.Timer(remaining, terminate)
        watchdog.daemon = True
        timers.append(watchdog)
        watchdog.start()
        try:
            for line in process.stdout:
                log.write(line)
                if line.startswith(("CAR_REFERENCE_", "Error:", "Traceback", "RuntimeError", "Blender ")):
                    print(line.rstrip(), flush=True)
            code = process.wait()
        finally:
            completed.set()
            for timer in timers:
                timer.cancel()
            kill_group(signal.SIGKILL)
            if process.poll() is None:
                process.wait()
    if timed_out.is_set():
        raise TimeoutError("Blender stopped before hard job timeout; partial evidence retained")
    return code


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


def exr_info(path: Path, *, expected_channels=("R", "G", "B")) -> dict:
    """Validate an explicitly declared RGB or RGBA float ZIP file and bounds.

    Blender separately decodes all auxiliary pixels before packing them.
    This dependency-free check binds that proof to the retained EXR bytes.
    """
    if tuple(expected_channels) not in (("R", "G", "B"), ("R", "G", "B", "A")):
        raise ValueError('Only explicit native RGB phone or RGBA FX channels are allowed')
    data = path.read_bytes()
    if len(data) < 9 or data[:4] != b"\x76\x2f\x31\x01":
        raise ValueError("Invalid OpenEXR magic")
    version = struct.unpack_from("<I", data, 4)[0]
    if version & 255 != 2 or version & ~0x4ff:
        raise ValueError("Expected single-part, non-deep, scanline OpenEXR")
    position = 8

    def cstring(blob: bytes, start: int) -> tuple[str, int]:
        end = blob.find(b"\0", start, start + 256)
        if end < 0:
            raise ValueError("Unterminated OpenEXR header string")
        return blob[start:end].decode("ascii"), end + 1

    attributes = {}
    while position < len(data):
        name, position = cstring(data, position)
        if not name:
            break
        kind, position = cstring(data, position)
        if name in attributes or position + 4 > len(data):
            raise ValueError("Invalid or duplicate OpenEXR header attribute")
        length = struct.unpack_from("<i", data, position)[0]
        position += 4
        if length < 0 or position + length > len(data):
            raise ValueError("Truncated OpenEXR header payload")
        attributes[name] = (kind, data[position:position + length])
        position += length
    else:
        raise ValueError("OpenEXR header did not terminate")
    if attributes.get("dataWindow", (None,))[0] != "box2i":
        raise ValueError("OpenEXR data window is missing")
    bounds = struct.unpack("<4i", attributes["dataWindow"][1])
    width, height = bounds[2] - bounds[0] + 1, bounds[3] - bounds[1] + 1
    if width <= 0 or height <= 0 or bounds[:2] != (0, 0):
        raise ValueError("OpenEXR dimensions/origin are invalid")
    if attributes.get("displayWindow") != attributes["dataWindow"]:
        raise ValueError("OpenEXR display/data windows differ")
    if attributes.get("channels", (None,))[0] != "chlist":
        raise ValueError("OpenEXR channel list is missing")
    channel_data, offset, channels = attributes["channels"][1], 0, {}
    while offset < len(channel_data):
        name, offset = cstring(channel_data, offset)
        if not name:
            break
        if offset + 16 > len(channel_data) or name in channels:
            raise ValueError("Invalid OpenEXR channel record")
        pixel_type, linear, x_sampling, y_sampling = struct.unpack_from("<iB3xii", channel_data, offset)
        offset += 16
        if pixel_type != 2 or (x_sampling, y_sampling) != (1, 1):
            raise ValueError("Native capture requires full-resolution 32-bit FLOAT channels")
        channels[name] = {"pixel_type": "FLOAT32", "p_linear": linear}
    if offset != len(channel_data) or set(channels) != set(expected_channels):
        raise ValueError("Native capture channels differ from the explicit source-pass contract")
    if attributes.get("compression") != ("compression", b"\x03"):
        raise ValueError("Phone capture must use lossless ZIP compression")
    blocks = (height + 15) // 16
    table_end = position + blocks * 8
    if table_end > len(data):
        raise ValueError("OpenEXR line offset table is truncated")
    ends, occupied = [], []
    for block in range(blocks):
        start = struct.unpack_from("<Q", data, position + block * 8)[0]
        if start < table_end or start + 8 > len(data):
            raise ValueError("OpenEXR scanline block offset is outside the file")
        y, length = struct.unpack_from("<ii", data, start)
        end = start + 8 + length
        if y != bounds[1] + block * 16 or length <= 0 or end > len(data):
            raise ValueError("OpenEXR scanline block is incomplete or inconsistent")
        occupied.append((start, end)); ends.append(end)
    occupied.sort()
    if any(left[1] > right[0] for left, right in zip(occupied, occupied[1:])) or max(ends) != len(data):
        raise ValueError("OpenEXR chunks overlap or file has unexpected trailing data")
    chromaticities = attributes.get("chromaticities")
    primaries = list(struct.unpack("<8f", chromaticities[1])) if chromaticities else None
    return {"width": width, "height": height, "channels": channels, "data_window": list(bounds),
            "compression": "ZIP", "scanline_blocks": blocks, "chromaticities": primaries,
            "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


DRIVER = r'''"""Generated immutable per-job Blender driver; execution restricted to GitHub."""
import hashlib, importlib, json, math, os, re, shutil, subprocess, sys, time
from array import array
from pathlib import Path
import bpy

if os.environ.get('GITHUB_ACTIONS') != 'true':
    raise RuntimeError('Blender rendering is restricted to GitHub Actions')
config_path = Path(sys.argv[sys.argv.index('--') + 1])
config = json.loads(config_path.read_text())
root = Path(config['root'])
sys.path.insert(0, str(root))
module = importlib.import_module(config['builder_module'])
money_occlusion = importlib.import_module('car_references.infra.money_occlusion')
generated_image_resources = importlib.import_module('car_references.infra.generated_image_resources')
currency_fx = importlib.import_module('car_references.video01.currency_optical_layer')
currency_verification = importlib.import_module('car_references.infra.currency_optical_verification')
currency_white = importlib.import_module('car_references.infra.currency_display_wipe')
request = config['request']
output = Path(config['output'])
os.environ['CAR_NATIVE_SCENE_DIR'] = str((output / 'scenes').resolve())
records_path = output / 'receipts' / 'frame_records.json'
records = []
saved_keys = set()
title_cache = {}
caption_cache = {}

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
            'shift_x': round(camera.data.shift_x, 7), 'shift_y': round(camera.data.shift_y, 7),
            'ortho_scale': round(camera.data.ortho_scale, 7),
            'clip_start': round(camera.data.clip_start, 7), 'clip_end': round(camera.data.clip_end, 7)}

def state_signature(scene, capture=None):
    bpy.context.view_layer.update()
    objects = []
    for ob in sorted(scene.objects, key=lambda x: x.name):
        # S08 now uses native subframe shutter samples. Its saved scene must
        # preserve the curves as well as the central-frame transforms.
        animation = []
        action = ob.animation_data.action if ob.animation_data else None
        if action:
            for curve in sorted(action.fcurves, key=lambda item: (item.data_path, item.array_index)):
                animation.append({'path': curve.data_path, 'index': curve.array_index,
                                  'keys': [[round(float(point.co.x), 7), round(float(point.co.y), 7),
                                            point.interpolation] for point in curve.keyframe_points]})
        objects.append({'name': ob.name, 'type': ob.type,
                        'matrix_world': [round(float(v), 6) for row in ob.matrix_world for v in row],
                        'hide_render': bool(ob.hide_render),
                        'pass_index': int(ob.pass_index),
                        'data': ob.data.name if ob.data is not None else None,
                        'vertices': len(ob.data.vertices) if ob.type == 'MESH' else None,
                        'polygons': len(ob.data.polygons) if ob.type == 'MESH' else None,
                        'splines': len(ob.data.splines) if ob.type == 'CURVE' else None,
                        'materials': [slot.material.name if slot.material else None for slot in ob.material_slots],
                        'animation': animation})
    state = {'frame': scene.frame_current, 'range': [scene.frame_start, scene.frame_end],
             'camera': camera_state(scene), 'objects': objects,
             'resolution': [scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage],
             'fps': [scene.render.fps, scene.render.fps_base], 'engine': scene.render.engine,
             'samples': scene.cycles.samples, 'world': scene.world.name if scene.world else None,
             'motion_blur': {'enabled': scene.render.use_motion_blur,
                             'shutter_frames': scene.render.motion_blur_shutter,
                             'position': scene.render.motion_blur_position},
             'object_index_layers': {layer.name: layer.use_pass_object_index for layer in scene.view_layers},
             'title_mask_producer': scene.get('native_title_occlusion_producer'),
             'currency_layer': scene.get(currency_fx.DECLARATION),
             'currency_capture': scene.get(currency_fx.CAPTURE_PROPERTY),
             'currency_composite': scene.get(currency_fx.COMPOSITE_PROPERTY),
             'currency_display_white_declaration': scene.get(currency_white.DECLARATION),
             'currency_display_white_branch': scene.get(currency_white.NATIVE_PROPERTY)}
    if capture is not None:
        # Failure forensics only. The signed state and strict comparison below
        # stay unchanged; retain raw transform inputs to identify the cause of
        # a real reopen mismatch instead of guessing from two opaque hashes.
        capture['state'] = state
        capture['raw_transforms'] = {
            ob.name: {
                'matrix_world': [float(v) for row in ob.matrix_world for v in row],
                'matrix_basis': [float(v) for row in ob.matrix_basis for v in row],
                'matrix_parent_inverse': [float(v) for row in ob.matrix_parent_inverse for v in row],
                'parent': ob.parent.name if ob.parent else None,
                'rotation_mode': ob.rotation_mode,
                'location': [float(v) for v in ob.location],
                'rotation_euler': [float(v) for v in ob.rotation_euler],
                'rotation_quaternion': [float(v) for v in ob.rotation_quaternion],
                'scale': [float(v) for v in ob.scale],
            } for ob in sorted(scene.objects, key=lambda x: x.name)
        }
    return hashlib.sha256(json.dumps(state, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()

def state_field_differences(before, after, path='$'):
    if type(before) is not type(after):
        return [{'path': path, 'before': before, 'after': after}]
    if isinstance(before, dict):
        rows = []
        for key in sorted(set(before) | set(after)):
            if key not in before or key not in after:
                rows.append({'path': path + '.' + key, 'before': before.get(key), 'after': after.get(key)})
            else:
                rows.extend(state_field_differences(before[key], after[key], path + '.' + key))
        return rows
    if isinstance(before, list):
        if len(before) != len(after):
            return [{'path': path, 'before': before, 'after': after}]
        rows = []
        for index, (left, right) in enumerate(zip(before, after)):
            rows.extend(state_field_differences(left, right, path + '[' + str(index) + ']'))
        return rows
    return [] if before == after else [{'path': path, 'before': before, 'after': after}]

def check_resources(expected_native_images=()):
    if list(bpy.data.libraries):
        raise RuntimeError('Packed scene still has externally linked libraries')
    external = []
    images = 0
    linear_phone_images = []
    packed_volumes = []
    for image in bpy.data.images:
        if image.source in ('FILE', 'TILED', 'SEQUENCE', 'MOVIE') and image.filepath:
            if image.packed_file or len(image.packed_files):
                images += 1
            else:
                external.append(('image', image.name, image.filepath))
        if image.get('color_pipeline') == 'SCENE_LINEAR_EXR_TO_EMISSION_ONE_MAIN_VIEW_TRANSFORM':
            if not image.is_float or image.colorspace_settings.name != 'Linear Rec.709' or not image.packed_file:
                raise RuntimeError('Packed phone image lost its scene-linear float interpretation')
            packed_hash = hashlib.sha256(image.packed_file.data).hexdigest()
            if packed_hash != image.get('source_exr_sha256'):
                raise RuntimeError('Packed/reopened phone EXR bytes differ from their source identity')
            linear_phone_images.append({'image': image.name, 'colorspace': image.colorspace_settings.name,
                                        'packed_exr_sha256': packed_hash, 'is_float': True})
    for volume in bpy.data.volumes:
        if not volume.filepath:
            continue
        if not volume.packed_file:
            external.append(('volume', volume.name, volume.filepath))
            continue
        volume_hash = hashlib.sha256(bytes(volume.packed_file.data)).hexdigest()
        expected_hash = volume.get('source_vdb_sha256')
        if expected_hash and volume_hash != expected_hash:
            raise RuntimeError('Packed/reopened volume bytes differ from source VDB: ' + volume.name)
        sidecar = None
        if expected_hash:
            relative = volume.get('artifact_relative_vdb_path')
            if not isinstance(relative, str):
                raise RuntimeError('Authored VDB has no declared artifact-relative sidecar')
            relative_path = Path(relative)
            if (relative_path.is_absolute() or len(relative_path.parts) != 2 or
                    relative_path.parts[0] != 'volumes' or relative_path.suffix != '.vdb' or
                    '..' in relative_path.parts):
                raise RuntimeError('VDB sidecar must be one canonical volumes/name.vdb path')
            if volume.filepath.startswith('//'):
                if not bpy.data.filepath:
                    raise RuntimeError('Relative VDB cannot be resolved before the scene is saved')
                scene_directory = Path(bpy.data.filepath).resolve().parent
                actual_path = Path(bpy.path.abspath(volume.filepath)).resolve()
            else:
                scene_directory = Path(os.environ['CAR_NATIVE_SCENE_DIR']).resolve()
                actual_path = Path(volume.filepath).resolve()
            expected_path = (scene_directory / relative_path).resolve()
            if actual_path != expected_path or expected_path.parent != (scene_directory / 'volumes').resolve():
                raise RuntimeError('VDB filepath escapes its packaged scene resource directory')
            if not actual_path.is_file() or sha(actual_path) != expected_hash:
                raise RuntimeError('Packaged VDB sidecar is absent or has the wrong bytes')
            sidecar = {'file': relative_path.as_posix(), 'sha256': expected_hash,
                       'bytes': actual_path.stat().st_size,
                       'relative_in_saved_scene': volume.filepath.startswith('//')}
        if not volume.grids.is_loaded and not volume.grids.load():
            raise RuntimeError('Packed/reopened volume grid load failed: ' + volume.name)
        if volume.grids.error_message:
            raise RuntimeError('Packed/reopened volume grid error: ' + volume.grids.error_message)
        grid_names = sorted(grid.name for grid in volume.grids)
        if expected_hash and grid_names != ['density']:
            raise RuntimeError('Authored tire-wake VDB lost its exact density grid: ' + volume.name)
        packed_volumes.append({'volume': volume.name, 'packed_vdb_sha256': volume_hash,
                               'source_vdb_sha256': expected_hash, 'grids': grid_names,
                               'grids_loaded': bool(volume.grids.is_loaded),
                               'bundled_sidecar': sidecar,
                               'grid_read_source': 'HASH_VERIFIED_SCENE_SIDECAR' if sidecar else 'PACKED_OR_NATIVE'})
    for font in bpy.data.fonts:
        if font.filepath and font.filepath != '<builtin>' and not font.packed_file:
            external.append(('font', font.name, font.filepath))
    if external:
        raise RuntimeError('Unpacked external scene resources: ' + repr(external))
    if bpy.data.sounds:
        raise RuntimeError('Environment snapshot unexpectedly contains audio')
    return {'packed_images': images, 'unpacked_external_resources': [], 'linked_libraries': 0,
            'scene_linear_phone_images': linear_phone_images, 'packed_volumes': packed_volumes,
            'generated_images': generated_image_resources.inspect_generated_image_resources(expected_native_images)}

def render_auxiliary(scene, frame, component_shot=None):
    """Capture scene-linear phone pixels; apply the view transform only in beauty."""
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
    scoped_actor_exclusions = [ob for ob in scene.objects
                               if bool(ob.get('actor_content_included'))
                               and bool(ob.get('exclude_from_phone_capture'))]
    scoped_actor_names = {ob.name for ob in scoped_actor_exclusions}
    excluded = [(ob, bool(ob.hide_render)) for ob in scene.objects
                if ob.name.startswith(tuple(prefixes)) or ob.name in scoped_actor_names]
    original = {'camera': scene.camera, 'width': scene.render.resolution_x,
                'height': scene.render.resolution_y, 'percentage': scene.render.resolution_percentage,
                'use_nodes': scene.use_nodes, 'use_compositing': scene.render.use_compositing,
                'filepath': scene.render.filepath, 'film_transparent': scene.render.film_transparent,
                'file_format': scene.render.image_settings.file_format,
                'color_mode': scene.render.image_settings.color_mode,
                'color_depth': scene.render.image_settings.color_depth,
                'exr_codec': scene.render.image_settings.exr_codec,
                'color_management': scene.render.image_settings.color_management,
                'linear_colorspace': scene.render.image_settings.linear_colorspace_settings.name}
    suffix = '_' + component_shot if component_shot else ''
    path = output / 'receipts' / 'auxiliary' / ('phone_capture_%06d%s_linear.exr' % (frame, suffix))
    preview_path = path.with_name('phone_capture_%06d%s.png' % (frame, suffix))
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
        scene.render.image_settings.file_format = 'OPEN_EXR'
        scene.render.image_settings.color_mode = 'RGB'
        scene.render.image_settings.color_depth = '32'
        scene.render.image_settings.exr_codec = 'ZIP'
        scene.render.image_settings.color_management = 'OVERRIDE'
        scene.render.image_settings.linear_colorspace_settings.name = 'Linear Rec.709'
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
        scene.render.image_settings.file_format = original['file_format']
        scene.render.image_settings.color_mode = original['color_mode']
        scene.render.image_settings.color_depth = original['color_depth']
        scene.render.image_settings.exr_codec = original['exr_codec']
        scene.render.image_settings.color_management = original['color_management']
        if original['linear_colorspace']:
            scene.render.image_settings.linear_colorspace_settings.name = original['linear_colorspace']
        bpy.context.view_layer.update()
    if any(bool(ob.hide_render) != hidden for ob, hidden in excluded):
        raise RuntimeError('Auxiliary capture failed to restore object render visibility')
    image = bpy.data.images.load(str(path), check_existing=False)
    image.name = 'V01_OWN_BLENDER_PHONE_LINEAR_F%06d' % frame
    image.colorspace_settings.name = 'Linear Rec.709'
    if not image.is_float or list(image.size) != [360, 640]:
        raise RuntimeError('Phone capture is not a decoded 360x640 scene-linear float image')
    values = array('f', [0.0]) * len(image.pixels)
    image.pixels.foreach_get(values)
    if len(values) != 360*640*4 or any(not math.isfinite(value) for value in values):
        raise RuntimeError('Phone EXR did not decode to finite full-resolution pixels')
    decoded_range = [min(values), max(values)]
    # Save a display preview from the same decoded EXR. This is image I/O,
    # not another scene render, and this PNG never becomes a texture input.
    image.save_render(filepath=str(preview_path), scene=scene)
    if not preview_path.is_file() or not preview_path.stat().st_size:
        raise RuntimeError('The scene-linear phone capture preview was not saved')
    image.pack()
    source_hash = sha(path)
    if not image.packed_file or hashlib.sha256(image.packed_file.data).hexdigest() != source_hash:
        raise RuntimeError('Packed phone image bytes differ from the scene-linear EXR')
    image['provenance'] = 'Own reconstructed scene rendered on GitHub; no reference pixels'
    image['color_pipeline'] = 'SCENE_LINEAR_EXR_TO_EMISSION_ONE_MAIN_VIEW_TRANSFORM'
    image['source_plan_id'] = config['plan_id']
    image['source_commit'] = config['git_sha']
    image['source_frame_zero_based'] = frame
    image['source_exr_sha256'] = source_hash
    placeholder.user_remap(image)
    if image.users < 1:
        raise RuntimeError('Auxiliary image was not assigned to the phone material')
    if placeholder.users == 0:
        bpy.data.images.remove(placeholder)
    scene['auxiliary_image'] = image.name
    scene['auxiliary_exr_sha256'] = source_hash
    scene['auxiliary_preview_png_sha256'] = sha(preview_path)
    scene['auxiliary_color_pipeline'] = image['color_pipeline']
    scene['auxiliary_origin'] = 'OWN_GITHUB_BLENDER_RENDER'
    scene['auxiliary_source_frame_zero_based'] = frame
    record = {'file': str(path.relative_to(output)), 'sha256': source_hash,
              'bytes': path.stat().st_size, 'width': 360, 'height': 640,
              'format': 'OPEN_EXR', 'channel_type': 'FLOAT32', 'compression': 'ZIP',
              'colorspace': image.colorspace_settings.name, 'packed_file_sha256': source_hash,
              'color_pipeline': image['color_pipeline'], 'blender_decoded_channels': 4,
              'decoded_finite_pixels': 360*640, 'decoded_value_range': decoded_range,
              'preview': {'file': str(preview_path.relative_to(output)), 'sha256': sha(preview_path),
                          'bytes': preview_path.stat().st_size, 'width': 360, 'height': 640,
                          'view_transform': scene.view_settings.view_transform,
                          'look': scene.view_settings.look, 'exposure': scene.view_settings.exposure,
                          'gamma': scene.view_settings.gamma, 'source_exr_sha256': source_hash,
                          'texture_input': False, 'additional_scene_renders': 0},
              'samples': scene.cycles.samples, 'frame_zero_based': frame,
              'component_shot': component_shot,
              'source_plan_id': config['plan_id'], 'source_commit': config['git_sha'],
              'run_id': os.environ['GITHUB_RUN_ID'], 'run_attempt': os.environ['GITHUB_RUN_ATTEMPT'],
              'source_camera': auxiliary_camera, 'excluded_objects': [ob.name for ob, _ in excluded],
              'scoped_actor_exclusions': [ob.name for ob in scoped_actor_exclusions],
              'object_render_visibility_restored': True,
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

def prepare_title_occlusion(scene, frame, shot, title_visible):
    """Add only a mask output branch to this beauty render, never a new scene."""
    keys = ('title_occlusion_pass_index', 'title_occluder_objects')
    if not any(key in scene for key in keys):
        return None
    if not all(key in scene for key in keys):
        raise RuntimeError('Incomplete native title-occlusion declaration')
    index = scene['title_occlusion_pass_index']
    names = json.loads(scene['title_occluder_objects'])
    if index != 1901 or not isinstance(names, list) or not names or len(set(names)) != len(names):
        raise RuntimeError('Title-occlusion declaration requires unique object names and pass index 1901')
    objects = []
    for name in names:
        ob = scene.objects.get(name)
        if ob is None or ob.type != 'MESH' or ob.pass_index != index or ob.hide_render:
            raise RuntimeError('Declared native title occluder is missing, hidden, or incorrectly indexed: ' + str(name))
        objects.append(ob)
    foreign = [ob.name for ob in scene.objects if ob.pass_index == index and ob.name not in names]
    if foreign:
        raise RuntimeError('Unlisted objects share the title-occlusion pass index: ' + repr(foreign))
    proof = {'enabled': bool(title_visible), 'frame_zero_based': frame, 'shot': shot,
             'object_index': index, 'object_names': names, 'source_plan_id': config['plan_id'],
             'source_commit': config['git_sha'], 'width': request['width'], 'height': request['height'],
             'run_id': os.environ['GITHUB_RUN_ID'], 'run_attempt': os.environ['GITHUB_RUN_ATTEMPT'],
             'samples': request['samples'], 'source_camera': camera_state(scene),
             'provenance': money_occlusion.PROVENANCE,
             'additional_scene_renders': 0}
    if not title_visible:
        return {**proof, 'status': 'MASK_NOT_REQUIRED_TITLE_ABSENT'}
    proof.update(money_occlusion.prepare_money_occlusion(scene, output, frame, names, shot=shot))
    scene['native_title_occlusion_producer'] = json.dumps(proof, sort_keys=True)
    scene['native_snapshot_finishing'] = 'Native title overlay and same-beauty Cryptomatte coverage feed FFmpeg alpha composition after display transform'
    return proof

def finish_title_occlusion(proof, beauty_png):
    if not proof or not proof['enabled']:
        return proof
    path = output / proof['file']
    if not path.is_file() or not path.stat().st_size:
        raise RuntimeError('Declared native Cryptomatte output is missing')
    separate_fx = proof.get('provenance') == currency_fx.MASK_PROVENANCE
    if separate_fx and (proof.get('producer') != currency_fx.producer_identity()
            or proof.get('additional_scene_renders') != 1
            or proof.get('mask_sha256_at_capture') != sha(path)):
        raise RuntimeError('Separate FX title mask changed after native capture')
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        image.colorspace_settings.name = 'Non-Color'
        if list(image.size) != [request['width'], request['height']]:
            raise RuntimeError('Native title mask dimensions differ from its beauty frame')
        values = array('f', [0.0]) * len(image.pixels)
        image.pixels.foreach_get(values)
        if len(values) != request['width'] * request['height'] * 4:
            raise RuntimeError('Blender decoded an unexpected native title mask shape')
        red, green, blue = values[0::4], values[1::4], values[2::4]
        if red != green or red != blue or any(not math.isfinite(value) for value in red):
            raise RuntimeError('Native title mask is not finite equal-channel data')
        minimum, maximum = min(red), max(red)
        if minimum < 0 or maximum > 1:
            raise RuntimeError('Native title mask values leave the expected opacity range')
        coverage = sum(value > 0 for value in red)
        partial = sum(0 < value < 1 for value in red)
        top, bottom = int(.147*request['height']), int(math.ceil(.194*request['height']))
        left, right = int(.130*request['width']), int(math.ceil(.871*request['width']))
        # Blender's pixel buffer starts at the bottom; the title bounds use
        # reference-image coordinates measured from the top.
        title_values = [red[(request['height']-1-y)*request['width']+x]
                        for y in range(top, bottom) for x in range(left, right)]
        title_coverage = sum(value > 0 for value in title_values)
    finally:
        bpy.data.images.remove(image)
    result = {**proof, 'sha256': sha(path), 'bytes': path.stat().st_size,
              'native_beauty_sha256': sha(beauty_png), 'png_channels': 3, 'blender_decoded_channels': 4,
              'mask_min': minimum, 'mask_max': maximum,
              'nonzero_pixels': coverage, 'partial_coverage_pixels': partial,
              'title_bounds_nonzero_pixels': title_coverage,
              'status': ('SEPARATE_FX_NATIVE_MASK_BOUND_TO_MAIN_BEAUTY_NOT_VISUAL_PASS'
                         if separate_fx else 'SAME_BEAUTY_NATIVE_MASK_EXPORTED_NOT_VISUAL_PASS')}
    print('CAR_REFERENCE_TITLE_MASK ' + json.dumps({'frame': proof['frame_zero_based'],
          'file': result['file'], 'sha256': result['sha256'], 'nonzero_pixels': coverage,
          'title_bounds_nonzero_pixels': title_coverage}), flush=True)
    return result

def composite_title(png, title, occlusion=None, white_finish=None, white_native=None):
    raw_hash = sha(png)
    if not title['visible']:
        return {**title, 'raw_beauty_sha256': raw_hash, 'final_png_sha256': raw_hash,
                'composite_seconds': 0, 'occlusion_mask': occlusion,
                'status': 'TITLE_ABSENT_BY_SCENE_DECLARATION'}
    start = time.monotonic()
    overlay_path = output / title['file']
    display_white_overlay = None
    approved_currency_chain = None
    if white_finish and white_finish.get('applied'):
        if not occlusion or not occlusion.get('enabled') or white_native is None:
            raise RuntimeError('Display-white title requires its original native FX note mask and source chain')
        approved_currency_chain = currency_white.validate_mask_chain(white_finish, white_native, occlusion, raw_hash)
        display_white_overlay = currency_white.whiten_title(overlay_path, white_finish['frame_zero_based'], white_finish, output)
        overlay_path = output / display_white_overlay['image']['file']
    temporary = png.with_name(png.stem + '.title-composite.png')
    command = ['ffmpeg', '-v', 'error', '-y', '-filter_complex_threads', '1',
               '-i', str(png), '-i', str(overlay_path)]
    graph = '[0:v][1:v]overlay=0:0:format=rgb:alpha=straight[finished]'
    if occlusion and occlusion['enabled']:
        if sha(output / occlusion['file']) != occlusion['sha256']:
            raise RuntimeError('Native title mask bytes changed before title composition')
        if approved_currency_chain is None and occlusion['native_beauty_sha256'] != raw_hash:
            raise RuntimeError('Native title mask does not belong to this unmodified beauty frame')
        command += ['-i', str(output / occlusion['file'])]
        graph = ('[1:v]format=rgba,split[title_pixels][title_alpha_source];'
                 '[title_pixels]format=rgb24[title_rgb];[title_alpha_source]alphaextract[title_alpha];'
                 '[2:v]format=gbrp,extractplanes=r[bill_mask];'
                 "[title_alpha][bill_mask]blend=all_expr='A*(255-B)/255'[visible_alpha];"
                 '[title_rgb][visible_alpha]alphamerge[masked_title];'
                 '[0:v][masked_title]overlay=0:0:format=rgb:alpha=straight[finished]')
    command += ['-filter_complex', graph,
               '-map', '[finished]', '-frames:v', '1', '-pix_fmt', 'rgb24', '-c:v', 'png',
               '-threads', '1', str(temporary)]
    completed = subprocess.run(command, capture_output=True, text=True)
    if completed.returncode or not temporary.is_file():
        raise RuntimeError('Native title RGB finishing failed: ' + completed.stderr[-3000:])
    os.replace(temporary, png)
    return {**title, 'raw_beauty_sha256': raw_hash, 'final_png_sha256': sha(png),
            'composite_seconds': round(time.monotonic()-start, 3),
            'occlusion_mask': occlusion,
            'display_white_overlay': display_white_overlay,
            'approved_currency_finish_chain': approved_currency_chain,
            'alpha_rule': money_occlusion.ALPHA_RULE if occlusion and occlusion['enabled'] else 'native_title_alpha',
            'status': 'OWN_NATIVE_TITLE_COMPOSITED_AFTER_DISPLAY_TRANSFORM_NOT_VISUAL_PASS'}

def build_native_scene(frame, shot_override=None):
    """Build at the absolute reference frame; a transition never freezes a pose."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arguments = {} if shot_override is None else {'shot_override': shot_override}
    if frame in request.get('s07_uv_onset_diagnostic_frames', []):
        from car_references.infra.s07_uv_onset_diagnostic_r18 import validate_request as validate_uv_onset
        validate_uv_onset(request)
        if (config['builder_module'] != 'car_references.video01.environment'
                or config.get('character_activation')):
            raise RuntimeError('R18 UV onset requires the unchanged V01 environment builder without actors')
        arguments['s07_uv_onset_diagnostic'] = True
    if frame in request.get('s23_pose_diagnostic_frames', []):
        if (request['stage'] != 'env_canary'
                or config['builder_module'] != 'car_references.video01.environment'
                or type(frame) is not int or frame not in (500,508,515,522,530)
                or shot_override is not None):
            raise RuntimeError('S23 diagnostic prebuild exclusion requires explicit supported V01 canaries')
        arguments['s23_static_diagnostic'] = True
    if frame in request.get('s23_joint_diagnostic_frames', []):
        if (request['stage'] != 'env_canary'
                or config['builder_module'] != 'car_references.video01.environment'
                or type(frame) is not int or frame not in (500,512,515,525)
                or shot_override is not None
                or request.get('s23_pose_diagnostic_frames')):
            raise RuntimeError('R15 joint prebuild exclusion requires explicit static V01 canaries')
        arguments['s23_joint_diagnostic'] = True
    if frame in request.get('s23_physical_clock_diagnostic_frames', []):
        if (request['stage'] != 'env_canary'
                or config['builder_module'] != 'car_references.video01.environment'
                or type(frame) is not int or frame != 515 or shot_override is not None
                or request.get('save_blend') is not True
                or request.get('s23_pose_diagnostic_frames')
                or request.get('s23_joint_diagnostic_frames')
                or request.get('audit_mode') or request.get('native_shot_overrides')
                or frame in request.get('component_probe_frames', [])):
            raise RuntimeError('Physical-clock prebuild requires an explicit saved F515 native diagnostic')
        arguments['s23_physical_clock_diagnostic'] = True
    result = module.build_scene(frame, request['width'], request['height'], request['samples'], **arguments)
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
    if scene.frame_current != frame:
        raise RuntimeError('Builder scene is not evaluated at the absolute reference frame')
    leaked = [ob.name for ob in scene.objects if 'art_actor_id' in ob or 'art_film_state' in ob]
    if leaked:
        raise RuntimeError('Old character objects leaked into environment: ' + repr(leaked))
    camera_state(scene)
    scene['car_reference_frame_zero_based'] = frame
    scene['car_reference_plan_id'] = config['plan_id']
    scene['car_reference_source_commit'] = config['git_sha']
    scene['car_reference_stage'] = request['stage']
    scene['quality_gate'] = 'ENVIRONMENT_RENDER_NOT_VISUAL_ACCEPTANCE'
    return scene, result

def crossfade_recipe(result, frame):
    if frame in request.get('s07_uv_onset_diagnostic_frames', []):
        from car_references.infra.s07_uv_onset_diagnostic_r18 import recipe as uv_onset_recipe
        declared = uv_onset_recipe(frame)
        if (result.get('transition_recipe') != declared
                or result.get('pose_diagnostic_only') is not True
                or not result.get('s07_uv_onset_diagnostic')):
            raise RuntimeError('R18 UV onset diagnostic declaration differs from its explicit request')
        return record_json(declared)
    if result.get('s07_uv_onset_diagnostic'):
        raise RuntimeError('R18 UV onset cannot leak into an ordinary frame')
    recipe = result.get('transition_recipe')
    if not recipe or recipe.get('type') != 'crossfade':
        return None
    recipe = record_json(recipe)
    if recipe.get('method') == 'V01_S07_S08_NATIVE_UV_TRANSITION_R21':
        from car_references.infra.phone_road_transition_r21 import recipe as production_uv_recipe
        if (recipe != production_uv_recipe(frame) or result.get('pose_diagnostic_only')
                or not result.get('phone_road_transition_r21')):
            raise RuntimeError('Ordinary UV transition differs from its explicit native component recipe')
        return recipe
    if recipe.get('range') != [144, 151] or not 144 <= frame <= 151:
        raise RuntimeError('Unexpected crossfade range; no generic transition is inferred')
    if (recipe.get('from_shot'), recipe.get('to_shot'), recipe.get('from_shot_override'),
            recipe.get('to_shot_override')) != ('V01_S07', 'V01_S08', 7, 8):
        raise RuntimeError('Crossfade shot identities/overrides differ from the declared production contract')
    weights = recipe.get('weights_by_frame')
    if not isinstance(weights, dict) or set(weights) != {str(f) for f in range(144, 152)}:
        raise RuntimeError('Crossfade requires all eight explicit per-frame candidate weights')
    ordered = [weights[str(f)] for f in range(144, 152)]
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) or
           not math.isfinite(value) or not 0 < value < 1 for value in ordered):
        raise RuntimeError('Crossfade weights must be finite interior fractions')
    if any(left >= right for left, right in zip(ordered, ordered[1:])):
        raise RuntimeError('Crossfade incoming weights must increase across the observed overlap')
    if recipe.get('alpha') != weights[str(frame)] or not recipe.get('weight_status'):
        raise RuntimeError('Crossfade weight is absent, inconsistent, or lacks its quality status')
    if result.get('shot_id') not in (recipe['from_shot'], recipe['to_shot']):
        raise RuntimeError('Default frame does not belong to either declared crossfade shot')
    if shutil.which('ffmpeg') is None:
        raise RuntimeError('Native shot crossfade finishing requires FFmpeg on the GitHub runner')
    if frame in request.get('s07_semantic_transition_frames', []):
        from car_references.infra.phone_road_semantic_transition_r14 import SCHEMA
        recipe['method'] = SCHEMA
        recipe['spatial_edit_status'] = 'CANDIDATE_NATIVE_GEOMETRY_CORRESPONDENCE_AND_INFERRED_SPATIAL_DISSOLVE'
    return recipe

def render_native_scene(scene, result, frame, png, transition=None, shot_override=None):
    """Render one complete, title-free scene, including its current phone view."""
    start = time.monotonic()
    from car_references.infra.s24_production_profile_r22 import enabled_for as s24_profile_enabled
    from car_references.infra.s24_production_profile_r22 import apply as apply_s24_profile
    from car_references.infra.s24_production_profile_r22 import verify_scene as verify_s24_profile
    ordinary_s24 = s24_profile_enabled(request, frame, transition=transition,
                                      shot_override=shot_override)
    single_r18 = frame in request.get('s24_single_camera_diagnostic_frames', [])
    wheel_r19 = frame in request.get('s24_foreground_wheel_bridge_diagnostic_frames', [])
    metric_r17 = frame in request.get('s24_metric_camera_diagnostic_frames', [])
    if result.get('s24_single_camera_r18') or scene.get('s24_single_camera_r18_json'):
        raise RuntimeError('Single S24 camera research must not leak from an ordinary environment build')
    if result.get('s24_metric_camera_r17') or scene.get('s24_metric_camera_r17_json'):
        raise RuntimeError('R17 research must not leak from an ordinary environment build')
    if metric_r17:
        if (request['stage'] != 'env_canary' or type(frame) is not int
                or frame not in (606, 614, 622) or transition or shot_override is not None
                or config['builder_module'] != 'car_references.video01.environment'
                or request.get('save_blend') is not True or config.get('character_activation')
                or request.get('audit_mode') or request.get('native_shot_overrides')
                or frame in request.get('component_probe_frames', [])
                or any(frame in request.get(key, []) for key in request
                       if key.endswith('_diagnostic_frames') and key not in
                       ('s24_metric_camera_diagnostic_frames', 'character_method_diagnostic_frames'))):
            raise RuntimeError('R17 absolute-camera research cannot replace ordinary production, transition or motion frames')
        from car_references.video01.s24_metric_camera_r17 import apply_canary as apply_metric_r17
        from car_references.video01.s24_metric_camera_r17 import verify_scene as verify_metric_r17
        # Build existing cash/environment first, then re-register its depth;
        # the authored method actor must consume this new camera/stand below.
        apply_metric_r17(scene, result, frame)
        if result.get('pose_diagnostic_only') is not True:
            raise RuntimeError('R17 research must retain its assembly exclusion')
    if single_r18:
        from car_references.infra.s24_single_camera_diagnostic_r18 import validate_request as validate_single_camera
        validate_single_camera(request)
        if (transition or shot_override is not None or metric_r17
                or config['builder_module'] != 'car_references.video01.environment'
                or config.get('character_activation')):
            raise RuntimeError('Single S24 camera requires its explicit saved environment diagnostic')
        from car_references.video01.s24_single_camera_r18 import apply_canary as apply_single_camera
        from car_references.video01.s24_single_camera_r18 import verify_scene as verify_single_camera
        apply_single_camera(scene, result, frame)
        if result.get('pose_diagnostic_only') is not True:
            raise RuntimeError('Single S24 camera must retain its assembly exclusion')
        from car_references.video01.s24_atmosphere_r19 import apply_canary as apply_s24_atmosphere
        from car_references.video01.s24_atmosphere_r19 import verify_scene as verify_s24_atmosphere
        from car_references.video01.s24_other_debris_r19 import apply_canary as apply_other_debris
        from car_references.video01.s24_other_debris_r19 import verify_scene as verify_other_debris
        apply_s24_atmosphere(scene, result, frame)
        apply_other_debris(scene, result, frame)
    if frame in request.get('s24_front_bridge_diagnostic_frames', []):
        from car_references.infra.front_bridge_diagnostic_r19 import validate_request_scope, apply_diagnostic
        validate_request_scope(request)
        if not single_r18 or transition or shot_override is not None:
            raise RuntimeError('R19 front bridge must consume the single S24 camera basis')
        apply_diagnostic(scene, result, frame)
    if wheel_r19:
        from car_references.infra.foreground_wheel_bridge_diagnostic_r19 import validate_request_scope as validate_wheel_bridge
        from car_references.infra.foreground_wheel_bridge_diagnostic_r19 import apply_diagnostic as apply_wheel_bridge
        from car_references.infra.foreground_wheel_bridge_diagnostic_r19 import verify_scene as verify_wheel_bridge
        validate_wheel_bridge(request)
        if not single_r18 or transition or shot_override is not None:
            raise RuntimeError('R19 foreground wheel must consume the saved single S24 camera basis')
        apply_wheel_bridge(scene, result, frame)
    if ordinary_s24:
        if (config['builder_module'] != 'car_references.video01.environment'
                or single_r18 or wheel_r19 or metric_r17
                or result.get('pose_diagnostic_only') or scene.get('pose_diagnostic_only')):
            raise RuntimeError('Ordinary S24 profile requires a fresh ordinary environment build')
        apply_s24_profile(scene, result, frame, request)
        from car_references.video01.s24_atmosphere_r19 import verify_scene as verify_s24_atmosphere
    if config.get('character_activation'):
        from car_references.infra.character_activation import ACTOR_STAGES, verify_frame_actor_record
        from car_references.characters.production_r03 import build_actors
        if request['stage'] not in ACTOR_STAGES or result.get('pose_diagnostic_only'):
            raise RuntimeError('Production actors require their own verified stage and environment')
        result['character_activation'] = dict(config['character_activation'])
        from car_references.characters.display_split_r01 import PRODUCTION_FRAMES, build_production_under_standard
        if frame in PRODUCTION_FRAMES:
            if transition or shot_override is not None or request.get('save_blend') is not True:
                raise RuntimeError('Production display split requires its standalone actual saved/reopened frame')
            actor_receipt = build_production_under_standard(scene, result, frame, build_actors)
        else:
            actor_receipt = build_actors(scene, result, frame)
        verify_frame_actor_record(actor_receipt, config['character_activation'], frame)
        scene['quality_gate'] = 'ACTOR_RENDER_PENDING_ACTUAL_IMAGE_MOTION_AND_FULL_FILM_QA'
    if frame in request.get('character_method_diagnostic_frames', []):
        from car_references.characters.method_canary import ALLOWED_FRAMES, apply_method_canary
        if (request['stage'] != 'env_canary' or frame not in ALLOWED_FRAMES
                or transition or shot_override is not None
                or config['builder_module'] != 'car_references.video01.environment'
                or request.get('save_blend') is not True):
            raise RuntimeError('Character method research cannot replace production or motion frames')
        from car_references.characters.display_split_r01 import FRAMES as DISPLAY_SPLIT_FRAMES, build_method_under_standard
        if frame in DISPLAY_SPLIT_FRAMES:
            build_method_under_standard(scene, result, frame, apply_method_canary)
        else:
            apply_method_canary(scene, result, frame)
        if result.get('pose_diagnostic_only') is not True:
            raise RuntimeError('Character method canary must retain its explicit assembly exclusion')
        scene['quality_gate'] = 'CHARACTER_METHOD_DIAGNOSTIC_NOT_PRODUCTION_ACCEPTANCE'
    if metric_r17:
        scene['quality_gate'] = 'S24_R17_RESEARCH_CONTEXT_GATE_OPEN_NOT_PRODUCTION_ACCEPTANCE'
    if single_r18:
        scene['quality_gate'] = 'S24_R18_SINGLE_CAMERA_CONTEXT_DIAGNOSTIC_NOT_PRODUCTION_ACCEPTANCE'
    if frame in request.get('s23_pose_diagnostic_frames', []):
        if request['stage'] != 'env_canary' or transition or shot_override is not None:
            raise RuntimeError('Static S23 optics diagnostics cannot replace production or transition frames')
        from car_references.video01.departure_pose_diagnostic import apply_s23_pose_diagnostic
        apply_s23_pose_diagnostic(scene, result, frame)
    if frame in request.get('s23_joint_diagnostic_frames', []):
        if request['stage'] != 'env_canary' or transition or shot_override is not None:
            raise RuntimeError('R15 joint snapshots cannot replace production or transition motion')
        if frame in request.get('s23_ground_diagnostic_frames', []):
            if frame != 515 or request.get('save_blend') is not True:
                raise RuntimeError('Fixed ground requires its saved static F515 scope')
            from car_references.video01.city_ground_registration_r15 import apply_city_ground_candidate
            apply_city_ground_candidate(scene, result, diagnostic_only=True)
        from car_references.video01.departure_joint_native_r15 import apply_s23_joint_candidate
        apply_s23_joint_candidate(scene, result, frame)
        if frame in request.get('s23_ground_diagnostic_frames', []):
            from car_references.video01.city_ground_registration_r15 import verify_city_ground_candidate
            result['city_ground_native_before_save'] = verify_city_ground_candidate(scene)
    if frame in request.get('s23_physical_clock_diagnostic_frames', []):
        if request['stage'] != 'env_canary' or transition or shot_override is not None:
            raise RuntimeError('Physical-clock diagnostic cannot replace production or transition frames')
        from car_references.video01.departure_physical_native_r15 import apply_s23_physical_clock_candidate
        apply_s23_physical_clock_candidate(scene, result, frame)
    if frame in request.get('s24_front_shell_diagnostic_frames', []):
        if (request['stage'] != 'env_canary' or transition or shot_override is not None
                or config['builder_module'] != 'car_references.video01.environment'
                or request.get('save_blend') is not True):
            raise RuntimeError('R04 front-shell diagnostic cannot replace ordinary production or motion')
        from car_references.infra.front_shell_diagnostic_r04 import apply_diagnostic
        apply_diagnostic(scene, result, frame)
    if frame in request.get('s24_front_flight_diagnostic_frames', []):
        from car_references.infra.front_flight_diagnostic_r18 import validate_request_scope, apply_diagnostic
        validate_request_scope(request)
        if (request['stage'] != 'env_canary' or transition or shot_override is not None
                or config['builder_module'] != 'car_references.video01.environment'
                or request.get('save_blend') is not True or config.get('character_activation')):
            raise RuntimeError('R18 flight review is diagnostic-only and cannot substitute ordinary production')
        apply_diagnostic(scene, result, frame)
    metadata = record_json({k: v for k, v in result.items() if k != 'scene'})
    s24_surface_before = None
    if metadata.get('shot_id') == 'V01_S24' and frame >= 572:
        from car_references.video01 import tire_surface_r15, impact_dust_tail_r15
        s24_surface_before = {
            'tread': tire_surface_r15.verify_scene(scene, required=True),
            'dust': (verify_s24_atmosphere(scene, required=True) if single_r18 or ordinary_s24
                     else impact_dust_tail_r15.verify_scene(scene, required=True)),
        }
    dirty_winding_before = None
    if metadata.get('dirty_kidney_winding_refinement', {}).get('applied'):
        from car_references.infra.dirty_winding_persistence import verify_scene as verify_dirty_winding
        dirty_winding_before = verify_dirty_winding(scene, required=True)
    expected_native_images = (('Yaris licensed atlas DRL region R02',)
        if metadata.get('approaching_compact_car', {}).get('schema') == 'V01_APPROACH_YARIS_MATERIAL_R02'
        else ())
    expected_native_images += tuple(metadata.get('coastal_atmosphere', {}).get('expected_native_generated_images', []))
    expected_native_images += tuple(metadata.get('lookout_camera_sky', {}).get('expected_native_generated_images', []))
    shot = re.sub(r'[^A-Za-z0-9_.-]', '_', str(result.get('shot_id', result.get('shot', 'snapshot'))))[:64]
    early_s08 = bool(metadata.get('sunset_early_transition_r19'))
    onset_s08 = bool(metadata.get('sunset_onset_environment_r21'))
    if onset_s08:
        if (frame not in (142,143) or shot != 'V01_S08' or not transition
                or transition.get('method') != 'V01_S07_S08_NATIVE_UV_TRANSITION_R21'
                or metadata.get('pose_diagnostic_only') or request.get('save_blend') is not True):
            raise RuntimeError('Ordinary early S08 cohort requires its actual saved transition component')
        from car_references.video01.sunset_onset_environment_r21 import verify_scene as verify_onset_s08
        verify_onset_s08(scene,frame)
    if early_s08:
        if (frame != 143 or shot != 'V01_S08' or not transition
                or frame not in request.get('s07_uv_onset_diagnostic_frames', [])
                or request.get('save_blend') is not True):
            raise RuntimeError('Early S08 static cohort cannot leak outside its saved F143 UV diagnostic')
        from car_references.video01.sunset_early_transition_r19 import verify_scene as verify_early_s08
        verify_early_s08(scene,frame)
    if transition:
        scene['car_reference_transition_recipe'] = json.dumps(transition, sort_keys=True)
        scene['car_reference_transition_component'] = shot
        scene['car_reference_transition_component_frame'] = frame
        scene['native_snapshot_finishing'] = 'Title-free native transition component; combine same-frame counterpart, then native title overlay once'
    title_record = prepare_title(scene)
    auxiliary_record = render_auxiliary(scene, frame, component_shot=shot if transition else None)
    native_transition_semantics = None
    if transition and transition.get('method') in (
            'V01_S07_S08_NATIVE_SEMANTIC_EDIT_R14',
            'V01_S07_S08_NATIVE_UV_ONSET_DIAGNOSTIC_R18',
            'V01_S07_S08_NATIVE_UV_TRANSITION_R21'):
        from car_references.infra.phone_road_native_semantics_r14 import capture
        native_transition_semantics = capture(scene, metadata, frame)
    currency_record = None
    currency_white_setup = None
    currency_white_binding = None
    if scene.get(currency_fx.DECLARATION):
        if transition or shot_override is not None or not 383 <= frame <= 402:
            raise RuntimeError('Independent currency is restricted to its declared standalone source frames')
        capture = currency_fx.render_currency_capture(scene, frame, output,
            plan_id=config['plan_id'], git_sha=config['git_sha'], shot=shot,
            title_visible=title_record['visible'])
        composite = currency_fx.install_currency_composite(scene, frame, capture)
        currency_record = {'capture': capture, 'composite': composite}
        currency_verification.validate_capture(currency_record, frame=frame, shot=shot,
            plan_id=config['plan_id'], git_sha=config['git_sha'],
            run_id=os.environ['GITHUB_RUN_ID'], run_attempt=os.environ['GITHUB_RUN_ATTEMPT'],
            width=request['width'], height=request['height'], samples=request['samples'])
        expected_native_images += tuple(capture.get('expected_native_generated_images', []))
        occlusion_setup = capture.get('title_occlusion_setup')
        metadata['currency_optical_layer'] = json.loads(scene[currency_fx.DECLARATION])
    else:
        occlusion_setup = prepare_title_occlusion(scene, frame, shot, title_record['visible'])
    if scene.get(currency_white.DECLARATION):
        if transition or shot_override is not None:
            raise RuntimeError('Display-white finishing is scoped to standalone native currency frames')
        currency_white_setup = currency_white.prepare_native_branch(scene, frame, currency_record, output,
            shot=shot, plan_id=config['plan_id'], git_sha=config['git_sha'])
        metadata['currency_display_wipe'] = currency_white_setup['declaration']
    if float(result.get('display_fade_factor', 1.)) < 1.:
        scene['native_snapshot_finishing'] = 'Native beauty still needs infra/display_fade.py with scene reference_display_fade_factor, then original independent title overlay'
    mall_appearance = metadata.get('mall_appearance_refinement') or {}
    if mall_appearance.get('applied'):
        if transition or (occlusion_setup and occlusion_setup.get('enabled')):
            raise RuntimeError('Mall finishing is scoped to a standalone main beauty without currency coverage')
        scene['native_snapshot_finishing'] = 'Fresh native AgX beauty requires video01/mall_appearance_refinement.finish_mall_display, then display fade, then original independent title overlay; retain all SHA receipts'
    if transition:
        # prepare_title records its own finishing dependency; preserve the
        # wider two-shot dependency in the actual packed component as well.
        scene['native_snapshot_finishing'] = 'Title-free native transition component; combine same-frame counterpart, then native title overlay once'
    if metadata.get('character_display_split'):
        scene['native_snapshot_finishing'] = metadata['character_display_split']['snapshot_finishing']
    blend_record = None
    # A method actor changes the serialized scene even when an ordinary
    # environment frame of the same shot was already saved in this chunk.
    # Keep both variants independently reopenable when batching nearby work.
    snapshot_key = shot + ('__character_method' if metadata.get('character_method_canary')
                           else '__actors' if metadata.get('actor_stage_processed') else '')
    if metadata.get('character_display_split'):
        snapshot_key += '__native_display_split__f%06d' % frame
    if metric_r17:
        # Every calibrated/holdout frame requires its own actual reopen,
        # including a second ordinary S24 frame in the same chunk.
        snapshot_key += '__metric_camera_r17__f%06d' % frame
    if single_r18:
        snapshot_key += '__single_camera_r18__f%06d' % frame
    if ordinary_s24:
        snapshot_key += '__ordinary_s24_r22__f%06d' % frame
    if wheel_r19:
        snapshot_key += '__foreground_wheel_bridge_r19'
    if frame in request.get('s07_uv_onset_diagnostic_frames', []):
        snapshot_key += '__uv_onset_r18__f%06d' % frame
    if onset_s08:
        snapshot_key += '__ordinary_onset_r21__f%06d' % frame
    if request['save_blend'] and snapshot_key not in saved_keys:
        # The snapshot is the actual scene at this requested frame. It does
        # not certify full animation unless the builder itself has baked it.
        bpy.data.orphans_purge(do_recursive=True)
        bpy.ops.file.pack_all()
        packed_before = check_resources(expected_native_images)
        resource_evidence = output / 'receipts' / 'resources'
        resource_evidence.mkdir(parents=True, exist_ok=True)
        resource_prefix = resource_evidence / ('F%06d_' % frame + shot)
        resource_prefix.with_suffix('.before.json').write_text(json.dumps(packed_before, indent=2, allow_nan=False) + '\n')
        metric_r17_before = verify_metric_r17(scene, required=True) if metric_r17 else None
        early_s08_before = verify_early_s08(scene,frame) if early_s08 else None
        onset_s08_before = verify_onset_s08(scene,frame) if onset_s08 else None
        single_r18_before = verify_single_camera(scene, required=True) if single_r18 else None
        ordinary_s24_before = (verify_s24_profile(scene, frame, actual_save_reopen=False)
                               if ordinary_s24 else None)
        wheel_r19_before = verify_wheel_bridge(scene, frame, actual_save_reopen=False) if wheel_r19 else None
        s24_refinements_before = ({
            'atmosphere': verify_s24_atmosphere(scene, required=True),
            'other_debris': verify_other_debris(scene, required=True),
        } if single_r18 else None)
        if single_r18:
            metadata['s24_single_camera_r18_before_save'] = single_r18_before
        if metric_r17:
            metadata['s24_metric_camera_r17_before_save'] = metric_r17_before
        before_capture = {}
        before = state_signature(scene, before_capture)
        target = output / 'scenes' / ('VIDEO_01_ENV_' + shot + '_F%06d.blend' % frame)
        # Blender 4.3.2 retains packed VDB bytes, but its grid reader still
        # opens a disk file. Bundle that exact file beside the scene and
        # hand off to a relative path immediately before saving. Do not
        # reload a relative grid while the startup scene has no filepath.
        volume_sidecars = []
        for volume in bpy.data.volumes:
            relative = volume.get('artifact_relative_vdb_path')
            if relative:
                if target.parent.resolve() != Path(os.environ['CAR_NATIVE_SCENE_DIR']).resolve():
                    raise RuntimeError('Scene save directory differs from its VDB artifact directory')
                volume.filepath = '//' + relative
                volume_sidecars.append({'volume': volume.name, 'file': relative,
                                        'sha256': volume['source_vdb_sha256']})
        bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, relative_remap=False)
        blend_sha = sha(target)
        bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False, use_scripts=False)
        scene = bpy.context.scene
        packed_after = check_resources(expected_native_images)
        resource_prefix.with_suffix('.after.json').write_text(json.dumps(packed_after, indent=2, allow_nan=False) + '\n')
        generated_image_reopen = generated_image_resources.compare_generated_image_resources(
            packed_before['generated_images'], packed_after['generated_images'])
        after_capture = {}
        after = state_signature(scene, after_capture)
        if before != after:
            failure_dir = output / 'receipts' / 'state_failures'
            failure_dir.mkdir(parents=True, exist_ok=True)
            failure_prefix = failure_dir / ('F%06d_' % frame + shot)
            failure_prefix.with_suffix('.before.json').write_text(json.dumps(before_capture, indent=2, allow_nan=False) + '\n')
            failure_prefix.with_suffix('.after.json').write_text(json.dumps(after_capture, indent=2, allow_nan=False) + '\n')
            differences = state_field_differences(before_capture['state'], after_capture['state'])
            failure_record = {'schema': 'CAR_NATIVE_REOPEN_STATE_FAILURE_R01',
                              'frame': frame, 'shot': shot, 'before_sha256': before, 'after_sha256': after,
                              'strict_comparison_preserved': True, 'state_differences': differences,
                              'native_success': False, 'native_visual_or_motion_pass': False}
            failure_prefix.with_suffix('.diff.json').write_text(json.dumps(failure_record, indent=2, allow_nan=False) + '\n')
            print('CAR_NATIVE_STATE_FAILURE ' + json.dumps({'frame': frame, 'differences': differences[:20]}, allow_nan=False), flush=True)
            raise RuntimeError('Scene transforms/camera/profile changed after save/reopen')
        if early_s08:
            early_s08_after = verify_early_s08(scene,frame)
            if early_s08_before != early_s08_after:
                raise RuntimeError('Early S08 actual camera/static cohort changed after native save/reopen')
            metadata['sunset_early_transition_r19_persistence'] = {
                'actual_native_save_reopen_performed':True,'snapshot_key':snapshot_key,
                'before':early_s08_before,'after':early_s08_after,
                'native_visual_pass':False,'native_motion_pass':False,
            }
        if onset_s08:
            onset_s08_after = verify_onset_s08(scene,frame)
            if onset_s08_before != onset_s08_after:
                raise RuntimeError('Ordinary onset camera/static cohort changed after native save/reopen')
            metadata['sunset_onset_environment_r21_persistence'] = {
                'actual_native_save_reopen_performed':True,'snapshot_key':snapshot_key,
                'before':onset_s08_before,'after':onset_s08_after,
                'native_visual_pass':False,'native_motion_pass':False,
            }
        if metric_r17:
            metric_r17_after = verify_metric_r17(scene, required=True)
            if metric_r17_before != metric_r17_after:
                raise RuntimeError('R17 actual camera, ground, geometry or contact proof changed after native save/reopen')
            metadata['s24_metric_camera_r17_persistence'] = {
                'actual_native_save_reopen_performed': True, 'snapshot_key': snapshot_key,
                'before': metric_r17_before, 'after': metric_r17_after,
                'native_visual_pass': False, 'source_motion_pass': False,
                'whole_environment_pass': False,
            }
        if single_r18:
            single_r18_after = verify_single_camera(scene, required=True)
            if single_r18_before != single_r18_after:
                raise RuntimeError('Single S24 camera/hardware/ground/cash changed after actual native save/reopen')
            metadata['s24_single_camera_r18_persistence'] = {
                'actual_native_save_reopen_performed': True, 'snapshot_key': snapshot_key,
                'before': single_r18_before, 'after': single_r18_after,
                'original_context_numeric_FAIL_retained': True,
                'new_context_visual_pass': False, 'motion_pass': False,
            }
            s24_refinements_after = {
                'atmosphere': verify_s24_atmosphere(scene, required=True),
                'other_debris': verify_other_debris(scene, required=True),
            }
            if s24_refinements_before != s24_refinements_after:
                raise RuntimeError('S24 atmosphere/debris native proof changed after actual save/reopen')
            metadata['s24_refinements_r19_persistence'] = {
                'actual_native_save_reopen_performed': True, 'snapshot_key': snapshot_key,
                'before': s24_refinements_before, 'after': s24_refinements_after,
                'native_visual_pass': False, 'native_motion_pass': False,
            }
        if ordinary_s24:
            ordinary_s24_after = verify_s24_profile(scene, frame, actual_save_reopen=True)
            if (ordinary_s24_before['state_sha256'] != ordinary_s24_after['state_sha256']
                    or ordinary_s24_before['native_witness_sha256'] != ordinary_s24_after['native_witness_sha256']):
                raise RuntimeError('Ordinary S24 profile or native witness changed across actual save/reopen')
            metadata['s24_production_profile_r22_persistence'] = {
                'actual_native_save_reopen_performed': True, 'snapshot_key': snapshot_key,
                'before': ordinary_s24_before, 'after': ordinary_s24_after,
                'native_visual_pass': False, 'native_motion_pass': False,
            }
        if s24_surface_before is not None:
            s24_surface_after = {
                'tread': tire_surface_r15.verify_scene(scene, required=True),
                'dust': (verify_s24_atmosphere(scene, required=True) if single_r18 or ordinary_s24
                         else impact_dust_tail_r15.verify_scene(scene, required=True)),
            }
            if s24_surface_before != s24_surface_after:
                raise RuntimeError('Native S24 tread/dust changed after actual save/reopen')
            metadata['s24_surface_tail_persistence'] = {
                'actual_native_save_reopen_performed': True,
                'before': s24_surface_before, 'after': s24_surface_after,
                'visual_pass': False, 'motion_pass': False,
            }
        if frame in request.get('s23_joint_diagnostic_frames', []):
            from car_references.video01.departure_joint_native_r15 import verify_s23_joint_candidate
            metadata['s23_joint_native_persistence'] = verify_s23_joint_candidate(scene, frame)
            from car_references.video01.widebody_rear_derivative_r13 import verify_native_damper_partition
            damper_roots = [ob for ob in scene.objects if ob.get('rear_damper_partition_r02_json')]
            if len(damper_roots) != 1:
                raise RuntimeError('The widened joint scene requires one saved native damper partition owner')
            metadata['rear_damper_partition_persistence'] = verify_native_damper_partition(damper_roots[0])
            if frame in request.get('s23_ground_diagnostic_frames', []):
                from car_references.video01.city_ground_registration_r15 import verify_city_ground_candidate
                metadata['city_ground_native_after_reopen'] = verify_city_ground_candidate(scene)
        if frame in request.get('s23_physical_clock_diagnostic_frames', []):
            from car_references.video01.departure_physical_native_r15 import verify_s23_physical_clock_candidate
            metadata['s23_physical_clock_native_persistence'] = verify_s23_physical_clock_candidate(scene, frame)
        if frame in request.get('s24_front_shell_diagnostic_frames', []):
            from car_references.infra.front_shell_diagnostic_r04 import verify_reopened
            metadata['s24_front_shell_native_persistence'] = verify_reopened(scene, frame)
        if frame in request.get('s24_front_flight_diagnostic_frames', []):
            from car_references.infra.front_flight_diagnostic_r18 import verify_scene as verify_front_flight
            metadata['s24_front_flight_native_persistence'] = verify_front_flight(scene, frame, actual_save_reopen=True)
        if frame in request.get('s24_front_bridge_diagnostic_frames', []):
            from car_references.infra.front_bridge_diagnostic_r19 import verify_scene as verify_front_bridge
            metadata['s24_front_bridge_native_persistence'] = verify_front_bridge(scene, frame, actual_save_reopen=True)
        if wheel_r19:
            wheel_r19_after = verify_wheel_bridge(scene, frame, actual_save_reopen=True)
            if (wheel_r19_before['state_sha256'] != wheel_r19_after['state_sha256']
                    or wheel_r19_before['native_witness_sha256'] != wheel_r19_after['native_witness_sha256']):
                raise RuntimeError('Foreground wheel R19 changed across its actual native save/reopen')
            metadata['s24_foreground_wheel_bridge_native_persistence'] = {
                'actual_native_save_reopen_performed': True,
                'before': wheel_r19_before, 'after': wheel_r19_after,
                'native_witness_equal': True, 'ordinary_final_use_allowed': False,
                'force_simulation_pass': False, 'visual_pass': False, 'motion_pass': False,
            }
        if dirty_winding_before is not None:
            dirty_winding_after = verify_dirty_winding(scene, required=True)
            if dirty_winding_before != dirty_winding_after:
                raise RuntimeError('Dirty source mesh/corner-normal fingerprint changed after actual save/reopen')
            metadata['dirty_winding_persistence'] = {
                'actual_native_save_reopen_performed': True,
                'before': dirty_winding_before, 'after': dirty_winding_after,
                'visual_pass': False,
            }
        blend_record = {'file': target.name, 'sha256': blend_sha, 'bytes': target.stat().st_size,
                        'state_sha256': before, 'resources_before_save': packed_before,
                        'resources_after_reopen': packed_after,
                        'generated_image_reopen': generated_image_reopen,
                        'bundled_volume_sidecars': volume_sidecars,
                        'status': ('PACKED_AND_BUNDLED_REOPENED_FRAME_SCENE_NOT_FULL_ANIMATION_PROOF'
                                   if volume_sidecars else 'PACKED_REOPENED_FRAME_SCENE_NOT_FULL_ANIMATION_PROOF'),
                        'finishing': (metadata['character_display_split']['snapshot_finishing']
                                      if metadata.get('character_display_split') else 'Native mall display appearance, declared display fade, then independent native title; each finishing stage has a SHA receipt'
                                      if mall_appearance.get('applied') else 'Same-frame native counterpart, declared RGB crossfade, then native title overlay once'
                                      if transition else 'Unchanged native FX chain plus same-render base/display-FX white finishing, then RGB-whitened native title with original note mask; exact SHA chain required'
                                      if currency_white_setup and currency_white_setup['enabled'] else 'Packed linear currency FX, separate native note-only Cryptomatte and title alpha composition required'
                                      if currency_record and currency_record['capture']['enabled'] else 'Native title overlay, same-beauty Cryptomatte coverage and FFmpeg alpha composition required'
                                      if occlusion_setup and occlusion_setup['enabled'] else 'Native display RGB fade when declared, then native title overlay and FFmpeg RGB composition required'
                                      if title_record['visible'] else 'No title overlay declared')}
        saved_keys.add(snapshot_key)
    if (frame in request.get('s24_front_flight_diagnostic_frames', [])
            and 's24_front_flight_native_persistence' not in metadata):
        from car_references.infra.front_flight_diagnostic_r18 import verify_scene as verify_front_flight
        metadata['s24_front_flight_native_persistence'] = verify_front_flight(scene, frame, actual_save_reopen=False)
    if metric_r17 and not metadata.get('s24_metric_camera_r17_persistence', {}).get('actual_native_save_reopen_performed'):
        raise RuntimeError('Every R17 research frame requires its own actual packed/reopened scene')
    if single_r18 and not metadata.get('s24_single_camera_r18_persistence', {}).get('actual_native_save_reopen_performed'):
        raise RuntimeError('Every single S24 camera diagnostic frame requires its own actual saved/reopened scene')
    if single_r18 and not metadata.get('s24_refinements_r19_persistence', {}).get('actual_native_save_reopen_performed'):
        raise RuntimeError('Every S24 atmosphere/debris candidate requires its actual saved/reopened scene')
    if ordinary_s24 and not metadata.get('s24_production_profile_r22_persistence', {}).get('actual_native_save_reopen_performed'):
        raise RuntimeError('Every ordinary S24 profile frame requires its actual saved/reopened scene')
    if wheel_r19 and not metadata.get('s24_foreground_wheel_bridge_native_persistence', {}).get('actual_native_save_reopen_performed'):
        raise RuntimeError('Every R19 foreground wheel canary requires its own actual saved/reopened scene')
    if early_s08 and not metadata.get('sunset_early_transition_r19_persistence', {}).get('actual_native_save_reopen_performed'):
        raise RuntimeError('Early S08 requires its actual static-cohort and camera reopen proof')
    if onset_s08 and not metadata.get('sunset_onset_environment_r21_persistence', {}).get('actual_native_save_reopen_performed'):
        raise RuntimeError('Ordinary onset requires its actual static-cohort and camera reopen proof')
    if dirty_winding_before is not None and 'dirty_winding_persistence' not in metadata:
        dirty_winding_after = verify_dirty_winding(scene, required=True)
        if dirty_winding_before != dirty_winding_after:
            raise RuntimeError('Dirty source mesh/corner-normal fingerprint changed before native beauty')
        metadata['dirty_winding_persistence'] = {
            'actual_native_save_reopen_performed': False,
            'before': dirty_winding_before, 'after': dirty_winding_after,
            'visual_pass': False,
        }
    if s24_surface_before is not None and 's24_surface_tail_persistence' not in metadata:
        s24_surface_after = {
            'tread': tire_surface_r15.verify_scene(scene, required=True),
            'dust': (verify_s24_atmosphere(scene, required=True) if single_r18 or ordinary_s24
                     else impact_dust_tail_r15.verify_scene(scene, required=True)),
        }
        if s24_surface_before != s24_surface_after:
            raise RuntimeError('Native S24 tread/dust changed before beauty render')
        metadata['s24_surface_tail_persistence'] = {
            'actual_native_save_reopen_performed': False,
            'before': s24_surface_before, 'after': s24_surface_after,
            'visual_pass': False, 'motion_pass': False,
        }
    if currency_record is not None:
        currency_record['native_binding'] = currency_verification.verify_native_binding(scene, frame, currency_record)
        # Every FX frame gets decoded-pixel and packed-byte proof, including
        # frames that do not create a second scene snapshot for the same shot.
        currency_record['native_image_resources'] = generated_image_resources.inspect_generated_image_resources(
            tuple(currency_record['capture'].get('expected_native_generated_images', [])))
    if currency_white_setup is not None:
        currency_white_binding = currency_white.verify_native_branch(scene, frame, currency_white_setup)
    png.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(png)
    paint_probe = None
    paint_probe_record = None
    if frame in request.get('component_probe_frames', []):
        if transition or shot_override is not None or frame not in (181, 290, 515):
            raise RuntimeError('Native components require an explicitly requested standalone F181/F290/F515 beauty')
        from car_references.qa.clean_paint_r12.native_component_probe import (
            prepare_clean_paint_component_probe,
            finish_clean_paint_component_probe,
            cancel_clean_paint_component_probe,
        )
        paint_probe = prepare_clean_paint_component_probe(frame, output)
    render_start = time.monotonic()
    display_split_record = None
    try:
        if metadata.get('character_display_split'):
            method_split = frame in request.get('character_method_diagnostic_frames', []) and not config.get('character_activation')
            production_split = bool(config.get('character_activation'))
            if (not (method_split or production_split)
                    or transition or shot_override is not None or paint_probe is not None
                    or currency_record is not None or currency_white_setup is not None
                    or (occlusion_setup and occlusion_setup.get('enabled'))):
                raise RuntimeError('Native actor display split requires its standalone method or gated production scope')
            from car_references.characters.display_split_r01 import render_native_split
            display_split_record = render_native_split(scene, frame, png, output, blend_record,
                                                        activation=config.get('character_activation'))
        else:
            bpy.ops.render.render(write_still=True)
    except Exception:
        if paint_probe is not None:
            cancel_clean_paint_component_probe(paint_probe, 'RENDER_FAILED_NO_COMPONENT_CAPTURE')
        raise
    beauty_render_seconds = (display_split_record['render_seconds'] if display_split_record
                             else time.monotonic()-render_start)
    if display_split_record:
        metadata['character_display_split_native'] = display_split_record
    if paint_probe is not None:
        paint_probe_record = finish_clean_paint_component_probe(paint_probe)
    if not png.is_file() or not png.stat().st_size:
        raise RuntimeError('Blender did not write the requested PNG')
    occlusion_record = finish_title_occlusion(occlusion_setup, png)
    currency_white_native = (currency_white.finish_native_sources(scene, frame, currency_white_setup,
        currency_white_binding, currency_record, png, output) if currency_white_setup is not None else None)
    record = {'frame_zero_based': frame, 'blender_frame': scene.frame_current,
              'file': str(png.relative_to(output)),
              'sha256': sha(png), 'bytes': png.stat().st_size, 'shot': shot,
              'render_seconds': round(beauty_render_seconds, 3),
              'total_seconds': round(time.monotonic()-start, 3),
              'camera': camera_state(scene), 'objects': len(scene.objects),
              'fps': scene.render.fps / scene.render.fps_base,
              'width': scene.render.resolution_x, 'height': scene.render.resolution_y,
              'samples': scene.cycles.samples, 'engine': scene.render.engine, 'device': scene.cycles.device,
              'builder_metadata': metadata, 'scene_snapshot': blend_record,
              'character_display_split_native': display_split_record,
              'auxiliary': auxiliary_record,
              'native_transition_semantics': native_transition_semantics,
              'auxiliary_render_seconds': auxiliary_record['render_seconds'] if auxiliary_record else 0,
              'currency_fx': currency_record,
              'currency_display_wipe_native': currency_white_native,
              'currency_fx_render_seconds': currency_record['capture'].get('render_seconds', 0) if currency_record else 0,
              'currency_fx_additional_scene_renders': currency_record['capture']['additional_scene_renders'] if currency_record else 0,
              'title_overlay': title_record,
              'title_occlusion': occlusion_record,
              'clean_paint_component_probe': paint_probe_record,
              'title_overlay_render_seconds': title_record['render_seconds_this_frame'],
              'title_composited': False,
              'source': {'plan_id': config['plan_id'], 'git_sha': config['git_sha'],
                         'builder_module': config['builder_module'],
                         'run_id': os.environ['GITHUB_RUN_ID'],
                         'run_attempt': os.environ['GITHUB_RUN_ATTEMPT'],
                         'shot_override': shot_override},
              'status': 'OWN_NATIVE_COMPONENT_NOT_VISUALLY_REVIEWED'}
    print('CAR_REFERENCE_NATIVE ' + json.dumps({'frame': frame, 'shot': shot,
          'file': record['file'], 'render_seconds': record['render_seconds'],
          'transition_component': bool(transition)}), flush=True)
    return record

def composite_crossfade(png, recipe, components, frame):
    if recipe.get('method') == 'V01_S07_S08_NATIVE_UV_ONSET_DIAGNOSTIC_R18':
        from car_references.infra.s07_uv_onset_diagnostic_r18 import recipe as checked_uv_recipe
        if recipe != checked_uv_recipe(frame) or set(components) != set(recipe['native_component_shots']):
            raise RuntimeError('UV diagnostic native component set differs from its explicit contract')
        ordered = [components[shot] for shot in recipe['native_component_shots']]
    else:
        ordered = [components[recipe['from_shot']], components[recipe['to_shot']]]
    for component in ordered:
        if (component['frame_zero_based'] != frame or component['blender_frame'] != frame or
                component['title_composited'] or component['source']['plan_id'] != config['plan_id'] or
                component['source']['git_sha'] != config['git_sha']):
            raise RuntimeError('Crossfade component frame/source/title identity mismatch')
        if (component.get('title_occlusion') or {}).get('enabled'):
            raise RuntimeError('Declared shot crossfade does not include a foreground title-mask transition')
        if (component['width'], component['height'], component['samples'], component['engine'],
                component['device']) != (request['width'], request['height'], request['samples'], 'CYCLES', 'CPU'):
            raise RuntimeError('Crossfade components use different production quality')
        if sha(output / component['file']) != component['sha256']:
            raise RuntimeError('Native crossfade component changed before finishing')
    if recipe.get('method') == 'V01_S07_S08_NATIVE_UV_ONSET_DIAGNOSTIC_R18':
        from car_references.infra.phone_road_uv_onset_r18 import finish
        return finish(png, recipe, ordered, frame, output)
    if recipe.get('method') == 'V01_S07_S08_NATIVE_UV_TRANSITION_R21':
        from car_references.infra.phone_road_transition_r21 import finish
        return finish(png, recipe, ordered, frame, output)
    if recipe.get('method') == 'V01_S07_S08_NATIVE_SEMANTIC_EDIT_R14':
        from car_references.infra.phone_road_semantic_transition_r14 import finish
        return finish(png, recipe, ordered, frame, output)
    alpha = recipe['alpha']
    expression = 'A*%.17g+B*%.17g' % (1-alpha, alpha)
    graph = '[0:v]format=gbrp[outgoing];[1:v]format=gbrp[incoming];[outgoing][incoming]blend=all_expr=\'' + expression + '\',format=rgb24[finished]'
    start = time.monotonic()
    command = ['ffmpeg', '-v', 'error', '-y', '-filter_complex_threads', '1',
               '-i', str(output / ordered[0]['file']), '-i', str(output / ordered[1]['file']),
               '-filter_complex', graph, '-map', '[finished]', '-frames:v', '1',
               '-pix_fmt', 'rgb24', '-c:v', 'png', '-threads', '1', str(png)]
    completed = subprocess.run(command, capture_output=True, text=True)
    if completed.returncode or not png.is_file():
        raise RuntimeError('Native same-frame crossfade finishing failed: ' + completed.stderr[-3000:])
    return {'recipe': recipe, 'components': ordered, 'frame_zero_based': frame,
            'source_plan_id': config['plan_id'], 'source_commit': config['git_sha'],
            'blend_domain': 'DISPLAY_RGB_AFTER_EACH_NATIVE_SCENE_TRANSFORM',
            'blend_expression': expression, 'title_applied_in_components': False,
            'composite_seconds': round(time.monotonic()-start, 3),
            'mixed_png_sha256_before_title': sha(png),
            'status': 'NATIVE_SAME_FRAME_CROSSFADE_CANDIDATE_NOT_VISUAL_PASS'}

for frame_index, frame in enumerate(config['frames']):
    reservations = config.get('frame_reservation_seconds')
    reserve = (float(reservations[frame_index]) if reservations is not None else
               max(120., 1.5 * max((r['total_seconds'] for r in records), default=80.)))
    deadline = config.get('render_deadline_epoch')
    if deadline is not None and time.time() + reserve > deadline:
        raise RuntimeError('CAR_REFERENCE_SOFT_DEADLINE before frame %d; validated earlier frames retained' % frame)
    start = time.monotonic()
    scene, result = build_native_scene(frame)
    recipe = crossfade_recipe(result, frame)
    png = output / 'frames' / ('frame_%06d.png' % frame)
    transition_record = None
    if recipe:
        default_shot = result['shot_id']
        if recipe.get('zero_alpha_outgoing_identity'):
            if (frame != 141 or default_shot != 'V01_S07'
                    or frame not in request.get('s07_uv_onset_diagnostic_frames', [])
                    or recipe.get('native_component_shots') != ['V01_S07']):
                raise RuntimeError('Only the explicit F141 zero-alpha outgoing identity omits its incoming scene')
            component_path = output / 'receipts' / 'transitions' / ('frame_%06d_V01_S07.png' % frame)
            native = render_native_scene(scene, result, frame, component_path, recipe)
            components = {'V01_S07':native}
            transition_record = composite_crossfade(png, recipe, components, frame)
            native_records = [native]
        else:
            alternate_shot = recipe['to_shot'] if default_shot == recipe['from_shot'] else recipe['from_shot']
            alternate_override = recipe['to_shot_override'] if alternate_shot == recipe['to_shot'] else recipe['from_shot_override']
            scene, result = build_native_scene(frame, shot_override=alternate_override)
            if result.get('shot_id') != alternate_shot or (result.get('transition_recipe') or {}).get('type') == 'crossfade':
                raise RuntimeError('Explicit alternate shot has the wrong identity or recursively requests another crossfade')
            component_dir = output / 'receipts' / 'transitions'
            alternate_path = component_dir / ('frame_%06d_%s.png' % (frame, alternate_shot))
            alternate = render_native_scene(scene, result, frame, alternate_path, recipe, alternate_override)
            # Rebuild the default scene after its counterpart. Both evaluate the
            # same absolute frame, including future character integration.
            scene, result = build_native_scene(frame)
            if result.get('shot_id') != default_shot or crossfade_recipe(result, frame) != recipe:
                raise RuntimeError('Default transition scene/recipe changed when rebuilt')
            default_path = component_dir / ('frame_%06d_%s.png' % (frame, default_shot))
            native = render_native_scene(scene, result, frame, default_path, recipe)
            components = {alternate_shot: alternate, default_shot: native}
            transition_record = composite_crossfade(png, recipe, components, frame)
            native_records = list(components.values())
    else:
        native = render_native_scene(scene, result, frame, png)
        native_records = [native]
    native_main_beauty_sha256 = sha(png)
    currency_white_finish = None
    if native.get('currency_display_wipe_native') is not None:
        if transition_record or native_main_beauty_sha256 != native['sha256']:
            raise RuntimeError('Display-white finishing requires its fresh original native main beauty')
        currency_white_finish = currency_white.finish_display(png, frame, native['currency_display_wipe_native'], output)
    mall_display_record = None
    mall_appearance = (native.get('builder_metadata') or {}).get('mall_appearance_refinement') or {}
    if mall_appearance.get('applied'):
        if transition_record or native_main_beauty_sha256 != native['sha256']:
            raise RuntimeError('Mall appearance requires its fresh, unchanged native main beauty')
        from car_references.video01.mall_appearance_refinement import finish_mall_display
        mall_display_record = finish_mall_display(png, frame, pass_role='main_beauty')
        if not mall_display_record.get('applied') or mall_display_record['input_sha256'] != native_main_beauty_sha256:
            raise RuntimeError('Mall display finish did not bind to the fresh native beauty')
    from car_references.infra.display_fade import apply_display_fade
    display_fade = float(native.get('builder_metadata', {}).get('display_fade_factor', 1.))
    if display_fade != 1. and (native.get('title_occlusion') or {}).get('enabled', False):
        raise RuntimeError('Display fade cannot silently invalidate an active same-beauty currency mask')
    display_fade_record = apply_display_fade(png, display_fade)
    title_record = dict(native['title_overlay'])
    title_record['rendered_now'] = any(value['title_overlay']['rendered_now'] for value in native_records)
    title_record['render_seconds_this_frame'] = round(sum(value['title_overlay_render_seconds'] for value in native_records), 3)
    title_record = composite_title(png, title_record, native['title_occlusion'],
        currency_white_finish, native.get('currency_display_wipe_native'))
    caption_record = None
    if config.get('character_activation'):
        from car_references.finishing.captions_v01 import finish_frame as finish_dialogue
        caption_record = finish_dialogue(png, frame=frame, stage=request['stage'], output=output,
            width=request['width'], height=request['height'], cache=caption_cache,
            occlusion=native['title_occlusion'], threads=request['threads'])
    record = {**native, 'file': png.name, 'sha256': sha(png), 'bytes': png.stat().st_size,
              'render_seconds': round(sum(value['render_seconds'] for value in native_records), 3),
              'total_seconds': round(time.monotonic()-start, 3),
              'auxiliary_render_seconds': round(sum(value['auxiliary_render_seconds'] for value in native_records), 3),
              'title_overlay': title_record, 'title_composited': title_record['visible'],
              'caption_overlay': caption_record,
              'title_overlay_render_seconds': title_record['render_seconds_this_frame'],
              'title_composite_seconds': title_record['composite_seconds'],
              'transition': transition_record,
              'native_main_beauty_sha256': native_main_beauty_sha256,
              'mall_display_finishing': mall_display_record,
              'currency_display_wipe_finishing': currency_white_finish,
              'display_fade_finishing': display_fade_record,
              'transition_composite_seconds': transition_record['composite_seconds'] if transition_record else 0,
              'status': 'RENDERED_NOT_VISUALLY_REVIEWED'}
    records.append(record)
    records_temporary = records_path.with_suffix('.json.tmp')
    records_temporary.write_text(json.dumps(records, indent=2, allow_nan=False) + '\n')
    os.replace(records_temporary, records_path)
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
    sys.path.insert(0, str(ROOT))
    from car_references.infra import currency_optical_verification as currency_verification
    from car_references.infra import currency_display_wipe as currency_white
    from car_references.video01 import currency_optical_layer as currency_fx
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
        from car_references.infra.character_activation import load_verified_activation
        current_activation = load_verified_activation(ROOT, request)
        if current_activation != plan.get('character_activation'):
            raise ValueError('Actor activation differs from the bound environment acceptance record')
        deadline = job_render_deadline(job, request)
        receipt['deadline'] = deadline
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
            for license_name in ("LuckiestGuy-LICENSE.txt", "Montserrat-OFL.txt"):
                font_license = ROOT / "shared/fonts" / license_name
                if font_license.is_file():
                    shutil.copy2(font_license, credits / font_license.name)
        config = {"root": str(ROOT), "output": str(output), "builder_module": plan["builder_module"],
                  "request": request, "frames": job["frames"], "plan_id": plan["plan_id"], "git_sha": plan["git_sha"],
                  "render_deadline_epoch": deadline['render_deadline_epoch'],
                  "frame_reservation_seconds": job.get('frame_reservation_seconds')}
        if current_activation:
            config['character_activation'] = current_activation
        config_path = output / "receipts" / "driver_config.json"
        config_path.write_text(json.dumps(config, indent=2) + "\n")
        driver_path = output / "receipts" / "blender_driver.py"
        driver_path.write_text(DRIVER)
        command = ["blender", "--background", "--disable-autoexec", "--threads", str(request["threads"]),
                   "--python-exit-code", "1", "--python", str(driver_path), "--", str(config_path)]
        receipt["command"] = command
        receipt["blender_exit_code"] = run_with_deadline(command, log_path, deadline['render_deadline_epoch'])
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
                appearance = (record.get('builder_metadata') or {}).get('mall_appearance_refinement') or {}
                mall_finish = record.get('mall_display_finishing')
                if appearance.get('applied'):
                    active_shot = 9 if 188 <= frame <= 200 else 10 if 202 <= frame <= 217 else None
                    module_sha = digest(ROOT / 'car_references/video01/mall_appearance_refinement.py')
                    if (active_shot is None or appearance.get('shot') != active_shot or
                            appearance.get('frame') != frame or appearance.get('module_sha256') != module_sha or
                            not mall_finish or not mall_finish.get('applied') or
                            mall_finish.get('pass_role') != 'main_beauty' or
                            mall_finish.get('frame_zero_based') != frame or mall_finish.get('shot') != active_shot or
                            mall_finish.get('module_sha256') != module_sha or
                            (mall_finish.get('width'), mall_finish.get('height')) != (request['width'], request['height']) or
                            mall_finish.get('reference_pixels_used') is not False):
                        raise ValueError('Mall finishing lacks its matching frame/source/scope receipt')
                    fade = record.get('display_fade_finishing') or {}
                    if (mall_finish.get('input_sha256') != record.get('native_main_beauty_sha256') or
                            mall_finish.get('output_sha256') != fade.get('input_sha256') or
                            fade.get('output_sha256') != (record.get('title_overlay') or {}).get('raw_beauty_sha256') or
                            mall_finish.get('alpha_sha256_before') != mall_finish.get('alpha_sha256_after')):
                        raise ValueError('Mall appearance/fade/title SHA chain or alpha preservation failed')
                    receipt.setdefault('mall_display_finishing', []).append(mall_finish)
                elif mall_finish and mall_finish.get('applied'):
                    raise ValueError('Mall appearance changed a frame outside its builder scope')
                title = record.get("title_overlay")
                currency_record = record.get('currency_fx')
                currency_summary = None
                declaration = (record.get('builder_metadata') or {}).get('currency_optical_layer')
                if 383 <= frame <= 402:
                    if (not currency_record or not declaration or declaration.get('schema') != currency_fx.SCHEMA
                            or declaration.get('frame_zero_based') != frame
                            or declaration.get('main_beauty_ready') is not True):
                        raise ValueError('Declared currency frame lacks its completed native optical layer')
                    currency_summary = currency_verification.verify_artifacts(currency_record, output,
                        png_inspector=png_info, exr_inspector=exr_info, frame=frame, shot=record['shot'],
                        plan_id=plan['plan_id'], git_sha=plan['git_sha'],
                        run_id=os.environ['GITHUB_RUN_ID'], run_attempt=os.environ['GITHUB_RUN_ATTEMPT'],
                        width=request['width'], height=request['height'], samples=request['samples'])
                    capture = currency_record['capture']
                    if (record.get('currency_fx_additional_scene_renders') != capture['additional_scene_renders']
                            or record.get('currency_fx_render_seconds') != capture.get('render_seconds', 0)):
                        raise ValueError('FX render count or timing was omitted or counted twice')
                    receipt.setdefault('currency_fx_files', []).append({'frame_zero_based': frame, **currency_summary})
                elif currency_record or declaration:
                    raise ValueError('Independent currency layer leaked outside its source range')
                white_summary = currency_white.verify_artifacts(record, output, frame=frame, shot=record['shot'],
                    plan_id=plan['plan_id'], git_sha=plan['git_sha'],
                    run_id=os.environ['GITHUB_RUN_ID'], run_attempt=os.environ['GITHUB_RUN_ATTEMPT'],
                    width=request['width'], height=request['height'], samples=request['samples'])
                if white_summary is not None:
                    receipt.setdefault('currency_display_wipe_files', []).append(white_summary)
                if title and title.get("visible"):
                    title_path = (output / title["file"]).resolve()
                    if not title_path.is_relative_to(output):
                        raise ValueError("Title overlay path leaves this job")
                    title_info = png_info(title_path)
                    if (title_info["width"], title_info["height"], title_info["channels"]) != (request["width"], request["height"], 4):
                        raise ValueError("Title overlay is not a matching transparent RGBA image")
                    title_output_sha = ((record.get('caption_overlay') or {}).get('input_sha256')
                                        if plan.get('character_activation') else info['sha256'])
                    if title_output_sha is None:
                        title_output_sha = info['sha256']
                    if title_info["sha256"] != title["sha256"] or title["final_png_sha256"] != title_output_sha:
                        raise ValueError("Native title overlay or composited frame identity changed")
                    existing = {value["file"] for value in receipt.get("title_overlay_files", [])}
                    if title["file"] not in existing:
                        receipt.setdefault("title_overlay_files", []).append({"file": title["file"], **title_info,
                            "module_sha256": title["module_sha256"], "font_sha256": title["font_sha256"],
                            "render_seconds": title["render_seconds"], "provenance": title["provenance"]})
                occlusion = record.get("title_occlusion")
                if occlusion and occlusion.get("enabled"):
                    separate_fx = bool(currency_record and currency_record['capture']['enabled'])
                    if (occlusion.get("source_plan_id") != plan["plan_id"] or occlusion.get("source_commit") != plan["git_sha"] or
                            occlusion.get("run_id") != os.environ.get("GITHUB_RUN_ID") or
                            occlusion.get("run_attempt") != os.environ.get("GITHUB_RUN_ATTEMPT") or
                            occlusion.get("frame_zero_based") != frame or occlusion.get("samples") != request["samples"] or
                            occlusion.get("object_index") != 1901 or
                            occlusion.get("additional_scene_renders") != (1 if separate_fx else 0)):
                        raise ValueError("Native title mask has inconsistent frame/source/pass quality")
                    if separate_fx:
                        captured_proof = currency_record['capture']['title_occlusion_setup']
                        if (any(occlusion.get(key) != value for key, value in captured_proof.items() if key != 'status')
                                or occlusion.get('provenance') != currency_fx.MASK_PROVENANCE
                                or occlusion.get('sha256') != captured_proof['mask_sha256_at_capture']
                                or occlusion.get('status') != 'SEPARATE_FX_NATIVE_MASK_BOUND_TO_MAIN_BEAUTY_NOT_VISUAL_PASS'):
                            raise ValueError('Finished title mask is not the exact separately captured native FX coverage')
                    elif (occlusion.get("mask_kind") != "CRYPTOMATTE_OBJECT_COVERAGE" or
                            occlusion.get("provenance") != "OWN_NATIVE_CRYPTOMATTE_OBJECT_COVERAGE_FROM_SAME_GITHUB_BEAUTY_RENDER" or
                            occlusion.get("producer", {}).get("module") != "car_references.infra.money_occlusion" or
                            occlusion.get("producer", {}).get("module_sha256") != digest(ROOT / "car_references/infra/money_occlusion.py") or
                            set(occlusion.get("crypto_selected_ids", {})) != set(occlusion["object_names"]) or
                            not occlusion.get("crypto_accurate") or occlusion.get("crypto_depth") != 16):
                        raise ValueError("Native title mask changed its reviewed Cryptomatte producer or exact note selection")
                    mask_path = (output / occlusion["file"]).resolve()
                    if not mask_path.is_relative_to(output / "receipts" / "title_occlusion"):
                        raise ValueError("Native title mask leaves its evidence directory")
                    mask_info = png_info(mask_path)
                    if (mask_info["width"], mask_info["height"], mask_info["channels"]) != (
                            request["width"], request["height"], 3) or mask_info["sha256"] != occlusion["sha256"]:
                        raise ValueError("Native title mask PNG identity or shape changed")
                    if (not title or not title.get("visible") or title.get("occlusion_mask") != occlusion or
                            title.get("alpha_rule") != "title_alpha * (1 - native_cryptomatte_object_coverage)"):
                        raise ValueError("Finished title is not linked to its declared native occlusion mask")
                    white_finish = record.get('currency_display_wipe_finishing') or {}
                    if white_finish.get('applied'):
                        currency_white.validate_mask_chain(white_finish, record['currency_display_wipe_native'],
                            occlusion, title.get('raw_beauty_sha256'))
                    elif occlusion["native_beauty_sha256"] != title.get("raw_beauty_sha256"):
                        raise ValueError("Finished title is not linked to its original native beauty")
                    receipt.setdefault("title_occlusion_files", []).append({"frame_zero_based": frame,
                        "file": occlusion["file"], **mask_info, "object_index": occlusion["object_index"],
                        "object_count": len(occlusion["object_names"]), "native_beauty_sha256": occlusion["native_beauty_sha256"],
                        "nonzero_pixels": occlusion["nonzero_pixels"],
                        "partial_coverage_pixels": occlusion["partial_coverage_pixels"],
                        "title_bounds_nonzero_pixels": occlusion["title_bounds_nonzero_pixels"],
                        "color_management": occlusion["color_management"], "provenance": occlusion["provenance"],
                        "mask_kind": occlusion["mask_kind"], "producer": occlusion["producer"]})
                auxiliary_records = [record["auxiliary"]] if record.get("auxiliary") else []
                transition = record.get("transition")
                transition_summary = None
                if transition:
                    if (transition.get("source_plan_id") != plan["plan_id"] or
                            transition.get("source_commit") != plan["git_sha"] or
                            transition.get("frame_zero_based") != frame or
                            transition.get("title_applied_in_components") is not False):
                        raise ValueError("Transition source/frame/title identity differs from this plan")
                    if transition.get("mixed_png_sha256_before_title") != (title or {}).get("raw_beauty_sha256"):
                        raise ValueError("Final title input is not the recorded native shot mixture")
                    recipe = transition["recipe"]
                    components = transition.get("components", [])
                    if recipe.get('method') == 'V01_S07_S08_NATIVE_UV_ONSET_DIAGNOSTIC_R18':
                        from car_references.infra.s07_uv_onset_diagnostic_r18 import validate_completed_component_contract
                        validate_completed_component_contract(transition,frame,request)
                        if transition.get('method_module_sha256') != plan['source_hashes']['car_references/infra/phone_road_uv_onset_r18.py']:
                            raise ValueError('UV finishing module differs from the immutable producer plan')
                        if frame == 141:
                            before_path=(output/transition['proof']['before_file']).resolve()
                            if (not before_path.is_relative_to(output/'receipts'/'transition_comparisons')
                                    or digest(before_path) != components[0]['sha256']):
                                raise ValueError('F141 before/native exact PNG identity bytes differ')
                    elif recipe.get('method') == 'V01_S07_S08_NATIVE_UV_TRANSITION_R21':
                        from car_references.infra.phone_road_transition_r21 import validate_completed_component_contract
                        validate_completed_component_contract(transition,frame)
                        if transition.get('method_module_sha256') != plan['source_hashes']['car_references/infra/phone_road_transition_r21.py']:
                            raise ValueError('Ordinary UV finishing module differs from its immutable producer plan')
                        if transition.get('proof', {}).get('shared_UV_field_module_sha256') != plan['source_hashes']['car_references/infra/phone_road_uv_onset_r18.py']:
                            raise ValueError('Ordinary UV field differs from its immutable producer plan')
                    elif [value.get("shot") for value in components] != [recipe["from_shot"], recipe["to_shot"]]:
                        raise ValueError("Native crossfade requires its two ordered shot components")
                    component_summaries = []
                    for component in components:
                        source = component.get("source", {})
                        if (source.get("plan_id") != plan["plan_id"] or source.get("git_sha") != plan["git_sha"] or
                                source.get("run_id") != os.environ.get("GITHUB_RUN_ID") or
                                source.get("run_attempt") != os.environ.get("GITHUB_RUN_ATTEMPT") or
                                source.get("builder_module") != plan["builder_module"] or
                                component.get("frame_zero_based") != frame or component.get("blender_frame") != frame or
                                component.get("title_composited") is not False):
                            raise ValueError("Native component was not produced by this frame/run/source")
                        if (component.get("width"), component.get("height"), component.get("samples"),
                                component.get("engine"), component.get("device"), component.get("fps")) != (
                                request["width"], request["height"], request["samples"], "CYCLES", "CPU", record["fps"]):
                            raise ValueError("Native transition component has mismatched quality")
                        component_path = (output / component["file"]).resolve()
                        if not component_path.is_relative_to(output / "receipts" / "transitions"):
                            raise ValueError("Native transition component path leaves the transition evidence directory")
                        component_info = png_info(component_path)
                        if (component_info["width"], component_info["height"], component_info["channels"]) != (
                                request["width"], request["height"], 3) or component_info["sha256"] != component["sha256"]:
                            raise ValueError("Native transition component image changed or has invalid dimensions")
                        component_summaries.append({"shot": component["shot"], "file": component["file"],
                                                    **component_info, "source": source,
                                                    "render_seconds": component["render_seconds"]})
                        if component.get("auxiliary"):
                            auxiliary_records.append(component["auxiliary"])
                    transition_summary = {"frame_zero_based": frame, "recipe": recipe,
                                          "components": component_summaries,
                                          "mixed_png_sha256_before_title": transition["mixed_png_sha256_before_title"],
                                          "composite_seconds": transition["composite_seconds"]}
                for auxiliary in {value["file"]: value for value in auxiliary_records}.values():
                    auxiliary_path = (output / auxiliary["file"]).resolve()
                    if not auxiliary_path.is_relative_to(output / "receipts" / "auxiliary"):
                        raise ValueError("Auxiliary receipt path leaves this job")
                    if (auxiliary.get("format") != "OPEN_EXR" or auxiliary.get("channel_type") != "FLOAT32" or
                            auxiliary.get("colorspace") != "Linear Rec.709" or
                            auxiliary.get("color_pipeline") != "SCENE_LINEAR_EXR_TO_EMISSION_ONE_MAIN_VIEW_TRANSFORM"):
                        raise ValueError("Phone material input is not the declared scene-linear float EXR")
                    auxiliary_info = exr_info(auxiliary_path)
                    if (auxiliary_info["width"], auxiliary_info["height"]) != (360, 640):
                        raise ValueError("Auxiliary dimensions differ from phone capture contract")
                    if (auxiliary_info["sha256"] != auxiliary["sha256"] or
                            auxiliary_info["sha256"] != auxiliary.get("packed_file_sha256")):
                        raise ValueError("Auxiliary image changed after packing")
                    if (auxiliary.get("frame_zero_based") != frame or auxiliary.get("samples") != request["samples"] or
                            auxiliary.get("source_plan_id") != plan["plan_id"] or auxiliary.get("source_commit") != plan["git_sha"] or
                            auxiliary.get("run_id") != os.environ.get("GITHUB_RUN_ID") or
                            auxiliary.get("run_attempt") != os.environ.get("GITHUB_RUN_ATTEMPT") or
                            auxiliary.get("decoded_finite_pixels") != 360*640):
                        raise ValueError("Auxiliary capture differs from its native frame or sample quality")
                    preview = auxiliary["preview"]
                    preview_path = (output / preview["file"]).resolve()
                    if not preview_path.is_relative_to(output / "receipts" / "auxiliary"):
                        raise ValueError("Auxiliary preview path leaves its evidence directory")
                    preview_info = png_info(preview_path)
                    if (preview_info["width"], preview_info["height"], preview_info["channels"]) != (360, 640, 3):
                        raise ValueError("Auxiliary PNG preview dimensions/channels are invalid")
                    if (preview_info["sha256"] != preview["sha256"] or preview.get("source_exr_sha256") != auxiliary_info["sha256"] or
                            preview.get("texture_input") is not False or preview.get("additional_scene_renders") != 0):
                        raise ValueError("Auxiliary preview is not linked to its original EXR or was used as a texture")
                    receipt.setdefault("auxiliary_files", []).append({"frame_zero_based": frame,
                        "file": auxiliary["file"], **auxiliary_info, "render_seconds": auxiliary["render_seconds"],
                        "component_shot": auxiliary.get("component_shot"),
                        "colorspace": auxiliary["colorspace"], "color_pipeline": auxiliary["color_pipeline"],
                        "packed_file_sha256": auxiliary["packed_file_sha256"],
                        "preview": {"file": preview["file"], **preview_info, "texture_input": False}})
                actor_receipt = record.get('builder_metadata', {}).get('character_production')
                caption_summary = None
                if plan.get('character_activation'):
                    from car_references.finishing.captions_v01 import verify_record as verify_dialogue
                    caption_summary = verify_dialogue(record.get('caption_overlay'), frame=frame,
                        stage=request['stage'], output=output, title_final_sha=title['final_png_sha256'],
                        final_sha=info['sha256'], png_inspector=png_info,
                        width=request['width'], height=request['height'], expected_occlusion=occlusion)
                    if caption_summary is not None:
                        receipt.setdefault('caption_overlay_files', []).append(caption_summary)
                    from car_references.infra.character_activation import verify_frame_actor_record
                    verify_frame_actor_record(actor_receipt, plan['character_activation'], frame)
                    for component in (record.get('transition') or {}).get('components', []):
                        verify_frame_actor_record(component.get('builder_metadata', {}).get('character_production'),
                                                  plan['character_activation'], frame)
                elif actor_receipt is not None or record.get('caption_overlay') is not None:
                    raise ValueError('Environment receipt unexpectedly contains production actors or dialogue')
                from car_references.infra.display_split_verification import verify_artifacts as verify_display_split
                split_summary = verify_display_split(record, output, plan=plan, frame=frame,
                    run_id=os.environ.get('GITHUB_RUN_ID'), run_attempt=os.environ.get('GITHUB_RUN_ATTEMPT'))
                if split_summary is not None:
                    receipt.setdefault('character_display_split_files', []).append(split_summary)
                # A frame enters the valid set only after all native inputs
                # and finishing evidence have passed identity/PNG checks.
                receipt["frames"].append({"frame_zero_based": frame, "file": path.name, **info,
                                          "render_seconds": record["render_seconds"], "samples": record["samples"],
                                          "fps": record["fps"], "shot": record["shot"],
                                          "character_production": actor_receipt,
                                          "character_display_split_native": split_summary,
                                          "actor_stage_processed": bool(actor_receipt),
                                          "actor_content_included": bool(actor_receipt and actor_receipt.get('actors')),
                                          "caption_overlay": caption_summary,
                                          "auxiliary_render_seconds": record.get("auxiliary_render_seconds", 0),
                                          "currency_fx_render_seconds": record.get("currency_fx_render_seconds", 0),
                                          "currency_fx_additional_scene_renders": record.get("currency_fx_additional_scene_renders", 0),
                                          "currency_fx": currency_summary,
                                          "title_overlay_render_seconds": record.get("title_overlay_render_seconds", 0),
                                          "title_composite_seconds": record.get("title_composite_seconds", 0),
                                          "title_occlusion_mask_sha256": occlusion.get("sha256") if occlusion else None,
                                          "transition_composite_seconds": record.get("transition_composite_seconds", 0),
                                          "transition": transition_summary,
                                          "raw_beauty_sha256": record.get("title_overlay", {}).get("raw_beauty_sha256")})
            except Exception as error:
                receipt.setdefault("invalid_frames", []).append({"frame_zero_based": frame, "error": repr(error)})
        for path in sorted((output / "scenes").glob("*.blend")):
            receipt["scene_files"].append({"file": path.name, "bytes": path.stat().st_size, "sha256": digest(path)})
        receipt["scene_resource_files"] = [
            {"file": path.relative_to(output / "scenes").as_posix(),
             "bytes": path.stat().st_size, "sha256": digest(path)}
            for path in sorted((output / "scenes" / "volumes").glob("*.vdb"))
        ]
        receipt["missing_frames"] = sorted(set(job["frames"]) - {f["frame_zero_based"] for f in receipt["frames"]})
        native_records = list(frame_records.values())
        native_records += [component for value in frame_records.values()
                           for component in (value.get("transition") or {}).get("components", [])]
        scene_proofs = list({value["scene_snapshot"]["file"]: value["scene_snapshot"]
                             for value in native_records if value.get("scene_snapshot")}.values())
        saved_by_name = {value["file"]: value for value in receipt["scene_files"]}
        valid_scenes = bool(scene_proofs) and all(
            proof["file"] in saved_by_name and proof["sha256"] == saved_by_name[proof["file"]]["sha256"]
            for proof in scene_proofs
        )
        resources_by_name = {value["file"]: value for value in receipt["scene_resource_files"]}
        valid_scenes = valid_scenes and all(
            sidecar["file"] in resources_by_name and
            sidecar["sha256"] == resources_by_name[sidecar["file"]]["sha256"]
            for proof in scene_proofs for sidecar in proof.get("bundled_volume_sidecars", [])
        )
        if request["save_blend"] and not valid_scenes:
            receipt["scene_error"] = "Requested packed/reopened scene or bundled sidecar proof is missing or has changed"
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
