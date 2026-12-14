"""Run one real Blender shard, then encode/verify and retain source evidence."""
import argparse,json,os,subprocess,sys,shutil,hashlib,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'production/pipeline_tools'))
from run_batch import encode,png_size,sha
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def main():
    p=argparse.ArgumentParser();p.add_argument('--batch',required=True);p.add_argument('--out',type=Path,default=Path('burger-output'))
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    plan=json.loads(Path('burger-input/plan.json').read_text());lock=plan['asset']
    assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ['GITHUB_SHA']==plan['commit']
    assert sha(Path('burger-input/burger.glb'))==lock['sha256']
    for name,h in plan['identity']['files'].items():assert sha(ROOT/name)==h,name
    b=next(x for x in plan['batches'] if x['id']==a.batch);expected=list(range(b['start'],b['end']+1))
    film=a.out/'hamburger';film.mkdir();frames=film/'frames';frames.mkdir()
    runtime={k:(Path('pipeline-evidence')/k).read_text() for k in ('blender-version.txt','runtime-sha256.txt')}
    runtime_identity=hashlib.sha256(json.dumps(runtime,sort_keys=True).encode()).hexdigest()
    task={'film':'hamburger','expected_frames':expected,'status':'STARTED','frames':[]}
    rec={'schema':'planck-fruit-batch/1','batch':b,'pixel_key':plan['pixel_key'],'video_key':plan['video_key'],
         'commit':plan['commit'],'run_id':plan['run_id'],'run_attempt':os.environ['GITHUB_RUN_ATTEMPT'],
         'runtime_identity':runtime_identity,'asset_sha256':lock['sha256'],'status':'STARTED','tasks':[task]}
    receipt=a.out/'batch_receipt.json';write(receipt,rec)
    try:
        command=['xvfb-run','-a','-s','-screen 0 1280x1024x24','blender','-b','-noaudio','--threads',str(os.cpu_count() or 4),'--python-exit-code','2','--python','hamburger/render_burger.py','--','--asset','burger-input/burger.glb','--lock','burger-input/asset_lock.json','--output',str(frames),'--start',str(b['start']),'--end',str(b['end'])]
        task['render_argv']=command
        t=time.monotonic()
        with (film/'blender.log').open('w') as log:
            proc=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1,start_new_session=True)
            try:
                for line in proc.stdout:
                    log.write(line)
                    if any(s in line for s in ('FRAME_RECEIPT','Error','Traceback','RENDER_COMPLETE','Saved:')):print(line.rstrip(),flush=True)
                assert proc.wait()==0,'Blender error'
            finally:
                if proc.poll() is None:proc.kill();proc.wait()
        paths={int(x.stem.split('_')[-1]):x for x in frames.glob('frame_*.png')}
        assert sorted(paths)==expected
        native=frames/'native_render_receipt.json';proof=json.loads(native.read_text())
        assert proof['film']=='hamburger' and proof['native_geometry'] is True and proof['reference_raster_playback'] is False and proof['asset']['asset_sha256']==lock['sha256']
        assert proof['samples']==16 and proof['blender']=='4.3.2' and not proof['validation_only']
        assert [f['frame'] for f in proof['frames']]==expected
        for f in expected:
            assert png_size(paths[f])==[1080,1920]
            task['frames'].append({'frame':f,'sha256':sha(paths[f]),'bytes':paths[f].stat().st_size})
        dest=film/'native_render_receipt.json';shutil.copy2(native,dest)
        task['native_scene_receipt']={'path':dest.name,'sha256':sha(dest)}
        task['video']=encode(paths,film,plan['config'],expected)
        preview=film/'preview';preview.mkdir()
        keep=sorted(set(expected)&{0,26,59,91,158,221,222,357,480,720,900,1100,1264,1405,1470,1543,1596,1700,1800,1898,2074,2103,2158,2185,2422,2599,2815,2852,2859,2888,3000,3223})
        for f in keep:shutil.copy2(paths[f],preview/paths[f].name)
        task['retained_png_frames']=keep;task['wall_seconds']=round(time.monotonic()-t,3)
        shutil.rmtree(frames);task['status']=rec['status']='TECHNICAL_PASS'
    except Exception as e:
        task['status']=rec['status']='FAILED';task['error']=str(e);raise
    finally:write(receipt,rec)
if __name__=='__main__':main()
