"""Exact 3224-frame assembly + original cut-synchronized sound design."""
import argparse,array,bisect,hashlib,json,math,os,random,subprocess,sys,wave
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'production/pipeline_tools'))
from assemble import collect,sha
from run_batch import png_size
N=3224;FPS=60;SR=44100;END=339
def audio(path,cuts):
    # Original code-synthesized music/SFX, not reference audio or sampled song.
    # Quiet warm intro -> faster analytical pulses -> dark final resonances.
    total=N*SR//FPS
    left=array.array('f',[0.])*total;right=array.array('f',[0.])*total
    rng=random.Random(41883)
    def add(start,dur,fn,pan=0.):
        first=max(0,round(start*SR));count=min(total-first,round(dur*SR))
        for i in range(max(0,count)):
            v=fn(i/SR);left[first+i]+=v*(1-pan*.45);right[first+i]+=v*(1+pan*.45)
    # An original four-note palette with subdued bass, no borrowed melody.
    tones=(110.,130.8128,146.8324,123.4708,110.,164.8138,146.8324,130.8128)
    for beat in range(math.ceil(N/FPS/.48)):
        t=beat*.48;freq=tones[(beat//2)%len(tones)]
        add(t,.43,lambda u,f=freq:.052*math.sin(2*math.pi*f*u)*math.exp(-6*u)*min(1.,u/.008),-.12 if beat%2 else .12)
        if beat%2==0:
            add(t,.17,lambda u:.09*math.sin(2*math.pi*(48*u+32*(1-math.exp(-23*u))/23))*math.exp(-28*u))
    # Exact visible knife event frames. After acceleration, limit transient
    # density (but not the visual cut count) to prevent audio clipping.
    last=-1.
    for c in cuts:
        t=c['frame']/FPS;k=c['count']
        if k==0 or t-last<.055:continue
        last=t;dur=.105 if k<75 else .070
        f=410. if k<75 else min(2400.,780.+k*3.2)
        def transient(u,f=f,k=k):
            env=math.exp(-u*(38 if k<75 else 66))*min(1,u/.003)
            return env*(.038*math.sin(2*math.pi*(f*u-220*u*u))+.026*(2*rng.random()-1))
        add(t,dur,transient,(-.35 if k%2 else .35))
    add(48.13,4.5,lambda u:.072*math.sin(2*math.pi*55*u)*math.sin(min(1,u/.45)*math.pi/2)*math.exp(-.8*u))
    # Learned loudness arc of the two actual references: soft opening,
    # steady rhythmic exploration, energetic nucleus/proton climax35-40s,
    # then dark descent and a quieter resolved ending. Original composition;
    # neither reference waveform nor melody is used. Values below describe
    # relative envelope, not a claim of exact reference music.
    knots=[(0,.70),(5,.80),(18,.92),(26,1.0),(32,1.12),(35,1.32),(38,1.50),
           (41,.99),(46,.82),(48.1,.86),(N/FPS,.65)]
    def envelope(t):
        n=max(0,min(len(knots)-2,bisect.bisect_right([p[0] for p in knots],t)-1))
        a,g=knots[n];b,h=knots[n+1]
        u=max(0.,min(1.,(t-a)/(b-a)));u=u*u*(3.-2.*u)
        return g+(h-g)*u
    # Normalize an independently generated soundtrack with a soft limiter;
    # prevent overlap of accelerated cut accents from clipping.
    power=sum(left[i]*left[i]+right[i]*right[i] for i in range(total))/(2*total)
    gain=min(4.0,.16/max(1e-6,math.sqrt(power)))
    pcm=array.array('h')
    for i in range(total):
        t=i/SR;fade=min(1.,t/.12,(N/FPS-t)/.38);g=gain*envelope(t)*fade
        pcm.extend((int(32767*.94*math.tanh(left[i]*g/.94)),int(32767*.94*math.tanh(right[i]*g/.94))))
    with wave.open(str(path),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes(pcm.tobytes())

def main():
    p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);report={'film':'hamburger','status':'STARTED','visual_approved':False,'audio':'original_synthesized'}
    path=a.out/'review.json'
    try:
        plan=json.loads(Path('burger-input/plan.json').read_text());exp={(b['start'],b['end']) for b in plan['batches']}
        receipts=list(a.cache.rglob('batch_receipt.json'));available=set();failed=[]
        for r in receipts:
            x=json.loads(r.read_text())
            for t in x.get('tasks',[]):
                fs=t.get('expected_frames',[])
                if x.get('pixel_key')==plan['pixel_key'] and t.get('status')=='TECHNICAL_PASS' and fs:available.add((fs[0],fs[-1]))
                elif fs:failed.append({'range':[fs[0],fs[-1]],'error':t.get('error','incomplete')})
        report['missing_ranges']=sorted(exp-available);report['failed_attempts']=failed
        assert not report['missing_ranges'],'Incomplete coverage. Rerun only failed shards.'
        ordered=collect(plan,'hamburger',[a.cache]);assert len(ordered)==len(exp)
        cuts=[x for x in json.loads(Path('production/timings.json').read_text())['watermelon']['cuts'] if x['count']<=END]
        starts=[x['frame'] for x in cuts];seen=0;retained=0
        for c in ordered:
            r=Path(c['receipt']);rec=json.loads(r.read_text());task=rec['tasks'][0]
            assert rec['commit']==plan['commit'] and rec['asset_sha256']==plan['asset']['sha256']
            native=r.parent/'hamburger'/task['native_scene_receipt']['path'];assert sha(native)==task['native_scene_receipt']['sha256']
            p=json.loads(native.read_text())
            assert p['asset']['asset_sha256']==plan['asset']['sha256'] and p['native_geometry'] is True and p['reference_raster_playback'] is False
            assert [x['frame'] for x in p['frames']]==c['frames']
            for f in p['frames']:
                n=f['frame'];assert f['count']==cuts[max(0,bisect.bisect_right(starts,n)-1)]['count']
                seen+=1
            hashes={x['frame']:x['sha256'] for x in task['frames']}
            for f in task['retained_png_frames']:
                png=r.parent/'hamburger'/'preview'/f'frame_{f:06d}.png';assert sha(png)==hashes[f] and png_size(png)==[1080,1920];retained+=1
        assert seen==N
        concat=a.out/'concat.txt'
        def quote(p):return "'"+str(p.resolve()).replace("'","'\\''")+"'"
        concat.write_text(''.join(f"file {quote(x['video'])}\nduration {len(x['frames'])/FPS:.12f}\n" for x in ordered))
        soundtrack=a.out/'original_sound.wav';audio(soundtrack,cuts)
        video=a.out/'HAMBURGER_FULL_NATIVE_CANDIDATE.mp4'
        subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(concat),'-i',str(soundtrack),
          '-map','0:v:0','-map','1:a:0','-c:v','copy','-video_track_timescale','15360','-c:a','aac','-b:a','192k','-movflags','+faststart',str(video)],check=True)
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_frames','-select_streams','v:0','-show_entries','frame=best_effort_timestamp:stream=width,height,avg_frame_rate,time_base,codec_name','-of','json',str(video)]))
        v=probe['streams'][0];assert [v['width'],v['height']]==[1080,1920] and v['avg_frame_rate']=='60/1' and v['time_base']=='1/15360'
        assert [int(x['best_effort_timestamp']) for x in probe['frames']]==[256*f for f in range(N)]
        subprocess.run(['ffmpeg','-v','error','-i',str(video),'-f','null','-'],check=True)
        audio_probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_streams','-of','json',str(video)]))['streams'][0]
        assert audio_probe['codec_name']=='aac' and audio_probe['channels']==2 and audio_probe['sample_rate']=='44100'
        assert abs(float(audio_probe['duration'])-N/FPS)<.05
        # Screen every decoded frame for unusually static/black frames and
        # discontinuities at exact chunk boundaries. Screening is not a
        # substitute for comparison of the actual frames with both references.
        proc=subprocess.Popen(['ffmpeg','-v','error','-i',str(video),'-an','-vf','scale=32:56:flags=area,format=rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE)
        seams={c['start'] for c in ordered if c['start']};flags=[];previous=None;decoded=0;black=[]
        try:
            for i in range(N):
                f=proc.stdout.read(32*56*3);assert len(f)==32*56*3
                d=sum(abs(x-y) for x,y in zip(f,previous))/len(f) if previous else 0.
                if i in seams and d>28:flags.append({'frame':i,'mae':round(d,2)})
                if sum(f)/len(f)<2:black.append(i)
                previous=f;decoded+=1
            assert not proc.stdout.read(1) and proc.wait()==0
        finally:
            if proc.poll() is None:proc.kill();proc.wait()
        report.update({'status':'TECHNICAL_PASS_FULL_CANDIDATE','round_1':{'native_frames':seen,'retained_pngs':retained,'shards':len(ordered),'exact_pts':True},
             'round_2':{'decoded':decoded,'black_frames':black,'seam_flags':flags,'visual_source_review':'REQUIRED'},
             'round_3':{'aac_stereo':True,'audio_duration':audio_probe['duration'],'final_visual_acceptance':False},
             'sha256':sha(video),'duration':N/FPS,'asset':plan['asset']})
        soundtrack.unlink()
    except Exception as e:report['status']='FAILED_NEEDS_RECOVERY';report['error']=str(e);raise
    finally:path.write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
