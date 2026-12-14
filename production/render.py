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
from fruit_strawberry import build_strawberry
from environment import build_macro_environment,update_macro_focus
from watermelon import build_watermelon
from micro_assets import build_micro,set_material_detail,set_flesh_progress,set_fiber_material_detail,set_volume_time,set_carbon_transition,set_early_wall_pores
from particle_batching import merge_atom_meshes
from background_controls import SOFT_LIGHTS,update_soft_lights,transition_colors
from knife_asset import build_knife,fit_blade_screen_scale
from steel_knife_controller import SteelKnifeController
from late_beam_controller import LateBeamController
from late_z_departure import apply_late_z_departure
from cell_reflections import apply_cell_reflections
from cut_surface_reflections import apply_cut_surface_reflections
from fragment_pose_controller import apply_fragment_pose
from calibrated_camera_gauge import preserve_measured_projection
from fragment_visibility_controller import apply_fragment_visibility,fragment_history_deadline
from fiber_cage_visibility import apply_fiber_cage_visibility
from fiber_field import attach_fiber_domain, field_progress, attach_wall_domain
from cellulose_departure import apply_first_cellulose_departure
from molecular_beam_fit import apply_measured_molecular_beam
from molecular_reprojection import apply_molecular_camera,apply_upper_molecular_fragment
from molecular_native_evidence import tag_particle,update_pure_molecule_sizes,coverage_scale,project_molecular_particles
from molecular_fragment_alignment import align_observed_molecular_fragment
from proton_field import start_count as proton_field_start,clone_quark_domain,set_terminal_progress,set_quark_progress
from strawberry_departure import apply_strawberry_departure
from strawberry_cell_geometry import uses_fruit_geometry,append_cell_cut_planes,apply_cell_domain_handoff,floor_achene_weight,carry_floor_achene
OBSERVED_CUT_SIGNS=json.loads((ROOT/'cut_signs.json').read_text())['films']

FALLBACK={
'watermelon':[0,2,4,7,9,12,15,17,20,22,25,29,31,34,38,41,44,47,51,55,58,62,66,70,74,78,81,85,89,93,98,103,110,121,132,135,139,142,146,150,156,163,173,185,197,217,253,307,342],
'strawberry':[0,1,3,5,7,9,12,15,17,20,22,25,28,31,34,37,41,44,48,51,54,58,62,66,70,73,77,81,84,89,94,100,110,121,126,129,132,135,139,144,150,159,169,180,195,219,257,312,333]}
STAGES={
'watermelon':[(0,'A WATERMELON','fruit','#ff6060'),(9,'SMALLER THAN\nA STRAWBERRY','tissue','#ff6060'),(15,'92% WATER','cells','#ff6060'),(21,'SMALLER THAN A SEED','cells','#ff6060'),(30,'GIANT PLANT CELLS','cells','#ffd65a'),(39,'THINNER THAN A HAIR','cells','#ffd65a'),(42,'THE CELL WALL','cells','#ffd65a'),(54,'THE CELL WALL','cell_wall','#ffd65a'),(57,'INSIDE THE WALL','cell_wall','#ffd65a'),(66,'CELLULOSE FIBERS','cellulose','#ffd65a'),(78,'CHAINS OF SUGAR','molecules','#74d6f6'),(81,'SUGAR MOLECULES','molecules','#74d6f6'),(93,'ONE CARBON ATOM','atom','#74d6f6'),(108,'ALMOST EMPTY SPACE','atom','#74d6f6'),(135,'THE NUCLEUS','nucleus','#c0a9ff'),(141,'ONE PROTON','nucleus','#c0a9ff'),(144,'QUARKS AND GLUONS','quarks','#c0a9ff'),(162,'ZOOMING INTO A QUARK','quarks','#c0a9ff'),(195,"NOBODY KNOWS\nWHAT'S DOWN HERE",'unknown','#c0a9ff'),(294,'QUANTUM FOAM?','planck','#78e4ff')],
'strawberry':[(0,'A STRAWBERRY','fruit','#ff6060'),(6,'JUICY FLESH','tissue','#ff6060'),(18,'SMALLER THAN A SEED','cells','#ff6060'),(21,'PLANT CELLS','cells','#ffd65a'),(30,'THINNER THAN A HAIR','cells','#ffd65a'),(33,'THE CELL WALL','cells','#ffd65a'),(45,'INSIDE THE WALL','cell_wall','#ffd65a'),(54,'CELLULOSE FIBERS','cellulose','#ffd65a'),(63,'CHAINS OF SUGAR','molecules','#74d6f6'),(72,'SUGAR MOLECULES','molecules','#74d6f6'),(84,'ONE CARBON ATOM','atom','#74d6f6'),(99,'ALMOST EMPTY SPACE','atom','#74d6f6'),(126,'THE NUCLEUS','nucleus','#c0a9ff'),(132,'ONE PROTON','nucleus','#c0a9ff'),(135,'QUARKS AND GLUONS','quarks','#c0a9ff'),(147,'ZOOMING INTO A QUARK','quarks','#c0a9ff'),(177,"NOBODY KNOWS\nWHAT'S DOWN HERE",'unknown','#c0a9ff'),(294,'QUANTUM FOAM?','planck','#78e4ff')]}

def smooth(x):x=max(0,min(1,x));return x*x*(3-2*x)
def fruit_keep_negative(film,index,axis):
 # Use the directly observed source side for this particular fruit cut.
 observed=OBSERVED_CUT_SIGNS.get(film,{}).get({0:'x',1:'y',2:'z'}[axis],{}).get(str(index+1))
 if observed is not None:return bool(observed)
 # The watermelon initially leaves rind facing the camera; the strawberry
 # exposes flesh. Both subsequently retain the inner octant of the fruit.
 if film=='strawberry' and index==8:return True
 first=(axis!=1) if film=='strawberry' else (axis!=0)
 return first if index<3 else not first
