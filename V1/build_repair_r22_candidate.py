"""Dream House V1: hybrid Blender scene with original articulated cartoon rigs.
All images are Blender renders. External model provenance is in assets_manifest.json.
Frame 1 corresponds to source t=0. 599 frames at 24 fps.
"""
import bpy, math, random, sys, argparse, json, os, time
from pathlib import Path
from mathutils import Vector, Matrix

BASE=Path(__file__).resolve().parent
random.seed(120126)
p=argparse.ArgumentParser()
p.add_argument('--output',default=str(BASE/'renders'))
p.add_argument('--start',type=int,default=1);p.add_argument('--end',type=int,default=599)
p.add_argument('--width',type=int,default=1080);p.add_argument('--height',type=int,default=1920)
p.add_argument('--samples',type=int,default=32);p.add_argument('--probe',default='')
p.add_argument('--build-only',action='store_true');p.add_argument('--save-blend',action='store_true')
p.add_argument('--engine',default='BLENDER_EEVEE_NEXT')
p.add_argument('--no-denoise',action='store_true')
p.add_argument('--hero-plate',action='store_true')
p.add_argument('--hero-plate-only',action='store_true')
p.add_argument('--aux-probe',default='')
args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
OUT=Path(args.output);OUT.mkdir(parents=True,exist_ok=True)
started=time.time()
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
for d in bpy.data.materials: bpy.data.materials.remove(d)
sc=bpy.context.scene;sc.render.engine=args.engine
sc.render.resolution_x=args.width;sc.render.resolution_y=args.height;sc.render.resolution_percentage=100
sc.render.fps=24;sc.frame_start=1;sc.frame_end=599
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.color_depth='8'
sc.render.film_transparent=False
sc.render.threads_mode='FIXED'  # Preserve the -t CLI limit for fair measured renders.
if args.engine=='BLENDER_EEVEE_NEXT':
    sc.eevee.taa_render_samples=args.samples
    sc.eevee.use_raytracing=False
else:
    sc.cycles.samples=args.samples;sc.cycles.use_denoising=not args.no_denoise
    sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.07
sys.path.insert(0,str(BASE.parent/'shared/tools'))
from render_profile import apply_cycles_profile
controlled_profile=apply_cycles_profile(sc,args.samples,not args.no_denoise,threads=4)
sc.view_settings.view_transform='Standard';sc.view_settings.look='Medium High Contrast' if 'Medium High Contrast' in [i.name for i in sc.view_settings.bl_rna.properties['look'].enum_items] else 'None'
sc.view_settings.exposure=0;sc.view_settings.gamma=1
sc.world.use_nodes=True
wn=sc.world.node_tree.nodes;wn.clear();out=wn.new('ShaderNodeOutputWorld');bg=wn.new('ShaderNodeBackground');cloud=wn.new('ShaderNodeTexNoise');cloud.inputs['Scale'].default_value=3.8;cloud.inputs['Detail'].default_value=4
coord=wn.new('ShaderNodeTexCoord');sc.world.node_tree.links.new(coord.outputs['Normal'],cloud.inputs['Vector'])
cr=wn.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.48;cr.color_ramp.elements[0].color=(.24,.43,.71,1);cr.color_ramp.elements[1].position=.66;cr.color_ramp.elements[1].color=(.88,.91,.96,1)
bg.inputs['Strength'].default_value=.65;sc.world.node_tree.links.new(cloud.outputs['Fac'],cr.inputs[0]);sc.world.node_tree.links.new(cr.outputs[0],bg.inputs[0]);sc.world.node_tree.links.new(bg.outputs[0],out.inputs[0])

def mat(name,color,metal=0,rough=.5,emit=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    n=m.node_tree.nodes.get('Principled BSDF');n.inputs['Base Color'].default_value=(*color,1);n.inputs['Roughness'].default_value=rough;n.inputs['Metallic'].default_value=metal
    if emit:n.inputs['Emission Color'].default_value=(*color,1);n.inputs['Emission Strength'].default_value=emit
    return m
def flat(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;n=m.node_tree.nodes;n.clear();e=n.new('ShaderNodeEmission');e.inputs[0].default_value=(*color,1);o=n.new('ShaderNodeOutputMaterial');m.node_tree.links.new(e.outputs[0],o.inputs[0]);return m
def noisy(name,c1,c2,scale=4,rough=.8,bump=.1):
    m=mat(name,c1,rough=rough);n=m.node_tree.nodes;l=m.node_tree.links;bs=n.get('Principled BSDF');tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=scale;tex.inputs['Detail'].default_value=5;tex.inputs['Roughness'].default_value=.78
    coord=n.new('ShaderNodeTexCoord');l.new(coord.outputs['Object'],tex.inputs['Vector']);r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.2;r.color_ramp.elements[0].color=(*c1,1);r.color_ramp.elements[1].position=.78;r.color_ramp.elements[1].color=(*c2,1);l.new(tex.outputs['Fac'],r.inputs[0]);l.new(r.outputs[0],bs.inputs['Base Color'])
    micro=n.new('ShaderNodeTexNoise');micro.inputs['Scale'].default_value=65;micro.inputs['Detail'].default_value=3;l.new(coord.outputs['Object'],micro.inputs['Vector']);bn=n.new('ShaderNodeBump');bn.inputs['Strength'].default_value=.35;bn.inputs['Distance'].default_value=bump;l.new(micro.outputs['Fac'],bn.inputs['Height']);l.new(bn.outputs[0],bs.inputs['Normal']);return m
BLACK=flat('ink black',(.001,.001,.001));WHITE=flat('tooth white',(.96,.97,.96));SKIN=flat('peach skin',(.68,.32,.22));SKIN_L=flat('peach highlight',(.77,.42,.3));HAIR=flat('dark brown hair',(.042,.015,.008));HAIR_L=flat('hair plane highlight',(.063,.027,.015));RED=flat('hoodie red',(.64,.015,.006));RED_L=flat('hoodie lit vermillion',(.71,.028,.008));RED_D=flat('hoodie shade',(.48,.006,.003));GREY=flat('trouser grey',(.19,.19,.19));GREY_L=flat('trouser light',(.25,.25,.25));SHOE=flat('shoe',(.5,.5,.47));GREEN=flat('polo green',(.11,.26,.026));GREEN_L=flat('polo highlight',(.17,.34,.042));TAN=flat('friend warm tan',(.55,.235,.075))
concrete=noisy('finished concrete',(.25,.25,.235),(.52,.51,.48),3,.8,.015)
def aged_plaster(name,ceiling=False):
    m=mat(name,(.18,.18,.09),rough=.97);n=m.node_tree.nodes;l=m.node_tree.links;bs=n.get('Principled BSDF')
    geo=n.new('ShaderNodeNewGeometry');macro=n.new('ShaderNodeTexNoise');macro.inputs['Scale'].default_value=1.15 if ceiling else .72;macro.inputs['Detail'].default_value=6;macro.inputs['Roughness'].default_value=.8;macro.inputs['Distortion'].default_value=.25;l.new(geo.outputs['Position'],macro.inputs['Vector'])
    r=n.new('ShaderNodeValToRGB');r.color_ramp.elements.remove(r.color_ramp.elements[1])
    palette=[(.25,(.012,.018,.005,1)),(.45,(.027,.038,.009,1)),(.515,(.075,.090,.024,1)),(.56,(.27,.25,.135,1)),(.615,(.49,.46,.35,1)),(.75,(.60,.57,.47,1))] if ceiling else [(.24,(.025,.038,.012,1)),(.43,(.08,.095,.026,1)),(.50,(.22,.23,.10,1)),(.555,(.46,.44,.31,1)),(.65,(.59,.57,.45,1))]
    for i,(v,col) in enumerate(palette):e=r.color_ramp.elements[0] if i==0 else r.color_ramp.elements.new(v);e.position=v;e.color=col
    r.color_ramp.interpolation='EASE';l.new(macro.outputs['Fac'],r.inputs[0])
    fine=n.new('ShaderNodeTexNoise');fine.inputs['Scale'].default_value=28;fine.inputs['Detail'].default_value=4;fine.inputs['Roughness'].default_value=.85;l.new(geo.outputs['Position'],fine.inputs['Vector'])
    mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.30;l.new(r.outputs[0],mix.inputs[1]);l.new(fine.outputs['Fac'],mix.inputs[2]);l.new(mix.outputs[0],bs.inputs['Base Color'])
    cracks=n.new('ShaderNodeTexVoronoi');cracks.feature='DISTANCE_TO_EDGE';cracks.inputs['Scale'].default_value=6.5;l.new(geo.outputs['Position'],cracks.inputs['Vector'])
    cr=n.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.006;cr.color_ramp.elements[1].position=.028;l.new(cracks.outputs['Distance'],cr.inputs[0])
    bump1=n.new('ShaderNodeBump');bump1.inputs['Strength'].default_value=.65;bump1.inputs['Distance'].default_value=.045;l.new(cr.outputs[0],bump1.inputs['Height'])
    bump2=n.new('ShaderNodeBump');bump2.inputs['Strength'].default_value=.4;bump2.inputs['Distance'].default_value=.022;l.new(fine.outputs['Fac'],bump2.inputs['Height']);l.new(bump1.outputs[0],bump2.inputs['Normal']);l.new(bump2.outputs[0],bs.inputs['Normal']);return m
dirty=aged_plaster('aged damp green peeling wall')
ceiling_dirty=aged_plaster('black green fractured ceiling plaster',True)
floor_dirty=noisy('oil soaked dusty pale industrial floor',(.12,.12,.09),(.53,.50,.42),2.5,.96,.055)
asphalt=noisy('weathered asphalt',(.055,.06,.063),(.16,.17,.18),3,.94,.02)
grass=noisy('patchy grass',(.04,.065,.015),(.19,.27,.07),1,.96,.04)
rust=noisy('flaking iron rust',(.07,.025,.012),(.28,.12,.045),9,.9,.07)
metal=mat('black steel',(.02,.025,.025),.65,.3);silver=mat('polished grey steel',(.43,.47,.49),.9,.25)
whiteplaster=noisy('warm white plaster',(.66,.65,.61),(.88,.87,.82),4,.8,.008)
glass=mat('dark glass',(.06,.13,.16),.5,.12)
factory_glass=mat('factory window glass',(.7,.79,.84),0,.03)
factory_glass.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value=1
wood=noisy('vertical hardwood',(.11,.05,.02),(.43,.24,.11),5,.65,.01)
charcoal=noisy('charcoal cladding',(.035,.038,.04),(.105,.11,.12),3,.7,.008)
lightmat=mat('LED luminous strip',(.92,.96,1),rough=.3,emit=4)

def empty(name,loc=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,None);sc.collection.objects.link(o);o.location=loc;o.parent=parent;return o
def cube(name,loc,scale,ma,bev=0,parent=None):
    x,y,z=[v/2 for v in scale];me=bpy.data.meshes.new(name)
    me.from_pydata([(-x,-y,-z),(-x,-y,z),(-x,y,-z),(-x,y,z),(x,-y,-z),(x,-y,z),(x,y,-z),(x,y,z)],[],[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)])
    o=bpy.data.objects.new(name,me);sc.collection.objects.link(o);o.location=loc
    if ma:o.data.materials.append(ma)
    if bev:
        mod=o.modifiers.new('soft manufactured edges','BEVEL');mod.width=bev;mod.segments=2
        mod=o.modifiers.new('weighted normals','WEIGHTED_NORMAL')
    o.parent=parent;return o
def cyl(name,a,b,r,ma,vertices=16,parent=None):
    a,b=Vector(a),Vector(b);d=b-a;h=d.length/2
    vs=[(r*math.cos(i*math.tau/vertices),r*math.sin(i*math.tau/vertices),zz)for zz in [-h,h]for i in range(vertices)]
    fs=[(i,(i+1)%vertices,(i+1)%vertices+vertices,i+vertices)for i in range(vertices)]+[tuple(range(vertices-1,-1,-1)),tuple(range(vertices,vertices*2))]
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);o=bpy.data.objects.new(name,me);sc.collection.objects.link(o);o.location=(a+b)/2;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(ma);o.parent=parent
    for q in o.data.polygons:q.use_smooth=len(q.vertices)==4
    return o
def line(name,pts,ma=BLACK,thick=.008,parent=None,closed=False):
    if name in ['brow','profile brow','profile closed eye','nose','profile smile'] and len(pts)==3:
        aa,bb,cc=pts;pts=[tuple((1-t)**2*aa[k]+2*t*(1-t)*bb[k]+t*t*cc[k] for k in range(3))for t in [i/16 for i in range(17)]]
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.resolution_u=1;c.bevel_depth=thick;c.bevel_resolution=2
    sp=c.splines.new('POLY');sp.points.add(len(pts)-1)
    for p,v in zip(sp.points,pts):p.co=(*v,1)
    sp.use_cyclic_u=closed;o=bpy.data.objects.new(name,c);sc.collection.objects.link(o);c.materials.append(ma);o.parent=parent;return o
def poly(name,pts,ma,depth=0,parent=None,outline=True,weight=.012):
    # S02-only front crossed-arm artwork: round sleeve corners and knuckles.
    # This changes existing authored mesh contours, not poses or other shots.
    if name in {'cross lower sleeve','cross shoulder right','cross near forearm',
                'cross far hand','cross gripping hand','cross sleeve shaded edge'}:
        for _ in range(3):
            pts=[q for i,a in enumerate(pts) for q in
                 [(a[0]*.75+pts[(i+1)%len(pts)][0]*.25,a[1]*.75+pts[(i+1)%len(pts)][1]*.25),
                  (a[0]*.25+pts[(i+1)%len(pts)][0]*.75,a[1]*.25+pts[(i+1)%len(pts)][1]*.75)]]
    if name in ['eyelid','smiling lips','teeth','curled fingers','hoodie body','hood','sleeve upper','sleeve forearm','trouser thigh','trouser shin','white sneaker']:
        for _ in range(2 if name in ['eyelid','smiling lips','teeth','curled fingers'] else 1):pts=[q for i,a in enumerate(pts) for q in [(a[0]*.75+pts[(i+1)%len(pts)][0]*.25,a[1]*.75+pts[(i+1)%len(pts)][1]*.25),(a[0]*.25+pts[(i+1)%len(pts)][0]*.75,a[1]*.25+pts[(i+1)%len(pts)][1]*.75)]]
    me=bpy.data.meshes.new(name);me.from_pydata([(x,depth,z)for x,z in pts],[],[list(range(len(pts)))]);me.materials.append(ma);o=bpy.data.objects.new(name,me);sc.collection.objects.link(o);o.parent=parent
    if outline:line(name+' ink',[(x,depth-.002,z)for x,z in pts],BLACK,weight,parent,True)
    return o
