from structure import *
from figure import kneel
import figure
from pathlib import Path
from motion_master.action_templates import sample_action,solve_pose,placed,rotated
_contracts=json.loads((Path(__file__).parents[1]/'motion_master/reference_contracts.json').read_text())['contracts']
def library_pose(f,notes,pose,label,target,support='V2 foundation floor',contract_id=None,force=-Z):
 """A single action binding owns the mannequin; world_pose owns native 2D art."""
 J=solve_pose(pose)
 contract=next((c for c in _contracts if c['id']==contract_id),None)
 binding=dict(reference_contract_id=contract_id,template_id=pose['template_id'],template_version=pose['template_version'],
              reuse_mode='retarget',character_profile_id='dream_house.red_hoodie.hero',phase=pose['phase'],
              phase_to_frame=contract['exposure_holds'] if contract else [[f,f]],coordinate_space='scene metres; support/object-local retarget',
              owner='motion_master.action_templates + warehouse binding',status='CANDIDATE_AWAITING_NATIVE_VISUAL_QA',
              contact_hands=pose['contact_hands'],reason_for_deviation=pose['observation'])
 world_pose(f,notes,label,target,V(pose['hip']),V(pose['chest']),list(map(V,pose['feet'])),list(map(V,pose['grips'])),
            pose['direction'],pose['look'],pose['head_tilt'],support=support,force=force,neck=V(pose['head']),
            pose_joints=J,hand_modes=pose['hand_modes'],expression=pose['expression'],neck_axis=pose['neck_axis'],
            binding=binding,contact_hands=pose['contact_hands'])
 notes[-1]['projected_landmarks_540x960']={k:[round(x,3) for x in m.screen(V(v))] for k,v in J.items()}
 notes[-1]['support_points']=pose['support_points']
 return notes[-1]
def jackpot(f,notes):
 q=ease((f-249)/3)
 # The support is an actual mesh in the R03 debris field. The optical axis stays
 # unchanged, but the camera moves along the knee ray so hand and forearm lengths
 # are consistent with the other shots at the apparent scale of the overhead pose.
 board=m.scene.objects['V2 photographed splinter 25']
 knee,_=nearest(board.name,V((1.028,5.846,.722)))
 toe=nearest(board.name,knee+V((-.099,-.19,.05)))[0]
 sole=nearest('V2 photographed splinter 207',V((.41,5.21,.72)))[0] if f<=251 else toe
 x,y=m.screen(knee);z=m.depth(knee)
 x0=169+64*q;y0=354+69*q
 t=-.27*(1-q);dx=x-(x0+(-31*cos(t)-548*sin(t))*.714);dy=y-(y0+(-31*sin(t)+548*cos(t))*.714)
 rest=m.cast(x,y,z-.06)
 # Shot-specific three-quarter overhead drawing, planted on the measured board.
 cel=m.Cel(f,'Kneel',m.depth(rest))
 cel.mark(knee,142);cel.mark(toe,45)
 figure.shadow=lambda *a:None
 push(dx,dy);kneel(f);pop();cel.done()
 a=m.cast(x0+dx,y0+dy,m.depth(rest));h=m.cast(x0+dx,y0+dy+225,m.depth(rest))
 J={'head':a,'hips':h,'weight_knee':knee,'free_sole':sole,'toe':toe}
 for i in (-1,1):
  u=11*(1-ease((f-252)/2))
  w=(i*(94+u),8-u) if f>=252 else ((5,154) if i==-1 else (22,119))
  e=(156*i,169) if f>=252 else ((-112,238) if i==-1 else (167,162))
  for name,xy in [('shoulder',(i*84,150)),('elbow',e),('wrist',w)]:
   J[name+str(i)]=m.cast(x0+dx+xy[0]*.714,y0+dy+xy[1]*.714,m.depth(rest))
 memo(notes,f,'kneel + clasp' if f<252 else 'kneel + temples',board.name,[knee],-Z,board.name,J)
