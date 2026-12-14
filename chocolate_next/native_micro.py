"""Native Blender EP04 food micro-materials and sucrose geometry.
Staged in chocolate_next to preserve the queued macro proof's exact source.
No local image rendering; import in the next GitHub stage proof.
"""
import bpy,math
from mathutils import Vector
from common import empty,mat
from micro_assets import _cube,_cage,_sphere_mesh,_sphere
from episode_clock import molecule_clusters,MODEL
def math_node(nodes,links,op,a,b):
    n=nodes.new('ShaderNodeMath');n.operation=op
    for i,v in enumerate((a,b)):
        if isinstance(v,(int,float)):n.inputs[i].default_value=v
        else:links.new(v,n.inputs[i])
    return n.outputs[0]
def food_material(stage):
    """Native cut section with cocoa/fat matrix and angular sugar grains.
    Coordinates are canonical source-domain points assigned to cut meshes;
    the caller must preserve these through clipping and owner transforms.
    No generic fruit or bread shader, and no microscopy accuracy claim.
    """
    assert stage in ('solid','granules','crystal')
    m=mat('EP04_'+stage.upper(),(.11,.03,.012,1),.48,0.)
    n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
    attr=n.new('ShaderNodeAttribute');attr.attribute_name='ep04_rest_domain'
    tex=attr.outputs['Vector']
    coarse=n.new('ShaderNodeTexNoise');coarse.inputs['Scale'].default_value=4.5;coarse.inputs['Detail'].default_value=3.;l.new(tex,coarse.inputs['Vector'])
    vor=n.new('ShaderNodeTexVoronoi');vor.feature='DISTANCE_TO_EDGE'
    vor.inputs['Scale'].default_value={'solid':11.,'granules':5.,'crystal':3.}[stage]
    l.new(tex,vor.inputs['Vector'])
    grain=n.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=52.;grain.inputs['Detail'].default_value=2.8;l.new(tex,grain.inputs['Vector'])
    field=math_node(n,l,'ADD',vor.outputs['Distance'],math_node(n,l,'MULTIPLY',coarse.outputs['Fac'],.12))
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='EASE'
    palettes={
      'solid':[(0.,(.038,.009,.004)),(.10,(.095,.028,.012)),(.22,(.17,.068,.027)),(.50,(.28,.13,.056))],
      'granules':[(0.,(.065,.018,.006)),(.10,(.18,.08,.035)),(.20,(.42,.30,.16)),(.45,(.72,.60,.36))],
      'crystal':[(0.,(.19,.13,.07)),(.08,(.41,.32,.19)),(.18,(.66,.57,.38)),(.40,(.86,.82,.69))]}
    stops=palettes[stage];r=ramp.color_ramp;r.elements[0].position=stops[0][0];r.elements[0].color=(*stops[0][1],1)
    r.elements[1].position=stops[-1][0];r.elements[1].color=(*stops[-1][1],1)
    for x,c in stops[1:-1]:r.elements.new(x).color=(*c,1)
    l.new(field,ramp.inputs[0]);l.new(ramp.outputs[0],p.inputs['Base Color'])
    p.inputs['Roughness'].default_value={'solid':.56,'granules':.47,'crystal':.31}[stage]
    p.inputs['Specular IOR Level'].default_value=.26
    p.inputs['Coat Weight'].default_value=.04
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.32
    bump.inputs['Distance'].default_value=.012
    l.new(math_node(n,l,'ADD',field,math_node(n,l,'MULTIPLY',grain.outputs['Fac'],.17)),bump.inputs['Height'])
    l.new(bump.outputs['Normal'],p.inputs['Normal']);m['native_ep04_food_section']=True
    return m
def bind_domain(mesh,lo=(-1.,-1.,-1.),hi=(1.,1.,1.)):
    # Evaluate each vertex in a stable parent material domain BEFORE clipping.
    a=mesh.attributes.get('ep04_rest_domain') or mesh.attributes.new('ep04_rest_domain','FLOAT_VECTOR','POINT')
    a.data.foreach_set('vector',[lo[k]+(hi[k]-lo[k])*(v.co[k]+1.)*.5 for v in mesh.vertices for k in range(3)])
def build(stage):
    root=empty('EP04_'+stage.upper()+'_SOURCE');objects=[]
    if stage in ('solid','granules','crystal'):
        ob=_cube('EP04_'+stage.upper()+'_SECTION',food_material(stage),root)
        bind_domain(ob.data);objects.append(ob)
    elif stage=='molecular':
        materials={
            'C':mat('EP04_CARBON',(.009,.014,.024,1),.25,.05),
            'O':mat('EP04_OXYGEN',(.39,.014,.007,1),.24,.025),
            'H':mat('EP04_HYDROGEN',(.32,.34,.37,1),.30,.02)}
        shapes={e:_sphere_mesh('EP04_'+e,material,segments=24,rings=16) for e,material in materials.items()}
        for a in molecule_clusters():
            ob=_sphere('EP04_SUCROSE_%02d_%02d'%(a['molecule_id'],a['atom_id']),shapes[a['kind']],root,a['position'],a['radius'],'atom_'+a['kind'])
            ob['molecule_id']=a['molecule_id'];ob['molecule_atom_id']=a['atom_id'];ob['molecule_neighbors']=a['bonded_to']
            objects.append(ob)
        root['formula']=MODEL['formula'];root['inchikey']=MODEL['inchikey'];root['model_scope']=MODEL['scope']
        objects.append(_cage('EP04_MOLECULAR_CAGE',root))
    else:raise ValueError(stage)
    for ob in objects:ob.hide_render=True
    root.hide_render=True
    return {'root':root,'objects':objects,'bounds':((-1,-1,-1),(1,1,1)),'stage':stage,
            'film':'chocolate','native_procedural':True}
