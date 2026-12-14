"""Original 120 BPM cue. One frame is exactly 2000 samples."""
import wave
import numpy as np

RATE = 48000
rng = np.random.default_rng(7241)
mix = np.zeros((30*RATE, 2), dtype=float)
tau = 2*np.pi


def send(frame, sound, pan=0):
    first = round(frame*2000)
    dst = mix[first:first+len(sound)]
    dst += sound[:len(dst),None]*np.sqrt([1-pan,1+pan])


def time(seconds):
    return np.arange(round(RATE*seconds))/RATE


def note(frame, midi, length, gain, instrument='bell', pan=0):
    t = time(length)
    x = tau*440*2**((midi-69)/12)*t
    if instrument=='bass':
        sound = np.sin(x+.32*np.sin(2*x))+.22*np.sin(2*x)
        env = np.exp(-3*t)
    elif instrument=='keys':
        sound = np.sin(x+.6*np.exp(-7*t)*np.sin(2*x))+.15*np.sin(3.004*x)
        env = np.exp(-4*t)
    else:
        sound = np.sin(x+.02*np.sin(t*36))+.3*np.sin(2.01*x)+.21*np.sin(4.009*x)*np.exp(-12*t)
        env = np.exp(-6*t)
    signal = gain*sound*env*np.minimum(t*250,1)*np.minimum(1,(length-t)*80)
    send(frame,signal,pan)
    if instrument=='bell':
        send(frame+9,signal*.19,-pan)


def noise(t, width):
    return np.convolve(rng.normal(size=len(t)),np.ones(width)/np.sqrt(width),'same')


def drum(f, kind, v=1):
    t=time(.33)
    if kind=='kick':
        s=.35*np.sin(tau*(48*t+2.1*(1-np.exp(-47*t))))*np.exp(-14*t)
    elif kind=='snap':
        s=(.094*noise(t,4)+.09*np.sin(tau*182*t))*np.exp(-29*t)
        s+=.07*noise(t,2)*np.exp(-47*abs(t-.016))
    else:
        s=.033*np.diff(noise(t,1),prepend=0)*np.exp(-66*t)
    send(f,s*v)


def sweep(f,duration,volume,pan=0,width=18):
    t=time(duration)
    send(f,noise(t,width)*np.sin(np.pi*t/duration)**2*volume,pan)


def glide(f, start, end, duration, volume):
    t=time(duration)
    phase=tau*(start*t+(end-start)*t*t/(2*duration))
    send(f,volume*np.sin(phase)*np.sin(np.pi*t/duration)**.55)


chords=[(38,[57,60,64,65]),(43,[59,62,65,69]),(36,[55,59,62,64]),(41,[57,60,64,67])]
for bar in range(15):
    start=bar*48
    root, chord=chords[bar%4]
    if bar==14:
        root,chord=36,[55,60,64,71]
    for step in range(8):
        f=start+6*step+(step%2)*.55
        if 252<=f<312 or 624<=f<670:
            continue
        if step in (0,3,5):
            note(f,root+(12 if step==3 else 0),.44,.17,'bass')
            drum(f,'kick',.9)
        if step in (2,6):
            drum(f,'snap')
        if step in (0,3,6):
            for j,n in enumerate(chord):
                note(f+.25*j,n,.48,.055,'keys',(j-1.5)*.3)
        drum(f,'hat',.75 if step%2 else .38)
        if step in (1,4,5,7) and bar%3!=1:
            note(f,chord[(step+bar)%4]+12,.41,.066,'bell',.4*(-1)**step)

for f in (20,56,80,116,140,176,211,248,307,344,401,440,452,500,570,596,608,620,632,668):
    sweep(f,.29,.054,-.31 if f%3 else .28)
for f in (32,93,152):
    glide(f,450,159,.17,.08)
for f in (183,217,320,408,529,692):
    for i,n in enumerate((72,76,79,86)):
        note(f+i*2,n,.65,.102,pan=i*.3-.5)
glide(224,256,791,.21,.085)
glide(252,233,56,.66,.16)
drum(276,'kick',1.6)
sweep(274,1.25,.089,width=51)
for f in (282,286,297,302):
    note(f,43+(f%3),.18,.09,'keys',.5)
for f in range(348,405,9):
    sweep(f,.29,.08,.4*(-1)**(f//9),6)
    drum(f+5,'snap',.55)
for f in (420,432,444):
    note(f,81,.36,.11)
drum(515,'snap',1.25)
note(516,91,.18,.16)
sweep(527,1.72,.06,width=40)
for f in range(529,567,3):
    drum(f,'hat',.89)
glide(531,54,128,1.5,.102)
glide(568,73,189,.86,.12)
note(637,73,.37,.126)
note(645,68,.57,.12)
drum(691,'snap',2)
drum(691,'kick',1.4)
for i,n in enumerate([48,55,60,64,67,72,76]):
    note(703+i*.47,n,.7,.12,'keys')
mix[-12000:] *= np.linspace(1,0,12000)[:,None]
with wave.open('score.wav','wb') as out:
    out.setparams((2,2,RATE,0,'NONE','NONE'))
    out.writeframes((np.tanh(mix*1.85)*31000).astype('<i2').tobytes())
