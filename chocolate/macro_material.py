"""EP04 macro section material refinement, after real native visual QA.
Multiple native 3-D scales in the same pre-cut coordinate field. No new food
mesh or raster texture. Chocolate is a suspension, not a plant-cell lattice.
"""
import bpy
from common import mat
def node(m,kind,name):
    n=m.node_tree.nodes.new(kind);n.name=n.label=name;return n
def link(m,a,b):m.node_tree.links.new(a,b)
def mathn(m,op,a,b,name):
    n=node(m,'ShaderNodeMath',name);n.operation=op
    for i,v in enumerate((a,b)):
        if isinstance(v,(int,float)):n.inputs[i].default_value=v
        else:link(m,v,n.inputs[i])
    return n.outputs[0]
def scale(m,coord,f,name):
    n=node(m,'ShaderNodeVectorMath',name);n.operation='SCALE'
    link(m,coord,n.inputs[0]);n.inputs['Scale'].default_value=f;return n.outputs['Vector']
def ramp(m,value,stops,name):
    n=node(m,'ShaderNodeValToRGB',name);r=n.color_ramp
    r.interpolation='EASE';r.elements[0].position=stops[0][0];r.elements[0].color=(*stops[0][1],1)
    r.elements[1].position=stops[-1][0];r.elements[1].color=(*stops[-1][1],1)
    for pos,col in stops[1:-1]:r.elements.new(pos).color=(*col,1)
    link(m,value,n.inputs[0]);return n.outputs[0]
def mix(m,a,b,w,name):
    n=node(m,'ShaderNodeMixRGB',name);n.blend_type='MIX';link(m,w,n.inputs[0]);link(m,a,n.inputs[1]);link(m,b,n.inputs[2]);return n.outputs[0]
