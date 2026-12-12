"""Actual F220 warehouse-content correction probe, not a scene quality PASS."""
import bpy,sys,time,json,hashlib,argparse
from pathlib import Path
from mathutils import Vector
BASE=Path(__file__).resolve().parent;sys.path.insert(0,str(BASE))
run_start=time.time()
source_snapshot={name:(BASE/name).read_bytes() for name in ['architecture_v3.py','ruin_v3.py','scene_lighting.py','asset_import.py','render_ruin_probe.py','materials/materials.py','exteriors_v3.py']}
layout_snapshot=(BASE.parents[1]/'shared/measurements/warehouse_layout.json').read_bytes()
from architecture_v3 import build_shell
from materials.materials import shell_materials
from ruin_v3 import build_ruin
from scene_lighting import setup_lighting
p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--width',type=int,default=540);p.add_argument('--samples',type=int,default=16);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=a.samples;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=4
s.render.resolution_x=a.width;s.render.resolution_y=round(a.width*16/9);s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.fps=24;s.frame_start=1;s.frame_end=599;s.frame_set(220);s.view_settings.view_transform='Standard';s.view_settings.look='Medium High Contrast'
shell=build_shell(material_set=shell_materials());ruin=build_ruin(shell);setup_lighting('ruin',220)
d=bpy.data.cameras.new('V2 actual F220 camera hypothesis');cam=bpy.data.objects.new(d.name,d);s.collection.objects.link(cam);s.camera=cam;cam.location=(-.2,1.8,1.9);cam.rotation_euler=(Vector((.5,13,1.0))-cam.location).to_track_quat('-Z','Y').to_euler();d.sensor_fit='VERTICAL';d.sensor_height=36;d.lens=22.0;d.clip_start=.05
for name,raw in source_snapshot.items():bpy.data.texts.new('SOURCE_'+name).write(raw.decode())
bpy.data.texts.new('SOURCE_warehouse_layout.json').write(layout_snapshot.decode())
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'V2_F220_RUIN.blend'),compress=True)
dest=out/'frame_0220.png';s.render.filepath=str(dest);t=time.time();build_wall_seconds=t-run_start;bpy.ops.render.render(write_still=True)
receipt={'frame':220,'status':'ACTUAL_RUIN_CANDIDATE_NOT_PASS','engine':'CYCLES','samples':a.samples,'dimensions':[s.render.resolution_x,s.render.resolution_y],'build_and_pack_wall_seconds':build_wall_seconds,'render_wall_seconds':time.time()-t,'png_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'sources':{name:hashlib.sha256(raw).hexdigest() for name,raw in source_snapshot.items()},'source_binding':'Imported dependency source bytes captured before building; same source text embedded in packed blend','layout_sha256':hashlib.sha256(layout_snapshot).hexdigest(),'counts':{k:len(v) for k,v in ruin.items()},'camera':{'position':list(cam.location),'lens_mm':d.lens,'target':[.5,13,1.0],'status':'REFERENCE_INFORMED_HYPOTHESIS_REQUIRES_IMAGE_COMPARISON'}}
(out/'RUIN_PROBE_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
