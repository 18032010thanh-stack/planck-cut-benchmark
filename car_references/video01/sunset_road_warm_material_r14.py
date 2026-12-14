"""Bounded warm concrete reflectance, using the retained licensed texture."""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

LOW = (.5852793523068796, .17400932840188965, .07403862980751427, 1.)
HIGH = (.8779190284603193, .2610139926028345, .1110579447112714, 1.)
SCHEMA = 'V01_S08_BOUNDED_WARM_ROAD_MATERIAL_R14'


def apply_warm_road_material(frame):
    from .sunset_road_albedo_r13 import FRAME_RANGE, MATERIAL, OWNER
    if not math.isfinite(float(frame)):
        raise ValueError('Road frame is nonfinite')
    if not FRAME_RANGE[0] <= float(frame) <= FRAME_RANGE[1]:
        return {'schema':SCHEMA,'applied':False,'scene_mutated':False}
    import bpy
    from .clean_reflection_environment_refinement import _close, _only_link
    material=bpy.data.materials.get(MATERIAL)
    owner=bpy.data.objects.get(OWNER)
    if (not material or not material.use_nodes or not owner or
            len(owner.material_slots)!=1 or owner.material_slots[0].material!=material):
        raise RuntimeError('Expected exclusive S08 deck material is missing')
    owners=[(ob.name,index) for ob in bpy.data.objects for index,slot in enumerate(ob.material_slots)
            if slot.material==material]
    if owners!=[(OWNER,0)]:
        raise RuntimeError('Warm material would affect another owner')
    nodes,links=material.node_tree.nodes,material.node_tree.links
    shader=nodes.get('Principled BSDF');texture=nodes.get('Image Texture');ramp=nodes.get('Color Ramp')
    if (not shader or not texture or not ramp or ramp.type!='VALTORGB' or
            _only_link(shader.inputs['Base Color']).from_socket!=texture.outputs['Color'] or
            _only_link(ramp.inputs[0]).from_socket!=texture.outputs['Color'] or
            len(ramp.color_ramp.elements)!=2 or ramp.color_ramp.interpolation!='LINEAR'):
        raise RuntimeError('Warm road requires the reviewed T diffuse texture connection')
    old_colours=((.040,.018,.007,1.),(.235,.105,.043,1.))
    for item,position,colour in zip(ramp.color_ramp.elements,(.02,.4),old_colours):
        if not _close(item.position,position) or not _close(item.color,colour):
            raise RuntimeError('Retained inactive road ramp differs from T')
    if nodes.get('R14 road explicit texture luminance'):
        raise RuntimeError('Warm road helper cannot be applied twice')
    # A dot product declares exact luminance weights instead of relying on
    # Blender's implicit colour-to-scalar conversion. No new image is made.
    luminance=nodes.new('ShaderNodeVectorMath')
    luminance.name='R14 road explicit texture luminance';luminance.operation='DOT_PRODUCT'
    luminance.inputs[1].default_value=(.2126,.7152,.0722)
    links.new(texture.outputs['Color'],luminance.inputs[0])
    links.new(luminance.outputs['Value'],ramp.inputs[0])
    for item,colour in zip(ramp.color_ramp.elements,(LOW,HIGH)):
        item.color=colour
    links.new(ramp.outputs['Color'],shader.inputs['Base Color'])
    if any(not 0.<=float(v)<=1. for item in ramp.color_ramp.elements for v in item.color):
        raise RuntimeError('Warm road reflectance escaped passive bounds')
    return {'schema':SCHEMA,'applied':True,'frame':float(frame),
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'exclusive_owner':OWNER,'material':MATERIAL,
        'low_linear_RGBA':list(LOW),'high_linear_RGBA':list(HIGH),'ramp_positions':[.02,.4],
        'explicit_texture_luminance_weights':[.2126,.7152,.0722],
        'licensed_texture_and_existing_roughness_bump_mapping_retained':True,
        'additional_image_mesh_light_camera_or_emission':False,
        'interpretation':'Warm weathered concrete reflectance with reduced albedo contrast',
        'source_pixels_or_mask_at_runtime':False,
        'frozen_transport_estimate_is_not_native_prediction':True,
        'visual_pass':False,'motion_pass':False}
