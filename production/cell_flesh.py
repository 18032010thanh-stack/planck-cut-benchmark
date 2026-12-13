"""Editable native3Dcell field and measured longitudinal flesh calibration.

An eight-site power-cell field is fitted in the observed mature region. It
joins the outer procedural field through one fixed, smooth spatial envelope.
All coordinates are the pre-existing absolute cell-material attribute: there
are no image textures, per-frame skins, or count-dependent texture resets.
"""

FIELD_FITS = {'watermelon': {'center': [3.78125, -1.953125, 0.84375],
                'seeds': [[0.8894728086240298, -0.259985766761427, 0.4859111038824473],
                          [0.311477400154828, 0.406007841963742, 0.026530185593559057],
                          [0.8499999999999979, -0.5999999999999991, 0.6999999999999983],
                          [-0.15599295710131375, 0.34945297690502747, 0.5832467033426925],
                          [0.33355771009751856, -0.35766392121022633, -1.0281880237802599],
                          [-1.0688755618294477, -0.16445987187346212, 0.8704196183544867],
                          [3.543166960711458e-16, 1.0, -0.9999999999999999],
                          [-0.5524289959688354, -0.6936280706717823, -0.8919921556366963]],
                'weights': [0.11733809475248656,
                            -0.05965960682890953,
                            -1.3900337156048457e-21,
                            -0.27676140291052037,
                            0.026662351312797948,
                            0.1816572768844226,
                            1.2070773530273386e-26,
                            0.05063756879592862],
                'outer_density_ratio': 0.7222222222222222},
 'strawberry': {'center': [3.78125, -1.953125, 0.84375],
                'seeds': [[1.1693110121137342, -0.057855296958185955, 0.14068132506054337],
                          [0.9457485486717245, 0.006454945324698414, 0.09583744318771711],
                          [1.2511739530199382, -0.7763971276749592, 0.6070496530656297],
                          [-0.4288161082501074, -0.031492810227597694, -0.1087998253105578],
                          [-0.5691320461979797, 0.0690364374894882, -0.12281728140119749],
                          [-0.8728348268541476, 0.21466558746431488, 0.14397459606362706],
                          [-0.5603834362734869, 0.3273869096988603, -0.18858675744072653],
                          [-0.7000000000000006, -0.5999999999999995, -0.7999999999999998]],
                'weights': [-0.16170744394403577,
                            -0.4460582542213473,
                            0.1242762809957148,
                            0.07175577805556804,
                            0.2801872804929915,
                            0.6187222187843856,
                            0.34018194639146015,
                            -6.248005595851637e-104],
                'outer_density_ratio': 1.0}}


