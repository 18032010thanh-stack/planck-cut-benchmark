"""Source-observed S27 utility poles and three real native power wires.

This narrow roadside addition uses native mesh/curve geometry. Dimensions and
depth are authored inferences; no source pixels or image backgrounds are used.
It leaves the shared route builder and licensed imported assets unchanged.
"""
from __future__ import annotations
import json
import math


def build_cabin_roadside(scene, context):
    import bpy
    from canary_geometry import material
    from native_mesh_construction_r01 import cube, cylinder

    cfg = context['layout']['native_cabin_roadside']
    if cfg.get('family') != 'S27_THREE_WIRE_UTILITY_ROUTE':
        raise ValueError('Unsupported cabin roadside family')
    if context['shot']['id'] != 'V02_S27':
        raise ValueError('This source-observed roadside is scoped to S27')
    x = float(cfg['pole_x_m'])
    y0, y1 = map(float, cfg['y_range_m'])
    spacing = float(cfg.get('pole_spacing_m', 32.))
    height = float(cfg.get('pole_height_m', 8.6))
    sag = float(cfg.get('wire_sag_m', .34))
    radius = float(cfg.get('wire_radius_m', .014))
    offsets = list(map(float, cfg.get('wire_crossarm_offsets_m', [-.88, 0., .88])))
    if len(offsets) != 3 or len(set(offsets)) != 3:
        raise ValueError('The observed S27 action uses exactly three distinct wires')
    if not (y0 < y1 and y1-y0 <= 800 and 18 <= spacing <= 65
            and 5 <= height <= 12 and 0 <= sag <= 1.5 and .005 <= radius <= .04):
        raise ValueError('Roadside dimensions exceed the bounded authored route')
    first = math.floor(y0/spacing)*spacing
    last = math.ceil(y1/spacing)*spacing
    ys = [first+i*spacing for i in range(round((last-first)/spacing)+1)]
    if len(ys) > 40:
        raise ValueError('Too many utility poles for this bounded extension')

    timber = material('V02 S27 utility pole weathered timber', (.17, .115, .065), roughness=.92)
    metal = material('V02 S27 utility pole steel fasteners', (.11, .105, .095), metallic=.65, roughness=.6)
    ceramic = material('V02 S27 utility pole ceramic insulators', (.23, .22, .19), roughness=.5)
    conductor = material('V02 S27 three native power conductors', (.018, .019, .021), metallic=.4, roughness=.62)
    poles = []
    wire_z = height-.32
    for i, y in enumerate(ys):
        before = set(scene.objects)
        cylinder(f'V02 S27 native utility pole {i:02d}', (x,y,height/2), .115, height, timber, vertices=18)
        cube(f'V02 S27 native utility crossarm {i:02d}', (x,y,height-.6), (2.6,.17,.18), timber, .018)
        for side in [-1,1]:
            brace = cube(f'V02 S27 native crossarm brace {i:02d} {side}',
                         (x+side*.43,y-.01,height-.89), (.055,.055,.95), metal)
            brace.rotation_euler[1] = side*math.radians(52)
        for j, offset in enumerate(offsets):
            cx = x+offset
            cylinder(f'V02 S27 actual insulator base {i:02d} {j}', (cx,y,height-.44), .11, .075, ceramic, vertices=16)
            cylinder(f'V02 S27 actual insulator stem {i:02d} {j}', (cx,y,height-.365), .055, .15, ceramic, vertices=16)
            cylinder(f'V02 S27 actual insulator cap {i:02d} {j}', (cx,y,wire_z-.025), .095, .05, ceramic, vertices=16)
        created = sorted(set(scene.objects)-before, key=lambda o:o.name)
        for obj in created:
            obj['v02_authored_native_roadside_geometry'] = True
            obj['v02_source_shot'] = 'V02_S27'
        poles.append({'ground_location_m':[x,y,0.], 'height_m':height,
                      'native_mesh_objects':[obj.name for obj in created]})

    wires = []
    for j, offset in enumerate(offsets):
        points = []
        for span in range(len(ys)-1):
            for sample in range(12):
                t = sample/12
                points.append((x+offset, ys[span]+spacing*t, wire_z-4*sag*t*(1-t)))
        points.append((x+offset, ys[-1], wire_z))
        curve = bpy.data.curves.new(f'V02 S27 conductor {j+1} native path', 'CURVE')
        curve.dimensions = '3D'
        curve.resolution_u = 1
        curve.bevel_depth = radius
        curve.bevel_resolution = 2
        spline = curve.splines.new('POLY')
        spline.points.add(len(points)-1)
        for control, point in zip(spline.points, points):
            control.co = (*point,1.)
        obj = bpy.data.objects.new(f'V02 S27 continuous native power wire {j+1}', curve)
        scene.collection.objects.link(obj)
        curve.materials.append(conductor)
        obj['v02_authored_native_roadside_geometry'] = True
        obj['v02_source_shot'] = 'V02_S27'
        wires.append({'object':obj.name,'native_curve_type':'POLY','control_points':len(points),
                      'actual_crossarm_offset_m':offset,'actual_bevel_radius_m':curve.bevel_depth,
                      'actual_endpoints_m':[list(points[0]),list(points[-1])],
                      'span_count':len(ys)-1,'sag_m':sag})
    bpy.context.view_layer.update()
    receipt = {'schema':'CAR_V02_S27_NATIVE_ROADSIDE_R01','frame':context['frame'],
               'source_sha256':context['request']['source_sha256'],'shot':'V02_S27',
               'source_observed_features':'A row of low utility poles and three dark power wires behind the tracking rear window view.',
               'native_poles':poles,'native_power_wires':wires,
               'placement_and_dimensions_are_authored_inferences':True,
               'licensed_imported_geometry_changed':False,'world_follows_vehicle':False,
               'source_images_in_scene':False,'native_visual_pass':False,'native_motion_pass':False,'final_pass':False}
    scene['v02_native_cabin_roadside_receipt_json'] = json.dumps(receipt,sort_keys=True)
    return receipt
