"""Two actors, native spatial contacts, the remote, and the braced final slap."""
from structure import *
import action,figure
from figure import sidebody
def anchor(cel,p,r):
 cel.mark(p,r);return p
def player(f,role,foot,scale,angle,pose,mood,g=False,arms=None,gesture=0,word=0,tilt=0,view_y=1,head_scale=(1,1),head_offset=(0,0),lean=0,legs=None,breath_scale=1,hood_profile=None,blink_override=None,torso_profile=None,hand_scale=1):
 x,y=m.screen(foot);H=y-846*scale*view_y
 cel=m.Cel(f,role,m.depth(foot))
 for j,i in enumerate([-1,1]):
  sx=x+i*83*scale;sy=y
  if legs:sx=x+legs[j][1][0]*scale;sy=H+(legs[j][1][1]+42)*scale*view_y
  sole=m.ground(sx,sy,foot.z)
  cel.mark(sole,65*scale)
 push(x,H,0,scale,scale*view_y)
 blink=action.blink(f,378,396,438,523) if blink_override is None else blink_override
 actor(0,0,1,f,pose,mood,word,turn=angle,tilt=tilt,g=g,gesture=gesture,arms=arms,blink=blink,head_scale=head_scale,head_offset=head_offset,lean=lean,legs=legs,breath_scale=breath_scale,hood_profile=hood_profile,torso_profile=torso_profile,hand_scale=hand_scale)
 pop()
 return cel.done()
def reverse(f,notes):
 # High-angle foreshortening compresses torso/legs while retaining the drawn
 # head size. The two soles have distinct depths, as in the reference.
 g=m.ground(299,678,.003);r=m.ground(158,725,.004)
 rise=ease((f-428)/4)
 nw=(key(f,(414,-204),(419,-142),(423,-142),(427,-180),(432,-242)),
     key(f,(414,250),(419,267),(423,267),(427,260),(432,80)))
 fw=(key(f,(414,50),(419,135),(423,135),(427,168),(432,185)),
     key(f,(414,400),(419,270),(423,270),(427,258),(432,134)))
 ne=(key(f,(414,-145),(423,-150),(432,-206)),key(f,(414,240),(423,223),(432,139)))
 fe=(key(f,(414,95),(423,107),(432,145)),key(f,(414,320),(423,240),(432,177)))
 nrot=(-1.9 if f<=416 else 2.1) if rise==0 else mix(2.1,-.45,rise)
 frot=key(f,(414,-2.5),(419,1.2),(427,1.2),(432,.4))
 arms=[(ne,nw,'spread' if rise>.5 else 'palm_up',nrot),
       (fe,fw,'spread' if rise>.5 else 'palm_up',frot)]
 legs=[((-113,549),(-126,648)),((-24,662),(-20,804))]
 player(f,'Guest',g,.318,key(f,(414,-.30),(423,-.45),(432,0)),'idle','squint',True,arms=arms,word=action.say(f),tilt=key(f,(414,.17),(423,.07),(432,-.02)),view_y=.88,head_scale=(1.08,1.33),head_offset=(key(f,(414,0),(423,0),(432,-18)),key(f,(414,32),(419,0),(432,0))),legs=legs,breath_scale=0)
 player(f,'Host',r,.44,0,'back','back',tilt=-.22,view_y=.60,head_scale=(1,1/.60),head_offset=(0,-12),lean=-.30,breath_scale=0)
 memo(notes,f,'reverse angle, low questioning palms' if f<429 else 'reverse angle, raised questioning palms','sidewalk',[g,r],-Z,'V2 front sidewalk',{})
