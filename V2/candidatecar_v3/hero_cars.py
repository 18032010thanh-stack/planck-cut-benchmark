"""Editable licensed car sources and authored corrections for the single V2 film.

The user changed the production scope: this module is deliberately hybrid.
Imported originals remain untouched on disk. Authored geometry is labelled.
Canonical car coordinates are metres, front -Y, floor Z=0, wheel centres X±.
"""
import bpy, math, json
import bmesh
from mathutils import Vector, Matrix
from pathlib import Path

HERE=Path(__file__).resolve().parent
ASSETS=HERE.parent/'assets'
SOURCES={
 'nissan_gtr_r35':{'path':ASSETS/'decoded/nissan_gtr_r35.glb','license':'CC-BY-4.0','author':'Black Snow','url':'https://sketchfab.com/3d-models/nissan-skyline-gtr-r35-7b142ea3376e4811a326256c59bbc7a2'},
 'honda_nsx_1990':{'path':ASSETS/'honda_nsx_1990.glb','license':'CC-BY-4.0','author':'Lexyc16','url':'https://sketchfab.com/3d-models/honda-nsx-1990-1cc15628a00a4739a6b6c01128927c8d'},
}

def import_source(slug,collection=None):
    src=SOURCES[slug]; before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(src['path']))
    obs=[o for o in bpy.data.objects if o not in before]
    for o in obs:
        if o.animation_data:o.animation_data_clear()
    bpy.context.view_layer.update()
    meshes=[o for o in obs if o.type=='MESH']
    pts=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
    lo=Vector([min(p[i] for p in pts)for i in range(3)])
    hi=Vector([max(p[i] for p in pts)for i in range(3)])
    scale=1 if slug=='nissan_gtr_r35' else 4.42/(hi.y-lo.y)
    # Explicitly normalize the imported geometry rather than nesting hidden roots.
    # The R35 source already uses metres and front -Y.
    norm=Matrix.Scale(scale,4)@Matrix.Translation(Vector((-(lo.x+hi.x)/2,-(lo.y+hi.y)/2,-lo.z)))
    col=collection or bpy.context.scene.collection
    root=bpy.data.objects.new('V3_GTR' if slug=='nissan_gtr_r35' else 'V3_NSX',None);col.objects.link(root)
    for o in meshes:
        o.data=o.data.copy();o.data.transform(norm@o.matrix_world);o.parent=root;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4)
        for old in list(o.users_collection):old.objects.unlink(o)
        col.objects.link(o)
        o['source_asset']=slug;o['asset_source']=src['url'];o['asset_license']=src['license'];o['source_author']=src['author'];o['v3_derivation']='Licensed source geometry imported; metres, front -Y, floor normalized.'
    for o in obs:
        if o.type!='MESH':bpy.data.objects.remove(o,do_unlink=True)
    root['asset_source']=src['url'];root['source_asset']=slug;root['asset_license']=src['license'];root['front_axis']='-Y';root['normalized_source_bounds']=[list(lo),list(hi)];root['source_normalization_scale']=scale
    return root,meshes

def principled(name,color,metallic=0,roughness=.4):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*color,1);b.inputs['Metallic'].default_value=metallic;b.inputs['Roughness'].default_value=roughness
    return m

def repaint_base(root,meshes):
    paint=principled(root.name+' silver paint',(.30,.305,.31),.68,.24)
    pb=paint.node_tree.nodes.get('Principled BSDF');pb.inputs['Coat Weight'].default_value=.32;pb.inputs['Coat Roughness'].default_value=.19
    for o in meshes:
        for s in o.material_slots:
            if s.material and s.material.name.split('.')[0]=='r35_paint':s.material=paint
    return paint

def build_gtr(collection=None,corrected=False):
    if collection is None:
        collection=bpy.data.collections.new('CAR_V3_R35');bpy.context.scene.collection.children.link(collection)
    root,meshes=import_source('nissan_gtr_r35',collection)
    paint=repaint_base(root,meshes)
    root['paint_material']=paint.name
    if corrected:correct_gtr(root,meshes)
    if corrected:
        discard_excluded_source_alternates(root,meshes)
        repair_painted_normals(root,paint)
    return root,[o for o in root.children_recursive if o.type in ('MESH','FONT')]

