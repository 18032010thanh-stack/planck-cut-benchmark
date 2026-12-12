import bpy,sys,time,json,subprocess
from pathlib import Path
base=Path(__file__).resolve().parent;sys.path.insert(0,str(base.parent/'shared/tools'))
from render_profile import apply_cycles_profile
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;s.render.resolution_x=270;s.render.resolution_y=480;s.render.resolution_percentage=100
profile=apply_cycles_profile(s,8,True,4);log=[]
for label,a,b in [('RENOVATION',263,335),('HIGHFIVE',582,599)]:
 folder=out/label.lower();folder.mkdir(exist_ok=True)
 for f in range(a,b+1):
  s.frame_set(f);s.render.filepath=str(folder/f'frame_{f:04d}.png');t=time.time();bpy.ops.render.render(write_still=True);log.append({'frame':f,'seconds':round(time.time()-t,3)});(out/'render_metrics.json').write_text(json.dumps({'profile':profile,'resolution':[270,480],'frames':log,'purpose':'Motion diagnostic, not final image quality'},indent=2))
 subprocess.run(['ffmpeg','-v','warning','-y','-framerate','24','-start_number',str(a),'-i',str(folder/'frame_%04d.png'),'-frames:v',str(b-a+1),'-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(out/f'MOTION_V1_{label}_R10.mp4')],check=True)
