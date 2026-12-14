from edit import *
from figure import *
import glob
def close(f):
    t=f-12
    # The held closed-lid exposure ends at32; the source reopens relaxed lids
    # at33–35. Keep the authored speech viseme and every body transform.
    mood='doubt' if t<3 else 'smug' if f>=33 else 'shut'
    actor(303+7*sin(f*.23),462+key(t,(0,-7),(7,0),(14,-9),(22,-3)),1.117,f,'cross',mood,mouth(t) if 3<=t<=14 else 0,turn=-.28,tilt=.08+.055*sin(t*.26),brow=2)
def rear(f):
    x=74+2.3*(f-36);s=.755-.011*(f-36)
    actor(x,518+5.4*(f-36),s,f,'back','back',tilt=-.082,arms=[((-143,235),(-148,265),None,0),((137,181),(93,141),None,0)])
if __name__=='__main__':
    assert os.environ.get('GITHUB_ACTIONS')
    os.makedirs('proof',exist_ok=True)
    film=Film('proof/motion.mp4')
    groups=[(12,35,close),(36,53,rear),(249,262,kneel),(263,360,redmontage),(367,413,duo),(582,599,finale)]
    import json
    rows=json.load(open('MANIFEST.json'))
    for start,end,func in groups:
        for f in range(start,end+1):
            v=next(v for v in rows.values() if v['frames'][0]<=f<=v['frames'][1])
            q=min(v['probes'],key=lambda q:abs(q-f))
            bg=Image.open(glob.glob('probes/*F%04d.png'%q)[0]).convert('RGB').resize((1080,1920))
            begin();func(f)
            img=titlecard(comp(bg),"GUY'S DREAM HOUSE:",None)
            film.write(img)
            if f in [13,24,37,46,250,256,264,281,286,293,303,316,336,344,359,371,388,402,583,592,599]:img.save('proof/%04d.jpg'%f,quality=92)
    film.close()
