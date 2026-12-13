"""Shot-specific, full-3D surroundings for the observed S01 and S03 cuts.

The original film does not establish every off-camera spatial connection.
These two layouts are therefore explicit cut-dependent inferences, fitted to
the supplied F0000/F0052 silhouettes. All objects remain fixed in world space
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


def build_lookout_context(shot,camera):
    """Apply only after the actual native camera exists; no effect on F101."""
    import bpy
    from . import common
    if isinstance(shot,str):shot=int(shot.rsplit('S',1)[-1])
    if shot not in (1,3):return {'applied':False,'shot':shot}
    hidden=[]
    remove_assets={'office-tower'} if shot==1 else {'plane-tree','nature-palm-kit','utility-pole'}
    # Hide only imported old context. New copies explicitly clear the copied
    # hide flag, so an existing template remains safe to reuse in this scene.
    for obj in bpy.context.scene.objects:
        if obj.get('asset_id') in remove_assets:
            obj.hide_render=True;hidden.append(obj.name)
    records=_s01(common) if shot==1 else _s03(common)
    result={'applied':True,'shot':shot,'status':'CANDIDATE_PENDING_ACTUAL_GITHUB_CONTEXT_QA',
            'reference_sha256':REFERENCE_SHA256,'anchor_camera':ANCHOR_CAMERAS[shot],
            'world_space_fixed':True,'camera_parented_objects':False,
            'layout_inference':'Cut-dependent surroundings; unobserved spatial continuity is not established by reference.',
            'hidden_previous_context_objects':hidden,'placements':records,
            'preserved_scope':'Other shots including F101 skyline are unchanged',
            'actual_camera_lens':camera.data.lens,'actual_camera_shift_y':camera.data.shift_y}
    bpy.context.scene['lookout_context_diagnostics_json']=json.dumps(result,sort_keys=True)
    return result
