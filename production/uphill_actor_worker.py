"""Inactive GitHub-only native worker draft. No environment build/evaluate/save.
Adopt after both real frozen Masters and the actual per-frame author exist.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
import zipfile

ROOT = Path(os.environ.get('GITHUB_WORKSPACE', Path.cwd())).resolve()
PREP = ROOT / 'production/pending_uphill_actor'
REPOSITORY = '18032010thanh-stack/planck-cut-benchmark'
ENV_SHA = '05fcb13c126c7436a91a96b9894a71e32a55c6f96c821669f880424b37d0250a'


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def digest(value):
    require(isinstance(value, str) and len(value) == 64
            and all(c in '0123456789abcdef' for c in value), 'Missing actual SHA-256')


def inside(folder, name):
    require(isinstance(name, str) and name and '\\' not in name, 'Missing/unsafe relative path')
    rel = PurePosixPath(name)
    require(not rel.is_absolute() and '..' not in rel.parts, 'Unsafe relative path')
    path = (folder / name).resolve()
    require(path.is_relative_to(folder.resolve()), 'Path escaped its declared root')
    return path


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def preflight(args):
    require(os.environ.get('GITHUB_ACTIONS') == 'true'
            and os.environ.get('GITHUB_REPOSITORY') == REPOSITORY, 'GitHub-only inactive worker')
    source = os.environ['GITHUB_SHA']
    require(subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() == source,
            'Checkout must be the genuine event commit')
    request_path = inside(ROOT, args.request)
    expected = os.environ.get('UPHILL_ACTOR_REQUEST_SHA256')
    digest(expected)
    require(sha(request_path) == expected and request_path.read_bytes() == subprocess.check_output(
        ['git', 'show', source + ':' + args.request], cwd=ROOT), 'Request is uncommitted or changed')
    request = read(request_path)
    require(request.get('schema') == 'uphill.native-actor-worker/v1'
            and request.get('authorized') is True and request.get('status') == 'READY'
            and request.get('actor_free') is False, 'Inactive draft: actual gates/author request missing')
    require((request['frame_count'],request['fps'],request['resolution']) == (454,24,[1080,1920])
            and isinstance(request.get('id'),str) and request['id'], 'Wrong/missing film request')
    jobs = [j for j in request['jobs'] if j['id'] == args.job]
    require(len(jobs) == 1, 'Select one actual request job')
    job = jobs[0]
    require(job['frames'] and len(set(job['frames'])) == len(job['frames'])
            and all(type(f) is int and 1 <= f <= 454 for f in job['frames']), 'Invalid frame list')
    hashes = request['source_hashes']
    helpers = ['frozen-context-binder/frozen_context.py','projection/meshink_camera_candidate.py',
               'native_pass_plumbing/composite.py','finish-fx-prep/process_actor_frame.py',
               'delivery-plumbing/assemble_actor_delivery.py','frozen-background-index/index.json']
    required = {Path(__file__).resolve().relative_to(ROOT).as_posix(),request['author']['path'],
                'uphill/assemble_run.py','uphill/finish.py','uphill/audio_cues.json',
                'fonts/Lilita.ttf','fonts/Montserrat.ttf'}
    required.update('production/pending_uphill_actor/'+p for p in helpers)
    require(required <= set(hashes) and request['author']['source_paths']
            and set(request['author']['source_paths']) <= set(hashes),
            'Pin real worker/author/helper/font source closure')
    for name, value in hashes.items():
        digest(value); path = inside(ROOT,name)
        require(path.is_file() and sha(path) == value and path.read_bytes() == subprocess.check_output(
            ['git','show',source+':'+name],cwd=ROOT), 'Uncommitted/changed source: '+name)
    tree = ast.parse(inside(ROOT,request['author']['path']).read_text())
    ready = any(isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id == 'AUTHOR_READY'
                for t in n.targets) and isinstance(n.value,ast.Constant) and n.value.value is True
                for n in tree.body)
    require(ready and any(isinstance(n,ast.FunctionDef) and n.name == 'author_frame' for n in tree.body)
            and request['author']['api'] == 'uphill.actor-frame-author/v1',
            'Real author_frame missing; the explicit stub cannot run')
    require(set(request['masters']) == {'environment','dream'}, 'Both actual Masters are required')
    for pin in request['masters'].values():
        for key in ('artifact_id','run_id','run_attempt','workflow_job_id'):
            require(type(pin.get(key)) is int and pin[key] > 0, 'Missing actual Master producer '+key)
        for key in ('zip_sha256','master_zip_sha256','manifest_sha256'):
            digest(pin.get(key))
        require(isinstance(pin.get('source_commit'),str) and len(pin['source_commit']) == 40,
                'Missing Master producer source')
        inside(ROOT,pin['master_member'])
    require(request['masters']['environment']['master_zip_sha256'] == ENV_SHA, 'Wrong frozen environment')
    for frame in job['frames']:
        plan = request['render_plan'][str(frame)]
        require(plan['mode'] in ('rgba_holdout','integrated_agx'), 'Unknown render mode')
        require(not 336 <= frame <= 360 or plan['mode'] == 'integrated_agx',
                'U18/F336-360 requires the integrated glass fallback')
        require(plan['optical_basis'] in hashes and type(plan['actors_expected']) is bool,
                'Pin the scoped optical basis and explicit actor visibility intent')
    return request, job, expected


def unpack_master(pin, folder, download):
    archive = inside(download(pin),pin['master_member'])
    require(sha(archive) == pin['master_zip_sha256'], 'Frozen Master ZIP differs')
    folder.mkdir()
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None, 'Master CRC failed')
        names = set()
        for item in z.infolist():
            inside(folder,item.filename)
            require(item.filename not in names and (item.external_attr >> 16) & 0o170000 != 0o120000,
                    'Duplicate/symlink Master member')
            names.add(item.filename)
        z.extractall(folder)
    return folder


def environment_stamp(scene, original):
    """Guard original geometry, transforms, visibility, material assignment and camera.
    The author additionally promises no existing material/node/animation edits.
    """
    import numpy as np
    state = []
    for name in original:
        obj = scene.objects.get(name)
        require(obj is not None, 'Author removed frozen object: '+name)
        geometry = None
        if obj.type == 'MESH':
            co = np.empty(len(obj.data.vertices)*3,dtype=np.float32)
            vi = np.empty(len(obj.data.loops),dtype=np.int32)
            obj.data.vertices.foreach_get('co',co)
            obj.data.loops.foreach_get('vertex_index',vi)
            geometry = hashlib.sha256(co.tobytes()+vi.tobytes()).hexdigest()
        state.append((name,obj.type,obj.parent.name if obj.parent else None,
                      [x for row in obj.matrix_world for x in row],obj.hide_render,
                      obj.data.as_pointer() if obj.data else None,geometry,
                      [s.material.as_pointer() if s.material else None for s in obj.material_slots]))
    c = scene.camera.data
    view=scene.view_settings
    return (state,scene.camera.name,scene.frame_current,c.type,c.lens,c.sensor_fit,
            c.sensor_width,c.sensor_height,c.shift_x,c.shift_y,c.clip_start,c.clip_end,
            view.view_transform,view.look,view.exposure,view.gamma)


def holdouts(scene, original, plan):
    """Whole-object holds only for homogeneous faces; mixed glass/opaque fails."""
    opaque, glass, volume = [], [], []
    for name in original:
        obj = scene.objects[name]
        if obj.hide_render or obj.type not in {'MESH','FONT','CURVE','SURFACE','META','VOLUME'}:
            continue
        kinds = {'volume'} if obj.type=='VOLUME' else set()
        indices = {p.material_index for p in obj.data.polygons} if obj.type=='MESH' else range(len(obj.material_slots))
        for idx in indices:
            mat = obj.material_slots[idx].material if idx < len(obj.material_slots) else None
            vol = mat and mat.use_nodes and any(n.type == 'OUTPUT_MATERIAL'
                and n.inputs['Volume'].is_linked for n in mat.node_tree.nodes)
            kinds.add('glass' if mat and mat.get('vehicle_glass') else 'volume' if vol else 'opaque')
        require(len(kinds) <= 1, 'Mixed material faces need integrated handling: '+name)
        if kinds == {'glass'}:
            glass.append(name); obj.hide_render = True
        elif kinds == {'volume'}:
            volume.append(name); obj.hide_render = True
        else:
            opaque.append(name); obj.is_holdout = True
    require(sorted(glass) == sorted(plan['exclude_glass'])
            and sorted(volume) == sorted(plan['exclude_volume']), 'Scoped non-opaque inventory changed')
    return dict(opaque=opaque,excluded_glass=glass,excluded_volume=volume,
                optical_basis=plan['optical_basis'],visual_status='NOT_REVIEWED')


def render_native_fx(scene, objects, frame, output):
    """Render the separately authored four native overlays on the real runner.

    Only the new FX materials are copied. Original environment state is fully
    restored before the actor/environment picture. No source image is used.
    """
    import bpy
    require(394 <= frame <= 397 and objects, 'Exact native impact objects required')
    visibility={o.name:o.hide_render for o in scene.objects}
    settings=(scene.render.filepath,scene.render.film_transparent,
              scene.render.image_settings.color_mode,scene.render.image_settings.file_format,
              scene.render.image_settings.color_depth,scene.view_settings.view_transform,
              scene.view_settings.look,scene.view_settings.exposure,scene.view_settings.gamma,
              scene.cycles.samples)
    names={o.name for o in objects}
    file=output/f'FX_F{frame:04d}.png'
    # Blender re-evaluates keyed visibility when it begins rendering. The
    # actual M01 FX image contained the frozen animated smoke despite the
    # temporary hide_render flags. Mute only those visibility channels for
    # this isolated pass and restore their exact state before the main pass.
    visibility_curves=[];seen_curves=set()
    try:
        for o in scene.objects:
            animation=o.animation_data
            if animation is None:continue
            curves=list(animation.drivers)
            if animation.action:curves.extend(animation.action.fcurves)
            for curve in curves:
                if curve.data_path!='hide_render' or curve.as_pointer() in seen_curves:continue
                seen_curves.add(curve.as_pointer())
                visibility_curves.append((curve,curve.mute));curve.mute=True
        for o in scene.objects:o.hide_render=o.name not in names
        for o in objects:
            for i,source in enumerate(o.data.materials):
                token=source.name.rsplit('.',1)[-1]
                require(token in ('000000','ffffff'), 'Impact must retain authored black/white polarity')
                material=source.copy();material.name=f'Uphill.FX.{frame}.{token}'
                emission=next(n for n in material.node_tree.nodes if n.type=='EMISSION')
                value=1. if token=='ffffff' else 0.
                emission.inputs['Color'].default_value=(value,value,value,1.)
                o.data.materials[i]=material
        scene.render.film_transparent=True
        scene.render.image_settings.color_mode='RGBA'
        scene.render.image_settings.file_format='PNG'
        scene.render.image_settings.color_depth='8'
        scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
        scene.view_settings.exposure=0;scene.view_settings.gamma=1
        scene.cycles.samples=8;scene.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
    finally:
        for curve,muted in visibility_curves:curve.mute=muted
        for name,hidden in visibility.items():scene.objects[name].hide_render=hidden
        (scene.render.filepath,scene.render.film_transparent,
         scene.render.image_settings.color_mode,scene.render.image_settings.file_format,
         scene.render.image_settings.color_depth,scene.view_settings.view_transform,
         scene.view_settings.look,scene.view_settings.exposure,scene.view_settings.gamma,
         scene.cycles.samples)=settings
    for o in objects:o.hide_render=True
    receipt=output/f'FX_F{frame:04d}.json'
    receipt.write_text(json.dumps(dict(schema='uphill.native-impact-fx/v1',frame=frame,
        png_sha256=sha(file),source_commit=os.environ['GITHUB_SHA'],run_id=os.environ['GITHUB_RUN_ID'],
        run_attempt=os.environ['GITHUB_RUN_ATTEMPT'],native_objects=sorted(names),
        isolated_visibility_channels=len(visibility_curves),
        source_pixels_used=False,renderer='Blender Cycles native path meshes',
        polarity='Authored post-threshold polarity; do not invert this layer'),indent=2)+'\n')
    return dict(path=str(file),sha256=sha(file),receipt_path=str(receipt),receipt_sha256=sha(receipt))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request',required=True); parser.add_argument('--job',required=True)
    parser.add_argument('--preflight',action='store_true')
    parser.add_argument('--work',default='uphill-actor-inputs')
    parser.add_argument('--output',default='uphill-actor-output')
    args = parser.parse_args()
    request,job,request_sha = preflight(args)
    if args.preflight:
        print(json.dumps({'status':'BOUND_INPUTS_PRESENT_NO_SCENE_LOADED','job':job['id']})); return
    sys.path.insert(0,str(ROOT))
    from uphill.assemble_run import api, extract_artifact
    import numpy as np
    from PIL import Image, PngImagePlugin
    binder = module('actor_frozen_context',PREP/'frozen-context-binder/frozen_context.py')
    calibration = module('actor_projection',PREP/'projection/meshink_camera_candidate.py')
    composite = module('actor_over',PREP/'native_pass_plumbing/composite.py')
    finish = module('actor_finish',PREP/'finish-fx-prep/process_actor_frame.py')
    delivery = module('actor_delivery_contract',PREP/'delivery-plumbing/assemble_actor_delivery.py')
    work,output = inside(ROOT,args.work),inside(ROOT,args.output)
    work.mkdir(exist_ok=False); output.mkdir(exist_ok=False)
    cache = {}

    def download(pin):
        key = pin['artifact_id']
        if key not in cache:
            row = api('/actions/artifacts/'+str(key))
            owner = api('/actions/jobs/'+str(pin['workflow_job_id']))
            source = pin.get('workflow_commit') or pin['source_commit']
            require(row['name'] == pin['artifact_name'] and row['workflow_run']['id'] == pin['run_id']
                    and row['workflow_run']['head_sha'] == source and owner['run_id'] == pin['run_id']
                    and owner['run_attempt'] == pin['run_attempt'] and owner['conclusion'] == 'success',
                    'Actual artifact/job producer differs')
            dest = work/str(key); extract_artifact(row,dest,pin['zip_sha256']); cache[key] = dest
        return cache[key]

    env = unpack_master(request['masters']['environment'],work/'environment',download)
    dream = unpack_master(request['masters']['dream'],work/'dream',download)
    em,dm = read(env/'MANIFEST.json'),read(dream/'MASTER_MANIFEST.json')
    for label,folder,name in [('environment',env,'MANIFEST.json'),('dream',dream,'MASTER_MANIFEST.json')]:
        require(sha(folder/name) == request['masters'][label]['manifest_sha256'], 'Master manifest differs')
    require(em['status'] == 'FROZEN_AFTER_ACTUAL_FILM_REVIEW' and em['actor_free'] is True,
            'Environment Master is not actually frozen')
    require(dm['schema'] == 'pip.character-master-manifest/v1' and dm['status'] == 'FROZEN_VERIFIED_BOUNDED',
            'Dream Master is not actually frozen')
    for folder,entries in [(env,em['files']),(dream,dm['payload_members'])]:
        for item in entries:
            require(sha(inside(folder,item['path'])) == item['sha256'], 'Frozen payload member differs')
    catalog,timeline = read(dream/'MASTER_CATALOG.json'),read(env/'INTERACTION_TIMELINE.json')
    require(catalog['status'] == dm['status'] and catalog['approved_template_ids'] == dm['approved_template_ids']
            and 'standing.handwork.v02' in catalog['restricted_template_ids'], 'Bounded catalog differs')
    import bpy  # Only after both actual frozen ZIPs and their payloads passed.
    approved = {e['id']:e for e in catalog['entries'] if e['id'] in catalog['approved_template_ids']}
    index = read(PREP/'frozen-background-index/index.json')
    assembled = read(env/'evidence/ASSEMBLED_FILM.json')
    require(index['environment_master_sha256'] == ENV_SHA
            and index['frozen_assembled_manifest_sha256'] == sha(env/'evidence/ASSEMBLED_FILM.json'),
            'Raw-background index is not bound to this frozen film')
    frozen_rows = {r['frame']:r for r in assembled['frames']}
    producers = {p['producer_key']:p for p in read(env/'CAMERA_REPLACEMENT_PROVENANCE.json')['workers']}
    require(index['producers'] == producers and len(index['frames']) == 454, 'Frozen producer index differs')
    frame_rows = {r['frame']:r for r in index['frames']}
    for f,row in frame_rows.items():
        for key in ('producer_key','native_sha256','native_representative_frame'):
            require(row[key] == frozen_rows[f][key], 'Frozen raw-background row differs')
    need_cjk = any(c['start_frame'] <= f <= c['end_frame'] and any(l['language']=='ja' for l in c['lines'])
                   for c in read(ROOT/'uphill/audio_cues.json')['cues'] for f in job['frames'])
    if need_cjk:
        font = request.get('cjk_font')
        require(font and urllib.parse.urlsplit(font['url']).scheme == 'https', 'Supply actual pinned CJK font')
        digest(font['sha256']); font_path = work/'NotoSansCJK-Bold.ttc'
        urllib.request.urlretrieve(font['url'],font_path)
        require(sha(font_path) == font['sha256'], 'CJK font bytes differ')
        os.environ['UPHILL_CJK_FONT'] = str(font_path)
    # meshink imports frozen ink/figure from its package root; no Dream scene is loaded.
    sys.path[:0] = [str(dream),str(dream/'stage')]
    previous_cwd = Path.cwd()
    try:
        os.chdir(dream); meshink = module('frozen_master_meshink',dream/'stage/meshink.py')
    finally:
        os.chdir(previous_cwd)
    author = module('actual_uphill_author',inside(ROOT,request['author']['path']))
    report = dict(schema='uphill.actor-final-render/v1',technical_status='RUNNING',actor_free=False,
        source_reference_pixels_used=False,visual_status='NOT_REVIEWED',source_commit=os.environ['GITHUB_SHA'],
        run_id=os.environ['GITHUB_RUN_ID'],run_attempt=os.environ['GITHUB_RUN_ATTEMPT'],
        request_id=request['id'],request_sha256=request_sha,job=job,source_hashes=request['source_hashes'],
        environment_master_sha256=ENV_SHA,dream_master_sha256=request['masters']['dream']['master_zip_sha256'],frames=[])
    try:
        for frame in job['frames']:
            plan,row = request['render_plan'][str(frame)],frame_rows[frame]
            producer = producers[row['producer_key']]
            original_receipt = inside(env,producer['receipt_file'])
            require(sha(original_receipt) == producer['receipt_sha256'], 'Frozen BG receipt differs')
            receipt = read(original_receipt)
            receipt_name = 'background_receipts/'+str(producer['artifact_id'])+'.json'
            retained = inside(output,receipt_name); retained.parent.mkdir(exist_ok=True)
            shutil.copy2(original_receipt,retained)
            background = {k:row[k] for k in ('native_file','native_sha256','native_state_sha256','native_representative_frame')}
            background.update(producer=dict(artifact_id=producer['artifact_id'],zip_sha256=producer['zip_sha256'],
                **{k:receipt[k] for k in ('source_commit','run_id','run_attempt','request_id')},job_id=receipt['job']['id']),
                producer_receipt=receipt_name,producer_receipt_sha256=sha(original_receipt),
                used_in_pixel_composite=plan['mode']=='rgba_holdout')
            delivery.validate_background(output,frame,background)
            raw_background = None
            if plan['mode'] == 'rgba_holdout':
                matches = list(download(producer).rglob(row['native_file']))
                require(len(matches)==1 and sha(matches[0])==row['native_sha256'], 'Raw representative bytes differ')
                raw_background = matches[0]
            bpy.ops.wm.open_mainfile(filepath=str(env/'ENVIRONMENT_MASTER.blend'))
            scene = bpy.context.scene; scene.frame_set(frame)
            require((scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage)
                    == (1080,1920,100) and scene.render.fps==24 and scene.render.fps_base==1,
                    'Frozen raster/timing differs')
            ctx = binder.bind_frozen_context(env/'INTERACTION_TIMELINE.json')
            original = tuple(scene.objects.keys()); before = environment_stamp(scene,original)
            ctx['actor_pass'] = {'mode':plan['mode'],'visual_status':'NOT_REVIEWED'}
            master_api = dict(verified_frozen=True,root=dream,manifest=dm,catalog=catalog,timeline=timeline,
                project_root=ROOT,approved_entries=approved,retarget_approval=False,render_mode=plan['mode'])
            with calibration.calibrated_meshink(meshink,scene) as calibrated:
                authored = author.author_frame(ctx,frame,meshink,master_api=master_api)
            require(environment_stamp(scene,original)==before, 'Author changed frozen geometry/camera/control state')
            created = set(scene.objects.keys())-set(original)
            require(created == {o.name for o in authored['objects']} and (created or not plan['actors_expected'])
                    and isinstance(authored['evidence'],dict) and authored['evidence']
                    and type(authored['requires_integrated']) is bool, 'Missing actual objects/author evidence')
            require(not authored['requires_integrated'] or plan['mode']=='integrated_agx',
                    'Author requires integrated optics; do not silently use RGBA')
            require(bool(authored.get('native_fx_objects'))==(394 <= frame <= 397),
                    'Missing separate actual native FX394-397; no actor render was attempted')
            for use in authored['evidence'].get('master_uses',[]):
                require(use['id'] in approved and use['domain']==approved[use['id']]['domain'],
                        'Unapproved/relabelled Master domain')
            for name in created:
                obj = scene.objects[name]
                require(obj.type=='MESH' and not any(s.material and s.material.use_nodes
                    and any(n.type=='TEX_IMAGE' for n in s.material.node_tree.nodes) for s in obj.material_slots),
                    'Author must create native path meshes without image textures')
            # Same-frame replay supports original Cel exposure keys; root's H.cel
            # also clears its newly created object's animation. Never rebind after actor_free=False.
            scene.frame_set(frame)
            require(environment_stamp(scene,original)==before, 'Frozen bake changed during same-frame replay')
            fx_objects=authored.get('native_fx_objects',[])
            if fx_objects:
                require({o.name for o in fx_objects} <= created,'FX must be returned native authored objects')
                authored['native_fx']=render_native_fx(scene,fx_objects,frame,output)
            scene['actor_free']=False
            native=output/f'raw_combined_F{frame:04d}.png'
            scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_depth='8'
            pass_evidence={'mode':plan['mode'],'calibration':calibrated,'objects':sorted(created)}
            if plan['mode']=='rgba_holdout':
                pass_evidence['holdouts']=holdouts(scene,original,plan)
                scene.render.film_transparent=True; scene.render.image_settings.color_mode='RGBA'
                scene.view_settings.view_transform='Standard'; scene.view_settings.look='Medium High Contrast'
                scene.view_settings.exposure=0; scene.view_settings.gamma=1
                rgba=output/f'actor_F{frame:04d}.png'; scene.render.filepath=str(rgba)
                bpy.ops.render.render(write_still=True)
                with Image.open(raw_background) as bg, Image.open(rgba) as fg:
                    require(bg.size==fg.size==(1080,1920) and fg.mode=='RGBA'
                            and not bg.info.get('uphill_finish_schema'), 'Need raw BG and straight RGBA')
                    pixels=composite.over_srgb(np.asarray(bg.convert('RGB')),np.asarray(fg))
                info=PngImagePlugin.PngInfo(); info.add_text('uphill_actor_composite_schema','uphill.native-actor-composite/v1')
                Image.fromarray(pixels,'RGB').save(native,pnginfo=info)
                pass_evidence.update(actor_file=rgba.name,actor_sha256=sha(rgba),
                    color='Standard / Medium High Contrast',alpha='PNG straight; actual canary not yet reviewed')
            else:
                require(scene.view_settings.view_transform=='AgX'
                        and scene.view_settings.look=='AgX - Medium Low Contrast', 'Frozen AgX settings differ')
                scene.render.film_transparent=False; scene.render.image_settings.color_mode='RGB'
                scene.render.filepath=str(native); bpy.ops.render.render(write_still=True)
                pass_evidence['color']='unchanged frozen AgX; no BG over'
            # Optional API extension: actual separate native-FX files from the
            # current GitHub source/run. Missing394-397 fails; no FX is fabricated.
            fx=authored.get('native_fx')
            require(bool(fx)==(394 <= frame <= 397), 'Need separate actual native FX394-397 (or remove unexpected FX)')
            if fx:
                fx=dict(fx)
                for path_key,hash_key,suffix in [('path','sha256','.png'),('receipt_path','receipt_sha256','.json')]:
                    path=Path(fx[path_key]).resolve(); digest(fx[hash_key])
                    require(path.is_file() and sha(path)==fx[hash_key], 'Native FX input differs')
                    dest=output/f'FX_F{frame:04d}{suffix}'
                    if path!=dest: shutil.copy2(path,dest)
                    fx[path_key]=str(dest)
            finished=output/f'F{frame:04d}.png'
            finishing=finish.process_actor_frame(native,finished,frame,native_fx=fx)
            report['frames'].append(dict(frame=frame,file=finished.name,sha256=sha(finished),native_sha256=sha(native),
                background=background,finishing=finishing,render_pass=pass_evidence,authoring=authored['evidence']))
            (output/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
        report['technical_status']='COMPLETE'
    except Exception as exc:
        report.update(technical_status='FAILED',error=repr(exc)); raise
    finally:
        (output/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()

