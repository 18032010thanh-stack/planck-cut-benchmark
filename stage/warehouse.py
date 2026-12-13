from structure import *
from figure import kneel
import figure
def jackpot(f,notes):
 q=ease((f-249)/3)
 # A board wedged on the rubble provides a broad and continuous knee stop.
 board=prop(f,'salvaged floorboard',(1.039,5.771,.676),(1.039,5.771,.676),0,(.205,.145,.098),(.78,.39,.054))
 board.rotation_euler.z=-.39
 knee=V((1.04,5.77,.703));toe=knee+V((-.31,-.27,.027))
 sole=V((.31,5.38,.605))
 if f>=252:sole=knee+V((-.24,-.15,.078))
 rest=V((.85,5.12,.648))
 x,y=m.screen(knee);z=m.depth(knee)
 x0=169+64*q;y0=354+69*q
 t=-.27*(1-q);dx=x-(x0+(-31*cos(t)-548*sin(t))*.714);dy=y-(y0+(-31*sin(t)+548*cos(t))*.714)
 # Shot-specific three-quarter overhead drawing, planted on the measured board.
 cel=m.Cel(f,'Kneel',m.depth(rest))
 cel.mark(knee,142);cel.mark(toe,45)
 figure.shadow=lambda *a:None
 push(dx,dy);kneel(f);pop();cel.done()
 a=m.cast(x0+dx,y0+dy,m.depth(rest));h=m.cast(x0+dx,y0+dy+225,m.depth(rest))
 J={'head':a,'hips':h,'weight_knee':knee,'free_sole':sole,'toe':toe}
 for i in (-1,1):
  u=11*(1-ease((f-252)/2))
  w=(i*(89+u),17-u) if f>=252 else ((5,154) if i==-1 else (22,119))
  e=(156*i,169) if f>=252 else ((-112,238) if i==-1 else (167,162))
  for name,xy in [('shoulder',(i*84,150)),('elbow',e),('wrist',w)]:
   J[name+str(i)]=m.cast(x0+dx+xy[0]*.714,y0+dy+xy[1]*.714,m.depth(rest))
 memo(notes,f,'kneel + clasp' if f<252 else 'kneel + temples',board.name,[knee],-Z,'board over splinter 25',J)
def sweep(f,notes,origin,d,base=0):
 p=V(origin);p.z=base
 z=sin((f-263)*1.39)
 # Grip points and brush are collinear in metric space. Bristles meet the support plane.
 tip=p+X*d*(.47+.345*z)-.30*Y
 top=p-X*d*(.27+.13*z)-.29*Y+1.525*Z
 stick=prop(f,'ash handle',tip+Z*.055,top,.021,(.43,.235,.067))
 prop(f,'broom shoe',tip+Z*.105,tip+Z*.105,0,(.145,.075,.04),(.39,.085,.06))
 prop(f,'broom bristles',tip+Z*.045,tip+Z*.045,0,(.25,.18,.11),(.37,.08,.09))
 for j in range(-7,8):
  pt=tip+X*.023*j-.043*Y
  prop(f,'sisal',pt,pt+Z*.078,.005,(.50,.35,.16))
 grip=[top.lerp(tip,.223),top.lerp(tip,.473)]
 if d<0:grip.reverse()
 hip=p+Z*.893-X*d*.046;chest=hip+Z*.492-X*d*.038-Y*.092
 feet=[p-X*.212,p+X*.2+Y*.061]
 world_pose(f,notes,'broom stroke',stick.name,hip,chest,feet,grip,d,'front',.125*d+.04*z,force=X*d*cos(f*1.39),support='floor / swept path')
 notes[-1]['brush']=v(tip)
def pushcar(f,notes):
 big=f<=305
 name='V2 original sourced wreck 0' if big else 'wrecked-sedan'
 root=m.scene.objects[name]
 # Modulate transport between existing states; the far support stays fixed while the leading foot passes.
 if big:
  delta={299:.24,300:.21,301:.16,302:.115,303:.072,304:.021,305:-.052}.get(f,0)
  root.location.y+=delta;root.keyframe_insert('location',frame=f)
  bpy.context.view_layer.update()
  probes=[V((-1.62,4.90+delta,.82)),V((-1.475,4.69+delta,.81))]
 else:
  probes=[V((-1.7,6.97,.84)),V((-1.6,7.13,.86))]
 pts=[nearest(name,p) for p in probes];g=[item[0] for item in pts]
 a=(g[0]+g[1])*.5;direction=(X+Y*.37).normalized()
 ch=a+direction*.545+Z*.32;hip=ch+direction*.32-Z*.405
 p=hip.copy();p.z=0
 u=ease((f-299)/6)
 feet=[p-X*.24+Y*.025,p+X*.32+Y*.145]
 if big:
  feet[0].y=5.27
  feet[1].y=5.47-.235*u;feet[1].z=.084*sin(pi*u)
 world_pose(f,notes,'push '+name,name,hip,ch,feet,g,-1,'side',.27,'press',force=-direction,neck=ch+Z*.244-X*.135)
 notes[-1]['mesh']=[i[1] for i in pts]
def beam(f,notes):
 front=f<343
 name='RESTORED V2 structural concrete beam.'+('002' if front else '003')
 x=-1.195 if front else -1.033
 y=9.10 if front else 14.35
 z=4.80
 # beam front vertical face and leading edge
 g=[nearest(name,V((x+t*.242,y,z)))[0] for t in (-1,1)]
 b=(g[0]+g[1])*.5
 if f in (337,338):
  seat=b+Z*.059-Y*.018
  ch=seat+Z*.475+X*.158
  g=[seat-X*.243-Z*.04,seat+X*.386-Z*.044]
  feet=[seat+V((-.203,-.343,-.661)),seat+V((.277,-.394,-.585))]
  world_pose(f,notes,'straddle beam',name,seat,ch,feet,g,1,'side',.13,'press',name,-Z)
 elif 339<=f<=342:
  # Install underside panel from the second joist.
  name='RESTORED V2 structural concrete beam.003'
  b=V((-1.01,14.20,4.45))
  g=[nearest(name,b+t*.221*X)[0] for t in (-1,1)]
  ch=b-Z*.44;hip=ch-Z*.51+X*.057
  feet=[hip+V((-.34,-.28,-.53)),hip+V((.24,.1,-.766))]
  world_pose(f,notes,'fasten ceiling',name,hip,ch,feet,g,1,'back',-.14,'hook',name,Z)
 else:
  ch=b-Z*(.564+.029*cos(f*2))-Y*.217;hip=ch-Z*.493+X*.075*sin(f)
  feet=[hip+V((-.22,-.08,-.792)),hip+V((.31,-.078,-.432+.1*cos(f)))]
  world_pose(f,notes,'hanging',name,hip,ch,feet,g,1,'back',-.07,'hook',name,-Z)
def work(f,notes):
 if f<263:return jackpot(f,notes)
 if f<271:
  p=(.4,4.59,0) if f<268 else (1.21,5.38,0)
  return sweep(f,notes,p,1 if f<266 else -1)
 if 299<=f<=307:return pushcar(f,notes)
 if 335<=f<=345:return beam(f,notes)
 return montage(f,notes)
