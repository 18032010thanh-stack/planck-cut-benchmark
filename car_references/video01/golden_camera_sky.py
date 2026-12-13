"""Camera-visible lookout sky, independent from the retained physical lighting.

R05's22-percent unbounded Nishita/HDR colour mixture made the antisolar S04/S06
sky near white. The real native low SUN and non-camera Nishita illumination
are retained. This replaces only that visible colour branch with a calibrated
altitude field, the same licensed cloud texture and a directional solar halo.
"""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector


def refine_golden_camera_sky(world,camera_background,assets):
    n,l=world.node_tree.nodes,world.node_tree.links
    coords=n.new('ShaderNodeTexCoord');coords.name='Lookout camera sky direction'
    sep=n.new('ShaderNodeSeparateXYZ');l.new(coords.outputs['Generated'],sep.inputs[0])
    base=n.new('ShaderNodeValToRGB');base.name='Observed antisolar blue sky and low horizon'
    ramp=base.color_ramp
    for element in list(ramp.elements)[1:]:ramp.elements.remove(element)
    values=[(0.,(.55,.52,.43,1)),(.075,(.28,.38,.46,1)),
            (.20,(.18,.31,.44,1)),(.48,(.16,.29,.43,1)),(1.,(.12,.24,.39,1))]
    ramp.elements[0].position=values[0][0];ramp.elements[0].color=values[0][1]
    for position,color in values[1:]:ramp.elements.new(position).color=color
    l.new(sep.outputs['Z'],base.inputs[0])
    env=n.new('ShaderNodeTexEnvironment');env.image=bpy.data.images.load(str(assets/'sky/kloofendal_48d_partly_cloudy_puresky_2k.hdr'),check_existing=True)
    mapping=n.new('ShaderNodeMapping');mapping.inputs['Rotation'].default_value.z=1.25
    l.new(coords.outputs['Generated'],mapping.inputs['Vector']);l.new(mapping.outputs['Vector'],env.inputs['Vector'])
    cap=n.new('ShaderNodeVectorMath');cap.operation='MINIMUM';cap.inputs[1].default_value=(1.2,1.2,1.2)
    l.new(env.outputs['Color'],cap.inputs[0])
    bw=n.new('ShaderNodeRGBToBW');l.new(cap.outputs[0],bw.inputs['Color'])
    cloud=n.new('ShaderNodeMapRange');cloud.clamp=True
    cloud.inputs['From Min'].default_value=.32;cloud.inputs['From Max'].default_value=.95
    cloud.inputs['To Min'].default_value=0.;cloud.inputs['To Max'].default_value=.42
    l.new(bw.outputs[0],cloud.inputs['Value'])
    mix=n.new('ShaderNodeMixRGB');mix.inputs[2].default_value=(.70,.67,.57,1)
    l.new(cloud.outputs['Result'],mix.inputs[0]);l.new(base.outputs['Color'],mix.inputs[1])
    sun=Vector((-449,600,92)).normalized()
    dot=n.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=sun
    l.new(coords.outputs['Generated'],dot.inputs[0])
    clamp=n.new('ShaderNodeMath');clamp.operation='MAXIMUM';clamp.inputs[1].default_value=0
    l.new(dot.outputs['Value'],clamp.inputs[0])
    halo=n.new('ShaderNodeMath');halo.operation='POWER';halo.inputs[1].default_value=48
    l.new(clamp.outputs[0],halo.inputs[0])
    glow=n.new('ShaderNodeMixRGB');glow.blend_type='ADD';glow.inputs[2].default_value=(7.0,3.0,.80,1)
    l.new(halo.outputs[0],glow.inputs[0]);l.new(mix.outputs[0],glow.inputs[1])
    l.new(glow.outputs[0],camera_background.inputs['Color']);camera_background.inputs['Strength'].default_value=.85
    proof={'schema':'GOLDEN_CAMERA_SKY_R06B','module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'camera_branch_only':True,'physical_sky_lights_car_exposure_unchanged':True,
        'reference_frames':[0,52,82,101,114,137],'same_actual_low_sun_vector':list(sun),
        'cloud_source_sha256':'5244534e9cf5b606f2ff513aa00ddb161b0a4826ffd88a0d3bd03ac29247d198',
        'removed_from_camera_branch':'unbounded photographic high-sun radiance and raw Nishita colour scale',
        'reference_pixels_used':False,'status':'CANDIDATE_PENDING_NATIVE_ANTISOLAR_AND_SUNWARD_VIEWS'}
    bpy.context.scene['golden_camera_sky_diagnostics_json']=json.dumps(proof,sort_keys=True)
    return proof
