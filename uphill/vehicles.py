"""Actor-free Uphill vehicles, in meters, forward -Y and driver's side +X.

All returned vehicle roots start at identity. Scene owns placement, road pitch and
motion. Hero wheel roots rotate about local X. Credits and pinned sources are in
asset_manifest.json. This is an editable candidate, pending rendered comparison.
"""
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Matrix, Vector
from uphill.native import cube, mesh, line, rod, text, material, noisy_material, empty, finish


def _paint(name, color):
    m = material(name, color, .29, .72)
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Coat Weight'].default_value = .75
    p.inputs['Coat Roughness'].default_value = .16
    return m


def _glass(name='Vehicle.Clear slightly green glass', darkness=.08):
    m = material(name, (.12,.18,.16), .035)
    if m.get('vehicle_glass'):
        return m
    m['vehicle_glass'] = True
    nt = m.node_tree
    p = nt.nodes.get('Principled BSDF')
    # These are zero-thickness game-style panes. A refractive solid-glass lobe
    # produced displaced duplicate seats and controls in actual cabin images.
    p.inputs['Transmission Weight'].default_value = 0.
    p.inputs['Metallic'].default_value = 1.
    p.inputs['Base Color'].default_value = (.70,.76,.73,1.)
    p.inputs['IOR'].default_value = 1.46
    # Thin pane: both adjacent media are air. Cycles inverts Fresnel IOR on
    # backfaces as if leaving a solid volume; compensate that inversion here.
    # Otherwise interior rays above 43.23 degrees become fully reflective.
    transparent = nt.nodes.new('ShaderNodeBsdfTransparent')
    transparent.inputs['Color'].default_value = (1-darkness*.55,1-darkness*.25,1-darkness*.40,1.)
    fresnel = nt.nodes.new('ShaderNodeFresnel')
    fresnel.inputs['IOR'].default_value = 1.46
    geometry = nt.nodes.new('ShaderNodeNewGeometry')
    interface_ior = nt.nodes.new('ShaderNodeMath')
    interface_ior.operation = 'MULTIPLY_ADD'
    interface_ior.label = 'Air interface on either side of thin glass'
    interface_ior.inputs[1].default_value = 1.0/1.46-1.46
    interface_ior.inputs[2].default_value = 1.46
    nt.links.new(geometry.outputs['Backfacing'], interface_ior.inputs[0])
    nt.links.new(interface_ior.outputs[0], fresnel.inputs['IOR'])
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(fresnel.outputs[0],mix.inputs[0])
    nt.links.new(transparent.outputs[0], mix.inputs[1])
    nt.links.new(p.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes.get('Material Output').inputs['Surface'])
    return m


def _import_flat(path, root):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    added = set(bpy.data.objects) - before
    meshes = [o for o in added if o.type == 'MESH']
    for ob in meshes:
        world = ob.matrix_world.copy()
        ob.data.transform(world)
        ob.parent = root
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = Matrix.Identity(4)
    for ob in added:
        if ob.type != 'MESH':
            bpy.data.objects.remove(ob, do_unlink=True)
    return meshes


def _torus(name, center, major, minor, mat, parent, axis='X', major_segments=48):
    bpy.ops.mesh.primitive_torus_add(major_segments=major_segments, minor_segments=10,
                                   location=center, major_radius=major, minor_radius=minor)
    o = finish(bpy.context.object, name, mat, parent)
    if axis == 'X':
        o.rotation_euler.y = math.pi/2
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def _wheel(name, x, y, parent, radius=.32, alloy=None):
    root = empty(name, parent)
    root.location = (x,y,radius)
    rubber = material('Vehicle.Tire rubber', (.012,.014,.016), .78)
    alloy = alloy or material('Vehicle.Satin alloy', (.34,.36,.39), .22, .85)
    dark = material('Vehicle.Brake metal', (.055,.055,.06), .44, .66)
    side = 1 if x > 0 else -1
    _torus(name+'.Tire', (0,0,0), radius-.065, .065, rubber, root)
    _torus(name+'.Sidewall', (side*.052,0,0), radius-.066, .035, rubber, root)
    rod(name+'.Barrel', (-.07,0,0), (.07,0,0), radius*.69, dark, 48, root)
    rod(name+'.Brake disc', (side*.075,0,0), (side*.081,0,0), radius*.55, dark, 48, root)
    _torus(name+'.Rim lip', (side*.083,0,0), radius*.69, .014, alloy, root)
    spoke_vertices=[]
    spoke_faces=[]
    for j in range(10):
        a = j*math.tau/10
        # Ten tapered alloy spokes, readable in the exterior inserts.
        v = [(side*.090, r*math.cos(a+off), r*math.sin(a+off))
             for r,off in [(.055,-.20),(.205,-.075),(.205,.075),(.055,.20)]]
        start=len(spoke_vertices)
        spoke_vertices.extend(v)
        spoke_faces.append(tuple(start+k for k in range(4)))
    mesh(name+'.Alloy spokes',spoke_vertices,spoke_faces,alloy,root)
    rod(name+'.Hub', (side*.080,0,0), (side*.098,0,0), .052, alloy, 32, root)
    for j in range(5):
        a=j*math.tau/5
        rod(name+'.Lug', (side*.098,.035*math.cos(a),.035*math.sin(a)),
            (side*.103,.035*math.cos(a),.035*math.sin(a)), .006, dark, 8, root)
    # One mesh for all shallow tread blocks avoids hundreds of tiny queue objects.
    tread_vertices=[]
    tread_faces=[]
    for j in range(32):
        a=j*math.tau/32
        start=len(tread_vertices)
        for x,tangent,radial in [(-.054,-.0095,-.0035),(.054,-.0095,-.0035),
                                 (.054,.0095,-.0035),(-.054,.0095,-.0035),
                                 (-.054,-.0095,.0035),(.054,-.0095,.0035),
                                 (.054,.0095,.0035),(-.054,.0095,.0035)]:
            r=radius-.0035+radial
            tread_vertices.append((x,r*math.cos(a)-tangent*math.sin(a),r*math.sin(a)+tangent*math.cos(a)))
        for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            tread_faces.append(tuple(start+k for k in f))
    mesh(name+'.Tread',tread_vertices,tread_faces,rubber,root)
    root['radius_m']=radius
    root['spin_axis']='X'
    return root


