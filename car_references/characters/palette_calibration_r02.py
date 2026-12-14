"""Invert the current Blender display transform for native flat character ink.

AC showed that sRGB-decoding the observed palette and then applying AgX
changed both hue and skin luminance. This GitHub-only calibration evaluates
Blender's own image color transform on tiny synthetic color strips. It
does not render source pictures or alter the production scene/view/camera.
Temporary images/scenes/files are removed before packing the native scene.
The returned linear colors remain ordinary native emission materials.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import struct
import tempfile
import zlib

_CACHE = {}


def _png_rgb(path):
    """Read a noninterlaced RGB/RGBA PNG strip without creating a Blender image."""
    data = Path(path).read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Expected native PNG color calibration")
    offset, compressed = 8, bytearray()
    while offset < len(data):
        length = struct.unpack_from(">I", data, offset)[0]
        kind = data[offset+4:offset+8]
        payload = data[offset+8:offset+8+length]
        if kind == b"IHDR":
            width, height, bits, color, _, _, interlace = struct.unpack(">IIBBBBB", payload)
        elif kind == b"IDAT":
            compressed.extend(payload)
        offset += length + 12
    if height != 1 or bits not in (8, 16) or color not in (2, 6) or interlace:
        raise ValueError("Unsupported native calibration PNG format")
    channels = 3 if color == 2 else 4
    step = channels * (bits // 8)
    raw = zlib.decompress(compressed)
    mode, encoded = raw[0], raw[1:1+width*step]
    scanline = bytearray(len(encoded))
    for index, value in enumerate(encoded):
        left = scanline[index-step] if index >= step else 0
        # This strip has exactly one scanline, so up/upper-left are zero.
        predictor = 0 if mode in (0, 2) else left if mode in (1, 4) else left // 2
        if mode not in range(5):
            raise ValueError("Unknown PNG scanline filter")
        scanline[index] = (value + predictor) & 255
    values = list(scanline) if bits == 8 else struct.unpack(">" + "H" * (width*channels), scanline)
    maximum = 255.0 if bits == 8 else 65535.0
    return [tuple(values[i*channels+j]/maximum for j in range(3)) for i in range(width)]


def calibrate_palette(scene, palette):
    """Return linear emission colors and a numeric display-roundtrip receipt."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Palette calibration runs in GitHub Blender only")
    import bpy
    from mathutils import Matrix, Vector
    if scene.view_settings.use_curve_mapping:
        raise ValueError("Custom view curves need an explicit calibration contract")
    actual_exposure = float(scene.view_settings.exposure)
    view = {"view_transform": scene.view_settings.view_transform,
            "look": scene.view_settings.look, "exposure": 0.0,
            "gamma": scene.view_settings.gamma,
            "display_device": scene.display_settings.display_device}
    signature = hashlib.sha256(json.dumps({"view": view, "palette": palette},
                                         sort_keys=True).encode()).hexdigest()
    if signature in _CACHE:
        colors, cached_receipt = _CACHE[signature]
        return colors, dict(cached_receipt, production_scene_exposure_retained=actual_exposure)
    names = sorted(palette)
    target = {name: tuple(int(palette[name][i:i+2],16)/255.0 for i in (0,2,4)) for name in names}
    linear = {name: [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4
                     for v in target[name]] for name in names}
    calibration_scene = bpy.data.scenes.new("CAR temporary palette calibration")
    calibration_scene.display_settings.display_device = view["display_device"]
    for key in ("view_transform", "look", "exposure", "gamma"):
        setattr(calibration_scene.view_settings, key, view[key])
    calibration_scene.render.image_settings.file_format = "PNG"
    calibration_scene.render.image_settings.color_mode = "RGBA"
    calibration_scene.render.image_settings.color_depth = "16"
    evaluations = 0
    try:
        with tempfile.TemporaryDirectory(prefix="car_character_palette_") as directory:
            path = str(Path(directory)/"colour_strip.png")

            def evaluate(colors):
                nonlocal evaluations
                image = bpy.data.images.new("CAR temporary numeric colour strip",
                                            width=len(colors), height=1,
                                            alpha=True, float_buffer=True)
                try:
                    image.colorspace_settings.name = "Linear Rec.709"
                    image.pixels.foreach_set([component for color in colors for component in (*color, 1.0)])
                    image.update()
                    image.save_render(path, scene=calibration_scene)
                    evaluations += 1
                    return _png_rgb(path)
                finally:
                    bpy.data.images.remove(image)

            for iteration in range(14):
                samples, deltas = [], {}
                for name in names:
                    color = linear[name]
                    samples.append(color[:])
                    deltas[name] = [max(.0004, abs(v)*.035) for v in color]
                    for axis in range(3):
                        changed = color[:]
                        changed[axis] += deltas[name][axis]
                        samples.append(changed)
                output = evaluate(samples)
                worst = 0.0
                for index, name in enumerate(names):
                    base = output[index*4]
                    error = Vector([target[name][axis]-base[axis] for axis in range(3)])
                    worst = max(worst, max(abs(v) for v in error))
                    if max(abs(v) for v in error) < 0.4/255.0:
                        continue
                    jacobian = Matrix([[ (output[index*4+axis+1][channel]-base[channel])/deltas[name][axis]
                                         for axis in range(3)] for channel in range(3)])
                    if abs(jacobian.determinant()) < 1e-10:
                        for axis in range(3):
                            jacobian[axis][axis] += .001
                    delta = jacobian.inverted() @ error
                    for axis in range(3):
                        bound = max(.01, .8*linear[name][axis])
                        step = min(bound, max(-bound, float(delta[axis])))
                        linear[name][axis] = min(16.0, max(0.0, linear[name][axis]+step))
                if worst < 0.4/255.0:
                    break
            final = evaluate([linear[name] for name in names])
    finally:
        bpy.data.scenes.remove(calibration_scene)
    if not all(math.isfinite(v) for row in linear.values() for v in row):
        raise ValueError("Non-finite calibrated character material")
    colors = {name: tuple(linear[name]) for name in names}
    rows = {name: {"target_srgb": list(target[name]), "linear_emission": list(colors[name]),
                   "display_roundtrip_srgb": list(final[index]),
                   "max_channel_error_8bit": 255.0*max(abs(final[index][axis]-target[name][axis]) for axis in range(3))}
            for index,name in enumerate(names)}
    receipt = {"schema": "CAR_CHARACTER_DISPLAY_CALIBRATION_R02",
               "signature": signature, "view": view, "colors": rows,
               "numeric_strip_evaluations": evaluations,
               "source_or_generated_picture_used": False,
               "temporary_native_buffers_removed": True,
               "production_scene_view_unchanged": True,
               "calibration_exposure_baseline": 0.0,
               "production_scene_exposure_retained": actual_exposure,
               "scene_flash_and_fade_not_cancelled": True,
               "native_visual_pass": False,
               "status": "NUMERIC_DISPLAY_ROUNDTRIP_NATIVE_IMAGE_REVIEW_STILL_REQUIRED"}
    _CACHE[signature] = colors, receipt
    return colors, receipt
