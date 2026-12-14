"""Native Blender worker. Runs only in GitHub Actions; never reads reference pixels.

The full shot is rebuilt before selecting output frames. Thus a shard cannot skip
preparation or cumulatively author different animation from a neighbouring shard.
All historical assets are selected by artifact ID and verified scene byte hash.
"""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'stage'), str(ROOT)]
from provenance import SCHEMA, canonical_sha256, dependency_sha256, validate_record


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def write_json(path, value):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False))
    tmp.replace(path)


def api(endpoint):
    return json.loads(subprocess.check_output(['gh', 'api', endpoint], text=True))


def scene_asset(scene_id, manifest):
    info = manifest[scene_id]
    repo = os.environ['GITHUB_REPOSITORY']
    artifact_id = info['pack']
    meta = api(f'repos/{repo}/actions/artifacts/{artifact_id}')
    assert not meta['expired'], ('expired environment', artifact_id)
    assert meta['workflow_run']['id'] == info['run']
    archive = Path('production-cache') / f'{artifact_id}.zip'
    archive.parent.mkdir(exist_ok=True)
    if not archive.exists():
        temporary = archive.with_suffix('.part')
        with temporary.open('wb') as stream:
            subprocess.run(['gh', 'api', f'repos/{repo}/actions/artifacts/{artifact_id}/zip'],
                           stdout=stream, check=True, timeout=300)
        temporary.replace(archive)
    actual_archive_hash = file_hash(archive)
    if meta.get('digest'):
        assert meta['digest'] == 'sha256:' + actual_archive_hash
    local = archive.parent / info['file']
    with zipfile.ZipFile(archive) as bundle:
        matching = [name for name in bundle.namelist() if Path(name).name == info['file']]
        assert len(matching) == 1
        import shutil
        with bundle.open(matching[0]) as source, local.open('wb') as destination:
            shutil.copyfileobj(source, destination)
    assert file_hash(local) == info['sha'], ('scene checksum', scene_id)
    return local, meta, actual_archive_hash


def matrix_values(matrix):
    return [[float(v) for v in row] for row in matrix]


def camera_snapshot(scene):
    camera = scene.camera
    data = camera.data
    return dict(name=camera.name, matrix_world=matrix_values(camera.matrix_world),
                projection=data.type, lens=data.lens, sensor_width=data.sensor_width,
                sensor_height=data.sensor_height, sensor_fit=data.sensor_fit,
                shift_x=data.shift_x, shift_y=data.shift_y, ortho_scale=data.ortho_scale,
                clip_start=data.clip_start, clip_end=data.clip_end,
                resolution=[scene.render.resolution_x, scene.render.resolution_y],
                pixel_aspect=[scene.render.pixel_aspect_x, scene.render.pixel_aspect_y])


def object_snapshot(scene, actor):
    result = []
    for obj in sorted(scene.objects, key=lambda o: o.name):
        is_actor = obj.name.startswith(('Astra.', 'Anchor.', 'Master.')) or 'drawing' in obj
        if is_actor != actor:
            continue
        if obj.hide_render:
            continue
        row = dict(name=obj.name, type=obj.type, matrix_world=matrix_values(obj.matrix_world),
                   ray_visibility={k: bool(getattr(obj, 'visible_' + k, True))
                                   for k in ('camera', 'diffuse', 'glossy', 'transmission', 'shadow', 'volume_scatter')})
        if obj.type == 'LIGHT':
            row['light'] = [obj.data.type, obj.data.energy, list(obj.data.color)]
        if actor and obj.type == 'MESH':
            import numpy as np
            coords = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
            obj.data.vertices.foreach_get('co', coords)
            row['vertices_sha256'] = hashlib.sha256(coords.tobytes()).hexdigest()
            row['polygons'] = len(obj.data.polygons)
        result.append(row)
    return result


