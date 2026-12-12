"""Actual Blender pose probes; no reference pixels and no copied environment saves."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));sys.path.insert(0,str(HERE.parents[2]/'shared/tools'))
from render_profile import apply_cycles_profile
from poses import medium_hero,jackpot_kneel
from motion import ground_depth
p=argparse.ArgumentParser();p.add_argument('--scene',required=True);p.add_argument('--output',required=True)
p.add_argument('--frames',default='60,105,170,255');p.add_argument('--width',type=int,default=360);p.add_argument('--height',type=int,default=640);p.add_argument('--samples',type=int,default=16)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
sources={n:(HERE/n).read_text()for n in ['drawing.py','poses.py','motion.py','render_pose_grid.py']}
hashes={n:hashlib.sha256(s.encode()).hexdigest()for n,s in sources.items()}
for n,s in sources.items():(out/n).write_text(s)
bpy.ops.wm.open_mainfile(filepath=str(Path(a.scene).resolve()),use_scripts=False,load_ui=False);sc=bpy.context.scene
sc.render.resolution_x=a.width;sc.render.resolution_y=a.height;sc.render.resolution_percentage=100;sc.render.engine='CYCLES'
profile=apply_cycles_profile(sc,a.samples,True,threads=4)
old=set(bpy.data.collections['people'].all_objects) if bpy.data.collections.get('people') else set()
old.update(ob for ob in sc.objects if ob.get('source_asset')=='casual-walker')
for ob in old:
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            if fc.data_path in {'hide_render','hide_viewport'}:fc.mute=True
    ob.hide_render=True
report={'stage':'POSE_GRID_FOUNDATION_ENVIRONMENT_FAIL','source_hashes':hashes,'input_scene_sha256':sha(a.scene),
        'dimensions':[a.width,a.height],'profile':profile,'reference_pixels_used':False,'renders':[]}
previous=[]
for f in [int(x)for x in a.frames.split(',')]:
    for ob in previous:ob.hide_render=True
    sc.frame_set(f);bpy.context.view_layer.update();depth=float(sc.camera.data.dof.focus_distance)
    if f==60:d=medium_hero(sc,depth,'dismiss',f)
    elif f==105:d=medium_hero(sc,depth,'shrug',f)
    elif f==170:d=medium_hero(sc,depth,'perfect',f)
    elif f==255:
        try:depth=ground_depth(sc,(216,836))
        except ValueError:pass
        d=jackpot_kneel(sc,depth,f)
    else:raise ValueError('Pose not implemented: '+str(f))
    previous=d.layers
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.filepath=str(out/f'frame_{f:04d}.png')
    t=time.time();bpy.ops.render.render(write_still=True)
    row={'frame':f,'seconds':round(time.time()-t,3),'png_sha256':sha(sc.render.filepath),'depth_m':depth,'authored_curves':len(d.layers),'source_hashes':hashes}
    report['renders'].append(row);(out/'POSE_RENDER_METRICS.json').write_text(json.dumps(report,indent=2))
    print('POSE_RENDER',json.dumps(row),flush=True)
