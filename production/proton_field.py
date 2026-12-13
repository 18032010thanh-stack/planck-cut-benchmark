"""Continuous native volume for terminal nucleus -> proton -> quarks.

The first proton field is expressed in the measured existing whole-nucleon
sphere coordinates. At S132/W141 the same field is cut into native mesh
halves. Later boxes sample the previous selected octant via the exact inverse
of the three-axis half-and-zoom transform. Per-owner material copies preserve
that domain on still-visible old fragments. No raster input, image projection,
new camera, cut sign, or timebase is used. Optical strengths are hypotheses
based on R18 source/render ROI differences; actual Blender QA is required.
"""
SPHERE_CENTER=(-.6430873,-.7094593,.1292948)
SPHERE_RADIUS=.3982261
# Source S130/131 and W139/140 both retain negative Y then negative X.
# The existing terminal sphere remap is a half-scale into that quarter,
# with the pre-remap radius grown by 2. Preserve that exact domain.
INITIAL_CENTER=(-.5+.5*SPHERE_CENTER[0],-.5+.5*SPHERE_CENTER[1],.5*SPHERE_CENTER[2])
INITIAL_RADIUS=SPHERE_RADIUS


def ease(t):
    t=max(0.,min(1.,float(t)))
    return t*t*(3.-2.*t)


def start_count(film):
    return 132 if film=='strawberry' else 141


