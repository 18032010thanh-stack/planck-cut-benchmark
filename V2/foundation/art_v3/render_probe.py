"""Open an existing packed environment; replace old actor art for V2 art probes.

This runner never executes the embedded baseline builder. New2D artwork is
authored in drawing.py; reference images are not opened by this renderer.
"""
import argparse,hashlib,json,sys,time
from pathlib import Path
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));sys.path.insert(0,str(HERE.parents[2]/'shared/tools'))
from drawing import hero_cross24,hero_grimace194,hero_profile588,friend_profile588
from render_profile import apply_cycles_profile

p=argparse.ArgumentParser();p.add_argument('--scene',required=True);p.add_argument('--output',required=True)
p.add_argument('--frame',type=int,default=24);p.add_argument('--width',type=int,default=540);p.add_argument('--height',type=int,default=960)
p.add_argument('--samples',type=int,default=16);p.add_argument('--save-blend',action='store_true')
p.add_argument('--depth',type=float,default=None)
p.add_argument('--ground-z',type=float,default=.005)
args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
started=time.time();bpy.context.preferences.filepaths.use_scripts_auto_execute=False
bpy.ops.wm.open_mainfile(filepath=str(Path(args.scene).resolve()),use_scripts=False,load_ui=False)
sc=bpy.context.scene;sc.frame_set(args.frame);bpy.context.view_layer.update()
camera_before={'matrix':[list(r)for r in sc.camera.matrix_world],'lens':sc.camera.data.lens}
actors=['HERO_OUTDOOR','HERO_BACK','HERO_RENOVATE','HERO_RENOVATE_BACK','HERO_AT_DOOR','HERO_AT_DOOR_BACK','FRIEND_AT_DOOR','HERO_FINAL','FRIEND_FINAL']
hidden=[];old_objects=set()
for name in actors:
    root=sc.objects.get(name)
    if not root:continue
    old_objects.update([root]+list(root.children_recursive))
for ob in sc.objects:
    if ob.get('source_asset')=='casual-walker':old_objects.add(ob)
people=bpy.data.collections.get('people')
if people:old_objects.update(people.all_objects)
for ob in old_objects:
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            if fc.data_path in {'hide_render','hide_viewport'}:fc.mute=True
    ob.hide_render=True;hidden.append(ob.name)
sc.render.resolution_x=args.width;sc.render.resolution_y=args.height;sc.render.resolution_percentage=100
sc.render.engine='CYCLES';profile=apply_cycles_profile(sc,args.samples,True,threads=4)
art_depth=args.depth if args.depth is not None else float(sc.camera.data.dof.focus_distance)
ground_anchors={}
def depth_at_ground(screen):
    vv=sc.camera.data.view_frame(scene=sc)
    hx=max(abs(v.x/v.z)for v in vv);hy=max(abs(v.y/v.z)for v in vv)
    local=Vector(((screen[0]/540-.5)*2*hx,(.5-screen[1]/960)*2*hy,-1))
    ray=sc.camera.matrix_world.to_3x3()@local;origin=sc.camera.matrix_world.translation
    if ray.z>=0:raise ValueError('Requested sole screen anchor does not point toward ground')
    depth=(args.ground_z-origin.z)/ray.z
    if depth<=0:raise ValueError('Ground intersection is behind camera')
    ground_anchors[str(screen)]={'screen_canvas':screen,'world':list(origin+ray*depth),'depth_m':depth,'ground_z':args.ground_z}
    return depth
if args.frame==24:art=hero_cross24(sc,art_depth)
elif args.frame==194:art=hero_grimace194(sc,art_depth)
elif args.frame==588:
    red_depth=art_depth if args.depth is not None else depth_at_ground([155,692.5])
    green_depth=art_depth if args.depth is not None else depth_at_ground([350,720])
    art=[hero_profile588(sc,red_depth),friend_profile588(sc,green_depth)]
else:raise ValueError('Only authored frame24,194 and588 are implemented in this foundation probe')
arts=art if isinstance(art,list)else[art]
for file in ['drawing.py','render_probe.py']:
    tx=bpy.data.texts.get(file) or bpy.data.texts.new(file);tx.clear();tx.write((HERE/file).read_text())
if args.save_blend:
    bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'V2_ART_V3_FOUNDATION.blend'),compress=True)
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.color_depth='8'
sc.render.filepath=str(out/f'frame_{args.frame:04d}.png');render_start=time.time();bpy.ops.render.render(write_still=True)
report={'stage':'ART_FOUNDATION_PROBE_NOT_FINAL','variant':'V2_HYBRID_AFTER_USER_SCOPE_CHANGE','frame':args.frame,'method':'Original authored native cubic Bézier fill curves and ink curves; no old Cartoon/poly drawing geometry',
 'art_source_sha256':sha(HERE/'drawing.py'),'runner_sha256':sha(HERE/'render_probe.py'),'environment_scene_sha256':sha(args.scene),
 'render_png_sha256':sha(sc.render.filepath),'reference_pixels_in_scene':False,'auto_trace_used':False,'embedded_baseline_builder_executed':False,
 'dimensions':[args.width,args.height],'art_depth_m':art_depth,'profile_ground_anchors':ground_anchors,'profile':profile,'render_seconds':round(time.time()-render_start,3),'total_seconds':round(time.time()-started,3),
 'authored_curve_objects':sum(len(a.layers)for a in arts),'control_groups':{a.name:sorted(a.groups)for a in arts},'old_actor_objects_hidden':len(hidden),
 'camera_matrix_lens_unchanged':camera_before=={'matrix':[list(r)for r in sc.camera.matrix_world],'lens':sc.camera.data.lens},
 'full_replacement_animation_complete':False,'limitations':'Only actual authored gate poses are implemented. Environment/camera remain baseline and are explicitly ENVIRONMENT_FAIL; this image tests artwork.'}
(out/'RENDER_METRICS.json').write_text(json.dumps(report,indent=2)+'\n');print('R23_ART_PROBE',json.dumps(report),flush=True)
