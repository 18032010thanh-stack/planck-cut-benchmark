"""Reusable single-V2 interior groups, metres / Z-up / front -Y.

Licensed source meshes are imported and labelled. New furniture corrections are
explicitly authored under the user's latest hybrid scope. This module creates
no room, camera, world, lights or reference-image texture.
"""
import bpy,bmesh,math,json,random
from mathutils import Vector,Matrix
from pathlib import Path
HERE=Path(__file__).resolve().parent
ASSETS=HERE.parent/'assets'
# Explicit selected-model closure; no dependency on the rejected 42-asset film.
SOURCE={'rumpled-single-bed': {'license': 'CC0-1.0', 'source_page': 'https://tevy.dev/models/rumpled-single-bed', 'url': 'https://tevy.dev/models/rumpled-single-bed/v1/lod0.glb', 'sha256': '649ddbc255f49725f23b78b2400b084335e14ba98f6fe65e56a6952ad66e4414'}, 'office-desk': {'license': 'CC0-1.0', 'source_page': 'https://tevy.dev/models/office-desk', 'url': 'https://tevy.dev/models/office-desk/v2/lod0.glb', 'sha256': '38f07e25dd2203823b25746d7761b0155c87a0049637beda513d11e023fda1ef'}, 'desktop-monitor': {'license': 'CC0-1.0', 'source_page': 'https://tevy.dev/models/desktop-monitor', 'url': 'https://tevy.dev/models/desktop-monitor/v1/lod0.glb', 'sha256': '9ebf01e10c083652f30c5e4bce298ebdeed0b46f846dcef7dae8b5827e9f09ac'}, 'office-chair': {'license': 'CC0-1.0', 'source_page': 'https://tevy.dev/models/office-chair', 'url': 'https://tevy.dev/models/office-chair/v1/lod0.glb', 'sha256': 'afb893f580fc71bcec661f0da12e5899c04c40786ee5c877bc7ef7c8d4de4087'}, 'bookshelf-speaker': {'license': 'CC0-1.0', 'source_page': 'https://tevy.dev/models/bookshelf-speaker', 'url': 'https://tevy.dev/models/bookshelf-speaker/v1/lod0.glb', 'sha256': '0cfc202259e8dd9ca2bf036fa9e484056e5624e3944571a626ee6a46cb6e9148'}, 'smartphone': {'license': 'CC0-1.0', 'source_page': 'https://tevy.dev/models/smartphone', 'url': 'https://tevy.dev/models/smartphone/v1/lod0.glb', 'sha256': '9f9c02d87206947a692e5a66c7b8f66fe3bdbd44f345d5ac5af540b9500b75a1'}, 'lying-book-stack': {'license': 'CC0-1.0', 'source_page': 'https://tevy.dev/models/lying-book-stack', 'url': 'https://tevy.dev/models/lying-book-stack/v1/lod0.glb', 'sha256': '8a86021e385682ab461aa4ed5e337281b0a68d4fcbf3bb0c720e44866b02b17c'}, 'potted-houseplant': {'license': 'CC0-1.0', 'source_page': 'https://tevy.dev/models/potted-houseplant', 'url': 'https://tevy.dev/models/potted-houseplant/v1/lod0.glb', 'sha256': '7710c5725a9c2c0001e9ea3422d02d76afe5b7f0f0bc96695d9a89e7c4a5e2cf'}, 'power-rack': {'license': 'CC0-1.0', 'source_page': 'https://tevy.dev/models/power-rack', 'url': 'https://tevy.dev/models/power-rack/v1/lod0.glb', 'sha256': 'fe69326d575119281635b9cf3e9589156a896a53f6d7f1803df895b62b1951f5'}, 'weight-bench': {'license': 'CC0-1.0', 'source_page': 'https://tevy.dev/models/weight-bench', 'url': 'https://tevy.dev/models/weight-bench/v1/lod0.glb', 'sha256': '244121ed2d8786e9ae308db4e66d2a1b8b7a92d2f7cf3e21a99ef3c4e635f0ae'}, 'dumbbell-rack': {'license': 'CC0-1.0', 'source_page': 'https://tevy.dev/models/dumbbell-rack', 'url': 'https://tevy.dev/models/dumbbell-rack/v1/lod0.glb', 'sha256': '404969b1cac2c653d5399d2885215633cb656b828d30dedddc9d84bf5ceb0947'}}

def collection(name):
    c=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(c);return c

def anchor(name,col,parent=None,loc=(0,0,0),rz=0):
    o=bpy.data.objects.new(name,None);col.objects.link(o);o.parent=parent;o.location=loc;o.rotation_euler[2]=rz;return o

