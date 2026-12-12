#!/usr/bin/env python3
"""V2 Dream House: all visible mesh geometry derives from existing downloaded freely licensed GLB assets.
Only placement, deformation, material repainting, rig posing, animation, cameras/lights are authored here.
No bpy.ops.mesh primitive creation; no V1 imported data; no reference frame used as rendered scenery.
"""
import bpy,bmesh,sys,os,json,math,random,time,argparse,hashlib
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent; ASSETS=ROOT/'assets'; DECODED=ASSETS/'decoded'
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
p=argparse.ArgumentParser();p.add_argument('--output',default=str(ROOT/'output'));p.add_argument('--start',type=int,default=1);p.add_argument('--end',type=int,default=599);p.add_argument('--width',type=int,default=1080);p.add_argument('--height',type=int,default=1920);p.add_argument('--samples',type=int,default=32);p.add_argument('--probe',default='');p.add_argument('--save-only',action='store_true');p.add_argument('--no-bake',action='store_true');p.add_argument('--texture-cap',type=int,default=0);p.add_argument('--denoise',action='store_true');p.add_argument('--engine',default='CYCLES');p.add_argument('--hero-plate',action='store_true');p.add_argument('--no-save-blend',action='store_true');args=p.parse_args(argv)
OUT=Path(args.output);OUT.mkdir(parents=True,exist_ok=True);STARTED=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;S.render.engine=args.engine;S.render.resolution_x=args.width;S.render.resolution_y=args.height;S.render.resolution_percentage=100;S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGB';S.render.fps=24;S.frame_start=1;S.frame_end=599;S.render.film_transparent=False
if hasattr(S,'eevee'): S.eevee.taa_render_samples=args.samples;S.eevee.use_raytracing=False
if args.engine=='CYCLES':S.cycles.samples=args.samples;S.cycles.use_denoising=args.denoise;S.render.use_persistent_data=True
S.view_settings.view_transform='Standard';S.view_settings.look='Medium High Contrast';S.view_settings.exposure=-.15;S.view_settings.gamma=1
S.render.use_file_extension=True;S.render.image_settings.compression=25
sys.path.insert(0,str(ROOT.parent/'shared/tools'))
from render_profile import apply_cycles_profile
RENDER_PROFILE=apply_cycles_profile(S,args.samples,args.denoise,threads=4) if args.engine=='CYCLES' else {}
random.seed(12612)
GROUPS={};PROVENANCE=[];ASSET_CACHE={}
def collection(n):
 c=bpy.data.collections.new(n);S.collection.children.link(c);GROUPS[n]=c;return c
for name in ['street','park','cottage','mansion','villa','factory','ruin','clean','people','props']:collection(name)
TEXSPACE=bpy.data.objects.new('World texture coordinates',None);S.collection.objects.link(TEXSPACE)
def move_collection(o,c):
 for old in list(o.users_collection):old.objects.unlink(o)
 c.objects.link(o)
def source_url(slug):
 if slug in ['modern-house','mansion','convertible']:return f'https://grab3d.com/models/'+('vehicles/' if slug=='convertible' else 'buildings/')+slug+'/'
 if slug=='spectral':return 'https://github.com/JaronKBragg7337/spectral-gt-rs'
 if slug=='honda_nsx_1990':return 'https://sketchfab.com/3d-models/honda-nsx-1990-1cc15628a00a4739a6b6c01128927c8d'
 if slug=='nissan_gtr_r35':return 'https://sketchfab.com/3d-models/nissan-skyline-gtr-r35-7b142ea3376e4811a326256c59bbc7a2'
 return f'https://tevy.dev/models/{slug}'
def asset(slug,group,loc=(0,0,0),scale=1,rot=0,name=None,keep_actions=False):
 path=DECODED/(slug+'.glb')
 if not path.exists():path=ASSETS/(slug+'.glb')
 before=set(bpy.data.objects);before_actions=set(bpy.data.actions);bpy.ops.import_scene.gltf(filepath=str(path));obs=list(set(bpy.data.objects)-before)
 for ac in set(bpy.data.actions)-before_actions:ac.use_fake_user=True;ac.name='SOURCE_'+slug+'_'+ac.name
 # Blender importer creates bone custom-shape objects; they are not part of the source mesh imagery.
 helpers=[o for o in obs if o.name.startswith('Icosphere') and o.type=='MESH' and len(o.data.vertices)<100]
 for o in helpers:bpy.data.objects.remove(o,do_unlink=True);obs.remove(o)
 root=bpy.data.objects.new(name or slug,None);GROUPS[group].objects.link(root)
 for o in obs:
  move_collection(o,GROUPS[group]);o['asset_source']=source_url(slug);o['source_asset']=slug;o['method']='V2 imported existing freely licensed mesh';o['asset_license']='CC-BY-4.0' if slug in ['nissan_gtr_r35','honda_nsx_1990'] else 'CC0-1.0'
  if not keep_actions:o.animation_data_clear()
  if o.parent not in obs:o.parent=root
  if o.type=='MESH':
   for mod in o.modifiers:
    if mod.type=='ARMATURE' and mod.object not in obs:print('WARN ARMATURE',slug,flush=True)
 bpy.context.view_layer.update()
 pts=[o.matrix_world@Vector(v) for o in obs if o.type=='MESH' for v in o.bound_box]
 if pts:
  mins=Vector(tuple(min(v[a] for v in pts) for a in range(3)));maxs=Vector(tuple(max(v[a] for v in pts) for a in range(3)));shift=Vector(((mins.x+maxs.x)/2,(mins.y+maxs.y)/2,mins.z))
  for o in obs:
   if o.parent==root:o.location-=shift
 root.location=loc;root.scale=(scale,)*3 if isinstance(scale,(int,float)) else scale;root.rotation_euler[2]=rot
 PROVENANCE.append({'instance':root.name,'source':source_url(slug),'source_asset':slug,'license':'CC-BY-4.0' if slug in ['nissan_gtr_r35','honda_nsx_1990'] else 'CC0-1.0','objects':[o.name for o in obs if o.type=='MESH'],'operations':['import','placement','scale','documented material or geometry adjustment']})
 return root,obs

def all_children(root):return [root]+list(root.children_recursive)
def vis(root,visible):
 for o in all_children(root):o.hide_render=not visible

def assign_mat(obs,mat):
 for o in obs:
  if o.type=='MESH':o.data.materials.clear();o.data.materials.append(mat)

def flat(name,col):
 m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');em.inputs['Color'].default_value=(*col,1);em.inputs['Strength'].default_value=1;m.node_tree.links.new(em.outputs[0],out.inputs['Surface']);m.diffuse_color=(*col,1);return m

def pbr(name,col,rough=.65,metal=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;m.diffuse_color=(*col,1);return m

def concrete(name,base,scale=12,rough=.8):
 m=pbr(name,base,rough);n=m.node_tree.nodes;l=m.node_tree.links;b=n.get('Principled BSDF');noise=n.new('ShaderNodeTexNoise');tc=n.new('ShaderNodeTexCoord');tc.object=TEXSPACE;l.new(tc.outputs['Object'],noise.inputs['Vector']);noise.inputs['Scale'].default_value=scale;noise.inputs['Detail'].default_value=5;noise.inputs['Roughness'].default_value=.72;r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.22;r.color_ramp.elements[0].color=(*(x*.48 for x in base),1);r.color_ramp.elements[1].position=.8;r.color_ramp.elements[1].color=(*(min(1,x*1.35) for x in base),1);l.new(noise.outputs['Fac'],r.inputs[0]);l.new(r.outputs[0],b.inputs['Base Color']);bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.18;bump.inputs['Distance'].default_value=.055;l.new(noise.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs[0],b.inputs['Normal']);return m
CONC=concrete('V2 concrete edited shader',(.21,.22,.22),23);FLOOR=concrete('V2 polished concrete',(.39,.40,.39),18,.43);DARK=pbr('V2 black powdercoat',(.035,.038,.04),.4,.2);GRASS=concrete('V2 ground grass',(.19,.25,.10),85);BLACK=flat('V2 character contour',(0.004,.003,.002));BLACK.use_backface_culling=True
bn=BLACK.node_tree.nodes;bl=BLACK.node_tree.links;bo=next(n for n in bn if n.type=='OUTPUT_MATERIAL');be=next(n for n in bn if n.type=='EMISSION');geo=bn.new('ShaderNodeNewGeometry');tr=bn.new('ShaderNodeBsdfTransparent');mx=bn.new('ShaderNodeMixShader');bl.new(geo.outputs['Backfacing'],mx.inputs[0]);bl.new(be.outputs[0],mx.inputs[1]);bl.new(tr.outputs[0],mx.inputs[2]);bl.new(mx.outputs[0],bo.inputs['Surface'])

def tint_textures(obs,col,strength=.8):
 # Documented material recolor of downloaded UV maps, never substituted background imagery.
 seen=set()
 for o in obs:
  if o.type!='MESH':continue
  for slot in o.material_slots:
   old=slot.material
   if not old or old in seen:continue
   seen.add(old);m=old.copy();slot.material=m;n=m.node_tree.nodes;l=m.node_tree.links;b=n.get('Principled BSDF')
   if not b:continue
   src=b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].is_linked else None
   if src:
    mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=strength;mix.inputs[2].default_value=(*col,1);l.new(src,mix.inputs[1]);l.new(mix.outputs[0],b.inputs['Base Color'])
   else:b.inputs['Base Color'].default_value=(*col,1)

def headmap(v):
 co=v.copy()
 if co.z>1.47:
  a=min(1,max(0,(co.z-1.47)/.08));co.x*=1+1.55*a;co.y=(co.y-.015)*(1-.36*a)+.015;co.z=1.47+(co.z-1.47)*1.56
 return co

def face_material(who):
 m=bpy.data.materials.new(who+' hand repainted face on existing UV');m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links;out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');im=n.new('ShaderNodeTexImage');im.image=bpy.data.images.load(str(ASSETS/(who+'_face_paint_r07.png')));im.interpolation='Linear';im.extension='EXTEND';uv=n.new('ShaderNodeUVMap');uv.uv_map='V2FaceRepaint';mapping=n.new('ShaderNodeVectorMath');mapping.operation='ADD';mapping.inputs[1].default_value=(0,0,0);l.new(uv.outputs[0],mapping.inputs[0]);l.new(mapping.outputs[0],im.inputs['Vector']);l.new(im.outputs['Color'],em.inputs[0]);l.new(em.outputs[0],out.inputs['Surface']);return m,mapping

def mesh_components(mesh):
 # Split by existing connected islands after unifying positions across UV seams.
 parent=list(range(len(mesh.vertices)))
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 def union(a,b):parent[find(a)]=find(b)
 seen={}
 for v in mesh.vertices:
  k=tuple(round(x,5) for x in v.co)
  if k in seen:union(v.index,seen[k])
  seen[k]=v.index
 for poly in mesh.polygons:
  for vi in poly.vertices:union(vi,poly.vertices[0])
 comps={}
 for v in mesh.vertices:comps.setdefault(find(v.index),[]).append(v.index)
 ranked=sorted(comps.values(),key=lambda x:-len(x));return {vi:ci for ci,ids in enumerate(ranked) for vi in ids}

def character(who,shirt,skin):
 root,obs=asset('casual-walker','people',name=who)
 arm=next(o for o in obs if o.type=='ARMATURE');mesh=next(o for o in obs if o.type=='MESH' and len(o.data.vertices)>10000)
 arm.animation_data_clear()
 for b in arm.data.bones:
  if b.name.startswith(('calf_','foot_')):b.inherit_scale='NONE'
 for b in arm.pose.bones:b.rotation_mode='QUATERNION';b.rotation_quaternion=(1,0,0,0);b.location=(0,0,0);b.scale=(1,1,1)
 # Preserve source deform rig, adjust head proportion and rear garment geometry.
 original=[v.co.copy() for v in mesh.data.vertices];components=mesh_components(mesh.data)
 vg_names={g.index:g.name for g in mesh.vertex_groups}
 for v in mesh.data.vertices:
  head_weight=sum(g.weight for g in v.groups if vg_names.get(g.group,'') in ['head','eye_L','eye_R','jaw','neck'])
  comp=components[v.index]
  v.co=v.co.lerp(headmap(v.co),min(1,head_weight))
  if comp==0:
   torso_weight=sum(g.weight for g in v.groups if vg_names.get(g.group,'')in ['hips','spine','spine1','chest']);v.co.x+=original[v.index].x*.35*torso_weight
   for g in v.groups:
    name=vg_names.get(g.group,'')
    if name.startswith(('upperarm_','forearm_','shoulder_')):
     bone=arm.data.bones[name];direction=(bone.tail_local-bone.head_local).normalized();offset=original[v.index]-bone.head_local;radial=offset-direction*offset.dot(direction);v.co+=radial*.20*g.weight
  if comp==2 and v.co.z>1.60 and original[v.index].y<-.025:
   # Flatten the existing face front, retaining original head topology/UV/rig.
   v.co.y=-.065
  if comp==3:
   # A flat swept crown from the downloaded hair mesh, with angular side slopes.
   if original[v.index].z>1.72:v.co.z=1.99-max(0,abs(v.co.x)-.125)*.75
   if original[v.index].y<-.01:v.co.y=-.074
  if who=='friend' and comp==8:
   v.co.x*=.62;v.co.y*=.38;v.co.z=1.46+(v.co.z-1.40)*.22
 bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='EDIT')
 for b in arm.data.edit_bones:
  if b.name in ['head','eye_L','eye_R','jaw','neck']:b.head=headmap(b.head);b.tail=headmap(b.tail)
 bpy.ops.object.mode_set(mode='OBJECT')
 skinmat=flat(who+' peach skin',skin);shirtmat=flat(who+' shirt',shirt);shadowmat=flat(who+' shirt shadow',tuple(x*.75 for x in shirt));pantsmat=flat(who+' charcoal trousers',(.23,.235,.235));shoemat=flat(who+' white shoes',(.74,.75,.73));hairmat=flat(who+' dark brown hair',(.065,.029,.018));facemat,mapping=face_material(who)
 mats=[skinmat,shirtmat,shadowmat,pantsmat,shoemat,hairmat,facemat];mesh.data.materials.clear()
 for mat in mats:mesh.data.materials.append(mat)
 uvs=mesh.data.uv_layers.new(name='V2FaceRepaint');names={g.index:g.name for g in mesh.vertex_groups}
 for poly in mesh.data.polygons:
  z=sum(original[i].z for i in poly.vertices)/len(poly.vertices);x=sum(original[i].x for i in poly.vertices)/len(poly.vertices);y=sum(original[i].y for i in poly.vertices)/len(poly.vertices)
  scores={}
  for i in poly.vertices:
   for g in mesh.data.vertices[i].groups:scores[names.get(g.group,'')]=scores.get(names.get(g.group,''),0)+g.weight
  group=max(scores,key=scores.get) if scores else ''
  comp=components[poly.vertices[0]]
  # Stable source islands: hoodie, trousers, head, hair, shoes, hands, hood,
  # two eyeballs, two cords, waistband and two socks. No anatomical weight masks.
  if comp==0:
   mi=2 if x<-.07 else 1
   if who=='friend' and abs(x)>.37:mi=0
  elif comp in [1,13]:mi=3
  elif comp==2:mi=5 if z>1.70 else 6 if y<-.025 and z>1.53 else 0
  elif comp==3:mi=5
  elif comp in [4,5,14,15]:mi=4
  elif comp in [6,7]:mi=0
  elif comp in [8,11,12]:mi=2 if x<-.07 else 1
  elif comp in [9,10]:mi=0
  else:mi=0
  poly.material_index=mi;poly.use_smooth=True
  for li in poly.loop_indices:
   v=original[mesh.data.loops[li].vertex_index];uvs.data[li].uv=((v.x+.095)/.19/5,(v.z-1.53)/.19)
 # Remove only the two existing hoodie cords, which are absent in the reference.
 bm=bmesh.new();bm.from_mesh(mesh.data);bm.verts.ensure_lookup_table();cords=[f for f in bm.faces if components[f.verts[0].index] in [11,12]];bmesh.ops.delete(bm,geom=cords,context='FACES_ONLY');bm.to_mesh(mesh.data);bm.free()
 # Inverted hull is a deformation/copy of the downloaded mesh; its vertex source remains identical.
 hull=mesh.copy();hull.data=mesh.data.copy();GROUPS['people'].objects.link(hull);hull.name=who+'_source_mesh_inverted_outline';hull.data.materials.clear();hull.data.materials.append(BLACK)
 bm=bmesh.new();bm.from_mesh(hull.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00008);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.normal_update()
 outline_normals=[v.normal.copy() for v in bm.verts]
 for v,no in zip(bm.verts,outline_normals):v.co+=no*.008
 face_edges=[f for f in bm.faces if sum(v.co.z for v in f.verts)/len(f.verts)>1.44 and sum(v.co.y for v in f.verts)/len(f.verts)<-.012]
 bmesh.ops.delete(bm,geom=face_edges,context='FACES');bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(hull.data);bm.free()
 for poly in hull.data.polygons:poly.material_index=0
 hull['source_asset']='casual-walker';hull['asset_source']=source_url('casual-walker');hull['derivation']='Existing source mesh duplicated, expanded8mm, normals reversed for toon contour'
 c={'root':root,'arm':arm,'mesh':mesh,'hull':hull,'mapping':mapping,'rest':{b.name:b.matrix_local.copy() for b in arm.data.bones}}
 return c
