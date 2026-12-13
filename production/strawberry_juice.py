"""Native fruit-to-cell cap domain; curved skin/achenes remain original meshes."""
import math
from mathutils import Vector

_FLOOR_U=(0.,.13,.254,.379,.5,.626,.731,.812,.883,.938,.973,1.)
_FLOOR_Z=(0.,.037,.095,.165,.25,.309,.395,.480,.570,.663,.746,1.)
_FLOOR_D=(.1908891972,.3545713795,.5096688216,.6235812288,.5626958718,
          .6008159575,.9249217872,1.1505941141,1.4578031630,1.9989737195,
          3.8878668870,12.4714627069)

def _juice_floor(u):
    """Monotone native curve fitted to the visible source195 outer crease.

    The endpoints and the next Y-cut intersection at u=.5 are unchanged,
    preserving source180/240 corner constraints while rounding the full wedge.
    """
    u=max(0.,min(1.,u))
    i=next((i for i in range(len(_FLOOR_U)-1) if u<=_FLOOR_U[i+1]),len(_FLOOR_U)-2)
    a,b=_FLOOR_U[i:i+2];h=b-a;t=(u-a)/h
    return ((2*t**3-3*t*t+1)*_FLOOR_Z[i]+(t**3-2*t*t+t)*h*_FLOOR_D[i]
            +(-2*t**3+3*t*t)*_FLOOR_Z[i+1]+(t**3-t*t)*h*_FLOOR_D[i+1])