def source(slug,col,parent=None,loc=(0,0,0),scale=(1,1,1),rz=0):
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ASSETS/'decoded'/(slug+'.glb')));bpy.context.view_layer.update()
    obs=[o for o in bpy.data.objects if o not in before];meshes=[o for o in obs if o.type=='MESH'];r=anchor('V3 '+slug,col,parent,loc,rz)
    r.scale=scale if hasattr(scale,'__len__')else(scale,)*3
    record=SOURCE[slug]
    for o in meshes:
        old=o.name;world=o.matrix_world.copy();o.data=o.data.copy();o.data.transform(world);o.parent=r;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4)
        for c in list(o.users_collection):c.objects.unlink(o)
        col.objects.link(o);o['source_mesh_name']=old.split('.')[0];o.name='V3 '+slug+' / '+old
        o['source_asset']=slug;o['asset_license']=record['license'];o['asset_source']=record.get('source_page',record['url']);o['source_binary_sha256']=record['sha256'];o['derivation']='Imported licensed mesh; private editable copy.'
        if o.animation_data:o.animation_data_clear()
    for o in obs:
        if o.type!='MESH':bpy.data.objects.remove(o,do_unlink=True)
    r['source_asset']=slug;r['asset_license']=record['license'];r['front_axis']='-Y'
    return r,meshes

def mat(name,color,rough=.5,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m

def fabric(name,color):
    m=mat(name,color,.88);n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF');p.inputs['Sheen Weight'].default_value=.18
    tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=430;tex.inputs['Detail'].default_value=2;b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.16;b.inputs['Distance'].default_value=.0015;l.new(tex.outputs['Fac'],b.inputs['Height']);l.new(b.outputs[0],p.inputs['Normal']);return m

def assign(obs,m):
    for o in obs:
        o.data.materials.clear();o.data.materials.append(m)

def monochrome(obs,low=(.012,.013,.014),high=(.07,.075,.08),rough=.5,metal=.05):
    # Desaturate existing albedo while preserving its normal/roughness detail.
    done={}
    for o in obs:
        for slot in o.material_slots:
            old=slot.material
            if not old:continue
            if old.name in done:slot.material=done[old.name];continue
            m=old.copy();m.name='V3 monochrome '+old.name;done[old.name]=m;slot.material=m
            if not m.use_nodes:continue
            n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
            if not p:continue
            if p.inputs['Base Color'].is_linked:
                src=p.inputs['Base Color'].links[0].from_socket;bw=n.new('ShaderNodeRGBToBW');r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].color=(*low,1);r.color_ramp.elements[1].color=(*high,1);l.new(src,bw.inputs[0]);l.new(bw.outputs[0],r.inputs[0]);l.new(r.outputs[0],p.inputs['Base Color'])
            else:p.inputs['Base Color'].default_value=(*high,1)
            p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
            o['derivation']='Licensed source geometry/UV/normal detail retained; albedo remapped to reference neutral range.'

def mesh(root,name,verts,faces,m,smooth=False):
    d=bpy.data.meshes.new('V3 '+name);d.from_pydata(verts,[],faces);d.update();o=bpy.data.objects.new('V3 '+name,d);root.users_collection[0].objects.link(o);o.parent=root
    if m:d.materials.append(m)
    for p in d.polygons:p.use_smooth=smooth
    o['source_asset']='INTERIOR_V3_CUSTOM';o['asset_license']='Authored for this project under user hybrid authorization';o['derivation']='Authored furniture/detail geometry, no reference texture.';return o

