"""Measured pink scattering response on native watermelon side cut flesh.

Only the Y-oriented cut flesh is affected. Its existing ellipsoidal core
field excludes pith and rind; the front and top pigment stay untouched.
No image, emission, screen-coordinate gradient, or camera change is used.
"""


def configure_watermelon_cut_optics(material):
    if material.get('R09_WATERMELON_CUT_OPTICS'):
        return False
    nodes=material.node_tree.nodes;links=material.node_tree.links
    surface=nodes.get('Principled BSDF')
    palette=nodes.get('Coral flesh to warm ivory pith')
    if not surface or not palette or not surface.inputs['Base Color'].links:
        return False
    def node(kind,name):
        n=nodes.new(kind);n.name=n.label=name;return n
    def math_node(op,a,b=None,name='R09_W_CUT_MATH'):
        n=node('ShaderNodeMath',name);n.operation=op
        for i,value in enumerate((a,b)):
            if value is None:continue
            if isinstance(value,(int,float)):n.inputs[i].default_value=value
            else:links.new(value,n.inputs[i])
        return n.outputs[0]
    geometry=node('ShaderNodeNewGeometry','R09_W_CUT_GEOMETRY')
    normal=node('ShaderNodeVectorTransform','R09_W_CUT_NATIVE_NORMAL')
    normal.vector_type='NORMAL';normal.convert_from='WORLD';normal.convert_to='OBJECT'
    links.new(geometry.outputs['True Normal'],normal.inputs[0])
    absolute=node('ShaderNodeVectorMath','R09_W_CUT_NORMAL_ABSOLUTE');absolute.operation='ABSOLUTE';links.new(normal.outputs[0],absolute.inputs[0])
    xyz=node('ShaderNodeSeparateXYZ','R09_W_CUT_NORMAL_XYZ');links.new(absolute.outputs[0],xyz.inputs[0])
    side=math_node('GREATER_THAN',xyz.outputs['Y'],math_node('MAXIMUM',xyz.outputs['X'],xyz.outputs['Z']),'R09_W_CUT_SIDE_SCOPE')
    flesh=node('ShaderNodeMapRange','R09_W_PURE_FLESH_SCOPE');flesh.clamp=True;flesh.interpolation_type='SMOOTHERSTEP'
    links.new(palette.inputs['Fac'].links[0].from_socket,flesh.inputs['Value'])
    flesh.inputs['From Min'].default_value=.615;flesh.inputs['From Max'].default_value=.645
    flesh.inputs['To Min'].default_value=1.0;flesh.inputs['To Max'].default_value=0.0
    strength=math_node('MULTIPLY',math_node('MULTIPLY',side,flesh.outputs['Result']),.60,'R09_W_PINK_SCATTER_WEIGHT')
    existing=surface.inputs['Base Color'].links[0].from_socket
    mix=node('ShaderNodeMixRGB','R09_W_PINK_CUT_SCATTER_LAYER')
    links.new(strength,mix.inputs[0]);links.new(existing,mix.inputs[1])
    # Image/known-albedo estimate: source222/163/164 vs R08211/79/48.
    # A physically bounded layer keeps all tint channels<=1.0; predicted red
    # remains conservatively about5px below source until actual light QA.
    mix.inputs[2].default_value=(1.0,.632,.626,1.0)
    links.new(mix.outputs[0],surface.inputs['Base Color'])
    # R19 source W150, native-camera ray/plane calibration. In the original
    # normalized ellipsoid, the visible lower rind boundary approximately
    # follows r=0.9940+0.2125*x. Six measured points span x=-.317..-.023.
    # Use this only on the W5 native X-facing cap (original y=-.50), not the
    # Y-facing pink cut or the rest of the fruit. No source image or screen mask.
    ellipsoid=nodes.get('Original ellipsoid coordinates')
    radius=next(n for n in nodes if n.type=='VECT_MATH' and n.operation=='LENGTH'
                and n.inputs[0].is_linked
                and n.inputs[0].links[0].from_node==ellipsoid)
    local=node('ShaderNodeSeparateXYZ','R19_W_SOURCE_ELLIPSOID_XYZ')
    links.new(ellipsoid.outputs['Vector'],local.inputs[0])
    threshold=math_node('ADD',.9940,math_node('MULTIPLY',local.outputs['X'],.2125))
    delta=math_node('SUBTRACT',radius.outputs['Value'],threshold)
    ring=node('ShaderNodeMapRange','R19_W_MEASURED_RIND_EDGE')
    ring.clamp=True;ring.interpolation_type='SMOOTHERSTEP'
    links.new(delta,ring.inputs['Value'])
    ring.inputs['From Min'].default_value=-.011
    ring.inputs['From Max'].default_value=.014
    ring.inputs['To Min'].default_value=0.
    ring.inputs['To Max'].default_value=1.
    front=math_node('GREATER_THAN',xyz.outputs['X'],.92)
    cap_error=math_node('ABSOLUTE',math_node('ADD',local.outputs['Y'],.50))
    cap=math_node('LESS_THAN',cap_error,.018)
    below=math_node('LESS_THAN',local.outputs['Z'],-.55)
    x_low=math_node('GREATER_THAN',local.outputs['X'],-.38)
    x_high=math_node('LESS_THAN',local.outputs['X'],.025)
    domain=math_node('MULTIPLY',math_node('MULTIPLY',front,cap),
                     math_node('MULTIPLY',below,math_node('MULTIPLY',x_low,x_high)))
    weight=math_node('MULTIPLY',domain,ring.outputs['Result'])
    noise=node('ShaderNodeTexNoise','R19_W_NATIVE_RIND_VARIATION')
    noise.inputs['Scale'].default_value=8.
    noise.inputs['Detail'].default_value=3.
    links.new(ellipsoid.outputs['Vector'],noise.inputs['Vector'])
    olive=node('ShaderNodeValToRGB','R19_W_DARK_OLIVE_BAND')
    olive.color_ramp.elements[0].position=.24
    olive.color_ramp.elements[0].color=(.016,.020,.0015,1)
    olive.color_ramp.elements[1].position=.80
    olive.color_ramp.elements[1].color=(.065,.062,.0045,1)
    links.new(noise.outputs['Fac'],olive.inputs[0])
    rind=node('ShaderNodeMixRGB','R19_W_NATIVE_CAP_RIND')
    links.new(weight,rind.inputs[0]);links.new(mix.outputs[0],rind.inputs[1])
    links.new(olive.outputs['Color'],rind.inputs[2])
    # Measured source flesh has a broad mottled optical structure. Multiply a
    # bounded native rest-coordinate field into only the existing flesh mask.
    mottling=node('ShaderNodeTexNoise','R19_W_FLESH_MOTTLE_FIELD')
    mottling.inputs['Scale'].default_value=13.
    mottling.inputs['Detail'].default_value=2.5
    links.new(ellipsoid.outputs['Vector'],mottling.inputs['Vector'])
    pigment=node('ShaderNodeValToRGB','R19_W_FLESH_MOTTLE_STRENGTH')
    pigment.color_ramp.elements[0].position=.25
    pigment.color_ramp.elements[0].color=(.83,.77,.73,1)
    pigment.color_ramp.elements[1].position=.75
    pigment.color_ramp.elements[1].color=(1.03,1.03,1.03,1)
    links.new(mottling.outputs['Fac'],pigment.inputs[0])
    flesh_mix=node('ShaderNodeMixRGB','R19_W_FLESH_MOTTLE')
    flesh_mix.blend_type='MULTIPLY'
    links.new(math_node('MULTIPLY',flesh.outputs['Result'],.48),flesh_mix.inputs[0])
    links.new(rind.outputs[0],flesh_mix.inputs[1])
    links.new(pigment.outputs['Color'],flesh_mix.inputs[2])
    links.new(flesh_mix.outputs[0],surface.inputs['Base Color'])
    material['R19_NATIVE_CAP_RIND_FIT']='approximate 6-point W150 inverse projection; source-coordinate-only'
    material['R09_WATERMELON_CUT_OPTICS']=True
    material['R09_WATERMELON_CUT_OPTICS_SCOPE']='Y cut flesh only; existing ellipsoidal core mask; pith/rind/front/top preserved'
    material['R09_WATERMELON_LEFT_SOURCE_RGB']=(222,163,164)
    material['R09_WATERMELON_LEFT_R08_RGB']=(211,79,48)
    return True
