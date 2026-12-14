from structure import *
from figure import kneel
import figure
from pathlib import Path
from motion_master.action_templates import sample_action,solve_pose,placed,rotated,projected_joint_pole,LENGTHS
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
def visible_wall_contact(xy):
 """Contact the first real wall/pier face on the measured camera ray.

 The earlier nearest-left-wall binding could put a palm behind an intervening
 pilaster. This owns only a hand target, never camera, actor depth or geometry.
 """
 candidates=[];ray=m.cast(*xy,1)
 for o in m.scene.objects:
  if o.type!='MESH' or o.hide_render:continue
  if not any(t in o.name.lower() for t in ('wall','pilaster','pier')):continue
  point,mesh=surface(o.name,m.eye,ray)
  if point is not None:candidates.append(((point-m.eye).length,point,mesh))
 if not candidates:raise ValueError(('measured wall contact has no physical face',m.scene.frame_current,xy))
 _,point,mesh=min(candidates,key=lambda x:x[0])
 return point,mesh
def draw_broom(f,pose):
 t=pose['tool'];top=V(t['top']);brush=V(t['brush'])
 if t.get('profile')=='house_sweep_broom.v02':
  socket=V(t['socket']);shaft=prop(f,'dark ash floor handle',top,socket,.018,(.15,.14,.10))
  # A socket joins an angled handle to a broad, upright bristle head. The
  # bristle block does not rotate to the diagonal shaft during a return stroke.
  h=t['bristle_height_m'];width=t['head_width_m'];center=brush+X*.035
  prop(f,'floor broom wood rail',center+Z*(h-.022),center+Z*(h-.022),0,(.22,.20,.13),(width,.075,.045))
  prop(f,'floor broom dark bristles',center+Z*(h*.47),center+Z*(h*.47),0,(.08,.075,.055),(width*.97,.07,h*.94))
  return shaft.name
 axis=(brush-top).normalized()
 shaft=prop(f,'ash handle',top,brush-axis*.055,.021,(.43,.235,.067))
 for name,offset,rgb,size in [('broom shoe',.105,(.145,.075,.04),(.39,.085,.06)),('broom bristles',.045,(.25,.18,.11),(.37,.08,.09))]:
  point=brush-axis*offset;o=prop(f,name,point,point,0,rgb,size)
  o.rotation_euler.y=atan2(axis.x,axis.z)
 return shaft.name
