from structure import *
from figure import kneel
import figure
from pathlib import Path
from motion_master.action_templates import sample_action,solve_pose,placed,rotated
_contracts=json.loads((Path(__file__).parents[1]/'motion_master/reference_contracts.json').read_text())['contracts']
_frame_contract={f:c for c in _contracts for f in range(c['frame_range'][0],c['frame_range'][1]+1)}
def exposure(f):return _frame_contract[f]
def on_floor(xy):return support_surface(m.ground(*xy))[0]
def bind_grips(pose,target,indices=None):
 """Physical contact retarget; unreachable results are errors, never limb stretching."""
 indices=pose['contact_hands'] if indices is None else indices
 pose['grips']=[tuple(nearest(target,V(p))[0]) if i in indices else p for i,p in enumerate(pose['grips'])]
 pose['contact_targets']={str(i):target for i in indices}
 return pose
def left_wall_target(pose):
 candidates=[]
 for o in m.scene.objects:
  if o.type=='MESH' and not o.hide_render and 'left wall' in o.name.lower():
   point,_=nearest(o.name,V(pose['grips'][0]));candidates.append(((point-V(pose['grips'][0])).length,o.name))
 if not candidates:raise ValueError(('active physical left wall missing',m.scene.frame_current))
 return min(candidates)[1]
def draw_broom(f,pose):
 t=pose['tool'];top=V(t['top']);brush=V(t['brush'])
 axis=(brush-top).normalized()
 shaft=prop(f,'ash handle',top,brush-axis*.055,.021,(.43,.235,.067))
 for name,offset,rgb,size in [('broom shoe',.105,(.145,.075,.04),(.39,.085,.06)),('broom bristles',.045,(.25,.18,.11),(.37,.08,.09))]:
  point=brush-axis*offset;o=prop(f,name,point,point,0,rgb,size)
  o.rotation_euler.y=atan2(axis.x,axis.z)
 return shaft.name
def library_pose(f,notes,pose,label,target,support='V2 foundation floor',contract_id=None,force=-Z):
 """A single action binding owns the mannequin; world_pose owns native 2D art."""
 J=solve_pose(pose)
 contract=next((c for c in _contracts if c['id']==contract_id),None) if contract_id else exposure(f)
 contract_id=contract['id'] if contract else contract_id
 binding=dict(reference_contract_id=contract_id,template_id=pose['template_id'],template_version=pose['template_version'],
              reuse_mode='retarget',character_profile_id='dream_house.red_hoodie.hero',phase=pose['phase'],
              phase_to_frame=contract['exposure_holds'] if contract else [[f,f]],coordinate_space='scene metres; support/object-local retarget',
              owner='motion_master.action_templates + warehouse binding',status='CANDIDATE_AWAITING_NATIVE_VISUAL_QA',
              contact_hands=pose['contact_hands'],reason_for_deviation=pose['observation'])
 binding['contact_targets']=pose.get('contact_targets',{str(i):target for i in pose['contact_hands']})
 world_pose(f,notes,label,target,V(pose['hip']),V(pose['chest']),list(map(V,pose['feet'])),list(map(V,pose['grips'])),
            pose['direction'],pose['look'],pose['head_tilt'],support=support,force=force,neck=V(pose['head']),
            pose_joints=J,hand_modes=pose['hand_modes'],expression=pose['expression'],neck_axis=pose['neck_axis'],
            binding=binding,contact_hands=pose['contact_hands'])
 notes[-1]['projected_landmarks_540x960']={k:[round(x,3) for x in m.screen(V(v))] for k,v in J.items()}
 notes[-1]['support_points']=pose['support_points']
 return notes[-1]
