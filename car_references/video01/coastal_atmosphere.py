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
# Independent licensed Belfast HDR's broad clear-light field. Dividing its
# luminance by these sparse altitude levels retains wisps that a saturation
# mask almost erased. This is a scalar texture statistic, not source footage.
LATE_CLOUD_LUMA_BASE=[
    (0.,2.5258674),(.00812505,2.5258674),(.05574276,3.3431631),
    (.11155435,1.3559544),(.17884215,1.0804583),(.24378499,1.0736905),
    (.30567714,1.0956546),(.34976925,1.1811778),(.39168912,1.2790948),
    (1.,1.2790948)]


def sky_glare_radiance_bound():
    """Pure conservative bound, valid at every S16 frame and sky direction.

    The time and altitude interpolants are convex, the cloud maps are clamped
    to [0,1], and their radiance multiplier is at most 1.27 + .08 = 1.35.
    Blender4.3.2 Fog Glow thresholds HSV Value (the largest RGB component).
    Inverting the final display palette and then adding glare to that whole
    bright sky double-counted its already observed broad glow in R12F.
    """
    from .coastal_palette import COASTAL_PALETTES
    values=[float(channel) for palette in COASTAL_PALETTES.values()
            for _,color in palette for channel in color]
    if not values or any(not math.isfinite(value) or value<0 for value in values):
        raise RuntimeError('S16 glare bound requires finite nonnegative palette RGB')
    cloud_multiplier_upper=1.35
    sky_value_upper=max(values)*cloud_multiplier_upper
    # Round upward in increments of .5 scene-linear units, leaving at least
    # .1 headroom for interpolation/float conversion. Current value10.
    threshold=math.ceil((sky_value_upper+.1)*2.)/2.
    return {'palette_component_upper':max(values),
            'cloud_multiplier_upper':cloud_multiplier_upper,
            'camera_background_strength':1.,
            'camera_sky_value_upper':sky_value_upper,
            'threshold_candidate':threshold,
            'headroom_scene_linear':threshold-sky_value_upper,
            'bound_scope':'All palette keys, all convex time/altitude interpolants, all clamped cloud masks',
            'threshold_metric':'Blender4.3.2 HSV Value=max(R,G,B), not luminance',
            'palette_keys':sorted(COASTAL_PALETTES)}


def _isolate_s16_sky_glare(scene,frame,radiance_node):
    """Change only this rebuilt S16 scene's Fog Glow threshold."""
    if not 293.<=float(frame)<=332.:
        raise RuntimeError('S16 sky glare isolation called outside F293--332')
    bound=sky_glare_radiance_bound()
    if (not radiance_node.clamp or
            float(radiance_node.inputs['To Max'].default_value)>
            bound['cloud_multiplier_upper']+1e-6):
        raise RuntimeError('S16 camera cloud multiplier exceeds the audited glare bound')
    nodes=[node for node in scene.node_tree.nodes
           if node.bl_idname=='CompositorNodeGlare' and node.glare_type=='FOG_GLOW']
    if len(nodes)!=1:
        raise RuntimeError('S16 requires one inherited Fog Glow node for bounded isolation')
    node=nodes[0]
    protected={key:getattr(node,key) for key in ('glare_type','quality','size','mix')}
    before=float(node.threshold)
    node.threshold=bound['threshold_candidate']
    if protected!={key:getattr(node,key) for key in protected}:
        raise RuntimeError('S16 glare isolation changed a protected compositor setting')
    return {'schema':'V01_S16_DISPLAY_PALETTE_GLARE_ISOLATION_R12',
            'applied':True,'frame_zero_based':float(frame),'frame_scope':[293,332],
            'node_name':node.name,'threshold_before':before,
            'threshold_after':float(node.threshold),'protected_node_settings':protected,
            'radiance_bound':bound,'scene_local_only':True,
            'common_defaults_changed':False,'palette_or_cloud_texture_changed':False,
            'solar_emission_strength_preserved':60.,
            'basis':'R12F native low-sky ROI matches palette plus Blender4.3.2 additive Fog Glow',
            'status':'CANDIDATE_PENDING_NATIVE_F300_F309_AND_PROTECTED_F329'}


