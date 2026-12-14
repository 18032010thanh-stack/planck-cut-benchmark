"""S16 camera-radiance decomposition; physical illumination stays fixed.

Actual Q established a baked altitude halo and the scalar cloud-colour limit.
This candidate replaces only the camera-background transfer. Existing native
CloudLayers4K internal detail/analytic-cirrus images and input fields are reused.
The separate R13 finite-mass producer owns low-field depth/weather evolution;
this radiance helper leaves those input optical fields and bindings unchanged.
RGB coefficients are sparse numeric observations, never reference-image pixels.
No native or visual pass is implied by the pure coefficient/bound calculations.
"""
from __future__ import annotations
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path

REVISION='V01_R12_S16_CLEAR_HALO_LOW_RGB_R01'
FRAME_RANGE=(293,332)
PREFIX='S16 RADIANCE R12 '
REFERENCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
FROZEN_INPUT_SHA256={
    'coastal_atmosphere.py':'fb30e1cbdfa77d430b09549c8c2e949cd9e501b109a0157e481e1f04c6de13bb',
    'coastal_palette.py':'99cbd310397fc7b26be690181e16b6e7b6e960ddee21526f2cc91e18dc079298',
    'layered_cloud_refinement.py':'8f997690d1864594b5ab59a746e5d7e81a77d48e54fe03469301ff27795526d1',
    'coastal_cloud_masses_r13.py':'8089e7427324806ea4937146218096c55c727d6392c1f0cc0da7444177b5901d',
    'coastal_contour_density_r14.py':'f5dbd965cb58a3f4e4921a1ec6ab03aa019bbf47e74eb35807dc47d025418e61',
    'coastal_cloudlet_density_r15.py':'82b242488efa0dc5df0bc2862953be4e15007209bce8fb46e0f3a1ea060289fa',
    'coastal_cloudlet_columns_r16.py':'bac64bf79f0103a8aa605aac8057b57ae76df30284c60d155992c65ace4428a2',
    'coastal_connected_density_r13.py':'f80d9ec6d9e030e35a6c0b6d8a3e9d80a775e28f9bc6b1c50afcbb3b62499e24',
    'beach_camera_refinement.py':'ca9782cd56d428b4ed9fba3641403c52b49a5585684b2ed368b4f6730a0b7117',
    'cloud_structure_refinement.py':'f450853cb22a61bffe0959e0f91bfd71020c1847e045de3129180a8e203c014d',
}
# Joint scene-linear baseline/halo fit to the existing exact source horizontal
# profiles, excluding |dx|<19px where the preserved native solar sphere dominates.
HALO_BASELINE_RGB={
    300:(5.5217389324,3.1911084788,.3730120951),
    309:(5.2024205507,2.7069421216,.4205790394),
}
# The measured profile has a compact shoulder plus a wider aureole. A single
# lobe underfit blue by about10RGB8 near20px atF309. Positive two-lobe fits below
# retain the independently identified baseline and a coupled high-cloud peak
# budget9.5. They are angular camera-radiance terms, not another sun object.
HALO_LOBES={
    300:({'amplitude':(.9682611754,2.5030939332,.9516517138),'sigma_radians':.0313481282414},
         {'amplitude':(1.3027563119,2.8569236819,4.5051624896),'sigma_radians':.0147091361397}),
    309:({'amplitude':(1.7814338940,2.6154841629,1.2249241204),'sigma_radians':.0295098153594},
         {'amplitude':(1.0993936554,4.0790945668,6.5340324629),'sigma_radians':.0101009377296}),
}
# Only the old palette knots containing baked solar glow are replaced. The
# 850/900px matched observations and all original F316/F324/F329 keys are retained.
CLEAR_OVERRIDES={
    300:{520:(5.4795908046,2.9231731218,.3195324154),
         610:(5.8185920053,3.3046712893,.3994377041)},
    309:{610:(4.1240216441,2.0265458732,.1910807132),
         700:HALO_BASELINE_RGB[309],
         780:(5.9334738253,3.1001938472,.2776553864)},
}
# Nonnegative source-function ratios fit through the same pinned AgX transform
# at dense-cloud alpha=.9. Actual coverage is NOT raised to that value: all
# existing native coverage/detail channels are used unchanged at their pixels.
LOW_SOURCE_RGB={
    300:{'shadow':(.4368912242,.2389827661,.0036967708),
         'bright':(1.9567921040,2.2516296806,3.3603892763)},
    309:{'shadow':(.4195089280,.2220094044,.0002400840),
         'bright':(1.2048682498,1.5609183413,2.3232899600)},
}
# The R13 wider finite cloud bank reaches brighter lower sky directions.
# Reduce only the low-cloud bright source uniformly in RGB; keep its hue,
# shadow source and the exact glare ceiling. The interval proof below must
# succeed with this support before native construction can run.
LOW_BRIGHT_SOURCE_GAIN = .75
HIGH_MULTIPLIER_RANGE=(.65,1.35)
HIGH_SOURCE_UPPER=3.40
GLARE_THRESHOLD=10.


