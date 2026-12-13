"""Reconstruct the two provided Planck-cut films using native Blender meshes.

Run on GitHub Actions: blender -b -t 4 -P production/render.py -- --film
strawberry --frames 0,60,240 --output renders. Frames are zero based.
No image, movie, video-sequencer or footage-derived screen planes are present.
"""
import bpy,bmesh,sys,math,json,time,argparse,hashlib,os
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from common import empty,mat,emission,mesh,cube,light,look_at
from hud import HUD,linear
from fruit_strawberry import build_strawberry,build_macro_environment
from watermelon import build_watermelon
from micro_assets import build_micro,set_material_detail

FALLBACK={
'watermelon':[0,2,4,7,9,12,15,17,20,22,25,29,31,34,38,41,44,47,51,55,58,62,66,70,74,78,81,85,89,93,98,103,110,121,132,135,139,142,146,150,156,163,173,185,197,217,253,307,342],
'strawberry':[0,1,3,5,7,9,12,15,17,20,22,25,28,31,34,37,41,44,48,51,54,58,62,66,70,73,77,81,84,89,94,100,110,121,126,129,132,135,139,144,150,159,169,180,195,219,257,312,333]}
STAGES={
'watermelon':[(0,'A WATERMELON','fruit','#ff6060'),(9,'SMALLER THAN\nA STRAWBERRY','tissue','#ff6060'),(15,'92% WATER','cells','#ff6060'),(21,'SMALLER THAN A SEED','cells','#ff6060'),(30,'GIANT PLANT CELLS','cells','#ffd65a'),(39,'THINNER THAN A HAIR','cells','#ffd65a'),(42,'THE CELL WALL','cells','#ffd65a'),(54,'THE CELL WALL','cell_wall','#ffd65a'),(57,'INSIDE THE WALL','cell_wall','#ffd65a'),(66,'CELLULOSE FIBERS','cellulose','#ffd65a'),(78,'CHAINS OF SUGAR','molecules','#74d6f6'),(81,'SUGAR MOLECULES','molecules','#74d6f6'),(93,'ONE CARBON ATOM','atom','#74d6f6'),(108,'ALMOST EMPTY SPACE','atom','#74d6f6'),(135,'THE NUCLEUS','nucleus','#c0a9ff'),(141,'ONE PROTON','nucleus','#c0a9ff'),(144,'QUARKS AND GLUONS','quarks','#c0a9ff'),(162,'ZOOMING INTO A QUARK','quarks','#c0a9ff'),(195,"NOBODY KNOWS\nWHAT'S DOWN HERE",'unknown','#c0a9ff'),(294,'QUANTUM FOAM?','planck','#78e4ff')],
'strawberry':[(0,'A STRAWBERRY','fruit','#ff6060'),(6,'JUICY FLESH','tissue','#ff6060'),(18,'SMALLER THAN A SEED','cells','#ff6060'),(21,'PLANT CELLS','cells','#ffd65a'),(30,'THINNER THAN A HAIR','cells','#ffd65a'),(33,'THE CELL WALL','cells','#ffd65a'),(45,'INSIDE THE WALL','cell_wall','#ffd65a'),(54,'CELLULOSE FIBERS','cellulose','#ffd65a'),(63,'CHAINS OF SUGAR','molecules','#74d6f6'),(72,'SUGAR MOLECULES','molecules','#74d6f6'),(84,'ONE CARBON ATOM','atom','#74d6f6'),(99,'ALMOST EMPTY SPACE','atom','#74d6f6'),(126,'THE NUCLEUS','nucleus','#c0a9ff'),(132,'ONE PROTON','nucleus','#c0a9ff'),(135,'QUARKS AND GLUONS','quarks','#c0a9ff'),(147,'ZOOMING INTO A QUARK','quarks','#c0a9ff'),(177,"NOBODY KNOWS\nWHAT'S DOWN HERE",'unknown','#c0a9ff'),(294,'QUANTUM FOAM?','planck','#78e4ff')]}