def micro_keep_negative(film,stage,count,axis):
 # Source S73 / W82 molecular cubes retain the negative Y side; W55's
 # cell-wall cut retains positive Y. Keep these observed stages separate.
 molecular_start=72 if film=='strawberry' else 81
 owner_cut=((max(1,int(count))-1)//3)*3+{1:1,0:2,2:3}[axis]
 observed=OBSERVED_CUT_SIGNS.get(film,{}).get({0:'x',1:'y',2:'z'}[axis],{}).get(str(owner_cut))
 if observed is not None:return bool(observed)
 if stage=='cell_wall_early':
  canonical=count-(9 if film=='watermelon' else 0)
  if axis==1:
   y_cut=((max(1,canonical)-1)//3)*3+1
   if y_cut in (34,37,40):return True
   if y_cut==43:return False
  if axis==2 and canonical in (36,39,42):return False
 if film=='strawberry' and stage in ('tissue','cells') and axis==0 and ((count-1)//3)*3+2==8:return False
 if film=='watermelon' and stage in ('tissue','cells') and axis==0 and ((count-1)//3)*3+2==20:return False
 if axis==2 and count in ({78,81,84,216,219} if film=='strawberry' else {87,90,93}):return False
 if stage in ('molecules','atom','empty') or (stage=='chains_transition' and count>=molecular_start):return True
 if axis==1 and stage in ('tissue','cells'):
  y_cut=((max(1,count)-1)//3)*3+1
  observed=({7:True,10:False,25:False} if film=='strawberry' else {10:False,13:True,31:True})
  if y_cut in observed:return observed[y_cut]
 return axis!=1
def molecular_domain_transform(film,count):
 # Preserve the selected material octant through complete molecular cycles.
 # The count72/81 field is the canonical unit field for the following Y cut.
 start=72 if film=='strawberry' else 81
 cycles=max(0,(int(count)-start-1)//3)
 offset=Vector((0.,0.,0.));growth=1.
 for cycle in range(cycles):
  owner=start+cycle*3
  signs=Vector(tuple(-1. if micro_keep_negative(film,'molecules',owner+{0:2,1:1,2:3}[axis],axis) else 1. for axis in range(3)))
  offset=offset*2-signs;growth*=2
 return growth,offset

def cell_material_domain(film,previous):
 # Source-aligned field after S9/W18: late fruit and first cell cube share
 # the identical region. Extend it through actual retained XYZ halves.
 offset=9 if film=='watermelon' else 0;cycle=(previous-offset)//3
 if cycle<0:
  extent=2.0**(4-cycle);return extent,Vector((0,1-extent,0))
 origin=Vector((2.,-3.,0.));extent=2.
 if cycle<3:
  for c in range(2,cycle-1,-1):
   parent_extent=extent*2
   for axis,ordinal in ((1,1),(0,2),(2,3)):
    if not micro_keep_negative(film,'cells',offset+3*c+ordinal,axis):origin[axis]-=parent_extent*.5
   extent=parent_extent
 else:
  for c in range(3,cycle):
   for axis,ordinal in ((1,1),(0,2),(2,3)):
    if not micro_keep_negative(film,'cells',offset+3*c+ordinal,axis):origin[axis]+=extent*.5
   extent*=.5
 return extent,origin
def molecular_motion_phase(film,count,phase):
 # Begin the advance at the observed fiber-to-molecule Z cut as well.
 start,stop=(69,84) if film=='strawberry' else (78,93)
 if start-1<=count<stop+1:
  display=count+phase
  offset=.332*smooth(display-(start-1))*(1-smooth(display-stop))
  q=display+offset
  # The source starts each new cut on its displayed counter frame. The
  # transform is already advanced at that first frame, and continues growing
  # past phase1 before the next cut: topology and zoom are separate clocks.
  return count,q-count,True
 return count,phase,False
def molecular_zoom(phase):
 return 2**((phase+.069184880551*math.sin(math.pi*phase)**2+.040277914047*math.sin(2*math.pi*phase))/3)
def history_handoff_zoom(film,count):
 # Freeze a departing fragment at the zoom it reached when the next counter
 # began. Molecular motion continues past phase1 because its transform clock
 # leads the displayed topology; the ordinary cube zoom would shrink it.
 _,boundary_phase,molecular=molecular_motion_phase(film,int(count)+1,0.0)
 return molecular_zoom(1.0+boundary_phase) if molecular else 2**(1/3)
def departing_distance(stage,axis,age):
 if stage=='fruit':return 1.35+1.25*age+.65*max(0,age-1)**2
 return .20+(.40 if axis==2 else .75)*age
def departing_tilt(stage,axis):
 return .19 if stage=='fruit' else (0.0 if axis==2 else .28)
def departing_lift(stage,axis,sign=1):
 return .55*sign if axis==2 else (-.28 if stage=='fruit' else -.02)
def round_particle(ob):
 role=ob.get('micro_role','')
 return role.startswith('atom_') or role in ('nucleon','single_nucleon','emerging_nucleon')
def size_text(film,count):
 # Each displayed size changes only after all three orthogonal axes are cut.
 m=(.04 if film=='strawberry' else .32)/2**(int(count)//3)
 # This tie is rounded differently in the two supplied reference films.
 if film=='watermelon' and int(count)//3==10:return '313 µm'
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
  # Reference: last detached upper cube is visible through S2847/W2861,
  # then only the retained full cube remains. HUD persists independently
  # through S2873/W2887. Do not use the HUD clock to keep a fragment alive.
  self.final_geometry_frame=2848 if film=='strawberry' else 2862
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
    asset='proton' if c>=nucleus_start+1 else 'nucleus'
   stage=(current_label['count'],current_label['label'],asset,current_label['color'])
  return c,p,stage

class Film:
 def __init__(self,args):
  self.args=args;self.film=args.film;self.timeline=Timeline(args.film);self.sources={};self.slices=[];self.current_key=None;self.camera_fit=json.loads((ROOT/'camera_fit.json').read_text())['camera'] if (ROOT/'camera_fit.json').exists() else None;self.camera_keys=json.loads((ROOT/'camera_keyframes.json').read_text())['frames'] if (ROOT/'camera_keyframes.json').exists() else []
  if self.film=='strawberry' and (ROOT/'camera_strawberry.json').exists():
   strawberry_cameras=json.loads((ROOT/'camera_strawberry.json').read_text())
   self.camera_keys=[strawberry_cameras.get('fallback_camera',self.camera_keys[0])]+strawberry_cameras['frames']
  self.camera_keys.sort(key=lambda row:row['time_s'])
  self.final_camera_keys=json.loads((ROOT/'final_camera_keys.json').read_text())['frames'] if (ROOT/'final_camera_keys.json').exists() else []
  bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
  s=bpy.context.scene;s.render.engine='BLENDER_EEVEE_NEXT' if args.engine=='eevee' else 'CYCLES';s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=args.resolution_percentage;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8';s.render.image_settings.compression=15;s.render.fps=60;s.render.fps_base=1;s.render.film_transparent=False;s.render.use_file_extension=True;s.render.use_compositing=False;s.render.use_sequencer=False
  s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
  if args.engine=='eevee':
   s.eevee.taa_render_samples=args.samples;s.eevee.use_raytracing=False;s.eevee.use_shadows=True;s.eevee.use_gtao=True
   s.eevee.volumetric_samples=32;s.eevee.volumetric_tile_size='4'
   # All illustrated volumes are beyond the camera-attached HUD. A finite
   # interval also allocates depth samples to the actual objects, not empty
   # space extending 100 units behind them.
   s.eevee.use_volume_custom_range=True;s.eevee.volumetric_start=1.5;s.eevee.volumetric_end=14;s.eevee.volumetric_sample_distribution=.55
  else:
   s.cycles.samples=args.samples;s.cycles.use_denoising=True;s.cycles.device='CPU';s.cycles.max_bounces=5;s.cycles.volume_bounces=1;s.render.use_persistent_data=True
  s.world=bpy.data.worlds.new('Planck_World');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.16,.18,.22,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.28
  camd=bpy.data.cameras.new('REFERENCE_CAMERA');self.cam=bpy.data.objects.new('REFERENCE_CAMERA',camd);s.collection.objects.link(self.cam);s.camera=self.cam;camd.lens=57;camd.sensor_width=36;camd.sensor_fit='HORIZONTAL';camd.clip_start=.015;camd.clip_end=150
  self.cam.location=(4.4,-6.6,3.6);look_at(self.cam,(0,0,0))
  self.keylight=light('Key_Softbox',(-3.5,-4.6,6.5),650,(1,.88,.72),4.0)
  self.fill=light('Right_Reflection',(4.7,-1.2,3.4),400,(.78,.9,1),3.0)
  self.rim=light('Rear_Rim',(-2,4,3),800,(.66,.84,1),3)
  self.front=light('Small_Glossy_Reflection',(1,-5,5.2),95,(1,1,1),.65)
  self.environment=build_macro_environment(self.film)
  self.opening_config=json.loads((ROOT/'opening_camera.json').read_text()).get(self.film,{}) if (ROOT/'opening_camera.json').exists() else {}
  self.opening_keys=self.opening_config.get('camera_keys',[])
  self.bg=self.background()
  self.bokeh=[]
  for i,keys in enumerate(SOFT_LIGHTS[self.film]):
   _,x,y,r,*_=keys[0];self.bokeh.append(self.bokeh_disc(i,x/1080,y/1920,r/1080))
  self.hud=HUD(self.cam);self.knife=self.make_knife();self.beam=self.make_beam();self.late_beam=self.make_late_beam();self.retain=empty('RETAINED_HALF');self.discard=empty('DISCARDED_HALF');self.chain_materials={};self.cellulose_materials={};self.quark_field_materials={};self.ghost_slices=[];self.history={};self.cut_frames={r['count']:r['frame'] for r in self.timeline.steps}
  self.late_beam_controller=LateBeamController(self.film,self.cut_frames)
  self.steel_knife_controller=SteelKnifeController(self.film,self.cut_frames)
 def background(self):
  m=bpy.data.materials.new('BACKGROUND_GRADIENT');m.use_nodes=True;n=m.node_tree.nodes;n.clear();t=n.new('ShaderNodeTexCoord');sep=n.new('ShaderNodeSeparateXYZ');r=n.new('ShaderNodeValToRGB');r.name='GRADIENT';r.color_ramp.elements[0].color=(.004,.001,.01,1);r.color_ramp.elements[1].color=(.003,.024,.065,1);e=n.new('ShaderNodeEmission');out=n.new('ShaderNodeOutputMaterial');l=m.node_tree.links;l.new(t.outputs['Generated'],sep.inputs[0]);l.new(sep.outputs['Y'],r.inputs[0]);l.new(r.outputs[0],e.inputs[0]);l.new(e.outputs[0],out.inputs[0]);o=mesh('INFINITE_BACKGROUND',[(-15,-30,0),(15,-30,0),(15,30,0),(-15,30,0)],[(0,1,2,3)],m,self.cam);o.location=(0,0,-35);self.bg_ramp=r;return o
 def bokeh_disc(self,i,x,y,radius):
  m=bpy.data.materials.new('BOKEH_%d'%i);m.use_nodes=True;n=m.node_tree.nodes;n.clear()
  tc=n.new('ShaderNodeTexCoord');v=n.new('ShaderNodeVectorMath');v.operation='DISTANCE';v.inputs[1].default_value=(.5,.5,0)
  xy=n.new('ShaderNodeSeparateXYZ');flat=n.new('ShaderNodeCombineXYZ')
  r=n.new('ShaderNodeValToRGB');r.color_ramp.interpolation='EASE';r.color_ramp.elements[0].position=.30;r.color_ramp.elements[0].color=(1,1,1,1);r.color_ramp.elements[1].position=.5;r.color_ramp.elements[1].color=(0,0,0,1)
  e=n.new('ShaderNodeEmission');e.name='BOKEH_EMISSION';e.inputs[0].default_value=(.68,.62,.53,1)
  alpha=n.new('ShaderNodeMath');alpha.operation='MULTIPLY';alpha.name='BOKEH_ALPHA';alpha.inputs[1].default_value=1
  edge=n.new('ShaderNodeMapRange');edge.name='BOKEH_LOWER_EDGE';edge.interpolation_type='SMOOTHSTEP';edge.clamp=True
  edge.inputs['From Min'].default_value=-.10;edge.inputs['From Max'].default_value=-.05
  clipped=n.new('ShaderNodeMath');clipped.operation='MULTIPLY'
  tr=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader');out=n.new('ShaderNodeOutputMaterial');l=m.node_tree.links
  l.new(tc.outputs['Generated'],xy.inputs[0]);l.new(xy.outputs['X'],flat.inputs['X']);l.new(xy.outputs['Y'],flat.inputs['Y']);l.new(flat.outputs[0],v.inputs[0]);l.new(v.outputs['Value'],r.inputs[0]);l.new(r.outputs[0],alpha.inputs[0]);l.new(alpha.outputs[0],mix.inputs[0]);l.new(tr.outputs[0],mix.inputs[1]);l.new(e.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs[0]);m.surface_render_method='DITHERED'
  l.new(xy.outputs['Y'],edge.inputs['Value']);l.new(r.outputs[0],clipped.inputs[0]);l.new(edge.outputs['Result'],clipped.inputs[1]);l.new(clipped.outputs[0],alpha.inputs[0])
  o=mesh('BOKEH_%d'%i,[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[(0,1,2,3)],m,self.cam)
  o['screen_x']=x;o['screen_y']=y;o['screen_radius']=radius
  return o
 def make_knife(self):
  return build_knife()
 def make_beam(self):return cube('LIGHT_CUTTER',(8,.11,.022),material=emission('CYAN_CUTTER',(.55,.88,.87),.73),bevel=.004)
 def make_late_beam(self):
  m=bpy.data.materials.new('LATE_PURPLE_SOFT_LIGHT_CUTTER');m.use_nodes=True;ns=m.node_tree.nodes;ns.clear();ls=m.node_tree.links
  tc=ns.new('ShaderNodeTexCoord');sep=ns.new('ShaderNodeSeparateXYZ');ramp=ns.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.02;ramp.color_ramp.elements[0].color=(0,0,0,1);ramp.color_ramp.elements[1].position=1;ramp.color_ramp.elements[1].color=(.9,.9,.9,1);e=ramp.color_ramp.elements.new(.80);e.color=(.12,.12,.12,1)
  emit=ns.new('ShaderNodeEmission');emit.inputs[0].default_value=(.78,.72,.96,1);tr=ns.new('ShaderNodeBsdfTransparent');mix=ns.new('ShaderNodeMixShader');out=ns.new('ShaderNodeOutputMaterial');ls.new(tc.outputs['Generated'],sep.inputs[0]);ls.new(sep.outputs['Y'],ramp.inputs[0]);ls.new(ramp.outputs[0],mix.inputs[0]);ls.new(tr.outputs[0],mix.inputs[1]);ls.new(emit.outputs[0],mix.inputs[2]);ls.new(mix.outputs[0],out.inputs[0]);m.surface_render_method='DITHERED'
  return cube('SOFT_LATE_CUTTER',(8,.34,.005),material=m)
 def source(self,stage):
  if stage not in self.sources:
   if stage in ('proton','empty','quark_zoom','cell_wall_early','chains_transition'):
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
  if ob.get('cap_depth_bias'):m['cap_depth_bias']=float(ob['cap_depth_bias'])
  if m.vertices and ob.get('micro_role')!='volume':
   coords=[v.co.copy() for v in m.vertices];lo=Vector(tuple(min(v[i] for v in coords) for i in range(3)));hi=Vector(tuple(max(v[i] for v in coords) for i in range(3)))
   for name,generated in [('source_object',False),('source_generated',True)]:
    a=m.attributes.get(name) or m.attributes.new(name,'FLOAT_VECTOR','POINT')
    values=[]
    for v in coords:values.extend(tuple((v[i]-lo[i])/max(1e-8,hi[i]-lo[i]) for i in range(3)) if generated else tuple(v))
    a.data.foreach_set('vector',values)
  m.transform(ob.matrix_basis)
  if stage=='fruit':
   m.transform(Matrix.Rotation(math.pi/2,4,'X' if self.film=='strawberry' else 'Z'))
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
   # Seed caps occupy the same geometric cut plane as the flesh cap. Move
   # only their cut vertices a tiny distance toward the exposed surface so
   # raster/depth ties cannot flicker between black seed and red flesh.
   bias=float(m.get('cap_depth_bias',0))
   if bias:
    for v in {v for face in fs for v in face.verts}:v.co[axis]+=bias*(1 if keep_negative else -1)
  bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free();m.update()
 def delete_slices(self):
  for o in self.slices:
   m=o.data;bpy.data.objects.remove(o,do_unlink=True)
   if m.users==0:bpy.data.meshes.remove(m)
  self.slices=[]
 def prepare(self,stage,count,final=False,force_cut=False,profile_frame=None):
  profile_frame=getattr(self,'fruit_profile_frame',0) if profile_frame is None else profile_frame
  fruit_geometry=uses_fruit_geometry(self.film,stage,count)
  profile_active=self.film=='strawberry' and fruit_geometry
  if profile_active:
   from strawberry_profile import profile_weight,quarter_growth,prepare_profile,present_mesh,display_plane,make_rind_surface,attach_achenes_to_rind
  key=(stage,count,final,force_cut,(profile_weight(profile_frame),quarter_growth(profile_frame),floor_achene_weight(profile_frame) if count==10 else None) if profile_active else None)
  if key==self.current_key:return
  # At S127 / W136 the HUD advances, but the same twelve native
  # nucleons split into two retained peach particles and a departing cluster.
  # Keep their pre-cut rest positions through the Y, X and Z owners. A
  # replacement sphere at the first counter boundary erased the cluster.
  first_nucleus_split=127 if self.film=='strawberry' else 136
  native_nucleus_split=stage=='proton' and first_nucleus_split<=count<=first_nucleus_split+2
  geometry_stage='nucleus' if native_nucleus_split else stage
  self.delete_slices();self.current_key=key;h=self.source('fruit' if fruit_geometry else geometry_stage)
  if stage=='cell_wall_early':
   from micro_variants import prepare_early_wall_source
   prepare_early_wall_source(h,count)
  molecule_start=72 if self.film=='strawberry' else 81
  stage_reset=False  # Source S72/W81 visibly performs the normal Z split.
  previous=0 if stage_reset else max(0,count-1);axis=[1,0,2][previous%3]
  keep_negative=fruit_keep_negative(self.film,previous,axis) if fruit_geometry else micro_keep_negative(self.film,stage,count,axis)
  originals=[];rind_surface=None
  instances=[]
  for src in h['objects']:
   if native_nucleus_split and src.get('micro_role')=='nucleon':
    index=int(src.name.rsplit('_NUCLEON_',1)[-1].split('.')[0])
    # The first cut keeps the vertical peach pair (5 and 7); all other
    # particles belong to its discarded parent and survive in history.
    if count>first_nucleus_split and index not in (5,7):continue
   first_molecular_z=stage in ('molecules','chains_transition') and count==molecule_start and str(src.get('micro_role','')).startswith('atom_')
   for replica_z in (-1.,1.) if first_molecular_z else (None,):instances.append((src,replica_z))
  for src,replica_z in instances:
   if stage=='quarks':
    entry=count==proton_field_start(self.film)
    if src.get('r20_early_proton_volume') and not entry:continue
    if src.get('r20_late_quark_box') and entry:continue
   if src.get('late_carbon_cloud') and count<(81 if self.film=='strawberry' else 90):continue
   if src.get('atom_entry_shell') and count>(84 if self.film=='strawberry' else 93):continue
   m=self.baked_mesh(src,'fruit' if fruit_geometry else stage)
   if replica_z is not None:
    signs=Vector(tuple(-.5 if micro_keep_negative(self.film,stage,count,axis) else .5 for axis in range(3)));signs.z=replica_z*.5
    m.transform(Matrix.Translation(signs)@Matrix.Scale(.5,4))
   if profile_active and count>=3:
    tissue=self.source('tissue')
    cap=tissue['objects'][0].data.materials[0]
    prepare_profile(m,cap,count,profile_frame)
    if count>=4 and profile_weight(profile_frame)>0:
     if 'Strawberry_Body' in src.name:rind_surface=make_rind_surface(m)
     elif 'Strawberry_Achenes' in src.name:attach_achenes_to_rind(m,rind_surface,count,profile_frame)
   if stage in ('tissue','cells') and not fruit_geometry and m.attributes.get('source_generated'):
    # Keep one continuous material domain through Y+, X-, Z- octant cuts.
    # Per-mesh attributes also preserve the correct phase on older fragments.
    extent,origin=cell_material_domain(self.film,previous)
    source=m.attributes['source_generated'];attribute=m.attributes.new('cell_material_position','FLOAT_VECTOR','POINT')
    values=[]
    for point in source.data:values.extend(origin+extent*point.vector)
    attribute.data.foreach_set('vector',values)
   if stage=='cell_wall':
    attach_wall_domain(m,self.film,count,micro_keep_negative)
   if stage in ('cellulose','chains_transition'):
    attach_fiber_domain(m,self.film,count,micro_keep_negative)
   particle=round_particle(src);atom_particle=src.get('micro_role','').startswith('atom_')
   if stage in ('molecules','chains_transition') and atom_particle:
    growth,domain_offset=molecular_domain_transform(self.film,count)
    m.transform(Matrix.Translation(domain_offset)@Matrix.Scale(growth,4))
   if stage=='chains_transition' and atom_particle and count<(70 if self.film=='strawberry' else 79):
    lo=Vector((-1,-1,-1));hi=Vector((1,1,1))
    for ax in [1,0,2][:previous%3]:
     if micro_keep_negative(self.film,stage,count,ax):hi[ax]=0
     else:lo[ax]=0
    middle=(hi[axis]+lo[axis])/2
    if keep_negative:hi[axis]=middle
    else:lo[axis]=middle
    center=Vector(tuple((min(v.co[i] for v in m.vertices)+max(v.co[i] for v in m.vertices))/2 for i in range(3)))
    mapped=(lo+hi)/2+Vector(tuple(center[i]*(hi[i]-lo[i])/2 for i in range(3)));radius_scale=min(hi-lo)/2
    for v in m.vertices:v.co=mapped+(v.co-center)*radius_scale
   if particle:
    center=Vector(tuple((min(v.co[i] for v in m.vertices)+max(v.co[i] for v in m.vertices))/2 for i in range(3)))
    m['particle_center']=tuple(center)
    if stage in ('molecules','chains_transition') and src.get('molecule_id') is not None:
     # Mesh metadata survives the subsequent copy and local normalization.
     m['r16_molecule_id']=int(src['molecule_id'])*24+int(src['molecule_atom_id'])+1+(1000 if replica_z==-1. else 2000 if replica_z==1. else 0)
   if stage in ('nucleus','proton','empty') and src.get('micro_role') in ('nucleon','proton','nucleus','particle','single_nucleon','emerging_nucleon'):
    if stage=='nucleus' or native_nucleus_split:
     for v in m.vertices:v.co=v.co*1.13539397+Vector((.14704356,-.11534128,-.33329836))
    if stage=='proton' and not native_nucleus_split:
     growth=2**max(0,(count-(127 if self.film=='strawberry' else 136))//3)
     center=Vector(tuple((min(v.co[i] for v in m.vertices)+max(v.co[i] for v in m.vertices))/2 for i in range(3)))
     for v in m.vertices:v.co=center+(v.co-center)*growth
    lo=Vector((-1,-1,-1));hi=Vector((1,1,1))
    for ax in [1,0,2][:previous%3]:
     if micro_keep_negative(self.film,stage,count,ax):hi[ax]=0
     else:lo[ax]=0
    middle=(hi[axis]+lo[axis])/2
    if keep_negative:hi[axis]=middle
    else:lo[axis]=middle
    sz=min(hi-lo)/2;ctr=(lo+hi)/2
    # The prior Z cut already normalized the retained nucleus into
    # this canonical cube. Remapping all twelve spheres into the new
    # retained octant would teleport them and defeat particle ownership.
    if not native_nucleus_split:m.transform(Matrix.Translation(ctr)@Matrix.Scale(sz,4))
    m['particle_center']=tuple(Vector(tuple((min(v.co[i] for v in m.vertices)+max(v.co[i] for v in m.vertices))/2 for i in range(3))))
   if fruit_geometry:
    # Keep the source curved floor until the observed Y16 cut removes it.
    for k in range(min(previous,len(self.fruit_planes))):
     if k==9 and self.film=='strawberry':carry_floor_achene(m,rind_surface,self.fruit_cell_bounds,profile_frame)
     if not m.vertices:break
     ax=[1,0,2][k%3]
     # Body is the geometric authority for identical planes across seed meshes.
     bnd=self.fruit_planes[k];self.clip(m,ax,bnd,fruit_keep_negative(self.film,k,ax))
    if previous==9 and self.film=='strawberry':carry_floor_achene(m,rind_surface,self.fruit_cell_bounds,profile_frame)
   elif particle:
    center=Vector(m['particle_center'])
    if (atom_particle and any(abs(v)>1 for v in center)) or any((center[ax]>0 if micro_keep_negative(self.film,stage,count,ax) else center[ax]<0) for ax in [1,0,2][:0 if final else previous%3]):
     bpy.data.meshes.remove(m);continue
   else:
    for ax in [1,0,2][:0 if final else previous%3]:self.clip(m,ax,0,micro_keep_negative(self.film,stage,count,ax))
   if profile_active and count>=3:present_mesh(m,profile_frame)
   originals.append((src,m))
  points=[v.co.copy() for src,m in originals for v in m.vertices]
  if fruit_geometry and previous==0 and h.get('framing_bounds'):
   import itertools
   rotation=Matrix.Rotation(math.pi/2,4,'X' if self.film=='strawberry' else 'Z')
   points=[rotation@Vector(p) for p in itertools.product(*zip(*h['framing_bounds']))]
  if not fruit_geometry:
   lowbox=[-1.,-1.,-1.];highbox=[1.,1.,1.]
   if not final:
    for ax in [1,0,2][:previous%3]:
     if micro_keep_negative(self.film,stage,count,ax):highbox[ax]=0.
     else:lowbox[ax]=0.
   points=[Vector(lowbox),Vector(highbox)]
  if not points:raise RuntimeError('Empty retained geometry for '+str(key))
  low=Vector(tuple(min(v[i] for v in points) for i in range(3)));high=Vector(tuple(max(v[i] for v in points) for i in range(3)));center=(low+high)*.5
  scale=2**(previous/3) if fruit_geometry else (1.0 if final else 2**((previous%3)/3))
  if stage_reset:scale=2**(-1/3)
  # Keep macro fruit compact initially; cubes occupy more of the portrait.
  if fruit_geometry and previous==0:scale=1.0
  cut=self.fruit_planes[previous] if fruit_geometry else (low[axis]+high[axis])*.5
  if profile_active:
   self.fruit_display_planes=[display_plane([1,0,2][i%3],v,profile_frame) for i,v in enumerate(self.fruit_planes)]
   cut=self.fruit_display_planes[previous]
   self.fruit_profile_frame_used=profile_frame
  self.fruit_geometry_active=fruit_geometry
  self.axis=axis;self.separation_sign=1 if keep_negative else -1;self.half_size=((high[axis]-cut) if keep_negative else (cut-low[axis]))*scale*.5;self.source_scale=scale;self.base_center=center
  iswhole=(count==0 or final or stage_reset)
  cage_material=None
  for src,m in originals:
   if src.get('micro_role')=='wireframe':
    cage_material=m.materials[0] if m.materials else None;bpy.data.meshes.remove(m);continue
   halves=[(self.retain,keep_negative),(self.discard,not keep_negative)] if not iswhole else [(self.retain,keep_negative)]
   for parent,negative in halves:
    if round_particle(src) and not iswhole:
     if native_nucleus_split and src.get('micro_role')=='nucleon':
      index=int(src.name.rsplit('_NUCLEON_',1)[-1].split('.')[0])
      # Assign whole nucleons to their observed cut owner instead of
      # clipping them or regenerating their geometry. Y: pair vs cluster;
      # X: both peach spheres; Z: lower sphere vs upper departing sphere.
      kept=(index in (5,7)) if count<first_nucleus_split+2 else index==5
      if (parent==self.retain)!=kept:continue
     else:
      particle_center=Vector(m['particle_center'])
      if (particle_center[axis]<=cut)!=negative:continue
    part=m.copy()
    if not iswhole and not round_particle(src):self.clip(part,axis,cut,negative)
    if not part.vertices:bpy.data.meshes.remove(part);continue
    part.transform(Matrix.Translation(-center));part.transform(Matrix.Diagonal((scale,scale,scale,1)))
    o=bpy.data.objects.new(src.name+('_keep' if negative else '_remove'),part);bpy.context.collection.objects.link(o);o.parent=parent;o['micro_role']=src.get('micro_role','');self.slices.append(o)
    if 'r16_molecule_id' in m:
     tag_particle(o,int(m['r16_molecule_id']),count,(Vector(m['particle_center'])-center)*scale,stage=='molecules')
    if src.get('micro_role')=='volume':
     o.color=tuple((center[i]+1.)*.5 for i in range(3))+(1./scale,)
     o['uncut_volume_center']=tuple(center);o['uncut_volume_inverse_scale']=1./scale
    if stage=='chains_transition' and src.get('chain_component') in ('fiber','atoms'):
     from micro_variants import clone_chain_material
     half='retained' if parent==self.retain else 'discarded'
     o['chain_component']=src['chain_component'];o['chain_half']=half;o['chain_count']=count
     if str(src.get('micro_role','')).startswith('atom_'):
      particle_center=(Vector(m['particle_center'])-center)*scale
      centers=part.attributes.new('chain_atom_rest_center','FLOAT_VECTOR','POINT')
      centers.data.foreach_set('vector',list(particle_center)*len(part.vertices))
      offsets=part.attributes.new('chain_atom_rest_offset','FLOAT_VECTOR','POINT')
      offsets.data.foreach_set('vector',[q for v in part.vertices for q in (v.co-particle_center)])
     for mi,material in enumerate(part.materials):
      mk=(material.name,half,count)
      if mk not in self.chain_materials:self.chain_materials[mk]=clone_chain_material(material,half)
      part.materials[mi]=self.chain_materials[mk]
    if stage=='quarks' and src.get('micro_role')=='volume':
     # Each owner keeps its exact previous canonical field, even while
     # its discarded fragment survives into another completed axis cycle.
     for mi,material in enumerate(part.materials):
      if not material or not material.get('r20_quark_field'):continue
      mk=(material.name,count)
      if mk not in self.quark_field_materials:
       self.quark_field_materials[mk]=clone_quark_domain(material,self.film,count,micro_keep_negative)
      part.materials[mi]=self.quark_field_materials[mk]
    if stage=='cellulose':
     # Freeze each departing material at its own cut-owner clock.
     for mi,material in enumerate(part.materials):
      if not material or not material.get('R10_NATIVE_FIBER_FIELD'):continue
      mk=(material.name,count)
      if mk not in self.cellulose_materials:self.cellulose_materials[mk]=material.copy()
      part.materials[mi]=self.cellulose_materials[mk]
    for mod in src.modifiers:
     if mod.type=='BEVEL':
      md=o.modifiers.new(mod.name,'BEVEL');md.width=mod.width*scale;md.segments=mod.segments
    if stage=='proton' and src.get('micro_role')=='single_nucleon' and parent==self.retain:
     companion=part.copy();mid=Vector(tuple((min(v.co[i] for v in companion.vertices)+max(v.co[i] for v in companion.vertices))/2 for i in range(3)))
     for v in companion.vertices:v.co=mid+(v.co-mid)*.957234221
     upper=bpy.data.objects.new('DEPARTING_WHOLE_NUCLEON',companion);bpy.context.collection.objects.link(upper);upper.parent=self.retain;upper['secondary_nucleon']=True;self.slices.append(upper)
   bpy.data.meshes.remove(m)
  if cage_material:
   for parent,negative in ([(self.retain,keep_negative)] if iswhole else [(self.retain,keep_negative),(self.discard,not keep_negative)]):
    lo=low.copy();hi=high.copy()
    if not iswhole:
     if negative:hi[axis]=cut
     else:lo[axis]=cut
    lo=(lo-center)*scale;hi=(hi-center)*scale
    self.slices.append(self.make_cage(lo,hi,cage_material,parent))
  from nucleon_remnant import append_remnants as append_r26_remnants
  append_r26_remnants(self,stage,count,iswhole)
  self.iswhole=iswhole
  retained_low=low.copy();retained_high=high.copy()
  if not iswhole:
   if keep_negative:retained_high[axis]=cut
   else:retained_low[axis]=cut
  self.retained_box=((retained_low-center)*scale,(retained_high-center)*scale)
  self.pre_cut_min_z=(low.z-center.z)*scale
  self.recenter_vector=Vector((0,0,0))
  if not iswhole:self.recenter_vector[axis]=self.separation_sign*self.half_size
  if fruit_geometry and not iswhole:
   vertices=[ob.matrix_basis@v.co for ob in self.slices if ob.parent==self.retain for v in ob.data.vertices]
   if vertices:
    lo=Vector(tuple(min(p[i] for p in vertices) for i in range(3)));hi=Vector(tuple(max(p[i] for p in vertices) for i in range(3)))
    self.retained_box=(lo,hi);self.recenter_vector=-(lo+hi)*.5
  self.kept_min_z=self.retained_box[0].z
  self.slices=merge_atom_meshes(self.slices)
 def capture_history(self,stage,count):
  """Move an existing discarded mesh into history, preserving its cut frame."""
  key=(stage,count)
  if key in self.history or self.iswhole:return
  objects=[ob for ob in self.slices if ob.parent==self.discard]
  if not objects:return
  parent=empty('DEPARTING_CUT_%03d'%count)
  zoom=2**(1/3);lift=0.
  time_at_cut=self.cut_frames.get(count,0)/60
  macro=stage=='fruit' or (stage in ('tissue','cells') and time_at_cut<(9.4 if self.film=='strawberry' else 11.0))
  if macro:
   points=[ob.matrix_basis@v.co for ob in self.slices if ob.parent==self.retain for v in ob.data.vertices]
   if points:
    kept_z=self.recenter_vector.z*zoom
    lift=-1.074-(min(v.z for v in points)*zoom+kept_z)
  for ob in objects:ob.parent=parent;self.slices.remove(ob)
  self.history[key]={'motion_stage':('tissue' if self.film=='strawberry' and stage=='fruit' and count>=6 else stage),'parent':parent,'objects':objects,'axis':self.axis,'sign':self.separation_sign,'half_size':self.half_size,'recenter':tuple(self.recenter_vector),'lift':lift,'stage':stage,'count':count}
  self.current_key=None

 def prepare_previous_fragment(self,stage,count,phase,final,frame,motion_q=None):
  """Continue earlier discarded halves on exactly their existing trajectories.

  Frame-derived age makes independently rendered chunks reproduce the same
  scene. No older piece is teleported back into view at a counter boundary.
  """
  wanted={}
  if not final:
   transition_start=66 if self.film=='strawberry' else 75
   molecule_start=72 if self.film=='strawberry' else 81
   for old in range(max(1,count-3),count):
    if old not in self.cut_frames or old+1 not in self.cut_frames:continue
    start=self.cut_frames[old];end=self.cut_frames[old+1]
    age=(motion_q-old) if motion_q is not None else (frame-start)/max(1,end-start)
    if not 1.0<=age<4.1:continue
    if frame>=fragment_history_deadline(self.film,old,start,end):continue
    _,_,entry=self.timeline.state(start);oldstage=entry[2]
    if self.film=='strawberry' and old<10:oldstage='fruit'
    if transition_start<=old<transition_start+9:oldstage='chains_transition'
    wanted[(oldstage,old)]=age
  # A fresh chunk may create these old materials after their stage has ended.
  # Restore the last active state before either reusing or building history.
  history_stages={key[0] for key in wanted}
  if 'empty' in history_stages:
   from micro_variants import set_variant_progress
   start,end=(1843,2026) if self.film=='strawberry' else (1898,2074)
   set_variant_progress(self.source('empty'),(min(frame,end-1)-start)/max(1,end-start))
  if 'cell_wall' in history_stages:
   wall_start,wall_last=(45,53) if self.film=='strawberry' else (54,62)
   detail=max(3.0,48*2**(-(min(count,wall_last)-wall_start)/3))
   set_material_detail(self.source('cell_wall'),detail)
  for key in list(self.history):
   if key not in wanted:
    item=self.history.pop(key)
    for ob in item['objects']:
     data=ob.data;bpy.data.objects.remove(ob,do_unlink=True)
     if data.users==0:bpy.data.meshes.remove(data)
    bpy.data.objects.remove(item['parent'],do_unlink=True)
  # Sequential rendering can reuse the last visible discarded mesh directly.
  if self.current_key and not self.current_key[2] and not self.current_key[3]:
   previous=(self.current_key[0],self.current_key[1])
   if previous in wanted and previous not in self.history and not(self.film=='strawberry' and uses_fruit_geometry(self.film,previous[0],previous[1]) and previous[1]>=3):self.capture_history(*previous)
  for key,age in wanted.items():
   if key not in self.history:
    history_profile_frame=self.cut_frames.get(key[1]+1,frame) if self.film=='strawberry' and uses_fruit_geometry(self.film,key[0],key[1]) else None
    self.prepare(key[0],key[1],force_cut=True,profile_frame=history_profile_frame);self.capture_history(*key)
   if key not in self.history:continue
   item=self.history[key];parent=item['parent'];axis=item['axis'];sign=item['sign'];zoom=history_handoff_zoom(self.film,item['count'])
   parent.scale=(zoom,)*3;parent.location=Vector(item['recenter'])*zoom+Vector((0,0,item['lift']));parent.rotation_euler=(0,0,0)
   parent.location[axis]+=sign*departing_distance(item.get('motion_stage',item['stage']),axis,age)
   parent.location.z+=departing_lift(item.get('motion_stage',item['stage']),axis,sign)
   parent.rotation_euler[(axis+1)%3]=sign*departing_tilt(item.get('motion_stage',item['stage']),axis)
   item['age']=age
   for ob in item['objects']:ob.hide_render=False
  self.ghost_slices=[ob for item in self.history.values() for ob in item['objects']]
 def update_chain_particle_sizes(self,frame):
  """Resize each native sphere continuously inside the merged atom meshes."""
  from micro_variants import chain_transition_state
  import numpy as np
  for ob in self.slices+self.ghost_slices:
   if ob.get('chain_component')!='atoms':continue
   data=ob.data;centers=data.attributes.get('chain_atom_rest_center');offsets=data.attributes.get('chain_atom_rest_offset')
   if centers is None or offsets is None:continue
   owner_count=int(ob['chain_count']);start=self.cut_frames.get(owner_count,frame);end=self.cut_frames.get(owner_count+1,start+1)
   phase=max(0,min(1,(frame-start)/max(1,end-start)))
   radius=chain_transition_state(self.film,owner_count,phase)['visible_particle_radius_scale']*coverage_scale(self.film,owner_count,phase,ob.get('micro_role',''))
   if abs(ob.get('last_chain_radius',-1)-radius)<1e-7:continue
   n=len(data.vertices)*3;c=np.empty(n,dtype=np.float32);d=np.empty(n,dtype=np.float32)
   centers.data.foreach_get('vector',c);offsets.data.foreach_get('vector',d)
   data.vertices.foreach_set('co',c+d*radius);data.update();ob['last_chain_radius']=radius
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
  import itertools
  h=self.source('fruit');meshes=[self.baked_mesh(ob,'fruit') for ob in h['objects']];self.fruit_planes=[]
  for k in range(9):
   ax=[1,0,2][k%3];points=[v.co.copy() for m in meshes for v in m.vertices]
   if k==0 and h.get('framing_bounds'):
    rotation=Matrix.Rotation(math.pi/2,4,'X' if self.film=='strawberry' else 'Z')
    points=[rotation@Vector(p) for p in itertools.product(*zip(*h['framing_bounds']))]
   plane=(min(p[ax] for p in points)+max(p[ax] for p in points))*.5
   plane=self.opening_config.get('fruit_cut_plane_overrides',{}).get(str(k),plane);self.fruit_planes.append(plane)
   for m in meshes:self.clip(m,ax,plane,fruit_keep_negative(self.film,k,ax))
  for m in meshes:bpy.data.meshes.remove(m)
  if self.film=='strawberry':
   from strawberry_profile import display_plane
   lo,hi=append_cell_cut_planes(self.fruit_planes,lambda i,axis:fruit_keep_negative(self.film,i,axis));self.fruit_cell_bounds=(lo,hi)
   self.fruit_cell_extent=Vector(tuple((display_plane(i,hi[i],168)-display_plane(i,lo[i],168))*8 for i in range(3)))
 def update(self,frame):
  from nucleon_pose_calibration import restore as restore_r25_nucleon_pose
  restore_r25_nucleon_pose(self)
  from nucleon_remnant import restore_colors as restore_r26_colors
  restore_r26_colors(self)
  output_frame=frame
  # The supplied teaser repeats the later native scene at source frame1520.
  # Evaluate its geometry, cutter, camera and old fragments at that time too.
  if self.film=='strawberry' and frame<2:frame=1520
  self.fruit_profile_frame=frame
  t=frame/60;display_count,display_phase,entry=self.timeline.state(frame);threshold,label,stage,col=entry;final=frame>=self.timeline.final_geometry_frame
  count,phase,molecular_motion=molecular_motion_phase(self.film,display_count,display_phase)
  # The final topology owner lasts seven frames, not the following HUD
  # hold interval. The observed display count/label clock is unchanged.
  if count==self.timeline.endcount and not final:
   cut_start=self.cut_frames[count]
   phase=max(0.,min(1.,(frame-cut_start)/max(1,self.timeline.final_geometry_frame-cut_start)))
  if molecular_motion:
   stage=self.timeline.state(self.cut_frames[count])[2][2]
  transition_start=66 if self.film=='strawberry' else 75
  if transition_start<=count<transition_start+9:stage='chains_transition'
  if self.film=='strawberry' and count<10:stage='fruit'
  if final:stage='planck'
  if stage=='empty':
   from micro_variants import set_variant_progress
   start,end=(1843,2026) if self.film=='strawberry' else (1898,2074)
   set_variant_progress(self.source(stage),(frame-start)/max(1,end-start))
   self.current_key=None
  self.prepare_previous_fragment(stage,count,phase,final,frame,count+phase if molecular_motion else None)
  self.prepare(stage,count,final)
  for handle in self.sources.values():
   set_volume_time(handle,t)
   set_carbon_transition(handle,display_count,display_phase)
   set_terminal_progress(handle,display_count,display_phase)
   if handle.get('variant')=='quark_zoom':
    from micro_variants import set_quark_zoom_progress
    set_quark_zoom_progress(handle,display_count,display_phase)
   if handle.get('variant')=='cell_wall_early':
    for material in {m for o in handle['wall_objects'] for m in o.data.materials if m}:
     set_early_wall_pores(material,display_count,display_phase)
  for material in self.quark_field_materials.values():
   if material.users:set_quark_progress(material,self.film,display_count,display_phase)
  self.update_chain_particle_sizes(frame)
  update_pure_molecule_sizes(self,frame)
  if stage=='chains_transition':
   from micro_variants import chain_transition_state
   transition=chain_transition_state(self.film,display_count,display_phase)
  if self.chain_materials:
   from micro_variants import chain_transition_state,set_chain_opacity,set_chain_gloss
   for (_,half,owner_count),material in self.chain_materials.items():
    if not material.users:continue
    start=self.cut_frames.get(owner_count,frame);end=self.cut_frames.get(owner_count+1,start+1)
    owner_phase=max(0,min(1,(frame-start)/max(1,end-start)))
    appearance=chain_transition_state(self.film,owner_count,owner_phase)
    component=material.get('chain_component','fiber');set_chain_opacity(material,appearance[half][component])
    set_fiber_material_detail(material,appearance['fiber_detail'])
    field_progress(material,self.film,owner_count,owner_phase)
    set_chain_gloss(material,appearance['particle_gloss_progress'])
   # Fully invisible components contribute no surface, shadow or reflection.
   # Do not skip any partially visible material or cage with a different shader.
   for ob in self.slices+self.ghost_slices:
    materials=[m for m in ob.data.materials if m] if ob.type=='MESH' else []
    if materials and all('chain_visible_opacity' in m for m in materials):
     ob.hide_render=all(float(m['chain_visible_opacity'])<=.000001 for m in materials)
  for (_,owner_count),material in self.cellulose_materials.items():
   if not material.users:continue
   start=self.cut_frames.get(owner_count,frame);end=self.cut_frames.get(owner_count+1,start+1)
   owner_phase=max(0.,min(1.,(frame-start)/max(1,end-start)))
   first=54 if self.film=='strawberry' else 63
   detail=max(1.2,6*2**(-(owner_count+owner_phase-first)/6))
   set_fiber_material_detail(material,detail)
   field_progress(material,self.film,owner_count,owner_phase,pure=True)
  if self.film=='strawberry' and stage=='fruit' and 'tissue' in self.sources:
   set_flesh_progress(self.sources['tissue'],display_count,display_phase)
  if stage in ('tissue','cells'):
   set_flesh_progress(self.sources[stage],count,phase)
  for history in self.history.values():
   previous_stage=history['stage']
   if previous_stage in ('tissue','cells') and previous_stage!=stage:
    set_flesh_progress(self.sources[previous_stage],count,phase)
  if stage in ('cell_wall','cellulose'):
   h=self.sources[stage]
   if stage=='cell_wall':detail=max(3.0,48*2**(-(count-(45 if self.film=='strawberry' else 54))/3))
   else:detail=max(1.2,6*2**(-(count-(54 if self.film=='strawberry' else 63))/6))
   set_material_detail(h,detail)
  macro=stage=='fruit' or (stage in ('tissue','cells') and t<(9.4 if self.film=='strawberry' else 11.0))
  for o in self.environment:o.hide_render=not macro
  update_soft_lights(self.film,frame,self.bokeh)
  self.keylight.data.energy=650 if macro else 520;self.fill.data.energy=400 if macro else 500
  self.rim.data.energy=400 if macro else 700
  if self.film=='watermelon' and stage=='fruit':
   self.rim.location=(-3.655,3.617,4.001);look_at(self.rim,(0,0,0))
   self.rim.data.shape='RECTANGLE';self.rim.data.size=2.6;self.rim.data.size_y=1.1
   self.rim.data.color=(1,.96,.90);self.rim.data.energy=150
  else:
   self.rim.location=(-2,4,3);look_at(self.rim,(0,0,0))
   self.rim.data.shape='DISK';self.rim.data.size=3;self.rim.data.color=(.66,.84,1)
  apply_cell_reflections(self.rim,self.film,display_count,display_phase,stage)
  apply_cut_surface_reflections(self.rim,self.film,display_count,display_phase,stage)
  # Source molecular spheres have two broad reflections. The small fruit
  # glint lamp otherwise creates a third sharp white point on every atom.
  molecular_light=1.0 if stage in ('molecules','atom') else (smooth((display_count+display_phase-transition_start-4.0)/2.0) if stage=='chains_transition' else 0.0)
  self.front.data.energy=95*(1-molecular_light)
  self.keylight.data.color=tuple((1-molecular_light)*a+molecular_light*b for a,b in zip((1,.88,.72),(1,.98,.95)))
  self.fill.data.color=tuple((1-molecular_light)*a+molecular_light*b for a,b in zip((.78,.9,1),(.94,.97,1)))
  shift=0 if self.film=='watermelon' else -1.6
  def linrgb(c):return tuple(linear(x/255) for x in c)+(1,)
  if macro:
   fade=smooth((frame-(60 if self.film=='strawberry' else 120))/30)
   top=tuple((1-fade)*a+fade*b for a,b in zip((59,40,26),(151,107,69)));bottom=(151,107,69)
  elif t<18.5+shift:top=(174,182,189);bottom=(123,141,156)
  elif t<20+shift:
   k=smooth((t-18.5-shift)/1.5);top=tuple((1-k)*a+k*b for a,b in zip((174,182,189),(0,61,77)));bottom=tuple((1-k)*a+k*b for a,b in zip((123,141,156),(0,13,25)))
  elif t<26+shift:top=(0,61,77);bottom=(0,13,25)
  elif t<33+shift:top=(0,24,55);bottom=(0,0,6)
  elif t<43+shift:top=(31,9,42);bottom=(0,0,2)
  elif not final:top=(0,0,4);bottom=(0,0,0)
  else:top=(19,8,31);bottom=(0,0,0)
  if self.film=='strawberry' and frame<2:top=(0,24,55);bottom=(0,0,6)
  observed_colors=transition_colors(self.film,frame)
  if observed_colors:top,bottom=observed_colors
  self.bg_ramp.color_ramp.elements[0].color=linrgb(bottom);self.bg_ramp.color_ramp.elements[1].color=linrgb(top)
  # Cameras recovered from the reference's actual cube edges.
  if self.camera_keys:
   ct=t
   if self.film=='strawberry' and frame<2:ct=25.28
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
  if stage in ('chains_transition','molecules'):
   apply_molecular_camera(self.cam,self.film,frame)
  if stage=='fruit':
   u=smooth(t/2.7);angle=math.radians(60.53165765000904+5.5*u);distance=9.80983455607697-3.61*u;elevation=math.radians(25.928860690461725+3.1*u)
   self.cam.location=(distance*math.cos(elevation)*math.sin(angle),-distance*math.cos(elevation)*math.cos(angle),distance*math.sin(elevation));self.cam.data.lens=85;look_at(self.cam,(-.03480886962*(1-u),0,-.19946452492+.06446*u))
   if self.opening_keys:
    keys=sorted(self.opening_keys,key=lambda row:row['frame']);before=keys[0];after=keys[-1]
    for row in keys:
     if row['frame']<=frame:before=row
     if row['frame']>=frame:after=row;break
    ca,cb=before['camera'],after['camera'];k=smooth((frame-before['frame'])/max(1,after['frame']-before['frame']))
    if frame>keys[-1]['frame']:
     ca=keys[-1]['camera']
     if self.film=='watermelon' or self.opening_config.get('hold_after_last_key'):cb=ca;k=0
     else:
      cb={'location':tuple(self.cam.location),'rotation_euler_xyz_radians':tuple(self.cam.rotation_euler),'focal_length_mm':85};k=smooth((frame-keys[-1]['frame'])/max(1,162-keys[-1]['frame']))
    self.cam.location=tuple((1-k)*a+k*b for a,b in zip(ca['location'],cb['location']))
    self.cam.rotation_euler=tuple((1-k)*a+k*b for a,b in zip(ca['rotation_euler_xyz_radians'],cb['rotation_euler_xyz_radians']))
    self.cam.data.lens=(1-k)*ca['focal_length_mm']+k*cb['focal_length_mm']
  if macro:
   update_macro_focus(self.environment,self.cam,self.film,self.opening_keys)
   from macro_wood_optics import update_wood_optics
   update_wood_optics(self.environment,self.cam,self.film,frame)
  for root in [self.retain,self.discard]:root.location=(0,0,0);root.rotation_euler=(0,0,0);root.scale=(1,1,1)
  motion_stage='tissue' if self.film=='strawberry' and stage=='fruit' and count>=6 else stage
  # Zoom has its observed advanced clock; a new cut's recenter/separation
  # starts on the displayed topology clock. Reusing the zoom phase here
  # moved the retained carbon about134px at the S83->84 / W92->93 boundary.
  progress=smooth((phase-.06)/.50) if motion_stage=='fruit' else smooth((display_phase if molecular_motion else phase)/(.78 if molecular_motion else .66))
  if count==(72 if self.film=='strawberry' else 81):progress=smooth(display_phase/.45)
  if not self.iswhole:
   zoom=molecular_zoom(phase) if molecular_motion else 1+(2**(1/3)-1)*progress
   self.retain.scale=(zoom,)*3;self.discard.scale=(zoom,)*3
   self.retain.location=self.recenter_vector*zoom*progress
   self.discard.location=self.retain.location.copy()
   discard_progress=progress
   if stage=='cellulose' and count==(55 if self.film=='strawberry' else 64):
    discard_progress=.10+.90*smooth(phase/.50)
   self.discard.location[self.axis]+=self.separation_sign*departing_distance(motion_stage,self.axis,phase)*discard_progress
   if stage=='cellulose':
    first=54 if self.film=='strawberry' else 63
    # Source S1202/W1288 exposes a physical dark Y separation at the counter
    # event. Subsequent horizontal cellulose cuts also have a small open seam.
    if count==first+1:gap=.065*(1.-smooth(phase/.45))
    elif self.axis==2 and count>first:gap=.028*(1.-smooth(phase/.35))
    else:gap=0.
    self.discard.location[self.axis]+=self.separation_sign*gap
   self.discard.location.z+=departing_lift(motion_stage,self.axis,self.separation_sign)*discard_progress
   self.discard.rotation_euler[(self.axis+1)%3]=self.separation_sign*departing_tilt(motion_stage,self.axis)*discard_progress
  elif molecular_motion:
   # The newly revealed complete molecule field also grows during its whole
   # cube interval; its base2^(-1/3) scale joins the next cut continuously.
   self.retain.scale=(molecular_zoom(phase),)*3
  screen_right=self.cam.rotation_euler.to_matrix()@Vector((1,0,0))
  if motion_stage!='fruit' and self.axis==2 and not self.iswhole:
   self.discard.location+=screen_right*(.94*(phase-1)*smooth((phase-.8)/.15))
  for history in self.history.values():
   if history.get('motion_stage',history['stage'])!='fruit' and history['axis']==2:
    age=history['age'];history['parent'].location+=screen_right*(.94*(age-1)*smooth((age-.8)/.15))
  # Only two late Z owners have measured independent source pose paths.
  if self.axis==2 and not self.iswhole:
   apply_late_z_departure(self.discard,self.film,count,phase)
  for history in self.history.values():
   if history['axis']==2:
    apply_late_z_departure(history['parent'],self.film,history['count'],history['age'])
  if not self.iswhole:
   if stage=='cellulose' and self.axis==2:
    top_z=self.retained_box[1].z*self.retain.scale.z+self.retain.location.z
    apply_first_cellulose_departure(self.discard,self.film,count,phase,top_z,screen_right,self.cam,frame)
   if stage in ('chains_transition','molecules'):
    apply_upper_molecular_fragment(self.discard,self.cam,self.film,count,frame)
   if apply_fragment_pose(self.discard,self.film,count,frame):
    preserve_measured_projection(self.discard,self.cam,self.film,frame,'fragment',count)
   if stage in ('chains_transition','molecules'):
    align_observed_molecular_fragment(self.discard,self.cam,self.film,count,frame)
   apply_fragment_visibility([ob for ob in self.slices if ob.parent==self.discard],self.film,count,frame)
  for history in self.history.values():
   if history['stage']=='cellulose' and history['axis']==2:
    apply_first_cellulose_departure(history['parent'],self.film,history['count'],history['age'],1.,screen_right,self.cam,frame)
   if history['stage'] in ('chains_transition','molecules'):
    apply_upper_molecular_fragment(history['parent'],self.cam,self.film,history['count'],frame)
   if apply_fragment_pose(history['parent'],self.film,history['count'],frame):
    preserve_measured_projection(history['parent'],self.cam,self.film,frame,'fragment',history['count'])
   if history['stage'] in ('chains_transition','molecules'):
    align_observed_molecular_fragment(history['parent'],self.cam,self.film,history['count'],frame)
   apply_fragment_visibility(history['objects'],self.film,history['count'],frame)
  apply_fiber_cage_visibility(self.slices,self.film,count,stage)
  for history in self.history.values():
   apply_fiber_cage_visibility(history['objects'],self.film,history['count'],history['stage'])
  for ob in self.slices:
   if ob.get('secondary_nucleon'):
    q=count-(129 if self.film=='strawberry' else 138)
    # R25: preserve a finite 3D upper sphere until its measured owner exit.
    # The former +2.5 per cut launched it beyond the image at S2108/W2153.
    delta=Vector((-.378241991,.385789615,.944523035+.4*(phase-.5294117647)+max(0,q)*.10))
    ob.location=delta/self.retain.scale.x
  from nucleon_pose_calibration import apply as apply_r25_nucleon_pose
  apply_r25_nucleon_pose(self,stage,count,frame)
  from nucleon_remnant import apply as apply_r26_nucleon_remnants
  apply_r26_nucleon_remnants(self,stage,frame)
  # Position the whole cut system above the tabletop without contact float.
  if macro:
   # The upper retained slice starts at the existing whole-object height,
   # then settles onto the table continuously as its lower half departs.
   local_zmin=(1-progress)*self.pre_cut_min_z+progress*self.kept_min_z
   zmin=local_zmin*self.retain.scale.z+self.retain.location.z;dz=-1.074-zmin
   self.retain.location.z+=dz;self.discard.location.z+=dz
  # Measured fruit3/4/5 rigid poses share the same owner clock in history.
  if not self.iswhole:
   apply_strawberry_departure(self.discard,self.film,count,phase)
  for history in self.history.values():
   apply_strawberry_departure(history['parent'],self.film,history['count'],history['age'])
  # Small native source-domain normalization closes the curved-fruit ->
  # unit-cell handoff at17; current/history share the same owner clock.
  if self.film=='strawberry':
   apply_cell_domain_handoff(self.retain,self.film,count,phase,self.fruit_cell_extent)
   apply_cell_domain_handoff(self.discard,self.film,count,phase,self.fruit_cell_extent)
   for history in self.history.values():
    apply_cell_domain_handoff(history['parent'],self.film,history['count'],history['age'],self.fruit_cell_extent)
  usebeam=stage in ('molecules','atom','empty','nucleus','proton','quarks','quark_zoom','unknown','planck') or (stage=='chains_transition' and transition['use_beam'])
  latebeam=stage in ('nucleus','proton','quarks','quark_zoom','unknown','planck')
  controlled_beam=latebeam or stage=='empty'
  self.knife.hide_render=usebeam or final;self.beam.hide_render=not usebeam or final or latebeam;self.late_beam.hide_render=not latebeam or final
  cutter=self.late_beam if latebeam else self.beam if usebeam else self.knife
  # Local blade Z is the slicing normal. Local Y follows the sweep direction.
  cutter_phase=display_phase if molecular_motion else phase
  cutter_count=display_count if molecular_motion else count
  previous_pass=cutter_count>0 and cutter_phase<(.45 if molecular_motion else .30)
  # Source cyan component fits give exact switch to the next X stroke.
  # Keep the default for every other owner; these two films share the
  # corresponding optical transition but not the exact frame index.
  observed_switch=({'strawberry':{76:1546,82:1636},'watermelon':{85:1616,91:1701}}[self.film]).get(cutter_count)
  if usebeam and observed_switch is not None:previous_pass=frame<observed_switch
  cutaxis=([1,0,2][(cutter_count-1)%3] if molecular_motion else self.axis) if previous_pass else [1,0,2][cutter_count%3]
  norm=Vector((0,0,0));norm[cutaxis]=1;sweep=Vector((0,0,0));sweepaxis=2 if cutaxis!=2 else 1;sweep[sweepaxis]=1 if cutaxis!=2 else -1;long=sweep.cross(norm)
  cutter.rotation_euler=Matrix((long,sweep,norm)).transposed().to_4x4().to_euler()
  low,high=self.retained_box
  low=Vector(tuple(low[i]*self.retain.scale[i]+self.retain.location[i]for i in range(3)))
  high=Vector(tuple(high[i]*self.retain.scale[i]+self.retain.location[i]for i in range(3)))
  leading_offset=.17 if latebeam else .055 if usebeam else .44
  if previous_pass:
   center=self.retain.location-self.recenter_vector*self.retain.scale.x*progress
   travel=1.2+1.8*cutter_phase if molecular_motion else 4.0*cutter_phase/.35
   cutter.location=center+sweep*(leading_offset-travel)
  else:
   center=(low+high)/2
   if molecular_motion and count!=display_count:
    center=self.retain.location-self.recenter_vector*self.retain.scale.x*progress
   cutter.location=center+sweep*(leading_offset+2.4*(1-cutter_phase))
  if controlled_beam and not final:
   beam_state=self.late_beam_controller.apply(cutter,frame,display_count,self.retain,self.retained_box)
   if stage=='empty':
    cutter.location=Vector(beam_state['edge_center'])-.055*Vector(beam_state['sweep_basis'])
   if beam_state['mode']=='source_timed_keys':
    preserve_measured_projection(cutter,self.cam,self.film,frame,'beam',beam_state['owner_cut'])
   from cutter_projection_r27 import fit_late_beam
   if latebeam:fit_late_beam(self,cutter,frame,display_count,stage)
  if cutter==self.beam and not controlled_beam and not final:
   self.beam.scale=(1.,1.,1.)
   if stage in ('chains_transition','molecules','atom'):
    owner=cutter_count if previous_pass else cutter_count+1
    apply_measured_molecular_beam(cutter,self.cam,self.film,frame,owner,cutaxis)
  if cutter==self.knife:
   fit_blade_screen_scale(cutter,self.cam,cutaxis,sweep)
   self.steel_knife_controller.apply(cutter,frame,display_count,self,'fruit' if self.fruit_geometry_active else stage,progress)
  if count==0 and phase<.03:cutter.hide_render=True
  if final:
   self.retain.location=(0,0,0);self.retain.rotation_euler=(0,0,0);self.retain.scale=(1,1,1)
   if self.final_camera_keys:
    keys=self.final_camera_keys;before,after=keys[0],keys[1]
    for a,b in zip(keys,keys[1:]):
     before,after=a,b
     if frame<=b['frame']:break
    # The held final cube already has the later framing while HUD remains.
    # Preserve the previous camera path from the actual HUD-off boundary.
    camera_frame=max(frame,round(self.timeline.final_start*60))
    q=(camera_frame-before['frame'])/(after['frame']-before['frame']);ca,cb=before['camera'],after['camera']
    self.cam.location=tuple((1-q)*a+q*b for a,b in zip(ca['location'],cb['location']))
    self.cam.rotation_euler=tuple((1-q)*a+q*b for a,b in zip(ca['rotation_euler_xyz_radians'],cb['rotation_euler_xyz_radians']))
    self.cam.data.lens=(1-q)*ca['focal_length_mm']+q*cb['focal_length_mm']
   elif self.camera_fit:
    self.cam.location=self.camera_fit['location'];self.cam.rotation_euler=self.camera_fit['rotation_euler_xyz_radians'];self.cam.data.lens=self.camera_fit['focal_length_mm']
  bw=35*self.cam.data.sensor_width/self.cam.data.lens;self.bg.scale=(bw/30,bw*1920/1080/60,1)
  for o in self.bokeh:
   depth=float(o.get('camera_depth',29));w=depth*self.cam.data.sensor_width/self.cam.data.lens
   o.location=((o['screen_x']-.5)*w,(.5-o['screen_y'])*w*1920/1080,-depth);o.scale=(o['screen_radius']*w,o['screen_radius']*w,1)
  self.hud.update(t,display_count,label,size_text(self.film,display_count),col,self.film,self.timeline.final_start)
  bpy.context.scene.frame_set(output_frame);bpy.context.view_layer.update()
  return {'frame':output_frame,'time':output_frame/60,'scene_frame':frame,'count':display_count,'phase':display_phase,'geometry_count':count,'geometry_phase':phase,'molecular_preroll':molecular_motion,'label':label,'stage':stage,'objects':len(self.slices),'history_objects':len(self.ghost_slices),'atom_instances':sum(o.get('atom_batch_count',int(o.get('micro_role','').startswith('atom_'))) for o in self.slices)}

def main():
 argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
 ap=argparse.ArgumentParser();ap.add_argument('--film',required=True,choices=['strawberry','watermelon']);ap.add_argument('--frames',default='');ap.add_argument('--start',type=int,default=0);ap.add_argument('--end',type=int,default=0);ap.add_argument('--output',default='renders');ap.add_argument('--engine',default='eevee');ap.add_argument('--samples',type=int,default=24);ap.add_argument('--resolution-percentage',type=int,default=100);ap.add_argument('--validate-only',action='store_true');ap.add_argument('--save-blend',action='store_true');a=ap.parse_args(argv)
 frames=[int(x) for x in a.frames.split(',') if x.strip()] if a.frames else list(range(a.start,a.end+1))
 manifest=Path(os.environ.get('PLANCK_PIPELINE',str(ROOT/'pipeline.json')))
 evidence_frames=set(json.loads(manifest.read_text()).get('projection_evidence_frames',{}).get(a.film,[])) if manifest.exists() else set()
 out=Path(a.output);out.mkdir(parents=True,exist_ok=True);film=Film(a);film.init_fruit_planes();receipt={'film':a.film,'engine':a.engine,'samples':a.samples,'blender':bpy.app.version_string,'native_geometry':True,'reference_raster_playback':False,'frames':[]};begin=time.time()
 for f in frames:
  ts=time.time();state=film.update(f);file=out/f'frame_{f:06d}.png';bpy.context.scene.render.filepath=str(file)
  if f in evidence_frames:state['molecular_projection']=project_molecular_particles(film)
  if not a.validate_only:bpy.ops.render.render(write_still=True)
  state['seconds']=round(time.time()-ts,3);state['vertices']=sum(len(o.data.vertices) for o in film.slices);state['history_vertices']=sum(len(o.data.vertices) for o in film.ghost_slices);receipt['frames'].append(state);print('FRAME_RECEIPT '+json.dumps(state),flush=True)
  if a.save_blend and f==frames[0]:bpy.ops.wm.save_as_mainfile(filepath=str(out/f'{a.film}_native_scene.blend'))
 receipt['total_seconds']=round(time.time()-begin,3);(out/'native_render_receipt.json').write_text(json.dumps(receipt,indent=2))
 print('RENDER_COMPLETE '+json.dumps({'frames':len(frames),'seconds':receipt['total_seconds'],'validation_only':a.validate_only}),flush=True)
if __name__=='__main__':main()
