"""One native 2D comparison sheet; standalone and candidate-only.

GitHub's existing Python/bpy environment:
  python identity_preview.py --repo . --output identity-preview-output --render
Local geometry only:
  blender -b --factory-startup --python identity_preview.py -- --repo REPO \
      --output SCRATCH --check-only

Without --render this constructs/checks geometry and writes JSON only. There
is no Uphill scene import, asset fetch, reference image, action dispatch, or
animation loop. All source candidates remain unchanged.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import importlib.util
import json
import math
import os
import subprocess
import sys

W, H = 540, 960                  # meshink's actual drawing convention
REFERENCE_WIDTH = 100.0          # one normalized unit = 200 output pixels
COLS, ROWS = (16, 188, 360), (54, 355, 656)
PANEL_W, PANEL_H = 164, 292


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', type=Path, default=Path.cwd())
    ap.add_argument('--output', type=Path, default=Path('identity-preview-output'))
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--render', action='store_true')
    mode.add_argument('--check-only', action='store_true')
    argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    args = ap.parse_args(argv)
    if args.render and os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Native preview renders run on GitHub Actions only')
    repo, output = args.repo.resolve(), args.output.resolve()
    candidates = repo / 'production/pending_uphill_actor'
    sources = {
        'identity': candidates / 'uphill_identity_drawings_candidate.py',
        'soot': candidates / 'uphill_soot_material.py',
        'passenger': candidates / 'uphill_passenger_candidate.py',
        'ink': repo / 'ink.py', 'meshink': repo / 'stage/meshink.py',
        'preview': Path(__file__).resolve(),
    }
    for path in sources.values():
        if not path.is_file():
            raise FileNotFoundError(path)
        compile(path.read_text(), str(path), 'exec')
    output.mkdir(parents=True, exist_ok=True)
    os.chdir(repo)
    sys.path[:0] = [str(repo / 'stage'), str(repo)]
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    import ink
    import meshink as m
    identity = load_module('preview_identity', sources['identity'])
    soot_material = load_module('preview_soot', sources['soot'])
    passenger = load_module('preview_passenger', sources['passenger'])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Independent native identity comparison'
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 8
    scene.cycles.seed = 0
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.max_bounces = 0       # flat emission artwork, no lit people
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.film_transparent = False
    scene.render.use_compositing = scene.render.use_sequencer = False
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'Medium High Contrast'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.frame_start = scene.frame_end = 1
    scene.frame_set(1)
    scene['status'] = 'CANDIDATE_VISUAL_REVIEW_PENDING'
    scene['scope'] = 'Independent authored native drawings; no film staging'
    scene['source_raster_used'] = False
    camera = bpy.data.objects.new('Preview.Camera', bpy.data.cameras.new('Preview.Camera'))
    scene.collection.objects.link(camera)
    camera.data.type = 'PERSP'
    camera.data.sensor_fit = 'VERTICAL'
    camera.data.sensor_height = camera.data.sensor_width = 36
    camera.data.lens = 50
    camera.data.clip_start, camera.data.clip_end = .1, 100
    camera.location = (0, 0, 0)       # identity transform; looking along -Z
    scene.camera = camera
    bpy.context.view_layer.update()
    m.camera(scene)
    records, labels = [], []

    def collection(name):
        c = bpy.data.collections.new(name)
        scene.collection.children.link(c)
        return c

    def finish_cel(cel):
        obj = cel.done(shadow=False)
        if obj is None or not len(obj.data.polygons):
            raise RuntimeError('Empty native drawing: ' + cel.name)
        # Cel's regular three visibility keys are unnecessary on a static sheet.
        obj.animation_data_clear()
        obj.hide_render = obj.hide_viewport = False
        obj['candidate_only'] = True
        return obj

    def label(group, text, x, y, size=8, bounds=None):
        font = bpy.data.curves.new(group.name + '.label', 'FONT')
        font.body = text
        font.align_x = font.align_y = 'CENTER'
        font.size = size * m.unit * 8
        font.extrude = font.bevel_depth = 0
        font.materials.append(m.material('363a3b'))
        obj = bpy.data.objects.new(group.name + '.' + text, font)
        group.objects.link(obj)
        obj.location = m.cast(x, y, 8)
        obj.rotation_euler = camera.rotation_euler
        labels.append((obj, bounds or (0, 0, W, H)))
        return obj

    def panel(col, row, title, subtitle):
        x, y = COLS[col], ROWS[row]
        group = collection('Preview.' + title)
        cel = m.Cel(1, title + '.panel', 25, group)
        ink.p(f'M{x} {y} L{x+PANEL_W} {y} {x+PANEL_W} {y+PANEL_H} {x} {y+PANEL_H}Z', 'c7ccca', .7, 'a2aaa8')
        finish_cel(cel)
        bounds = (x+3, y+3, x+PANEL_W-3, y+PANEL_H-3)
        label(group, title, x+PANEL_W/2, y+13, 9, bounds)
        label(group, subtitle, x+PANEL_W/2, y+27, 6, bounds)
        return group, x, y, bounds

    def draw(group, name, function, x, y, depth, bounds, frames, *fargs, **kwargs):
        cel = m.Cel(1, name, depth, group)
        ink.push(x, y, 0, REFERENCE_WIDTH)
        try:
            function(ink, *fargs, **kwargs)
        finally:
            ink.pop()
        obj = finish_cel(cel)
        if kwargs.get('soot'):
            soot_material.apply(obj)
        obj['source_frames'] = ','.join(map(str, frames))
        obj['drawing_function'] = function.__name__
        obj['normalized_unit_output_px'] = 2 * REFERENCE_WIDTH
        records.append(dict(object=obj.name, function=function.__name__, args=list(fargs),
                            kwargs=kwargs, source_frames=frames, bounds_half_px=list(bounds)))
        return obj

    layout = collection('Preview.Layout')
    cel = m.Cel(1, 'Neutral background', 30, layout)
    ink.p('M-20 -20 L560 -20 560 980 -20 980Z', 'e9ece9')
    finish_cel(cel)
    label(layout, 'UPHILL / IDENTITY DRAWING CANDIDATES', 270, 18, 12)
    label(layout, 'Equal scale: 1 unit = 200 px / native 2D / visual review pending', 270, 36, 7)

    # All seven bust studies use the same unit scale and neck registration.
    busts = [
        (0, 0, 'Pickup / clean', 'window_214 / glasses worn', identity.pickup_head,
         identity.pickup_outfit, 'window_214', dict(soot=False), dict(soot=False), [214, 231], True),
        (1, 0, 'Pickup / soot', 'F428 material state / glasses worn', identity.pickup_head,
         identity.pickup_outfit, 'window_214', dict(soot=True), dict(soot=True), [428], True),
        (2, 0, 'Pickup / uncovered', 'reply_454 / glasses separate', identity.pickup_head,
         identity.pickup_outfit, 'reply_454', dict(soot=True, uncovered=True), dict(soot=True), [454], False),
        (0, 1, 'Girl / speaking', 'speaking_246', identity.girl_head,
         identity.girl_outfit, 'speaking_246', {}, {}, [246], False),
        (1, 1, 'Girl / questioning', 'questioning_265', identity.girl_head,
         identity.girl_outfit, 'questioning_265', {}, {}, [265], False),
        (0, 2, 'Passenger / frontal', 'stern_100', passenger.passenger_head,
         passenger.passenger_outfit, 'stern_100', {}, {}, [100], False),
        (1, 2, 'Passenger / turned', 'listen_320', passenger.passenger_head,
         passenger.passenger_outfit, 'listen_320', {}, {}, [320], False),
    ]
    for col, row, title, sub, head, outfit, state, head_kw, cloth_kw, frames, worn in busts:
        group, x, y, bounds = panel(col, row, title, sub)
        origin = (x+PANEL_W/2, y+173)
        art_bounds = (x+5, y+38, x+PANEL_W-5, y+PANEL_H-8)
        draw(group, title+'.torso', outfit, *origin, 12, art_bounds, frames, part='torso', **cloth_kw)
        draw(group, title+'.head', head, *origin, 11, art_bounds, frames, state, **head_kw)
        if worn:
            draw(group, title+'.glasses', identity.pickup_glasses, *origin, 10, art_bounds, frames,
                 soot=cloth_kw['soot'], view='worn')

    group, x, y, bounds = panel(2, 1, 'Glasses / accessory', 'Independent objects; no transfer timing')
    label(group, 'Worn / soot', x+82, y+61, 7, bounds)
    draw(group, 'Glasses.worn', identity.pickup_glasses, x+82, y+142, 10,
         bounds, [428], soot=True, view='worn')
    label(group, 'Held / F454 grip registration', x+82, y+160, 6.5, bounds)
    draw(group, 'Glasses.held', identity.pickup_glasses, x+102, y+226, 10,
         bounds, [454], soot=True, view='held_454')

    group, x, y, bounds = panel(2, 2, 'Sleeves / separate', 'No new arm or hand poses')
    for offset, title, fn, kwargs, frames in [
        (72, 'Pickup / clean', identity.pickup_outfit, dict(soot=False), [214]),
        (128, 'Pickup / soot', identity.pickup_outfit, dict(soot=True), [428]),
        (184, 'Girl / blouse', identity.girl_outfit, {}, [246, 265]),
        (240, 'Passenger / polo', passenger.passenger_outfit, {}, [100, 320]),
    ]:
        draw(group, title+'.sleeve', fn, x+43, y+offset, 12, bounds, frames, part='sleeve', **kwargs)
        label(group, title, x+116, y+offset+17, 6.4, bounds)

    bpy.context.view_layer.update()

    def projected_bounds(obj):
        points = (v.co for v in obj.data.vertices) if obj.type == 'MESH' else map(Vector, obj.bound_box)
        uv = [world_to_camera_view(scene, camera, obj.matrix_world @ v) for v in points]
        if not uv or not all(math.isfinite(c) for p in uv for c in p):
            raise RuntimeError('Invalid geometry: '+obj.name)
        return (min(p.x*W for p in uv), min((1-p.y)*H for p in uv),
                max(p.x*W for p in uv), max((1-p.y)*H for p in uv))

    def check_bounds(obj, allowed):
        b = projected_bounds(obj)
        if b[0] < allowed[0]-.25 or b[1] < allowed[1]-.25 or b[2] > allowed[2]+.25 or b[3] > allowed[3]+.25:
            raise RuntimeError(f'Clipped/overlapping panel: {obj.name}: {b} outside {allowed}')
        return [round(2*v, 3) for v in b]

    for record in records:
        obj = bpy.data.objects[record['object']]
        record['projected_bounds_px'] = check_bounds(obj, record.pop('bounds_half_px'))
        record['vertices'], record['triangles'] = len(obj.data.vertices), len(obj.data.polygons)
        if obj.animation_data:
            raise RuntimeError('Unexpected animation: '+obj.name)
    for obj, bounds in labels:
        check_bounds(obj, bounds)
    if any(node.type == 'TEX_IMAGE' for mat in bpy.data.materials if mat.use_nodes for node in mat.node_tree.nodes):
        raise RuntimeError('Unexpected raster material')
    # Confirm the real camera, not just meshink.screen(), agrees with layout.
    calibration = []
    for x, y in ((0, 0), (270, 480), (540, 960)):
        uv = world_to_camera_view(scene, camera, m.cast(x, y, 10))
        error = math.hypot(uv.x*W-x, (1-uv.y)*H-y)*2
        calibration.append(error)
    if max(calibration) > .01:
        raise RuntimeError('meshink/camera calibration mismatch')

    try:
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        commit = None
    report = dict(status='CANDIDATE_VISUAL_REVIEW_PENDING', render_performed=False,
                  geometry_check='PASS', repo_head=commit, blender=bpy.app.version_string,
                  resolution=[1080, 1920], view_transform=scene.view_settings.view_transform,
                  look=scene.view_settings.look, normalized_unit_output_px=200,
                  camera_projection_error_px=max(calibration), source_raster_used=False,
                  native_objects=records, labels=len(labels),
                  source_sha256={k:sha(p) for k,p in sources.items()},
                  dependencies={name:importlib.metadata.version(name) for name in
                                ('numpy', 'cairocffi', 'shapely', 'mapbox-earcut')})
    if args.render:
        # Native objects open without executing Python; source texts stay editable.
        for key, path in sources.items():
            text = bpy.data.texts.new('SOURCE.'+key+'.py')
            text.write(path.read_text())
        bpy.data.texts.new('CANDIDATE_SCOPE.txt').write(
            'Independent normalized native drawing studies. No film pose, timing, '
            'contact, likeness, or release approval. Source pixels are not included.\n')
        scene.render.filepath = str(output / 'UPHILL_IDENTITY_PREVIEW.png')
        bpy.ops.file.pack_all()
        blend = output / 'UPHILL_IDENTITY_CANDIDATE.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True)
        bpy.ops.render.render(write_still=True)
        report['render_performed'] = True
        report['outputs'] = {p.name:sha(p) for p in (blend, Path(scene.render.filepath))}
    (output / 'IDENTITY_PREVIEW_CHECK.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(dict(status=report['status'], render_performed=report['render_performed'],
                          geometry_check='PASS', native_objects=len(records), output=str(output))))


if __name__ == '__main__':
    main()
