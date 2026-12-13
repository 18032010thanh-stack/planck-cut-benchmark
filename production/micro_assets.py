"""Native procedural microscopic assets for the supplied Planck-cut references.

Blender 4.3 compatible. No footage, image textures, downloads, or raster cards.
The exact chemistry of the illustrated sphere packing is not asserted: this is a
visual reconstruction of the reference's space-filling molecular illustration.

Public API:
    build_micro(stage, film='watermelon') -> handle
    set_material_detail(handle, scale)

All returned meshes are parented to handle['root']; bounds are the unit cuboid
(-1,-1,-1)..(1,1,1). Retained/discarded slice animation belongs to the caller.
"""
import bpy
import math
import random
from mathutils import Vector

STAGES = ('tissue', 'cells', 'cell_wall', 'cellulose', 'molecules', 'atom',
          'nucleus', 'quarks', 'unknown', 'planck')


def _node(nodes, kind, name=None):
    n = nodes.new(kind)
    if name:
        n.name = name
        n.label = name
    return n


def _math(nodes, links, op, a=None, b=None, name=None):
    n = _node(nodes, 'ShaderNodeMath', name)
    n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            links.new(v, n.inputs[i])
    return n.outputs[0]


def _material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    mat.diffuse_color = (0.7, 0.7, 0.7, 1)
    return mat, mat.node_tree.nodes, mat.node_tree.links


def _ramp(nodes, links, factor, stops, name=None):
    n = _node(nodes, 'ShaderNodeValToRGB', name)
    ramp = n.color_ramp
    ramp.interpolation = 'EASE'
    for el in list(ramp.elements)[2:]:
        ramp.elements.remove(el)
    ramp.elements[0].position, ramp.elements[0].color = stops[0]
    ramp.elements[1].position, ramp.elements[1].color = stops[-1]
    for p, c in stops[1:-1]:
        ramp.elements.new(p).color = c
    links.new(factor, n.inputs[0])
    return n.outputs['Color']


