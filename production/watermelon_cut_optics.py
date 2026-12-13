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
    material['R09_WATERMELON_CUT_OPTICS']=True
    material['R09_WATERMELON_CUT_OPTICS_SCOPE']='Y cut flesh only; existing ellipsoidal core mask; pith/rind/front/top preserved'
    material['R09_WATERMELON_LEFT_SOURCE_RGB']=(222,163,164)
    material['R09_WATERMELON_LEFT_R08_RGB']=(211,79,48)
    return True
