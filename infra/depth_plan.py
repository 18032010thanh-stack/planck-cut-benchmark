"""Freeze an explicitly authorized, scene-bound auxiliary depth workload."""
import hashlib,json,os,re,sys
from pathlib import Path,PurePosixPath

SHA256=re.compile(r'[a-f0-9]{64}')
SHA1=re.compile(r'[a-f0-9]{40}')
def safe_member(value):
 p=PurePosixPath(value)
 return bool(value) and not p.is_absolute() and '..' not in p.parts and '\\' not in value

def validate_request(request):
 assert request.get('authorized') is True,'Depth request has not been explicitly authorized'
 assert re.fullmatch(r'[A-Za-z0-9_.-]+',request['request_id'])
 assert request['resolution']==[1080,1920] and request['fps']==24
 assert request['frames']==list(range(200,357)),'Production depth scope must be exactly200..356'
 assert request['samples']==1 and request['threads']==4
 assert request['chunk_frames']==20 and 1<=request['max_parallel']<=20
 assert set(request['variants'])=={'V1','V2'}
 assert len(request.get('source_selection_rationale','').strip())>=60
 for variant in request['variants']:
  source=request['sources'][variant]
  for key in ('artifact_archive_sha256','source_scene_sha256','embedded_source_sha256','beauty_source_id'):
   assert SHA256.fullmatch(source[key]),f'{variant}:{key} must bind an actual verified source'
   assert source[key]!='0'*64,'Placeholder hashes are forbidden'
  assert SHA1.fullmatch(source['source_git_sha'])
  assert all(type(source[k])is int and source[k]>0 for k in ('run_id','artifact_id','artifact_archive_bytes'))
  assert safe_member(source['scene_member'])and safe_member(source['receipt_member'])
  assert source['scene_member'].endswith('.blend')and source['receipt_member'].endswith('/receipt.json')
  assert source['embedded_source_text']
  assert source['roof']['reference_frame']==220
  assert source['roof']['plane_method'] in ('min_z','max_z')
  assert source['actors'].get('root_names') or source['actors'].get('source_asset')
  assert type(source['actors'].get('expected_object_count')) is int and source['actors']['expected_object_count']>0,'Bind measured actor mesh/curve count from the selected packed scene'
 return request

def make_plan(request,root=Path('.')):
 validate_request(request)
 paths=['infra/depth_plan.py','infra/depth_job.py','infra/depth_collect.py','infra/setup_blender.sh',
        'shared/tools/depth_scope.py','shared/tools/render_depth_passes.py']
 hashes={path:hashlib.sha256((root/path).read_bytes()).hexdigest()for path in paths}
 identity=hashlib.sha256(json.dumps({'request':request,'pipeline_hashes':hashes},sort_keys=True).encode()).hexdigest()
 jobs=[]
 for start in range(0,len(request['frames']),20):
  frames=request['frames'][start:start+20]
  for variant in request['variants']:
   jobs.append({'id':f'{variant}-depth-{start//20:03d}','variant':variant,'frames':frames})
 return {'schema':1,'component':'depth_auxiliary','request':request,'pipeline_hashes':hashes,
         'pipeline_source_id':identity,'jobs':jobs,'git_sha':os.environ.get('GITHUB_SHA'),
         'run_id':os.environ.get('GITHUB_RUN_ID')}

def main():
 path=Path(sys.argv[1]if len(sys.argv)>1 else'infra/depth_request.json')
 plan=make_plan(json.loads(path.read_text()));Path('depth_plan.json').write_text(json.dumps(plan,indent=2))
 output={'matrix':json.dumps({'include':[{'id':j['id'],'variant':j['variant']}for j in plan['jobs']]},separators=(',',':')),
         'parallel':plan['request']['max_parallel'],'request_id':plan['request']['request_id']}
 if os.environ.get('GITHUB_OUTPUT'):
  with open(os.environ['GITHUB_OUTPUT'],'a')as stream:
   for key,value in output.items():stream.write(f'{key}={value}\n')
 print(json.dumps({'jobs':len(plan['jobs']),'frames_per_variant':157,'pipeline_source_id':plan['pipeline_source_id']}))

if __name__=='__main__':main()
