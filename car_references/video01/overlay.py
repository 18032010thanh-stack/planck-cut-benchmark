"""Render the sharp reference-style title as native transparent Blender art.

The title is rendered in Standard/sRGB and composited over the already
display-transformed production beauty. This module never reads reference pixels.
"""
from __future__ import annotations

import hashlib
import math
import os
from pathlib import Path
import time

import bpy
from . import title_letterforms_r14 as letterforms

REPOSITORY = Path(__file__).resolve().parents[2]
FONT_PATH = REPOSITORY / "shared/fonts/LuckiestGuy-Regular.ttf"
TITLE_BOUNDS = (0.130, 0.147, 0.871, 0.194)  # u_min, v_min, u_max, v_max
TITLE_SAMPLES = 32


def _sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def producer_identity() -> dict:
    if not FONT_PATH.is_file():
        raise FileNotFoundError(FONT_PATH)
    return {"module": "car_references/video01/overlay.py", "module_sha256": _sha(Path(__file__)),
            "font": "shared/fonts/LuckiestGuy-Regular.ttf", "font_sha256": _sha(FONT_PATH),
            "font_role": "Fallback for other titles; V01 literal uses authored semantic vector glyphs",
            "authored_letterforms": letterforms.identity(),
            "title_bounds_uv": list(TITLE_BOUNDS), "radius_pixels_at_1080": 14,
            "title_samples": TITLE_SAMPLES, "color_transform": "Standard", "display_device": "sRGB"}


def _flat_material(name: str, color: tuple[float, float, float]):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (*color, 1)
    emission.inputs["Strength"].default_value = 1
    output = nodes.new("ShaderNodeOutputMaterial")
    links.new(emission.outputs[0], output.inputs["Surface"])
    return material


