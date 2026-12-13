"""Native brushed steel and screen-scale controls fitted to source blade edges.

The cutter remains in its slicing plane. Width, travel and small in-plane
angles are measured from S60, S900 and W150; these are not raster textures.
"""
import bpy
from mathutils import Matrix
from common import cube,mat
from steel_knife_controller import blade_profile


def build_knife():
    material=mat('BRUSHED_STEEL_KNIFE',(.55,.58,.61,1),.34,.86)
    ns=material.node_tree.nodes;ls=material.node_tree.links;p=ns.get('Principled BSDF')
    tc=ns.new('ShaderNodeTexCoord');mapping=ns.new('ShaderNodeVectorMath')
    mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(.65,60,130)
    noise=ns.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=6
    noise.inputs['Detail'].default_value=2;noise.inputs['Roughness'].default_value=.55
    ls.new(tc.outputs['Generated'],mapping.inputs[0]);ls.new(mapping.outputs[0],noise.inputs[0])
    bump=ns.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.32
    bump.inputs['Distance'].default_value=.004
    ls.new(noise.outputs['Fac'],bump.inputs['Height']);ls.new(bump.outputs[0],p.inputs['Normal'])
    # Broad reflected ambient light remains visible in the vertical blade.
    # The two endpoints also make the brushed streaks resolvable at1080px.
    ambient=ns.new('ShaderNodeValToRGB');ambient.name='MEASURED_BRUSHED_AMBIENT'
    # Actual S60's unobscured steel is warmer and has more brushed contrast
    # than R07 (source high-pass sigma2.25/255 versus1.35/255). Compressing
    # the native noise ramp exposes its existing directional grain.
    ambient.color_ramp.elements[0].position=.22
    ambient.color_ramp.elements[0].color=(.08,.055,.035,1)
    ambient.color_ramp.elements[1].position=.78
    ambient.color_ramp.elements[1].color=(.28,.205,.145,1)
    ls.new(noise.outputs['Fac'],ambient.inputs[0]);ls.new(ambient.outputs[0],p.inputs['Emission Color'])
    light_path=ns.new('ShaderNodeLightPath')
    strength=ns.new('ShaderNodeValue');strength.name='BRUSHED_AMBIENT_STRENGTH';strength.outputs[0].default_value=1
    camera_only=ns.new('ShaderNodeMath');camera_only.operation='MULTIPLY'
    ls.new(light_path.outputs['Is Camera Ray'],camera_only.inputs[0]);ls.new(strength.outputs[0],camera_only.inputs[1])
    ls.new(camera_only.outputs[0],p.inputs['Emission Strength'])
    blade=blade_profile('STEEL_CUTTING_BLADE',material)
    # Reference microscopic heel exposes distinct horizontal dark-steel bands.
    # An editable material on real side polygons, not a painted screen strip.
    heel=mat('MICROSCOPIC_HEEL_BRUSHED_STEEL',(.035,.052,.065,1),.48,.72)
    hn=heel.node_tree.nodes;hl=heel.node_tree.links;hp=hn.get('Principled BSDF')
    ht=hn.new('ShaderNodeTexCoord');sep=hn.new('ShaderNodeSeparateXYZ')
    hl.new(ht.outputs['Generated'],sep.inputs[0])
    frequency=hn.new('ShaderNodeMath');frequency.operation='MULTIPLY'
    frequency.inputs[1].default_value=113.097335529
    hl.new(sep.outputs['Y'],frequency.inputs[0])
    wave=hn.new('ShaderNodeMath');wave.operation='SINE';hl.new(frequency.outputs[0],wave.inputs[0])
    remap=hn.new('ShaderNodeMath');remap.operation='MULTIPLY_ADD'
    remap.inputs[1].default_value=.5;remap.inputs[2].default_value=.5
    hl.new(wave.outputs[0],remap.inputs[0])
    bands=hn.new('ShaderNodeValToRGB')
    bands.color_ramp.elements[0].color=(.014,.023,.030,1)
    bands.color_ramp.elements[1].color=(.063,.085,.103,1)
    hl.new(remap.outputs[0],bands.inputs[0]);hl.new(bands.outputs[0],hp.inputs['Base Color'])
    hl.new(bands.outputs[0],hp.inputs['Emission Color']);hp.inputs['Emission Strength'].default_value=.15
    blade.data.materials.append(heel)
    return blade


def fit_blade_screen_scale(cutter,camera,cut_axis,sweep):
    """Keep the observed broad blade at changing camera distances."""
    view=camera.rotation_euler.to_matrix().transposed()@(cutter.location-camera.location)
    depth=-view.z*85/camera.data.lens
    if cut_axis==2:
        width=.6827633262*depth/(5.7942667748*85/86.1124191284)
        shift=.4149725134*width/.6827633262;roll=-.02233589513
        ambient=.35
    else:
        width=.7518406085+.16242772*(depth-5.6604215441)
        shift=-.0948394791+.06875142*(depth-5.6604215441)
        roll=.0061452265-.00448858*(depth-5.6604215441)
        ambient=1.0
    width=max(.40,min(1.50,width));roll=max(-.04,min(.04,roll))
    cutter.scale.y=width/.88
    cutter.location+=sweep*((width-.88)*.5+shift)
    cutter.rotation_euler=(cutter.rotation_euler.to_matrix()@Matrix.Rotation(roll,3,'Z')).to_euler()
    cutter.data.materials[0].node_tree.nodes['BRUSHED_AMBIENT_STRENGTH'].outputs[0].default_value=ambient
    cutter['measured_width']=width;cutter['measured_sweep_offset']=shift