def _clamp(value):return max(0.,min(1.,float(value)))
def _smooth(value):
    t=_clamp(value);return t*t*(3.-2.*t)
def _mix(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))


def _scope(frame):
    frame=float(frame)
    if not math.isfinite(frame) or not FRAME_RANGE[0]<=frame<=FRAME_RANGE[1]:
        raise ValueError('Coastal radiance is scoped to absolute F293--332')
    return frame


def _color_at(palette,z):
    if z<=palette[0][0]:return tuple(palette[0][1])
    if z>=palette[-1][0]:return tuple(palette[-1][1])
    for (a,ca),(b,cb) in zip(palette,palette[1:]):
        if a<=z<=b:return _mix(ca,cb,(z-a)/(b-a))
    raise RuntimeError('Uncovered clear palette altitude')


@lru_cache(maxsize=1)
def _clear_key_palettes():
    from .coastal_palette import COASTAL_PALETTES
    from .cloud_structure_refinement import remap_palette_altitudes
    from .beach_camera_refinement import pixel_ray
    base={f:remap_palette_altitudes(p) for f,p in COASTAL_PALETTES.items()}
    # The additional fixed world-altitude knot is shared by every time key.
    extra=pixel_ray((540.,697.7+13.72*(300.-309.)),300,True)[2]
    grid=tuple(sorted(set([z for z,_ in base[300]]+[extra])))
    result={}
    for frame,palette in base.items():
        changed=dict(palette)
        for y,color in CLEAR_OVERRIDES.get(frame,{}).items():
            wanted=pixel_ray((540.,float(y)),frame,True)[2]
            z=min(changed,key=lambda q:abs(q-wanted))
            if abs(z-wanted)>1e-8:raise RuntimeError('Frozen S16 palette altitude contract changed')
            changed[z]=color
        curve=tuple(sorted(changed.items()))
        result[frame]=tuple((z,HALO_BASELINE_RGB[300] if frame==300 and z==extra
                            else _color_at(curve,z)) for z in grid)
    return result


def clear_palette_for_frame(frame):
    frame=_scope(frame);keys=_clear_key_palettes();times=sorted(keys)
    if frame<=times[0]:return keys[times[0]]
    if frame>=times[-1]:return keys[times[-1]]
    for a,b in zip(times,times[1:]):
        if a<=frame<=b:
            t=_smooth((frame-a)/(b-a))
            return tuple((z,_mix(ca,cb,t)) for (z,ca),(_,cb) in zip(keys[a],keys[b]))
    raise RuntimeError('Uncovered clear palette time')


def _existing_solar_energy(frame):
    # Read-only copy of frozen coastal_atmosphere's timing, not a light edit.
    progress=(frame-293.)/39.
    return 2.1*(1.-_clamp((progress-.25)/.65))**1.25