def oval(name,x,z,rx,rz,ma,depth,parent,outline=False):
    return poly(name,[(x+rx*math.cos(t*math.tau/32),z+rz*math.sin(t*math.tau/32))for t in range(32)],ma,depth,parent,outline,weight=.007)
def descendants(root):return [root]+list(root.children_recursive)
def visible_range(objects,a,b):
    for o in objects:
        for f,v in [(1,a>1),(a,False),(b+1,True)]:o.hide_render=v;o.keyframe_insert(data_path='hide_render',frame=f)
def kf(o,f,loc=None,rot=None,scale=None):
    if loc is not None:o.location=loc;o.keyframe_insert('location',frame=f)
    if rot is not None:o.rotation_euler=rot;o.keyframe_insert('rotation_euler',frame=f)
    if scale is not None:o.scale=scale;o.keyframe_insert('scale',frame=f)
_asset_cache={}
def import_asset(slug,loc=(0,0,0),rot=0,scale=1):
    if slug in _asset_cache:
        r=clone_hierarchy(_asset_cache[slug],'ASSET '+slug,loc,rot);r.scale=(scale,)*3;return r
    if slug=='nissan_gtr_r35':f=BASE/'assets/decoded/nissan_gtr_r35.glb'
    elif slug in ['nissan_skyline_r34','honda_nsx_1990']:f=BASE/'assets'/f'{slug}.glb'
    else:
        f=BASE/'assets/tevy/decoded'/f'{slug}.glb'
        if not f.exists():f=BASE/'assets/tevy'/f'{slug}.glb'
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(f));objs=list(set(bpy.data.objects)-before)
    for o in objs:o.animation_data_clear()
    for a in bpy.data.actions:
        if a.users==0:bpy.data.actions.remove(a)
    root=empty('ASSET '+slug)
    for o in objs:
        if o.parent not in objs:o.parent=root
    bpy.context.view_layer.update()
    pts=[o.matrix_world@Vector(v)for o in objs if o.type=='MESH'for v in o.bound_box]
    if pts:
        mn=Vector([min(p[i]for p in pts)for i in range(3)]);mx=Vector([max(p[i]for p in pts)for i in range(3)]);center=Vector(((mn.x+mx.x)/2,(mn.y+mx.y)/2,mn.z))
        for o in root.children:o.location-=center
    root.location=loc;root.rotation_euler[2]=rot;root.scale=(scale,)*3
    root['provenance']=slug;_asset_cache[slug]=root;return root
def clone_hierarchy(source,name,loc,rotation=None):
    original=descendants(source);copies={}
    for ob in original:
        c=ob.copy();c.animation_data_clear();sc.collection.objects.link(c);copies[ob]=c
    for ob,c in copies.items():c.parent=copies.get(ob.parent)
    r=copies[source];r.name=name;r.location=loc
    if rotation is not None:r.rotation_euler[2]=rotation
    return r
def area(name,loc,target,power,size,color=(1,1,1)):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color;o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
bpy.ops.object.light_add(type='SUN',location=(0,0,12));sun=bpy.context.object;sun.name='afternoon sun';sun.data.energy=1.45;sun.data.angle=.12;sun.rotation_euler=(.35,-.55,-.7)