def library_pose(f,notes,pose,label,target,support='V2 foundation floor',contract_id=None,force=-Z):
 """A single action binding owns the mannequin; world_pose owns native 2D art."""
 contract=next((c for c in _contracts if c['id']==contract_id),None) if contract_id else exposure(f)
 contract_id=contract['id'] if contract else contract_id
 stance=contract.get('params',{}).get('stance_retarget') if contract else None
 if stance:
  if pose.get('knee_targets'):raise ValueError('stance pole retarget cannot silently override an explicit kneeling family')
  pose=dict(pose);order=stance['foot_permutation']
  pose['feet']=[pose['feet'][i] for i in order]
  if pose.get('foot_frames'):pose['foot_frames']=[pose['foot_frames'][i] for i in order]
  pose['knee_hints']=stance['knee_hints']
 J=solve_pose(pose)
 binding=dict(reference_contract_id=contract_id,template_id=pose['template_id'],template_version=pose['template_version'],
              reuse_mode='retarget',character_profile_id='dream_house.red_hoodie.hero',phase=pose['phase'],
              phase_to_frame=contract['exposure_holds'] if contract else [[f,f]],coordinate_space='scene metres; support/object-local retarget',
              owner='motion_master.action_templates + warehouse binding',status='CANDIDATE_AWAITING_NATIVE_VISUAL_QA',
              contact_hands=pose['contact_hands'],reason_for_deviation=pose['observation'])
 binding['contact_targets']=pose.get('contact_targets',{str(i):target for i in pose['contact_hands']})
 if pose.get('derived_from'):binding['derived_from']=pose['derived_from'];binding['reuse_mode']='A+B'
 if stance:binding['stance_retarget']=stance
 world_pose(f,notes,label,target,V(pose['hip']),V(pose['chest']),list(map(V,pose['feet'])),list(map(V,pose['grips'])),
            pose['direction'],pose['look'],pose['head_tilt'],support=support,force=force,neck=V(pose['head']),
            pose_joints=J,hand_modes=pose['hand_modes'],expression=pose['expression'],neck_axis=pose['neck_axis'],
            binding=binding,contact_hands=pose['contact_hands'],foot_frames=pose.get('foot_frames'),foot_profile=pose.get('foot_profile','standard'),arm_order=pose.get('arm_order','standard'))
 notes[-1]['projected_landmarks_540x960']={k:[round(x,3) for x in m.screen(V(v))] for k,v in J.items()}
 notes[-1]['support_points']=pose['support_points']
 if pose.get('contact_evidence'):notes[-1]['contact_evidence']=pose['contact_evidence']
 if pose.get('view_retarget'):notes[-1]['view_retarget']=pose['view_retarget']
 if pose.get('source_hidden_hands'):
  gaps={str(i):m.depth(V(pose['grips'][i]))-.030-m.depth(V(pose['chest'])) for i in pose['source_hidden_hands']}
  if min(gaps.values())<=.02:raise ValueError(('source-hidden grip would be drawn ahead of torso contact depth',f,gaps))
  notes[-1]['rear_arm_occlusion']={'draw_order':pose.get('arm_order'),'hidden_hands':pose['source_hidden_hands'],'depth_gap_after_contact_zone_m':gaps,'status':'DEPTH_ORDER_GEOMETRY_ONLY_NATIVE_OCCLUSION_PENDING'}
 if pose.get('foot_frames'):
  notes[-1]['rigid_foot_frames']=pose['foot_frames']
  notes[-1]['foot_drawing_profile']=pose['foot_profile']
 if pose.get('support_probes'):
  probes={}
  for role,(joint_name,offset) in pose['support_probes'].items():
   intended=V(J[joint_name])+V(offset);physical,mesh=support_surface(intended,support)
   residual=(physical-intended).length
   if residual>.001:raise ValueError(('structural support missed physical surface',f,role,residual))
   probes[role]={'joint':joint_name,'offset':list(offset),'point':v(physical),'mesh':mesh,'error_m':residual,
                 'projected_pixel':list(m.screen(physical)),'status':'STRUCTURAL_CONTACT_ON_PHYSICAL_SURFACE_NATIVE_CONTOUR_PENDING'}
  notes[-1]['physical_support_probes']=probes
 return notes[-1]
