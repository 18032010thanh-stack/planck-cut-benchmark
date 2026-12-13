"""S13 coherent moon direction, bounded ambient proxy and native lunar halo.

Recovered R07 and source-triangle reflection traces locate the white roof /
windshield field in the8x8m area rectangle. A directional moon key plus an
explicit diffuse-bounce proxy replaces that rectangle's glossy contribution;
all vehicle glass/material geometry stays intact. Inherited AgX moon fitting
constrains size/tint without a source-frame texture. Native QA is still pending.
"""
import hashlib
import json
import math
from pathlib import Path

REVISION = 'V01_S13_MOON_DIFFUSE_FOREGROUND_FOOTPRINT_R12I'
MOON_UNIFORM_SCALE = .8746948013533604
MOON_EMISSION_TINT = (1.0747379315453787,.831253687077048,.4374761071517536)


def _lunar_sky_halo(scene, moon_object):
    """Fixed-world atmospheric angular glow, using the actual visible moon ray."""
    from mathutils import Vector
    world=scene.world;nodes,links=world.node_tree.nodes,world.node_tree.links
    backgrounds=[node for node in nodes if node.type=='BACKGROUND']
    if len(backgrounds)!=1:
        raise RuntimeError('S13 expected one inherited night sky background')
    background=backgrounds[0]
    source=background.inputs['Color'].links[0].from_socket
    old_strength=float(background.inputs['Strength'].default_value)
    background.inputs['Strength'].default_value=.62
    coordinates=nodes.new('ShaderNodeTexCoord');coordinates.name='S13 actual forward world sky direction'
    normalize=nodes.new('ShaderNodeVectorMath');normalize.operation='NORMALIZE'
    links.new(coordinates.outputs['Generated'],normalize.inputs[0])
    direction=(moon_object.matrix_world.translation-scene.camera.matrix_world.translation).normalized()
    dot=nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT'
    links.new(normalize.outputs['Vector'],dot.inputs[0]);dot.inputs[1].default_value=direction
    positive=nodes.new('ShaderNodeMath');positive.operation='MAXIMUM';positive.inputs[1].default_value=0.
    links.new(dot.outputs['Value'],positive.inputs[0])
    halo=nodes.new('ShaderNodeMath');halo.operation='POWER';halo.inputs[1].default_value=240.
    halo.name='S13 broad soft moon cloud scattering angle'
    links.new(positive.outputs[0],halo.inputs[0])
    tint=nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1.
    tint.inputs[2].default_value=(.24,.23,.17,1.)
    links.new(halo.outputs[0],tint.inputs[1])
    add=nodes.new('ShaderNodeMixRGB');add.blend_type='ADD';add.inputs[0].default_value=1.
    add.name='S13 inherited night clouds plus actual lunar halo'
    links.new(source,add.inputs[1]);links.new(tint.outputs[0],add.inputs[2])
    links.new(add.outputs[0],background.inputs['Color'])
    return {'world_moon_ray':list(direction),'halo_dot_power':240.,
            'halo_linear_rgb':[.24,.23,.17],'old_background_strength':old_strength,
            'background_strength':.62,'reference_pixels_used':False,
            'model':'Low solid-angle atmospheric glow shared by physical world and camera'}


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
    old_fill = {'position': list(light.location), 'energy': light.data.energy,
                'size_m':[light.data.size,light.data.size_y]}
    # Actual R12D F253/256/258 proved that moving this diffuse fill toX-2
    # removed much of the near-deck illumination. The reflection defect was
    # its glossy visibility, not its original camera-side footprint. Restore
    # that existing footprint while retaining diffuse-only light transport.
    light.location = (7., -1., 7.)
    light.rotation_euler = (Vector((0.,0.,.4))-light.location).to_track_quat('-Z','Y').to_euler()
    light.data.energy = 1350.
    light.data.color = (.85,.82,.70)
    # The broad rectangle approximates indirect diffuse sky/road bounce, not
    # a real luminous8m roof panel. Preserve actual world/material reflections.
    light.visible_camera=False;light.visible_diffuse=True
    light.visible_glossy=False;light.visible_transmission=False
    light.visible_volume_scatter=False
    light['S13_light_role']='Diffuse indirect-bounce proxy; not a visible moon softbox'
    warm=bpy.data.objects.get('Bridge soft reflected warm fill')
    if warm is None or warm.type!='LIGHT':
        raise RuntimeError('S13 inherited warm reflected fill is missing')
    warm_before=float(warm.data.energy);warm.data.energy=170.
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
    moon_shader=moon.node_tree.nodes.get('Principled BSDF')
    moon_shader.inputs['Emission Strength'].default_value = 1.7
    source_colour=moon_shader.inputs['Emission Color'].links[0].from_socket
    moon_tint=moon.node_tree.nodes.new('ShaderNodeMixRGB');moon_tint.blend_type='MULTIPLY'
    moon_tint.name='S13 inherited measured AgX lunar colour correction'
    moon_tint.inputs[0].default_value=1.;moon_tint.inputs[2].default_value=(*MOON_EMISSION_TINT,1.)
    moon.node_tree.links.new(source_colour,moon_tint.inputs[1])
    moon.node_tree.links.new(moon_tint.outputs[0],moon_shader.inputs['Emission Color'])
    moon_object=bpy.data.objects.get('Observed full moon')
    if moon_object is None:raise RuntimeError('S13 native lunar sphere is missing')
    moon_object.scale=tuple(float(v)*MOON_UNIFORM_SCALE for v in moon_object.scale)
    # The visible moon and physical key now share one fixed world source.
    # Original night SUN pointed toward a different part of the sky and lit
    # the front of the far wall which should face away from the moon.
    key=bpy.data.objects.get('Directional sunlight')
    if key is None or key.type!='LIGHT' or key.data.type!='SUN':
        raise RuntimeError('S13 inherited directional key is missing')
    old_key={'rotation_euler':list(key.rotation_euler),'energy':key.data.energy,
             'color':list(key.data.color)}
    direction=moon_object.location.normalized()
    key.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    key.data.energy=.105;key.data.color=(.72,.78,.90);key.data.angle=math.radians(2.4)
    bpy.context.view_layer.update()
    halo_record=_lunar_sky_halo(scene,moon_object)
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
    result = {'schema':REVISION,'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'frame':int(frame),'reference_frames':list(range(249,262)),
              'old_fill':old_fill,'diffuse_ambient_proxy':{'position':list(light.location),
                  'energy':light.data.energy,'color':list(light.data.color),
                  'size_m':[light.data.size,light.data.size_y],
                  'visible_diffuse':True,'visible_glossy':False,'visible_transmission':False,
                  'visible_volume_scatter':False,
                  'reason':'Source-triangle traces at252/258 hit inherited8m area; broad indirect-bounce proxy has no physical luminous rectangular counterpart'},
              'old_directional_key':old_key,'moon_key':{'source_direction_world':list(direction),
                  'energy':key.data.energy,'color':list(key.data.color),'angle_degrees':2.4},
              'warm_indirect_fill_watts':[warm_before,warm.data.energy],
              'foreground_fill_correction':{
                  'native_failure_run':49171029282,'native_failure_frames':[253,256,258],
                  'r12d_position':[-2.,-1.,7.],'r12d_watts':780.,
                  'restored_original_position_and_power':True,
                  'glossy_transmission_volume_contributions_still_disabled':True,
                  'remaining_far_wall_geometry_and_illumination_issue':True,
                  'status':'PENDING_NATIVE_F253_F258_AND_FULL_S13'},
              'moon_source_mesh_vertices_unchanged':True,'moon_center_unchanged':True,
              'moon_uniform_scale':MOON_UNIFORM_SCALE,'moon_emission':1.7,
              'moon_emission_tint':MOON_EMISSION_TINT,'moon_halo':halo_record,
              'inherited_evidence':['MOON_NATIVE_DISPLAY_FIT.json','MOON_EDGE_AND_DISPLAY_MEASUREMENTS.json','REFLECTION_CAUSE.json'],
              'native_glare_size':8,'physical_fog_spots':spots,
              'portal_camera_car_path_deck_unchanged_by_lighting':True,
              'vehicle_glass_and_body_materials_unchanged':True,'global_exposure_unchanged':True,
              'reference_pixels_used':False,'visual_pass':False,'motion_pass':False,
              'status':'CANDIDATE_PENDING_NATIVE_F253_F256_F258_AND_FULL_S13_MOTION'}
    scene['bridge_lighting_refinement_json'] = json.dumps(result,sort_keys=True)
    return result
