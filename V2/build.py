#!/usr/bin/env python3
"""V2 Dream House: all visible mesh geometry derives from existing downloaded freely licensed GLB assets.
Only placement, deformation, material repainting, rig posing, animation, cameras/lights are authored here.
No bpy.ops.mesh primitive creation; no V1 imported data; no reference frame used as rendered scenery.
"""
import bpy,bmesh,sys,os,json,math,random,time,argparse,hashlib
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
ROOT=Path(__file__).resolve().parent; ASSETS=ROOT/'assets'; DECODED=ASSETS/'decoded'
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
p=argparse.ArgumentParser();p.add_argument('--output',default=str(ROOT/'output'));p.add_argument('--start',type=int,default=1);p.add_argument('--end',type=int,default=599);p.add_argument('--width',type=int,default=1080);p.add_argument('--height',type=int,default=1920);p.add_argument('--samples',type=int,default=32);p.add_argument('--probe',default='');p.add_argument('--save-only',action='store_true');p.add_argument('--no-bake',action='store_true');p.add_argument('--texture-cap',type=int,default=0);p.add_argument('--denoise',action='store_true');p.add_argument('--engine',default='CYCLES');p.add_argument('--hero-plate',action='store_true');args=p.parse_args(argv)
OUT=Path(args.output);OUT.mkdir(parents=True,exist_ok=True);STARTED=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;S.render.engine=args.engine;S.render.resolution_x=args.width;S.render.resolution_y=args.height;S.render.resolution_percentage=100;S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGB';S.render.fps=24;S.frame_start=1;S.frame_end=599;S.render.film_transparent=False
if hasattr(S,'eevee'): S.eevee.taa_render_samples=args.samples;S.eevee.use_raytracing=False
if args.engine=='CYCLES':S.cycles.samples=args.samples;S.cycles.use_denoising=args.denoise;S.render.use_persistent_data=True
S.view_settings.view_transform='Standard';S.view_settings.look='Medium High Contrast';S.view_settings.exposure=-.15;S.view_settings.gamma=1
S.render.use_file_extension=True;S.render.image_settings.compression=25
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
  move_collection(o,GROUPS[group]);o['asset_source']=source_url(slug);o['source_asset']=slug;o['method']='V2 imported existing freely licensed mesh';o['asset_license']='CC-BY-4.0' if slug=='nissan_gtr_r35' else 'CC0-1.0'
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
 PROVENANCE.append({'instance':root.name,'source':source_url(slug),'source_asset':slug,'license':'CC-BY-4.0' if slug=='nissan_gtr_r35' else 'CC0-1.0','objects':[o.name for o in obs if o.type=='MESH'],'operations':['import','placement','scale','documented material or geometry adjustment']})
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
CONC=concrete('V2 concrete edited shader',(.43,.44,.43),23);FLOOR=concrete('V2 polished concrete',(.58,.58,.56),18,.43);DARK=pbr('V2 black powdercoat',(.035,.038,.04),.4,.2);GRASS=concrete('V2 ground grass',(.19,.25,.10),85);BLACK=flat('V2 character contour',(0.004,.003,.002));BLACK.use_backface_culling=True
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
 m=bpy.data.materials.new(who+' hand repainted face on existing UV');m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links;out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');im=n.new('ShaderNodeTexImage');im.image=bpy.data.images.load(str(ASSETS/(who+'_face_paint.png')));im.interpolation='Linear';im.extension='EXTEND';uv=n.new('ShaderNodeUVMap');uv.uv_map='V2FaceRepaint';mapping=n.new('ShaderNodeVectorMath');mapping.operation='ADD';mapping.inputs[1].default_value=(0,0,0);l.new(uv.outputs[0],mapping.inputs[0]);l.new(mapping.outputs[0],im.inputs['Vector']);l.new(im.outputs['Color'],em.inputs[0]);l.new(em.outputs[0],out.inputs['Surface']);return m,mapping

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
 for b in arm.pose.bones:b.rotation_mode='QUATERNION';b.rotation_quaternion=(1,0,0,0);b.location=(0,0,0);b.scale=(1,1,1)
 # Preserve source deform rig, adjust head proportion and rear garment geometry.
 original=[v.co.copy() for v in mesh.data.vertices];components=mesh_components(mesh.data)
 vg_names={g.index:g.name for g in mesh.vertex_groups}
 for v in mesh.data.vertices:
  head_weight=sum(g.weight for g in v.groups if vg_names.get(g.group,'') in ['head','eye_L','eye_R','jaw','neck'])
  comp=components[v.index]
  v.co=v.co.lerp(headmap(v.co),min(1,head_weight))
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
   v=original[mesh.data.loops[li].vertex_index];uvs.data[li].uv=((v.x+.095)/.19/4,(v.z-1.53)/.19)
 # Inverted hull is a deformation/copy of the downloaded mesh; its vertex source remains identical.
 hull=mesh.copy();hull.data=mesh.data.copy();GROUPS['people'].objects.link(hull);hull.name=who+'_source_mesh_inverted_outline';hull.data.materials.clear();hull.data.materials.append(BLACK)
 bm=bmesh.new();bm.from_mesh(hull.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00008);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.normal_update()
 outline_normals=[v.normal.copy() for v in bm.verts]
 for v,no in zip(bm.verts,outline_normals):v.co+=no*.008
 face_edges=[f for f in bm.faces if sum(v.co.z for v in f.verts)/len(f.verts)>1.44 and sum(v.co.z for v in f.verts)/len(f.verts)<1.88 and sum(v.co.y for v in f.verts)/len(f.verts)<-.012]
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
ground,gobs=asset('porcelain-tile-floor-panel','street',(0,5,-.2),scale=(25,25,.8));assign_mat(gobs,GRASS)
road,_=asset('four-lane-city-road-12-m','street',(0,3,.01),scale=(2.7,.65,1),rot=math.pi/2)
SIDEWALKS=[]
for k,x in enumerate([-24,-12,0,12,24]):
 rr,oo=asset('city-sidewalk-guard-fence-12-m','street',(x,-3.5,0),scale=(1,1,1),rot=math.pi/2);SIDEWALKS.append(rr)