def _arch(name, x, y, paint, parent, r=.365):
    vertices=[]
    n=18
    sign=1 if x>0 else -1
    for k in range(n+1):
        a=math.pi*k/n
        for rad,xx in [(r,x),(r+.055,x-sign*.035)]:
            vertices.append((xx,y+rad*math.cos(a),.32+rad*math.sin(a)))
    faces=[(2*k,2*k+1,2*k+3,2*k+2) for k in range(n)]
    o=mesh(name,vertices,faces,paint,parent)
    mod=o.modifiers.new('Flare thickness','SOLIDIFY');mod.thickness=.014
    mod=o.modifiers.new('Flare edge','BEVEL');mod.width=.007;mod.segments=2


def _plate(name, y, z, parent, rear=True, body='LUGAN 3D'):
    black=material('Vehicle.Plate ink',(.012,.012,.012),.55)
    pale=material('Vehicle.Plate enamel',(.67,.66,.59),.32)
    cube(name+'.Frame',(0,y,z),(.48,.025,.135),black,.009,parent)
    cube(name+'.Enamel',(0,y+(.015 if rear else -.015),z),(.455,.006,.111),pale,.004,parent)
    if name.startswith('Hero.'):
        blue=material('Hero.Plate blue header',(.025,.105,.35),.44)
        cube(name+'.Blue header',(0,y+(.020 if rear else -.020),z+.043),(.448,.005,.019),blue,.001,parent)
    text(name+'.Registration',body,(0,y+(.020 if rear else -.020),z),.065,black,
         (math.pi/2,0,math.pi if rear else 0),parent=parent)


