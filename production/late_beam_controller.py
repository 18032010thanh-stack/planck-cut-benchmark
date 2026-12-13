"""Native late-light cutter motion, indexed by a continuous owner-cut clock.

This module changes object transforms only.  It does not alter counter timing,
camera, mesh, material, or the retained/discarded geometry controller.  Source
keys are deliberately bounded observations; the fallback is a continuous
proposal, not a claim that the original used one universal animation law.
"""
from bisect import bisect_right
import json
import math
from pathlib import Path
from statistics import median


def _endpoint_slope(h0, h1, d0, d1):
    m = ((2.0*h0+h1)*d0-h0*d1)/(h0+h1)
    if m*d0 <= 0.0:
        return 0.0
    if d0*d1 < 0.0 and abs(m) > abs(3.0*d0):
        return 3.0*d0
    return m


def _curve_value(knots, frame):
    """Monotone cubic interpolation, with accelerating continuous end tails.

    Endpoint extension matches both position and first derivative.  Its
    curvature is the last observed divided difference, so an exiting beam
    does not freeze or jump back when its final observed knot is passed.
    """
    xs = [float(k[0]) for k in knots]
    ys = [float(k[1]) for k in knots]
    if len(xs) == 1:
        return ys[0]
    hs = [b-a for a,b in zip(xs,xs[1:])]
    ds = [(b-a)/h for a,b,h in zip(ys,ys[1:],hs)]
    if len(xs) == 2:
        ms = [ds[0],ds[0]]
    else:
        ms = [_endpoint_slope(hs[0],hs[1],ds[0],ds[1])]
        for i in range(1,len(xs)-1):
            if ds[i-1]*ds[i] <= 0:
                ms.append(0.0)
            else:
                w1=2*hs[i]+hs[i-1];w2=hs[i]+2*hs[i-1]
                ms.append((w1+w2)/(w1/ds[i-1]+w2/ds[i]))
        ms.append(_endpoint_slope(hs[-1],hs[-2],ds[-1],ds[-2]))
    if frame < xs[0] or frame > xs[-1]:
        first=frame < xs[0];i=0 if first else -1;dt=frame-xs[i]
        curvature=0.0
        if len(xs)>2:
            a,b=(0,1) if first else (-2,-1)
            curvature=2.0*(ds[b]-ds[a])/(hs[a]+hs[b])
        # Before the first visible key, do not extrapolate through a turn.
        if first and ms[i] and (ms[i]+curvature*dt)*ms[i] < 0:
            dt_turn=-ms[i]/curvature
            return ys[i]+ms[i]*dt_turn+.5*curvature*dt_turn*dt_turn
        return ys[i]+ms[i]*dt+.5*curvature*dt*dt
    i=min(len(xs)-2,bisect_right(xs,frame)-1)
    h=hs[i];u=(frame-xs[i])/h;u2=u*u;u3=u2*u
    return ((2*u3-3*u2+1)*ys[i]+(u3-2*u2+u)*h*ms[i]
            +(-2*u3+3*u2)*ys[i+1]+(u3-u2)*h*ms[i+1])