def source_dependencies(scene_id):
    files = ['ink.py', 'figure.py', 'action.py', 'edit.py', 'audio/jaw.json',
             'stage/meshink.py', 'stage/build.py', 'stage/structure.py',
             'stage/mix5/jaw5.json', 'production/render.py', 'production/requirements.txt']
    if scene_id in ('S11', 'S12', 'S13'):
        files.append('stage/warehouse.py')
    if scene_id == 'S02':
        files.append('test.py')
    if scene_id == 'S17':
        files.append('stage/shutter.py')
    if int(scene_id[1:]) >= 14:
        files.append('stage/pair.py')
    if scene_id == 'S15':
        files.append('stage/s15_views.py')
    if scene_id == 'S12':
        files.append('stage/work_views.py')
        files.append('stage/prop_work_views.py')
        files.append('stage/work_contact_views.py')
        files.append('production/environment_s12_debris_contact.py')
    # Runtime dependency closure only. Review evidence is not a drawing input.
    if scene_id in ('S11', 'S12', 'S13'):
        files.extend(['motion_master/action_templates.py', 'motion_master/solve.py',
                      'motion_master/library.json', 'motion_master/reference_contracts.json',
                      'motion_master/drawing_views.py'])
    files.extend(str(p.relative_to(ROOT)) for p in sorted((ROOT / 'character_profiles').rglob('*'))
                 if p.is_file() and p.suffix in ('.py', '.json'))
    return {name: file_hash(ROOT / name) for name in sorted(set(files)) if (ROOT / name).is_file()}


