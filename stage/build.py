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
 for a,b,shape in [(12,14,'closed'),(15,20,'ah'),(25,30,'oo'),(32,34,'closed'),(35,39,'ah'),(53,56,'ee'),(57,58,'closed'),(59,62,'ah'),(63,68,'closed'),(86,90,'ah'),(91,92,'closed'),(93,97,'ah'),(98,101,'ee'),(102,106,'ah'),(162,165,'ee'),(166,167,'closed'),(168,171,'ah'),(172,175,'ah'),(249,253,'ah'),(254,255,'closed'),(256,260,'ah'),(367,369,'closed'),(370,375,'oo'),(377,381,'oo'),(382,386,'ee'),(391,394,'oo'),(395,398,'ah'),(399,403,'oo'),(404,409,'ah'),(414,418,'oo'),(419,422,'ah'),(423,430,'ee')]:
  if a<=f<=b:return shape
 return ''
def first(f):
 z={1:2.1,2:3.15,3:2.7,4:3.15,5:2.6,6:3.15,8:3.15,9:1.85}[shot]
 cel=m.Cel(f,'Hero',z)
 if 54<=f<=68 or 90<=f<=117:
  left=f<=68;t=f-(54 if left else 86);s=1.126 if left else .942
  if left:
   # Wrist and elbow tracks measured from the source. Fingers curl into a
   # three-quarter cup; they do not present a five-finger fan to the camera.
   # Held exposure families, including the late lowered, upright palm.
   xx=288 if f<=55 else 301 if f==68 else 279
   yy=456 if f==68 else 453
   wx=-115 if f<=55 else -123 if f==68 else key(f,(56,-151),(67,-148))
   wy=118 if f<=55 else 141 if f==68 else 93
   kind='cup_tucked' if f<=55 else 'cup_upright' if f==68 else 'cup'
   near_elbow=(-190,178) if 56<=f<=67 else (-176,206)
   arms=[(near_elbow,(wx,wy),kind,-.12 if 56<=f<=67 else .02),((122,281),(145,393),'hang',-.062)]
   saved_viseme=ink.viseme
   ink.viseme='grin' if f<=59 or f>=67 else 'half_ah' if f<=63 else 'flat_closed'
   actor(xx,yy,s,f,'idle','squint',action.say(f),turn=-.31,tilt=.075,arms=arms,head_scale=(1,1.065),breath_scale=0,face_profile='skeptical_close',hood_profile='open_fold')
   ink.viseme=saved_viseme
  else:
   # The two visible palms have different foreshortening in the three-quarter
   # view. Raise the wrists after the cross-arm release, then hold the phrase.
   release=ease((t-3)/4);q=key(t,(4,0),(8,1),(20,.91),(31,.78))
   leftw=(-202,167);rightw=(181,185)
   arms=[((-153,246),(mix(-70,leftw[0],release),mix(228,leftw[1],release)),'edge',-.08),
         ((139,251),(mix(65,rightw[0],release),mix(229,rightw[1],release)),'edge',.12)]
   late=f>=113
   if late:
    # The source cuts to curled, oblique cups for the closing exposure.
    # Retarget measured wrists; keep shoulder/elbow and body placement.
    arms=[((-153,246),(-230,176.5),'cup_tucked',0),
          ((139,251),(177,194),'cup_upright',-.08)]
   saved_viseme=ink.viseme
   if 98<=f<=101:ink.viseme='grin'
   actor(294,459-4*ease((t-8)/23),s,f,'idle','squint' if t<23 else 'doubt',action.say(f),turn=-.35 if late else -.62,tilt=-.08,blink=1 if 104<=f<=105 else 0,arms=arms,face_profile='relaxed_threequarter' if late else 'skeptical_threequarter',hood_profile='open_fold',hand_scale=.94 if late else 1)
   ink.viseme=saved_viseme
 elif 141<=f<=184:
  arms=[((-133,285),(-159,430),'hang',.08),((130,292),(151,432),'hang',-.06)]
  # One source-measured camera-plane push-in. The same front drawing holds
  # beneath the fade; source150–184 has open eyes and no head/gaze/breath
  # oscillation. Fit crown, eye centers and garment bounds as one uniform
  # affine track, keeping the reviewed175 body calibration as its anchor.
  zoom=1+.0033204757307629534*(f-175)
  fx,fy=267.1258645924349,480.5743671524155
  xx=fx+(264-fx)*zoom;yy=fy+(432.26988434922816-fy)*zoom
  actor(xx,yy,1.00908*zoom,f,'idle','beam',.14 if f<161 else .57*action.say(f),turn=0,tilt=0,look=0,blink=0,arms=arms,breath_scale=0,face_profile='bright_front',hood_profile='open_fold',hand_scale=1.1)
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
  elif 446<=fr<=475:
   from shutter import act
   act(fr,notes)
  else:
   from pair import act
   act(fr,notes)
 txt=bpy.data.texts.new('Astra.Supports.json');txt.write(json.dumps(notes,indent=1))
 if os.path.isdir('renders'):open('renders/anchors-%04d.json'%start,'w').write(txt.as_string())
 sc.frame_set(start);bpy.context.view_layer.update()
