"""Native V02 canary adaptations; source pixels are never read or embedded.

These are explicit first-pass body/cabin constructions for visual evaluation.
The licensed source GLBs remain unchanged; scene geometry is adapted in memory.
"""
import math


def material(name, color, metallic=0, roughness=.45):
    import bpy
    old = bpy.data.materials.get(name)
    if old:
        return old
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    p = mat.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color[:3], color[3] if len(color) > 3 else 1)
    p.inputs['Metallic'].default_value = metallic
    p.inputs['Roughness'].default_value = roughness
    return mat


def cube(name, location, scale, mat, bevel=0):
    import bpy
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object; obj.name = name; obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = obj.modifiers.new('Native edge radius', 'BEVEL'); mod.width = bevel; mod.segments = 3
        obj.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
    obj.data.materials.append(mat)
    return obj


def cylinder(name, location, radius, depth, mat, axis=(0, 0, 1), vertices=48):
    import bpy
    from mathutils import Vector
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location)
    obj = bpy.context.object; obj.name = name
    obj.rotation_euler = Vector(axis).to_track_quat('Z', 'Y').to_euler()
    obj.data.materials.append(mat)
    for face in obj.data.polygons: face.use_smooth = True
    return obj


def torus(name, location, radius, thickness, mat, axis=(0, 0, 1)):
    import bpy
    from mathutils import Vector
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=12, location=location, major_radius=radius, minor_radius=thickness)
    obj = bpy.context.object; obj.name = name
    obj.rotation_euler = Vector(axis).to_track_quat('Z', 'Y').to_euler()
    obj.data.materials.append(mat)
    for face in obj.data.polygons: face.use_smooth = True
    return obj


def line(name, points, radius, mat):
    import bpy
    data = bpy.data.curves.new(name, 'CURVE'); data.dimensions = '3D'; data.bevel_depth = radius; data.bevel_resolution = 3
    spl = data.splines.new('POLY'); spl.points.add(len(points) - 1)
    for pt, co in zip(spl.points, points): pt.co = (*co, 1)
    obj = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(obj); data.materials.append(mat)
    return obj


def mesh(name, vertices, faces, mat):
    import bpy
    data = bpy.data.meshes.new(name); data.from_pydata(vertices, [], faces); data.update()
    obj = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(obj); data.materials.append(mat)
    return obj


def wheel(center, side, label, spin_degrees=0):
    import bpy
    from mathutils import Vector
    x, y, z = center
    tire = material('V02 rubber', (.012, .014, .016), roughness=.62)
    metal = material('V02 dark wheel alloy', (.24, .25, .27), metallic=.86, roughness=.32)
    disc = material('V02 brake steel', (.23, .27, .30), metallic=.4, roughness=.52)
    pink = material('V02 magenta brake caliper', (.45, .006, .16), metallic=.22, roughness=.26)
    black = material('V02 recessed dark', (.004, .004, .005), roughness=.4)
    outer = x + side * .075
    obj = torus(label + ' tire', (x, y, z), .276, .048, tire, (1, 0, 0)); obj.scale.z = 1.8
    torus(label + ' outer rim', (outer, y, z), .242, .015, metal, (1, 0, 0))
    torus(label + ' inner rim', (outer - side * .025, y, z), .216, .010, metal, (1, 0, 0))
    cylinder(label + ' brake rotor', (outer - side * .042, y, z), .207, .012, disc, (1, 0, 0))
    cylinder(label + ' hub', (outer + side * .003, y, z), .064, .025, metal, (1, 0, 0))
    cube(label + ' caliper', (outer - side * .021, y + .148, z + .02), (.048, .069, .15), pink, .017)
    for i in range(10):
        angle = 2 * math.pi * i / 10 + math.radians(spin_degrees)
        points = []
        for radius, turn, width in [(.061, 0, .018), (.15, .035, .010), (.235, .06, .010)]:
            t = angle + turn
            for dx in [-.012, .012]:
                for sw in [-1, 1]:
                    points.append((outer + dx, y + radius * math.cos(t) + sw * width * math.sin(t), z + radius * math.sin(t) - sw * width * math.cos(t)))
        faces = [(0,1,3,2),(8,10,11,9)]
        for j in [0,4]: faces += [(j,j+4,j+5,j+1),(j+2,j+3,j+7,j+6),(j,j+2,j+6,j+4),(j+1,j+5,j+7,j+3)]
        sp = mesh(label + f' sculpted spoke {i}', points, faces, metal)
        bevel = sp.modifiers.new('Spoke edge radius', 'BEVEL'); bevel.width=.004; bevel.segments=2
    for i in range(5):
        angle = 2 * math.pi * i / 5
        cylinder(label + f' lug {i}', (outer + side * .020, y + .045 * math.cos(angle), z + .045 * math.sin(angle)), .009, .007, disc, (1, 0, 0), 6)
    for i in range(20):
        angle = 2 * math.pi * i / 20
        cylinder(label + f' rotor bore {i}', (outer - side * .034, y + .18 * math.cos(angle), z + .18 * math.sin(angle)), .0045, .001, black, (1,0,0), 10)