def repair_painted_normals(root,paint):
    """Recompute corner normals without moving/merging geometry or touching UVs.

    The decoded game mesh splits many coincident points and retains deliberate
    flat triangle normals. Angle-weighted coincident-corner smoothing is limited
    to each source-painted mesh and a 35-degree face crease. Separate body
    panels, vent walls and larger hard folds remain independent.
    """
    import hashlib
    import numpy as np
    cosine=math.cos(math.radians(35));records=[]
    for o in root.children_recursive:
        if o.type!='MESH' or o.get('source_asset')!='nissan_gtr_r35':continue
        if not any(slot.material==paint for slot in o.material_slots):continue
        if o.hide_render:continue
        m=o.data
        xyz=np.array([v.co[:] for v in m.vertices],dtype=np.float32)
        loops=np.array([loop.vertex_index for loop in m.loops],dtype=np.int32)
        spans=np.array([(p.loop_start,p.loop_total)for p in m.polygons],dtype=np.int32)
        uvbytes=b''.join(np.array([x.uv[:]for x in layer.data],dtype=np.float32).tobytes()for layer in m.uv_layers)
        before=hashlib.sha256(xyz.tobytes()+loops.tobytes()+spans.tobytes()+uvbytes).hexdigest()
        groups={};corner_normals=np.zeros((len(m.loops),3),dtype=float);weights=np.zeros(len(m.loops),dtype=float)
        for poly in m.polygons:
            ids=list(poly.loop_indices);normal=np.array(poly.normal[:],dtype=float)
            for k,li in enumerate(ids):
                vi=m.loops[li].vertex_index;p=np.array(m.vertices[vi].co[:],dtype=float)
                a=np.array(m.vertices[m.loops[ids[k-1]].vertex_index].co[:],dtype=float)-p
                b=np.array(m.vertices[m.loops[ids[(k+1)%len(ids)]].vertex_index].co[:],dtype=float)-p
                denom=np.linalg.norm(a)*np.linalg.norm(b)
                angle=math.acos(float(np.clip(np.dot(a,b)/denom,-1,1)))if denom>1e-16 else 0.
                corner_normals[li]=normal;weights[li]=angle
                groups.setdefault(tuple(np.round(p,6)),[]).append(li)
        smoothed=np.empty_like(corner_normals)
        for indices in groups.values():
            ii=np.array(indices,dtype=int);normals=corner_normals[ii];weight=weights[ii]
            for li in indices:
                allowed=normals@corner_normals[li]>=cosine
                direction=np.sum(normals[allowed]*weight[allowed,None],axis=0)
                size=float(np.linalg.norm(direction))
                smoothed[li]=direction/size if size>1e-12 else corner_normals[li]
        for poly in m.polygons:poly.use_smooth=True
        m.normals_split_custom_set(smoothed.tolist());m.update()
        after_xyz=np.array([v.co[:]for v in m.vertices],dtype=np.float32)
        after_loop=np.array([loop.vertex_index for loop in m.loops],dtype=np.int32)
        after_spans=np.array([(p.loop_start,p.loop_total)for p in m.polygons],dtype=np.int32)
        after_uv=b''.join(np.array([x.uv[:]for x in layer.data],dtype=np.float32).tobytes()for layer in m.uv_layers)
        after=hashlib.sha256(after_xyz.tobytes()+after_loop.tobytes()+after_spans.tobytes()+after_uv).hexdigest()
        if before!=after:raise RuntimeError('Paint-normal repair changed geometry/UV: '+o.name)
        o['normal_derivation']='35deg crease-limited angle-weighted normals over coincident source vertices within this painted panel; source positions/topology/UV unchanged.'
        o['geometry_uv_sha256_before_after']=before
        records.append({'mesh':o.name,'vertices':len(m.vertices),'polygons':len(m.polygons),'coincident_groups':len(groups),'geometry_uv_unchanged':True,'geometry_uv_sha256':before})
    root['paint_normal_repair']=json.dumps(records)

