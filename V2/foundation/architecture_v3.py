"""New measured warehouse foundation for the single-V2 production.

Original parametric geometry authored after the user removed the free-asset-only
restriction. This module is separate from rejected R07/R08 environments. It is
not a visual PASS; its first purpose is to verify the reference camera and shell.
"""
import bpy, math, json
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path(__file__).resolve().parents[2]
LAYOUT=ROOT/'shared/measurements/warehouse_layout.json'
LAYOUT_DATA=json.loads(LAYOUT.read_text())

def material(name,color,rough=.7,metal=0,emission=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    if emission:p.inputs['Emission Color'].default_value=(*color,1);p.inputs['Emission Strength'].default_value=emission
    return m

def box(name,location,dimensions,mat,bevel=0):
    x,y,z=(v/2 for v in dimensions)
    verts=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.location=location
    if mat:o.data.materials.append(mat)
    if bevel:
        m=o.modifiers.new('Manufactured edge radius','BEVEL');m.width=bevel;m.segments=2
        o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL')
    o['geometry_origin']='V2 original architecture authored after single-V2 scope update'
    o['foundation_revision']='architecture_v3';return o

def rod(name,start,end,radius,mat,vertices=12):
    a,b=Vector(start),Vector(end);delta=b-a
    vv=[(radius*math.cos(i*math.tau/vertices),radius*math.sin(i*math.tau/vertices),z) for z in [-delta.length/2,delta.length/2] for i in range(vertices)]
    ff=[tuple(reversed(range(vertices))),tuple(range(vertices,2*vertices))]+[(i,(i+1)%vertices,(i+1)%vertices+vertices,i+vertices) for i in range(vertices)]
    me=bpy.data.meshes.new(name);me.from_pydata(vv,[],ff);me.update();o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.location=(a+b)*.5;o.rotation_euler=delta.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat)
    for p in me.polygons:
        if p.index>=2:p.use_smooth=True
    o['geometry_origin']='V2 original architectural service member';o['foundation_revision']='architecture_v3'
    return o

def area(name,location,target,power,size,color=(1,1,1)):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);o.location=location;o.rotation_euler=(Vector(target)-Vector(location)).to_track_quat('-Z','Y').to_euler();return o