def seats():
    import bpy
    pink = material('V02 seat magenta shell', (.39, .005, .135), metallic=.18, roughness=.27)
    grey = material('V02 seat dark fabric', (.055, .058, .066), roughness=.8)
    dark = material('V02 seat hole interior', (.006,.006,.008), roughness=.9)
    for x, label in [(-.39,'passenger'),(.39,'driver')]:
        cube(label+' seat base',(x,-.22,.43),(.47,.55,.12),pink,.045)
        cube(label+' seat cushion',(x,-.18,.505),(.34,.42,.075),grey,.03)
        for side in [-1,1]:
            cube(label+' cushion bolster',(x+side*.205,-.21,.52),(.09,.53,.13),pink,.035)
        # Tapered six-level shell is authored geometry with two real harness apertures.
        verts=[]
        for zz, yy, half in [(.48,-.46,.21),(.70,-.49,.23),(.98,-.56,.26),(1.15,-.58,.21),(1.23,-.59,.15)]:
            verts += [(x-half,yy-.038,zz),(x+half,yy-.038,zz),(x+half,yy+.038,zz),(x-half,yy+.038,zz)]
        faces=[(0,3,2,1),(16,17,18,19)]
        for j in range(4):
            for k in range(4):faces.append((4*j+k,4*j+(k+1)%4,4*(j+1)+(k+1)%4,4*(j+1)+k))
        shell=mesh(label+' contoured bucket back',verts,faces,pink)
        for side in [-1,1]:
            cutter=cube(label+' harness aperture cutter',(x+side*.087,-.576,1.085),(.105,.24,.065),dark,.015)
            mod=shell.modifiers.new('Actual harness aperture','BOOLEAN');mod.operation='DIFFERENCE';mod.object=cutter
            bpy.context.view_layer.objects.active=shell
            bpy.ops.object.modifier_apply(modifier=mod.name)
            bpy.data.objects.remove(cutter,do_unlink=True)
        mod=shell.modifiers.new('Shell edge radius','BEVEL');mod.width=.015;mod.segments=3
        back=cube(label+' back padding',(x,-.455,.76),(.30,.09,.39),grey,.04);back.rotation_euler.x=math.radians(8)
        for side in [-1,1]:
            bolster=cube(label+' back side bolster',(x+side*.20,-.435,.77),(.095,.17,.42),pink,.035);bolster.rotation_euler.x=math.radians(8)


def _in_plane(origin, x, z, depth=0):
    # Vertical-ish dashboard face leaning toward the windshield.
    from mathutils import Vector
    return Vector(origin) + Vector((x, depth * -.94 + z * .342, depth * .342 + z * .94))