def box(root,name,loc,size,m,bevel=.01):
    x,y,z=[v/2 for v in size];vv=[(loc[0]+a*x,loc[1]+b*y,loc[2]+c*z)for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    o=mesh(root,name,vv,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    if bevel:
        b=o.modifiers.new('Soft manufactured corners','BEVEL');b.width=bevel;b.segments=3;n=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL');n.keep_sharp=True
    return o

def cylinder(root,name,a,b,r,m,seg=48):
    a,b=Vector(a),Vector(b);direction=(b-a).normalized();u=direction.cross(Vector((0,0,1)))
    if u.length<.01:u=direction.cross(Vector((0,1,0)))
    u.normalize();v=direction.cross(u);vv=[]
    for c in (a,b):
        for i in range(seg):vv.append(c+r*(u*math.cos(math.tau*i/seg)+v*math.sin(math.tau*i/seg)))
    ff=[(i,(i+1)%seg,(i+1)%seg+seg,i+seg)for i in range(seg)]+[tuple(range(seg-1,-1,-1)),tuple(range(seg,2*seg))]
    o=mesh(root,name,vv,ff,m,True)
    for p in o.data.polygons:
        if len(p.vertices)>4:p.use_smooth=False
    be=o.modifiers.new('Edge bevel','BEVEL');be.width=min(.003,r*.08);be.segments=2;return o

def tube(root,name,points,r,m,seg=10):
    vv=[];pp=[Vector(p)for p in points]
    for i,p in enumerate(pp):
        d=(pp[min(i+1,len(pp)-1)]-pp[max(i-1,0)]).normalized();u=d.cross(Vector((0,0,1)))
        if u.length<.01:u=d.cross(Vector((0,1,0)))
        u.normalize();v=d.cross(u)
        for j in range(seg):vv.append(p+r*(u*math.cos(math.tau*j/seg)+v*math.sin(math.tau*j/seg)))
    ff=[(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j)for i in range(len(pp)-1)for j in range(seg)]
    return mesh(root,name,vv,ff,m,True)

def text(root,name,body,pos,size,m,normal=(0,-1,0)):
    d=bpy.data.curves.new('V3 '+name,'FONT');d.body=body;d.size=size;d.align_x='CENTER';d.align_y='CENTER';d.extrude=.0001;d.materials.append(m);o=bpy.data.objects.new('V3 '+name,d);root.users_collection[0].objects.link(o);o.parent=root;o.location=pos;n=Vector(normal);v=Vector((0,0,1));u=v.cross(n);o.rotation_euler=Matrix((u,v,n)).transposed().to_euler();o['source_asset']='INTERIOR_V3_CUSTOM';o['asset_license']='Authored project label';return o

def objects(root):return [o for o in root.children_recursive if o.type in ('MESH','FONT','CURVE')]

def build_bed(col=None):
    col=col or collection('INTERIOR_V3_BED');root=anchor('V3 BED ANCHOR',col);src,obs=source('rumpled-single-bed',col,root)
    duvet_mat=fabric('V3 rumpled medium grey duvet',(.16,.17,.18));sheet_mat=fabric('V3 light grey bedding',(.36,.37,.38));pillow_mat=fabric('V3 soft pale grey pillows',(.40,.41,.42));black=mat('V3 channel leather black bed',(.012,.014,.015),.46,.04)
    for o in list(obs):
        n=o['source_mesh_name']
        if n!='mattress':bpy.data.objects.remove(o,do_unlink=True);continue
        if n=='mattress':
            for v in o.data.vertices:v.co.x*=1.75;v.co.z=.08+(v.co.z-.255)*2.3
            assign([o],sheet_mat)
        o['derivation']='Licensed mattress reshaped to double bed. Original pointed pillows and torn duvet rejected after actual R01 render; authored bedding added under hybrid scope.'
    box(root,'low padded bed platform',(0,0,.04),(1.98,2.25,.08),black,.018)
    make_duvet(root,duvet_mat)
    for side in (-1,1):
        make_pillow(root,f'{side} upright back pillow',(side*.41,1.035,.555),(.70,.49,.18),pillow_mat,rx=math.pi/2-.13,rz=side*.04)
        make_pillow(root,f'{side} loose front pillow',(side*.41,.53,.403),(.66,.43,.18),pillow_mat,rx=.06,rz=side*.10)
    # Low continuous floor platform and a gently raked channel headboard.
    back=box(root,'raked black bed headboard',(0,1.105,.48),(1.96,.08,.86),black,.02)
    back.data.transform(Matrix.Translation((0,1.105,.48))@Matrix.Rotation(-.13,4,'X')@Matrix.Translation((0,-1.105,-.48)))
    seam=mat('V3 bed recessed seams',(.004,.0045,.005),.58)
    for i in range(-4,5):
        x=i*.205;tube(root,'headboard stitched vertical '+str(i),[(x,1.062+(.10-.48)*.13,.10),(x,1.062,.48),(x,1.062+(.88-.48)*.13,.88)],.0023,seam,6)
    for j,z in enumerate((.31,.52,.72)):
        yy=1.062+(z-.48)*.13;tube(root,'headboard horizontal seam '+str(j),[(-.94,yy,z),(.94,yy,z)],.002,seam,6)
    root['orientation']='Head +Y, foot -Y, centered floor anchor';root['observed_pillows']=4
    return {'root':root,'objects':objects(root),'anchors':{'headboard':back},'source_models':['rumpled-single-bed']}

def make_pillow(root,name,loc,size,m,rx=0,rz=0):
    a,b,t=size[0]/2,size[1]/2,size[2]/2;nu=36;nv=28;verts=[]
    for side in (1,-1):
        for j in range(nv+1):
            v=-1+2*j/nv
            for i in range(nu+1):
                u=-1+2*i/nu;x=a*u*(1-.11*abs(v)**8);y=b*v*(1-.11*abs(u)**8)
                dome=max(0,(1-abs(u)**3.4)*(1-abs(v)**3.4))**.56
                folds=(.0005 if 'chair' in name else .005)*math.sin(u*31+v*8)*(abs(v)**7)+(.0004 if 'chair' in name else .004)*math.sin(v*27-u*5)*abs(u)**7
                z=side*(.004+t*dome)+folds
                verts.append((x,y,z))
    layer=(nu+1)*(nv+1);faces=[]
    for k in range(2):
        for j in range(nv):
            for i in range(nu):a0=k*layer+j*(nu+1)+i;q=(a0,a0+1,a0+nu+2,a0+nu+1);faces.append(q if k==0 else tuple(reversed(q)))
    edge=list(range(nu+1))+[j*(nu+1)+nu for j in range(1,nv+1)]+[nv*(nu+1)+i for i in range(nu-1,-1,-1)]+[j*(nu+1)for j in range(nv-1,0,-1)]
    for j,a0 in enumerate(edge):b0=edge[(j+1)%len(edge)];faces.append((a0,b0,b0+layer,a0+layer))
    o=mesh(root,name,verts,faces,m,True);o.location=loc;o.rotation_euler=(rx,0,rz)
    seam_points=[verts[i]for i in edge]+[verts[edge[0]]];seam=tube(root,name+' sewn edge',seam_points,.0017,m,6);seam.location=loc;seam.rotation_euler=(rx,0,rz);return o

def make_duvet_analytic_rejected(root,m):
    # High-density continuous cloth surface with broad relaxed folds, gathered
    # edge pleats, a turned-back upper edge and gravity-shaped hanging sides.
    # Deterministic geometry; no simulation needed during production rendering.
    nx=150;ny=126;verts=[];rng=random.Random(5357)
    creases=[(rng.uniform(-.92,.92),rng.uniform(-1.02,.51),rng.uniform(-math.pi,math.pi),rng.uniform(.012,.035),rng.uniform(.12,.48),rng.uniform(.003,.016))for _ in range(42)]
    for j in range(ny+1):
        y=-1.08+1.60*j/ny
        for i in range(nx+1):
            x=-.94+1.88*i/nx;ex=max(0,abs(x)-.77);ey=max(0,-y-.94)
            drop=.88*ex+1.0*ey
            macro=.014*math.sin(4.2*x+1.2*y)+.009*math.sin(8.8*y-3*x)
            fold1=.045*math.exp(-((y-.34-.035*math.sin(x*4))/.07)**2)
            fold2=.026*math.exp(-((y+.63-.13*math.sin(x*2.7))/.045)**2)
            pleat=0
            for cx,cy,angle,width,length,height in creases:
                dx=x-cx;dy=y-cy;along=dx*math.cos(angle)+dy*math.sin(angle);across=-dx*math.sin(angle)+dy*math.cos(angle)+.04*math.sin(along*5)
                pleat+=height*math.exp(-(across/width)**2-(along/length)**4)
            z=max(.07,.315-drop+macro+fold1+fold2+pleat)
            xx=x+.003*math.sin(13*y+1.3)*(abs(x)/.94)**8;yy=y+.005*math.sin(11*x+.7)*(max(0,-y)/1.08)**7
            verts.append((xx,yy,z))
    faces=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i)for j in range(ny)for i in range(nx)]
    o=mesh(root,'relaxed rumpled grey duvet',verts,faces,m,True);so=o.modifiers.new('Quilt thickness','SOLIDIFY');so.thickness=.009
    su=o.modifiers.new('Smooth cloth folds','SUBSURF');su.levels=1;su.render_levels=1
    return o