def jackpot(f,notes):
 q=0 if f<=250 else ease((f-249)/3)
 # The support is an actual mesh in the R03 debris field. The optical axis stays
 # unchanged, but the camera moves along the knee ray so hand and forearm lengths
 # are consistent with the other shots at the apparent scale of the overhead pose.
 board=m.scene.objects['V2 photographed splinter 25']
 knee,_=nearest(board.name,V((1.028,5.846,.722)))
 x,y=m.screen(knee);z=m.depth(knee)
 x0=169+64*q;y0=354+69*q
 t=-.27*(1-q);dx=x-(x0+(-31*cos(t)-548*sin(t))*.714);dy=y-(y0+(-31*sin(t)+548*cos(t))*.714)
 rest=m.cast(x,y,z-.06)
 shoe_xy=None;sole=None;sole_support=None;sole_normal=None
 if f<=254:
  # This is the actual ink.leg sole landmark after the shared drawing transform.
  # An unrelated nearest board cannot stand in for this rendered contact.
  local=(158-22*q+15,601-105*q-max(0,f-251)*25+41)
  shoe_xy=(x0+dx+(local[0]*cos(t)-local[1]*sin(t))*.714,
           y0+dy+(local[0]*sin(t)+local[1]*cos(t))*.714)
  sole,sole_support,sole_normal=projected_debris_support(*shoe_xy)
 # Shot-specific three-quarter overhead drawing, planted on the measured board.
 cel=m.Cel(f,'Kneel',m.depth(rest))
 cel.mark(knee,142)
 if sole is not None:cel.mark(sole,45)
 figure.shadow=lambda *a:None
 push(dx,dy);kneel(f);pop();cel.done()
 a=m.cast(x0+dx,y0+dy,m.depth(rest));h=m.cast(x0+dx,y0+dy+225,m.depth(rest))
 J={'head':a,'hips':h,'weight_knee':knee}
 if shoe_xy is not None:J['free_shoe_landmark']=sole if sole is not None else m.cast(*shoe_xy,m.depth(rest))
 for i in (-1,1):
  u=11 if f<=252 else 0
  w=(i*(94+u),8-u) if f>=251 else ((5,154) if i==-1 else (22,119))
  e=(156*i,169) if f>=251 else ((-112,238) if i==-1 else (167,162))
  for name,xy in [('shoulder',(i*84,150)),('elbow',e),('wrist',w)]:
   J[name+str(i)]=m.cast(x0+dx+xy[0]*.714,y0+dy+xy[1]*.714,m.depth(rest))
 memo(notes,f,'kneel + clasp' if f<=250 else 'kneel + opening hands' if f<=252 else 'kneel + temples',board.name,[knee]+([sole] if sole is not None else []),-Z,board.name,J)
 notes[-1]['drawing_contact_bindings']={'weight_knee':{'target':board.name,'point':v(knee),'rendered_pixel':list(m.screen(knee)),'status':'DRAWING_POINT_TIED_TO_PHYSICAL_MESH_NATIVE_QA_PENDING'},
  'free_sole':{'rendered_pixel':list(shoe_xy) if shoe_xy else None,'target':sole_support,'point':v(sole) if sole is not None else None,'normal':v(sole_normal) if sole_normal is not None else None,'status':'DRAWING_POINT_TIED_TO_UPWARD_PHYSICAL_SURFACE_NATIVE_QA_PENDING' if sole is not None else 'NOT_VISIBLE' if shoe_xy is None else 'CONTACT_UNVERIFIED'}}
def sweep(f,notes,origin=None,d=1,base=0):
 c=exposure(f);params=c['params'];rear=params['rear']
 pose=sample_action('broom.floor_sweep.v02',params['phase'],-1 if rear else 1)
 pose['look']='back' if rear else 'front'
 pose=placed(pose,tuple(on_floor(params['root_xy'])))
 target=draw_broom(f,pose)
 library_pose(f,notes,pose,c['action_id'],target,force=X*(-1 if rear else 1))
 notes[-1]['brush']=list(pose['tool']['brush'])
 notes[-1]['tool_contact']={'object':'V2 foundation floor','point':list(pose['tool']['brush']),'role':'bristle support'}
def pushcar(f,notes):
 big=303<=f<=305
 if f<303:
  name='wrecked-sedan';pose=placed(sample_action('standing.handwork.v02',direction=-1),tuple(on_floor((260,566))))
  pose['hand_modes']=['press','press'];bind_grips(pose,name)
  return library_pose(f,notes,pose,exposure(f)['action_id'],name,force=-X)
 name='V2 original sourced wreck 0'
 # The source exposes one pushing drawing, held while the scene changes.
 # Evaluated car transforms stay owned by the scene; no cumulative += keyframes.
 probes=[V((-1.51,4.372,1.8)),V((-1.60,4.702,1.8))]
 pts=[surface(name,p,p-Z*2) for p in probes];g=[item[0] for item in pts]
 feet=[on_floor((94,668)),on_floor((136,668))]
 p=(feet[0]+feet[1])*.5
 hip=p+X*.10-Y*.20+Z*.79;ch=hip-X*.08-Y*.27+Z*.51
 world_pose(f,notes,exposure(f)['action_id'],name,hip,ch,feet,g,-1,'front',.17,'press',force=-Y,
            neck=ch+Z*.24-X*.19,expression='effort')
 notes[-1]['mesh']=[i[1] for i in pts]
