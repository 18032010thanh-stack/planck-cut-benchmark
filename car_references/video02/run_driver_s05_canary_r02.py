"""Render explicit V02 exposures with actual independent native receipts."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    root = Path.cwd().resolve()
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('This dispatcher records actual GitHub execution only')
    video = root/'car_references/video02'
    dispatch = json.loads((video/'driver_s05_dispatch_r02.json').read_text())
    frames = [int(s) for s in os.environ['V02_FRAME_LIST'].split(',')]
    if frames not in dispatch['chunks']:
        raise ValueError('Requested frame chunk differs from the explicit dispatch')
    if sha(video/'driver_s05_canary_request_r02.json') != dispatch['request_sha256']:
        raise ValueError('Native request changed after dispatch preparation')
    request_name='driver_canary_request.json' if frames==[126] else 'driver_s05_canary_request_r02.json'
    request_relative='car_references/video02/'+request_name
    if frames==[126] and sha(video/request_name)!=dispatch['f126_request_sha256']:
        raise ValueError('F126 support repair request changed after dispatch')
    for name in ['LuckiestGuy-Regular.ttf','LuckiestGuy-LICENSE.txt',
                 'Montserrat_700Bold.ttf','Montserrat-OFL.txt']:
        (video/'fonts').mkdir(exist_ok=True)
        shutil.copy2(root/'shared/fonts'/name,video/'fonts'/name)
    prepare=[sys.executable,str(video/'prepare_assets.py'),'--project-root',str(root),'--request',request_relative]
    for frame in frames:
        prepare += ['--frame',str(frame)]
    subprocess.run(prepare,check=True,timeout=600)
    output=root/'v02_output'
    output.mkdir(exist_ok=True)
    started=time.monotonic()
    rows=[]
    for frame in frames:
        target=output/f'F{frame:06d}'
        target.mkdir(exist_ok=True)
        with (target/'native.log').open('w') as log:
            result=subprocess.run(['blender','-b','--factory-startup','-t','4',
                '--python-exit-code','1','--python',str(video/'render_canary.py'),'--',
                '--project-root',str(root),'--request',request_relative,'--frame',str(frame),'--out',str(target),
                '--executor-label','github_actions_cpu'],stdout=log,stderr=subprocess.STDOUT,
                timeout=650)
        record=target/'frame_record.json'
        row={'frame':frame,'process_exit_code':result.returncode,
             'native_record_sha256':sha(record) if record.exists() else None}
        if record.exists():
            detail=json.loads(record.read_text())
            row['native_status']=detail.get('status')
            row['native_png_sha256']=detail.get('png',{}).get('sha256')
            if result.returncode==0 and detail.get('technical_render_complete') is not True:
                raise RuntimeError('Successful process lacks actual native frame completion')
        rows.append(row)
    receipt={'schema':'V02_GITHUB_NATIVE_CHUNK_RECEIPT_R01','frames':frames,
             'results':rows,'git_sha':os.environ['GITHUB_SHA'],
             'run_id':os.environ['GITHUB_RUN_ID'],'job_id':os.environ['V02_CHUNK_ID'],
             'request_sha256':dispatch['request_sha256'],
             'elapsed_seconds':time.monotonic()-started,
             'visual_or_motion_pass':False,'final_video_pass':False}
    (output/'chunk_record.json').write_text(json.dumps(receipt,indent=2)+'\n')
    return 1 if any(r['process_exit_code'] for r in rows) else 0


if __name__=='__main__':
    raise SystemExit(main())
