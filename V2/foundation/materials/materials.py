"""Physically scaled CC0 photographic surface maps for the new V2 shell."""
from pathlib import Path
import bpy

ROOT=Path(__file__).resolve().parent

def photographic_material(asset,name,scale_m=2.5,roughness=.8,bump_distance=.018,tint=(1,1,1),gray_range=None,gray_input=(0,1)):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links
    p=n.get('Principled BSDF');p.inputs['Roughness'].default_value=roughness
    anchor=bpy.data.objects.get('V2 world material coordinates')
    if anchor is None:
        anchor=bpy.data.objects.new('V2 world material coordinates',None);bpy.context.scene.collection.objects.link(anchor)
    coords=n.new('ShaderNodeTexCoord');coords.object=anchor
    mapping=n.new('ShaderNodeVectorMath');mapping.operation='SCALE';mapping.inputs[3].default_value=1/scale_m;l.new(coords.outputs['Object'],mapping.inputs[0])
    def tex(suffix,noncolor=False):
        t=n.new('ShaderNodeTexImage')
        if asset=='Ground111':
            part={'diff':'Color','rough':'Roughness','disp':'Displacement','nor_gl':'NormalGL'}[suffix];path=ROOT/'ambientcg_ground111'/f'Ground111_2K-JPG_{part}.jpg'
        else:path=ROOT/'maps'/asset/f'{asset}_{suffix}_2k.jpg'
        t.image=bpy.data.images.load(str(path),check_existing=True)
        if noncolor:t.image.colorspace_settings.name='Non-Color'
        t.projection='BOX';t.projection_blend=.15;l.new(mapping.outputs[0],t.inputs['Vector']);return t
    diffuse=tex('diff');color=n.new('ShaderNodeMixRGB');color.blend_type='MULTIPLY';color.inputs[0].default_value=1;color.inputs[2].default_value=(*tint,1)
    source=diffuse.outputs['Color']
    if gray_range:
        ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(*(gray_range[0],)*3,1);ramp.color_ramp.elements[1].color=(*(gray_range[1],)*3,1)
        ramp.color_ramp.elements[0].position=gray_input[0];ramp.color_ramp.elements[1].position=gray_input[1]
        l.new(source,ramp.inputs[0]);source=ramp.outputs['Color']
    l.new(source,color.inputs[1]);l.new(color.outputs[0],p.inputs['Base Color'])
    rough=tex('rough',True);r=n.new('ShaderNodeMapRange');r.inputs['To Min'].default_value=roughness*.65;r.inputs['To Max'].default_value=min(1,roughness*1.15);l.new(rough.outputs['Color'],r.inputs['Value']);l.new(r.outputs[0],p.inputs['Roughness'])
    height=tex('disp',True);bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.6;bump.inputs['Distance'].default_value=bump_distance;l.new(height.outputs['Color'],bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
    m['asset_source']='https://ambientcg.com/view?id=Ground111' if asset=='Ground111' else 'https://polyhaven.com/a/'+asset;m['license']='CC0-1.0';m['physical_tile_m']=scale_m;m['visual_status']='CANDIDATE_REQUIRES_REFERENCE_COMPARISON'
    return m

def macro_surface_variation(m,scale=.32,dark=.65,rough_range=(.42,.82)):
    """Low-frequency wear over the existing photo detail, in world metres."""
    n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
    source=p.inputs['Base Color'].links[0].from_socket
    coords=n.new('ShaderNodeTexCoord');coords.object=bpy.data.objects.get('V2 world material coordinates')
    noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=scale;noise.inputs['Detail'].default_value=3.1;noise.inputs['Roughness'].default_value=.72
    l.new(coords.outputs['Object'],noise.inputs['Vector'])
    value=n.new('ShaderNodeMapRange');value.inputs['From Min'].default_value=.18;value.inputs['From Max'].default_value=.82
    value.inputs['To Min'].default_value=dark;value.inputs['To Max'].default_value=1.10;l.new(noise.outputs['Fac'],value.inputs['Value'])
    colour=n.new('ShaderNodeMixRGB');colour.blend_type='MULTIPLY';colour.inputs[0].default_value=1
    l.new(source,colour.inputs[1]);l.new(value.outputs['Result'],colour.inputs[2]);l.new(colour.outputs[0],p.inputs['Base Color'])
    rough=n.new('ShaderNodeMapRange');rough.inputs['From Min'].default_value=.18;rough.inputs['From Max'].default_value=.82
    rough.inputs['To Min'].default_value=rough_range[0];rough.inputs['To Max'].default_value=rough_range[1]
    l.new(noise.outputs['Fac'],rough.inputs['Value']);l.new(rough.outputs['Result'],p.inputs['Roughness'])
    m['macro_variation']='Metre-scale procedural wear over retained photographic micro-detail; no image plane.'
    return m

def dirty_warehouse_floor():
    # The photographed diffuse occupies about .06–.16 linear luminance.
    # Using a .015–.43 ramp compressed every chip into mid-grey in R01 F318.
    m=photographic_material('damaged_concrete_floor_03','V4 dirty exposed pre-renovation concrete',2.4,.94,.016,
                            tint=(1,.91,.81),gray_range=(.18,.54),gray_input=(.055,.17))
    macro_surface_variation(m,.38,.62,(.78,.98))
    # Real room-space wear: pale swept central route, accumulated dark dirt
    # along both walls and the far end. The previous undirected small noise
    # looked uniformly grey despite having a detailed photographic texture.
    n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
    original=p.inputs['Base Color'].links[0].from_socket
    tc=n.new('ShaderNodeTexCoord');tc.object=bpy.data.objects.get('V2 world material coordinates')
    xyz=n.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Object'],xyz.inputs[0])
    absolute=n.new('ShaderNodeMath');absolute.operation='ABSOLUTE';l.new(xyz.outputs['X'],absolute.inputs[0])
    edges=n.new('ShaderNodeMapRange');edges.clamp=True
    edges.inputs['From Min'].default_value=1.2;edges.inputs['From Max'].default_value=3.85
    edges.inputs['To Min'].default_value=1.14;edges.inputs['To Max'].default_value=.40
    l.new(absolute.outputs[0],edges.inputs['Value'])
    rear=n.new('ShaderNodeMapRange');rear.clamp=True
    rear.inputs['From Min'].default_value=10.0;rear.inputs['From Max'].default_value=18.0
    rear.inputs['To Min'].default_value=1.0;rear.inputs['To Max'].default_value=.63
    l.new(xyz.outputs['Y'],rear.inputs['Value'])
    weight=n.new('ShaderNodeMath');weight.operation='MULTIPLY'
    l.new(edges.outputs['Result'],weight.inputs[0]);l.new(rear.outputs['Result'],weight.inputs[1])
    col=n.new('ShaderNodeMixRGB');col.blend_type='MULTIPLY';col.inputs[0].default_value=1
    l.new(original,col.inputs[1]);l.new(weight.outputs[0],col.inputs[2]);l.new(col.outputs[0],p.inputs['Base Color'])
    m['r03_spatial_wear']='Photographic worn floor; warm pale central path and dark wall/rear margins in actual world coordinates.'
    return m

def shell_materials():
    result={'wall':photographic_material('concrete_floor_02','V2 light mottled plaster without formwork grid',3.0,.92,.0025,tint=(1,.985,.95),gray_range=(.26,.43),gray_input=(.025,.50)),
            'floor':photographic_material('concrete_floor_02','V2 restored concrete slab',3.5,.58,.0015,tint=(1,.995,.975),gray_range=(.32,.48),gray_input=(.04,.60)),
            'ceiling':photographic_material('concrete_floor_02','V2 balanced neutral concrete ceiling',2.6,.94,.003,tint=(1,.965,.91),gray_range=(.19,.29),gray_input=(.025,.50)),
            'pavement':photographic_material('concrete_floor_02','V2 exterior weathered pavement',2.7,.9,.02,gray_range=(.15,.38)),
            'asphalt':photographic_material('concrete_floor_02','V2 asphalt fine aggregate adaptation',.9,.78,.004,gray_range=(.018,.070))}
    macro_surface_variation(result['asphalt'],.22,.62,(.30,.78))
    macro_surface_variation(result['pavement'],.42,.78,(.58,.90))
    for role in ['wall','ceiling']:
        nodes=result[role].node_tree.nodes
        nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.15
        for node in nodes:
            if node.type=='MAP_RANGE':node.inputs['To Min'].default_value=.87;node.inputs['To Max'].default_value=1.
    return result