def solar_state(progress):
    frame=293+39*progress
    # Fit over the visible interval, then continue the same path behind the
    # car and horizon. The partly hidden later sun is not a measured centre.
    t=frame-309
    pixel=(569.3+9.76*t,697.7+13.72*t)
    from .beach_camera_refinement import camera_basis,pixel_ray
    basis=camera_basis(frame);cam=Vector(basis['origin'])
    ray=Vector(pixel_ray(pixel,frame));direction=ray.normalized()
    position=cam+ray*620
    return {'frame':frame,'solar_pixel_candidate':pixel,'position':position,
            'source_direction':direction,'elevation':math.asin(direction.z),
            'azimuth':math.atan2(direction.y,direction.x)}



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
    # Sparse colour parameters use the exact pinned AgX display transform.
    # Cloud detail modulates radiance instead of mixing a neutral bright
    # colour into the whole low sky, which erased the orange/magenta bands.
    from .coastal_palette import palette_for_frame
    from .cloud_structure_refinement import remap_palette_altitudes,build_late_cloud_image,LATE_IMAGE_NAME
    native_palette=remap_palette_altitudes(palette_for_frame(state['frame']))
    altitude=_ramp(n,native_palette)
    l.new(split.outputs['Z'],altitude.inputs[0])
    cloud_masks=[]
    late_image,late_proof=build_late_cloud_image(common.ASSETS)
    for filename,rotation in [
        ('cloud_layers_2k.hdr',2.10+.12*progress),
        ('belfast_detail',1.25+.10*progress)]:
        env=n.new('ShaderNodeTexEnvironment')
        env.image=(late_image if filename=='belfast_detail' else
                   bpy.data.images.load(str(common.ASSETS/'sky'/filename),check_existing=True))
        mapping=n.new('ShaderNodeMapping');mapping.inputs['Rotation'].default_value.z=rotation
        l.new(coords.outputs['Generated'],mapping.inputs['Vector'])
        l.new(mapping.outputs['Vector'],env.inputs['Vector'])
        mask=n.new('ShaderNodeMapRange');mask.clamp=True
        if filename=='belfast_detail':
            gray=n.new('ShaderNodeRGBToBW');l.new(env.outputs['Color'],gray.inputs[0])
            l.new(gray.outputs[0],mask.inputs['Value'])
        else:
            hsv=n.new('ShaderNodeSeparateColor');hsv.mode='HSV'
            l.new(env.outputs['Color'],hsv.inputs[0])
            mask.inputs['From Min'].default_value=.22
            mask.inputs['From Max'].default_value=.57
            mask.inputs['To Min'].default_value=1
            mask.inputs['To Max'].default_value=0
            l.new(hsv.outputs[1],mask.inputs['Value'])
        horizon=n.new('ShaderNodeMapRange');horizon.clamp=True
        horizon.inputs['From Min'].default_value=.10
        horizon.inputs['From Max'].default_value=.20
        l.new(split.outputs['Z'],horizon.inputs['Value'])
        # CloudLayers has photographed land near its horizon; it is never
        # used as scene scenery. Fade to neutral sky before that angular band.
        safe=n.new('ShaderNodeMixRGB');safe.inputs[1].default_value=(.5,.5,.5,1)
        l.new(horizon.outputs['Result'],safe.inputs[0]);l.new(mask.outputs['Result'],safe.inputs[2])
        cloud_masks.append(safe)
    cloud_mix=n.new('ShaderNodeMixRGB')
    dusk_mix=max(0,min(1,(progress-.55)/.30))
    cloud_mix.inputs[0].default_value=dusk_mix
    l.new(cloud_masks[0].outputs['Color'],cloud_mix.inputs[1])
    l.new(cloud_masks[1].outputs['Color'],cloud_mix.inputs[2])
    cloud_value=n.new('ShaderNodeRGBToBW');l.new(cloud_mix.outputs[0],cloud_value.inputs[0])
    radiance=n.new('ShaderNodeMapRange');radiance.clamp=True
    radiance.inputs['To Min'].default_value=.67-.02*dusk_mix
    radiance.inputs['To Max'].default_value=1.27+.08*dusk_mix
    l.new(cloud_value.outputs[0],radiance.inputs['Value'])
    shaped=n.new('ShaderNodeMixRGB');shaped.blend_type='MULTIPLY'
    shaped.inputs[0].default_value=1
    l.new(altitude.outputs[0],shaped.inputs[1]);l.new(radiance.outputs['Result'],shaped.inputs[2])
    camera_bg=n.new('ShaderNodeBackground');camera_bg.name='S16 camera sky'
    camera_bg.inputs['Strength'].default_value=1
    l.new(shaped.outputs[0],camera_bg.inputs['Color'])
    # The physical atmosphere and SUN share the actual solar vector. Previous
    # R05 Nishita azimuth was unrelated, and its -4deg sky went nearly black.
    sky=n.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_disc=False
    sky.sun_elevation=max(math.radians(-4),state['elevation']);sky.sun_rotation=(math.pi/2-state['azimuth'])%math.tau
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
    obj.rotation_euler=(-state['source_direction']).to_track_quat('-Z','Y').to_euler()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=5.2,location=state['position'])
    disc=bpy.context.object;disc.name='S16 single observed moving solar disc';disc.visible_shadow=False
    disc.data.materials.append(common.mat('S16 warm solar emission',(1,.74,.38),1,emission=60))
    glare_proof=_isolate_s16_sky_glare(bpy.context.scene,state['frame'],radiance)
    proof={'schema':'S16_COHERENT_SUN_SPARSE_COLOR_R12F','module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'measured_centres_native_px':SOLAR_OBSERVATIONS,'fitted_native_pixel':state['solar_pixel_candidate'],
        'world_solar_position':list(state['position']),'elevation_degrees':math.degrees(state['elevation']),
        'azimuth_degrees':math.degrees(state['azimuth']),'sun_strength':sun.energy,
        'dusk_ambient_mix':night_mix,'single_sun_disk':True,'car_unchanged':True,'camera_basis':'beach_camera_refinement R12 rigid camera',
        'reference_pixels_used':False,'reference_textures_used':False,
        'palette_source':'Sparse observed RGB, numeric Blender4.3.2 AgX inversion',
        'palette_keys':[300,309,316,324,329],
        'cloud_mask':'Early licensed CloudLayers HSV; late licensed Belfast local log-luminance detail',
        'cloud_detail_provenance':late_proof,
        'expected_native_generated_images':[LATE_IMAGE_NAME],
        'palette_RGB_values_preserved':True,
        'palette_altitudes_remapped_for_fixed_new_lens_and_pitch':native_palette,
        'nishita_RNA_rotation_radians':sky.sun_rotation,
        'source_direction':list(state['source_direction']),
        'glare_isolation':glare_proof,
        'late_cloud_failure_addressed':'Latitude-only division retained broad photographed illumination; new local detail candidate requires native QA',
        'late_cloud_asset':'Belfast Sunset Pure Sky / CC0',
        'previous_failure_removed':'neutral HDR-brightness cloud mix washing out dusk chroma',
        'status':'CANDIDATE_PENDING_F300_F309_F329_AND_CONTINUOUS_QA'}
    bpy.context.scene['coastal_atmosphere_diagnostics_json']=json.dumps(proof,sort_keys=True)
    return world
