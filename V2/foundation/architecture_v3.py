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

def material(name,color,rough=.7,metal=0,emission=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    if emission:p.inputs['Emission Color'].default_value=(*color,1);p.inputs['Emission Strength'].default_value=emission
    return m

def box(name,location,dimensions,mat,bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=location);o=bpy.context.object;o.name=name
    o.dimensions=dimensions;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if mat:o.data.materials.append(mat)
    if bevel:
        m=o.modifiers.new('Manufactured edge radius','BEVEL');m.width=bevel;m.segments=2
        o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL')
    o['geometry_origin']='V2 original architecture authored after single-V2 scope update'
    o['foundation_revision']='architecture_v3';return o

def rod(name,start,end,radius,mat,vertices=12):
    a,b=Vector(start),Vector(end);delta=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius,depth=delta.length,location=(a+b)*.5)
    o=bpy.context.object;o.name=name;o.rotation_euler=delta.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat)
    o['geometry_origin']='V2 original architectural service member';o['foundation_revision']='architecture_v3'
    return o

def area(name,location,target,power,size,color=(1,1,1)):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);o.location=location;o.rotation_euler=(Vector(target)-Vector(location)).to_track_quat('-Z','Y').to_euler();return o

def build_shell(exterior=False,material_set=None):
    data=json.loads(LAYOUT.read_text());r=data['room'];w=r['width_m'];depth=r['depth_m'];h=r['inside_ceiling_m'];eh=r['outside_roof_m']
    mats=material_set or {}
    wall=mats.get('wall') or material('V2 shell neutral plaster',(.42,.42,.40),.82)
    floor=mats.get('floor') or material('V2 shell pale floor',(.53,.54,.53),.6)
    black=mats.get('metal') or material('V2 shell dark steel',(.018,.02,.021),.38,.65)
    white=mats.get('lamp') or material('V2 suspended fluorescent diffuser',(.95,.97,1),.35,emission=3)
    cladding=mats.get('cladding') or material('V2 exterior vertical metal',(.18,.17,.175),.67,.25)
    pavement=mats.get('pavement') or material('V2 sidewalk neutral concrete',(.38,.37,.36),.87)
    objects=[]
    def b(n,l,d,m,bevel=0):
        o=box(n,l,d,m,bevel);objects.append(o);return o
    b('V2 foundation floor',(0,depth/2,-.15),(w+.3,depth,.3),floor,.01)
    b('V2 back wall',(0,depth+.12,h/2),(w+.4,.24,h),wall,.012)
    b('V2 left wall',(-w/2-.12,depth/2,h/2),(.24,depth,h),wall,.012)
    b('V2 window sill wall',(w/2+.12,depth/2,.54),(.24,depth,1.08),wall,.012)
    b('V2 window head wall',(w/2+.12,depth/2,4.575),(.24,depth,.45),wall,.012)
    window_centers=[1.1,3.2,5.3,7.4,9.5];half=.84
    starts=[0]+[c+half for c in window_centers]
    ends=[c-half for c in window_centers]+[depth]
    for k,(a,z) in enumerate(zip(starts,ends)):
        if z>a:b('V2 solid wall between window bays '+str(k),(w/2+.12,(a+z)/2,2.72),(.24,z-a,3.28),wall,.012)
    glazing=material('V2 clean intact clear glass',(.83,.91,.95),.04)
    glazing.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value=1
    for k,y in enumerate(window_centers):
        b('V2 window clear glazing '+str(k),(w/2+.015,y,2.72),(.018,1.68,3.28),glazing)
        for yy in [y-half,y+half]:b('V2 window steel jamb',(w/2-.015,yy,2.72),(.09,.055,3.38),black,.005)
        for zz in [1.08,1.90,2.72,3.54,4.36]:b('V2 window steel transom',(w/2-.025,y,zz),(.10,1.73,.055),black,.004)
        b('V2 window steel central mullion',(w/2-.02,y,2.72),(.09,.04,3.28),black,.004)
    b('V2 continuous clean ceiling',(0,depth/2,h+.13),(w+.3,depth,.26),wall,.015)
    for y in [0,6,12,18]:
        b('V2 structural concrete beam',(0,y,h-.15),(w,.30,.30),wall,.014)
        for x in [-w/2+.14,w/2-.14]:b('V2 structural pilaster',(x,y,h/2),(.28,.30,h),wall,.012)
    for x in [-3.55,3.55]:
        objects.append(rod('V2 longitudinal black conduit',(x,0,4.40),(x,18,4.40),.026,black))
    for y in [1.0,7.0,13.0,17.0]:
        objects.append(rod('V2 cross black conduit',(-3.55,y,4.40),(3.55,y,4.40),.026,black))
    for y in [2.5,8.5,14.5]:
        for x in [-1.9,1.9]:
            b('V2 pendant housing',(x,y,4.08),(2.2,.16,.075),black,.012)
            for dy in [-.045,.045]:b('V2 pendant twin diffuser',(x,y+dy,4.038),(2.1,.048,.018),white,.006)
            for dx in [-.80,.80]:objects.append(rod('V2 thin pendant suspension',(x+dx,y,4.12),(x+dx,y,4.75),.007,black,8))
    # Front elevation preserves distinct shutter, pedestrian door and vertical
    # cladding. There is no unobserved clerestory window strip or crosswalk.
    if exterior:
        b('V2 exterior side cladding',(4.18,depth/2,(eh+4.8)/2),(.10,depth,eh-4.8),cladding)
        b('V2 exterior left cladding',(-4.18,depth/2,eh/2),(.10,depth,eh),cladding)
        b('V2 facade upper band',(0,-.15,5.48),(8.3,.20,1.24),cladding)
        for lo,hi in [(-4.15,-3.55),(.35,1.10),(2.20,4.15)]:b('V2 facade solid pier',((lo+hi)/2,-.15,2.45),(hi-lo,.20,4.90),cladding)
        b('V2 personnel door upper pier',(1.65,-.15,3.65),(1.10,.20,2.50),cladding)
        for x in [-4.0,.52,3.95]:b('V2 facade light concrete pilaster',(x,-.24,3.05),(.22,.30,6.1),wall,.01)
        b('V2 personnel door',(1.65,-.275,1.15),(1.06,.08,2.30),black,.015)
        for i in range(44):b('V2 facade shutter rib',(-1.60,-.30,.056+i*.108),(3.80,.06,.102),black,.006)
        for x in [-3.0+i*.24 for i in range(29)]:b('V2 fine facade standing seam',(x,-.26,5.48),(.014,.025,1.20),black)
        b('V2 exterior roof fascia',(0,depth/2,eh+.06),(8.6,depth+.45,.18),black,.01)
        b('V2 front sidewalk',(0,-1.25,-.08),(13,2.5,.16),pavement,.02)
        b('V2 side sidewalk',(5.0,8,-.08),(2,21,.16),pavement,.02)
        asphalt=material('V2 blockout asphalt',(.08,.085,.09),.95)
        b('V2 front road',(0,-7.5,-.13),(50,10,.1),asphalt)
        stripe=material('V2 road yellow marking',(.7,.53,.025),.8)
        for yy in [-6.2,-6.45]:b('V2 double yellow road marking',(0,yy,-.075),(50,.075,.008),stripe)
        b('V2 road curb',(0,-2.52,-.04),(13,.17,.20),pavement,.02)
    return {'objects':objects,'materials':{'wall':wall,'floor':floor,'metal':black,'lamp':white},'layout':data}

def set_camera(key):
    data=json.loads(LAYOUT.read_text());c=data['shots'][key]
    sc=bpy.context.scene;d=bpy.data.cameras.new('V2 measured camera '+key);o=bpy.data.objects.new(d.name,d);sc.collection.objects.link(o);sc.camera=o
    o.location=c['position_m'];yaw,pitch,roll=c['yaw_pitch_roll_radians']
    direction=Vector(c['target_m'])-o.location
    o.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    if abs(roll)>1e-10:o.rotation_euler=(o.rotation_euler.to_matrix().to_4x4()@Matrix.Rotation(-roll,4,'Z')).to_euler()
    d.sensor_fit='VERTICAL';d.sensor_height=36;d.lens=c['lens_mm'];d.clip_start=.05;d.clip_end=200
    return o
