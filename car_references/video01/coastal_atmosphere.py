"""Source-timed native coastal sun and dusk, S16 only.

The measured visible solar centres constrain one world-space trajectory.
Atmospheric colour/ambient strengths are candidates to verify in actual renders.
Licensed HDR cloud texture is the only image input; no reference pixels enter
this scene. The camera, car, palms and physical ground are not changed here.
"""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

SOLAR_OBSERVATIONS=[(300,480.,572.),(309,570.,700.),(316,636.,791.)]


def solar_state(progress):
    frame=293+39*progress
    # Fit over the visible interval, then continue the same path behind the
    # car and horizon. The partly hidden later sun is not a measured centre.
    t=frame-309
    pixel=(569.3+9.76*t,697.7+13.72*t)
    cam=Vector((.2,5.5,.8));forward=(Vector((-.05,0,.845))-cam).normalized()
    right=forward.cross(Vector((0,0,1))).normalized();up=right.cross(forward)
    focal=1920*43/36
    ray=forward+right*((pixel[0]-540)/focal)+up*((960-pixel[1])/focal)
    position=cam+ray*620
    horizontal=math.hypot(position.x,position.y)
    return {'frame':frame,'solar_pixel_candidate':pixel,'position':position,
            'elevation':math.atan2(position.z,horizontal),
            'azimuth':math.atan2(position.y,position.x)}


def _ramp(nodes,values):
    node=nodes.new('ShaderNodeValToRGB');r=node.color_ramp
    for element in list(r.elements)[1:]:r.elements.remove(element)
    r.elements[0].position=values[0][0];r.elements[0].color=(*values[0][1],1)
    for position,color in values[1:]:r.elements.new(position).color=(*color,1)
    return node


