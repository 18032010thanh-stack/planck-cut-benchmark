"""One pinned native Blender CUDA canary; public licensed inputs only."""
import concurrent.futures,hashlib,json,os,shutil,subprocess,tarfile,time,urllib.request,zipfile
from pathlib import Path

BINDING=json.loads("__CAR_NATIVE_BINDING_JSON__")
OUTPUT=Path('/kaggle/working')
WORK=Path('/tmp/car_native_gpu_canary')
WORK.mkdir(parents=True,exist_ok=True)
START=time.monotonic()
result={'schema':'CAR_KAGGLE_NATIVE_RESULT_R01','binding':BINDING,
        'source_media_uploaded':False,'ai_image_generation':False,
        'quality_or_motion_pass':False,'production_speed_claim':False,
        'status':'STARTED'}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def download(url,path,digest):
    path.parent.mkdir(parents=True,exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Car-References-Native-Production'}),timeout=120)as src,path.open('wb')as dst:
        shutil.copyfileobj(src,dst)
    if sha(path)!=digest:raise ValueError('Pinned public input hash mismatch: '+path.name)
    return path


def execute(args,timeout,log):
    with log.open('w')as f:
        r=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
    if r.returncode:raise RuntimeError('Native command failed with exit '+str(r.returncode)+'; see '+log.name)


try:
    if not OUTPUT.is_dir()or not Path('/kaggle/input').is_dir():raise RuntimeError('Actual Kaggle mounts are absent')
    source=WORK/'source';source.mkdir(exist_ok=True)
    def fetch(item):
        relative=item['path'];p=source/relative
        if not p.resolve().is_relative_to(source.resolve()):raise ValueError('Public source path escaped root')
        return download('https://raw.githubusercontent.com/18032010thanh-stack/planck-cut-benchmark/'+BINDING['source_commit']+'/'+relative,p,item['sha256'])
    with concurrent.futures.ThreadPoolExecutor(max_workers=6)as pool:list(pool.map(fetch,BINDING['source_files']))
    for name in ['LuckiestGuy-Regular.ttf','LuckiestGuy-LICENSE.txt','Montserrat_700Bold.ttf','Montserrat-OFL.txt']:
        dst=source/'car_references/video02/fonts'/name;dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source/'shared/fonts'/name,dst)
    node_archive=download('https://nodejs.org/dist/v24.24.0/node-v24.24.0-linux-x64.tar.xz',WORK/'node.tar.xz','e18f625c59096773a08eabc889e41a9b44a265478ca3ad36441b66f8216dde17')
    node=WORK/'bin/node';node.parent.mkdir(exist_ok=True)
    with tarfile.open(node_archive)as t:node.write_bytes(t.extractfile('node-v24.24.0-linux-x64/bin/node').read())
    if sha(node)!='33a44002e9325102d5c6b62ded489d780fa5de598991538bc3c83187718ce48f':raise ValueError('Pinned Node binary differs')
    node.chmod(0o755);os.environ['PATH']=str(node.parent)+os.pathsep+os.environ['PATH']
    archive=download('https://download.blender.org/release/Blender4.3/blender-4.3.2-linux-x64.tar.xz',WORK/'blender.tar.xz','4da1c956673c0485e63054e563ee69198cc8f80d8157dd7592dffc8a6a5592e6')
    with tarfile.open(archive)as t:t.extractall(WORK,filter='data')
    blender=WORK/'blender-4.3.2-linux-x64/blender'
    if sha(blender)!='23fa8e83d8152f11246d7172819baa5a00e8e1e706dbc204cc85912db3f368c4':raise ValueError('Actual native Blender binary differs')
    execute(['python3',str(source/'car_references/video02/prepare_assets.py'),'--project-root',str(source),'--request',BINDING['request'],'--frame',str(BINDING['frame'])],180,WORK/'assets.log')
    result['setup_seconds']=time.monotonic()-START
    native=WORK/'native_output'
    execute([str(blender),'-b','--python-exit-code','1','--python',str(source/'car_references/video02/render_canary.py'),'--','--project-root',str(source),'--request',BINDING['request'],'--frame',str(BINDING['frame']),'--out',str(native),'--executor-label','kaggle_cuda'],600,WORK/'native_render.log')
    record=json.loads((native/'frame_record.json').read_text())
    if (record.get('technical_render_complete')is not True or record.get('execution_environment')!='KAGGLE_CUDA' or record.get('render_profile',{}).get('device')!='GPU' or not record.get('actual_blender_cuda_devices')):raise ValueError('Native CUDA execution evidence is incomplete')
    if record.get('frame')!=BINDING['frame']:raise ValueError('Native result frame differs')
    result.update(status='NATIVE_CUDA_IMAGE_RENDERED_UNREVIEWED',native_record_sha256=sha(native/'frame_record.json'),native_render_seconds=record['render_seconds'],actual_devices=record['actual_blender_cuda_devices'])
    bundle=OUTPUT/'NATIVE_GPU_CANARY_OUTPUT.zip'
    with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
        for p in native.rglob('*'):
            if p.is_file():z.write(p,'native/'+str(p.relative_to(native)))
        z.write(WORK/'assets.log','assets.log');z.write(WORK/'native_render.log','native_render.log')
    result['output_zip_sha256']=sha(bundle);result['output_zip_bytes']=bundle.stat().st_size
except Exception as exc:
    result.update(status='NATIVE_CUDA_CANARY_FAILED',error={'type':type(exc).__name__,'message':str(exc)})
    for name in ['assets.log','native_render.log']:
        if(WORK/name).is_file():shutil.copy2(WORK/name,OUTPUT/name)
finally:
    result['total_seconds']=time.monotonic()-START
    (OUTPUT/'NATIVE_GPU_CANARY_RESULT.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({'status':result['status'],'seconds':result['total_seconds'],'quality_pass':False}))
