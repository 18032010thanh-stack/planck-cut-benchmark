"""R09-backed S01/S02 fixed-world context correction, without a camera refit.

Call after the existing shot context/surface/atmosphere helpers. The native
R09 camera, rigid car, wheels, near support surfaces and every light remain
untouched. Only named opening context meshes are replaced or refined. All
geometry in each cut is built once from fixed world coordinates, independent
of the requested frame. No reference pixels are used in a Blender material.

This is one bounded candidate. Native F0/F14/F15/F35 and continuous0..35 are
required before accepting the skyline, shrub parallax or parking contact.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from pathlib import Path

REVISION = 'V01_OPENING_CONTEXT_R10_R01'
PREFIX = 'V01 OPENING CONTEXT '
STATUS = 'CANDIDATE_PENDING_NATIVE_0_14_15_35_AND_CONTINUOUS_MOTION'
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
PARKING_END = ((.44674757687040795,1.8738814269829909,-.008),
               (-1.9346200065630754,3.580922267903960,-.008))
S02_LOWER_GROUND = ((38.,-.7),(60.,-3.1),(90.,-7.4),(130.,-12.6),
                    (180.,-19.1),(220.,-21.8),(285.,-24.),(360.,-27.))
S01_TOWERS = (
    ('stepped narrow tower',0,(804,274),455.,111.,-25.,'stepped'),
    ('tall vertical slab',0,(940,278),460.,133.,-25.,'vertical'),
    ('right cropped slab',0,(1100,374),480.,189.,-25.,'vertical'),
    ('lower beige infill',0,(680,588),420.,105.,-25.,'weathered'),
)
S01_LOW = (
    ('left hotel',0,(111,685),210.,140.,-19.2,'hotel'),
    ('stepped hotel',0,(302,668),235.,188.,-20.65,'low_steps'),
    ('low infill A',0,(427,696),250.,65.,-21.5,'weathered'),
    ('low infill B',0,(466,685),270.,47.,-22.6,'hotel'),
    ('middle low shoulder',0,(746,686),430.,105.,-25.,'weathered'),
    ('left reveal striped block',14,(80,643),210.,88.,-17.4,'vertical'),
    ('left reveal horizontal block',14,(349,669),230.,153.,-19.,'hotel'),
    ('left reveal street block',14,(65,720),100.,270.,-9.8,'weathered'),
)


def _add(a,b): return tuple(x+y for x,y in zip(a,b))
def _sub(a,b): return tuple(x-y for x,y in zip(a,b))
def _mul(a,s): return tuple(x*s for x in a)
def _dot(a,b): return sum(x*y for x,y in zip(a,b))
def _cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def _unit(a): return _mul(a,1./math.sqrt(_dot(a,a)))


def camera_state(frame):
    """Read the locked production recipes; never assign a transform."""
    if frame <= 14:
        from .opening_tracking_motion import opening_motion_state
        p=opening_motion_state(frame)
        return {'location':p['camera_location'],'target':p['target'],'lens':p['lens']}
    from .location_rear_lookout import camera_pose
    return camera_pose(frame)


def basis(frame):
    p=camera_state(frame);o=p['location'];f=_unit(_sub(p['target'],o))
    r=_unit(_cross(f,(0.,0.,1.)));u=_cross(r,f);h=_unit((f[0],f[1],0.))
    return o,r,u,f,h


def project(point,frame):
    o,r,u,f,_=basis(frame);d=_sub(point,o);z=_dot(d,f)
    if z<=0: raise ValueError('Opening context proof point is behind camera')
    q=1920.*camera_state(frame)['lens']/36.
    return (540.+q*_dot(d,r)/z,960.-q*_dot(d,u)/z)


def ray_at_depth(pixel,distance,frame):
    o,r,u,f,h=basis(frame);q=1920.*camera_state(frame)['lens']/36.
    ray=_add(f,_add(_mul(r,(pixel[0]-540.)/q),_mul(u,(960.-pixel[1])/q)))
    return _add(o,_mul(ray,distance/_dot(ray,h)))


def ground_ray(pixel,frame,z=-.008):
    o,r,u,f,_=basis(frame);q=1920.*camera_state(frame)['lens']/36.
    ray=_add(f,_add(_mul(r,(pixel[0]-540.)/q),_mul(u,(960.-pixel[1])/q)))
    t=(z-o[2])/ray[2]
    if t<=0: raise ValueError('Observed floor point has no forward intersection')
    return _add(o,_mul(ray,t))


def local(x,d,z,shot):
    o,r,_,_,h=basis(0 if shot==1 else 28)
    return (o[0]+r[0]*x+h[0]*d,o[1]+r[1]*x+h[1]*d,z)


def local_xy(point,shot):
    o,r,_,_,h=basis(0 if shot==1 else 28);v=_sub(point,o)
    return _dot(v,r),_dot(v,h)


def s01_ground(distance):
    levels=((9.,0.),(16.,-.90),(28.,-2.1),(52.,-5.1),(88.,-8.7),(155.,-16.),(310.,-25.),(540.,-25.))
    if distance<=9: return 0.
    for (a,x),(b,y) in zip(levels,levels[1:]):
        if distance<=b: return x+(y-x)*(distance-a)/(b-a)
    return -25.


def s02_lower_ground(distance):
    if distance<=S02_LOWER_GROUND[0][0]:return S02_LOWER_GROUND[0][1]
    for (a,x),(b,y)in zip(S02_LOWER_GROUND,S02_LOWER_GROUND[1:]):
        if distance<=b:return x+(y-x)*(distance-a)/(b-a)
    return S02_LOWER_GROUND[-1][1]


def refined_hill_z(x,d,z):
    if x<=5.6 or d>=520. or d<74.9:return z
    side=max(0.,min(1.,(x-5.6)/13.4));side=side*side*(3.-2.*side)
    fall=max(0.,min(1.,(520.-d)/160.));fall=fall*fall*(3.-2.*fall)
    wanted=min(z,s02_lower_ground(d))
    return z+(wanted-z)*side*fall


class Mesh:
    """Small batched native closed solids and physically positioned surfaces."""
    def __init__(self,name,materials,shot):
        self.name=PREFIX+name;self.materials=materials;self.shot=shot;self.v=[];self.f=[];self.mi=[]
    def face(self,points,material):
        n=len(self.v);self.v.extend(points);self.f.append(tuple(range(n,n+len(points))));self.mi.append(material)
    def box(self,center,size,material,right=None,forward=None):
        if right is None: _,right,_,_,forward=basis(0 if self.shot==1 else 28)
        a,b,c=(s/2 for s in size);n=len(self.v)
        for i,j,k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
            self.v.append(_add(center,_add(_mul(right,i*a),_add(_mul(forward,j*b),(0.,0.,k*c)))))
        for ids in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            self.f.append(tuple(n+i for i in ids));self.mi.append(material)
    def rod(self,a,b,radius,material,sides=7):
        axis=_unit(_sub(b,a));guide=(0.,0.,1.) if abs(axis[2])<.9 else (1.,0.,0.)
        r=_unit(_cross(axis,guide));u=_cross(axis,r);n=len(self.v)
        for p in (a,b):
            for i in range(sides): self.v.append(_add(p,_add(_mul(r,radius*math.cos(2*math.pi*i/sides)),_mul(u,radius*math.sin(2*math.pi*i/sides)))))
        self.f.append(tuple(n+i for i in reversed(range(sides))));self.mi.append(material)
        self.f.append(tuple(n+sides+i for i in range(sides)));self.mi.append(material)
        for i in range(sides): self.f.append((n+i,n+(i+1)%sides,n+sides+(i+1)%sides,n+sides+i));self.mi.append(material)
    def finish(self):
        import bpy
        data=bpy.data.meshes.new(self.name+' mesh');data.from_pydata(self.v,[],self.f);data.update()
        for material in self.materials:data.materials.append(material)
        for poly,index in zip(data.polygons,self.mi):poly.material_index=index
        ob=bpy.data.objects.new(self.name,data);bpy.context.scene.collection.objects.link(ob)
        ob['opening_context_scope']='S%02d_ONLY'%self.shot;ob['fixed_world_geometry']=True
        ob['reference_pixels_used']=False;ob['candidate_revision']=REVISION
        return ob


def _material(C,name,color,rough=.88,noise=0.,scale=.4):
    mat=C.mat(PREFIX+name,color,rough)
    if noise:
        n,l=mat.node_tree.nodes,mat.node_tree.links;p=n.get('Principled BSDF')
        geo=n.new('ShaderNodeNewGeometry');tex=n.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value=scale;tex.inputs['Detail'].default_value=3.1
        l.new(geo.outputs['Position'],tex.inputs['Vector'])
        ramp=n.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color=tuple(c*(1-noise) for c in color[:3])+(1.,)
        ramp.color_ramp.elements[1].color=tuple(c*(1+noise) for c in color[:3])+(1.,)
        l.new(tex.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs['Color'],p.inputs['Base Color'])
    return mat


def _palette(C):
    return [_material(C,'weathered warm concrete',(.19,.148,.092),noise=.30),
            _material(C,'dark brown facade',(.058,.039,.021),noise=.38),
            _material(C,'beige old plaster',(.26,.207,.13),noise=.35),
            _material(C,'dark warm windows',(.043,.036,.025),.58,noise=.40),
            _material(C,'muted reflective windows',(.082,.077,.057),.48,noise=.42),
            _material(C,'dusty window glow',(.14,.119,.077),.68,noise=.35),
            _material(C,'construction green net',(.046,.070,.036),noise=.45,scale=.70),
            _material(C,'construction ochre wrap',(.16,.086,.024),noise=.40),
            _material(C,'thin weathered steel',(.085,.061,.033),.75),
            _material(C,'low roof weathering',(.105,.080,.047),noise=.30)]


def _building(mesh,entry):
    name,anchor,pixel,distance,width_px,base_z,style=entry
    top=ray_at_depth(pixel,distance,anchor);_,r,_,_,h=basis(anchor)
    base_z=min(base_z,s01_ground(local_xy(top,1)[1])-.025)
    width=_dot(_sub(ray_at_depth((pixel[0]+width_px/2,pixel[1]),distance,anchor),
                    ray_at_depth((pixel[0]-width_px/2,pixel[1]),distance,anchor)),r)
    depth=width*(.64 if style!='vertical' else .58);height=top[2]-base_z
    if min(width,depth,height)<=0:raise RuntimeError('Invalid observed opening building')
    base=(top[0],top[1],base_z);body=1 if style in ('vertical','stepped') else 2
    tiers=[(0.,1.,1.)]
    if style=='stepped':tiers=[(0,.70,1.),(.70,.86,.88),(.86,.96,.67),(.96,1.,.48)]
    if style=='low_steps':tiers=[(0,.75,1.),(.75,.90,.87),(.90,1.,.62)]
    for low,high,factor in tiers:
        w,dep=width*factor,depth*factor;z0,z1=base_z+height*low,base_z+height*high
        mesh.box((base[0],base[1],(z0+z1)/2),(w,dep,z1-z0),body,r,h)
        # Four real faces with wall returns; no backplate or camera-facing card.
        for face in range(4):
            tangent=r if face<2 else h;outward=_mul(h,(-1 if face==0 else 1)) if face<2 else _mul(r,(-1 if face==2 else 1))
            extent=w if face<2 else dep;offset=dep/2 if face<2 else w/2
            face_center=_add(base,_mul(outward,offset+.035))
            columns=max(2,round(extent/(4.7 if style=='vertical' else 2.7)))
            if style=='vertical':
                for col in range(columns+1):
                    p=_add(face_center,_mul(tangent,-extent/2+extent*col/columns))
                    mesh.rod((p[0],p[1],z0+.15),(p[0],p[1],z1-.15),.095,0,4)
            pitch=3.1 if style!='hotel' else 3.55
            for row in range(math.floor(z0/pitch),math.ceil(z1/pitch)):
                bottom=max(z0+.32,row*pitch+.62);upper=min(z1-.38,bottom+(1.75 if style=='vertical' else 1.50))
                if upper-bottom<.5:continue
                for col in range(columns):
                    # Older low blocks have sparse separate openings rather
                    # than a bright, continuous office-window lattice.
                    if style=='weathered' and (row+col*3+face)%6==0:continue
                    centre=-extent/2+extent*(col+.5)/columns
                    winw=extent/columns*(.70 if style=='vertical' else .51)
                    a=_add(face_center,_mul(tangent,centre-winw/2));b=_add(face_center,_mul(tangent,centre+winw/2))
                    shade=3+(1 if (row*17+col*7+face*11)%11 in (0,3,5) else 0)
                    if (row*13+col*5+face)%29==1:shade=5
                    mesh.face([(a[0],a[1],bottom),(b[0],b[1],bottom),(b[0],b[1],upper),(a[0],a[1],upper)],shade)
        mesh.box((base[0],base[1],z1+.04),(w+.14,dep+.14,.15),9,r,h)
    if style in ('hotel','low_steps'):
        roof=_add(top,_mul(r,-width*.12));mesh.box(_add(roof,(0.,0.,.45)),(width*.46,depth*.38,.90),2,r,h)
        for x in (-.24,0.,.24):
            a=_add(roof,_mul(r,width*x));mesh.rod(_add(a,(0.,0.,.9)),_add(a,(0.,0.,3.1)),.04,8,6)
    return {'name':name,'anchor_frame':anchor,'reference_top_px':pixel,'fixed_top_world_m':top,
            'numeric_top_px':project(top,anchor),'base_z_m':base_z,'width_m':width,'depth_m':depth,
            'height_m':height,'style':style,'inferred_depth_and_unseen_returns':True}


def _construction(mesh):
    # The source's upper/middle skin is mostly opaque. Open bands are narrow,
    # asymmetric, and occupy much less facade than the previous empty skeleton.
    top=ray_at_depth((551,406),450.,0);_,r,_,_,h=basis(0)
    width=450.*144./(1920.*44./36.);dep=width*.72;base_z=-25.;height=top[2]-base_z
    base=(top[0],top[1],base_z)
    for z in range(-25,int(top[2])+1,3):
        mesh.box((base[0],base[1],float(z)),(width,dep,.34),0,r,h)
    for x in (-.45,-.15,.15,.45):
        for y in (-.45,.45):
            pos=_add(base,_add(_mul(r,width*x),_mul(h,dep*y)))
            mesh.box(_add(pos,(0,0,height/2)),(.44,.44,height),0,r,h)
    # Full wrap with few exposed floors; top small setback and green net panels.
    wraps=[(0.,.20,.94,1),(.30,.50,.96,1),(.63,.955,1.,1)]
    for a,b,factor,mat in wraps:
        z0=base_z+height*a;z1=base_z+height*b
        mesh.box((base[0],base[1],(z0+z1)/2),(width*factor,dep*.98,z1-z0),mat,r,h)
    for x,a,b,fw in [(-.24,.72,.91,.28),(.10,.46,.71,.25),(-.09,.23,.34,.20)]:
        center=_add(base,_add(_mul(r,width*x),_mul(h,-dep*.501)))
        mesh.box((center[0],center[1],base_z+height*(a+b)/2),(width*fw,.10,height*(b-a)),6,r,h)
    mesh.box(_add(top,_mul(r,width*.23)),(width*.51,dep*.92,height*.035),7,r,h)
    mast=_add(top,_mul(r,.03*width));mesh.rod(mast,_add(mast,(0,0,height*.12)),.10,8,6)
    # Thin ochre hoist rails and small braces, not a repeated open stair tower.
    for x in (-.015,.025):
        p=_add(base,_add(_mul(r,width*x),_mul(h,-dep*.52)))
        mesh.rod(_add(p,(0,0,height*.25)),_add(p,(0,0,height*.97)),.075,7,6)
    return {'reference_top_px':[551,406],'anchor_frame':0,'top_world_m':top,
            'wrap_intervals_fraction':wraps,'old_error':'Unobserved large open scaffold gaps',
            'remaining_uncertainty':'Exact net weave and construction microdetail remain native approximations.'}


def _brush(C,name,top_pixel,frame,distance,width_m,base_z,seed,shot):
    """Observed fine twig foliage, authored as native stems and individual leaves.

    The vetted plane-tree is retained in S02. Its broad crown cannot supply the
    near S01 upright twig silhouette, so that particular shrub is self-built.
    """
    top=ray_at_depth(top_pixel,distance,frame);height=top[2]-base_z
    if height<=0:raise RuntimeError('Observed shrub has no grounded positive height')
    materials=[_material(C,name+' twigs',(.095,.066,.030)),
        _material(C,name+' olive leaves',(.075,.095,.024),.85),
        _material(C,name+' dry olive leaves',(.12,.105,.032),.88),
        _material(C,name+' dark leaves',(.038,.052,.015),.88)]
    mesh=Mesh(name,materials,shot);rng=random.Random(seed)
    _,right,_,_,forward=basis(frame);base=(top[0],top[1],base_z)
    for stem in range(29):
        xx=rng.uniform(-width_m*.43,width_m*.43);dd=rng.uniform(-width_m*.24,width_m*.24)
        start=_add(base,_add(_mul(right,xx*.4),_mul(forward,dd*.5)))
        if shot==1:start=(start[0],start[1],s01_ground(local_xy(start,1)[1])-.015)
        stem_height=height*rng.uniform(.58,1.0)
        end=_add(base,_add(_mul(right,xx),_add(_mul(forward,dd),(0.,0.,stem_height))))
        mid=tuple(a+(b-a)*.48 for a,b in zip(start,end));mid=_add(mid,_mul(right,rng.uniform(-.09,.09)))
        mesh.rod(start,mid,.010,0,6);mesh.rod(mid,end,.005,0,5)
        for branch in range(5):
            t=.26+branch*.13;point=tuple(a+(b-a)*t for a,b in zip(start,end))
            side=-1 if (branch+stem)%2 else 1
            branch_end=_add(point,_add(_mul(right,side*rng.uniform(.06,.19)),_add(_mul(forward,rng.uniform(-.09,.09)),(0.,0.,.12))))
            mesh.rod(point,branch_end,.0028,0,5)
            for leaf in range(3):
                q=.35+leaf*.30;centre=tuple(a+(b-a)*q for a,b in zip(point,branch_end))
                length=rng.uniform(.055,.105);az=rng.uniform(-math.pi,math.pi)
                long=_unit((math.cos(az)*.75,math.sin(az)*.75,rng.uniform(.2,.8)))
                side_axis=_unit(_cross(long,(0.,0.,1.)));wide=length*rng.uniform(.22,.35)
                a=_add(centre,_mul(long,-length/2));b=_add(centre,_mul(long,length/2))
                midleaf=_add(centre,(0.,0.,.006))
                mesh.face([a,_add(centre,_mul(side_axis,wide)),b,midleaf],1+(stem+branch+leaf)%3)
                mesh.face([a,midleaf,b,_add(centre,_mul(side_axis,-wide))],1+(stem+branch+leaf)%3)
    ob=mesh.finish()
    return {'object_id':ob.name,'ground_z':base_z,'height_m':height,'width_m':width_m,
            'top_world_m':top,'fixed_anchor_frame':frame,'reference_top_px':top_pixel,
            'geometry_source':'Native bounded twig shrub; broad plane-tree asset silhouette unsuitable for this near shrub',
            'seed':seed,'frame_independent':True}


def _billboard(C,mesh):
    top=ray_at_depth((265,700),75.,14);_,r,_,_,h=basis(14)
    width=6.70;height=3.18;d=local_xy(top,1)[1];floor=s01_ground(d)
    center=_add(top,(0.,0.,-height/2))
    mesh.box(center,(width,.24,height),8,r,h)
    # Native backing, text and simple printed color fields. The photographic
    # actor artwork is explicitly unresolved, never sourced from the video.
    red=_material(C,'observed billboard muted red',(.19,.028,.014),.91,noise=.4,scale=2.)
    cream=_material(C,'observed billboard print cream',(.50,.38,.23),.92)
    face=Mesh('S01 left billboard print',[red,cream],1)
    face_center=_add(center,_mul(h,-.132));face.box(face_center,(width-.20,.01,height-.16),0,r,h)
    for xx in (-width*.28,width*.28):
        a=_add(center,_mul(r,xx));mesh.rod((a[0],a[1],floor),(a[0],a[1],center[2]-height*.48),.07,0,7)
    from mathutils import Matrix
    rot=Matrix(((r[0],0.,-h[0]),(r[1],0.,-h[1]),(0.,1.,0.))).to_quaternion()
    for label,value,z,size in [('title','JACK\nHOWITZER',.44,.73),('small','JACK HOWITZER IS JACK HOWITZER IN',1.36,.14)]:
        pos=_add(face_center,_add(_mul(r,-.55),_add(_mul(h,-.018),(0.,0.,z))))
        ob=C.text3d(PREFIX+'S01 billboard '+label,value,pos,size,cream)
        ob.rotation_mode='QUATERNION';ob.rotation_quaternion=rot
    face.finish()
    return {'fixed_top_world_m':top,'reference_top_px':[265,700],'anchor_frame':14,
            'width_m':width,'height_m':height,'support_ground_z':floor,
            'printed_art_status':'Only observed wording/frame/color layout is native; photographic figure remains unresolved.'}


def _s01(C,bpy):
    hidden=[]
    architecture_prefix=('S01 context stepped tower','S01 context tall rounded slab',
        'S01 context right cropped tower','S01 context lower beige infill','S01 context construction',
        'S01 context lower city','S01 context rooftop narrow sign support',
        'S01 context street rail upright','S01 context street horizontal rail')
    for ob in bpy.context.scene.objects:
        if ob.name.startswith(architecture_prefix):ob.hide_render=True;hidden.append(ob.name)
    mesh=Mesh('S01 differentiated native city',_palette(C),1)
    buildings=[_building(mesh,entry)for entry in S01_TOWERS+S01_LOW]
    construction=_construction(mesh)
    rails=[]
    for distance,xmin,xmax,height,spacing in [(15.,-25.,16.,.84,2.0),(31.,-42.,30.,1.08,2.9),(66.,-60.,40.,1.05,4.0)]:
        floor=s01_ground(distance)
        for i in range(int((xmax-xmin)/spacing)+1):
            x=xmin+i*spacing;mesh.rod(local(x,distance,floor,1),local(x,distance,floor+height,1),.018,8,6)
        for z in (floor+.25,floor+height):mesh.rod(local(xmin,distance,z,1),local(xmax,distance,z,1),.014,8,6)
        rails.append({'distance_m':distance,'base_z':floor,'height_m':height,'world_anchor_top_px':project(local(0,distance,floor+height,1),0)})
    # Actual lower street utility posts and kerb-like roadside strips.
    for x,d,height in [(-14.,29.,3.6),(-6.,30.,3.8),(-30.,66.,6.5),(-43.,67.,6.0)]:
        floor=s01_ground(d);mesh.rod(local(x,d,floor,1),local(x,d,floor+height,1),.055,8,7)
    billboard=_billboard(C,mesh);ob=mesh.finish()
    shrub_top=ray_at_depth((130,610),12.,7);floor=s01_ground(local_xy(shrub_top,1)[1])
    shrub=_brush(C,'S01 observed upright roadside shrub',(130,610),7,12.,1.65,floor,1107,1)
    return {'hidden_old_objects':hidden,'new_city_object':ob.name,'buildings':buildings,
            'construction':construction,'rail_layers':rails,'shrub':shrub,'billboard':billboard,
            'existing_descending_ground_preserved':True,
            'remaining_uncertainties':['Photographic billboard figure/detail unresolved; no false completed advertising-art claim.',
              'Exact far-window reflections, faded rooftop wording and unseen building depths are inferred.',
              'Current native sky, physical lighting and ground-material differences are outside this correction.']}


def _component_filter(ob,predicate):
    """Copy one authorized context mesh; remove complete connected solids only."""
    import bpy
    source=ob.data;n=len(source.vertices);parents=list(range(n))
    def root(i):
        while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
        return i
    for p in source.polygons:
        ids=p.vertices;first=root(ids[0])
        for v in ids[1:]:parents[root(v)]=first
    groups={}
    for p in source.polygons:groups.setdefault(root(p.vertices[0]),[]).append(p.index)
    remove=[];bounds=[]
    for polys in groups.values():
        ids=set(i for f in polys for i in source.polygons[f].vertices)
        points=[]
        for i in ids:
            v=tuple(source.vertices[i].co);x,d=local_xy(v,2);points.append((x,d,v[2]))
        lo=tuple(min(v[k]for v in points)for k in range(3));hi=tuple(max(v[k]for v in points)for k in range(3))
        if predicate(lo,hi):remove.extend(polys);bounds.append({'min':lo,'max':hi,'faces':len(polys)})
    if not remove:raise RuntimeError('Opening context component selector found no intended obsolete geometry: '+ob.name)
    keep=[p for p in source.polygons if p.index not in set(remove)]
    ids=sorted(set(v for p in keep for v in p.vertices));mapping={v:i for i,v in enumerate(ids)}
    data=bpy.data.meshes.new(PREFIX+ob.name+' scoped copy')
    data.from_pydata([tuple(source.vertices[i].co)for i in ids],[],[tuple(mapping[v]for v in p.vertices)for p in keep]);data.update()
    for mat in source.materials:data.materials.append(mat)
    for p,old in zip(data.polygons,keep):p.material_index=old.material_index;p.use_smooth=old.use_smooth
    # This exact generated context has no UV or custom-normal data. Do not
    # silently drop a future textured asset's UVs if its identity changes.
    if source.uv_layers or source.has_custom_normals:raise RuntimeError('Unexpected textured/custom-normal context requires a preservation path')
    ob.data=data
    return {'object_id':ob.name,'original_mesh_retained':source.name,'source_faces':len(source.polygons),
            'kept_faces':len(data.polygons),'removed_complete_components':bounds,
            'kept_vertex_positions_unchanged':True,'kept_material_indices_unchanged':True}


def _s02_hill(C,bpy):
    ob=bpy.data.objects.get('S02 BACKGROUND rugged hill with physical gullies')
    if ob is None:raise RuntimeError('Expected the integrated R09 grounded terrain')
    source=ob.data;data=source.copy();ob.data=data
    # The low city is below the lookout. The old terrain started rising at75m
    # directly in front of those buildings, sealing their visible lower walls.
    # Cut a fixed right-hand valley into that near toe; the entire900m crest,
    # hill silhouette and all terrain farther than520m remain exactly fixed.
    altered=0;max_delta=0.
    for vertex in data.vertices:
        point=tuple(vertex.co);x,d=local_xy(point,2)
        new_z=refined_hill_z(x,d,point[2])
        if abs(new_z-point[2])>1e-8:vertex.co.z=new_z;altered+=1;max_delta=max(max_delta,point[2]-new_z)
    data.update()
    # The broad gully tint is attenuated; irregular mineral fragments add
    # smaller-scale color without changing any light or exposure parameter.
    material=_material(C,'S02 dry irregular mountain',(.072,.049,.028),.97)
    n,l=material.node_tree.nodes,material.node_tree.links;p=n.get('Principled BSDF')
    geo=n.new('ShaderNodeNewGeometry');a=n.new('ShaderNodeTexNoise');b=n.new('ShaderNodeTexNoise')
    for node,scale,detail in [(a,.035,4.2),(b,.32,3.3)]:
        node.inputs['Scale'].default_value=scale;node.inputs['Detail'].default_value=detail;node.inputs['Roughness'].default_value=.72
        l.new(geo.outputs['Position'],node.inputs['Vector'])
    blend=n.new('ShaderNodeMixRGB');blend.inputs[0].default_value=.41;l.new(a.outputs['Fac'],blend.inputs[1]);l.new(b.outputs['Fac'],blend.inputs[2])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.22;ramp.color_ramp.elements[0].color=(.033,.025,.016,1.)
    ramp.color_ramp.elements[1].position=.78;ramp.color_ramp.elements[1].color=(.16,.112,.057,1.)
    mid=ramp.color_ramp.elements.new(.52);mid.color=(.077,.055,.032,1.)
    l.new(blend.outputs[0],ramp.inputs[0]);attr=n.new('ShaderNodeAttribute');attr.attribute_name='s02_exposed_gully'
    strength=n.new('ShaderNodeMath');strength.operation='MULTIPLY';strength.inputs[1].default_value=.32;l.new(attr.outputs['Fac'],strength.inputs[0])
    mix=n.new('ShaderNodeMixRGB');l.new(strength.outputs[0],mix.inputs[0]);l.new(ramp.outputs['Color'],mix.inputs[1]);mix.inputs[2].default_value=(.19,.125,.057,1.)
    l.new(mix.outputs[0],p.inputs['Base Color']);bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.23;bump.inputs['Distance'].default_value=.11
    l.new(b.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
    data.materials.clear();data.materials.append(material)
    return {'object_id':ob.name,'source_mesh_retained':source.name,'vertex_count':len(data.vertices),
            'terrain_toe_vertices_lowered':altered,'maximum_toe_lowering_m':max_delta,
            'fixed_near_toe_region':{'x_min':5.6,'full_width_from_x':19.,'depth_min':74.9,'full_valley_to_depth':360.,'fade_end_depth':520.},
            'crest_and_terrain_from_520m_unchanged':True,'world_metre_noise_scales':[.035,.32],
            'old_gully_tint_multiplier':.32,'physical_lighting_unchanged':True,
            'basis':'Actual R09 broad black/brown gully stripes versus fine dry irregular source rock; one bounded albedo/roughness candidate.'}


def _s02_street(C,bpy):
    ground=bpy.data.objects.get('S02 BACKGROUND parking road and grounded commercial exteriors')
    fence=bpy.data.objects.get('S02 BACKGROUND grounded fence poles and skyline masts')
    if ground is None or fence is None:raise RuntimeError('Expected integrated S02 R09 context meshes')
    def obsolete_ground(lo,hi):
        warehouse=lo[0]>-26.8 and hi[0]<-6.5 and lo[1]>54. and hi[1]<67. and hi[2]>.3
        old_city=lo[1]>50. and lo[0]>5.5 and hi[2]>-.1
        isolated_center=lo[1]>95. and hi[1]<111. and lo[0]>-8. and hi[0]<5. and hi[2]>.2
        old_far_slope=lo[0]>5.5 and lo[1]>=74.9 and hi[1]>=100. and hi[2]<=.001
        return warehouse or old_city or isolated_center or old_far_slope
    ground_edit=_component_filter(ground,obsolete_ground)
    fence_edit=_component_filter(fence,lambda lo,hi:lo[1]>49.6 and hi[1]<50.0 and lo[0]>-20.2 and hi[0]<-6.5)
    mats=[_material(C,'S02 warm asphalt',(.052,.041,.028),.91,noise=.30,scale=1.1),
          _material(C,'S02 roadside plaster',(.35,.29,.19),.92,noise=.30),
          _material(C,'S02 lower city plaster',(.37,.34,.27),.92,noise=.30),
          _material(C,'S02 street recess',(.030,.026,.019),.90),
          _material(C,'S02 curb concrete',(.32,.28,.20),.91,noise=.25),
          _material(C,'S02 dry ground',(.13,.096,.055),.95,noise=.42),
          _material(C,'S02 worn pale traffic paint',(.45,.33,.12),.94),
          _material(C,'S02 utility steel',(.049,.042,.030),.84)]
    mesh=Mesh('S02 layered street and lowered city',mats,2)
    # Cross street visible in front of the cream enclosure. Full continuous
    # slab is10mm above the old inferred paving, outside vehicle/actor space.
    mesh.box(local(-16.,32.,-.012,2),(40.,11.,.016),0)
    for d in (26.5,37.5):mesh.box(local(-16.,d,.065,2),(40.,.24,.15),4)
    # Short hatched island and curb; source left edge has a real paved lane.
    mesh.box(local(-16.,18.5,.084,2),(21.2,.50,.15),4)
    for i in range(16):
        a=local(-25.6+i*1.2,18.17,-.001,2);b=local(-24.7+i*1.2,16.5,-.001,2)
        direction=_unit(_sub(b,a));normal=(-direction[1],direction[0],0.)
        mesh.face([_add(a,_mul(normal,.045)),_add(b,_mul(normal,.045)),_add(b,_mul(normal,-.045)),_add(a,_mul(normal,-.045))],6)
    # Low enclosure and varied small frontage at left, not a windowed warehouse
    # stretching across the skyline. Retain the exact original sign/shop.
    for x,d,w,dep,h in [(-20.1,58.5,5.5,5.0,2.9),(-11.7,61.,3.8,5.,2.25)]:
        mesh.box(local(x,d,h/2,2),(w,dep,h),1)
        mesh.box(local(x,d,h+.10,2),(w+.12,dep+.12,.20),4)
        mesh.box(local(x,d-dep/2-.025,1.10,2),(.70,.03,1.20),3)
    for x,d,size in [(-7.8,45.5,.58),(-7.2,46.2,.72),(-6.5,45.6,.48)]:
        mesh.box(local(x,d,size/2,2),(size,size,size),1)
    # Ground descends beyond the retained right parapet. Fixed layers and
    # building bases are inferred from the actually visible white lower city.
    rows=S02_LOWER_GROUND
    for (a,za),(b,zb)in zip(rows,rows[1:]):
        mesh.face([local(x,d,z,2)for x,d,z in [(5.6,a,za),(115.,a,za),(115.,b,zb),(5.6,b,zb)]],5)
    city=[]
    for pixel,distance,width_px,base_z,height_px in [((881,821),90.,110.,-7.4,86.),((1030,792),150.,70.,-15.2,78.),((782,836),112.,57.,-10.3,50.),((988,760),285.,45.,-24.,87.)]:
        top=ray_at_depth(pixel,distance,28);w=width_px*distance/(1920.*camera_state(28)['lens']/36.)
        dep=w*.62;height=top[2]-base_z
        if height<=0:raise RuntimeError('Lower city top ray has no positive height')
        center=(top[0],top[1],base_z+height/2);mesh.box(center,(w,dep,height),2)
        mesh.box(_add(center,(0,0,height/2+.10)),(w+.2,dep+.2,.20),4)
        x,d=local_xy(center,2)
        for xx in range(max(2,round(w/2.5))):
            tx=-w*.41+xx*w*.82/max(1,round(w/2.5)-1)
            for z in range(2,max(3,int(height)-1),3):mesh.box(local(x+tx,d-dep/2-.025,base_z+z,2),(.78,.035,1.15),3)
        # A coherent sloping foundation joins its declared floor to the lower
        # ground; no floating facade or isolated raised pedestal.
        mesh.box((center[0],center[1],base_z-.22),(w+.65,dep+.65,.44),5)
        city.append({'reference_top_px':pixel,'top_world_m':top,'base_z':base_z,'height_m':height,'width_m':w,
                     'numeric_top_px':project(top,28),'ground_support':'Connected lower terrain plus44cm embedded footing'})
    # Thin street poles, lights and one observed rectangular overhead wire frame.
    _,r,_,_,h=basis(28)
    for pixel,distance,base_z in [((300,746),31.,0.),((796,736),45.,-.95),((640,770),55.,-2.3),((504,793),37.,0.)]:
        top=ray_at_depth(pixel,distance,28);bottom=(top[0],top[1],base_z)
        mesh.rod(bottom,top,.035,7,6)
        if pixel[0] in (504,640):
            tip=_add(top,_add(_mul(r,.46),(0.,0.,.08)));mesh.rod(top,tip,.023,7,6);mesh.box(tip,(.24,.13,.09),4)
    # The thin crossbar visible above the lower road has no opaque backdrop.
    topa=ray_at_depth((656,782),44.,28);topb=ray_at_depth((866,782),44.,28)
    for p in (topa,topb):mesh.rod((p[0],p[1],-1.1),p,.037,7,6)
    mesh.rod(topa,topb,.030,7,6)
    ob=mesh.finish()
    return {'obsolete_mesh_replacement':[ground_edit,fence_edit],'new_street_object':ob.name,
            'city':city,'ground_depth_height_rows':rows,'near_car_floor_and_right_post_unchanged':True,
            'uncertainty':'Lower road elevations, unseen building returns and exact utility arrangement are reconstruction inferences.'}


def _parking(C,bpy):
    hidden=[]
    for ob in bpy.context.scene.objects:
        if ob.name.startswith('Yellow parking'):ob.hide_render=True;hidden.append(ob.name)
    paint=_material(C,'S02 short worn bay end',(.51,.275,.031),.92,noise=.26,scale=9.)
    seam=_material(C,'S02 thin concrete joints',(.34,.29,.21),.95)
    mesh=Mesh('S02 short bay end and fine joints',[paint,seam],2)
    a,b=PARKING_END;d=_unit(_sub(b,a));normal=(-d[1],d[0],0.);width=.058
    mesh.face([_add(a,_mul(normal,width/2)),_add(b,_mul(normal,width/2)),_add(b,_mul(normal,-width/2)),_add(a,_mul(normal,-width/2))],0)
    for start,stop in [((0,1540),(700,1250)),((260,1090),(1080,1490))]:
        a,b=ground_ray(start,28,-.0074),ground_ray(stop,28,-.0074);d=_unit(_sub(b,a));normal=(-d[1],d[0],0.)
        mesh.face([_add(a,_mul(normal,.0023)),_add(b,_mul(normal,.0023)),_add(b,_mul(normal,-.0023)),_add(a,_mul(normal,-.0023))],1)
    ob=mesh.finish()
    return {'object_id':ob.name,'old_generic_paint_hidden':hidden,'world_endpoints':PARKING_END,
            'ground_z_m':-.008,'retained_paving_top_z_m':-.01,'width_m':width,'length_m':math.dist(*PARKING_END),
            'projected_endpoints':{str(f):[project(p,f)for p in PARKING_END]for f in (15,28,35)},
            'source_observation':'Short transverse bay end exposed behind/right of the car, not a long longitudinal foreground stripe.',
            'known_residual':'Locked R09 ground homographies do not exactly align all source floor points; one ground-line fit has0.106m normal RMS, with the largest visible F35 line residual about38px. No background animation used to conceal it.'}


def _s02(C,bpy):
    parking=_parking(C,bpy);hill=_s02_hill(C,bpy);street=_s02_street(C,bpy)
    return {'parking':parking,'hill':hill,'street':street,
            'verified_assets_preserved':['plane-tree','original CAR ACCESSORIES shop/sign'],
            'remaining_uncertainties':['Existing broad plane-tree silhouette remains an asset approximation.',
                'Sparse white cloud/blue sky and physical light mismatch are outside this no-light-change helper.',
                'Native vehicle anatomy and R09 path/contact uncertainties are preserved, not reclassified as a context success.']}


def _snapshot(bpy,camera):
    from array import array
    bpy.context.view_layer.update()
    transforms={ob.name:tuple(v for row in ob.matrix_world for v in row)for ob in bpy.context.scene.objects}
    lights={ob.name:(ob.data.type,ob.data.energy,tuple(ob.data.color))for ob in bpy.context.scene.objects if ob.type=='LIGHT'}
    cam=(tuple(camera.location),tuple(camera.rotation_euler),tuple(camera.rotation_quaternion),tuple(camera.scale),camera.data.lens,camera.data.shift_x,camera.data.shift_y,camera.data.sensor_fit,camera.data.sensor_height)
    world=bpy.context.scene.world
    nodes=[];links=[]
    if world and world.use_nodes:
        for n in world.node_tree.nodes:
            inputs=[]
            for socket in n.inputs:
                if hasattr(socket,'default_value'):
                    v=socket.default_value
                    try:v=tuple(v)
                    except TypeError:pass
                    inputs.append((socket.name,str(v)))
            nodes.append((n.name,n.bl_idname,inputs))
        links=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name)for l in world.node_tree.links]
    vehicle=bpy.data.objects.get('V01_E46_ROOT')
    if vehicle is None:raise RuntimeError('Opening correction requires the existing real car root')
    vehicle_geometry={}
    for obj in vehicle.children_recursive:
        if obj.type!='MESH':continue
        data=obj.data;coordinates=array('f',[0.])*(len(data.vertices)*3);data.vertices.foreach_get('co',coordinates)
        indices=array('i',[0])*len(data.loops);data.loops.foreach_get('vertex_index',indices)
        digest=hashlib.sha256(coordinates.tobytes()+indices.tobytes()).hexdigest()
        vehicle_geometry[obj.name]=(data.name,digest,tuple(mat.name if mat else None for mat in data.materials),len(data.polygons))
    return {'transforms':transforms,'lights':lights,'camera':cam,'world':(world.name if world else None,nodes,links),
            'vehicle_geometry':vehicle_geometry}


def build_opening_context_refinement(frame,shot,camera):
    """Root hook after all existing S01/S02 context/surface/atmosphere calls."""
    import bpy
    from . import common as C
    if shot not in (1,2):return {'applied':False,'shot':shot}
    if (shot==1 and not 0<=float(frame)<=14) or (shot==2 and not 15<=float(frame)<=35):
        raise ValueError('Opening context is scoped to actual S01/S02 intervals')
    if any(ob.name.startswith(PREFIX)for ob in bpy.context.scene.objects):raise RuntimeError('Opening context correction called twice')
    before=_snapshot(bpy,camera)
    details=_s01(C,bpy)if shot==1 else _s02(C,bpy)
    after=_snapshot(bpy,camera)
    for key in ('lights','camera','world','vehicle_geometry'):
        if before[key]!=after[key]:raise RuntimeError('Opening context changed protected '+key)
    for name,matrix in before['transforms'].items():
        if after['transforms'].get(name)!=matrix:raise RuntimeError('Opening context moved an existing object: '+name)
    result={'schema':REVISION,'applied':True,'frame_zero_based':int(frame),'shot':shot,'status':STATUS,
            'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'reference_sha256':REFERENCE_SHA256,
            'details':details,'new_objects':[n for n in after['transforms']if n not in before['transforms']],
            'guards':{'all_existing_transforms_unchanged':True,'camera_lens_and_shift_unchanged':True,
                      'world_shader_and_all_light_parameters_unchanged':True,'car_and_wheel_geometry_untouched':True,
                      'new_context_not_parented_to_camera':True,'fixed_geometry_for_whole_shot':True},
            'reference_images_as_textures':False,'local_blender_execution':False,'quality_pass':False}
    bpy.context.scene['opening_context_refinement_json']=json.dumps(result,sort_keys=True)
    return result
