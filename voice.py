import os,json,numpy as np,subprocess
from scipy.io import wavfile
from scipy.signal import resample_poly
from pathlib import Path
from kokoro_onnx import Kokoro
from math import gcd
assert os.getenv('GITHUB_ACTIONS')=='true'
os.makedirs('export/lines',exist_ok=True)
base='https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
for f in ['kokoro-v1.0.onnx','voices-v1.0.bin']:
    subprocess.run(['curl','--retry','4','-fsSL',base+f,'-o',f],check=True)
model=Kokoro('kokoro-v1.0.onnx','voices-v1.0.bin')
hero=model.get_voice_style('am_michael')*.66+model.get_voice_style('am_echo')*.34
pal=model.get_voice_style('am_fenrir')*.65+model.get_voice_style('am_puck')*.35
for i,j,k,s in json.load(open('lines.json')):
    x,sr=model.create(s,voice=hero if k=='H' else pal,speed=1.08 if k=='H' else 1.12,lang='en-us')
    a=np.flatnonzero(abs(x)>.012)
    x=x[max(a[0]-600,0):a[-1]+1300]
    length=int((j-i)*sr/24)
    print(s,len(x)/sr,length/sr)
    ratio=min(1.01 if k=='H' else .961,length/len(x))
    x=resample_poly(x,int(ratio*1000),1000)
    x=x/max(abs(x))*.82
    wavfile.write('export/lines/%03d.wav'%i,sr,(32767*x).astype('int16'))