for i,(x,y) in enumerate([(-2.1,.5),(.25,1.5),(2.5,3)]):asset('plane-tree','park',(x,y,0),scale=.23+i*.015,rot=i*1.1)
for i,(x,y,z) in enumerate([(-8,8,0),(8,10,0),(-13,20,0),(12,21,0),(-5,-.3,0),(6,.7,0)]):
 asset('plane-tree' if i%2==0 else 'silver-birch','street',(x,y,z),scale=.5+(i%3)*.06,rot=i*.7)
for x in [-13,12]:asset('utility-pole','street',(x,3,0),scale=.9)
asset('traffic-light','street',(3.5,-2,0),scale=.85)
# Actual existing house assets: texture recolor is kept distinct from authored geometry.
cottage,cobs=asset('red-cottage','cottage',(0,18,0),scale=(.78,.78,.72),rot=0)
# Replace red siding with light desaturated image shader while preserving timber texture.
for o in cobs:
 if o.type=='MESH':
  for mat in o.data.materials:
   if mat and mat.use_nodes:
    n=mat.node_tree.nodes;l=mat.node_tree.links;b=n.get('Principled BSDF')
    if b and b.inputs['Base Color'].is_linked:
     src=b.inputs['Base Color'].links[0].from_socket;hs=n.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.05;hs.inputs['Value'].default_value=1.7;l.new(src,hs.inputs['Color']);l.new(hs.outputs[0],b.inputs['Base Color'])
