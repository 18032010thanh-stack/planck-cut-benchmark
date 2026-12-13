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
    nodes['R10_FIBER_FIELD_SCALE'].outputs[0].default_value = 6.*2.**(q/6.)
    nodes['R10_SUBFIBER_FIELD_SCALE'].outputs[0].default_value = 17.*2.**(q/3.)
    # Reveal the fine bundle structure by the next complete octant cut.
    # Do not derive this from the older coarse-scale threshold (which hid it until q6+).
    reveal=nodes.get('FIBER_PORE_VISIBILITY')
    if reveal:
        u=max(0.,min(1.,(q-1.0)/2.0));reveal.outputs[0].default_value=u*u*(3.-2.*u)
    palette=nodes.get('R11_FIBER_PALETTE')
    if palette and not palette.inputs[1].is_linked:
        u=max(0.,min(1.,(q-5.)/7.));u=u*u*(3.-2.*u)
        palette.inputs[1].default_value=tuple(a+(b-a)*u for a,b in zip((.240,.145,.050,1),(.145,.145,.078,1)))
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
            p.inputs['Transmission Weight'].default_value = .46*amount
            p.inputs['IOR'].default_value = 1.45-.37*amount
    return True
