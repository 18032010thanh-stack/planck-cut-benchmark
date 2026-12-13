"""S08 clear teal sky and warm clouds in fixed world direction.

The colour parameters are sparse observations transformed through pinned AgX.
R12B's real F181 exposed broad cumulus islands and a continuous pale cloud
bank, while the source has small broken cloud layers. R12G retains the
observed sparse colours and physical illumination, but uses the already
manifest-locked CC0 Cloud Layers panorama for that structure. Ground in this
licensed panorama is suppressed by world altitude. No reference pixels enter
the shader. This remains a native shader candidate, not an accepted frame.
"""
import hashlib
import json
from pathlib import Path

CLEAR_PALETTE = [(0.0, (3.9068133678355066, 2.6412648199048223, 1.7067856928630212e-05)),
 (0.08655339105331167, (3.9068133678355066, 2.6412648199048223, 1.7067856928630212e-05)),
 (0.1436906314197239, (0.6065285211331521, 0.6946779511868821, 0.32652469636112824)),
 (0.23114777154735805, (0.1659393528029221, 0.2387450745784724, 0.2036906398337444)),
 (0.3186384634794833, (0.0899768071734128, 0.13400434511098114, 0.13777566775806058)),
 (0.3629749170575634, (0.06362536806242763, 0.09274490542126519, 0.09845662261842496)),
 (1.0, (0.06362536806242763, 0.09274490542126519, 0.09845662261842496))]
CLOUD_PALETTE = [(0.0, (2.6103552605000253, 1.70455018852703, 0.06463488736765333)),
 (0.10273826109787403, (2.6103552605000253, 1.70455018852703, 0.06463488736765333)),
 (0.16572287234807037, (3.0918529512847623, 1.894034350974529, 2.0480564287406497e-06)),
 (0.22482518254426395, (2.37614978443769, 0.8167806285151414, 1.3390680026650612e-05)),
 (0.32876900931430636, (0.6286320537056791, 0.27300306987666595, 0.10637234714817899)),
 (0.3697094913250188, (0.22658949982372126, 0.1294001843865585, 0.08815091373703625)),
 (1.0, (0.22658949982372126, 0.1294001843865585, 0.08815091373703625))]

def _palette(nodes, values):
    ramp=nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation='LINEAR'
    for e in list(ramp.color_ramp.elements)[1:]:ramp.color_ramp.elements.remove(e)
    ramp.color_ramp.elements[0].position=values[0][0]
    ramp.color_ramp.elements[0].color=(*values[0][1],1)
    for z,rgb in values[1:]:ramp.color_ramp.elements.new(z).color=(*rgb,1)
    return ramp