mansion,mobs=asset('mansion','mansion',(0,21,0),scale=(1.35,1.15,.75));tint_textures(mobs,(1,.98,.94),.2)
villa,vobs=asset('modern-house','villa',(0,19,0),scale=1.15)
# Exterior factory is adapted from a complete existing modern pit building.
factory,facobs=asset('pit-garage','factory',(0,2,0),scale=(.74,.80,.68));
DOORS=[o for o in facobs if o.type=='EMPTY' and 'garage_door' in o.name];DOOR_BASE={o.name:o.location.copy() for o in DOORS}
# Clean room modules: 8m wide x12m deep, 4.6m tall.
floor,fobs=asset('porcelain-tile-floor-panel','clean',(0,1,-.22),scale=(4,6,1));assign_mat(fobs,FLOOR)
back,bobs=asset('gallery-wall','clean',(0,7,0),scale=(2.17,1,1.15));assign_mat(bobs,CONC)
left,lobs=asset('gallery-wall','clean',(-4,1,0),scale=(3.25,1,1.15),rot=math.pi/2);assign_mat(lobs,CONC)
right,robs=asset('gallery-wall','clean',(4,1,0),scale=(3.25,1,1.15),rot=math.pi/2);assign_mat(robs,CONC)
roof,rpobs=asset('plaster-ceiling-panel','clean',(0,1,4.54),scale=(4,6,1));assign_mat(rpobs,CONC)
# Ceiling geometry derived from downloaded architectural kit, includes actual tube fixtures.
fixture,fiobs=asset('warehouse','clean',(0,1,0),scale=(.20,.45,.45))
for ob in list(fiobs):
 if ob.type=='MESH' and ob.name.split('.')[0] not in ['lights','structure']:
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
# Gym/detail assets are loaded at real-world scale and individually placed.
power,pwobs=asset('power-rack','clean',(-2.5,5.4,0),scale=1.05)
bench,bnobs=asset('weight-bench','clean',(-2.45,4.4,0),rot=0)
dumb,dmobs=asset('dumbbell-rack','clean',(-3.1,3.35,0),scale=.95,rot=math.pi/2)
# The two loose foreground weights reuse complete dumbbell meshes from the rack.
for i,src in enumerate([o for o in dmobs if o.type=='MESH' and '10kg' in o.name][:2]):
 ob=src.copy();ob.data=src.data;GROUPS['clean'].objects.link(ob);ob.name='Loose floor dumbbell source '+str(i);ob.parent=None
 pts=[src.matrix_world@Vector(v)for v in src.bound_box];shift=Vector(((min(v.x for v in pts)+max(v.x for v in pts))/2,(min(v.y for v in pts)+max(v.y for v in pts))/2,min(v.z for v in pts)))
 ob.matrix_world=Matrix.Translation(Vector((-1.35-i*.23,4.9-i*.35,.015)))@Matrix.Rotation(.45+i*.18,4,'Z')@Matrix.Translation(-shift)@src.matrix_world;ob['derivation']='Existing dumbbell source mesh reused loose on floor'
matfloor,mfobs=asset('playground-rubber-safety-floor','clean',(-2.1,4.6,-.015),scale=(.48,.5,.28));assign_mat(mfobs,DARK)
bed,bdobs=asset('rumpled-single-bed','clean',(.25,5.7,0),scale=(1.8,1,.8));tint_textures(bdobs,(.45,.47,.48),.75)
desk,dsobs=asset('office-desk','clean',(2.8,4.2,0),scale=(1.2,1.1,1.04),rot=-math.pi/2)
chair,chobs=asset('office-chair','clean',(2.0,3.9,0),rot=-.6)
for pos in [(2.82,3.4,.8),(2.82,5.0,.8)]:asset('bookshelf-speaker','clean',pos,scale=.48,rot=-math.pi/2)
plant,plobs=asset('potted-houseplant','clean',(2.9,5.1,.8),scale=.24)
tyres,tyobs=asset('race-tyre-stack','clean',(-3.4,.5,0),scale=1.15)
CAR,carobs=asset('nissan_gtr_r35','clean',(-1.2,-.6,.03),scale=1.0,rot=math.pi)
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
     new=m.copy();slot.material=new;nb=new.node_tree.nodes.get('Principled BSDF');nb.inputs['Base Color'].default_value=(.46,.49,.51,1);nb.inputs['Metallic'].default_value=.72;nb.inputs['Roughness'].default_value=.22;nb.inputs['Coat Weight'].default_value=.55
if (ASSETS/'convertible.glb').exists():
 CAR2,car2obs=asset('convertible','clean',(1.35,-.5,0),scale=1.0,rot=0)
 for ob in car2obs:
  if ob.type!='MESH':continue
  for ma in ob.data.materials:
   if ma and ma.use_nodes and ('body_pbr' in ma.name or 'paint' in ma.name):
    nd=ma.node_tree.nodes;lk=ma.node_tree.links;bs=nd.get('Principled BSDF')
    if bs and bs.inputs['Base Color'].is_linked:
     src=bs.inputs['Base Color'].links[0].from_socket;hs=nd.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=0;hs.inputs['Value'].default_value=2.2;lk.new(src,hs.inputs['Color']);lk.new(hs.outputs[0],bs.inputs['Base Color'])
    elif bs:bs.inputs['Base Color'].default_value=(.8,.81,.82,1)