def calibrate_juice_material(material):
    """Native volumetric pith/flecks and sparse veins for the late fruit.

    Call when each strawberry tissue/cell material is created, including fresh
    render chunks. Everything uses the continuous cell-material reference field;
    count10+ does not reset the pale tracts. Existing appearance controls remain
    authoritative and turn these early features off before mature plant cells.
    """
    if material.get('R06_JUICE_CAP_CALIBRATED'):return
    ns=material.node_tree.nodes;ls=material.node_tree.links
    if not ns.get('PITH_CENTER'):return
    def node(kind,name):
        n=ns.new(kind);n.name=n.label=name;return n
    def math_node(op,a,b=None,name='R06_JUICE_MATH'):
        n=node('ShaderNodeMath',name);n.operation=op
        for i,v in enumerate((a,b)):
            if v is None:continue
            if isinstance(v,(float,int)):n.inputs[i].default_value=v
            else:ls.new(v,n.inputs[i])
        return n.outputs[0]
    def ramp(value,stops,name):
        n=node('ShaderNodeValToRGB',name);n.color_ramp.interpolation='EASE'
        for e,(p,c) in zip(n.color_ramp.elements,(stops[0],stops[-1])):e.position=p;e.color=(c,c,c,1)
        for p,c in stops[1:-1]:n.color_ramp.elements.new(p).color=(c,c,c,1)
        ls.new(value,n.inputs[0]);return n.outputs[0]
    # Latefruit cell_position=(0,-3,0)+4*generated. The same global affine
    # field continues through count10+ in render.cell_material_domain().
    attr=node('ShaderNodeAttribute','R06_JUICE_GLOBAL_REFERENCE');attr.attribute_name='cell_material_position'
    scale=node('ShaderNodeVectorMath','R06_JUICE_REFERENCE_SCALE');scale.operation='SCALE';scale.inputs['Scale'].default_value=.5;ls.new(attr.outputs['Vector'],scale.inputs[0])
    add=node('ShaderNodeVectorMath','R06_JUICE_REFERENCE_OFFSET');add.operation='ADD';add.inputs[1].default_value=(-1,.5,-1);ls.new(scale.outputs[0],add.inputs[0]);rest=add.outputs[0]
    pos=node('ShaderNodeSeparateXYZ','R06_JUICE_REFERENCE_XYZ');ls.new(rest,pos.inputs[0])
    pith=ns['PITH_VISIBILITY'].outputs[0]
    early_attribute=node('ShaderNodeAttribute','R07_EARLY_PROFILE_WEIGHT');early_attribute.attribute_name='strawberry_early_profile_weight'
    # Missing on microscopic cubes => late=1, independent of render-chunk history.
    late_profile=math_node('SUBTRACT',1.,early_attribute.outputs['Fac'],'R07_LATE_PROFILE_WEIGHT')
    ls.new(rest,ns['PITH_RELATIVE_POSITION'].inputs[0])
    for socket,value in zip(ns['PITH_CENTER'].inputs,(-1.05,0.,.88)):socket.default_value=value
    for socket,value in zip(ns['PITH_RADII'].inputs,(1.15,1.5,1.5)):socket.default_value=value

    absolute=node('ShaderNodeVectorMath','R06_JUICE_ABSOLUTE_NORMAL');absolute.operation='ABSOLUTE';ls.new(ns['CUT_NORMAL_IN_OBJECT'].outputs[0],absolute.inputs[0])
    normal=node('ShaderNodeSeparateXYZ','R06_JUICE_NORMAL_XYZ');ls.new(absolute.outputs[0],normal.inputs[0])
    left=math_node('GREATER_THAN',normal.outputs['Y'],math_node('MAXIMUM',normal.outputs['X'],normal.outputs['Z']),'R06_JUICE_LONGITUDINAL_FACE')
    top=math_node('GREATER_THAN',normal.outputs['Z'],math_node('MAXIMUM',normal.outputs['X'],normal.outputs['Y']),'R06_JUICE_TRANSVERSE_FACE')
    base=ns['CONTINUOUS_FLESH_COLOR'].outputs[0]
    red=node('ShaderNodeMixRGB','R06_JUICE_RED_CHANNEL_CALIBRATION');red.blend_type='MULTIPLY';red.inputs[0].default_value=1;red.inputs[2].default_value=(1.17,1.,.72,1);ls.new(base,red.inputs[1])
    late=node('ShaderNodeMixRGB','R06_JUICE_SCOPED_CORAL');ls.new(pith,late.inputs[0]);ls.new(base,late.inputs[1]);ls.new(red.outputs[0],late.inputs[2])
    pink=node('ShaderNodeMixRGB','R06_JUICE_LONGITUDINAL_PINK');ls.new(math_node('MULTIPLY',left,pith),pink.inputs[0]);ls.new(late.outputs[0],pink.inputs[1]);pink.inputs[2].default_value=(.98,.205,.15,1)
    pink_color=node('ShaderNodeMixRGB','R07_SOURCE_LEFT_FLESH_COLOR');ls.new(late_profile,pink_color.inputs[0]);pink_color.inputs[1].default_value=(.98,.205,.15,1);pink_color.inputs[2].default_value=(.98,.28,.205,1);ls.new(pink_color.outputs[0],pink.inputs[2])
    ls.new(pink.outputs[0],ns['PALE_VASCULAR_FLECKS'].inputs[1])

    # Nine native ellipsoids form the five principal vascular patch clusters.
    # Centers/radii are source195 pixel ellipses mapped into the stable 3D cap.
    blobs=[
        ((1,-.700800211,.873309168),(.45,.144951006,.041),2.946647682),
        ((1,-.550824746,.794274330),(.45,.199141548,.028),2.964631246),
        ((1,.269560121,.504106237),(.45,.147721093,.088195277),2.807718872),
        ((1,-.269245659,.141566834),(.45,.209370810,.094004389),2.860336352),
        ((1,-.283635361,.251493555),(.45,.088308525,.043593775),2.853758608),
        ((1,-.385438452,-.821473842),(.45,.166747519,.073437946),2.765683605),
        ((1,.872932252,.666700445),(.45,.133692511,.096560372),2.554337637),
        ((1,-.976183741,.578419083),(.45,.083339991,.028398269),2.928120940),
        ((1,-.321422778,.361466861),(.45,.068045349,.037678408),2.836376639),
    ]
    # Actual R07 stills preserve smooth ovals despite fine edge grain. A low
    # frequency native 3D warp creates the source's larger vascular lobes;
    # the two upper regions stay separated by a narrow red interval.
    lobe_noise=node('ShaderNodeTexNoise','R08_VASCULAR_LOBE_WARP')
    lobe_noise.inputs['Scale'].default_value=8.5
    lobe_noise.inputs['Detail'].default_value=2.2
    lobe_noise.inputs['Roughness'].default_value=.65
    ls.new(rest,lobe_noise.inputs['Vector'])
    centered=node('ShaderNodeVectorMath','R08_VASCULAR_LOBE_CENTER');centered.operation='SUBTRACT';centered.inputs[1].default_value=(.5,.5,.5);ls.new(lobe_noise.outputs['Color'],centered.inputs[0])
    displacement=node('ShaderNodeVectorMath','R08_VASCULAR_LOBE_AMPLITUDE');displacement.operation='MULTIPLY';displacement.inputs[1].default_value=(.012,.07,.054);ls.new(centered.outputs[0],displacement.inputs[0])
    warped=node('ShaderNodeVectorMath','R08_VASCULAR_LOBED_POSITION');warped.operation='ADD';ls.new(rest,warped.inputs[0]);ls.new(displacement.outputs[0],warped.inputs[1])
    distance=None
    for i,(center,radii,angle) in enumerate(blobs):
        delta=node('ShaderNodeVectorMath','R06_VASCULAR_PATCH_%02d_CENTER'%i);delta.operation='SUBTRACT';delta.inputs[1].default_value=center;ls.new(warped.outputs[0],delta.inputs[0])
        rotate=node('ShaderNodeVectorRotate','R06_VASCULAR_PATCH_%02d_AXIS'%i);rotate.rotation_type='AXIS_ANGLE';rotate.inputs['Axis'].default_value=(1,0,0);rotate.inputs['Angle'].default_value=-angle;ls.new(delta.outputs[0],rotate.inputs['Vector'])
        relative=node('ShaderNodeVectorMath','R06_VASCULAR_PATCH_%02d_RADII'%i);relative.operation='DIVIDE';relative.inputs[1].default_value=radii;ls.new(rotate.outputs[0],relative.inputs[0])
        length=node('ShaderNodeVectorMath','R06_VASCULAR_PATCH_%02d_DISTANCE'%i);length.operation='LENGTH';ls.new(relative.outputs[0],length.inputs[0])
        distance=length.outputs['Value'] if distance is None else math_node('MINIMUM',distance,length.outputs['Value'])
    edge_noise=node('ShaderNodeTexNoise','R06_VASCULAR_PATCH_EDGE_VARIATION');edge_noise.inputs['Scale'].default_value=38.;edge_noise.inputs['Detail'].default_value=2.8;edge_noise.inputs['Roughness'].default_value=.67;ls.new(rest,edge_noise.inputs['Vector'])
    perturbed=math_node('ADD',distance,math_node('MULTIPLY',math_node('SUBTRACT',edge_noise.outputs['Fac'],.5),.70))
    patches=ramp(perturbed,[(.80,1.),(1.04,0.)],'R06_VASCULAR_PATCH_SOFT_EDGES')
    patch_grain=node('ShaderNodeTexNoise','R07_VASCULAR_TRANSLUCENCY');patch_grain.inputs['Scale'].default_value=76.;patch_grain.inputs['Detail'].default_value=2.;patch_grain.inputs['Roughness'].default_value=.62;ls.new(rest,patch_grain.inputs['Vector'])
    patch_alpha=math_node('ADD',.55,math_node('MULTIPLY',patch_grain.outputs['Fac'],.45))
    ls.new(math_node('MULTIPLY',math_node('MULTIPLY',patches,patch_alpha),ns['VASCULAR_FLECK_VISIBILITY'].outputs[0]),ns['PALE_VASCULAR_FLECKS'].inputs[0])

    # Source left face contains two long pale strands; its red front has no
    # angular radial sunburst. Keep the two strands in a shared 3D field.
    veins=[]
    for i,(origin,slope) in enumerate(((-.32,.12),(.52,.08))):
        line=math_node('ADD',origin,math_node('MULTIPLY',math_node('SUBTRACT',1.,pos.outputs['Z']),slope))
        d=math_node('ABSOLUTE',math_node('SUBTRACT',pos.outputs['X'],line))
        veins.append(ramp(d,[(.003,1.),(.015,0.)],'R06_LONGITUDINAL_STRAND_%d'%i))
    vein=math_node('MAXIMUM',veins[0],veins[1]);vein=math_node('MULTIPLY',vein,math_node('MULTIPLY',left,pith))
    vein=math_node('MULTIPLY',vein,.75)
    ls.new(vein,ns['THIN_RADIAL_VASCULAR_RAYS'].inputs[0])

    # The original upper cut is pale and glossy. This is a finite native
    # source-Z region; the newly exposed cut9 top is red/cellular as observed.
    upper=ramp(pos.outputs['Z'],[(.94,0.),(.985,1.)],'R06_ORIGINAL_UPPER_PITH_REGION')
    dx=math_node('DIVIDE',math_node('SUBTRACT',pos.outputs['X'],1.),2.5)
    dy=math_node('DIVIDE',math_node('ADD',pos.outputs['Y'],1.),.9)
    d2=math_node('ADD',math_node('MULTIPLY',dx,dx),math_node('MULTIPLY',dy,dy))
    corner=ramp(d2,[(0.,.18),(.85,1.)],'R06_UPPER_PINK_CORNER')
    pale=math_node('MULTIPLY',math_node('MULTIPLY',top,upper),math_node('MULTIPLY',pith,corner))
    upper_mix=node('ShaderNodeMixRGB','R06_PALE_ORIGINAL_UPPER_CUT');ls.new(pale,upper_mix.inputs[0]);ls.new(ns['CREAM_PITH_INSIDE_CUT_FACE'].outputs[0],upper_mix.inputs[1]);upper_mix.inputs[2].default_value=(.92,.79,.68,1)
    ls.new(upper_mix.outputs[0],ns['VISIBLE_CELL_BOUNDARIES'].inputs[1])
    # Keep the source's saturated white glint, but give its surrounding wet
    # flesh small roughness variation. The measured red-front median already
    # agrees within5RGB levels; do not recolor the whole substrate.
    wet=node('ShaderNodeTexNoise','R07_WET_CAP_ROUGHNESS');wet.inputs['Scale'].default_value=32.;wet.inputs['Detail'].default_value=2.;wet.inputs['Roughness'].default_value=.6;ls.new(rest,wet.inputs['Vector'])
    surface=ns['FLESH_SURFACE'];old_rough=surface.inputs['Roughness'].links[0].from_socket
    wet_rough=math_node('ADD',.19,math_node('MULTIPLY',wet.outputs['Fac'],.12))
    rough=math_node('ADD',math_node('MULTIPLY',old_rough,math_node('SUBTRACT',1.,pith)),math_node('MULTIPLY',wet_rough,pith))
    ls.new(rough,surface.inputs['Roughness']);ls.new(math_node('SUBTRACT',.23,math_node('MULTIPLY',.04,pith)),surface.inputs['Coat Roughness'])
    # Source white caps show broad wet microrelief, not only fine color grain.
    # This normal layer is restricted to the original upper pith plane and
    # disappears with that region; all microscopic material normals stay intact.
    cap_noise=node('ShaderNodeTexNoise','R08_UPPER_CAP_MICRORELIEF')
    cap_noise.inputs['Scale'].default_value=18.;cap_noise.inputs['Detail'].default_value=2.3;cap_noise.inputs['Roughness'].default_value=.6;ls.new(rest,cap_noise.inputs['Vector'])
    old_normal=surface.inputs['Normal'].links[0].from_socket
    cap_bump=node('ShaderNodeBump','R08_UPPER_CAP_WET_RELIEF')
    cap_bump.inputs['Distance'].default_value=.010
    ls.new(math_node('MULTIPLY',.20,math_node('MULTIPLY',math_node('MULTIPLY',top,upper),pith)),cap_bump.inputs['Strength'])
    ls.new(cap_noise.outputs['Fac'],cap_bump.inputs['Height']);ls.new(old_normal,cap_bump.inputs['Normal']);ls.new(cap_bump.outputs['Normal'],surface.inputs['Normal'])
    material['R08_CAP_EVIDENCE']='R07 S180/S195/S240: strong early white cell network, smooth oval vascular marks, missing coarse wet top relief'
    material['R07_SOURCE185_CALIBRATION']='ragged/translucent vascular flecks, pink near-edge cap strip, lighter longitudinal face; base red unchanged'
    material['R06_JUICE_CAP_CALIBRATED']=True
    material['R06_JUICE_REFERENCE']='Source195 native cap field; finite upper plane, longitudinal pith, nine vascular lobes, two strands.'

