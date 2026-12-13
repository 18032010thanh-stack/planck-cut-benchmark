"""Bounded wait/download of only explicitly approved prior frame artifacts."""
import hashlib,json,os,re,subprocess,tempfile,time,zipfile
from datetime import datetime,timezone
from pathlib import Path,PurePosixPath
from reuse_policy import validate_prior_plan

def utc():return datetime.now(timezone.utc).isoformat()
def api(path):return json.loads(subprocess.check_output(['gh','api',path]))
def artifacts(repo,run):
 pages=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/actions/runs/{run}/artifacts','--paginate','--slurp']))
 return [a for p in pages for a in p['artifacts'] if not a['expired']]
def digest(path):
 h=hashlib.sha256()
 with Path(path).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def download(repo,run,a,target):
 target.mkdir(parents=True,exist_ok=True);expected=a.get('digest','')
 assert re.fullmatch(r'sha256:[a-f0-9]{64}',expected),'Prior artifact lacks API SHA256'
 with tempfile.TemporaryDirectory(prefix='prior-artifact-')as temp:
  archive=Path(temp)/'artifact.zip'
  with archive.open('wb')as f:subprocess.run(['gh','api',f"repos/{repo}/actions/artifacts/{a['id']}/zip"],stdout=f,check=True)
  assert archive.stat().st_size==a['size_in_bytes'] and digest(archive)==expected[7:],'Prior archive SHA/bytes differ'
  with zipfile.ZipFile(archive)as bundle:
   for item in bundle.infolist():
    p=PurePosixPath(item.filename)
    assert not p.is_absolute()and '..'not in p.parts and '\\'not in item.filename,'Unsafe archive path'
    assert ((item.external_attr>>16)&0o170000)!=0o120000,'Archive symlink forbidden'
   assert bundle.testzip()is None,'ZIP CRC failed'
   bundle.extractall(target)
 origin={'prior_run_id':run,'artifact_id':a['id'],'name':a['name'],'digest':expected,'size_in_bytes':a['size_in_bytes'],
         'archive_sha_and_bytes_verified':True,'zip_crc_verified':True,'downloaded_utc':utc()}
 (target/'artifact_origin.json').write_text(json.dumps(origin,indent=2));return origin

def required_jobs(current,prior,run):
 r=current['request'];desired={v:set()for v in r['variants']};aux={v:False for v in r['variants']}
 rendered={v:{f for j in current['jobs']if j['variant']==v for f in j['frames']}for v in r['variants']}
 approvals=[a for a in current.get('approved_reuse',[])if a['prior_run_id']==run]
 for a in approvals:
  validate_prior_plan(a,prior,current);desired[a['variant']].update(a['frames']);aux[a['variant']]|=a.get('include_auxiliary',False)
 if run in r.get('reuse_run_ids',[]):
  for v in r['variants']:
   if prior['variant_source_ids'].get(v)==current['variant_source_ids'][v]:
    desired[v].update(set(range(1,r['total_frames']+1))-rendered[v])
    aux[v]|=bool(r.get('auxiliary_render')and not any(j.get('auxiliary')for j in current['jobs']if j['variant']==v))
 result={}
 for j in prior['jobs']:
  v=j['variant']
  if v not in desired:continue
  frames=sorted(set(j['frames'])&desired[v])
  auxiliary=bool(aux[v]and(j.get('auxiliary')or('auxiliary'not in j and prior['request'].get('auxiliary_render') and 155 in j['frames'])))
  if frames or auxiliary:result[j['id']]={'variant':v,'frames':frames,'auxiliary':auxiliary}
 for a in approvals:
  covered={f for n in result.values()if n['variant']==a['variant']for f in n['frames']}
  assert set(a['frames'])<=covered,'Prior plan lacks an approved reuse frame'
  assert not a.get('include_auxiliary')or any(n['auxiliary']for n in result.values()if n['variant']==a['variant']),'Prior plan lacks explicitly approved auxiliary job'
 return result

def latest_artifacts(items,run,required):
 found={}
 for job in required:
  prefix=f'dreamhouse-frames-{run}-{job}-'
  candidates=[a for a in items if a['name'].startswith(prefix)and a['name'][len(prefix):].isdigit()]
  if candidates:found[job]=max(candidates,key=lambda a:(int(a['name'][len(prefix):]),a['id']))
 return found

def latest_plan_artifact(items,run):
 # Historical plans had no attempt suffix. New plans retain every attempt
 # instead of colliding with v4's immutable artifact names during reruns.
 base=f'dreamhouse-plan-{run}'
 candidates=[]
 for item in items:
  name=item['name']
  if name==base:candidates.append((0,item))
  elif name.startswith(base+'-') and name[len(base)+1:].isdigit():
   candidates.append((int(name[len(base)+1:]),item))
 assert candidates,'No immutable prior plan is available for selected reuse'
 return max(candidates,key=lambda row:(row[0],row[1]['id']))[1]