def radiance_state(frame):
    frame=_scope(frame)
    from .beach_camera_refinement import pixel_ray
    t=_smooth((frame-300.)/9.)
    direction=pixel_ray((569.3+9.76*(frame-309.),697.7+13.72*(frame-309.)),frame,True)
    gain=1. if frame<=309. else _existing_solar_energy(frame)/_existing_solar_energy(309.)
    if direction[2]<=0.:gain=0.
    lobes=tuple({'amplitude':tuple(v*gain for v in _mix(a['amplitude'],b['amplitude'],t)),
                 'sigma_radians':a['sigma_radians']+(b['sigma_radians']-a['sigma_radians'])*t}
                for a,b in zip(HALO_LOBES[300],HALO_LOBES[309]))
    return {'revision':REVISION,'frame':frame,'solar_direction':direction,
        'halo_lobes':lobes,'halo_model':'positive angular aureole plus compact shoulder; same one preserved solar sphere',
        'post309_halo_energy_gain_inferred':gain,
        'low_shadow_rgb':_mix(LOW_SOURCE_RGB[300]['shadow'],LOW_SOURCE_RGB[309]['shadow'],t),
        'low_bright_rgb':tuple(LOW_BRIGHT_SOURCE_GAIN*v for v in _mix(LOW_SOURCE_RGB[300]['bright'],LOW_SOURCE_RGB[309]['bright'],t)),
        # This is interpolation of the observed early/gold vs protected late
        # radiance regimes. Cloud positions, alpha and field existence do not fade.
        'early_radiance_weight':1.-_smooth((frame-316.)/13.),
        'clear_palette':clear_palette_for_frame(frame)}


def radiance_rgb(frame,world_direction,high_tau,high_sunlit_fraction,low_opacity,low_source_fraction):
    """Pure transfer witness; inputs are existing optical channels, not pixels."""
    state=radiance_state(frame)
    from .coastal_palette import palette_for_frame
    from .cloud_structure_refinement import remap_palette_altitudes
    length=math.sqrt(sum(float(x)**2 for x in world_direction))
    if length<=0 or not math.isfinite(length):raise ValueError('Finite nonzero sky ray required')
    d=tuple(float(x)/length for x in world_direction)
    if not 0.<=high_tau<=.800001 or not 0.<=low_opacity<=.900001:
        raise ValueError('Existing S16 optical depth/opacity contract exceeded')
    hf=_clamp(high_sunlit_fraction);lf=_clamp(low_source_fraction)
    tau=max(0.,float(high_tau));alpha=max(0.,min(.9,float(low_opacity)))
    ht=math.exp(-tau);hm=ht+(1.-ht)*(.10+3.30*hf)
    sl=.15+2.05*lf
    legacy_multiplier=max(.65,min(1.35,(1.-alpha)*hm+alpha*sl))
    old_clear=_color_at(remap_palette_altitudes(palette_for_frame(frame)),d[2])
    legacy=tuple(c*legacy_multiplier for c in old_clear)
    weight=state['early_radiance_weight']
    if weight==0.:return legacy
    clear=_color_at(state['clear_palette'],d[2])
    high=max(.65,min(1.35,hm))
    dot=max(-1.,min(1.,sum(x*y for x,y in zip(d,state['solar_direction']))))
    halo=tuple(sum(lobe['amplitude'][k]*math.exp(-(1.-dot)/lobe['sigma_radians']**2)
                   for lobe in state['halo_lobes']) for k in range(3))
    source=_mix(state['low_shadow_rgb'],state['low_bright_rgb'],lf)
    candidate=tuple((1.-alpha)*(c*high+h*ht)+alpha*c*s for c,h,s in zip(clear,halo,source))
    return _mix(legacy,candidate,weight)


def _distance_segment_origin(a,b):
    delta=tuple(y-x for x,y in zip(a,b));den=sum(x*x for x in delta)
    t=0. if den==0. else _clamp(-sum(x*y for x,y in zip(a,delta))/den)
    return math.sqrt(sum((x+t*y)**2 for x,y in zip(a,delta)))