def smooth(x):x=max(0,min(1,x));return x*x*(3-2*x)
def size_text(film,count):
 # Each displayed size changes only after all three orthogonal axes are cut.
 m=(.04 if film=='strawberry' else .32)/2**(int(count)//3)
 if m>=.01:
  v=m*100;return f'{v:.{max(0,2-int(math.floor(math.log10(v))))}f} cm'
 if m>=.001:return f'{m*1e3:.2f} mm'
 if m>=1e-6:
  v=m*1e6;return (f'{v:.0f}' if v>=100 else f'{v:.1f}' if v>=10 else f'{v:.2f}')+' µm'
 if m>=1e-9:
  v=m*1e9;return (f'{v:.0f}' if v>=100 else f'{v:.1f}' if v>=10 else f'{v:.2f}')+' nm'
 if m>=1e-12:
  v=m*1e12;return (f'{v:.0f}' if v>=100 else f'{v:.1f}' if v>=10 else f'{v:.2f}')+' pm'
 if m>=1e-15:
  v=m*1e15;return (f'{v:.0f}' if v>=100 else f'{v:.1f}' if v>=10 else f'{v:.2f}')+' fm'
 exponent=math.floor(math.log10(m));v=m/10**exponent;sup=str(exponent).translate(str.maketrans('-0123456789','⁻⁰¹²³⁴⁵⁶⁷⁸⁹'));return f'{v:.2f} × 10{sup} m'

class Timeline:
 def __init__(self,film):
  self.film=film;self.steps=[];self.labels=[]
  p=ROOT/'timings.json'
  if p.exists():
   data=json.loads(p.read_text());data=data.get(film,{})
   self.steps=data.get('cuts',[]);self.labels=data.get('stage_thresholds',[])
  if not self.steps:
   a=FALLBACK[film]
   last=-1
   for f in range(49*60):
    t=f/60;i=min(int(t),47);v=a[i]+(a[i+1]-a[i])*(t-i);c=min(int(v),a[-1])
    if c!=last:self.steps.append({'frame':f,'count':c});last=c
  self.endcount=333 if film=='strawberry' else 342
  self.final_start=47.9 if film=='strawberry' else 48.133333
 def state(self,frame):
  import bisect
  frames=[x['frame'] for x in self.steps];i=max(0,bisect.bisect_right(frames,frame)-1);c=self.steps[i]['count'];start=self.steps[i]['frame'];end=self.steps[i+1]['frame'] if i+1<len(self.steps) else start+60
  p=max(0,min(1,(frame-start)/max(1,end-start)))
  if frame/60>=48:c=self.endcount;p=1
  if self.film=='strawberry' and frame<2:c=74;p=.72
  stage=STAGES[self.film][0]
  for r in STAGES[self.film]:
   if c>=r[0]:stage=r
  current_label=None
  for row in self.labels:
   if c>=row['count']:current_label=row
  if current_label:
   tag=current_label['asset'];mapping={'water':'cells','seed':'cells','hair':'cells','inside_wall':'cell_wall','chains':'cellulose','proton':'quarks'}
   asset=mapping.get(tag,tag)
   if tag=='cell_wall' and c<(45 if self.film=='strawberry' else 54):asset='cell_wall_early'
   if tag=='nucleus':
    nucleus_start=126 if self.film=='strawberry' else 135
    asset='proton' if c>=nucleus_start+3 else 'nucleus'
   stage=(current_label['count'],current_label['label'],asset,current_label['color'])
  return c,p,stage

class Film:
 def __init__(self,args):
  self.args=args;self.film=args.film;self.timeline=Timeline(args.film);self.sources={};self.slices=[];self.current_key=None;self.camera_fit=json.loads((ROOT/'camera_fit.json').read_text())['camera'] if (ROOT/'camera_fit.json').exists() else None;self.camera_keys=json.loads((ROOT/'camera_keyframes.json').read_text())['frames'] if (ROOT/'camera_keyframes.json').exists() else []
  bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
  s=bpy.context.scene;s.render.engine='BLENDER_EEVEE_NEXT' if args.engine=='eevee' else 'CYCLES';s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=args.resolution_percentage;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8';s.render.image_settings.compression=15;s.render.fps=60;s.render.fps_base=1;s.render.film_transparent=False;s.render.use_file_extension=True;s.render.use_compositing=False;s.render.use_sequencer=False
  s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
  if args.engine=='eevee':
   s.eevee.taa_render_samples=args.samples;s.eevee.use_raytracing=False;s.eevee.use_shadows=True;s.eevee.use_gtao=True
   s.eevee.volumetric_samples=32;s.eevee.volumetric_tile_size='8'
  else:
   s.cycles.samples=args.samples;s.cycles.use_denoising=True;s.cycles.device='CPU';s.cycles.max_bounces=5;s.cycles.volume_bounces=1
  s.world=bpy.data.worlds.new('Planck_World');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.16,.18,.22,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.28
  camd=bpy.data.cameras.new('REFERENCE_CAMERA');self.cam=bpy.data.objects.new('REFERENCE_CAMERA',camd);s.collection.objects.link(self.cam);s.camera=self.cam;camd.lens=57;camd.sensor_width=36;camd.sensor_fit='HORIZONTAL';camd.clip_start=.015;camd.clip_end=150
  self.cam.location=(4.4,-6.6,3.6);look_at(self.cam,(0,0,0))
  self.keylight=light('Key_Softbox',(-3.5,-4.6,6.5),650,(1,.88,.72),4.0)
  self.fill=light('Right_Reflection',(4.7,-1.2,3.4),400,(.78,.9,1),3.0)
  self.rim=light('Rear_Rim',(-2,4,3),800,(.66,.84,1),3)
  self.front=light('Small_Glossy_Reflection',(1,-5,5.2),95,(1,1,1),.65)
  self.environment=build_macro_environment()
  self.bg=self.background()
  self.bokeh=[]
  for i,(x,y,r) in enumerate([(.28,.11,.045),(.56,.04,.04),(.80,.10,.04),(.62,.23,.025)]):self.bokeh.append(self.bokeh_disc(i,x,y,r))
  self.hud=HUD(self.cam);self.knife=self.make_knife();self.beam=self.make_beam();self.retain=empty('RETAINED_HALF');self.discard=empty('DISCARDED_HALF')
 def background(self):
  m=bpy.data.materials.new('BACKGROUND_GRADIENT');m.use_nodes=True;n=m.node_tree.nodes;n.clear();t=n.new('ShaderNodeTexCoord');sep=n.new('ShaderNodeSeparateXYZ');r=n.new('ShaderNodeValToRGB');r.name='GRADIENT';r.color_ramp.elements[0].color=(.004,.001,.01,1);r.color_ramp.elements[1].color=(.003,.024,.065,1);e=n.new('ShaderNodeEmission');out=n.new('ShaderNodeOutputMaterial');l=m.node_tree.links;l.new(t.outputs['Generated'],sep.inputs[0]);l.new(sep.outputs['Y'],r.inputs[0]);l.new(r.outputs[0],e.inputs[0]);l.new(e.outputs[0],out.inputs[0]);o=mesh('INFINITE_BACKGROUND',[(-15,-30,0),(15,-30,0),(15,30,0),(-15,30,0)],[(0,1,2,3)],m,self.cam);o.location=(0,0,-35);self.bg_ramp=r;return o
 def bokeh_disc(self,i,x,y,radius):
  # Smooth radial emission disk is a physical out-of-focus practical-light shape.
  m=bpy.data.materials.new('BOKEH_%d'%i);m.use_nodes=True;n=m.node_tree.nodes;n.clear();tc=n.new('ShaderNodeTexCoord');v=n.new('ShaderNodeVectorMath');v.operation='DISTANCE';v.inputs[1].default_value=(.5,.5,0);r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.37;r.color_ramp.elements[0].color=(.68,.59,.44,1);r.color_ramp.elements[1].position=.5;r.color_ramp.elements[1].color=(.038,.023,.012,1);e=n.new('ShaderNodeEmission');out=n.new('ShaderNodeOutputMaterial');l=m.node_tree.links;l.new(tc.outputs['Generated'],v.inputs[0]);l.new(v.outputs['Value'],r.inputs[0]);l.new(r.outputs[0],e.inputs[0]);l.new(e.outputs[0],out.inputs[0]);o=mesh('BOKEH_%d'%i,[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[(0,1,2,3)],m,self.cam);o.location=((x-.5)*17.4,(.5-y)*30.9,-29);o.scale=(radius*17.4,radius*17.4,1);return o
 def make_knife(self):
  m=mat('BRUSHED_STEEL_KNIFE',(.55,.58,.61,1),.22,.86);n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF');tex=n.new('ShaderNodeTexCoord');mp=n.new('ShaderNodeVectorMath');mp.operation='MULTIPLY';mp.inputs[1].default_value=(2,500,130);no=n.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=6;no.inputs['Detail'].default_value=2;l.new(tex.outputs['Generated'],mp.inputs[0]);l.new(mp.outputs[0],no.inputs[0]);b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.28;b.inputs['Distance'].default_value=.003;l.new(no.outputs['Fac'],b.inputs['Height']);l.new(b.outputs[0],p.inputs['Normal']);o=cube('STEEL_CUTTING_BLADE',(8,.88,.027),material=m,bevel=.012);return o
 def make_beam(self):return cube('LIGHT_CUTTER',(8,.055,.022),material=emission('CYAN_CUTTER',(.55,.88,.87),1.15),bevel=.004)
 def source(self,stage):
  if stage not in self.sources:
   if stage in ('proton','empty','quark_zoom','cell_wall_early'):
    from micro_variants import build_variant
    h=build_variant(stage,self.film)
   else:h=(build_strawberry() if self.film=='strawberry' else build_watermelon()) if stage=='fruit' else build_micro(stage,self.film)
   self.stabilize_surface_coordinates(h)
   bpy.context.view_layer.update()
   for o in h['objects']:o.hide_render=True
   h['root'].hide_render=True;self.sources[stage]=h
  return self.sources[stage]
 def stabilize_surface_coordinates(self,h):
  for ob in h['objects']:
   if ob.type!='MESH' or ob.get('micro_role')=='volume':continue
   for material in ob.data.materials:
    if not material or not material.use_nodes or material.get('STABLE_COORDS'):continue
    ns=material.node_tree.nodes;ls=material.node_tree.links
    for tc in [n for n in ns if n.type=='TEX_COORD']:
     for socket,attribute in [('Generated','source_generated'),('Object','source_object')]:
      links=list(tc.outputs[socket].links)
      if not links:continue
      node=ns.new('ShaderNodeAttribute');node.attribute_name=attribute;node.name=attribute
      for link in links:ls.new(node.outputs['Vector'],link.to_socket)
    material['STABLE_COORDS']=True
 def baked_mesh(self,ob,stage):
  if ob.type=='MESH':m=ob.data.copy()
  else:m=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
  if m.vertices and ob.get('micro_role')!='volume':
   coords=[v.co.copy() for v in m.vertices];lo=Vector(tuple(min(v[i] for v in coords) for i in range(3)));hi=Vector(tuple(max(v[i] for v in coords) for i in range(3)))
   for name,generated in [('source_object',False),('source_generated',True)]:
    a=m.attributes.get(name) or m.attributes.new(name,'FLOAT_VECTOR','POINT')
    values=[]
    for v in coords:values.extend(tuple((v[i]-lo[i])/max(1e-8,hi[i]-lo[i]) for i in range(3)) if generated else tuple(v))
    a.data.foreach_set('vector',values)
  m.transform(ob.matrix_local)
  if stage=='fruit'  and self.film=='strawberry':m.transform(Matrix.Rotation(math.pi/2,4,'Y'))
  return m
 def clip(self,m,axis,pos,keep_negative=True):
  bm=bmesh.new();bm.from_mesh(m)
  if not bm.verts:bm.free();return
  co=Vector((0,0,0));co[axis]=pos;normal=Vector((0,0,0));normal[axis]=1
  bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.00001,plane_co=co,plane_no=normal,clear_outer=keep_negative,clear_inner=not keep_negative)
  edges=[e for e in bm.edges if e.is_boundary and all(abs(v.co[axis]-pos)<.0001 for v in e.verts)]
  if edges:
   fs=bmesh.ops.holes_fill(bm,edges=edges,sides=0).get('faces',[])
   for f in fs:f.material_index=min(1,max(0,len(m.materials)-1));f.smooth=False
  bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free();m.update()
 def delete_slices(self):
  for o in self.slices:
   m=o.data;bpy.data.objects.remove(o,do_unlink=True)
   if m.users==0:bpy.data.meshes.remove(m)
  self.slices=[]
 def prepare(self,stage,count,final=False):
  key=(stage, count if stage in ('fruit','molecules') else (count-1)%3,final)
  if key==self.current_key:return
  self.delete_slices();self.current_key=key;h=self.source(stage)
  molecule_start=72 if self.film=='strawberry' else 81
  stage_reset=stage=='molecules' and count==molecule_start
  previous=0 if stage_reset else max(0,count-1);axis=([1,0,2][previous%3] if stage=='fruit' and self.film=='watermelon' else previous%3)
  keep_negative=(axis!=1) if stage!='fruit' else ((previous<3)!=(axis==(0 if self.film=='watermelon' else 1)))
  originals=[]
  for src in h['objects']:
   m=self.baked_mesh(src,stage)
   if stage=='molecules' and src.get('micro_role','').startswith('atom_'):
    growth=2**max(0,(count-molecule_start-1)//3)
    m.transform(Matrix.Scale(growth,4))
   if stage in ('nucleus','proton','empty') and src.get('micro_role') in ('nucleon','proton','nucleus','particle','single_nucleon','emerging_nucleon'):
    lo=Vector((-1,-1,-1));hi=Vector((1,1,1))
    for ax in range(previous%3):
     if ax==1:lo[ax]=0
     else:hi[ax]=0
    middle=(hi[axis]+lo[axis])/2
    if keep_negative:hi[axis]=middle
    else:lo[axis]=middle
    sz=min(hi-lo)/2;ctr=(lo+hi)/2
    m.transform(Matrix.Translation(ctr)@Matrix.Scale(sz,4))
   if stage=='fruit':
    # Successive planes move toward the center after the first octant.
    for k in range(min(previous,8)):
     if not m.vertices:break
     ax=[1,0,2][k%3] if self.film=='watermelon' else k%3
     # Body is the geometric authority for identical planes across seed meshes.
     bnd=self.fruit_planes[k];self.clip(m,ax,bnd,(k<3)!=(ax==(0 if self.film=='watermelon' else 1)))
   else:
    for ax in range(0 if final else previous%3):self.clip(m,ax,0,ax!=1)
   originals.append((src,m))
  points=[v.co.copy() for src,m in originals for v in m.vertices]
  if stage!='fruit':
   lowbox=[-1.,-1.,-1.];highbox=[1.,1.,1.]
   if not final:
    for ax in range(previous%3):
     if ax==1:lowbox[ax]=0.
     else:highbox[ax]=0.
   points=[Vector(lowbox),Vector(highbox)]
  if not points:raise RuntimeError('Empty retained geometry for '+str(key))
  low=Vector(tuple(min(v[i] for v in points) for i in range(3)));high=Vector(tuple(max(v[i] for v in points) for i in range(3)));center=(low+high)*.5
  scale=2.0/max(high-low) if stage=='fruit' else (1.0 if final else 2**((previous%3)/3))
  # Keep macro fruit compact initially; cubes occupy more of the portrait.
  if stage=='fruit' and previous==0:scale=1.0
  cut=(low[axis]+high[axis])*.5
  self.axis=axis;self.separation_sign=1 if keep_negative else -1;self.half_size=(high[axis]-low[axis])*scale*.25;self.source_scale=scale;self.base_center=center
  iswhole=(count==0 or final or stage_reset)
  cage_material=None
  for src,m in originals:
   if src.get('micro_role')=='wireframe':
    cage_material=m.materials[0] if m.materials else None;bpy.data.meshes.remove(m);continue
   halves=[(self.retain,keep_negative),(self.discard,not keep_negative)] if not iswhole else [(self.retain,keep_negative)]
   for parent,negative in halves:
    part=m.copy()
    if not iswhole:self.clip(part,axis,cut,negative)
    if not part.vertices:bpy.data.meshes.remove(part);continue
    part.transform(Matrix.Translation(-center));part.transform(Matrix.Diagonal((scale,scale,scale,1)))
    o=bpy.data.objects.new(src.name+('_keep' if negative else '_remove'),part);bpy.context.collection.objects.link(o);o.parent=parent;self.slices.append(o)
    for mod in src.modifiers:
     if mod.type=='BEVEL':
      md=o.modifiers.new(mod.name,'BEVEL');md.width=mod.width*scale;md.segments=mod.segments
   bpy.data.meshes.remove(m)
  if cage_material:
   for parent,negative in ([(self.retain,keep_negative)] if iswhole else [(self.retain,keep_negative),(self.discard,not keep_negative)]):
    lo=low.copy();hi=high.copy()
    if not iswhole:
     if negative:hi[axis]=cut
     else:lo[axis]=cut
    lo=(lo-center)*scale;hi=(hi-center)*scale
    self.slices.append(self.make_cage(lo,hi,cage_material,parent))
  self.iswhole=iswhole
 def make_cage(self,lo,hi,material,parent):
  import itertools
  corners=[Vector(q) for q in itertools.product(*[(lo[i],hi[i]) for i in range(3)])];verts=[];faces=[]
  for ai,a in enumerate(corners):
   for bi,b in enumerate(corners):
    if bi<=ai or sum(abs(a[i]-b[i])>.0001 for i in range(3))!=1:continue
    axis=(b-a).normalized();ref=Vector((0,0,1)) if abs(axis.z)<.9 else Vector((0,1,0));u=axis.cross(ref).normalized()*.0026;v=axis.cross(u).normalized()*.0026;start=len(verts)
    for point in (a,b):
     for j in range(6):verts.append(tuple(point+u*math.cos(j*math.tau/6)+v*math.sin(j*math.tau/6)))
    for j in range(6):faces.append((start+j,start+(j+1)%6,start+6+(j+1)%6,start+6+j))
  return mesh('CUT_VOLUME_OUTLINE',verts,faces,material,parent)
 def init_fruit_planes(self):
  h=self.source('fruit');body=h['body'];m=self.baked_mesh(body,'fruit');self.fruit_planes=[]
  for k in range(8):
   ax=[1,0,2][k%3] if self.film=='watermelon' else k%3;v=[p.co[ax] for p in m.vertices];p=(min(v)+max(v))*.5;self.fruit_planes.append(p);self.clip(m,ax,p,(k<3)!=(ax==(0 if self.film=='watermelon' else 1)))
  bpy.data.meshes.remove(m)
 def update(self,frame):
  t=frame/60;count,phase,entry=self.timeline.state(frame);threshold,label,stage,col=entry;final=t>=self.timeline.final_start
  if self.film=='strawberry' and frame<2:stage='molecules';label='SUGAR MOLECULES';col='#74d6f6';phase=.7
  if final:stage='planck'
  self.prepare(stage,count,final)
  if stage in ('cells','cell_wall','cellulose'):
   h=self.sources[stage]
   if stage=='cells':
    equivalent=count-(9 if self.film=='watermelon' else 0)
    detail=max(1.4,min(35,16*2**(-(equivalent-15)/3)))
   elif stage=='cell_wall':detail=max(3.0,12*2**(-(count-(45 if self.film=='strawberry' else 54))/3))
   else:detail=max(1.2,6*2**(-(count-(54 if self.film=='strawberry' else 63))/6))
   set_material_detail(h,detail)
  macro=stage=='fruit' or (stage in ('tissue','cells') and t<(9.4 if self.film=='strawberry' else 11.0))
  for o in self.environment:o.hide_render=not macro
  for o in self.bokeh:o.hide_render=not macro
  self.keylight.data.energy=650 if macro else 520;self.fill.data.energy=400 if macro else 500
  self.rim.data.energy=400 if macro else 700
  shift=0 if self.film=='watermelon' else -1.6
  def linrgb(c):return tuple(linear(x/255) for x in c)+(1,)
  if macro:
   top=(59,40,26) if t<.7 else (151,107,69);bottom=(151,107,69)
  elif t<18.5+shift:top=(174,182,189);bottom=(123,141,156)
  elif t<20+shift:
   k=smooth((t-18.5-shift)/1.5);top=tuple((1-k)*a+k*b for a,b in zip((174,182,189),(0,61,77)));bottom=tuple((1-k)*a+k*b for a,b in zip((123,141,156),(0,13,25)))
  elif t<26+shift:top=(0,61,77);bottom=(0,13,25)
  elif t<33+shift:top=(0,24,55);bottom=(0,0,6)
  elif t<43+shift:top=(31,9,42);bottom=(0,0,2)
  elif not final:top=(10,4,19);bottom=(0,0,0)
  else:top=(19,8,31);bottom=(0,0,0)
  if self.film=='strawberry' and frame<2:top=(0,24,55);bottom=(0,0,6)
  self.bg_ramp.color_ramp.elements[0].color=linrgb(bottom);self.bg_ramp.color_ramp.elements[1].color=linrgb(top)
  # Cameras recovered from the reference's actual cube edges.
  if self.camera_keys:
   ct=t+(1.6 if self.film=='strawberry' else 0)
   if self.film=='strawberry' and frame<2:ct=26.95
   ks=[(r['time_s'],r['camera']) for r in self.camera_keys]
   if self.camera_fit:ks.append((50,self.camera_fit))
   before=ks[0];after=ks[-1]
   for pair in ks:
    if pair[0]<=ct:before=pair
    if pair[0]>=ct:after=pair;break
   u=max(0,min(1,(ct-before[0])/max(.001,after[0]-before[0])))
   ca,cb=before[1],after[1]
   self.cam.location=tuple((1-u)*a+u*b for a,b in zip(ca['location'],cb['location']))
   self.cam.rotation_euler=tuple((1-u)*a+u*b for a,b in zip(ca['rotation_euler_xyz_radians'],cb['rotation_euler_xyz_radians']))
   self.cam.data.lens=(1-u)*ca['focal_length_mm']+u*cb['focal_length_mm']
  if stage=='fruit':
   u=smooth(t/2.7);angle=math.radians(58+8*u);distance=10-3.8*u;elevation=math.radians(29)
   self.cam.location=(distance*math.cos(elevation)*math.sin(angle),-distance*math.cos(elevation)*math.cos(angle),distance*math.sin(elevation));self.cam.data.lens=85;look_at(self.cam,(0,0,-.135))
  for root in [self.retain,self.discard]:root.location=(0,0,0);root.rotation_euler=(0,0,0);root.scale=(1,1,1)
  progress=smooth(phase/.66)
  if not self.iswhole:
   zoom=1+(2**(1/3)-1)*progress
   self.retain.scale=(zoom,)*3;self.discard.scale=(zoom,)*3
   self.retain.location[self.axis]=self.separation_sign*self.half_size*zoom*progress
   self.discard.location[self.axis]=self.separation_sign*(self.half_size*zoom*progress+(1.35+1.25*phase)*progress)
   self.discard.location.z+=.55*progress if self.axis==2 else -.28*progress
   self.discard.rotation_euler[(self.axis+1)%3]=self.separation_sign*.19*progress
  # Position the whole cut system above the tabletop without contact float.
  if macro:
   verts=[o.matrix_local@v.co for o in self.slices if o.parent==self.retain for v in o.data.vertices]
   if verts:
    zmin=min(v.z for v in verts)*self.retain.scale.z+self.retain.location.z;dz=-1.074-zmin
    self.retain.location.z+=dz;self.discard.location.z+=dz
  usebeam=stage in ('molecules','atom','empty','nucleus','proton','quarks','quark_zoom','unknown','planck')
  self.knife.hide_render=usebeam or final;self.beam.hide_render=not usebeam or final
  cutter=self.beam if usebeam else self.knife
  # Local blade Z is the slicing normal. Local Y follows the sweep direction.
  cutaxis=[1,0,2][count%3] if stage=='fruit' and self.film=='watermelon' else count%3;norm=Vector((0,0,0));norm[cutaxis]=1;sweep=Vector((0,0,0));sweep[(cutaxis+1)%3]=1;long=sweep.cross(norm)
  cutter.rotation_euler=Matrix((long,sweep,norm)).transposed().to_4x4().to_euler()
  sweep_phase=max(0,min(1,(phase-.12)/.88)) if count else phase
  sweep_pos=3.4-7.7*sweep_phase;cutter.location=sweep*sweep_pos+self.retain.location
  if phase<.08 and count:cutter.hide_render=True
  if final:
   self.retain.location=(0,0,0);self.retain.rotation_euler=(0,0,0);self.retain.scale=(1,1,1)
   if self.camera_fit:
    self.cam.location=self.camera_fit['location'];self.cam.rotation_euler=self.camera_fit['rotation_euler_xyz_radians'];self.cam.data.lens=self.camera_fit['focal_length_mm']
  bw=35*self.cam.data.sensor_width/self.cam.data.lens;self.bg.scale=(bw/30,bw*1920/1080/60,1)
  self.hud.update(t,count,label,size_text(self.film,count),col,self.film,self.timeline.final_start)
  bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
  return {'frame':frame,'time':t,'count':count,'phase':phase,'label':label,'stage':stage,'objects':len(self.slices)}

def main():
 argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
 ap=argparse.ArgumentParser();ap.add_argument('--film',required=True,choices=['strawberry','watermelon']);ap.add_argument('--frames',default='');ap.add_argument('--start',type=int,default=0);ap.add_argument('--end',type=int,default=0);ap.add_argument('--output',default='renders');ap.add_argument('--engine',default='eevee');ap.add_argument('--samples',type=int,default=24);ap.add_argument('--resolution-percentage',type=int,default=100);ap.add_argument('--validate-only',action='store_true');ap.add_argument('--save-blend',action='store_true');a=ap.parse_args(argv)
 frames=[int(x) for x in a.frames.split(',') if x.strip()] if a.frames else list(range(a.start,a.end+1))
 out=Path(a.output);out.mkdir(parents=True,exist_ok=True);film=Film(a);film.init_fruit_planes();receipt={'film':a.film,'engine':a.engine,'samples':a.samples,'blender':bpy.app.version_string,'native_geometry':True,'reference_raster_playback':False,'frames':[]};begin=time.time()
 for f in frames:
  ts=time.time();state=film.update(f);file=out/f'frame_{f:06d}.png';bpy.context.scene.render.filepath=str(file)
  if not a.validate_only:bpy.ops.render.render(write_still=True)
  state['seconds']=round(time.time()-ts,3);state['vertices']=sum(len(o.data.vertices) for o in film.slices);receipt['frames'].append(state);print('FRAME_RECEIPT '+json.dumps(state),flush=True)
  if a.save_blend and f==frames[0]:bpy.ops.wm.save_as_mainfile(filepath=str(out/f'{a.film}_native_scene.blend'))
 receipt['total_seconds']=round(time.time()-begin,3);(out/'native_render_receipt.json').write_text(json.dumps(receipt,indent=2))
 print('RENDER_COMPLETE '+json.dumps({'frames':len(frames),'seconds':receipt['total_seconds'],'validation_only':a.validate_only}),flush=True)
if __name__=='__main__':main()