def sweep(f,notes,origin,d,base=0):
 p=V(origin);p.z=base
 p,physical_support=support_surface(p)
 z=sin((f-263)*1.39)
 # Grip points and brush are collinear in metric space. Bristles meet the support plane.
 rear=268<=f<=278;low=281<=f<=284
 depthsign=1 if rear else -1
 tip=p+X*d*(.47+.345*z)+.30*Y*depthsign
 raw=p-X*d*(.27+.13*z)+.29*Y*depthsign+(1.265 if low else 1.525)*Z
 top=tip+Z*.055+(raw-tip-Z*.055).normalized()*(1.38 if low else 1.55)
 stick=prop(f,'ash handle',tip+Z*.055,top,.021,(.43,.235,.067))
 prop(f,'broom shoe',tip+Z*.105,tip+Z*.105,0,(.145,.075,.04),(.39,.085,.06))
 prop(f,'broom bristles',tip+Z*.045,tip+Z*.045,0,(.25,.18,.11),(.37,.08,.09))
 for j in range(-7,8):
  pt=tip+X*.023*j-.043*Y
  prop(f,'sisal',pt,pt+Z*.078,.005,(.50,.35,.16))
 grip=[top.lerp(tip+Z*.055,.223),top.lerp(tip+Z*.055,.40)]
 if d<0:grip.reverse()
 hip=p+Z*(.64 if low else .893)-X*d*.046;chest=hip+Z*(.414 if low else .492)-X*d*.038+Y*depthsign*(.19 if low else .092)
 feet=[p-X*.212,p+X*.2+Y*.061]
 world_pose(f,notes,'broom stroke',stick.name,hip,chest,feet,grip,d,'back' if rear else 'front',.125*d+.04*z,force=X*d*cos(f*1.39),support=physical_support,expression='effort')
 notes[-1]['brush']=v(tip)
def pushcar(f,notes):
 big=303<=f<=305
 if f<303:
  name='wrecked-sedan'
  grips=[nearest(name,V((x,8.16,.94)))[0] for x in (-.43,-.27)]
  center=(grips[0]+grips[1])*.5
  p=center+.756*X-Y*.122;p.z=0
  ch=p-X*.266+Z*1.228
  return world_pose(f,notes,'release sedan',name,p+Z*.802,ch,[p-X*.21,p+X*.24],grips,-1,'side',.26,'press',force=-X)
 name='V2 original sourced wreck 0' if big else 'wrecked-sedan'
 root=m.scene.objects[name]
 # Modulate transport between existing states; the far support stays fixed while the leading foot passes.
 if big:
  delta={299:.24,300:.21,301:.16,302:.115,303:.072,304:.021,305:-.052}.get(f,0)
  root.location.y+=delta;root.keyframe_insert('location',frame=f)
  bpy.context.view_layer.update()
  probes=[V((-1.51,4.30+delta,1.8)),V((-1.60,4.63+delta,1.8))]
 else:
  probes=[V((-1.7,6.97,.84)),V((-1.6,7.13,.86))]
 pts=[surface(name,p,p-Z*2) if big else nearest(name,p) for p in probes];g=[item[0] for item in pts]
 a=(g[0]+g[1])*.5;direction=(X+Y*.37).normalized()
 ch=a+direction*(.415 if big else .525)+Z*(.46 if big else .32);hip=ch+direction*(.335 if big else .32)-Z*(.495 if big else .405)
 p=hip.copy();p.z=0
 u=ease((f-299)/6)
 feet=[p-X*.24+Y*.025,p+X*.32+Y*.145]
 if big:
  feet[0].y=4.84
  feet[1].y=5.13-.235*u;feet[1].z=.084*sin(pi*u)
 world_pose(f,notes,'push '+name,name,hip,ch,feet,g,-1,'side',.27,'press',force=-direction,neck=ch+Z*.216-X*.19 if big else ch+Z*.244-X*.135)
 notes[-1]['mesh']=[i[1] for i in pts]