def _hero(asset_dir):
    root=empty('Mercedes190E.HERO')
    root['candidate']='Wallon original 190 body, native visible refinements; pending visual acceptance'
    root['forward']='-Y';root['driver_side']='+X'
    root['source_asset']='wallon_190'
    objects=_import_flat(asset_dir/'mercedes-benz-190.decoded.glb',root)
    paint=_paint('Hero.Graphite metallic paint',(.028,.034,.039))
    rubber=material('Vehicle.Exterior rubber',(.010,.012,.014),.58)
    chrome=material('Vehicle.Chrome',(.49,.52,.55),.2,.9)
    lamp=noisy_material('Vehicle.Headlamp reflector',[(.43,.48,.49),(.65,.69,.68)],72.,.24,.0007)
    flute=material('Vehicle.Headlamp shallow glass ribs',(.46,.51,.52),.28,.04)
    red=material('Vehicle.Tail lens',(.31,.008,.006),.2,.18)
    amber=material('Vehicle.Amber lens',(.55,.13,.006),.23)
    glass=_glass()
    texture=next((im for im in bpy.data.images if im.size[0]>=512 and im.name.startswith('Image')),None)
    pixels=list(texture.pixels) if texture else []
    tw,th=texture.size if texture else (1,1)
    for ob in objects:
        if 'wheel' in ob.name.lower():
            bpy.data.objects.remove(ob,do_unlink=True)
            continue
        # Existing original vertices are in world space after the glTF conversion.
        for v in ob.data.vertices:
            p=v.co.copy()
            v.co=(p.x*(1.72/12.0324),(p.y+6.61655)*(4.45/28.9741),(p.z+2.8441)*(1.36/8.701))
        ob.name='Hero.Source '+ob.name
        ob.data.materials.clear()
        for m in [paint,rubber,chrome,lamp,red,amber]:ob.data.materials.append(m)
        uv=ob.data.uv_layers.active
        discard=[]
        for p in ob.data.polygons:
            coords=[ob.data.vertices[i].co for i in p.vertices]
            c=sum(coords,Vector())/len(coords)
            # Remove the source cabin and source spoiler for editable replacements.
            inside=all(abs(v.x)<.675 and -.94<v.y<1.31 and .20<v.z<1.25 for v in coords)
            # Remove complete original wing supports, including triangles whose
            # feet start at the trunk. Sixteen such triangles survived E01B.
            old_spoiler=all(v.y>1.95 for v in coords) and any(v.z>1.00 for v in coords)
            if inside or old_spoiler:
                discard.append(p.index);continue
            rgb=(.3,.1,.1)
            if uv and pixels:
                u=sum(uv.data[i].uv.x for i in p.loop_indices)/len(p.loop_indices)
                v=sum(uv.data[i].uv.y for i in p.loop_indices)/len(p.loop_indices)
                ix=min(tw-1,max(0,int(u*tw)));iy=min(th-1,max(0,int(v*th)))
                rgb=pixels[(iy*tw+ix)*4:(iy*tw+ix)*4+3]
            r,g,b=rgb
            p.material_index=0 if r>g*1.65 and r>b*1.05 else 1
            if c.y<-1.91 and c.z>.50 and abs(c.x)>.35:p.material_index=3
            if c.y>2.18 and .52<c.z<.79 and abs(c.x)>.35:p.material_index=4
            if abs(c.x)>.77 and .48<c.z<.53:p.material_index=1
        bm=bmesh.new();bm.from_mesh(ob.data);bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.faces[i] for i in discard],context='FACES')
        bm.to_mesh(ob.data);bm.free();ob.data.update()
        for polygon in ob.data.polygons:polygon.use_smooth=True
        ob.data.set_sharp_from_angle(angle=math.radians(38.))
        normals=ob.modifiers.new('Native body panel normals','WEIGHTED_NORMAL')
        normals.keep_sharp=True
        if not ob.data.polygons:
            bpy.data.objects.remove(ob,do_unlink=True)
    # Thin transparent panes fit the original frame. They leave the authored cabin visible.
    panes={
        'Windshield':[(-.645,-.775,.934),(.645,-.775,.934),(.505,-.194,1.322),(-.505,-.194,1.322)],
        'Rear window':[(-.60,1.615,.955),(-.50,1.198,1.304),(.50,1.198,1.304),(.60,1.615,.955)]}
    for side in [-1,1]:
        panes['Front side '+str(side)]=[(side*.689,-.715,.886),(side*.515,-.165,1.296),
                                        (side*.515,.275,1.296),(side*.69,.275,.886)]
        panes['Rear side '+str(side)]=[(side*.69,.407,.903),(side*.52,.407,1.300),
                                       (side*.535,1.123,1.300),(side*.69,1.275,.903)]
    for name,pts in panes.items():
        mesh('Hero.Glass '+name,pts,[(0,1,2,3)],glass,root)
        line('Hero.Window seal '+name,pts,.008,rubber,root,True)
    wheels=[_wheel('Hero.'+axle+side,x,y,root) for axle,y in [('Front',-1.35),('Rear',1.35)]
            for side,x in [('Left',.745),('Right',-.745)]]
    for x in [-.825,.825]:
        for y in [-1.35,1.35]:_arch('Hero.Evolution flare',x,y,paint,root)
        cube('Hero.Side skirt',(x,0,.23),(.055,1.90,.135),paint,.018,root)
        line('Hero.Side molding',[(x*.953,-1.90,.49),(x*.953,2.17,.49)],.013,rubber,root)
    # Period rectangular grille, lenses, bumper openings and lip.
    cube('Hero.Grille surround',(0,-1.997,.666),(.71,.045,.285),chrome,.025,root)
    cube('Hero.Grille black',(0,-2.027,.666),(.654,.018,.235),rubber,.012,root)
    for z in [.585,.625,.665,.705,.745]:cube('Hero.Grille slat',(0,-2.041,z),(.645,.013,.008),chrome,.002,root)
    for x in [-.21,0,.21]:cube('Hero.Grille upright',(x,-2.048,.666),(.008,.012,.229),chrome,.001,root)
    for side in [-1,1]:
        cube('Hero.Headlamp lens',(side*.545,-2.001,.645),(.343,.032,.187),lamp,.014,root)
        for j in range(13):cube('Hero.Headlamp fluting',(side*.545-.146+j*.024,-2.021,.645),(.0016,.002,.172),flute,0,root)
        cube('Hero.Front indicator',(side*.741,-1.972,.65),(.07,.038,.172),amber,.008,root)
        rod('Hero.Fog lamp rim',(side*.58,-2.100,.332),(side*.58,-2.121,.332),.066,rubber,40,root)
        rod('Hero.Round fog lens',(side*.58,-2.122,.332),(side*.58,-2.126,.332),.053,lamp,40,root)
        cube('Hero.Lower air opening',(side*.26,-2.109,.32),(.29,.022,.08),rubber,.006,root)
    cube('Hero.Front splitter',(0,-2.077,.178),(1.66,.19,.045),rubber,.016,root)
    # Three-point hood ornament as actual small geometry.
    badge_center=(0,-1.862,.969)
    line('Hero.Hood badge ring',[(0+math.cos(i*math.tau/48)*.023,-1.862,.969+math.sin(i*math.tau/48)*.023) for i in range(48)],.0023,chrome,root,True)
    for a in [math.pi/2,7*math.pi/6,11*math.pi/6]:
        line('Hero.Hood badge spoke',[badge_center,(math.cos(a)*.022,-1.862,.969+math.sin(a)*.022)],.002,chrome,root)
    rod('Hero.Badge stem',(0,-1.862,.925),(0,-1.862,.947),.004,chrome,10,root)
    for side in [-1,1]:
        cube('Hero.Rear lamp',(side*.515,2.281,.657),(.36,.027,.177),red,.012,root)
        for z in [.596,.625,.654,.683,.712]:
            cube('Hero.Rear lens rib',(side*.515,2.300,z),(.35,.008,.009),red,.002,root)
        cube('Hero.Reverse strip',(side*.515,2.301,.673),(.28,.009,.023),lamp,.002,root)
        for y in [-.32,.91]:cube('Hero.Door handle',(side*.78,y,.80),(.026,.16,.028),rubber,.008,root)
        # Source F80/F84: narrow outboard supports sweep aft as they rise.
        # The roof-relative wing height is retained; the 0.2 m sweep is inferred.
        yz=[(1.99,.94),(2.08,.94),(2.28,1.25),(2.17,1.25)]
        vertices=[(side*.72+dx,y,z) for dx in [-.025,.025] for y,z in yz]
        faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        support=mesh('Hero.Swept wing support',vertices,faces,paint,root)
        edge=support.modifiers.new('Rounded support edges','BEVEL');edge.width=.006;edge.segments=2
    cube('Hero.Evolution rear wing',(0,2.21,1.273),(1.67,.26,.042),paint,.017,root)
    for x in [-.85,.85]:cube('Hero.Wing end plate',(x,2.22,1.278),(.022,.28,.075),paint,.007,root)
    _plate('Hero.Rear plate',2.316,.657,root,True)
    line('Hero.Rear badge rim',[(math.cos(i*math.tau/48)*.039,2.307,.86+math.sin(i*math.tau/48)*.039) for i in range(48)],.002,chrome,root,True)
    for a in [math.pi/2,7*math.pi/6,11*math.pi/6]:
        line('Hero.Rear badge spoke',[(0,2.309,.86),(math.cos(a)*.036,2.309,.86+math.sin(a)*.036)],.002,chrome,root)
    text('Hero.Rear model badge','190 E',(.53,2.308,.84),.070,chrome,(math.pi/2,0,math.pi),parent=root)
    text('Hero.Rear version badge','2.5-16',(-.51,2.308,.84),.064,chrome,(math.pi/2,0,math.pi),parent=root)
    _plate('Hero.Front plate',-2.128,.455,root,False)
    for y in [-.71,-.62]:
        line('Hero.Wiper',[(.13,y,.955),(.51,y+.18,1.065)],.005,rubber,root)
    for x in [-.49,-.39]:rod('Hero.Exhaust',(x,2.20,.20),(x,2.38,.20),.034,chrome,24,root)
    # Correct overall overhang length without changing the 2.70 m wheelbase.
    # Imported body, editable trim and aero all obey the same modest deformation.
    factor=(4.45-2.70)/(4.552-2.70)
    def shorten_y(y):
        return math.copysign(1.35+(abs(y)-1.35)*factor,y) if abs(y)>1.35 else y
    for ob in root.children:
        if ob.type=='MESH':
            ob.data.transform(ob.matrix_basis)
            ob.matrix_basis=Matrix.Identity(4)
            for v in ob.data.vertices:v.co.y=shorten_y(v.co.y)
        elif ob.type=='CURVE':
            ob.data.transform(ob.matrix_basis)
            ob.matrix_basis=Matrix.Identity(4)
            for spline in ob.data.splines:
                for p in spline.points:p.co.y=shorten_y(p.co.y)
        elif ob.type=='FONT':
            ob.location.y=shorten_y(ob.location.y)
    return root,wheels