def domain(film,count,keep_negative):
    """Map canonical point p back as (p-offset)/growth."""
    base=start_count(film)
    cycles=max(0,(int(count)-base+2)//3)
    growth=1.;offset=[0.,0.,0.]
    for cycle in range(cycles):
        for axis,step in ((1,-2),(0,-1),(2,0)):
            owner=base+cycle*3+step
            sign=-1. if keep_negative(film,'quarks',owner,axis) else 1.
            offset[axis]=2.*offset[axis]-sign
        growth*=2.
    return growth,tuple(offset)


def _v(ns,ls,op,a,b=None,name=None):
    from micro_assets import _node
    n=_node(ns,'ShaderNodeVectorMath',name);n.operation=op
    for i,value in ((0,a),(1,b)):
        if value is None:continue
        if isinstance(value,(list,tuple)):n.inputs[i].default_value=value
        else:ls.new(value,n.inputs[i])
    return n


def _scale(ns,ls,vec,value,name=None):
    n=_v(ns,ls,'SCALE',vec,name=name)
    if isinstance(value,(int,float)):n.inputs['Scale'].default_value=value
    else:ls.new(value,n.inputs['Scale'])
    return n.outputs['Vector']


def _mix(ns,ls,factor,a,b,name):
    from micro_assets import _node
    n=_node(ns,'ShaderNodeMixRGB',name)
    ls.new(factor,n.inputs[0])
    for i,value in ((1,a),(2,b)):
        if isinstance(value,tuple):n.inputs[i].default_value=value
        else:ls.new(value,n.inputs[i])
    return n.outputs[0]


def _lerp(ns,ls,a,b,w):
    from micro_assets import _math
    return _math(ns,ls,'ADD',_math(ns,ls,'MULTIPLY',a,_math(ns,ls,'SUBTRACT',1.,w)),
                 _math(ns,ls,'MULTIPLY',b,w))


def _gauss(ns,ls,coord,center,width):
    from micro_assets import _math
    dist=_v(ns,ls,'DISTANCE',coord,center).outputs['Value']
    return _math(ns,ls,'EXPONENT',_math(ns,ls,'MULTIPLY',
                    _math(ns,ls,'MULTIPLY',dist,dist),-1./(width*width)))


def _field(ns,ls,unit):
    """Soft spherical warm cloud and three colored interior emission lobes."""
    from micro_assets import _node,_math,_ramp
    radial=_v(ns,ls,'LENGTH',unit).outputs['Value']
    edge=_ramp(ns,ls,radial,[(.04,(1,1,1,1)),(.79,(.68,.68,.68,1)),
                                  (1.,(0,0,0,1))],'R20_SPHERICAL_VOLUME_ENVELOPE')
    noise=_node(ns,'ShaderNodeTexNoise','R20_NUCLEON_CLOUD_STRUCTURE')
    noise.inputs['Scale'].default_value=3.1
    noise.inputs['Detail'].default_value=2.3
    noise.inputs['Roughness'].default_value=.62
    ls.new(unit,noise.inputs['Vector'])
    body=_math(ns,ls,'MULTIPLY',edge,_math(ns,ls,'ADD',.55,
                 _math(ns,ls,'MULTIPLY',noise.outputs['Fac'],.70)))
    warm=_gauss(ns,ls,unit,(-.26,-.27,.26),.22)
    pale=_gauss(ns,ls,unit,(.42,-.24,-.10),.24)
    green=_gauss(ns,ls,unit,(.22,.31,.38),.18)
    core=_math(ns,ls,'ADD',_gauss(ns,ls,unit,(-.26,-.27,.26),.055),
                 _gauss(ns,ls,unit,(.42,-.24,-.10),.065))
    glow=_math(ns,ls,'ADD',warm,_math(ns,ls,'ADD',pale,green))
    tint=_mix(ns,ls,warm,(.38,.13,.085,1),(.92,.38,.13,1),'R20_WARM_INNER_LOBE')
    tint=_mix(ns,ls,pale,tint,(.55,.72,.80,1),'R20_PALE_INNER_LOBE')
    tint=_mix(ns,ls,green,tint,(.27,.60,.33,1),'R20_GREEN_INNER_LOBE')
    density=_math(ns,ls,'MULTIPLY',body,.13)
    strength=_math(ns,ls,'MULTIPLY',edge,_math(ns,ls,'ADD',
              _math(ns,ls,'MULTIPLY',body,.25),
              _math(ns,ls,'ADD',_math(ns,ls,'MULTIPLY',glow,.58),
                    _math(ns,ls,'MULTIPLY',core,1.65))))
    return density,strength,tint


def configure_terminal_sphere(material):
    """Keep pastel geometry until the last nucleus cut; reveal volume smoothly."""
    from micro_assets import _node,_math
    ns=material.node_tree.nodes;ls=material.node_tree.links
    out=next(n for n in ns if n.type=='OUTPUT_MATERIAL')
    old=out.inputs['Surface'].links[0].from_socket
    # Generated is local to the complete round-particle mesh; it must NOT
    # be replaced with surface-only attribute interpolation inside a volume.
    material['STABLE_COORDS']=True
    material['r20_terminal_sphere']=True
    tc=_node(ns,'ShaderNodeTexCoord','R20_SPHERE_GENERATED')
    unit=_v(ns,ls,'SUBTRACT',_scale(ns,ls,tc.outputs['Generated'],2.),
            (1.,1.,1.)).outputs['Vector']
    d,e,color=_field(ns,ls,unit)
    reveal=_node(ns,'ShaderNodeValue','R20_PROTON_REVEAL')
    reveal.outputs[0].default_value=0.
    transparent=_node(ns,'ShaderNodeBsdfTransparent','R20_PROTON_CLEAR_SURFACE')
    surface=_node(ns,'ShaderNodeMixShader','R20_SURFACE_TO_VOLUME')
    ls.new(reveal.outputs[0],surface.inputs[0]);ls.new(old,surface.inputs[1])
    ls.new(transparent.outputs[0],surface.inputs[2]);ls.new(surface.outputs[0],out.inputs['Surface'])
    vol=_node(ns,'ShaderNodeVolumePrincipled','R20_PROTON_INTERIOR')
    ls.new(_math(ns,ls,'MULTIPLY',d,reveal.outputs[0]),vol.inputs['Density'])
    ls.new(_math(ns,ls,'MULTIPLY',e,reveal.outputs[0]),vol.inputs['Emission Strength'])
    ls.new(color,vol.inputs['Color']);ls.new(color,vol.inputs['Emission Color'])
    ls.new(vol.outputs['Volume'],out.inputs['Volume'])
    material.surface_render_method='DITHERED'


def set_terminal_progress(handle,count,phase):
    if handle.get('stage')!='proton':return
    q=float(count)+float(phase)-(start_count(handle['film'])-1)
    weight=ease((q-.025)/.80)
    for ob in handle['objects']:
        for mat in ob.data.materials:
            if mat and mat.get('r20_terminal_sphere'):
                mat.node_tree.nodes['R20_PROTON_REVEAL'].outputs[0].default_value=weight


def configure_quark_volume(material,coord,old_d,old_e,volume):
    """Early native sphere field -> selected domain -> later warm quark cloud."""
    from micro_assets import _node
    ns=material.node_tree.nodes;ls=material.node_tree.links
    canonical=_v(ns,ls,'SUBTRACT',_scale(ns,ls,coord,2.),(1.,1.,1.)).outputs['Vector']
    translated=_v(ns,ls,'SUBTRACT',canonical,(0.,0.,0.),'R20_QUARK_DOMAIN_OFFSET')
    inv=_node(ns,'ShaderNodeValue','R20_QUARK_INVERSE_GROWTH');inv.outputs[0].default_value=1.
    original=_scale(ns,ls,translated.outputs['Vector'],inv.outputs[0])
    unit=_scale(ns,ls,_v(ns,ls,'SUBTRACT',original,INITIAL_CENTER).outputs['Vector'],
                1./INITIAL_RADIUS)
    d,e,color=_field(ns,ls,unit)
    progress=_node(ns,'ShaderNodeValue','R20_QUARK_CLOUD_BLEND')
    progress.outputs[0].default_value=0.
    late=_node(ns,'ShaderNodeValue','R20_QUARK_LATE_PALETTE')
    late.outputs[0].default_value=0.
    warm=_mix(ns,ls,late.outputs[0],(.53,.29,.14,1),(.70,.55,.43,1),'R20_LATE_WARM_TO_PALE')
    tint=_mix(ns,ls,progress.outputs[0],color,warm,'R20_NATIVE_QUARK_COLOR')
    ls.new(tint,volume.inputs['Color']);ls.new(tint,volume.inputs['Emission Color'])
    material['r20_quark_field']=True
    return (_lerp(ns,ls,d,old_d,progress.outputs[0]),
            _lerp(ns,ls,e,old_e,progress.outputs[0]))


def clone_quark_domain(material,film,owner,keep_negative):
    clone=material.copy()
    clone.name=material.name+'_OWNER_%d'%owner
    growth,offset=domain(film,owner,keep_negative)
    ns=clone.node_tree.nodes
    ns['R20_QUARK_DOMAIN_OFFSET'].inputs[1].default_value=offset
    ns['R20_QUARK_INVERSE_GROWTH'].outputs[0].default_value=1./growth
    clone['r20_owner']=int(owner)
    clone['r20_inverse_domain']=(1./growth,*offset)
    return clone


def set_quark_progress(material,film,count,phase):
    q=float(count)+max(0.,min(1.,float(phase)))-start_count(film)
    ns=material.node_tree.nodes
    ns['R20_QUARK_CLOUD_BLEND'].outputs[0].default_value=ease((q-2.5)/9.5)
    ns['R20_QUARK_LATE_PALETTE'].outputs[0].default_value=ease((q-12.)/6.)