def inspect_required_receipt(folder,need,run,source_id):
 candidates=[]
 for p in folder.rglob('receipt.json'):
  r=json.loads(p.read_text())
  if r.get('variant')==need['variant']and str(r.get('run_id'))==str(run):candidates.append(r)
 assert len(candidates)==1,'Prior artifact lacks one unambiguous matching receipt'
 r=candidates[0];assert r.get('source_id')==source_id,'Prior receipt differs from frozen plan source'
 assert set(need['frames'])<={int(x['frame'])for x in r.get('frames',[])},'Prior artifact has incomplete required frame subset; retry failed source job then assembly'
 if need['auxiliary']:
  expected={f'hero_plates/frame_{f:04d}.png'for f in range(141,162)}|{f'warehouse_plates/frame_{f:04d}.png'for f in range(155,162)}|{'park_plate_0155.png'}
  assert expected<={x['path']for x in r.get('auxiliary_files',[])},'Prior auxiliary receipt incomplete; retry source auxiliary job'

def main():
 plan=json.loads(Path('render_plan.json').read_text());r=plan['request'];repo=os.environ['GITHUB_REPOSITORY']
 assert re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo)
 runs=set(r.get('reuse_run_ids',[]))|{a['prior_run_id']for a in plan.get('approved_reuse',[])}
 timeout=int(r.get('prior_wait_timeout_seconds',1200));interval=int(r.get('prior_wait_poll_seconds',20))
 assert 1<=timeout<=7200 and 5<=interval<=60,'Wait must be bounded <=7200s; polling5..60s'
 output=Path('delivery/PRIOR_DEPENDENCY_WAIT.json');output.parent.mkdir(parents=True,exist_ok=True)
 started=time.perf_counter();report={'schema':1,'component':'prior_artifact_dependency_wait','started_utc':utc(),
  'timeout_seconds':timeout,'poll_seconds':interval,'runs':[],'waiting_seconds':0.,'download_seconds':0.,'status':'RUNNING'}
 try:
  for run in sorted(runs):
   assert type(run)is int and run>0
   row={'run_id':run,'polls':[],'artifacts':[]};report['runs'].append(row)
   target=Path('downloaded')/f'prior-{run}'/'plan';items=artifacts(repo,run)
   selected_plan=latest_plan_artifact(items,run)
   clock=time.perf_counter();row['plan_artifact']=download(repo,run,selected_plan,target);report['download_seconds']+=time.perf_counter()-clock
   prior=json.loads((target/'render_plan.json').read_text());assert str(prior.get('run_id'))==str(run)
   required=required_jobs(plan,prior,run);row['required_jobs']=required
   while True:
    found=latest_artifacts(items,run,required);missing=sorted(set(required)-set(found))
    row['polls'].append({'utc':utc(),'available_required':sorted(found),'missing_required':missing});output.write_text(json.dumps(report,indent=2))
    if not missing:break
    status=api(f'repos/{repo}/actions/runs/{run}');row['last_prior_status']={k:status.get(k)for k in('status','conclusion','run_attempt')}
    assert status.get('status')!='completed',f'Prior run{run} terminal({status.get("conclusion")}) with missing required artifacts{missing}; retry failed source jobs then assembly'
    remaining=timeout-report['waiting_seconds']
    if remaining<=0:raise TimeoutError(f'Prior artifacts missing after{timeout}s:run{run}:{missing}')
    print(json.dumps({'dependency_wait':run,'missing_required_jobs':missing,'waited_seconds':round(report['waiting_seconds'],3)}),flush=True)
    clock=time.perf_counter();time.sleep(min(interval,remaining));report['waiting_seconds']+=time.perf_counter()-clock;items=artifacts(repo,run)
   for job,a in found.items():
    clock=time.perf_counter();target=Path('downloaded')/f'prior-{run}'/str(a['id'])
    row['artifacts'].append(download(repo,run,a,target));report['download_seconds']+=time.perf_counter()-clock
    inspect_required_receipt(target,required[job],run,prior['variant_source_ids'][required[job]['variant']])
  report['status']='REQUIRED_PRIOR_ARTIFACTS_VERIFIED'
 except Exception as error:
  report['status']='FAILED_DEPENDENCY_GATE';report['error']=f'{type(error).__name__}: {error}';raise
 finally:
  report['ended_utc']=utc();report['wall_seconds']=time.perf_counter()-started;output.write_text(json.dumps(report,indent=2))
 print(json.dumps({'required_prior_runs':sorted(runs),'waiting_seconds':report['waiting_seconds'],'download_seconds':report['download_seconds'],'status':report['status']}))

if __name__=='__main__':main()