def correct_gtr(root,meshes):
    """A derived Nismo-like body kit, inferred from the supplied moving image.

    This is deliberately described as a visual reconstruction, not a licensed
    exact Nissan trim.  The untouched CC-BY source retains the mechanical body,
    cabin, tyres, headlight optics and glass.  The lower bumpers, ducts, wing,
    reflector details and perimeter lips are separately authored 3D surfaces.
    """
    import numpy as np
    paint=bpy.data.materials[root['paint_material']]
    carbon=carbon_material('V3 exposed fine carbon',(.012,.014,.016))
    black=principled('V3 deep intake black',(.004,.005,.006),.15,.3)
    satin=principled('V3 graphite wheel metal',(.018,.020,.022),.88,.22)
    chrome=principled('V3 optical polished aluminium',(.63,.66,.69),.96,.13)
    tail_reflector=principled('V4 unlit grey tail optical reflector',(.16,.17,.18),.86,.24)
    red=principled('V3 red painted lip',(.55,.004,.006),.22,.23)
    glass=principled('V3 clear optical lens',(.81,.86,.89),0,.055)
    gb=glass.node_tree.nodes.get('Principled BSDF');gb.inputs['Transmission Weight'].default_value=.98;gb.inputs['IOR'].default_value=1.46
    cab=principled('V3 cabin lightly smoked glass',(.13,.16,.18),0,.065)
    cb=cab.node_tree.nodes.get('Principled BSDF');cb.inputs['Transmission Weight'].default_value=.94;cb.inputs['IOR'].default_value=1.46
    # The reference body has smooth arches.  Remove the source's bolt-on kit,
    # preserving the original smooth body/fenders beneath it.
    for o in meshes:
        if 'fenderflare' in o.name or 'r35_bumper_F_specv' in o.name or 'r35_exhaust_LW' in o.name:
            o.hide_render=True;o.hide_viewport=True;o['v3_derivation']='Retained source alternate; excluded from film silhouette.'
        for slot in o.material_slots:
            if not slot.material:continue
            n=slot.material.name
            if n=='r35_glass':slot.material=cab
            if 'headlightglass' in o.name or 'taillightglass' in o.name:slot.material=glass
            if 'taillight_' in o.name:slot.material=tail_reflector
            if 'r35_wheel_05a' in o.name:slot.material=satin
    # Straighten front-wheel source assemblies around their measured rim axis.
    # The principal direction of least variance is the axle.  No guessed
    # deformation of tyre tread or wheel geometry is used.
    rim_objs=[o for o in meshes if 'r35_wheel_05a' in o.name]
    for rim in rim_objs:
        pts=np.array([v.co[:] for v in rim.data.vertices]);center=(pts.min(0)+pts.max(0))/2
        side=1 if center[0]>0 else -1;front=center[1]<0
        group=[]
        for ob in meshes:
            if not ('3_Wheel' in ob.name or 'r35_wheel_05a' in ob.name):continue
            pp=np.array([v.co[:] for v in ob.data.vertices]);cc=(pp.min(0)+pp.max(0))/2
            if (cc[0]>0)==(side>0) and (cc[1]<0)==front:group.append(ob)
        if front:
            vals,vecs=np.linalg.eigh(np.cov(pts.T));axis=vecs[:,np.argmin(vals)]
            if axis[0]<0:axis=-axis
            angle=-math.atan2(axis[1],axis[0]);rot=Matrix.Rotation(angle,4,'Z');pivot=Vector(center)
            transform=Matrix.Translation(Vector((-side*.025,0,0)))@Matrix.Translation(pivot)@rot@Matrix.Translation(-pivot)
        else:transform=Matrix.Translation(Vector((-side*.025,0,0)))
        for ob in group:ob.data.transform(transform);ob['v3_derivation']='Source wheel assembly straightened around measured axle and adjusted 25mm inward; black alloy material.'
    # Curved fascia coordinates wrap around the stock headlights and fenders.
    fy=lambda x,z:-2.382+.22*(abs(x)/.98)**2+.23*(z-.18)
    # Main centre intake: a continuous rim with a 19 cm deep recessed duct.
    center_outer=[(-.69,.60),(-.51,.69),(.51,.69),(.69,.60),(.57,.19),(.47,.145),(-.47,.145),(-.57,.19)]
    center_inner=[(-.60,.55),(-.48,.625),(.48,.625),(.60,.55),(.49,.23),(.43,.205),(-.43,.205),(-.49,.23)]
    fascia_ring(root,'sculpted centre bumper surround',center_outer,center_inner,fy,paint,.20,black)
    # Deep carbon splitter follows the entire curved front edge and returns
    # behind the front corners; its thickness and underside are real geometry.
    front_path=[(-.99,-1.87,.115),(-1.00,-2.08,.11),(-.94,-2.23,.108),(-.75,-2.35,.10),(-.48,-2.405,.098),(0,-2.43,.095),(.48,-2.405,.098),(.75,-2.35,.10),(.94,-2.23,.108),(1.00,-2.08,.11),(.99,-1.87,.115)]
    ribbon(root,'curved front splitter',front_path,.07,.028,carbon,axis='Y')
    tube(root,'continuous red front lip',front_path,.0085,red,segments=8)
    # Side ducts are inset into thick silver cheek volumes, not painted patches.
    for sign in (-1,1):
        side_outer=[(.60,.65),(.90,.67),(.97,.58),(.99,.20),(.88,.13),(.59,.15)]
        side_inner=[(.68,.54),(.875,.56),(.92,.50),(.915,.27),(.86,.235),(.67,.245)]
        outer=[(sign*x,z)for x,z in side_outer];inner=[(sign*x,z)for x,z in side_inner]
        if sign<0:outer.reverse();inner.reverse()
        fascia_ring(root,f'{sign} volumetric corner duct',outer,inner,fy,paint,.18,carbon)
        # Three angled cooling vanes set behind the opening.
        for zi in (.282,.335,.389):
            p=[(sign*.69,fy(sign*.69,zi)+.075,zi),(sign*.90,fy(sign*.90,zi)+.075,zi+.006)]
            ribbon(root,f'{sign} recessed corner vane {zi}',p,.065,.015,carbon,axis='Y')
        # Small round daytime-running lights are recessed in the side vent.
        led=principled(f'V3 {sign} side LED white',(.72,.8,.84),.15,.13)
        eb=led.node_tree.nodes.get('Principled BSDF');eb.inputs['Emission Color'].default_value=(.48,.61,.68,1);eb.inputs['Emission Strength'].default_value=.3
        for i in range(7):
            x=sign*(.698+i*.029);z=.487
            optical_ring(root,f'{sign} vent LED bezel {i}',(x,fy(x,z)+.02,z),.013,.009,.008,chrome,normal=(0,-1,0))
            optical_lens(root,f'{sign} vent LED {i}',(x,fy(x,z)+.014,z),.009,.003,led,normal=(0,-1,0))
        # Red L accents inset behind the central silver cheek, matching the
        # characteristic vertical leg and return at the inner splitter corner.
        lpoly=[(.48,.425),(.535,.425),(.505,.255),(.56,.255),(.55,.205),(.448,.205)]
        p=[(sign*x,fy(sign*x,z)-.018,z)for x,z in lpoly]
        solid_polygon(root,f'{sign} inset red L duct accent',p,(0,.018,0),red,.008)
    # Black cross-beam within the centre opening and visible radiator depth.
    nose=[(x,fy(x,.565)+.01,.565)for x in (-.58,-.30,0,.30,.58)]
    ribbon(root,'inner centre bumper crossbeam',nose,.095,.13,carbon,axis='Y')
    grille(root,'centre recessed honeycomb',(-.45,-2.21,.23),(.45,-2.21,.46),black,.036)
    # Smooth integrated side-skirt extensions and red edge, actual profile.
    for s in (-1,1):
        poly=[(s*.90,-.96,.23),(s*.98,-.97,.145),(s*1.005,-.83,.12),(s*1.0,.94,.12),(s*.95,1.08,.17),(s*.91,1.03,.26)]
        solid_polygon(root,f'{s} deep side skirt',poly,(0,0,-.025),carbon,.006)
        tube(root,f'{s} red skirt edge',[(s*1.001,-.88,.127),(s*1.001,.20,.126),(s*.998,.93,.127)],.007,red)
    # Modify the actual licensed rear-paint shell instead of covering it with
    # a second skin. The source lower contour is a single continuous boundary.
    # These measured samples come from REAR_SOURCE_BOUNDARY_INSPECTION.json.
    source_bottom=[(-.831113,.475606),(-.738456,.474910),(-.637421,.473403),(-.541286,.472127),(-.445818,.469576),(-.363018,.457515),(-.349218,.453920),(-.283814,.453456),(-.159702,.452993),(0,.452761),(.159702,.452993),(.283814,.453456),(.349218,.453920),(.363018,.457515),(.445818,.469576),(.541286,.472127),(.637421,.473403),(.738456,.474910),(.831113,.475606)]
    def original_bottom(x):
        for (x0,z0),(x1,z1) in zip(source_bottom,source_bottom[1:]):
            if x0<=x<=x1:return z0+(z1-z0)*(x-x0)/(x1-x0)
        return .475606
    def smoothstep(v):
        v=max(0,min(1,v));return v*v*(3-2*v)
    for o in meshes:
        if 'r35_bumper_R_2017' in o.name:
            if 'paint' in o.name:
                changed=0
                for v in o.data.vertices:
                    x,y,z=v.co
                    if y<2.045 or z>=.70 or abs(x)>.90:continue
                    oldlow=original_bottom(x);newlow=.24+.16*smoothstep((abs(x)-.29)/.50)
                    sideweight=1-smoothstep((abs(x)-.81)/.09)
                    yweight=smoothstep((y-2.045)/.065)
                    zweight=max(0,min(1,(.70-z)/(.70-oldlow)))
                    v.co.z-=(oldlow-newlow)*sideweight*yweight*zweight;changed+=1
                o.data.update();o['v3_derivation']='Original rear paint shell extended continuously down to the measured target profile; topology/UV retained, no overlaid patch.';o['rear_lower_vertices_deformed']=changed
            else:o.hide_render=True;o.hide_viewport=True
    rear_y=lambda x,z:2.398-.21*(abs(x)/.97)**2
    rear_path=[(-.99,1.91,.13),(-1.0,2.16,.10),(-.91,2.31,.095),(-.67,2.425,.087),(0,2.455,.085),(.67,2.425,.087),(.91,2.31,.095),(1.0,2.16,.10),(.99,1.91,.13)]
    ribbon(root,'deep rear diffuser lower curved edge',rear_path,.10,.035,carbon,axis='Y');tube(root,'continuous rear red diffuser edge',rear_path,.0085,red)
    for s in (-1,1):
        outer=[(.30,.31),(.88,.395),(.98,.31),(.99,.12),(.88,.09),(.34,.13)]
        inner=[(.38,.275),(.84,.342),(.91,.285),(.92,.17),(.83,.14),(.40,.18)]
        oo=[(s*x,z)for x,z in outer];ii=[(s*x,z)for x,z in inner]
        if s<0:oo.reverse();ii.reverse()
        fascia_ring(root,f'{s} deep rear corner diffuser',oo,ii,rear_y,carbon,-.24,black)
        for j,z in enumerate((.245,.28,.315)):
            pp=[(s*.40,rear_y(s*.40,z)-.015,z),(s*.78,rear_y(s*.78,z)-.045,z+.03),(s*.89,rear_y(s*.89,z)-.06,z+.015)]
            ribbon(root,f'{s} rear three dimensional cooling louvre {j}',pp,.08,.018,carbon,axis='Y')
        # Large profiled end fence extends the bumper lower corners vertically.
        side=[(s*.97,1.77,.31),(s*1.015,1.89,.38),(s*1.025,2.16,.37),(s*1.015,2.35,.17),(s*.995,2.37,.075),(s*.97,1.89,.11)]
        solid_polygon(root,f'{s} rear diffuser corner fence',side,(s*.027,0,0),carbon,.008)
        # Four exhaust barrels have a deep black interior, polished annular lip.
        for xx in (.49,.66):
            optical_ring(root,f'{s} exhaust barrel {xx}',(s*xx,2.39,.195),.060,.049,.17,black,normal=(0,1,0))
            optical_ring(root,f'{s} exhaust polished rim {xx}',(s*xx,2.405,.195),.060,.055,.015,satin,normal=(0,1,0))
    # Diffuser floor and longitudinal channels create rear underbody depth.
    solid_polygon(root,'rear diffuser undertray',[(-.84,1.67,.14),(.84,1.67,.14),(.85,2.34,.11),(-.85,2.34,.11)],(0,0,-.035),carbon)
    for x in (-.30,-.14,.14,.30):
        solid_polygon(root,f'rear diffuser longitudinal fin {x}',[(x,1.67,.12),(x,2.36,.105),(x,2.39,.23),(x,2.12,.28)],(.014,0,0),carbon,.003)
    # Read the deformed original shell only to seat the number plate. There
    # is deliberately no second silver panel: the source topology is continuous.
    from mathutils.bvhtree import BVHTree
    pv=[];pf=[]
    for ob in meshes:
        if ob.hide_render or not any(slot.material==paint for slot in ob.material_slots):continue
        offset=len(pv);pv.extend(v.co.copy()for v in ob.data.vertices);pf.extend(tuple(offset+i for i in poly.vertices)for poly in ob.data.polygons)
    source_body_bvh=BVHTree.FromPolygons(pv,pf,all_triangles=False)
    def rear_surface_y(x,z):
        hit=source_body_bvh.ray_cast(Vector((x,3.0,z)),Vector((0,-1,0)),1.15)
        return hit[0].y if hit[0] is not None and hit[0].y>1.96 else 2.30
    make_wing(root,carbon)
    # Small physical rear plate and raised lettering remain editable objects.
    plate=principled('V3 rear plate white',(.73,.74,.70),0,.32)
    plate_bottom=rear_surface_y(0,.405)+.012;plate_top=rear_surface_y(0,.57)+.012
    solid_polygon(root,'rear number plate',[(-.15,plate_bottom,.405),(.15,plate_bottom,.405),(.15,plate_top,.57),(-.15,plate_top,.57)],(0,-.010,0),plate,.006)
    plate_normal=Vector((0,1,-(plate_top-plate_bottom)/.165)).normalized()
    label_z=.451;label_y=plate_bottom+(plate_top-plate_bottom)*(label_z-.405)/.165+.005
    label(root,'rear plate nismo','nismo',(0,label_y,label_z),.065,black,normal=plate_normal)
    root['license_plate_note']='Reconstructed visible plate lettering; exact vehicle manufacturer trim remains an inference.'
    # Desaturate the original reflector geometry and preserve its recesses.
    # The source red tail paint is replaced with clear/chrome optical structure.
    for s in (-1,1):
        for xx,yy,zz,r in ((.481,2.171,.816,.074),(.687,2.085,.835,.097)):
            normal=Vector((s*.39,.919,.025)).normalized()
            c=Vector((s*xx,yy+.013,zz))
            optical_ring(root,f'{s} clear tail outer ring {xx}',c,r,r-.009,.016,chrome,normal)
            optical_ring(root,f'{s} clear tail inner ring {xx}',c-normal*.009,r*.73,r*.65,.018,chrome,normal)
            optical_lens(root,f'{s} clear tail central optic {xx}',c-normal*.006,r*.43,.025,glass,normal)
            # Radial reflector ribs give clear lenses structure in oblique light.
            u,v=basis_for_normal(normal)
            for j in range(24):
                ang=j*math.tau/24;v1=c+u*(math.cos(ang)*r*.75)+v*(math.sin(ang)*r*.75)-normal*.008;v2=c+u*(math.cos(ang)*r*.91)+v*(math.sin(ang)*r*.91)-normal*.009
                tube(root,f'{s} tail reflector rib {xx} {j}',[v1,v2],.0018,chrome,segments=5)
    # Local rear light band adjustment, including body cutouts, keeps lens
    # geometry seated while moving the complete optical assembly 40 mm lower.
    for ob in list(root.children_recursive):
        if ob.type!='MESH':continue
        if ob.get('source_asset')=='nissan_gtr_r35' or 'tail ' in ob.name:
            for v in ob.data.vertices:
                if v.co.y<1.78:continue
                wy=min(1,max(0,(v.co.y-1.78)/.20));z=v.co.z
                wz=min(1,max(0,(z-.65)/.07))*min(1,max(0,(1.035-z)/.075))
                v.co.z-=.04*wy*wz
            ob.data.update()
    root['v3_correction_summary']='Hybrid derived visual Nismo-style bumpers, ducts, carbon diffuser, profiled wing, optical tail details, smooth arches and straight dark wheels. Exact trim is an inference.'
    return root