def beam(f,notes):
 front=f<=338
 name='RESTORED V2 structural concrete beam.'+('002' if front else '003')
 x=-1.195 if front else -1.033
 y=9.10 if front else 14.35
 z=4.80
 # beam front vertical face and leading edge
 g=[nearest(name,V((x+t*.242,y,z)))[0] for t in (-1,1)]
 b=(g[0]+g[1])*.5
 if f==338 or f in (341,342):
  seat=b+Z*.059-Y*.018
  ch=seat+Z*.475+X*.158
  g=[nearest(name,t)[0] for t in (seat-X*.243-Z*.04,seat+X*.386-Z*.044)]
  feet=[seat+V((-.203,-.343,-.661)),seat+V((.277,-.394,-.585))]
  world_pose(f,notes,'straddle beam',name,seat,ch,feet,g,1,'side',.13,'press',name,-Z)
 elif 339<=f<=340:
  # Install underside panel from the second joist.
  name='RESTORED V2 structural concrete beam.003'
  b=V((-1.01,14.20,4.45))
  g=[nearest(name,b+t*.221*X)[0] for t in (-1,1)]
  ch=b-Z*.44;hip=ch-Z*.51+X*.057
  feet=[hip+V((-.34,-.28,-.53)),hip+V((.24,.1,-.766))]
  world_pose(f,notes,'fasten ceiling',name,hip,ch,feet,g,1,'back',-.14,'hook',name,Z)
 elif f>=343:
  # Source shows one loaded hand and a free arm, not a symmetric two-hand hang.
  ch=b+X*.13-Z*.56-Y*.12;hip=ch-X*.28-Z*.46
  feet=[hip+V((-.22,-.08,-.77)),hip+V((.31,-.078,-.53))]
  g=[g[0],ch+X*.24-Z*.39-Y*.10]
  world_pose(f,notes,'one-hand beam hang',name,hip,ch,feet,g,1,'side',.14,'hook',name,-Z,
             neck=ch+X*.05+Z*.23,hand_modes=['hook','loose'],expression='effort',contact_hands=(0,))
 else:
  ch=b-Z*(.564+.029*cos(f*2))-Y*.217;hip=ch-Z*.493+X*.075*sin(f)
  feet=[hip+V((-.22,-.08,-.792)),hip+V((.31,-.078,-.432+.1*cos(f)))]
  world_pose(f,notes,'hanging',name,hip,ch,feet,g,1,'back',-.07,'hook',name,-Z)
def work(f,notes):
 if f<263:return jackpot(f,notes)
 if f<271:
  p=(.4,4.59,0) if f<268 else (1.21,5.38,0)
  return sweep(f,notes,p,1 if f<266 else -1)
 if 300<=f<=307:return pushcar(f,notes)
 if 335<=f<=345:return beam(f,notes)
 return montage(f,notes)
def tools(f,notes):
 # Separate poses for rim pull, valve, engine clamp, lathe, press, flywheel and pipe.
 if 310<=f<=311:
  target='V4 cleanup tub folded rim.002'
  pose=rotated(sample_action('machine.kneel_handwork.v02'),-pi/2,look='front')
  pose=placed(pose,(1.49,9.10,0))
  pose['grips']=[tuple(nearest(target,V((x,8.80,.49)))[0]) for x in (1.32,1.65)]
  return library_pose(f,notes,pose,'kneeling handwork at tub',target,contract_id='DH.S12.machine_low')
 cues=[(298,'V2 near engine block',(1.86,6.37,.51),1,'kneel under cover'),
 (308,'V2 rear lathe large flywheel',(.72,10.13,1.12),-1,'turn wheel'),
 (311,'V4 cleanup tub raised handle.001',(1.015,8.1,.63),1,'lift tub'),
 (312,'V2 near engine rounded upper housing',(1.89,6.64,.91),1,'release clamp'),
 (314,'R03 retained local flywheel exposed working fragment',(.37,9.96,.17),1,'squat and lift'),
 (315,'body.001',(.52,11.23,1.056),1,'brace lathe'),
 (318,'body.001',(2.87,11.22,.746),-1,'pull out lathe'),
 (320,'V4 window_equipment sourced body.002',(2.28,7.88,.905),1,'free press'),
 (322,'V2 rear lathe large flywheel',(-.097,10.101,1.352),1,'pull rim'),
 (324,'V4 pipe_bank sourced steam_pipe_run_body',(-1.81,15.49,.372),1,'remove elbow'),
 (326,'V4 pipe_riser sourced steam_pipe_run_body.001',(-1.25,15.44,1.288),-1,'turn pipe')]
 a,name,base,d,label=[r for r in cues if r[0]<=f][-1]
 obj=m.scene.objects[name]
 if f in (308,309,322,323):
  obj.rotation_euler.y+=.095*(f-a)
  obj.keyframe_insert('rotation_euler',frame=f)
  bpy.context.view_layer.update()
 dest=V(base);g=[]
 for i in [-1,1]:
  q=dest+Z*i*.135+Y*i*.061
  if f in (308,309,310):q+=Y*(i*.116)*sin((f-308)*.74)
  g.append(nearest(name,q)[0])
 mid=(g[0]+g[1])*.5
 low=mid.z<.71
 p=mid-X*d*(.65 if low else .67)-Y*.172;p.z=.0
 feet=[p-X*d*.26-Y*.052,p+X*d*.22+Y*.034]
 ch=p+X*d*(.265+.024*cos(f))+Z*(max(.589,mid.z+.18) if low else max(1.04,mid.z+.11))
 hip=p+Z*(max(.43,ch.z-.349) if low else min(.88,ch.z-.394))
 knees=None
 if low:
  # Kneeling support is constructed from fixed thigh/shin lengths, not arbitrary knees.
  ax=(Y*.94+X*.34).normalized();hip=p+Z*.43
  knee_dx=sqrt(.451*.451-(hip.z-.088)**2)
  shin_dx=sqrt(.442*.442-(.088-.077)**2)
  knees=[hip+ax*t*.093+X*d*knee_dx-Z*(hip.z-.088) for t in (-1,1)]
  feet=[k-X*d*shin_dx-Z*.088 for k in knees]
  if mid.z<.32:ch.x+=d*.138
 world_pose(f,notes,label,name,hip,ch,feet,g,d,'side',.28 if low else .16,'grip',force=-X*d if 'pull' in label else Z,knees=knees,neck=ch+Z*.239+X*d*.052)