def _principled(name, color, roughness=0.24, metallic=0.0, emission=0.0, rim=False):
    mat, ns, ls = _material(name)
    out = _node(ns, 'ShaderNodeOutputMaterial')
    bsdf = _node(ns, 'ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['IOR'].default_value = 1.46
    bsdf.inputs['Coat Weight'].default_value = 0.35
    bsdf.inputs['Coat Roughness'].default_value = 0.16
    bsdf.inputs['Emission Color'].default_value = (*color, 1)
    bsdf.inputs['Emission Strength'].default_value = emission
    if rim:
        layer = _node(ns, 'ShaderNodeLayerWeight')
        layer.inputs['Blend'].default_value = 0.36
        rim_factor = _math(ns, ls, 'MULTIPLY', layer.outputs['Fresnel'], 0.6)
        bsdf.inputs['Emission Color'].default_value = (0.33, 0.55, 0.85, 1)
        ls.new(rim_factor, bsdf.inputs['Emission Strength'])
    ls.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    mat.diffuse_color = (*color, 1)
    return mat


def _flesh_material(stage, film):
    mat, ns, ls = _material('MICRO_%s_%s_FLESH' % (film, stage))
    tex = _node(ns, 'ShaderNodeTexCoord')
    coord = tex.outputs['Generated']
    noise = _node(ns, 'ShaderNodeTexNoise', 'FLESH_PORES')
    noise.inputs['Scale'].default_value = 95
    noise.inputs['Detail'].default_value = 3.4
    noise.inputs['Roughness'].default_value = 0.6
    ls.new(coord, noise.inputs['Vector'])
    # Actual R02 frames were pink; source tissue is coral, and mature cells
    # are considerably darker/more translucent-looking maroon.
    if stage=='cells':
        base=(.320,.052,.038,1) if film=='watermelon' else (.287,.042,.031,1)
    else:
        base=(.68,.075,.035,1) if film=='watermelon' else (.70,.067,.026,1)
    low,high=(.91,1.09) if stage=='cells' else (.80,1.14)
    flesh = _ramp(ns, ls, noise.outputs['Fac'], [
        (0.1, (base[0]*low, base[1]*low, base[2]*low, 1)),
        (0.9, (base[0]*high, base[1]*high, base[2]*high, 1))])
    if stage == 'cells':
        vor = _node(ns, 'ShaderNodeTexVoronoi', 'CELL_BOUNDARIES')
        vor.distance = 'EUCLIDEAN'
        vor.feature = 'DISTANCE_TO_EDGE'
        scale = _node(ns, 'ShaderNodeValue', 'MICRO_SCALE')
        scale.outputs[0].default_value = 5.8
        ls.new(scale.outputs[0], vor.inputs['Scale'])
        ls.new(coord, vor.inputs['Vector'])
        mask = _ramp(ns, ls, vor.outputs['Distance'], [
            (0.005, (1,1,1,1)), (0.026, (0,0,0,1))], 'CELL_WALL_WIDTH')
        mix = _node(ns, 'ShaderNodeMixRGB')
        ls.new(mask, mix.inputs[0])
        ls.new(flesh, mix.inputs[1])
        mix.inputs[2].default_value = (0.8, 0.73, 0.52, 1)
        flesh = mix.outputs[0]
    out = _node(ns, 'ShaderNodeOutputMaterial')
    p = _node(ns, 'ShaderNodeBsdfPrincipled')
    ls.new(flesh, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.28 if stage=='cells' else .25
    p.inputs['IOR'].default_value = 1.43
    p.inputs['Subsurface Weight'].default_value = 0.075
    p.inputs['Subsurface Radius'].default_value = (0.25, 0.12, 0.08)
    p.inputs['Coat Weight'].default_value = 0.30 if stage=='cells' else .38
    p.inputs['Coat Roughness'].default_value = 0.23
    bump = _node(ns, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.05 if stage=='cells' else .10
    bump.inputs['Distance'].default_value = 0.002 if stage=='cells' else .006
    ls.new(noise.outputs['Fac'], bump.inputs['Height'])
    ls.new(bump.outputs[0], p.inputs['Normal'])
    ls.new(p.outputs[0], out.inputs['Surface'])
    mat.diffuse_color = base
    return mat


def _wall_material(stage, film):
    mat, ns, ls = _material('MICRO_%s_%s_FIBERS' % (film, stage))
    tex = _node(ns, 'ShaderNodeTexCoord')
    coord = tex.outputs['Generated']
    scale = _node(ns, 'ShaderNodeValue', 'MICRO_SCALE')
    scale.outputs[0].default_value = 8.0 if stage == 'cell_wall' else 3.0
    big = _node(ns, 'ShaderNodeTexVoronoi', 'FIBER_CROSS_SECTIONS')
    big.feature = 'F1'
    big.distance = 'EUCLIDEAN'
    big.inputs['Randomness'].default_value = 0.18
    ls.new(coord, big.inputs['Vector'])
    ls.new(scale.outputs[0], big.inputs['Scale'])
    circles = _ramp(ns, ls, big.outputs['Distance'], [
        (0.25, (1,1,1,1)), (0.29, (0,0,0,1))], 'ELLIPTIC_PORE_MASK')
    mix = _node(ns, 'ShaderNodeMixRGB')
    ls.new(circles, mix.inputs[0])
    mix.inputs[1].default_value = (0.285, 0.205, 0.080, 1)
    mix.inputs[2].default_value = (0.66, 0.61, 0.45, 1)
    pigment = mix.outputs[0]
    if stage == 'cellulose':
        small = _node(ns, 'ShaderNodeTexVoronoi', 'SUBFIBRIL_PORES')
        small.feature = 'F1'
        small.distance = 'EUCLIDEAN'
        small.inputs['Randomness'].default_value = 0.13
        small.inputs['Scale'].default_value = 17.0
        ls.new(coord, small.inputs['Vector'])
        small_mask = _ramp(ns, ls, small.outputs['Distance'], [
            (0.22, (1,1,1,1)), (0.265, (0,0,0,1))])
        small_mix = _node(ns, 'ShaderNodeMixRGB')
        ls.new(small_mask, small_mix.inputs[0])
        small_mix.inputs[1].default_value = (0.035, 0.065, 0.07, 1)
        small_mix.inputs[2].default_value = (0.79, 0.75, 0.59, 1)
        # Pale circular fiber cross-sections come first. Their smaller bundled
        # pores become visible during further zoom, rather than dark polka dots
        # appearing at the entry to CELLULOSE FIBERS (the R02 error).
        reveal=_node(ns,'ShaderNodeValue','FIBER_PORE_VISIBILITY')
        reveal.outputs[0].default_value=0.0
        blend=_node(ns,'ShaderNodeMixRGB','FIBER_BUNDLE_REVEAL')
        blend.inputs[1].default_value=(.66,.61,.45,1)
        ls.new(reveal.outputs[0],blend.inputs[0])
        ls.new(small_mix.outputs[0],blend.inputs[2])
        ls.new(blend.outputs[0], mix.inputs[2])
    out = _node(ns, 'ShaderNodeOutputMaterial')
    p = _node(ns, 'ShaderNodeBsdfPrincipled')
    ls.new(pigment, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.3
    p.inputs['Coat Weight'].default_value = 0.45
    p.inputs['Coat Roughness'].default_value = 0.22
    bump = _node(ns, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.16
    bump.inputs['Distance'].default_value = 0.01
    ls.new(circles, bump.inputs['Height'])
    ls.new(bump.outputs[0], p.inputs['Normal'])
    ls.new(p.outputs[0], out.inputs['Surface'])
    mat.diffuse_color = (0.55, 0.42, 0.2, 1)
    return mat


def _fog_material(stage, film):
    mat, ns, ls = _material('MICRO_%s_%s_VOLUME' % (film, stage))
    tex = _node(ns, 'ShaderNodeTexCoord')
    coord = tex.outputs['Generated']
    subtract = _node(ns, 'ShaderNodeVectorMath')
    subtract.operation = 'SUBTRACT'
    subtract.inputs[1].default_value = (0.5,0.5,0.5)
    ls.new(coord, subtract.inputs[0])
    length = _node(ns, 'ShaderNodeVectorMath')
    length.operation = 'LENGTH'
    ls.new(subtract.outputs[0], length.inputs[0])
    falloff = _math(ns, ls, 'SUBTRACT', 0.86, length.outputs['Value'])
    falloff = _math(ns, ls, 'MAXIMUM', falloff, 0)
    noise = _node(ns, 'ShaderNodeTexNoise', 'MICRO_CLOUDS')
    noise.inputs['Scale'].default_value = 5.5 if stage == 'unknown' else 3.5
    noise.inputs['Detail'].default_value = 3
    noise.inputs['Roughness'].default_value = 0.67
    ls.new(coord, noise.inputs['Vector'])
    mottled = _math(ns, ls, 'MULTIPLY', noise.outputs['Fac'], falloff)
    color, density, emissive = {
        'atom': ((0.66,0.76,0.94,1), 2.1, 1.8),
        'quarks': ((0.62,0.35,0.16,1), 1.8, 0.24),
        'unknown': ((0.12,0.12,0.29,1), 0.8, 0.2),
        'planck': ((0.22,0.49,0.71,1), 1.0, 0.4),
    }[stage]
    out = _node(ns, 'ShaderNodeOutputMaterial')
    volume = _node(ns, 'ShaderNodeVolumePrincipled')
    volume.inputs['Color'].default_value = color
    volume.inputs['Anisotropy'].default_value = 0.1
    volume.inputs['Emission Color'].default_value = color
    if stage == 'planck':
        warp_noise = _node(ns, 'ShaderNodeTexNoise', 'FOAM_WARP')
        warp_noise.inputs['Scale'].default_value = 4.0
        warp_noise.inputs['Detail'].default_value = 2.5
        ls.new(coord, warp_noise.inputs['Vector'])
        warp = _node(ns, 'ShaderNodeVectorMath')
        warp.operation = 'SCALE'
        warp.inputs['Scale'].default_value = 0.15
        ls.new(warp_noise.outputs['Color'], warp.inputs[0])
        add = _node(ns, 'ShaderNodeVectorMath')
        add.operation = 'ADD'
        ls.new(coord, add.inputs[0])
        ls.new(warp.outputs[0], add.inputs[1])
        vor = _node(ns, 'ShaderNodeTexVoronoi', 'QUANTUM_FOAM_WEB')
        vor.feature = 'DISTANCE_TO_EDGE'
        vor.inputs['Scale'].default_value = 9.0
        ls.new(add.outputs[0], vor.inputs['Vector'])
        edge = _ramp(ns, ls, vor.outputs['Distance'], [
            (0.0, (1,1,1,1)), (0.016, (0.65,0.65,0.65,1)),
            (0.040, (0,0,0,1))], 'FOAM_FILAMENT_WIDTH')
        edge_strength = _math(ns, ls, 'MULTIPLY', edge, 1.35)
        base = _math(ns, ls, 'MULTIPLY', mottled, 0.30)
        d = _math(ns, ls, 'ADD', base, edge_strength)
        e = _math(ns, ls, 'MULTIPLY', edge, 0.90)
        e = _math(ns, ls, 'ADD', e, 0.025)
    else:
        d = _math(ns, ls, 'MULTIPLY', mottled, density)
        e = _math(ns, ls, 'MULTIPLY', mottled, emissive)
    ls.new(d, volume.inputs['Density'])
    ls.new(e, volume.inputs['Emission Strength'])
    ls.new(volume.outputs['Volume'], out.inputs['Volume'])
    mat.diffuse_color = color
    return mat


def _cube(name, material, parent, role='solid'):
    verts = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
             (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),
             (2,3,7,6),(3,0,4,7)]
    mesh = bpy.data.meshes.new(name+'_MESH')
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob.parent = parent
    ob['micro_role'] = role
    return ob


def _cage(name, parent, radius=0.0032):
    vertices=[]
    faces=[]
    corners=[Vector((x,y,z)) for x in (-1,1) for y in (-1,1) for z in (-1,1)]
    for a, p in enumerate(corners):
        for b, q in enumerate(corners):
            if b<=a or sum(abs(p[k]-q[k])>0.1 for k in range(3)) != 1:
                continue
            axis=(q-p).normalized()
            ref=Vector((0,0,1)) if abs(axis.z)<0.9 else Vector((0,1,0))
            u=axis.cross(ref).normalized()*radius
            v=axis.cross(u).normalized()*radius
            base=len(vertices)
            for point in (p,q):
                for j in range(8):
                    angle=2*math.pi*j/8
                    vertices.append(tuple(point+u*math.cos(angle)+v*math.sin(angle)))
            for j in range(8):
                faces.append((base+j,base+(j+1)%8,base+8+(j+1)%8,base+8+j))
            faces.append(tuple(base+j for j in reversed(range(8))))
            faces.append(tuple(base+8+j for j in range(8)))
    mesh=bpy.data.meshes.new(name+'_MESH')
    mesh.from_pydata(vertices,[],faces)
    mat=_principled(name+'_LIGHT', (0.77,0.9,1), roughness=0.3, emission=1.0)
    mesh.materials.append(mat)
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(ob)
    ob.parent=parent
    ob['micro_role']='wireframe'
    return ob


def _sphere_mesh(name, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1)
    template=bpy.context.object
    mesh=template.data
    mesh.name=name+'_MESH'
    mesh.materials.append(material)
    for poly in mesh.polygons:
        poly.use_smooth=True
    bpy.data.objects.remove(template,do_unlink=True)
    return mesh


def _sphere(name, mesh, parent, position, radius, role='particle'):
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(ob)
    ob.parent=parent
    ob.location=position
    ob.scale=(radius,radius,radius)
    ob['micro_role']=role
    return ob


def build_micro(stage, film='watermelon'):
    if stage not in STAGES:
        raise ValueError('Unknown stage %r; expected %s' % (stage,STAGES))
    root=bpy.data.objects.new('MICRO_%s_%s_ROOT' % (film,stage),None)
    bpy.context.collection.objects.link(root)
    root.empty_display_type='PLAIN_AXES'
    root['micro_stage']=stage
    root['micro_film']=film
    root['native_procedural']=True
    objects=[]
    tag='MICRO_%s_%s' % (film,stage)
    if stage in ('tissue','cells'):
        objects.append(_cube(tag,_flesh_material(stage,film),root))
    elif stage in ('cell_wall','cellulose'):
        objects.append(_cube(tag,_wall_material(stage,film),root))
        if stage=='cellulose':
            objects.append(_cage(tag+'_EDGE',root,radius=0.002))
    elif stage=='molecules':
        objects.append(_cage(tag+'_EDGE',root))
        materials={
            'C': _principled(tag+'_CARBON',(0.012,0.019,0.034),0.2,0.06,rim=True),
            'O': _principled(tag+'_OXYGEN',(0.68,0.026,0.006),0.19,0.025,rim=True),
            'H': _principled(tag+'_HYDROGEN',(0.75,0.81,0.86),0.23,0.02,rim=True),
        }
        meshes={kind:_sphere_mesh(tag+'_'+kind,mat) for kind,mat in materials.items()}
        rng=random.Random(342)
        count=0
        for x in range(9):
            for y in range(9):
                for z in range(9):
                    # Dense space-filling atoms, blue rim against the navy field.
                    selector=(x+5*y+3*z+x//3+2*(z//2))%12
                    kind='H' if selector<4 else ('O' if selector<7 else 'C')
                    radius={'C':0.205,'O':0.187,'H':0.13}[kind]*(5/9)*rng.uniform(.96,1.04)
                    pos=[(i-4)*.212+rng.uniform(-.018,.018) for i in (x,y,z)]
                    # Correlated offsets make irregular neighboring molecular
                    # rows without the visible cubic checkerboard of R02.
                    pos[0]+=.026*math.sin(y*1.41+z*.83)
                    pos[1]+=.026*math.sin(z*1.17+x*.61)
                    pos[2]+=.024*math.sin(x*1.31+y*.77)
                    objects.append(_sphere(tag+'_%s_%03d'%(kind,count),meshes[kind],root,pos,radius,'atom_'+kind))
                    count+=1
    elif stage in ('atom','quarks','unknown','planck'):
        objects.append(_cube(tag+'_CLOUD',_fog_material(stage,film),root,'volume'))
        objects.append(_cage(tag+'_EDGE',root))
        if stage=='quarks':
            for i,(pos,color) in enumerate([
                    ((-.23,-.12,-.18),(1,0.22,0.08)),
                    ((.24,-.08,-.12),(0.22,1,0.55)),
                    ((.04,.18,.21),(0.2,0.6,1))]):
                mat=_principled(tag+'_QUARK_%d'%i,color,emission=8)
                mesh=_sphere_mesh(tag+'_QUARK_%d'%i,mat)
                objects.append(_sphere(tag+'_QUARK_%d'%i,mesh,root,pos,.018,'quark'))
    elif stage=='nucleus':
        objects.append(_cage(tag+'_EDGE',root))
        warm=_principled(tag+'_PROTON',(0.95,0.50,0.22),roughness=.48,emission=.24)
        cool=_principled(tag+'_NEUTRON',(0.47,0.66,0.88),roughness=.48,emission=.24)
        meshes=[_sphere_mesh(tag+'_P',warm),_sphere_mesh(tag+'_N',cool)]
        positions=[]
        for k in (-1,1):
            positions += [(k*.24,0,-.2),(0,k*.24,-.2),(k*.24,0,.2),(0,k*.24,.2)]
        positions += [(-.17,-.17,0),(.17,.17,0),(-.17,.17,0),(.17,-.17,0)]
        for i,pos in enumerate(positions):
            objects.append(_sphere(tag+'_NUCLEON_%02d'%i,meshes[i%2],root,pos,.215,'nucleon'))
    return {'root':root,'objects':objects,'bounds':((-1,-1,-1),(1,1,1)),
            'stage':stage,'film':film,'native_procedural':True}


def set_material_detail(handle, scale):
    """Adjust cell/fiber procedural scale without rebuilding geometry."""
    seen=set()
    for ob in handle['objects']:
        if ob.type!='MESH':
            continue
        for mat in ob.data.materials:
            if not mat or mat.name in seen or not mat.use_nodes:
                continue
            seen.add(mat.name)
            n=mat.node_tree.nodes.get('MICRO_SCALE')
            if n:
                n.outputs[0].default_value=float(scale)
            pores=mat.node_tree.nodes.get('FIBER_PORE_VISIBILITY')
            if pores:
                p=max(0.0,min(1.0,(3.4-float(scale))/1.8))
                pores.outputs[0].default_value=p*p*(3-2*p)
