"""Run one frozen Blender job, retain real outputs, and record measured resource use."""
import argparse,datetime,hashlib,json,os,resource,subprocess,time
from pathlib import Path
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('--job',required=True);a=p.parse_args()
plan=json.loads(Path('render_plan.json').read_text());r=plan['request'];job=next(x for x in plan['jobs'] if x['id']==a.job)
out=Path('render_output')/job['variant']/job['id'];out.mkdir(parents=True,exist_ok=True)
variant=r.get('variant_config',{}).get(job['variant'],{})
receipt={'id':job['id'],'variant':job['variant'],'stage':r['stage'],'request_id':r['request_id'],'source_id':plan['variant_source_ids'][job['variant']],'global_plan_id':plan['source_id'],'run_id':os.environ.get('GITHUB_RUN_ID'),'run_attempt':os.environ.get('GITHUB_RUN_ATTEMPT'),'git_sha':os.environ.get('GITHUB_SHA'),'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'expected_frames':job['frames'],'width':r['width'],'height':r['height'],'samples':r['samples'],'fps':r['fps'],'cpu_count':os.cpu_count(),'status':'RUNNING','frames':[]}
started=time.monotonic();prep=0;exit_code=1
try:
 t=time.monotonic()
 for command in variant.get('prepare_commands',[]):
  assert isinstance(command,list) and all(isinstance(x,str) for x in command)
  subprocess.run(command,check=True)
 prep=time.monotonic()-t
 cmd=['blender','-b','-t',str(r.get('threads',4)),'--python',variant.get('builder',f"{job['variant']}/build.py"),'--','--output',str(out),'--start',str(job['start']),'--end',str(job['end']),'--width',str(r['width']),'--height',str(r['height']),'--samples',str(r['samples'])]
 if r['stage']=='probe' or len(job['frames'])!=job['end']-job['start']+1:cmd+=['--probe',','.join(map(str,job['frames']))]
 cmd+=variant.get('extra_arguments',[])
 if os.environ.get('GITHUB_ACTIONS')=='true':cmd=['xvfb-run','-a']+cmd
 receipt['command']=cmd
 with (out/'blender.log').open('w') as log:
  proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
  for line in proc.stdout:
   print(line,end='',flush=True);log.write(line);log.flush()
  exit_code=proc.wait()
 receipt['blender_exit_code']=exit_code
 for frame in job['frames']:
  path=out/f'frame_{frame:04d}.png'
  if not path.exists():continue
  with Image.open(path) as image:
   image.load();assert image.size==(r['width'],r['height']),f'{path}: wrong dimensions'
  receipt['frames'].append({'frame':frame,'path':path.name,'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
 receipt['missing_frames']=sorted(set(job['frames'])-{x['frame'] for x in receipt['frames']})
 assert exit_code==0,f'Blender exited {exit_code}'
 assert not receipt['missing_frames'],f"Missing {receipt['missing_frames']}"
 receipt['status']='TECHNICAL_PASS_VISUAL_NOT_REVIEWED'
except Exception as e:
 receipt['error']=repr(e);receipt['status']='FAILED'
finally:
 usage=resource.getrusage(resource.RUSAGE_CHILDREN)
 receipt.update({'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'wall_seconds':time.monotonic()-started,'asset_preparation_seconds':prep,'child_cpu_user_seconds':usage.ru_utime,'child_cpu_system_seconds':usage.ru_stime,'peak_child_rss_kib':usage.ru_maxrss})
 (out/'receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps(receipt,indent=2))
raise SystemExit(0 if receipt['status']=='TECHNICAL_PASS_VISUAL_NOT_REVIEWED' else 1)