def beam(f,notes):
 c=exposure(f)
 front='RESTORED V2 structural concrete beam.002';rear='RESTORED V2 structural concrete beam.003'
 if f<=337:
  pose=placed(sample_action('support.beam_pullup_hold.v02'),(-1.195,9.47,4.8))
  bind_grips(pose,front)
  return library_pose(f,notes,pose,c['action_id'],front,support=front)
 if f==338:
  pose=sample_action('machine.kneel_handwork.v02')
  pose['grips']=[(.32,-.11,.61),(.34,.11,.62)];pose['hand_modes']=['loose','loose'];pose['contact_hands']=[]
  pose['observation']='One kneeling exposure wholly above front beam; folded shin and soles do not pass through the beam'
  pose=placed(pose,(-.78,9.25,4.8))
  return library_pose(f,notes,pose,c['action_id'],front,support=front)
 if f<=340:
  b=V((-1.01,14.20,4.45));g=[nearest(rear,b+t*.221*X)[0] for t in (-1,1)]
  ch=b-Z*.44;hip=ch-Z*.51+X*.057;feet=[hip+V((-.34,-.28,-.53)),hip+V((.24,.1,-.766))]
  return world_pose(f,notes,c['action_id'],rear,hip,ch,feet,g,1,'back',-.14,'hook',rear,Z)
 if f<=342:
  seat=V((-1.033,14.36,4.86));ch=seat+Z*.35
  feet=[seat+V((-.12,-.23,-.52)),seat+V((.14,-.23,-.52))]
  g=[ch+V((-.15,-.05,-.21)),ch+V((.15,-.05,-.21))]
  return world_pose(f,notes,c['action_id'],rear,seat,ch,feet,g,1,'front',0,'loose',rear,-Z,neck=seat+Z*.59,contact_hands=())
 loaded=nearest(rear,V((-1.0,14.35,4.55)))[0]
 ch=loaded+X*.22-Z*.48-Y*.12;hip=ch-X*.28-Z*.46
 feet=[hip+V((-.22,-.08,-.77)),hip+V((.31,-.078,-.53))]
 g=[loaded,ch+X*.24-Z*.39-Y*.10]
 world_pose(f,notes,c['action_id'],rear,hip,ch,feet,g,1,'side',.14,'hook',rear,-Z,
            neck=ch+X*.05+Z*.23,hand_modes=['hook','loose'],expression='effort',contact_hands=(0,))
def work(f,notes):
 c=exposure(f);a=c['adapter'];before=len(notes)
 if a=='jackpot':jackpot(f,notes)
 elif a=='sweep':sweep(f,notes)
 elif a=='vines':vines(f,notes)
 elif a=='pushcar':pushcar(f,notes)
 elif a=='beam':beam(f,notes)
 elif a=='finish':finish_work(f,notes)
 elif a=='slip':slip(f,notes)
 elif a=='raised_car':
  pose=placed(sample_action('gesture.raised_bilateral.v02'),tuple(on_floor((89,590))))
  library_pose(f,notes,pose,c['action_id'],'V2 original sourced wreck 0')
 else:tools(f,notes)
 if len(notes)!=before+1:raise ValueError(('one actor transform owner required',f,len(notes)-before))
 notes[-1]['reference_exposure']={'id':c['id'],'action':c['action_id'],'hold':c['exposure_holds'],'adapter':a,'status':'SOURCE_MEASURED_NATIVE_VISUAL_PENDING'}
