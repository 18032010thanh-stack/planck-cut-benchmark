"""S16-only surface warmth and native solar bloom candidate.

The visible reference has warm brown paving and a broad solar bloom crossing
the car silhouette. This preserves the validated solar position, sky bound,
threshold, camera, meshes and all actor contacts. It does not use source
pixels, exposure compensation or a screen-space glow card.
"""
from __future__ import annotations
import json

REVISION = 'V01_R13_COASTAL_SURFACE_AND_SOLAR_BLOOM'


def refine_coastal_finishing(frame, scene):
    if not 293 <= int(frame) <= 332:
        return {'applied': False, 'reason': 'S16_ONLY'}
    nodes = [n for n in scene.node_tree.nodes if n.bl_idname == 'CompositorNodeGlare'
             and n.glare_type == 'FOG_GLOW']
    if len(nodes) != 1 or abs(nodes[0].threshold-10.) > 1e-6:
        raise RuntimeError('Expected the retained S16 bounded solar glare')
    glare = nodes[0]
    if glare.size != 7:
        raise RuntimeError('S16 solar bloom baseline radius changed')
    glare.size = 9
    ground = scene.objects.get('Coastal level foreground')
    if ground is None or len(ground.material_slots) != 1:
        raise RuntimeError('Expected the one physical coastal ground surface')
    material = ground.material_slots[0].material
    ramps = [n for n in material.node_tree.nodes if n.type == 'VALTORGB']
    if len(ramps) != 1 or len(ramps[0].color_ramp.elements) != 2:
        raise RuntimeError('Coastal paving material graph changed')
    ramp = ramps[0].color_ramp
    before = [list(e.color) for e in ramp.elements]
    expected = ((.16,.15,.12,1.),(.34,.31,.25,1.))
    if any(max(abs(a-b) for a,b in zip(actual,target)) > 2e-6 for actual,target in zip(before,expected)):
        raise RuntimeError('Coastal paving baseline values changed')
    colors = ((.16,.12,.075,1.),(.34,.255,.17,1.))
    for element, color in zip(ramp.elements,colors):
        element.color = color
    result = {'applied': True, 'revision': REVISION, 'frame': int(frame),
              'glare_size_before': 7, 'glare_size_after': 9,
              'glare_threshold_preserved': float(glare.threshold),
              'paving_colors_before': before, 'paving_colors_after': colors,
              'source_texture_and_mapping_preserved': True,
              'exposure_camera_geometry_solar_position_changed': False,
              'visual_pass': False, 'motion_pass': False,
              'holdouts': [300,316,329]}
    scene['coastal_finishing_json'] = json.dumps(result,sort_keys=True)
    return result