def jackpot(f,notes):
 q=0 if f<=250 else 1
 art=kneel(f,describe=True)
 # The camera is already authored by build.stage and remains fixed here.
 # These are observed action exposures, not a universal planted-knee landmark:
 # the early clasp loads a folded rear knee; the later gesture loads the near knee.
 contact_exposure=next(x for x in exposure(f)['params']['knee_contact_exposures'] if x['frame_range'][0]<=f<=x['frame_range'][1])
 phase=contact_exposure['phase'];target_xy=contact_exposure['target_xy'];knee_local=contact_exposure['knee_local']
 knee,knee_support,knee_normal=projected_debris_support(*target_xy)
 if knee is None:raise ValueError(('measured knee has no upward physical support',f,target_xy))
 x,y=m.screen(knee);z=m.depth(knee)
 x0=169+64*q;y0=354+69*q
 t=-.27*(1-q);u,vv=knee_local
 dx=x-(x0+(u*cos(t)-vv*sin(t))*.714);dy=y-(y0+(u*sin(t)+vv*cos(t))*.714)
 def drawn_xy(local):
  return (x0+dx+(local[0]*cos(t)-local[1]*sin(t))*.714,
          y0+dy+(local[0]*sin(t)+local[1]*cos(t))*.714)
 rest=m.cast(x,y,z-.06)
 shoe_xy=None;sole=None;sole_support=None;sole_normal=None
 if f<=250:
  # This is the actual ink.leg sole landmark after the shared drawing transform.
  # An unrelated nearest board cannot stand in for this rendered contact.
  local=(91,630) if f<=250 else (158-22*q+15,601-105*q-max(0,f-251)*25+41)
  shoe_xy=drawn_xy(local)
  sole,sole_support,sole_normal=projected_debris_support(*shoe_xy)
 elif art:
  # A folded white shoe is visible below the far knee, but the source does not
  # establish a load-bearing sole contact. Keep its observed drawing position
  # and do not mark an unrelated floor point as a second physical support.
  shoe_xy=drawn_xy(art['free_sole'])
 # One rigid placement of the authored 2D pose. Both visible supports bind the
 # same drawing pixels to actual upward surfaces; no unrelated nearest-point memo.
 cel=m.Cel(f,'Kneel',m.depth(rest))
 cel.mark(knee,142)
 if sole is not None:cel.mark(sole,45)
 figure.shadow=lambda *a:None
 push(dx,dy);kneel(f);pop();cel.done()
 a=m.cast(*drawn_xy(art['head'] if art else (6,0)),m.depth(rest));h=m.cast(*drawn_xy(art['hips'] if art else (0,336)),m.depth(rest))
 J={'head':a,'hips':h,'weight_knee':knee}
 if shoe_xy is not None:J['free_shoe_landmark']=sole if sole is not None else m.cast(*shoe_xy,m.depth(rest))
 for i in (-1,1):
  if art:shoulder,e,w=art['arms'][0 if i==-1 else 1]
  else:
   u=11 if f<=252 else 0
   w=(i*(94+u),8-u) if f>=251 else ((5,154) if i==-1 else (22,119))
   e=(156*i,169) if f>=251 else ((-112,238) if i==-1 else (167,162))
   shoulder=(i*84,150) if f>=251 else ((-82,147) if i==-1 else (84,154))
  for name,xy in [('shoulder',shoulder),('elbow',e),('wrist',w)]:
   J[name+str(i)]=m.cast(*drawn_xy(xy),m.depth(rest))
 memo(notes,f,'kneel + clasp' if f<=250 else 'kneel + opening hands' if f<=252 else 'kneel + temples',knee_support,[knee]+([sole] if sole is not None else []),-Z,knee_support,J)
 notes[-1]['drawing_contact_bindings']={'weight_knee':{'phase':phase,'authored_local_contact':list(knee_local),'reference_pixel':list(target_xy),'measurement_uncertainty_px':5,'target':knee_support,'point':v(knee),'normal':v(knee_normal),'projected_pixel':list(m.screen(knee)),'status':'DRAWING_POINT_TIED_TO_UPWARD_PHYSICAL_SURFACE_NATIVE_QA_PENDING'},
  'free_sole':{'projected_pixel':list(shoe_xy) if shoe_xy else None,'target':sole_support,'point':v(sole) if sole is not None else None,'normal':v(sole_normal) if sole_normal is not None else None,'status':'DRAWING_POINT_TIED_TO_UPWARD_PHYSICAL_SURFACE_NATIVE_QA_PENDING' if sole is not None else 'NOT_VISIBLE' if shoe_xy is None else 'VISIBLE_FOLDED_FOOT_CONTACT_UNCONFIRMED' if art else 'CONTACT_UNVERIFIED'}}
 notes[-1]['local_art_landmarks_540x960']={'head_anchor':list(drawn_xy(art['head'] if art else (6,0))),'pelvis_anchor':list(drawn_xy(art['hips'] if art else (0,336))),'loaded_knee':list(drawn_xy(knee_local)),'free_sole':list(shoe_xy) if shoe_xy else None}
 if art:
  notes[-1]['source_view_profile']={'id':art['id'],'local_fixed_length_chains':art['chains'],'inference':art['inference'],
   'foot_evidence':art['foot_evidence'],'scope':'251–252 only; projected fixed181/171 arms and194/192 legs, native2D drawing; geometry proof is not final visual QA'}
 notes[-1]['support_retarget_scope']='measured 2D exposure placement with real support; camera unchanged; world head/hip/joint reconstructions are diagnostic, not fixed-limb art certification'
def shaft_grip(top,socket,xy):
 """One measured hand center selects a point on the same physical shaft.

 Small perpendicular error is retained: a visible hand center is not the
 cylinder center. An out-of-segment observation is an error, not a clamp.
 """
 a=V(m.screen(top));b=V(m.screen(socket));pnt=V(xy);axis=b-a
 fraction=(pnt-a).dot(axis)/axis.length_squared
 if not 0<=fraction<=1:raise ValueError(('hand observation outside shaft',xy,fraction))
 z0=m.depth(top);z1=m.depth(socket)
 u=fraction*z0/((1-fraction)*z1+fraction*z0)
 point=top.lerp(socket,u)
 return tuple(point),{'reference_hand_center':xy,'shaft_pixel':list(m.screen(point)),
                      'perpendicular_error_px':(pnt-(a+axis*fraction)).length,'fraction':u}