def build_nsx(collection=None,corrected=False):
    if collection is None:
        collection=bpy.data.collections.new('CAR_V3_NSX');bpy.context.scene.collection.children.link(collection)
    root,meshes=import_source('honda_nsx_1990',collection)
    if corrected:correct_nsx(root,meshes)
    return root,[o for o in root.children_recursive if o.type in ('MESH','FONT')]

def authored_mesh(root,name,verts,faces,mat,smooth=False):
    me=bpy.data.meshes.new('V3 authored '+name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new('V3 '+name,me)
    root.users_collection[0].objects.link(o);o.parent=root
    if mat:me.materials.append(mat)
    for p in me.polygons:p.use_smooth=smooth
    o['source_asset']='V3_CUSTOM_CAR_CORRECTION';o['asset_license']='Project-authored geometry under latest user hybrid authorization';o['v3_derivation']='Authored volumetric car correction; does not replace or relabel source license.';o['base_car_source']=root.get('asset_source','')
    return o

def bevel(o,width=.005,segments=2):
    m=o.modifiers.new('machined edge radii','BEVEL');m.width=width;m.segments=segments
    m=o.modifiers.new('weighted surface normals','WEIGHTED_NORMAL');m.keep_sharp=True
    return o

def solid_polygon(root,name,poly,offset,mat,rounding=0):
    n=len(poly);vv=[tuple(p)for p in poly]+[tuple(Vector(p)+Vector(offset))for p in poly]
    ff=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n)for i in range(n)]
    o=authored_mesh(root,name,vv,ff,mat)
    if rounding:bevel(o,rounding,2)
    return o

