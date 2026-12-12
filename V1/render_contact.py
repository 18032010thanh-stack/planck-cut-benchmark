import bpy,sys,json,time
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=True;s.render.resolution_x=270;s.render.resolution_y=480;s.render.resolution_percentage=100
frames=[7,24,47,60,82,105,135,168,194,220,255,270,288,310,343,358,391,423,439,461,489,516,540,555,574,588]
log=[]
for f in frames:
 s.frame_set(f);s.render.filepath=str(out/f'frame_{f:04d}.png');t=time.time();bpy.ops.render.render(write_still=True);log.append({'frame':f,'seconds':time.time()-t});(out/'render_metrics.json').write_text(json.dumps(log,indent=2))
