"""GitHub-only native worker. A completed job does not approve image quality."""
from collections import Counter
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
    request_path=(ROOT/os.environ.get('UPHILL_REQUEST_PATH','uphill/request.json')).resolve()
    if not request_path.is_relative_to(ROOT/'uphill') or request_path.suffix!='.json' or not request_path.is_file():
        raise ValueError('Request must be an existing JSON file inside this checkout/uphill')
    request=json.loads(request_path.read_text())
    assert request['authorized'] is True and request['schema']=='uphill.environment.request/v1'
    job=next(j for j in request['jobs'] if j['id']==os.environ['RENDER_JOB_ID'])
    output=ROOT/'uphill-output';output.mkdir(exist_ok=True)
    src={p.relative_to(ROOT).as_posix():sha(p) for p in sorted((ROOT/'uphill').iterdir()) if p.suffix in ['.py','.json','.mjs','.txt']}
    report={'schema':'uphill.native-render/v1','project':'driving-manual-uphill',
            'source_commit':os.environ['GITHUB_SHA'],'run_id':os.environ['GITHUB_RUN_ID'],
            'run_attempt':os.environ['GITHUB_RUN_ATTEMPT'],'request_id':request['id'],
            'request_path':request_path.relative_to(ROOT).as_posix(),
            'job':job,'source_hashes':src,'actor_free':True,'visual_status':'NOT_REVIEWED','frames':[]}
    try:
        from uphill.prepare_assets import prepare
        from uphill.scene import build,evaluate,bake_timeline
        from uphill.finish import process_frame
        from uphill.native_equivalence import load_equivalence, encode_state
        import bpy
        start=time.monotonic()
        assets=prepare(ROOT/'uphill-assets')
        ctx=build(assets,samples=request.get('samples',32))
        equivalence=load_equivalence(ROOT,request)
        representatives=equivalence['mapping'] if equivalence else {f:f for f in job['frames']}
        remaining=Counter(representatives[f] for f in job['frames'])
        native_cache={}
        if equivalence:
            report['native_equivalence']={k:v for k,v in equivalence.items() if k!='mapping'}
        report['build_seconds']=round(time.monotonic()-start,3)
        if job.get('archive_scene',False):
            bake_timeline(ctx)
            bpy.ops.file.pack_all()
            scene_path=output/'UPHILL_ENVIRONMENT_CANDIDATE.blend'
            bpy.ops.wm.save_as_mainfile(filepath=str(scene_path),compress=True)
            report['scene']={'file':scene_path.name,'sha256':sha(scene_path)}
            from uphill.interaction_timeline import export_interaction_timeline
            report['interaction_timeline']=export_interaction_timeline(
                ctx,output/'INTERACTION_TIMELINE.json',scene_receipt=report['scene'],
                source_commit=report['source_commit'],source_hashes=src)
        for f in job['frames']:
            start=time.monotonic()
            state=evaluate(ctx,f)
            representative=representatives[f]
            signature=encode_state(ctx) if equivalence else b''
            if representative in native_cache:
                cached=native_cache[representative]
                if signature!=cached['signature']:
                    raise RuntimeError('Native alias changed visibly; regenerate equivalence: '+str(f))
                native,raw_sha=cached['path'],cached['sha256']
                reused=True
            else:
                if representative!=f:
                    raise RuntimeError('Representative must render before its aliases')
                native=output/('native_F%04d.png'%representative)
                ctx['scene'].render.filepath=str(native)
                bpy.ops.render.render(write_still=True)
                raw_sha=sha(native)
                native_cache[representative]={'path':native,'sha256':raw_sha,'signature':signature}
                reused=False
            dest=output/('F%04d.png'%f)
            process_frame(native,dest,f)
            report['frames'].append(dict(state,file=dest.name,sha256=sha(dest),native_sha256=raw_sha,
                native_representative_frame=representative,native_reused=reused,
                native_state_sha256=hashlib.sha256(signature).hexdigest() if equivalence else None,
                render_and_finish_seconds=round(time.monotonic()-start,3)))
            remaining[representative]-=1
            if remaining[representative]==0:
                if not request.get('retain_native',False):native.unlink()
                del native_cache[representative]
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