class LateBeamController:
    HALF_LENGTH=2.4
    HALF_WIDTH=.17
    AXES=(1,0,2)

    def __init__(self, film, cut_frames, keys_path=None):
        self.film=film
        self.cut_frames={int(k):float(v) for k,v in cut_frames.items()}
        self.counts=sorted(k for k in self.cut_frames if k>0)
        path=Path(keys_path) if keys_path else Path(__file__).with_name('late_beam_keys.json')
        data=json.loads(path.read_text()) if path.exists() else {'films':{}}
        self.keys={int(k):v for k,v in data.get('films',{}).get(film,{}).items()}
        self.duration_profiles=data.get('fallback_duration_profiles',{})
        self.passes=[]
        for owner in self.counts:
            if owner-1 not in self.cut_frames:
                continue
            duration=self._ordinary_duration(owner)
            event=self.cut_frames[owner]
            measured=self.keys.get(owner)
            start=event-duration
            activation=start+.30*duration
            if measured:
                start=float(measured.get('start_frame',start))
                activation=float(measured.get('activation_frame',activation))
            self.passes.append({'owner_cut':owner,'axis':self.AXES[(owner-1)%3],
                                'event_frame':event,'duration':duration,
                                'start_frame':start,'activation_frame':activation,
                                'measured':measured})
        # Very short intervals can share a boundary.  The later owner wins.
        self.passes.sort(key=lambda p:(p['activation_frame'],p['owner_cut']))
        self.activations=[p['activation_frame'] for p in self.passes]

    def _ordinary_duration(self, owner):
        """Use neighbouring ordinary cuts, excluding conspicuous caption holds."""
        intervals=[]
        for k in range(owner-4,owner+4):
            if k in self.cut_frames and k+1 in self.cut_frames:
                d=self.cut_frames[k+1]-self.cut_frames[k]
                if d>0: intervals.append(d)
        if not intervals:
            return max(1.0,self.cut_frames[owner]-self.cut_frames[owner-1])
        base=median(intervals)
        ordinary=[d for d in intervals if d<=1.35*base]
        return max(1.0,float(median(ordinary or intervals)))

    def current_pass(self, frame):
        i=max(0,bisect_right(self.activations,float(frame))-1)
        return self.passes[i]

    def _fallback(self, axis, u, duration):
        profile=self.duration_profiles.get('X' if axis==0 else 'Z' if axis==2 else 'Y')
        if profile:
            slow=profile['slow_duration'];fast=profile['fast_duration']
            q=max(0.0,min(1.0,(slow-duration)/(slow-fast)))
            a,b=[(1-q)*s+q*f for s,f in zip(profile['slow_coefficients'],profile['fast_coefficients'])]
            return a+b*u*u
        if axis==0:return 2.29-5.3*u*u
        if axis==1:return 1.90082649-4.8835625*(u-.049602365)**2
        return -1.5+3.8*u*u

    def sample(self, frame, count, retained_location=(0,0,0),
               retained_scale=1.0, retained_box=((-1,-1,-1),(1,1,1))):
        """Return an immutable, deterministic pose description for any frame.

        The caller's source frame and displayed count are untouched.  Before
        the owner cut, the next pass is centered on the current retained box.
        After it, the pass follows the cut system's recenter translation;
        unlike the old branch, that translation is not algebraically canceled.
        """
        p=self.current_pass(frame);owner=p['owner_cut'];axis=p['axis']
        sweep_axis=2 if axis!=2 else 1
        measured=p['measured'];u=(float(frame)-p['start_frame'])/p['duration']
        center=[float(v) for v in retained_location]
        if owner>count:
            center=[center[j]+.5*(retained_box[0][j]+retained_box[1][j])*retained_scale for j in range(3)]
        if measured:
            # The source line fits use this explicitly documented camera/world
            # gauge.  Keeping it here reproduces the measured optical anchors.
            center=list(measured.get('edge_origin',(0,0,0)))
            coordinate=_curve_value(measured['knots'],float(frame))
            center[sweep_axis]+=coordinate
            mode='source_timed_keys'
        else:
            coordinate=self._fallback(axis,u,p['duration'])
            center[sweep_axis]+=coordinate
            mode='continuous_fallback'
        normal=[0.,0.,0.];normal[axis]=1.
        sweep=[0.,0.,0.];sweep[sweep_axis]=1.
        long=[sweep[1]*normal[2]-sweep[2]*normal[1],
              sweep[2]*normal[0]-sweep[0]*normal[2],
              sweep[0]*normal[1]-sweep[1]*normal[0]]
        # Existing mesh is8 × .34 × .005.  Local+Y is its bright edge.
        location=[center[j]-self.HALF_WIDTH*sweep[j] for j in range(3)]
        return {'owner_cut':owner,'axis':axis,'sweep_axis':sweep_axis,
                'pass_progress':u,'mode':mode,'event_frame':p['event_frame'],
                'duration_frames':p['duration'],'activation_frame':p['activation_frame'],
                'edge_center':center,'location':location,'long_basis':long,
                'sweep_basis':sweep,'normal_basis':normal,'scale':(.6,1.,1.),
                'half_length':self.HALF_LENGTH,'half_width':self.HALF_WIDTH}

    def apply(self, ob, frame, count, retained_parent, retained_box):
        from mathutils import Vector,Matrix
        state=self.sample(frame,count,tuple(retained_parent.location),
                          float(retained_parent.scale.x),retained_box)
        ob.location=state['location'];ob.scale=state['scale']
        ob.rotation_euler=Matrix((Vector(state['long_basis']),
                                 Vector(state['sweep_basis']),
                                 Vector(state['normal_basis']))).transposed().to_euler()
        ob['beam_owner_cut']=state['owner_cut']
        ob['beam_pass_progress']=state['pass_progress']
        ob['beam_motion_mode']=state['mode']
        return state
