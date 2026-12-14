"""Single native driver/hand gallery, derived from identity_preview.py's backend.

GitHub only: python driver_hand_gallery.py --repo . --output gallery-output --render
Local: blender -b --python driver_hand_gallery.py -- --repo STAGED_REPO --check-only
No environment import, source pixels, action dispatcher or animation sequence.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import os
import subprocess
import sys

W, H = 540, 960
SCALE = 100.0                    # 1 normalized unit = 200 final output pixels
COLS, ROWS = (14, 188, 362), (54, 276, 498, 720)
PANEL_W, PANEL_H = 164, 212
REQUEST = 'production/pending_uphill_actor/driver_hand_gallery_request.json'
DRIVER = 'production/pending_uphill_actor/uphill-driver-identity/uphill_driver_candidate.py'
HANDS = 'production/pending_uphill_actor/u02-hand-art/candidate.py'
FACES = (('smile_001',1),('uneasy_066',66),('worried_144',144),
         ('xeyes_288',288),('effort_closed_360',360),('effort_open_370',370))
HAND_STATES = (('open_27',27),('spread_35',35),('fork_43',43),('curl_51',51),('open_56',56))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', type=Path, default=Path.cwd())
    ap.add_argument('--output', type=Path, default=Path('driver-hand-gallery-output'))
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--render', action='store_true')
    mode.add_argument('--check-only', action='store_true')
    argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    args = ap.parse_args(argv)
    if args.render and os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Native gallery renders run on GitHub Actions only')
    repo, output = args.repo.resolve(), args.output.resolve()
    request_path = repo / REQUEST
    request = json.loads(request_path.read_text())
    if (request['schema'] != 'uphill.driver-hand-gallery/v1'
            or request['resolution'] != [1080,1920] or request['samples'] != 8
            or request['panels'] != [state for state,_ in FACES+HAND_STATES]+['outfit_front']
            or request['color_management'] != {'view_transform':'AgX','look':'AgX - Medium Low Contrast'}):
        raise ValueError('Unexpected gallery request')
    sources = {}
    for relative, digest in request['source_sha256'].items():
        path = repo / relative
        if Path(relative).is_absolute() or '..' in Path(relative).parts or not path.is_file():
            raise ValueError('Invalid bound source path: '+relative)
        if sha(path) != digest:
            raise ValueError('Source hash mismatch: '+relative)
        if path.suffix == '.py':
            compile(path.read_text(), str(path), 'exec')
        sources[relative] = path
    if not {DRIVER,HANDS,'ink.py','stage/meshink.py'}.issubset(sources):
        raise ValueError('Missing required source bindings')
    output.mkdir(parents=True, exist_ok=True)
    os.chdir(repo)
    sys.path[:0] = [str(repo/'stage'), str(repo)]
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    import ink
    import meshink as m
    driver = load_module('gallery_driver', sources[DRIVER])
    hands = load_module('gallery_hands', sources[HANDS])
    if tuple(driver.STATES) != tuple(state for state,_ in FACES):
        raise ValueError('Driver state inventory changed')

    if any(name=='uphill' or name.startswith('uphill.') for name in sys.modules):
        raise RuntimeError('Environment import is outside this gallery')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = 'Independent driver and U02 hand gallery'
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 8
    scene.cycles.seed = 0
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.max_bounces = 0
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.film_transparent = False
    scene.render.use_compositing = scene.render.use_sequencer = False
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium Low Contrast'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.frame_start = scene.frame_end = 1
    scene.frame_set(1)
    scene['status'] = 'CANDIDATE_VISUAL_REVIEW_PENDING'
    scene['scope'] = 'Six faces, five hands, one outfit; no film integration'
    scene['source_raster_used'] = False
    camera = bpy.data.objects.new('Gallery.Camera', bpy.data.cameras.new('Gallery.Camera'))
    scene.collection.objects.link(camera)
    camera.data.type = 'PERSP'
    camera.data.sensor_fit = 'VERTICAL'
    camera.data.sensor_height = camera.data.sensor_width = 36
    camera.data.lens = 50
    camera.data.clip_start, camera.data.clip_end = .1, 100
    camera.location = (0,0,0)
    scene.camera = camera
    bpy.context.view_layer.update()
    m.camera(scene)
    records, labels = [], []

    def collection(name):
        group = bpy.data.collections.new(name)
        scene.collection.children.link(group)
        return group

    def finish(cel):
        obj = cel.done(shadow=False)
        if obj is None or not len(obj.data.polygons):
            raise RuntimeError('Empty native drawing: '+cel.name)
        obj.animation_data_clear()
        obj.hide_render = obj.hide_viewport = False
        obj['candidate_only'] = True
        return obj

    def label(group, text, x, y, size=8, bounds=(0,0,W,H)):
        font = bpy.data.curves.new(group.name+'.label', 'FONT')
        font.body = text
        font.align_x = font.align_y = 'CENTER'
        font.size = size*m.unit*8
        font.extrude = font.bevel_depth = 0
        font.materials.append(m.material('363a3b'))
        obj = bpy.data.objects.new(group.name+'.'+text, font)
        group.objects.link(obj)
        obj.location = m.cast(x,y,8)
        obj.rotation_euler = camera.rotation_euler
        labels.append((obj,bounds))

    def panel(index, title, state):
        col, row = index%3, index//3
        x, y = COLS[col], ROWS[row]
        group = collection('Gallery.'+state)
        cel = m.Cel(1,state+'.panel',25,group)
        ink.p(f'M{x} {y} L{x+PANEL_W} {y} {x+PANEL_W} {y+PANEL_H} {x} {y+PANEL_H}Z',
              'c7ccca',.7,'a2aaa8')
        finish(cel)
        bounds = (x+3,y+3,x+PANEL_W-3,y+PANEL_H-3)
        label(group,title,x+PANEL_W/2,y+13,9,bounds)
        label(group,state,x+PANEL_W/2,y+27,6.5,bounds)
        return group,x,y,(x+5,y+36,x+PANEL_W-5,y+PANEL_H-9)

    def draw(group, state, function, x, y, bounds, frames, *fargs, **kwargs):
        cel = m.Cel(1,state,12,group)
        ink.push(x,y,0,SCALE)
        try:
            function(ink,*fargs,**kwargs)
        finally:
            ink.pop()
        obj = finish(cel)
        obj['source_frames'] = ','.join(map(str,frames))
        obj['drawing_function'] = function.__name__
        obj['normalized_unit_output_px'] = 2*SCALE
        records.append({'state':state,'object':obj.name,'function':function.__name__,
                        'source_frames':frames,'bounds_half_px':bounds})

    layout = collection('Gallery.Layout')
    cel = m.Cel(1,'Neutral background',30,layout)
    ink.p('M-20 -20 L560 -20 560 980 -20 980Z','e9ece9')
    finish(cel)
    label(layout,'UPHILL / DRIVER + U02 HANDS',270,18,12)
    label(layout,'AgX / Medium Low Contrast / native 2D candidates',270,36,7)
    label(layout,'Observed keys only / no timing or contact approval',270,947,7)
    titles = ('Smile / F001','Uneasy / F066','Worried / F144',
              'X eyes / F288','Effort closed / F360','Effort open / F370')
    for index,((state,frame),title) in enumerate(zip(FACES,titles)):
        group,x,y,bounds = panel(index,title,state)
        draw(group,state,driver.driver_head,x+82,y+182,bounds,[frame],state)
    for offset,(state,frame) in enumerate(HAND_STATES):
        group,x,y,bounds = panel(6+offset,'Hand / F%03d'%frame,state)
        draw(group,state,getattr(hands,state),x+118,y+122,bounds,[frame])
    group,x,y,bounds = panel(11,'Red hoodie / front','outfit_front')
    draw(group,'outfit_front',driver.driver_outfit,x+82,y+65,bounds,
         [frame for _,frame in FACES],part='torso',view='front')
    bpy.context.view_layer.update()

    def bounds_of(obj):
        points = (v.co for v in obj.data.vertices) if obj.type=='MESH' else map(Vector,obj.bound_box)
        uv = [world_to_camera_view(scene,camera,obj.matrix_world@v) for v in points]
        if not uv or not all(math.isfinite(c) for point in uv for c in point):
            raise RuntimeError('Invalid native geometry: '+obj.name)
        return (min(v.x*W for v in uv),min((1-v.y)*H for v in uv),
                max(v.x*W for v in uv),max((1-v.y)*H for v in uv))

    def check_bounds(obj, allowed):
        b = bounds_of(obj)
        if b[0]<allowed[0]-.25 or b[1]<allowed[1]-.25 or b[2]>allowed[2]+.25 or b[3]>allowed[3]+.25:
            raise RuntimeError(f'Clipped panel: {obj.name}: {b} outside {allowed}')
        return [round(v*2,3) for v in b]

    for record in records:
        obj = bpy.data.objects[record['object']]
        record['bounds_px'] = check_bounds(obj,record.pop('bounds_half_px'))
        record['triangles'] = len(obj.data.polygons)
        if obj.animation_data:
            raise RuntimeError('Unexpected drawing animation')
    for obj,bounds in labels:
        check_bounds(obj,bounds)
    for action in list(bpy.data.actions):
        if not action.users:
            bpy.data.actions.remove(action)
    if len(records)!=12 or any(obj.animation_data for obj in scene.objects):
        raise RuntimeError('Unexpected gallery inventory or animation')
    if any(node.type=='TEX_IMAGE' for mat in bpy.data.materials if mat.use_nodes for node in mat.node_tree.nodes):
        raise RuntimeError('Unexpected raster material')
    errors=[]
    for x,y in ((0,0),(270,480),(540,960)):
        uv=world_to_camera_view(scene,camera,m.cast(x,y,10))
        errors.append(math.hypot(uv.x*W-x,(1-uv.y)*H-y)*2)
    if max(errors)>.01:
        raise RuntimeError('Preview camera calibration mismatch')
    try:
        commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True,stderr=subprocess.DEVNULL).strip()
    except (OSError,subprocess.CalledProcessError):
        commit=None
    report={'schema':'uphill.driver-hand-gallery-receipt/v1','request_id':request['id'],
      'status':'CANDIDATE_VISUAL_REVIEW_PENDING','geometry_check':'PASS','render_performed':False,
      'repo_head':commit,'blender':bpy.app.version_string,'resolution':[1080,1920],'samples':8,
      'color_management':request['color_management'],'panel_count':12,'normalized_unit_output_px':200,
      'camera_projection_error_px':max(errors),'source_raster_used':False,'environment_imported':False,
      'source_sha256':request['source_sha256'],'request_sha256':sha(request_path),'native_panels':records}
    if args.render:
        for relative,path in sources.items():
            bpy.data.texts.new('SOURCE.'+relative).write(path.read_text())
        bpy.data.texts.new('GALLERY_REQUEST.json').write(request_path.read_text())
        bpy.data.texts.new('CANDIDATE_SCOPE.txt').write(
            'Standalone authored native gallery. No actor timing, contact, environment '
            'integration, or Master approval. Source pixels are not included.\n')
        scene.render.filepath=str(output/'UPHILL_DRIVER_HAND_GALLERY.png')
        bpy.ops.file.pack_all()
        blend=output/'UPHILL_DRIVER_HAND_GALLERY.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
        bpy.ops.render.render(write_still=True)
        report['render_performed']=True
        report['outputs']={path.name:sha(path) for path in (blend,Path(scene.render.filepath))}
    (output/'UPHILL_DRIVER_HAND_GALLERY_RECEIPT.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'render_performed':report['render_performed'],
                      'geometry_check':'PASS','panels':12,'output':str(output)}))


if __name__=='__main__':
    main()