def dashboard():
    import bpy
    from mathutils import Vector, Matrix
    leather=material('V02 dashboard leather',(.013,.015,.018),roughness=.7)
    edge=material('V02 cabin soft black',(.029,.030,.033),roughness=.48)
    white=material('V02 gauge ink',(.76,.81,.78),roughness=.7)
    orange=material('V02 gauge needles',(.85,.12,.008),roughness=.5)
    black=material('V02 cluster background',(.0015,.002,.003),roughness=.28)
    cube('V02 dashboard upper shelf',(0,.96,.91),(1.48,.34,.18),leather,.06)
    cube('V02 dashboard lower',(0,.86,.73),(1.42,.27,.25),leather,.05)
    cube('V02 center console',(0,.35,.40),(.23,1.08,.28),edge,.04)
    cube('V02 center stereo',(0,.689,.725),(.22,.035,.11),black,.01)
    for i in range(9):cube('V02 equalizer bar '+str(i),(-.085+i*.021,.668,.725),(.012,.008,.014+(i%4)*.013),white,.001)
    for xx in [-.083,.083]:cylinder('V02 stereo knob',(xx,.661,.695),.014,.018,edge,(0,1,0),32)
    for xx in [-.16,.0,.16]:
        cube('V02 vent surround',(xx,.76,.89),(.13,.08,.055),black,.006)
        for zz in range(4):cube('V02 vent slat',(xx,.713,.874+zz*.009),(.116,.007,.003),edge,.001)
    cube('V02 integrated instrument hood',(.34,.79,1.015),(.59,.16,.25),leather,.055)
    cluster_origin=(.36,.698,1.015)
    for x in [-.16,.12]:
        center=_in_plane(cluster_origin,x,0)
        cylinder('V02 analog dial',center,.102,.012,black,(0,-.94,.342),64)
        torus('V02 analog dial rim',center,.102,.004,edge,(0,-.94,.342))
        max_number=180 if x<0 else 8
        for i in range(41):
            angle=math.radians(225-270*i/40)
            radii=(.085,.073) if i%5==0 else(.086,.081)
            pts=[_in_plane(center,r*math.cos(angle),r*math.sin(angle),.008) for r in radii]
            line('V02 gauge tick',pts,.0014,white)
        intervals=9 if x<0 else 8
        for i in range(intervals+1):
            angle=math.radians(225-270*i/intervals)
            data=bpy.data.curves.new('V02 authored gauge numeral','FONT');data.body=str(round(max_number*i/intervals));data.size=.014;data.align_x='CENTER';data.align_y='CENTER'
            obj=bpy.data.objects.new('V02 authored gauge numeral',data);bpy.context.scene.collection.objects.link(obj)
            obj.location=_in_plane(center,.061*math.cos(angle),.061*math.sin(angle),.010)
            obj.rotation_euler=(math.radians(70),0,0);data.materials.append(white)
        angle=math.radians(40 if x<0 else 110)
        line('V02 native needle',[_in_plane(center,0,0,.013),_in_plane(center,.069*math.cos(angle),.069*math.sin(angle),.013)],.0023,orange)
        cylinder('V02 needle pivot',_in_plane(center,0,0,.015),.005,.005,white,(0,-.94,.342),24)
    # Three-spoke Toyota-style wheel.  All glyph/emblem forms are native curves.
    center=Vector((.37,.47,.91));normal=Vector((0,-.94,.342));rotation=normal.to_track_quat('Z','Y').to_matrix()
    torus('V02 steering rim',center,.191,.021,edge,normal)
    for angle in [0,math.pi,math.radians(270)]:
        a=center+rotation@Vector((.05*math.cos(angle),.05*math.sin(angle),0))
        b=center+rotation@Vector((.176*math.cos(angle),.176*math.sin(angle),0))
        spoke=cube('V02 steering spoke',(a+b)/2,(.054,(b-a).length,.030),leather,.014)
        spoke.rotation_euler=(b-a).to_track_quat('Y','Z').to_euler()
    hub=cube('V02 steering hub',center+normal*.008,(.16,.07,.10),leather,.025)
    hub.rotation_euler=(math.radians(70),0,0)
    badge_center=center+normal*.057
    for label,sx,sy in [('outer',.027,.018),('horizontal',.024,.008),('vertical',.009,.017)]:
        pts=[badge_center+rotation@Vector((sx*math.cos(t*2*math.pi/48),sy*math.sin(t*2*math.pi/48),0)) for t in range(49)]
        line('V02 steering emblem '+label,pts,.0011,white)
    # Native handbrake and shifter, with pedals in the right-hand footwell.
    lever=cylinder('V02 shifter stalk',(0,.25,.61),.014,.19,edge);lever.rotation_euler.x=math.radians(-12)
    sphere=cube('V02 shift knob',(0,.27,.715),(.055,.055,.055),edge,.023)
    for x in [.23,.37,.50]:
        pedal=cube('V02 pedal',(x,.94,.27),(.067,.035,.12),edge,.01);pedal.rotation_euler.x=math.radians(-25)


