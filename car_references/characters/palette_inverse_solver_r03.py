"""Pure bounded inverse-colour solver with monotonic best-state retention.

The evaluator is supplied by Blender's native display transform. Finite
colour strips are numeric probes, never source pictures. A failed residual
is explicit; callers must not treat the last Newton iterate as calibrated.
"""
from __future__ import annotations
import math

REVISION="CAR_PALETTE_MONOTONIC_INVERSE_R04_TOE_BRACKET"
TOLERANCE_8BIT=.75


class PaletteConvergenceError(RuntimeError):
    def __init__(self,failures,trace):
        self.failures,self.trace=failures,trace
        super().__init__("Native character palette failed display roundtrip: "+repr(failures))


def _linear_solve(matrix,rhs):
    a=[list(matrix[i])+[float(rhs[i])] for i in range(3)]
    for column in range(3):
        pivot=max(range(column,3),key=lambda row:abs(a[row][column]))
        if abs(a[pivot][column])<1e-16:return None
        a[column],a[pivot]=a[pivot],a[column]
        divisor=a[column][column];a[column]=[x/divisor for x in a[column]]
        for row in range(3):
            if row==column:continue
            factor=a[row][column];a[row]=[x-factor*y for x,y in zip(a[row],a[column])]
    return [a[i][3] for i in range(3)]


def _bounded(color):
    return [min(16.,max(0.,float(v))) for v in color]


def _score(actual,target):
    return sum((a-t)**2 for a,t in zip(actual,target))


def _error(actual,target):
    return 255.*max(abs(a-t) for a,t in zip(actual,target))


