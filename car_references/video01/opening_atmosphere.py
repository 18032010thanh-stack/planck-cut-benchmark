"""S01 sunward atmosphere from sparse measured colours and native volume.

The cut has a strong offscreen-left sunset. The world sun that matches S05
projects far right in this separately reconstructed S01 camera, so this
explicit cut-scoped orientation replaces it. No reference pixels are placed
in materials. The smooth world-direction colour parameters are a numerical
fit, while actual clouds remain the independently licensed sky source.
"""
import hashlib
import json
import math
from pathlib import Path

CAMERA_RIGHT = (-0.016214084482568704, 0.9998685430917368, 0.0)
LOG_RGB_COEFFICIENTS = ((0.8794046491838491, 0.7648310499583707, 0.40528853206620996),
 (-6.6686407373804295, -5.854500358440218, -3.0960143785560192),
 (-5.009163608180322, -4.554612462258147, -3.339621060878753),
 (8.591739224068368, 9.73745879107887, 4.557548908338239))
SUN_POSITION = (-449.,-600.,92.)


def refine_opening_atmosphere(camera):
    import bpy
    from mathutils import Vector
    from . import common as C
    from .location_lookout_context import anchor_basis
    scene=bpy.context.scene;world=scene.world;n,l=world.node_tree.nodes,world.node_tree.links
    background=n.get('Background')
    if background is None or background.bl_idname!='ShaderNodeBackground':
        raise RuntimeError('Opening atmosphere requires the retained camera background')
    tc=n.new('ShaderNodeTexCoord');tc.name='S01 native fixed world sky direction'
    dot=n.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=CAMERA_RIGHT
    l.new(tc.outputs['Generated'],dot.inputs[0])
    sep=n.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Generated'],sep.inputs[0])
    cross=n.new('ShaderNodeMath');cross.operation='MULTIPLY';l.new(dot.outputs['Value'],cross.inputs[0]);l.new(sep.outputs['Z'],cross.inputs[1])
    constant=n.new('ShaderNodeRGB');constant.outputs[0].default_value=(*LOG_RGB_COEFFICIENTS[0],1)
    result=constant.outputs[0]
    for coef,socket in zip(LOG_RGB_COEFFICIENTS[1:],[dot.outputs['Value'],sep.outputs['Z'],cross.outputs[0]]):
        scaled=n.new('ShaderNodeVectorMath');scaled.operation='SCALE';scaled.inputs[0].default_value=coef
        l.new(socket,scaled.inputs['Scale'])
        add=n.new('ShaderNodeVectorMath');add.operation='ADD';l.new(result,add.inputs[0]);l.new(scaled.outputs[0],add.inputs[1]);result=add.outputs[0]
    separate=n.new('ShaderNodeSeparateXYZ');l.new(result,separate.inputs[0])
    combine=n.new('ShaderNodeCombineXYZ')
    for axis in ['X','Y','Z']:
        exp=n.new('ShaderNodeMath');exp.operation='EXPONENT';l.new(separate.outputs[axis],exp.inputs[0])
        bounded=n.new('ShaderNodeMath');bounded.operation='MINIMUM';bounded.inputs[1].default_value=32.
        l.new(exp.outputs[0],bounded.inputs[0]);l.new(bounded.outputs[0],combine.inputs[axis])
    env=n.new('ShaderNodeTexEnvironment');env.image=bpy.data.images.load(str(C.ASSETS/'sky/kloofendal_48d_partly_cloudy_puresky_2k.hdr'),check_existing=True)
    mapping=n.new('ShaderNodeMapping');mapping.inputs['Rotation'].default_value.z=1.25
    l.new(tc.outputs['Generated'],mapping.inputs['Vector']);l.new(mapping.outputs['Vector'],env.inputs['Vector'])
    gray=n.new('ShaderNodeRGBToBW');l.new(env.outputs['Color'],gray.inputs[0])
    cloud=n.new('ShaderNodeMapRange');cloud.clamp=True
    cloud.inputs['From Min'].default_value=.18;cloud.inputs['From Max'].default_value=1.2
    cloud.inputs['To Min'].default_value=.965;cloud.inputs['To Max'].default_value=1.035
    l.new(gray.outputs[0],cloud.inputs['Value'])
    shade=n.new('ShaderNodeVectorMath');shade.operation='SCALE';l.new(combine.outputs[0],shade.inputs[0]);l.new(cloud.outputs['Result'],shade.inputs['Scale'])
    l.new(shade.outputs[0],background.inputs['Color']);background.inputs['Strength'].default_value=1.
    sun=bpy.data.objects.get('Directional sunlight')
    if sun is None:raise RuntimeError('S01 requires the real native SUN')
    direction=Vector(SUN_POSITION).normalized();sun.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    for node in n:
        if node.bl_idname=='ShaderNodeTexSky' and node.sky_type=='NISHITA':
            node.sun_elevation=math.asin(direction.z);node.sun_rotation=math.atan2(direction.y,direction.x)
    disc=bpy.data.objects.get('Low warm sun disc')
    if disc is not None:disc.location=SUN_POSITION
    # Native scattering volume begins behind the near terrace. It restores
    # distance-dependent city haze without placing a flat colour overlay in
    # front of future people or using an old beauty image as a background.
    volume=bpy.data.materials.new('S01 native distant warm city haze');volume.use_nodes=True
    vn,vl=volume.node_tree.nodes,volume.node_tree.links;vn.clear()
    scatter=vn.new('ShaderNodeVolumeScatter');scatter.inputs['Color'].default_value=(.91,.79,.59,1)
    scatter.inputs['Density'].default_value=.00065;scatter.inputs['Anisotropy'].default_value=.30
    out=vn.new('ShaderNodeOutputMaterial');vl.new(scatter.outputs[0],out.inputs['Volume'])
    origin,right,_,_,forward=anchor_basis(1)
    mid=(25.+650.)/2
    centre=(origin[0]+forward[0]*mid,origin[1]+forward[1]*mid,110.)
    fog=C.box('S01 city depth haze',centre,(900.,625.,330.),volume,rotation=math.atan2(right[1],right[0]))
    fog.visible_shadow=False
    fog['scope']='Distant atmospheric scattering proxy; near-car SUN transmission remains controlled'
    proof={'schema':'S01_NATIVE_CUT_ATMOSPHERE_R06C','module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'status':'CANDIDATE_PENDING_GITHUB_F0','source_frames':[0,14],
        'sun_world':SUN_POSITION,'sun_energy_unchanged':sun.data.energy,
        'scope':'S01 only; other golden cuts retain their own verified or pending lighting',
        'directional_colour_basis':['1','right_dot','world_z','right_dot*world_z'],
        'colour_coefficient_count':12,'source_color_measurements':13,
        'reference_pixels_as_texture':False,'cloud_source':'Verified CC0 Kloofendal HDR',
        'haze_object':fog.name,'haze_density_per_m':.00065,'haze_start_distance_m':25.,
        'haze_shadow_visibility':False,'reason':'Keep inferred distant haze from adding an uncalibrated538m sunlight attenuation path through the near-car lighting',
        'camera_transform_and_car_geometry_changed':False,
        'observed':'Strong offscreen-left sunset and warm distance haze on the lower city',
        'inferred':'Cut-scoped solar azimuth, haze density and finite unseen medium boundary'}
    scene['opening_atmosphere_json']=json.dumps(proof,sort_keys=True)
    return proof