def _speaker_host_view(f,arms,chains):
 # S14-only long-trouser view. The source keeps the near knee in front of
 # its folded calf; the standard union of two straight tapers loses that
 # overlap. These are native vector paths, with one fixed230/230 anatomy.
 # The upper-body paths below are the reviewed relaxed_hoodie/open_fold
 # paths, copied without geometric changes so other actor views stay exact.
 near,far=chains
 a,e,b=far
 leg(tuple(a)[:2],tuple(e)[:2],tuple(b)[:2],1,False,'relaxed_hoodie')
 a,e,b=near;a=tuple(a)[:2];e=tuple(e)[:2];b=tuple(b)[:2]
 for d,c in [(5,K),(0,'777679')]:taper(e,b,45+d,45+d,c,False)
 push(*b,0,-1,1)
 p('M-31 -6 Q-3 3 29 -12 Q46 9 63 16 Q73 18 70 34 Q64 47 -29 41 Q-40 37 -31 -6Z','e9e6de',4.8)
 p('M-32 30 Q33 38 69 28 M26 2 L14 13 M36 9 L23 18',None,2.2,'655f62')
 pop()
 for d,c in [(5,K),(0,'777679')]:taper(a,e,48+d,49+d,c)
 p('M-70 407 L-84 502 -2 495 91 500 105 425Z','6b696a')
 breath=sin(f*.123)*2.8
 push(0,420,0);push(0,-420+breath)
 for j,(e,b,kind,r) in enumerate(arms):arm([(-91,157),(91,157)][j],e,b,j*2-1,False,kind,r,hand_scale=.85)
 p('M-92 123 Q-16 92 102 123 L127 187 111 258 104 442 C92 486 14 482 -70 423 L-74 269 -119 184Z',R)
 p('M-92 126 L-31 110 14 166 C-22 234 16 370 5 458 Q-51 454 -65 419 L-74 263 -112 169Z',L)
 p('M-75 242 L-70 423 C14 482 92 486 104 442 L110 239 M-92 123 L-50 106 M50 105 L102 123',None,9)
 p('M-40 62 L-39 111 Q-17 137 0 139 Q24 130 42 109 L38 57Z',SK,5)
 push(-.84*28,0)
 p('M-44 76 Q-64 76 -78 92 Q-83 107 -72 138 Q-52 158 -3 174 L-11 133 Q-37 116 -44 76Z',L,4)
 p('M44 78 Q66 77 82 94 L76 127 Q53 154 -3 174 L9 131 Q39 114 44 78Z',R,4)
 p('M-25 116 Q-11 128 -5 149 L-3 172 7 144 15 124 Q1 132 -25 116Z',B)
 p('M-11 134 L-3 160 6 134Z',K)
 pop()
 push(-.84*6,breath,-.097+.016*sin(.2*(f-367)),1,1)
 face('smug',0,-.84,0,0,0,False,None)
 pop();pop();pop()