def vines(f,notes):
 j=0 if f<=288 else 1
 name='V2 wispy mixed vine stems '+str(j)
 tip=nearest(name,V((-.35 if not j else .32,7.7 if not j else 9.1,2.61)))[0]
 if 287<=f<=290:
  g=[nearest(name,tip+X*i*.203)[0] for i in [-1,1]]
  ch=(g[0]+g[1])*.5-Z*.546-Y*.18
  hip=ch-Z*.463+X*.062*sin(f)
  feet=[hip+V((-.21,-.03,-.734)),hip+V((.33,-.13,-.39+.19*sin(f)))]
  world_pose(f,notes,'pull hanging vine',name,hip,ch,feet,g,1,'back',.1,'hook',name,-Z)
 else:
  p=V((-2.182,8.75,0)) if j==0 else V((.43,6.97,0))
  top=p+V((.1*sin(f),-.021,.91))
  prop(f,'vine rake',top,tip,.022,(.39,.191,.072))
  prop(f,'vine rake head',tip-X*.182,tip+X*.182,.038,(.08,.078,.069))
  g=[top.lerp(tip,t) for t in (.139,.274)]
  hip=p+Z*.91;ch=hip+Z*.504+Y*.059
  world_pose(f,notes,'rake vines',name,hip,ch,[p-X*.224,p+X*.204],g,1,'back',-.13,force=top-tip)
  notes[-1]['tip']=v(tip)
def finish_work(f,notes):
 d=1
 if f<=334:
  p=V((-3.51,9.3,0)) if f<330 or f>331 else V((1.301,3.29,0))
  d=-1
  if f in (330,331):
   ch=p+Z*1.35
   g=[ch+V((-.28,-.11,-.206)),ch+V((-.39,-.05,-.013))]
   prop(f,'roller grip',g[0],g[1],.021,(.32,.13,.055))
   t=g[1]+V((-.12,0,.23))
   prop(f,'roller spindle',g[1],t,.013,(.2,.19,.15))
   prop(f,'roller',t-.21*X,t+.21*X,.051,(.67,.625,.545))
   world_pose(f,notes,'carry roller','roller grip',p+.881*Z,ch,[p-X*.18,p+X*.19],g,d,'side',.02,force=-X)
   return
  dest=V((-4.,p.y,1.77+.205*sin(f)))
 elif f<359:
  if f in (352,353):
   origin=support_surface(m.ground(175,535))[0]
   pose=placed(sample_action('floor_work.low_crouch.v02'),tuple(origin))
   return library_pose(f,notes,pose,'low floor-work crouch','V2 foundation floor',contract_id='DH.S13.floor_low')
  if f in (357,358):
   origin=support_surface(m.ground(188,518))[0]
   pose=placed(sample_action('work.hand_to_head.v02'),tuple(origin))
   return library_pose(f,notes,pose,'standing hand to forehead','actor.head',contract_id='DH.S13.hand_head')
  p=V((-.921 if f<=348 else .42 if f<=351 else -2.898,17.325,0))
  dest=p+Y*.68+Z*(.615 if f<=348 else 1.612+.317*sin(f))
 else:return slip(f,notes)
 low=dest.z<.83
 chest=p+Z*(.78 if low else 1.382)
 hip=p+Z*(.447 if low else .894)
 pos=dest+V((.064 if f<=334 else 0,-.062 if f>334 else 0,0))
 mid=chest.lerp(pos,.625)
 prop(f,'paint rod',mid-Z*.239,pos,.018,(.372,.176,.054))
 axis=X if f>334 else Y
 prop(f,'roller',pos-axis*.176,pos+axis*.176,.062,(.69,.681,.65))
 g=[mid-Z*.239,mid.lerp(pos,.348)-Z*.156]
 world_pose(f,notes,'coat concrete','roller',hip,chest,[p-X*.195,p+X*.221],g,d,'back' if f>334 else 'side',-.092,force=pos-mid)
 notes[-1]['tool_contact']=v(dest)