def prepare_juice_cap(mesh, material, planes):
    if not mesh.vertices:return
    calibrate_juice_material(material)
    # Reference box after the source's fifth cut, before the grazing sixth
    # cut. This stable field survives all later bmesh caps and old fragments.
    # S2 retains positive X and S5 retains negative X. Their ordered interval
    # keeps the visible S5 cap at normalized X=+1 in the stable tissue field.
    low=Vector((min(planes[1],planes[4]),planes[0],-1.0034684837))
    high=Vector((max(planes[1],planes[4]),planes[3],planes[2]))
    middle=(low+high)*.5;extent=high-low
    # Source180's tip meets its top plane; source240 retains a raised curved
    # lower-right edge. Remap the authored fruit's existing skin/seed vertices
    # into that measured parabolic segment, keeping top and cut planes flat.
    # The original strawberry_rest_position and seed_halo remain untouched.
    for vertex in mesh.vertices:
        x,y,z=vertex.co
        if z>=high.z:continue
        c=max(-1.,min(1.,(.10-y)/1.30));radius=1.04*math.sqrt(max(0.,1-c*c))*(.93+.25*c)
        natural_floor=-math.sqrt(max(.0001,radius*radius-x*x))
        if natural_floor>=high.z-.0001:continue
        u=max(0.,min(.999,(y-low.y)/extent.y))
        measured_floor=low.z+extent.z*_juice_floor(u)
        relative=max(0.,min(1.03,(high.z-z)/(high.z-natural_floor)))
        vertex.co.z=high.z-relative*(high.z-measured_floor)

    names=('source_object','source_generated','cell_material_position')
    for name in names:
        if not mesh.attributes.get(name):mesh.attributes.new(name,'FLOAT_VECTOR','POINT')
    values={name:[] for name in names}
    for vertex in mesh.vertices:
        generated=Vector(tuple((vertex.co[i]-low[i])/max(extent[i],1e-8) for i in range(3)))
        values['source_generated'].extend(generated)
        values['source_object'].extend(generated*2-Vector((1,1,1)))
        values['cell_material_position'].extend(Vector((0,-3,0))+generated*4)
    for name in names:mesh.attributes[name].data.foreach_set('vector',values[name])
    while len(mesh.materials)<2:mesh.materials.append(material)
    mesh.materials[1]=material