def cell_boundary_field(nodes, links, coordinate, film, baseline_distance, surface_normal=None):
    """Native scalar field; reusable in Geometry Nodes for numerical QA."""
    settings=FIELD_FITS[film]
    def node(kind,name):
        n=nodes.new(kind);n.name=n.label=name;return n
    def value(socket,v):
        if isinstance(v,(int,float,tuple,list)):socket.default_value=v
        else:links.new(v,socket)
    def math_node(operation,a,b=None,name='R07_CELL_FIELD_MATH'):
        n=node('ShaderNodeMath',name);n.operation=operation;value(n.inputs[0],a)
        if b is not None:value(n.inputs[1],b)
        return n.outputs[0]
    def vector_node(operation,a,b=None,name='R07_CELL_FIELD_VECTOR'):
        n=node('ShaderNodeVectorMath',name);n.operation=operation;value(n.inputs[0],a)
        if b is not None:value(n.inputs[1],b)
        return n.outputs['Value'] if operation in ('DOT_PRODUCT','DISTANCE','LENGTH') else n.outputs['Vector']
    def mix_vector(factor,a,b,name):
        n=node('ShaderNodeMix',name);n.data_type='VECTOR';n.clamp_factor=True
        value(next(s for s in n.inputs if s.name=='Factor' and s.type=='VALUE'),factor)
        value(next(s for s in n.inputs if s.name=='A' and s.type=='VECTOR'),a)
        value(next(s for s in n.inputs if s.name=='B' and s.type=='VECTOR'),b)
        return next(s for s in n.outputs if s.type=='VECTOR')
    local=vector_node('SUBTRACT',coordinate,settings['center'],'R07_CELL_LOCAL_ORIGIN')
    n=node('ShaderNodeVectorMath','R07_CELL_LOCAL_UNITS');n.operation='SCALE';links.new(local,n.inputs[0]);n.inputs['Scale'].default_value=16.;local=n.outputs[0]
    nearest=second=None;site1=site2=None
    for i,(site,weight) in enumerate(zip(settings['seeds'],settings['weights'])):
        delta=vector_node('SUBTRACT',local,site,'R07_CELL_SITE_%02d'%i)
        distance=math_node('SUBTRACT',vector_node('DOT_PRODUCT',delta,delta),weight,'R07_CELL_POWER_%02d'%i)
        if nearest is None:
            nearest=distance;second=10000.;site1=site2=site
            continue
        first=math_node('LESS_THAN',distance,nearest)
        is_second=math_node('LESS_THAN',distance,second)
        next_second_site=mix_vector(first,mix_vector(is_second,site2,site,'R07_CELL_SECOND_CANDIDATE_%02d'%i),site1,'R07_CELL_SECOND_SITE_%02d'%i)
        next_first_site=mix_vector(first,site1,site,'R07_CELL_FIRST_SITE_%02d'%i)
        second=math_node('MINIMUM',second,math_node('MAXIMUM',distance,nearest))
        nearest=math_node('MINIMUM',nearest,distance);site1=next_first_site;site2=next_second_site
    separation=math_node('MAXIMUM',.00001,vector_node('DISTANCE',site1,site2))
    distance=math_node('DIVIDE',math_node('SUBTRACT',second,nearest),math_node('MULTIPLY',2.,separation),'R07_FITTED_CELL_BOUNDARY_DISTANCE')
    if surface_normal is not None:
        # R07 actual: nearly parallel bisectors made the strawberry front wall
        # 78px wide versus source18px. Preserve the fitted zero-contours and
        # the already-matched other faces. This is a native cut-face thickness,
        # with a fixed per-film calibration, never a camera/frame mask.
        delta=vector_node('SUBTRACT',site1,site2,'R08_CELL_SITE_DIFFERENCE')
        tangent=node('ShaderNodeVectorMath','R08_CELL_FRONT_TANGENT');tangent.operation='MULTIPLY';links.new(delta,tangent.inputs[0]);tangent.inputs[1].default_value=(0.,1.,1.)
        tangent_separation=math_node('MAXIMUM',.00001,vector_node('LENGTH',tangent.outputs[0]),'R08_CELL_TANGENT_SEPARATION')
        width_factor=1.05 if film=='watermelon' else .70
        front_distance=math_node('DIVIDE',math_node('SUBTRACT',second,nearest),math_node('MULTIPLY',2.*width_factor,tangent_separation),'R08_FRONT_SURFACE_WALL_DISTANCE')
        normal_abs=vector_node('ABSOLUTE',surface_normal,name='R08_CELL_WIDTH_NORMAL')
        normal_xyz=node('ShaderNodeSeparateXYZ','R08_CELL_WIDTH_NORMAL_XYZ');links.new(normal_abs,normal_xyz.inputs[0])
        front=math_node('GREATER_THAN',normal_xyz.outputs['X'],math_node('MAXIMUM',normal_xyz.outputs['Y'],normal_xyz.outputs['Z']),'R08_CELL_FRONT_WIDTH_SCOPE')
        distance=math_node('ADD',math_node('MULTIPLY',front_distance,front),math_node('MULTIPLY',distance,math_node('SUBTRACT',1.,front)),'R08_CELL_NATIVE_SURFACE_THICKNESS')
    absolute=vector_node('ABSOLUTE',local);xyz=node('ShaderNodeSeparateXYZ','R07_CELL_SPATIAL_REGION');links.new(absolute,xyz.inputs[0])
    radius=math_node('MAXIMUM',xyz.outputs['X'],math_node('MAXIMUM',xyz.outputs['Y'],xyz.outputs['Z']))
    envelope=node('ShaderNodeMapRange','R07_CELL_STATIC_SPATIAL_BLEND');envelope.clamp=True;envelope.interpolation_type='SMOOTHERSTEP';links.new(radius,envelope.inputs['Value']);envelope.inputs['From Min'].default_value=.55;envelope.inputs['From Max'].default_value=1.25;envelope.inputs['To Min'].default_value=1.;envelope.inputs['To Max'].default_value=0.
    weight=envelope.outputs['Result']
    return math_node('ADD',math_node('MULTIPLY',distance,weight),math_node('MULTIPLY',baseline_distance,math_node('SUBTRACT',1.,weight)),'R07_CONTINUOUS_CELL_BOUNDARY_DISTANCE')