class Cartoon:
    """Vector shapes modeled as Blender mesh + curves, articulated without image billboards."""
    def __init__(self,name,loc=(0,0,0),friend=False,back=False):
        self.root=empty(name,loc);self.name=name;self.back=back;skin=TAN if friend else SKIN;cloth=GREEN if friend else RED;lit=GREEN_L if friend else RED_L
        self.body=empty(name+' torso',parent=self.root);self.body.scale.x=1.25
        self.legs=[];self.shins=[];self.feet=[]
        for side in [-1,1]:
            leg=empty(name+f' leg {side}',(side*.135,0,.76),self.body);self.legs.append(leg)
            poly('trouser thigh',[(-.13,.03),(.13,.03),(.105,-.32),(.075,-.37),(-.11,-.37),(-.14,-.31)],GREY,.018,leg,False)
            line('thigh left contour',[(-.13,.014,.03),(-.14,.014,-.31),(-.11,.014,-.37)],BLACK,.012,leg)
            line('thigh right contour',[(.13,.014,.03),(.105,.014,-.32),(.075,.014,-.37)],BLACK,.012,leg)
            poly('trouser thigh light',[(-.02,.0),(.11,.0),(.08,-.32),(-.03,-.32)],GREY_L,.005,leg,False)
            shin=empty(name+f' knee {side}',(0,-.012,-.34),leg);self.shins.append(shin)
            poly('trouser shin',[(-.105,.03),(.10,.03),(.11,-.25),(.065,-.34),(-.12,-.33),(-.14,-.27)],GREY,.012,shin,False)
            line('shin left contour',[(-.105,.008,.03),(-.14,.008,-.27),(-.12,.008,-.33)],BLACK,.012,shin)
            line('shin right contour',[(.10,.008,.03),(.11,.008,-.25),(.065,.008,-.34)],BLACK,.012,shin)
            poly('trouser shin light',[(-.02,.015),(.085,.015),(.08,-.25),(.02,-.30),(-.04,-.28)],GREY_L,.003,shin,False)
            foot=empty(name+f' ankle {side}',(0,-.015,-.34),shin);self.feet.append(foot)
            poly('white sneaker',[(-.14,.10),(.10,.09),(.13,-.01),(.10,-.07),(-.17,-.07),(-.2,-.02)],SHOE,0,foot)
        self.kneellegs=empty(name+' folded kneeling trousers',parent=self.body)
        poly('trouser thigh',[(-.23,.78),(-.035,.78),(.015,.57),(-.005,.20),(-.025,.07),(-.10,.015),(-.20,.025),(-.265,.10),(-.27,.34)],GREY,.004,self.kneellegs,weight=.014)
        poly('trouser thigh',[(.0,.77),(.23,.77),(.50,.64),(.58,.53),(.57,.40),(.50,.35),(.37,.39),(.22,.48),(.025,.47)],GREY,.011,self.kneellegs,weight=.014)
        poly('kneeling trouser highlight',[(-.21,.70),(-.11,.73),(-.10,.13),(-.16,.08),(-.21,.13)],GREY_L,-.005,self.kneellegs,False)
        poly('hoodie body' ,[(-.29,1.33),(-.36,1.2),(-.29,.76),(-.22,.72),(.23,.72),(.31,.77),(.32,1.23),(.23,1.35)],cloth,0,self.body,weight=.017)
        poly('hoodie light panel',[(-.27,1.26),(-.13,1.35),(.07,1.28),(.01,.74),(-.22,.76)],lit,-.01,self.body,False)
        if friend:
            poly('left polo collar',[(-.24,1.34),(-.1,1.42),(.03,1.3),(-.13,1.18)],GREEN_L,-.03,self.body)
            poly('right polo collar',[(.03,1.3),(.14,1.42),(.25,1.31),(.11,1.2)],GREEN,-.035,self.body)
        else:
            poly('hood',[(-.22,1.34),(-.24,1.46),(-.1,1.48),(.1,1.48),(.25,1.39),(.22,1.28),(.02,1.2),(-.12,1.25)],cloth,-.03,self.body,weight=.012)
            poly('hood shade',[(-.18,1.43),(-.08,1.39),(0,1.26),(.14,1.41),(.22,1.37),(.18,1.31),(.02,1.22),(-.13,1.29)],RED_D,-.04,self.body,False)
        self.neck=None
        if friend:
            self.neck=empty(name+' neck bridge',(.065,0,0),self.body)
            poly('polo skin neck bridge',[(-.055,1.53),(.055,1.53),(.08,1.38),(-.08,1.38)],skin,.018,self.neck,False)
        self.head=empty(name+' head',(.065,-.055,1.41),self.body)
        self.head.scale.x=.68
        for side in [-1,1]:oval('ear',side*.24,.26,.028,.058,skin,0,self.head,True)
        face=[(-.23,.53),(-.25,.36),(-.24,.20),(-.21,.14),(-.15,.10),(-.07,.082),(.035,.085),(.13,.11),(.21,.16),(.25,.25),(.25,.5),(.15,.59),(-.12,.6)]
        self.face_mesh=poly('head',face,skin,-.01,self.head,weight=.013)
        if not back:
            poly('face lit plane',[(-.22,.49),(-.22,.22),(-.17,.16),(-.07,.115),(.075,.12),(.16,.17),(.19,.30),(.2,.5)],SKIN_L if not friend else TAN,-.018,self.head,False)
        hair=[(-.26,.40),(-.27,.58),(-.15,.72),(.14,.715),(.27,.59),(.24,.42),(.20,.44),(.20,.53),(.07,.555),(-.01,.54),(-.09,.57),(-.23,.55)]
        if friend:hair=[(-.25,.43),(-.3,.60),(-.27,.75),(-.19,.80),(.13,.81),(.26,.75),(.29,.63),(.25,.48),(.16,.5),(.02,.49),(-.1,.54),(-.21,.5)]
        poly('angular hair',hair,HAIR,-.04,self.head,weight=.016)
        poly('hair bevel patch',hair[:5]+[(-.02,.62),(-.2,.60)],HAIR_L,-.045,self.head,False)
        if back:poly('back hair and nape',[(-.27,.57),(-.15,.72),(.14,.715),(.27,.59),(.24,.29),(.10,.24),(-.15,.23),(-.24,.27)],HAIR,-.052,self.head,weight=.013)
        self.eyes=[];self.eye_inside=[];self.brows=[];self.mouth=None;self.frown=None;self.calm=None;self.grimace=None
        if not back:
            for side in [-1,1]:
                eye=empty(name+f' eye {side}',(side*.115,-.06,.31),self.head);self.eyes.append(eye)
                poly('eyelid',[(-.066,.018),(-.06,-.002),(-.035,-.016),(.007,-.018),(.04,-.009),(.065,.018),(.056,-.013),(.025,-.027),(-.022,-.026),(-.055,-.015)],BLACK,0,eye,False)
                inside=[oval('eye sclera',.0,.0,.026,.026,WHITE,-.008,eye),oval('eye pupil',.008,-.001,.016,.024,BLACK,-.012,eye),oval('eye shine',.006,.009,.006,.008,WHITE,-.015,eye)];self.eye_inside.append(inside)
                brow=empty(name+f' brow {side}',(side*.115,-.064,.4),self.head);self.brows.append(brow)
                line('brow',[(-.065,0,0),(-.02,0,.016),(.05,0,.002)],BLACK,.012,brow)
            line('nose',[(-.014,-.079,.245),(.017,-.079,.23),(.047,-.079,.247)],BLACK,.006,self.head)
            self.mouth=empty('smile',(0,-.07,.18),self.head)
            poly('smiling lips',[(-.13,.054),(-.11,.075),(-.02,.059),(.08,.067),(.13,.049),(.128,.005),(.08,-.026),(-.02,-.038),(-.1,-.01),(-.13,.025)],BLACK,0,self.mouth,False)
            poly('teeth',[(-.105,.049),(-.02,.034),(.085,.044),(.104,.032),(.1,.007),(.055,-.008),(-.025,-.014),(-.09,.005)],WHITE,-.006,self.mouth,False)
            self.grimace=empty('squeezed eyes clenched teeth',(0,-.09,0),self.head)
            for side in [-1,1]:
                poly('squeezed eyelid',[(side*(.05+x),.32+z)for x,z in [(0,.02),(.09,-.01),(.14,.005),(.10,.04),(.02,.065)]],BLACK,0,self.grimace,False)
            poly('clenched mouth outline',[(-.145,.20),(-.13,.265),(-.095,.28),(-.04,.25),(0,.235),(.045,.25),(.10,.28),(.14,.255),(.15,.21),(.125,.145),(.03,.15),(-.04,.15),(-.125,.145)],BLACK,0,self.grimace,False)
            poly('clenched teeth',[(-.115,.205),(-.108,.253),(-.07,.235),(0,.215),(.07,.235),(.115,.254),(.122,.21),(.10,.17),(.02,.175),(-.03,.175),(-.105,.17)],WHITE,-.006,self.grimace,False)
            line('tooth tense crease',[(-.11,-.009,.19),(-.08,-.009,.207),(-.04,-.009,.214)],BLACK,.005,self.grimace)
            line('tooth tense crease',[(.11,-.009,.19),(.08,-.009,.207),(.04,-.009,.214)],BLACK,.005,self.grimace)
            self.calm=empty('closed gentle smile' ,(0,-.08,.13),self.head)
            line('nose',[(-.105,0,.023),(-.005,0,-.01),(.10,0,.033)],BLACK,.008,self.calm)
            self.frown=empty('skeptical mouth' ,(0,-.08,.125),self.head)
            line('frown mouth',[(-.10,0,.01),(-.07,0,.025),(-.025,0,.034),(.035,0,.032),(.085,0,.014)],BLACK,.009,self.frown)
        self.arms=[];self.fore=[];self.hands=[];self.openhands=[];self.grips=[]
        for side in [-1,1]:
            a=empty(name+f' upperarm {side}',(side*.29,-.025,1.28),self.body);self.arms.append(a)
            poly('sleeve upper',[(-.095,.035),(.1,.015),(.10,-.16),(.07,-.21),(-.09,-.21),(-.105,-.15)] if friend else [(-.095,.035),(.1,.015),(.09,-.34),(.055,-.4),(-.08,-.4),(-.105,-.32)],cloth,0,a,weight=.013)
            if friend:poly('exposed upper arm',[(-.08,-.18),(.075,-.18),(.075,-.38),(-.075,-.38)],skin,.008,a,weight=.01)
            poly('sleeve light',[(-.073,-.015),(-.015,-.05),(.01,-.17),(-.052,-.19)] if friend else [(-.073,-.015),(-.015,-.05),(.01,-.34),(-.052,-.37)],lit,-.01,a,False)
            fore=empty(name+f' forearm {side}',(0,-.01,-.35),a);self.fore.append(fore)
            poly('sleeve forearm',[(-.084,.03),(.084,.03),(.072,-.25),(.045,-.29),(-.075,-.28)],skin if friend else cloth,-.01,fore,False)
            line('forearm left contour',[(-.084,-.015,.03),(-.075,-.015,-.28)],BLACK,.012,fore)
            line('forearm right contour',[(.084,-.015,.03),(.072,-.015,-.25),(.045,-.015,-.29)],BLACK,.012,fore)
            if not friend:line('hoodie wrist cuff',[(-.075,-.017,-.28),(.045,-.017,-.29)],BLACK,.009,fore)
            hand=empty(name+f' hand {side}',(0,-.025,-.265),fore);self.hands.append(hand)
            op=empty('open palm',parent=hand);self.openhands.append(op)
            poly('hand',[(-.06,0),(.06,0),(.087,-.075),(.075,-.12),(.046,-.105),(.036,-.059),(.013,-.072),(.024,-.145),(-.012,-.175),(-.041,-.145),(-.05,-.09),(-.069,-.07)],skin,-.01,op,weight=.009)
            line('finger crease',[(-.012,-.025,-.08),(-.003,-.025,-.14)],BLACK,.0035,op)
            grip=empty('curled biceps grip',parent=hand);self.grips.append(grip)
            poly('curled fingers',[(-.058,0),(.055,0),(.072,-.035),(.055,-.075),(.015,-.10),(-.04,-.092),(-.065,-.055)],skin,-.015,grip,weight=.009)
            for zz in [-.03,-.052,-.073]:line('grip finger crease',[(-.015,-.027,zz),(.04,-.027,zz+.006)],BLACK,.003,grip)
        self.crossed=empty(name+' crossed arm pose',parent=self.body)
        poly('cross lower sleeve',[(-.30,1.32),(-.44,1.21),(-.55,1.10),(-.57,1.02),(-.55,.96),(-.49,.94),(-.30,1.0),(.23,1.25),(.26,1.32),(.20,1.37),(.10,1.37),(-.30,1.12)],cloth,-.105,self.crossed,weight=.016)
        poly('cross shoulder right',[(.22,1.39),(.36,1.33),(.47,1.19),(.53,1.02),(.52,.91),(.46,.87),(.34,.94),(.21,1.13)],cloth,-.11,self.crossed,weight=.016)
        poly('cross far hand',[(-.30,1.26),(-.32,1.32),(-.26,1.38),(-.15,1.40),(-.09,1.36),(-.14,1.30)],skin,-.116,self.crossed,weight=.009)
        poly('cross gripping hand',[(.02,1.33),(.07,1.40),(.16,1.40),(.23,1.37),(.29,1.32),(.34,1.28),(.32,1.25),(.28,1.28),(.22,1.32),(.26,1.26),(.22,1.25),(.17,1.30),(.19,1.25),(.15,1.24),(.09,1.29)],skin,-.12,self.crossed,weight=.008)
        poly('cross near forearm',[(-.25,1.40),(-.31,1.37),(-.34,1.32),(-.34,1.26),(-.30,1.20),(.35,.91),(.45,.88),(.51,.93),(.53,1.0),(.49,1.09),(.38,1.16),(-.12,1.39)],cloth,-.135,self.crossed,weight=.017)
        poly('cross sleeve shaded edge',[(-.32,1.27),(-.28,1.22),(.38,.94),(.46,.92),(.50,.98),(.49,1.03),(.43,1.01),(-.24,1.32)],RED_D if not friend else GREEN,-.141,self.crossed,False)
        self.crossedback=empty(name+' rear crossed arms',parent=self.body)
        poly('back folded left sleeve',[(-.24,1.35),(-.35,1.30),(-.43,1.18),(-.44,1.09),(-.38,1.04),(-.25,1.10),(-.17,1.23)],cloth,-.065,self.crossedback,weight=.015)
        poly('back folded right sleeve',[(.20,1.35),(.33,1.32),(.44,1.21),(.47,1.13),(.45,1.07),(.39,1.04),(.24,1.10),(.13,1.24)],cloth,-.065,self.crossedback,weight=.015)
        poly('back folded hand',[(.21,1.34),(.24,1.40),(.30,1.40),(.35,1.36),(.37,1.30),(.33,1.29),(.30,1.34),(.28,1.31)],skin,-.07,self.crossedback,weight=.007)
        if back:poly('rear hanging hood',[(-.23,1.41),(-.17,1.46),(.19,1.44),(.25,1.39),(.18,1.25),(.06,1.20),(-.07,1.20),(-.18,1.27)],cloth,-.08,self.body,weight=.013)
        # Original profile artwork, still native mesh/curve geometry, faces camera-right.

        self.profile=empty(name+' side profile',(.01,-.08,1.41),self.body)
        pf=[(-.20,.53),(-.21,.22),(-.15,.12),(-.05,.08),(.13,.10),(.19,.16),(.17,.23),(.24,.245),(.21,.28),(.30,.31),(.23,.37),(.21,.51),(.10,.61),(-.12,.61)]
        poly('profile face',pf,skin,-.02,self.profile,weight=.013)
        poly('profile angular hair',[(-.21,.32),(-.25,.58),(-.18,.70),(.13,.70),(.23,.61),(.24,.49),(.13,.51),(.04,.55),(-.08,.53),(-.08,.36)],HAIR,-.03,self.profile,weight=.013)
        oval('profile ear',-.09,.31,.038,.057,skin,-.045,self.profile,True)
        line('profile brow',[(.10,-.06,.43),(.16,-.06,.44),(.21,-.06,.42)],BLACK,.01,self.profile)
        line('profile closed eye',[(.11,-.06,.37),(.16,-.06,.35),(.21,-.06,.37)],BLACK,.009,self.profile)
        line('profile smile',[(.13,-.065,.20),(.18,-.065,.20),(.20,-.065,.22)],BLACK,.007,self.profile)
    def pose(self,f,loc,face_angle=0,gesture='idle',phase=0,scale=1,billboard=0,contact=None):
        bob=.008*math.sin(phase*5)
        pitch=0
        if billboard:
            d=cam.rotation_euler.to_quaternion()@Vector((0,0,1));pitch=-math.atan2(d.z,max(.1,math.hypot(d.x,d.y)))*billboard;face_angle=math.atan2(d.x,-d.y)
        kf(self.root,f,loc=(loc[0],loc[1],loc[2]+bob),rot=(pitch,0,face_angle),scale=(scale,)*3)
        aa=[-.08,.08];ff=[0,0];legs=[0,0];tilt=0;temple_wrists=[0,0];contact_wrists=[0,0];body_drop=0;push_wrists=[0,0]
        portrait=(12<=f<=35 or 54<=f<=68 or 86<=f<=117 or 141<=f<=199 or 433<=f<=445)
        if gesture=='dismiss':aa=[1.45,.1];ff=[.8,.05];tilt=-.035
        elif gesture=='shrug':aa=[.9,-.9];ff=[2.8,-2.8]
        elif gesture=='cross':aa=[-.32,.32];ff=[-1.25,1.25]
        elif gesture=='point':aa=[1.2,.10];ff=[.3,0]
        elif gesture=='explain':aa=[-.05,.3+.07*math.sin(phase*4)];ff=[0,1.8+.12*math.sin(phase*4)]
        elif gesture=='question':aa=[.4,-.4];ff=[2.0,-2.0]
        elif gesture=='remote':aa=[.55,.08];ff=[1.60,0]
        elif gesture in ['head','headkneel']:aa=[2.6,-2.6];ff=[1.3,-1.3];legs=[.10,-math.pi/2] if gesture=='headkneel' else [0,0]
        elif gesture=='sweep':
            targetx=(.33 if self.back else -.33)+math.sin(phase*10)*.075;aa=[];ff=[]
            for side,z in [(-1,1.16),(1,1.0)]:
                dx=targetx-side*.29;dz=z-1.28;L1=.35;L2=.31
                elbow=-math.acos(max(-.999,min(.999,(dx*dx+dz*dz-L1*L1-L2*L2)/(2*L1*L2))))
                aa.append(math.atan2(-dx,-dz)-math.atan2(L2*math.sin(elbow),L1+L2*math.cos(elbow)));ff.append(elbow)

        elif gesture=='jump':aa=[2.57,-.55];ff=[1.423,-.65];legs=[1.1,-1.05]
        elif gesture=='land':aa=[2.0,-.25];ff=[.8,-.3];legs=[1.05,-1.05];tilt=.10
        elif gesture=='push':aa=[1.0,1.15];ff=[.7,.6];tilt=-.18;legs=[.22+.12*math.sin(phase*25),-.35-.12*math.sin(phase*25)]
        elif gesture=='kneel':aa=[-.4,.35];ff=[-.7,.7];legs=[.65,-.8];tilt=.08;body_drop=-.20
        elif gesture=='run':aa=[.65*math.sin(phase*17),-.65*math.sin(phase*17)];ff=[-.4,.4];legs=[.65*math.sin(phase*17),-.65*math.sin(phase*17)]
        elif gesture=='highfiveL':aa=[-.08,-2.18];ff=[.0,-.61]
        elif gesture=='highfiveR':aa=[1.90,.08];ff=[1.15,0]
        if gesture in ['sweep','kneel','land']:
            if gesture=='sweep':legs=[.34*math.sin(phase*17),-.34*math.sin(phase*17)]
            walking_shins=[-.45*abs(math.sin(phase*17+i*math.pi)) for i in range(2)] if gesture=='sweep' else [-x for x in legs]
            sole_heights=[]
            for i in range(2):
                x=(-.135 if i==0 else .135)-.34*math.sin(legs[i])-.34*math.sin(legs[i]+walking_shins[i])
                z=.76-.34*math.cos(legs[i])-.34*math.cos(legs[i]+walking_shins[i])
                sole_heights.append(-math.sin(tilt)*x*1.05+math.cos(tilt)*z*1.1-.07*1.1)
            body_drop=-(loc[2]+bob)/scale-min(sole_heights)
        if gesture=='headkneel':
            # Palm centres are derived from the actual authored face bounds after
            # the full-body head rescale. The wrists solve a two-link arm chain.
            xs=[v.co.x for v in self.face_mesh.data.vertices];zs=[v.co.z for v in self.face_mesh.data.vertices]
            for i,side in enumerate([-1,1]):
                finger_angle=-2.8 if side<0 else 2.8
                tx=self.head.location.x+((min(xs)+.035) if side<0 else (max(xs)-.035))*.76
                tz=self.head.location.z+(min(zs)+(max(zs)-min(zs))*.72)*.70
                tx-=(-math.sin(finger_angle)*.06);tz-=(-math.cos(finger_angle)*.06)
                dx=tx-side*.29;dz=tz-1.28;L1=.35;L2=.265
                e=(1 if side<0 else -1)*math.acos(max(-.999,min(.999,(dx*dx+dz*dz-L1*L1-L2*L2)/(2*L1*L2))))
                a=math.atan2(-dx,-dz)-math.atan2(L2*math.sin(e),L1+L2*math.cos(e));aa[i]=a;ff[i]=e;temple_wrists[i]=finger_angle-a-e
        if gesture in ['push','kneel'] and contact is not None:
            root_m=Matrix.Translation(Vector((loc[0],loc[1],loc[2]+bob)))@Matrix.Rotation(face_angle,4,'Z')@Matrix.Diagonal((scale,scale,scale,1))
            body_m=Matrix.Translation(Vector((0,0,body_drop)))@Matrix.Rotation(tilt,4,'Y')@Matrix.Diagonal((1.05,1,1.1,1))
            target=(root_m@body_m).inverted()@Vector(contact)
            for i,side in enumerate([-1,1]):
                dx=target.x-side*.29;dz=target.z+(i*2-1)*.055-1.28;L1=.35;L2=.265
                e=(1 if dx<0 else -1)*math.acos(max(-.999,min(.999,(dx*dx+dz*dz-L1*L1-L2*L2)/(2*L1*L2))))
                a=math.atan2(-dx,-dz)-math.atan2(L2*math.sin(e),L1+L2*math.cos(e));aa[i]=a;ff[i]=e;push_wrists[i]=(math.pi/2 if dx<0 else -math.pi/2)-a-e
        if gesture.startswith('highfive'):
            # The same near arm winds up, swings on587-589, contacts on589, then
            # follows a shared moving palm target through the recoil to598.
            w=smooth((f-588)/1);recoil=smooth((f-589)/9)
            tilt=(.11 if gesture=='highfiveL' else -.055)*recoil;body_drop=-.025*recoil
            if contact is not None:
                i=1 if gesture=='highfiveL' else 0;shoulder=.04 if i==1 else -.04
                root_m=Matrix.Translation(Vector((loc[0],loc[1],loc[2]+bob)))@Matrix.Rotation(face_angle,4,'Z')@Matrix.Diagonal((scale,scale,scale,1))
                body_m=Matrix.Translation(Vector((0,0,body_drop)))@Matrix.Rotation(tilt,4,'Y')@Matrix.Diagonal((.88,1,1.1,1))
                target=(root_m@body_m).inverted()@Vector(contact);dx=target.x-shoulder;dz=target.z-.06-1.28;L1=.35;L2=.265
                e=(-1 if i==1 else 1)*math.acos(max(-.999,min(.999,(dx*dx+dz*dz-L1*L1-L2*L2)/(2*L1*L2))))
                a=math.atan2(-dx,-dz)-math.atan2(L2*math.sin(e),L1+L2*math.cos(e))
                if i==1 and a<0:a+=math.tau
                aa[i]=a;ff[i]=e;contact_wrists[i]=math.pi-a-e
            pre_a=[-.65,2.60] if gesture=='highfiveL' else [1.8,.08];pre_f=[-.4,.40] if gesture=='highfiveL' else [.9,0]
            aa=[a*w+b*(1-w)for a,b in zip(aa,pre_a)];ff=[a*w+b*(1-w)for a,b in zip(ff,pre_f)]
        if gesture not in ['run','sweep','headkneel','push','kneel'] and not gesture.startswith('highfive'):
            aa=[x+.035*math.sin(phase*4+i)for i,x in enumerate(aa)]
        profile=gesture.startswith('highfive')
        if self.neck:kf(self.neck,f,loc=(-.022 if profile else .065,0,0))
        portrait=(12<=f<=35 or 54<=f<=68 or 86<=f<=117 or 141<=f<=199 or 433<=f<=445)
        if profile:legs=[.25*recoil,-.14*w-.30*recoil-.28*math.sin(math.pi*w)] if gesture=='highfiveL' else [.12*w+.25*recoil+.24*math.sin(math.pi*w),-.04-.20*recoil]
        if gesture=='headkneel':body_drop=(.055-(loc[2]+bob))/scale-1.1*.02
        kf(self.body,f,loc=(0,0,body_drop),rot=(0,tilt,.0),scale=(.88 if profile else 1.25 if portrait else 1.05,1,1 if portrait else 1.1))
        kf(self.head,f,scale=(.001,.001,.001) if profile else ((.68,1,1) if portrait else (.76,1,.70)))
        kf(self.profile,f,scale=((-0.8 if gesture=='highfiveR' else .8),1,.70) if profile else (.001,.001,.001))
        kf(self.crossed,f,loc=(0,0,.21),scale=(.65,1,.85) if gesture=='cross' and not self.back else (.001,.001,.001))
        kf(self.crossedback,f,scale=(.85,1,1) if gesture=='cross' and self.back else (.001,.001,.001))
        kf(self.kneellegs,f,scale=(1,1,1) if gesture=='headkneel' else (.001,.001,.001))
        for i in range(2):
            shoulder=(.04 if gesture=='highfiveL' else -.04) if profile else (-1 if i==0 else 1)*.29
            kf(self.arms[i],f,loc=(shoulder,-.065 if profile and i==(1 if gesture=='highfiveL' else 0) else .025 if profile else -.025,1.28),rot=(0,aa[i],0),scale=(.001,.001,.001) if gesture=='cross' else (1,1,1));kf(self.fore[i],f,rot=(0,ff[i],0),scale=(1,1,1.35 if gesture=='cross' else 1));kf(self.legs[i],f,rot=(0,legs[i],0),scale=(.001,.001,.001) if gesture=='headkneel' else (1,1,1))
            shin_angle=(-math.pi/2-.10 if i==0 else math.pi/2) if gesture=='headkneel' else walking_shins[i] if gesture in ['sweep','kneel','land'] else (-1.3 if i==0 else 1.3) if gesture=='jump' else -legs[i] if profile else (-.55*abs(math.sin(phase*17+i*math.pi)) if gesture=='run' else 0)
            kf(self.shins[i],f,rot=(0,shin_angle,0));kf(self.feet[i],f,rot=(0,-legs[i]-shin_angle if gesture=='headkneel' else -legs[i]-shin_angle-tilt if gesture in ['sweep','kneel','land','jump'] else 0,0))
            closed_hand=gesture in ['cross','sweep'] or (gesture in ['jump','land','remote'] and i==0)
            kf(self.openhands[i],f,scale=(.001,.001,.001)if closed_hand else(1,1,1));kf(self.grips[i],f,scale=(1,1,1)if closed_hand else(.001,.001,.001))
            wrist=temple_wrists[i] if gesture=='headkneel' else push_wrists[i] if gesture in ['push','kneel'] and contact is not None else contact_wrists[i]*w if profile and contact is not None else (-.2*w if i==1 and gesture=='highfiveL' else .2*w if i==0 and gesture=='highfiveR' else 0)
            if gesture=='remote' and i==0:wrist=.15-aa[i]-ff[i]
            kf(self.hands[i],f,loc=(0,.03 if gesture=='cross' else (-.07/scale+.085) if profile and contact is not None else -.025,-.265),rot=(0,wrist,0))
        if self.grimace:kf(self.grimace,f,scale=(1,1,1) if gesture=='grimace' else (.001,.001,.001))
        if self.mouth:kf(self.mouth,f,scale=(.001,.001,.001) if gesture in ['headkneel','grimace','push','kneel','remote'] else (1.08,.999,.65+.25*math.sin(phase*16)**2))
        if self.calm:kf(self.calm,f,scale=(1,1,1) if gesture in ['headkneel','push','kneel','remote'] else (.001,.001,.001))
        if self.frown:kf(self.frown,f,scale=(.001,.001,.001))
        closed=int(phase*24)%86 in [0,1,2] or gesture in ['cross','dismiss','shrug','grimace']
        if gesture=='remote':closed=False
        for i,eye in enumerate(self.eyes):
            kf(eye,f,scale=(.001,.001,.001) if gesture=='grimace' else (1,1,1 if closed else .7))
            for ob in self.eye_inside[i]:kf(ob,f,scale=(1,1,.40) if gesture=='remote' else (.001,.001,.001)if closed else(1,1,1))
        for i,brow in enumerate(self.brows):kf(brow,f,loc=((-1 if i==0 else 1)*.115,-.064,.45 if gesture=='headkneel' else .43 if gesture=='cross' else .4),rot=(0,(-.20 if i==0 else .20) if gesture=='headkneel' else (-.10 if i==0 else .10) if gesture=='cross' else 0,0))

