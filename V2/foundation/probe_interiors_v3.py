import bpy,sys,json,time,hashlib,argparse
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import interiors_v3 as I
p=argparse.ArgumentParser();p.add_argument('--output',default=str(HERE/'interiors_r01'));p.add_argument('--only',default='bed,desk,gym');p.add_argument('--samples',type=int,default=16);p.add_argument('--width',type=int,default=540);p.add_argument('--height',type=int,default=960);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]if'--'in sys.argv else[])
OUT=Path(a.output);OUT.mkdir(parents=True,exist_ok=True);report={'scope':'Provisional object-only actual Blender probes. Camera and room are not film layout.','module_sha256':hashlib.sha256((HERE/'interiors_v3.py').read_bytes()).hexdigest(),'groups':[]}
for group in a.only.split(','):
    bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;g=getattr(I,'build_'+group)();root=g['root'];bpy.context.view_layer.update()
    S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=a.samples;S.cycles.use_denoising=True;S.cycles.denoiser='OPENIMAGEDENOISE';S.cycles.max_bounces=8;S.cycles.transparent_max_bounces=12;S.render.threads_mode='FIXED';S.render.threads=4
    S.render.resolution_x=a.width;S.render.resolution_y=a.height;S.render.resolution_percentage=100;S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGB';S.render.film_transparent=False
    S.world=bpy.data.worlds.new('Diagnostic neutral world');S.world.use_nodes=True;S.world.node_tree.nodes['Background'].inputs[0].default_value=(.12,.13,.14,1);S.world.node_tree.nodes['Background'].inputs[1].default_value=.35
    S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast'
    floor=I.mat('Diagnostic floor grey',(.37,.39,.40),.7);dummy=I.anchor('Diagnostic floor root',S.collection);I.box(dummy,'Diagnostic floor',(0,0,-.04),(200,200,.08),floor,0)
    for name,loc,power,size in [('window',(-3,-2,3.2),400,4),('ceiling',(1,1,4),260,3),('fill',(3,-1,2),110,3)]:
        d=bpy.data.lights.new('Diagnostic '+name,'AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new(d.name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,.5))-o.location).to_track_quat('-Z','Y').to_euler()
    d=bpy.data.cameras.new('Diagnostic object camera');c=bpy.data.objects.new(d.name,d);S.collection.objects.link(c);S.camera=c
    if group=='bed':f=555;c.location=(2.8,-3.6,2.5);target=(0,0,.54);d.lens=45
    elif group=='desk':f=574;c.location=(-2.9,-3.9,2.4);target=(.25,0,.80);d.lens=45
    else:f=540;c.location=(4.5,-5.4,3.6);target=(-.25,0,1.05);d.lens=43
    c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler();S.render.filepath=str(OUT/f'frame_{f:04d}.png');t=time.time();bpy.ops.render.render(write_still=True)
    points=[o.matrix_world@Vector(p)for o in g['objects']if o.type in ('MESH','FONT')for p in o.bound_box];lo=[min(p[i]for p in points)for i in range(3)];hi=[max(p[i]for p in points)for i in range(3)]
    report['groups'].append({'group':group,'frame':f,'seconds':time.time()-t,'min':lo,'max':hi,'dimensions':[hi[i]-lo[i]for i in range(3)],'source_models':g['source_models'],'source_objects':sum(o.get('source_asset')in g['source_models']for o in g['objects']),'authored_objects':sum(o.get('source_asset')=='INTERIOR_V3_CUSTOM'for o in g['objects'])})
    txt=bpy.data.texts.new('INTERIORS_V3_SOURCE.py');txt.write((HERE/'interiors_v3.py').read_text());bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(group.upper()+'_V3.blend')))
(OUT/'PROBE_RECEIPT.json').write_text(json.dumps(report,indent=2))