def reference_floor_broom(pose,spec,depth):
 t=spec['tool'];L=t['shaft_length_m'];h=t['bristle_height_m'];mode=t['mode'];contact=None
 def grip_set(top,socket):
  grips=[];evidence=[]
  for i,xy in enumerate(t['hands']):
   if xy is None:
    frac=t['hidden_fraction'] if mode=='rear_upper' else t['hidden_fractions'][i]
    grips.append(tuple(top.lerp(socket,frac)))
    evidence.append({'source_visibility':'OCCLUDED_NO_MEASURED_HAND_TARGET','fraction':frac})
   else:
    pt,row=shaft_grip(top,socket,xy);grips.append(pt);evidence.append(row)
  return grips,evidence
 if mode in ('planted','outside_crop_ground'):
  if mode=='planted':
   brush,mesh,normal=projected_debris_support(*t['brush'])
   if brush is None:raise ValueError(('broom has no upward physical contact',t['brush']))
   socket=brush+Z*h
  else:
   socket=m.ground(*t['socket'],h);brush,mesh=support_surface(socket-Z*h)
   socket=brush+Z*h;normal=Z
  ray=m.cast(*t['top'],1)-m.eye;off=m.eye-socket
  aa=ray.dot(ray);bb=2*ray.dot(off);cc=off.dot(off)-L*L;discriminant=bb*bb-4*aa*cc
  if discriminant<0:raise ValueError(('fixed shaft cannot reach observed top ray',mode,discriminant))
  solutions=[]
  for sign in (-1,1):
   distance=(-bb+sign*sqrt(discriminant))/(2*aa)
   if distance<=0:continue
   candidate_top=m.eye+ray*distance;candidate_grips,evidence=grip_set(candidate_top,socket)
   check=dict(pose);check['grips']=candidate_grips
   try:solve_pose(check);unreachable=False
   except ValueError:unreachable=True
   solutions.append((unreachable,abs(distance-depth),candidate_top,candidate_grips,evidence))
  if not solutions:raise ValueError(('no positive fixed-shaft solution',mode))
  failed,_,top,grips,evidence=min(solutions,key=lambda x:(x[0],x[1]))
  if failed:raise ValueError(('fixed shaft contact has no reachable body binding',mode))
  contact={'object':mesh,'point':v(brush),'normal':v(normal),'status':'PHYSICAL_UPWARD_SURFACE_NATIVE_BRISTLE_ART_PENDING',
           'source_visibility':'VISIBLE' if mode=='planted' else 'OUTSIDE_CROP_PHYSICAL_INFERENCE'}
 else:
  if mode=='return_plane':
   z=L/(m.unit*math.dist(t['top'],t['socket']));top=m.cast(*t['top'],z);socket=m.cast(*t['socket'],z)
  elif mode=='rear_upper':
   z=depth+t['depth_offset'];top=m.cast(*t['top'],z)
   ray=m.cast(*t['visible_hand'],z)-top;socket=top+ray.normalized()*L
  elif mode=='rear_lower':
   z=depth+t['depth_offset'];socket=m.cast(*t['socket'],z)
   a,b=t['segment'];axis=m.cast(*b,z)-m.cast(*a,z);top=socket-axis.normalized()*L
  else:raise ValueError(('unknown measured broom exposure',mode))
  brush=socket-Z*h
  # A return may lift the brush. Only a nearby real surface gets a rigid
  # vertical retarget; otherwise no floor-contact claim is manufactured.
  physical,mesh,normal=projected_debris_support(*m.screen(brush))
  if physical is not None:
   physical,mesh=support_surface(brush,mesh)
   delta=physical.z-brush.z
   if abs(delta)<=.04:
    shift=Z*delta;top+=shift;socket+=shift;brush+=shift
    contact={'object':mesh,'point':v(brush),'normal':v(normal),'rigid_vertical_retarget_m':delta,
             'status':'NEARBY_PHYSICAL_SURFACE_RETARGET_NATIVE_BRISTLE_ART_PENDING','source_visibility':'PARTLY_OCCLUDED'}
   elif delta>.04:raise ValueError(('broom penetrates actual support; repair tool binding',mode,delta))
  grips,evidence=grip_set(top,socket)
  if contact is None:contact={'point':v(brush),'status':'LIFTED_OR_OCCLUDED_RETURN_CONTACT_UNVERIFIED','source_visibility':'CROPPED_OR_OCCLUDED' if mode.startswith('rear') else 'VISIBLE_RETURN_NO_PROVED_GROUND_CONTACT'}
 pose['grips']=grips
 pose['tool']={'top':tuple(top),'socket':tuple(socket),'brush':tuple(brush),'profile':t['profile'],
               'shaft_length_m':L,'bristle_height_m':h,'head_width_m':t['head_width_m']}
 return {'mode':mode,'shaft_length_error_m':abs((socket-top).length-L),'grips':evidence,'bristle_contact':contact}
