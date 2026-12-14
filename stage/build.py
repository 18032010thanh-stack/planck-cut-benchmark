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
 # S02 source33..35 holds the same open/teeth exposure. This scoped
 # override keeps the new relaxed lids and all jaw/audio data untouched.
 if 33<=f<=34:return 'ah'
 # visual closures, spreading and rounded vowels, timed to delivery/line stems
 for a,b,shape in [(12,14,'closed'),(15,20,'ah'),(25,30,'oo'),(32,34,'closed'),(35,39,'ah'),(53,56,'ee'),(57,58,'closed'),(59,62,'ah'),(63,68,'closed'),(86,90,'ah'),(91,92,'closed'),(93,97,'ah'),(98,101,'ee'),(102,106,'ah'),(162,165,'ee'),(166,167,'closed'),(168,171,'ah'),(172,175,'ah'),(249,253,'ah'),(254,255,'closed'),(256,260,'ah'),(367,369,'closed'),(370,375,'oo'),(377,381,'oo'),(382,386,'ee'),(391,394,'oo'),(395,398,'ah'),(399,403,'oo'),(404,409,'ah'),(414,418,'oo'),(419,422,'ah'),(423,430,'ee')]:
  if a<=f<=b:return shape
 return ''
def s06(f):
 # Measured source exposures, not an invented interpolation between drawings.
 # A common 2D view zoom fits source89..112 crown, both hands and hem:
 # 299 coordinate observations, RMSE0.907px at540x960. The anatomy guides
 # stay fixed; the hoodie variant extends cloth below the hip, not the spine.
 if not 86<=f<=117:raise ValueError('S06 drawing outside its reference interval')
 cx,cy=246.1489877192774,464.3105175629229
 rate=.0024225396974158642
 saved=ink.viseme
 try:
  if f<=88:
   z=1-rate*(f-86)
   ink.viseme='grin' if f<=87 else 's06_open'
   actor(cx+(284-cx)*z,cy+(453-cy)*z,.951*z,f,'cross','shut' if f==86 else 'squint',.6,
         turn=-.42,tilt=0,blink=1 if f==86 else 0,breath_scale=0,
         head_scale=(1.12,1.035),head_offset=(45.5 if f==86 else 35.5,11),
         torso_profile='s06_cross_first' if f==86 else 's06_cross_hold',hood_profile='open_fold')
   return
  z=1-rate*(f-89)
  # The release is already complete at89. Local arm guides are held until
  # the source changes the cup exposure, rather than eased for four frames.
  arms=[((-153,246),(-218,167),'s06_palm_near',-.08),
        ((139,251),(192,187),'s06_palm_far',-.05)]
  late=f>=113
  if late:
   if f<=114:
    arms=[((-153,246),(-238,188),'s06_cup_near',0),
          ((139,251),(198,208),'s06_cup_far',0)]
   else:
    arms=[((-162,252),(-245,199),'s06_cup_near',-.08),
          ((153,258),(209,229),'s06_cup_far',.20)]
  ink.viseme=('s06_open' if f==89 or 93<=f<=95 else 'flat_closed' if 90<=f<=92 or f>=115
              else 's06_narrow' if late else 's06_teeth')
  actor(cx+(294-cx)*z,cy+(459-cy)*z,.942*z,f,'idle','doubt' if late else 'squint',.6,
        turn=-.35 if late else -.62,tilt=-.08,blink=1 if 104<=f<=105 else 0,
        arms=arms,breath_scale=0,head_offset=(-12,-5) if late else (0,-1.4),
        face_profile='relaxed_threequarter' if late else 'skeptical_threequarter',
        hood_profile='open_fold',torso_profile='s06_hoodie')
 finally:ink.viseme=saved
def first(f):
 z={1:2.1,2:3.15,3:2.7,4:3.15,5:2.6,6:3.15,8:3.15,9:1.85}[shot]
 cel=m.Cel(f,'Hero',z)
 if 86<=f<=117:
  s06(f)
 elif 54<=f<=68:
  s=1.126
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
  from production.environment_s12_debris_contact import prepare_s12_debris_contact
  prepare_s12_debris_contact(sc,'S12')
 for fr in range(start,end+1):
  if fr in skip:continue
  sc.frame_set(fr);bpy.context.view_layer.update();m.camera(sc)
  ink.viseme=syllable(fr)
  if shot==13 and 339<=fr<=340:
   # The source exposes the newly covered near ceiling and no visible actor.
   # Do not invent a hanging cel on the distant beam during this hidden move.
   # Hidden anatomy/contact is deliberately unspecified, not certified by a
   # fabricated world pose. The surrounding338 kneel/341 seated cels stay exact.
   notes.append(dict(frame=fr,action='occluded transition above the beams',
                     scene=sc.name,camera=sc.camera.name,cam_xyz=list(m.eye),
                     target='actor.not_visible',support='NOT_OBSERVED',force=[0,0,0],
                     contact=[],depth=[],joints={},
                     reference_exposure={'id':'DH.EXP.0339-0340',
                      'hold':[[339,340]],'visibility':'NO_VISIBLE_ACTOR_IN_SOURCE',
                      'source_sha256':'edf32e522b2791bbf5b9ebe9f69cda1f0f50ab259db08e43feaff5dbadce7ac4'},
                     hidden_motion='UNSPECIFIED_NO_ANATOMY_OR_CONTACT_APPROVAL'))
   continue
  if fr<200:first(fr)
  elif shot==12:
   from work_contact_views import act
   act(fr,notes)
  elif fr<=366:
   from warehouse import work
   work(fr,notes)
  elif 446<=fr<=475:
   from shutter import act
   act(fr,notes)
  elif 414<=fr<=432:
   from s15_views import act
   act(fr,notes)
  else:
   from pair import act
   act(fr,notes)
 txt=bpy.data.texts.new('Astra.Supports.json');txt.write(json.dumps(notes,indent=1))
 if os.path.isdir('renders'):open('renders/anchors-%04d.json'%start,'w').write(txt.as_string())
 sc.frame_set(start);bpy.context.view_layer.update()