H=character('hero',(.72,.014,.005),(.76,.39,.27));F=character('friend',(.17,.32,.035),(.58,.28,.12))

# World lighting uses a genuine, downloaded CC0 sky environment.
world=bpy.data.worlds.new('V2 CC0 sky world');world.use_nodes=True;S.world=world;wn=world.node_tree.nodes;wl=world.node_tree.links;bg=wn.get('Background');bg.inputs['Strength'].default_value=.55
if (ASSETS/'sky.jpg').exists():
 env=wn.new('ShaderNodeTexEnvironment');env.image=bpy.data.images.load(str(ASSETS/'sky.jpg'));wl.new(env.outputs['Color'],bg.inputs['Color'])
else:bg.inputs['Color'].default_value=(.4,.55,.8,1)
def light(name,typ,loc,power,color=(1,1,1),size=5,rot=(0,0,0)):
 d=bpy.data.lights.new(name,typ);o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=rot;d.energy=power;d.color=color
 if typ=='AREA':d.shape='DISK';d.size=size
 if typ=='SUN':d.angle=.11
 return o
SUN=light('Sun','SUN',(0,-10,20),2.0,(1,.93,.83),rot=(.4,-.45,-.4))
FILL=light('Portrait fill','AREA',(0,-7,7),550,(.84,.91,1),7)
# Reuse source geometry as actual ground and architectural modules.
ground,gobs=asset('porcelain-tile-floor-panel','street',(0,5,-.1599658),scale=(25,25,.8));assign_mat(gobs,GRASS)
road,_=asset('four-lane-city-road-12-m','street',(0,3,.01),scale=(.65,5,1),rot=math.pi/2)
SIDEWALKS=[]
for k,x in enumerate([-24,-12,0,12,24]):
 rr,oo=asset('city-sidewalk-guard-fence-12-m','street',(x,-3.5,0),scale=(1,1,1),rot=math.pi/2);SIDEWALKS.append(rr);bpy.context.view_layer.update()
 for ob in oo:
  if ob.type=='MESH':
   bm=bmesh.new();bm.from_mesh(ob.data);bad=[f for f in bm.faces if sum((ob.matrix_world@v.co).z for v in f.verts)/len(f.verts)>.23];bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(ob.data);bm.free()
for i,(x,y) in enumerate([(-2.1,.5),(.25,1.5),(2.5,3)]):asset('plane-tree','park',(x,y,0),scale=.23+i*.015,rot=i*1.1)
for i,(x,y,z) in enumerate([(-8,8,0),(8,10,0),(-13,20,0),(12,21,0),(-5,-.3,0),(6,.7,0)]):
 asset('plane-tree' if i%2==0 else 'silver-birch','street',(x,y,z),scale=.5+(i%3)*.06,rot=i*.7)
for i,(x,y)in enumerate([(-5,-20),(3,-21),(10,-22)]):asset('plane-tree'if i%2==0 else'silver-birch','street',(x,y,0),scale=.50,rot=i*.7)
for x in [-6,5.5]:asset('utility-pole','street',(x,-4.8,0),scale=.65)
asset('traffic-light','street',(3.5,-2,0),scale=.85)
# Actual existing house assets: texture recolor is kept distinct from authored geometry.
cottage,cobs=asset('red-cottage','cottage',(0,12,0),scale=(.75,.9,.82),rot=0)
# Replace red siding with light desaturated image shader while preserving timber texture.
for o in cobs:
 if o.type=='MESH':
  for mat in o.data.materials:
   if mat and mat.use_nodes:
    n=mat.node_tree.nodes;l=mat.node_tree.links;b=n.get('Principled BSDF')
    if b and b.inputs['Base Color'].is_linked:
     src=b.inputs['Base Color'].links[0].from_socket;sep=n.new('ShaderNodeSeparateColor');sub=n.new('ShaderNodeMath');sub.operation='SUBTRACT';mask=n.new('ShaderNodeMath');mask.operation='GREATER_THAN';mask.inputs[1].default_value=.018;bw=n.new('ShaderNodeRGBToBW');tone=n.new('ShaderNodeMapRange');tone.inputs['From Min'].default_value=.02;tone.inputs['From Max'].default_value=.25;tone.inputs['To Min'].default_value=.62;tone.inputs['To Max'].default_value=.82;mix=n.new('ShaderNodeMixRGB');l.new(src,sep.inputs[0]);l.new(sep.outputs['Red'],sub.inputs[0]);l.new(sep.outputs['Green'],sub.inputs[1]);l.new(sub.outputs[0],mask.inputs[0]);l.new(src,bw.inputs[0]);l.new(bw.outputs[0],tone.inputs[0]);l.new(mask.outputs[0],mix.inputs[0]);l.new(src,mix.inputs[1]);l.new(tone.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],b.inputs['Base Color'])
mansion,mobs=asset('mansion','mansion',(0,19,0),scale=(1.35,1.15,.75));tint_textures(mobs,(1,.98,.94),.2)
for ob in mobs:
 if ob.type!='MESH':continue
 for ma in ob.data.materials:
  if not ma or 'mansion_body_pbr' not in ma.name or not ma.use_nodes:continue
  nd=ma.node_tree.nodes;lk=ma.node_tree.links;bs=nd.get('Principled BSDF')
  if bs and bs.inputs['Base Color'].is_linked:
   src=bs.inputs['Base Color'].links[0].from_socket;hs=nd.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.025;hs.inputs['Value'].default_value=1.45;lk.new(src,hs.inputs['Color']);lk.new(hs.outputs[0],bs.inputs['Base Color'])
# Recombine a downloaded classical window-wall module with the existing mansion
# roof and plinth. Every arch, pilaster, cornice and balcony rail is source geometry.
bpy.context.view_layer.update()
for ob in mobs:
 if ob.type!='MESH':continue
 inv=ob.matrix_world.inverted();bm=bmesh.new();bm.from_mesh(ob.data)
 bad=[]
 for f in bm.faces:
  p=sum((ob.matrix_world@v.co for v in f.verts),Vector())/len(f.verts)
  # Retain the source roof, chimneys and foundation only; remove the deep portico.
  if not (p.z>6.15 or p.z<.85):bad.append(f)
 bmesh.ops.delete(bm,geom=bad,context='FACES')
 for v in bm.verts:
  p=ob.matrix_world@v.co
  if p.z>6.0:p.z+=2.65;v.co=inv@p
 bm.to_mesh(ob.data);bm.free();ob['derivation']='Existing mansion roof and plinth retained; portico removed, roof raised above downloaded arched-wall modules'
MANSION_WHITE=pbr('V2 reused classical stone facade',(.76,.75,.71),.78)
MANSION_GLASS=pbr('V2 reused classical dark glazing',(.018,.025,.029),.2,.25)
for row in range(2):
 for column in range(5):
  rr,oo=asset('bank-lobby-arched-window-wall','mansion',(-8+column*4,11.6,.8+row*4),scale=(1,1,2/3))
  bpy.context.view_layer.update()
  for ob in oo:
   if ob.type!='MESH':continue
   comps=mesh_components(ob.data);part={}
   for v in ob.data.vertices:part.setdefault(comps[v.index],[]).append(rr.matrix_world.inverted()@ob.matrix_world@v.co)
   dark_parts=set()
   for ci,pts in part.items():
    lo=[min(v[i]for v in pts)for i in range(3)];hi=[max(v[i]for v in pts)for i in range(3)]
    if hi[0]-lo[0]<3 and abs((hi[0]+lo[0])/2)<1.4 and lo[2]>.5 and hi[2]<5.5:dark_parts.add(ci)
   originals=[ma.name if ma else''for ma in ob.data.materials];ob.data.materials.clear();ob.data.materials.append(MANSION_WHITE);ob.data.materials.append(MANSION_GLASS);ob.data.materials.append(DARK)
   for poly in ob.data.polygons:poly.material_index=1 if 'glass'in originals[poly.material_index]else 2 if comps[poly.vertices[0]]in dark_parts else 0
   ob['derivation']='Existing complete arched window-wall module, fitted and recolored; source pilasters and cornices retained'
rail,raobs=asset('city-sidewalk-guard-fence-12-m','mansion',(0,0,0),scale=1,rot=math.pi/2)
bpy.context.view_layer.update()
for ob in raobs:
 if ob.type!='MESH':continue
 bm=bmesh.new();bm.from_mesh(ob.data);bad=[f for f in bm.faces if sum((ob.matrix_world@v.co).z for v in f.verts)/len(f.verts)<.30];bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(ob.data);bm.free();ob['derivation']='Existing guard rail removed from sidewalk mesh and resized as a Juliet balcony'
assign_mat(raobs,DARK);rail.location=(-8,11.16,4.8);rail.scale=(.20,.20,.72)
for i in range(1,5):
 clone=rail.copy();GROUPS['mansion'].objects.link(clone);clone.location=(-8+i*4,11.16,4.8);mapping={rail:clone}
 for old in rail.children_recursive:
  ob=old.copy();ob.data=old.data;GROUPS['mansion'].objects.link(ob);mapping[old]=ob;ob.parent=mapping.get(old.parent,clone)
bpy.context.view_layer.update()
for rr in GROUPS['mansion'].objects:
 if rr.parent is None:rr.matrix_world=Matrix.Diagonal((.72,1,1,1))@rr.matrix_world
villa,vobs=asset('modern-house','villa',(0,19,0),scale=1.0)
bpy.context.view_layer.update()
VILLA_WHITE=pbr('Edited existing villa white slats',(.78,.78,.75),.7)
for ob in vobs:
 if ob.type!='MESH':continue
 wood_slots=[]
 for i,ma in enumerate(ob.data.materials):
  if not ma or not ma.use_nodes:continue
  nd=ma.node_tree.nodes;lk=ma.node_tree.links;bs=nd.get('Principled BSDF')
  if not bs:continue
  if 'slat_wood' in ma.name:wood_slots.append(i);bs.inputs['Base Color'].default_value=(.18,.08,.026,1)
  elif 'door_butter' in ma.name:bs.inputs['Base Color'].default_value=(.12,.055,.022,1)
  elif 'modern-house_body_pbr' in ma.name and bs.inputs['Base Color'].is_linked:
   src=bs.inputs['Base Color'].links[0].from_socket;hs=nd.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.10;hs.inputs['Value'].default_value=1.6;lk.new(src,hs.inputs['Color']);lk.new(hs.outputs[0],bs.inputs['Base Color'])
 if wood_slots:
  white_slot=len(ob.data.materials);ob.data.materials.append(VILLA_WHITE)
  for poly in ob.data.polygons:
   if poly.material_index in wood_slots and (ob.matrix_world@poly.center).x<2.2:poly.material_index=white_slot
# Distant urban blocks reuse the complete downloaded villa, behind the park trees.
for i,x in enumerate([-16,-1,14]):
 clone=villa.copy();clone.name='Existing distant house '+str(i);GROUPS['street'].objects.link(clone);clone.location=(x,-35-i%2*3,0);clone.scale=(1.25,1.25,1.20);clone.rotation_euler[2]=math.pi;mapping={villa:clone}
 for old in villa.children_recursive:
  ob=old.copy();ob.data=old.data;GROUPS['street'].objects.link(ob);mapping[old]=ob;ob.parent=mapping.get(old.parent,clone);ob['derivation']='Existing complete modern-house reused as a distant urban background building'
HOUSE_SCALES={root.name:root.scale.copy()for root in [cottage,mansion,villa]}
# Exterior assembly uses only existing architectural meshes: warehouse doors,
# gallery-wall modules, plaster-ceiling panel and the imported industrial windows.
FACTORYMAT=concrete('V2 warehouse exterior dark cladding',(.13,.145,.15),17,.85)
fd,fdobs=asset('warehouse','factory',(0,0,0),scale=1)
bpy.context.view_layer.update()
def extract_fitted_source(src,parent,name,location,dimensions):
 matrix=src.matrix_world.copy();points=[matrix@Vector(v)for v in src.bound_box];lo=Vector(tuple(min(v[i]for v in points)for i in range(3)));hi=Vector(tuple(max(v[i]for v in points)for i in range(3)));origin=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z));size=hi-lo
 root=bpy.data.objects.new(name,None);GROUPS['factory'].objects.link(root);root.location=location;src.parent=root;src.matrix_parent_inverse=Matrix.Identity(4);src.matrix_basis=Matrix.Diagonal((dimensions[0]/size.x,dimensions[1]/size.y,dimensions[2]/size.z,1))@Matrix.Translation(-origin)@matrix;src['derivation']='Existing warehouse component fitted to factory opening';return root
