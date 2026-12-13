"""S17/S18 fixed lookout and continuous camera return, R12 candidate.

The source moves back before a phone rises. R07 reused S05's static low
camera, then zoomed the background when the phone appeared. Here a rigid,
constant-lens camera is fitted jointly to car lamps and distant roof motion.
The existing licensed assets/materials and native skyline are reused at a
physically lower city elevation. All context is fixed in world space.
No reference pixels are used. Native images and real-speed QA remain gates.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

REVISION='V01_R12_PHOTO_RETURN_SHARED_WORLD_CANDIDATE'
STATUS='CANDIDATE_PENDING_NATIVE_F343_F354_F356_F360_AND_CONTINUOUS_335_392'
LENS_MM=41.
CAPTURE_LENS_MM=61.5
# F343 and F354 measurements use native1080x1920 source review; depth and
# world units follow the locked E46, with finite landmark uncertainty.
POSE_343=(3.0196215881744797,-8.796077703631536,1.3498045417487359,
          1.9236863304041762,-.10041796187901249,.00204720982869594)
POSE_354=(3.2363488004046577,-9.449960913500634,1.288857845240127,
          1.9207292627670138,-.08456014859077032,.0033604000070825805)
TOWER_LAYOUT=(
    ((-234.54,625.,0.),(-234.54,625.,-45.),(.84,.84,1.)),
    ((-208.86,625.,0.),(-208.86,625.,-45.),(.80,.80,1.)),
    ((-179.31,625.,0.),(-191.0,625.,-45.),(.84,.84,92./78.97)),
    ((-147.19,625.,0.),(-166.0,625.,-45.),(.90,.90,106.3/103.28)),
    ((-288.33,625.,0.),(-284.33,625.,-45.),(.94,.94,1.)),
)

def _add(a,b):return tuple(x+y for x,y in zip(a,b))
def _sub(a,b):return tuple(x-y for x,y in zip(a,b))
def _mul(a,s):return tuple(x*s for x in a)
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def _unit(a):return _mul(a,1/math.sqrt(_dot(a,a)))

def camera_pose(frame):
    # Adjacent motion is extended only under the opening fade; the final
    # camera holds when the phone enters, preserving the background scale.
    f=max(335.,min(357.,float(frame)));u=(f-343.)/11.
    values=tuple(a+(b-a)*u for a,b in zip(POSE_343,POSE_354))
    x,y,z,heading,pitch,roll=values
    forward=(math.cos(pitch)*math.cos(heading),math.cos(pitch)*math.sin(heading),math.sin(pitch))
    return {'location':(x,y,z),'target':_add((x,y,z),_mul(forward,8.)),
            'lens':LENS_MM,'roll':roll,'shift_y':0.,'steer':.25,
            'capture_lens':CAPTURE_LENS_MM,'status':STATUS}

def basis(frame=343):
    pose=camera_pose(frame);o=pose['location'];f=_unit(_sub(pose['target'],o))
    r=_unit(_cross(f,(0,0,1)));u=_cross(r,f);a=pose['roll']
    return o,_add(_mul(r,math.cos(a)),_mul(u,math.sin(a))),_add(_mul(u,math.cos(a)),_mul(r,-math.sin(a))),f

def project(point,frame=343):
    o,r,u,f=basis(frame);d=_sub(point,o);z=_dot(d,f);q=1920*LENS_MM/36
    if z<=0:raise ValueError('S17 context point lies behind camera')
    return (540+q*_dot(d,r)/z,960-q*_dot(d,u)/z)

def ray(pixel,frame=343):
    o,r,u,f=basis(frame);q=1920*LENS_MM/36
    return o,_add(f,_add(_mul(r,(pixel[0]-540)/q),_mul(u,(960-pixel[1])/q)))

def ground_point(pixel,z=0.,frame=343):
    o,d=ray(pixel,frame);t=(z-o[2])/d[2]
    if t<=0:raise ValueError('S17 ground observation has no forward floor intersection')
    return _add(o,_mul(d,t))

def _local(x,depth,z):
    o,_,_,f=basis();forward=_unit((f[0],f[1],0));right=(forward[1],-forward[0],0.)
    return (o[0]+right[0]*x+forward[0]*depth,o[1]+right[1]*x+forward[1]*depth,z)

def horizontal_depth(point):
    o,_,_,f=basis();forward=_unit((f[0],f[1],0))
    return _dot(_sub(point,o),forward)

def terrain_height(depth):
    """Physical surface used by foliage roots, in the fixed F343 world basis."""
    if depth<18.:return 0.
    if depth<25.:return -.25
    if depth<=28.4:return -.14
    levels=((28.4,-.30),(70.,-3.8),(150.,-12.),(350.,-31.),(760.,-45.))
    for (a,za),(b,zb) in zip(levels,levels[1:]):
        if depth<=b:return za+(zb-za)*(depth-a)/(b-a)
    return levels[-1][1]

def terrace_mark(a,b):
    """Clip painted bay ends before the curb; paint cannot bridge a street."""
    depth_a,depth_b=horizontal_depth(a),horizontal_depth(b);limit=17.82
    if min(depth_a,depth_b)>limit:return None
    if depth_a>limit:
        a=_add(b,_mul(_sub(a,b),(limit-depth_b)/(depth_a-depth_b)))
    elif depth_b>limit:
        b=_add(a,_mul(_sub(b,a),(limit-depth_a)/(depth_b-depth_a)))
    return a,b

def _box(C,name,x,depth,z,size,material,bevel=0.):
    _,_,_,f=basis();forward=_unit((f[0],f[1],0));right=(forward[1],-forward[0],0.)
    return C.box('S17 return '+name,_local(x,depth,z),size,material,bevel,rotation=math.atan2(right[1],right[0]))

def _strip(C,name,a,b,width,material):
    delta=_sub(b,a);centre=_mul(_add(a,b),.5)
    return C.box('S17 return '+name,centre,(math.hypot(delta[0],delta[1]),width,.006),material,.001,
                 rotation=math.atan2(delta[1],delta[0]))

def build_photo_return_context(frame,cam):
    import bpy
    from mathutils import Matrix,Vector
    from . import common as C
    if not 335<=frame<=392:raise ValueError('Photo return is scoped to S17/S18')
    before=set(bpy.data.objects);moved=[];hidden=[]
    for ob in list(bpy.context.scene.objects):
        if 'v01_skyline_building_id' in ob:
            original,target,scale=TOWER_LAYOUT[int(ob['v01_skyline_building_id'])]
            transform=Matrix.Translation(target)@Matrix.Diagonal((*scale,1.))@Matrix.Translation(tuple(-x for x in original))
            ob.matrix_world=transform@ob.matrix_world;moved.append(ob.name)
        elif ob.name.startswith('Distant lower city'):
            ob.matrix_world=Matrix.Translation((0,0,-45))@ob.matrix_world;moved.append(ob.name)
        elif ob.parent is None and ob.get('asset_id')=='office-tower':
            ob.location.z-=45;moved.append(ob.name)
        if ob.name.startswith(('Yellow parking','Fence post','Fence rail')) or ob.get('asset_id') in ('plane-tree','nature-palm-kit','utility-pole','roadside-motel'):
            ob.hide_render=True;hidden.append(ob.name)
    ground=bpy.data.objects.get('V01 continuous paved ground')
    if ground is None or not ground.data.materials:raise RuntimeError('Photo return requires existing lookout ground')
    material=ground.data.materials[0];ground.hide_render=True;hidden.append(ground.name)
    _box(C,'finite parking terrace',0.,-21.,-.08,(110.,78.,.16),material)
    road=C.mat('S17 lower cross-street asphalt',(.056,.049,.038),.84)
    curb=C.mat('S17 old warm concrete curbs',(.40,.33,.22),.90)
    _box(C,'visible lower street',0.,21.5,-.33,(110.,7.,.16),road)
    _box(C,'parking terrace curb',0.,17.94,.055,(110.,.18,.11),curb,.012)
    _box(C,'far sidewalk',0.,26.7,-.22,(110.,3.4,.16),curb)
    # Continuous, real descending terrain between the terrace and lower city.
    vertices=[];faces=[]
    levels=((28.4,-.30),(70.,-3.8),(150.,-12.),(350.,-31.),(760.,-45.))
    for a,b in zip(levels,levels[1:]):
        i=len(vertices);vertices.extend([_local(x,d,z) for x,d,z in [(-300,a[0],a[1]),(300,a[0],a[1]),(300,b[0],b[1]),(-300,b[0],b[1])]])
        faces.append((i,i+1,i+2,i+3))
    mesh=bpy.data.meshes.new('S17 descending city terrain mesh');mesh.from_pydata(vertices,[],faces);mesh.materials.append(material);mesh.update()
    terrain=bpy.data.objects.new('S17 return descending lower city ground',mesh);bpy.context.scene.collection.objects.link(terrain)
    iron=C.mat('S17 distant perimeter iron',(.085,.075,.060),.76,.22)
    for x in range(-35,36,2):C.rod('S17 return distant fence post',_local(x,70,-3.8),_local(x,70,-2.7),.026,iron,8)
    for z in (-3.45,-2.7):C.rod('S17 return distant fence rail',_local(-35,70,z),_local(35,70,z),.025,iron,8)
    yellow=bpy.data.materials.get('Worn yellow parking paint') or C.mat('S17 worn yellow paint',(.57,.35,.055),.9)
    _strip(C,'near right cropped parking mark',ground_point((956,1370),.004),ground_point((1110,1423),.004),.09,yellow)
    for pixels in [((865,904),(1010,947)),((948,895),(1090,934)),((1025,882),(1165,919))]:
        endpoints=terrace_mark(ground_point(pixels[0],.004),ground_point(pixels[1],.004))
        if endpoints:_strip(C,'far parking bay',*endpoints,.065,yellow)
    # Reuse the CC0 crown/trunk geometry; no foliage card is fabricated.
    palm_position=ground_point((1070,871),-.14)
    # PWA is crown-centred: its native trunk footprint sits about0.84m
    # toward the street. Place the complete trunk on the physical sidewalk.
    # This small depth inference takes precedence over a five-pixel base fit.
    camera_origin=basis()[0];factor=26./horizontal_depth(palm_position)
    palm_position=(camera_origin[0]+(palm_position[0]-camera_origin[0])*factor,
                   camera_origin[1]+(palm_position[1]-camera_origin[1])*factor,-.14)
    palm=C.palm(palm_position,12.2,.35,'PWA')
    palm['scope']='S17_S18_FIXED_WORLD';palm['observed_base_pixel_F343']=(1070,871)
    foliage_roots=[]
    for px,depth,height in [(325,17.2,2.4),(1065,29.,6.5)]:
        o,d=ray((px,960));f=basis()[3];horizontal_forward=_unit((f[0],f[1],0.))
        p=_add(o,_mul(d,depth/_dot(d,horizontal_forward)))
        p=(p[0],p[1],terrain_height(depth));foliage_roots.append(p)
        root,objects=C.import_asset('plane-tree',p,height=height,yaw=.4,name='S17 return observed foliage')
        for ob in [root]+objects:ob.hide_render=False
        C.foliage_materials(objects)
    # Put solar camera branch, physical SUN and visible solar mesh on one
    # fixed measured direction. Do not drag a light with the moving camera.
    _,solar_ray=ray((42,610));sun_direction=Vector(_unit(solar_ray))
    sun=bpy.data.objects.get('Directional sunlight');disc=bpy.data.objects.get('Low warm sun disc')
    if sun:sun.rotation_euler=(-sun_direction).to_track_quat('-Z','Y').to_euler()
    if disc:disc.location=sun_direction*750
    nodes=bpy.context.scene.world.node_tree.nodes
    old_direction=Vector((-449,600,92)).normalized();updated=[]
    for node in nodes:
        if node.bl_idname=='ShaderNodeTexSky' and node.sky_type=='NISHITA':
            node.sun_elevation=math.asin(sun_direction.z)
            # Blender4.3.2 RNA is rotated90deg and clockwise from XY azimuth.
            node.sun_rotation=(math.pi/2-math.atan2(sun_direction.y,sun_direction.x))%math.tau
            updated.append(node.name)
        if node.bl_idname=='ShaderNodeVectorMath' and node.operation=='DOT_PRODUCT':
            value=Vector(node.inputs[1].default_value)
            if (value-old_direction).length<1.e-5:
                node.inputs[1].default_value=sun_direction;updated.append(node.name)
        if node.bl_idname=='ShaderNodeMixRGB' and node.blend_type=='ADD':
            color=tuple(node.inputs[2].default_value)
            if max(abs(a-b) for a,b in zip(color,(7.,3.,.8,1.)))<1.e-5:
                node.inputs[2].default_value=(4.8,3.8,2.4,1.);updated.append(node.name)
    result={'revision':REVISION,'status':STATUS,'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'camera':camera_pose(frame),'camera_fit_frames':[343,354],
            'city_base_z_m':-45.,'native_tower_layout':TOWER_LAYOUT,
            'reused_native_skyline_objects':moved,'hidden_generic_context':hidden,
            'new_object_count':len(set(bpy.data.objects)-before),
            'palm_base_world_m':list(palm_position),'sun_direction_world':list(sun_direction),
            'context_ground_contacts':{'palm_depth_m':horizontal_depth(palm_position),
                'palm_base_surface_gap_m':palm_position[2]-terrain_height(horizontal_depth(palm_position)),
                'palm_base_projected_pixel_F343':project(palm_position),
                'native_palm_trunk_depth_extent_m':[25.1633524,26.1765564],
                'foliage_roots_world_m':foliage_roots,'parking_paint_max_depth_m':17.82,
                'audit_revision':'R12 independent audit: all roots grounded, paint clipped before curb'},
            'updated_camera_sky_nodes':updated,'reference_pixels_used':False,
            'fixed_world_for_entire_range':True,'ground_top_under_vehicle_m':0.,
            'known_limits':['Tower architecture and foliage still require native comparison','Camera fit is not a visual similarity score',
                            'Right front wheel steering is an observed tread-facing inference, not recovered author rig data',
                            'Phone capture uses a distinct optical field of view, pending same-frame image QA']}
    bpy.context.scene['photo_return_refinement_manifest']=json.dumps(result)
    return result