def setup_coastal_atmosphere(common,progress):
    progress=max(0,min(1,float(progress)));state=solar_state(progress)
    world=bpy.data.worlds.new('S16 coherent coastal time lapse');world.use_nodes=True
    bpy.context.scene.world=world;n=world.node_tree.nodes;l=world.node_tree.links;n.clear()
    output=n.new('ShaderNodeOutputWorld');coords=n.new('ShaderNodeTexCoord')
    split=n.new('ShaderNodeSeparateXYZ');l.new(coords.outputs['Generated'],split.inputs[0])
    # Source-visible yellow -> orange/purple progression. Cloud shape comes
    # from the verified photograph; the directional grades are native nodes.
    warm=_ramp(n,[(0.,(2.5,1.55,.64)),(.12,(1.7,1.03,.36)),
                  (.40,(.78,.49,.18)),(1.,(.42,.29,.13))])
    dusk=_ramp(n,[(0.,(.34,.015,.15)),(.035,(1.7,.19,.009)),
                  (.14,(.65,.28,.19)),(.30,(.24,.25,.44)),(1.,(.10,.15,.32))])
    l.new(split.outputs['Z'],warm.inputs[0]);l.new(split.outputs['Z'],dusk.inputs[0])
    mixing=n.new('ShaderNodeMixRGB');mixing.inputs[0].default_value=max(0,min(1,(progress-.55)/.37))
    l.new(warm.outputs[0],mixing.inputs[1]);l.new(dusk.outputs[0],mixing.inputs[2])
    hdr=common.ASSETS/'sky/kloofendal_48d_partly_cloudy_puresky_2k.hdr'
    env=n.new('ShaderNodeTexEnvironment');env.image=bpy.data.images.load(str(hdr),check_existing=True)
    mapping=n.new('ShaderNodeMapping');mapping.inputs['Rotation'].default_value.z=1.25+.08*progress
    l.new(coords.outputs['Generated'],mapping.inputs['Vector']);l.new(mapping.outputs['Vector'],env.inputs['Vector'])
    cap=n.new('ShaderNodeVectorMath');cap.operation='MINIMUM';cap.inputs[1].default_value=(1.2,1.2,1.2)
    l.new(env.outputs['Color'],cap.inputs[0])
    bw=n.new('ShaderNodeRGBToBW');l.new(cap.outputs[0],bw.inputs['Color'])
    # Keep actual clouds bright, rather than multiplying every cloud by dark
    # brown. This does not manufacture a reference-shaped cloud mask.
    clouds=n.new('ShaderNodeMapRange');clouds.clamp=True
    clouds.inputs['From Min'].default_value=.15;clouds.inputs['From Max'].default_value=.85
    clouds.inputs['To Min'].default_value=0;clouds.inputs['To Max'].default_value=.55
    l.new(bw.outputs[0],clouds.inputs['Value'])
    cloud_color=n.new('ShaderNodeMixRGB');cloud_color.inputs[2].default_value=(2.8,2.25,1.55,1)
    l.new(clouds.outputs['Result'],cloud_color.inputs[0]);l.new(mixing.outputs[0],cloud_color.inputs[1])
    if progress>.55:
        k=min(1,(progress-.55)/.37)
        cloud_color.inputs[2].default_value=(2.8*(1-k)+.37*k,2.25*(1-k)+.35*k,1.55*(1-k)+.48*k,1)
    camera_bg=n.new('ShaderNodeBackground');camera_bg.name='S16 camera sky'
    camera_bg.inputs['Strength'].default_value=.72;l.new(cloud_color.outputs[0],camera_bg.inputs['Color'])
    # The physical atmosphere and SUN share the actual solar vector. Previous
    # R05 Nishita azimuth was unrelated, and its -4deg sky went nearly black.
    sky=n.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_disc=False
    sky.sun_elevation=max(math.radians(-4),state['elevation']);sky.sun_rotation=state['azimuth']
    sky.air_density=1.3;sky.dust_density=2.4;sky.altitude=50
    illumination=n.new('ShaderNodeMixRGB')
    night_mix=max(0,min(1,(progress-.65)/.25));illumination.inputs[0].default_value=night_mix
    l.new(sky.outputs['Color'],illumination.inputs[1]);illumination.inputs[2].default_value=(.24,.28,.42,1)
    ambient=n.new('ShaderNodeBackground');ambient.name='S16 sky illumination'
    ambient.inputs['Strength'].default_value=.30+.30*night_mix;l.new(illumination.outputs[0],ambient.inputs['Color'])
    path=n.new('ShaderNodeLightPath');choose=n.new('ShaderNodeMixShader')
    l.new(path.outputs['Is Camera Ray'],choose.inputs[0]);l.new(ambient.outputs[0],choose.inputs[1]);l.new(camera_bg.outputs[0],choose.inputs[2]);l.new(choose.outputs[0],output.inputs['Surface'])
    sun=bpy.data.lights.new('S16 timed directional sunlight','SUN')
    sun.energy=2.1*(1-max(0,min(1,(progress-.25)/.65)))**1.25 if state['elevation']>0 else 0
    sun.color=(1,.67-.24*progress,.28-.13*progress);sun.angle=math.radians(1.1)
    obj=bpy.data.objects.new(sun.name,sun);bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler=(-state['position']).to_track_quat('-Z','Y').to_euler()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=5.2,location=state['position'])
    disc=bpy.context.object;disc.name='S16 single observed moving solar disc';disc.visible_shadow=False
    disc.data.materials.append(common.mat('S16 warm solar emission',(1,.74,.38),1,emission=60))
    proof={'schema':'S16_COHERENT_SUN_R06','module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'measured_centres_native_px':SOLAR_OBSERVATIONS,'fitted_native_pixel':state['solar_pixel_candidate'],
        'world_solar_position':list(state['position']),'elevation_degrees':math.degrees(state['elevation']),
        'azimuth_degrees':math.degrees(state['azimuth']),'sun_strength':sun.energy,
        'dusk_ambient_mix':night_mix,'single_sun_disk':True,'camera_and_car_unchanged':True,
        'reference_pixels_used':False,'status':'CANDIDATE_PENDING_F300_F309_F329_AND_CONTINUOUS_QA'}
    bpy.context.scene['coastal_atmosphere_diagnostics_json']=json.dumps(proof,sort_keys=True)
    return world