# OUTDOOR STREET: scale and detail from the reference are bespoke.
cube('street',(10,1,-.12),(160,9,.2),asphalt)
cube('sidewalk near',(10,-5,-.04),(160,3,.12),concrete)
cube('park lawn',(10,50,-.09),(160,95,.14),grass)
for x in range(-34,35,2):cube('sidewalk expansion joint',(x,-5,.025),(.015,3,.008),charcoal)
for y in [.85,1.07]:cube('double yellow centerline',(10,y,.003),(160,.055,.008),mat('road yellow'+str(y),(.55,.45,.07),rough=.9))
for x in [-15,-14,-13,-12,-11,-10]:cube('zebra crossing',(x,1,.003),(.55,6,.008),whiteplaster)
cube('opposite roadside park',(45,-18,-.11),(54,24,.15),grass)
for xx in [35,41,47,53,59]:import_asset('plane-tree',(xx,-10,0),random.random()*6,.5)
for xx in [39,53]:
    cyl('opposite street utility pole',(xx,-6.9,0),(xx,-6.9,8),.12,wood)
    cube('opposite pole crossarm',(xx,-6.9,7.5),(2.6,.14,.14),wood)
for yy in [-7.3,-6.9,-6.5]:line('opposite street overhead cable',[(29,yy,7.3),(39,yy,7.5),(46,yy,7.2),(53,yy,7.5),(65,yy,7.2)],metal,.012)
for x in [-28,-10,10,30,57,68]:
    tr=import_asset('plane-tree',(x,10,0),random.random()*6,.72)
for x in [-18,-8,4,17,28]:
    tr=import_asset('silver-birch',(x,17,0),random.random()*6,.7)
# Layered midground crowns hide the city in the front dialogue views.
for x,y,s in [(5,18,.45),(9,19,.42),(13,18,.46),(6,23,.50),(11,24,.46)]:
    import_asset('plane-tree',(x,y,0),random.random()*6,s)
area('soft daylight park fill',(8,3,12),(8,20,5),4000,18,(.84,.91,1))
for x in [-19,7,29]:import_asset('street-lamp',(x,6,0),math.pi,.9)
for x in [-13,9,31]:
    cyl('timber utility pole',(x,7,0),(x,7,8),.13,wood)
    cube('power crossarm',(x,7,7.6),(2.2,.16,.16),wood)
for j in [-.7,0,.7]:line('overhead cable',[(-35,7+j,7.3),(-13,7+j,7.5),(9,7+j,7.5),(31,7+j,7.5),(55,7+j,7.3)],metal,.016)
for i in range(14):
    x=-34+i*5;h=1.4+random.random()*2;y=60+random.random()*20
    cube('distant urban building',(x,y,h/2),(4,5,h),whiteplaster,.03)
    for z in range(2,int(h),2):
        for dx in [-1,0,1]:cube('city window',(x+dx,y-2.52,z),(.5,.03,.8),glass)

# The accepted-property dialogue retains the observed nearby timber pole/signal.
cyl('park dialogue utility pole',(9.5,11.5,0),(9.5,11.5,8),.13,wood)
cube('park crossing signal',(6.8,10.2,1.8),(.32,.22,.66),metal,.055)
for z in [1.61,1.82,2.03]:cube('signal dark visor',(6.8,10.04,z),(.36,.24,.05),metal,.02)

# Four distinct candidate facades around a consistent street, kept in separate cells.
house_stages=[]
def window(x,y,z,w,h,frame=whiteplaster):
    cube('window glass',(x,y,z),(w,.035,h),glass)
    for dx in [-w/2,w/2]:cube('window frame',(x+dx,y-.035,z),(.075,.085,h+.13),frame)
    for dz in [-h/2,0,h/2]:cube('window frame',(x,y-.04,z+dz),(w+.1,.085,.065),frame)
def arched_window(x,y,z,w,h):
    window(x,y,z,w,h,whiteplaster)
    arc=[(x+w/2*math.cos(i*math.pi/24),y-.04,z+h/2+w/2*math.sin(i*math.pi/24))for i in range(25)]
    line('arched white window surround',arc,whiteplaster,.075)
    me=bpy.data.meshes.new('arched transom glass');me.from_pydata([(x,y,z+h/2)]+arc,[],[tuple(range(26))]);ob=bpy.data.objects.new('arched transom glass',me);sc.collection.objects.link(ob);me.materials.append(glass)
    for a in [math.pi/4,math.pi/2,3*math.pi/4]:cyl('radial arch muntin',(x,y-.07,z+h/2),(x+math.cos(a)*w/2,y-.07,z+h/2+math.sin(a)*w/2),.025,whiteplaster,8)
def cottage(x):
    objs0=set(bpy.data.objects)
    cube('cottage clapboard house',(x,12.4,1.6),(6,4.8,3.2),whiteplaster)
    # Correct opposing gable slopes: inner edges meet at the ridge, outer edges descend.
    for side in [-1,1]:
        r=cube('main cottage gable roof',(x+side*1.5,12.4,4.6),(4.4,5.4,.15),charcoal);r.rotation_euler.y=side*math.pi/4
    poly('main cottage triangular gable',[(x-3,3.1),(x+3,3.1),(x,6.1)],whiteplaster,9.97,None,False)
    for z in [i*.15 for i in range(1,41)]:
        w=6 if z<=3.1 else max(.05,6*(1-(z-3.1)/3))
        cube('cottage clapboard course',(x,9.94,z),(w,.035,.015),concrete)
    window(x+.15,9.89,4.08,.70,.88,whiteplaster)
    for dx in [-.12,.12]:cube('attic window sash',(x+.15+dx,9.83,4.08),(.022,.035,.85),whiteplaster)
    for z in [3.87,4.08,4.29]:cube('attic glazing bar',(x+.15,9.82,z),(.69,.035,.02),whiteplaster)
    # Smaller projecting front gable with the distinctive arched window.
    cube('cottage left front bay',(x-1.9,9.4,1.4),(2.2,1.3,2.8),whiteplaster)
    poly('left cottage gable',[(x-3,2.8),(x-.8,2.8),(x-1.9,4.0)],whiteplaster,8.73,None,False)
    for side in [-1,1]:
        r=cube('left bay gable roof',(x-1.9+side*.57,9.4,3.4),(1.78,1.6,.12),charcoal);r.rotation_euler.y=side*math.atan2(1.2,1.1)
    for z in [i*.15 for i in range(1,26)]:
        w=2.2 if z<=2.8 else max(.03,2.2*(1-(z-2.8)/1.2))
        cube('bay clapboard course',(x-1.9,8.70,z),(w,.035,.014),concrete)
    arched_window(x-1.9,8.65,1.55,1.2,1.6)
    for xx in [x-2.1,x-1.7]:cube('arched window vertical sash',(xx,8.58,1.55),(.028,.04,1.6),whiteplaster)
    for zz in [1.05,1.55,2.05]:cube('arched window horizontal sash',(x-1.9,8.57,zz),(1.18,.04,.028),whiteplaster)
    # Recessed right porch, two posts, a glazed door and timber deck.
    cube('right porch timber deck',(x+1.0,9.25,.20),(3.8,1.8,.25),wood)
    for xx in [x-.58,x+2.7]:cube('right porch square post',(xx,8.55,1.65),(.12,.12,2.7),whiteplaster,.012)
    r=cube('right porch lean-to roof',(x+1.0,9.2,3.08),(3.8,1.9,.14),charcoal);r.rotation_euler.x=.14
    cube('white glazed entrance door',(x+.25,9.88,1.43),(.78,.09,2.32),whiteplaster,.008)
    cube('door glass',(x+.25,9.82,1.78),(.50,.018,1.25),glass)
    for dx in [-.08,.08]:cube('door glass sash',(x+.25+dx,9.79,1.78),(.018,.025,1.25),whiteplaster)
    for zz in [1.4,1.78,2.15]:cube('door glazing bar',(x+.25,9.78,zz),(.5,.025,.018),whiteplaster)
    cyl('cottage door handle',(x+.52,9.78,1.35),(x+.52,9.72,1.35),.025,silver,12)
    for i in range(2):cube('porch access step',(x+.25,8.2-i*.22,.12-i*.045),(1.2,.45,.15),concrete)
    for xx in [x-7+i*.22 for i in range(65)]:cube('cottage rear picket',(xx,15.1,.85),(.17,.06,1.7),whiteplaster)
    house_stages.append(list(set(bpy.data.objects)-objs0))
