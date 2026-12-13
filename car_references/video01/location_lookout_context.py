"""Shot-specific, full-3D surroundings for the observed lookout cuts.

The original film does not establish every off-camera spatial connection.
The layouts are explicit cut-dependent inferences, fitted to the supplied
silhouettes. S04/S06 share one fixed roadside layout. All objects remain in world space
as the production camera moves. No image plane or reference texture is used.
Other shots, including the calibrated F101 downtown, are not changed.
"""
from __future__ import annotations

import json
import math
import random


REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
ANCHOR_CAMERAS = {
    1: {'frame':0,'location':(3.7,-.12,1.30),'target':(0,-.18,.97),
        'lens':44.,'sensor_height':36.,'shift_y':0.},
    # S03 remains a fixed F52 anchor. Update only together with its camera fit.
    3: {'frame':52,'location':(-3.611125,-2.812084,.634680),'target':(.243061,-1.790778,.954339),
        'lens':35.,'sensor_height':36.,'shift_y':.050},
    2: {'frame':28,'location':(2.6,6.5,1.90),'target':(0,.05,1.08),
        'lens':35.,'sensor_height':36.,'shift_y':0.},
    4: {'frame':82,'location':(-2.371,.177,1.209),'target':(-.459,-1.492,1.039),
        'lens':37.,'sensor_height':36.,'shift_y':0.},
}

# Top silhouettes measured on the supplied frames, with deliberately extended
# endpoints outside the crop. Depth/elevation are metre-scale inferences;
# these are mesh ridges, not camera-facing panels or reference textures.
RIDGE_PROFILES = {
    2: [(-.35,.383),(0.,.365),(.13,.355),(.245,.349),(.303,.340),
        (.355,.341),(.405,.349),(.45,.352),(.505,.363),(.57,.371),
        (.625,.383),(.70,.389),(.77,.398),(.86,.410),(1.,.423),(1.35,.450)],
    4: [(-.30,.236),(0.,.266),(.08,.280),(.275,.301),(.46,.328),
        (.52,.338),(.555,.338),(.58,.335),(.65,.345),(.76,.352),
        (.90,.366),(1.,.378),(1.30,.408)],
}


def _add(a,b):return tuple(x+y for x,y in zip(a,b))
def _mul(a,s):return tuple(x*s for x in a)
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def _unit(a):return _mul(a,1/math.sqrt(_dot(a,a)))


def anchor_basis(shot):
    fit=ANCHOR_CAMERAS[shot];origin=fit['location']
    forward=_unit(tuple(b-a for a,b in zip(origin,fit['target'])))
    right=_unit(_cross(forward,(0,0,1)));up=_cross(right,forward)
    horizontal=_unit((forward[0],forward[1],0.))
    return origin,right,up,forward,horizontal


def placement_from_top(shot,u,v,distance,width_uv=None,base_z=0.):
    """Intersect an observed top ray with a fixed horizontal-distance plane.

    Distance/base elevation are inferred real dimensions. The native vertical
    structure between that base and top is not camera-parented.
    """
    fit=ANCHOR_CAMERAS[shot];origin,right,up,forward,horizontal=anchor_basis(shot)
    gate_h=fit['sensor_height']/fit['lens'];gate_w=gate_h*1080/1920
    ray=_add(forward,_add(_mul(right,(u-.5)*gate_w),
                         _mul(up,(.5-v+fit['shift_y'])*gate_h)))
    scale=distance/_dot(ray,horizontal)
    top=_add(origin,_mul(ray,scale));height=top[2]-base_z
    if scale<=0 or height<=0:raise ValueError('Context top ray has no positive-height world placement')
    return {'base':(top[0],top[1],base_z),'height':height,
            'width':None if width_uv is None else width_uv*gate_w*scale,
            'top_uv':(u,v),'distance_m':distance,'anchor_frame':fit['frame']}


def _mesh(common,name,vertices,faces,indices,materials):
    import bpy
    mesh=bpy.data.meshes.new(name+' mesh');mesh.from_pydata(vertices,[],faces);mesh.update()
    for material in materials:mesh.materials.append(material)
    for face,index in zip(mesh.polygons,indices):face.material_index=index
    obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj)
    obj['lookout_context_scope']='S01_ONLY'
    obj['provenance']='Native dimensioned full-3D architecture; no reference pixels'
    return obj