def render_title_overlay(text: str, width: int, height: int, destination: Path, threads: int = 4) -> dict:
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Native overlay rendering is restricted to GitHub Actions")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Visible title requires nonempty text")
    identity = producer_identity()
    start = time.monotonic()
    main_scene = bpy.context.scene
    overlay = bpy.data.scenes.new("V01_SHARP_TITLE_NATIVE_OVERLAY")
    owned_objects, owned_meshes, owned_curves, owned_materials = [], [], [], []
    camera_data = None
    validation_image = None
    destination = Path(destination).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        overlay.render.engine = "CYCLES"
        overlay.cycles.device = "CPU"
        overlay.cycles.samples = TITLE_SAMPLES
        overlay.cycles.use_denoising = False
        overlay.cycles.max_bounces = 1
        overlay.render.threads_mode = "FIXED"
        overlay.render.threads = threads
        overlay.render.resolution_x, overlay.render.resolution_y = width, height
        overlay.render.resolution_percentage = 100
        overlay.render.pixel_aspect_x = overlay.render.pixel_aspect_y = 1
        overlay.render.film_transparent = True
        overlay.render.use_motion_blur = False
        overlay.render.use_compositing = False
        overlay.render.image_settings.file_format = "PNG"
        overlay.render.image_settings.color_mode = "RGBA"
        overlay.render.image_settings.color_depth = "8"
        overlay.render.filepath = str(destination)
        overlay.use_nodes = False
        overlay.display_settings.display_device = "sRGB"
        overlay.view_settings.view_transform = "Standard"
        overlay.view_settings.look = "None"
        overlay.view_settings.exposure = 0
        overlay.view_settings.gamma = 1

        camera_data = bpy.data.cameras.new("V01 title orthographic camera")
        camera_data.type = "ORTHO"
        camera_data.sensor_fit = "HORIZONTAL"
        camera_data.ortho_scale = float(width)
        camera_data.dof.use_dof = False
        camera = bpy.data.objects.new(camera_data.name, camera_data)
        overlay.collection.objects.link(camera)
        owned_objects.append(camera)
        camera.location = (0, 0, 5)
        overlay.camera = camera

        u0, v0, u1, v1 = TITLE_BOUNDS
        x0, x1 = (u0-.5)*width, (u1-.5)*width
        y0, y1 = (.5-v1)*height, (.5-v0)*height
        radius = 14*width/1080
        radius = min(radius, (x1-x0)/2, (y1-y0)/2)
        vertices = []
        for cx, cy, first in ((x1-radius, y1-radius, 0), (x0+radius, y1-radius, 90),
                              (x0+radius, y0+radius, 180), (x1-radius, y0+radius, 270)):
            for step in range(13):
                angle = math.radians(first+90*step/12)
                vertices.append((cx+radius*math.cos(angle), cy+radius*math.sin(angle), 0))
        mesh = bpy.data.meshes.new("V01 exact rounded yellow title rectangle")
        mesh.from_pydata(vertices, [], [tuple(range(len(vertices)))])
        mesh.update()
        owned_meshes.append(mesh)
        yellow = _flat_material("V01 title exact sRGB yellow", (1, 1, 0))
        black = _flat_material("V01 title opaque black ink", (0, 0, 0))
        owned_materials.extend([yellow, black])
        mesh.materials.append(yellow)
        rectangle = bpy.data.objects.new(mesh.name, mesh)
        overlay.collection.objects.link(rectangle)
        owned_objects.append(rectangle)

        pixel_scale = width/1080
        if text == letterforms.TEXT:
            glyph_objects, glyph_curves, lettering_proof = letterforms.build_letterforms(
                overlay, black, width, height)
            owned_objects.extend(glyph_objects)
            owned_curves.extend(glyph_curves)
        else:
            font = bpy.data.fonts.load(str(FONT_PATH), check_existing=True)
            curve = bpy.data.curves.new("V01 native title lettering", "FONT")
            owned_curves.append(curve)
            curve.body = text
            curve.font = font
            curve.size = 1
            curve.align_x = "CENTER"
            curve.align_y = "CENTER"
            curve.extrude = 0
            curve.bevel_depth = 0
            curve.resolution_u = 12
            curve.materials.append(black)
            letters = bpy.data.objects.new(curve.name, curve)
            overlay.collection.objects.link(letters)
            owned_objects.append(letters)
            overlay.view_layers[0].update()
            minimum_x = min(p[0] for p in letters.bound_box)
            maximum_x = max(p[0] for p in letters.bound_box)
            minimum_y = min(p[1] for p in letters.bound_box)
            maximum_y = max(p[1] for p in letters.bound_box)
            if maximum_x <= minimum_x or maximum_y <= minimum_y:
                raise RuntimeError("Native font produced no measurable title geometry")
            pixel_scale = width/1080
            # F131 black lettering bbox is 157..922 by292..359 at1080x1920.
            # R03 had the correct width but only48px ink height. The source uses
            # taller lettering; fit both measured axes rather than undersizing Y
            # to the unmodified font's advance width.
            # C82/114/438/483 native ink bbox159..920,291..361 versus
            # reference157..922,292..359: widen4px, shorten3px and center.5px up.
            # This adjusts native font geometry; no source raster enters render.
            scale_x=(x1-x0-32*pixel_scale)/(maximum_x-minimum_x)
            scale_y=69*pixel_scale/(maximum_y-minimum_y)
            letters.scale=(scale_x,scale_y,1)
            letters.location=((x0+x1)/2-scale_x*(minimum_x+maximum_x)/2,
                              height*.5-325.5*height/1920-scale_y*(minimum_y+maximum_y)/2,.02)
            overlay.view_layers[0].update()
            lettering_proof = {'method': 'LICENSED_NATIVE_FONT_FALLBACK', 'font_sha256': identity['font_sha256']}
        render_start = time.monotonic()
        bpy.ops.render.render(write_still=True, scene=overlay.name)
        render_seconds = time.monotonic()-render_start
        if not destination.is_file() or not destination.stat().st_size:
            raise RuntimeError("Native title render did not produce its PNG")
        validation_image = bpy.data.images.load(str(destination), check_existing=False)
        if tuple(validation_image.size) != (width, height):
            raise RuntimeError("Native title PNG has incorrect dimensions")
        corner_alpha = float(validation_image.pixels[3])
        # The central left padding is fully inside the yellow shape and
        # outside the uniformly scaled lettering, including at half size.
        sample_x = min(width-1, max(0, round(u0*width+7*pixel_scale)))
        sample_v = (v0+v1)*height/2
        sample_y = min(height-1, max(0, height-1-round(sample_v)))
        index = 4*(sample_y*width+sample_x)
        yellow_sample = [float(validation_image.pixels[index+i]) for i in range(4)]
        if corner_alpha > .001 or not (yellow_sample[0] > .97 and yellow_sample[1] > .97
                                      and yellow_sample[2] < .03 and yellow_sample[3] > .97):
            raise RuntimeError("Title transparency or Standard yellow sample failed native render verification")
        return {**identity, "text": text, "width": width, "height": height,
                "lettering": lettering_proof,
                "sha256": _sha(destination), "bytes": destination.stat().st_size,
                "engine": "CYCLES", "device": "CPU", "blender_version": bpy.app.version_string,
                "render_seconds": round(render_seconds, 3), "total_seconds": round(time.monotonic()-start, 3),
                "corner_alpha": corner_alpha, "yellow_sample_linear_rgba": yellow_sample,
                "provenance": "NATIVE_BLENDER_SEMANTIC_CURVES_OR_LICENSED_FONT_AND_MESH_NO_REFERENCE_PIXELS"}
    finally:
        if bpy.context.window and bpy.context.window.scene == overlay:
            bpy.context.window.scene = main_scene
        if validation_image is not None:
            bpy.data.images.remove(validation_image)
        for ob in owned_objects:
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.scenes.remove(overlay)
        for data in owned_meshes:
            if data.users == 0:
                bpy.data.meshes.remove(data)
        for data in owned_curves:
            if data.users == 0:
                bpy.data.curves.remove(data)
        if camera_data is not None and camera_data.users == 0:
            bpy.data.cameras.remove(camera_data)
        for material in owned_materials:
            if material.users == 0:
                bpy.data.materials.remove(material)
