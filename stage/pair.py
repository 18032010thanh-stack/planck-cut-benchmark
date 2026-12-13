"""Two actors, native spatial contacts, the remote, and the braced final slap."""
from structure import *
import action,figure
from figure import sidebody
def anchor(cel,p,r):
 cel.mark(p,r);return p
def player(f,role,foot,scale,angle,pose,mood,g=False,arms=None,gesture=0,word=0,tilt=0,view_y=1,head_scale=(1,1),head_offset=(0,0),lean=0,legs=None,breath_scale=1):
 x,y=m.screen(foot);H=y-846*scale*view_y
 cel=m.Cel(f,role,m.depth(foot))
 for j,i in enumerate([-1,1]):
  sx=x+i*83*scale;sy=y
  if legs:sx=x+legs[j][1][0]*scale;sy=H+(legs[j][1][1]+42)*scale*view_y
  sole=m.ground(sx,sy,foot.z)
  cel.mark(sole,65*scale)
 push(x,H,0,scale,scale*view_y)
 actor(0,0,1,f,pose,mood,word,turn=angle,tilt=tilt,g=g,gesture=gesture,arms=arms,blink=action.blink(f,378,396,438,523),head_scale=head_scale,head_offset=head_offset,lean=lean,legs=legs,breath_scale=breath_scale)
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
def speaker(f,notes):
 t=f-367
 red=m.ground(419,1018,.006)
 green=m.ground(108,1040,.006)
 guest_viseme=ink.viseme
 ink.viseme=""
 player(f,'Host',red,.636,-.84,'lean','smug',tilt=-.097+.016*sin(.2*t))
 ink.viseme=guest_viseme
 x,y=m.screen(green);s=.691;h=y-823*s
 cel=m.Cel(f,'Guest',m.depth(green))
 z=key(t,(0,0),(8,.11),(15,.42),(22,.82),(29,1),(38,.76),(46,.55))
 r=key(t,(0,0),(10,.31),(17,.52),(27,.91),(37,1),(46,.86))
 # Continuous wrist paths follow the spoken question. Near hand comes up to
 # chest height on "new house", then both palms address the host at the end.
 nw=(key(t,(0,-17),(8,-10),(16,31),(28,64),(37,88),(46,180)),
     key(t,(0,407),(8,386),(16,292),(28,266),(37,243),(46,222)))
 fw=(key(t,(0,93),(10,125),(18,178),(28,183),(38,170),(46,169)),
     key(t,(0,394),(10,354),(18,240),(28,192),(38,183),(46,174)))
 near=((-108,314),nw,'hang' if t<9 else 'palm_up',key(t,(0,.19),(9,.9),(28,1.18),(46,.91)))
 far=((109,251),fw,'hang' if t<16 else 'palm_up',key(t,(0,.18),(16,.63),(28,.85),(46,.91)))
 # The guest rounds OO, spreads EE, closes lips before the /b/ and drops his jaw on house.
 value=action.say(f)
 if t in (0,1,12,18,34):value=.02
 if 3<=t<=7 or 13<=t<=15 or 26<=t<=29:value=.26+.15*value
 if t in (16,17,21,22,23,30,31,32,33,35):value=.52+.38*value
 sidebody(x,h,s,1,True,.126-.211*z,value,near,far,[((-55,617),(-55,781)),((89,625),(86,781))],.036+.048*r,'squint' if t>17 else 'doubt',torso=38)
 cel.done()
 memo(notes,f,'question','Host',[green,red],-Z,'V2 front sidewalk',{'guest':green,'host':red})