def tube(root,name,points,radius,mat,segments=8):
    pts=[Vector(p)for p in points];verts=[]
    for i,p in enumerate(pts):
        tangent=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized();u=tangent.cross(Vector((0,0,1)))
        if u.length<.01:u=tangent.cross(Vector((0,1,0)))
        u.normalize();v=tangent.cross(u).normalized()
        for j in range(segments):verts.append(p+radius*(u*math.cos(j*math.tau/segments)+v*math.sin(j*math.tau/segments)))
    faces=[(i*segments+j,i*segments+(j+1)%segments,(i+1)*segments+(j+1)%segments,(i+1)*segments+j)for i in range(len(pts)-1)for j in range(segments)]
    faces += [tuple(range(segments-1,-1,-1)),tuple((len(pts)-1)*segments+j for j in range(segments))]
    return authored_mesh(root,name,verts,faces,mat,True)

def ribbon(root,name,points,width,thick,mat,axis='Y'):
    verts=[];d=Vector((0,width/2,0))if axis=='Y'else Vector((width/2,0,0))
    for p in map(Vector,points):verts.extend([p-d,p+d,p+d-Vector((0,0,thick)),p-d-Vector((0,0,thick))])
    faces=[(i*4+j,i*4+(j+1)%4,(i+1)*4+(j+1)%4,(i+1)*4+j)for i in range(len(points)-1)for j in range(4)]
    faces.extend([(3,2,1,0),tuple((len(points)-1)*4+j for j in range(4))])
    return bevel(authored_mesh(root,name,verts,faces,mat),.004,2)