def tools(f,notes):
 c=exposure(f);target=None
 if f<=297:
  pose=rotated(sample_action('standing.handwork.v02'),0,look='back')
  pose['grips']=[(.25,-.05,1.45),(.31,.05,1.43)]
  pose=placed(pose,(.16,10.60,0));target='V2 rear lathe large flywheel hub'
 elif f<=299:
  pose=rotated(sample_action('machine.kneel_handwork.v02'),0,look='back')
  pose=placed(pose,tuple(on_floor((447,624))));target='V2 near engine block'
 elif f<=307:
  pose=placed(sample_action('standing.handwork.v02'),tuple(on_floor((195,537))))
  target='EnvironmentMaster.SecondPipeRiser'
 elif f<=309:
  pose=placed(sample_action('standing.handwork.v02',direction=-1),(1.12,9.72,0));target='V2 rear lathe large flywheel'
  pose['observation']='Standing side handwork; stance moved toward actual flywheel support depth to keep reach physical, source apparent feet require native comparison'
 elif f<=311:
  pose=rotated(sample_action('machine.kneel_handwork.v02'),-pi/2,look='front')
  pose=placed(pose,(1.49,9.10,0));target='V4 cleanup tub folded rim.002'
  pose['grips']=[(x,8.80,.49) for x in (1.32,1.65)]
 elif f<=314:
  pose=rotated(sample_action('floor_work.low_crouch.v02'),0,look='back')
  pose=placed(pose,tuple(on_floor((267,544))));target='body.001'
  pose['contact_hands']=[0,1];pose['hand_modes']=['grip','grip']
 elif f<=316:
  pose=placed(sample_action('standing.relaxed.v02'),tuple(on_floor((148,624))))
  target='actor.free_hands'
 elif f<=319:
  pose=rotated(sample_action('floor_work.low_crouch.v02',direction=-1),0,look='back')
  pose=placed(pose,tuple(on_floor((331,545))));target='body.001'
  pose['contact_hands']=[0,1];pose['hand_modes']=['grip','grip']
 elif f<=321:
  pose=placed(sample_action('machine.kneel_handwork.v02'),tuple(on_floor((392,584))))
  target='R03 window machine cast lower cabinet'
 elif f<=324:
  pose=placed(sample_action('standing.handwork.v02'),tuple(on_floor((186,536))))
  target='EnvironmentMaster.PipeRiser'
 else:
  pose=placed(sample_action('standing.handwork.v02',direction=-1),tuple(on_floor((230,535))))
  target='EnvironmentMaster.SecondPipeRiser'
  pose['observation']='Standing at actual remaining pipe; soles physically on floor behind low bank. Source apparent boot/scale is ambiguous at this small size; require native occlusion comparison, no tiny-character scaling or unreachable reach'
 unresolved=None
 if pose['contact_hands']:
  if target in m.scene.objects:
   bind_grips(pose,target)
  else:
   unresolved=target;pose['contact_hands']=[]
   pose['observation']='Reference shows nearby small apparatus absent from current environment; free handwork candidate only, physical contact unresolved'
 library_pose(f,notes,pose,c['action_id'],target)
 if unresolved:notes[-1]['unresolved_physical_target']=unresolved
def vines(f,notes):
 c=exposure(f)
 if f<=285:
  pose=sample_action('broom.overhead_planted.v02',phase=0,direction=-1)
  pose['look']='front'
  pose=placed(pose,tuple(on_floor((99,580))))
  pose['observation']='Raised overhead broom behind car; lower body intentionally car-occluded'
  support='V2 foundation floor'
 elif f<=289:
  pose=sample_action('broom.overhead_airborne.v02',direction=-1)
  head=(259,392) if f<=287 else (258,373)
  origin=m.cast(*head,8.75)-V(pose['head'])
  pose=placed(pose,tuple(origin));support='AIRBORNE_NO_PLANTED_SUPPORT'
 else:
  pose=sample_action('broom.overhead_planted.v02',phase=1)
  pose=placed(pose,tuple(on_floor((280,592) if f<=291 else (290,604))));support='V2 foundation floor'
 target=draw_broom(f,pose)
 library_pose(f,notes,pose,c['action_id'],target,support=support)
 notes[-1]['tool_contact']={'object':'V2 wispy mixed vine stems 0' if f<=287 else 'V2 wispy mixed vine stems 1','point':list(pose['tool']['brush']),'status':'CONTACT_PROJECTION_CANDIDATE_NEEDS_NATIVE_QA'}
def finish_work(f,notes):
 c=exposure(f);xy=c['params']['root_xy'];target='actor.free_hands'
 if f<=329:
  pose=rotated(sample_action('standing.handwork.v02',direction=-1),0,look='back')
  pose=placed(pose,tuple(on_floor(xy)));target=left_wall_target(pose)
  bind_grips(pose,target)
 elif f<=331:
  pose=sample_action('standing.handwork.v02',direction=-1);pose['look']='front'
  pose['grips']=[(-.28,-.11,1.27),(-.15,.11,1.21)];pose['contact_hands']=[]
  pose['hand_modes']=['loose','loose'];pose=placed(pose,tuple(on_floor(xy)))
 elif f<=334:
  pose=placed(sample_action('standing.single_contact.v02',direction=-1),tuple(on_floor(xy)))
  target=left_wall_target(pose);bind_grips(pose,target)
 elif f<=348:
  pose=rotated(sample_action('floor_work.low_crouch.v02'),0,look='back');pose=placed(pose,tuple(on_floor(xy)))
 elif f<=351 or f>=357:
  pose=placed(sample_action('work.hand_to_head.v02'),tuple(on_floor(xy)));target='actor.head'
 elif f<=353:
  pose=placed(sample_action('floor_work.low_crouch.v02'),tuple(on_floor(xy)))
 else:
  pose=placed(sample_action('work.wall_and_head.v02'),tuple(on_floor(xy)))
  target=left_wall_target(pose);bind_grips(pose,target,(0,));pose['contact_targets']['1']='actor.head'
 library_pose(f,notes,pose,c['action_id'],target)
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
 return library_pose(f,notes,pose,label,'V2 rear lathe large flywheel' if f==366 else 'V2 foundation floor')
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
