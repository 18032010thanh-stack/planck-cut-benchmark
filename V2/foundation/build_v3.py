"""Build and render actual shots of the single active Dream House V2.

Each saved shot contains native camera, environment-state and character keys
for its complete source interval. Rendering a probe never substitutes source
pixels, generated imagery, a poster, or a stale baseline scene.
"""
import argparse, hashlib, json, sys, time, datetime
from pathlib import Path
import bpy

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
for path in [HERE,HERE/'art_v3',HERE.parent/'candidatecar_v3',PROJECT/'shared/tools']:
    sys.path.insert(0,str(path))

from cameras_v3 import SHOTS, shot_for_frame, install_camera, camera_spec
from film_environment import build_environment
import film_actors
from opening_motion_v3 import opening_actor_placement
from render_profile import apply_cycles_profile

SOURCE_NAMES=[
    'V2/foundation/build_v3.py','V2/foundation/cameras_v3.py',
    'V2/foundation/camera_motion_v3.py','V2/foundation/camera_motion_measurements.json',
    'V2/foundation/opening_motion_v3.py',
    'V2/foundation/film_environment.py','V2/foundation/architecture_v3.py',
    'V2/foundation/asset_import.py','V2/foundation/scene_lighting.py',
    'V2/foundation/street_v3.py','V2/foundation/ruin_v3.py',
    'V2/foundation/exteriors_v3.py','V2/foundation/interiors_v3.py',
    'V2/foundation/materials/materials.py','V2/candidatecar_v3/hero_cars.py',
    'V2/foundation/art_v3/drawing.py','V2/foundation/art_v3/expressions.py',
    'V2/foundation/art_v3/motion.py','V2/foundation/art_v3/highfive_final_step.py',
    'V2/foundation/art_v3/poses.py',
    'V2/foundation/art_v3/terminal_actions.py',
    'V2/foundation/art_v3/film_actors.py','V2/foundation/art_v3/expressions_dialogue.py',
    'V2/foundation/art_v3/views.py','shared/tools/render_profile.py',
    'shared/measurements/warehouse_layout.json',
    'V2/foundation/exteriors_evidence/OPENING_HOUSE_CAMERA_MEASUREMENTS.json',
    'V2/foundation/art_v3/poses_ab.py',
    'V2/foundation/art_v3/pose_support.py',
    'V2/foundation/art_v3/pose_support.json',
    'V2/foundation/art_v3/hands.py',
    'V2/foundation/art_v3/character_bible.json']
SOURCE_SNAPSHOT={name:(PROJECT/name).read_bytes() for name in SOURCE_NAMES}

def configure(scene, args):
    scene.render.engine='CYCLES'
    profile=apply_cycles_profile(scene,args.samples,True,4)
    scene.render.resolution_x=args.width;scene.render.resolution_y=args.height
    scene.render.resolution_percentage=100;scene.render.fps=24;scene.render.fps_base=1
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
    scene.render.film_transparent=False
    scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
    scene['project_scope']='One V2 final; V1 archival only; custom and licensed geometry permitted'
    scene['reference_frame_indexing']='one_based; time=(frame-1)/24'
    scene['graphics_gate']='ACTUAL_CANDIDATE_REQUIRES_VISUAL_QA'
    scene['source_binding']='Working dependency bytes captured once before build and embedded in saved file'
    return profile

def character_placement(frame):
    # Recompute native camera-dependent roots on this new geometry. High-five
    # owns its per-frame ground calibration and must not receive a generic
    # override that would erase the accepted attack/recoil root trajectories.
    if 36<=frame<=53:
        return opening_actor_placement('S03',frame)
    if 69<=frame<=85:
        return opening_actor_placement('S05',frame)
    if 185<=frame<=199:
        return {'hero':{'depth_m':1.85}}
    if 312<=frame<=314:
        # Keep the entire kneel drawing uniform and grounded in front of the
        # stationary flywheel. Source-sized offset clears head/knee contours;
        # the same prop and its verified308/309 contacts remain unchanged.
        return {'hero':{'offset_px':(0,8)}}
    if 335<=frame<=338:
        return {'hero':{'ground_z':4.8,'support_beam_y':9.25}}
    if 341<=frame<=342:
        return {'hero':{'ground_z':4.8,'support_beam_y':14.5,'support_beam_edge':'near'}}
    if 343<=frame<=345:
        return {'hero':{'ground_z':4.8,'support_beam_y':14.5}}
    if 249<=frame<=282:
        return {'hero':{'ground_surface_object':'V2 continuous layered debris terrain','ground_clearance':.005}}
    return None