def speaker(f,notes):
 t=f-367
 from production.environment_s14_camera import VERSION,source_affine
 if m.scene.get('master_s14_camera_revision')!=VERSION:raise ValueError('S14 requires the measured fixed-origin camera before drawing')
 zoom,tx,ty=source_affine(f)
 shift=(270*zoom+tx-270,480*zoom+ty-480)
 def reference(x,y):return zoom*x+tx,zoom*y+ty
 def screen(point):
  x,y=m.screen(point);return x+shift[0],y+shift[1]
 def ground(x,y,z):return m.ground(x-shift[0],y-shift[1],z)
 red=ground(*reference(419,1018),.006)
 green=ground(*reference(108,1040),.006)
 guest_viseme=ink.viseme
 ink.viseme=""
 # Held casual asymmetry measured in all47 source exposures. The default
 # short pelvis/thigh calibration cannot reach the visible source knee.
 # This opt-in long-trouser view uses a constant, equal230/230 bone family;
 # depth supplies foreshortening and never stretches a bone. Cropped feet
 # are inferred continuation, anchored to the actual sidewalk, not claimed
 # source measurements. No loaded contact with the door is asserted.
 hostlegs=[]
 for side,kp,ap in [(-1,(-65,708),(-167,804)),(1,(46,700),(55,804))]:
  hip=V((side*43,485,0));knee=V((*kp,0));ankle=V((*ap,0))
  upper_xy=(knee-hip).length;lower_xy=(ankle-knee).length
  if upper_xy>=230 or lower_xy>=230:raise ValueError(('unreachable S14 long-trouser view',f,side,upper_xy,lower_xy))
  knee.z=sqrt(230**2-upper_xy**2)
  ankle.z=knee.z-sqrt(230**2-lower_xy**2)
  solved=joint(hip,ankle,230,230,knee-hip)
  if (solved-knee).length>.001:raise ValueError(('S14 knee view mismatch',f,side,list(solved),list(knee)))
  hostlegs.append((hip,solved,ankle))
 hostarms=[]
 for side,ep,wp in [(-1,(-94,280),(-77,393)),(1,(132,320),(126,485))]:
  shoulder=V((side*91,157,0));elbow=V((*ep,0));wrist=V((*wp,0))
  elbow.z=sqrt(181**2-(elbow-shoulder).length_squared)
  wrist.z=elbow.z-sqrt(171**2-((wrist.x-elbow.x)**2+(wrist.y-elbow.y)**2))
  elbow=joint(shoulder,wrist,181,171,elbow-shoulder)
  hostarms.append((tuple(elbow)[:2],wp,'tucked_rear',0 if side<0 else .10))
 x,y=screen(red);s=.636*zoom;h=y-846*s
 hostcel=m.Cel(f,'Host',m.depth(red));hostsoles=[]
 for hip,knee,ankle in hostlegs:
  sole=ground(x+ankle.x*s,h+(ankle.y+42)*s,red.z)
  hostsoles.append(sole);hostcel.mark(sole,65*s)
 # meshink's native camera-space builder uses the unshifted optical center.
 # Translate analytic path coordinates by the physical principal-point offset;
 # Blender's lens shift restores it at projection. This is not an image warp.
 push(-shift[0],-shift[1]);push(x,h,0,s,s);_speaker_host_view(f,hostarms,hostlegs);pop();pop();hostcel.done()
 ink.viseme=guest_viseme
 x,y=screen(green);s=.691*zoom;h=y-823*s
 cel=m.Cel(f,'Guest',m.depth(green))
 # Source exposure families: hanging367–370, low explanation371–392,
 # rising393–394, paired palms395–412, profile address413. In particular the
 # two hands stay apart; the ending is not a clap.
 if f<=368:
  slant=.025;nwp=(27,821);nep=(20,709);fwp=(169,735);fep=(165,675)
  nk='loose_down';nr=-.02;fk='hang';fr=.05
 elif f<=370:
  slant=.03;nwp=(48,796);nep=(26,694);fwp=(169,735);fep=(165,675)
  nk='loose_down';nr=-.12;fk='hang';fr=.05
 elif f<=392:
  slant=.04;nwp=(key(f,(371,143),(392,148)),key(f,(371,706),(392,708)))
  nep=(25,690);fwp=(171,735);fep=(166,676)
  nk='explain';nr=1.10;fk='hang';fr=.05
 elif f<=394:
  slant=.058;nwp=(143,680);nep=(26,689);fwp=(213,615);fep=(180,634)
  nk='explain';nr=.35;fk='explain_far';fr=2.10
 elif f<=412:
  slant=.15;nwp=(key(f,(395,118),(412,121)),key(f,(395,669),(412,667)))
  nep=(29,686);fwp=(key(f,(395,226),(412,229)),key(f,(395,597),(412,594)));fep=(183,617)
  nk='explain';nr=0;fk='explain_far';fr=2.10
 else:
  slant=.03;nwp=(211,635);nep=(107,704);fwp=(207,591);fep=(160,621)
  nk='explain';nr=-.10;fk='explain_far';fr=2.10
 def local(pt):
  xx=(pt[0]-x)/s;yy=(pt[1]-h)/s-412
  return (xx*cos(slant)+yy*sin(slant),412-xx*sin(slant)+yy*cos(slant))
 near=(local(nep),local(nwp),nk,nr-slant,1.06 if nk=='explain' else 1)
 far=(local(fep),local(fwp),fk,fr-slant)
 for lo,hi,shape in [(367,368,'closed'),(369,370,'half_ah'),(371,374,'ah'),(375,378,'half_ah'),(379,382,'grin'),(383,384,'ah'),(385,386,'grin'),(387,388,'oo'),(389,390,'grin'),(391,394,'ah'),(395,398,'grin'),(399,402,'oo'),(403,406,'ah'),(407,408,'oo'),(409,410,'half_ah'),(411,413,'grin')]:
  if lo<=f<=hi:ink.viseme=shape;break
 value=action.say(f)
 tilt=.04 if f<=392 else -.08 if f<=412 else -.03
 # nwp/nep/fwp/fep above are already measured in each source frame. The new
 # camera-aware local() converts them once; never apply the push-in twice.
 push(-shift[0],-shift[1])
 sidebody(x,h,s,1,True,tilt,value,near,far,[((-55,617),(-55,781)),((89,625),(86,781))],slant,'squint',torso=58 if f>=395 else 38,head_shift=(0,10 if f==413 else 6),head_profile='dialogue',view=1 if f==413 else 0,near_shoulder=(-70,168))
 pop()
 ink.viseme=guest_viseme
 cel.done()
 memo(notes,f,'question','Host',[green,red],-Z,'V2 front sidewalk',{'guest':green,'host':red})
 notes[-1]['drawing_landmarks_540x960']={'near_wrist':nwp,'near_elbow':nep,'far_wrist':fwp,'far_elbow':fep,'profile':'guest.dialogue.v02','view':'profile' if f==413 else 'three_quarter'}
 notes[-1]['host_stance_view']={'profile':'host.dialogue.long_trouser_bent_knee.v01','bone_lengths':[230,230],'hip_local_y':485,'held_source_frames':[367,413],'chains_local':[[list(p) for p in chain] for chain in hostlegs],'sole_world':[list(p) for p in hostsoles],'sole_evidence':'cropped source feet unknown; inferred continuation of visible lower-calf contour on real V2 front sidewalk','door_contact':'not asserted; casual asymmetric stance, not a measured wall load','preserved':'reviewed upper-body paths and head/hand transforms in world view; Host/Guest world roots, Guest gestures and props; shared camera push-in is separately measured'}
 notes[-1]['s14_camera_binding']={'version':VERSION,'source_affine':[zoom,tx,ty],'physical_principal_offset':list(shift),'canonical_frame':395,'Host_root_world':list(red),'Guest_root_world':list(green),'guest_wrist_evidence':'raw source-frame points converted once through matched intrinsics','native_path_coordinates':'optical-center coordinates; real Blender lens shift supplies final principal point'}
