"""S01 fixed-world sun/sky field consistent with its moving rigid camera.

The old field was fitted only at F0 and increased monotonically toward camera
left. After the approved camera turn, it extrapolated to white at F14 while
its physical sun remained offscreen left. The source glow crosses the image.
R12 uses a single measured solar direction and bounded angular/altitude field
fitted across F0/F7/F14. Sparse numbers are observations, never image textures.
The only cloud image remains the independently licensed, hash-locked HDR.
"""
import hashlib
import json
import math
from pathlib import Path

SOLAR_DIRECTION = (-.9576911437728988,-.2520985735847249,.1388307686916119)
SUN_DISTANCE = 750.
SUN_POSITION = tuple(v*SUN_DISTANCE for v in SOLAR_DIRECTION)
CLEAR_HORIZON = (.7640256934040471,.9391691049069378,.8041342784054611)
CLEAR_UPPER = (.12803240197034088,.14323289749447574,.3370410058113625)
HALO_COLOR = (8.57321483164208,5.317525993319655,2.479606412461869)
SOLAR_LOBE_EXPONENT = 66.87204059312016
HALO_ALTITUDE_FALLOFF = 4.595826173099961
CLEAR_ALTITUDE_RANGE = .4
HAZE_CITY_FLOOR_Z = -25.
HAZE_SCALE_HEIGHT_M = 50.
HAZE_FLOOR_DENSITY = .00065


def nishita_rotation(direction=SOLAR_DIRECTION):
    """Pinned Blender4.3.2 RNA angle, not mathematical source azimuth.

    Cycles simplifies RNA rotation to 2pi-angle, then evaluates the source
    with an extra pi/2 in kernel/svm/sky.h. Keep the physical SUN, visible
    halo and non-camera atmosphere on the same vector.
    """
    return (math.pi/2.-math.atan2(direction[1],direction[0]))%math.tau


def sky_radiance(direction):
    """Pure sparse-field diagnostic; excludes native cloud/haze/glare effects."""
    length=math.sqrt(sum(v*v for v in direction));ray=tuple(v/length for v in direction)
    z=max(0.,ray[2]);blend=max(0.,min(1.,z/CLEAR_ALTITUDE_RANGE))
    dot=max(0.,sum(a*b for a,b in zip(ray,SOLAR_DIRECTION)))
    glow=dot**SOLAR_LOBE_EXPONENT*math.exp(-HALO_ALTITUDE_FALLOFF*z)
    return tuple(low*(1.-blend)+high*blend+halo*glow
                 for low,high,halo in zip(CLEAR_HORIZON,CLEAR_UPPER,HALO_COLOR))