def make_duvet(root,m):
    import numpy as np,hashlib
    cache=HERE/'derived_assets/bed_duvet_simulation_v4.npz'
    if not cache.exists():raise RuntimeError('Missing authored cloth cache: '+str(cache)+'; run bake_bed_cloth_v4.py or restore the verified derived asset.')
    data=np.load(cache);verts=data['vertices'].copy();verts[:,1]=verts[:,1]*.88-.105;verts[:,2]=np.maximum(verts[:,2],.094);o=mesh(root,'physically settled grey duvet',verts.tolist(),data['faces'].tolist(),m,True)
    o['derivation']='Authored cloth simulation, 52 frames against rounded mattress/platform; baked editable geometry fitted to source mattress/pillows and projected onto platform contact. No reference-image texture.';o['mesh_cache_sha256']=hashlib.sha256(cache.read_bytes()).hexdigest()
    sub=o.modifiers.new('Smooth physical cloth','SUBSURF');sub.levels=2;sub.render_levels=2;so=o.modifiers.new('Heavy duvet shell thickness','SOLIDIFY');so.thickness=.012
    return o

def screen_material():
    # Mathematically authored fan-fold wallpaper, generated from coordinates.
    # No image-generation service or reference frame contributes pixels.
    import numpy as np
    w,h=768,480;u,v=np.meshgrid(np.linspace(0,1,w),np.linspace(0,1,h));height=np.zeros((h,w),dtype=np.float32)
    # Broad irregular overlapping ridges, shaded by their surface normals.
    # This replaces the rejected periodic colour stripes with actual analytic
    # folded-surface lighting, still authored entirely from coordinates.
    for group,(cx,phase) in enumerate(((-.12,.15),(.29,1.10),(.72,2.15))):
        for k in range(3):
            center=cx+.12*k*(1.18-.28*v)+.17*np.sin(v*1.8+phase)+.025*np.sin(v*5.3+k*.8+phase)
            width=.042+.016*(1+np.sin(v*3.8+phase+k))
            amp=.13+.075*np.cos(v*2.6+phase+k*.7)**2
            height+=amp*np.exp(-((u-center)/width)**2)
    dy,dx=np.gradient(height,1/(h-1),1/(w-1));normal=np.stack([-dx*.19,-dy*.19,np.ones_like(dx)],axis=2);normal/=np.linalg.norm(normal,axis=2)[...,None]
    light=np.array([-.48,-.35,1]);light=light/np.linalg.norm(light);diff=np.clip(np.sum(normal*light,axis=2),0,1)
    half=np.array([-.24,-.175,1]);half=half/np.linalg.norm(half);spec=np.clip(np.sum(normal*half,axis=2),0,1)**18
    hnorm=np.clip(height/.22,0,1);white=np.clip(.43*spec+.60*hnorm*np.clip((v-.12)/.88,0,1),0,1)
    base=np.array([.018,.29,.32])[None,None,:]*(.30+.70*diff[...,None]);ribbon=base*(1-white[...,None])+np.array([.86,.91,.90])[None,None,:]*white[...,None]
    alpha=np.clip(height/.045,0,1)[...,None];rgb=np.array([.80,.85,.85])[None,None,:]*(1-alpha)+ribbon*alpha
    rgba=np.concatenate([rgb,np.ones((h,w,1),dtype=np.float32)],axis=2);im=bpy.data.images.new('V3 own mathematical teal fan wallpaper',width=w,height=h,alpha=True);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(rgba.astype(np.float32).ravel());im.update();im.pack()
    m=bpy.data.materials.new('V3 authored teal folded desktop');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear();out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');em.inputs[1].default_value=.8;tex=n.new('ShaderNodeTexImage');tex.image=im;tex.interpolation='Linear';l.new(tex.outputs['Color'],em.inputs[0]);l.new(em.outputs[0],out.inputs['Surface']);return m

