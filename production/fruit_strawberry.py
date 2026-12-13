"""Native Blender strawberry and macro tabletop assets.

Authored from the supplied 1080x1920 strawberry video; no image textures or
reference footage are used. All meshes/materials remain editable in Blender.
API: build_strawberry(), build_macro_environment(). Scene/camera/render settings
are intentionally untouched. The root controller determines pose and animation.
"""
import math
import random
import bpy
from mathutils import Vector
from mathutils.kdtree import KDTree


def _mat(name):
    old = bpy.data.materials.get(name)
    if old:
        return old
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def _node(m, kind, name=None):
    n = m.node_tree.nodes.new(kind)
    if name:
        n.name = name
        n.label = name
    return n


def _link(m, a, ao, b, bi):
    m.node_tree.links.new(a.outputs[ao], b.inputs[bi])


def _math(m, op, a=None, b=None):
    n = _node(m, 'ShaderNodeMath')
    n.operation = op
    for i, v in enumerate((a, b)):
        if isinstance(v, tuple):
            _link(m, v[0], v[1], n, i)
        elif v is not None:
            n.inputs[i].default_value = v
    return n


def _ramp(m, points):
    n = _node(m, 'ShaderNodeValToRGB')
    r = n.color_ramp
    while len(r.elements) > 2:
        r.elements.remove(r.elements[-1])
    r.elements[0].position, r.elements[0].color = points[0]
    r.elements[1].position, r.elements[1].color = points[-1]
    for pos, color in points[1:-1]:
        r.elements.new(pos).color = color
    return n


def _principled(m, color, roughness, metallic=0):
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = color
    bs.inputs['Roughness'].default_value = roughness
    bs.inputs['Metallic'].default_value = metallic
    return bs


def _rest_coordinates(m):
    """Coordinates authored before renderer mesh baking, slicing and scaling.

    bmesh's vertex interpolation preserves this FLOAT_VECTOR point attribute
    on cut intersections. Object/Generated coordinates would instead drift
    after the parent controller recenters and magnifies a retained piece.
    """
    tex = _node(m, 'ShaderNodeAttribute', 'STRAWBERRY_REST_POSITION')
    tex.attribute_name = 'strawberry_rest_position'
    return tex