def cup_and_phone_props():
    import bpy
    from mathutils import Vector, Matrix
    cupmat=material('V02 drink translucent purple',(.21,.07,.12),roughness=.23)
    cream=material('V02 drink foam',(.69,.43,.20),roughness=.65)
    white=material('V02 drink rim',(.8,.79,.74),roughness=.4)
    c=(.48,.25,.81)
    verts=[]
    for radius,z in [(.037,0),(.049,.15)]:
        for i in range(48):verts.append((c[0]+radius*math.cos(2*math.pi*i/48),c[1]+radius*math.sin(2*math.pi*i/48),c[2]+z))
    faces=[tuple(reversed(range(48))),tuple(range(48,96))]+[(i,(i+1)%48,(i+1)%48+48,i+48) for i in range(48)]
    obj=mesh('V02 tapered drink cup',verts,faces,cupmat)
    for p in obj.data.polygons:p.use_smooth=True
    torus('V02 drink lip',(c[0],c[1],c[2]+.15),.049,.003,white)
    cylinder('V02 native drink surface',(c[0],c[1],c[2]+.15),.046,.003,cream)
    line('V02 authored foam swirl',[(c[0]+(.006+.002*i)*math.cos(i*.6),c[1]+(.006+.002*i)*math.sin(i*.6),c[2]+.153) for i in range(18)],.0018,white)
    # The phone shell is a native first-canary prop.  It uses no screenshot or
    # screen crop; the game state is built from native rings and authored text.
    anchor=bpy.data.objects.new('V02 phone pose',None);bpy.context.scene.collection.objects.link(anchor)
    anchor.location=(.20,.07,.92);anchor.rotation_euler=(math.radians(65),math.radians(-15),math.radians(12))
    black=material('V02 phone black bezel',(.005,.006,.008),roughness=.22)
    screen=material('V02 phone cream screen',(.89,.83,.62),roughness=.5)
    for name,loc,sc,mat in [('shell',(0,0,0),(.074,.152,.009),black),('screen',(0,0,.005),(.066,.138,.002),screen)]:
        obj=cube('V02 phone '+name,loc,sc,mat,.006);obj.parent=anchor
    colors=[(.8,.05,.04),(.1,.65,.1),(.1,.24,.85),(.8,.6,.03)]
    for i in range(8):
        mat=material('V02 game ring '+str(i%4),colors[i%4],roughness=.4)
        obj=torus('V02 authored phone game ring',((i%4-1.5)*.009,-.035+(i//4)*.011,.008),.003,.0011,mat);obj.parent=anchor
    return ['phone placement awaiting hand contact registration','drink cup placement awaiting hand contact registration']


def adapt_mark_ii(config):
    import bpy
    pink=material('V02 pink sedan paint',(.69,.31,.47),metallic=.12,roughness=.24)
    source=[o for o in bpy.context.scene.objects if o.get('v02_asset_id')=='mark_ii_jzx100']
    for obj in source:
        if obj.type!='MESH':continue
        if obj.name in ['Object_9','Object_10','Object_18','Object_20','Object_21']:
            obj.hide_render=True
        for slot in obj.material_slots:
            if slot.material and slot.material.name=='standard':slot.material=pink
    for side in [-1,1]:
        for yy,label in [(1.43,'front'),(-1.265,'rear')]:wheel((side*.83,yy,.324),side,f'V02 {label} {side}',config.get('wheel_spin_degrees',12))
        cube('V02 pink side skirt',(side*.886,.08,.18),(.11,1.96,.14),pink,.018)
    if config.get('detailed_cabin'):
        if not config.get('licensed_seats'):seats()
        dashboard()
        if not config.get('external_props'):cup_and_phone_props()
    return {'adaptation':'MARK_II_NATIVE_WHEELS_AND_CABIN_R01','stock_wheels_and_seats_hidden':True,
            'body_asset_preserved':True,'cabin_created':bool(config.get('detailed_cabin')),
            'accepted_visual_match':False}


def _components(obj):
    adjacent=[[] for _ in obj.data.vertices]
    for edge in obj.data.edges:
        a,b=edge.vertices;adjacent[a].append(b);adjacent[b].append(a)
    seen=set();out=[]
    for start in range(len(adjacent)):
        if start in seen:continue
        seen.add(start);queue=[start];comp=[]
        while queue:
            i=queue.pop();comp.append(i)
            for j in adjacent[i]:
                if j not in seen:seen.add(j);queue.append(j)
        out.append(comp)
    return out


def open_bmw_hood(config):
    import bpy,bmesh
    from mathutils import Vector,Matrix
    bpy.context.view_layer.update()
    body=next(o for o in bpy.context.scene.objects if o.get('v02_asset_id')=='bmw_e92_race' and o.name=='Source_Car_Body')
    selected=set()
    for comp in _components(body):
        pts=[body.matrix_world@body.data.vertices[i].co for i in comp]
        low=[min(v[k] for v in pts) for k in range(3)];high=[max(v[k] for v in pts) for k in range(3)]
        if low[1]>.75 and low[2]>.52 and low[0]>-.741 and high[0]<.741:
            selected.update(comp)
    if not 500<len(selected)<4000:raise ValueError(f'Unexpected hood component selection: {len(selected)}')
    order=sorted(selected); remap={v:i for i,v in enumerate(order)}
    verts=[body.matrix_world@body.data.vertices[i].co for i in order]
    faces=[[remap[i] for i in f.vertices] for f in body.data.polygons if all(i in selected for i in f.vertices)]
    pivot=Vector((0,.79,.80));rotation=Matrix.Rotation(math.radians(config.get('hood_open_degrees',72)),3,'X')
    hood=mesh('V02 white coupe open licensed hood',[pivot+rotation@(v-pivot) for v in verts],faces,material('V02 white coupe paint',(.78,.78,.75),metallic=.15,roughness=.27))
    bm=bmesh.new();bm.from_mesh(body.data);bm.verts.ensure_lookup_table();bmesh.ops.delete(bm,geom=[bm.verts[i] for i in selected],context='VERTS');bm.to_mesh(body.data);bm.free()
    dark=material('V02 engine black',(.009,.010,.012),roughness=.6)
    alloy=material('V02 engine alloy',(.19,.21,.22),metallic=.85,roughness=.32)
    insulation=[(-.50,.99,.695),(-.40,.89,.695),(.40,.89,.695),(.50,.99,.695),(.50,1.73,.695),(.40,1.85,.695),(-.40,1.85,.695),(-.50,1.73,.695)]
    mesh('V02 native hood insulation',[pivot+rotation@(Vector(v)-pivot) for v in insulation],[tuple(range(8))],dark)
    cube('V02 open engine bay',(0,1.35,.48),(1.3,1.12,.13),dark,.025)
    cube('V02 engine block',(0,1.29,.61),(.5,.72,.23),alloy,.035)
    cube('V02 engine top cover',(-.04,1.32,.755),(.43,.54,.07),dark,.022)
    cube('V02 battery',(-.48,.97,.65),(.22,.28,.23),dark,.015)
    cylinder('V02 coolant tank',(.49,1.15,.66),.09,.18,material('V02 coolant plastic',(.68,.65,.50),roughness=.4))
    for x in [-.34,.34]:
        line('V02 engine intake hose',[(x,1.03,.72),(x,1.28,.78),(x*.75,1.58,.69)],.045,dark)
    for y in [1.06,1.18,1.30,1.42,1.54]:cube('V02 valve rib',(-.04,y,.80),(.35,.015,.015),alloy,.004)
    cube('V02 radiator',(0,1.94,.5),(1.04,.08,.31),dark,.02)
    for x in [-.5,-.25,0,.25,.5]:cube('V02 radiator ribs',(x,1.99,.51),(.012,.025,.25),alloy,.002)
    # Native underside stiffeners move with the real extracted hood geometry.
    white=hood.data.materials[0]
    for xx in [-.49,.0,.49]:
        pts=[pivot+rotation@(Vector((xx,y,.71))-pivot) for y in [.91,1.25,1.65,1.91]]
        line('V02 hood underside rib',pts,.018,white)
    # Rear wing is not part of the observed opening car. Remove only disconnected
    # plastic components above the rear deck, leaving the licensed body intact.
    plastic=next(o for o in bpy.context.scene.objects if o.get('v02_asset_id')=='bmw_e92_race' and o.name=='Source_plastik_teile')
    delete=set()
    for comp in _components(plastic):
        pts=[plastic.matrix_world@plastic.data.vertices[i].co for i in comp]
        if max(v.y for v in pts)<-1.98 and min(v.z for v in pts)>1.02:delete.update(comp)
    if delete:
        bm=bmesh.new();bm.from_mesh(plastic.data);bm.verts.ensure_lookup_table();bmesh.ops.delete(bm,geom=[bm.verts[i] for i in delete],context='VERTS');bm.to_mesh(plastic.data);bm.free()
    for obj in bpy.context.scene.objects:
        if obj.get('v02_asset_id')=='bmw_e92_race' and obj.type=='MESH':
            if obj.name.startswith('Source_Felge'):
                obj.data.materials.clear();obj.data.materials.append(material('V02 white coupe dark wheel',(.016,.018,.022),metallic=.75,roughness=.27))
    return {'adaptation':'OPEN_LICENSED_BMW_HOOD_R01','extracted_hood_vertices':len(selected),'rear_wing_vertices_removed':len(delete),
            'actual_opening_vehicle_identity_confirmed':False,'accepted_visual_match':False}


def smoke(location, scale, name, density=.35, soft_edges=False):
    import bpy
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=location)
    obj=bpy.context.object;obj.name=name;obj.scale=scale
    mat=bpy.data.materials.new(name+' native volume');mat.use_nodes=True
    nodes=mat.node_tree.nodes;nodes.clear();out=nodes.new('ShaderNodeOutputMaterial');vol=nodes.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value=(.5,.53,.55,1);vol.inputs['Anisotropy'].default_value=.15
    noise=nodes.new('ShaderNodeTexNoise');noise.noise_dimensions='3D';noise.inputs['Scale'].default_value=4;noise.inputs['Detail'].default_value=3
    mult=nodes.new('ShaderNodeMath');mult.operation='MULTIPLY';mult.inputs[1].default_value=density
    mat.node_tree.links.new(noise.outputs['Fac'],mult.inputs[0]);mat.node_tree.links.new(mult.outputs[0],vol.inputs['Density']);mat.node_tree.links.new(vol.outputs['Volume'],out.inputs['Volume'])
    if soft_edges:
        # Native density reaches zero at the container boundary. The noise
        # threshold breaks the dense spherical mass into irregular wisps.
        vol.inputs['Color'].default_value=(.94,.95,.96,1)
        noise.inputs['Scale'].default_value=6
        noise.inputs['Detail'].default_value=5
        noise.inputs['Roughness'].default_value=.7
        noise.inputs['Distortion'].default_value=1.2
        noise.noise_dimensions='4D';noise.inputs['W'].default_value=bpy.context.scene.frame_current/24*.7
        coord=nodes.new('ShaderNodeTexCoord')
        subtract=nodes.new('ShaderNodeVectorMath');subtract.operation='SUBTRACT';subtract.inputs[1].default_value=(.5,.5,.5)
        length=nodes.new('ShaderNodeVectorMath');length.operation='LENGTH'
        fade=nodes.new('ShaderNodeMapRange');fade.clamp=True
        fade.inputs['From Min'].default_value=.05;fade.inputs['From Max'].default_value=.48
        fade.inputs['To Min'].default_value=1.;fade.inputs['To Max'].default_value=0.
        soften=nodes.new('ShaderNodeMath');soften.operation='MULTIPLY'
        links=mat.node_tree.links
        threshold=nodes.new('ShaderNodeMapRange');threshold.clamp=True
        threshold.inputs['From Min'].default_value=.40;threshold.inputs['From Max'].default_value=.68
        threshold.inputs['To Min'].default_value=0;threshold.inputs['To Max'].default_value=1
        links.new(noise.outputs['Fac'],threshold.inputs['Value'])
        links.new(threshold.outputs['Result'],mult.inputs[0])
        links.new(coord.outputs['Generated'],subtract.inputs[0]);links.new(subtract.outputs['Vector'],length.inputs[0])
        links.new(length.outputs['Value'],fade.inputs['Value']);links.new(fade.outputs['Result'],soften.inputs[0])
        links.new(mult.outputs[0],soften.inputs[1]);links.new(soften.outputs[0],vol.inputs['Density'])
        # A restrained density-coupled illustrated lift keeps steam readable
        # inside the dark engine bay, with no emissive container silhouette.
        lift=nodes.new('ShaderNodeMath');lift.operation='MULTIPLY';lift.inputs[1].default_value=.18
        links.new(soften.outputs[0],lift.inputs[0]);links.new(lift.outputs[0],vol.inputs['Emission Strength'])
        vol.inputs['Emission Color'].default_value=(.5,.52,.55,1)
    obj.data.materials.append(mat)


def apply_native_geometry(config):
    receipts=[]
    if config.get('mark_ii'):receipts.append(adapt_mark_ii(config['mark_ii']))
    if config.get('open_bmw_hood'):receipts.append(open_bmw_hood(config['open_bmw_hood']))
    if config.get('open_f82'):
        from asset_adaptations_r04 import open_f82
        receipts.append(open_f82(config['open_f82']))
    if config.get('licensed_rims'):
        from asset_adaptations_r04 import licensed_rims
        receipts.extend(licensed_rims(config['licensed_rims']))
    for item in config.get('smoke',[]):smoke(item['location'],item['scale'],item['name'],item.get('density',.35),item.get('soft_edges',False))
    return receipts
