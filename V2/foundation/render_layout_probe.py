"""Actual-shot shell render. Layout diagnostic only; not a finished-scene claim."""
import bpy,sys,json,time,hashlib,argparse
from pathlib import Path
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
from architecture_v3 import build_shell,set_camera,area
p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--frames',default='135,358');p.add_argument('--width',type=int,default=540);p.add_argument('--samples',type=int,default=16)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out=Path(a.output);out.mkdir(parents=True,exist_ok=True);records=[]
for frame in map(int,a.frames.split(',')):
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=a.samples;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=4
    s.render.resolution_x=a.width;s.render.resolution_y=round(a.width*16/9);s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.fps=24;s.frame_start=1;s.frame_end=599;s.frame_set(frame)
    s.view_settings.view_transform='Standard';s.view_settings.look='Medium High Contrast';s.world=bpy.data.worlds.new('V2 blockout daylight');s.world.use_nodes=True;s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.65,.72,.83,1);s.world.node_tree.nodes.get('Background').inputs[1].default_value=.6
    build_shell(exterior=frame==135);set_camera('S07_F135' if frame==135 else 'S13_F358')
    area('V2 window-side daylight',(8,6,7),(0,8,1),1100,6)
    area('V2 doorway daylight',(1,-5,5),(0,12,2),900,5)
    d=bpy.data.lights.new('V2 afternoon sun','SUN');d.energy=2.0;d.angle=.08;o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o);o.rotation_euler=(.35,-.6,-.4)
    for f in [BASE/'architecture_v3.py',BASE/'render_layout_probe.py']:
        bpy.data.texts.load(str(f))
    dest=out/f'frame_{frame:04d}.png';s.render.filepath=str(dest)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/f'layout_{frame:04d}.blend'),compress=True)
    start=time.time();bpy.ops.render.render(write_still=True);records.append({'frame':frame,'render_wall_seconds':time.time()-start,'png_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'width':s.render.resolution_x,'height':s.render.resolution_y})
(out/'LAYOUT_PROBE_RECEIPT.json').write_text(json.dumps({'status':'LAYOUT_ONLY_NOT_VISUAL_PASS','source_sha256':hashlib.sha256((BASE/'architecture_v3.py').read_bytes()).hexdigest(),'blender':bpy.app.version_string,'engine':'CYCLES','samples':a.samples,'records':records},indent=2)+'\n')
