import sys,os
sys.path.insert(0,os.getcwd())
import meshink as m
from ink import *
from figure import sleeve,sidebody,palm
import figure,action,ink,bpy,json
from mathutils import Vector as V
action.phon=json.load(open('audio/jaw.json'))
if os.path.isfile('stage/mix5/jaw5.json'):action.phon.update(json.load(open('stage/mix5/jaw5.json')))
def syllable(f):
 # visual closures, spreading and rounded vowels, timed to delivery/line stems
 for a,b,shape in [(12,14,'closed'),(15,20,'ah'),(25,30,'oo'),(32,34,'closed'),(35,39,'ah'),(53,56,'oo'),(57,58,'closed'),(59,64,'ee'),(86,90,'ah'),(91,92,'closed'),(93,97,'ah'),(98,101,'ee'),(102,106,'ah'),(162,165,'ee'),(166,167,'closed'),(168,171,'ah'),(172,175,'ee'),(249,253,'ah'),(254,255,'closed'),(256,260,'ah'),(367,369,'closed'),(370,375,'oo'),(377,381,'oo'),(382,386,'ee'),(391,394,'oo'),(395,398,'ah'),(399,403,'oo'),(404,409,'ah'),(414,418,'oo'),(419,422,'ah'),(423,430,'ee')]:
  if a<=f<=b:return shape
 return ''
def first(f):
 z={1:2.1,2:3.15,3:2.7,4:3.15,5:2.6,6:3.15,8:3.15,9:1.85}[shot]
 cel=m.Cel(f,'Hero',z)
 if 54<=f<=68 or 90<=f<=117:
  left=f<=68;t=f-(54 if left else 86);s=1.126 if left else .942
  q=key(t,(0,0),(5,1),(13,.63),(20,.82),(31,.21))
  arms=[]
  for d in [-1,1]:
   if d==1 and left:arms.append(((122,281),(145,409),'hang',-.062));continue
   e=(d*(142+9*q),228-24*q+9*sin(f*.41))
   w=(d*((144 if left else 168)+15*q),146-43*q+8*sin(f*.41+d*.33))
   arms.append((e,w,'gesture',d*(.30+.16*q)))
  actor(279 if left else 294,438 if left else 459,s,f,'idle','squint' if t<20 else 'doubt',action.say(f),turn=-.31 if left else -.62,tilt=.054*sin(.29*t),blink=action.blink(t,17),arms=arms)
 elif 141<=f<=184:
  actor(264,431,.937+(f-141)*.00212,f,'idle','beam',.14 if f<161 else .57*action.say(f),turn=.04*sin(f*.21),tilt=.028*sin(f*.2),look=key(f,(141,-.6),(151,-.44),(155,.9),(163,0)),blink=action.blink(f,161,176))
 else:action.opening(f)
 cel.done(shot not in (2,4,6,8,9))
def stage(sc,k,start,end,skip=()):
 global shot,notes
 shot=int(k[1:]);notes=[]
 if shot==11:
  from structure import nearest
  sc.frame_set(249);bpy.context.view_layer.update();m.camera(sc)
  knee=nearest('V2 photographed splinter 25',V((1.028,5.846,.722)))[0]
  pos=m.eye.lerp(knee,.38)
  for h in range(249,263):
   sc.camera.location=pos;sc.camera.keyframe_insert('location',frame=h)
 if shot==12 and start<=282:
  from warehouse import aisle
  sc.frame_set(263);bpy.context.view_layer.update();aisle(sc)
 for fr in range(start,end+1):
  if fr in skip:continue
  sc.frame_set(fr);bpy.context.view_layer.update();m.camera(sc)
  ink.viseme=syllable(fr)
  if fr<200:first(fr)
  elif fr<=366:
   from warehouse import work
   work(fr,notes)
  else:
   from pair import act
   act(fr,notes)
 txt=bpy.data.texts.new('Astra.Supports.json');txt.write(json.dumps(notes,indent=1))
 if os.path.isdir('renders'):open('renders/anchors-%04d.json'%start,'w').write(txt.as_string())
 sc.frame_set(start);bpy.context.view_layer.update()