def refine_sunset_sky(camera):
    import bpy
    from . import common as C
    scene=bpy.context.scene;world=scene.world
    n,l=world.node_tree.nodes,world.node_tree.links
    background=n.get('Background')
    if background is None:raise RuntimeError('S08 retains explicit camera background')
    tc=n.new('ShaderNodeTexCoord');tc.name='S08 fixed world cloud direction'
    sep=n.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Generated'],sep.inputs[0])
    clear=_palette(n,CLEAR_PALETTE);clear.name='S08 observed clear teal atmosphere'
    cloud=_palette(n,CLOUD_PALETTE);cloud.name='S08 observed warm cloud illumination'
    l.new(sep.outputs['Z'],clear.inputs[0]);l.new(sep.outputs['Z'],cloud.inputs[0])
    mapping=n.new('ShaderNodeMapping')
    mapping.inputs['Rotation'].default_value.z=.56
    mapping.inputs['Scale'].default_value=(1.,1.,1.2)
    l.new(tc.outputs['Generated'],mapping.inputs['Vector'])
    env=n.new('ShaderNodeTexEnvironment')
    source=C.ASSETS/'sky/cloud_layers_2k.hdr'
    source_sha='66f8fbaf7452c332d05ce607e2c785a2f99578e2b3a095a11cfe9fde7e82c275'
    if hashlib.sha256(source.read_bytes()).hexdigest()!=source_sha:
        raise RuntimeError('S08 licensed cloud structure source hash changed')
    env.image=bpy.data.images.load(str(source),check_existing=True)
    l.new(mapping.outputs['Vector'],env.inputs['Vector'])
    hsv=n.new('ShaderNodeSeparateColor');hsv.mode='HSV';l.new(env.outputs['Color'],hsv.inputs[0])
    mask=n.new('ShaderNodeMapRange');mask.clamp=True;mask.interpolation_type='SMOOTHSTEP'
    mask.inputs['From Min'].default_value=.22;mask.inputs['From Max'].default_value=.57
    mask.inputs['To Min'].default_value=1.;mask.inputs['To Max'].default_value=0.
    l.new(hsv.outputs[1],mask.inputs['Value'])
    # This HDR contains an unrelated landscape. No part of it is allowed to
    # become a cloud/skyline: use only directions above the physical horizon.
    horizon=n.new('ShaderNodeMapRange');horizon.clamp=True
    horizon.inputs['From Min'].default_value=.10;horizon.inputs['From Max'].default_value=.20
    l.new(sep.outputs['Z'],horizon.inputs['Value'])
    coverage=n.new('ShaderNodeMath');coverage.operation='MULTIPLY'
    l.new(mask.outputs['Result'],coverage.inputs[0]);l.new(horizon.outputs['Result'],coverage.inputs[1])
    gray=n.new('ShaderNodeRGBToBW');l.new(env.outputs['Color'],gray.inputs[0])
    detail=n.new('ShaderNodeMapRange');detail.clamp=True
    detail.inputs['From Min'].default_value=.10;detail.inputs['From Max'].default_value=.95
    detail.inputs['To Min'].default_value=.88;detail.inputs['To Max'].default_value=1.08
    l.new(gray.outputs[0],detail.inputs['Value'])
    shade=n.new('ShaderNodeMixRGB');shade.blend_type='MULTIPLY';shade.inputs[0].default_value=1.
    l.new(cloud.outputs[0],shade.inputs[1]);l.new(detail.outputs['Result'],shade.inputs[2])
    mix=n.new('ShaderNodeMixRGB')
    l.new(coverage.outputs[0],mix.inputs[0]);l.new(clear.outputs[0],mix.inputs[1]);l.new(shade.outputs[0],mix.inputs[2])
    l.new(mix.outputs[0],background.inputs['Color']);background.inputs['Strength'].default_value=1.
    disc=bpy.data.objects.get('Driving memory low sunset disc')
    if disc is not None:disc.hide_render=True
    proof={'schema':'S08_BROKEN_CLOUD_LAYERS_R12G',
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'source_frames':[150,152,166,180],
        'status':'CANDIDATE_PENDING_NATIVE_GITHUB_F166_F181_AND_MOTION_QA',
        'observed':'Teal clear atmosphere behind peach-orange clouds, diffuse low glow, no sharp visible disc',
        'physical_sun_and_surface_illumination_unchanged':True,
        'visible_solar_mesh_hidden':disc is not None,
        'reference_image_as_texture':False,
        'licensed_cloud_source':'Cloud Layers, Greg Zaal, CC0-1.0, manifest-locked asset',
        'cloud_source_sha256':source_sha,
        'cloud_source_page':'https://polyhaven.com/a/cloud_layers',
        'world_cloud_mapping':{'rotation_z_radians':.56,'scale':[1.,1.,1.2]},
        'cloud_source_land_suppressed_below_world_z':.10,
        'actual_previous_native_witness':{'run':49169402157,'frame':181,
            'source_commit':'585bdff6b1b0467f7aed77368e7ad7218c83f745',
            'png_sha256':'21dda51710dac286e826ec8eeb250937f9cd41a6757046b70506c5e5cdc8c0b5'},
        'cloud_mapping_basis':'Bounded cloud-coverage observations and licensed HDR mask statistics; native proof required',
        'display_color_measurements':10,'color_fit_scope':'Sparse display RGB parameter fit only, not similarity score',
        'camera_transform_changed':False,'motion_blur_shutter_changed':False,
        'limitations':['Cloud silhouette is licensed-source approximation, not recovered original sky',
                       'Native film and changing camera view must be inspected before approval']}
    scene['sunset_sky_diagnostics_json']=json.dumps(proof,sort_keys=True)
    return proof