def build_cap():
    m=mat('EP04_NATIVE_HIERARCHICAL_FRACTURE',(.12,.04,.013,1),.51,0.)
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Specular IOR Level'].default_value=.29
    p.inputs['Coat Weight'].default_value=.025
    p.inputs['Coat Roughness'].default_value=.44
    attr=node(m,'ShaderNodeAttribute','EP04_LOCKED_UNCUT_DOMAIN')
    attr.attribute_name='ep04_macro_domain';coord=attr.outputs['Vector']
    clock=node(m,'ShaderNodeValue','EP04_DETAIL_OWNER');clock.outputs[0].default_value=0.
    pigment=height=None
    # The retained span roughly halves every 2-3 cuts. Blend the following
    # tier continuously before the old field loses all visible variation.
    for i,f in enumerate((13.,55.,230.,960.,3800.)):
        v=scale(m,coord,f,'EP04_NATIVE_FREQUENCY_%d'%i)
        coarse=node(m,'ShaderNodeTexNoise','EP04_COCOA_MATRIX_%d'%i)
        coarse.inputs['Scale'].default_value=1.7;coarse.inputs['Detail'].default_value=2.5
        coarse.inputs['Roughness'].default_value=.67;link(m,v,coarse.inputs['Vector'])
        # Irregular embedded particulate centers; avoid perfect circles
        # and a white Voronoi outline which would falsely imply fruit cells.
        warp=node(m,'ShaderNodeVectorMath','EP04_COCOA_WARP_%d'%i);warp.operation='SCALE'
        link(m,coarse.outputs['Color'],warp.inputs[0]);warp.inputs['Scale'].default_value=.7
        add=node(m,'ShaderNodeVectorMath','EP04_PARTICLE_DOMAIN_%d'%i);add.operation='ADD'
        link(m,v,add.inputs[0]);link(m,warp.outputs[0],add.inputs[1])
        grain=node(m,'ShaderNodeTexVoronoi','EP04_EMBEDDED_GRAIN_%d'%i);grain.feature='F1';grain.voronoi_dimensions='3D'
        grain.inputs['Scale'].default_value=1.;grain.inputs['Randomness'].default_value=.96
        link(m,add.outputs['Vector'],grain.inputs['Vector'])
        detail=node(m,'ShaderNodeTexNoise','EP04_FINE_FRACTURE_%d'%i)
        detail.inputs['Scale'].default_value=6.2;detail.inputs['Detail'].default_value=2.8
        link(m,v,detail.inputs['Vector'])
        field=mathn(m,'ADD',grain.outputs['Distance'],mathn(m,'MULTIPLY',detail.outputs['Fac'],.16,'EP04_DISTORT_%d'%i),'EP04_FIELD_%d'%i)
        # Sparse warm sugar/cocoa specks within a dark continuous phase.
        stops=[(.08,(.28,.15,.057)),(.20,(.23,.105,.036)),(.31,(.145,.057,.018)),(.43,(.085,.022,.007)),(.72,(.12,.038,.013)),(.95,(.062,.016,.005))]
        col=ramp(m,field,stops,'EP04_PARTICULATE_COLOR_%d'%i)
        fine=ramp(m,detail.outputs['Fac'],[(0.,(.67,.61,.55)),(1.,(1.,1.,1.))],'EP04_MICRO_GRAIN_%d'%i)
        multiply=node(m,'ShaderNodeMixRGB','EP04_FINE_COLOR_%d'%i);multiply.blend_type='MULTIPLY'
        multiply.inputs[0].default_value=.46;link(m,col,multiply.inputs[1]);link(m,fine,multiply.inputs[2])
        col=multiply.outputs[0];relief=mathn(m,'ADD',field,mathn(m,'MULTIPLY',detail.outputs['Fac'],.28,'EP04_FINE_RELIEF_%d'%i),'EP04_RELIEF_%d'%i)
        if i==0:pigment=col;height=relief
        else:
            start=(i-1)*3.5+5.0
            u=mathn(m,'DIVIDE',mathn(m,'SUBTRACT',clock.outputs[0],start,'EP04_TIER_OFFSET_%d'%i),3.0,'EP04_TIER_RATE_%d'%i)
            u=mathn(m,'MINIMUM',1.,mathn(m,'MAXIMUM',0.,u,'EP04_TIER_LOW_%d'%i),'EP04_TIER_HIGH_%d'%i)
            pigment=mix(m,pigment,col,u,'EP04_BLEND_TIER_%d'%i)
            height=mathn(m,'ADD',mathn(m,'MULTIPLY',height,mathn(m,'SUBTRACT',1.,u,'EP04_OLD_TIER_%d'%i),'EP04_OLD_RELIEF_%d'%i),mathn(m,'MULTIPLY',relief,u,'EP04_NEW_RELIEF_%d'%i),'EP04_BLEND_RELIEF_%d'%i)
    link(m,pigment,p.inputs['Base Color'])
    bump=node(m,'ShaderNodeBump','EP04_SECTION_RELIEF')
    bump.inputs['Strength'].default_value=.36;bump.inputs['Distance'].default_value=.006
    link(m,height,bump.inputs['Height']);link(m,bump.outputs['Normal'],p.inputs['Normal'])
    m['native_section_model']='Illustrative cocoa/fat/embedded sugar structure, not measured microscopy'
    return m
def bind_uncut(mesh):
    a=mesh.attributes.get('ep04_macro_domain') or mesh.attributes.new('ep04_macro_domain','FLOAT_VECTOR','POINT')
    a.data.foreach_set('vector',[q for v in mesh.vertices for q in v.co])
def owner_cap(mesh,template,count):
    assert mesh.attributes.get('ep04_macro_domain')
    m=template.copy();m.name='EP04_NATIVE_FRACTURE_OWNER_%02d'%count
    m.node_tree.nodes['EP04_DETAIL_OWNER'].outputs[0].default_value=float(count)
    mesh.materials[1]=m
    return m
def set_progress(material,progress):
    material.node_tree.nodes['EP04_DETAIL_OWNER'].outputs[0].default_value=float(progress)
