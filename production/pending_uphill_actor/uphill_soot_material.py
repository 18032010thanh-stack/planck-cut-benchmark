"""Original native soot shaders for the independent identity sheet; no raster input.

Only tagged soot-mask slots are replaced. Clean colors, outlines, mesh positions,
expressions and controls remain untouched. Generated coordinates are flattened
to2D, so the pattern stays fixed to each authored drawing, including its copies.
"""
TOKENS = {
    '010b01': ('face', ('17110e','302017','674733','917054'), .96, 7.0),
    '010b02': ('cap', ('30322e','676b61','999c91','c2c3b8'), .88, 9.0),
    '010b03': ('jersey', ('10180b','273218','59631c','a5aa28'), .99, 6.5),
    '010b04': ('lens', ('343832','62665a','989c8f','c2c3b7'), 1.0, 8.5),
    '010b05': ('held_glass', ('3d4239','697060','999d8e','bfc1b4'), .64, 8.5),
}


def _rgba(value):
    # Same color mapping as the existing meshink emission materials.
    return [((.088+.92*(int(value[i:i+2],16)/255))/1.055)**2.4 for i in (0,2,4)]+[1.]


def _material(token):
    import bpy
    kind,palette,opacity,scale=TOKENS[token]
    name='Uphill.Identity.Soot.'+kind+'.v1'
    if name in bpy.data.materials:return bpy.data.materials[name]
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    mat['native_soot_region']=kind;mat['source_raster_used']=False
    nt=mat.node_tree;nt.nodes.clear();nodes,links=nt.nodes,nt.links
    def math_node(op,a,b,label):
        n=nodes.new('ShaderNodeMath');n.operation=op;n.label=label
        for i,v in enumerate((a,b)):
            if isinstance(v,(float,int)):n.inputs[i].default_value=v
            else:links.new(v,n.inputs[i])
        return n.outputs[0]
    def ramp(value,stops,label,colors=False):
        n=nodes.new('ShaderNodeValToRGB');n.label=label;n.color_ramp.interpolation='EASE'
        elems=n.color_ramp.elements
        for index,(position,color) in enumerate(stops):
            e=elems[index] if index<2 else elems.new(position)
            e.position=position;e.color=_rgba(color) if colors else (color,color,color,1)
        links.new(value,n.inputs[0]);return n.outputs[0]
    tex=nodes.new('ShaderNodeTexCoord')
    flat=nodes.new('ShaderNodeVectorMath');flat.operation='MULTIPLY';flat.inputs[1].default_value=(1,1,0)
    links.new(tex.outputs['Generated'],flat.inputs[0])
    offset=nodes.new('ShaderNodeVectorMath');offset.operation='ADD'
    offset.inputs[1].default_value=(3.71,9.23,0);links.new(flat.outputs[0],offset.inputs[0])
    def noise(frequency,detail,label):
        n=nodes.new('ShaderNodeTexNoise');n.noise_dimensions='3D';n.label=label
        n.inputs['Scale'].default_value=frequency;n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=.72
        links.new(offset.outputs[0],n.inputs['Vector']);return n.outputs['Fac']
    macro=noise(scale,3,'Irregular soot deposits')
    grain=noise(105.,2,'Fine native soot grain')
    tone=math_node('ADD',math_node('MULTIPLY',macro,.46,'Deposit tone'),
                   math_node('MULTIPLY',grain,.54,'Grain tone'),'Layered soot tone')
    color=ramp(tone,zip((.20,.39,.57,.77),palette),'Charcoal and substrate flecks',True)
    emit=nodes.new('ShaderNodeEmission');links.new(color,emit.inputs['Color'])
    output=nodes.new('ShaderNodeOutputMaterial')
    if kind=='lens':
        # Complete hazed lens fill; the independently drawn white frame stays sharp.
        links.new(emit.outputs[0],output.inputs['Surface'])
    else:
        deposits=ramp(macro,((.23,.12),(.38,.72),(.52,.97),(.72,1.)), 'Broken deposit coverage')
        flecks=ramp(grain,((.22,.28),(.38,.70),(.54,.94),(.73,1.)), 'Fine substrate openings')
        alpha=math_node('MULTIPLY',math_node('MULTIPLY',deposits,flecks,'Porous soot'),opacity,'Deposit opacity')
        clear=nodes.new('ShaderNodeBsdfTransparent')
        mix=nodes.new('ShaderNodeMixShader');links.new(alpha,mix.inputs[0])
        links.new(clear.outputs[0],mix.inputs[1]);links.new(emit.outputs[0],mix.inputs[2])
        links.new(mix.outputs[0],output.inputs['Surface'])
    return mat


def apply(obj):
    """Replace only soot sentinel fills on one already-built native Cel."""
    replaced=[]
    for index,mat in enumerate(obj.data.materials):
        if mat is None:continue
        token=mat.name.removeprefix('Astra.Carbon.')
        if token not in TOKENS:continue
        obj.data.materials[index]=_material(token);replaced.append(TOKENS[token][0])
    if replaced:obj['native_soot_regions']=','.join(sorted(set(replaced)))
    return replaced
