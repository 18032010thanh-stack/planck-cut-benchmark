"""V01 visually read dialogue, rendered as native Blender font curves.

No source pixels or private source media are read. The source font family is
unknown; the bundled SIL-OFL Car Reference UI Bold (Montserrat derivative)
is the declared approximation. Reuses the existing non-overlapping outlines.
Audio has not been heard by this executor. These are visible captions only.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
FONT = ROOT / 'car_references/assets/derived_ui/CarReferenceUI-Bold.ttf'
FONT_SHA = '143385ffb6b84e09b39bc0c20ea9232d9ce10b105c8b802e0f30f4fb11e18747'
REGISTRY = ROOT / 'car_references/spec/VIDEO_01_AUDIO_CAPTION_REGISTRY.json'
REFERENCE_SHA = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
STAGES = frozenset({'actor_canary', 'actor_motion', 'final'})
PROVENANCE = 'NATIVE_BLENDER_LICENSED_FONT_CURVES_NO_REFERENCE_PIXELS'
# Inclusive source-frame intervals, directly inspected at adjacent boundaries.
# C09 first becomes visibly readable in part at395.393/394 are occluded; the
# hidden source edit onset is unknown. Do not claim395 is its hidden edit point.
CUES = (
    ('C01', 0, 10, 'Alright!'),
    ('C02', 11, 22, 'this is the'),
    ('C03', 23, 38, 'perfect spot'),
    ('C04', 39, 55, 'I\u2019m just going to take'),
    ('C05', 56, 73, 'some pictures'),
    ('C06', 74, 81, 'and'),
    ('C07', 82, 92, 'sell this'),
    ('C08', 93, 102, 'bad boy'),
    ('C09', 395, 415, 'yooooo!'),
    ('C10', 416, 444, 'gang just blessed me'),
    ('C11', 445, 469, 'with the whip!'),
    ('C12', 478, 493, 'peace out!'),
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def cue_for_frame(frame):
    if type(frame) is not int or not 0 <= frame < 623:
        raise ValueError('V01 captions require an integer source frame0..622')
    for identifier, first, last, text in CUES:
        if first <= frame <= last:
            return {'id': identifier, 'first_frame': first, 'last_frame': last,
                    'text': text, 'evidence': 'DIRECT_VISUAL_READING_NOT_HEARD_TRANSCRIPT',
                    'onset_status': ('FIRST_PARTIAL_VISIBLE_FRAME_HIDDEN_EDIT_ONSET_UNKNOWN'
                                     if identifier == 'C09' else 'ADJACENT_SOURCE_FRAMES_INSPECTED')}
    return None


def identity():
    if sha(FONT) != FONT_SHA:
        raise ValueError('Licensed caption font bytes differ')
    registry = json.loads(REGISTRY.read_text())
    if registry.get('source', {}).get('source_video_sha256') != REFERENCE_SHA:
        raise ValueError('Visible caption registry belongs to another source')
    observed = {row['id']: row for row in registry['visible_captions']}
    for identifier, first, last, text in CUES:
        row = observed[identifier]
        if (row['production_visible_interval_inclusive'] != [first, last]
                or row['visible_text'] != text):
            raise ValueError('Native caption differs from the visually reviewed registry')
    return {'module': 'car_references/finishing/captions_v01.py',
            'module_sha256': sha(__file__), 'font': str(FONT.relative_to(ROOT)),
            'registry': str(REGISTRY.relative_to(ROOT)), 'registry_sha256': sha(REGISTRY),
            'source_reference_sha256': REFERENCE_SHA,
            'font_sha256': FONT_SHA, 'font_license': 'SIL-OFL-1.1',
            'font_notice': 'car_references/assets/derived_ui/NOTICE.md',
            'font_family_status': 'LICENSED_APPROXIMATION_SOURCE_FAMILY_UNIDENTIFIED',
            'cue_table_sha256': hashlib.sha256(json.dumps(CUES, ensure_ascii=False,
                separators=(',', ':')).encode()).hexdigest(),
            'provenance': PROVENANCE, 'source_pixels_used': False,
            'audio_listened': False}


def render_overlay(text, width, height, destination, threads=4):
    """Render a sharp transparent caption; truthful Cloud or GitHub provenance."""
    import bpy
    if text not in {row[3] for row in CUES}:
        raise ValueError('Caption must come from the visually read cue table')
    if width * 16 != height * 9 or width < 360:
        raise ValueError('Caption raster must be native9:16 at least360px wide')
    proof = identity(); start = time.monotonic()
    destination = Path(destination).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    main_scene = bpy.context.scene
    scene = bpy.data.scenes.new('V01_NATIVE_DIALOGUE_CAPTION')
    objects, curves, materials = [], [], []
    camera_data = None
    try:
        scene.render.engine = 'CYCLES'
        scene.cycles.device = 'CPU'; scene.cycles.samples = 32
        scene.cycles.use_denoising = False; scene.cycles.max_bounces = 1
        scene.render.threads_mode = 'FIXED'; scene.render.threads = threads
        scene.render.resolution_x, scene.render.resolution_y = width, height
        scene.render.resolution_percentage = 100
        scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
        scene.render.film_transparent = True; scene.render.use_motion_blur = False
        scene.render.use_compositing = False; scene.use_nodes = False
        scene.render.image_settings.file_format = 'PNG'
        scene.render.image_settings.color_mode = 'RGBA'
        scene.render.image_settings.color_depth = '8'
        scene.render.filepath = str(destination)
        scene.display_settings.display_device = 'sRGB'
        scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'
        scene.view_settings.exposure = 0; scene.view_settings.gamma = 1
        camera_data = bpy.data.cameras.new('V01 caption orthographic camera')
        camera_data.type = 'ORTHO'; camera_data.sensor_fit = 'HORIZONTAL'
        camera_data.ortho_scale = width; camera_data.dof.use_dof = False
        camera = bpy.data.objects.new(camera_data.name, camera_data)
        scene.collection.objects.link(camera); objects.append(camera)
        camera.location = (0, 0, 5); scene.camera = camera
        for name, level in (('Caption black outline', 0.), ('Caption white ink', 1.)):
            material = bpy.data.materials.new(name); material.use_nodes = True
            nodes = material.node_tree.nodes; nodes.clear()
            emission = nodes.new('ShaderNodeEmission')
            emission.inputs['Color'].default_value = (level, level, level, 1)
            emission.inputs['Strength'].default_value = 1
            output = nodes.new('ShaderNodeOutputMaterial')
            material.node_tree.links.new(emission.outputs[0], output.inputs['Surface'])
            materials.append(material)
        font = bpy.data.fonts.load(str(FONT), check_existing=True)
        curve = bpy.data.curves.new('V01 licensed dialogue lettering', 'FONT')
        curves.append(curve); curve.body = 'Alright!'; curve.font = font
        curve.size = 1; curve.align_x = 'LEFT'; curve.align_y = 'BOTTOM_BASELINE'
        curve.resolution_u = 16; curve.extrude = 0; curve.bevel_depth = 0
        white = bpy.data.objects.new(curve.name, curve)
        scene.collection.objects.link(white); objects.append(white)
        curve.materials.append(materials[1]); scene.view_layers[0].update()
        bounds = list(white.bound_box)
        minx, maxx = min(p[0] for p in bounds), max(p[0] for p in bounds)
        miny, maxy = min(p[1] for p in bounds), max(p[1] for p in bounds)
        if maxx <= minx or maxy <= miny:
            raise RuntimeError('Caption font has no measurable native ink geometry')
        # F0 numeric white-ink bbox:443..633,1264..1311 at1080x1920.
        # One common font transform and baseline are used for every cue.
        px = width / 1080
        sx, sy = 191 * px / (maxx-minx), 48 * px / (maxy-miny)
        baseline = height*.5 - 1287.5*height/1920 - sy*(miny+maxy)/2
        curve.body = text; scene.view_layers[0].update()
        bbox = list(white.bound_box)
        centerx = (min(p[0] for p in bbox) + max(p[0] for p in bbox))/2
        white.scale = (sx, sy, 1); white.location = (-sx*centerx, baseline, .02)
        outline = curve.copy(); curves.append(outline)
        outline.name = 'V01 dialogue native expanded black outline'
        # FONT.offset can self-intersect on tight counters. A bounded ring of
        # unchanged native glyph copies gives a round outline without spikes.
        outline.offset = 0
        outline.materials.clear(); outline.materials.append(materials[0])
        for index in range(24):
            angle = 2*math.pi*index/24
            black = bpy.data.objects.new(outline.name+' '+str(index), outline)
            scene.collection.objects.link(black); objects.append(black)
            black.scale = white.scale
            black.location = (white.location.x+4*px*math.cos(angle), baseline+4*px*math.sin(angle), 0)
        scene.view_layers[0].update()
        bpy.ops.render.render(write_still=True, scene=scene.name)
        if not destination.is_file() or not destination.stat().st_size:
            raise RuntimeError('Native caption PNG was not produced')
        return {**proof, 'text': text, 'width': width, 'height': height,
                'sha256': sha(destination), 'bytes': destination.stat().st_size,
                'engine': 'CYCLES', 'samples': 32, 'device': 'CPU',
                'blender_version': bpy.app.version_string,
                'execution_environment': ('GITHUB_ACTIONS' if os.environ.get('GITHUB_ACTIONS') == 'true'
                                          else 'CLOUD_BLENDER'),
                'render_seconds': round(time.monotonic()-start, 3),
                'color_transform': 'Standard', 'display_device': 'sRGB',
                'outline_pixels_at1080': 4.0, 'common_scale_xy': [sx, sy],
                'baseline_pixels_from_top': height*.5-baseline,
                'visual_pass': False}
    finally:
        if bpy.context.window and bpy.context.window.scene == scene:
            bpy.context.window.scene = main_scene
        for obj in objects:
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.scenes.remove(scene)
        for curve in curves:
            if curve.users == 0:
                bpy.data.curves.remove(curve)
        if camera_data is not None and camera_data.users == 0:
            bpy.data.cameras.remove(camera_data)
        for material in materials:
            if material.users == 0:
                bpy.data.materials.remove(material)


def finish_frame(png, *, frame, stage, output, width, height, cache, occlusion=None, threads=4):
    """Composite only activated actor-stage captions, keeping every SHA link."""
    if stage not in STAGES:
        return None
    cue = cue_for_frame(frame)
    if cue is None:
        return None
    output, png = Path(output).resolve(), Path(png).resolve()
    if not png.is_relative_to(output):
        raise ValueError('Caption beauty is outside its job output')
    if 395 <= frame <= 400 and not (occlusion and occlusion.get('enabled')):
        raise ValueError('Money-transition caption requires the original native note coverage')
    key = hashlib.sha256(json.dumps([cue['text'], width, height, identity()],
                                    sort_keys=True).encode()).hexdigest()
    if key not in cache:
        overlay = output/'receipts'/'captions'/('caption_'+key[:20]+'.png')
        cache[key] = {**render_overlay(cue['text'], width, height, overlay, threads),
                      'file': str(overlay.relative_to(output))}
    proof = cache[key]; overlay = output/proof['file']
    if sha(overlay) != proof['sha256']:
        raise ValueError('Cached native caption changed')
    before = sha(png); start = time.monotonic()
    temporary = png.with_name(png.stem+'.caption-composite.png')
    command = ['ffmpeg', '-v', 'error', '-y', '-filter_complex_threads', '1',
               '-i', str(png), '-i', str(overlay)]
    graph = '[0:v][1:v]overlay=0:0:format=rgb:alpha=straight[finished]'
    mask_proof = None
    if occlusion and occlusion.get('enabled'):
        mask = (output/occlusion['file']).resolve()
        if not mask.is_relative_to(output/'receipts') or sha(mask) != occlusion['sha256']:
            raise ValueError('Caption occlusion must use the original immutable native note mask')
        command += ['-i', str(mask)]
        graph = ('[1:v]format=rgba,split[pixels][alpha_source];'
                 '[pixels]format=rgb24[rgb];[alpha_source]alphaextract[alpha];'
                 '[2:v]format=gbrp,extractplanes=r[bills];'
                 "[alpha][bills]blend=all_expr='A*(255-B)/255'[visible];"
                 '[rgb][visible]alphamerge[caption];'
                 '[0:v][caption]overlay=0:0:format=rgb:alpha=straight[finished]')
        mask_proof = {'file': occlusion['file'], 'sha256': occlusion['sha256'],
                      'frame_zero_based': frame, 'provenance': occlusion['provenance']}
    command += ['-filter_complex', graph, '-map', '[finished]', '-frames:v', '1',
                '-pix_fmt', 'rgb24', '-c:v', 'png', '-threads', '1', str(temporary)]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode or not temporary.is_file():
        raise RuntimeError('Native dialogue composition failed: '+result.stderr[-2000:])
    os.replace(temporary, png)
    return {'cue': cue, 'frame_zero_based': frame, 'stage': stage, 'overlay': proof,
            'input_sha256': before, 'final_png_sha256': sha(png),
            'occlusion_mask': mask_proof,
            'alpha_rule': ('native_caption_alpha * (1 - native_note_coverage)'
                           if mask_proof else 'native_caption_alpha'),
            'composite_seconds': round(time.monotonic()-start, 3),
            'status': 'NATIVE_DIALOGUE_COMPOSITED_NOT_VISUAL_OR_AUDIO_PASS'}


def verify_record(record, *, frame, stage, output, title_final_sha, final_sha, png_inspector,
                  width, height, expected_occlusion=None):
    expected = cue_for_frame(frame) if stage in STAGES else None
    if expected is None:
        if record is not None or title_final_sha != final_sha:
            raise ValueError('Unexpected caption or unbound post-title pixels')
        return None
    if not record or (record.get('cue') != expected or record.get('frame_zero_based') != frame
                      or record.get('stage') != stage or record.get('input_sha256') != title_final_sha
                      or record.get('final_png_sha256') != final_sha):
        raise ValueError('Caption timing, stage or final SHA chain differs')
    proof = record['overlay']; current = identity()
    if (any(proof.get(key) != value for key, value in current.items())
            or proof.get('text') != expected['text']
            or (proof.get('width'), proof.get('height')) != (width, height)
            or proof.get('engine') != 'CYCLES' or proof.get('samples') != 32):
        raise ValueError('Caption native source/font identity changed')
    path = (Path(output)/proof['file']).resolve()
    if not path.is_relative_to(Path(output).resolve()/'receipts'/'captions'):
        raise ValueError('Caption artifact leaves its evidence directory')
    info = png_inspector(path)
    if (info['sha256'] != proof['sha256'] or info['channels'] != 4
            or (info['width'], info['height']) != (proof['width'], proof['height'])
            or proof.get('execution_environment') != 'GITHUB_ACTIONS'):
        raise ValueError('Caption PNG shape, native provenance or exact bytes differ')
    mask = record.get('occlusion_mask')
    if 395 <= frame <= 400 and mask is None:
        raise ValueError('Money-transition caption has no native occlusion')
    if mask:
        mask_path = (Path(output)/mask['file']).resolve()
        if (not mask_path.is_relative_to(Path(output).resolve()/'receipts')
                or mask.get('frame_zero_based') != frame or sha(mask_path) != mask['sha256']
                or not expected_occlusion or not expected_occlusion.get('enabled')
                or mask['sha256'] != expected_occlusion.get('sha256')
                or mask['file'] != expected_occlusion.get('file')
                or mask['provenance'] != expected_occlusion.get('provenance')):
            raise ValueError('Caption note mask binding differs')
    return {'frame_zero_based': frame, 'cue_id': expected['id'], 'file': proof['file'],
            'sha256': proof['sha256'], 'module_sha256': current['module_sha256'],
            'input_sha256': title_final_sha, 'final_png_sha256': final_sha,
            'occlusion_mask_sha256': mask['sha256'] if mask else None}