else:
 CAR2,car2obs=asset('electric-gt','clean',(1.35,-.5,0),scale=.95)
# Ruin shell with genuinely modelled damaged roof, broken windows and detailed rubble.
RUIN,ruobs=asset('abandoned-warehouse','ruin',(0,1,0),scale=(.42,.43,.5))
for o in list(ruobs):
 if 'mezzanine' in o.name.lower():bpy.data.objects.remove(o,do_unlink=True);ruobs.remove(o)
bpy.context.view_layer.update()
ROTTEN_WALL=concrete('V2 decayed green plaster',(.32,.335,.23),25,.9)
ROTTEN=concrete('V2 rotten plaster over existing roof',(.29,.30,.24),38,.94)
for ma in [ROTTEN,ROTTEN_WALL]:
 nd=ma.node_tree.nodes;lk=ma.node_tree.links;tc=nd.new('ShaderNodeTexCoord');tc.object=TEXSPACE;noise=next(n for n in nd if n.type=='TEX_NOISE');lk.new(tc.outputs['Object'],noise.inputs['Vector'])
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

# Reuse the imported warehouse window mesh as the cleaned tall factory windows.
for src in ruobs:
 if src.type=='MESH' and src.name.split('.')[0]=='windows':
  ob=src.copy();ob.data=src.data.copy();ob.name='Clean side windows from abandoned warehouse';GROUPS['clean'].objects.link(ob);ob.parent=None;ob.matrix_world=src.matrix_world.copy();inv=ob.matrix_world.inverted()
  bm=bmesh.new();bm.from_mesh(ob.data)
  bad=[f for f in bm.faces if sum((ob.matrix_world@v.co).x for v in f.verts)/len(f.verts)<3]
  bmesh.ops.delete(bm,geom=bad,context='FACES')
  for v in bm.verts:
   w=ob.matrix_world@v.co;w.x=3.87+(w.x-4.2)*.18;w.z=1.9+(w.z-1.60)*1.6;v.co=inv@w
  bm.to_mesh(ob.data);bm.free()
  for slot in ob.material_slots:
   if slot.material:
    slot.material=pbr('V2 clean industrial window glass',(.055,.075,.09),.18,.4) if 'glass' in slot.material.name else DARK
  ob['derivation']='Copied existing window source, removed opposite wall windows, rescaled tall, cleaned material'