def fascia_ring(root,name,outer,inner,yfunc,mat,depth,inner_mat):
    n=len(outer);assert n==len(inner)
    a=[(x,yfunc(x,z),z)for x,z in outer];b=[(x,yfunc(x,z)-.006,z)for x,z in inner];c=[(x,yfunc(x,z)+depth,z)for x,z in inner]
    verts=a+b+c;faces=[(i,(i+1)%n,(i+1)%n+n,i+n)for i in range(n)]+[(i+n,(i+1)%n+n,(i+1)%n+2*n,i+2*n)for i in range(n)]
    faces.append(tuple(2*n+i for i in range(n)))
    o=authored_mesh(root,name,verts,faces,mat);o.data.materials.append(inner_mat)
    for f in o.data.polygons:
        if f.index>=n:f.material_index=1
    so=o.modifiers.new('fascia shell thickness','SOLIDIFY');so.thickness=.012
    bevel(o,.008,3);return o

def basis_for_normal(normal):
    n=Vector(normal).normalized();u=n.cross(Vector((0,0,1))).normalized();v=u.cross(n).normalized();return u,v

def optical_ring(root,name,center,outer,inner,depth,mat,normal=(0,1,0)):
    c=Vector(center);n=Vector(normal).normalized();u,v=basis_for_normal(n);seg=48;verts=[]
    for along,r in ((0,outer),(0,inner),(-depth,inner),(-depth,outer)):
        for i in range(seg):verts.append(c+n*along+r*(u*math.cos(math.tau*i/seg)+v*math.sin(math.tau*i/seg)))
    faces=[(j*seg+i,j*seg+(i+1)%seg,((j+1)%4)*seg+(i+1)%seg,((j+1)%4)*seg+i)for j in range(4)for i in range(seg)]
    return authored_mesh(root,name,verts,faces,mat,True)

def optical_lens(root,name,center,radius,bulge,mat,normal=(0,1,0)):
    c=Vector(center);n=Vector(normal).normalized();u,v=basis_for_normal(n);seg=48;verts=[c+n*bulge]
    for j in range(1,7):
        r=radius*j/6;h=bulge*math.sqrt(max(0,1-(r/radius)**2))
        for i in range(seg):verts.append(c+n*h+r*(u*math.cos(math.tau*i/seg)+v*math.sin(math.tau*i/seg)))
    faces=[(0,1+i,1+(i+1)%seg)for i in range(seg)]
    faces +=[(1+j*seg+i,1+j*seg+(i+1)%seg,1+(j+1)*seg+(i+1)%seg,1+(j+1)*seg+i)for j in range(5)for i in range(seg)]
    o=authored_mesh(root,name,verts,faces,mat,True);m=o.modifiers.new('lens thickness','SOLIDIFY');m.thickness=.002;return o

def grille(root,name,lo,hi,mat,step):
    # One combined mesh, real open hexagonal cells set inside the duct.
    verts=[];faces=[];r=step*.47
    rows=int((hi[2]-lo[2])/(step*.84))+1;cols=int((hi[0]-lo[0])/step)+1
    for j in range(rows):
        for i in range(cols):
            x=lo[0]+i*step+(j%2)*step/2;z=lo[2]+j*step*.84
            if x>hi[0] or z>hi[2]:continue
            k=len(verts)
            for rr in (r,r-.0035):
                for t in range(6):verts.append((x+rr*math.cos(math.tau*t/6),lo[1],z+rr*math.sin(math.tau*t/6)))
            faces.extend([(k+t,k+(t+1)%6,k+6+(t+1)%6,k+6+t)for t in range(6)])
    o=authored_mesh(root,name,verts,faces,mat);m=o.modifiers.new('grille wall depth','SOLIDIFY');m.thickness=.008;return o

