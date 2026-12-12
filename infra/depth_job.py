"""Download one exact native packed-scene artifact and render own auxiliary passes."""
import argparse,hashlib,json,os,re,resource,shutil,subprocess,tempfile,time,zipfile
from datetime import datetime,timezone
from pathlib import Path,PurePosixPath
from depth_plan import validate_request,safe_member

def sha256(path):
 h=hashlib.sha256()
 with Path(path).open('rb')as stream:
  for data in iter(lambda:stream.read(1048576),b''):h.update(data)
 return h.hexdigest()
def utc():return datetime.now(timezone.utc).isoformat()
def api(path):return json.loads(subprocess.check_output(['gh','api',path]))
def download_scene(repo,source,variant,target):
 artifact=api(f"repos/{repo}/actions/artifacts/{source['artifact_id']}")
 assert not artifact['expired'] and artifact['id']==source['artifact_id']
 assert artifact['workflow_run']['id']==source['run_id']
 assert artifact['workflow_run']['head_sha']==source['source_git_sha']
 assert artifact['name'].startswith(f"dreamhouse-frames-{source['run_id']}-{variant}-")
 assert artifact['size_in_bytes']==source['artifact_archive_bytes']
 assert artifact.get('digest')=='sha256:'+source['artifact_archive_sha256']
 archive=target/'source.zip'
 with archive.open('wb')as stream:
  subprocess.run(['gh','api',f"repos/{repo}/actions/artifacts/{artifact['id']}/zip"],stdout=stream,check=True)
 assert archive.stat().st_size==source['artifact_archive_bytes'] and sha256(archive)==source['artifact_archive_sha256']
 with zipfile.ZipFile(archive)as bundle:
  for item in bundle.infolist():
   assert safe_member(item.filename),'Unsafe source archive member'
   assert ((item.external_attr>>16)&0o170000)!=0o120000,'Symlinks forbidden'
  assert bundle.testzip()is None,'Source ZIP CRC failed'
  receipt=json.loads(bundle.read(source['receipt_member']))
  assert receipt['variant']==variant and str(receipt['run_id'])==str(source['run_id'])
  assert receipt['source_id']==source['beauty_source_id'] and receipt['git_sha']==source['source_git_sha']
  assert [receipt['width'],receipt['height']]==[1080,1920] and receipt['fps']==24 and receipt['samples']==32
  parent=PurePosixPath(source['receipt_member']).parent
  matching=[row for row in receipt.get('scene_files',[])if str(parent/row['path'])==source['scene_member']]
  assert len(matching)==1 and matching[0]['sha256']==source['source_scene_sha256'],'Native scene receipt binding differs'
  scene=target/'selected_native.blend'
  with bundle.open(source['scene_member'])as incoming,scene.open('wb')as outgoing:shutil.copyfileobj(incoming,outgoing)
  assert scene.stat().st_size==matching[0]['bytes'] and sha256(scene)==source['source_scene_sha256']
 archive.unlink()
 return scene,{'artifact_id':artifact['id'],'artifact_name':artifact['name'],'run_id':source['run_id'],
               'archive_sha256':source['artifact_archive_sha256'],'archive_bytes':source['artifact_archive_bytes'],
               'scene_member':source['scene_member'],'receipt_member':source['receipt_member'],
               'receipt_source_id':receipt['source_id'],'source_git_sha':source['source_git_sha'],
               'scene_sha256':source['source_scene_sha256'],'archive_crc_verified':True}

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--job',required=True);args=parser.parse_args()
 plan=json.loads(Path('depth_plan.json').read_text());request=validate_request(plan['request'])
 assert plan.get('git_sha')==os.environ.get('GITHUB_SHA'),'Depth plan checkout differs'
 for path,expected in plan['pipeline_hashes'].items():assert sha256(path)==expected,f'Depth pipeline file changed:{path}'
 job=next(j for j in plan['jobs']if j['id']==args.job);variant=job['variant'];source=request['sources'][variant]
 repo=os.environ['GITHUB_REPOSITORY'];assert re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo)
 output=Path('depth_output')/variant/job['id'];output.mkdir(parents=True,exist_ok=True)
 started=time.perf_counter();child_before=resource.getrusage(resource.RUSAGE_CHILDREN)
 receipt={'schema':1,'component':'depth_auxiliary','id':job['id'],'variant':variant,'stage':'auxiliary_depth',
          'request_id':request['request_id'],'source_id':plan['pipeline_source_id'],
          'beauty_source_id':source['beauty_source_id'],'source_scene_sha256':source['source_scene_sha256'],
          'run_id':os.environ.get('GITHUB_RUN_ID'),'run_attempt':os.environ.get('GITHUB_RUN_ATTEMPT'),
          'github_job':os.environ.get('GITHUB_JOB'),'git_sha':os.environ.get('GITHUB_SHA'),
          'started_utc':utc(),'expected_frames':job['frames'],'width':1080,'height':1920,'samples':1,'fps':24,'cpu_count':4,
          'status':'RUNNING','frames':[]}
 try:
  with tempfile.TemporaryDirectory(prefix='verified-depth-source-')as temporary:
   clock=time.perf_counter()
   try:scene,provenance=download_scene(repo,source,variant,Path(temporary))
   finally:receipt['asset_preparation_seconds']=time.perf_counter()-clock
   receipt['source_artifact']=provenance
   config={**source,'variant':variant,'frames':job['frames'],'resolution':request['resolution'],
           'scene_path':str(scene.resolve()),'output':str(output.resolve())}
   config_path=Path(temporary)/'job.json';config_path.write_text(json.dumps(config,indent=2))
   command=['blender','--disable-autoexec','-b','-t','4','--python-exit-code','1','--python','shared/tools/render_depth_passes.py','--','--config',str(config_path)]
   receipt['command']=command[:-1]+['<temporary verified job config>']
   with (output/'depth_render.log').open('w')as log:
    result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
   receipt['blender_exit_code']=result.returncode
   if result.returncode:raise RuntimeError(f'Blender depth render failed with exit{result.returncode}; see depth_render.log')
   manifest=json.loads((output/'DEPTH_CHUNK_MANIFEST.json').read_text())
   assert sorted(row['frame']for row in manifest['frames'])==job['frames']
   receipt['frames']=manifest['frames'];receipt['status']='TECHNICAL_DEPTH_PASS'
 except Exception as error:
  receipt['status']='FAILED';receipt['error']=f'{type(error).__name__}: {error}';raise
 finally:
  usage=resource.getrusage(resource.RUSAGE_CHILDREN)
  receipt.update({'ended_utc':utc(),'wall_seconds':time.perf_counter()-started,
                  'child_cpu_user_seconds':usage.ru_utime-child_before.ru_utime,
                  'child_cpu_system_seconds':usage.ru_stime-child_before.ru_stime,'peak_child_rss_kib':usage.ru_maxrss})
  (output/'depth_receipt.json').write_text(json.dumps(receipt,indent=2))
  print(json.dumps({k:receipt.get(k)for k in('id','status','wall_seconds','asset_preparation_seconds','peak_child_rss_kib')}))

if __name__=='__main__':main()
