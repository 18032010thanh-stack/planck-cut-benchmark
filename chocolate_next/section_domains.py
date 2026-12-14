"""Exact retained-domain and physical size operations for EP04 food stage."""
from fractions import Fraction
from math import prod,isclose
from episode_clock import EVENTS,state
START=18
END=78
BANDS=(19,25,31,37,43,49,57,63,69,75)
FOCUS=(Fraction(43,100),Fraction(57,100),Fraction(46,100))
def exact_domains():
    lo=[Fraction(0)]*3;hi=[Fraction(1)]*3
    out={START:(tuple(lo),tuple(hi))}
    for c in range(START+1,END+1):
        a=EVENTS[c]['axis'];mid=(lo[a]+hi[a])/2
        if FOCUS[a]<=mid:hi[a]=mid
        else:lo[a]=mid
        out[c]=(tuple(lo),tuple(hi))
    return out
def owner_side(ds,c):
    a=EVENTS[c]['axis']
    return ds[c][0][a]==ds[c-1][0][a]
def spans(c):
    e=EVENTS[c]['extent_m'];m=max(e)
    return tuple(2*x/m for x in e)
def child_transform(c,negative):
    a=EVENTS[c]['axis'];center=[0.,0.,0.]
    center[a]=spans(c-1)[a]*.25*(-1 if negative else 1)
    return tuple(center),EVENTS[c-1]['size_m']/EVENTS[c]['size_m']
def band(c):
    i=max(i for i,a in enumerate(BANDS) if a<=c)
    return BANDS[i],BANDS[i-1] if i else None
def rel_bounds(ds,owner,anchor):
    lo,hi=ds[owner];a,b=ds[anchor]
    return tuple(tuple(float((x-y)/(z-y)) for x,y,z in zip(side,a,b)) for side in (lo,hi))
def validate():
    ds=exact_domains()
    for c in range(START+1,END+1):
        lo,hi=ds[c];a,b=ds[c-1];ax=EVENTS[c]['axis']
        assert prod(hi[i]-lo[i] for i in range(3))*2==prod(b[i]-a[i] for i in range(3))
        assert all(a[i]<=lo[i]<=FOCUS[i]<=hi[i]<=b[i] for i in range(3))
        assert all(EVENTS[c]['extent_m'][i]==EVENTS[c-1]['extent_m'][i]*(.5 if i==ax else 1) for i in range(3))
        center,z=child_transform(c,owner_side(ds,c));old=spans(c-1);new=spans(c)
        assert all(isclose(new[i],old[i]*z*(.5 if i==ax else 1),rel_tol=1e-12) for i in range(3))
        current,prior=band(c)
        for anchor in (current,prior):
            if anchor is not None:
                assert all(0<=x<=1 for part in rel_bounds(ds,c-1,anchor-1) for x in part)
    frames=range(EVENTS[19]['frame'],EVENTS[79]['frame'])
    assert {state(f)['count'] for f in frames}==set(range(19,79))
    return {'cut_owners':60,'first_frame':frames.start,'last_frame':frames.stop-1,
            'frame_states':len(frames),'exact_domain_partition':True}
if __name__=='__main__':
    import json
    print(json.dumps(validate()))