def carbon_material(name,color):
    m=principled(name,(.0035,.004,.0045),.06,.34);n=m.node_tree.nodes;l=m.node_tree.links;b=n.get('Principled BSDF');b.inputs['Coat Weight'].default_value=.06;b.inputs['Coat Roughness'].default_value=.30;b.inputs['Specular IOR Level'].default_value=.18
    tex=n.new('ShaderNodeTexCoord');wave1=n.new('ShaderNodeTexWave');wave1.wave_type='BANDS';wave1.bands_direction='DIAGONAL';wave1.inputs['Scale'].default_value=370
    wave2=n.new('ShaderNodeTexWave');wave2.wave_type='BANDS';wave2.bands_direction='X';wave2.inputs['Scale'].default_value=350
    mix=n.new('ShaderNodeMath');mix.operation='MULTIPLY';bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.16;bump.inputs['Distance'].default_value=.0005
    l.new(tex.outputs['Object'],wave1.inputs['Vector']);l.new(tex.outputs['Object'],wave2.inputs['Vector']);l.new(wave1.outputs['Color'],mix.inputs[0]);l.new(wave2.outputs['Color'],mix.inputs[1]);l.new(mix.outputs[0],bump.inputs['Height']);l.new(bump.outputs['Normal'],b.inputs['Normal']);return m

def make_wing(root,carbon):
    # A broad, gently swept airfoil, not a rectangular plank.  Cross-section
    # thickness varies along the chord and the trailing edge tapers to 3 mm.
    verts=[];nx=24;nc=24
    for side in (1,-1):
        for ix in range(nx+1):
            x=-.965+1.93*ix/nx;span=abs(x)/.965
            lead=1.79+.035*span**2;chord=.36-.015*span
            for j in range(nc+1):
                t=(1-math.cos(math.pi*j/nc))/2
                thick=.034*math.sin(math.pi*t)**.72+.0015
                camber=.018*math.sin(math.pi*t);z=1.39+.012*span**2+camber+side*thick/2
                verts.append((x,lead+chord*t,z))
    layer=(nx+1)*(nc+1);faces=[]
    for k in range(2):
        for i in range(nx):
            for j in range(nc):
                a=k*layer+i*(nc+1)+j;q=(a,a+1,a+nc+2,a+nc+1);faces.append(q if k==0 else tuple(reversed(q)))
    for ix in range(nx):
        for j in (0,nc):a=ix*(nc+1)+j;b=(ix+1)*(nc+1)+j;faces.append((a,b,b+layer,a+layer))
    for ix in (0,nx):
        for j in range(nc):a=ix*(nc+1)+j;faces.append((a,a+layer,a+layer+1,a+1))
    authored_mesh(root,'swept carbon rear airfoil',verts,faces,carbon,True)
    for s in (-1,1):
        # Endplates and sculpted swan-neck-like pedestals are closed volumes.
        x=s*.968
        solid_polygon(root,f'{s} wing endplate',[(x,1.80,1.435),(x,2.16,1.44),(x,2.18,1.22),(x,2.10,1.20),(x,1.86,1.235),(x,1.82,1.28)],(s*.018,0,0),carbon,.004)
        x=s*.47
        poly=[(x,1.72,1.035),(x,2.04,1.04),(x,2.06,1.12),(x,1.99,1.23),(x,2.08,1.38),(x,1.82,1.38),(x,1.87,1.25),(x,1.80,1.14)]
        solid_polygon(root,f'{s} profiled wing pedestal',poly,(s*.048,0,0),carbon,.007)
        solid_polygon(root,f'{s} wing pedestal foot',[(x-.07,1.68,1.035),(x+.09,1.68,1.035),(x+.09,2.07,1.035),(x-.07,2.07,1.035)],(0,0,-.013),carbon,.008)

def correct_nsx(root,meshes):
    # Remove the removable roof panel only; preserve the source windscreen,
    # A-pillars, rear sail panels and structural targa hoop.
    for o in meshes:
        if o.name not in ('Object_4','Object_5','Object_6','Object_7','Object_9','Object_25','Object_33'):continue
        bm=bmesh.new();bm.from_mesh(o.data);remove=[]
        # Split source faces at the opening boundary before deletion so the
        # targa edge is continuous instead of following coarse source triangles.
        for coord,axis in ((-.18,1),(.82,1),(.94,2)):
            co=[0,0,0];no=[0,0,0];co[axis]=coord;no[axis]=1
            bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.000001,plane_co=co,plane_no=no,clear_inner=False,clear_outer=False)
        for f in bm.faces:
            c=f.calc_center_median()
            if c.z>.94 and -.18<c.y<.82 and abs(c.x)<.77:remove.append(f)
            elif o.name in ('Object_5','Object_6') and c.z>.77 and -.15<c.y<.73:remove.append(f)
            elif o.name=='Object_33' and c.y>-.08 and abs(c.x)>.16 and c.z>.32:remove.append(f)
        bmesh.ops.delete(bm,geom=remove,context='FACES');bm.to_mesh(o.data);bm.free()
        o['v3_derivation']='Private source geometry opened as targa; A-pillars/windscreen/rear hoop retained.'
    white=principled('V3 NSX ivory white clearcoat',(.71,.72,.70),.22,.23);wb=white.node_tree.nodes.get('Principled BSDF');wb.inputs['Coat Weight'].default_value=.4
    dark=principled('V3 NSX interior black',(.008,.009,.01),.12,.3)
    glass=thin_windscreen('V3 NSX clear windscreen')
    for o in meshes:
        for slot in o.material_slots:
            if not slot.material:continue
            n=slot.material.name
            if n.split('.')[0]=='Material' and n.endswith('.003'):slot.material=white
            if o.name in ('Object_5','Object_6'):slot.material=glass
    red=principled('V3 NSX red bucket upholstery',(.42,.009,.012),0,.48)
    # Ergonomic bucket backs, side bolsters, actual harness holes and cushions.
    for x in (-.40,.40):
        before=set(root.children_recursive);make_bucket_seat(root,x,.16,red,dark)
        for o in set(root.children_recursive)-before:o.location.z=-.10
    # Retain the imported steering wheel and dashboard. Amber lenses fit into
    # the original long, low signal recesses on the front corners.
    amber=principled('V3 NSX amber signal lens',(.58,.17,.008),.1,.2)
    for s in (-1,1):
        p=[(s*.57,-2.126,.43),(s*.72,-2.105,.43),(s*.82,-2.06,.44)]
        ribbon(root,f'{s} NSX amber corner signal',p,.026,.024,amber,axis='Y')
    root['v3_correction_summary']='Source NSX opened as targa; authored red ergonomic racing bucket seats with harness apertures, source clear windshield and amber corner optics.'

