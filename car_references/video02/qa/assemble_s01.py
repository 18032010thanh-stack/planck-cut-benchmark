"""Join29 actual GitHub outputs with the retained Cloud F8, without rendering."""
from pathlib import Path
import hashlib,json,os,shutil,struct,subprocess

SOURCE='e2dae0b453dad537dc5bcff0ef87b1f383dec882cb08cb80776433eaa86528f6'
GH_RUN='49531963580'

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('This assembly preserves an actual GitHub execution identity')
    root=Path.cwd();config=root/'car_references/video02/qa/s01/integration.json'
    cfg=json.loads(config.read_text())
    assert cfg['github_run_id']==int(GH_RUN) and cfg['frames']==list(range(30))
    inputs=root/'s01_inputs';out=root/'s01_review';out.mkdir(exist_ok=True)
    frames=out/'frames';frames.mkdir(exist_ok=True)
    evidence=[]
    for frame in range(30):
        if frame==8:
            folder=root/'car_references/video02/qa/s01/cloud_f8'
            png=folder/'frame_000008.png';record=folder/'frame_record.json'
            assert sha(png)==cfg['cloud_f8']['png_sha256']
            assert sha(record)==cfg['cloud_f8']['record_sha256']
        else:
            pngs=list(inputs.glob(f'**/frame_{frame:06d}.png'))
            records=list(inputs.glob(f'**/F{frame:06d}/frame_record.json'))
            if len(pngs)!=1 or len(records)!=1:
                raise ValueError(f'Frame {frame}: expected one actual image and original record; got {len(pngs)}/{len(records)}')
            png,record=pngs[0],records[0]
        r=json.loads(record.read_text())
        assert r['schema']=='CAR_VIDEO_02_NATIVE_CANARY_RECEIPT_R01'
        assert r['frame']==frame and r['source_sha256']==SOURCE
        assert r['source_frame_count']==1086 and r['fps']==24
        assert r['technical_render_complete'] is True
        assert r['actual_individual_scene_save_reopen'] is True
        assert r['blender_build_hash']=='32f5fdce0a0a'
        assert r['png']['source']=='ACTUAL_BLENDER_NATIVE_RENDER'
        assert r['png']['sha256']==sha(png) and r['png']['bytes']==png.stat().st_size
        data=png.read_bytes();assert data[:8]==b'\x89PNG\r\n\x1a\n'
        assert struct.unpack('>II',data[16:24])==(720,1280)
        rp=r['render_profile']
        assert (rp['engine'],rp['samples'],rp['width'],rp['height'])==('CYCLES',32,720,1280)
        actor=r['native_actor'];assert actor['frame']==frame and actor['source_sha256']==SOURCE
        assert len(actor['native_phone_surface_hits'])==2
        assert r['native_typography']['frame']==frame
        if frame==8:
            assert r['execution_environment']=='CLOUD_BLENDER_CPU' and r['github_actions_run_id'] is None
        else:
            assert r['execution_environment']=='GITHUB_ACTIONS_CPU' and str(r['github_actions_run_id'])==GH_RUN
        target=frames/f'frame_{frame:06d}.png';shutil.copy2(png,target)
        evidence.append({'frame':frame,'png_sha256':sha(png),'original_record_sha256':sha(record),
            'producer':r['execution_environment'],'producer_run':r['github_actions_run_id'],
            'drawing_id':actor['drawing_id'],'source_exposure_hold':actor['source_exposure_hold'],
            'source_snapshot_hashes':r['input_sha256'],'native_render_seconds':r['render_seconds'],
            'native_visual_or_motion_pass_promoted':False})
    movie=out/'CAR_V02_S01_NATIVE_30_FRAME_REVIEW.mp4'
    command=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-framerate','24',
        '-start_number','0','-i',str(frames/'frame_%06d.png'),'-frames:v','30',
        '-c:v','libx264','-preset','medium','-crf','15','-pix_fmt','yuv420p','-an','-movflags','+faststart',str(movie)]
    subprocess.run(command,check=True,timeout=120)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(movie)]))
    video=probe['streams'][0];assert (video['width'],video['height'],video['r_frame_rate'],int(video['nb_read_frames']))==(720,1280,'24/1',30)
    sheet=out/'CAR_V02_S01_ALL30_NATIVE_CONTACT_SHEET.jpg'
    filters="scale=180:320,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='F%{n}':x=8:y=8:fontsize=17:fontcolor=white:box=1:boxcolor=black@0.8,tile=6x5"
    subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-framerate','24','-i',str(frames/'frame_%06d.png'),'-vf',filters,'-frames:v','1','-q:v','2',str(sheet)],check=True,timeout=120)
    proof={'schema':'CAR_V02_S01_ACTUAL_NATIVE_ASSEMBLY_R01','source_sha256':SOURCE,'frames':30,'fps':24,
        'resolution':[720,1280],'github_producer_run':int(GH_RUN),'retained_cloud_frame':8,
        'exact_image_and_record_checks_passed':True,'new_render_calls':0,'source_images_in_output':False,
        'movie_sha256':sha(movie),'movie_bytes':movie.stat().st_size,'contact_sheet_sha256':sha(sheet),
        'original_producers':evidence,'assembly_run_id':os.environ['GITHUB_RUN_ID'],
        'assembly_commit':os.environ['GITHUB_SHA'],'visual_review_complete':False,
        'motion_review_complete':False,'audio_present':False,'final_video_pass':False,
        'note':'Only the30-frame opening is assembled. Original producer receipts are preserved without retroactive acceptance; this is a720p review, not the1080p final.'}
    (out/'S01_ASSEMBLY_PROVENANCE.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps({'frames':30,'github':29,'retained_cloud':1,'new_render_calls':0,'movie_sha256':sha(movie)}))

if __name__=='__main__':main()
