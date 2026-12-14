"""The existing shared sky, with support for the joint S08 camera trajectory.

The ten measured RGB values, F166 directions, cloud field, prior radiance,
horizon, SUN and exposure remain intact. Only a fixed world-direction support
function follows the newly observed camera path. The 1.20 degree plateau and
3 degree outward apron retain the method that removed the actual K edge.
No ray-family selector, source image, gain or per-material correction is used.
"""
from pathlib import Path
import hashlib
import json
import math

from . import sunset_joint_camera_r14 as CAMERA
from . import sunset_observed_field_r13 as BASE

VERSION = 'V01_S08_R14_JOINT_CAMERA_SHARED_WORLD_SUPPORT_V1'
PREFIX = 'R14 joint field '
DATA_PATH = Path(__file__).with_name('data')/'sunset_joint_field_r14.json'
DATA_SHA256 = '4edbf2b2fff14f5eb003eb7143e26d99a93a0668d84e0ef233f199f15785161c'
PLATEAU_PADDING_DEGREES = 1.2
OUTWARD_APRON_DEGREES = 3.


def load_profile():
    raw = DATA_PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DATA_SHA256:
        raise RuntimeError('Joint-camera sky support changed without review')
    data = json.loads(raw); camera = CAMERA.load_profile(); old = BASE.load_frozen_data()
    if (data['schema'] != VERSION
            or hashlib.sha256(Path(CAMERA.__file__).read_bytes()).hexdigest() != data['camera_module_sha256']
            or CAMERA.DATA_SHA256 != data['camera_profile_sha256']
            or hashlib.sha256(Path(BASE.__file__).read_bytes()).hexdigest() != data['base_observed_module_sha256']
            or BASE.DATA_SHA256 != data['base_observed_data_sha256']
            or data['support_inset_dot'] != BASE.INSET_DOT
            or data['plateau_padding_degrees'] != PLATEAU_PADDING_DEGREES
            or data['outward_apron_degrees'] != OUTWARD_APRON_DEGREES):
        raise RuntimeError('Joint sky dependencies or physical support contract changed')
    for a,b in zip(CAMERA.camera_basis(166),CAMERA.BASE.camera_basis(166)):
        if max(abs(x-y) for x,y in zip(a,b)) > 2e-12:
            raise RuntimeError('F166 palette reanchor must remain exact')
    ty = 18./CAMERA.LENS_MM; tx = ty*9./16.
    for frustum in data['frusta']:
        _,fw,right,up = CAMERA.camera_basis(frustum['frame'])
        planes = [BASE._unit(tuple(a*extent+sign*b for a,b in zip(fw,axis)))
                  for extent,axis in ((tx,right),(ty,up)) for sign in (1,-1)]
        if max(abs(a-b) for p,q in zip(planes,frustum['planes']) for a,b in zip(p,q)) > 2e-12:
            raise RuntimeError('Joint field planes differ from its immutable camera')
    def angles(frame):
        return [CAMERA.CONTEXT._sample([(f,v[i]) for f,v in camera['camera_offset_keys']],frame)
                for i in (3,4,5)]
    frames = data['support_key_frames']
    bounds = [sum(abs(a-b) for a,b in zip(angles(left),angles(right)))/2.
              for left,right in zip(frames,frames[1:])]
    bounds += [sum(abs(a-b) for a,b in zip(angles(edge),angles(key)))
               for edge,key in ((143.825,144),(185.175,185))]
    bound = max(bounds)
    if (abs(bound-data['continuous_camera_rotation_cover_bound_rad']) > 1e-13
            or bound+data['analytic_and_float32_allowance_rad'] >= math.radians(PLATEAU_PADDING_DEGREES)):
        raise RuntimeError('Joint camera is no longer contained by the full plateau')
    if [f for f,_ in camera['camera_offset_keys'] if 144 <= f <= 185
            and f not in frames]:
        raise RuntimeError('Continuous cover must include every camera control interval')
    return data,old


def angular_weight(direction, data=None):
    data = data if data is not None else load_profile()[0]
    direction = BASE._unit(direction)
    dot = max(min(BASE._dot(direction,p) for p in frustum['planes']) for frustum in data['frusta'])
    margin = math.asin(max(-1.,min(1.,dot-BASE.INSET_DOT)))
    return BASE._smoothstep((margin+math.radians(PLATEAU_PADDING_DEGREES+OUTWARD_APRON_DEGREES))
                            /math.radians(OUTWARD_APRON_DEGREES))