shutter_src=next(o for o in fdobs if o.type=='MESH' and o.name.split('.')[0]=='shutter_1_mesh')
person_src=next(o for o in fdobs if o.type=='MESH' and o.name.split('.')[0]=='door_1_mesh')
DOORS=[extract_fitted_source(shutter_src,fd,'Existing factory roller shutter',(0,-5.03,.02),(6.1,.13,4.2))]
person=extract_fitted_source(person_src,fd,'Existing factory personnel door',(3.25,-5.12,.02),(.83,.12,2.18))
for ob in list(fdobs):
 if ob.type=='MESH' and ob not in [shutter_src,person_src]:bpy.data.objects.remove(ob,do_unlink=True);fdobs.remove(ob)
assign_mat([shutter_src],DARK)
DOOR_BASE={o.name:o.location.copy()for o in DOORS}
FACTORY_MODULES=[]
for loc,sc,rz in [((-3.6,-5.0,0),(.20,1,1.25),0),((3.5,-5,0),(.27,1,1.25),0),((0,-5,4.2),(2.17,1,.20),0),((-4,1,0),(3.25,1,1.25),math.pi/2),((4,1,0),(3.25,1,1.25),math.pi/2)]:
 root,obs=asset('gallery-wall','factory',loc,scale=sc,rot=rz);assign_mat(obs,FACTORYMAT);FACTORY_MODULES.append(root)
fr,fo=asset('plaster-ceiling-panel','factory',(0,1,5.01),scale=(4.15,6.15,1));assign_mat(fo,DARK);FACTORY_MODULES.append(fr)
# Clean room modules: 8m wide x12m deep, 4.6m tall.
floor,fobs=asset('porcelain-tile-floor-panel','clean',(0,1,-.19995729),scale=(4,6,1));assign_mat(fobs,FLOOR)
back,bobs=asset('gallery-wall','clean',(0,7,0),scale=(2.17,1,1.15));assign_mat(bobs,CONC)
left,lobs=asset('gallery-wall','clean',(-4,1,0),scale=(3.25,1,1.15),rot=math.pi/2);assign_mat(lobs,CONC)
right,robs=asset('gallery-wall','clean',(4,1,0),scale=(3.25,1,1.15),rot=math.pi/2);assign_mat(robs,CONC)
roof,rpobs=asset('plaster-ceiling-panel','clean',(0,1,4.54),scale=(4,6,1));assign_mat(rpobs,CONC)
# Ceiling geometry derived from downloaded architectural kit, includes actual tube fixtures.
fixture,fiobs=asset('warehouse','clean',(0,1,0),scale=(.20,.45,.45))
for ob in list(fiobs):
 if ob.type=='MESH' and ob.name.split('.')[0] not in ['structure']:
  bpy.data.objects.remove(ob,do_unlink=True);fiobs.remove(ob)
bpy.context.view_layer.update()
for ob in fiobs:
 if ob.type!='MESH':continue
 inv=ob.matrix_world.inverted();bm=bmesh.new();bm.from_mesh(ob.data)
 delete=[f for f in bm.faces if sum((ob.matrix_world@v.co).z for v in f.verts)/len(f.verts)<3.75]
 bmesh.ops.delete(bm,geom=delete,context='FACES')
 for v in bm.verts:
  w=ob.matrix_world@v.co;w.z=4.35+(w.z-4.35)*.20;v.co=inv@w
 bm.to_mesh(ob.data);bm.free()
 if ob.name.startswith('structure'):assign_mat([ob],DARK)
# Select existing long frame members as a sparse overhead conduit layout.
for ob in fiobs:
 if ob.type!='MESH' or not ob.name.startswith('structure'):continue
 comps=mesh_components(ob.data);parts={}
 for v in ob.data.vertices:parts.setdefault(comps[v.index],[]).append(ob.matrix_world@v.co)
 xs=[];ys=[];bounds={}
 for ci,pts in parts.items():
  lo=Vector(tuple(min(v[i]for v in pts)for i in range(3)));hi=Vector(tuple(max(v[i]for v in pts)for i in range(3)));d=hi-lo;mid=(hi+lo)/2;bounds[ci]=(d,mid)
  if d.x>6 and d.y<.3:ys.append(mid.y)
  if d.y>9 and d.x<.3:xs.append(mid.x)
 chosen_x=[min(xs,key=lambda x:abs(x-target))for target in [-2.7,2.7]]if xs else[];chosen_y=[min(ys,key=lambda y:abs(y-target))for target in [-2,2,5.5]]if ys else[]
 keep={ci for ci,(d,mid)in bounds.items()if(d.x>6 and any(abs(mid.y-y)<.15 for y in chosen_y))or(d.y>9 and any(abs(mid.x-x)<.15 for x in chosen_x))}
 bm=bmesh.new();bm.from_mesh(ob.data);bm.verts.ensure_lookup_table();bad=[f for f in bm.faces if comps[f.verts[0].index]not in keep];bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(ob.data);bm.free()
 assign_mat([ob],DARK)
# One complete LED strip and housing extracted from a downloaded repair workshop,
# then instanced four times. No new light-fixture mesh is constructed.
LEDKIT,ledobs=asset('workshop-building','clean',(0,0,0),scale=1)
bpy.context.view_layer.update()
fitting=next(o for o in ledobs if o.type=='MESH'and o.name.split('.')[0]=='fittings');components=mesh_components(fitting.data);parts={}
for poly in fitting.data.polygons:parts.setdefault(components[poly.vertices[0]],[]).append(poly)
choices=[]
for ci,faces in parts.items():
 pts=[fitting.matrix_world@fitting.data.vertices[i].co for f in faces for i in f.vertices];lo=Vector(tuple(min(v[k]for v in pts)for k in range(3)));hi=Vector(tuple(max(v[k]for v in pts)for k in range(3)));d=hi-lo
 if any('lamp'==fitting.data.materials[f.material_index].name.split('.')[0]for f in faces)and d.y>1 and d.x<.3 and lo.z>3:choices.append((ci,lo,hi))
ci,lo,hi=min(choices,key=lambda x:abs((x[1].x+x[2].x)/2)+abs((x[1].y+x[2].y)/2+3.9)*.1);origin=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
for ob in list(ledobs):
 if ob.type!='MESH':continue
 if ob.name.split('.')[0]not in ['body','fittings']:bpy.data.objects.remove(ob,do_unlink=True);ledobs.remove(ob);continue
 bm=bmesh.new();bm.from_mesh(ob.data);bad=[]
 for f in bm.faces:
  w=sum((ob.matrix_world@v.co for v in f.verts),Vector())/len(f.verts)
  if not(lo.x-.08<w.x<hi.x+.08 and lo.y-.08<w.y<hi.y+.08 and lo.z-.01<w.z<hi.z+.15):bad.append(f)
 bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(ob.data);bm.free();matrix=ob.matrix_world.copy();ob.parent=LEDKIT;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Translation(-origin)@matrix
 ob['derivation']='Existing workshop LED strip/housing extracted and reused on ceiling'
LEDKIT.location=(0,-2,4.16);LEDKIT.rotation_euler[2]=math.pi/2;LEDKIT.parent=fixture;LEDKIT.matrix_parent_inverse=fixture.matrix_world.inverted()
for i,loc in enumerate([(0,1.5,4.16),(-1.7,5.0,4.16),(1.7,5.0,4.16)]):
 clone=LEDKIT.copy();GROUPS['clean'].objects.link(clone);clone.location=loc;mapping={LEDKIT:clone}
 for old in LEDKIT.children_recursive:
  ob=old.copy();ob.data=old.data;GROUPS['clean'].objects.link(ob);mapping[old]=ob;ob.parent=mapping.get(old.parent,clone)
# Gym/detail assets are loaded at real-world scale and individually placed.
power,pwobs=asset('power-rack','clean',(-2.5,5.4,0),scale=1.05)
bench,bnobs=asset('weight-bench','clean',(-2.45,4.4,0),rot=0)
dumb,dmobs=asset('dumbbell-rack','clean',(-3.1,3.35,0),scale=.95,rot=math.pi/2)
# The two loose foreground weights reuse complete dumbbell meshes from the rack.
for i,src in enumerate([o for o in dmobs if o.type=='MESH' and '10kg' in o.name][:2]):
 ob=src.copy();ob.data=src.data;GROUPS['clean'].objects.link(ob);ob.name='Loose floor dumbbell source '+str(i);ob.parent=None
 pts=[src.matrix_world@Vector(v)for v in src.bound_box];shift=Vector(((min(v.x for v in pts)+max(v.x for v in pts))/2,(min(v.y for v in pts)+max(v.y for v in pts))/2,min(v.z for v in pts)))
 ob.matrix_world=Matrix.Translation(Vector((-1.35-i*.23,4.9-i*.35,.015)))@Matrix.Rotation(.45+i*.18,4,'Z')@Matrix.Translation(-shift)@src.matrix_world;ob['derivation']='Existing dumbbell source mesh reused loose on floor'
matfloor,mfobs=asset('playground-rubber-safety-floor','clean',(-2.5,5.7,-.015),scale=(.28,.28,.28));assign_mat(mfobs,DARK)
bed,bdobs=asset('rumpled-single-bed','clean',(.25,5.7,0),scale=(1.8,1,.58));tint_textures(bdobs,(.45,.47,.48),.75)
bpy.context.view_layer.update()
for ob in bdobs:
 if ob.type!='MESH':continue
 if ob.name.startswith('frame'):
  bm=bmesh.new();bm.from_mesh(ob.data);bad=[f for f in bm.faces if sum((ob.matrix_world@v.co).z for v in f.verts)/len(f.verts)>.28];bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(ob.data);bm.free();assign_mat([ob],DARK)
 else:
  for ma in ob.data.materials:
   if ma and ma.use_nodes:
    bs=ma.node_tree.nodes.get('Principled BSDF')
    if bs and bs.inputs['Base Color'].is_linked:
     nd=ma.node_tree.nodes;lk=ma.node_tree.links;src=bs.inputs['Base Color'].links[0].from_socket;hs=nd.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=0;hs.inputs['Value'].default_value=.8;lk.new(src,hs.inputs['Color']);lk.new(hs.outputs[0],bs.inputs['Base Color'])
    elif bs:bs.inputs['Base Color'].default_value=(.24,.255,.27,1);bs.inputs['Roughness'].default_value=.87
desk,dsobs=asset('office-desk','clean',(2.8,4.2,0),scale=(1.2,1.1,1.04),rot=-math.pi/2)
chair,chobs=asset('office-chair','clean',(2.0,3.3,0),rot=-.6)
bpy.context.view_layer.update()
MONITOR_MAT=flat('V2 teal flowing desktop screen',(.02,.23,.28));nd=MONITOR_MAT.node_tree.nodes;lk=MONITOR_MAT.node_tree.links;em=next(n for n in nd if n.type=='EMISSION');wave=nd.new('ShaderNodeTexWave');wave.wave_type='BANDS';wave.bands_direction='DIAGONAL';wave.inputs['Scale'].default_value=1.8;wave.inputs['Distortion'].default_value=8;ramp=nd.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.004,.04,.08,1);ramp.color_ramp.elements[1].color=(.22,.75,.72,1);lk.new(wave.outputs['Color'],ramp.inputs[0]);lk.new(ramp.outputs['Color'],em.inputs[0])
screens=[o for o in dsobs if o.type=='MESH' and o.name.split('.')[0]=='screen']
for screen in screens:
 points=[screen.matrix_world@Vector(v)for v in screen.bound_box];cx=(min(v.x for v in points)+max(v.x for v in points))/2;cy=(min(v.y for v in points)+max(v.y for v in points))/2;sy0=min(v.y for v in points)-.08;sy1=max(v.y for v in points)+.08
 for body in dsobs:
  if body.type!='MESH' or body==screen:continue
  comps=mesh_components(body.data);parts={}
  for v in body.data.vertices:parts.setdefault(comps[v.index],[]).append(body.matrix_world@v.co)
  doomed=set()
  for ci,pts in parts.items():
   lo=[min(v[i]for v in pts)for i in range(3)];hi=[max(v[i]for v in pts)for i in range(3)];mid=[(a+b)/2 for a,b in zip(lo,hi)]
   if mid[2]>.86 and abs(mid[0]-cx)<.25 and abs(mid[1]-cy)<.45:doomed.add(ci)
  bm=bmesh.new();bm.from_mesh(body.data);bm.verts.ensure_lookup_table();bad=[]
  for f in bm.faces:
   w=sum((body.matrix_world@v.co for v in f.verts),Vector())/len(f.verts)
   if comps[f.verts[0].index]in doomed or (w.z>.88 and abs(w.x-cx)<.25 and sy0<w.y<sy1):bad.append(f)
  bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(body.data);bm.free()
 bpy.data.objects.remove(screen,do_unlink=True)
MONITOR,moobs=asset('desktop-monitor','clean',(2.98,4.2,.79),scale=(1.7,1,1.1),rot=-math.pi/2)
bpy.context.view_layer.update()
for ob in moobs:
 if ob.type!='MESH' or ob.name.split('.')[0]not in ['display','screen']:continue
 matrix=ob.matrix_world.copy();inv=matrix.inverted();bm=bmesh.new();bm.from_mesh(ob.data)
 edges=[e for e in bm.edges if ((matrix@e.verts[0].co)-(matrix@e.verts[1].co)).length>.065]
 bmesh.ops.subdivide_edges(bm,edges=edges,cuts=10,use_grid_fill=True)
 for v in bm.verts:
  w=matrix@v.co;d=w.y-4.2;w.x-=d*d*.30
  if ob.name.split('.')[0]=='screen':w.x-=.022
  v.co=inv@w
 bm.to_mesh(ob.data);bm.free()
 if ob.name.split('.')[0]=='screen':assign_mat([ob],MONITOR_MAT)
 ob['derivation']='Complete existing desktop monitor display and casing bent together; existing UV preserved'
