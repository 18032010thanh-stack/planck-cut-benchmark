"""Integrate corrected hero cars into the new V2 room at actual shot cameras."""
import bpy,sys,math,time,json,hashlib,argparse
from pathlib import Path
from mathutils import Vector
BASE=Path(__file__).resolve().parent;sys.path.insert(0,str(BASE));sys.path.insert(0,str(BASE.parent/'candidatecar_v3'))
from architecture_v3 import build_shell
from materials.materials import shell_materials
from scene_lighting import setup_lighting
from street_v3 import build_surroundings
from hero_cars import build_gtr,build_nsx
p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--frames',default='489,516');p.add_argument('--width',type=int,default=540);p.add_argument('--samples',type=int,default=16);p.add_argument('--interiors',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
source_paths=[BASE/x for x in ['architecture_v3.py','materials/materials.py','scene_lighting.py','street_v3.py','asset_import.py','render_garage_probe.py','exteriors_v3.py']]+[BASE.parent/'candidatecar_v3/hero_cars.py']
snapshot={str(x.relative_to(BASE.parent)):x.read_bytes() for x in source_paths};t0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=a.samples;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=4;s.render.resolution_x=a.width;s.render.resolution_y=round(a.width*16/9);s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.fps=24;s.frame_start=1;s.frame_end=599;s.view_settings.view_transform='Standard';s.view_settings.look='Medium High Contrast'
shell=build_shell(exterior=True,material_set=shell_materials());build_surroundings(True);setup_lighting('clean',489)
bpy.data.objects['V2 rolling shutter control'].location.z=1.10
gtr,gtr_objects=build_gtr(corrected=True);nsx,nsx_objects=build_nsx(corrected=True)
gtr.location=(1.55,6.60,0);nsx.location=(-1.25,6.60,0);gtr.rotation_euler.z=nsx.rotation_euler.z=math.pi
if a.interiors:
    from interiors_v3 import build_bed,build_desk,build_gym
    bed=build_bed();bed['root'].location=(1.25,16.5,0)
    desk=build_desk();desk['root'].location=(3.6,14.0,0);desk['root'].rotation_euler.z=-math.pi/2
    gym=build_gym();gym['root'].location=(-1.45,16.0,0)
    bpy.context.view_layer.update()
    pullup=gym['anchors'].get('wall_pullup')
    if pullup:
        mw=pullup.matrix_world.copy();mw.translation.y=17.92;pullup.matrix_world=mw
    snapshot['foundation/interiors_v3.py']=(BASE/'interiors_v3.py').read_bytes()
d=bpy.data.cameras.new('V2 new garage actual-shot camera');cam=bpy.data.objects.new(d.name,d);s.collection.objects.link(cam);s.camera=cam;d.sensor_fit='VERTICAL';d.sensor_height=36;d.clip_start=.05
camera_specs={489:{'position':(3.55,2.0,1.75),'target':(-1.3,16.0,2.10),'lens_mm':20.5},516:{'position':(.8,11.3,1.50),'target':(-1.3,0,.80),'lens_mm':21.0}}
for name,raw in snapshot.items():bpy.data.texts.new('SOURCE_'+name).write(raw.decode())
bpy.ops.file.pack_all();records=[];build_seconds=time.time()-t0
for frame in map(int,a.frames.split(',')):
    c=camera_specs[frame];s.frame_set(frame);cam.location=c['position'];cam.rotation_euler=(Vector(c['target'])-cam.location).to_track_quat('-Z','Y').to_euler();d.lens=c['lens_mm'];dest=out/f'frame_{frame:04d}.png';s.render.filepath=str(dest)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/f'V2_GARAGE_{frame}.blend'),compress=True)
    t=time.time();bpy.ops.render.render(write_still=True);records.append({'frame':frame,'camera':c,'render_wall_seconds':time.time()-t,'png_sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
(out/'GARAGE_PROBE_RECEIPT.json').write_text(json.dumps({'status':'INTEGRATED_GARAGE_CANDIDATE_NOT_PASS','source_hashes':{n:hashlib.sha256(v).hexdigest() for n,v in snapshot.items()},'source_binding':'source bytes captured before build; exact text embedded','build_and_pack_seconds':build_seconds,'dimensions':[s.render.resolution_x,s.render.resolution_y],'engine':'CYCLES','samples':a.samples,'interiors_included':a.interiors,'cars':{'R35_position':list(gtr.location),'NSX_position':list(nsx.location),'orientation':'front +Y, both imported models authored front -Y and rotated180deg'},'records':records,'limitations':['Camera values are reference-informed perspective hypotheses, require actual comparison','Characters are not included in this environment/car probe','Final grading/effects not applied']},indent=2)+'\n')
