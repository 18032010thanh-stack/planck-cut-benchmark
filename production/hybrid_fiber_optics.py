"""Chain-only, continuous olive/translucent fiber-matrix calibration.

Pure cellulose and full cell wall keep their original material. The existing
per-owner MICRO_SCALE control drives this optical transition, so cloned old
halves seek deterministically without a new controller clock. No strand
coordinates, section thresholds, pore density, particles, or opacity fades
are changed here.
"""


def configure_chain_fiber_optics(material):
    if not material or not material.use_nodes or material.get('R09_CHAIN_FIBER_OPTICS'):
        return False
    if material.get('chain_component') != 'fiber':
        return False
    nodes=material.node_tree.nodes;links=material.node_tree.links
    circles=nodes.get('ELLIPTIC_PORE_MASK');scale=nodes.get('MICRO_SCALE')
    surface=next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not circles or not scale or not surface:
        return False
    palette=next((l.to_node for l in circles.outputs[0].links
                  if l.to_node.type=='MIX_RGB' and l.to_socket==l.to_node.inputs[0]),None)
    if palette is None:
        return False
    def node(kind,name):
        n=nodes.new(kind);n.name=n.label=name;return n
    def math_node(op,a,b=None,name='R09_CHAIN_OPTIC_MATH'):
        n=node('ShaderNodeMath',name);n.operation=op
        for i,value in enumerate((a,b)):
            if value is None:continue
            if isinstance(value,(int,float)):n.inputs[i].default_value=value
            else:links.new(value,n.inputs[i])
        return n.outputs[0]
    progress=node('ShaderNodeMapRange','R09_CHAIN_FIBER_OPTIC_PROGRESS')
    progress.clamp=True;progress.interpolation_type='SMOOTHERSTEP'
    links.new(scale.outputs[0],progress.inputs['Value'])
    progress.inputs['From Min'].default_value=2.25
    progress.inputs['From Max'].default_value=2.25*(2.0**(-.5))
    progress.inputs['To Min'].default_value=0.0;progress.inputs['To Max'].default_value=1.0
    color=node('ShaderNodeMixRGB','R09_CHAIN_OLIVE_MATRIX')
    links.new(progress.outputs['Result'],color.inputs[0])
    color.inputs[1].default_value=palette.inputs[1].default_value
    # Source W1500 substrate median103/107/79; actual R08131/109/69.
    # A25% transmitted component plus this cooler matrix is the bounded
    # linear-radiance initializer; actual Cycles appearance remains the gate.
    color.inputs[2].default_value=(.150,.135,.056,1.0)
    links.new(color.outputs[0],palette.inputs[1])
    matrix=math_node('SUBTRACT',1.0,circles.outputs[0],'R09_CHAIN_MATRIX_SCOPE')
    amount=math_node('MULTIPLY',matrix,progress.outputs['Result'],'R09_CHAIN_MATRIX_PROGRESS')
    transmission=math_node('MULTIPLY',amount,.25,'R09_CHAIN_MATRIX_TRANSMISSION')
    links.new(transmission,surface.inputs['Transmission Weight'])
    original_ior=float(surface.inputs['IOR'].default_value)
    ior=math_node('ADD',original_ior,math_node('MULTIPLY',amount,1.12-original_ior),
                  'R09_CHAIN_MATRIX_IOR')
    links.new(ior,surface.inputs['IOR'])
    material['R09_CHAIN_FIBER_OPTICS']=True
    material['R09_CHAIN_FIBER_OPTICS_SCOPE']='matrix only; q0 original, q3 olive/translucent; pores, coat and field unchanged'
    material['R09_CHAIN_FIBER_OPTICS_LIMIT']='Source dark-band spatial coverage differs too; this bounded optics patch does not assert a strand-field layout match.'
    return True
