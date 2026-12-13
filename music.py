"""Astra original cue / 120 bpm. Beat grids are in frames. Stereo 48kHz."""
from math import *
from pathlib import Path
from scipy.signal import butter,sosfilt,resample_poly
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d
import numpy as np,os,json
sr=48000
rng=np.random.default_rng(411)
n=599*2000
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
    for start,end,power in [(0,116,.52),(119,198,.67),(201,243,.29),(249,361,1.04),(367,430,.23),(445,590,1.15)]:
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
            if start in (445,249,119):
                for j in (0,1):
                    m=chord[[2,1,0,1,2,3,1,0][(idx*2+j)%8]]+12
                    note(f+j*6.2,m,.318,.049*power,(-1)**j*.32,2)
    for f in (0,35,69,117,186,199,248,283,306,335,358,445,475,505,588):crash(f,1.08 if f in (0,117,199,445,588) else .53)
    for f in [8,31,49,65,81,113,180,186,193,245,260,267,274,281,291,304,311,321,333,348,356,363,410,430,441,470,501,527,545,560,577,584]:
        sweep(f,.29,.35,rng.uniform(-.51,.51))
    for j,m in enumerate([493.88,659.25,830.61,987.76]):bell(121+j*1.82,m,.159,-.45+j*.3)
    for j in range(25):
        f=263+j*3.73;t=sec(.168)
        snd(fx,f,noise(t,144,1899)*env(t,24),.416,cos(j)*.4)
        click(f+.64,.267,-cos(j)*.36)
    for j in [0,1,2,3,4]:
        f=328+j*5;t=sec(.239)
        snd(fx,f,(.3*np.sin(tau*(530*t-820*t*t))+.466*noise(t,650,3677))*env(t,8),.343,-.1)
    motor(287,.68,.175);motor(302,.88,.136)
    click(438,.59);bell(440,1180,.1);motor(440,1.19,.18)
    t=sec(.384)
    snd(fx,588,(noise(t,780,8200)+.37*np.sin(t*1411))*env(t,21,.0004),.62,0,2.3)
    bell(589,234.9,.144)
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
        snd(speech,i-1,y,.88,-.09 if k=='P' else .09,2.36)
        for f in range(i,j):
            a=y[(f-i)*2000:(f-i+1)*2000]
            rms=float(np.sqrt(np.mean(a*a))) if len(a) else 0
            mouth[f]=round(min(.968,max(0,rms*3.02-.16)),4)
    Path('export/jaw.json').write_text(json.dumps(mouth))
    duck=np.repeat(1-.57*np.clip(gaussian_filter1d(np.abs(speech[:,0]).reshape(-1,400).mean(1),7)*10,0,1),400)
    final=(beat+fx)*duck[:,None]+speech
    final=.882*np.tanh(final*1.54)
    final[-7200:]*=np.linspace(1,0,7200)[:,None]
    for n,m in [('score',beat),('sfx',fx),('dialogue',speech),('mix',final)]:
        wavfile.write('export/'+n+'.wav',sr,(np.clip(m,-.999,.999)*32767).astype(np.int16))
if __name__=='__main__':main()
