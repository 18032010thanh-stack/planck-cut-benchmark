"""Render clean authored motion, then support saved-scene replay without builder."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));sys.path.insert(0,str(HERE.parents[2]/'shared/tools'))
from render_profile import apply_cycles_profile

p=argparse.ArgumentParser()
p.add_argument('--scene',required=True);p.add_argument('--output',required=True)
p.add_argument('--frames',default='589,598');p.add_argument('--width',type=int,default=540);p.add_argument('--height',type=int,default=960)
p.add_argument('--samples',type=int,default=16);p.add_argument('--ground-z',type=float,default=.005)
p.add_argument('--build-only',action='store_true');p.add_argument('--replay-scene',action='store_true')
p.add_argument('--no-save',action='store_true');p.add_argument('--save-art-library',action='store_true')
p.add_argument('--sequence',choices=['highfive','front','film'],default='highfive')
args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
sources={f:(HERE/f).read_text()for f in ['drawing.py','motion.py','expressions.py','render_motion.py']}
source_hashes={f:hashlib.sha256(txt.encode()).hexdigest()for f,txt in sources.items()}
for f,txt in sources.items():(out/f).write_text(txt)
started=time.time();bpy.context.preferences.filepaths.use_scripts_auto_execute=False
bpy.ops.wm.open_mainfile(filepath=str(Path(args.scene).resolve()),use_scripts=False,load_ui=False)
sc=bpy.context.scene;sc.render.resolution_x=args.width;sc.render.resolution_y=args.height;sc.render.resolution_percentage=100
sc.render.engine='CYCLES';profile=apply_cycles_profile(sc,args.samples,True,threads=4)
input_sha=sha(args.scene);hidden=[];placement={}
if not args.replay_scene:
    if args.sequence=='film':raise ValueError('film mode is saved native-scene replay only')
    from motion import highfive_582_599
    old=set()
    for rootname in ['HERO_OUTDOOR','HERO_BACK','HERO_RENOVATE','HERO_RENOVATE_BACK','HERO_AT_DOOR','HERO_AT_DOOR_BACK','FRIEND_AT_DOOR','HERO_FINAL','FRIEND_FINAL']:
        root=sc.objects.get(rootname)
        if root:old.update([root]+list(root.children_recursive))
    people=bpy.data.collections.get('people')
    if people:old.update(people.all_objects)
    old.update(ob for ob in sc.objects if ob.get('source_asset')=='casual-walker')
    for ob in old:
        if ob.animation_data and ob.animation_data.action:
            for fc in ob.animation_data.action.fcurves:
                if fc.data_path in {'hide_render','hide_viewport'}:fc.mute=True
        ob.hide_render=True;hidden.append(ob.name)
    if args.sequence=='highfive':arts,placement=highfive_582_599(sc,args.ground_z)
    else:
        from expressions import front_185_199
        arts,placement=front_185_199(sc)
    for f,txt in sources.items():
        tx=bpy.data.texts.get(f)or bpy.data.texts.new(f);tx.clear();tx.write(txt)
    sc['art_v3_source_hashes']=json.dumps(source_hashes)
    sc['art_v3_native_animation_coverage']='582–599 only; no handlers' if args.sequence=='highfive' else '185–199 only; no handlers'
    blend_name='V2_ART_V3_HIGHFIVE.blend' if args.sequence=='highfive' else 'V2_ART_V3_FRONT_STATES.blend'
    if args.save_art_library:
        for d in arts:d.root['art_v3_source_hashes']=json.dumps(source_hashes)
        datablocks={d.collection for d in arts}|{bpy.data.texts[n]for n in sources}
        bpy.data.libraries.write(str(out/blend_name.replace('.blend','_ART_LIBRARY.blend')),datablocks,fake_user=True,compress=True)
    if not args.no_save:
        bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/blend_name),compress=True)
else:
    if bpy.app.handlers.frame_change_pre or bpy.app.handlers.frame_change_post:raise RuntimeError('Unexpected replay handler')
    embedded=json.loads(sc.get('art_v3_source_hashes','{}'))
    source_hashes=embedded or source_hashes

curves=[ob for ob in sc.objects if ob.get('authored_curve')]
shape_objects=[ob for ob in curves if ob.data.shape_keys]
frames=[int(x)for x in args.frames.split(',')if x]
report={'stage':'ART_MOTION_DIAGNOSTIC_NOT_FINAL','variant':'V2_SINGLE_HYBRID_AFTER_SCOPE_CHANGE','source_hashes':source_hashes,
        'input_scene_sha256':input_sha,'dimensions':[args.width,args.height],'profile':profile,'old_actor_objects_hidden':len(hidden),
        'curve_objects':len(curves),'objects_with_native_shape_keys':len(shape_objects),
        'native_shape_keys':sum(len(ob.data.shape_keys.key_blocks)-1 for ob in shape_objects),
        'coverage':[min(frames),max(frames)]if args.replay_scene and frames else ([582,599] if args.sequence=='highfive' else [185,199]),'requested_frames':frames,'sequence':args.sequence,'contact_frame':589 if args.sequence=='highfive' else None,'recoil_frame':598 if args.sequence=='highfive' else None,'impact_flash_used':False,'reference_pixels_used':False,
        'replay_without_builder':args.replay_scene,'frame_change_handlers':0,'placement':placement,
        'limitations':('Neutral actor-state replay; environment, occlusion, physical prop contact and full-scene quality remain pending integration.' if args.sequence=='film' else 'Probe environment remains ENVIRONMENT_FAIL. Frame589 obscured source body is partly inferred from silhouette. This targeted replay does not establish full-film quality.'),'renders':[]}
if not args.build_only:
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.color_depth='8'
    for f in frames:
        sc.frame_set(f);bpy.context.view_layer.update()
        sc.render.filepath=str(out/f'frame_{f:04d}.png');t=time.time();bpy.ops.render.render(write_still=True)
        row={'frame':f,'seconds':round(time.time()-t,3),'png_sha256':sha(sc.render.filepath),'source_hashes':source_hashes}
        report['renders'].append(row);(out/'MOTION_RENDER_METRICS.json').write_text(json.dumps(report,indent=2)+'\n')
        print('ART_MOTION_FRAME',json.dumps(row),flush=True)
report['total_seconds']=round(time.time()-started,3)
(out/'MOTION_RENDER_METRICS.json').write_text(json.dumps(report,indent=2)+'\n')
print('ART_MOTION_REPORT',json.dumps({k:v for k,v in report.items()if k!='placement'}),flush=True)