def _control_anchor(name, point, parent, key):
    anchor=empty(name,parent)
    anchor.location=point
    anchor['queue_cabin_anchor']=key
    return anchor


def _queue_steering(prefix, root, center, radius=.178):
    """Static native control; grips are local children for the later actor pass."""
    black=material('Queue cabin.Steering rubber',(.016,.017,.019),.58)
    wheel=_control_anchor(prefix+'.Steering.control',center,root,'steering')
    wheel.rotation_euler.x=math.radians(-70.)
    ring=[(radius*math.cos(i*math.tau/72),radius*math.sin(i*math.tau/72),0) for i in range(72)]
    line(prefix+'.Steering rim',ring,.021,black,wheel,True)
    cube(prefix+'.Steering hub',(0,-.008,.007),(.155,.105,.062),black,.027,wheel)
    for angle in [math.pi,0.,math.pi*.5]:
        a=(math.cos(angle)*.045,math.sin(angle)*.035,-.008)
        b=(math.cos(angle)*(radius-.011),math.sin(angle)*(radius-.011),-.006)
        rod(prefix+'.Steering spoke',a,b,.022,black,12,wheel)
    for key,a in [('left',math.pi*1.25),('right',math.pi*1.75)]:
        _control_anchor(prefix+'.Steering.'+key+'.GripAnchor',
                        (radius*math.cos(a),radius*math.sin(a),0),wheel,'grip_'+key)
    return wheel


def _queue_seat_anchors(prefix,root,driver_x,seat_y,seat_z,back_y,back_z):
    for role,x in [('driver',driver_x),('passenger',-driver_x)]:
        _control_anchor(prefix+'.'+role+'.SeatAnchor',(x,seat_y,seat_z),root,role+'_seat')
        _control_anchor(prefix+'.'+role+'.BackAnchor',(x,back_y,back_z),root,role+'_back')


def _queue_window_anchors(prefix,root,points):
    for key,point in points.items():
        _control_anchor(prefix+'.DriverWindow.'+key+'.Anchor',point,root,'window_'+key)


def _queue_cabin_api(root):
    # Public positions use object.matrix_world, so road pitch and root motion
    # remain scene-owned. Grip transforms additionally follow steering rotation.
    a={o['queue_cabin_anchor']:o for o in root.children_recursive if 'queue_cabin_anchor' in o}
    return {'steering':a['steering'],
            'steering_grips':{key:a['grip_'+key] for key in ['left','right']},
            'driver':{'seat':a['driver_seat'],'back':a['driver_back']},
            'passenger':{'seat':a['passenger_seat'],'back':a['passenger_back']},
            'driver_window':{key:a['window_'+key] for key in ['sill','front','rear','top']}}


def _pickup_door(side, paint, root):
    """Formed skin inside the original door envelope; seat/window space unchanged."""
    profile=[(.36,.773,.965,.280),(.40,.795,1.005,.325),
             (.46,.809,1.015,.335),(.49,.810,1.015,.335),
             (.515,.790,1.015,.335),(.545,.792,1.015,.335),
             (.72,.808,1.015,.335),(.84,.807,1.015,.335),
             (.91,.787,.995,.310),(.94,.780,.970,.280)]
    n=13; vertices=[]; faces=[]
    for z,x,front,rear in profile:
        for j in range(n):
            u=j/(n-1)
            # The ends roll in gently; the lower profile makes the rocker crease.
            xx=.72+(x-.72)*(1-.20*abs(2*u-1)**6)
            vertices.append((side*xx,-front+(front+rear)*u,z))
    count=len(vertices)
    vertices.extend((side*.72,y,z) for x,y,z in vertices[:count])
    for row in range(len(profile)-1):
        for j in range(n-1):
            a=row*n+j; f=(a,a+1,a+n+1,a+n)
            faces.extend([f,tuple(i+count for i in reversed(f))])
    boundary=[*range(n),*(row*n+n-1 for row in range(1,len(profile))),
              *range(count-2,count-n-1,-1),*(row*n for row in range(len(profile)-2,0,-1))]
    for a,b in zip(boundary,boundary[1:]+boundary[:1]):
        faces.append((a+count,b+count,b,a))
    if side<0:faces=[tuple(reversed(f)) for f in faces]
    o=mesh('Pickup.Door panel',vertices,faces,paint,root)
    for p in o.data.polygons:p.use_smooth=True