def configure_cell_flesh(material, film):
    if material.get('R07_CELL_FIELD_CALIBRATED'):
        return
    nodes=material.node_tree.nodes;links=material.node_tree.links
    if not nodes.get('CELL_BOUNDARIES') or film not in FIELD_FITS:
        return
    settings=FIELD_FITS[film]
    def node(kind,name):
        n=nodes.new(kind);n.name=n.label=name;return n
    def math_node(operation,a,b=None,name='R07_CELL_MATH'):
        n=node('ShaderNodeMath',name);n.operation=operation
        for i,v in enumerate((a,b)):
            if v is None:continue
            if isinstance(v,(int,float)):n.inputs[i].default_value=v
            else:links.new(v,n.inputs[i])
        return n.outputs[0]
    density=math_node('MULTIPLY',nodes['MICRO_SCALE'].outputs[0],settings['outer_density_ratio'],'R07_OBSERVED_OUTER_CELL_DENSITY')
    links.new(density,nodes['CELL_BOUNDARIES'].inputs['Scale'])
    # The large optical bias is on longitudinal faces. Preserve strawberry's
    # already-matched front and the early strawberry fruit/pith calibration.
    geometry=node('ShaderNodeNewGeometry','R07_CELL_CUT_FACE_GEOMETRY')
    normal=node('ShaderNodeVectorTransform','R07_CELL_CUT_FACE_NORMAL');normal.vector_type='NORMAL';normal.convert_from='WORLD';normal.convert_to='OBJECT';links.new(geometry.outputs['Normal'],normal.inputs[0])
    field=cell_boundary_field(nodes,links,nodes['CELL_MATERIAL_POSITION'].outputs['Vector'],film,nodes['CELL_BOUNDARIES'].outputs['Distance'],normal.outputs[0])
    links.new(field,nodes['CELL_WALL_WIDTH'].inputs['Fac'])
    absolute=node('ShaderNodeVectorMath','R07_CELL_ABSOLUTE_NORMAL');absolute.operation='ABSOLUTE';links.new(normal.outputs[0],absolute.inputs[0])
    xyz=node('ShaderNodeSeparateXYZ','R07_CELL_NORMAL_XYZ');links.new(absolute.outputs[0],xyz.inputs[0])
    longitudinal=math_node('GREATER_THAN',xyz.outputs['Y'],math_node('MAXIMUM',xyz.outputs['X'],xyz.outputs['Z']),'R07_CELL_LONGITUDINAL_FACE')
    maturity=nodes['CELL_MATURITY'].outputs[0]
    gain=node('ShaderNodeMixRGB','R07_CELL_LONGITUDINAL_GAIN')
    links.new(maturity,gain.inputs[0])
    if film=='watermelon':
        gain.inputs[1].default_value=(1.24,2.67,4.30,1)
        gain.inputs[2].default_value=(2.50,2.94,3.05,1)
        front=node('ShaderNodeMixRGB','R07_CELL_FRONT_MATURITY_GAIN');links.new(maturity,front.inputs[0]);front.inputs[1].default_value=(1,1,1,1);front.inputs[2].default_value=(1.15,1.20,1.22,1)
        visibility=nodes['CELL_WEB_VISIBILITY'].outputs[0]
    else:
        gain.inputs[1].default_value=gain.inputs[2].default_value=(2.29,2.12,2.23,1)
        front=None;visibility=maturity
    oriented=node('ShaderNodeMixRGB','R07_CELL_ORIENTED_GAIN');links.new(longitudinal,oriented.inputs[0]);oriented.inputs[1].default_value=(1,1,1,1)
    if front:links.new(front.outputs[0],oriented.inputs[1])
    links.new(gain.outputs[0],oriented.inputs[2])
    scoped=node('ShaderNodeMixRGB','R07_CELL_SCOPED_GAIN');links.new(visibility,scoped.inputs[0]);scoped.inputs[1].default_value=(1,1,1,1);links.new(oriented.outputs[0],scoped.inputs[2])
    wall=nodes['VISIBLE_CELL_BOUNDARIES'];original=wall.inputs[1].links[0].from_socket
    color=node('ShaderNodeMixRGB','R07_CELL_MEASURED_FLESH');color.blend_type='MULTIPLY';color.use_clamp=True;color.inputs[0].default_value=1.;links.new(original,color.inputs[1]);links.new(scoped.outputs[0],color.inputs[2]);links.new(color.outputs[0],wall.inputs[1])
    material['R08_CELL_FRONT_WALL_WIDTH_FACTOR']=1.05 if film=='watermelon' else .70
    material['R08_CELL_WIDTH_EVIDENCE']='R07 actual main diagonal: W35px vs source30.5px; S78px vs source18px. Native front-face tangent distance; other face widths and zero-contours preserved.'
    material['R07_CELL_FIELD_CALIBRATED']=True
    material['R07_CELL_EFFECTIVE_REFERENCE_DENSITY']=16*settings['outer_density_ratio']
    material['R07_CELL_COLOR_EVIDENCE']='Reference/R06 face medians; longitudinal color lift, no emission or light changes. Appearance still requires rendered QA.'
    from cell_face_optics import configure_cell_face_optics
    configure_cell_face_optics(material,film)