@lru_cache(maxsize=1)
def radiance_bound():
    """Conservative interval envelope, all frames/directions; not a grid maximum.

    Within each time cell the fixed-altitude RGB keys are convex; solar
    elevation/energy are monotonic and layer origin/transport affine. Spatial
    cells use endpoint extrema, angular-distance minima and a radial lower
    bound on the finite-bank exponent. Texture coverage/detail may take ANY
    legal value. The coupled high multiplier/transmission bound preserves the
    measured glare threshold10 without trusting the obsolete scalar bound.
    """
    from .coastal_palette import COASTAL_PALETTES
    from .layered_cloud_refinement import cloud_state,WORLD_RIGHT_XY,WORLD_FORWARD_XY,LOW_BANK_CENTER_RF,LOW_BANK_HALF_WIDTH_RF
    times=sorted(set([293.,332.,300.,309.,316.,324.,329.]+[293.+i*.25 for i in range(157)]))
    zvalues=sorted(set([i/200. for i in range(201)]+[z for z,_ in _clear_key_palettes()[300]]))
    transmission_at_upper=1.-(1.35-1.)/(HIGH_SOURCE_UPPER-1.)
    maximum=0.;witness=None
    for f0,f1 in zip(times,times[1:]):
        a,b=radiance_state(f0),radiance_state(f1)
        solar_elev=[math.asin(a['solar_direction'][2]),math.asin(b['solar_direction'][2])]
        lobes=tuple({'sigma':max(x['sigma_radians'],y['sigma_radians']),
                     'amplitude':tuple(max(i,j) for i,j in zip(x['amplitude'],y['amplitude']))}
                    for x,y in zip(a['halo_lobes'],b['halo_lobes']))
        source_max=tuple(max(a['low_shadow_rgb'][k],a['low_bright_rgb'][k],b['low_shadow_rgb'][k],b['low_bright_rgb'][k]) for k in range(3))
        centers=[];factors=[]
        for f in (f0,f1):
            c=cloud_state(f);h=c['low']['height_m_inferred'];origin=c['camera_origin_world'];offset=c['low']['offset_XY_over_H']
            xy=(origin[0]/h-offset[0],origin[1]/h-offset[1])
            rf=tuple(sum(x*y for x,y in zip(xy,axis)) for axis in (WORLD_RIGHT_XY,WORLD_FORWARD_XY))
            centers.append(tuple(x-y for x,y in zip(LOW_BANK_CENTER_RF,rf)))
            factors.append(1.-origin[2]/h)
        dmin=_distance_segment_origin(*centers);dmax=max(math.hypot(*c) for c in centers)
        for z0,z1 in zip(zvalues,zvalues[1:]):
            colors=[_color_at(s['clear_palette'],z) for s in (a,b) for z in (z0,z1)]
            clear=tuple(max(row[k] for row in colors) for k in range(3))
            angle=max(math.asin(z0)-max(solar_elev),min(solar_elev)-math.asin(z1),0.)
            halo=tuple(sum(lobe['amplitude'][k]*math.exp(-(1.-math.cos(angle))/lobe['sigma']**2)
                           for lobe in lobes) for k in range(3))
            rmin=min(factors)*math.sqrt(max(0.,1.-z1*z1))/max(z1,1e-4)
            rmax=max(factors)*math.sqrt(max(0.,1.-z0*z0))/max(z0,1e-4)
            gap=max(dmin-rmax,rmin-dmax,0.)
            # x^8+y^8 >= (x^2+y^2)^4/8, and neither bank width exceeds maxw.
            exponent=min(80.,(gap/max(LOW_BANK_HALF_WIDTH_RF))**8/8.)
            alpha=.9*math.exp(-exponent)
            high=tuple(max(c+h,1.35*c+transmission_at_upper*h) for c,h in zip(clear,halo))
            bound=tuple(v+alpha*max(0.,c*s-v) for v,c,s in zip(high,clear,source_max))
            value=max(bound)
            if value>maximum:maximum=value;witness={'time_interval':[f0,f1],'world_z_interval':[z0,z1],
                'component_bounds':bound,'low_alpha_upper':alpha,'clear_upper':clear,'halo_upper':halo}
    legacy_upper=max(v for palette in COASTAL_PALETTES.values() for _,color in palette for v in color)*1.35
    maximum=max(maximum,legacy_upper)
    if not math.isfinite(maximum) or maximum>=GLARE_THRESHOLD-.01:
        raise RuntimeError('New S16 RGB/halo bound does not preserve the existing glare threshold10: '
                           + json.dumps({'upper': maximum, 'witness': witness}, sort_keys=True))
    return {'schema':'S16_RGB_HALO_INTERVAL_BOUND_R01','camera_value_upper':maximum,
        'legacy_scalar_branch_upper':legacy_upper,'threshold_preserved':GLARE_THRESHOLD,
        'minimum_headroom':GLARE_THRESHOLD-maximum,'worst_candidate_interval':witness,
        'time_intervals':len(times)-1,'altitude_intervals':len(zvalues)-1,
        'high_transmission_at_multiplier_upper':transmission_at_upper,
        'covers_all_optical_channels_and_convex_interpolants':True,
        'bound_uses_same_optical_channel_ranges_and_bank':True,
        'lower_hemisphere_bound':'No clouds; altitude clamp at0 and halo no larger than Z0 interval while solar elevation positive, zero afterward',
        'not_a_sampled_render_maximum':True}


