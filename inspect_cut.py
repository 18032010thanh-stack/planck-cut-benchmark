"""Decode, never modify the submitted cut. Extract motion and sound measurements."""
import json,math,os,subprocess,sys,numpy as np
from pathlib import Path
def check(path):
    file=Path(path);cmd=['ffmpeg','-loglevel','error','-i',str(file)]
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams','-show_format',str(file)]))
    vid=next(s for s in info['streams'] if s['codec_type']=='video')
    n=int(vid['nb_frames'])
    data=subprocess.check_output(cmd+['-an','-vf','scale=108:192','-f','rawvideo','-pix_fmt','rgb24','-'])
    im=np.frombuffer(data,np.uint8).reshape(-1,192,108,3)
    assert n==len(im) and (vid['width'],vid['height'],vid['r_frame_rate'])==(1080,1920,'24/1')
    pix=im[:,41:,:,:].astype(np.float32)
    d=np.abs(pix[1:]-pix[:-1]).mean((1,2,3))
    result=dict(frames=n,seconds=n/24,video=vid['codec_name'],fps=vid['r_frame_rate'],resolution=[vid['width'],vid['height']],diff_quantiles=np.percentile(d,[0,5,50,95,100]).round(4).tolist(),possible_holds=(np.where(d<.1)[0]+1).tolist(),large_changes=(np.where(d>39)[0]+1).tolist(),dark=(np.where(pix.mean((1,2,3))<10)[0]).tolist(),blown=(np.where(pix.mean((1,2,3))>245)[0]).tolist())
    if any(s['codec_type']=='audio' for s in info['streams']):
        audio=np.frombuffer(subprocess.check_output(cmd+['-vn','-ar','48000','-ac','2','-f','f32le','-']),'<f4').reshape(-1,2)
        result.update(audio_seconds=len(audio)/48000,peak_dBFS=round(float(20*np.log10(np.max(np.abs(audio)))),2),RMS_dBFS=round(float(10*np.log10(np.mean(audio**2))),2),audio_over_0dB=int(np.count_nonzero(np.abs(audio)>1)))
    print(json.dumps(result,indent=1))
if __name__=='__main__':check(sys.argv[1])