def build_shell(exterior=False,material_set=None):
    data=LAYOUT_DATA;r=data['room'];w=r['width_m'];depth=r['depth_m'];h=r['inside_ceiling_m'];eh=r['outside_roof_m']
    mats=material_set or {}
    wall=mats.get('wall') or material('V2 shell neutral plaster',(.42,.42,.40),.82)
    floor=mats.get('floor') or material('V2 shell pale floor',(.53,.54,.53),.6)
    black=mats.get('metal') or material('V2 shell dark steel',(.009,.011,.012),.72,.15)
    white=mats.get('lamp') or material('V2 suspended fluorescent diffuser',(.95,.97,1),.35,emission=3)
    cladding=mats.get('cladding') or material('V2 exterior vertical metal',(.085,.080,.085),.78,.20)
    pavement=mats.get('pavement') or material('V2 sidewalk neutral concrete',(.38,.37,.36),.87)
    objects=[]
    def b(n,l,d,m,bevel=0):
        o=box(n,l,d,m,bevel);objects.append(o);return o
    b('V2 foundation floor',(0,depth/2,-.15),(w+.3,depth,.3),floor,.01)
    b('V2 back wall',(0,depth+.12,h/2),(w+.4,.24,h),wall,.012)
    b('V2 left wall',(-w/2-.12,depth/2,h/2),(.24,depth,h),wall,.012)
    sill,window_top=.70,4.65
    window_height=window_top-sill;window_mid=(sill+window_top)/2
    b('V2 window sill wall',(w/2+.12,depth/2,sill/2),(.24,depth,sill),wall,.012)
    b('V2 window head wall',(w/2+.12,depth/2,(window_top+h)/2),(.24,depth,h-window_top),wall,.012)
    # The two visible F358 bays were ray-intersected with the +X wall; the
    # remaining repeated bays continue toward the facade, not toward the rear.
    window_centers=[.8,2.8,4.8,6.8,8.8,10.8];half=.84
    starts=[0]+[c+half for c in window_centers]
    ends=[c-half for c in window_centers]+[depth]
    for k,(a,z) in enumerate(zip(starts,ends)):
        if z>a:b('V2 solid wall between window bays '+str(k),(w/2+.12,(a+z)/2,window_mid),(.24,z-a,window_height),wall,.012)
    glazing=material('V2 clean intact clear glass',(.83,.91,.95),.04)
    glazing.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value=1
    for k,y in enumerate(window_centers):
        b('V2 window clear glazing '+str(k),(w/2+.015,y,window_mid),(.018,1.68,window_height),glazing)
        for yy in [y-half,y+half]:b('V2 window steel jamb',(w/2-.015,yy,window_mid),(.09,.055,window_height+.1),black,.005)
        for zz in [sill+i*window_height/4 for i in range(5)]:b('V2 window steel transom',(w/2-.025,y,zz),(.10,1.73,.055),black,.004)
        b('V2 window steel central mullion',(w/2-.02,y,window_mid),(.09,.04,window_height),black,.004)
    b('V2 continuous clean ceiling',(0,depth/2,h+.13),(w+.3,depth,.26),mats.get('ceiling',wall),.015)
    for y in [0,4.5,9.25,14.5,18]:
        beam=b('V2 structural concrete beam',(0,y,h-.15),(w,.30,.30),wall,.014)
        beam['source_restore_frame']=332 if y>=9.25 else 335
        for x in [-w/2+.14,w/2-.14]:
            pier=b('V2 structural pilaster',(x,y,h/2),(.28,.30,h),wall,.012)
            pier['source_restore_frame']=332 if y>=9.25 else 335
    for x in [-3.55,3.55]:
        objects.append(rod('V2 longitudinal black conduit',(x,0,4.40),(x,18,4.40),.032,black))
    for y in [5.1,9.1,17.0]:
        objects.append(rod('V2 cross black conduit',(-3.55,y,4.40),(3.55,y,4.40),.026,black))
    for y,x_positions in [(3.5,[-1.9,1.9]),(10.35,[-2.2]),(17.3,[-1.9,1.9])]:
        for x in x_positions:
            b('V2 pendant housing',(x,y,4.08),(2.2,.16,.075),black,.012)
            for dy in [-.045,.045]:b('V2 pendant twin diffuser',(x,y+dy,4.038),(2.1,.048,.018),white,.006)
            for dx in [-.80,.80]:objects.append(rod('V2 thin pendant suspension',(x+dx,y,4.12),(x+dx,y,4.75),.007,black,8))
    # Front elevation preserves distinct shutter, pedestrian door and vertical
    # cladding. There is no unobserved clerestory window strip or crosswalk.
    if exterior:
        b('V2 exterior side cladding',(4.18,depth/2,(eh+4.8)/2),(.10,depth,eh-4.8),cladding)
        for a,z in zip(starts,ends):
            if z>a:b('V2 exterior side vertical infill',(4.255,(a+z)/2,window_mid),(.065,z-a,window_height),cladding)
        b('V2 exterior left cladding',(-4.18,depth/2,eh/2),(.10,depth,eh),cladding)
        b('V2 facade upper band',(0,-.15,5.48),(8.3,.20,1.24),cladding)
        for lo,hi in [(-4.15,-3.55),(.35,1.10),(2.20,4.15)]:b('V2 facade solid pier',((lo+hi)/2,-.15,2.45),(hi-lo,.20,4.90),cladding)
        b('V2 personnel door upper pier',(1.65,-.15,3.65),(1.10,.20,2.50),cladding)
        for x in [-4.0,.52,3.95]:b('V2 facade light concrete pilaster',(x,-.24,3.05),(.22,.30,6.1),wall,.01)
        b('V2 personnel door',(1.65,-.275,1.15),(1.06,.08,2.30),black,.015)
        handle=material('V2 personnel door brushed handle',(.45,.45,.43),.26,.8)
        b('V2 personnel latch',(1.28,-.335,1.12),(.16,.065,.045),handle,.01)
        shutter_mat=material('V2 matte charcoal shutter',(.040,.041,.040),.60,.28)
        # R01 exposed a broad mirror-like blob under the close doorway light.
        # Keep real rolled sections, with subdued steel and fine surface grain.
        sn=shutter_mat.node_tree.nodes;sl=shutter_mat.node_tree.links;sp=sn.get('Principled BSDF')
        coords=sn.new('ShaderNodeTexCoord');grain=sn.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=165;grain.inputs['Detail'].default_value=2.0
        sl.new(coords.outputs['Object'],grain.inputs['Vector'])
        rough=sn.new('ShaderNodeMapRange');rough.inputs['To Min'].default_value=.55;rough.inputs['To Max'].default_value=.70
        sl.new(grain.outputs['Fac'],rough.inputs['Value']);sl.new(rough.outputs['Result'],sp.inputs['Roughness'])
        bump=sn.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.16;bump.inputs['Distance'].default_value=.0005
        sl.new(grain.outputs['Fac'],bump.inputs['Height']);sl.new(bump.outputs[0],sp.inputs['Normal'])
        shutter_root=bpy.data.objects.new('V2 rolling shutter control',None);bpy.context.scene.collection.objects.link(shutter_root);objects.append(shutter_root)
        backing=b('V2 opaque rolling shutter backing',(-1.60,-.26,2.376),(3.80,.035,4.752),shutter_mat);backing.parent=shutter_root
        for i in range(44):
            rib=b('V2 facade shutter rib',(-1.60,-.30,.056+i*.108),(3.80,.035,.108),shutter_mat,.002);rib.parent=shutter_root
            z=i*.108
            profile=[(-.227,z),(-.211,z+.012),(-.202,z+.047),(-.213,z+.093),(-.227,z+.108)]
            vv=[(xx,yy,zz) for xx in [-3.50,.30] for yy,zz in profile]
            ff=[(k,k+1,k+6,k+5) for k in range(4)]
            me=bpy.data.meshes.new('V2 rolled steel shutter section');me.from_pydata(vv,[],ff);me.update();me.materials.append(shutter_mat)
            rib_inside=bpy.data.objects.new('V2 shutter interior rolled profile',me);bpy.context.scene.collection.objects.link(rib_inside);objects.append(rib_inside);rib_inside.parent=shutter_root
        for xx in [-3.53,.33]:b('V2 opaque roller side guide',(xx,-.22,2.43),(.11,.16,4.86),cladding,.004)
        b('V2 opaque roller header',(-1.60,-.22,4.80),(3.92,.16,.12),cladding,.004)
        for xx in [1.11,2.19]:b('V2 opaque personnel door jamb',(xx,-.27,1.16),(.08,.16,2.38),cladding,.005)
        b('V2 opaque personnel door header',(1.65,-.27,2.31),(1.15,.16,.08),cladding,.005)
        for x in [-3.0+i*.24 for i in range(29)]:b('V2 fine facade standing seam',(x,-.26,5.48),(.014,.025,1.20),black)
        for lo,hi in [(-3.85,-3.55),(.70,1.08),(2.23,3.82)]:
            for i in range(int((hi-lo)/.22)+1):b('V2 lower facade standing seam',(lo+i*.22,-.26,2.45),(.014,.025,4.85),black)
        b('V2 exterior roof fascia',(0,depth/2,eh+.06),(8.6,depth+.45,.18),black,.01)
        # Adjacent slabs share boundaries, never overlapping top surfaces.
        b('V2 front sidewalk',(0,-1.85,-.08),(16,3.7,.16),pavement,.02)
        b('V2 side sidewalk',(5.0,9.25,-.08),(2,18.5,.16),pavement,.02)
        asphalt=mats.get('asphalt') or material('V2 blockout asphalt',(.08,.085,.09),.95)
        b('V2 front road',(0,-9.0,-.13),(50,10.6,.1),asphalt)
        stripe=material('V2 road faded yellow marking',(.36,.29,.055),.87)
        for yy in [-7.3,-7.55]:b('V2 double yellow road marking',(0,yy,-.075),(50,.075,.008),stripe)
        b('V2 road curb',(0,-3.72,-.04),(16,.17,.20),pavement,.02)
    return {'objects':objects,'materials':{'wall':wall,'floor':floor,'metal':black,'lamp':white},'layout':data}

def set_camera(key):
    data=LAYOUT_DATA;c=data['shots'][key]
    sc=bpy.context.scene;d=bpy.data.cameras.new('V2 measured camera '+key);o=bpy.data.objects.new(d.name,d);sc.collection.objects.link(o);sc.camera=o
    o.location=c['position_m'];yaw,pitch,roll=c['yaw_pitch_roll_radians']
    direction=Vector(c['target_m'])-o.location
    o.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    if abs(roll)>1e-10:o.rotation_euler=(o.rotation_euler.to_matrix().to_4x4()@Matrix.Rotation(-roll,4,'Z')).to_euler()
    d.sensor_fit='VERTICAL';d.sensor_height=36;d.lens=c['lens_mm'];d.clip_start=.05;d.clip_end=200
    return o
