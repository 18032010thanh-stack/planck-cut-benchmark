"""R10 continuous native cellulose field; no raster or camera-space inputs."""
def field_domain(film, count, keep_negative):
    start = 54 if film == 'strawberry' else 63
    anchor = ((start-1)//3)*3
    cycle_end = ((max(1, int(count))-1)//3)*3
    origin = [0., 0., 0.]
    extent = 1.
    for cycle in range(anchor, cycle_end, 3):
        for axis, ordinal in ((1,1),(0,2),(2,3)):
            if not keep_negative(film, 'cellulose', cycle+ordinal, axis):
                origin[axis] += extent*.5
        extent *= .5
    return tuple(origin), extent


def attach_fiber_domain(mesh, film, count, keep_negative):
    if not mesh.vertices or not mesh.attributes.get('source_generated'):
        return False
    if not any(m and m.get('R10_NATIVE_FIBER_FIELD') for m in mesh.materials):
        return False
    origin, extent = field_domain(film, count, keep_negative)
    source = mesh.attributes['source_generated']
    target = mesh.attributes.get('fiber_material_position') or mesh.attributes.new(
        'fiber_material_position', 'FLOAT_VECTOR', 'POINT')
    target.data.foreach_set('vector', [
        origin[i]+extent*point.vector[i] for point in source.data for i in range(3)])
    return True


def field_progress(material, film, count, phase, pure=False):
    if not material or not material.get('R10_NATIVE_FIBER_FIELD') or not material.use_nodes:
        return False
    start = 54 if film == 'strawberry' else 63
    q = max(0., min(21., float(count)-start+max(0.,min(1.,float(phase)))))
    nodes = material.node_tree.nodes
    # Continuous absolute clock; smaller retained domains expose fewer bundles.
    maturity=max(0.,min(1.,(q-2.)/6.));maturity=maturity*maturity*(3.-2.*maturity)
    nodes['R10_FIBER_FIELD_SCALE'].outputs[0].default_value = 6.*2.**(q/6.)*(1.-.18*maturity if pure else 1.)
    # R11 actual bundle cross-sections contained too few sub-strands. Increase
    # the physical fine frequency without increasing geometry or render samples.
    coarse=6.*2.**(q/6.)*2.
    nodes['R10_SUBFIBER_FIELD_SCALE'].outputs[0].default_value = min(48.*2.**(q/3.), coarse*(5.5 if pure else 7.5))
    # Match the observed orientation change in the next hierarchy of fibers.
    # The absolute continuous owner clock avoids frame/chunk-dependent resets.
    import math
    u=max(0.,min(1.,(q-3.)/3.));u=u*u*(3.-2.*u)
    initial=(.81,.43,-.39) if pure else (.72,.40,-.56)
    axis=[(1-u)*a+u*b for a,b in zip(initial,(.30,.79,-.53))]
    norm=math.sqrt(sum(v*v for v in axis));axis=[v/norm for v in axis]
    first=[0.,axis[2],-axis[1]];norm=math.sqrt(sum(v*v for v in first));first=[v/norm for v in first]
    second=[axis[1]*first[2]-axis[2]*first[1],axis[2]*first[0]-axis[0]*first[2],axis[0]*first[1]-axis[1]*first[0]]
    for name,value in [('FIBER_TRANSVERSE_X',first),('FIBER_TRANSVERSE_Y',second)]:
        node=nodes.get(name)
        if node:node.inputs[1].default_value=value
    # Reveal the fine bundle structure by the next complete octant cut.
    # Do not derive this from the older coarse-scale threshold (which hid it until q6+).
    reveal=nodes.get('FIBER_PORE_VISIBILITY')
    if reveal:
        u=max(0.,min(1.,(q-1.0)/2.0));reveal.outputs[0].default_value=u*u*(3.-2.*u)
    palette=nodes.get('R11_FIBER_PALETTE')
    if palette and not palette.inputs[1].is_linked:
        u=max(0.,min(1.,(q-5.)/7.));u=u*u*(3.-2.*u)
        palette.inputs[1].default_value=tuple(a+(b-a)*u for a,b in zip((.265,.162,.055,1),(.145,.145,.078,1)))
    fine=nodes.get('R11_FIBER_FINE_PALETTE')
    if fine:
        u=max(0.,min(1.,(q-3.)/9.));u=u*u*(3.-2.*u)
        fine.inputs[1].default_value=tuple(a+(b-a)*u for a,b in zip((.225,.170,.070,1),(.080,.085,.068,1)))
        fine.inputs[2].default_value=tuple(a+(b-a)*u for a,b in zip((.400,.310,.170,1),(.490,.475,.380,1)))
    if pure:
        # Early cellulose is partly translucent; keep the native closed surface.
        u = max(0.,min(1.,(q-1.7)/1.3))
        amount = 1.-u*u*(3.-2.*u)
        p = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'),None)
        if p:
            matrix=nodes.get('R13_CELLULOSE_TRANSMISSION')
            if matrix:matrix.outputs[0].default_value=0.
            p.inputs['IOR'].default_value=1.45
            p.inputs['Coat Weight'].default_value=.42-.36*amount
            p.inputs['Specular IOR Level'].default_value=.50-.32*amount
            rough=nodes.get('R13_FIBER_SURFACE_ROUGHNESS')
            if rough:rough.inputs[0].default_value=.32+.035*amount
            # Controls exist only on R14 native fiber material.
            for name,value in [('R14_PURE_ENABLE',1.),('R14_BUNDLE_MATURITY',maturity),
                               ('R14_CLEAR_WEIGHT',.43*amount)]:
                node=nodes.get(name)
                if node:node.outputs[0].default_value=value
            patch=nodes.get('R14_BUNDLE_PATCH_FIELD')
            if patch:patch.inputs['Scale'].default_value=2.4*2.**(q/3.)
    return True


def wall_domain(film,count,keep_negative):
    """Absolute native wall octant; preserve material through completed cut cycles."""
    start=45 if film=='strawberry' else 54
    anchor=((start-1)//3)*3
    end=((max(1,int(count))-1)//3)*3
    origin=[0.,0.,0.]; extent=1.
    for cycle in range(anchor,end,3):
        for axis,ordinal in ((1,1),(0,2),(2,3)):
            if not keep_negative(film,'cell_wall',cycle+ordinal,axis):
                origin[axis]+=extent*.5
        extent*=.5
    return tuple(origin),extent


def attach_wall_domain(mesh,film,count,keep_negative):
    if not mesh.vertices or not mesh.attributes.get('source_generated'):
        return False
    if not any(m and m.get('R23_NATIVE_WALL_LAMELLAE') for m in mesh.materials):
        return False
    origin,extent=wall_domain(film,count,keep_negative)
    source=mesh.attributes['source_generated']
    target=mesh.attributes.get('wall_material_position') or mesh.attributes.new('wall_material_position','FLOAT_VECTOR','POINT')
    target.data.foreach_set('vector',[origin[i]+extent*point.vector[i] for point in source.data for i in range(3)])
    return True
