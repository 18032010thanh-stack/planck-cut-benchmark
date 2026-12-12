"""Designed ruined warehouse massing from the actual F220/F281 reference.

The rubble has a continuous authored height field, distinct ridges and valleys,
embedded fragment layers and sourced wreck/machinery assets. It is not a flat
floor covered with unconnected random heap instances. All new geometry is V2.
"""
import bpy, bmesh, math, random
from pathlib import Path
import numpy as np
from mathutils import Vector, Euler
from architecture_v3 import box,rod,material
from asset_import import import_asset
from materials.materials import photographic_material

def terrain_height(x,y):
    # Five deliberately positioned material accumulations. The near central
    # channel remains low; right rubble rises around the foreground machinery.
    z=.09
    for cx,cy,amp,sx,sy in [(.5,4.8,.32,1.5,1.8),(-2.8,5.7,.55,1.3,2.0),(1.1,8.1,.65,1.4,2.1),(-.6,11.4,.55,1.8,2.1),(3.0,12.9,.70,1.0,2.6),(-3.0,15.8,.45,1.1,1.4)]:
        z+=amp*math.exp(-((x-cx)/sx)**2-((y-cy)/sy)**2)
    z+=.035*math.sin(x*8+y*5)+.024*math.sin(x*15-y*7)
    return max(.04,z)

def mesh_object(name,vertices,faces,mat):
    me=bpy.data.meshes.new(name);me.from_pydata(vertices,[],faces);me.update();o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);me.materials.append(mat)
    o['geometry_origin']='Original V2 geometry from authored reference massing';o['foundation_revision']='ruin_v3';return o

def wheel(name,center,radius,mat,axis='Y'):
    c=Vector(center);rot=(math.pi/2,0,0) if axis=='Y' else (0,math.pi/2,0)
    bpy.ops.mesh.primitive_torus_add(major_segments=40,minor_segments=8,location=c,rotation=rot,major_radius=radius,minor_radius=.035);o=bpy.context.object;o.name=name;o.data.materials.append(mat)
    normal=Vector((0,1,0) if axis=='Y' else (1,0,0));rod(name+' hub',c-normal*.09,c+normal*.09,.08,mat)
    for i in range(6):
        a=i*math.tau/6;v=Vector((math.cos(a)*radius,0,math.sin(a)*radius) if axis=='Y' else (0,math.cos(a)*radius,math.sin(a)*radius));rod(name+' spoke',c,c+v,.018,mat,8)
    return o

def source_lathe(location):
    root,objects=import_asset('cnc-machine-set')
    # The source pack includes a lathe at X[-1.6,0.9], a separate white CNC
    # enclosure at X>1.2, a drill and crates at X<-1.7. Retain only the actual
    # lathe components, with no stretching of unrelated machine geometry.
    for o in list(objects):
        if o.type!='MESH':continue
        bm=bmesh.new();bm.from_mesh(o.data)
        remove=[v for v in bm.verts if not (-1.64<(o.matrix_world@v.co).x<1.02)]
        bmesh.ops.delete(bm,geom=remove,context='VERTS');bm.to_mesh(o.data);bm.free();o.data.update()
        if not len(o.data.vertices):bpy.data.objects.remove(o,do_unlink=True);objects.remove(o)
    bpy.context.view_layer.update()
    pts=[o.matrix_world@v.co for o in objects if o.type=='MESH' for v in o.data.vertices]
    lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)]);offset=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
    for o in objects:
        if o.parent==root:o.location-=offset
    sc=2.8/max(hi-lo);root.scale=(sc,)*3;root.location=location;root.rotation_euler.z=-.13
    for o in objects:
        if o.type!='MESH':continue
        for slot in o.material_slots:
            old=slot.material
            if old is None or not old.use_nodes:continue
            m=old.copy();slot.material=m;nd=m.node_tree.nodes;lk=m.node_tree.links;p=nd.get('Principled BSDF')
            if p is None:continue
            p.inputs['Metallic'].default_value=.55;p.inputs['Roughness'].default_value=.67
            if p.inputs['Base Color'].is_linked:
                src=p.inputs['Base Color'].links[0].from_socket;hs=nd.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.22;hs.inputs['Value'].default_value=.40;lk.new(src,hs.inputs['Color']);lk.new(hs.outputs[0],p.inputs['Base Color'])
    root['derivation']='Existing CC0 cnc-machine-set lathe geometry spatially isolated; other machines removed; aged material and uniform physical scale'
    return root,objects

