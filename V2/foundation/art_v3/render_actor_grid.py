"""Lightweight actual Blender drawing grid; no environment impersonation.

Neutral background is diagnostic only. All images are native curve renders.
No reference raster is opened by this script or by the actor implementation.
"""
import argparse,hashlib,json,sys,time
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from film_actors import install_actor_for_frame,save_art_library,bake_film_actors
p=argparse.ArgumentParser();p.add_argument('--output',required=True)
p.add_argument('--frames',default='7,24,45,60,105,170,192,194,196,255,270,287,293,310,343,358,391,423,439,461,516,588,589,598')
p.add_argument('--width',type=int,default=360);p.add_argument('--height',type=int,default=640);p.add_argument('--samples',type=int,default=8)
p.add_argument('--bake-all',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
source_names=['drawing.py','poses.py','motion.py','expressions.py','expressions_dialogue.py','film_actors.py','render_actor_grid.py'];sources={n:(HERE/n).read_text()for n in source_names};hashes={n:hashlib.sha256(s.encode()).hexdigest()for n,s in sources.items()}
for n,s in sources.items():(out/n).write_text(s)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=a.samples;sc.cycles.use_adaptive_sampling=False;sc.cycles.use_denoising=False
sc.render.threads_mode='FIXED';sc.render.threads=2;sc.render.resolution_x=a.width;sc.render.resolution_y=a.height;sc.render.resolution_percentage=100
sc.render.fps=24;sc.frame_start=1;sc.frame_end=599;sc.view_settings.view_transform='Standard';sc.view_settings.look='Medium High Contrast';sc.view_settings.exposure=-.15;sc.view_settings.gamma=1
world=bpy.data.worlds.new('NEUTRAL ART DIAGNOSTIC');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.16,.17,.19,1);world.node_tree.nodes['Background'].inputs[1].default_value=.7;sc.world=world
camdata=bpy.data.cameras.new('ART GRID DIAGNOSTIC CAMERA');cam=bpy.data.objects.new('ART GRID DIAGNOSTIC CAMERA',camdata);sc.collection.objects.link(cam);cam.location=(0,-6,2.2);cam.rotation_euler=(Vector((0,0,1.1))-cam.location).to_track_quat('-Z','Y').to_euler();camdata.lens=35;camdata.dof.use_dof=False;camdata.dof.focus_distance=4;sc.camera=cam
frames=[int(x)for x in a.frames.split(',')if x];coverage=[]
if a.bake_all:coverage=bake_film_actors(sc,range(1,600),cam)
report={'status':'ACTOR_ONLY_DIAGNOSTIC_ENVIRONMENT_NOT_INCLUDED','source_hashes':hashes,'dimensions':[a.width,a.height],
        'samples':a.samples,'reference_pixels_used':False,'native_data_only':True,'renders':[],'coverage':coverage}
for f in frames:
    rows=install_actor_for_frame(sc,f,cam,bake=True);sc.frame_set(f);bpy.context.view_layer.update()
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.film_transparent=False;sc.render.filepath=str(out/f'frame_{f:04d}.png')
    t=time.time();bpy.ops.render.render(write_still=True);row={'frame':f,'seconds':round(time.time()-t,3),'actors':rows,'png_sha256':sha(sc.render.filepath),'source_hashes':hashes};report['renders'].append(row)
    (out/'ACTOR_GRID_RECEIPT.json').write_text(json.dumps(report,indent=2));print('ACTOR_GRID',json.dumps(row),flush=True)
save_art_library(sc,out/'V2_ART_V3_FILM_ACTORS.blend',source_texts=sources)
sc['art_v3_source_hashes']=json.dumps(hashes);sc['environment_status']='NEUTRAL DIAGNOSTIC ONLY';bpy.ops.wm.save_as_mainfile(filepath=str(out/'V2_ART_V3_NEUTRAL_REPLAY.blend'),compress=True)
report['art_library']={'sha256':sha(out/'V2_ART_V3_FILM_ACTORS.blend'),'bytes':(out/'V2_ART_V3_FILM_ACTORS.blend').stat().st_size};report['neutral_scene_sha256']=sha(out/'V2_ART_V3_NEUTRAL_REPLAY.blend');(out/'ACTOR_GRID_RECEIPT.json').write_text(json.dumps(report,indent=2))