def _pickup_front_curve(side, t):
    # Source F214: formed A-pillar rounds from the cowl into the raked header.
    points=[Vector((side*.78,-1.21,.88)),Vector((side*.78,-1.19,1.04)),
            Vector((side*.70,-.84,1.47)),Vector((side*.67,-.65,1.49))]
    u=1-t
    return points[0]*u**3+points[1]*(3*u*u*t)+points[2]*(3*u*t*t)+points[3]*t**3


def _pickup_aperture_curve(side, t):
    a=Vector((side*.78,-1.17,.94));b=Vector((side*.70,-.82,1.485));c=Vector((side*.67,-.625,1.485))
    return a*(1-t)**2+b*(2*(1-t)*t)+c*t*t


def _pickup_front_pillar(side, paint, root):
    vertices=[];faces=[];n=24;sections=17
    for j in range(sections):
        t=j/(sections-1);center=_pickup_front_curve(side,t)
        axis=(_pickup_front_curve(side,min(1,t+.001))-_pickup_front_curve(side,max(0,t-.001))).normalized()
        x=(Vector((1,0,0))-axis*axis.x).normalized();y=axis.cross(x)
        radius=.032-.002*math.sin(math.pi*t)
        vertices.extend(tuple(center+radius*(x*math.cos(k*math.tau/n)+y*math.sin(k*math.tau/n))) for k in range(n))
        if j:
            for k in range(n):
                a=(j-1)*n+k;b=(j-1)*n+(k+1)%n
                faces.append((a,b,b+n,a+n))
    faces.extend([tuple(reversed(range(n))),tuple(range((sections-1)*n,sections*n))])
    o=mesh('Pickup.Cab pillar',vertices,faces,paint,root)
    for p in o.data.polygons[:-2]:p.use_smooth=True
    # Fill the formed body strip between outer pillar and inner aperture.
    # Separate curves alone leave an open sliver through the A-pillar.
    vertices=[];faces=[]
    for j in range(sections):
        t=j/(sections-1)
        for p in (_pickup_front_curve(side,t),_pickup_aperture_curve(side,t)):
            vertices.append((p.x+side*.010,p.y,p.z))
        if j:
            a=(j-1)*2;faces.append((a,a+1,a+3,a+2))
    if side<0:faces=[tuple(reversed(f)) for f in faces]
    strip=mesh('Pickup.Formed A-pillar skin',vertices,faces,paint,root)
    for p in strip.data.polygons:p.use_smooth=True
    shell=strip.modifiers.new('Pillar body thickness','SOLIDIFY');shell.thickness=.018


def _pickup_side_window(side):
    # Rounded upper-front aperture, keeping the fixed sill and rear header.
    points=[tuple(_pickup_aperture_curve(side,j/16)) for j in range(17)]
    return [*points,(side*.68,.075,1.485),(side*.78,.14,.94)]


def _pickup_windshield(glass, root):
    # The thin pane follows the formed pillar instead of leaving an edge gap.
    vertices=[];faces=[];n=9
    for row,t in enumerate([.14,.25,.375,.5,.625,.75,.875,1.]):
        p=_pickup_front_curve(1,t);width,y,z=p.x-.024,p.y-.014,p.z
        if row==0:width,y,z=.75,-1.21,.96
        if row==7:width,y,z=.65,-.65,1.485
        for k in range(n):
            u=2*k/(n-1)-1
            vertices.append((width*u,y-.009*(1-u*u),z))
        if row:
            for k in range(n-1):
                a=(row-1)*n+k;faces.append((a,a+1,a+1+n,a+n))
    o=mesh('Pickup.Windshield',vertices,faces,glass,root)
    for p in o.data.polygons:p.use_smooth=True


def _pickup_mirror(side, rubber, alloy, root):
    # Source F214: a broad black capsule mounted beside the forward window base.
    rod('Pickup.Mirror stem',(side*.785,-1.10,1.005),(side*.87,-1.10,1.025),.017,rubber,20,root)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=1,location=(side*.91,-1.10,1.03))
    o=finish(bpy.context.object,'Pickup.Mirror',rubber,root);o.scale=(.095,.12,.06)
    for p in o.data.polygons:p.use_smooth=True
    rim=[(side*.91+.055*math.cos(k*math.tau/32),-.997,1.03+.034*math.sin(k*math.tau/32)) for k in range(32)]
    mesh('Pickup.Mirror glass',rim,[tuple(reversed(range(32)))],alloy,root)


def _pickup_fender(x, y, paint, root):
    # Rounded shoulder within the original lip's radial and lateral envelope.
    side=1 if x>0 else -1
    profile=[(.365,0.),(.377,0.),(.393,-.010),(.410,-.025),(.420,-.035)]
    vertices=[];faces=[];n=48;stride=len(profile)
    for j in range(n+1):
        a=math.pi*j/n
        vertices.extend((x+side*dx,y+r*math.cos(a),.32+r*math.sin(a)) for r,dx in profile)
        if j:
            for k in range(stride-1):
                p=(j-1)*stride+k;faces.append((p,p+1,p+1+stride,p+stride))
    if side<0:faces=[tuple(reversed(f)) for f in faces]
    o=mesh('Pickup.Fender lip',vertices,faces,paint,root)
    for p in o.data.polygons:p.use_smooth=True
    shell=o.modifiers.new('Flare thickness','SOLIDIFY');shell.thickness=.014


