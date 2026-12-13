"""Two actors, native spatial contacts, the remote, and the braced final slap."""
from structure import *
import action,figure
from figure import sidebody
def anchor(cel,p,r):
 cel.mark(p,r);return p
def player(f,role,foot,scale,angle,pose,mood,g=False,arms=None,gesture=0,word=0,tilt=0):
 x,y=m.screen(foot);H=y-846*scale
 cel=m.Cel(f,role,m.depth(foot))
 for i in [-1,1]:
  sole=m.ground(x+i*83*scale,y,foot.z)
  cel.mark(sole,65*scale)
 actor(x,H,scale,f,pose,mood,word,turn=angle,tilt=tilt,g=g,gesture=gesture,arms=arms,blink=action.blink(f,378,396,438,523))
 return cel.done()
def speaker(f,notes):
 t=f-367
 red=m.ground(419,1018,.006)
 green=m.ground(108,1040,.006)
 ink.viseme=""
 player(f,'Host',red,.636,-.84,'lean','smug',tilt=-.097+.016*sin(.2*t))
 x,y=m.screen(green);s=.691;h=y-823*s
 cel=m.Cel(f,'Guest',m.depth(green))
 z=key(t,(0,0),(8,.11),(15,.42),(22,.82),(29,1),(38,.76),(46,.55))
 r=key(t,(0,0),(10,.31),(17,.52),(27,.91),(37,1),(46,.86))
 near=((-93,277),(mix(-17,71,z),mix(407,229,z)),'hang' if t<9 else 'open',.19+z*1.04)
 far=((109,251),(93+121*r,394-217*r),'hang' if t<16 else 'open',.18+.83*r)
 # The guest rounds OO, spreads EE, closes lips before the /b/ and drops his jaw on house.
 value=action.say(f)
 if t in (0,1,12,18,34):value=.02
 if 3<=t<=7 or 13<=t<=15 or 26<=t<=29:value=.26+.15*value
 if t in (16,17,21,22,23,30,31,32,33,35):value=.52+.38*value
 sidebody(x,h,s,1,True,.126-.211*z,value,near,far,[((-55,599),(-55,781)),((89,607),(86,781))],.036+.048*r,'squint' if t>17 else 'doubt')
 cel.done()
 memo(notes,f,'question','Host',[green,red],-Z,'V2 front sidewalk',{'guest':green,'host':red})
def remote(f,notes):
 t=f-433
 a=ease((t-1)/4);q=action.key(t,(0,0),(4,0),(5,1),(6,1),(9,0))
 floor=m.ground(409,1143,.004);z=m.depth(floor)
 x,y=m.screen(floor);s=.852;H=y-846*s
 wx=166-5*a;wy=610-8*a+3*q
 w=m.cast(wx,wy,z-.017)
 actorcel=m.Cel(f,'Trigger',z)
 actorcel.mark(w,67)
 actor(x,H,s,f,'idle','smug',turn=-.57,tilt=-.137,blink=action.blink(t,5),arms=[((-153,247),((wx-x)/s,(wy-H)/s),None,0),((126,289),(132,432),'hang',0)])
 actorcel.done()
 # The remote is a physical object. The illustrated hand cups it from the camera side.
 right=m.M.to_3x3()@X;up=m.M.to_3x3()@Y;front=m.M.to_3x3()@Z
 size=(z-.017)*m.unit
 center=w-right*size*11+up*size*5
 body=prop(f,'fob',center,center,0,(.018,.017,.022),(26*size,44*size,12*size))
 body.rotation_euler=m.C.rotation_euler.copy()
 mod=body.modifiers.new('moulded edge','BEVEL');mod.width=.17;mod.segments=3
 button=center+up*size*11+front*size*(8.3-q*1.8)
 prop(f,'key',button-front*size*2,button+front*size*2,6.3*size,(.77,.018,.008))
 handcel=m.Cel(f,'Thumb',m.depth(button)-size*2.5)
 push(wx,wy)
 p('M8 13 L-13 17 Q-31 16 -29 5 L-26 -4 -20 1 -8 3 -5 -4 5 -12 10 -9Z',SK,2.1)
 for i in range(3):el(-22,1+5*i,5.7,3.5,SK,1.7)
 push(-q*8,0,-.14*q)
 p('M5 10 Q10 -6 3 -18 Q0 -25 -5 -22 Q-9 -19 -6 -10 L-5 2',SK,2.3);pop();pop()
 handcel.done()
 memo(notes,f,'remote press' if q else 'hold fob',body.name,[button],-front,'V2 front sidewalk',{'wrist':w,'elbow':m.cast(x-153*s,H+247*s,z),'shoulder':m.cast(x-91*s,H+157*s,z),'foot':floor,'button':button})
 notes[-1]['shutter_z']=m.scene.objects['V2 rolling shutter control'].matrix_world.translation.z