def remote(f,notes):
 t=f-433
 a=ease((t-1)/4);q=action.key(t,(0,0),(4,0),(5,1),(6,1),(9,0))
 floor=m.ground(409,1143,.004);z=m.depth(floor)
 x,y=m.screen(floor);s=.852;H=y-846*s
 wx=186-2*a;wy=618-2*a+2*q
 w=m.cast(wx,wy,z-.017)
 actorcel=m.Cel(f,'Trigger',z)
 actorcel.mark(w,67)
 actor(x,H,s,f,'idle','smug',turn=-.57,tilt=-.137,blink=action.blink(t,5),arms=[((-149,211),((wx-x)/s,(wy-H)/s),None,0),((126,289),(132,432),'hang',0)],head_scale=(1.18,1.18))
 actorcel.done()
 # The remote is a physical object. The illustrated hand cups it from the camera side.
 right=m.M.to_3x3()@X;up=m.M.to_3x3()@Y;front=m.M.to_3x3()@Z
 size=(z-.017)*m.unit
 center=w-right*size*14+up*size*10
 body=prop(f,'fob',center,center,0,(.075,.072,.082),(32*size,19*size,8*size))
 body.rotation_euler=m.C.rotation_euler.copy()
 body.rotation_euler.rotate_axis('Z',.24)
 mod=body.modifiers.new('moulded edge','BEVEL');mod.width=1.8*size;mod.segments=2
 button=center+right*size*2+up*size+front*size*(6.3-q*1.8)
 prop(f,'key',button-front*size*2,button+front*size*2,3.8*size,(.28,.28,.30))
 handcel=m.Cel(f,'Thumb',m.depth(button)-size*2.5)
 push(wx,wy)
 p('M17 15 L-7 22 Q-21 17 -23 7 L-17 0 -9 6 4 1 6 -12 15 -16 19 -4Z',SK,2.1)
 for i in range(3):el(-23+3*i,4+5*i,5.4,3.2,SK,1.7)
 push(-q*8,0,-.14*q)
 p('M8 7 Q11 -7 4 -16 Q-4 -23 -12 -20 Q-19 -18 -14 -12 Q-8 -12 -5 -9 L-2 0',SK,2.3);pop();pop()
 handcel.done()
 memo(notes,f,'remote press' if q else 'hold fob',body.name,[button],-front,'V2 front sidewalk',{'wrist':w,'elbow':m.cast(x-153*s,H+247*s,z),'shoulder':m.cast(x-91*s,H+157*s,z),'foot':floor,'button':button})
 notes[-1]['shutter_z']=m.scene.objects['V2 rolling shutter control'].matrix_world.translation.z
def five(f,notes):
 # One shared target in world space. Lead sole and trailing sole transfer load on alternate beats.
 t=ease(f-588);a=ease((f-591)/7);wind=ease((f-582)/6)
 recoil=sin(pi*ease((f-589)/8))
 hit=m.cast(270+34*a,451+8*a+4*recoil,2.726)
 J={}
 for d,g,home,other in [(1,False,165,247),(-1,True,370,352)]:
  name='Guest' if g else 'Host'
  s=.36;u=ease((f-590)/6)
  if not g:
   # Front step and pelvis travel together; the loaded rear sole stays put.
   # Then the rear foot advances while the front sole supports the clasp.
   # The 5 px pelvis dip is a knee bend, not a longer shin/thigh.
   front=ease((f-588)/5);rear=ease((f-593)/6)
   x=home+39*front+43*rear
   lead=home+39+51*front;heel=home-12+69*rear
   h1=14*sin(pi*front);h2=11*sin(pi*rear)
   floor_y=lead_y=heel_y=707
   dip=key(f,(588,0),(591,3),(593,5),(596,4),(599,0))
  else:
   front=ease((f-589)/4);rear=ease((f-594)/5)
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
  shoulder=V((28,154,0)) if g else V((-36,164,0))
  elbow=joint(shoulder,w,181,171,V((-.95*(1-t),1,0)))
  def world(q):
   xx=q.x*cos(lean)-(q.y-offset)*sin(lean)
   yy=offset+q.x*sin(lean)+(q.y-offset)*cos(lean)
   return m.cast(x+d*s*xx,y+s*yy,z)
  high=(tuple(elbow)[:2],tuple(w)[:2],('flat' if g else 'open') if t<.86 else None,1.24 if g else .28)
  near,far=high,((117,288),(181-102*a,390),'hang',-.32)
  if g:near,far=((61,276),(105,422),'hang',.26),high
  legs=[]
  for i,ft in enumerate(feet):
   px,py=m.screen(ft);ank=V(((px-x)*d/s,(py-y)/s-42,0))
   knee=joint(V((-28+56*i,410,0)),ank,194,192,V((1,-.1,0)))
   legs.append((tuple(knee)[:2],tuple(ank)[:2]))
   J[name+'Sole'+str(i)]=ft
   J[name+'Knee'+str(i)]=m.cast(x+d*s*knee.x,y+s*knee.y,z)
  sidebody(x,y,s,d,g,.05-.115*recoil,.05,near,far,legs,lean,'smile')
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
   player(f,'Guest' if i else 'Host',p,1.74/(m.depth(p)*m.unit*960),-.29 if i else .19,'idle','smile',bool(i))
 else:five(f,notes)