def slip(f,notes):
 # Distinct source exposures: held run, recoil, prone impact, white flash, hard cut to kneel.
 if f<=361:
  action='run.held_stride.v02';xy=(161,555);cid='DH.S13.run';label='held running exposure'
 elif f==362:
  action='fall.slip_recoil.v02';xy=(277,578);cid='DH.S13.slip';label='slip recoil'
 elif f<=365:
  action='fall.prone_hold.v02';xy=(261,580);cid='DH.S13.prone';label='prone impact hold'
 else:
  action='machine.kneel_handwork.v02';xy=(271,580);cid='DH.S13.return_kneel';label='kneeling reaction after cut'
 origin=support_surface(m.ground(*xy))[0]
 pose=placed(sample_action(action),tuple(origin))
 if f==366:
  pose['contact_hands']=[];pose['hand_modes']=['loose','loose']
  pose['observation']='F366 kneeling reaction; no asserted grip to distant machinery'
 return library_pose(f,notes,pose,label,'V2 rear lathe large flywheel' if f==366 else 'V2 foundation floor',contract_id=cid)
def montage(f,notes):
 if f<=284:
  anchors=[(271,1.276,6.354,1),(273,.663,10.2,1),(276,.817,9.246,-1),(279,1.596,5.641,1),(281,1.485,5.216,-1)]
  t,x,y,d=[a for a in anchors if a[0]<=f][-1]
  return sweep(f,notes,(x,y,0),d)
 if f<=293:return vines(f,notes)
 if f<=297:
  if f<=295:
   origin=support_surface(m.ground(89,590))[0]
   pose=placed(sample_action('gesture.raised_bilateral.v02'),tuple(origin))
   return library_pose(f,notes,pose,'raised arms behind car','V2 original sourced wreck 0',contract_id='DH.S12.raised_car')
  root='V2 original sourced wreck 0'
  v0=V((-3.132 if f<296 else .46,7.493 if f<296 else 6.926,.88))
  g=[nearest(root,v0+V((0,t*.14,.056*t)))[0] for t in [-1,1]]
  d=1 if f<296 else -1
  p=(g[0]+g[1])*.5-X*d*.786;p.z=0
  return world_pose(f,notes,'loosen door',root,p+Z*.802,p+Z*1.196+X*d*.262,[p-X*.25,p+X*.205],g,d,'side',.218,'press',force=X*d)
 if f==299:return tools(f,notes)
 if f<=326:return tools(f,notes)
 return finish_work(f,notes)
def aisle(sc):
 # Depress the loose material only in the swept aisle. The worker stands on actual concrete.
 import numpy as np
 for o in list(sc.objects):
  if o.type!='MESH' or not o.name.startswith(('V2 continuous layered','V2 dense layered','V2 tangled rotted','V2 photographed splinter')):continue
  if o.data.users>1:o.data=o.data.copy()
  n=len(o.data.vertices)
  a=np.empty(3*n,dtype=np.float32);o.data.vertices.foreach_get('co',a)
  transform=np.array(o.matrix_world);inv=np.linalg.inv(transform)
  w=a.reshape((-1,3))@transform[:3,:3].T+transform[:3,3]
  x,y,z=w.T
  q=np.minimum.reduce([x+.71,2.32-x,y-3.85,10.84-y])
  t=np.clip(q/.31,0.,1.)
  w[:,2]=z*(1-t)-t*.022
  b=np.ascontiguousarray((w-transform[:3,3])@inv[:3,:3].T,dtype=np.float32)
  o.data.vertices.foreach_set('co',b.ravel());o.data.update()