def sweep(f,notes,origin=None,d=1,base=0):
 c=exposure(f);params=c['params'];rear=params['rear'];spec=params['measured_binding']
 pose=sample_action('broom.floor_sweep_loaded.v02',params['phase'],-1 if rear else 1)
 pose['look']='back' if rear else 'front';feet=[];contacts=[]
 for i,xy in enumerate(spec['soles']):
  foot,mesh,normal=projected_debris_support(*xy)
  if foot is None:raise ValueError(('measured sole has no physical upward support',f,i,xy))
  feet.append(tuple(foot));contacts.append({'role':'sole'+str(i),'point':v(foot),'object':mesh,'normal':v(normal),'projected_pixel':list(m.screen(foot)),'reference_pixel':xy})
 pose['feet']=feet;depth=sum(m.depth(V(ft)) for ft in feet)/2
 offsets=spec.get('depth_offsets',{'pelvis':0,'chest':-.04,'head':-.08})
 for name,xy in spec['body'].items():pose['hip' if name=='pelvis' else name]=tuple(m.cast(*xy,depth+offsets[name]))
 pose['neck_axis']=tuple((V(pose['head'])-V(pose['chest'])).normalized());pose['head_tilt']=spec['tilt']
 if spec.get('shoulder_axis'):pose['shoulder_axis']=tuple(V(spec['shoulder_axis']).normalized())
 pose['arm_order']=spec.get('arm_order','standard');pose['source_hidden_hands']=spec.get('hidden_hands',[])
 tool_evidence=reference_floor_broom(pose,spec,depth)
 joints=solve_pose(pose);fits={}
 for kind,field,upper,lower in [('elbow','elbows',.333,.318),('knee','knees',.451,.442)]:
  hints=list(pose[kind+'_hints'])
  for i,xy in enumerate(spec[field]):
   if xy is None:continue
   aa=joints[('shoulder' if kind=='elbow' else 'hip')+str(i)];bb=joints[('wrist' if kind=='elbow' else 'ankle')+str(i)]
   fit=projected_joint_pole(aa,bb,upper,lower,xy,lambda point:m.screen(V(point)),hints[i],angle_limit=pi)
   hints[i]=fit['pole'];fits[kind+str(i)]={'reference_pixel':xy,'residual_px':fit['residual_px'],'angle_rad':fit['angle_rad'],'arc_limit_rad':pi,'status':fit['status']}
  pose[kind+'_hints']=hints
 pose['view_retarget']={'method':'fixed-bone IK circle; measured body anchors near actual support depth; no image warp',
                        'reference_uncertainty_px':spec['measurement_uncertainty_px'],'joint_fits':fits,'tool':tool_evidence}
 pose['contact_evidence']={'soles':contacts}
 target=draw_broom(f,pose)
 library_pose(f,notes,pose,c['action_id'],target,support=contacts[0]['object'],force=X*(-1 if rear else 1))
 notes[-1]['brush']=list(pose['tool']['brush']);notes[-1]['tool_contact']=tool_evidence['bristle_contact']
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
  pose=placed(sample_action('support.beam_pullup_clearance.v03' if f>=336 else 'support.beam_pullup_hold.v02'),(-1.195,9.47,4.8))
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
  seat,mesh=nearest(rear,V((-1.033,14.38,4.8)))
  pose=placed(sample_action('support.beam_seated_compact.v02'),tuple(seat))
  return library_pose(f,notes,pose,c['action_id'],rear,support=rear)
 xy=c['visible_landmarks']['loaded_hand']
 loaded,mesh=surface(rear,m.eye,m.cast(*xy,1))
 if loaded is None:raise ValueError(('source loaded hand has no real beam face',f,xy))
 pose=placed(sample_action('support.one_hand_hang_away.v03'),tuple(loaded))
 pose['contact_targets']={'0':mesh}
 pose['contact_evidence']={'loaded_palm':{'reference_pixel':xy,'point':v(loaded),'mesh':mesh,'projected_pixel':list(m.screen(loaded)),'status':'ACTUAL_BEAM_RAY_CONTACT_NATIVE_ART_PENDING'}}
 return library_pose(f,notes,pose,c['action_id'],rear,support=rear)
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
  pose=placed(sample_action('standing.low_handwork.v02'),tuple(on_floor((195,537))))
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
  pose=placed(sample_action('standing.relaxed_drape.v02'),tuple(on_floor((148,624))))
  target='actor.free_hands'
 elif f<=319:
  pose=placed(sample_action('kneel.folded_reach_back.v02'),tuple(on_floor((331,545))));target='body.001'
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
  pose=sample_action('broom.overhead_landed.v02',phase=c['params']['landed_phase'])
  pose=placed(pose,tuple(on_floor(c['params']['root_xy'])));support='V2 foundation floor'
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
  pose=placed(sample_action('standing.single_contact_drape.v02',direction=-1),tuple(on_floor(xy)))
  contact,target=visible_wall_contact(c['visible_landmarks']['hand'])
  pose['grips'][0]=tuple(contact);pose['contact_targets']={'0':target}
  pose['contact_evidence']={'loaded_palm':{'reference_pixel':c['visible_landmarks']['hand'],'point':v(contact),'mesh':target,'projected_pixel':list(m.screen(contact)),'status':'FIRST_VISIBLE_PHYSICAL_WALL_FACE_NATIVE_ART_PENDING'}}
 elif f<=348:
  pose=rotated(sample_action('floor_work.low_crouch.v02'),0,look='back');pose=placed(pose,tuple(on_floor(xy)))
 elif f<=351 or f>=357:
  action='work.upright_hand_to_head.v02' if f<=351 else 'work.hand_to_head.v02'
  pose=placed(sample_action(action),tuple(on_floor(xy)));target='actor.head'
 elif f<=353:
  pose=placed(sample_action('floor_work.low_crouch.v02'),tuple(on_floor(xy)))
 else:
  pose=placed(sample_action('work.upright_wall_and_head.v02'),tuple(on_floor(xy)))
  contact,target=visible_wall_contact(c['visible_landmarks']['wall_hand'])
  pose['grips'][0]=tuple(contact);pose['contact_targets']={'0':target,'1':'actor.head'}
  pose['contact_evidence']={'loaded_palm':{'reference_pixel':c['visible_landmarks']['wall_hand'],'point':v(contact),'mesh':target,'projected_pixel':list(m.screen(contact)),'status':'FIRST_VISIBLE_PHYSICAL_WALL_FACE_NATIVE_ART_PENDING'}}
 library_pose(f,notes,pose,c['action_id'],target)
def slip(f,notes):
 # Distinct source exposures: held lunge, backward slip, supine impact, white
 # flash, hard cut to one-knee reaction. The source overrides old pose labels.
 if f<=361:
  action='run.lifted_trailing_stride.v02';xy=(187,558);label='held lunge with lifted trailing foot'
 elif f==362:
  action='fall.slip_recoil.v02';xy=(203,574);label='backward slip recoil near held lunge'
 elif f<=365:
  action='fall.supine_hold.v02';xy=(261,580);label='supine impact hold; face and toes upward'
 else:
  action='kneel.one_knee_reaction.v02';xy=(271,575);label='one-knee reaction after hard cut'
 origin=support_surface(m.ground(*xy))[0]
 pose=sample_action(action)
 if f<=361:origin-=V(pose['feet'][1])
 pose=placed(pose,tuple(origin))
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