def mansion(x):
    objs0=set(bpy.data.objects);cube('mansion facade',(x,13,3.4),(10,6,6.8),whiteplaster)
    for z in [0.4,3.3,6.65,6.9]:cube('mansion ornate cornice',(x,9.92,z),(10.5,.4,.18),whiteplaster,.03)
    for xx in [x-4.8,x-2.4,x,x+2.4,x+4.8]:
        cube('mansion pilaster',(xx,9.8,3.5),(.24,.3,6.3),whiteplaster,.02)
        for z in [1.75,5.0]:
            arched_window(xx+(.35 if xx==x-4.8 else -.35 if xx==x+4.8 else 0),9.75,z,1.5,1.65)
    cube('balcony slab',(x,9.35,3.5),(9.5,1.2,.17),whiteplaster,.03)
    for xx in [x-4.5+i*.3 for i in range(31)]:cyl('wrought iron balcony',(xx,8.9,3.55),(xx,8.9,4.4),.018,metal,8)
    cyl('balcony handrail',(x-4.6,8.9,4.4),(x+4.6,8.9,4.4),.035,metal)
    me=bpy.data.meshes.new('sloping mansard shell');me.from_pydata([(x+xx,yy,zz)for xx,yy,zz in [(-5.35,9.6,6.95),(5.35,9.6,6.95),(5.35,16.4,6.95),(-5.35,16.4,6.95),(-4.6,10.5,8.3),(4.6,10.5,8.3),(4.6,15.5,8.3),(-4.6,15.5,8.3)]],[],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]);roof=bpy.data.objects.new('actual sloping slate mansard',me);sc.collection.objects.link(roof);me.materials.append(charcoal)
    cube('mansion roof balustrade rail',(x,9.3,7.39),(10.5,.16,.13),whiteplaster,.02)
    for xx in [x-5+i*.32 for i in range(32)]:
        cyl('roof baluster',(xx,9.3,6.87),(xx,9.3,7.33),.037,whiteplaster,10)
    cube('front dormer',(x-3.8,9.77,7.63),(1.25,.52,.90),whiteplaster,.08)
    line('dormer arched crown',[(x-3.8+.73*math.cos(i*math.pi/24),9.43,7.85+.5*math.sin(i*math.pi/24))for i in range(25)],whiteplaster,.085)
    oval('oval dormer glazing',x-3.8,7.67,.22,.30,glass,9.48,None,True)
    cube('mansion stone terrace',(x,8.9,.25),(10.5,2.2,.5),concrete)
    for xx in [x-4.9+i*.32 for i in range(26)]:cyl('terrace baluster',(xx,7.9,.5),(xx,7.9,1.15),.04,whiteplaster,12)
    cube('terrace handrail',(x-.8,7.9,1.22),(8.3,.17,.13),whiteplaster,.02)
    for i in range(3):cube('mansion entrance step',(x+4,7.45-i*.35,.42-i*.13),(1.7,.5,.20),concrete)

    # Classical central triangular pediment as explicit geometry.
    me=bpy.data.meshes.new('pediment');me.from_pydata([(x-2.0,9.5,6.8),(x+2,9.5,6.8),(x,9.5,7.8)],[],[(0,1,2)]);ob=bpy.data.objects.new('classical pediment',me);sc.collection.objects.link(ob);me.materials.append(whiteplaster)
    house_stages.append(list(set(bpy.data.objects)-objs0))
def modern(x):
    objs0=set(bpy.data.objects);cube('modern lower storey',(x,13,1.65),(11,6,3.3),whiteplaster)
    cube('modern floating upper storey',(x+1,13.5,4.65),(9.6,6.3,2.7),whiteplaster)
    for xx in [x-3,x,x+3]:window(xx,9.95,1.55,2.6,2.5,charcoal)
    for xx in [x-1.5,x+1.5,x+4.5]:window(xx,10.3,4.65,2.6,2.2,charcoal)
    cube('wood feature facade',(x-4.5,9.8,2),(1.2,.1,3.7),wood)
    for i in range(12):cube('wood facade battens',(x-5+i*.09,9.72,2),(.025,.07,3.8),wood)
    cube('balcony fascia',(x+1,9.75,3.45),(9.8,1.6,.28),whiteplaster)
    cube('front property wall',(x,7.5,.8),(12,.3,1.6),whiteplaster)
    cube('front gate',(x-1,7.3,.9),(3,.12,1.8),charcoal)
    house_stages.append(list(set(bpy.data.objects)-objs0))
cottage(0);mansion(20);modern(-20)
# The cottage springs up on3, overshoots on5 and settles on7, matching the
# observed source entrance. Every facade part shares one grounded parent pivot.
reveal_house=empty('cottage spring reveal',(0,12.4,0))
for ob in house_stages[0]:
    if ob.parent is None:
        ob.parent=reveal_house;ob.location-=Vector((0,12.4,0))
for f,z in [(1,.001),(2,.001),(3,.40),(5,1.10),(7,1.0)]:kf(reveal_house,f,scale=(1,1,z))
visible_range(house_stages[0],3,599)

# Exterior warehouse entrance matching roll-up shutter / person door / high industrial scale.
XW=45
cube('warehouse left external wall',(XW-5.85,11,3.6),(.3,10,7.2),concrete)
cube('warehouse right external wall',(XW+5.85,11,3.6),(.3,10,7.2),concrete)
cube('warehouse rear external wall',(XW,16,3.6),(12,.3,7.2),concrete)
cube('warehouse entrance lintel',(XW,5.9,6.45),(12,.3,1.5),concrete)
cube('person door left solid pier',(XW+2.125,5.9,2.8),(1.25,.3,5.6),concrete)
cube('person door right solid pier',(XW+5.025,5.9,2.8),(1.95,.3,5.6),concrete)
cube('person door lintel',(XW+3.4,5.9,4.05),(1.3,.3,3.1),concrete)
cube('warehouse inside slab',(XW,10.5,-.08),(12,11,.16),concrete)
cube('warehouse flat roof rim',(XW,10.8,7.28),(12.5,10.6,.22),charcoal)
# Shutter opening stays physically open behind animated slats.
shutter=[]
for z in [.15+i*.16 for i in range(34)]:shutter.append(cube('rolling shutter slat',(XW-1.6,5.83,z),(6.65,.12,.14),charcoal,.012))
for xx in [XW-5.15,XW+1.95]:cube('shutter concrete jamb',(xx,5.6,2.8),(.3,.5,5.9),concrete)
person_door=empty('person door hinge',(XW+4.025,5.64,0))
cube('person door leaf',(-.625,0,1.25),(1.25,.12,2.5),metal,.025,person_door)
cyl('silver door handle',(-1.1,-.1,1.1),(-1.1,-.22,1.1),.045,silver,16,person_door)
kf(person_door,1,rot=(0,0,0));kf(person_door,366,rot=(0,0,0));kf(person_door,367,rot=(0,0,math.pi/2))
cube('warehouse front pavement',(XW,3.9,-.045),(12,3.0,.09),concrete)
for xx in [XW-9+i*.9 for i in range(6)]:cube('warehouse corner crosswalk',(xx,1,.008),(.5,5,.012),whiteplaster)
cube('shutter pushbutton casing',(XW+2.35,5.6,1.35),(.16,.08,.25),metal,.02)
button=mat('push button green',(.07,.35,.08),.2,.25)
cyl('shutter pushbutton',(XW+2.35,5.5,1.35),(XW+2.35,5.46,1.35),.045,button,24)
for xx in [XW-5.8,XW-4.0,XW-2.2,XW-.4,XW+1.4,XW+3.2,XW+5.0]:window(xx,5.68,6.3,1.5,.8,charcoal)


# R22 S15-only door occlusion: physical geometry, hidden for every other shot.
s15_pillar=cube('S15 warehouse door reveal',(49.513100590992465, 4.454925750231366, 3.4),(2.2,.32,6.8),charcoal)
s15_pillar.rotation_euler.z=-2.7067531272277785;s15_pillar['r22_s15_occluder']=True
visible_range([s15_pillar],414,432)

# GARAGE: common layout for ruin and renovated state, staged at X=100.
G=100
garage_before=set(bpy.data.objects)
floor=cube('garage slab',(G,5,-.12),(10,13,.24),floor_dirty)
cube('garage exterior apron',(G,-8,-.10),(13,14,.2),concrete)
cube('park beyond garage entry',(G,-40,-.13),(50,70,.15),grass)
cube('garage entry lintel',(G,-1.5,4.95),(10,.3,1.7),concrete)
for xx in [G-4.35,G+4.35]:cube('garage entry side wall',(xx,-1.5,2.0),(1.3,.3,4.0),concrete)
for xx in [G-6,G,G+7]:import_asset('plane-tree',(xx,-19,0),random.random()*6,.55)
walls=[cube('back plaster wall',(G,11.5,2.9),(10,.25,5.8),dirty),cube('left plaster wall',(G-5,5,2.9),(.25,13,5.8),dirty),cube('right window sill wall',(G+5,5,1),(.25,13,2),dirty)]
# R21 CANDIDATE ONLY: five authored fractured apertures placed by rays from
# the unchanged, baked R20 camera at frame287. Global RNG is not consumed.
roof_old=[]
_r21_global_rng_state=random.getstate()
_r21_rng=random.Random(210287)
_r21_camera=Matrix([[0.9841832518577576, -0.0017434257315471768, -0.17714472115039825, 99.0], [-0.17715328931808472, -0.009685669094324112, -0.984135627746582, -2.5], [2.2135253630040097e-09, 0.9999516010284424, -0.009841326624155045, 2.4000000953674316], [0.0, 0.0, 0.0, 1.0]])
_r21_projection_inverse=Matrix([[0.5472972989082336, 0.0, -0.0, 0.0], [0.0, 0.9729729890823364, 0.0, -0.0], [-0.0, 0.0, -0.0, -1.0], [0.0, -0.0, -4.999499797821045, 5.000499725341797]])
_r21_holes_uv=[
    [(0.324,0.242),(0.349,0.257),(0.323,0.264)],
    [(0.292,0.270),(0.285,0.279),(0.262,0.280)],
    [(0.406,0.255),(0.427,0.265),(0.445,0.273),(0.482,0.271),(0.485,0.315),(0.432,0.313)],
    [(0.514,0.256),(0.520,0.255),(0.520,0.280),(0.542,0.287),(0.515,0.291)],
    [(0.416,0.326),(0.450,0.328),(0.446,0.331),(0.420,0.330)],
]
def _r21_ray_to_roof(uv,z=5.71):
    near=_r21_projection_inverse@Vector((2*uv[0]-1,1-2*uv[1],-1,1))
    direction=(_r21_camera.to_3x3()@(Vector(near[:3])/near.w)).normalized()
    origin=_r21_camera.translation
    point=origin+direction*((z-origin.z)/direction.z)
    return (point.x,point.y,z)
def _r21_fracture(polygon):
    points=[]
    for p,q in zip(polygon,polygon[1:]+polygon[:1]):
        points.append(p)
        dx,dy=q[0]-p[0],q[1]-p[1];length=math.hypot(dx,dy)
        if length<.009:continue
        for t in [.30,.68]:
            offset=_r21_rng.uniform(-.0011,.0011)
            points.append((p[0]+dx*t-dy/length*offset,p[1]+dy*t+dx/length*offset))
    return points
_r21_holes=[[_r21_ray_to_roof(p) for p in _r21_fracture(poly)] for poly in _r21_holes_uv]
for i in range(6):
    for j in range(5):
        ob=cube('broken roof panel',(G-4.15+i*1.65,-.2+j*2.5,5.8),(1.64,2.48,.18),ceiling_dirty)
        ob['r21_ruin_roof_only']=True;ob.data.materials.append(concrete);roof_old.append(ob)
