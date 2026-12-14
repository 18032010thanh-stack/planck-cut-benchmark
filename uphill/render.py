"""GitHub-only native worker. A completed job does not approve image quality."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('Production rendering is authorized on GitHub Actions only')
    request=json.loads((ROOT/'uphill/request.json').read_text())
    assert request['authorized'] is True and request['schema']=='uphill.environment.request/v1'
    job=next(j for j in request['jobs'] if j['id']==os.environ['RENDER_JOB_ID'])
    output=ROOT/'uphill-output';output.mkdir(exist_ok=True)
    src={p.relative_to(ROOT).as_posix():sha(p) for p in sorted((ROOT/'uphill').iterdir()) if p.suffix in ['.py','.json','.mjs','.txt']}
    report={'schema':'uphill.native-render/v1','project':'driving-manual-uphill',
            'source_commit':os.environ['GITHUB_SHA'],'run_id':os.environ['GITHUB_RUN_ID'],
            'run_attempt':os.environ['GITHUB_RUN_ATTEMPT'],'request_id':request['id'],
            'job':job,'source_hashes':src,'actor_free':True,'visual_status':'NOT_REVIEWED','frames':[]}
    try:
        from uphill.prepare_assets import prepare
        from uphill.scene import build,evaluate,bake_timeline
        from uphill.finish import process_frame
        import bpy
        start=time.monotonic()
        assets=prepare(ROOT/'uphill-assets')
        ctx=build(assets,samples=request.get('samples',32))
        report['build_seconds']=round(time.monotonic()-start,3)
        if job.get('archive_scene',False):
            bake_timeline(ctx)
            bpy.ops.file.pack_all()
            scene_path=output/'UPHILL_ENVIRONMENT_CANDIDATE.blend'
            bpy.ops.wm.save_as_mainfile(filepath=str(scene_path),compress=True)
            report['scene']={'file':scene_path.name,'sha256':sha(scene_path)}
        for f in job['frames']:
            start=time.monotonic()
            state=evaluate(ctx,f)
            native=output/('native_F%04d.png'%f)
            ctx['scene'].render.filepath=str(native)
            bpy.ops.render.render(write_still=True)
            raw_sha=sha(native)
            dest=output/('F%04d.png'%f)
            process_frame(native,dest,f)
            report['frames'].append(dict(state,file=dest.name,sha256=sha(dest),native_sha256=raw_sha,
                render_and_finish_seconds=round(time.monotonic()-start,3)))
            if not request.get('retain_native',False):native.unlink()
            (output/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
            print(json.dumps({'frame':f,'elapsed':report['frames'][-1]['render_and_finish_seconds']}),flush=True)
        shutil.copy2(assets/'asset_receipt.json',output/'asset_receipt.json')
        shutil.copy2(ROOT/'uphill/asset_manifest.json',output/'asset_manifest.json')
        report['technical_status']='COMPLETE'
    except Exception as exc:
        report['technical_status']='FAILED';report['error']=repr(exc)
        raise
    finally:
        (output/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':main()