asset('smartphone','clean',(2.6,4.45,.80),scale=1,rot=.4)
asset('lying-book-stack','clean',(2.75,4.8,.79),scale=.45,rot=.2)
for pos in [(2.82,3.4,.8),(2.82,5.0,.8)]:asset('bookshelf-speaker','clean',pos,scale=.48,rot=-math.pi/2)
plant,plobs=asset('potted-houseplant','clean',(2.9,5.1,.8),scale=.24)
tyres,tyobs=asset('race-tyre-stack','clean',(-3.4,.5,0),scale=1.15)
CAR,carobs=asset('nissan_gtr_r35','clean',(1.2,-.6,.03),scale=1.0,rot=math.pi)
# Existing CC-BY Nissan body geometry and UV maps retained; metallic silver repaint.
for o in carobs:
 if o.type=='MESH':
  for slot in o.material_slots:
   m=slot.material
   if not m or not m.use_nodes:continue
   bs=m.node_tree.nodes.get('Principled BSDF')
   if bs:
    color=bs.inputs['Base Color'].default_value
    if m.name.startswith('r35_paint'):
     new=m.copy();slot.material=new;nb=new.node_tree.nodes.get('Principled BSDF');nb.inputs['Base Color'].default_value=(.28,.30,.32,1);nb.inputs['Metallic'].default_value=.72;nb.inputs['Roughness'].default_value=.32;nb.inputs['Coat Weight'].default_value=.3
for ob in carobs:
 if ob.type!='MESH':continue
 if 'taillightglass' in ob.name:
  for slot in ob.material_slots:
   if slot.material:
    ma=slot.material.copy();slot.material=ma;bs=ma.node_tree.nodes.get('Principled BSDF')
    if bs:bs.inputs['Base Color'].default_value=(.60,.60,.60,1);bs.inputs['Alpha'].default_value=.10;bs.inputs['Roughness'].default_value=.06
 elif 'taillight_' in ob.name:
  for slot in ob.material_slots:
   if slot.material and 'taillight_2017' in slot.material.name:
    ma=slot.material.copy();slot.material=ma;nd=ma.node_tree.nodes;lk=ma.node_tree.links;bs=nd.get('Principled BSDF')
    if bs and bs.inputs['Base Color'].is_linked:
     src=bs.inputs['Base Color'].links[0].from_socket;lk.new(src,bs.inputs['Emission Color']);bs.inputs['Emission Strength'].default_value=.35;bs.inputs['Metallic'].default_value=.2;bs.inputs['Roughness'].default_value=.25
# Existing electric-GT active spoiler becomes the R35 rear wing; all source mesh retained.
SPOILER,spobs=asset('electric-gt','clean',(0,0,0),scale=1)
bpy.context.view_layer.update()
for ob in list(spobs):
 if ob.type=='MESH' and 'spoiler_mesh' not in ob.name:bpy.data.objects.remove(ob,do_unlink=True);spobs.remove(ob)
wingmesh=next(ob for ob in spobs if ob.type=='MESH');matrix=wingmesh.matrix_world.copy();wingmesh.parent=None;wingmesh.matrix_world=matrix
pts=[matrix@Vector(v)for v in wingmesh.bound_box];origin=Vector(((min(p.x for p in pts)+max(p.x for p in pts))/2,(min(p.y for p in pts)+max(p.y for p in pts))/2,min(p.z for p in pts)))
wingmesh.parent=CAR;wingmesh.matrix_parent_inverse=Matrix.Identity(4);wingmesh.matrix_basis=Matrix.Translation(Vector((0,1.96,1.0)))@Matrix.Diagonal((1.6,1.4,1.8,1))@Matrix.Translation(-origin)@matrix;assign_mat([wingmesh],DARK);wingmesh['derivation']='Existing electric-GT spoiler mesh rescaled as R35 rear wing'
CAR2,car2obs=asset('honda_nsx_1990','clean',(0,0,0),scale=1.47)
bpy.context.view_layer.update()
for ob in car2obs:
 if ob.type!='MESH':continue
 # Existing roof and side glazing removed as a documented targa conversion.
 bm=bmesh.new();bm.from_mesh(ob.data)
 bad=[]
 for f in bm.faces:
  w=sum((ob.matrix_world@v.co for v in f.verts),Vector())/len(f.verts)
  glass=any(m and ('Material.004'==m.name or 'Material.005'==m.name)for m in ob.data.materials)
  if (w.z>.95 and -.30<w.y<.88) or (glass and w.z>.74 and w.y>-.30):bad.append(f)
 bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(ob.data);bm.free()
 ob['derivation']='Original NSX mesh; roof section removed for targa, white source paint retained'
# The NSX interior reuses the original R35 seats, independently modified inside V2.
bpy.context.view_layer.update();cinv=CAR.matrix_world.inverted()
for side,x in [('FL',-.27),('FR',.27)]:
 parts=[ob for ob in carobs if ob.type=='MESH' and ('r35_seat_'+side+'_2017') in ob.name]
 if not parts:continue
 pts=[cinv@ob.matrix_world@Vector(v)for ob in parts for v in ob.bound_box];origin=Vector(((min(v.x for v in pts)+max(v.x for v in pts))/2,(min(v.y for v in pts)+max(v.y for v in pts))/2,min(v.z for v in pts)))
 for src in parts:
  ob=src.copy();ob.data=src.data.copy();GROUPS['clean'].objects.link(ob);ob.name='NSX reused licensed seat '+side+' '+src.name;ob.parent=CAR2;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Translation(Vector((x,.12,.22)))@Matrix.Scale(.65,4)@Matrix.Translation(-origin)@cinv@src.matrix_world
  for slot in ob.material_slots:
   if slot.material and 'leather' in slot.material.name:
    ma=slot.material.copy();slot.material=ma;bs=ma.node_tree.nodes.get('Principled BSDF')
    if bs:
     for link in list(bs.inputs['Base Color'].links):ma.node_tree.links.remove(link)
     bs.inputs['Base Color'].default_value=(.48,.008,.012,1);bs.inputs['Roughness'].default_value=.5
  ob['derivation']='Existing licensed R35 seat geometry reused in edited NSX; red leather repaint'
CAR2.location=(-1.35,-.5,0);CAR2.rotation_euler[2]=math.pi
CLEAN_FURNITURE=[o for o in GROUPS['clean'].objects if o.parent is None and o not in [floor,back,left,right,roof,fixture]]
# Ruin shell with genuinely modelled damaged roof, broken windows and detailed rubble.
RUIN,ruobs=asset('abandoned-warehouse','ruin',(0,1,0),scale=(.42,.43,.5))
for o in list(ruobs):
 if 'mezzanine' in o.name.lower():bpy.data.objects.remove(o,do_unlink=True);ruobs.remove(o)
bpy.context.view_layer.update()
floor_points=[ob.matrix_world@ob.data.vertices[i].co for ob in ruobs if ob.type=='MESH'for poly in ob.data.polygons if poly.material_index<len(ob.data.materials)and ob.data.materials[poly.material_index]and 'floor_abandoned-warehouse'in ob.data.materials[poly.material_index].name for i in poly.vertices]
RUIN_FLOOR_SHIFT=sum(v.z for v in floor_points)/len(floor_points);RUIN.location.z-=RUIN_FLOOR_SHIFT;bpy.context.view_layer.update();print('RUIN_FLOOR_CORRECTION',RUIN_FLOOR_SHIFT,flush=True)
OLD_RUIN_FLOORS=[]
for ob in list(ruobs):
 if ob.type!='MESH':continue
 indices={i for i,ma in enumerate(ob.data.materials)if ma and'floor_abandoned-warehouse'in ma.name}
 if not indices:continue
 old=ob.copy();old.data=ob.data.copy();GROUPS['ruin'].objects.link(old);old.name='Separated existing ruin floor';OLD_RUIN_FLOORS.append(old);ruobs.append(old);old['derivation']='Original warehouse floor faces separated for cleanup visibility animation'
 bm=bmesh.new();bm.from_mesh(old.data);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index not in indices],context='FACES');bm.to_mesh(old.data);bm.free()
 bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in indices],context='FACES');bm.to_mesh(ob.data);bm.free()
CLEANUP_FLOOR=floor.copy();CLEANUP_FLOOR.name='Existing floor panel after debris cleanup';GROUPS['ruin'].objects.link(CLEANUP_FLOOR);mapping={floor:CLEANUP_FLOOR};cleanup_obs=[]
for old in floor.children_recursive:
 ob=old.copy();ob.data=old.data.copy()if old.data else None;GROUPS['ruin'].objects.link(ob);mapping[old]=ob;ob.parent=mapping.get(old.parent,CLEANUP_FLOOR);cleanup_obs.append(ob);ob['derivation']='Existing floor panel reused under cleaned room before final floor finishing'
assign_mat(cleanup_obs,concrete('V2 swept dusty concrete',(.39,.37,.32),22,.88))
ROTTEN_WALL=concrete('V2 decayed green plaster',(.32,.335,.23),25,.9)
ROTTEN=concrete('V2 rotten plaster over existing roof',(.29,.30,.24),38,.94)
for ma in [ROTTEN,ROTTEN_WALL]:
 nd=ma.node_tree.nodes;lk=ma.node_tree.links;tc=nd.new('ShaderNodeTexCoord');tc.object=TEXSPACE;noise=next(n for n in nd if n.type=='TEX_NOISE');lk.new(tc.outputs['Object'],noise.inputs['Vector']);bs=nd.get('Principled BSDF')
 mold=nd.new('ShaderNodeTexNoise');mold.inputs['Scale'].default_value=2.5 if ma==ROTTEN else 1.55;mold.inputs['Detail'].default_value=5;mold.inputs['Roughness'].default_value=.78;lk.new(tc.outputs['Object'],mold.inputs['Vector']);ramp=nd.new('ShaderNodeValToRGB');ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1]);ramp.color_ramp.elements[0].position=.27;ramp.color_ramp.elements[0].color=(.009,.014,.006,1)
 for pos,col in [(.41,(.045,.058,.023)),(.49,(.19,.205,.10)),(.57,(.36,.355,.24)),(.65,(.58,.55,.41)),(.76,(.73,.71,.61))]:ramp.color_ramp.elements.new(pos).color=(*col,1)
 lk.new(mold.outputs['Fac'],ramp.inputs[0]);lk.new(ramp.outputs[0],bs.inputs['Base Color']);crack=nd.new('ShaderNodeTexVoronoi');crack.feature='DISTANCE_TO_EDGE';crack.inputs['Scale'].default_value=7;lk.new(tc.outputs['Object'],crack.inputs['Vector']);bump=nd.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.35;bump.inputs['Distance'].default_value=.055;lk.new(crack.outputs['Distance'],bump.inputs['Height']);old=bs.inputs['Normal'].links[0].from_socket if bs.inputs['Normal'].is_linked else None
 if old:lk.new(old,bump.inputs['Normal'])
 lk.new(bump.outputs[0],bs.inputs['Normal'])
for o in ruobs:
 if o.type!='MESH':continue
 inv=o.matrix_world.inverted()
 if o.name.lower().startswith('roof'):
  for v in o.data.vertices:
   w=o.matrix_world@v.co;w.z=4.05+.025*math.sin(w.x*2+w.y);v.co=inv@w
  o.data.materials.clear();o.data.materials.append(ROTTEN)
 elif o.name.lower().startswith('structure'):
  bm=bmesh.new();bm.from_mesh(o.data)
  remove=[f for f in bm.faces if sum((o.matrix_world@v.co).z for v in f.verts)/len(f.verts)>3.7 or (f.material_index<len(o.data.materials) and 'lamp' in o.data.materials[f.material_index].name.lower())]
  bmesh.ops.delete(bm,geom=remove,context='FACES');bm.to_mesh(o.data);bm.free()
 for slot in o.material_slots:
  if slot.material and any(k in slot.material.name.lower() for k in ['brick_','wall_high_','wall_low_']):slot.material=ROTTEN_WALL
 for ma in o.data.materials:
  if ma and 'lamp' in ma.name.lower() and ma.use_nodes:
   bs=ma.node_tree.nodes.get('Principled BSDF')
   if bs:bs.inputs['Emission Strength'].default_value=0

for ob in ruobs:
 if ob.type!='MESH' or not ob.name.startswith('structure'):continue
 comps=mesh_components(ob.data);groups={}
 for v in ob.data.vertices:groups.setdefault(comps[v.index],[]).append(ob.matrix_world@v.co)
 lamp_components=set()
 for ci,points in groups.items():
  lo=[min(v[i]for v in points)for i in range(3)];hi=[max(v[i]for v in points)for i in range(3)]
  if hi[0]-lo[0]<.8 and hi[1]-lo[1]<.8 and lo[2]>2.4:lamp_components.add(ci)
 bm=bmesh.new();bm.from_mesh(ob.data);bm.verts.ensure_lookup_table();bad=[f for f in bm.faces if comps[f.verts[0].index]in lamp_components];bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(ob.data);bm.free()
OLD_ROOFS=[o for o in ruobs if o.type=='MESH' and o.name.lower().startswith('roof')];OLD_ROOF_BASE={o.name:o.matrix_world.copy()for o in OLD_ROOFS}
# Reuse the imported warehouse window mesh as the cleaned tall factory windows.
for src in ruobs:
 if src.type=='MESH' and src.name.split('.')[0]=='windows':
  ob=src.copy();ob.data=src.data.copy();ob.name='Clean side windows from abandoned warehouse';GROUPS['clean'].objects.link(ob);ob.parent=None;ob.matrix_world=src.matrix_world.copy();inv=ob.matrix_world.inverted()
  bm=bmesh.new();bm.from_mesh(ob.data)
  bad=[f for f in bm.faces if sum((ob.matrix_world@v.co).x for v in f.verts)/len(f.verts)<3]
  bmesh.ops.delete(bm,geom=bad,context='FACES')
  for v in bm.verts:
   w=ob.matrix_world@v.co;w.x=3.87+(w.x-4.2)*.18;w.z=.95+(w.z-(1.60-RUIN_FLOOR_SHIFT))*2.5;v.co=inv@w
  bm.to_mesh(ob.data);bm.free()
  for slot in ob.material_slots:
   if slot.material:
    slot.material=pbr('V2 clean industrial window glass',(.055,.075,.09),.18,.4) if 'glass' in slot.material.name else DARK
  ob['derivation']='Copied existing window source, removed opposite wall windows, rescaled tall, cleaned material'
  exterior=ob.copy();exterior.data=ob.data.copy();GROUPS['factory'].objects.link(exterior);exterior.name='Existing industrial windows on factory facade';exterior.location.x+=.24;exterior['derivation']='Copy of edited original industrial windows on exterior facade'

