import subprocess,json
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks,peak_widths
from pathlib import Path
root=Path('/workspace/scratch/59542b6d7087');src=root/'handoff/05_PRIVATE_INPUT/VIDEO_01_REFERENCE.mp4'
r=subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-i',str(src),'-vf',"select='between(n,188,217)',crop=1080:250:0:0",'-vsync','0','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],capture_output=True,check=True)
a=np.frombuffer(r.stdout,np.uint8).reshape((-1,250,1080,3));out=[]
for i,pixels in enumerate(a):
 f=188+i
 col=np.median(pixels[20:230].astype(float).mean(axis=2),axis=0)
 smooth=gaussian_filter1d(col,25)
 deficit=(smooth-gaussian_filter1d(col,1))/np.maximum(smooth,1)
 peaks,properties=find_peaks(deficit,prominence=.008,distance=25)
 widths=peak_widths(deficit,peaks,rel_height=.5)[0]
 picks=[{'x_pixel':int(x),'normalized_x':float(x/1080),'normalized_depth':float(deficit[x]),'prominence':float(pr),'fwhm_pixels':float(w)} for x,pr,w in zip(peaks,properties['prominences'],widths) if 20<x<1060 and 2<w<40]
 picks=sorted(picks,key=lambda d:-d['prominence'])[:5]
 out.append({'frame':f,'candidate_streak_peaks':picks})
(root/'mall_appearance_numeric/film_column_peaks.json').write_text(json.dumps({'method':'Median upper250px RGB columns after25px Gaussian trend; candidate peaks require visual source check','rows':out},indent=2)+'\n')
for row in out:
 if 191<=row['frame']<=200:print(json.dumps(row))