def render_job():
    assert os.environ.get('GITHUB_ACTIONS') == 'true', 'Blender rendering is GitHub-only.'
    import bpy
    from PIL import Image
    import meshink
    request = json.loads((ROOT / 'production/request.json').read_text())
    assert request['authorized'] is True
    jobs = [j for j in request['jobs'] if j['id'] == os.environ['RENDER_JOB_ID']]
    assert len(jobs) == 1
    job = jobs[0]
    scene_id = job['scene']
    manifest = json.loads((ROOT / 'MANIFEST.json').read_text())
    out = ROOT / 'production-output'
    for folder in ('frames', 'proof', 'metadata'):
        (out / folder).mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    local, environment, archive_hash = scene_asset(scene_id, manifest)
    bpy.ops.wm.open_mainfile(filepath=str(local.resolve()), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    actors = [o.name for o in scene.objects if 'art_actor_id' in o or 'drawing' in o]
    assert not actors, ('actor in environment input', actors[:10])
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 10
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_min_samples = 4
    scene.cycles.adaptive_threshold = .075
    scene.cycles.seed = 0
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.compression = 15
    scene.render.use_persistent_data = True
    if (ROOT / 'production/environment.py').exists():
        from production.environment import prepare_environment
        prepare_environment(scene, scene_id)
    if scene_id == 'S01':
        from production.environment_s01_timing import prepare_s01_timing
        prepare_s01_timing(scene, scene_id)
    if scene_id == 'S13':
        from production.environment_s13_daylight import prepare_s13_daylight
        prepare_s13_daylight(scene, scene_id)
        from production.environment_s13_sunlight import prepare_s13_sunlight
        prepare_s13_sunlight(scene, scene_id)
    if scene_id in ('S10', 'S12'):
        from production.environment_workshop import prepare_workshop_roof
        prepare_workshop_roof(scene, scene_id)
    if scene_id == 'S12':
        from production.environment_s12_aperture import prepare_s12_aperture
        prepare_s12_aperture(scene, scene_id)
        from production.environment_s12_car import prepare_s12_car
        prepare_s12_car(scene, scene_id)
        from production.environment_s12_flywheel import prepare_s12_flywheel
        prepare_s12_flywheel(scene, scene_id)
        from production.environment_s12_structure import prepare_s12_structure
        prepare_s12_structure(scene, scene_id)
        from production.environment_s12_cleanup_drum import prepare_s12_cleanup_drum
        prepare_s12_cleanup_drum(scene, scene_id)
        from production.environment_s12_machine_contacts import prepare_s12_machine_contacts
        prepare_s12_machine_contacts(scene, scene_id)
    if scene_id == 'S10':
        from production.environment_s10_car import prepare_s10_car
        prepare_s10_car(scene, scene_id)
        from production.environment_s10_camera import prepare_s10_camera
        prepare_s10_camera(scene, scene_id)
    if scene_id == 'S14':
        from production.environment_s14_camera import prepare_s14_camera
        prepare_s14_camera(scene, scene_id)
    if scene_id == 'S15':
        from production.environment_s15_camera import prepare_s15_camera
        prepare_s15_camera(scene, scene_id)
        from production.environment_s15_visibility import prepare_s15_visibility
        prepare_s15_visibility(scene, scene_id)
        from production.environment_s15_context import prepare_s15_context
        prepare_s15_context(scene, scene_id)
    if scene_id == 'S17':
        from production.environment_s17_camera import prepare_s17_camera
        prepare_s17_camera(scene, scene_id)
        from production.environment_s17_surface import prepare_s17_surface
        prepare_s17_surface(scene, scene_id)
    if scene_id == 'S18':
        from production.environment_s18_car import prepare_s18_car
        prepare_s18_car(scene, scene_id)
    if scene_id == 'S19':
        from production.environment_s19_camera import prepare_s19_camera
        prepare_s19_camera(scene, scene_id)
    first, last = manifest[scene_id]['frames']
    if scene_id == 'S08':
        first = 141
    mode = job.get('mode', 'integrated')
    if mode == 'foreground' and scene_id == 'S05':
        # The source keeps the drawn actor readable during the house pan.
        # This camera-plane cel must not inherit the environment camera's
        # 0.45-frame shutter, which smeared the actual P4 F070..078 actor.
        # Background jobs retain their original physical motion blur.
        scene.render.use_motion_blur = False
    if mode != 'background' and scene_id not in ('S07', 'S10', 'S18', 'S20', 'S21', 'S22'):
        from build import stage
        stage(scene, scene_id, first, last, ())
    matte_basis = {}
    if mode == 'matte':
        for frame in job['frames']:
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            meshink.camera(scene)
            matte_basis[frame] = dict(camera_sha256=canonical_sha256(camera_snapshot(scene)),
                                      pose_sha256=canonical_sha256(object_snapshot(scene, True)),
                                      state_sha256=canonical_sha256(object_snapshot(scene, False)))
        from production.semantic_matte import prepare_semantic_matte
        semantic_evidence = prepare_semantic_matte(scene, scene_id)
        write_json(out / 'metadata/semantic_matte_evidence.json', semantic_evidence)
    pass_name = 'background' if mode == 'background' else 'integrated'
    if mode == 'matte':
        pass_name = 'matte'
    if mode == 'foreground':
        pass_name = 'foreground'
        # Collection membership disables every light path, including reflections.
        actor_collection = bpy.data.collections.new('MASTER_ACTOR_ONLY')
        scene.collection.children.link(actor_collection)
        for obj in list(scene.objects):
            is_actor = obj.name.startswith(('Astra.', 'Master.', 'Anchor.')) or 'drawing' in obj
            if is_actor:
                for col in list(obj.users_collection):
                    col.objects.unlink(obj)
                actor_collection.objects.link(obj)
            elif obj != scene.camera:
                bpy.data.objects.remove(obj, do_unlink=True)
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = 'RGBA'
        scene.cycles.use_denoising = False
    deps = source_dependencies(scene_id)
    if scene_id == 'S01':
        deps['production/environment_s01_timing.py'] = file_hash(ROOT / 'production/environment_s01_timing.py')
    if (ROOT / 'production/environment.py').exists() and scene_id in ('S11', 'S12', 'S13'):
        deps['production/environment.py'] = file_hash(ROOT / 'production/environment.py')
    if scene_id == 'S12' and (ROOT / 'production/environment_assets.py').exists():
        deps['production/environment_assets.py'] = file_hash(ROOT / 'production/environment_assets.py')
    if scene_id == 'S11' and (ROOT / 'production/environment_composition.py').exists():
        deps['production/environment_composition.py'] = file_hash(ROOT / 'production/environment_composition.py')
    if scene_id in ('S10', 'S12'):
        deps['production/environment_workshop.py'] = file_hash(ROOT / 'production/environment_workshop.py')
    if scene_id == 'S13':
        deps['production/environment_s13_daylight.py'] = file_hash(ROOT / 'production/environment_s13_daylight.py')
        deps['production/environment_s13_sunlight.py'] = file_hash(ROOT / 'production/environment_s13_sunlight.py')
    if scene_id == 'S12':
        deps['production/environment_s12_car.py'] = file_hash(ROOT / 'production/environment_s12_car.py')
        deps['production/environment_s12_aperture.py'] = file_hash(ROOT / 'production/environment_s12_aperture.py')
        deps['production/environment_s12_flywheel.py'] = file_hash(ROOT / 'production/environment_s12_flywheel.py')
        deps['production/environment_s12_structure.py'] = file_hash(ROOT / 'production/environment_s12_structure.py')
        deps['production/environment_s12_cleanup_drum.py'] = file_hash(ROOT / 'production/environment_s12_cleanup_drum.py')
        deps['production/environment_s12_machine_contacts.py'] = file_hash(ROOT / 'production/environment_s12_machine_contacts.py')
    if scene_id == 'S10':
        deps['production/environment_s10_car.py'] = file_hash(ROOT / 'production/environment_s10_car.py')
        deps['production/environment_s10_camera.py'] = file_hash(ROOT / 'production/environment_s10_camera.py')
    if scene_id == 'S14':
        deps['production/environment_s14_camera.py'] = file_hash(ROOT / 'production/environment_s14_camera.py')
    if scene_id == 'S15':
        deps['production/environment_s15_camera.py'] = file_hash(ROOT / 'production/environment_s15_camera.py')
        deps['production/environment_s15_visibility.py'] = file_hash(ROOT / 'production/environment_s15_visibility.py')
        deps['production/environment_s15_context.py'] = file_hash(ROOT / 'production/environment_s15_context.py')
    if scene_id == 'S17':
        deps['production/environment_s17_camera.py'] = file_hash(ROOT / 'production/environment_s17_camera.py')
        deps['production/environment_s17_surface.py'] = file_hash(ROOT / 'production/environment_s17_surface.py')
    if scene_id == 'S18':
        deps['production/environment_s18_car.py'] = file_hash(ROOT / 'production/environment_s18_car.py')
    if scene_id == 'S19':
        deps['production/environment_s19_camera.py'] = file_hash(ROOT / 'production/environment_s19_camera.py')
    if mode == 'matte':
        deps['production/semantic_matte.py'] = file_hash(ROOT / 'production/semantic_matte.py')
    if mode == 'background':
        deps['production/background_evidence.py'] = file_hash(ROOT / 'production/background_evidence.py')
    render_settings = dict(blender=bpy.app.version_string, build_hash=bpy.app.build_hash.decode(),
                           engine='CYCLES', device='CPU', samples=scene.cycles.samples,
                           denoise=scene.cycles.use_denoising, adaptive_threshold=scene.cycles.adaptive_threshold,
                           adaptive_min_samples=scene.cycles.adaptive_min_samples,
                           use_adaptive_sampling=scene.cycles.use_adaptive_sampling, seed=0, resolution=[1080, 1920], fps=24,
                           view=scene.view_settings.view_transform, look=scene.view_settings.look,
                           exposure=scene.view_settings.exposure, gamma=scene.view_settings.gamma,
                           motion_blur=scene.render.use_motion_blur,
                           motion_blur_shutter=scene.render.motion_blur_shutter,
                           motion_blur_position=scene.render.motion_blur_position,
                           transparent=scene.render.film_transparent, pass_name=pass_name)
    receipts = []
    expected = []
    if mode == 'background':
        from production.background_evidence import audit_background_appearance
        track = []
        for f in range(first, last+1):
            scene.frame_set(f)
            bpy.context.view_layer.update()
            state = object_snapshot(scene, False)
            track.append(dict(frame=f, camera_sha256=canonical_sha256(camera_snapshot(scene)),
                              state_sha256=canonical_sha256(state), object_names=[o['name'] for o in state]))
        appearance = audit_background_appearance(scene, frame_range=[first, last], state_track=track,
            source_scene_sha256=manifest[scene_id]['sha'], source_commit=os.environ['GITHUB_SHA'],
            source_scripts_disabled=True)
        appearance_path = 'metadata/background_appearance_audit.json'
        write_json(out / appearance_path, appearance)
        write_json(out / 'metadata/background_state_track.json', dict(
            scope='Full integer-frame camera/state track plus static appearance audit; native visual review required',
            source_commit=os.environ['GITHUB_SHA'], scene_sha256=manifest[scene_id]['sha'], track=track,
            appearance_evidence=dict(path=appearance_path, sha256=file_hash(out / appearance_path))))
    write_json(out / 'metadata/job.json', dict(job=job, request=request['id'],
               request_sha256=file_hash(ROOT / 'production/request.json'),
               source_commit=os.environ['GITHUB_SHA'], environment=environment,
               environment_archive_sha256=archive_hash, preparation_seconds=time.monotonic()-started,
               full_shot_authoring=[first, last], render_settings=render_settings))
    for frame in job['frames']:
        now = time.monotonic()
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        meshink.camera(scene)
        camera = camera_snapshot(scene)
        pose = object_snapshot(scene, True)
        state = object_snapshot(scene, False)
        relative = f'frames/{scene_id}_F{frame:04d}_{pass_name}.png'
        target = out / relative
        record = dict(schema=SCHEMA, scene=scene_id, frame=frame, **{'pass': pass_name},
                      source_commit=os.environ['GITHUB_SHA'], scene_source='artifact', archive_commit=None,
                      environment_commit=environment['workflow_run']['head_sha'], artifact_id=manifest[scene_id]['pack'],
                      scene_sha256=manifest[scene_id]['sha'], pose_sha256=canonical_sha256(pose),
                      camera_sha256=canonical_sha256(camera), state_sha256=canonical_sha256(state),
                      render_sha256=canonical_sha256(render_settings), library_version='none' if mode == 'background' else '0.2-candidate',
                      action_version='none' if mode == 'background' else 'dream-house-r6-candidate', dependencies=deps,
                      run_id=int(os.environ['GITHUB_RUN_ID']), run_attempt=int(os.environ['GITHUB_RUN_ATTEMPT']),
                      path=relative, visual_gate='NOT_REVIEWED')
        if mode == 'matte':
            record['semantic_matte_basis'] = matte_basis[frame]
            record['semantic_matte_version'] = semantic_evidence['version']
            record['semantic_channel_contract'] = semantic_evidence['channel_contract']
        record['dependency_sha256'] = dependency_sha256(record)
        identity = {k: record[k] for k in ('scene', 'frame', 'pass', 'dependency_sha256')}
        identity['source_allowlist'] = [record['source_commit']]
        expected.append(identity)
        write_json(out / 'metadata/expected.json', expected)
        write_json(out / f'metadata/{scene_id}_F{frame:04d}.json', dict(camera=camera, pose=pose, state=state))
        scene.render.filepath = str(target)
        bpy.ops.render.render(write_still=True)
        record['png_sha256'] = file_hash(target)
        record['bytes'] = target.stat().st_size
        record['render_seconds'] = time.monotonic() - now
        validate_record(record, identity, out)
        receipts.append(record)
        write_json(out / 'metadata/receipts.json', receipts)
        Image.open(target).convert('RGB').resize((540, 960)).save(out / f'proof/{scene_id}_F{frame:04d}.jpg', quality=95)
        print('FRAME_COMPLETED', scene_id, frame, round(record['render_seconds'], 2), flush=True)
    if job.get('save_scene'):
        scene.frame_set(first)
        bpy.ops.wm.save_as_mainfile(filepath=str(out / f'{scene_id}_CHARACTER_MASTER_CANDIDATE.blend'), compress=True)
    if job.get('export_actor_library'):
        # Export only after all requested native renders and receipts exist.
        # This editable file contains the complete real shot's vector cels and
        # camera, plus its support/binding metadata, with no scene asset bundle.
        for obj in list(bpy.data.objects):
            keep = obj == scene.camera or obj.name.startswith(('Astra.', 'Master.', 'Anchor.')) or 'drawing' in obj
            if not keep:
                bpy.data.objects.remove(obj, do_unlink=True)
        assert any('drawing' in obj for obj in scene.objects), 'No native actor geometry to export'
        scene.world = bpy.data.worlds.new('Master.LibraryNeutralWorld')
        scene.world.use_nodes = True
        scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = 'RGBA'
        scene.frame_start, scene.frame_end = first, last
        scene.frame_set(first)
        evidence = dict(schema='dream-house.editable-actor-library/v1', scene=scene_id,
            source_commit=os.environ['GITHUB_SHA'], environment_scene_sha256=manifest[scene_id]['sha'],
            frames=[first, last], status='CANDIDATE_RELEASE_REQUIRES_NATIVE_SEQUENCE_QA',
            drawing_method='native 2D vector geometry; hidden structural support',
            native_receipts='metadata/receipts.json', runtime_dependencies=deps,
            limitation='This sample preserves its actual shot view and contacts; it is not proof of arbitrary retarget approval.')
        txt = bpy.data.texts.new('Master.LibraryManifest.json')
        txt.write(json.dumps(evidence, indent=2))
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(out / f'{scene_id}_EDITABLE_CHARACTER_CANDIDATE.blend'), compress=True)
    print('JOB_COMPLETED', job['id'], len(receipts), round(time.monotonic()-started, 2), flush=True)


if __name__ == '__main__':
    render_job()