_r21_cut_panels=set()
for n,hole in enumerate(_r21_holes):
    coords=[(x,y,5.25)for x,y,z in hole]+[(x,y,6.35)for x,y,z in hole];count=len(hole)
    faces=[tuple(reversed(range(count))),tuple(range(count,count*2))]+[(i,(i+1)%count,(i+1)%count+count,i+count)for i in range(count)]
    cutmesh=bpy.data.meshes.new('R21 temporary fracture cutter mesh');cutmesh.from_pydata(coords,[],faces);cutmesh.update()
    cutter=bpy.data.objects.new('R21 temporary fracture cutter',cutmesh);sc.collection.objects.link(cutter)
    xmin,xmax=min(p[0]for p in hole),max(p[0]for p in hole);ymin,ymax=min(p[1]for p in hole),max(p[1]for p in hole)
    for ob in roof_old:
        x,y,z=ob.location
        if x+.82<xmin or x-.82>xmax or y+1.24<ymin or y-1.24>ymax:continue
        mod=ob.modifiers.new('R21 genuine fractured opening','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
        bpy.context.view_layer.objects.active=ob;ob.select_set(True)
        bpy.ops.object.modifier_apply(modifier=mod.name);ob.select_set(False);_r21_cut_panels.add(ob.name)
    bpy.data.objects.remove(cutter,do_unlink=True);bpy.data.meshes.remove(cutmesh)
# Exposed fracture faces have the existing concrete core material; the underside
# retains exactly the original aged ceiling material and its world-space mapping.
for ob in roof_old:
    if ob.name in _r21_cut_panels:
        for polygon in ob.data.polygons:
            if abs(polygon.normal.z)<.85:polygon.material_index=1
_r21_chips_uv=[[(.407,.257),(.419,.266),(.410,.269)],[(.478,.272),(.483,.283),(.468,.280)],[(.432,.306),(.444,.313),(.431,.314)]]
for n,tri in enumerate(_r21_chips_uv):
    world=[_r21_ray_to_roof(p) for p in tri];center=Vector(tuple(sum(p[k]for p in world)/3 for k in range(3)))
    vertices=[(x-center.x,y-center.y,z-center.z+_r21_rng.uniform(-.025,.012))for x,y,z in world]
    mesh=bpy.data.meshes.new('R21 retained fractured concrete shard');mesh.from_pydata(vertices,[],[(0,1,2)]);mesh.materials.append(ceiling_dirty);mesh.materials.append(concrete)
    ob=bpy.data.objects.new('R21 retained concrete shard',mesh);sc.collection.objects.link(ob);ob.location=center;ob['r21_ruin_roof_only']=True
    thick=ob.modifiers.new('attached broken slab thickness','SOLIDIFY');thick.thickness=.11;thick.material_offset_rim=1;roof_old.append(ob)
assert random.getstate()==_r21_global_rng_state,'R21 must not perturb shared scene random layout'
(OUT/'ROOF_R21_PROJECTION.json').write_text(json.dumps({'revision':'R21_candidate','camera_frame':287,'roof_z':5.71,'camera_world':[list(r)for r in _r21_camera],'projection_inverse':[list(r)for r in _r21_projection_inverse],'holes_screen_uv':_r21_holes_uv,'holes_world':_r21_holes,'cut_roof_panels':sorted(_r21_cut_panels),'retained_fragments':3,'rng_seed':210287,'global_rng_unchanged':True,'scope':'Only ruined roof geometry. Existing camera, actors, lighting and all other assets retained.'},indent=2))
old_structure=[]
for yy in [0,5,10.5]:
    old_structure.append(cyl('old steel crossbeam',(G-5,yy,5.5),(G+5,yy,5.5),.09,rust))
    for xx in [G-4.7,G+4.7]:old_structure.append(cyl('old steel post',(xx,yy,0),(xx,yy,5.5),.12,rust))
visible_range(old_structure,1,346)
for xx,yy in [(G+12,0),(G+15,6),(G+11,12)]:import_asset('plane-tree',(xx,yy,0),random.random()*6,.42)
cube('outside window park',(G+17,6,-.1),(24,28,.15),grass)
for yy in [0,2,4,6,8,10]:
    # Explicit mullions to preserve perspective on right-wall glazing.
    cube('right window glass',(G+4.87,yy,3.7),(.035,1.9,3.3),factory_glass)
    for zz in [2.1,3.7,5.35]:cube('right window transom',(G+4.8,yy,zz),(.11,2,.075),metal)
    cube('right window mullion',(G+4.8,yy+.98,3.7),(.1,.075,3.4),metal)
for xx in [G-3,G+2.8]:
    for yy in [9.8,10.8]:
        pipe=cyl('aged drain pipe',(xx,yy,0),(xx,yy,5.6),.13,rust);visible_range([pipe],1,346)
vines=[]
for i in range(48):
    x=G+random.uniform(-4.4,4.4);y=random.uniform(.5,10);h=random.uniform(.5,1.8)
    vines.append(line('hanging roof ivy',[(x,y,5.7),(x+.1,y,5.2),(x-.05,y,5.7-h)],wood,.008))
    for j in range(5):
        z=5.7-h*j/5;leaf=cube('dead ivy leaf',(x+random.uniform(-.12,.12),y,z),(.09,.004,.035),grass);leaf.rotation_euler[1]=random.uniform(-1,1);vines.append(leaf)
haze_mat=bpy.data.materials.new('physical renovation dust haze');haze_mat.use_nodes=True;hn=haze_mat.node_tree.nodes;hn.clear();ho=hn.new('ShaderNodeOutputMaterial');hv=hn.new('ShaderNodeVolumeScatter');hv.inputs['Density'].default_value=.012;hv.inputs['Color'].default_value=(.7,.66,.54,1);hv.inputs['Anisotropy'].default_value=.25;haze_mat.node_tree.links.new(hv.outputs[0],ho.inputs['Volume'])
haze=cube('ruin dust scattering volume',(G,5,2.85),(9.7,12.7,5.6),haze_mat);visible_range([haze],200,335)
for name,loc,target,power,angle in [('roof daylight shaft',(G-.8,2.3,6.5),(G-.7,3.2,0),1500,.65),('window dusty beam',(G+5.1,6,4.5),(G-2,6,1.0),600,.8)]:
    dat=bpy.data.lights.new(name,'SPOT');dat.energy=power;dat.spot_size=angle;dat.spot_blend=.45;dat.color=(1,.95,.83);ob=bpy.data.objects.new(name,dat);sc.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler();visible_range([ob],200,335)
rubble=[]
for i in range(190):
    big=i%20==0
    ob=import_asset('rubble-heap-large' if big else 'rubble-heap-small',(G+random.uniform(-4.0,4),random.uniform(-.4,10.4),0),random.uniform(0,6),random.uniform(.22,.32) if big else random.uniform(.19,.43));rubble+=descendants(ob)
# Desaturate brick albedo while keeping the original UV textures and all detail.
for root in [_asset_cache['rubble-heap-large'],_asset_cache['rubble-heap-small']]:
    for ob in descendants(root):
        if ob.type!='MESH':continue
        for ma in ob.data.materials:
            if not ma or not ma.use_nodes or ma.get('V1_dust_tint'):continue
            bs=ma.node_tree.nodes.get('Principled BSDF')
            if bs and bs.inputs['Base Color'].links:
                lk=bs.inputs['Base Color'].links[0];source=lk.from_socket;ma.node_tree.links.remove(lk);hs=ma.node_tree.nodes.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.35;hs.inputs['Value'].default_value=.95;ma.node_tree.links.new(source,hs.inputs['Color']);ma.node_tree.links.new(hs.outputs[0],bs.inputs['Base Color']);ma['V1_dust_tint']=True
wreck=import_asset('wrecked-sedan',(G-2.3,3.0,.0),math.pi/2,1)
wreck2=clone_hierarchy(wreck,'second wrecked car',(G-3.0,8.1,0),math.pi/2)
machines=[]
# Extract the original lathe + pillar drill from CC0 cnc-machine-set, removing the
# modern enclosed CNC cabinet by original spatial bounds, without replacing tools.
import bmesh
lathe_set=import_asset('cnc-machine-set',(0,0,0),0,1)
bpy.context.view_layer.update()
for ob in list(descendants(lathe_set)):
    if ob.type!='MESH':continue
    me=ob.data.copy();ob.data=me;bm=bmesh.new();bm.from_mesh(me)
    remove=[v for v in bm.verts if (ob.matrix_world@v.co).x>1.30]
    bmesh.ops.delete(bm,geom=remove,context='VERTS');bm.to_mesh(me);bm.free()
    if not len(me.vertices):bpy.data.objects.remove(ob,do_unlink=True)
lathe_set.location=(G+3.3,6.7,.01);lathe_set.rotation_euler.z=math.pi/2;lathe_set.scale=(.8,)*3
machines.append(lathe_set)
lathe_two=clone_hierarchy(lathe_set,'second lathe and drill',(G-1.5,9.7,.01),0)
machines.append(lathe_two)
for ob in descendants(lathe_set):
    if ob.type!='MESH':continue
    for ma in ob.data.materials:
        if not ma or not ma.use_nodes:continue
        bs=ma.node_tree.nodes.get('Principled BSDF')
        if not bs:continue
        col=bs.inputs['Base Color'].default_value
        if sum(col[:3])>1.7:
            for lk in list(bs.inputs['Base Color'].links):ma.node_tree.links.remove(lk)
            bs.inputs['Base Color'].default_value=(.06,.075,.065,1);bs.inputs['Roughness'].default_value=.82

# Fresh structural elements appear in renovation montage.
roof_new=cube('new concrete ceiling',(G,5,5.8),(10,13,.2),concrete)
visible_range([roof_new],341,599)
new_structure=[]
for yy in [0,5,10.5]:
    new_structure.append(cube('clean concrete crossbeam',(G,yy,5.5),(9.9,.22,.38),concrete))
    for xx in [G-4.7,G+4.7]:new_structure.append(cube('clean concrete column',(xx,yy,2.8),(.3,.3,5.6),concrete))
visible_range(new_structure,347,599)
new_surface=[]
new_surface.append(cube('clean concrete floor',(G,5,.006),(9.85,12.9,.025),concrete))
new_surface.append(cube('clean back wall',(G,11.35,2.9),(9.85,.035,5.75),concrete))
new_surface.append(cube('clean left wall',(G-4.85,5,2.9),(.035,12.9,5.75),concrete))
new_surface.append(cube('clean right low wall',(G+4.85,5,1.0),(.035,12.9,2.0),concrete))
for o in new_surface:visible_range([o],349 if 'floor' not in o.name else 353,599)
new_lights=[]
for yy in [.4,4,8.3]:
    for xx in [G-2.1,G+2.1]:
        new_lights.append(cube('suspended linear LED',(xx,yy,5.0),(2.9,.09,.045),lightmat,.015))
        for dx in [-1.15,1.15]:new_lights.append(cyl('pendant suspension',(xx+dx,yy,5.05),(xx+dx,yy,5.7),.009,metal,8))
        new_lights.append(area('ceiling area light',(xx,yy,5.15),(xx,yy,0),60,2.5))
for xx in [G-4.2,G+4.2]:new_lights.append(cyl('exposed ceiling services',(xx,-1,5.55),(xx,11.4,5.55),.04,metal))
for yy in [-.5,6,11]:new_lights.append(cyl('cross ceiling service',(G-4.2,yy,5.55),(G+4.2,yy,5.55),.035,metal))
visible_range(new_lights,357,599)
area('garage doorway daylight',(G,-3,4.5),(G,5,1),400,6,(.8,.87,1))
area('window side daylight',(G+4,4,4),(G-2,5,1),200,4,(1,.91,.75))

# Imported hero cars and furnished facilities; visible only after reveal.
final_objs0=set(bpy.data.objects)
for i in range(23):cube('inside raised shutter slat',(G,-1.48,2.15+i*.16),(7.1,.09,.148),charcoal,.008)

car=import_asset('nissan_gtr_r35',(G+1.3,3.9,.02),math.pi,1.0)
# Preserve the source R35 body/cabin/wheels and its UV detail. Repaint only named paint.
for o in descendants(car):
    if o.type=='MESH':
        if 'rollcage' in o.name.lower():o.hide_render=True
        if 'spoiler_lw' in o.name.lower():o.scale.x*=.78
        for ma in o.data.materials:
            if not ma or not ma.use_nodes:continue
            n=ma.node_tree.nodes.get('Principled BSDF')
            if not n:continue
            if ma.name.startswith('r35_paint'):
                for link in list(n.inputs['Base Color'].links):ma.node_tree.links.remove(link)
                n.inputs['Base Color'].default_value=(.30,.32,.34,1);n.inputs['Metallic'].default_value=.68;n.inputs['Roughness'].default_value=.32;n.inputs['Coat Weight'].default_value=.2;n.inputs['Coat Roughness'].default_value=.25
            if ma.name=='r35_glass':
                n.inputs['Base Color'].default_value=(.018,.025,.032,1);n.inputs['Alpha'].default_value=1;n.inputs['Transmission Weight'].default_value=.42;n.inputs['Roughness'].default_value=.16
# Moderate original V1 spoiler, because the verified mirror lacks any source wing.
wingmat=noisy('carbon fibre wing',(.018,.019,.020),(.04,.041,.042),120,.4,.001)
for xx in [-.61,.61]:cube('V1 rear wing pedestal',(xx,1.88,1.15),(.075,.14,.24),metal,.018,car)
cube('V1 moderate rear wing',(0,1.91,1.29),(1.9,.31,.045),wingmat,.022,car)
for xx in [-.94,.94]:cube('V1 wing end plate',(xx,1.91,1.30),(.025,.34,.10),wingmat,.01,car)
for xx in [-.94,.94]:cube('V1 red lower trim',(xx,0,.22),(.025,3.4,.03),RED,.006,car)
# Independently downloaded CC BY NSX, edited to the open targa silhouette.
car2=import_asset('honda_nsx_1990',(0,0,0),0,1)
bpy.context.view_layer.update()
for ob in list(descendants(car2)):
    if ob.type!='MESH':continue
    me=ob.data.copy();ob.data=me;bm=bmesh.new();bm.from_mesh(me)
    coords={v:ob.matrix_world@v.co for v in bm.verts}
    remove=[v for v,q in coords.items() if q.z>.64 and -.23<q.y<.67 and abs(q.x)<.59]
    if any(m and m.name.startswith('Material.004') for m in me.materials):remove=[v for v,q in coords.items() if q.y>-.20 and q.z>.48]
    if any(m and m.name.startswith('Material.005') for m in me.materials):remove=list(bm.verts)
    bmesh.ops.delete(bm,geom=remove,context='VERTS');bm.to_mesh(me);bm.free()
    if not len(me.vertices):bpy.data.objects.remove(ob,do_unlink=True);continue
    for ma in me.materials:
        if not ma or not ma.use_nodes:continue
        bs=ma.node_tree.nodes.get('Principled BSDF')
        if bs and ma.name.startswith('Material.003'):
            for lk in list(bs.inputs['Base Color'].links):ma.node_tree.links.remove(lk)
            bs.inputs['Base Color'].default_value=(.73,.75,.75,1);bs.inputs['Metallic'].default_value=.25;bs.inputs['Roughness'].default_value=.28
car2.location=(G-1.3,3.5,.02);car2.rotation_euler.z=math.pi;car2.scale=(1.47,)*3
seatred=mat('red leather NSX seats',(.32,.008,.006),rough=.5)
for xx in [-.27,.27]:
    cube('V1 red sport seat cushion',(xx,.15,.31),(.39,.44,.13),seatred,.065,car2)
    seatback=cube('V1 red sport seat back',(xx,.37,.51),(.36,.13,.42),seatred,.065,car2);seatback.rotation_euler.x=-.15
gym=import_asset('power-rack',(G-2.0,9.35,0),0,1)
bench=import_asset('weight-bench',(G+2.0,8.35,0),math.pi/2,1)
dumb=import_asset('dumbbell-rack',(G-3.8,9.5,0),math.pi/2,1)
gym_mat=mat('gym rubber tiles',(.018,.022,.022),rough=.95)
for x in range(9):
    for y in range(4):cube('rubber tile',(G-4.2+x*.75,7.5+y*.75,.028),(.746,.746,.045),gym_mat,.002)
bed=import_asset('rumpled-single-bed',(G+3.6,9.15,0),-math.pi/2,1.0)
bed.scale.x*=1.55
for ob in descendants(bed):
    if ob.type!='MESH':continue
    for ma in ob.data.materials:
        if not ma or not ma.use_nodes:continue
        bs=ma.node_tree.nodes.get('Principled BSDF')
        if not bs:continue
        for lk in list(bs.inputs['Base Color'].links):ma.node_tree.links.remove(lk)
        col=(.035,.038,.04,1) if ma.name.startswith('frame') else (.23,.25,.26,1) if ma.name.startswith('duvet') or ma.name.startswith('throw') else (.42,.43,.42,1)
        bs.inputs['Base Color'].default_value=col;bs.inputs['Roughness'].default_value=.85
        bs.inputs['Sheen Tint'].default_value=(.5,.5,.5,1);bs.inputs['Sheen Weight'].default_value=.2
    if ob.name.startswith('frame'):
        # Keep the existing lower platform; remove tall wooden head/foot posts.
        bpy.context.view_layer.update();me=ob.data.copy();ob.data=me;bm=bmesh.new();bm.from_mesh(me)
        remove=[v for v in bm.verts if (ob.matrix_world@v.co).z>.47]
        bmesh.ops.delete(bm,geom=remove,context='VERTS');bm.to_mesh(me);bm.free()

for ob in list(descendants(bed)):
    if ob.type=='MESH' and ob.name.startswith('pillows'):bpy.data.objects.remove(ob,do_unlink=True)
pillowmat=noisy('neutral grey pillow fabric',(.32,.34,.35),(.42,.44,.45),120,.9,.001)
for xx in [-.255,.255]:
    pillow=cube('V1 horizontal pillow',(xx,.77,.59),(.47,.52,.15),pillowmat,.075,bed);pillow.rotation_euler.x=-.12
cube('V1 dark low bed plinth',(0,0,.20),(1.03,2.18,.35),charcoal,.035,bed)
desk=import_asset('office-desk',(G+3.5,6.8,0),-math.pi/2,1)
chair=import_asset('office-chair',(G+2.15,6.8,0),math.pi/2,1)
for ob in descendants(chair):
    if ob.type!='MESH':continue
    for ma in ob.data.materials:
        if ma and ma.use_nodes:
            bs=ma.node_tree.nodes.get('Principled BSDF')
            if bs:
                for lk in list(bs.inputs['Base Color'].links):ma.node_tree.links.remove(lk)
                bs.inputs['Base Color'].default_value=(.025,.029,.03,1);bs.inputs['Roughness'].default_value=.48

# Native procedural teal wallpaper, no image-generation or source-frame texture.
wallpaper=mat('teal abstract monitor wallpaper',(.03,.32,.34),rough=.5,emit=.4)
n=wallpaper.node_tree.nodes;l=wallpaper.node_tree.links;bs=n.get('Principled BSDF');tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=3;tex.inputs['Detail'].default_value=1.5;tex.inputs['Roughness'].default_value=.35
coord=n.new('ShaderNodeTexCoord');l.new(coord.outputs['Generated'],tex.inputs['Vector']);r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].color=(.005,.055,.065,1);r.color_ramp.elements[1].color=(.40,.75,.73,1);r.color_ramp.elements.new(.55).color=(.025,.28,.32,1);l.new(tex.outputs['Fac'],r.inputs[0]);l.new(r.outputs[0],bs.inputs['Base Color']);l.new(r.outputs[0],bs.inputs['Emission Color'])
for ob in descendants(desk):
    if ob.type=='MESH' and 'screen' in ob.name.lower():ob.data.materials.clear();ob.data.materials.append(wallpaper)