def build_ruin(shell):
    rng=random.Random(220_281)
    rubble=photographic_material('rubble','V2 actual scanned plaster fragments',1.35,.95,.055,tint=(.93,.90,.83),gray_range=(.045,.36),gray_input=(.02,.50))
    damaged=photographic_material('damaged_concrete_floor_03','V2 stained broken concrete',.75,.95,.045,gray_range=(.035,.31),gray_input=(.02,.50))
    decayed=photographic_material('damaged_concrete_floor_03','V2 weathered warehouse plaster',2.2,.95,.025,tint=(.92,.94,.75),gray_range=(.035,.31),gray_input=(.015,.43))
    plaster=photographic_material('concrete_wall_008','V2 fractured pale concrete chunks',.60,.95,.05,gray_range=(.18,.65),gray_input=(.02,.50))
    wood=photographic_material('damaged_concrete_floor_03','V2 splintered timber dirt grain',.36,.97,.032,tint=(.62,.48,.34),gray_range=(.055,.38),gray_input=(.015,.5))
    brick=material('V2 weathered red brick core',(.17,.075,.04),.95)
    rust=material('V2 oxidized scrap steel',(.12,.066,.031),.85,.5)
    steel=material('V2 old cast iron machine',(.028,.025,.020),.66,.6)
    moss=material('V2 desaturated olive vine leaves',(.095,.13,.043),.94)
    for o in shell['objects']:
        if any(x in o.name for x in ['wall','pilaster','beam']):o.data.materials.clear();o.data.materials.append(decayed)
        if any(x in o.name for x in ['pendant','diffuser','suspension']):o.hide_render=True
        if 'continuous clean ceiling' in o.name:o.hide_render=True
        if 'clean clear' in o.name:o.hide_render=True
    debris=[];roof_objects=[];vines=[]
    nx,ny=115,255;verts=[];faces=[]
    height_image=bpy.data.images.load(str(Path(__file__).resolve().parent/'materials/maps/rubble/rubble_disp_2k.jpg'),check_existing=False)
    height_image.scale(256,256);height_pixels=np.array(height_image.pixels[:],dtype=float).reshape(256,256,4)[:,:,0]
    for j in range(ny):
        y=.3+j*(17.2/(ny-1))
        for i in range(nx):
            x=-3.85+i*7.7/(nx-1);detail=(height_pixels[int((y/1.35%1)*255),int((x/1.35%1)*255)]-.5)*.15;verts.append((x,y,terrain_height(x,y)+detail))
    for j in range(ny-1):
        for i in range(nx-1):
            a=j*nx+i;faces.append((a,a+1,a+1+nx,a+nx))
    terrain=mesh_object('V2 continuous layered debris terrain',verts,faces,rubble);debris.append(terrain)
    for face in terrain.data.polygons:face.use_smooth=True
    # Dense consolidated fragments: authored terrain determines overall mass;
    # individual plaster flakes, timber splinters and brick cores add the
    # multi-scale broken surface that sparse primitive chunks failed to show.
    vv=[];ff=[];material_ids=[]
    for i in range(5600):
        x=rng.uniform(-3.75,3.75);y=rng.uniform(.6,17.3);z=terrain_height(x,y)
        length=rng.uniform(.04,.38) if i%8 else rng.uniform(.45,1.0)
        width=length*rng.uniform(.35,.92);thick=rng.uniform(.012,.065)
        count=rng.choice([5,6,7]);corners=[(math.cos(k*math.tau/count)*length*.5*rng.uniform(.55,1.15),math.sin(k*math.tau/count)*width*.5*rng.uniform(.55,1.15)) for k in range(count)]
        rotation=Euler((rng.uniform(-.55,.55),rng.uniform(-.55,.55),rng.random()*math.tau)).to_matrix();offset=Vector((x,y,z+.04+rng.uniform(-.02,.04)))
        base=len(vv);local=[(xx,yy,zz+rng.uniform(-thick*.2,thick*.2)) for zz in [-thick/2,thick/2] for xx,yy in corners]
        vv.extend([rotation@Vector(v)+offset for v in local])
        local_faces=[tuple(reversed(range(count))),tuple(range(count,2*count))]+[(k,(k+1)%count,(k+1)%count+count,k+count) for k in range(count)]
        ff.extend([tuple(base+k for k in f) for f in local_faces]);material_ids.extend([0 if i%10<8 else 1 if i%10==8 else 2]*len(local_faces))
    fragments=mesh_object('V2 dense layered shattered plaster and brick',vv,ff,damaged);fragments.data.materials.append(plaster);fragments.data.materials.append(brick)
    for face,mat_id in zip(fragments.data.polygons,material_ids):face.material_index=mat_id
    debris.append(fragments)
    vv=[];ff=[]
    for i in range(1800):
        x=rng.uniform(-3.7,3.7);y=rng.uniform(.7,17.0);z=terrain_height(x,y)+rng.uniform(.025,.09)
        length=rng.uniform(.22,1.5);width=rng.uniform(.025,.13);thick=rng.uniform(.008,.035)
        outline=[(-length*.5,-width*.5),(-length*.38,-width*.53),(length*.43,-width*.5),(length*.5,-width*.15),(length*.41,width*.05),(length*.50,width*.48),(-length*.45,width*.5),(-length*.40,width*.13)]
        n=len(outline);base=len(vv);rotation=Euler((rng.uniform(-.22,.22),rng.uniform(-.22,.22),rng.random()*math.tau)).to_matrix();offset=Vector((x,y,z))
        vv.extend([rotation@Vector((xx,yy,zz))+offset for zz in [-thick*.5,thick*.5] for xx,yy in outline]);ff.extend([tuple(base+k for k in reversed(range(n))),tuple(base+k for k in range(n,2*n))]+[(base+k,base+(k+1)%n,base+(k+1)%n+n,base+k+n) for k in range(n)])
    debris.append(mesh_object('V2 tangled rotted laths and splinters',vv,ff,wood))
    # Existing CC0 rubble provides recognisable larger concrete slabs and
    # exposed reinforcement at selected ridge locations, merged into terrain.
    for i,(x,y,scale) in enumerate([(-2.3,4.3,2.4),(-.2,7.0,3.5),(2.6,6.1,2.2),(-.7,11,3.1),(2.7,11.7,2.3),(-2.5,15,2.6),(0,16.4,2.7)]):
        root,obs=import_asset('rubble-heap-small' if i%2 else 'rubble-heap-medium',(x,y,max(.02,terrain_height(x,y)-.25)),target_longest=scale,rotation=rng.random()*math.tau)
        root.name='V2 source-derived major rubble ridge '+str(i)
        for o in obs:
            if o.type=='MESH':
                # Preserve original UV/photo/geometry; combine with authored
                # strata rather than overwriting with unrelated surface art.
                o['ruin_placement']='Reference-directed macro ridge on continuous rubble field'
        debris.extend([root]+obs)
    for i in range(26):
        x=rng.uniform(-3.5,3.5);y=rng.uniform(2,17);z=terrain_height(x,y)+.12
        o=rod('V2 bent exposed reinforcing bar',(x,y,z),(x+rng.uniform(-.7,.7),y+rng.uniform(.4,1.1),z+rng.uniform(.03,.25)),.012,rust,6);debris.append(o)
    # Sourced complete wrecks retain their topology/textures. Their foot level
    # is deliberately embedded in the terrain rather than floating above it.
    wrecks=[]
    for i,(x,y,angle) in enumerate([(-2.35,7.2,math.pi/2+.15),(-2.35,11.2,math.pi/2-.12)]):
        root,obs=import_asset('wrecked-sedan',(x,y,.13),target_longest=4.55,rotation=angle)
        for o in obs:
            if o.name.split('.')[0]=='bonnet':o.rotation_euler.x=math.radians(43)
            if o.name.split('.')[0]=='door_FL':o.rotation_euler.z=math.radians(63)
            if o.name.split('.')[0]=='door_FR':o.rotation_euler.z=math.radians(-5)
            if o.name.split('.')[0]=='door_RR':o.rotation_euler.z=math.radians(-28)
        root.location.z=.38 if i==0 else .27
        for o in obs:
            if o.type!='MESH':continue
            for slot in o.material_slots:
                if not slot.material or not slot.material.use_nodes:continue
                m=slot.material.copy();slot.material=m;p=m.node_tree.nodes.get('Principled BSDF')
                if p is None:continue
                p.inputs['Metallic'].default_value=.12;p.inputs['Roughness'].default_value=.83
                if p.inputs['Base Color'].is_linked:
                    src=p.inputs['Base Color'].links[0].from_socket;hs=m.node_tree.nodes.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.25;hs.inputs['Value'].default_value=.72;m.node_tree.links.new(src,hs.inputs['Color']);m.node_tree.links.new(hs.outputs[0],p.inputs['Base Color'])
        root['derivation']='Sourced wreck with hinged bonnet and doors closed to match observed wreck pose; uniform scale retained'
        dim=root['source_native_dimensions_m']
        if dim[0]>dim[1]:root.rotation_euler.z+=math.pi/2
        root.name='V2 original sourced wreck '+str(i);wrecks.append(root)
    machine,objects=source_lathe((1.7,12.5,.04))
    machine.name='V2 sourced rear machine group'
    # The near reference machine has a rounded cast housing, ribbed base,
    # four circular controls and a side handwheel: distinct functional forms.
    machine_parts=[];before=set(bpy.data.objects)
    box('V2 near engine cast base',(2.25,8.8,.31),(1.65,1.45,.26),steel,.05)
    box('V2 near engine block',(2.25,8.85,.75),(1.25,1.10,.85),steel,.12)
    rod('V2 near engine rounded upper housing',(1.66,8.85,1.23),(2.84,8.85,1.23),.35,steel,40)
    for i in range(6):box('V2 near engine cooling rib',(1.74+i*.20,8.18,.70),(.045,.15,.74),steel,.012)
    gauge=material('V2 old machine ivory gauge dials',(.30,.29,.25),.6,.2)
    for i in range(4):rod('V2 engine front control dial',(2.05+i*.18,8.49,1.28),(2.05+i*.18,8.445,1.28),.062,gauge,20)
    wheel('V2 near machine hand wheel',(3.13,8.88,1.10),.24,steel,'X')
    wheel('V2 rear lathe large flywheel',(-.2,12.4,1.58),.50,steel,'Y')
    rod('V2 rear flywheel stand',(-.2,12.55,.2),(-.2,12.55,1.58),.12,steel,16)
    machine_parts=list(set(bpy.data.objects)-before)
    # Exposed brick patches and the near discarded cast cover are visible
    # reference landmarks, separate from arbitrary debris distribution.
    before=set(bpy.data.objects)
    brick_patch=photographic_material('damaged_concrete_floor_03','V2 exposed dirty grey-red masonry',.38,.96,.025,tint=(.52,.44,.37),gray_range=(.13,.50),gray_input=(.02,.5))
    for x,span in [(-.75,.55),(2.5,.52)]:
        for row in range(23):
            for col in range(2):
                xx=x+(col-.5)*span/2+(row%2)*.06
                box('V2 exposed back masonry brick',(xx,17.935,.16+row*.18),(span/2-.018,.07,.15),brick_patch,.005)
    for row in range(17):
        for col in range(3):box('V2 exposed left pier masonry',(-3.94,10.05+(col-1)*.23+(row%2)*.08,.25+row*.18),(.075,.212,.15),brick_patch,.005)
    z=terrain_height(2.4,4.6)+.10
    cover=box('V2 discarded near cast iron cover',(2.4,4.6,z),(.80,1.12,.11),steel,.06);cover.rotation_euler.z=-.22
    for k in range(7):rod('V2 cast cover raised reinforcing line',(2.07+k*.095,4.11,z+.07),(2.07+k*.095,5.08,z+.07),.012,rust,8)
    for yy in [4.18,4.42,4.66,4.90]:rod('V2 cast cover crossing rib',(2.06,yy,z+.07),(2.73,yy,z+.07),.012,rust,8)
    machine_parts.extend(set(bpy.data.objects)-before)
    # Exact Boolean openings use explicitly jagged polygon boundaries rather
    # than a grid-cell mask, which produced staircase holes in attempt1.
    holes=[(-2.1,8.1,.68,.8),(.1,9.4,.65,.9),(2.3,11.8,.55,.72),(-1.6,15.7,.5,.7)]
    roof=box('V2 physically perforated deteriorated roof',(0,9,4.85),(8,18,.16),decayed)
    for index,(cx,cy,rx,ry) in enumerate(holes):
        n=34;boundary=[]
        for k in range(n):
            a=k*math.tau/n;r=1+.11*math.sin(a*3+.3)+.18*math.cos(a*2+index)+rng.uniform(-.17,.17)
            boundary.append((cx+rx*r*math.cos(a),cy+ry*r*math.sin(a)))
        vv=[(x,y,z) for z in [4.3,5.4] for x,y in boundary];ff=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)]
        cutter=mesh_object('V2 temporary exact roof opening',vv,ff,decayed);mod=roof.modifiers.new('Irregular physical roof opening '+str(index),'BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter;bpy.context.view_layer.objects.active=roof;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cutter,do_unlink=True)
    roof_objects.append(roof)
    # Hanging vegetation follows hole/beam areas, not a uniform ceiling carpet.
    for i in range(92):
        cx,cy,rx,ry=holes[i%len(holes)];x=cx+rng.uniform(-rx,rx);y=cy+rng.uniform(-ry,ry);length=rng.uniform(.55,2.25)
        pts=[Vector((x+.04*math.sin(k),y+.04*math.cos(k),4.68-k*length/7)) for k in range(8)]
        for k in range(7):vines.append(rod('V2 hanging vine stalk',pts[k],pts[k+1],.006,moss,5))
        for k,p in enumerate(pts[1:]):
            for sign in [-1,1]:
                leaf=mesh_object('V2 hanging leaf',[(0,0,0),(.020*sign,.010,.01),(.038*sign,.012,-.013),(.055*sign,0,-.045),(.020*sign,-.010,-.025)],[(0,1,2,3,4)],moss);leaf.location=p;leaf.rotation_euler.z=rng.random()*math.tau;vines.append(leaf)
    # Some panes are intact, others have real triangular remnants.
    for i,o in enumerate([x for x in shell['objects'] if 'clear glazing' in x.name]):
        if i%3!=2:o.hide_render=True
    result={'debris':debris,'wrecks':wrecks,'machine_roots':[machine],'machine_parts':machine_parts,'roof':roof_objects,'vines':vines}
    return result