def _point(base,right,forward,x,y,z):
    return _add(base,_add(_mul(right,x),_add(_mul(forward,y),(0,0,z))))


def _append_quad(vertices,faces,indices,points,index):
    start=len(vertices);vertices.extend(points);faces.append(tuple(range(start,start+4)));indices.append(index)


def _append_box(vertices,faces,indices,base,right,forward,size,material_index):
    w,d,h=size
    points=[_point(base,right,forward,x*w/2,y*d/2,z*h) for z in (0,1) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    offset=len(vertices);vertices.extend(points)
    for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
        faces.append(tuple(offset+i for i in face));indices.append(material_index)


def _tower(common,name,placement,right,forward,palette,stepped=False):
    base=placement['base'];width=placement['width'];depth=width*.67;height=placement['height']
    vertices=[];faces=[];indices=[]
    tiers=[(0.,.71,1.),(.71,.87,.87),(.87,.96,.65),(.96,1.,.48)] if stepped else [(0.,1.,1.)]
    for bottom,top,factor in tiers:
        w=width*factor;d=depth*factor;r=min(w,d)*.055
        ring=[(-w/2+r,-d/2),(w/2-r,-d/2),(w/2,-d/2+r),(w/2,d/2-r),
              (w/2-r,d/2),(-w/2+r,d/2),(-w/2,d/2-r),(-w/2,-d/2+r)]
        z0,z1=bottom*height,top*height
        # Closed structural shell includes roof and returns, not a facade card.
        offset=len(vertices)
        vertices.extend(_point(base,right,forward,x,y,z) for z in (z0,z1) for x,y in ring)
        faces.extend([tuple(offset+i for i in reversed(range(8))),tuple(offset+8+i for i in range(8))]);indices.extend([0,0])
        for side,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
            faces.append((offset+side,offset+(side+1)%8,offset+8+(side+1)%8,offset+8+side));indices.append(0)
            dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
            if length<1.0:continue
            nx,ny=dy/length,-dx/length
            columns=max(2,round(length/1.65));pitch=3.3
            for row in range(math.floor(z0/pitch),math.ceil(z1/pitch)):
                low=max(z0+.26,row*pitch+.33);high=min(z1-.24,(row+1)*pitch-.30)
                if high-low<.65:continue
                for col in range(columns):
                    left=(col+.11)/columns;right_t=(col+.89)/columns
                    p=(a[0]+dx*left+nx*.025,a[1]+dy*left+ny*.025)
                    q=(a[0]+dx*right_t+nx*.025,a[1]+dy*right_t+ny*.025)
                    grouped=random.Random(1001+row//3*127+col//2*677+side*1901).random()
                    local=random.Random(523+row*311+col*19+side*719).random()
                    shade=1+min(5,int(grouped*6))
                    if local<.045:shade=7
                    _append_quad(vertices,faces,indices,[_point(base,right,forward,p[0],p[1],low),
                        _point(base,right,forward,q[0],q[1],low),_point(base,right,forward,q[0],q[1],high),
                        _point(base,right,forward,p[0],p[1],high)],shade)
            # Narrow native vertical edges retain the observed long stripes.
            common.rod('S01 context '+name+' vertical trim',_point(base,right,forward,a[0],a[1],z0),
                       _point(base,right,forward,a[0],a[1],z1),.10,palette[0],vertices=6)
    obj=_mesh(common,'S01 context '+name,vertices,faces,indices,palette)
    obj['world_base']=base;obj['height_m']=height;obj['target_top_uv']=placement['top_uv']
    return {'name':obj.name,**placement,'depth':depth,'native_faces':len(faces),'stepped':stepped}


def _s01(common):
    _,right,_,_,forward=anchor_basis(1)
    body=common.mat('S01 skyline muted bronze structure',(.10,.073,.043),.72,.04)
    colors=[(.016,.017,.014),(.024,.025,.020),(.040,.035,.026),(.061,.052,.036),
            (.086,.075,.053),(.115,.100,.070),(.19,.17,.12)]
    palette=[body]+[common.mat('S01 skyline window %d'%i,c,.51 if i<5 else .68,.05) for i,c in enumerate(colors)]
    records=[]
    for name,u,v,d,w,step in [('stepped tower',.746,.143,455,.103,True),
                              ('tall rounded slab',.870,.145,460,.123,False),
                              ('right cropped tower',1.018,.195,480,.175,False),
                              ('lower beige infill',.629,.307,420,.097,False)]:
        p=placement_from_top(1,u,v,d,w);records.append(_tower(common,name,p,right,forward,palette,step))
    # Exposed construction floors, wrapping and columns form one native mesh.
    p=placement_from_top(1,.511,.2115,450,.137);base=p['base'];w=p['width'];h=p['height'];d=w*.72
    materials=[common.mat('S01 construction concrete',(.27,.24,.18),.91),
               common.mat('S01 construction ochre wrap',(.26,.15,.040),.91),
               common.mat('S01 construction muted green panel',(.064,.092,.055),.82)]
    vertices=[];faces=[];indices=[]
    for z in range(3,int(h),4):_append_box(vertices,faces,indices,_add(base,(0,0,z)),right,forward,(w,d,.48),0)
    for x in (-w*.44,0,w*.44):
        for y in (-d*.42,d*.42):_append_box(vertices,faces,indices,_point(base,right,forward,x,y,0),right,forward,(.62,.62,h),0)
    _append_box(vertices,faces,indices,_point(base,right,forward,0,0,h*.52),right,forward,(w*.95,d*.96,h*.45),1)
    _append_box(vertices,faces,indices,_point(base,right,forward,w*.24,0,h*.96),right,forward,(w*.52,d*.93,h*.05),1)
    for x in (-w*.31,w*.13):_append_box(vertices,faces,indices,_point(base,right,forward,x,-d*.49,h*.63),right,forward,(w*.16,.10,h*.23),2)
    ob=_mesh(common,'S01 context construction floors and wrapping',vertices,faces,indices,materials)
    mast=_point(base,right,forward,0,0,h)
    common.rod('S01 context construction roof mast',mast,_add(mast,(0,0,h*.12)),.13,materials[0])
    records.append({'name':ob.name,**p,'native_faces':len(faces),'observed_role':'construction silhouette left of hero towers'})
    # Low city masses occupy the lower background behind the parking fence.
    low_palette=[common.mat('S01 lower city warm plaster',(.24,.205,.145),.91)]+palette[1:]
    for i,(u,v,distance,width) in enumerate([(0.02,.365,210,.09),(.105,.352,230,.125),
            (.245,.352,235,.12),(.315,.363,260,.12),(.395,.373,250,.09),(.438,.368,270,.07),(.690,.354,430,.10)]):
        place=placement_from_top(1,u,v,distance,width)
        records.append(_tower(common,'lower city %02d'%i,place,right,forward,low_palette))
    return records


def _s03(common):
    import bpy
    _,right,_,_,forward=anchor_basis(3)
    yaw=math.atan2(right[1],right[0]);records=[]
    specs=[('utility-pole','left wood utility pole',.083,.070,17.,yaw),
           ('plane-tree','right foreground broadleaf',1.020,.215,14.,yaw+.18),
           ('plane-tree','low bushes behind owner',.320,.460,18.,yaw-.50),
           ('plane-tree','right middle broadleaf',1.120,.365,27.,yaw+.62)]
    for asset,name,u,v,distance,rotation in specs:
        p=placement_from_top(3,u,v,distance)
        root,objects=common.import_asset(asset,p['base'],height=p['height'],yaw=rotation,name='S03 context '+name)
        root.hide_render=False
        for obj in objects:obj.hide_render=False
        if asset=='plane-tree':common.foliage_materials(objects)
        root['lookout_context_scope']='S03_ONLY';root['observed_top_uv']=(u,v)
        records.append({'name':root.name,'asset_id':asset,**p,'yaw':rotation,
                        'native_dimensions':list(root.get('native_dimensions',[]))})
    for name,u,v,distance,rotation,variety in [
            ('high right palm',.90,.12,28.,yaw+.40,'PWA'),
            ('middle palm behind broadleaf',.64,.39,24.,yaw-.50,'PWA'),
            ('far right slender palm',.755,.445,34.,yaw+.85,'PRY')]:
        p=placement_from_top(3,u,v,distance)
        root=common.palm(p['base'],p['height'],rotation,variety);root.name='S03 context '+name
        root['lookout_context_scope']='S03_ONLY'
        for obj in root.children_recursive:obj.hide_render=False
        records.append({'name':root.name,'asset_id':'nature-palm-kit','variety':variety,**p})
    return records


def _interpolate_profile(points,u):
    for (a,x),(b,y) in zip(points,points[1:]):
        if u<=b:return x+(y-x)*max(0.,min(1.,(u-a)/(b-a)))
    return points[-1][1]


def _ground_level(shot,distance):
    # The road/houses descend behind the raised parking terrace. A flat
    # 1100m slab previously concealed this depth and left an empty plain.
    edge=24. if shot==2 else 7.2
    return -.01-.065*max(0.,distance-edge)


def _native_ridge(common,shot):
    import bpy
    origin,right,_,_,forward=anchor_basis(shot)
    profile=RIDGE_PROFILES[shot];distance=900. if shot==2 else 850.
    material=common.mat('Lookout dry brown ridge',(.15,.085,.038),.96)
    nodes,links=material.node_tree.nodes,material.node_tree.links
    if not material.get('lookout_ridge_noise'):
        noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=4.1
        noise.inputs['Detail'].default_value=3.;noise.inputs['Roughness'].default_value=.65
        ramp=nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color=(.070,.040,.019,1)
        ramp.color_ramp.elements[1].color=(.23,.145,.064,1)
        links.new(noise.outputs['Fac'],ramp.inputs[0]);links.new(ramp.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color'])
        material['lookout_ridge_noise']=True
    columns=81;rows=49;vertices=[];faces=[]
    shape=[(70.,0.),(140.,.02),(260.,.10),(420.,.31),(610.,.62),(distance,1.),(1250.,.72)]
    for row in range(rows):
        d=70.+(1250.-70.)*row/(rows-1)
        if row==round((distance-70)/(1250.-70)*(rows-1)):d=distance
        blend=_interpolate_profile(shape,d)
        base=_ground_level(shot,d)
        for col in range(columns):
            u=profile[0][0]+(profile[-1][0]-profile[0][0])*col/(columns-1)
            v=_interpolate_profile(profile,u)
            p=placement_from_top(shot,u,v,distance,base_z=-200.)
            peak=p['base'][2]+p['height']
            lateral=_dot(tuple(p['base'][i]-origin[i] for i in range(3)),right)*d/distance
            height=base+blend*(peak-_ground_level(shot,distance))
            # Real channels on the facing slope; zero at the observed crest.
            valley=math.sin(lateral*.041+d*.009)**2
            envelope=math.sin(math.pi*min(1.,max(0.,(d-70)/(distance-70))))**2 if d<=distance else 0.
            height-=min(8.,max(0.,peak-base)*.11)*valley*envelope
            vertices.append(_point((origin[0],origin[1],0),right,forward,lateral,d,height))
    for row in range(rows-1):
        for col in range(columns-1):
            i=row*columns+col;faces.append((i,i+1,i+columns+1,i+columns))
    obj=_mesh(common,f'S{shot:02d} context measured brown ridgeline',vertices,faces,[0]*len(faces),[material])
    for face in obj.data.polygons:face.use_smooth=True
    obj['lookout_context_scope']='S04_S06_SHARED' if shot==4 else 'S02_ONLY'
    obj['observed_ridge_top_uv']=json.dumps(profile)
    return {'name':obj.name,'anchor_frame':ANCHOR_CAMERAS[shot]['frame'],
            'observed_top_uv':profile,'crest_distance_m':distance,
            'terrain_depth_m':[70.,1250.],'native_vertices':len(vertices),
            'native_faces':len(faces),'inference':'Depth and slope channels inferred; crest silhouette measured.'}


def _local_box(common,shot,name,x,d,z,size,material,bevel=0):
    origin,right,_,_,forward=anchor_basis(shot)
    center=_point((origin[0],origin[1],0),right,forward,x,d,z)
    return common.box(name,center,size,material,bevel,rotation=math.atan2(right[1],right[0]))


def _terrace_and_road(common,shot):
    import bpy
    origin,right,_,_,forward=anchor_basis(shot)
    old=bpy.data.objects.get('V01 continuous paved ground')
    if old is None or not old.data.materials:raise RuntimeError('Lookout context requires its actual paved-ground material')
    paving=old.data.materials[0];old.hide_render=True
    edge=24. if shot==2 else 7.2
    hidden_paint=[]
    from mathutils import Vector
    for paint in bpy.context.scene.objects:
        if not paint.name.startswith('Yellow parking'):continue
        depths=[_dot(tuple((paint.matrix_world@Vector(corner))[i]-origin[i] for i in range(3)),forward)
                for corner in paint.bound_box]
        if max(depths)>edge:
            paint.hide_render=True;hidden_paint.append(paint.name)
    _local_box(common,shot,f'S{shot:02d} context bounded parking terrace',0,(edge-80)/2,-.09,
               (220.,edge+80.,.16),paving)
    road=common.mat('Lookout asphalt cross street',(.055,.050,.042),.72)
    shoulder=common.mat('Lookout dusty roadside shoulder',(.19,.155,.105),.94)
    curb=common.mat('Lookout old pale curb',(.43,.39,.29),.91)
    yellow=common.mat('Lookout curb faded yellow',(.61,.37,.057),.86)
    start,end=(26.,34.) if shot==2 else (10.4,17.8)
    vertices=[];faces=[];indices=[]
    for a,b,index in [(edge,start,0),(start,end,1),(end,75.,2)]:
        points=[_point((origin[0],origin[1],0),right,forward,x,d,_ground_level(shot,d))
                for x,d in [(-110,a),(110,a),(110,b),(-110,b)]]
        _append_quad(vertices,faces,indices,points,index)
    obj=_mesh(common,f'S{shot:02d} context descending apron road and shoulder',vertices,faces,indices,[paving,road,shoulder])
    obj['lookout_context_scope']='S04_S06_SHARED' if shot==4 else 'S02_ONLY'
    for d in [edge-.05,start-.08,end+.08]:
        _local_box(common,shot,f'S{shot:02d} context roadside curb',0,d,_ground_level(shot,d)+.07,
                   (70.,.19,.14),curb,.015)
    # Alternating painted curb sections occur behind the owner/parking bays.
    for x in range(-21,25,3):
        _local_box(common,shot,f'S{shot:02d} context yellow curb segment',x,edge-.15,.075,(1.30,.045,.09),yellow)
    for x in range(-36,37,6):
        _local_box(common,shot,f'S{shot:02d} context road centre dash',x,(start+end)/2,
                   _ground_level(shot,(start+end)/2)+.004,(2.8,.065,.008),yellow)
    return {'parking_edge_distance_m':edge,'cross_street_distance_m':[start,end],
            'road_width_m':end-start,'background_grade':-.065,
            'previous_flat_ground_hidden':old.name,'surface_material_retained':paving.name,
            'old_paint_outside_terrace_hidden':hidden_paint}


def _picket_fence(common,shot,distance,xmin,xmax,height=1.30):
    origin,right,_,_,forward=anchor_basis(shot)
    steel=common.mat('Lookout thin weathered iron pickets',(.105,.087,.057),.74,.23)
    concrete=common.mat('Lookout low fence footing',(.48,.44,.34),.95)
    base=_ground_level(shot,distance)
    _local_box(common,shot,f'S{shot:02d} context fence white footing',(xmin+xmax)/2,distance,base+.10,
               (xmax-xmin,.20,.20),concrete)
    count=max(1,round((xmax-xmin)/.19))
    for i in range(count+1):
        x=xmin+(xmax-xmin)*i/count
        a=_point((origin[0],origin[1],0),right,forward,x,distance,base+.15)
        common.rod(f'S{shot:02d} context fence picket',a,_add(a,(0,0,height)),.014 if i%10 else .031,steel,vertices=6)
    for z in [.30,height-.05]:
        a=_point((origin[0],origin[1],0),right,forward,xmin,distance,base+z)
        b=_point((origin[0],origin[1],0),right,forward,xmax,distance,base+z)
        common.rod(f'S{shot:02d} context fence horizontal rail',a,b,.019,steel,vertices=6)
    return {'distance_m':distance,'lateral_extent_m':[xmin,xmax],
            'base_z':base,'picket_height_m':height,'pickets':count+1}


def _bungalow(common,shot,name,u,v,distance,width_uv,flat=False):
    _,right,_,_,forward=anchor_basis(shot)
    p=placement_from_top(shot,u,v,distance,width_uv,base_z=_ground_level(shot,distance))
    width=p['width'];depth=width*.67;height=p['height'];body=max(.55,height-(.38 if not flat else .10))
    plaster=common.mat('Lookout low house warm white plaster',(.54,.49,.39),.95)
    roof=common.mat('Lookout low house gray roof',(.12,.125,.115),.91)
    glass=common.mat('Lookout low house recessed windows',(.021,.030,.029),.53,.04)
    vertices=[];faces=[];indices=[]
    _append_box(vertices,faces,indices,p['base'],right,forward,(width,depth,body),0)
    if flat:
        _append_box(vertices,faces,indices,_add(p['base'],(0,0,body)),right,forward,(width+.12,depth+.12,.10),1)
    else:
        corners=[_point(p['base'],right,forward,x,y,body) for x,y in
                 [(-width/2,-depth/2),(width/2,-depth/2),(width/2,depth/2),(-width/2,depth/2)]]
        ridge=[_point(p['base'],right,forward,x,0,height) for x in (-width*.30,width*.30)]
        start=len(vertices);vertices.extend(corners+ridge)
        for f in [(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)]:faces.append(tuple(start+i for i in f));indices.append(1)
    for x in [-width*.33,-width*.08,width*.22,width*.39]:
        w=min(.58,width*.09);low=.45;high=min(body-.20,1.35)
        if high<=low:continue
        _append_quad(vertices,faces,indices,[_point(p['base'],right,forward,x-w/2,-depth/2-.008,low),
             _point(p['base'],right,forward,x+w/2,-depth/2-.008,low),
             _point(p['base'],right,forward,x+w/2,-depth/2-.008,high),
             _point(p['base'],right,forward,x-w/2,-depth/2-.008,high)],2)
    obj=_mesh(common,f'S{shot:02d} context '+name,vertices,faces,indices,[plaster,roof,glass])
    obj['lookout_context_scope']='S04_S06_SHARED' if shot==4 else 'S02_ONLY'
    return {'name':obj.name,**p,'depth_m':depth,'native_faces':len(faces),'interior_built':False}


def _vegetation(common,shot,specs):
    _,right,_,_,_=anchor_basis(shot);yaw=math.atan2(right[1],right[0]);records=[]
    for asset,name,u,v,distance in specs:
        p=placement_from_top(shot,u,v,distance,base_z=_ground_level(shot,distance))
        if asset=='PWA':
            root=common.palm(p['base'],p['height'],yaw+.31,'PWA')
            objects=list(root.children_recursive)
        else:
            root,objects=common.import_asset('plane-tree',p['base'],height=p['height'],yaw=yaw+.22)
            common.foliage_materials(objects)
        root.name=f'S{shot:02d} context '+name;root.hide_render=False
        for ob in objects:ob.hide_render=False
        root['lookout_context_scope']='S04_S06_SHARED' if shot==4 else 'S02_ONLY'
        records.append({'name':root.name,'asset':asset,**p})
    return records


def _roadside_context(common,shot):
    # S06 deliberately reuses the F82 world layout, rather than moving the
    # ridge or signs to conceal an unresolved portrait-camera discrepancy.
    records=[{'terrain':_native_ridge(common,shot)},
             {'parking_and_road':_terrace_and_road(common,shot)}]
    if shot==4:
        records.append({'fence':_picket_fence(common,4,17.,1.0,9.0,1.30)})
        for i,(u,v,d,w) in enumerate([(-.025,.475,72.,.18),(.16,.470,74.,.16),(.335,.474,79.,.13)]):
            records.append(_bungalow(common,4,'low white roadside home %d'%i,u,v,d,w))
        records.append(_bungalow(common,4,'cropped right shop',1.09,.365,34.,.25,True))
        records.extend(_vegetation(common,4,[('PWA','palm behind PARK sign',.185,.187,39.),
            ('PWA','short palm by white houses',.342,.433,58.),
            ('plane-tree','broadleaf behind owner',.450,.395,45.),
            ('plane-tree','right roadside foliage',.850,.400,61.),
            ('plane-tree','cropped right foliage',1.080,.385,48.)]))
        # Observed bare timber post and two-transformer utility pole. Their
        # native parts avoid the unrelated long yellow guy wire of the old kit.
        wood=common.mat('S04 context aged utility wood',(.105,.066,.029),.93)
        transformer=common.mat('S04 context gray utility cans',(.27,.28,.25),.78,.13)
        _,right,_,_,forward=anchor_basis(4)
        p=placement_from_top(4,.465,.278,17.,base_z=_ground_level(4,17.))
        common.rod('S04 context bare timber post',p['base'],_add(p['base'],(0,0,p['height'])),.135,wood,vertices=8)
        records.append({'bare_post':p})
        p=placement_from_top(4,.710,.132,32.,base_z=_ground_level(4,32.))
        common.rod('S04 context utility pole',p['base'],_add(p['base'],(0,0,p['height'])),.115,wood,vertices=10)
        for drop,length in [(.20,1.55),(.55,1.42)]:
            z=p['height']-drop
            common.rod('S04 context utility crossarm',_point(p['base'],right,forward,-length/2,0,z),
                       _point(p['base'],right,forward,length/2,0,z),.052,wood,vertices=8)
        for x in [-.30,.30]:
            common.cylinder('S04 context utility transformer',_point(p['base'],right,forward,x,-.04,p['height']-1.04),.20,.78,transformer,16)
        records.append({'utility_pole':p})
        # Existing native signboards retain their calibrated world coordinates;
        # extend their timber supports to the newly visible descending ground.
        for name,x,y,width in [('PARK',31.592,-20.037,.37),('Dairy',20.426,-26.204,.40)]:
            origin,_,_,_,fwd=anchor_basis(4);d=_dot((x-origin[0],y-origin[1],0),fwd)
            z=_ground_level(4,d)
            common.box('S04 context '+name+' lower sign support',(x,y,z/2),(width,width,-z),wood)
    else:
        records.append({'fence':_picket_fence(common,2,35.,-11.,.5,1.10)})
        records.append({'fence':_picket_fence(common,2,24.,3.7,13.,1.45)})
        records.append(_bungalow(common,2,'cropped auto-accessory shop',-.025,.357,30.,.20,True))
        for i,(u,v,d,w) in enumerate([(.68,.431,88.,.08),(.82,.432,92.,.075),(.97,.439,100.,.10)]):
            records.append(_bungalow(common,2,'lower roadside block %d'%i,u,v,d,w,True))
        records.extend(_vegetation(common,2,[('plane-tree','left roadside broadleaf',.065,.307,41.)]))
    return records


def build_lookout_context(shot,camera):
    """Apply only after the actual native camera exists; no effect on F101."""
    import bpy
    from . import common
    if isinstance(shot,str):shot=int(shot.rsplit('S',1)[-1])
    if shot not in (1,2,3,4,6):return {'applied':False,'shot':shot}
    layout_shot=4 if shot==6 else shot
    hidden=[]
    remove_assets=({'office-tower'} if shot==1 else
                   {'plane-tree','nature-palm-kit','utility-pole'} if shot==3 else
                   {'plane-tree','nature-palm-kit','utility-pole','roadside-motel','office-tower'})
    # Hide only imported old context. New copies explicitly clear the copied
    # hide flag, so an existing template remains safe to reuse in this scene.
    for obj in bpy.context.scene.objects:
        replace_old_terrain=shot in (2,4,6) and obj.name.startswith(('Observed distant hillside','Fence post','Fence rail'))
        if obj.get('asset_id') in remove_assets or replace_old_terrain:
            obj.hide_render=True;hidden.append(obj.name)
    records=_s01(common) if shot==1 else _s03(common) if shot==3 else _roadside_context(common,layout_shot)
    result={'applied':True,'shot':shot,'status':'CANDIDATE_PENDING_ACTUAL_GITHUB_CONTEXT_QA',
            'reference_sha256':REFERENCE_SHA256,'anchor_camera':ANCHOR_CAMERAS[layout_shot],
            'layout_anchor_shot':layout_shot,'shared_world_layout_shots':[4,6] if layout_shot==4 else [shot],
            'world_space_fixed':True,'camera_parented_objects':False,
            'layout_inference':'S04/S06 share fixed roadside geometry. Other cuts are inferred separately where their off-camera spatial continuity is not established.',
            'hidden_previous_context_objects':hidden,'placements':records,
            'preserved_scope':'Other shots including F101 skyline are unchanged',
            'actual_camera_lens':camera.data.lens,'actual_camera_shift_y':camera.data.shift_y}
    bpy.context.scene['lookout_context_diagnostics_json']=json.dumps(result,sort_keys=True)
    return result