def make_skin_material():
    m = _mat('S_Strawberry_Skin_Glossy_Red')
    if len(m.node_tree.nodes) > 2:
        return m
    bs = _principled(m, (.64, .022, .003, 1), .235)
    bs.inputs['Coat Weight'].default_value = .30
    bs.inputs['Coat Roughness'].default_value = .21
    bs.inputs['Subsurface Weight'].default_value = .075
    bs.inputs['Subsurface Radius'].default_value = (1.0, .22, .13)
    tex = _rest_coordinates(m)
    noise = _node(m, 'ShaderNodeTexNoise', 'Subtle uneven ripeness')
    noise.inputs['Scale'].default_value = 3.6
    noise.inputs['Detail'].default_value = 3.0
    noise.inputs['Roughness'].default_value = .65
    _link(m, tex, 'Vector', noise, 'Vector')
    ramp = _ramp(m, [(.12, (.46, .011, .0015, 1)), (.42, (.59, .021, .0025, 1)), (.72, (.72, .035, .004, 1)), (.93, (.80, .049, .007, 1))])
    _link(m, noise, 'Fac', ramp, 'Fac')
    attribute = _node(m, 'ShaderNodeAttribute', 'Dimple halo mask')
    attribute.attribute_name = 'seed_halo'
    mix = _node(m, 'ShaderNodeMixRGB', 'Pale achenes sockets')
    mix.blend_type = 'MIX'
    _link(m, attribute, 'Fac', mix, 0)
    _link(m, ramp, 'Color', mix, 1)
    mix.inputs[2].default_value = (.95, .21, .062, 1)
    _link(m, mix, 0, bs, 'Base Color')
    micro = _node(m, 'ShaderNodeTexNoise', 'Skin micropores')
    micro.inputs['Scale'].default_value = 150
    micro.inputs['Detail'].default_value = 2
    _link(m, tex, 'Vector', micro, 'Vector')
    bump = _node(m, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = .11
    bump.inputs['Distance'].default_value = .004
    _link(m, micro, 'Fac', bump, 'Height')
    _link(m, bump, 'Normal', bs, 'Normal')
    return m


def make_flesh_material():
    m = _mat('S_Strawberry_Cut_Flesh_Fibres_Core')
    if len(m.node_tree.nodes) > 2:
        return m
    bs = _principled(m, (.94, .108, .076, 1), .32)
    bs.inputs['Coat Weight'].default_value = .18
    bs.inputs['Coat Roughness'].default_value = .25
    bs.inputs['Subsurface Weight'].default_value = .085
    bs.inputs['Subsurface Radius'].default_value = (.35, .10, .05)
    tex = _rest_coordinates(m)
    sep = _node(m, 'ShaderNodeSeparateXYZ')
    _link(m, tex, 'Vector', sep, 'Vector')
    # Ellipsoidal white central pith, consistent on every planar cut.
    xx = _math(m, 'MULTIPLY', (sep, 'X'), (sep, 'X'))
    yy = _math(m, 'MULTIPLY', (sep, 'Y'), (sep, 'Y'))
    xy = _math(m, 'ADD', (xx, 0), (yy, 0))
    # The source's first transverse cap has an oval cream pith about one
    # third of its height; the original R02 coefficient16 made it only21%.
    xy = _math(m, 'MULTIPLY', (xy, 0), 6.6)
    zz = _math(m, 'SUBTRACT', (sep, 'Z'), .25)
    zz = _math(m, 'MULTIPLY', (zz, 0), (zz, 0))
    rr = _math(m, 'ADD', (xy, 0), (zz, 0))
    rr = _math(m, 'SQRT', (rr, 0))
    core = _ramp(m, [(.84, (1, 1, 1, 1)), (.95, (.82, .82, .82, 1)), (1.0, (0, 0, 0, 1))])
    _link(m, rr, 0, core, 'Fac')
    noise = _node(m, 'ShaderNodeTexNoise', 'Juice mottling')
    noise.inputs['Scale'].default_value = 7.5
    noise.inputs['Detail'].default_value = 3
    _link(m, tex, 'Vector', noise, 'Vector')
    # R03 Cycles cap medians were RGB187,76,54 against reference226,99,76.
    # Raise the cut tissue itself while preserving the darker red outer skin.
    red = _ramp(m, [(.17, (.81, .081, .056, 1)), (.51, (.94, .108, .076, 1)), (.85, (1.0, .137, .098, 1))])
    _link(m, noise, 'Fac', red, 'Fac')
    cells = _node(m, 'ShaderNodeTexVoronoi', 'Fine wet tissue cells')
    cells.feature = 'DISTANCE_TO_EDGE'
    cells.inputs['Scale'].default_value = 110
    _link(m, tex, 'Vector', cells, 'Vector')
    cellr = _ramp(m, [(0.0, (.92, .53, .38, 1)), (.022, (.98, .25, .17, 1)), (.055, (.80, .065, .037, 1))])
    _link(m, cells, 'Distance', cellr, 'Fac')
    tissue = _node(m, 'ShaderNodeMixRGB')
    tissue.inputs[0].default_value = .035
    _link(m, red, 'Color', tissue, 1)
    _link(m, cellr, 'Color', tissue, 2)
    # Radial vascular fibres are selected in the current cut plane, so a
    # longitudinal cut exposes a cream star instead of featureless flat flesh.
    geo = _node(m, 'ShaderNodeNewGeometry')
    tr = _node(m, 'ShaderNodeVectorTransform')
    tr.vector_type = 'NORMAL'; tr.convert_from = 'WORLD'; tr.convert_to = 'OBJECT'
    _link(m, geo, 'Normal', tr, 'Vector')
    # The corrected production pose bakes +90 degrees around X into mesh
    # coordinates. Bring cut normals back to the authored rest-position frame.
    inverse_bake = _node(m, 'ShaderNodeVectorRotate', 'INVERSE_X90_FRUIT_BAKE')
    inverse_bake.rotation_type = 'AXIS_ANGLE'
    inverse_bake.inputs['Axis'].default_value = (1, 0, 0)
    inverse_bake.inputs['Angle'].default_value = -math.pi / 2
    _link(m, tr, 'Vector', inverse_bake, 'Vector')
    ab = _node(m, 'ShaderNodeVectorMath'); ab.operation = 'ABSOLUTE'
    _link(m, inverse_bake, 'Vector', ab, 0)
    ns = _node(m, 'ShaderNodeSeparateXYZ'); _link(m, ab, 'Vector', ns, 'Vector')
    use_y = _math(m, 'GREATER_THAN', (ns, 'X'), (ns, 'Y'))
    inverse = _math(m, 'SUBTRACT', 1, (use_y, 0))
    hx = _math(m, 'MULTIPLY', (sep, 'X'), (inverse, 0))
    hy = _math(m, 'MULTIPLY', (sep, 'Y'), (use_y, 0))
    hh = _math(m, 'ADD', (hx, 0), (hy, 0))
    vz = _math(m, 'SUBTRACT', (sep, 'Z'), .25)
    angle_side = _math(m, 'ARCTAN2', (vz, 0), (hh, 0))
    angle_top = _math(m, 'ARCTAN2', (sep, 'Y'), (sep, 'X'))
    major = _math(m, 'MAXIMUM', (ns, 'X'), (ns, 'Y'))
    top = _math(m, 'GREATER_THAN', (ns, 'Z'), (major, 0))
    not_top = _math(m, 'SUBTRACT', 1, (top, 0))
    ascale = _math(m, 'MULTIPLY', (angle_side, 0), (not_top, 0))
    bscale = _math(m, 'MULTIPLY', (angle_top, 0), (top, 0))
    angle = _math(m, 'ADD', (ascale, 0), (bscale, 0))
    angle = _math(m, 'MULTIPLY', (angle, 0), 9.0)
    # Paired R04 Cycles32 already matches the cap/core color. Only soften
    # the visibly angular, high-contrast spokes into gently varying fibres.
    fibre_noise = _node(m, 'ShaderNodeTexNoise', 'Broad vascular strand waviness')
    fibre_noise.inputs['Scale'].default_value = 3.4
    fibre_noise.inputs['Detail'].default_value = 1.0
    fibre_noise.inputs['Roughness'].default_value = .45
    _link(m, tex, 'Vector', fibre_noise, 'Vector')
    waviness = _math(m, 'MULTIPLY', (fibre_noise, 'Fac'), .15)
    angle = _math(m, 'ADD', (angle, 0), (waviness, 0))
    ray = _math(m, 'SINE', (angle, 0))
    ray = _math(m, 'ABSOLUTE', (ray, 0))
    ray_width = _math(m, 'MULTIPLY', (fibre_noise, 'Fac'), .060)
    ray_width = _math(m, 'ADD', (ray_width, 0), .035)
    ray_ratio = _math(m, 'DIVIDE', (ray, 0), (ray_width, 0))
    feather = _ramp(m, [(.30, (1, 1, 1, 1)),
                       (1.0, (.15, .15, .15, 1)), (1.5, (0, 0, 0, 1))])
    feather.name = 'Soft vascular fibre edges'
    feather.color_ramp.interpolation = 'EASE'
    _link(m, ray_ratio, 0, feather, 'Fac')
    ray = _math(m, 'MULTIPLY', (feather, 'Color'), .66)
    fibred = _node(m, 'ShaderNodeMixRGB', 'Irregular pale radial vascular strands')
    _link(m, ray, 0, fibred, 0)
    _link(m, tissue, 0, fibred, 1)
    fibred.inputs[2].default_value = (.98, .82, .73, 1)
    # A slightly translucent pink-grey pith with fine longitudinal variation,
    # surrounded by the pale ring visible in the actual source at frame60.
    core_coords = _node(m, 'ShaderNodeVectorMath', 'Pith fibre coordinates')
    core_coords.operation = 'MULTIPLY'
    core_coords.inputs[1].default_value = (22.0, 2.2, 1.0)
    _link(m, tex, 'Vector', core_coords, 0)
    core_noise = _node(m, 'ShaderNodeTexNoise', 'Fine pith fibre translucency')
    core_noise.inputs['Scale'].default_value = 1.0
    core_noise.inputs['Detail'].default_value = 2.0
    core_noise.inputs['Roughness'].default_value = .55
    _link(m, core_coords, 'Vector', core_noise, 'Vector')
    core_color = _ramp(m, [(.14, (.80, .79, .82, 1)), (.52, (.88, .87, .90, 1)), (.88, (.94, .93, .95, 1))])
    _link(m, core_noise, 'Fac', core_color, 'Fac')
    core_ring = _ramp(m, [(.70, (0, 0, 0, 1)), (.83, (.72, .72, .72, 1)), (.94, (1, 1, 1, 1)), (1.0, (.20, .20, .20, 1))])
    _link(m, rr, 0, core_ring, 'Fac')
    ring_color = _node(m, 'ShaderNodeMixRGB', 'Pale pith boundary ring')
    _link(m, core_ring, 'Color', ring_color, 0)
    _link(m, core_color, 'Color', ring_color, 1)
    ring_color.inputs[2].default_value = (.99, .96, .93, 1)
    mix = _node(m, 'ShaderNodeMixRGB', 'Cream pith into red flesh')
    _link(m, core, 'Color', mix, 0)
    _link(m, fibred, 0, mix, 1)
    _link(m, ring_color, 0, mix, 2)
    _link(m, mix, 0, bs, 'Base Color')
    bump = _node(m, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = .08
    bump.inputs['Distance'].default_value = .0015
    _link(m, cells, 'Distance', bump, 'Height')
    _link(m, bump, 'Normal', bs, 'Normal')
    return m


def _surface(theta, phi):
    s, c = math.sin(theta), math.cos(theta)
    radius = 1.04 * s * (.93 + .25 * c)
    # Slight fivefold biological asymmetry, with a rounded broad shoulder.
    radius *= 1 + .016 * math.cos(5 * phi + .4) * s
    return Vector((radius * math.cos(phi), radius * math.sin(phi), 1.30 * c - .10))


def _normal(theta, phi):
    e = .0003
    dp = _surface(theta, phi + e) - _surface(theta, phi - e)
    dt = _surface(theta + e, phi) - _surface(theta - e, phi)
    n = dt.cross(dp).normalized()
    return n


def _mesh_obj(name, verts, faces, material, root=None, smooth=True):
    mesh = bpy.data.meshes.new(name + '_Mesh')
    mesh.from_pydata(verts, [], faces)
    rest = mesh.attributes.new('strawberry_rest_position', 'FLOAT_VECTOR', 'POINT')
    rest.data.foreach_set('vector', [component for point in verts for component in point])
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if root:
        obj.parent = root
    for p in mesh.polygons:
        p.use_smooth = smooth
    return obj


def build_strawberry():
    """Return fully native mesh group, upright Z axis before parent posing.

    All meshes use skin/own surface at slot 0 and strawberry flesh at slot 1;
    the body has native socket depressions and a seed_halo point attribute.
    Body bounds ≈(-1,-1,-1.40)..(1,1,1.20). Calyx reaches Z=1.62.
    """
    root = bpy.data.objects.new('S_Strawberry_Root', None)
    bpy.context.collection.objects.link(root)
    skin, flesh = make_skin_material(), make_flesh_material()
    rng = random.Random(6173)
    seeds = []
    # Staggered achenes distributed over surface, with gentle irregularity.
    for ring in range(15):
        theta = .28 + ring * (math.pi - .57) / 14
        n = max(5, int(24 * math.sin(theta)))
        for j in range(n):
            ph = (j + (ring % 2) * .5) * 2 * math.pi / n
            th = theta + rng.uniform(-.023, .023)
            ph += rng.uniform(-.018, .018)
            p = _surface(th, ph)
            nrm = _normal(th, ph)
            seeds.append((p, nrm, th, ph, rng.uniform(.85, 1.16)))
    kd = KDTree(len(seeds))
    for idx, (p, _, _, _, _) in enumerate(seeds):
        kd.insert(p, idx)
    kd.balance()
    # Use each achene's tangent frame for a longer oval socket. Source S60
    # has broad crescent recesses, while R04's isotropic holes looked round.
    socket_frames = []
    for p, nrm, th, ph, _ in seeds:
        tangent = (_surface(th+.005, ph)-_surface(th-.005, ph)).normalized()
        socket_frames.append((tangent, tangent.cross(nrm).normalized(), nrm))
    verts, faces, halos = [], [], []
    rings, segs = 112, 192
    for i in range(rings + 1):
        theta = max(.00001, min(math.pi-.00001, math.pi * i / rings))
        for j in range(segs):
            phi = 2 * math.pi * j / segs
            p = _surface(theta, phi)
            nrm = _normal(theta, phi)
            nearest, seed_index, _ = kd.find(p)
            tangent, across, seed_normal = socket_frames[seed_index]
            delta = p-nearest
            d = math.sqrt((delta.dot(tangent)/1.35)**2 +
                          (delta.dot(across)/1.05)**2 + delta.dot(seed_normal)**2)
            dimple = -.0432 * math.exp(-(d / .049) ** 2)
            rim = .010 * math.exp(-((d - .062) / .019) ** 2)
            p += nrm * (dimple + rim)
            verts.append(tuple(p))
            halos.append(.24 * math.exp(-((d - .043) / .027) ** 2))
    for i in range(rings):
        for j in range(segs):
            a, b = i * segs + j, i * segs + ((j+1) % segs)
            faces.append((a, a+segs, b+segs, b))
    body = _mesh_obj('S_Strawberry_Body', verts, faces, skin, root)
    body.data.materials.append(flesh)
    attr = body.data.attributes.new('seed_halo', 'FLOAT', 'POINT')
    for i, value in enumerate(halos):
        attr.data[i].value = value
    # Achenes are one mesh, separate connected islands, convenient for bisection.
    seedmat = _mat('S_Achenes_Warm_Yellow')
    sbs = _principled(seedmat, (.83, .59, .23, 1), .29)
    sbs.inputs['Coat Weight'].default_value = .14
    sv, sf = [], []
    for p, nrm, th, ph, scale in seeds:
        tangent = (_surface(th+.005, ph)-_surface(th-.005, ph)).normalized()
        across = tangent.cross(nrm).normalized()
        center = p - nrm * .022
        start = len(sv)
        for lat in range(7):
            aa = math.pi * lat / 6
            for lon in range(10):
                bb = 2 * math.pi * lon / 10
                taper = .79 + .21 * math.sin(aa)
                q = center + tangent * (math.cos(aa)*.0265*scale)
                q += across * (math.sin(aa)*math.cos(bb)*.0185*scale*taper)
                q += nrm * (math.sin(aa)*math.sin(bb)*.010*scale)
                sv.append(tuple(q))
        for lat in range(6):
            for lon in range(10):
                a=start+lat*10+lon; b=start+lat*10+(lon+1)%10
                sf.append((a,b,b+10,a+10))
    achenes = _mesh_obj('S_Strawberry_Achenes', sv, sf, seedmat, root)
    achenes.data.materials.append(flesh)
    # Leaf calyx is clearly visible to the left of the first whole strawberry.
    leafmat = _mat('S_Calyx_Green')
    lbs = _principled(leafmat, (.075, .26, .025, 1), .48)
    lbs.inputs['Subsurface Weight'].default_value = .07
    lv, lf = [], []
    for j in range(7):
        angle = j*2*math.pi/7 + .16
        length = .64 + .13 * (j % 3)/2
        start = len(lv)
        for k in range(13):
            u = k/12
            r = .06 + u * length
            width = .16 * math.sin(math.pi*u) * (1+.10*math.sin(u*9*math.pi))
            z = 1.17 - .39 * u + .12 * math.sin(math.pi*u)
            for side in (-1, 0, 1):
                dz = .035 * math.sin(math.pi*u) * (1-abs(side))
                lv.append((r*math.cos(angle)-side*width*math.sin(angle), r*math.sin(angle)+side*width*math.cos(angle), z+dz))
        for k in range(12):
            for s in range(2):
                a=start+k*3+s
                lf.append((a,a+3,a+4,a+1))
    calyx = _mesh_obj('S_Strawberry_Calyx', lv, lf, leafmat, root)
    calyx.data.materials.append(flesh)
    solid = calyx.modifiers.new('Leaf thickness', 'SOLIDIFY'); solid.thickness=.008
    sub = calyx.modifiers.new('Soft leaf form', 'SUBSURF'); sub.levels=1; sub.render_levels=1
    # Source opening has a long, almost screen-horizontal green cylinder.
    # Native +Y lean becomes +Z after the agreed +X90 bake, countering the
    # camera's downward view while the authored +Z axis projects screen-left.
    stemv, stemf = [], []
    stem_axis = Vector((.025, .18, .70)).normalized()
    stem_u = stem_axis.cross(Vector((0, 1, 0))).normalized()
    stem_v = stem_axis.cross(stem_u).normalized()
    for k in range(9):
        u=k/8
        center = Vector((.025*u, .18*u, 1.17+.70*u))
        rad=.075*(1-.03*u)
        for j in range(10):
            ph=j*2*math.pi/10
            stemv.append(tuple(center+rad*(stem_u*math.cos(ph)+stem_v*math.sin(ph))))
    for k in range(8):
        for j in range(10):
            a=k*10+j;b=k*10+(j+1)%10;stemf.append((a,b,b+10,a+10))
    stemf += [tuple(reversed(range(10))), tuple(range(80,90))]
    stem = _mesh_obj('S_Strawberry_Stem', stemv, stemf, leafmat, root)
    stem.data.materials.append(flesh)
    return {'root': root, 'objects': [body, achenes, calyx, stem],
            'body':body, 'flesh_material':flesh,
            'bounds':((-1.04,-1.04,-1.40),(1.04,1.04,1.90)),
            'body_bounds':((-1.04,-1.04,-1.40),(1.04,1.04,1.20)),
            # Actual native mesh union before the R03 stem extension. Root
            # preserves this framing for previous==0, so camera and first
            # slicing plane remain identical to the verified two-key fit.
            'framing_bounds':((-0.9894347190856934,-1.0087015628814697,-1.399999976158142),
                              (1.0184288024902344,0.9968276619911194,1.6200000047683716)),
            'seed_count':len(seeds)}


def make_wood_material():
    m=_mat('S_Tabletop_Warm_Fine_Wood_Grain')
    if len(m.node_tree.nodes)>2:return m
    bs=_principled(m,(.30,.12,.042,1),.34)
    bs.inputs['Coat Weight'].default_value=.20
    bs.inputs['Coat Roughness'].default_value=.24
    tex=_node(m,'ShaderNodeTexCoord')
    mapping=_node(m,'ShaderNodeMapping')
    mapping.inputs['Scale'].default_value=(.48,5.5,1)
    _link(m,tex,'Object',mapping,'Vector')
    noise=_node(m,'ShaderNodeTexNoise','Long wood grain flow')
    noise.inputs['Scale'].default_value=2.1
    noise.inputs['Detail'].default_value=3
    noise.inputs['Roughness'].default_value=.68
    _link(m,mapping,'Vector',noise,'Vector')
    wave=_node(m,'ShaderNodeTexWave','Parallel fine wood grain')
    wave.wave_type='BANDS';wave.bands_direction='Y'
    wave.inputs['Scale'].default_value=7.5
    wave.inputs['Distortion'].default_value=2.2
    wave.inputs['Detail'].default_value=3
    wave.inputs['Detail Scale'].default_value=.4
    _link(m,mapping,'Vector',wave,'Vector')
    mix=_node(m,'ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.77
    _link(m,wave,'Color',mix,1);_link(m,noise,'Fac',mix,2)
    ramp=_ramp(m,[(.05,(.065,.021,.006,1)),(.24,(.19,.071,.021,1)),(.53,(.45,.24,.095,1)),(.87,(.64,.39,.18,1))])
    _link(m,mix,0,ramp,'Fac');_link(m,ramp,'Color',bs,'Base Color')
    bump=_node(m,'ShaderNodeBump');bump.inputs['Strength'].default_value=.25;bump.inputs['Distance'].default_value=.014
    _link(m,wave,'Fac',bump,'Height');_link(m,bump,'Normal',bs,'Normal')
    return m


def build_macro_environment():
    """Large wood tabletop at Z=-1.08, with shallow native background shapes.

    All objects named S_*. No camera, world or lights are added. Lighting belongs
    to the scene controller to keep both videos consistent.
    """
    wood=make_wood_material()
    plane=_mesh_obj('S_Tabletop',[(-100,-100,-1.08),(100,-100,-1.08),(100,100,-1.08),(-100,100,-1.08)],[(0,1,2,3)],wood,smooth=False)
    return [plane]


if __name__ == '__main__':
    strawberry=build_strawberry()
    build_macro_environment()
    print('STRAWBERRY_NATIVE_ASSET_READY',{'meshes':len(strawberry['objects']),'seeds':strawberry['seed_count'],'verts':sum(len(x.data.vertices) for x in strawberry['objects']),'bounds':strawberry['bounds']})