# R08 clean-only glazing repair: duplicate one intact pane from the same
# downloaded window mesh into its measured mullion openings; no authored mesh.
_r08_glass_report={'source_asset':'abandoned-warehouse','source_url':source_url('abandoned-warehouse'),'original_sha256':hashlib.sha256((ASSETS/'abandoned-warehouse.glb').read_bytes()).hexdigest(),'scope':'Only the private clean window copy; original ruin and exterior copies unchanged','objects':[]}
for _window in [o for o in GROUPS['clean'].objects if o.type=='MESH'and o.name.startswith('Clean side windows')]:
 _window.data=_window.data.copy();_matrix=_window.matrix_world.copy();_inv=_matrix.inverted();_components=mesh_components(_window.data)
 _glass_indices={i for i,m in enumerate(_window.data.materials)if m and'glass'in m.name.lower()};_glass_parts={}
 for _poly in _window.data.polygons:
  if _poly.material_index in _glass_indices:_glass_parts.setdefault(_components[_poly.vertices[0]],[]).append(_poly)
 _templates=[(ci,fs)for ci,fs in _glass_parts.items()if len(fs)==2];_template_id,_template_faces=min(_templates,key=lambda pair:pair[0]);_template_face_ids={f.index for f in _template_faces};_glass_material=_window.data.materials[_template_faces[0].material_index]
 _tp=[_matrix@_window.data.vertices[i].co for f in _template_faces for i in f.vertices];_tlo=Vector(tuple(min(v[k]for v in _tp)for k in range(3)));_thi=Vector(tuple(max(v[k]for v in _tp)for k in range(3)))
 _rows=sorted({(round(min((_matrix@_window.data.vertices[i].co).z for f in fs for i in f.vertices),5),round(max((_matrix@_window.data.vertices[i].co).z for f in fs for i in f.vertices),5))for fs in _glass_parts.values()})
 _bars=[]
 for _poly in _window.data.polygons:
  if _poly.material_index in _glass_indices:continue
  _pts=[_matrix@_window.data.vertices[i].co for i in _poly.vertices];_lo=[min(v[k]for v in _pts)for k in range(3)];_hi=[max(v[k]for v in _pts)for k in range(3)]
  if _hi[2]-_lo[2]>2.4 and .002<_hi[1]-_lo[1]<.08:_bars.append((_lo[1],_hi[1]))
 _merged=[]
 for _lo,_hi in sorted(_bars):
  if _merged and _lo<=_merged[-1][1]+.0001:_merged[-1][1]=max(_hi,_merged[-1][1])
  else:_merged.append([_lo,_hi])
 _columns=[[a[1],b[0]]for a,b in zip(_merged,_merged[1:])if .13<b[0]-a[1]<.19]
 assert len(_columns)==48 and len(_rows)==5,('Unexpected original window grid',len(_columns),len(_rows))
 _panes=_window.copy();_panes.data=_window.data.copy();_panes.name='Clean intact glass panes copied from original window';GROUPS['clean'].objects.link(_panes);_panes['derivation']='An intact two-triangle pane from original abandoned-warehouse window duplicated/scaled into measured 48x5 mullion grid; no new from-scratch mesh.'
 _bm=bmesh.new();_bm.from_mesh(_panes.data);_bm.faces.ensure_lookup_table();bmesh.ops.delete(_bm,geom=[f for f in _bm.faces if f.index not in _template_face_ids],context='FACES')
 _unused=[v for v in _bm.verts if not v.link_faces];bmesh.ops.delete(_bm,geom=_unused,context='VERTS');_original=list(_bm.verts)+list(_bm.edges)+list(_bm.faces);_original_vertices=list(_bm.verts)
 for _y0,_y1 in _columns:
  for _z0,_z1 in _rows:
   _new=bmesh.ops.duplicate(_bm,geom=_original)['geom']
   for _v in [v for v in _new if isinstance(v,bmesh.types.BMVert)]:
    _w=_matrix@_v.co;_w.y=_y0+(_w.y-_tlo.y)/(_thi.y-_tlo.y)*(_y1-_y0);_w.z=_z0+(_w.z-_tlo.z)/(_thi.z-_tlo.z)*(_z1-_z0);_v.co=_inv@_w
 bmesh.ops.delete(_bm,geom=_original_vertices,context='VERTS');_bm.to_mesh(_panes.data);_bm.free();assign_mat([_panes],_glass_material)
 _bm=bmesh.new();_bm.from_mesh(_window.data);bmesh.ops.delete(_bm,geom=[f for f in _bm.faces if f.material_index in _glass_indices],context='FACES');_bm.to_mesh(_window.data);_bm.free()
 _record={'frame_mesh':_window.name,'pane_mesh':_panes.name,'source_intact_component':_template_id,'source_template_faces':len(_template_faces),'source_template_vertices':len(_original_vertices),'original_intact_panes':len(_templates),'original_broken_panes':len(_glass_parts)-len(_templates),'original_missing_panes':len(_columns)*len(_rows)-len(_glass_parts),'columns':_columns,'rows':_rows,'new_complete_panes':len(_columns)*len(_rows),'copied_pane_vertices':len(_panes.data.vertices),'copied_pane_faces':len(_panes.data.polygons)};_r08_glass_report['objects'].append(_record)
 PROVENANCE.append({'instance':_panes.name,'source':source_url('abandoned-warehouse'),'source_asset':'abandoned-warehouse','license':'CC0-1.0','objects':[_panes.name],'operations':['copy existing intact glass pane','reuse within existing measured window grid','private clean-only replacement of broken/missing glazing']})
json.dump(_r08_glass_report,open(OUT/'R08_CLEAN_WINDOWS_DERIVATION.json','w'),indent=2)
# END R08 clean-only glazing repair.

