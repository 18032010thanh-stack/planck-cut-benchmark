"""Actual-shot shell render. Layout diagnostic only; not a finished-scene claim."""
import bpy,sys,json,time,hashlib,argparse
from pathlib import Path
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
from architecture_v3 import build_shell,set_camera,area
p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--frames',default='135,358');p.add_argument('--width',type=int,default=540);p.add_argument('--samples',type=int,default=16);p.add_argument('--materials',action='store_true')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out=Path(a.output);out.mkdir(parents=True,exist_ok=True);records=[]
for frame in map(int,a.frames.split(',')):
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=a.samples;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=4
    s.render.resolution_x=a.width;s.render.resolution_y=round(a.width*16/9);s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.fps=24;s.frame_start=1;s.frame_end=599;s.frame_set(frame)
    s.view_settings.view_transform='Standard';s.view_settings.look='Medium High Contrast';s.world=bpy.data.worlds.new('V2 blockout daylight');s.world.use_nodes=True;s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.65,.72,.83,1);s.world.node_tree.nodes.get('Background').inputs[1].default_value=.6
    mats=None
    if a.materials:
        from materials.materials import shell_materials
        mats=shell_materials()
    build_shell(exterior=frame==135,material_set=mats);set_camera('S07_F135' if frame==135 else 'S13_F358')
    if a.materials:
        from asset_import import import_asset
        for loc,height,angle in [((7,6,0),9,.4),((8,13,0),10,2.3),((-7,-1,0),10,1.2)]:
            import_asset('plane-tree',loc,target_height=height,rotation=angle)
    if frame!=135:
        area('V2 window-side daylight',(6.5,7,3.5),(0,10,1),4300,4)
        area('V2 doorway daylight',(1,-2,3.2),(0,12,2),2600,5)
        for yy,xx in [(10.35,-2.2),(17.3,-1.9),(17.3,1.9)]:area('V2 real pendant illumination',(xx,yy,4.02),(xx,yy,0),35,2.0)
    from mathutils import Vector
    d=bpy.data.lights.new('V2 afternoon sun','SUN');d.energy=1.7 if frame==135 else 3.0;d.angle=.06;o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o);o.rotation_euler=Vector((-9,7,-10)).to_track_quat('-Z','Y').to_euler()
    for f in [BASE/'architecture_v3.py',BASE/'render_layout_probe.py']:
        bpy.data.texts.load(str(f))
    dest=out/f'frame_{frame:04d}.png';s.render.filepath=str(dest)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/f'layout_{frame:04d}.blend'),compress=True)
    start=time.time();bpy.ops.render.render(write_still=True);records.append({'frame':frame,'render_wall_seconds':time.time()-start,'png_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'width':s.render.resolution_x,'height':s.render.resolution_y})
(out/'LAYOUT_PROBE_RECEIPT.json').write_text(json.dumps({'status':'LAYOUT_ONLY_NOT_VISUAL_PASS','source_sha256':hashlib.sha256((BASE/'architecture_v3.py').read_bytes()).hexdigest(),'blender':bpy.app.version_string,'engine':'CYCLES','samples':a.samples,'records':records},indent=2)+'\n')
