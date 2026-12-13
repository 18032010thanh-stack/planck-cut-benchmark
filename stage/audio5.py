"""Rebalance existing Astra stems, match timing and add Foley only to the repaired actions."""
import os
assert os.environ.get('GITHUB_ACTIONS')=='true'
from pathlib import Path
import sys
sys.path.insert(0,os.getcwd())
import json,subprocess,numpy as np
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d
import imageio_ffmpeg as ff
import music as a
from math import pi,tau
out=Path('mix5');out.mkdir(exist_ok=True)
def stem(name):
 sr,d=wavfile.read('audio/'+name+'.wav')
 assert sr==48000 and d.shape==(599*2000,2)
 return d.astype(float)/32768
music=stem('score');fx=stem('sfx');talk=stem('dialogue')
l,r=366*2000,413*2000
dry=talk[l:r].copy()
subprocess.run([ff.get_ffmpeg_exe(),'-v','error','-y','-f','f32le','-ar','48000','-ac','2','-i','pipe:0','-af','atempo=0.827','-c:a','pcm_s16le','mix5/Guest.wav'],input=dry.astype('<f4').tobytes(),check=True)
new=wavfile.read('mix5/Guest.wav')[1].astype(float)/32768
talk[l:r]=new[:r-l];talk[r-360:r]*=np.linspace(1,0,360)[:,None]
# Subtle room slap at the doorway, fade out natural reflections.
talk[2490:]+=talk[:-2490,::-1]*.055
newfx=np.zeros_like(fx)
def layer(f,w,amount,pan=0):a.snd(newfx,f-1,w,amount,pan)
for j,f in enumerate((263,266,269,273,277,280,353,357)):
 t=a.sec(.148);x=a.noise(t,810,6210)*np.sin(t*pi/.148)**1.3
 layer(f,x,.135,(-1)**j*.3)
for f,hz in [(286,799),(300,95),(306,126),(309,584),(317,318),(323,397),(336,224),(344,776),(362,108),(590,262)]:
 t=a.sec(.298)
 layer(f,(np.sin(hz*tau*t)+.52*np.sin(hz*1.64*tau*t))*a.env(t,19),.131)
 layer(f,a.noise(t,148,3150)*a.env(t,24),.236)
t=a.sec(.26);layer(590,(a.noise(t,596,9356)*1.42+np.sin(2115*t))*a.env(t,32,.0006),.29)
# Restore dialogue presence where music and the accented montage overlap.
loud=gaussian_filter1d(np.abs(talk).reshape(-1,400,2).mean((1,2)),9)
duck=np.repeat(1-.66*np.clip(loud*9.3,0,1),400)[:,None]
stereo=(music+fx+newfx)*duck+talk*1.035
mix=.692*np.tanh(stereo*1.54)
mix[-7200:]*=np.linspace(1,0,7200)[:,None]
for n,y in [('Foley',newfx),('Voices',talk),('Stereo',mix)]:wavfile.write(str(out/(n+'.wav')),48000,(np.clip(y,-.999,.999)*32767).astype(np.int16))
jaw={}
for f in range(367,414):
 q=talk[(f-1)*2000:f*2000];jaw[f]=round(float(np.clip(np.sqrt((q*q).mean())*3.05-.16,0,.968)),4)
(out/'jaw5.json').write_text(json.dumps(jaw))
