"""Portable, deterministic action sampler; no bpy, model training or image generation."""
import json,math
from pathlib import Path
DB=json.loads(Path(__file__).with_name('library.json').read_text())
A=DB['actions'][0]
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,s):return tuple(x*s for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def length(a):return math.sqrt(dot(a,a))
def unit(a):
 n=length(a)
 if n<1e-9:raise ValueError('degenerate vector')
 return mul(a,1/n)
def lerp(a,b,t):return add(a,mul(sub(b,a),t))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def solve_joint(a,b,u,l,hint):
 d=length(sub(b,a))
 if not abs(u-l)+1e-8<d<u+l-1e-8:raise ValueError(('unreachable',d,u,l))
 t=unit(sub(b,a));n=sub(hint,mul(t,dot(hint,t)))
 if length(n)<1e-7:n=cross(t,(0,0,1) if abs(t[2])<.9 else (0,1,0))
 k=(u*u-l*l+d*d)/(2*d)
 return add(add(a,mul(t,k)),mul(unit(n),math.sqrt(u*u-k*k)))
def curve(t):
 if not 0<=t<=1:raise ValueError('phase outside clip')
 for a,b in zip(A['keys'],A['keys'][1:]):
  if t<=b['t']:
   u=(t-a['t'])/(b['t']-a['t']);u=u*u*(3-2*u)
   return {k:a[k]+(b[k]-a[k])*u for k in ('tip','top','hip','rise')}
 raise ValueError(t)
def sample(t,origin=(0,0,0),shaft_length=1.55,lower=0,direction=1):
 if not 1.38<=shaft_length<=1.55 or not 0<=lower<=.13 or direction not in (-1,1):raise ValueError('outside validated parameter envelope')
 p=curve(t);d=direction
 tip=(p['tip']*d,-.30,0.)
 bottom=add(tip,(0,0,.055))
 top=add(bottom,mul(unit(((p['top']-p['tip'])*d,.015,1.5)),shaft_length))
 g=[lerp(bottom,top,u) for u in A['grip_fractions_from_shaft_bottom']]
 if d<0:g.reverse()
 hip=(p['hip']*d,0.,.893-lower+p['rise'])
 chest=add(hip,(-.038*d,-.092,.492))
 feet=[(-.212,0,0),(.20,.061,0)]
 j={'pelvis':hip,'chest':chest,'head':add(chest,(0,0,.265))}
 elbows=[];knees=[]
 for i in range(2):
  side=2*i-1;sh=add(chest,(side*.148,0,0));h=add(hip,(side*.093,0,0))
  w=sub(g[i],mul(unit(sub(g[i],sh)),.061));ank=add(feet[i],(0,0,.077))
  e=solve_joint(sh,w,.333,.318,(side*.62,-.22,-1))
  k=solve_joint(h,ank,.451,.442,(.83*d,-.31+i*.63,0))
  elbows.append(e);knees.append(k)
  for name,pt in [('shoulder',sh),('elbow',e),('wrist',w),('palm',g[i]),('hip',h),('knee',k),('ankle',ank),('sole',feet[i])]:j[name+str(i)]=pt
 trans=lambda v:add(v,origin)
 return dict(action=A['id'],phase=t,origin=origin,direction=d,shaft_length=shaft_length,lower=lower,tip=trans(tip),bottom=trans(bottom),top=trans(top),hip=trans(hip),chest=trans(chest),feet=list(map(trans,feet)),grips=list(map(trans,g)),elbows=list(map(trans,elbows)),knees=list(map(trans,knees)),joints={n:trans(pt) for n,pt in j.items()})
def axis_distance(p,a,b):return length(cross(sub(p,a),unit(sub(b,a))))
def metrics(p):
 j=p['joints'];errors=[]
 for i in range(2):
  for a,b,expect in [('shoulder','elbow',.333),('elbow','wrist',.318),('wrist','palm',.061),('hip','knee',.451),('knee','ankle',.442)]:
   errors.append(abs(length(sub(j[a+str(i)],j[b+str(i)]))-expect))
 return dict(max_limb_error_m=max(errors),shaft_error_m=abs(length(sub(p['top'],p['bottom']))-p['shaft_length']),max_grip_axis_error_m=max(axis_distance(q,p['bottom'],p['top']) for q in p['grips']),brush_plane_error_m=abs(p['tip'][2]-p['origin'][2]))
def retrieve(query):
 words=set(query.lower().replace('-',' ').split())
 return sorted(DB['actions']+DB['candidate_backlog'],key=lambda e:len(words&set((' '.join(e.get('tags',[]))+' '+e['id'].replace('.',' ')).split())),reverse=True)