def make_bucket_seat(root,x,y,red,dark):
    # Continuous upholstered seat back with a narrowed headrest and shoulder
    # bolsters. Two true empty cells form the harness holes near the headrest.
    rows=[(.33,.19),(.44,.20),(.56,.21),(.68,.235),(.79,.25),(.86,.18),(.93,.13),(1.01,.12),(1.075,.105),(1.09,.074)]
    verts=[];cols=16
    for z,w in rows:
        for j in range(cols+1):
            u=-1+2*j/cols;yy=y+.20+(z-.38)*.20-.14*(abs(u)**3)
            verts.append((x+u*w,yy,z))
    faces=[]
    for i in range(len(rows)-1):
        for j in range(cols):
            # Broad upper openings, deliberately physical rather than painted.
            if i==6 and j in (3,4,5,10,11,12):continue
            a=i*(cols+1)+j;faces.append((a,a+1,a+cols+2,a+cols+1))
    o=authored_mesh(root,f'NSX {x} red bucket back',verts,faces,red,True);m=o.modifiers.new('seat shell thickness','SOLIDIFY');m.thickness=.027
    bevel(o,.014,3)
    # Seat cushion joins the back with deep flared side bolsters.
    vv=[];ff=[]
    for i in range(9):
        yy=y-.28+i*.068
        for j in range(13):
            u=-1+2*j/12;vv.append((x+u*(.195+.015*i/8),yy,.36+.075*abs(u)**4+.012*math.sin(math.pi*i/8)))
    for i in range(8):
        for j in range(12):a=i*13+j;ff.append((a,a+1,a+14,a+13))
    o=authored_mesh(root,f'NSX {x} bucket cushion',vv,ff,red,True);m=o.modifiers.new('cushion underside','SOLIDIFY');m.thickness=.075;bevel(o,.018,3)
    # Shoulder harness strips and the rim of each harness aperture are dark.
    for s in (-1,1):
        path=[(x+s*.072,y+.20+(.95-.38)*.20-.01,.955),(x+s*.09,y+.20+( .86-.38)*.20-.015,.86),(x+s*.10,y+.20+(.67-.38)*.20-.02,.67),(x+s*.09,y+.20+(.43-.38)*.20-.03,.43)]
        ribbon(root,f'NSX {x} {s} fabric harness',path,.028,.009,dark,axis='X')

def thin_windscreen(name):
    # Thin-sheet glazing model: keeps the imported single surface optically
    # clear while adding a restrained dielectric reflection.  No painted view.
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear()
    out=n.new('ShaderNodeOutputMaterial');trans=n.new('ShaderNodeBsdfTransparent');trans.inputs[0].default_value=(.82,.88,.91,1)
    bs=n.new('ShaderNodeBsdfPrincipled');bs.inputs['Base Color'].default_value=(.01,.015,.019,1);bs.inputs['Roughness'].default_value=.045;bs.inputs['IOR'].default_value=1.46
    fres=n.new('ShaderNodeFresnel');fres.inputs['IOR'].default_value=1.46;mix=n.new('ShaderNodeMixShader');l.new(fres.outputs[0],mix.inputs[0]);l.new(trans.outputs[0],mix.inputs[1]);l.new(bs.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs['Surface']);return m

def label(root,name,text,loc,size,mat,normal=(0,1,0)):
    d=bpy.data.curves.new('V3 '+name,'FONT');d.body=text;d.size=size;d.align_x='CENTER';d.extrude=.0008;d.bevel_depth=.0002;d.materials.append(mat)
    o=bpy.data.objects.new('V3 '+name,d);root.users_collection[0].objects.link(o);o.parent=root;o.location=loc
    n=Vector(normal).normalized();up=Vector((0,0,1));u=up.cross(n).normalized();v=n.cross(u).normalized();o.rotation_euler=Matrix((u,v,n)).transposed().to_euler();o['source_asset']='V3_CUSTOM_CAR_CORRECTION';o['asset_license']='Project-authored visible lettering';return o

def discard_excluded_source_alternates(root,meshes):
    excluded=[o for o in meshes if o.hide_render]
    root['source_excluded_meshes']=json.dumps([o.name for o in excluded])
    for o in excluded:bpy.data.objects.remove(o,do_unlink=True)