def build_monitor(col,parent,screen_mat):
    root,obs=source('desktop-monitor',col,parent,loc=(0,.10,.76))
    plastic=mat('V3 monitor satin charcoal',(.014,.017,.019),.42,.12)
    for o in list(obs):
        n=o['source_mesh_name']
        if n in ('cables','stand'):bpy.data.objects.remove(o,do_unlink=True);continue
        # Both display shell and screen get the same actual curvature.
        bm=bmesh.new();bm.from_mesh(o.data)
        es=[e for e in bm.edges if e.calc_length()>.025];bmesh.ops.subdivide_edges(bm,edges=es,cuts=12,use_grid_fill=True)
        for v in bm.verts:
            v.co.x*=1.50;v.co.z*=1.12
            v.co.y-=.28*v.co.x*v.co.x
            if n=='screen':v.co.y=-.065-.28*v.co.x*v.co.x
        if n=='display':
            # The source includes front cover triangles across the panel. Open
            # that central face area so it cannot obscure the luminous screen.
            bad=[]
            for f in bm.faces:
                c=f.calc_center_median()
                if c.y+.28*c.x*c.x<0:bad.append(f)
            bmesh.ops.delete(bm,geom=bad,context='FACES')
        bm.to_mesh(o.data);bm.free();assign([o],screen_mat if n=='screen'else plastic)
        if n=='screen':
            uv=o.data.uv_layers.new(name='V3 authored screen mapping')
            for poly in o.data.polygons:
                for li in poly.loop_indices:
                    v=o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x+.4485)/.897,(v.z-.1456)/.3763)
            o.data.uv_layers.active=uv
        o['derivation']='Licensed monitor back/display curved together; own explicit screen UV; source opaque front cover replaced by continuous authored bezel.'
    # Continuous clean front bezel follows the same curvature at every edge.
    bezel_verts=[];bezel_faces=[]
    for xa,xb,za,zb in [(-.468,-.448,.126,.536),(.448,.468,.126,.536),(-.448,.448,.126,.146),(-.448,.448,.522,.536)]:
        start=len(bezel_verts);nseg=40
        for i in range(nseg+1):
            x=xa+(xb-xa)*i/nseg
            for z in (za,zb):bezel_verts.append((x,-.078-.28*x*x,z))
        bezel_faces.extend([(start+2*i,start+2*i+2,start+2*i+3,start+2*i+1)for i in range(nseg)])
    bez=mesh(root,'continuous curved monitor bezel',bezel_verts,bezel_faces,plastic,True);mod=bez.modifiers.new('Bezel depth','SOLIDIFY');mod.thickness=.018
    steel=mat('V3 crescent monitor foot grey',(.13,.15,.16),.3,.5)
    box(root,'monitor narrow upright',(0,.055,.14),(.035,.035,.28),steel,.008)
    pts=[(.21*math.cos(i*math.pi/32),-.018-.12*math.sin(i*math.pi/32),.013)for i in range(33)]
    tube(root,'monitor crescent foot',pts,.014,steel,12)
    return root

