"""Render actual consecutive diagnostics from the baked 599-frame native film."""
import bpy,sys,time,json,datetime,resource,argparse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--part',required=True);p.add_argument('--ranges',required=True);p.add_argument('--width',type=int,default=270);p.add_argument('--height',type=int,default=480);p.add_argument('--samples',type=int,default=8)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
base=Path(__file__).resolve().parent;sys.path.insert(0,str(base.parent/'shared/tools'))
from render_profile import apply_cycles_profile
s=bpy.context.scene;s.render.resolution_x=a.width;s.render.resolution_y=a.height;s.render.resolution_percentage=100;profile=apply_cycles_profile(s,a.samples,True,4)
log={'profile':profile,'resolution':[a.width,a.height],'start_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'frames':[],'purpose':'Consecutive motion diagnostic, not final image quality','native_source':bpy.data.filepath};t0=time.time()
for span in a.ranges.split(','):
 start,end=[int(x)for x in span.split(':')]
 for f in range(start,end+1):
  folder=out/('renovation'if f<582 else'highfive');folder.mkdir(exist_ok=True)
  s.frame_set(f);s.render.filepath=str(folder/f'frame_{f:04d}.png');t=time.time();bpy.ops.render.render(write_still=True);log['frames'].append({'frame':f,'seconds':round(time.time()-t,3)});(out/f'metrics_{a.part}.json').write_text(json.dumps(log,indent=2))
log['finish_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();log['wall_seconds']=time.time()-t0;log['peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;(out/f'metrics_{a.part}.json').write_text(json.dumps(log,indent=2));print('MOTION_COMPLETE',a.part,len(log['frames']),flush=True)