def _pickup():
    root=empty('Gray pickup.SPEAKER_BED')
    root['source_asset']='native authored compact pickup'
    root['forward']='-Y';root['driver_side']='+X'
    paint=_paint('Pickup.Gray metallic',(.20,.22,.23))
    rubber=material('Vehicle.Exterior rubber',(.010,.012,.014),.58)
    alloy=material('Vehicle.Chrome',(.49,.52,.55),.2,.9)
    glass=_glass('Pickup.Glass',.18)
    # Shaped side sill and center section leave the four wheel openings clear.
    cube('Pickup.Chassis',(0,0,.31),(1.45,4.30,.16),rubber,.045,root)
    # Formed outer skins retain the original inner wall and door/window envelope.
    for side in [-1,1]:_pickup_door(side,paint,root)
    cube('Pickup.Cabin floor',(0,-.34,.37),(1.45,1.35,.10),rubber,.015,root)
    cube('Pickup.Hood',(0,-1.49,.79),(1.64,1.08,.20),paint,.055,root)
    cube('Pickup.Front nose',(0,-2.056,.61),(1.68,.14,.43),paint,.04,root)
    # Cab frame uses trapezoid panels, with real window openings.
    # Shallow crowned compact-pickup roof: the reference has rounded shoulders,
    # while the first canary's eight-vertex cap read as a rectangular slab.
    roof_vertices=[]
    roof_faces=[]
    cross=[(-1.,-.043),(-.92,-.020),(-.68,-.004),(0.,0.),(.68,-.004),(.92,-.020),(1.,-.043)]
    sections=[(-.71,.62,1.490),(-.65,.67,1.530),(-.58,.70,1.548),
              (-.26,.71,1.552),(.02,.70,1.543),(.15,.68,1.526),(.20,.62,1.482)]
    for j,(y,width,z) in enumerate(sections):
        roof_vertices.extend((x*width,y,z+drop) for x,drop in cross)
        if j:
            for i in range(len(cross)-1):
                a=(j-1)*len(cross)+i
                roof_faces.append((a,a+1,a+1+len(cross),a+len(cross)))
    roof=mesh('Pickup.Cab roof',roof_vertices,roof_faces,paint,root)
    shell=roof.modifiers.new('Roof thin shell','SOLIDIFY');shell.thickness=.022;shell.offset=-1
    edge=roof.modifiers.new('Roof rounded hem','BEVEL');edge.width=.008;edge.segments=3
    for p in roof.data.polygons:p.use_smooth=True
    for side in [-1,1]:
        _pickup_front_pillar(side,paint,root)
        rear_pillar=rod('Pickup.Cab pillar',(side*.78,.20,.88),(side*.67,.12,1.49),.032,paint,24,root)
        for p in rear_pillar.data.polygons[2:]:p.use_smooth=True
        window=_pickup_side_window(side)
        # F214/F428 have the driver leaning through an open window.
        if side<0:mesh('Pickup.Side glass',window,[tuple(range(len(window)))],glass,root)
        line('Pickup.Window seal',window,.01,rubber,root,True)
        cube('Pickup.Handle',(side*.822,-.04,.90),(.025,.17,.031),rubber,.008,root)
        _pickup_mirror(side,rubber,alloy,root)
    _pickup_windshield(glass,root)
    cube('Pickup.Rear cab wall',(0,.19,.99),(1.52,.085,.22),paint,.025,root)
    mesh('Pickup.Rear cab glass',[(-.59,.239,1.10),(.59,.239,1.10),(.59,.17,1.47),(-.59,.17,1.47)],[(0,1,2,3)],glass,root)
    for x in [-.42,.42]:
        cube('Pickup.Seat',(x,-.32,.62),(.46,.49,.14),rubber,.05,root)
        cube('Pickup.Seatback',(x,-.01,.93),(.46,.14,.52),rubber,.06,root)
        for off in [-.085,.085]:
            rod('Pickup.Headrest post',(x+off,-.01,1.16),(x+off,-.01,1.25),.008,alloy,12,root)
        cube('Pickup.Headrest',(x,-.01,1.29),(.29,.14,.20),rubber,.045,root)
    cube('Pickup.Dashboard',(0,-1.06,.96),(1.44,.20,.15),rubber,.03,root)
    steering=_queue_steering('Pickup',root,(.42,-.79,1.08))
    rod('Pickup.Steering column',(.42,-1.035,.96),(.42,-.79,1.08),.032,rubber,20,root)
    cube('Pickup.Instrument hood',(.42,-.992,1.025),(.37,.15,.115),rubber,.035,root)
    _queue_seat_anchors('Pickup',root,.42,-.32,.69,-.08,.99)
    _queue_window_anchors('Pickup',root,{
        'sill':(.78,-.34,.94),'front':(.78,-1.17,.94),
        'rear':(.78,.14,.94),'top':(.68,-.34,1.49)})
    cube('Pickup.Bed floor',(0,1.25,.57),(1.55,1.91,.14),rubber,.015,root)
    for x in [-.81,.81]:
        cube('Pickup.Bed side',(x,1.22,.86),(.12,1.96,.47),paint,.045,root)
        cube('Pickup.Bed rail',(x,1.22,1.104),(.14,1.96,.035),rubber,.015,root)
    cube('Pickup.Tailgate',(0,2.18,.86),(1.58,.105,.47),paint,.04,root)
    cube('Pickup.Tailgate handle',(0,2.24,1.0),(.22,.018,.04),rubber,.01,root)
    speakerbox=material('Pickup.Speaker box carpet',(.025,.025,.027),.92)
    cone=material('Pickup.Subwoofer graphite',(.036,.038,.041),.63,.1)
    dustcap=material('Pickup.Subwoofer metallic dustcap',(.26,.28,.30),.27,.72)
    baffle=material('Pickup.Individual speaker baffles',(.045,.046,.048),.65)
    cube('Pickup.Quad sub enclosure',(0,1.25,.83),(1.37,1.67,.38),speakerbox,.025,root)
    for x in [-.34,.34]:
        for y in [.87,1.62]:
            cube('Pickup.Speaker baffle',(x,y,1.022),(.65,.72,.012),baffle,.008,root)
            _torus('Pickup.Subwoofer surround',(x,y,1.035),.253,.028,rubber,root,axis='Z')
            bpy.ops.mesh.primitive_cone_add(vertices=64,radius1=.235,radius2=.09,depth=.075,location=(x,y,1.015))
            o=finish(bpy.context.object,'Pickup.Subwoofer cone',cone,root)
            for p in o.data.polygons:p.use_smooth=True
            _torus('Pickup.Subwoofer trim',(x,y,1.032),.285,.008,alloy,root,axis='Z')
            rod('Pickup.Subwoofer center',(x,y,1.04),(x,y,1.061),.087,dustcap,48,root)
    for y in [-1.36,1.39]:
        for x in [-.76,.76]:
            _wheel('Pickup.Wheel',x,y,root,.32,alloy)
            _pickup_fender(x*1.1,y,paint,root)
    lamp=material('Vehicle.Headlamp reflector',(.55,.57,.51),.17,.68)
    red=material('Vehicle.Tail lens',(.31,.008,.006),.2,.18)
    cube('Pickup.Grille',(0,-2.14,.63),(.79,.025,.23),rubber,.01,root)
    for z in [.55,.61,.67,.73]:cube('Pickup.Grille bar',(0,-2.16,z),(.78,.016,.012),alloy,.003,root)
    for side in [-1,1]:
        cube('Pickup.Headlamp',(side*.61,-2.14,.66),(.32,.03,.21),lamp,.012,root)
        cube('Pickup.Taillamp',(side*.70,2.244,.85),(.15,.027,.32),red,.012,root)
    for y in [-2.18,2.25]:cube('Pickup.Chrome bumper',(0,y,.39),(1.72,.13,.14),alloy,.035,root)
    _plate('Pickup.Rear plate',2.322,.39,root,True,'UPH 240')
    return root


