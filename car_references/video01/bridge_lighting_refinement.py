"""S13 observed back-light, dark steel and moon halo; native geometry only.

Actual C255/C258 expose an overly front-lit gray deck, bright red nose and
low-contrast steel. Keep the fitted portal, camera, car path and deck intact;
move the broad moon fill behind the car, retain warm indirect fill, and add
small physical fog-lamp spots. Source facade bands are shallow exterior parts.
This candidate needs native F258 and continuous bridge inspection.
"""
import hashlib
import json
import math
from pathlib import Path


def refine_bridge_lighting(vehicle, frame, shot):
    if shot != 13:
        return {'status': 'SKIPPED_OUTSIDE_S13', 'mutated': False}
    import bpy
    from mathutils import Vector
    from . import common as C
    scene = bpy.context.scene
    # _camera has just assigned transforms; evaluate before reading the
    # world matrix, otherwise a later mesh operator refreshes that stale value.
    bpy.context.view_layer.update()
    camera_before = tuple(v for row in scene.camera.matrix_world for v in row)
    camera_inputs_before = (tuple(scene.camera.location), tuple(scene.camera.rotation_euler),
                            tuple(scene.camera.scale), scene.camera.data.lens,
                            scene.camera.data.shift_x, scene.camera.data.shift_y)
    light = bpy.data.objects.get('Bridge broad moonlit road fill')
    if light is None or light.type != 'LIGHT':
        raise RuntimeError('Observed bridge moon fill is missing')
    old_fill = {'position': list(light.location), 'energy': light.data.energy}
    light.location = (-2., -1., 7.)
    light.rotation_euler = (Vector((0.,0.,.4))-light.location).to_track_quat('-Z','Y').to_euler()
    light.data.energy = 950.
    light.data.color = (.78,.84,1.)
    steel = bpy.data.materials.get('Reference bridge dark blue structural steel')
    if steel is None:
        raise RuntimeError('Original portal steel material is missing')
    shader = steel.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (.0025,.0032,.0042,1)
    shader.inputs['Metallic'].default_value = .25
    shader.inputs['Roughness'].default_value = .82
    moon = bpy.data.materials.get('Moon diffuse glow')
    if moon is None:
        raise RuntimeError('Observed native moon is missing')
    moon.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value = 6.
    for node in scene.node_tree.nodes:
        if node.type == 'GLARE':
            node.size = 8
    root = vehicle['root']
    spots = []
    for side in (-1,1):
        data = bpy.data.lights.new('S13 physical warm fog beam '+str(side),'SPOT')
        data.energy = 28.
        data.color = (1.,.78,.12)
        data.spot_size = math.radians(55.)
        data.spot_blend = .65
        data.shadow_soft_size = .035
        obj = bpy.data.objects.new(data.name,data)
        scene.collection.objects.link(obj)
        obj.parent = root
        obj.location = (side*.56,-2.05,.28)
        obj.rotation_euler = Vector((0,-1,-.10)).to_track_quat('-Z','Y').to_euler()
        spots.append({'object':obj.name,'car_local_position':list(obj.location),'watts':data.energy})
    # Exterior rhythm visible below the left bridge edge. No unseen rooms.
    band = C.mat('S13 dark concrete exterior bands',(.018,.022,.022),.92)
    pier = C.mat('S13 darker recessed facade bays',(.008,.011,.012),.96)
    for z in (.62,1.52,2.42,3.32,4.22):
        C.box('S13 bridge-side shallow horizontal band',(-24,-9.43,z),(36,.10,.14),band)
    for x in range(-40,-5,3):
        C.box('S13 bridge-side shallow bay pier',(x,-9.40,2.2),(.20,.11,4.1),pier)
    bpy.context.view_layer.update()
    camera_inputs_after = (tuple(scene.camera.location), tuple(scene.camera.rotation_euler),
                           tuple(scene.camera.scale), scene.camera.data.lens,
                           scene.camera.data.shift_x, scene.camera.data.shift_y)
    if (tuple(v for row in scene.camera.matrix_world for v in row) != camera_before
            or camera_inputs_before != camera_inputs_after):
        raise RuntimeError('Bridge camera preservation failed: '+json.dumps({'matrix_before':camera_before,'matrix_after':tuple(v for row in scene.camera.matrix_world for v in row),'inputs_before':camera_inputs_before,'inputs_after':camera_inputs_after}))
    result = {'schema':'V01_S13_LIGHTING_CONTEXT_R01','module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'frame':int(frame),'reference_frames':[255,258],
              'old_front_fill':old_fill,'new_back_fill':{'position':list(light.location),'energy':light.data.energy},
              'moon_geometry_unchanged':True,'moon_emission':6.,'native_glare_size':8,
              'physical_fog_spots':spots,'portal_camera_car_path_deck_unchanged':True,
              'reference_pixels_used':False,'status':'CANDIDATE_PENDING_NATIVE_AND_MOTION_QA'}
    scene['bridge_lighting_refinement_json'] = json.dumps(result,sort_keys=True)
    return result