def build_desk(col=None):
    col=col or collection('INTERIOR_V3_DESK');root=anchor('V3 DESK ANCHOR',col);table,obs=source('office-desk',col,root)
    grey=mat('V3 desktop neutral graphite',(.155,.165,.17),.46,.12);legs=mat('V3 T leg powder coated steel',(.085,.095,.10),.38,.5);black=mat('V3 accessory black',(.008,.009,.01),.4,.08);white=mat('V3 white desk accessories',(.66,.67,.65),.48)
    # Keep the rounded imported desktop itself. Remove the original legs,
    # monitor and accessories; the reference's T legs/arrangement are authored.
    for o in list(obs):
        if o['source_mesh_name']=='screen':bpy.data.objects.remove(o,do_unlink=True);continue
        bm=bmesh.new();bm.from_mesh(o.data);bad=[f for f in bm.faces if not all(.705<v.co.z<.785 for v in f.verts)];bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(o.data);bm.free()
        for v in o.data.vertices:v.co.x*=1.18
        assign([o],grey);o['derivation']='Source desktop geometry retained; original arrangement removed; reference T legs and own desk details added.'
    # Source top is nominally .75 m. This slim secondary slab closes any source
    # face fragments at the extraction boundary without raising the surface.
    box(root,'desktop underside stiffener',(0,0,.733),(1.64,.68,.027),grey,.018)
    for x in (-.62,.62):
        box(root,'desk T vertical '+str(x),(x,0,.367),(.072,.075,.716),legs,.007)
        box(root,'desk T foot '+str(x),(x,0,.024),(.09,.64,.048),legs,.009)
    sm=screen_material();monitor=build_monitor(col,root,sm)
    for x in (-.67,.67):
        sp,os=source('bookshelf-speaker',col,root,loc=(x,.08,.761),scale=.83);monochrome(os,(.004,.005,.006),(.035,.038,.04),.42,.1)
    # Thin white input pad with restrained key rows, and the matching mouse.
    box(root,'white slim keyboard',(.07,-.19,.779),(.52,.20,.018),white,.014)
    keymat=mat('V3 keycap ivory',(.58,.59,.58),.65)
    for row in range(4):
        for k in range(14):box(root,f'keyboard key {row}-{k}',(-.167+k*.036,-.25+row*.038,.791),(.030,.031,.006),keymat,.003)
    mouse=box(root,'white mouse',(.40,-.13,.784),(.065,.105,.035),white,.025)
    phone,ph=source('smartphone',col,root,loc=(-.53,-.06,.762));phone.rotation_euler[0]=-.22
    for o in ph:
        if o['source_mesh_name']=='screen':
            assign([o],sm);uv=o.data.uv_layers.new(name='V3 own phone wallpaper UV')
            for poly in o.data.polygons:
                for li in poly.loop_indices:
                    c=o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((c.x+.036)/.072,c.z/.15)
            o.data.uv_layers.active=uv
    book,bo=source('lying-book-stack',col,root,loc=(-.41,-.25,.76),scale=(1.1,1,.28),rz=.06);monochrome(bo,(.015,.017,.018),(.58,.59,.57),.65)
    # Second flat green notebook/tablet to the right.
    green=mat('V3 muted green notebook',(.10,.20,.18),.52)
    box(root,'right green notebook',(.57,.005,.778),(.23,.17,.018),green,.006)
    # A small white pencil cup with actual inner cavity and several pens.
    make_cup(root,(-.56,-.29,.76),white,black)
    plant,pl=source('potted-houseplant',col,root,loc=(.56,.08,.76),scale=.15)
    for ob in list(pl):
        if ob['source_mesh_name']=='leaves':bpy.data.objects.remove(ob,do_unlink=True)
    # Compact grasslike leaves beside the speaker; deterministic analytic blades.
    grass=mat('V3 small desk grass',(.14,.24,.045),.8);pot=mat('V3 small black plant pot',(.025,.032,.027),.65)
    for j in range(20):
        a=j*2.39996;r=.02*math.sqrt((j+.5)/20);cx=.56+r*math.cos(a);cy=.08+r*math.sin(a);h=.05+.025*(.5+.5*math.sin(j*1.72));tip=(cx+.028*math.cos(a),cy+.028*math.sin(a),.822+h)
        mesh(root,'grass blade '+str(j),[(cx-.003,cy,.82),(cx+.003,cy,.82),tip],[(0,1,2)],grass)
    chair,ch=source('office-chair',col,root,loc=(1.04,-.68,0),rz=-.50);monochrome(ch,(.006,.007,.008),(.035,.038,.04),.53,.09)
    # The source's narrow mesh back/seat is replaced by thick contoured
    # upholstery; its actual five-star base, gas lift and casters remain intact.
    for ob in list(ch):
        if ob['source_mesh_name']=='seat_mesh':bpy.data.objects.remove(ob,do_unlink=True)
    leather=fabric('V4 contoured black chair leather',(.014,.016,.018));lp=leather.node_tree.nodes.get('Principled BSDF');lp.inputs['Roughness'].default_value=.48;lp.inputs['Sheen Weight'].default_value=.08
    make_pillow(chair,'thick contoured chair seat',(0,-.015,.485),(.56,.54,.13),leather,rx=.03)
    make_pillow(chair,'contoured full height chair back',(0,.255,.86),(.55,.63,.18),leather,rx=math.pi/2-.12)
    make_pillow(chair,'chair upper padded head zone',(0,.172,1.07),(.44,.23,.07),leather,rx=math.pi/2-.12)
    armframe=mat('V4 continuous black arm frame',(.012,.014,.016),.38,.15);armpad=mat('V3 chair padded armrest',(.015,.017,.018),.56)
    for s in (-1,1):
        armpts=[(s*.22,-.13,.43),(s*.30,-.25,.60),(s*.30,-.25,.71),(s*.30,-.18,.74),(s*.30,.18,.74),(s*.29,.25,.68),(s*.22,.23,.43)]
        tube(chair,'curved chair arm '+str(s),smooth_points(armpts),.021,armframe,12)
        box(chair,'chair arm pad '+str(s),(s*.30,-.02,.768),(.085,.38,.045),armpad,.017)
    root['orientation']='Desk front -Y; monitor at +Y; chair is independent child anchor on right.'
    return {'root':root,'objects':objects(root),'anchors':{'chair':chair,'monitor':monitor,'phone':phone,'table':table},'source_models':['office-desk','desktop-monitor','bookshelf-speaker','smartphone','lying-book-stack','potted-houseplant','office-chair']}

