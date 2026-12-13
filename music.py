"""Per Floor original cue / 120 bpm. Beat grids are in frames. Stereo 48kHz."""
from math import *
from pathlib import Path
from scipy.signal import butter,sosfilt,resample_poly
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d
import numpy as np,os,json
sr=48000
rng=np.random.default_rng(411)
n=sr*27
beat=np.zeros((n,2));fx=beat.copy();speech=beat.copy()
def sec(d):return np.arange(round(d*sr))/sr
def noise(t,a,b):return sosfilt(butter(2,[a,b],btype='bandpass',fs=sr,output='sos'),rng.normal(size=len(t)))
def env(t,d=3,a=.004):return np.minimum(1,t/a)*np.exp(-t*d)*np.clip((t[-1]-t)/.022,0,1)
def snd(track,f,x,vol=1,p=0,delay=0):
    k=int(f*2000)
    if k>=n:return
    y=x[:,None]*np.array([sqrt(1-p),sqrt(1+p)])*vol
    if k<0:y=y[-k:];k=0
    k2=min(n,k+len(y));track[k:k2]+=y[:k2-k]
    if delay and k< n-sr*.2:snd(track,f+delay,x,vol*.11,-p)
def hz(m):return 440*2**((m-69)/12)
def note(f,key,d,v,p=0,mode=0):
    t=sec(d);h=hz(key);r=t*tau*h
    if mode==0:
        x=(np.sin(r+np.sin(2*r)*2.8*np.exp(-t*9))+.23*np.sin(r*2.003)+.081*np.sin(r*4.01))*env(t,5.1,.009)
    elif mode==1:x=np.tanh(np.sin(r)*1.93+np.sin(2*r)*.54+.53*np.sin(3*r))*env(t,2.6,.024)
    elif mode==2:x=(np.sin(r+np.sin(3*r)*.61)+.49*np.sin(r*1.006)+.22*np.sin(r*2.001))*env(t,3.24,.011)
    snd(beat,f,x,v,p,4.5 if mode!=1 else 0)
def crash(f,v=1):
    t=sec(.84)
    snd(fx,f,np.sin(tau*(44*t+4.1*(1-np.exp(-39*t))))*env(t,6,.001),.44*v)
    snd(fx,f,noise(t,140,4200)*env(t,9,.002),.285*v,0,2)
def sweep(f,d,v,p=0):
    t=sec(d);x=noise(t,211,1577)*np.sin(pi*t/d)**2
    snd(fx,f,x,v,p)
    snd(fx,f,np.sin(tau*(268*t-114*t*t/d))*np.sin(pi*t/d)**3,.093*v,p)
def click(f,v=.3,p=0):
    t=sec(.22)
    x=(noise(t,433,6901)*.56+np.sin(1321*t)*.49+np.sin(5305*t)*.24)*env(t,61,.001)
    snd(fx,f,x,v,p,1.4)
def bell(f,k,v=.17,p=0):
    t=sec(1.14)
    snd(fx,f,(np.sin(tau*t*k)+.17*np.sin(tau*t*k*2.55)+.14*np.sin(tau*t*k*4.61))*env(t,4.2),v,p,3)
def motor(f,d,v):
    t=sec(d);r=tau*(45*t-7*t*t/d+2*np.sin(5*t))
    snd(fx,f,(np.sin(r)+.44*np.sin(2*r)+.14*np.sin(4*r)+.95*noise(t,103,687))*np.sin(pi*t/d)**.44,v)