def embed_sources(scene, shot):
    for name,raw in SOURCE_SNAPSHOT.items():
        block=bpy.data.texts.new('SOURCE_'+name)
        block.write(raw.decode('utf-8'))
    scene['shot_id']=shot
    scene['source_sha256_manifest']=json.dumps({name:hashlib.sha256(raw).hexdigest() for name,raw in SOURCE_SNAPSHOT.items()},sort_keys=True)

def build_shot(shot, args):
    row=next(x for x in SHOTS if x[0]==shot)
    film_actors._SYSTEMS.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene;scene.name='DREAM_HOUSE_V2_'+shot
    profile=configure(scene,args);scene.frame_start=row[1];scene.frame_end=row[2]
    scene.frame_set(row[1])
    env=build_environment(shot,(row[1]+row[2])//2)
    profile['transparent_max_bounces']=scene.cycles.transparent_max_bounces
    scene['controlled_render_profile']=str(profile)
    camera=install_camera(scene,shot)
    if shot=='S05':
        scene.render.use_motion_blur=True
        scene.render.motion_blur_shutter=.45
    actor_records=film_actors.bake_film_actors(scene,range(row[1],row[2]+1),camera,character_placement)
    if shot=='S08':
        # Match the camera's held180.5 guard. The screen-bound drawing must
        # not begin drifting while the background camera is still held.
        scene.frame_set(180);bpy.context.view_layer.update()
        for group in film_actors._SYSTEMS.get(scene.as_pointer(),{}).values():
            for drawing in group:
                for prop in ['location','rotation_quaternion','scale']:
                    drawing.root.keyframe_insert(data_path=prop,frame=180.5)
    # Filled native art can cast its actual silhouette into the 3D scene. It
    # retains emission/unlit artwork; no face texture or bitmap shadow is used.
    if shot not in {'S01','S02','S03','S04','S05','S06','S08','S09'}:
        for obj in scene.objects:
            if obj.type=='CURVE' and obj.get('authored_curve') and obj.get('shape_role')=='flat authored fill' and hasattr(obj,'visible_shadow'):
                obj.visible_shadow=True
    scene.frame_set(row[1]);bpy.context.view_layer.update()
    embed_sources(scene,shot)
    return scene, {'shot':shot,'range':[row[1],row[2]],'environment_state':env['state'],
                   'camera_hypothesis':camera_spec(shot,(row[1]+row[2])//2),
                   'camera_motion_evidence':json.loads(scene['camera_motion_evidence']) if 'camera_motion_evidence' in scene else None,
                   'actor_frame_records':actor_records,'render_profile':profile,
                   'quality_status':'TECHNICAL_BUILD_ONLY_NOT_VISUAL_PASS'}

def render_auxiliary(args, out):
    """Render the new native plates used by the measured two-stage dissolve.

    No old scene, screenshot, source frame or generated image is accepted as
    an input. Every plate is rendered from the current frozen scene modules.
    """
    records=[]
    def render(path,frame,kind):
        path.parent.mkdir(parents=True,exist_ok=True)
        scene=bpy.context.scene;scene.frame_set(frame);bpy.context.view_layer.update()
        scene.render.filepath=str(path);t=time.monotonic();bpy.ops.render.render(write_still=True)
        records.append({'path':str(path.relative_to(out)),'frame':frame,'kind':kind,
                        'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                        'render_wall_seconds':time.monotonic()-t})
    film_actors._SYSTEMS.clear();bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene;scene.name='V2 NEW NATIVE HERO DISSOLVE';configure(scene,args)
    camera=install_camera(scene,'S08',range(141,186));scene.frame_start=141;scene.frame_end=161
    film_actors.install_actor_for_frame(scene,155,camera,force_stage='S08_PERFECT')
    # Extend the normal state visible at155 back to141. State-specific speech
    # channels remain independent; do not reveal all alternate mouth drawings.
    scene.frame_set(155)
    for ob in scene.objects:
        if ob.get('authored_curve') and not ob.hide_render:
            for frame in [141,154]:
                ob.hide_render=False;ob.hide_viewport=False
                ob.keyframe_insert('hide_render',frame=frame);ob.keyframe_insert('hide_viewport',frame=frame)
    for frame in range(141,162):
        film_actors.install_actor_for_frame(scene,frame,camera,force_stage='S08_PERFECT')
    scene.render.film_transparent=True;embed_sources(scene,'AUX_HERO_141_161')
    if not args.no_save_blend:
        bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'DREAM_HOUSE_V2_AUX_HERO.blend'),compress=True)
    for frame in range(141,162):render(out/'hero_plates'/f'frame_{frame:04d}.png',frame,'own native RGBA artwork')
    film_actors._SYSTEMS.clear();bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene;configure(scene,args);build_environment('S08',155);install_camera(scene,'S08')
    render(out/'park_plate_0155.png',155,'own clean park without characters')
    film_actors._SYSTEMS.clear();bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene;configure(scene,args);build_environment('S07',135)
    install_camera(scene,'S07',range(118,162));embed_sources(scene,'AUX_WAREHOUSE_155_161')
    if not args.no_save_blend:
        bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'DREAM_HOUSE_V2_AUX_WAREHOUSE.blend'),compress=True)
    for frame in range(155,162):render(out/'warehouse_plates'/f'frame_{frame:04d}.png',frame,'own continuing warehouse camera')
    (out/'auxiliary_build_receipt.json').write_text(json.dumps({'status':'ACTUAL_NEW_FOUNDATION_PLATES_REQUIRE_FINISH_QA','files':records,'source_hashes':{n:hashlib.sha256(v).hexdigest() for n,v in SOURCE_SNAPSHOT.items()}},indent=2)+'\n')
    return records

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',required=True)
    parser.add_argument('--start',type=int,default=1);parser.add_argument('--end',type=int,default=599)
    parser.add_argument('--probe',default='')
    parser.add_argument('--width',type=int,default=1080);parser.add_argument('--height',type=int,default=1920)
    parser.add_argument('--samples',type=int,default=32)
    parser.add_argument('--no-save-blend',action='store_true')
    parser.add_argument('--only-build',action='store_true')
    parser.add_argument('--hero-plate',action='store_true',help='Render new native dissolve auxiliary passes as well as requested beauty frames')
    argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    args=parser.parse_args(argv)
    frames=sorted(set(map(int,args.probe.split(',')))) if args.probe else list(range(args.start,args.end+1))
    if not frames or frames[0]<1 or frames[-1]>599:raise ValueError('Frame request outside complete599-frame source')
    if args.width*16!=args.height*9:raise ValueError('Output must retain source9:16 aspect')
    out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=True)
    for name,raw in SOURCE_SNAPSHOT.items():
        path=out/'source_snapshot'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    grouped={}
    for frame in frames:grouped.setdefault(shot_for_frame(frame)[0],[]).append(frame)
    receipt={'schema':1,'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
             'scope':'SINGLE_V2_FOUNDATION','frames_requested':frames,'dimensions':[args.width,args.height],
             'fps':24,'samples':args.samples,'source_hashes':{n:hashlib.sha256(v).hexdigest() for n,v in SOURCE_SNAPSHOT.items()},
             'shots':[],'rendered_frames':[],'status':'RUNNING'}
    for shot,shot_frames in grouped.items():
        t=time.monotonic();scene,record=build_shot(shot,args)
        record['build_wall_seconds']=time.monotonic()-t
        if not args.no_save_blend:
            t=time.monotonic();bpy.ops.file.pack_all()
            scene.frame_set(shot_frames[0])
            blend=out/f'DREAM_HOUSE_V2_{shot}.blend'
            bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
            record['blend']={'path':blend.name,'bytes':blend.stat().st_size,
                             'sha256':hashlib.sha256(blend.read_bytes()).hexdigest(),
                             'pack_and_save_wall_seconds':time.monotonic()-t}
        if not args.only_build:
            for frame in shot_frames:
                scene.frame_set(frame);bpy.context.view_layer.update()
                path=out/f'frame_{frame:04d}.png';scene.render.filepath=str(path)
                t=time.monotonic();bpy.ops.render.render(write_still=True)
                receipt['rendered_frames'].append({'frame':frame,'shot':shot,'path':path.name,
                    'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size,
                    'render_wall_seconds':time.monotonic()-t})
        receipt['shots'].append(record)
        (out/'foundation_build_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    if args.hero_plate and not args.only_build:
        receipt['auxiliary_files']=render_auxiliary(args,out)
    receipt['status']='TECHNICAL_PASS_VISUAL_NOT_REVIEWED'
    receipt['ended_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    (out/'foundation_build_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'status':receipt['status'],'shots':list(grouped),'frames_rendered':len(receipt['rendered_frames'])}))

if __name__=='__main__':main()