def solve_palette(evaluate,targets,initial,tolerance_8bit=TOLERANCE_8BIT):
    """Return best linear colours, measured displays and an honest residual log."""
    names=sorted(targets);best={name:_bounded(initial[name]) for name in names}
    evaluations=0
    def sample(colors):
        nonlocal evaluations
        values=evaluate(colors);evaluations+=1
        if len(values)!=len(colors) or any(len(v)!=3 or not all(math.isfinite(q) for q in v) for v in values):
            raise ValueError("Invalid numeric display evaluator output")
        return [list(v) for v in values]
    values=sample([best[name] for name in names]);display=dict(zip(names,values))
    score={name:_score(display[name],targets[name]) for name in names}
    trace={"revision":REVISION,"tolerance_8bit":float(tolerance_8bit),
           "accepted_updates_monotonic_squared_error":True,"newton_rounds":0,
           "fallback_roles":{},"initial_errors_8bit":{name:_error(display[name],targets[name]) for name in names}}
    for iteration in range(24):
        active=[name for name in names if _error(display[name],targets[name])>tolerance_8bit]
        if not active:break
        probes=[];probe_map={}
        for name in active:
            row=[];color=best[name]
            for axis in range(3):
                step=max(.0003,abs(color[axis])*.025)
                low=color[:];high=color[:];low[axis]=max(0.,color[axis]-step);high[axis]=min(16.,color[axis]+step)
                row.append((len(probes),len(probes)+1,high[axis]-low[axis]));probes.extend([low,high])
            probe_map[name]=row
        probe_values=sample(probes);candidates=[];candidate_names=[]
        for name in active:
            j=[[0.]*3 for _ in range(3)]
            for axis,(lo,hi,difference) in enumerate(probe_map[name]):
                for channel in range(3):j[channel][axis]=(probe_values[hi][channel]-probe_values[lo][channel])/max(difference,1e-12)
            rhs=[targets[name][c]-display[name][c] for c in range(3)]
            gram=[[sum(j[c][a]*j[c][b] for c in range(3)) for b in range(3)] for a in range(3)]
            gradient=[sum(j[c][a]*rhs[c] for c in range(3)) for a in range(3)]
            diagonal=max(1e-8,max(gram[a][a] for a in range(3)))
            for damping in (0.,.0001,.01,.3):
                matrix=[[gram[a][b]+(damping*diagonal if a==b else 0.) for b in range(3)] for a in range(3)]
                delta=_linear_solve(matrix,gradient)
                if delta is None:continue
                delta=[min(max(.02,1.5*best[name][a]),max(-max(.02,1.5*best[name][a]),delta[a])) for a in range(3)]
                for fraction in (1.,.5,.25,.125):
                    candidates.append(_bounded([best[name][a]+fraction*delta[a] for a in range(3)]));candidate_names.append(name)
            # Coordinate probes can escape a display-channel clipping plateau.
            for axis in range(3):
                for direction in (-1.,1.):
                    color=best[name][:];color[axis]+=direction*max(.003,.15*color[axis]);candidates.append(_bounded(color));candidate_names.append(name)
        sampled=sample(candidates);improved=False
        for color,actual,name in zip(candidates,sampled,candidate_names):
            candidate_score=_score(actual,targets[name])
            if candidate_score+1e-14<score[name]:
                best[name],display[name],score[name]=color,actual,candidate_score;improved=True
        trace['newton_rounds']=iteration+1
        if not improved:break
    # Small saturated channels can sit below a clipped display toe. Local
    # derivatives and a tiny simplex cannot cross that flat interval. Locate
    # each requested channel output by bounded bracketing before falling back.
    fallback_seed={};trace['channel_toe_brackets']={}
    for name in names:
        if _error(display[name],targets[name])<=tolerance_8bit:continue
        candidates=[];records=[]
        for axis in (2,1,0):
            if abs(display[name][axis]-targets[name][axis])*255.<=tolerance_8bit:continue
            lower=best[name][:];upper=best[name][:];lower[axis]=0.;upper[axis]=max(.08,2.*best[name][axis])
            values=sample([lower,upper]);lo_out,hi_out=values
            for expansion in range(8):
                if hi_out[axis]>=targets[name][axis] or upper[axis]>=16.:break
                upper[axis]=min(16.,upper[axis]*2.);hi_out=sample([upper])[0]
            if not lo_out[axis]<=targets[name][axis]<=hi_out[axis]:continue
            lo,hi=lower[axis],upper[axis]
            for step in range(19):
                candidate=best[name][:];candidate[axis]=(lo+hi)*.5;actual=sample([candidate])[0]
                if actual[axis]<targets[name][axis]:lo=candidate[axis]
                else:hi=candidate[axis]
            candidate_score=_score(actual,targets[name]);candidates.append((candidate,actual,candidate_score))
            records.append({'axis':axis,'candidate_linear_channel':candidate[axis],
                            'channel_residual_8bit':255.*abs(actual[axis]-targets[name][axis]),
                            'complete_colour_error_8bit':_error(actual,targets[name])})
            if candidate_score+1e-14<score[name]:best[name],display[name],score[name]=candidate,actual,candidate_score
        trace['channel_toe_brackets'][name]=records
        if candidates:fallback_seed[name]=min(candidates,key=lambda row:row[2])[0]
    for name in names:
        if _error(display[name],targets[name])<=tolerance_8bit:continue
        # Derivative-free fallback is only needed for unresolved display-gamut
        # corners. Its simplex always retains the globally best sampled state.
        seed=fallback_seed.get(name,best[name])[:];simplex=[seed]
        for axis in range(3):
            color=seed[:];color[axis]+=max(.003,.25*color[axis]);simplex.append(_bounded(color))
        actual=sample(simplex);simplex=[(p,v,_score(v,targets[name])) for p,v in zip(simplex,actual)]
        fallback_iterations=0
        def evaluate_one(point):
            point=_bounded(point);out=sample([point])[0]
            return point,out,_score(out,targets[name])
        for iteration in range(180):
            simplex.sort(key=lambda row:row[2]);fallback_iterations=iteration+1
            if simplex[0][2]<score[name]:best[name],display[name],score[name]=simplex[0]
            if _error(display[name],targets[name])<=tolerance_8bit:break
            centre=[sum(simplex[i][0][axis] for i in range(3))/3. for axis in range(3)]
            worst=simplex[-1][0];reflected=evaluate_one([2*centre[a]-worst[a] for a in range(3)])
            if reflected[2]<simplex[0][2]:
                expanded=evaluate_one([centre[a]+2*(reflected[0][a]-centre[a]) for a in range(3)])
                simplex[-1]=expanded if expanded[2]<reflected[2] else reflected
            elif reflected[2]<simplex[-2][2]:simplex[-1]=reflected
            else:
                outside=reflected[2]<simplex[-1][2]
                contracted=evaluate_one([centre[a]+.5*((reflected[0][a] if outside else worst[a])-centre[a]) for a in range(3)])
                if contracted[2]<(reflected[2] if outside else simplex[-1][2]):simplex[-1]=contracted
                else:
                    low=simplex[0][0];points=[_bounded([low[a]+.5*(row[0][a]-low[a]) for a in range(3)]) for row in simplex[1:]]
                    observed=sample(points);simplex=[simplex[0]]+[(p,v,_score(v,targets[name])) for p,v in zip(points,observed)]
        simplex.sort(key=lambda row:row[2])
        if simplex[0][2]<score[name]:best[name],display[name],score[name]=simplex[0]
        trace['fallback_roles'][name]={"iterations":fallback_iterations,"final_error_8bit":_error(display[name],targets[name])}
    # One fresh final evaluation also detects an inconsistent evaluator/cache.
    final=sample([best[name] for name in names]);display=dict(zip(names,final))
    trace['numeric_strip_evaluations']=evaluations
    trace['final_errors_8bit']={name:_error(display[name],targets[name]) for name in names}
    failures={name:error for name,error in trace['final_errors_8bit'].items() if error>tolerance_8bit}
    trace['all_roles_within_numeric_tolerance']=not failures
    if failures:
        trace['unresolved_states']={name:{'target':list(targets[name]),'best_linear':list(best[name]),'actual_display':list(display[name])} for name in failures}
        raise PaletteConvergenceError(failures,trace)
    return {name:tuple(best[name]) for name in names},{name:tuple(display[name]) for name in names},trace