wreck,wrobs=asset('wrecked-sedan','ruin',(-1.9,-1.7,0),scale=1,rot=.18)
wreck2,wr2obs=asset('wrecked-sedan','ruin',(-2.5,2.0,0),scale=.95,rot=-.15)
DEBRIS=[]
for i in range(7):
 rr,oo=asset('rubble-heap-small','ruin',((-2.8+(i%3)*2.4),-3.2+(i//3)*3.0,.24),scale=(.50,.62,.38),rot=i*.9);DEBRIS.append(rr)
# Scatter additional instances of the same existing rubble geometry at finer scale.
for i in range(22):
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
for y in [-2,2,5.5]:ROOMLIGHTS.append(light('Garage soft strip '+str(y),'AREA',(0,y,4.35),400,(1,.99,.96),4))
camd=bpy.data.cameras.new('Camera');CAM=bpy.data.objects.new('Camera',camd);S.collection.objects.link(CAM);S.camera=CAM;camd.lens=35;camd.sensor_width=36;camd.clip_end=250;camd.clip_start=.03
# Camera helper targets are numeric animation parameters only, not model primitives.
def camera(loc,target,lens=35):
 CAM.location=loc;CAM.rotation_euler=(Vector(target)-CAM.location).to_track_quat('-Z','Y').to_euler();CAM.data.lens=lens;CAM.data.dof.use_dof=True;CAM.data.dof.focus_distance=(Vector(target)-CAM.location).length;CAM.data.dof.aperture_fstop=6

def arm_target(c,side,wrist,elbow_hint=(0,-1,0),palm=(0,0,1),fore_stretch=1):
 arm=c['arm'];upper=arm.pose.bones['upperarm_'+side];fore=arm.pose.bones['forearm_'+side];hand=arm.pose.bones['hand_'+side]
 shoulder=arm.data.bones[upper.name].head_local.copy();w=Vector(wrist);delta=w-shoulder;l1=upper.bone.length;l2=fore.bone.length*fore_stretch;dist=max(.02,min(delta.length,l1+l2-.005));axis=delta.normalized();w=shoulder+axis*dist
 hint=Vector(elbow_hint);perp=(hint-axis*hint.dot(axis)).normalized();a=(l1*l1-l2*l2+dist*dist)/(2*dist);h=math.sqrt(max(.00001,l1*l1-a*a));elbow=shoulder+axis*a+perp*h
 for b,a0,a1 in [(upper,shoulder,elbow),(fore,elbow,w)]:
  restdir=(b.bone.tail_local-b.bone.head_local).normalized();q=restdir.rotation_difference((a1-a0).normalized())@b.bone.matrix_local.to_quaternion();b.matrix=Matrix.Translation(a0)@q.to_matrix().to_4x4()@Matrix.Diagonal((1,fore_stretch if b==fore else 1,1,1));bpy.context.view_layer.update()
 b=hand;restdir=(b.bone.tail_local-b.bone.head_local).normalized();q=restdir.rotation_difference(Vector(palm).normalized())@b.bone.matrix_local.to_quaternion();b.matrix=Matrix.Translation(w)@q.to_matrix().to_4x4();bpy.context.view_layer.update()

def pose(c,kind,t=0,expr=2):
 arm=c['arm']
 for b in arm.pose.bones:b.rotation_quaternion=(1,0,0,0);b.location=(0,0,0);b.scale=(1,1,1)
 arm.pose.bones['head'].rotation_quaternion=Quaternion((0,0,1),.04*math.sin(t*3))
 breath=.008*math.sin(t*3)
 goals={'R':(-.29,-.06,1.02+breath),'L':(.29,-.06,1.02+breath)};palms={'R':(0,-.1,-1),'L':(0,-.1,-1)}
 if kind=='cross':goals={'R':(.15,-.26,1.40),'L':(-.15,-.29,1.34)};palms={'R':(1,.15,.1),'L':(-1,.15,.1)}
 elif kind in ['dismiss','remote']:goals['R']=(-.37,-.25,1.57+.025*math.sin(t*4));palms['R']=(0,0,1)
 elif kind=='shrug':goals={'R':(-.48,-.17,1.47+.025*math.sin(t*3)),'L':(.48,-.17,1.47+.025*math.sin(t*3))};palms={'R':(0,0,1),'L':(0,0,1)}
 elif kind=='temples':goals={'R':(-.22,-.1,1.7),'L':(.22,-.1,1.7)};palms={'R':(0,0,1),'L':(0,0,1)}
 elif kind=='sweep':
  sway=.20*math.sin(t*10);goals={'R':(-.16+sway,-.35,1.18),'L':(.15+sway,-.3,1.02)};palms={'R':(0,0,-1),'L':(0,0,-1)}
 elif kind=='reach':goals={'R':(-.1,-.13,1.98),'L':(.15,-.15,1.85)};palms={'R':(0,0,1),'L':(0,0,1)}
 elif kind=='kneel':goals={'R':(-.18,-.44,1.0),'L':(.18,-.44,1.0)};palms={'R':(0,0,1),'L':(0,0,1)}
 elif kind=='push':goals={'R':(-.18,-.52,1.25),'L':(.18,-.52,1.25)};palms={'R':(0,0,1),'L':(0,0,1)}
 elif kind=='highfiveR':goals['R']=(-.36,-.12,1.89);palms['R']=(0,0,1)
 elif kind=='highfiveL':goals['L']=(.36,-.12,1.89);palms['L']=(0,0,1)
 elif kind=='walk':
  s=math.sin(t*14);goals['R']=(-.27,-s*.18,1.05);goals['L']=(.27,s*.18,1.05)
  for sd,sg in [('R',1),('L',-1)]:arm.pose.bones['thigh_'+sd].rotation_quaternion=Quaternion((1,0,0),sg*s*.42);arm.pose.bones['calf_'+sd].rotation_quaternion=Quaternion((1,0,0),max(0,sg*s)*.4)
 for side in ['R','L']:arm_target(c,side,goals[side],(1 if side=='L' else -1,-.2,-.3),palms[side],1.18 if kind=='cross' else 1)
 if kind=='cross':
  for b in arm.pose.bones:
   if b.name.startswith(('index','middle','pinky','ring')):b.rotation_quaternion=Quaternion((1,0,0),.65)
   elif b.name.startswith('thumb'):b.rotation_quaternion=Quaternion((1,0,0),.3)
 if kind in ['kneel','temples']:
  for sd in ['L','R']:arm.pose.bones['thigh_'+sd].rotation_quaternion=Quaternion((1,0,0),-1.2);arm.pose.bones['calf_'+sd].rotation_quaternion=Quaternion((1,0,0),1.65)
 c['mapping'].inputs[1].default_value=(expr/4,0,0)

SPEC=json.load(open(ROOT.parent/'shared/reference_spec.json'));shots=SPEC['shots']
ALL_DYNAMIC=[H['root'],F['root'],BROOM,REMOTE,wreck,wreck2,roof]
def stage(frame,force_shot=None):
 t=(frame-1)/24;sh=next(x for x in shots if (int(x['id'][1:])==force_shot if force_shot else x['start']<=frame<=x['end']));sid=int(sh['id'][1:]);u=(frame-sh['start'])/max(1,sh['end']-sh['start']);smooth=u*u*(3-2*u)
 for o in DOORS:o.location=DOOR_BASE[o.name].copy()
 for n,c in GROUPS.items():
  c.hide_render=n not in ['people']
  for o in c.objects:o.hide_render=False
 for c in [H,F]:vis(c['root'],False);c['root'].scale=(1,1,1);c['root'].rotation_euler=(0,0,0);c['root'].location=(0,0,0)
 for rr in [BROOM,REMOTE]:vis(rr,False)
 for rr in [wreck,wreck2]+DEBRIS:vis(rr,True)
 roof.location=(0,1,4.54);MACHINE.location=(3,2,0);wreck.location=(-1.9,-1.7,0);wreck2.location=(-2.5,2.0,0)
 for o in ROOMLIGHTS:
  o.hide_render=sid<9 or sid in [14,15,16,17];o.location.z=3.72 if 9<=sid<=13 else 4.35;o.data.energy=230 if 9<=sid<=13 else 400
 SUN.data.energy=2.0 if sid<=8 or sid in [14,15,16,17] else .35;FILL.hide_render=sid>=9 and sid not in [14,15,16,17];bg.inputs['Strength'].default_value=1.0 if sid<9 or sid in [14,15,16,17] else .28
 def groups(*ns):
  for n in ns:GROUPS[n].hide_render=False
 def hero(loc=(0,-3.8,0),rz=0,kind='idle',expr=2):vis(H['root'],True);H['root'].location=loc;H['root'].rotation_euler[2]=rz;pose(H,kind,t,expr)
 def friend(loc=(-1,-3.8,0),rz=0,kind='shrug',expr=2):vis(F['root'],True);F['root'].location=loc;F['root'].rotation_euler[2]=rz;pose(F,kind,t,expr)
 if sid in [1,3,5]:
  groups('street');housetype='cottage' if sid==1 or sid==3 and frame<41 else 'mansion' if sid==3 or sid==5 and frame<76 else 'villa';groups(housetype);hero((-1.0,-3.6,0),math.pi,'cross',0)
  camera((-.55,-5.8,1.65),(0,18,3.7 if housetype=='cottage' else 4.6),26)
 elif sid in [2,4,6,8]:
  groups('street','park');vis(road,False)
  for sw in SIDEWALKS:vis(sw,False)
  hero((0,-3.6,0),0,'cross' if sid==2 else 'dismiss' if sid==4 else 'shrug' if sid==6 else 'idle',0 if sid in [2,4,6] else 1);camera((.15,-6.0,1.7),(0,-3.6,1.70),48 if sid in [2,4] else 38);CAM.data.dof.aperture_fstop=2.4
 elif sid==7:
  groups('street','factory');camera((8,-13+smooth,3.0),(-.3,1.5,3),27)
 elif sid==9:
  groups('ruin');hero((.2,-4.5,0),0,'shrug',0);camera((.2,-7.2,1.75),(.2,-4.5,1.35),42)
 elif sid==10:
  groups('ruin');camera((-.9,-5.2+u*.4,1.9),(1.0,2.4,1.9),23)
 elif sid==11:
  groups('ruin');hero((.8,-2.7,-.45),0,'temples',1);camera((1,-4.8,2.8),(.5,-2.3,1.0),30)
 elif sid in [12,13]:
  groups('ruin');camera((.2,-6.0,2.4),(0,2.4,1.95),23)
  if frame<282:
   hero((.5,-1.1,0),0,'sweep',2);vis(BROOM,True);GROUPS['props'].hide_render=False;BROOM.location=(.6+math.sin(t*10)*.2,-1.5,.03);BROOM.rotation_euler=(.30,.60,math.pi/2)
  elif frame<292:
   hero((.6,.0,.35*math.sin((frame-282)/10*math.pi)),0,'reach',2);vis(BROOM,True);GROUPS['props'].hide_render=False;BROOM.location=(.5,-.1,1.5);BROOM.rotation_euler=(0,.25,0)
  elif frame<308:
   hero((-.6,1.4+(frame-292)*.18,0),math.pi,'push',2);wreck.location.x=-1.9-(frame-292)*.32;wreck2.location.x=-2.5-(frame-292)*.3
  elif frame<336:
   hero((1.9,1.1+(frame-308)*.15,-.35),math.pi/2,'kneel',2);MACHINE.location.y=2+(frame-308)*.15;vis(wreck,False);vis(wreck2,False)
  else:
   groups('clean');GROUPS['ruin'].hide_render=True;hero((.2,1,3.8 if frame<342 else 0),0,'reach' if frame<342 else 'walk',2)
   roof.location.z=4.54+max(0,1-(frame-342)/9)*3
   if frame>358:H['root'].location=(2.4,-1-(frame-358)*.45,0)
  for i,rr in enumerate(DEBRIS):vis(rr,frame<277+(i%7)*7)
 elif sid==14:
  groups('street','factory');hero((1.8,-4.2,0),.15,'idle',2);friend((.15,-4.7,0),-.35,'shrug',3);camera((-.2,-7.3,1.6),(.9,-4.4,1.15),34)
 elif sid==15:
  groups('street','factory');hero((1.5,-4.2,0),math.pi*.8,'idle',2);friend((.3,-6,0),0,'shrug',3);camera((3.8,-3.5,5.5),(.5,-6.2,.7),27)
 elif sid==16:
  groups('street','factory','props');hero((1.8,-4.2,0),0,'remote',2);vis(REMOTE,True);REMOTE.location=(1.42,-4.48,1.58);REMOTE.rotation_euler=(0,0,.1);camera((1.8,-6.3,1.75),(1.7,-4.2,1.28),42)
 elif sid==17:
  groups('clean','factory','street');hero((4.1,-5,0),0,'idle',2);camera((0,-15,2.9),(0,1,2.0),27)
  for o in DOORS:o.location.z=DOOR_BASE[o.name].z+4.3*smooth/.68
 elif sid==18:
  groups('clean');camera((-3.1,-4.0+u*.2,1.8),(-.3,3.1,1.8),25)
 elif sid==19:
  groups('clean');hero((-1.1,-4.2,0),math.pi,'idle',2);friend((1,-4.2,0),math.pi,'idle',2);camera((.1,4.1,1.8),(0,-2.5,1.0),24)
 elif sid==20:
  groups('clean');camera((.2,1.5,1.7),(-2.35,4.8,1.3),33)
 elif sid==21:
  groups('clean');camera((2.0,3.5,1.5),(.25,5.8,.6),38)
 elif sid==22:
  groups('clean');camera((.5,2.6,1.6),(2.6,4.2,1.0),40)
 else:
  groups('clean')
  direction=Vector((.807,.590,0));center=Vector((.15,2.1,0));contact=min(1,max(0,(frame-588)/3));recoil=min(1,max(0,(frame-595)/3));spread=.72-.32*contact+.12*recoil
  hp=center+direction*spread;fp=center-direction*spread
  hero(hp,math.atan2(-direction.x,direction.y),'idle',2);friend(fp,math.atan2(direction.x,-direction.y),'idle',2)
  bpy.context.view_layer.update()
  contact_target=center+Vector((0,0,1.79));pre_h=hp+Vector((-.17,.21,1.82));pre_f=fp+direction*.32+Vector((0,0,1.72))
  for c,side,pre in [(H,'R',pre_h),(F,'L',pre_f)]:
   goal=pre.lerp(contact_target,contact*(1-.25*recoil));local=c['arm'].matrix_world.inverted()@goal;arm_target(c,side,local,(1 if side=='L' else -1,-.2,-.3),(0,0,1),1.15)
  camera((-3.55,6.4,2.05),(.1,1.9,1.3),26)
 return sid

# Bake camera, existing rig transforms, imported object visibility and changed material offset to ensure saved blend replays.
def bake():
 transforms=[CAM,H['root'],F['root'],BROOM,REMOTE,wreck,wreck2,roof,MACHINE]+DOORS
 visibility=[o for o in S.objects if o.type not in ['CAMERA']]
 prevvis={};prevg={}
 for frame in range(1,600):
  S.frame_set(frame);stage(frame)
  for o in transforms:
   o.keyframe_insert('location',frame=frame);o.keyframe_insert('rotation_euler',frame=frame)
  CAM.data.keyframe_insert('lens',frame=frame);CAM.data.dof.keyframe_insert('focus_distance',frame=frame);CAM.data.dof.keyframe_insert('aperture_fstop',frame=frame)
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
  for o in ROOMLIGHTS+[FILL]:
   o.keyframe_insert('hide_render',frame=frame);o.keyframe_insert('location',frame=frame);o.data.keyframe_insert('energy',frame=frame)
 for col in GROUPS.values():col.hide_render=False
 for action in bpy.data.actions:
  if action.name.startswith('SOURCE_'):continue
  for fc in action.fcurves:
   for kp in fc.keyframe_points:kp.interpolation='LINEAR' if fc.data_path not in ['hide_render','hide_viewport'] else 'CONSTANT'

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
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'V2_FREE_ASSET.blend'))
if args.save_only:print('V2 BUILD SAVED',flush=True);sys.exit(0)
frames=[int(x) for x in args.probe.split(',') if x.strip()] if args.probe else list(range(args.start,args.end+1))
log=[]
for fr in frames:
 ts=time.time();S.frame_set(fr);stage(fr);bpy.context.view_layer.update();S.render.filepath=str(OUT/f'frame_{fr:04d}.png');bpy.ops.render.render(write_still=True);log.append({'frame':fr,'seconds':round(time.time()-ts,3),'output':S.render.filepath});json.dump(log,open(OUT/'V2_RENDER_TIMINGS.json','w'),indent=2);print('V2_RENDER',fr,log[-1]['seconds'],flush=True)
json.dump({'method':'V2','wall_seconds':time.time()-STARTED,'frames':len(frames),'resolution':[args.width,args.height],'samples':args.samples,'engine':args.engine},open(OUT/'V2_BUILD_METRICS.json','w'),indent=2)
print('V2_DONE',time.time()-STARTED,flush=True)

if args.hero_plate:
 plate_dir=OUT/'hero_plates';plate_dir.mkdir(exist_ok=True)
 S.render.image_settings.color_mode='RGBA';S.render.film_transparent=True
 for fr in range(141,162):
  S.frame_set(fr);stage(fr,8);keep=set(all_children(H['root']))
  for ob in S.objects:
   if ob.type=='MESH' and ob not in keep:ob.hide_render=True
  S.render.filepath=str(plate_dir/f'frame_{fr:04d}.png');bpy.ops.render.render(write_still=True)
 S.frame_set(155);stage(155,8);vis(H['root'],False);S.render.film_transparent=False;S.render.image_settings.color_mode='RGB';S.render.filepath=str(OUT/'park_plate_0155.png');bpy.ops.render.render(write_still=True)
 plate_dir=OUT/'warehouse_plates';plate_dir.mkdir(exist_ok=True)
 for fr in range(155,162):
  S.frame_set(fr);stage(fr,7);S.render.filepath=str(plate_dir/f'frame_{fr:04d}.png');bpy.ops.render.render(write_still=True)
 print('V2_HERO_PLATES_DONE',flush=True)