wreck,wrobs=asset('wrecked-sedan','ruin',(-1.9,-1.7,0),scale=1,rot=.18)
wreck2,wr2obs=asset('wrecked-sedan','ruin',(-2.5,2.0,0),scale=.95,rot=-.15)
DEBRIS=[]
for i in range(7):
 rr,oo=asset('rubble-heap-small','ruin',((-2.8+(i%3)*2.4),-3.2+(i//3)*3.0,.03),scale=(.50,.62,.38),rot=i*.9);DEBRIS.append(rr)
# Scatter additional instances of the same existing rubble geometry at finer scale.
for i in range(63):
 src=DEBRIS[i%7];clone=src.copy();clone.name='Existing rubble scattered '+str(i);GROUPS['ruin'].objects.link(clone);mapping={src:clone}
 for old in src.children_recursive:
  ob=old.copy();ob.data=old.data;GROUPS['ruin'].objects.link(ob);mapping[old]=ob;ob.parent=mapping.get(old.parent,clone)
 clone.location=(random.uniform(-3.5,3.5),random.uniform(-4.8,5.5),.03);clone.scale=(.28+.12*random.random(),.3+.15*random.random(),.25);clone.rotation_euler[2]=random.random()*6.28;DEBRIS.append(clone)
# Existing machine-shop lathe and drill-press geometry, with modern enclosure removed.
MACHINE,mcobs=asset('cnc-machine-set','ruin',(0,0,0),scale=1)
bpy.context.view_layer.update()
for ob in mcobs:
 if ob.type!='MESH':continue
 bm=bmesh.new();bm.from_mesh(ob.data);bad=[f for f in bm.faces if sum((ob.matrix_world@v.co).x for v in f.verts)/len(f.verts)>.95];bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(ob.data);bm.free()
MACHINE.location=(3,2,0);MACHINE.scale=(.95,.95,.95);MACHINE.rotation_euler[2]=math.pi/2;tint_textures(mcobs,(.38,.36,.29),.75)
bpy.context.view_layer.update();machine_vertices=[];machine_faces=[];mi=MACHINE.matrix_world.inverted()
for ob in mcobs:
 if ob.type!='MESH':continue
 base=len(machine_vertices);machine_vertices.extend(mi@ob.matrix_world@v.co for v in ob.data.vertices);machine_faces.extend(tuple(base+i for i in poly.vertices)for poly in ob.data.polygons)
MACHINE_BVH=BVHTree.FromPolygons(machine_vertices,machine_faces)
def machine_grips(point):
 bpy.context.view_layer.update();inv=MACHINE.matrix_world.inverted();goals={}
 for side,dy in [('R',.15),('L',-.15)]:
  hit=None
  for z in [.8,.7,.9,.6]:
   origin=Vector((point.x-3,point.y-.65+dy,z));local,distance_normal,face,distance=MACHINE_BVH.ray_cast(inv@origin,(inv.to_3x3()@Vector((1,0,0))).normalized(),10)
   if local is not None:hit=MACHINE.matrix_world@local;break
  goals[side]=hit if hit is not None else Vector((point.x-.53,point.y-.65+dy,.8))
 return goals
ruin_back,rbobs=asset('gallery-wall','ruin',(0,7.1,0),scale=(2.17,1,1.05));assign_mat(rbobs,ROTTEN_WALL)
for pos in [(-2.7,3.8,0),(2.9,4.8,0)]:asset('steam-pipe-run','ruin',pos,scale=(.7,.7,1.1),rot=math.pi/2)
for i in range(9):
 iv,ivobs=asset('creeping-ivy','ruin',(-3.1+i*.8,1+(i%2)*2,3.6),scale=(.9,1.4,1),rot=i*.4);iv.rotation_euler[0]=math.pi/2
BROOM,broomobs=asset('witch-broom','props',(0,0,0),scale=1)
# Remote is repurposed from a small existing monitor/phone component (explicit derivation).
REMOTE,remoteobs=asset('desktop-monitor','props',(0,0,0),scale=(.14,.14,.22)) if (DECODED/'desktop-monitor.glb').exists() else asset('bookshelf-speaker','props',(0,0,0),scale=(.28,.15,.35))
for o in list(remoteobs):
 if o.type=='MESH' and any(x in o.name.lower() for x in ['stand','cable']):bpy.data.objects.remove(o,do_unlink=True);remoteobs.remove(o)
# Light rigs; environment groups are visible only for relevant shots.
ROOMLIGHTS=[]
for y in [-2,2,5.5]:ROOMLIGHTS.append(light('Garage soft strip '+str(y),'AREA',(0,y,4.35),200,(1,.99,.96),4))
WINDOWLIGHT=light('Daylight entering broken factory windows','AREA',(6,1,3.8),1700,(1,.96,.87),6);WINDOWLIGHT.rotation_euler=(Vector((0,1,1.5))-WINDOWLIGHT.location).to_track_quat('-Z','Y').to_euler()
camd=bpy.data.cameras.new('Camera');CAM=bpy.data.objects.new('Camera',camd);S.collection.objects.link(CAM);S.camera=CAM;camd.lens=35;camd.sensor_width=36;camd.clip_end=250;camd.clip_start=.03
# Camera helper targets are numeric animation parameters only, not model primitives.
def camera(loc,target,lens=35):
 CAM.location=loc;CAM.rotation_euler=(Vector(target)-CAM.location).to_track_quat('-Z','Y').to_euler();CAM.data.lens=lens;CAM.data.dof.use_dof=True;CAM.data.dof.focus_distance=(Vector(target)-CAM.location).length;CAM.data.dof.aperture_fstop=6

# R08 isolated roof-only candidate: edit a pristine existing free plaster panel.
# The original source model, every non-ruin surface, and global RNG are preserved.
_r08_rng_state=random.getstate()
_r08_projection_data=bpy.data.cameras.new('R08 aperture-layout projection only')
_r08_projection_data.lens=23;_r08_projection_data.sensor_width=36
_r08_projection=bpy.data.objects.new('R08 temporary projection camera',_r08_projection_data)
_r08_pos=Vector((.2,-6.0,2.4));_r08_target=Vector((0,2.4,1.95))
_r08_projection.matrix_world=Matrix.Translation(_r08_pos)@(_r08_target-_r08_pos).to_track_quat('-Z','Y').to_matrix().to_4x4()
_r08_frame=_r08_projection_data.view_frame(scene=S)
_r08_minx=min(v.x for v in _r08_frame);_r08_maxx=max(v.x for v in _r08_frame)
_r08_miny=min(v.y for v in _r08_frame);_r08_maxy=max(v.y for v in _r08_frame);_r08_z=_r08_frame[0].z

def r08_on_roof(x,y):
 direction=_r08_projection.matrix_world.to_3x3()@Vector((_r08_minx+x*(_r08_maxx-_r08_minx),_r08_miny+(1-y)*(_r08_maxy-_r08_miny),_r08_z))
 return _r08_pos+direction*((4.05-_r08_pos.z)/direction.z)

# Four compact irregular apertures in the central cluster observed in the shot.
_r08_hole_centers=[(.365,.285,.020,.015),(.430,.300,.021,.015),(.490,.306,.023,.018),(.548,.284,.017,.013)]
_r08_profiles=[[(-1,.75),(-.5,.2),(-.60,-.8),(.85,-.05),(.25,.3),(.45,.5)],[(-.75,-.95),(.1,-.6),(.25,-.05),(.8,-.1),(.48,.8),(-.55,.72),(-.4,.1)],[(-.75,-1),(.2,-.7),(.45,-.15),(.8,.1),(.45,.9),(-.55,.65),(-.3,0)],[(-.6,.8),(-.45,-.3),(.25,-.8),(.15,.05),(.85,.5)]]
_r08_polygons=[[r08_on_roof(cx+dx*rx,cy+dy*ry)for dx,dy in profile]for (cx,cy,rx,ry),profile in zip(_r08_hole_centers,_r08_profiles)]
bpy.data.objects.remove(_r08_projection,do_unlink=True);bpy.data.cameras.remove(_r08_projection_data)

def r08_inside(point,polygon):
 inside=False;x,y=point.x,point.y
 for a,b in zip(polygon,polygon[1:]+polygon[:1]):
  if (a.y>y)!=(b.y>y) and x<(b.x-a.x)*(y-a.y)/(b.y-a.y)+a.x:inside=not inside
 return inside

R08_ROOF,R08_ROOF_OBS=asset('plaster-ceiling-panel','ruin',(0,2,4.05),scale=(9,13,1),name='R08 existing plaster panel roof')
bpy.context.view_layer.update();_r08_world=R08_ROOF.matrix_world.copy();R08_ROOF.parent=RUIN;R08_ROOF.matrix_world=_r08_world
R08_ROOF_MATERIAL=ROTTEN.copy();R08_ROOF_MATERIAL.name='R08 ruin-only original aged plaster shader copy'
_r08_audit={'source_asset':'plaster-ceiling-panel','source_url':source_url('plaster-ceiling-panel'),'original_sha256':'a01eed90289dd942cfb413eaa416e907d6cc7bdcb3d7dbc84c1b12a04c9452a5','method':'Existing imported plane cut by vertical bisect planes, then faces inside four jagged aperture polygons deleted; no mesh created from scratch.','fixed_camera_for_layout':{'location':list(_r08_pos),'target':list(_r08_target),'lens_mm':23},'normalized_aperture_centers':_r08_hole_centers,'world_aperture_polygons':[[list(v)for v in poly]for poly in _r08_polygons],'meshes':[]}
for ob in R08_ROOF_OBS:
 if ob.type!='MESH':continue
 ob.data=ob.data.copy();ob.name='roof_R08_existing_plaster_panel';matrix=ob.matrix_world.copy();inv=matrix.inverted();bm=bmesh.new();bm.from_mesh(ob.data);before={'vertices':len(bm.verts),'faces':len(bm.faces)}
 for polygon in _r08_polygons:
  for a,b in zip(polygon,polygon[1:]+polygon[:1]):
   edge=b-a;normal=Vector((edge.y,-edge.x,0));local_normal=(matrix.to_3x3().transposed()@normal).normalized()
   bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.000001,plane_co=inv@a,plane_no=local_normal,use_snap_center=False,clear_outer=False,clear_inner=False)
 doomed=[face for face in bm.faces if any(r08_inside(matrix@face.calc_center_median(),poly)for poly in _r08_polygons)]
 bmesh.ops.delete(bm,geom=doomed,context='FACES')
 # Scope repair: keep the source factory's front roof edge. The prior extended
 # front overhang entered S09's outdoor sightline; holes/back/sides stay fixed.
 bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.000001,plane_co=inv@Vector((0,-5.3,4.05)),plane_no=(matrix.to_3x3().transposed()@Vector((0,1,0))).normalized(),clear_inner=True,clear_outer=False)
 bmesh.ops.triangulate(bm,faces=list(bm.faces));after={'vertices':len(bm.verts),'faces':len(bm.faces),'world_min_y':min((matrix@v.co).y for v in bm.verts),'world_max_y':max((matrix@v.co).y for v in bm.verts)};bm.to_mesh(ob.data);bm.free();assign_mat([ob],R08_ROOF_MATERIAL)
 ob['derivation']='R08 ruin-only roof: original CC0 plaster panel bisected, four small irregular holes removed, existing aged shader copied; imported source topology edited.'
 ruobs.append(ob);_r08_audit['meshes'].append({'name':ob.name,'before':before,'after':after})
for ob in list(OLD_ROOFS):
 if ob in ruobs:ruobs.remove(ob)
 bpy.data.objects.remove(ob,do_unlink=True)
OLD_ROOFS=[ob for ob in R08_ROOF_OBS if ob.type=='MESH'];OLD_ROOF_BASE={ob.name:ob.matrix_world.copy()for ob in OLD_ROOFS}
random.setstate(_r08_rng_state);_r08_audit['rng_restored']=random.getstate()==_r08_rng_state;_r08_audit['front_edge_y']=-5.3
json.dump(_r08_audit,open(OUT/'R08_ROOF_DERIVATION.json','w'),indent=2)

# R08 S15/S16 isolated shot repair. All meshes remain existing licensed sources.
# A fresh existing gallery-wall module is visible only as the S15 left door jamb.
S15_PILLAR,S15_PILLAR_OBS=asset('gallery-wall','factory',(3.45180511,-7.85124779,-0.00000000),scale=(.6111111111,1,1.2),rot=2.63299346,name='S15 existing gallery wall door jamb')
assign_mat(S15_PILLAR_OBS,FACTORYMAT)
S15_BG_TREES=[o for o in GROUPS['street'].objects if o.type=='EMPTY'and o.parent is None and o.name.startswith(('plane-tree','silver-birch'))and o.location.y<-15];S15_TREE_BASE={o.name:o.location.copy()for o in S15_BG_TREES}
assert len(S15_BG_TREES)==3
for ob in S15_PILLAR_OBS:
 if ob.type=='MESH':ob['derivation']='S15-only instance of existing gallery-wall geometry; scaled and positioned as left doorway occluder, hidden in every other shot.'
# Additional authored face repaint on the same imported head UV, selected only S16.
_s16_face=H['mesh'].data.materials[6];_n=_s16_face.node_tree.nodes;_l=_s16_face.node_tree.links;_em=next(n for n in _n if n.type=='EMISSION');_old=_em.inputs[0].links[0].from_socket
_s16_uv=_n.new('ShaderNodeUVMap');_s16_uv.uv_map='V2FaceRepaint';_s16_scale=_n.new('ShaderNodeVectorMath');_s16_scale.operation='MULTIPLY';_s16_scale.inputs[1].default_value=(5,1,1);_l.new(_s16_uv.outputs[0],_s16_scale.inputs[0])
_s16_image=_n.new('ShaderNodeTexImage');_s16_image.image=bpy.data.images.load(str(ASSETS/'hero_face_confident_r08.png'));_s16_image.interpolation='Linear';_s16_image.extension='EXTEND';_l.new(_s16_scale.outputs[0],_s16_image.inputs['Vector'])
S16_FACE_SWITCH=_n.new('ShaderNodeMixRGB');S16_FACE_SWITCH.name='S16 only confident face selector';S16_FACE_SWITCH.inputs[0].default_value=0;_l.new(_old,S16_FACE_SWITCH.inputs[1]);_l.new(_s16_image.outputs[0],S16_FACE_SWITCH.inputs[2]);_l.new(S16_FACE_SWITCH.outputs[0],_em.inputs[0])
# Red control button is a material on the existing device screen, no added mesh.
S16_REMOTE_BUTTON=flat('S16 red button painted on existing device screen',(.008,.009,.01));_n=S16_REMOTE_BUTTON.node_tree.nodes;_l=S16_REMOTE_BUTTON.node_tree.links;_em=next(n for n in _n if n.type=='EMISSION');_uv=_n.new('ShaderNodeTexCoord');_dist=_n.new('ShaderNodeVectorMath');_dist.operation='DISTANCE';_dist.inputs[1].default_value=(.5,.5,0);_sep_button=_n.new('ShaderNodeSeparateXYZ');_combine_button=_n.new('ShaderNodeCombineXYZ');_l.new(_uv.outputs['Generated'],_sep_button.inputs[0]);_l.new(_sep_button.outputs['X'],_combine_button.inputs['X']);_l.new(_sep_button.outputs['Z'],_combine_button.inputs['Y']);_l.new(_combine_button.outputs[0],_dist.inputs[0]);_lt=_n.new('ShaderNodeMath');_lt.operation='LESS_THAN';_lt.inputs[1].default_value=.30;_l.new(_dist.outputs['Value'],_lt.inputs[0]);_mix=_n.new('ShaderNodeMixRGB');_mix.inputs[1].default_value=(.008,.009,.01,1);_mix.inputs[2].default_value=(.78,.005,.003,1);_l.new(_lt.outputs[0],_mix.inputs[0]);_l.new(_mix.outputs[0],_em.inputs[0])
for ob in remoteobs:
 if ob.type=='MESH'and ob.name.split('.')[0]=='screen':assign_mat([ob],S16_REMOTE_BUTTON)
 elif ob.type=='MESH':assign_mat([ob],DARK)
# Preserve the original shutter geometry and original appearance outside S16.
_s16_shutter_mat=DARK.copy();_s16_shutter_mat.name='S16 existing shutter rib shader';assign_mat([shutter_src],_s16_shutter_mat);_n=_s16_shutter_mat.node_tree.nodes;_l=_s16_shutter_mat.node_tree.links;_bs=_n.get('Principled BSDF');_tc=_n.new('ShaderNodeTexCoord');_tc.object=TEXSPACE;_sep=_n.new('ShaderNodeSeparateXYZ');_l.new(_tc.outputs['Object'],_sep.inputs[0]);_mul=_n.new('ShaderNodeMath');_mul.operation='MULTIPLY';_mul.inputs[1].default_value=84;_l.new(_sep.outputs['Z'],_mul.inputs[0]);_sin=_n.new('ShaderNodeMath');_sin.operation='SINE';_l.new(_mul.outputs[0],_sin.inputs[0]);_ramp=_n.new('ShaderNodeValToRGB');_ramp.color_ramp.elements[0].color=(.018,.021,.023,1);_ramp.color_ramp.elements[1].color=(.035,.041,.045,1);_l.new(_sin.outputs[0],_ramp.inputs[0]);S16_SHUTTER_SWITCH=_n.new('ShaderNodeMixRGB');S16_SHUTTER_SWITCH.name='S16 only shutter rib selector';S16_SHUTTER_SWITCH.inputs[0].default_value=0;S16_SHUTTER_SWITCH.inputs[1].default_value=_bs.inputs['Base Color'].default_value;_l.new(_ramp.outputs[0],S16_SHUTTER_SWITCH.inputs[2]);_l.new(S16_SHUTTER_SWITCH.outputs[0],_bs.inputs['Base Color']);S16_SHUTTER_BUMP=_n.new('ShaderNodeBump');S16_SHUTTER_BUMP.inputs['Strength'].default_value=0;S16_SHUTTER_BUMP.inputs['Distance'].default_value=.006;_l.new(_sin.outputs[0],S16_SHUTTER_BUMP.inputs['Height']);_l.new(S16_SHUTTER_BUMP.outputs[0],_bs.inputs['Normal'])
# END R08 S15/S16 isolated shot repair.

def arm_target(c,side,wrist,elbow_hint=(0,-1,0),palm=(0,0,1),fore_stretch=1):
 arm=c['arm'];upper=arm.pose.bones['upperarm_'+side];fore=arm.pose.bones['forearm_'+side];hand=arm.pose.bones['hand_'+side]
 shoulder=upper.parent.matrix@upper.parent.bone.matrix_local.inverted()@upper.bone.head_local if upper.parent else upper.bone.head_local.copy();w=Vector(wrist);delta=w-shoulder;l1=upper.bone.length;l2=fore.bone.length*fore_stretch;dist=max(.02,min(delta.length,l1+l2-.005));axis=delta.normalized();w=shoulder+axis*dist
 hint=Vector(elbow_hint);perp=(hint-axis*hint.dot(axis)).normalized();a=(l1*l1-l2*l2+dist*dist)/(2*dist);h=math.sqrt(max(.00001,l1*l1-a*a));elbow=shoulder+axis*a+perp*h
 for b,a0,a1 in [(upper,shoulder,elbow),(fore,elbow,w)]:
  restdir=(b.bone.tail_local-b.bone.head_local).normalized();q=restdir.rotation_difference((a1-a0).normalized())@b.bone.matrix_local.to_quaternion();b.matrix=Matrix.Translation(a0)@q.to_matrix().to_4x4()@Matrix.Diagonal((1,fore_stretch if b==fore else 1,1,1));bpy.context.view_layer.update()
 b=hand;restdir=(b.bone.tail_local-b.bone.head_local).normalized();q=restdir.rotation_difference(Vector(palm).normalized())@b.bone.matrix_local.to_quaternion();b.matrix=Matrix.Translation(w)@q.to_matrix().to_4x4();bpy.context.view_layer.update()

def pose(c,kind,t=0,expr=2):
 arm=c['arm']
 for b in arm.pose.bones:b.rotation_quaternion=(1,0,0,0);b.location=(0,0,0);b.scale=(1,1,1)
 arm.pose.bones['head'].rotation_quaternion=Quaternion((0,0,1),.04*math.sin(t*3))
 breath=.008*math.sin(t*3)
 goals={'R':(-.34,-.04,.93+breath),'L':(.34,-.04,.93+breath)};palms={'R':(0,-.1,-1),'L':(0,-.1,-1)}
 if kind=='cross':goals={'R':(.24,-.16,1.32),'L':(-.24,-.25,1.37)};palms={'R':(.2,1,.3),'L':(-.2,1,-.1)}
 elif kind in ['dismiss','remote']:goals['R']=(-.37,-.25,1.57+.025*math.sin(t*4));palms['R']=(0,0,1)
 elif kind=='shrug':goals={'R':(-.48,-.17,1.47+.025*math.sin(t*3)),'L':(.48,-.17,1.47+.025*math.sin(t*3))};palms={'R':(0,0,1),'L':(0,0,1)}
 elif kind=='temples':goals={'R':(-.22,-.1,1.7),'L':(.22,-.1,1.7)};palms={'R':(0,0,1),'L':(0,0,1)}
 elif kind=='grimace':goals={'R':(-.34,-.08,1.05),'L':(.34,-.08,1.05)}
 elif kind=='sweep':
  sway=.20*math.sin(t*10);goals={'R':(-.16+sway,-.35,1.18),'L':(.15+sway,-.3,1.02)};palms={'R':(0,0,-1),'L':(0,0,-1)}
  s=math.sin(t*24)
  for sd,sg in [('R',1),('L',-1)]:arm.pose.bones['thigh_'+sd].rotation_quaternion=Quaternion((1,0,0),sg*s*.32);arm.pose.bones['calf_'+sd].rotation_quaternion=Quaternion((1,0,0),max(0,sg*s)*.40)
 elif kind=='reach':goals={'R':(-.1,-.13,1.98),'L':(.15,-.15,1.85)};palms={'R':(0,0,1),'L':(0,0,1)}
 elif kind=='kneel':goals={'R':(-.18,-.44,1.0),'L':(.18,-.44,1.0)};palms={'R':(0,0,1),'L':(0,0,1)}
 elif kind=='push':goals={'R':(-.18,-.52,1.25),'L':(.18,-.52,1.25)};palms={'R':(0,0,1),'L':(0,0,1)}
 elif kind=='highfiveR':goals['R']=(-.36,-.12,1.89);palms['R']=(0,0,1)
 elif kind=='highfiveL':goals['L']=(.36,-.12,1.89);palms['L']=(0,0,1)
 elif kind=='walk':
  s=math.sin(t*14);goals['R']=(-.27,-s*.18,1.05);goals['L']=(.27,s*.18,1.05)
  for sd,sg in [('R',1),('L',-1)]:arm.pose.bones['thigh_'+sd].rotation_quaternion=Quaternion((1,0,0),sg*s*.42);arm.pose.bones['calf_'+sd].rotation_quaternion=Quaternion((1,0,0),max(0,sg*s)*.4)
 bpy.context.view_layer.update()
 for side in ['R','L']:arm_target(c,side,goals[side],(1 if side=='L' else -1,-.2,-.3),palms[side],1.18 if kind=='cross' else 1)
 if kind in ['cross','remote']:
  for b in arm.pose.bones:
   if b.name.startswith(('index','middle','pinky','ring')):b.rotation_quaternion=Quaternion((1,0,0),.65)
   elif b.name.startswith('thumb'):b.rotation_quaternion=Quaternion((1,0,0),.3)
 if kind in ['kneel','temples']:
  for sd in ['L','R']:
   th=arm.pose.bones['thigh_'+sd];calf=arm.pose.bones['calf_'+sd];foot=arm.pose.bones['foot_'+sd];hip=th.bone.head_local.copy();knee=Vector((hip.x,-.18,.48));ankle=Vector((hip.x,.20,.44));toe=ankle+Vector((0,.18,-.03))
   for b,a0,a1 in [(th,hip,knee),(calf,knee,ankle),(foot,ankle,toe)]:
    delta=a1-a0;rest=(b.bone.tail_local-b.bone.head_local).normalized();q=rest.rotation_difference(delta.normalized())@b.bone.matrix_local.to_quaternion();b.matrix=Matrix.Translation(a0)@q.to_matrix().to_4x4()@Matrix.Diagonal((1,delta.length/b.bone.length,1,1));bpy.context.view_layer.update()
 c['mapping'].inputs[1].default_value=(expr/5,0,0)

def crouch_contact(c,depth,lean):
 # Existing deform bones only: keep feet planted while the body absorbs impact.
 arm=c['arm'];c['root'].location.z=-depth
 arm.pose.bones['spine'].rotation_quaternion=Quaternion((1,0,0),lean*.45);arm.pose.bones['spine1'].rotation_quaternion=Quaternion((1,0,0),lean*.35);arm.pose.bones['chest'].rotation_quaternion=Quaternion((1,0,0),lean*.20);bpy.context.view_layer.update()
 for sd in ['L','R']:
  th=arm.pose.bones['thigh_'+sd];calf=arm.pose.bones['calf_'+sd];foot=arm.pose.bones['foot_'+sd];hip=th.bone.head_local.copy();knee=calf.bone.head_local+Vector((0,-depth*1.7,depth*.2));ankle=foot.bone.head_local+Vector((0,0,depth));toe=foot.bone.tail_local+Vector((0,0,depth))
  for b,a0,a1 in [(th,hip,knee),(calf,knee,ankle),(foot,ankle,toe)]:
   delta=a1-a0;rest=(b.bone.tail_local-b.bone.head_local).normalized();q=rest.rotation_difference(delta.normalized())@b.bone.matrix_local.to_quaternion();b.matrix=Matrix.Translation(a0)@q.to_matrix().to_4x4()@Matrix.Diagonal((1,delta.length/b.bone.length,1,1));bpy.context.view_layer.update()

def path_at(frame,keys):
 if frame<=keys[0][0]:return Vector(keys[0][1])
 if frame>=keys[-1][0]:return Vector(keys[-1][1])
 for (a,av),(b,bv)in zip(keys,keys[1:]):
  if a<=frame<=b:
   u=(frame-a)/(b-a);return Vector(av).lerp(Vector(bv),u*u*(3-2*u))

def path_distance_at(frame,keys):
 distance=0.0
 for (a,av),(b,bv)in zip(keys,keys[1:]):
  if frame<=a:break
  u=min(1,(frame-a)/(b-a));distance+=(Vector(bv)-Vector(av)).length*u*u*(3-2*u)
 return distance

def locomotion_legs(c,distance):
 # A planted stance and lifted swing derived from the travelled distance, so the
 # downloaded deform rig does not glide as its root crosses the room quickly.
 arm=c['arm'];stride=.70;phase=distance/stride;depth=.08+.015*math.sin(math.pi*phase)**2;c['root'].location.z=-depth;arm.pose.bones['spine'].rotation_quaternion=Quaternion((1,0,0),.08);bpy.context.view_layer.update()
 for sd,offset in [('L',0),('R',1)]:
  q=(phase+offset)%2
  along=(q-.5)*stride if q<1 else (1.5-(q-1))*stride-stride
  lift=0.0 if q<1 else .22*math.sin(math.pi*(q-1))
  # Initial rear stance is near full extension; correct the measured left sole
  # penetration locally without raising the already planted opposite foot.
  if sd=='L':lift+=.013*max(0,1-distance/.35)
  th=arm.pose.bones['thigh_'+sd];calf=arm.pose.bones['calf_'+sd];foot=arm.pose.bones['foot_'+sd];hip=th.bone.head_local.copy();ankle=foot.bone.head_local+Vector((0,along,depth+lift));delta=ankle-hip;l1=th.bone.length;l2=calf.bone.length;dist=min(delta.length,l1+l2-.0002);axis=delta.normalized();ankle=hip+axis*dist;hint=Vector((0,-1,0));perp=(hint-axis*hint.dot(axis)).normalized();a=(l1*l1-l2*l2+dist*dist)/(2*dist);knee=hip+axis*a+perp*math.sqrt(max(0,l1*l1-a*a))
  for b,a0,a1 in [(th,hip,knee),(calf,knee,ankle)]:
   rest=(b.bone.tail_local-b.bone.head_local).normalized();rotation=rest.rotation_difference((a1-a0).normalized())@b.bone.matrix_local.to_quaternion();b.matrix=Matrix.Translation(a0)@rotation.to_matrix().to_4x4();bpy.context.view_layer.update()
  foot.matrix=Matrix.Translation(ankle)@foot.bone.matrix_local.to_quaternion().to_matrix().to_4x4();bpy.context.view_layer.update()
 return depth

SPEC=json.load(open(ROOT.parent/'shared/reference_spec.json'));shots=SPEC['shots']
ALL_DYNAMIC=[H['root'],F['root'],BROOM,REMOTE,wreck,wreck2,roof]
def stage(frame,force_shot=None):
 t=(frame-1)/24;sh=next(x for x in shots if (int(x['id'][1:])==force_shot if force_shot else x['start']<=frame<=x['end']));sid=int(sh['id'][1:]);u=(frame-sh['start'])/max(1,sh['end']-sh['start']);smooth=u*u*(3-2*u)
 for o in DOORS:o.location=DOOR_BASE[o.name].copy()
 for root in [cottage,mansion,villa]:root.scale=HOUSE_SCALES[root.name].copy()
 road.location.y=-11 if sid in [7,9,14,15,16,17,19,23] else 3;road.scale=(.65,5,1)
 for ob in S15_BG_TREES:ob.location=S15_TREE_BASE[ob.name].copy()
 for sw in SIDEWALKS:sw.location.y=-5.65 if sid in [7,9,14,15,16,17,19,23] else -3.5;sw.scale=(1,1,1)
 for n,c in GROUPS.items():
  c.hide_render=n not in ['people']
  for o in c.objects:o.hide_render=False
 for c in [H,F]:vis(c['root'],False);c['root'].scale=(1,1,1);c['root'].rotation_euler=(0,0,0);c['root'].location=(0,0,0)
 for rr in [BROOM,REMOTE]:vis(rr,False)
 vis(S15_PILLAR,sid==15);S16_FACE_SWITCH.inputs[0].default_value=1.0 if sid==16 else 0.0;S16_SHUTTER_SWITCH.inputs[0].default_value=1.0 if sid==16 else 0.0;S16_SHUTTER_BUMP.inputs['Strength'].default_value=.14 if sid==16 else 0.0
 for rr in [wreck,wreck2]+DEBRIS:vis(rr,True)
 vis(CLEANUP_FLOOR,287<=frame<346 and sid in [12,13])
 for ob in OLD_RUIN_FLOORS:ob.hide_render=frame>=287
 for ob in ruobs:
  if ob.name.startswith('debris'):ob.hide_render=frame>=287
  elif ob.name.startswith('racking'):ob.hide_render=frame>=326
 roof.location=(0,1,4.54);fixture.location=(0,1,0)
 for ob in OLD_ROOFS:ob.matrix_world=OLD_ROOF_BASE[ob.name].copy()
 MACHINE.location=(3,2,0);wreck.location=(-1.9,-1.7,0);wreck2.location=(-2.5,2.0,0)
 for o in ROOMLIGHTS:
  o.hide_render=sid<14 or sid in [14,15,16,17];o.location.z=3.72 if 9<=sid<=13 else 4.35;o.data.energy=230 if 9<=sid<=13 else 200
 WINDOWLIGHT.hide_render=not(9<=sid<=13)
 SUN.data.energy=2.0 if sid<=8 or sid in [14,15,16,17] else .35;FILL.hide_render=sid>=9 and sid not in [14,15,16,17];bg.inputs['Strength'].default_value=2.3 if sid<9 or sid in [14,15,16,17] else 1.4 if sid<=13 else .28
 if 9<=sid<=13:
  FILL.hide_render=False;FILL.location=(0,-4.9,3.5);FILL.rotation_euler=(Vector((0,2,1.4))-FILL.location).to_track_quat('-Z','Y').to_euler();FILL.data.energy=650
 else:FILL.location=(0,-7,7);FILL.rotation_euler=(0,0,0);FILL.data.energy=550
 def groups(*ns):
  for n in ns:GROUPS[n].hide_render=False
 def hero(loc=(0,-3.8,0),rz=0,kind='idle',expr=2):
  vis(H['root'],True);H['root'].location=loc
  if sid in [1,3,5,14,15,16,17]:H['root'].location.z+=.150151
  H['root'].rotation_euler[2]=rz;pose(H,kind,t,expr)
 def friend(loc=(-1,-3.8,0),rz=0,kind='shrug',expr=2):
  vis(F['root'],True);F['root'].location=loc
  if sid==14:F['root'].location.z+=.150151
  elif sid==15:F['root'].location.z+=.150151
  F['root'].rotation_euler[2]=rz;pose(F,kind,t,expr)
 if sid in [1,3,5]:
  groups('street');housetype='cottage' if sid==1 or sid==3 and frame<41 else 'mansion' if sid==3 or sid==5 and frame<76 else 'villa';groups(housetype)
  if sid==1:
   hero((-1.08,-4.25,0),math.pi,'idle',0);camera((-.55,-5.8,1.800151),(-.9,14,2.400151),26)
   keys=[(1,.001),(3,.70),(5,1.10),(7,1.0),(11,1.0)];fac=1.0
   for (a,av),(b,bv)in zip(keys,keys[1:]):
    if a<=frame<=b:
     q=(frame-a)/(b-a);q=q*q*(3-2*q);fac=av+(bv-av)*q;break
   cottage.scale=HOUSE_SCALES[cottage.name]*fac;vis(cottage,frame>1)
  else:
   hero((-1.45,-3.2,0),math.pi,'cross',0);camera((-.55,-6.8,2.250151),(0,14,4.750151),26)
 elif sid in [2,4,6,8]:
  groups('street','park');vis(road,False)
  for sw in SIDEWALKS:vis(sw,False)
  hero((0,-3.6,0),0,'cross' if sid==2 else 'dismiss' if sid==4 else 'shrug' if sid==6 else 'idle',0 if sid in [2,4,6] else 1);camera((.15,-6.0,1.7),(0,-3.6,1.70),48 if sid in [2,4] else 38);CAM.data.dof.aperture_fstop=2.4
  if sid==8:camera((.15,-6.0,1.7),(0,-3.6,1.58),38);CAM.data.dof.aperture_fstop=2.4
 elif sid==7:
  groups('street','factory');camera((8,-13+smooth,3.0),(-.3,1.5,3),27)
 elif sid==9:
  groups('ruin','street');hero((.2,-4.5,0),math.pi,'idle',4);camera((.2,-2.6,1.6),(.2,-4.5,1.65),48);CAM.data.dof.aperture_fstop=2.4
  for ob in ruobs:
   if ob.name.startswith('roller_door'):ob.hide_render=True
 elif sid==10:
  groups('ruin');camera((-.9,-5.2+u*.4,1.9),(1.0,2.4,1.9),23)
 elif sid==11:
  groups('ruin');hero((.8,-2.7,-.3385),0,'temples',1);camera((1,-4.8,2.8),(.5,-2.3,1.0),30)
 elif sid in [12,13]:
  groups('ruin');camera((.2,-6.0,2.4),(0,2.4,1.95),23)
  if frame<282:
   keys=[(263,(.50,-2.2,0)),(269,(.40,1.2,0)),(275,(.25,5.2,0)),(278,(1.65,2.8,0)),(281,(2.15,-.15,0))];pt=path_at(frame,keys);yaw=math.pi*min(1,max(0,(frame-263)/3)) if frame<=275 else math.pi*(1-(frame-275)/6)
   hero(pt,yaw,'sweep',2);depth=locomotion_legs(H,path_distance_at(frame,keys));vis(BROOM,True);GROUPS['props'].hide_render=False;bpy.context.view_layer.update();BROOM.location=H['root'].matrix_world@Vector((-.05,-.42,.015+depth));axis=H['root'].matrix_world.to_3x3()@Vector((.12,.18,1)).normalized();BROOM.rotation_euler=Vector((0,0,1)).rotation_difference(axis).to_euler();bpy.context.view_layer.update()
   for side,height in [('R',1.20),('L',1.02)]:
    world=BROOM.location+axis*height;local=H['arm'].matrix_world.inverted()@world;arm_target(H,side,local,(1 if side=='L' else -1,-.2,-.3),(1 if side=='L' else -1,0,0))
  elif frame<292:
   leap=math.sin((frame-282)/10*math.pi);hero((.65,3.8,.65*leap),0,'reach',2);vis(BROOM,True);GROUPS['props'].hide_render=False
   for sd,thigh_angle in [('R',-.55),('L',.45)]:
    H['arm'].pose.bones['thigh_'+sd].rotation_quaternion=Quaternion((1,0,0),thigh_angle*leap);H['arm'].pose.bones['calf_'+sd].rotation_quaternion=Quaternion((1,0,0),.90*leap)
   bpy.context.view_layer.update();hand=H['arm'].matrix_world@H['arm'].pose.bones['hand_R'].head;axis=Vector((.45,0,-.893)).normalized();BROOM.location=hand-axis*1.35;BROOM.rotation_euler=Vector((0,0,1)).rotation_difference(axis).to_euler();bpy.context.view_layer.update()
   target=H['arm'].matrix_world.inverted()@(hand+axis*.22);arm_target(H,'L',target,(1,-.2,-.3),(1,0,0),1.1)
  elif frame<294:
   hero((-.55,-.1,-.3385),-.5,'kneel',2)
  elif frame<301:
   pt=path_at(frame,[(294,(3.0,1.4,0)),(300,(3.0,3.2,0))]);MACHINE.location=pt;grips=machine_grips(pt);actor_x=(grips['R'].x+grips['L'].x)/2-.46
   hero((actor_x,pt.y-.65,-.3385),math.pi/2,'kneel',2)
   for side,target in grips.items():arm_target(H,side,H['arm'].matrix_world.inverted()@target,(1 if side=='L'else -1,-.2,-.3),(0,0,1),1.1)
  elif frame<311:
   MACHINE.location=(3,3.2,0);q=(frame-301)/9;motion=Vector((math.sin(.18),-math.cos(.18),0))*q*6.6;wreck.location=Vector((-1.9,-1.7,0))+motion;bpy.context.view_layer.update();pt=wreck.matrix_world@Vector((0,2.55,0));hero(pt,.18,'push',2);crouch_contact(H,.05,.15);bpy.context.view_layer.update()
   for side,dx in [('R',-.18),('L',.18)]:
    target=wreck.matrix_world@Vector((dx,2.26,.96));arm_target(H,side,H['arm'].matrix_world.inverted()@target,(1 if side=='L'else -1,-.2,-.3),(0,-1,0),1.1)
  elif frame<319:
   vis(wreck,False);vis(wreck2,False);pt=path_at(frame,[(311,(3.0,3.2,0)),(314,(1.8,4.5,0)),(318,(-4.6,4.5,0))]);MACHINE.location=pt;grips=machine_grips(pt);actor_x=(grips['R'].x+grips['L'].x)/2-.46;hero((actor_x,pt.y-.65,-.3385),math.pi/2,'kneel',2);bpy.context.view_layer.update()
   for side,target in grips.items():arm_target(H,side,H['arm'].matrix_world.inverted()@target,(1 if side=='L'else -1,-.2,-.3),(0,0,1),1.1)
  elif frame<336:
   vis(wreck,False);vis(wreck2,False);vis(MACHINE,False);pt=path_at(frame,[(319,(-2.5,4.3,0)),(330,(-2.5,1.4,0)),(335,(-2.5,1.4,0))]);hero(pt,0,'walk'if frame<330 else'idle',2)
  else:
   groups('clean','ruin');hero((.2,1,3.65 if frame<342 else 0),0,'reach' if frame<342 else 'walk',2)
   for rr in CLEAN_FURNITURE:vis(rr,False)
   for rr in [floor,back,left,right]:vis(rr,frame>=346)
   vis(roof,frame>=342);vis(fixture,frame>=352);fixture.location.z=max(0,1-(frame-352)/8)*2
   roof.location.x=max(0,1-(frame-342)/7)*8
   for ob in OLD_ROOFS:
    mat=OLD_ROOF_BASE[ob.name].copy();mat.translation.z+=max(0,(frame-336)/6)*6;ob.matrix_world=mat
   if frame>=346:vis(RUIN,False);vis(ruin_back,False);vis(MACHINE,False);vis(wreck,False);vis(wreck2,False)
   if frame>=352:GROUPS['ruin'].hide_render=True
   if frame>358:H['root'].location=(2.4,-1-(frame-358)*.45,0)
  for i,rr in enumerate(DEBRIS):vis(rr,frame<282+(i%6))
 elif sid==14:
  groups('street','factory');hero((1.8,-6.1,0),.15,'idle',2);friend((.15,-6.6,0),-.35,'shrug',3);camera((-.2,-9.0,1.750151),(.9,-6.3,1.400151),34)
 elif sid==15:
  groups('street','factory');hero((2.03925943,-8.66482449,0.00000000),-.713,'idle',2);friend((0.68000412,-8.89199352,0.00000000),2.43,'idle',2);camera((2.79999995,-5.50000000,3.32699990),(1.00702429,-8.71597672,1.76407540),25.04528809)
  for side,target,palm in [('R',(-.27,-.32,1.13),(0,-.4,-1)),('L',(.42,-.25,1.22),(.6,-.6,.1))]:arm_target(F,side,target,(1 if side=='L'else-1,-.2,-.3),palm)
  road.location.y=-17.78924561;road.scale=(0.68299562,5.00000000,1.00000000)
  for sw in SIDEWALKS:sw.location.y=-8.56263924;sw.scale=(1.25402176,1.00000000,1.00000000)
  for ob in S15_BG_TREES:ob.location.y=S15_TREE_BASE[ob.name].y+(-4.25321198)
 elif sid==16:
  groups('street','factory','props');hero((1.8,-6.1,0),-1.0,'idle',2);arm_target(H,'R',(0.05013436,-0.48369467,1.50339890),(-1,-.2,-.3),(-0.46028054,-0.88777357,0.20000002));bpy.context.view_layer.update();vis(REMOTE,True);REMOTE.location=H['arm'].matrix_world@H['arm'].pose.bones['hand_R'].head+Vector((-.01,-.03,-.035));REMOTE.rotation_euler=(-.25,0,-.12);camera((1.79999995,-8.19999981,1.90015101),(1.60522544,-6.09999990,1.87394190),48);CAM.data.dof.aperture_fstop=16
  for bone in H['arm'].pose.bones:
   if bone.name.endswith('_R')and bone.name.startswith(('index_','middle_','pinky_','ring_')):bone.rotation_quaternion=Quaternion((1,0,0),.80)
   elif bone.name.endswith('_R')and bone.name.startswith('thumb_'):bone.rotation_quaternion=Quaternion((1,0,0),.25)
 elif sid==17:
  groups('clean','factory','street');hero((4.1,-5,0),0,'idle',2);camera((.4,-10.7,1.6),(0,-5,2.4),27)
  for o in DOORS:o.location.z=DOOR_BASE[o.name].z+4.4*u**2.2
 elif sid==18:
  groups('clean');camera((3.3,-5.5+u*.2,2.2),(.3,2.6,1.8),24)
 elif sid==19:
  groups('clean','factory');hero((.35,-4.2,0),math.pi,'idle',2);friend((-.4,-4.2,0),math.pi,'idle',2);camera((.1,4.8,1.7),(0,-1.8,1.2),25)
  for ob in DOORS:ob.location.z=DOOR_BASE[ob.name].z+.35
 elif sid==20:
  groups('clean');camera((.2,1.5,1.7),(-2.35,4.8,1.3),33)
 elif sid==21:
  groups('clean');camera((2.0,3.5,1.5),(.25,5.8,.6),38)
 elif sid==22:
  groups('clean');camera((.7,3.1,1.6),(2.75,4.25,1.0),38)
 else:
  groups('clean','factory')
  for ob in DOORS:ob.location.z=DOOR_BASE[ob.name].z+.35
  direction=Vector((.807,.590,0));center=Vector((.35,3.8,0));contact=0.0 if frame<=588 else 1.0;settle=min(1,max(0,(frame-594)/4));spread=.72-.32*contact-.05*settle
  hp=center+direction*spread;fp=center-direction*spread
  hero(hp,math.atan2(-direction.x,direction.y),'idle',2);friend(fp,math.atan2(direction.x,-direction.y),'idle',2)
  crouch_contact(H,.12*settle,.34*settle);crouch_contact(F,.045*settle,.10*settle)
  bpy.context.view_layer.update()
  contact_target=center+Vector((0,0,1.79-.18*settle));pre_h=hp+Vector((-.17,.21,1.82));pre_f=fp+direction*.32+Vector((0,0,1.72))
  for c,side,pre in [(H,'R',pre_h),(F,'L',pre_f)]:
   goal=pre.lerp(contact_target,contact);local=c['arm'].matrix_world.inverted()@goal;arm_target(c,side,local,(1 if side=='L' else -1,-.2,-.3),(0,0,1),1.25)
  camera((-3.6,4.5,1.8),(.35,3.8,1.1),26)
 return sid

# Bake camera, existing rig transforms, imported object visibility and changed material offset to ensure saved blend replays.
def bake():
 transforms=[CAM,H['root'],F['root'],BROOM,REMOTE,wreck,wreck2,roof,MACHINE,fixture,road,cottage,mansion,villa]+DOORS+OLD_ROOFS+SIDEWALKS+S15_BG_TREES
 visibility=[o for o in S.objects if o.type not in ['CAMERA']]
 prevvis={};prevg={}
 for frame in range(1,600):
  S.frame_set(frame);stage(frame)
  for o in transforms:
   o.keyframe_insert('location',frame=frame);o.keyframe_insert('rotation_euler',frame=frame);o.keyframe_insert('scale',frame=frame)
  CAM.data.keyframe_insert('lens',frame=frame);CAM.data.dof.keyframe_insert('focus_distance',frame=frame);CAM.data.dof.keyframe_insert('aperture_fstop',frame=frame)
  S16_FACE_SWITCH.inputs[0].keyframe_insert('default_value',frame=frame);S16_SHUTTER_SWITCH.inputs[0].keyframe_insert('default_value',frame=frame);S16_SHUTTER_BUMP.inputs['Strength'].keyframe_insert('default_value',frame=frame)
  for c in [H,F]:
   for b in c['arm'].pose.bones:
    b.keyframe_insert('location',frame=frame);b.keyframe_insert('rotation_quaternion',frame=frame);b.keyframe_insert('scale',frame=frame)
   c['mapping'].inputs[1].keyframe_insert('default_value',frame=frame)
  for name,col in GROUPS.items():
   # Collections cannot animate hide_render; bake their state on member objects.
   for o in col.objects:
    state=o.hide_render or col.hide_render
    if prevvis.get(o.name)!=state:
     if frame>1:o.hide_render=prevvis.get(o.name,False);o.keyframe_insert('hide_render',frame=frame-1)
     o.hide_render=state;o.keyframe_insert('hide_render',frame=frame);prevvis[o.name]=state
  SUN.data.keyframe_insert('energy',frame=frame);bg.inputs['Strength'].keyframe_insert('default_value',frame=frame)
  for o in ROOMLIGHTS+[FILL,WINDOWLIGHT]:
   o.keyframe_insert('hide_render',frame=frame);o.keyframe_insert('location',frame=frame);o.keyframe_insert('rotation_euler',frame=frame);o.data.keyframe_insert('energy',frame=frame)
 for col in GROUPS.values():col.hide_render=False
 for action in bpy.data.actions:
  if action.name.startswith('SOURCE_'):continue
  for fc in action.fcurves:
   for kp in fc.keyframe_points:kp.interpolation='LINEAR' if fc.data_path not in ['hide_render','hide_viewport'] else 'CONSTANT'

for ma in list(bpy.data.materials):
 if 'leaves' not in ma.name or not ma.use_nodes:continue
 nd=ma.node_tree.nodes;lk=ma.node_tree.links;bs=nd.get('Principled BSDF');out=next((n for n in nd if n.type=='OUTPUT_MATERIAL'),None)
 if not bs or not out:continue
 old=out.inputs['Surface'].links[0].from_socket;tr=nd.new('ShaderNodeBsdfTranslucent');mx=nd.new('ShaderNodeMixShader');mx.inputs[0].default_value=.4
 if bs.inputs['Base Color'].is_linked:lk.new(bs.inputs['Base Color'].links[0].from_socket,tr.inputs['Color'])
 else:tr.inputs['Color'].default_value=bs.inputs['Base Color'].default_value
 if bs.inputs['Alpha'].is_linked:
  mul=nd.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=.4;lk.new(bs.inputs['Alpha'].links[0].from_socket,mul.inputs[0]);lk.new(mul.outputs[0],mx.inputs[0])
 lk.new(old,mx.inputs[1]);lk.new(tr.outputs[0],mx.inputs[2]);lk.new(mx.outputs[0],out.inputs['Surface'])

# Provenance is attached to every derived model and also exported in plain JSON.
json.dump(PROVENANCE,open(OUT/'V2_OBJECT_PROVENANCE.json','w'),indent=2)
sys.path.insert(0,str(ROOT.parent/'shared/tools'))
from blender_memory import optimize_scene_images
optimize_scene_images(OUT/'memory_optimization.json')
if args.texture_cap:
 for im in bpy.data.images:
  if max(im.size)>args.texture_cap:
   factor=args.texture_cap/max(im.size);im.scale(max(1,int(im.size[0]*factor)),max(1,int(im.size[1]*factor)))
text=bpy.data.texts.new('V2_REPLAY_README');text.write('Every visible mesh derives from the freely licensed source recorded in object custom properties. Original assets and licenses are supplied. Run build.py to reconstruct. Original imported animation actions remain in bpy.data.actions; current film poses are baked when --no-bake omitted. Root overlays and sound are muxed after Blender rendering.\n')
source=bpy.data.texts.new('V2_BUILD_SOURCE.py');source.write(Path(__file__).read_text())
if not args.no_bake:bake()
for col in GROUPS.values():col.hide_render=False
S.frame_set(args.start);stage(args.start)
for col in GROUPS.values():
 for o in col.objects:o.hide_render=o.hide_render or col.hide_render
 col.hide_render=False
if not args.no_save_blend:
 bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'V2_FREE_ASSET.blend'))