def compose():
    chords=[[57,60,64,67],[53,57,60,64],[55,59,62,69],[52,56,59,62]]
    for start,end,power in [(0,91,.66),(121,257,.97),(261,318,.36),(397,525,1.26),(580,647,.97)]:
        for idx,f in enumerate(range(start,end,12)):
            chord=chords[idx//4%4]
            if idx%4 in (0,2,3):
                for j,m in enumerate(chord):note(f+.27*j,m,.49,.048*power,(-.35+j*.22))
                note(f,chord[0]-24+(7 if idx%4==3 else 0),.427,.185*power,0,1)
            if idx%2==0 or idx%4==3:
                t=sec(.39);snd(beat,f,np.sin(tau*(53*t+3*(1-np.exp(-46*t))))*env(t,12,.001),.354*power)
            if idx%2==1:
                for s in range(3):
                    t=sec(.20);snd(beat,f+s*.34,(noise(t,991,8043)+np.sin(tau*t*183)*.24)*env(t,28,.001),.181*power,-.167+.16*s)
            for off in (0,6.34,9.43):
                t=sec(.092);snd(beat,f+off,noise(t,6308,16500)*env(t,47,.001),power*(.083 if off>6 and off<7 else .044),.42 if off<6 else -.42)
            if start in (397,121,580):
                for j in (0,1):
                    m=chord[[2,1,0,1,2,3,1,0][(idx*2+j)%8]]+12
                    note(f+j*6.2,m,.318,.049*power,(-1)**j*.32,2)
    for f in [0,43,90,149,181,211,234,259,397,470,498,581,623]:crash(f,.88 if f in [0,90,397,581] else .5)
    for f in [13,39,60,86,116,145,166,181,205,229,256,312,343,371,389,439,463,492,520,549,574,618]:
        sweep(f,.28,.374,rng.uniform(-.41,.41))
    for f in (16,65):click(f,.241)
    for j,m in enumerate([493.88,659.25,830.61,987.76]):bell(120+j*1.52,m,.125,-.45+j*.3)
    for j in range(19):
        f=157+j*3.74;t=sec(.133)
        snd(fx,f,noise(t,144,1599)*env(t,29),.401,cos(j)*.35)
        click(f+.6,.191,-cos(j)*.34)
    for j in (0,1,2):
        f=207+8*j;t=sec(.239)
        snd(fx,f,(.3*np.sin(tau*(530*t-820*t*t))+.466*noise(t,650,3677))*env(t,8),.322,-.1)
        click(f+3.7,.438);click(f+4.1,.24)
    motor(233,1.04,.139);motor(360,1.61,.13)
    click(360,.58);click(364,.274);bell(365,880,.141);bell(368,1318.5,.075)
    for f in (390,461,490):
        motor(f,.57,.188);sweep(f,.43,.76);click(f+8,.264)
    for f in (397,470,498):bell(f,659,.099,.2)
    sweep(552,.513,.44,-.3)
    for j,f in enumerate([555,557,558,572,577,580,582]):bell(f,2142+j*142,.043,-.47+.15*j);click(f,.157)
    bell(582,987.76,.133);bell(585,1318.5,.114)
    t=sec(1.01);a=tau*(36*t+44*t*t)
    snd(fx,623,(np.tanh(np.sin(a)+np.sin(a*2.06)+.61*np.sin(a*3.02)+.36*np.sin(a*6.2))+noise(t,132,919))*.155*np.sin(pi*t)**.62)
def main():
    assert os.environ.get('GITHUB_ACTIONS')=='true'
    compose()
    mouth={}
    for i,j,k,s in json.load(open('lines.json')):
        rate,x=wavfile.read('plates/lines/%03d.wav'%i)
        y=resample_poly(x.astype(float)/32768,sr,rate)
        y=sosfilt(butter(2,92,fs=sr,output='sos',btype='highpass'),y)
        y=np.tanh(y*(.26/max(.02,np.mean(y*y)**.5)))
        y*=np.minimum(1,np.arange(len(y))[::-1]/510)
        snd(speech,i,y,.88,-.09 if k=='P' else .09,2.36)
        for f in range(i,j):
            a=y[(f-i)*2000:(f-i+1)*2000]
            rms=float(np.sqrt(np.mean(a*a))) if len(a) else 0
            mouth[f]=round(min(.968,max(0,rms*3.02-.16)),4)
    Path('export/jaw.json').write_text(json.dumps(mouth))
    duck=np.repeat(1-.57*np.clip(gaussian_filter1d(np.abs(speech[:,0]).reshape(-1,480).mean(1),7)*10,0,1),480)
    final=(beat+fx)*duck[:,None]+speech
    final=.882*np.tanh(final*1.54)
    final[-7200:]*=np.linspace(1,0,7200)[:,None]
    for n,m in [('score',beat),('sfx',fx),('dialogue',speech),('mix',final)]:
        wavfile.write('export/'+n+'.wav',sr,(np.clip(m,-.999,.999)*32767).astype(np.int16))
if __name__=='__main__':main()