def _skyline_cabin(root):
    # The source GLB has only an exterior shell: no seat, dash or wheel mesh.
    # F246 shows the rim/hub, dashboard and dark bolstered seat prominently.
    trim=material('Skyline.Cabin charcoal',(.024,.025,.028),.72)
    black=material('Skyline.Cabin black',(.012,.013,.015),.57)
    textile=material('Skyline.Seat centers',(.033,.035,.039),.89)
    cube('Skyline.Cabin floor',(0,.05,.29),(1.32,1.70,.08),black,.015,root)
    cube('Skyline.Dashboard',(0,-.75,.855),(1.28,.34,.16),trim,.035,root)
    cube('Skyline.Dashboard fascia',(0,-.555,.80),(1.24,.06,.17),black,.018,root)
    cube('Skyline.Instrument hood',(-.34,-.584,.925),(.42,.20,.115),black,.035,root)
    for x in [-.52,.18,.49]:
        cube('Skyline.Dashboard vent',(x,-.515,.849),(.15,.025,.052),black,.006,root)
        for z in [.834,.847,.860]:
            cube('Skyline.Dashboard vent slat',(x,-.496,z),(.13,.008,.003),trim,0,root)
    cube('Skyline.Center console',(.04,-.46,.625),(.25,.20,.35),black,.025,root)
    cube('Skyline.Console radio',(.04,-.348,.70),(.19,.012,.055),trim,.004,root)
    for x in [-.34,.34]:
        cube('Skyline.Seat cushion',(x,.22,.48),(.47,.50,.14),black,.055,root)
        cube('Skyline.Seat cushion insert',(x,.20,.555),(.29,.40,.018),textile,.009,root)
        for side in [-1,1]:
            cube('Skyline.Seat base bolster',(x+side*.19,.22,.55),(.085,.46,.085),black,.035,root)
        back=cube('Skyline.Seatback',(x,.54,.84),(.47,.15,.57),black,.055,root)
        back.rotation_euler.x=math.radians(8.)
        face=cube('Skyline.Seatback insert',(x,.451,.85),(.29,.02,.46),textile,.012,root)
        face.rotation_euler.x=math.radians(8.)
        for side in [-1,1]:
            bolster=cube('Skyline.Seat side bolster',(x+side*.195,.44,.84),(.085,.11,.53),black,.035,root)
            bolster.rotation_euler.x=math.radians(8.)
        cube('Skyline.Headrest',(x,.565,1.205),(.29,.15,.20),black,.04,root)
    # F246 shows the back of the interior mirror below the windscreen header.
    # Roof probe at this XY is z1.311m: case/stem remain inside the real shell.
    rod('Skyline.Interior mirror stem',(.025,-.25,1.311),(.025,-.25,1.289),.008,black,16,root)
    cube('Skyline.Interior mirror case',(.025,-.25,1.26),(.25,.045,.075),black,.018,root)
    _queue_steering('Skyline',root,(-.34,-.355,.94),.182)
    rod('Skyline.Steering column',(-.34,-.60,.84),(-.34,-.355,.94),.03,black,20,root)
    _queue_seat_anchors('Skyline',root,-.34,.22,.565,.44,.84)
    _queue_window_anchors('Skyline',root,{
        'sill':(-.704,-.08,.925),'front':(-.706,-.595,.925),
        'rear':(-.704,.435,.925),'top':(-.508,.04,1.275)})


