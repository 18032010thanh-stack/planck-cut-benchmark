"""Launch/collect a private native GPU canary without blocking other renders."""
import argparse,hashlib,json,os,re,shutil,tempfile
from pathlib import Path
from urllib.parse import urlparse
from kaggle_cv_probe import command,install_cli,resolve_owner,SAFE_REF

ROOT=Path(__file__).resolve().parents[2]
TEMPLATE=Path(__file__).with_name('kaggle_native_kernel.py')
SCHEMA='CAR_KAGGLE_NATIVE_CONTROLLER_R01'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify(ref,work,digest):
    dest=work/'remote';dest.mkdir()
    command(['kaggle','kernels','pull',ref,'-p',str(dest),'-m'],timeout=45)
    meta=json.loads((dest/'kernel-metadata.json').read_text())
    if meta.get('is_private')is not True or meta.get('enable_internet')is not True or any(meta.get(k)not in(None,[])for k in ['dataset_sources','competition_sources','kernel_sources','model_sources']):raise ValueError('Remote native canary privacy/input policy differs')
    p=(dest/meta['code_file']).resolve()
    if not p.is_relative_to(dest.resolve())or sha(p)!=digest:raise ValueError('Remote native canary code differs')
    return {'private_verified':True,'public_input_downloads_enabled':True,'dataset_sources':[],'remote_code_sha256':digest}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--request',type=Path,default=Path(__file__).with_name('kaggle_native_request.json'));parser.add_argument('--resolve',action='store_true');args=parser.parse_args()
    req=json.loads(args.request.read_text());action=req['action'];launch_id=str(req.get('launch_run_id')or'')
    if action not in('launch','collect'):raise ValueError('Unknown native GPU action')
    if action=='collect'and not re.fullmatch(r'[1-9][0-9]{0,19}',launch_id):raise ValueError('Exact launch run ID is required')
    if args.resolve:
        with open(os.environ['GITHUB_OUTPUT'],'a')as f:f.write('action='+action+'\nlaunch_run_id='+launch_id+'\n')
        return
    out=Path('kaggle_native/evidence');out.mkdir(parents=True,exist_ok=True)
    commit=command(['git','-C',str(ROOT),'rev-parse','HEAD']).strip();run=os.environ.get('GITHUB_RUN_ID')
    if os.environ.get('GITHUB_ACTIONS')!='true'or commit!=os.environ.get('GITHUB_SHA')or not re.fullmatch(r'[1-9][0-9]*',run or''):raise ValueError('Native GPU controller requires real GitHub source identity')
    receipt={'schema':SCHEMA,'action':action,'source_commit':commit,'run_id':run,'source_media_uploaded':False,'ai_image_generation':False,'production_pipeline_blocked':False,'quality_pass':False,'status':'STARTED'}
    try:
        install_cli()
        with tempfile.TemporaryDirectory(prefix='car-native-kaggle-')as tmp:
            work=Path(tmp)
            if action=='launch':
                spec=req['canary']
                if spec['frame']!=126 or spec['request']!='car_references/video02/driver_canary_request.json'or spec.get('timeout_seconds')!=1200:raise ValueError('Explicit native single-frame scope changed')
                for row in spec['source_files']:
                    p=(ROOT/row['path']).resolve()
                    if not p.is_relative_to(ROOT)or sha(p)!=row['sha256']:raise ValueError('Pinned public source file differs')
                owner,origin=resolve_owner(work);folder=work/'upload';folder.mkdir();slug='car-native-v02-f126-'+run
                binding={'source_commit':commit,'launch_run_id':run,'frame':126,'request':spec['request'],'source_files':spec['source_files']}
                template=TEMPLATE.read_text();marker='"__CAR_NATIVE_BINDING_JSON__"'
                if template.count(marker)!=1:raise ValueError('Native kernel template marker differs')
                code=template.replace(marker,repr(json.dumps(binding,sort_keys=True)));compile(code,'native_canary.py','exec');(folder/'native_canary.py').write_text(code)
                meta={'id':owner+'/'+slug,'title':slug.replace('-',' '),'code_file':'native_canary.py','language':'python','kernel_type':'script','is_private':True,'enable_gpu':True,'enable_tpu':False,'enable_internet':True,'machine_shape':'NvidiaTeslaT4','dataset_sources':[],'competition_sources':[],'kernel_sources':[],'model_sources':[]};(folder/'kernel-metadata.json').write_text(json.dumps(meta))
                pushed=command(['kaggle','kernels','push','-p',str(folder),'--accelerator','NvidiaTeslaT4','--timeout','1200'],timeout=75)
                match=re.search(r'Kernel version ([1-9][0-9]*) successfully pushed\.\s+Please check progress at\s+(https://\S+)',pushed)
                if not match:raise ValueError('Native kernel launch is unconfirmed; review before retry')
                url=urlparse(match[2])
                if url.hostname not in('kaggle.com','www.kaggle.com')or url.path.strip('/').removeprefix('code/')!=meta['id']:raise ValueError('Confirmed native kernel reference differs')
                ref=meta['id']+'/'+match[1];digest=sha(folder/'native_canary.py')
                receipt.update(versioned_kernel_ref=ref,submitted_code_sha256=digest,binding=binding,submission_confirmed=True,remote_policy=verify(ref,work,digest),status='SUBMITTED_PRIVATE_NATIVE_CANARY')
            else:
                prior=json.loads(Path('kaggle_native_launch/KAGGLE_NATIVE_RECEIPT.json').read_text())
                if prior.get('schema')!=SCHEMA or prior.get('action')!='launch'or prior.get('run_id')!=launch_id or prior.get('submission_confirmed')is not True or not SAFE_REF.fullmatch(prior.get('versioned_kernel_ref','')):raise ValueError('Native launch identity differs')
                ref=prior['versioned_kernel_ref'];state=command(['kaggle','kernels','status',ref],timeout=30);match=re.search(r'has status "(?:KernelWorkerStatus\.)?([A-Za-z_]+)"',state)
                if not match:raise ValueError('Native kernel status is unrecognized')
                receipt.update(launch_run_id=launch_id,versioned_kernel_ref=ref,remote_status=match[1].upper())
                if receipt['remote_status'] not in('COMPLETE','COMPLETED'):
                    receipt['status']='NOT_READY_NO_RUNNER_WAIT'
                else:
                    receipt['remote_policy']=verify(ref,work,prior['submitted_code_sha256']);dest=work/'result';dest.mkdir()
                    command(['kaggle','kernels','output',ref,'-p',str(dest),'--quiet','--file-pattern',r'^(NATIVE_GPU_CANARY_(RESULT[.]json|OUTPUT[.]zip)|native_render[.]log|assets[.]log)$'],timeout=150)
                    result=json.loads((dest/'NATIVE_GPU_CANARY_RESULT.json').read_text())
                    if result.get('binding')!=prior['binding']or result.get('source_media_uploaded')is not False or result.get('ai_image_generation')is not False:raise ValueError('Native GPU result source binding differs')
                    z=dest/'NATIVE_GPU_CANARY_OUTPUT.zip'
                    if result.get('status')=='NATIVE_CUDA_IMAGE_RENDERED_UNREVIEWED'and(not z.is_file()or sha(z)!=result['output_zip_sha256']):raise ValueError('Native image bundle hash differs')
                    for p in dest.iterdir():
                        if p.is_file():shutil.copy2(p,out/p.name)
                    receipt.update(status='COLLECTED_NATIVE_RESULT_UNREVIEWED',native_status=result['status'],native_result_sha256=sha(dest/'NATIVE_GPU_CANARY_RESULT.json'))
    except Exception as exc:
        receipt.update(status='NATIVE_AUXILIARY_FAILED_REVIEW_BEFORE_RETRY',error={'type':type(exc).__name__,'message':str(exc)})
    finally:
        (out/'KAGGLE_NATIVE_RECEIPT.json').write_text(json.dumps(receipt,indent=2));print(json.dumps({k:receipt.get(k)for k in ['action','status','run_id','remote_status','quality_pass']}))


if __name__=='__main__':main()
