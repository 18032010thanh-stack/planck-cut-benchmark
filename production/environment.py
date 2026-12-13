"""Conservative light/material correction for the pre-renovation workshop.

Candidate derived from the original shot's warm concrete and strong daylight.
Existing architecture, camera, object animation and licensed textures are retained.
This module contains no reference image and is never a screen-space replacement.
"""
import bpy

VERSION = 'workshop-daylight-04-candidate'
SCENES = ('S11', 'S12', 'S13')


def _energy_factor(data, factor):
    changed = False
    action = data.animation_data.action if data.animation_data else None
    if action:
        for curve in action.fcurves:
            if curve.data_path == 'energy':
                for point in curve.keyframe_points:
                    point.co.y *= factor
                    point.handle_left.y *= factor
                    point.handle_right.y *= factor
                changed = True
    if not changed:
        data.energy *= factor


def prepare_environment(scene, scene_id):
    if scene_id not in SCENES:
        return
    if scene.get('master_environment_revision') == VERSION:
        return
    factors = {
        'V2 window daylight': 1.4,
        'V2 directional afternoon sunlight': 4.8,
        'V4 rear soft reflected daylight': .4,
    }
    for obj in scene.objects:
        if obj.type != 'LIGHT':
            continue
        if obj.name in factors:
            _energy_factor(obj.data, factors[obj.name])
        if obj.name.startswith('V2 broad window aperture fill'):
            _energy_factor(obj.data, .75)
        if obj.name == 'V2 directional afternoon sunlight':
            obj.data.color = (1.0, .92, .82)
    tints = {
        'V2 balanced neutral concrete ceiling': (1.0, .81, .67, 1),
        'V4 dirty exposed pre-renovation concrete': (1.0, .82, .66, 1),
        'V2 light mottled plaster without formwork grid': (1.0, .93, .86, 1),
    }
    for name, tint in tints.items():
        material = bpy.data.materials.get(name)
        if material and material.use_nodes:
            node = material.node_tree.nodes.get('Mix (Legacy)')
            if node and node.type == 'MIX_RGB' and node.blend_type == 'MULTIPLY':
                node.inputs['Color2'].default_value = tint
    if scene_id == 'S11':
        from production.environment_composition import prepare_jackpot_car
        prepare_jackpot_car(scene)
    if scene_id == 'S12':
        from production.environment_assets import prepare_rear_pipe_contacts
        prepare_rear_pipe_contacts(scene)
    scene['master_environment_revision'] = VERSION
