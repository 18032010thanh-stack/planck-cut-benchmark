#!/usr/bin/env python3
"""Full-length candidate assembly and technical/statistical QA, not visual approval."""
import argparse, bisect, json, math, subprocess, sys
from pathlib import Path
from assemble import collect, sha
from run_batch import png_size

def write(path,value):
    path.write_text(json.dumps(value,indent=2)+'\n')

def inspect_chunks(plan,film,root,out):
    expected=[(t['start'],t['end']) for b in plan['batches'] for t in b['tasks'] if t['film']==film]
    present=set(); failures=[]
    for p in root.rglob('batch_receipt.json'):
        r=json.loads(p.read_text())
        if r.get('pixel_key')!=plan['pixel_key'] or r.get('video_key')!=plan['video_key']:continue
        for t in r.get('tasks',[]):
            if t['film']!=film:continue
            frames=t.get('expected_frames',[])
            if frames and t.get('status')=='TECHNICAL_PASS' and 'video' in t:
                present.add((frames[0],frames[-1]))
            else:failures.append({'receipt':str(p),'frames':frames,'error':t.get('error','Incomplete')})
    missing=sorted(set(expected)-present)
    write(out/'coverage.json',{'film':film,'expected_chunks':len(expected),'reported_complete_chunks':len(present),'missing_ranges':missing,'failed_attempts':failures,'visual_approved':False})
    assert not missing,'Missing native chunks; rerun failed jobs only'
    chunks=collect(plan,film,[root])
    assert [(c['start'],c['end']) for c in chunks]==sorted(expected)
    timing=json.loads(Path('production/timings.json').read_text())[film]['cuts']
    starts=[c['frame'] for c in timing]
    total=0; kept=0
    for c in chunks:
        receipt=Path(c['receipt']); r=json.loads(receipt.read_text())
        assert r['commit']==plan['commit'] and r['manifest_sha256']==plan['manifest_sha256']
        t=next(x for x in r['tasks'] if x['film']==film and x['expected_frames']==c['frames'])
        path=receipt.parent/film/t['native_scene_receipt']['path']
        assert sha(path)==t['native_scene_receipt']['sha256']
        native=json.loads(path.read_text())
        assert native['native_geometry'] is True and native['reference_raster_playback'] is False
        assert native['samples']==16 and native['blender']=='4.3.2'
        assert [f['frame'] for f in native['frames']]==c['frames']
        for f in native['frames']:
            n=f['frame']; scene_n=1520 if film=='strawberry' and n<2 else n
            # HUD source count is locked to the original measured timeline.
            count=(333 if film=='strawberry' else 342) if scene_n>=2880 else timing[max(0,bisect.bisect_right(starts,scene_n)-1)]['count']
            assert f['count']==count,(film,n,f['count'],count)
            total+=1
        hashes={f['frame']:f['sha256'] for f in t['frames']}
        for n in t.get('retained_png_frames',[]):
            png=receipt.parent/film/'preview'/f'frame_{n:06d}.png'
            assert sha(png)==hashes[n] and png_size(png)==[1080,1920]
            kept+=1
    assert total==plan['config']['films'][film]['total_frames']
    return chunks,{'verified_native_frames':total,'verified_retained_pngs':kept,'verified_chunks':len(chunks)}