def haze_density_at_z(z):
    return HAZE_FLOOR_DENSITY*math.exp(-max(0.,z-HAZE_CITY_FLOOR_Z)/HAZE_SCALE_HEIGHT_M)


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
    # World Generated is ray_D in pinned Cycles. World Normal is -ray_D;
    # changing to Normal would invert the field rather than repair the sun.
    sep=n.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Generated'],sep.inputs[0])
    altitude=n.new('ShaderNodeMapRange');altitude.clamp=True
    altitude.inputs['From Min'].default_value=0.;altitude.inputs['From Max'].default_value=CLEAR_ALTITUDE_RANGE
    altitude.inputs['To Min'].default_value=0.;altitude.inputs['To Max'].default_value=1.
    l.new(sep.outputs['Z'],altitude.inputs['Value'])
    clear=n.new('ShaderNodeMixRGB');clear.name='S01 bounded clear atmosphere through the full camera turn'
    clear.inputs[1].default_value=(*CLEAR_HORIZON,1.);clear.inputs[2].default_value=(*CLEAR_UPPER,1.)
    l.new(altitude.outputs['Result'],clear.inputs[0])
    dot=n.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=SOLAR_DIRECTION
    l.new(tc.outputs['Generated'],dot.inputs[0])
    positive=n.new('ShaderNodeMath');positive.operation='MAXIMUM';positive.inputs[1].default_value=0.
    l.new(dot.outputs['Value'],positive.inputs[0])
    lobe=n.new('ShaderNodeMath');lobe.operation='POWER';lobe.inputs[1].default_value=SOLAR_LOBE_EXPONENT
    l.new(positive.outputs[0],lobe.inputs[0])
    z=n.new('ShaderNodeMath');z.operation='MAXIMUM';z.inputs[1].default_value=0.;l.new(sep.outputs['Z'],z.inputs[0])
    decay=n.new('ShaderNodeMath');decay.operation='MULTIPLY';decay.inputs[1].default_value=-HALO_ALTITUDE_FALLOFF
    l.new(z.outputs[0],decay.inputs[0])
    exponential=n.new('ShaderNodeMath');exponential.operation='EXPONENT';l.new(decay.outputs[0],exponential.inputs[0])
    halo=n.new('ShaderNodeMath');halo.operation='MULTIPLY';l.new(lobe.outputs[0],halo.inputs[0]);l.new(exponential.outputs[0],halo.inputs[1])
    glow=n.new('ShaderNodeMixRGB');glow.name='S01 single observed fixed solar halo';glow.blend_type='ADD'
    glow.inputs[2].default_value=(*HALO_COLOR,1.);l.new(halo.outputs[0],glow.inputs[0]);l.new(clear.outputs[0],glow.inputs[1])
    env=n.new('ShaderNodeTexEnvironment');env.image=bpy.data.images.load(str(C.ASSETS/'sky/kloofendal_48d_partly_cloudy_puresky_2k.hdr'),check_existing=True)
    mapping=n.new('ShaderNodeMapping');mapping.inputs['Rotation'].default_value.z=1.25
    l.new(tc.outputs['Generated'],mapping.inputs['Vector']);l.new(mapping.outputs['Vector'],env.inputs['Vector'])
    gray=n.new('ShaderNodeRGBToBW');l.new(env.outputs['Color'],gray.inputs[0])
    cloud=n.new('ShaderNodeMapRange');cloud.clamp=True
    cloud.inputs['From Min'].default_value=.18;cloud.inputs['From Max'].default_value=1.2
    cloud.inputs['To Min'].default_value=.965;cloud.inputs['To Max'].default_value=1.035
    l.new(gray.outputs[0],cloud.inputs['Value'])
    shade=n.new('ShaderNodeVectorMath');shade.operation='SCALE';l.new(glow.outputs[0],shade.inputs[0]);l.new(cloud.outputs['Result'],shade.inputs['Scale'])
    l.new(shade.outputs[0],background.inputs['Color']);background.inputs['Strength'].default_value=1.
    sun=bpy.data.objects.get('Directional sunlight')
    if sun is None:raise RuntimeError('S01 requires the real native SUN')
    direction=Vector(SOLAR_DIRECTION);sun.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    nishita_nodes=[]
    for node in n:
        if node.bl_idname=='ShaderNodeTexSky' and node.sky_type=='NISHITA':
            node.sun_elevation=math.asin(direction.z);node.sun_rotation=nishita_rotation()
            nishita_nodes.append(node.name)
    disc=bpy.data.objects.get('Low warm sun disc')
    if disc is not None:disc.location=SUN_POSITION
    # Fixed volume starts behind the near terrace. A uniform330m-tall box
    # veiled the upper sky over its entire625m depth. Aerosol density now
    # falls smoothly with height above the inferred lower city floor, while
    # retaining the same footprint, floor density, scattering and shadow rule.
    volume=bpy.data.materials.new('S01 native distant warm city haze');volume.use_nodes=True
    vn,vl=volume.node_tree.nodes,volume.node_tree.links;vn.clear()
    scatter=vn.new('ShaderNodeVolumeScatter');scatter.inputs['Color'].default_value=(.91,.79,.59,1)
    scatter.inputs['Density'].default_value=HAZE_FLOOR_DENSITY;scatter.inputs['Anisotropy'].default_value=.30
    geo=vn.new('ShaderNodeNewGeometry');height=vn.new('ShaderNodeSeparateXYZ');vl.new(geo.outputs['Position'],height.inputs[0])
    above=vn.new('ShaderNodeMath');above.operation='SUBTRACT';above.inputs[1].default_value=HAZE_CITY_FLOOR_Z;vl.new(height.outputs['Z'],above.inputs[0])
    floor=vn.new('ShaderNodeMath');floor.operation='MAXIMUM';floor.inputs[1].default_value=0.;vl.new(above.outputs[0],floor.inputs[0])
    fall=vn.new('ShaderNodeMath');fall.operation='MULTIPLY';fall.inputs[1].default_value=-1./HAZE_SCALE_HEIGHT_M;vl.new(floor.outputs[0],fall.inputs[0])
    exp=vn.new('ShaderNodeMath');exp.operation='EXPONENT';vl.new(fall.outputs[0],exp.inputs[0])
    density=vn.new('ShaderNodeMath');density.operation='MULTIPLY';density.inputs[1].default_value=HAZE_FLOOR_DENSITY;vl.new(exp.outputs[0],density.inputs[0]);vl.new(density.outputs[0],scatter.inputs['Density'])
    out=vn.new('ShaderNodeOutputMaterial');vl.new(scatter.outputs[0],out.inputs['Volume'])
    origin,right,_,_,forward=anchor_basis(1);mid=(25.+650.)/2
    centre=(origin[0]+forward[0]*mid,origin[1]+forward[1]*mid,110.)
    fog=C.box('S01 city depth haze',centre,(900.,625.,330.),volume,rotation=math.atan2(right[1],right[0]))
    fog.visible_shadow=False
    fog['scope']='Fixed distance haze with physical height falloff; near-car SUN transmission remains controlled'
    proof={'schema':'S01_NATIVE_CUT_ATMOSPHERE_R12_FIXED_SUN_MOVING_CAMERA','module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'status':'CANDIDATE_PENDING_GITHUB_F0_F7_F14_AND_CONTINUOUS_MOTION','source_frames':[0,7,14],
        'sun_world':SUN_POSITION,'solar_source_direction':SOLAR_DIRECTION,'sun_energy_unchanged':sun.data.energy,
        'nishita_RNA_rotation_radians':nishita_rotation(),'nishita_nodes_aligned':nishita_nodes,
        'scope':'S01 only; no other golden-cut lights, geometry or camera are changed',
        'directional_colour_basis':['clear altitude','angular dot with single observed SUN','solar altitude falloff'],
        'sparse_colour_fit_samples':36,'sparse_field_only_RGB_rms8bit':3.6360210136681115,
        'fit_is_not_visual_similarity_score':True,'inherited_fit_camera_match_max_component_error':1.74e-7,
        'reference_pixels_as_texture':False,'cloud_source':'Verified CC0 Kloofendal HDR, retained mapping and contrast pending further QA',
        'haze_object':fog.name,'haze_floor_density_per_m':HAZE_FLOOR_DENSITY,'haze_start_distance_m':25.,
        'haze_height_falloff_m':HAZE_SCALE_HEIGHT_M,'haze_city_floor_z':HAZE_CITY_FLOOR_Z,
        'haze_shadow_visibility':False,'camera_transform_and_car_geometry_changed':False,
        'observed':'Source glow crosses from off-left into the frame acrossF0/F7/F14; upper sky remains locally blue',
        'inferred':'Core centre uncertainty approximately20px under title; absolute solar distance and aerosol scale height inferred',
        'remaining':['Licensed cloud silhouette/contrast still approximate','Actual surface highlights, city haze and all15frames require native review']}
    scene['opening_atmosphere_json']=json.dumps(proof,sort_keys=True)
    return proof
