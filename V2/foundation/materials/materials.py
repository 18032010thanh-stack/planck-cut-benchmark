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

def shell_materials():
    result={'wall':photographic_material('concrete_floor_02','V2 light mottled plaster without formwork grid',3.0,.97,.003,tint=(1,.985,.95),gray_range=(.20,.34),gray_input=(.025,.50)),
            'floor':photographic_material('concrete_floor_02','V2 restored concrete slab',3.5,.68,.0018,tint=(1,.995,.975),gray_range=(.38,.64),gray_input=(.04,.60)),
            'ceiling':photographic_material('concrete_floor_02','V2 darker mottled concrete ceiling',2.6,.98,.003,tint=(1,.985,.955),gray_range=(.070,.115),gray_input=(.025,.50)),
            'pavement':photographic_material('concrete_floor_02','V2 exterior weathered pavement',2.7,.9,.02,gray_range=(.15,.38)),
            'asphalt':photographic_material('concrete_floor_02','V2 asphalt fine aggregate adaptation',.9,.94,.004,gray_range=(.018,.070))}
    for role in ['wall','ceiling']:
        nodes=result[role].node_tree.nodes
        nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.15
        for node in nodes:
            if node.type=='MAP_RANGE':node.inputs['To Min'].default_value=.87;node.inputs['To Max'].default_value=1.
    return result
