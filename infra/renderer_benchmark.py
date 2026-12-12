"""Compare cold and consecutive frames from one unchanged packed V1 scene.
No source images or model simplification. Renderer choice remains pending image review.
"""
import argparse,hashlib,json,runpy,sys,time
from pathlib import Path
import bpy
p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--start',type=int,default=489);p.add_argument('--end',type=int,default=591);p.add_argument('--width',type=int,default=1080);p.add_argument('--height',type=int,default=1920);p.add_argument('--samples',type=int,default=32);p.add_argument('--probe',default='489,588,589,590,591');a,_=p.parse_known_args(sys.argv[sys.argv.index('--')+1:])
out=Path(a.output).resolve();out.mkdir(parents=True,exist_ok=True);root=Path(__file__).resolve().parents[1]
source=root/'V1/build.py';build_out=out/'scene';build_out.mkdir(exist_ok=True)
sys.argv=['blender','--','--output',str(build_out),'--start',str(a.start),'--end',str(a.end),'--width',str(a.width),'--height',str(a.height),'--samples',str(a.samples),'--engine','CYCLES','--build-only']
t0=time.monotonic();runpy.run_path(str(source),run_name='__main__');build_seconds=time.monotonic()-t0
scene=bpy.context.scene;frames=[int(x)for x in a.probe.split(',') if x]
sys.path.insert(0,str(root/'shared/tools'));from render_profile import apply_cycles_profile
receipt={'purpose':'Shared renderer experiment, not final visual approval','builder_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'build_seconds':build_seconds,'width':a.width,'height':a.height,'samples':a.samples,'blender':bpy.app.version_string,'frames':frames,'results':[],'geometry_and_material_edits_between_engines':False}
for engine in ['BLENDER_EEVEE_NEXT','CYCLES']:
 scene.render.engine=engine;apply_cycles_profile(scene,a.samples,True,4)
 if engine=='BLENDER_EEVEE_NEXT':scene.eevee.taa_render_samples=a.samples;scene.eevee.use_raytracing=False
 folder=out if engine=='BLENDER_EEVEE_NEXT' else out/'cycles_control';folder.mkdir(exist_ok=True)
 for index,frame in enumerate(frames):
  scene.frame_set(frame);bpy.context.view_layer.update();target=folder/f'frame_{frame:04d}.png';scene.render.filepath=str(target)
  st=time.monotonic();bpy.ops.render.render(write_still=True);elapsed=time.monotonic()-st
  row={'engine':engine,'frame':frame,'position_in_sequence':index,'consecutive_with_previous':index>0 and frame==frames[index-1]+1,'seconds':elapsed,'path':str(target.relative_to(out)),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
  receipt['results'].append(row);(out/'renderer_benchmark.json').write_text(json.dumps(receipt,indent=2));print('RENDERER_BENCHMARK',json.dumps(row),flush=True)
receipt['status']='ACTUAL_IMAGES_READY_REQUIRES_COMPARATIVE_VISUAL_REVIEW';(out/'renderer_benchmark.json').write_text(json.dumps(receipt,indent=2))