def smooth_points(points):
    p=[Vector(points[0])]+list(map(Vector,points))+[Vector(points[-1])];out=[]
    for i in range(1,len(p)-2):
        for j in range(6):
            t=j/6;out.append(.5*((2*p[i])+(-p[i-1]+p[i+1])*t+(2*p[i-1]-5*p[i]+4*p[i+1]-p[i+2])*t*t+(-p[i-1]+3*p[i]-3*p[i+1]+p[i+2])*t*t*t))
    out.append(p[-2]);return out

def make_cup(root,p,white,black):
    x,y,z=p;seg=40;vv=[]
    for zz,r in ((z,.026),(z+.06,.028),(z+.06,.023),(z+.008,.021)):
        for i in range(seg):vv.append((x+r*math.cos(math.tau*i/seg),y+r*math.sin(math.tau*i/seg),zz))
    ff=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i)for j in range(3)for i in range(seg)]+[tuple(range(3*seg,4*seg))]
    mesh(root,'white pencil cup',vv,ff,white,True)
    for j in range(5):
        a=j*2.4;start=(x+.012*math.cos(a),y+.012*math.sin(a),z+.015);end=(x+.023*math.cos(a),y+.023*math.sin(a),z+.105+.012*math.sin(j))
        cylinder(root,'desk pen '+str(j),start,end,.0022,black,10)

def round_dumbbell(root,name,loc,weight,radius=.085,rotation=0,polished=False):
    sub=anchor('V3 '+name,root.users_collection[0],root,loc,rotation);rubber=mat('V3 '+name+' black rubber',(.012,.014,.015),.36,.08);steel=mat('V3 '+name+' steel',(.37,.40,.43),.24,.9);ink=mat('V3 '+name+' label',(.58,.60,.59),.55)
    cylinder(sub,name+' knurled handle',(0,-.10,0),(0,.10,0),.012,steel,32)
    for s in (-1,1):
        cylinder(sub,name+' round weight '+str(s),(0,s*.087,0),(0,s*.143,0),radius,rubber,64)
        cylinder(sub,name+' end cap '+str(s),(0,s*.143,0),(0,s*.146,0),radius*.82,rubber,64)
        if not polished:
            pts=[(radius*.75*math.cos(i*math.tau/48),s*.148,radius*.75*math.sin(i*math.tau/48))for i in range(49)]
            tube(sub,name+' round end label ring '+str(s),pts,.0012,ink,6);text(sub,name+' weight label '+str(s),str(weight),(0,s*.150,0),radius*.64,ink,normal=(0,s,0))
    return sub

def plate(root,name,loc,material,radius=.22,thick=.036):
    # Three hand-grip openings are actual holes between hub, spokes and rim.
    r0=.030;rh=.065;ri=radius*.77;seg=64;verts=[];faces=[]
    def ring(inner,outer):
        start=len(verts)
        for xx,rr in ((-thick/2,outer),(-thick/2,inner),(thick/2,inner),(thick/2,outer)):
            for j in range(seg):verts.append((loc[0]+xx,loc[1]+rr*math.cos(math.tau*j/seg),loc[2]+rr*math.sin(math.tau*j/seg)))
        for k in range(4):
            for j in range(seg):faces.append((start+k*seg+j,start+k*seg+(j+1)%seg,start+((k+1)%4)*seg+(j+1)%seg,start+((k+1)%4)*seg+j))
    ring(r0,rh);ring(ri,radius)
    ob=mesh(root,name+' rim and hub',verts,faces,material,True)
    for j in range(3):
        theta=j*math.tau/3;uy,uz=math.cos(theta),math.sin(theta);vy,vz=-uz,uy;vv=[]
        for xx in (-thick/2,thick/2):
            for rr,ww in ((rh,-.022),(ri,-.025),(ri,.025),(rh,.022)):vv.append((loc[0]+xx,loc[1]+rr*uy+ww*vy,loc[2]+rr*uz+ww*vz))
        sp=mesh(root,name+' spoke '+str(j),vv,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],material);b=sp.modifiers.new('Rounded cast edges','BEVEL');b.width=.006;b.segments=3
    return ob

