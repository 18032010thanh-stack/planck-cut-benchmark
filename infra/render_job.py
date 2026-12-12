"""Run one frozen Blender job, retain real outputs, and record measured resource use."""
import argparse,datetime,hashlib,json,os,resource,subprocess,sys,time
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path('shared/tools').resolve()))
p=argparse.ArgumentParser();p.add_argument('--job',required=True);a=p.parse_args()
plan=json.loads(Path('render_plan.json').read_text());r=plan['request'];job=next(x for x in plan['jobs'] if x['id']==a.job)
out=Path('render_output')/job['variant']/job['id'];out.mkdir(parents=True,exist_ok=True)
variant=r.get('variant_config',{}).get(job['variant'],{})
receipt={'id':job['id'],'variant':job['variant'],'stage':r['stage'],'request_id':r['request_id'],'source_id':plan['variant_source_ids'][job['variant']],'global_plan_id':plan['source_id'],'run_id':os.environ.get('GITHUB_RUN_ID'),'run_attempt':os.environ.get('GITHUB_RUN_ATTEMPT'),'git_sha':os.environ.get('GITHUB_SHA'),'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'expected_frames':job['frames'],'width':r['width'],'height':r['height'],'samples':r['samples'],'fps':r['fps'],'cpu_count':os.cpu_count(),'status':'RUNNING','frames':[],'auxiliary_requested':bool(job.get('auxiliary')),'auxiliary_files':[],'scene_files':[]}
started=time.monotonic();prep=0;exit_code=1
receipt['dependency_profile']=r.get('dependency_profile','legacy_dual_v2')
try:
 t=time.monotonic()
 try:
  for command in variant.get('prepare_commands',[]):
   assert isinstance(command,list) and all(isinstance(x,str) for x in command)
   subprocess.run(command,check=True)
 finally:
  prep=time.monotonic()-t
 cmd=['blender','-b','-t',str(r.get('threads',4)),'--python',variant.get('builder',f"{job['variant']}/build.py"),'--','--output',str(out),'--start',str(job['start']),'--end',str(job['end']),'--width',str(r['width']),'--height',str(r['height']),'--samples',str(r['samples'])]
 if r['stage']=='probe' or len(job['frames'])!=job['end']-job['start']+1:cmd+=['--probe',','.join(map(str,job['frames']))]
 extra=list(variant.get('extra_arguments',[]))
 if r.get('save_blend_once'):
  if job['variant']=='V1':
   extra=[x for x in extra if x!='--save-blend']
   if job.get('save_scene'):extra.append('--save-blend')
  elif not job.get('save_scene'):extra.append('--no-save-blend')
 if job.get('auxiliary') and '--hero-plate' not in extra:extra.append('--hero-plate')
 cmd+=extra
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
 for path in sorted(out.glob('*.blend')):
  receipt['scene_files'].append({'path':path.name,'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
 if job.get('save_scene'):assert receipt['scene_files'],'Missing requested packed Blender scene'
 if job.get('auxiliary'):
  from post_effects import inspect_auxiliary_picture
  expected_aux=[f'hero_plates/frame_{f:04d}.png' for f in range(141,162)]+['park_plate_0155.png']+[f'warehouse_plates/frame_{f:04d}.png' for f in range(155,162)]
  for relative in expected_aux:
   path=out/relative;assert path.exists(),f'Missing own-render auxiliary pass {relative}'
   with Image.open(path) as im:
    im.load();assert im.size==(r['width'],r['height']),f'Incorrect plate dimensions: {relative}'
    if relative.startswith('hero_plates/'):
     assert im.mode=='RGBA',f'Hero plate must be RGBA: {relative}'
     alpha=im.getchannel('A').getextrema();assert alpha[0]==0 and alpha[1]>0,f'Hero plate lacks transparent background or visible hero: {relative}'
     receipt.setdefault('auxiliary_semantic_smoke_checks',{})[relative]=inspect_auxiliary_picture(im,'hero')
    elif relative=='park_plate_0155.png':
     receipt.setdefault('auxiliary_semantic_smoke_checks',{})[relative]=inspect_auxiliary_picture(im,'park')
    elif relative.startswith('warehouse_plates/'):
     receipt.setdefault('auxiliary_semantic_smoke_checks',{})[relative]=inspect_auxiliary_picture(im,'warehouse')
   receipt['auxiliary_files'].append({'path':relative,'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'width':r['width'],'height':r['height']})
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