def refine_coastal_camera_radiance(frame,world=None):
    """Native GitHub hook AFTER setup_coastal_atmosphere; camera branch only."""
    frame=_scope(frame)
    if os.environ.get('GITHUB_ACTIONS')!='true':raise RuntimeError('S16 native graph construction is GitHub Actions only')
    import bpy
    from .layered_cloud_refinement import HIGH_IMAGE_NAME,LOW_IMAGE_NAME,CLOUD_LAYERS_4K
    scene=bpy.context.scene;world=scene.world if world is None else world
    if world!=scene.world or not world.use_nodes:raise RuntimeError('S16 active native world required')
    color_view={key:getattr(scene.view_settings,key) for key in ('view_transform','look','exposure','gamma')}
    if color_view!={'view_transform':'AgX','look':'AgX - Medium High Contrast','exposure':0.,'gamma':1.}:
        raise RuntimeError('S16 calibrated native display transform changed')
    for name,digest in FROZEN_INPUT_SHA256.items():
        if hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()!=digest:
            raise RuntimeError('S16 frozen radiance input changed: '+name)
    n=world.node_tree.nodes;l=world.node_tree.links
    if any(node.name.startswith(PREFIX) for node in n) or scene.get('coastal_radiance_refinement_json'):
        raise RuntimeError('S16 radiance replacement already exists; refuse duplicate contribution')
    old=json.loads(scene['coastal_atmosphere_diagnostics_json'])
    if abs(old['cloud_layer_provenance']['state']['frame_zero_based']-frame)>1e-6:
        raise RuntimeError('S16 native optical field uses a different frame')
    if old['cloud_layer_provenance']['low_image']['source']['sha256']!=CLOUD_LAYERS_4K['sha256']:
        raise RuntimeError('S16 RGB transfer requires the verified CloudLayers4K field')
    def required(name,kind):
        node=n.get(name)
        if node is None or node.bl_idname!=kind:raise RuntimeError('S16 frozen input node changed: '+name)
        return node
    camera=required('S16 camera sky','ShaderNodeBackground')
    ambient=required('S16 sky illumination','ShaderNodeBackground')
    camera_links=list(camera.outputs[0].links)
    if len(camera_links)!=1 or camera_links[0].to_node.bl_idname!='ShaderNodeMixShader':
        raise RuntimeError('S16 camera-only background gate changed')
    gate=camera_links[0].to_node
    if (camera_links[0].to_socket!=gate.inputs[2] or len(gate.inputs[0].links)!=1 or
            gate.inputs[0].links[0].from_node.bl_idname!='ShaderNodeLightPath' or
            gate.inputs[0].links[0].from_socket.name!='Is Camera Ray' or
            len(gate.inputs[1].links)!=1 or gate.inputs[1].links[0].from_node!=ambient):
        raise RuntimeError('S16 RGB candidate must remain isolated from physical illumination rays')
    old_scalar=required('S16 LAYERED audited scalar multiplier','ShaderNodeMapRange')
    high_t=required('S16 LAYERED high transmission','ShaderNodeMath')
    high_m=required('S16 LAYERED high slab radiance','ShaderNodeMath')
    alpha=required('S16 LAYERED low upper-hemisphere opacity','ShaderNodeMath')
    low_channels=required('S16 LAYERED low optical channels','ShaderNodeSeparateColor')
    from .coastal_cloud_masses_r13 import validate_native_low_chain
    finite_binding=validate_native_low_chain(n,frame,bpy.data.images.get(LOW_IMAGE_NAME),
                                             old['cloud_layer_provenance']['low_image'])
    direction_node=required('S16 LAYERED world ray','ShaderNodeSeparateXYZ')
    if len(camera.inputs['Color'].links)!=1 or camera.inputs['Strength'].default_value!=1.:
        raise RuntimeError('S16 camera background strength/input changed')
    old_link=camera.inputs['Color'].links[0];legacy=old_link.from_socket;old_shape=old_link.from_node
    if (old_shape.bl_idname!='ShaderNodeMixRGB' or old_shape.blend_type!='MULTIPLY' or
            old_shape.inputs[0].default_value!=1. or len(old_shape.inputs[2].links)!=1 or
            old_shape.inputs[2].links[0].from_node!=old_scalar):
        raise RuntimeError('S16 complete old scalar camera-radiance chain differs')
    if len(direction_node.inputs[0].links)!=1:raise RuntimeError('S16 world ray source absent')
    direction=direction_node.inputs[0].links[0].from_socket
    glare=[x for x in scene.node_tree.nodes if x.bl_idname=='CompositorNodeGlare' and x.glare_type=='FOG_GLOW']
    bound=radiance_bound()
    if len(glare)!=1 or abs(glare[0].threshold-GLARE_THRESHOLD)>1e-6:
        raise RuntimeError('S16 radiance candidate requires the existing isolated threshold10')
    images={name:bpy.data.images.get(name) for name in (HIGH_IMAGE_NAME,LOW_IMAGE_NAME)}
    if any(image is None for image in images.values()):raise RuntimeError('S16 existing native optical images are missing')
    resource_before={name:(image.as_pointer(),tuple(image.size),image.colorspace_settings.name,image.alpha_mode)
                     for name,image in images.items()}
    def links_signature():
        return {(x.from_node.name,x.from_socket.identifier,x.to_node.name,x.to_socket.identifier) for x in l}
    old_names={node.name for node in n};before_links=links_signature()
    removed=(old_link.from_node.name,old_link.from_socket.identifier,old_link.to_node.name,old_link.to_socket.identifier)
    state=radiance_state(frame)
    proof={'schema':REVISION,'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'frame_zero_based':frame,'state':state,'radiance_bound':bound,'frozen_input_sha256':FROZEN_INPUT_SHA256,
        'calibrated_native_color_view':color_view,'camera_only_gate_checked':gate.name,
        'expected_native_generated_images':[HIGH_IMAGE_NAME,LOW_IMAGE_NAME],
        'input_image_provenance':{key:old['cloud_layer_provenance'][key] for key in ('high_image','low_image')},
        'new_images_or_reference_pixels':False,'camera_ray_only':True,'physical_lighting_camera_geometry_unchanged':True,
        'field_coordinates_support_advection_opacity_unchanged':True,'high_cloud_layout_and_scalar_transfer_retained':True,
        'field_preservation_scope':'This radiance helper preserves its incoming R13 finite-mass optical field',
        'finite_cloud_native_binding':finite_binding,
        'early_RGB_cloud_endpoint_alpha_for_calibration_only':.9,
        'post309_halo_strength_is_timing_inference':True,'glare_threshold_unchanged':GLARE_THRESHOLD,
        'status':'CANDIDATE_PENDING_NATIVE_300_309_HOLDOUT316_PROTECTED329_AND_FULL_MOTION',
        'visual_pass':False,'native_reopen_pass':False}
    if state['early_radiance_weight']==0.:
        proof.update(applied=False,protected_exact_legacy_radiance=True,added_nodes=0,old_scalar_contribution='EXACT_PROTECTED_LATE_BRANCH')
        scene['coastal_radiance_refinement_json']=json.dumps(proof,sort_keys=True)
        return proof
    def new(kind,name):
        node=n.new(kind);node.name=PREFIX+name;node.label=node.name;return node
    def connect(socket,value):
        if isinstance(value,(int,float)):socket.default_value=float(value)
        else:l.new(value,socket)
    def scalar(op,a,b=None,label=''):
        node=new('ShaderNodeMath',label or op);node.operation=op;connect(node.inputs[0],a)
        if b is not None:connect(node.inputs[1],b)
        return node.outputs[0]
    def color_mix(kind,a,b,factor=1.,label=''):
        node=new('ShaderNodeMixRGB',label);node.blend_type=kind;node.use_clamp=False
        connect(node.inputs[0],factor);l.new(a,node.inputs[1]);l.new(b,node.inputs[2]);return node.outputs[0]
    def rgb(value,label):
        node=new('ShaderNodeRGB',label);node.outputs[0].default_value=(*value,1.);return node.outputs[0]
    clear=new('ShaderNodeValToRGB','clear altitude RGB');r=clear.color_ramp;r.interpolation='LINEAR'
    for element in list(r.elements)[1:]:r.elements.remove(element)
    for i,(z,c) in enumerate(state['clear_palette']):
        element=r.elements[0] if i==0 else r.elements.new(z);element.position=z;element.color=(*c,1.)
    l.new(direction_node.outputs['Z'],clear.inputs[0])
    normalization=new('ShaderNodeVectorMath','unit world ray');normalization.operation='NORMALIZE';l.new(direction,normalization.inputs[0])
    dot=new('ShaderNodeVectorMath','solar angular cosine');dot.operation='DOT_PRODUCT'
    l.new(normalization.outputs['Vector'],dot.inputs[0]);dot.inputs[1].default_value=state['solar_direction']
    distance=scalar('MAXIMUM',scalar('SUBTRACT',1.,dot.outputs['Value'],'one minus solar cosine'),0.,'nonnegative angular distance')
    halo_parts=[]
    for index,lobe in enumerate(state['halo_lobes']):
        label='halo lobe'+str(index)
        profile=scalar('EXPONENT',scalar('MULTIPLY',distance,-1./lobe['sigma_radians']**2,label+' exponent'),label=label+' angular profile')
        halo_parts.append(color_mix('MULTIPLY',rgb(lobe['amplitude'],label+' RGB amplitude'),profile,label=label+' RGB'))
    halo=color_mix('ADD',*halo_parts,label='bounded circumsolar RGB')
    high_factor=scalar('MINIMUM',scalar('MAXIMUM',high_m.outputs[0],.65,'high factor lower'),1.35,'high factor upper')
    sky=color_mix('ADD',color_mix('MULTIPLY',clear.outputs[0],high_factor,label='high-cloud clear RGB'),
                   color_mix('MULTIPLY',halo,high_t.outputs[0],label='halo high transmission'),label='behind lower cloud')
    source=color_mix('MIX',rgb(state['low_shadow_rgb'],'low warm shadow ratio'),rgb(state['low_bright_rgb'],'low bright ambient ratio'),
                     low_channels.outputs['Green'],label='licensed detail RGB source')
    low=color_mix('MULTIPLY',clear.outputs[0],source,label='low cloud RGB source radiance')
    candidate=color_mix('MIX',sky,low,alpha.outputs[0],label='unchanged low opacity transfer')
    output=candidate if state['early_radiance_weight']==1. else color_mix('MIX',legacy,candidate,state['early_radiance_weight'],label='early to protected dusk radiance')
    l.remove(old_link);l.new(output,camera.inputs['Color'])
    old_after={link for link in links_signature() if link[0] in old_names and link[2] in old_names}
    if old_after!=before_links-{removed}:raise RuntimeError('S16 radiance modified another pre-existing native link')
    resource_after={name:(image.as_pointer(),tuple(image.size),image.colorspace_settings.name,image.alpha_mode)
                    for name,image in images.items()}
    if resource_after!=resource_before:raise RuntimeError('S16 radiance modified an existing native image resource')
    proof.update(applied=True,added_nodes=sum(node.name not in old_names for node in n),
        protected_exact_legacy_radiance=False,only_old_link_removed=list(removed),
        all_other_existing_world_links_exact=True,existing_native_images_same_datablocks_and_metadata=True,
        old_scalar_contribution='ZERO_AT_WEIGHT1; SINGLE_EXPLICIT_CONVEX_DUSK_BLEND_IF_WEIGHT_BETWEEN0_AND1',
        output_node=output.node.name,output_socket=output.identifier,
        socket_semantics='(1-a)*(C*clamp(Th+(1-Th)*Sh,.65,1.35)+H*Th)+a*C*RGBsource; late regime convex blend then exact legacy at329')
    scene['coastal_radiance_refinement_json']=json.dumps(proof,sort_keys=True)
    return proof