def remote(f,notes):
 t=f-433
 a=ease((t-1)/4)
 # Measured held exposures: poised433–439, pressed440–443, released444–445.
 q=1 if 440<=f<=443 else 0
 floor=m.ground(409,1143,.004);z=m.depth(floor)
 x,y=m.screen(floor);s=.852;H=y-846*s
 wx=186-2*a;wy=618-2*a+2*q
 w=m.cast(wx,wy,z-.017)
 actorcel=m.Cel(f,'Trigger',z)
 actorcel.mark(w,67)
 # The source's free wrist hangs lower and closer to the hip. Its fingers
 # curl back under the cuff, rather than forming the long edge-on hanging
 # silhouette. A fixed181/171 chain is projected through this held view.
 fs=V((91,157,0));fe=V((117,327,0));fw=V((108,481,0))
 fe.z=sqrt(181**2-(fe-fs).length_squared)
 fw.z=fe.z-sqrt(171**2-((fw.x-fe.x)**2+(fw.y-fe.y)**2))
 fe=joint(fs,fw,181,171,fe-fs)
 actor(x,H,s,f,'idle','smug',turn=-.57,tilt=-.137,blink=0,arms=[((-149,211),((wx-x)/s,(wy-H)/s),None,0),(tuple(fe)[:2],tuple(fw)[:2],'grip',pi)],head_scale=(1.16,1.18),head_offset=(28,16),hood_profile='open_fold',hand_scale=.75)
 actorcel.done()
 # The remote is a physical object. The illustrated hand cups it from the camera side.
 right=m.M.to_3x3()@X;up=m.M.to_3x3()@Y;front=m.M.to_3x3()@Z
 size=(z-.017)*m.unit
 center=w-right*size*14+up*size*6
 body=prop(f,'fob',center,center,0,(.035,.031,.039),(31*size,24*size,9*size))
 body.rotation_euler=m.C.rotation_euler.copy()
 body.rotation_euler.rotate_axis('Z',.24)
 mod=body.modifiers.new('moulded edge','BEVEL');mod.width=1.8*size;mod.segments=2
 # A large red raised actuator, not a flat gray key-fob dot. Its cap travels
 # along one physical axis; the pressed thumb is bound to that same top point.
 axis=(up*.6+front*.8).normalized()
 button_base=center+right*size*4+up*size*7+front*size*4.6
 button=button_base+axis*size*(24-4*q)
 cap_base=button-axis*size*4
 prop(f,'button stem',button_base,cap_base,6*size,(.10,.075,.078))
 cap=prop(f,'red shutter button',cap_base,button,9*size,(.70,.006,.018))
 mod=cap.modifiers.new('rounded actuator edge','BEVEL');mod.width=1.5*size;mod.segments=3
 label_center=center+right*size*3-up*size*4+front*size*4.7
 indicator=prop(f,'remote indicator',label_center,label_center,0,(.88,.87,.84),(7*size,2.5*size,.8*size))
 indicator.rotation_euler=m.C.rotation_euler.copy();indicator.rotation_euler.rotate_axis('Z',.24)
 handcel=m.Cel(f,'Thumb',m.depth(button)-size*1.2)
 if q:handcel.mark(button,11)
 push(wx,wy)
 p('M17 15 L-7 22 Q-21 17 -23 7 L-17 0 -9 6 4 1 6 -12 15 -16 19 -4Z',SK,2.1)
 for i in range(3):el(-23+3*i,4+5*i,5.4,3.2,SK,1.7)
 if q:
  bx,by=m.screen(button);dx=bx-wx;dy=by-wy
  p(f'M8 7 Q17 -1 13 -17 Q8 {dy-9} {dx+5} {dy-8} L{dx-7} {dy-8} Q{dx-14} {dy-6} {dx-12} {dy} Q{dx-10} {dy+6} {dx-3} {dy+3} Q{dx+5} {dy-1} -4 -10 L-2 0Z',SK,2.3)
 elif f>=444:
  p('M8 7 Q16 -5 15 -21 L7 -43 Q5 -50 0 -50 Q-6 -51 -7 -45 L-4 -32 2 -18 -2 0Z',SK,2.3)
 else:
  p('M8 7 Q17 -10 11 -25 L4 -37 Q-1 -43 -7 -39 L-8 -31 Q0 -22 2 -12 L-2 0Z',SK,2.3)
 pop()
 handcel.done()
 memo(notes,f,'remote press' if q else 'release red button' if f>=444 else 'hold red button remote',body.name,[button],-axis,'V2 front sidewalk',{'wrist':w,'elbow':m.cast(x-153*s,H+247*s,z),'shoulder':m.cast(x-91*s,H+157*s,z),'foot':floor,'button':button})
 notes[-1]['button_exposure']={'pressed':bool(q),'thumb':'pressed' if q else 'raised_release' if f>=444 else 'poised','cap_pixel':list(m.screen(button)),'radius_px':9,'travel_px':24-4*q}
 notes[-1]['shutter_z']=m.scene.objects['V2 rolling shutter control'].matrix_world.translation.z
 notes[-1]['free_arm_view']={'profile':'host.remote.relaxed_curl.v01','bone_lengths':[181,171],'shoulder_local':list(fs),'elbow_local':list(fe),'wrist_local':list(fw),'hand':'grip, rotated down, scale0.75; active remote hand unchanged'}
