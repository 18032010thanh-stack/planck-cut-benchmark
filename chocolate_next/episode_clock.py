"""EP04 independent physical clock and sucrose layout. No Blender dependency."""
from pathlib import Path
from bisect import bisect_right
from collections import Counter
import json, math, random
ROOT=Path(__file__).resolve().parent
CLOCK=json.loads((ROOT/'episode_clock.json').read_text())
EVENTS=CLOCK['events']; STARTS=[r['frame'] for r in EVENTS]
MODEL=json.loads((ROOT/'sucrose_conformer.json').read_text())
RADII={'C':1.70,'O':1.52,'H':1.20}
LABELS={'macro':'A CHOCOLATE BAR','solid':'INSIDE THE CHOCOLATE',
 'granules':'COCOA AND SUGAR PARTICLES','crystal':'SUGAR CRYSTALS',
 'molecular':'SUCROSE MOLECULES','atom':'ONE CARBON ATOM','empty':'MOSTLY EMPTY SPACE',
 'nucleus':'THE NUCLEUS','proton':'ONE PROTON','quarks':'QUARKS AND GLUONS',
 'unknown':'UNKNOWN AT THIS SCALE','planck':'QUANTUM FOAM?'}
def state(frame):
    assert isinstance(frame,int) and 0<=frame<CLOCK['frames']
    i=bisect_right(STARTS,frame)-1
    r=EVENTS[i];end=STARTS[i+1] if i+1<len(STARTS) else CLOCK['final_geometry_frame']
    phase=max(0.,min(1.,(frame-r['frame'])/max(1,end-r['frame'])))
    final=frame>=CLOCK['final_geometry_frame']
    return dict(r,frame=frame,phase=phase,final=final,
        label=LABELS[r['stage']],next_axis=EVENTS[i+1]['axis'] if i+1<len(EVENTS) else None)
def _rotation(rng):
    # Uniform unit quaternion, proper rigid rotation (no reflected stereochemistry).
    u,v,w=(rng.random() for _ in range(3))
    return (math.sqrt(1-u)*math.sin(math.tau*v),math.sqrt(1-u)*math.cos(math.tau*v),
            math.sqrt(u)*math.sin(math.tau*w),math.sqrt(u)*math.cos(math.tau*w))
def _rotate(p,q):
    x,y,z,w=q;a,b,c=p
    return ((1-2*(y*y+z*z))*a+2*(x*y-z*w)*b+2*(x*z+y*w)*c,
            2*(x*y+z*w)*a+(1-2*(x*x+z*z))*b+2*(y*z-x*w)*c,
            2*(x*z-y*w)*a+2*(y*z+x*w)*b+(1-2*(x*x+y*y))*c)
def molecule_clusters(grid=2,seed=20261214):
    """Eight rigid 45-atom clusters in a unit cube, not the old glucose lattice.
    Radii and coordinates share a single scale; leave actual space between
    clusters to avoid the original candidate's crowded molecular appearance.
    This is an illustration of molecular identity, not a crystal diffraction model.
    """
    rng=random.Random(seed);out=[]
    spacing=2./grid
    max_radius=max(math.sqrt(sum(q*q for q in a[1:]))+RADII[a[0]] for a in MODEL['atoms'])
    scale=spacing*.45/max_radius
    for i in range(grid**3):
        x=i//(grid*grid);y=(i//grid)%grid;z=i%grid
        center=tuple(-1+(a+.5)*spacing for a in (x,y,z))
        rot=_rotation(rng)
        for j,(kind,*coords) in enumerate(MODEL['atoms']):
            p=_rotate(coords,rot);pos=tuple(center[k]+scale*p[k] for k in range(3))
            out.append({'molecule_id':i,'atom_id':j,'kind':kind,'position':pos,
                'radius':RADII[kind]*scale,'bonded_to':[b if a==j else a for a,b in MODEL['bonds'] if j in (a,b)]})
    return out
def verify():
    assert Counter(a[0] for a in MODEL['atoms'])=={'C':12,'O':11,'H':22}
    assert len(MODEL['bonds'])==46
    assert [r['count'] for r in EVENTS]==list(range(338))
    assert all(b['frame']>a['frame'] for a,b in zip(EVENTS,EVENTS[1:]))
    assert all(b['size_m']<=a['size_m'] for a,b in zip(EVENTS,EVENTS[1:]))
    for a,b in zip(EVENTS,EVENTS[1:]):
        ax=b['axis'];assert all(y==x*(.5 if k==ax else 1.) for k,(x,y) in enumerate(zip(a['extent_m'],b['extent_m'])))
    assert state(451)['count']==18 and state(452)['count']==19
    assert state(3239)['count']==337
    atoms=molecule_clusters()
    assert len(atoms)==360
    for a in atoms:
        assert all(abs(x)+a['radius']<1. for x in a['position'])
    for m in range(8):
        assert Counter(a['kind'] for a in atoms if a['molecule_id']==m)=={'C':12,'O':11,'H':22}
    assert len({state(f)['count'] for f in range(CLOCK['frames'])})==338
    return {'frames':CLOCK['frames'],'cut_events':337,'states':338,'atoms':len(atoms),'molecules':8}
if __name__=='__main__':print(json.dumps(verify()))
