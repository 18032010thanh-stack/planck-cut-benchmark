"""Native Blender compositor opticals and VSE typography. Images come only from Astra Cycles.
Use an isolated Blender process for each conform. This is also called by the master builder.
"""
import bpy,os,sys,math,json,hashlib,shutil
from pathlib import Path
from frontplan import base
from math import pi,sin
assert os.getenv('GITHUB_ACTIONS')=='true'
def img_path(f,tag=''):
 return Path('src')/(tag+'%04d.png'%f)
def plate(f):
 key=base[f];src=img_path(key,'B')
 return src if src.exists() else Path('plates/%04d.png'%key)
def setup(scene):
 scene.render.resolution_x=1080;scene.render.resolution_y=1920;scene.render.resolution_percentage=100
 scene.render.fps=24;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';scene.render.image_settings.compression=8
 scene.view_settings.view_transform='Standard';scene.render.dither_intensity=.5
 scene.render.engine='CYCLES';scene.cycles.samples=1;scene.cycles.use_denoising=False
def prep():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 s=bpy.context.scene;setup(s)
 s.camera=bpy.data.objects.new('Optical',bpy.data.cameras.new('Gate'));s.collection.objects.link(s.camera)
 s.use_nodes=True;s.render.use_compositing=True
 return s
def exposure(s,f):
 out=Path('clean/%04d.png'%f)
 raw=img_path(f);fg=img_path(f,'C')
 if not fg.exists() and not (359<=f<=367 or 589<=f<=597):
  if out.exists():out.unlink()
  os.link(raw,out);return
 nt=s.node_tree;nt.nodes.clear()
 def node(k):return nt.nodes.new('CompositorNode'+k)
 def read(path):
  im=node('Image');im.image=bpy.data.images.load(str(path.resolve()),check_existing=True)
  return im.outputs[0]
 def connect(q,index,val):
  if hasattr(val,'node'):nt.links.new(val,q.inputs[index])
  else:q.inputs[index].default_value=val
 def mix(a,b,q,over=False):
  n=node('AlphaOver' if over else 'MixRGB')
  for i,v in enumerate([q,a,b]):connect(n,i,v)
  return n.outputs[0]
 def ease(a):a=min(1,max(0,a));return a*a*(3-2*a)
 if fg.exists():
  back=read(plate(f));actor=read(fg)
  if 141<=f<=161:
   back=mix(read(img_path(min(154,f))),back,ease((f-150)/11))
  if 186<=f<=192 or 71<=f<=76:
   blur=node('DBlur');blur.iterations=4;blur.center_x=.5;blur.center_y=.5
   if f>180:blur.zoom=.223*sin(pi*(f-185)/8)
   else:blur.distance=.087*sin(pi*(f-70)/7)
   connect(blur,0,back);back=blur.outputs[0]
  film=mix(back,actor,ease((f-140)/10) if 141<=f<=150 else 1.,True)
 else:film=read(raw)
 if 359<=f<=367:
  power=[.27,.31,.385,.52,.765,.972,1.,.73,.23][f-359]
  film=mix(film,(1.,.99,.985,1.),power)
 if 589<=f<=597:
  u=node('RGBToBW');connect(u,0,film)
  v=node('Math');v.operation='LESS_THAN' if f<=591 else 'GREATER_THAN';connect(v,0,u.outputs[0]);v.inputs[1].default_value=.20
  film=mix(film,v.outputs[0],.985 if f<=594 else .96*(598-f)/4)
 connect(node('Composite'),0,film)
 s.render.filepath=str(out.resolve());bpy.ops.render.render(write_still=True)
 nt.nodes.clear()
 for image in list(bpy.data.images):
  if image.source=='FILE' and not image.users:bpy.data.images.remove(image)
def subtitle(f):
 for a,b,c in [(12,24,'Nah'),(25,40,'too small'),(54,68,'too big'),(86,109,'not my style'),(162,181,"It's perfect"),(201,208,'Oh'),(209,221,'my'),(222,241,'God'),(249,265,'jackpot!'),(367,376,'BRO!'),(377,390,'You said'),(391,413,'you got a new house!'),(414,431,'what IS this?!')]:
  if a<=f<=b:return c
def sequence(frames,folder='clean'):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 sc=bpy.context.scene;setup(sc);sc.render.use_sequencer=True;sc.render.use_compositing=False
 seq=sc.sequence_editor_create().sequences
 path=lambda f:Path(folder)/('%04d.png'%f)
 bg=seq.new_image('Cycles | Integrated',str(path(frames[0]).resolve()),1,1)
 for f in frames[1:]:bg.elements.append(path(f).name)
 bg.frame_final_duration=len(frames)
 sc.frame_start=1;sc.frame_end=len(frames)
 font=[bpy.data.fonts.load(str(Path('fonts/'+n+'.ttf').resolve())) for n in ('Lilita','AstraSubHeavy')]
 for v in font:v.pack()
 def text(start,stop,value,title=False):
  if not value or stop<=start:return
  t=seq.new_effect(value,'TEXT',2 if title else 3,start,frame_end=stop)
  t.text=value;t.font=font[0 if title else 1];t.font_size=65 if title else 48
  t.color=(0,0,0,1) if title else (1,1,1,1)
  t.location=(.5,.831 if title else .333);t.align_x='CENTER';t.align_y='CENTER'
  if title:
   t.use_box=True;t.box_margin=.012;t.box_color=(1.,.985,.009,1)
  else:
   t.use_outline=True;t.outline_width=.104;t.outline_color=(0,0,0,1);t.use_bold=False
  t.blend_type='ALPHA_OVER'
 for title in [True,False]:
  prior=None;start=1
  for j,f in enumerate(frames+[0],1):
   val=("GUY'S DREAM HOUSE:" if f and f not in (364,365) else None) if title else subtitle(f)
   if val!=prior:
    text(start,j,prior,title);prior=val;start=j
 return sc
def bake(frames):
 for p in ['clean','graded']:Path(p).mkdir(exist_ok=True)
 sc=prep()
 for f in frames:exposure(sc,f)
 sc=sequence(frames);sc.render.filepath=str(Path('graded/').resolve())+'/####.png'
 bpy.ops.render.render(animation=True)
 for i,f in reversed(list(enumerate(frames,1))):
  if i!=f:Path('graded/%04d.png'%i).rename('graded/%04d.png'%f)
if __name__=='__main__':bake([int(i) for i in sys.argv[-1].split(',')])