def five(f,notes):
 # One shared target in world space. Lead sole and trailing sole transfer load on alternate beats.
 # Source exposures: the impact body is held on 589–591, then 592–594;
 # 595–596 is another held drawing. The burst changes independently of the
 # actor on 594. Keep the real output frame for object IDs and provenance.
 sample=589 if 589<=f<=591 else 592 if 592<=f<=594 else 595 if 595<=f<=596 else f
 t=ease(sample-588);a=ease((sample-591)/7);wind=ease((sample-582)/6)
 recoil=sin(pi*ease((sample-589)/8))
 hit=m.cast(270+34*a,451+8*a+4*recoil,2.726)
 J={};free_view={};active_views={}
 for d,g,home,other in [(1,False,165,247),(-1,True,370,352)]:
  name='Guest' if g else 'Host'
  s=.36;u=ease((sample-590)/6)
  if not g:
   # Front step and pelvis travel together; the loaded rear sole stays put.
   # Then the rear foot advances while the front sole supports the clasp.
   # The 5 px pelvis dip is a knee bend, not a longer shin/thigh.
   front=ease((sample-588)/5);rear=ease((sample-593)/6)
   x=home+39*front+43*rear
   lead=home+39+51*front;heel=home-12+69*rear
   h1=14*sin(pi*front);h2=11*sin(pi*rear)
   floor_y=lead_y=heel_y=707
   dip=key(sample,(588,0),(591,3),(593,5),(596,4),(599,0))
  else:
   front=ease((sample-589)/4);rear=ease((sample-594)/5)
   travel=front
   x=mix(home,other,travel)
   lead=home-39-15*front;heel=home+32-19*rear
   h1=12*sin(pi*front);h2=9*sin(pi*rear)
   floor_y=707+17*travel;lead_y=707+17*front;heel_y=707+17*rear
   dip=3*sin(pi*travel)
  feet=[m.ground(heel,heel_y,.005)+Z*.0053*h2,m.ground(lead,lead_y,.005)+Z*.0053*h1]
  root=m.ground(x,floor_y,.005)
  y=floor_y-825*s+dip
  z=m.depth(root);cel=m.Cel(f,name+' slap',z)
  for toe in feet:cel.mark(toe,23)
  if t>.4:cel.mark(hit,51)
  # Local anatomical axes pivot on the hips. Convert the shared world-space mark to local coordinates.
  lean=-.061*wind*(1-t)+.048*recoil;offset=412
  def local(xx,yy):
   xx=(xx-x)*d/s;yy=(yy-y)/s-offset
   return V((xx*cos(lean)+yy*sin(lean),-xx*sin(lean)+yy*cos(lean)+offset,0))
  ix,iy=m.screen(hit)
  dest=local(ix-d*8,iy+9)
  start=V((100 if g else -72-32*wind,22-39*wind if g else 50-8*wind,0))
  w=start.lerp(dest,t)
  if g:shoulder=V((28,154,0))
  else:
   # Source confirms this is the front/near arm, but the proximal joint at
   # contact is hidden by the burst. Its bounded protracted three-quarter
   # view stays inside the authored torso [-98,82] and returns to the visible
   # settled shoulder. This is anatomical inference, not a measured joint.
   shoulder=V((key(sample,(582,-36),(588,-36),(589,36),(592,6),(595,-18),(599,-36)),
               key(sample,(582,142),(588,142),(589,142),(592,154),(595,160),(599,164)),0))
  # One projected fixed-bone family is used before and after contact. A
  # coplanar181/171 solver forces a horizontal windup elbow or a deep hanging
  # V at the clasp; neither is the source view. The same positive elbow-depth
  # branch supplies foreshortening throughout. Final artwork remains2D.
  progress=2*sat((sample-582)/6)-sat((sample-582)/6)**2
  if sample<=588:
   ep=(353+11*progress,444-4*progress) if g else (140-8*progress,464-4*progress)
   status='visible source elbow/cuff center; uncertainty4px'
  elif not g:
   ep=(key(sample,(589,239),(592,246),(595,247),(598,246),(599,246)),
       key(sample,(589,480),(592,486),(595,488),(598,489),(599,494)))
   status='visible source center589/592/598/599;595–597 inferred along partly visible forearm'
  else:
   # The Guest far elbow is hidden by the Host/grip in the source. Keep the
   # forearm compact next to the shared wrist, behind the front arm/body;
   # this is bounded anatomical inference, not an invented measurement.
   ratio=.30*(1-a)
   projected=w+(shoulder-w)*ratio
   projected.y+=(12+2*a)/s
   ep=None;status='source-occluded Guest far elbow; bounded anatomical inference'
  if ep is not None:projected=local(*ep)
  upper_xy=(projected-shoulder).length;lower_xy=(w-projected).length
  if upper_xy>=181 or lower_xy>=171:
   raise ValueError(('unreachable S23 active-arm view',sample,name,upper_xy,lower_xy))
  projected.z=sqrt(181**2-upper_xy**2)
  target=w.copy();target.z=projected.z-sqrt(171**2-lower_xy**2)
  elbow=joint(shoulder,target,181,171,projected-shoulder)
  if (elbow-projected).length>.001:
   raise ValueError(('S23 active-arm projection mismatch',sample,name,tuple(elbow),tuple(projected)))
  active_views[name]={'profile':'highfive.active.foreshortened.v03','bone_lengths':[181,171],
                      'shoulder_local':list(shoulder),'elbow_local':list(elbow),'wrist_view_local':list(target),
                      'source_elbow_pixel':ep,'evidence':status,'retarget_residual_px':0,
                      'shoulder_view':'far/occluded arm, existing torso attachment' if g else 'near arm; burst-hidden proximal joint uses bounded protracted view, returns to original settled shoulder599',
                      'preserved':'original wrist/palm goals, body/sole roots and exposure sample',
                      'depth':'view construction only; final actor is native drawn2D'}
  def world(q):
   xx=q.x*cos(lean)-(q.y-offset)*sin(lean)
   yy=offset+q.x*sin(lean)+(q.y-offset)*cos(lean)
   return m.cast(x+d*s*xx,y+s*yy,z)
  high=(tuple(elbow)[:2],tuple(w)[:2],('flat' if g else 'open') if t<.86 else None,1.24 if g else .28)
  near,far=high,((117,288),(181-102*a,390),'hang',-.32)
  if g:
   # Measured free-arm exposures. The near arm is on the actor's right in
   # screen space (negative local X after the mirrored view), not under the
   # clasp. Its upper arm is foreshortened in this three-quarter drawing.
   # Reconstruct the depth of a fixed 181/171-unit chain, then solve that
   # chain strictly; only its XY projection is drawn by the native 2D cel.
   # No bone length varies, and no hand is offset away from its forearm.
   ex=key(sample,(582,396),(588,396),(589,414),(592,408),(595,407),(599,397))
   ey=key(sample,(582,482),(588,482),(589,488),(592,497),(595,496),(599,504))
   wx=key(sample,(582,355),(588,355),(589,398),(592,386),(595,388),(599,369))
   wy=key(sample,(582,497),(588,497),(589,513),(592,524),(595,524),(599,540))
   fs=V((-36,164,0));fe=local(ex,ey);fw=local(wx,wy)
   upper=181.;lower=171.
   upper_xy=(fe-fs).length;lower_xy=(fw-fe).length
   if upper_xy>=upper or lower_xy>=lower:
    raise ValueError(('unreachable S23 projected free-arm view',sample,upper_xy,lower_xy))
   fe.z=sqrt(upper*upper-upper_xy*upper_xy)
   fw.z=fe.z-sqrt(lower*lower-lower_xy*lower_xy)
   solved=joint(fs,fw,upper,lower,fe-fs)
   if (solved-fe).length>.001:
    raise ValueError(('S23 free-arm projection mismatch',sample,tuple(solved),tuple(fe)))
   near=(tuple(solved)[:2],tuple(fw)[:2],'soft_down',-.30-lean,1.08)
   far=high
   J['GuestFreeShoulder']=world(fs);J['GuestFreeElbow']=world(solved);J['GuestFreeWrist']=world(fw)
   free_view={'profile':'guest.highfive.near.foreshortened.v01','bone_lengths':[upper,lower],
              'shoulder_local':list(fs),'elbow_local':list(solved),'wrist_local':list(fw),
              'elbow_pixel':[ex,ey],'wrist_pixel':[wx,wy],
              'reference_tolerance_px':5,'depth':'view construction only; final actor is drawn 2D'}
  legs=[]
  for i,ft in enumerate(feet):
   px,py=m.screen(ft);ank=V(((px-x)*d/s,(py-y)/s-42,0))
   knee=joint(V((-28+56*i,410,0)),ank,194,192,V((1,-.1,0)))
   legs.append((tuple(knee)[:2],tuple(ank)[:2]))
   J[name+'Sole'+str(i)]=ft
   J[name+'Knee'+str(i)]=m.cast(x+d*s*knee.x,y+s*knee.y,z)
  previous_viseme=ink.viseme
  ink.viseme='closed'
  sidebody(x,y,s,d,g,.05-.115*recoil,0,near,far,legs,lean,'smug',leg_profile='highfive',near_shoulder=(-36,164) if g else tuple(shoulder)[:2])
  ink.viseme=previous_viseme
  cel.done()
  J[name+'Shoulder']=world(shoulder);J[name+'Elbow']=world(elbow);J[name+'Wrist']=world(w);J[name+'Palm']=hit if t==1 else world(w)
 if t==1:
  # A single camera-facing drawing bridges the two wrists at the shared slap.
  # His fingers wrap around the thumb mound of the other hand.
  cel=m.Cel(f,'Handshake',m.depth(hit)-.019)
  push(*m.screen(hit),-.07+.065*recoil,.37)
  p('M18 21 L-6 -13 Q-9 -29 2 -31 Q15 -32 27 -10 L37 12 28 33Z',BR,4.5)
  p('M-36 12 L-19 -19 -5 -30 Q6 -32 8 -20 L16 -22 Q35 -10 31 5 L12 29 -4 37Z',SK,4.5)
  p('M-37 13 Q-45 4 -34 -6 Q-34 -15 -27 -16 Q-26 -24 -17 -25 Q-11 -36 0 -30 L14 -20 Q19 -12 10 -10 Q14 -1 5 2 Q2 11 -7 10 Q-9 19 -18 16 L-29 11Z',BR,4)
  p('M-18 -24 L10 -10 M-27 -16 L5 2 M-34 -6 L-7 10',None,2.7)
  p('M-38 10 L-3 35 -10 43 -46 20Z',K,3)
  pop();cel.done()
 memo(notes,f,'windup' if f<589 else 'slap' if f==589 else 'settle','opposite palm',[J['HostPalm'],J['GuestPalm']],m.M.to_3x3()@X,'V2 foundation floor',J)
 notes[-1]['actor_exposure']={'pose_sample':sample,'hold':[589,591] if 589<=f<=591 else [592,594] if 592<=f<=594 else [595,596] if 595<=f<=596 else [f,f], 'source':'measured source actor holds; burst and output frame remain independent'}
 notes[-1]['guest_free_arm_view']=free_view
 notes[-1]['active_arm_views']=active_views