# Small furniture details that establish the lived-in setup.
for yy in [6.1,7.5]:
    sp=cube('desktop speaker',(G+3.75,yy,.92),(.15,.18,.28),metal,.025)
    cyl('speaker cone',(G+3.65,yy,.93),(G+3.61,yy,.93),.055,silver,24)

for i in range(3):cube('stacked book',(G+3.4,7.42,.78+i*.035),(.32,.25,.035),mat('book'+str(i),[(.12,.2,.16),(.24,.08,.04),(.2,.2,.15)][i]),.008)
cyl('ceramic mug',(G+3.05,7.3,.78),(G+3.05,7.3,.93),.065,whiteplaster,24)
cube('smartphone',(G+3.1,6.3,.78),(.08,.16,.015),glass,.015)
# Two small free weights in the workout area, with actual cylinders and collars.
for xx,yy,ang in [(G+.3,8.9,.18),(G-.15,8.4,-.13)]:
    dumbbell=empty('V1 loose dumbbell',(xx,yy,.13));dumbbell.rotation_euler.z=ang
    cyl('dumbbell handle',(-.24,0,0),(.24,0,0),.035,silver,20,dumbbell)
    for side in [-1,1]:cyl('dumbbell weight',(side*.19,0,0),(side*.29,0,0),.14,metal,24,dumbbell)
plantpot=mat('small plant pot',(.15,.16,.14),rough=.7)
cyl('desk plant pot',(G+3.6,7.25,.79),(G+3.6,7.25,.95),.085,plantpot,24)
for i in range(9):
    a=i*2.4;xx=G+3.6+math.cos(a)*.12;yy=7.25+math.sin(a)*.12;zz=1.03+.08*(i%3)
    cyl('plant stem',(G+3.6,7.25,.93),(xx,yy,zz),.006,grass,8)
    leaf=cube('desk plant leaf',(xx,yy,zz),(.13,.035,.045),grass,.015);leaf.rotation_euler.z=a
for x in [G-4.45,G-3.6]:import_asset('race-tyre-stack',(x,9.5,0),0,1)
final_objs=list(set(bpy.data.objects)-final_objs0);visible_range(final_objs,476,599)
garage_environment=set(bpy.data.objects)-garage_before
# The shutter reveal contains real duplicate instances of the same imported cars,
# inside the external shell, rather than an image pasted into the doorway.
reveal_car=clone_hierarchy(car,'shutter reveal silver coupe',(XW-2.9,10.0,.02),0)
reveal_car2=clone_hierarchy(car2,'shutter reveal white car',(XW+.1,10.3,0),0)
visible_range(descendants(reveal_car)+descendants(reveal_car2),446,475)
reveal_light=area('warehouse reveal lighting',(XW,9,5),(XW,10,1),850,5)
visible_range([reveal_light],446,475)

# Character cast with separate own rigs for each scene stage.
hero=Cartoon('HERO_OUTDOOR',(0,-4,0))
hero_back=Cartoon('HERO_BACK',(0,-4,0),back=True)
hero_work=Cartoon('HERO_RENOVATE',(G,3,0))
hero_work_back=Cartoon('HERO_RENOVATE_BACK',(G,3,0),back=True)
hero_ext=Cartoon('HERO_AT_DOOR',(XW+3.3,5.15,0))
hero_ext_back=Cartoon('HERO_AT_DOOR_BACK',(XW+3.3,5.15,0),back=True)
friend_ext=Cartoon('FRIEND_AT_DOOR',(XW+1.6,4.6,0),friend=True)
hero_final=Cartoon('HERO_FINAL',(G,6,0))
friend_final=Cartoon('FRIEND_FINAL',(G+1,6,0),friend=True)
remote=empty('handheld shutter remote',(0,-.07,-.04),hero_ext.hands[0])
cube('remote black casing',(0,0,0),(.10,.045,.19),metal,.018,remote)
cyl('remote red button',(0,-.025,.035),(0,-.035,.035),.023,RED,20,remote)
visible_range(descendants(remote),433,445)
for f,ss in [(1,1),(432,1),(433,.60),(445,.60),(446,1),(599,1)]:kf(remote,f,scale=(ss,)*3)
for o in descendants(remote):o['shot_visibility']=True

# Broom is a custom V1 prop, parented to a moving control that follows both hands.
broom=empty('broom sweep controller',(G,3,0))
cyl('wood broom handle',(0,0,1.65),(0,0,.12),.018,wood,12,broom)
cube('broom head',(0,0,.10),(.5,.15,.14),wood,.02,broom)
for i in range(23):cyl('bristle',(-.25+i*.021,0,.1),(-.25+i*.021,0,.01),.008,wood,6,broom)
visible_range(descendants(broom),263,294)

def sampled_path(f,keys):
    for (fa,pa),(fb,pb) in zip(keys,keys[1:]):
        if f<=fb:return lerp(pa,pb,smooth((f-fa)/(fb-fa)))
    return keys[-1][1]
# These curves are used by BOTH the pushed asset and the contacting actor.
car_routes={
    'back':[(308,(G-3,8.1,0)),(310,(G-4.5,-6,0))],
    'front':[(301,(G-2.3,3,0)),(305,(G-3.4,.5,0)),(307,(G-4.5,-6,0))]}
machine_routes=[[(311,(G+3.3,6.7,.01)),(314,(G+3.3,6.7,.01)),(317,(G+3.4,-6,.01))],[(318,(G-1.5,9.7,.01)),(323,(G-1.5,9.7,.01)),(327,(G-2,-6,.01))]]
# Camera animation: hard cuts, handheld/whip-pan motion, dolly reveal, final details.
camd=bpy.data.cameras.new('Reference-matched lens');cam=bpy.data.objects.new('CAMERA',camd);sc.collection.objects.link(cam);sc.camera=cam;camd.sensor_fit='VERTICAL';camd.sensor_height=36;camd.lens=30
def cam_key(f,loc,target,lens=30):
    cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_euler',frame=f);camd.lens=lens;camd.keyframe_insert('lens',frame=f)
    camd.dof.use_dof=True;camd.dof.focus_distance=(Vector(target)-Vector(loc)).length;camd.dof.aperture_fstop=.8 if (12<=f<=35 or 54<=f<=68 or 86<=f<=117 or 155<=f<=199) else 10
    camd.dof.keyframe_insert('focus_distance',frame=f);camd.dof.keyframe_insert('aperture_fstop',frame=f)
def lerp(a,b,u):return tuple(x+(y-x)*u for x,y in zip(a,b))
def smooth(u):u=max(0,min(1,u));return u*u*(3-2*u)
_visible_cache={}
def show_only(characters,visible,f):
    for ch in characters:
        v=ch in visible
        if _visible_cache.get(ch.name)==v:continue
        _visible_cache[ch.name]=v
        for o in descendants(ch.root):
            if o.get('shot_visibility'):continue
            o.hide_render=not v;o.keyframe_insert('hide_render',frame=f)
chars=[hero,hero_back,hero_work,hero_work_back,hero_ext,hero_ext_back,friend_ext,hero_final,friend_final]
for f in range(1,600):
    if f in [1,200,400,599]:print('V1_BAKE_PROGRESS',f,flush=True)
    t=(f-1)/24;phase=t;vis=[]
    # Dialogue sequence cuts reproduce the changing candidate properties.
    if f<=11:
        cam_key(f,(-1.1,-6.1,2.1),(0,12,2.1),26);hero_back.pose(f,(-2.0,-3.5,0),0,'idle',phase,1.3);vis=[hero_back]
    elif f<=35:
        cam_key(f,(8,4.85,2.06),(8,8,2.06),47);hero.pose(f,(8,8,0),0,'cross',phase,1.18);vis=[hero]
    elif f<=40:
        cam_key(f,(-1.2,-5.8,2.7),(0,10,2),27);hero_back.pose(f,(-1.8,-2.6,0),0,'cross',phase,1.1);vis=[hero_back]
    elif f<=53:
        cam_key(f,(18.4,-4.8,2.7),(20,11,2.0),26);hero_back.pose(f,(17.92,-1.7,0),0,'cross',phase,1.1);vis=[hero_back]
    elif f<=68:
        cam_key(f,(8,5,2.0),(8,8,2.0),43);hero.pose(f,(8,8,0),0,'dismiss',phase,1.18);vis=[hero]
    elif f<=75:
        u=smooth((t-2.95)/.175);cam_key(f,lerp((18.4,-4.8,2.7),(-21.4,-4.8,2.75),u),lerp((20,11,2.0),(-20,11,2.0),u),25);hero_back.pose(f,lerp((17.92,-1.7,0),(-21.87,-2.1,0),u),0,'cross',phase,1.1);vis=[hero_back]
    elif f<=85:
        cam_key(f,(-21.4,-4.8,2.75),(-20,11,2.0),25);hero_back.pose(f,(-21.87,-2.1,0),0,'cross',phase,1.1);vis=[hero_back]
    elif f<=117:
        cam_key(f,(8,4.9,2.05),(8,8,1.95),40);hero.pose(f,(8,8,0),0,'shrug',phase,1.12);vis=[hero]
    elif f<=154:
        cam_key(f,lerp((XW-8,-8,2.3),(XW-6,-5.5,2.4),(t-4.98)/1.22),(XW,9,3.1),24)
    elif f<=185:
        cam_key(f,(8,5.0,2.0),(8,8,2.0),44);hero.pose(f,(8,8,0),0,'idle',phase,1.16);vis=[hero]
    elif f<=199:
        cam_key(f,(G+3,3,2.0),(G+3,-.3,1.91),58);hero_work.pose(f,(G+3,-.3,0),math.pi,'grimace',phase,1.15);vis=[hero_work]
    elif f<=248:
        u=(f-200)/48;cam_key(f,lerp((G-1.0,-1.8,2.2),(G-.4,.0,2.1),u),(G+1.1,7.9,1.15),18)
    elif f<=262:
        cam_key(f,(G+1.7,-1.5,3.2),(G+.6,1.6,1.1),28);hero_work.pose(f,(G+.6,1.6,.04),0,'headkneel',phase,1.2);vis=[hero_work]
    elif f<=283:
        pos=sampled_path(f,[(263,(G+.6,1.1,0)),(269,(G+.45,5.3,0)),(275,(G+.3,9.1,0)),(281,(G+1.6,2.1,0)),(283,(G+1.2,4.1,0))])
        cam_key(f,(G-1,-2.5,2.4),(G+.8,7.5,2.5),18.5)
        actor=hero_work if f<=265 or f>=279 else hero_work_back
        actor.pose(f,pos,0,'sweep',phase,1.2);vis=[actor]
        bx=(.33 if actor.back else -.33)+math.sin(t*10)*.075
        kf(broom,f,loc=(pos[0]+bx*1.26,pos[1]-.09,.015),rot=(0,0,0))
    elif f<=293:
        u=max(0,min(1,(f-283)/9));pos=(G+.5,7.7-1.7*u,1.85*math.sin(math.pi*u) if f<292 else 0)
        cam_key(f,(G-1,-2.5,2.4),(G+.8,7.5,2.5),18.5);hero_work_back.pose(f,pos,0,'jump' if f<292 else 'land',phase,1.1);vis=[hero_work_back]
        # Anchor the unchanged existing broom geometry to the actual posed hand.
        # Reading freshly assigned control transforms avoids stale frame evaluation.
        chain=[];node=hero_work_back.hands[0]
        while node is not None:chain.append(node);node=node.parent
        hand_matrix=Matrix.Identity(4)
        for node in reversed(chain):hand_matrix=hand_matrix@Matrix.Translation(node.location)@node.rotation_euler.to_matrix().to_4x4()@Matrix.Diagonal((*node.scale,1))
        grip=hand_matrix@Vector((0,-.015,-.045));angle=2.45+.40*smooth((f-288)/5);rot=Matrix.Rotation(angle,4,'Y')
        base=grip-(rot@Vector((0,0,1.50)));kf(broom,f,loc=base,rot=(0,angle,0))
    elif f<=300:
        cam_key(f,(G-1,-2.5,2.4),(G+.8,7.5,2.5),18.5)
        pos=sampled_path(f,[(294,(G+.5,5.8,0)),(299,(G+2.3,6.3,0)),(300,(G+2.3,6.3,0))]);hero_work_back.pose(f,pos,0,'kneel',phase,1.05);vis=[hero_work_back]
    elif f<=310:
        key='front' if f<=307 else 'back';q=sampled_path(f,car_routes[key])
        cam_key(f,(G-1,-2.5,2.4),(G+.8,7.5,2.5),18.5)
        hero_work.pose(f,(q[0]+1.95,q[1]-.10,0),0,'push',phase,1.1,contact=(q[0]+1.33,q[1]-.18,1.05));vis=[hero_work]
    elif f<=327:
        idx=0 if f<=317 else 1;q=sampled_path(f,machine_routes[idx])
        cam_key(f,(G-1,-2.5,2.4),(G+.8,7.5,2.5),18.5)
        side=-1 if idx==0 else 1;offset=.95 if idx==0 else 1.35;pos=(q[0]+side*offset,q[1]-.35,0)
        hero_work.pose(f,pos,0,'kneel',phase,1.0,contact=(q[0]+side*(offset-.63),q[1]-.43,.85));vis=[hero_work]
    elif f<=334:
        cam_key(f,(G-1,-2.5,2.4),(G+.8,7.5,2.5),18.5)
        hero_work.pose(f,(G-3.7,6.9,0),0,'point',phase,1.05);vis=[hero_work]
    elif f<=366:
        cam_key(f,(G+.4,-2,2.4),(G,5.4,2.6),23)
        if t<14.3:hero_work.pose(f,(G-.5,5,4.3),0,'head',phase,1.0)
        else:hero_work.pose(f,(G-2+(t-14.3)*5,5-(t-14.3)*4,0),0,'run',phase,1.0)
        vis=[hero_work]
    elif f<=413:
        cam_key(f,(XW+.7,1.3,2.2),(XW+2.6,5.1,2.2),38)
        hero_ext.pose(f,(XW+3.1,5.1,0),-.25,'idle',phase,1.22);friend_ext.pose(f,(XW+1.9,4.7,0),-.12,'explain',phase,1.2);vis=[hero_ext,friend_ext]
    elif f<=432:
        cam_key(f,(47.67874347890107, 4.800000000000001, 4.5011472990442165),(48.67740028691772, 2.6500000000000004, 2.0688083760630507),22.480117863117105)
        hero_ext_back.pose(f,(XW+4.2,3.9,0),1.1,'idle',phase,1.35,billboard=.25);friend_ext.pose(f,(48.50765128503641,2.6500000000000004,0),2.85,'question',phase,1.0,billboard=.45);vis=[hero_ext_back,friend_ext]
    elif f<=445:
        cam_key(f,(46.8,1.8,2.9),(47.9,5.5,1.8),32.5)
        hero_ext.pose(f,(XW+3.3,5.1,0),-.28,'remote',phase,1.2);vis=[hero_ext]
    elif f<=475:
        u=(t-18.542)/1.25;cam_key(f,(XW-1.1,-6,2.7),(XW,6,2.7),25)
        hero_ext.pose(f,(XW+2.9,4.3,0),0,'idle',phase,1.2);friend_ext.pose(f,(XW+.6,3.1,0),0,'idle',phase,1.2);vis=[hero_ext,friend_ext]
        for o in shutter:kf(o,f,loc=(o.location.x,5.83,.15+shutter.index(o)*.16+5.7*smooth(u)))
    elif f<=505:
        u=(t-19.792)/1.25;cam_key(f,lerp((G+2.6,-1.0,2.35),(G+2.4,-.7,2.2),u),(G+.8,6.5,1.9),23)
    elif f<=531:
        u=(t-21.042)/1.083;cam_key(f,lerp((G,10.2,2.7),(G,9.9,2.65),u),(G,1.9,1.0),26)
        hero_final.pose(f,(G+.40,.5,0),math.pi,'idle',phase,1.1);friend_final.pose(f,(G-.40,.5,0),math.pi,'idle',phase,1.1);vis=[hero_final,friend_final]
    elif f<=548:
        cam_key(f,lerp((G+.5,5.6,2),(G+.3,5.8,1.9),(t-22.125)/.708),(G-2,9.3,1.4),30)
    elif f<=564:
        cam_key(f,lerp((G+.7,6.8,2.3),(G+1.1,6.8,2.1),(t-22.833)/.667),(G+3.5,9.0,.7),34)
    elif f<=581:
        cam_key(f,lerp((G+.9,8.6,1.75),(G+1.05,8.4,1.7),(t-23.5)/.708),(G+3.3,6.8,.95),34)
    else:
        cam_key(f,(G-.5,10.8,2.0),(G+1.1,6.8,1.55),27)
        a=math.atan2(-1.6,-4.0);approach=.20*smooth((f-588)/1);r=smooth((f-589)/9);cx,cy=G+1.1,6.8;dx,dy=math.cos(a),math.sin(a);span=.65-approach;contact=(cx,cy,2.00-.12*r)
        hero_final.pose(f,(cx-dx*span,cy-dy*span,0),a,'highfiveL',phase,1.05,contact=contact);friend_final.pose(f,(cx+dx*span,cy+dy*span,0),a,'highfiveR',phase,1.05,contact=contact);vis=[hero_final,friend_final]
    show_only(chars,vis,f)

