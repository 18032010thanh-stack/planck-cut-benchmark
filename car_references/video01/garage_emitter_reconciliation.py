"""S11/S12 contribution probe after actual R12D windshield review.

The six luminous diffuser meshes are visible, emissive representations of
the practicals. Separate Area objects supply the scene's established diffuse
lighting, but their small footprints and retained radiant powers also create
a much brighter second image in glossy glass/paint. Preserve the actual
diffuser reflection and isolate the analytic lighting proxy from glossy and
transmission paths. This is an explicit lighting approximation, not recovered
photometry. Do not alter glass, geometry, practical position or diffuse power.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

REVISION = 'V01_GARAGE_R12_ANALYTIC_EMITTER_CONTRIBUTION_PROBE'


def reconcile_garage_emitters(frame, shot):
    frame, shot = int(frame), int(shot)
    if shot not in (11, 12) or not 219 <= frame <= 246:
        return {'schema': REVISION, 'applied': False, 'reason': 'Outside S11/S12'}
    import bpy
    from .garage_refinement import FIXTURE_OBSERVATIONS, fixture_pose
    scene = bpy.context.scene
    changed = []
    pairs = []
    for row in FIXTURE_OBSERVATIONS:
        pose = fixture_pose(row)
        lamp = scene.objects.get('Garage reference practical ' + row['id'])
        surface = scene.objects.get('Garage reference ' + row['id'] + ' luminous underside')
        if lamp is None or surface is None or lamp.type != 'LIGHT' or lamp.data.type != 'AREA':
            raise RuntimeError('Garage emitter identities differ from the reviewed fixture recipe')
        if surface.hide_render or not surface.visible_glossy or not surface.visible_transmission:
            raise RuntimeError('The actual luminous diffuser must remain visible in glass')
        if abs(lamp.data.energy - pose['power']) > 1e-6:
            raise RuntimeError('Garage Area radiant power differs from R12D')
        if abs(lamp.data.size - pose['length']) > 1e-6 or abs(lamp.data.size_y - pose['width']) > 1e-6:
            raise RuntimeError('Garage Area dimensions differ from R12D')
        mats = [s.material for s in surface.material_slots if s.material]
        if len(mats) != 1:
            raise RuntimeError('Expected one unchanged luminous diffuser material')
        bsdf = mats[0].node_tree.nodes.get('Principled BSDF')
        if bsdf is None or abs(bsdf.inputs['Emission Strength'].default_value - 3.2) > 1e-5:
            raise RuntimeError('Physical diffuser emission changed before contribution probe')
        old = {'diffuse': bool(lamp.visible_diffuse), 'glossy': bool(lamp.visible_glossy),
               'transmission': bool(lamp.visible_transmission)}
        if not lamp.visible_diffuse:
            raise RuntimeError('Diffuse fixture contribution must be preserved')
        lamp.visible_glossy = False
        lamp.visible_transmission = False
        lamp['garage_contribution_probe'] = REVISION
        area = pose['length'] * pose['width']
        pairs.append({'id': row['id'], 'area_object': lamp.name, 'surface_object': surface.name,
                      'power_w_unchanged': lamp.data.energy, 'area_m2_unchanged': area,
                      'lambertian_power_over_pi_area_proxy': lamp.data.energy / (math.pi * area),
                      'surface_emission_strength_unchanged': 3.2,
                      'surface_material_unchanged': mats[0].name, 'old_visibility': old,
                      'diffuse_preserved': True, 'actual_surface_reflection_retained': True})
        changed.append(lamp.name)
    bounce = scene.objects.get('Garage reference soft reflected practical')
    if bounce is None or bounce.type != 'LIGHT' or abs(bounce.data.energy - 90.) > 1e-5:
        raise RuntimeError('Garage soft diffuse-return proxy is missing or changed')
    bounce.visible_glossy = False
    bounce.visible_transmission = False
    bounce['garage_contribution_probe'] = REVISION
    changed.append(bounce.name)
    receipt = {'schema': REVISION, 'frame_zero_based': frame, 'shot': shot, 'applied': True,
               'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'actual_failure_run': 49171029282, 'actual_failure_frames': [219, 226, 232],
               'pairs': pairs, 'changed_analytic_light_visibility': changed,
               'camera_geometry_glass_material_cracks_paint_unmodified': True,
               'diffuse_power_colour_shape_and_transform_unchanged': True,
               'luminous_meshes_remain_visible_to_all_original_paths': True,
               'window_spill_and_window_mesh_unchanged': True,
               'physical_reconstruction_limit': 'Diffuse proxies and visible emission are an artistic two-part approximation, not recovered luminaire photometry.',
               'primary_sources': [
                   'https://docs.blender.org/api/4.3/bpy.types.Object.html',
                   'https://docs.blender.org/manual/en/4.3/render/lights/light_object.html'],
               'quality_status': 'NATIVE_CONTRIBUTION_PROBE_PENDING_226_232_242_AND_MOTION',
               'visual_pass': False, 'motion_pass': False}
    scene['garage_emitter_contribution_json'] = json.dumps(receipt, sort_keys=True)
    return receipt