def support_weight(direction, data=None):
    direction = BASE._unit(direction)
    return angular_weight(direction,data)*BASE._smoothstep(direction[2]/BASE.HORIZON_Z[1])


def refine_sunset_joint_field(frame):
    """Call instead of R13 outward, after the same retained physical sky chain."""
    if BASE.profile_for_frame(frame) is None:
        return {'schema':VERSION,'applied':False,'frame':int(frame),'scene_mutated':False,
                'reason':'Only the retained S08 observed-field scope is mutated'}
    data,_ = load_profile()
    constructed = BASE.refine_sunset_observed_field(frame)
    import bpy
    from .clean_reflection_environment_refinement import _close,_only_link,_links_record,_graph_record
    from .sunset_physical_sky_alignment import _node_record,_object_snapshot
    scene = bpy.context.scene; world = scene.world; nodes,links = world.node_tree.nodes,world.node_tree.links
    if any(n.name.startswith(PREFIX) for n in nodes):
        raise RuntimeError('Joint field requires a fresh world')
    shared = nodes.get(BASE.PREFIX+'one field inside and outside support')
    old_weight = nodes.get(BASE.PREFIX+'bounded support times horizon')
    output = nodes.get(BASE.PREFIX+'one world for every ray family')
    unit = nodes.get(BASE.PREFIX+'unit world direction')
    if (not shared or shared.type != 'MIX_RGB' or shared.blend_type != 'MIX'
            or not old_weight or old_weight.type != 'MATH' or old_weight.operation != 'MULTIPLY'
            or not output or output.type != 'BACKGROUND'
            or not unit or unit.type != 'VECT_MATH' or unit.operation != 'NORMALIZE'
            or _only_link(output.inputs['Color']).from_node != shared
            or _only_link(shared.inputs[0]).from_node != old_weight):
        raise RuntimeError('Joint field requires the exact retained shared-radiance graph')
    horizon = _only_link(old_weight.inputs[1],'MAP_RANGE').from_socket
    if (horizon.node.interpolation_type != 'SMOOTHSTEP'
            or not _close(horizon.node.inputs['From Min'].default_value,BASE.HORIZON_Z[0])
            or not _close(horizon.node.inputs['From Max'].default_value,BASE.HORIZON_Z[1])):
        raise RuntimeError('Retained lower-world horizon changed')
    _,forward,right,up = CAMERA.camera_basis(float(frame)); actual = scene.camera.matrix_world.to_3x3()
    if (scene.camera.data.type != 'PERSP' or not _close(scene.camera.data.lens,CAMERA.LENS_MM)
            or not _close(scene.render.resolution_x*scene.render.pixel_aspect_x /
                          (scene.render.resolution_y*scene.render.pixel_aspect_y),9./16.)):
        raise RuntimeError('Joint sky requires the actual reviewed camera gate')
    for axis,expected in ((0,right),(1,up),(2,tuple(-v for v in forward))):
        if max(abs(float(actual[i][axis])-expected[i]) for i in range(3)) > 2e-6:
            raise RuntimeError('Actual camera differs from the joint support proof')
    old_nodes = list(nodes); old_records = [_node_record(n) for n in old_nodes]
    old_links = _links_record(links,old_nodes); old_link = _only_link(shared.inputs[0])
    removed = (old_link.from_node.name,old_link.from_socket.identifier,
               old_link.to_node.name,old_link.to_socket.identifier)
    protected_objects = _object_snapshot(scene)
    protected_materials = [_graph_record(m.node_tree,_node_record) for m in bpy.data.materials]
    protected_compositor = _graph_record(scene.node_tree,_node_record)
    resources = tuple(tuple(x.as_pointer() for x in group) for group in
                      (bpy.data.images,bpy.data.materials,bpy.data.meshes,bpy.data.lights))
    view = (scene.view_settings.view_transform,scene.view_settings.look,scene.view_settings.exposure,scene.view_settings.gamma)
    def math_node(operation,label,left,right=None):
        node = nodes.new('ShaderNodeMath'); node.name = PREFIX+label; node.operation = operation
        for i,value in enumerate((left,right)):
            if value is None: continue
            if isinstance(value,(float,int)): node.inputs[i].default_value = value
            else: links.new(value,node.inputs[i])
        return node.outputs[0]
    margins = []
    for frustum in data['frusta']:
        dots = []
        for i,plane in enumerate(frustum['planes']):
            node = nodes.new('ShaderNodeVectorMath'); node.name = PREFIX+'F%d plane%d' % (frustum['frame'],i)
            node.operation = 'DOT_PRODUCT'; links.new(unit.outputs['Vector'],node.inputs[0])
            node.inputs[1].default_value = plane; dots.append(node.outputs['Value'])
        margin = dots[0]
        for i,dot in enumerate(dots[1:],1):
            margin = math_node('MINIMUM','F%d inside%d' % (frustum['frame'],i),margin,dot)
        margins.append(margin)
    union = margins[0]
    for i,margin in enumerate(margins[1:],1):
        union = math_node('MAXIMUM','fixed union%d' % i,union,margin)
    inset = math_node('SUBTRACT','floating point inset',union,BASE.INSET_DOT)
    clipped = math_node('MAXIMUM','asin lower domain',inset,-1.)
    clipped = math_node('MINIMUM','asin upper domain',clipped,1.)
    angle = math_node('ARCSINE','signed angular margin',clipped)
    feather = nodes.new('ShaderNodeMapRange'); feather.name = PREFIX+'plateau and inferred apron'
    feather.clamp = True; feather.interpolation_type = 'SMOOTHSTEP'
    for key,value in {'From Min':-math.radians(PLATEAU_PADDING_DEGREES+OUTWARD_APRON_DEGREES),
                      'From Max':-math.radians(PLATEAU_PADDING_DEGREES),'To Min':0.,'To Max':1.}.items():
        feather.inputs[key].default_value = value
    links.new(angle,feather.inputs['Value'])
    weight = math_node('MULTIPLY','same lower-world horizon',feather.outputs['Result'],horizon)
    links.new(weight,shared.inputs[0])
    expected_links = list(old_links); expected_links.remove(removed)
    if ([_node_record(n) for n in old_nodes] != old_records or _links_record(links,old_nodes) != expected_links
            or _object_snapshot(scene) != protected_objects
            or [_graph_record(m.node_tree,_node_record) for m in bpy.data.materials] != protected_materials
            or _graph_record(scene.node_tree,_node_record) != protected_compositor
            or tuple(tuple(x.as_pointer() for x in group) for group in
                     (bpy.data.images,bpy.data.materials,bpy.data.meshes,bpy.data.lights)) != resources
            or (scene.view_settings.view_transform,scene.view_settings.look,scene.view_settings.exposure,scene.view_settings.gamma) != view
            or len(nodes)-len(old_nodes) != 85):
        raise RuntimeError('Joint sky support changed protected production state')
    reachable,stack = set(),[output]
    while stack:
        node = stack.pop()
        if node in reachable: continue
        reachable.add(node); stack.extend(link.from_node for socket in node.inputs for link in socket.links)
    if any(node.type == 'LIGHT_PATH' for node in reachable):
        raise RuntimeError('Joint field must remain one field for every ray family')
    return {'schema':VERSION,'applied':True,'frame':int(frame),'shot':8,
            'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'profile_sha256':DATA_SHA256,
            'camera_module_sha256':data['camera_module_sha256'],'camera_profile_sha256':CAMERA.DATA_SHA256,
            'base_K_receipt_sha256':hashlib.sha256(json.dumps(constructed,sort_keys=True).encode()).hexdigest(),
            'base_K_inward_support_superseded':True,'support_key_frames':data['support_key_frames'],
            'support_world_fixed_across_shot':True,'same_field_all_ray_families':True,
            'plateau_padding_degrees':PLATEAU_PADDING_DEGREES,'outward_inferred_apron_degrees':OUTWARD_APRON_DEGREES,
            'continuous_rotation_cover_bound_degrees':math.degrees(data['continuous_camera_rotation_cover_bound_rad']),
            'full_image_and_shutter_plateau':True,'prior_exact_outside_inferred_apron':True,
            'ten_RGB_F166_reanchor_cloud_prior_horizon_SUN_gain_exposure_preserved':True,
            'new_world_node_count':85,'new_images_meshes_materials_lights':0,
            'active_LightPath_count':0,'source_raster_or_AI_used':False,
            'status':'CANDIDATE_PENDING_NATIVE_EDGE_HOOD_ROAD_AND_MOTION_REVIEW',
            'visual_pass':False,'motion_pass':False}
