"""Pure two-link inverse kinematics with strict, unchanged segment lengths."""
from __future__ import annotations
import math


def _add(a,b):return tuple(x+y for x,y in zip(a,b))
def _sub(a,b):return tuple(x-y for x,y in zip(a,b))
def _mul(a,s):return tuple(x*s for x in a)
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _length(a):return math.sqrt(_dot(a,a))


def solve_two_link(shoulder,source_elbow,source_wrist,target_wrist,tolerance=1e-9):
    """Closest elbow on the reachable intersection circle; never stretch.

    Source coordinates are an explicit native support hypothesis. The solve
    does not imply that hidden anatomy or its real metric scale is recovered.
    """
    points=[tuple(float(v) for v in p) for p in (shoulder,source_elbow,source_wrist,target_wrist)]
    if any(len(p)!=3 or not all(math.isfinite(v) for v in p) for p in points):
        raise ValueError("Two-link joints require finite 3D triples")
    s,e,w,t=points;l1=_length(_sub(e,s));l2=_length(_sub(w,e));delta=_sub(t,s);d=_length(delta)
    if min(l1,l2,d)<1e-8:raise ValueError("Degenerate two-link source or target")
    if d>l1+l2+tolerance or d<abs(l1-l2)-tolerance:
        return {"reachable":False,"source_lengths_m":[l1,l2],"target_shoulder_distance_m":d,
                "maximum_reach_m":l1+l2,"minimum_reach_m":abs(l1-l2),"stretch_applied":False}
    axis=_mul(delta,1./d);x=(l1*l1-l2*l2+d*d)/(2*d);centre=_add(s,_mul(axis,x))
    radial=_sub(_sub(e,centre),_mul(axis,_dot(_sub(e,centre),axis)));length=_length(radial)
    if length<1e-10:
        seed=(1.,0.,0.) if abs(axis[0])<.8 else (0.,1.,0.)
        radial=_sub(seed,_mul(axis,_dot(seed,axis)));length=_length(radial)
    height=math.sqrt(max(0.,l1*l1-x*x));out=_add(centre,_mul(radial,height/length))
    actual=[_length(_sub(out,s)),_length(_sub(t,out))];error=max(abs(actual[0]-l1),abs(actual[1]-l2))
    if error>max(1e-8,tolerance*10):raise RuntimeError("Two-link solve violated rigid segment lengths")
    return {"reachable":True,"shoulder":list(s),"elbow":list(out),"wrist":list(t),
            "source_lengths_m":[l1,l2],"actual_lengths_m":actual,"maximum_length_error_m":error,
            "target_shoulder_distance_m":d,"elbow_displacement_m":_length(_sub(out,e)),
            "stretch_applied":False,"source_metric_anatomy_recovered":False}