def build_gym(col=None):
    col=col or collection('INTERIOR_V3_GYM');root=anchor('V3 GYM ANCHOR',col);rack,ro=source('power-rack',col,root,loc=(.35,.10,.018));monochrome(ro,(.004,.005,.006),(.045,.05,.055),.32,.45)
    chrome=mat('V3 gym polished bar steel',(.42,.45,.48),.22,.95)
    bars=[o for o in ro if o['source_mesh_name']=='barbell_mesh']
    for ob in bars:
        ob.data.materials.append(chrome);slot=len(ob.data.materials)-1
        for p in ob.data.polygons:
            c=p.center
            radial=math.hypot(c.y+.4475,c.z-1.4)
            if radial<.028:p.material_index=slot
    bench,bo=source('weight-bench',col,root,loc=(.35,-.55,.012),scale=(1.2,1,1));monochrome(bo,(.006,.007,.008),(.045,.048,.05),.52,.1)
    dumb,do=source('dumbbell-rack',col,root,loc=(-1.35,.03,.012),scale=(.84,.65,1));monochrome(do,(.004,.005,.006),(.04,.045,.048),.40,.35)
    for ob in list(do):
        if ob['source_mesh_name']!='dumbbell-rack_frame':bpy.data.objects.remove(ob,do_unlink=True)
    # Eight round dumbbells, front-facing weight labels, two source rack tiers.
    for row,weights in enumerate(((10,12,12,14),(4,6,6,10))):
        for i,w in enumerate(weights):
            r=.076+w*.0012;round_dumbbell(root,f'rack dumbbell {row}-{i}',(-1.74+i*.26,-.015 if row==0 else .15,.48 if row==0 else .88),w,r)
    # A second lower barbell and vertical stored bars match the two-tier setup.
    cylinder(root,'lower rack barbell',(-.75,-.40,.94),(1.45,-.40,.94),.014,chrome,48)
    weights=mat('V3 cast black plate',(.009,.011,.012),.33,.5)
    for x in (-.42,1.12):
        plate(root,'lower bar grip weight '+str(x),(x,-.40,.94),weights)
    for side in (-1,1):
        for j in range(3):plate(root,f'loaded upper stack {side}-{j}',(.35+side*(.67+.047*j),-.3475,1.418),weights,.225,.038)
        for level,z in enumerate((.46,1.02,1.59)):
            cylinder(root,f'actual storage peg {side}-{level}',(.35+side*.58,.49,z),(.35+side*1.02,.49,z),.014,weights,24)
            for j in range(2):plate(root,f'stored side stack {side}-{level}-{j}',(.35+side*(.79+.045*j),.49,z),weights,.20,.035)
    for x,h in ((-.25,1.95),(-.46,1.82)):
        cylinder(root,'stored vertical bar '+str(x),(x,.44,.03),(x,.44,h),.012,chrome,32)
    # Proper separate mat tiles with shallow joints, no reference-image surface.
    rubber=mat('V3 dense black rubber floor mat',(.022,.025,.027),.89)
    for i in range(8):
        for j in range(6):box(root,f'rubber tile {i}-{j}',(-2.06+i*.5,-1.22+j*.5,.006),(.497,.497,.012),rubber,.001)
    for i,p in enumerate(((-.37,-1.02,.086),(-.09,-.85,.086))):round_dumbbell(root,'loose floor dumbbell '+str(i),p,6,.074,rotation=.45+i*.3,polished=True)
    wallbracket=anchor('V3 optional wall pull-up bracket',col,root,loc=(-1.12,1.02,2.85))
    for x in (-.38,.38):
        box(wallbracket,'wall pull-up mounting plate '+str(x),(x,0,-.20),(.04,.04,.44),weights,.004)
        tube(wallbracket,'wall pull-up support '+str(x),[(x,0,-.36),(x,-.36,0),(x,0,0)],.018,weights,10)
    cylinder(wallbracket,'wall pull-up crossbar',(-.55,-.36,0),(.55,-.36,0),.017,weights,32)
    root['orientation']='Cage opens -Y; round dumbbell rack at left; bench extends foreground; floor mat included.'
    return {'root':root,'objects':objects(root),'anchors':{'cage':rack,'bench':bench,'dumbbell_rack':dumb,'wall_pullup':wallbracket},'source_models':['power-rack','weight-bench','dumbbell-rack']}

def stage_highfive_foreground(gym):
    """Keep the final action lane clear using physical equipment placement.

    Risk01 placed the lens immediately behind the dumbbell stand: its upright
    hid the friend's feet. Move the intact stand along the gym wall, with all
    its weights, and keep the two loose weights low on the actual rubber mat.
    The source meshes, floor level and the character matrices remain intact.
    """
    delta=Vector((-.30,-1.00,0))
    gym['anchors']['dumbbell_rack'].location+=delta
    for ob in bpy.context.scene.objects:
        if ob.type=='EMPTY' and ob.name.startswith('V3 rack dumbbell '):
            ob.location+=delta
    bpy.context.view_layer.update()
    for i,location in enumerate([(-1.87840724,15.57412243,.09),
                                 (-2.16338968,15.46470642,.09)]):
        ob=bpy.data.objects.get('V3 loose floor dumbbell '+str(i))
        if ob:
            matrix=ob.matrix_world.copy();matrix.translation=location;ob.matrix_world=matrix
            ob['r03_staging']='Low loose weight on rubber mat; clear high-five feet and foreground action lane'
    gym['anchors']['dumbbell_rack']['r03_staging']='Intact loaded rack shifted along wall by(-.30,-1.00,0); checked against wall and action projection'
    return gym

def build_interiors():
    return {'bed':build_bed(),'desk':build_desk(),'gym':build_gym()}