if args.save_only:print('V2 BUILD SAVED',flush=True);sys.exit(0)
frames=[int(x) for x in args.probe.split(',') if x.strip()] if args.probe else list(range(args.start,args.end+1))
log=[]
for fr in frames:
 ts=time.time();S.frame_set(fr);stage(fr);bpy.context.view_layer.update();S.render.filepath=str(OUT/f'frame_{fr:04d}.png');bpy.ops.render.render(write_still=True);log.append({'frame':fr,'seconds':round(time.time()-ts,3),'output':S.render.filepath});json.dump(log,open(OUT/'V2_RENDER_TIMINGS.json','w'),indent=2);print('V2_RENDER',fr,log[-1]['seconds'],flush=True)
json.dump({'method':'V2','wall_seconds':time.time()-STARTED,'frames':len(frames),'resolution':[args.width,args.height],'samples':args.samples,'engine':args.engine,'controlled_render_profile':RENDER_PROFILE},open(OUT/'V2_BUILD_METRICS.json','w'),indent=2)
print('V2_DONE',time.time()-STARTED,flush=True)

if args.hero_plate:
 # Beauty frames and the packed animated scene have already been saved. Auxiliary
 # staging must not be overwritten by the film's baked hide_render/camera actions
 # when render updates the dependency graph. Clear temporary runtime assignments.
 for ob in S.objects:
  ob.animation_data_clear()
  if ob.data and hasattr(ob.data,'animation_data_clear'):ob.data.animation_data_clear()
 for ma in bpy.data.materials:
  if ma.node_tree:ma.node_tree.animation_data_clear()
 if S.world and S.world.node_tree:S.world.node_tree.animation_data_clear()
 aux_log=[]
 plate_dir=OUT/'hero_plates';plate_dir.mkdir(exist_ok=True)
 S.render.image_settings.color_mode='RGBA';S.render.film_transparent=True
 for fr in range(141,162):
  ts=time.time();S.frame_set(fr);stage(fr,8);keep=set(all_children(H['root']))
  for ob in S.objects:
   if ob.type=='MESH' and ob not in keep:ob.hide_render=True
  bpy.context.view_layer.update();assert all(ob.hide_render for ob in S.objects if ob.type=='MESH'and ob not in keep);assert any(not ob.hide_render for ob in keep if ob.type=='MESH')
  S.render.filepath=str(plate_dir/f'frame_{fr:04d}.png');bpy.ops.render.render(write_still=True);aux_log.append({'kind':'hero_RGBA_only','frame':fr,'seconds':time.time()-ts})
 ts=time.time();S.frame_set(155);stage(155,8);vis(H['root'],False);bpy.context.view_layer.update();assert all(ob.hide_render for ob in all_children(H['root'])if ob.type=='MESH');S.render.film_transparent=False;S.render.image_settings.color_mode='RGB';S.render.filepath=str(OUT/'park_plate_0155.png');bpy.ops.render.render(write_still=True);aux_log.append({'kind':'park_no_people','frame':155,'seconds':time.time()-ts})
 plate_dir=OUT/'warehouse_plates';plate_dir.mkdir(exist_ok=True)
 for fr in range(155,162):
  ts=time.time();S.frame_set(fr);stage(fr,7);S.render.filepath=str(plate_dir/f'frame_{fr:04d}.png');bpy.ops.render.render(write_still=True);aux_log.append({'kind':'warehouse_only','frame':fr,'seconds':time.time()-ts})
 json.dump(aux_log,open(OUT/'V2_AUX_TIMINGS.json','w'),indent=2)
 print('V2_HERO_PLATES_DONE',flush=True)