def screen(video,film,refs,chunks,total):
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_streams','-show_entries','frame=best_effort_timestamp:stream=width,height,time_base,avg_frame_rate,codec_name,pix_fmt','-of','json',str(video)]))
    stream=probe['streams'][0]
    assert [stream['width'],stream['height']]==[1080,1920] and stream['avg_frame_rate']=='60/1'
    assert stream['time_base']=='1/15360' and stream['codec_name']=='h264' and stream['pix_fmt']=='yuv420p'
    assert [int(f['best_effort_timestamp']) for f in probe['frames']]==[i*256 for i in range(total)],'Nonuniform timestamps'
    proc=subprocess.Popen(['ffmpeg','-v','error','-i',str(video),'-an','-vf','scale=32:56:flags=area,format=rgb24','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    sums=[[0]*7 for _ in refs]; counts=[0]*len(refs); seams=[]; prev=None; previous_stage=-1; stage=0; seam_starts={c['start'] for c in chunks if c['start']}
    repeats=0; longest=0
    try:
        for n in range(total):
            raw=proc.stdout.read(32*56*3)
            assert len(raw)==32*56*3,('Truncated decode',n)
            while n>refs[stage][1]:stage+=1
            crop=b''.join(raw[y*96+15:y*96+81] for y in range(12,42))
            for ch in range(3):
                sums[stage][ch]+=sum(raw[ch::3])
                sums[stage][3+ch]+=sum(crop[ch::3])
            if prev is not None:
                d=sum(abs(a-b) for a,b in zip(prev,crop))/len(crop)
                if stage==previous_stage:sums[stage][6]+=d
                if n in seam_starts:seams.append({'frame':n,'central_mae':round(d,3),'source_stage_motion':refs[stage][-1]})
                repeats=repeats+1 if prev==crop else 0
                longest=max(longest,repeats)
            prev=crop;previous_stage=stage;counts[stage]+=1
        assert not proc.stdout.read(1),'Extra decoded frames'
        assert proc.wait()==0
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
    rows=[]
    for i,r in enumerate(refs):
        c=counts[i];assert c==r[1]-r[0]+1
        actual=[sums[i][j]/(c*(32*56 if j<3 else 30*22)) for j in range(6)]+[sums[i][6]/max(1,c-1)]
        delta=sum(abs(a-b) for a,b in zip(actual[:6],r[3:9]))/6
        ratio=actual[6]/max(.01,r[9])
        rows.append({'start':r[0],'end':r[1],'stage':r[2],'source_metrics':r[3:],'candidate_metrics':[round(x,3) for x in actual],'color_mae':round(delta,3),'motion_ratio':round(ratio,3),'review_flag':delta>12 or (c>2 and not .6<=ratio<=1.7)})
    for s in seams:s['review_flag']=s['central_mae']>max(28,3.5*s['source_stage_motion'])
    return {'exact_pts':True,'decoded_frames':total,'stage_screening':rows,'seam_screening':seams,'max_identical_downsampled_frame_transitions':longest,'visual_approved':False,'method':'All frames decoded; aggregate RGB and central interframe differences are screening only, not a substitute for source visual comparison.'}

def main():
    p=argparse.ArgumentParser();p.add_argument('--plan',type=Path,required=True);p.add_argument('--film',required=True,choices=['strawberry','watermelon']);p.add_argument('--cache',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    report={'film':a.film,'status':'STARTED','visual_approved':False,'audio_status':'NOT_MUXED_REFERENCE_AUDIO_PRIVATE'}
    try:
        plan=json.loads(a.plan.read_text())
        assert plan['config']['stage']=='candidate'
        chunks,proof=inspect_chunks(plan,a.film,a.cache,a.out)
        report['round_1_technical']=proof
        video=a.out/(a.film.upper()+'_FULL_NATIVE_CANDIDATE.mp4')
        subprocess.run([sys.executable,str(Path(__file__).with_name('assemble.py')),'--plan',str(a.plan),'--film',a.film,'--cache',str(a.cache),'--out',str(video)],check=True)
        refs=json.loads(Path(__file__).with_name('candidate_reference_metrics.json').read_text())[a.film]
        checks=screen(video,a.film,refs,chunks,proof['verified_native_frames'])
        report['round_2_color_motion_screening']=checks
        report['round_3_seams_and_audio']={'seams_checked':len(checks['seam_screening']),'source_audio_muxed':False,'needs_private_source_comparison':True}
        report['status']='TECHNICAL_PASS_FULL_CANDIDATE';report['file_sha256']=sha(video)
        report['flagged_stage_ranges']=[[x['start'],x['end'],x['stage']] for x in checks['stage_screening'] if x['review_flag']]
        write(a.out/'review.json',report)
    except Exception as e:
        report['status']='FAILED_NEEDS_RECOVERY';report['error']=str(e);write(a.out/'review.json',report);raise
if __name__=='__main__':main()