def _skyline(asset_dir):
    root=empty('Pink Skyline.R34')
    root['source_asset']='lexyc_r34'
    root['forward']='-Y';root['driver_side']='-X'
    objects=_import_flat(asset_dir/'nissan-skyline-r34.decoded.glb',root)
    # Original front bumper/plate is -Y. World bounds recorded from verified GLB.
    for ob in objects:
        for v in ob.data.vertices:
            p=v.co.copy()
            v.co=((p.x-1.7709)*(1.80/1.3674),(p.y+.75115)*(4.60/3.3403),(p.z-.2656)*(1.36/.9732))
        ob.name='Skyline.'+ob.name
        for slot in ob.material_slots:
            if slot.material and slot.material.name.startswith('Material.001'):
                slot.material=_paint('Skyline.Sakura pink',(.64,.072,.22))
            elif slot.material and slot.material.name.startswith('Material.006'):
                slot.material=_glass('Skyline.Window glass',.20)
        for p in ob.data.polygons:p.use_smooth=True
    # Retain the verified -Y front. Add only the reference-visible square tuner
    # bonnet and two vent banks; the original headlamps and taillamps stay put.
    body=next(o for o in objects if any(s.material and s.material.name=='Skyline.Sakura pink' for s in o.material_slots))
    pink=bpy.data.materials['Skyline.Sakura pink']
    vent=material('Skyline.Hood vent recess',(.012,.014,.016),.57)
    body.data.update()
    def bonnet_z(x,y):
        hit,point,normal,index=body.ray_cast(Vector((x,y,1.45)),Vector((0,0,-1)),distance=.9)
        if not hit:raise RuntimeError('Tuner bonnet must sit on the verified R34 hood')
        return point.z
    corners=[(-.38,-1.92),(.38,-1.92),(.38,-1.14),(-.38,-1.14)]
    lower=[(x,y,bonnet_z(x,y)+.002) for x,y in corners]
    upper=[(x,y,.832 if y<-1.5 else .968) for x,y in corners]
    panel=mesh('Skyline.Square tuner bonnet',lower+upper,
               [(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],pink,root)
    edge=panel.modifiers.new('Bonnet manufactured edge','BEVEL');edge.width=.007;edge.segments=2
    for side in [-1,1]:
        for j in range(6):
            y=-1.76+j*.105
            corners=[(side*.45,y-.022),(side*.61,y-.022),(side*.61,y+.022),(side*.45,y+.022)]
            pts=[(x,yy,bonnet_z(x,yy)+.004) for x,yy in corners]
            mesh('Skyline.Hood louver recess',pts,[(0,1,2,3)],vent,root)
            a,b=pts[2],pts[3]
            line('Skyline.Hood louver lip',[(a[0],a[1],a[2]+.004),(b[0],b[1],b[2]+.004)],.006,pink,root)
    _skyline_cabin(root)
    return root


def _clone_vehicle(source, name, color):
    root=empty(name)
    root['source_asset']=source.get('source_asset','native')
    paint=_paint(name+'.Paint',color)
    remap={source:root}
    pending=list(source.children_recursive)
    while pending:
        for ob in pending[:]:
            if ob.parent not in remap:continue
            clone=ob.copy()
            bpy.context.scene.collection.objects.link(clone)
            clone.name=name+'.'+ob.name
            clone.parent=remap[ob.parent]
            remap[ob]=clone
            for slot in clone.material_slots:
                if slot.material and ('paint' in slot.material.name.lower() or 'Sakura pink' in slot.material.name or 'Pickup.Gray metallic' in slot.material.name):
                    slot.link='OBJECT';slot.material=paint
            pending.remove(ob)
    return root


def build_vehicles(asset_dir):
    """Build 20 vehicles: hero, speaker pickup, pink R34, 17 queue vehicles.

    Assets must first be prepared with ``python -m uphill.prepare_assets``.
    Roots and wheels use meter units. No actors, camera, light or road is created.
    """
    asset_dir=Path(asset_dir)
    for name in ['mercedes-benz-190.decoded.glb','nissan-skyline-r34.decoded.glb']:
        if not (asset_dir/name).is_file():
            raise FileNotFoundError('Prepare pinned vehicle assets first: '+str(asset_dir/name))
    hero,wheels=_hero(asset_dir)
    pickup=_pickup()
    skyline=_skyline(asset_dir)
    colors=[(.26,.27,.28),(.39,.41,.38),(.045,.071,.11),(.26,.027,.022),(.055,.10,.075),
            (.31,.28,.20),(.12,.13,.14),(.54,.54,.50),(.025,.026,.03)]
    traffic=[]
    for j in range(17):
        source=[hero,skyline,hero,pickup][j%4]
        o=_clone_vehicle(source,'Queue.%02d'%(j+4),colors[j%len(colors)])
        # Small native silhouette variations among repeated queue models.
        o.scale=(1.+((j%3)-1)*.035,1.+((j%4)-1)*.045,1.+((j%3)-1)*.055)
        traffic.append(o)
    return {'hero':hero,'hero_wheels':wheels,'pickup':pickup,'skyline':skyline,'traffic':traffic,
            'pickup_cabin':_queue_cabin_api(pickup),'skyline_cabin':_queue_cabin_api(skyline)}
