import bpy,sys,math,json,time,argparse
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import hero_cars
p=argparse.ArgumentParser();p.add_argument('--output',default=str(HERE/'base_import'));p.add_argument('--corrected',action='store_true');p.add_argument('--samples',type=int,default=16);p.add_argument('--width',type=int,default=540);p.add_argument('--height',type=int,default=960);p.add_argument('--only',default='489,516');p.add_argument('--save',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--'in sys.argv else [])
OUT=Path(a.output);OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=a.samples;S.cycles.use_denoising=True;S.cycles.denoiser='OPENIMAGEDENOISE';S.cycles.max_bounces=8;S.cycles.transparent_max_bounces=12;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.03;S.render.threads_mode='FIXED';S.render.threads=4
S.render.resolution_x=a.width;S.render.resolution_y=a.height;S.render.resolution_percentage=100;S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGBA';S.render.film_transparent=True
S.world=bpy.data.worlds.new('car_probe_world');S.world.use_nodes=True;S.world.node_tree.nodes['Background'].inputs[0].default_value=(.14,.15,.16,1);S.world.node_tree.nodes['Background'].inputs[1].default_value=.35
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=0
root,obs=hero_cars.build_gtr(corrected=a.corrected);nsx,nsobs=hero_cars.build_nsx(corrected=a.corrected)
root.location=(-1.15,0,0);nsx.location=(1.25,0,0)
def area(name,loc,target,power,size,sy):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='RECTANGLE';d.size=size;d.size_y=sy;o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
area('window_source_left',(-4,-1,2.8),(0,0,.5),550,4,3)
area('ceiling_strip_1',(0,-1,4.5),(0,-1,0),360,5,.16)
area('ceiling_strip_2',(0,2,4.5),(0,2,0),330,5,.16)
area('soft_rear',(1,5,2.5),(0,0,.6),200,4,3)
# A neutral diagnostic floor and wall reflectors are not proposed film architecture.
floor=hero_cars.principled('diagnostic grey floor',(.42,.43,.44),0,.66)
bpy.ops.mesh.primitive_plane_add(size=60,location=(0,0,-.002));bpy.context.object.name='Diagnostic floor';bpy.context.object.data.materials.append(floor)
camera=bpy.data.cameras.new('Car optical inspection camera');cam=bpy.data.objects.new('Car optical inspection camera',camera);S.collection.objects.link(cam);S.camera=cam;camera.sensor_width=36
def shot(f):
    if f==489:
        cam.location=(-3.45,4.55,2.35);target=Vector((-.65,-.2,1.32));camera.lens=28
    else:
        cam.location=(-.1,-5.85,1.95);target=Vector((-.02,.1,1.14));camera.lens=29
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
metrics=[]
for f in [int(x)for x in a.only.split(',')]:
    shot(f);S.frame_set(f);S.render.filepath=str(OUT/f'frame_{f:04d}.png');t=time.time();bpy.ops.render.render(write_still=True);metrics.append({'frame':f,'render_seconds':time.time()-t,'camera_location':list(cam.location),'camera_euler':list(cam.rotation_euler),'camera_lens':camera.lens})
if a.save:
    bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'CAR_V3.blend'))
(OUT/'metrics.json').write_text(json.dumps({'scope':'car-only same-side/front inspection; neutral diagnostic stage, not final film frames','corrected':a.corrected,'source_module':str(HERE/'hero_cars.py'),'frames':metrics,'imported_meshes':len(obs)+len(nsobs),'authored_correction_meshes':len([o for o in bpy.data.objects if o.type=='MESH' and o.get('source_asset')=='V3_CUSTOM_CAR_CORRECTION'])},indent=2))