def five(f,notes):
 # One shared target in world space. Lead sole and trailing sole transfer load on alternate beats.
 t=ease((f-587)/3);a=ease((f-591)/7);wind=ease((f-582)/5)
 recoil=sin(pi*ease((f-590)/7))
 hit=m.cast(274+20*a,463-18*a-26*sin(pi*t)+6*recoil,2.726)
 J={}
 for d,g,home,other in [(1,False,165,220),(-1,True,370,344)]:
  name='Guest' if g else 'Host'
  s=.36;u=ease((f-590)/6)
  x=mix(home,other,a)
  lead=home+d*39+d*(41 if not g else 15)*ease((f-588)/4)
  heel=home-d*32+d*(50 if not g else 19)*ease((f-594)/5)
  h1=17*sin(pi*ease((f-588)/4));h2=12*sin(pi*ease((f-594)/5))
  feet=[m.ground(heel,707,.005)+Z*.0053*h2,m.ground(lead,707,.005)+Z*.0053*h1]
  root=m.ground(x,707,.005)
  y=707-825*s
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
  start=V((105 if g else -124,216-182*wind if g else 49-49*wind,0))
  w=start.lerp(dest,t)
  shoulder=V((28,154,0)) if g else V((-36,164,0))
  elbow=joint(shoulder,w,181,171,V((-.95*(1-t),1,0)))
  def world(q):
   xx=q.x*cos(lean)-(q.y-offset)*sin(lean)
   yy=offset+q.x*sin(lean)+(q.y-offset)*cos(lean)
   return m.cast(x+d*s*xx,y+s*yy,z)
  high=(tuple(elbow)[:2],tuple(w)[:2],'open' if t<.86 else None,.3*t-.18)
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
 memo(notes,f,'windup' if f<588 else 'swing' if f<590 else 'slap' if f==590 else 'settle','opposite palm',[J['HostPalm'],J['GuestPalm']],m.M.to_3x3()@X,'V2 foundation floor',J)
def act(f,notes):
 if f<=413:return speaker(f,notes)
 if f<=432:
  a=ease((f-414)/14);g=m.ground(288,729,.003);r=m.ground(87,827,.004)
  player(f,'Guest',g,.318,-.45,'shrug' if f>422 else 'ask','squint',True,gesture=.34+a*.24,word=action.say(f),tilt=.127-.143*a)
  player(f,'Host',r,.39,0,'back','back',tilt=-.22)
  memo(notes,f,'reverse angle','sidewalk',[g,r],-Z,'V2 front sidewalk',{})
 elif f<=445:remote(f,notes)
 elif f<=475:
  p=V((.395,-2.043,.003));z=m.depth(p)
  player(f,'Host',p,1.725/(z*m.unit*960),-.41,'idle','smug',tilt=-.07)
  memo(notes,f,'shutter lift','V2 rolling shutter control',[p],Z,'V2 front sidewalk',{})
  notes[-1]['shutter_z']=m.scene.objects['V2 rolling shutter control'].matrix_world.translation.z
 elif f<=531:
  for i in range(2):
   p=V((-1.946-.594*i,5.23,.004))
   player(f,'Guest' if i else 'Host',p,1.74/(m.depth(p)*m.unit*960),-.29 if i else .19,'idle','smile',bool(i))
 else:five(f,notes)