def act(f,notes):
 if f<=413:return speaker(f,notes)
 if f<=432:return reverse(f,notes)
 elif f<=445:remote(f,notes)
 elif f<=475:
  # Match the edge crop as the source camera moves across the shutter. The
  # planted soles are inverse-projected to the actual floor, not drawn floating.
  px=key(f,(446,501),(461,529),(475,549));py=key(f,(446,568),(461,573),(475,574))
  p=m.ground(px,py,.003);s=key(f,(446,.193),(461,.204),(475,.204))
  arms=[((-150,239),(-135,210),'grip',-.12),((126,289),(132,432),'hang',0)]
  player(f,'Host',p,s,-.41,'idle','smug',tilt=-.07,arms=arms,breath_scale=0)
  memo(notes,f,'shutter lift','V2 rolling shutter control',[p],Z,'V2 front sidewalk',{})
  notes[-1]['shutter_z']=m.scene.objects['V2 rolling shutter control'].matrix_world.translation.z
 elif f<=531:
  for i in range(2):
   p=V((-1.946-.594*i,5.23,.004))
   if 506<=f<=531:
    from production.environment_s19_camera import ACTOR_ROOTS,VERSION
    if m.scene.get('master_s19_camera_revision')!=VERSION:raise ValueError('S19 fixed roots require their pinned physical camera candidate')
    p=V(ACTOR_ROOTS[i])
   # S19 is one held drawing: the Host has a closed smile, the Guest shows
   # teeth, and neither actor blinks or breathes through the camera move.
   held=506<=f<=531
   player(f,'Guest' if i else 'Host',p,1.74/(m.depth(p)*m.unit*960),-.29 if i else .19,'idle','smile' if i or not held else 'smug',bool(i),blink_override=0 if held else None,breath_scale=0 if held else 1)
 else:five(f,notes)