# Renovation progression: debris sweeps away, wreck is pushed out, machines removed,
# old roof lifts, new surfaces and lamps visibly install in separate beats.
for i,o in enumerate(rubble):
    if o.type=='EMPTY' and o.parent is None:
        initial=o.location.copy();kf(o,281,loc=initial);kf(o,287,loc=(initial.x+6,initial.y,initial.z-1.5))
visible_range(rubble,1,287)
for f in range(301,311):
    kf(wreck2,f,loc=sampled_path(f,car_routes['back']));kf(wreck,f,loc=sampled_path(f,car_routes['front']))
visible_range(descendants(wreck2),1,310);visible_range(descendants(wreck),1,307)
for i,r in enumerate(machines):
    for f in range(machine_routes[i][0][0],machine_routes[i][-1][0]+1):kf(r,f,loc=sampled_path(f,machine_routes[i]))
    visible_range(descendants(r),1,machine_routes[i][-1][0])
for o in vines:visible_range([o],1,291)
for o in roof_old:
    q=o.location.copy();kf(o,334,loc=q);kf(o,342,loc=(q.x,q.y,q.z+5));visible_range([o],1,342)
kf(roof_new,341,loc=(G,5,10));kf(roof_new,347,loc=(G,5,5.8))

# Disable distant sets and their local shadow lights outside their shot ranges.
# This is a visibility gate only: no geometric or shading quality reduction.
def stage_gate(objects,intervals):
    for ob in objects:
        if ob.type=='LIGHT' and ob.data.type=='SUN':continue
        if ob.type=='CAMERA':continue
        fc=None
        if ob.animation_data and ob.animation_data.action:
            fc=ob.animation_data.action.fcurves.find('hide_render')
        pts={1,600}
        for a,b in intervals:pts.update([a,b+1])
        if fc:pts.update(int(k.co.x)for k in fc.keyframe_points)
        states=[(f,bool(round(fc.evaluate(f))) if fc else bool(ob.hide_render))for f in sorted(pts)]
        if fc:ob.animation_data.action.fcurves.remove(fc)
        previous=None
        for f,hidden in states:
            value=hidden or not any(a<=f<=b for a,b in intervals)
            if value!=previous:ob.hide_render=value;ob.keyframe_insert('hide_render',frame=f);previous=value
stage_gate(garage_before,[(1,185),(367,475)])
stage_gate(garage_environment,[(186,366),(476,599)])

# Set interpolation to LINEAR for sampled motion; visibility uses hard changes.
for ob in list(bpy.data.objects)+list(bpy.data.cameras):
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for k in fc.keyframe_points:k.interpolation='CONSTANT' if 'hide' in fc.data_path else 'LINEAR'
sc.frame_set(args.start)
# Packed external resources make the native file self-contained and reusable.
sys.path.insert(0,str(BASE.parent/'shared/tools'))
try:
    from blender_memory import optimize_scene_images
    optimize_scene_images(OUT/'memory_optimization.json')
except ImportError:
    pass
if args.save_blend or args.build_only:
    bpy.data.texts.load(str(Path(__file__)))
    bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'DREAM_HOUSE_V1.blend'),compress=True)
def imported_object(ob):
    q=ob
    while q:
        if q.get('provenance'):return True
        q=q.parent
    return False
summary={'method':'V1_HYBRID','controlled_render_profile':controlled_profile,'blender':bpy.app.version_string,'objects':len(sc.objects),'meshes':len(bpy.data.meshes),'materials':len(bpy.data.materials),'source_frames':599,'fps':24,'dimensions':[args.width,args.height],'samples':args.samples,'engine':args.engine,'denoise':args.engine=='CYCLES' and not args.no_denoise,'build_seconds':round(time.time()-started,3),'imported_unique_asset_ids':sorted(_asset_cache),'imported_unique_asset_count':len(_asset_cache),'imported_instance_count':sum(bool(o.get('provenance'))for o in sc.objects),'procedural_geometry_object_count':sum(o.type in ['MESH','CURVE'] and not imported_object(o)for o in sc.objects),'procedural_count_definition':'Scene mesh/curve objects without an imported provenance ancestor, not equivalent to number of designed assets.','custom_components':['articulated cartoon hero/friend','candidate cottage mansion modernvilla','warehouse facade and detailed garage shell','CC0 industrial machinery adaptation','broom','renovation choreography','utility lines and roads','desk small props'],'imported_manifest':'assets_manifest.json','limitations':['Hero Nissan R35 uses Black Snow CC BY 4.0 asset with original geometry, silver material edits and an authored V1 wing (source mirror contains no spoiler).','Licensed 1990 Honda NSX is modified as a white targa; the exact original asset/model trim is unknown and geometry differences remain.','Source original renderer unknown.']}
summary['authored_model_groups']=['cartoon male red hoodie design and rig','cartoon male green polo design and rig','gable cottage','classical mansion','modern box villa','warehouse facade','detailed garage shell','road and sidewalk','utility poles and cables','broom','shutter remote','R35 wing and lower trim','NSX red seats','bed pillows and low plinth','desk speakers','smartphone','ceramic mug','stacked books','desk plant','loose dumbbells','ceiling service pipes','pendant lights','hanging ivy']
summary['authored_model_group_count']=len(summary['authored_model_groups'])
summary['authored_count_definition']='Distinct designed object groups, excluding duplicate instances, shader graphs, camera, animation and imported source geometry.'
summary['modified_imported_original_models']=['nissan_gtr_r35','honda_nsx_1990','cnc-machine-set','rumpled-single-bed','office-desk','office-chair','rubble-heap-large','rubble-heap-small']
summary['modified_count_definition']='Original model IDs with geometry or material edits; placement, rotation and uniform instance scaling alone do not count.'
(OUT/'build_metrics.json').write_text(json.dumps(summary,indent=2))
if not args.build_only and not args.hero_plate_only:
    frames=[int(x)for x in args.probe.split(',')if x] if args.probe else range(args.start,args.end+1)
    log=[]
    for f in frames:
        sc.frame_set(f);sc.render.filepath=str(OUT/f'frame_{f:04d}.png');st=time.time();bpy.ops.render.render(write_still=True);log.append({'frame':f,'seconds':round(time.time()-st,3)});(OUT/'render_metrics.json').write_text(json.dumps(log,indent=2))
if args.hero_plate or args.hero_plate_only:
    plate_dir=OUT/'hero_plates';plate_dir.mkdir(exist_ok=True)
    keep=set(descendants(hero.root));plate_log=[]
    # Rendering reevaluates frame animation. Mute its visibility fcurves before
    # applying semantic isolation; direct hide_render writes alone are unsafe.
    visibility_tracks=[]
    for ob in sc.objects:
        if ob.animation_data and ob.animation_data.action:
            for fc in ob.animation_data.action.fcurves:
                if fc.data_path in ['hide_render','hide_viewport']:visibility_tracks.append((fc,fc.mute))
    def mute_visibility(value):
        for fc,original in visibility_tracks:fc.mute=True if value else original
    sc.frame_set(155);original_hidden={o:o.hide_render for o in sc.objects};mute_visibility(True)
    for ob,hidden in original_hidden.items():ob.hide_render=hidden
    for ob in keep:ob.hide_render=True
    bpy.context.view_layer.update();sc.render.film_transparent=False;sc.render.image_settings.color_mode='RGB'
    sc.render.filepath=str(OUT/'park_plate_0155.png');st=time.time();bpy.ops.render.render(write_still=True);park_seconds=time.time()-st
    mute_visibility(False);sc.frame_set(154);warehouse_hidden={o:o.hide_render for o in sc.objects};mute_visibility(True)
    warehouse_dir=OUT/'warehouse_plates';warehouse_dir.mkdir(exist_ok=True)
    aux_frames=[int(x)for x in args.aux_probe.split(',')if x] if args.aux_probe else list(range(141,162))
    warehouse_frames=[f for f in aux_frames if 155<=f<=161] if args.aux_probe else list(range(155,162))
    for f in warehouse_frames:
        t=(f-1)/24;sc.frame_set(f)
        cam_key(f,lerp((XW-8,-8,2.3),(XW-6,-5.5,2.4),(t-4.98)/1.22),(XW,9,3.1),24)
        camd.dof.aperture_fstop=10;camd.dof.keyframe_insert('aperture_fstop',frame=f)
        for ob,hidden in warehouse_hidden.items():ob.hide_render=hidden or ob in keep
        sc.render.filepath=str(warehouse_dir/f'frame_{f:04d}.png');bpy.ops.render.render(write_still=True)
    sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA'
    for f in aux_frames:
        sc.frame_set(f);hero.pose(f,(8,8,0),0,'idle',(f-1)/24,1.16);cam_key(f,(8,5.0,2.0),(8,8,2.0),44)
        for ob in sc.objects:
            if ob.type not in ['CAMERA','LIGHT']:ob.hide_render=ob not in keep
        sc.render.filepath=str(plate_dir/f'frame_{f:04d}.png');st=time.time();bpy.ops.render.render(write_still=True);plate_log.append({'frame':f,'seconds':round(time.time()-st,3)})
    mute_visibility(False)
    for ob,hidden in original_hidden.items():ob.hide_render=hidden
    (OUT/'hero_plate_metrics.json').write_text(json.dumps({'kind':'actual Blender RGBA render with animation visibility tracks muted during isolation','frames':plate_log,'park_seconds':park_seconds,'camera':'S08 same optical framing','pose':'S08 idle/smile evaluated at actual source time','native_beauty_sequence_unchanged':True},indent=2))
print('V1_BUILD_FINISHED',json.dumps(summary))
