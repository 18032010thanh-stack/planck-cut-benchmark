"""S09/S10 candidate: one warm key with the original camera sky retained.

R07's overcast branch lit the car with the licensed HDR's very bright solar
region, a Nishita disc and a separate SUN.  That is a cross-material cause of
the pale paint / polished optics and rims.  This helper changes only the two
mall-lot shots.  It does not change exposure, camera, car or paint materials.

The key azimuth is a bounded visual hypothesis: F191-F200 casts its visible
ground shadow toward screen-left and lights the driver side more than the
front fascia; S10's passenger-side face remains darker.  The azimuth is fixed
in world space, never camera-parented.  Actual F195/F210 is required for QA.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path


VERSION='V01_MALL_ONE_KEY_LIGHTING_R01'
HDR_SHA256='5244534e9cf5b606f2ff513aa00ddb161b0a4826ffd88a0d3bd03ac29247d198'
HDR_CAP_LINEAR=1.2
BACKGROUND_STRENGTH=.42
HDR_WEIGHT=.78
HDR_TINT=(1.,.93,.82,1.)
# Source S09 camera's horizontal right points (.8395008,.5433584). The
# observed visible shadow extends toward its negative direction. This pins
# the candidate azimuth without a new camera or per-shot direction switch.
KEY_SOURCE_AZIMUTH_RADIANS=math.atan2(.5433584,.8395008)
# The existing dominant HDR solar region is at 47.9004 degrees. Retaining
# that elevation for the single key also keeps the S10 projected hood shadow
# near its observed low-frame extent; the old explicit SUN's actual40.404deg
# would extend that candidate shadow beyond the lower image boundary.
KEY_ELEVATION_RADIANS=math.radians(47.900390625)
KEY_DIRECTION_STATUS='INFERRED_FROM_S09_SHADOW_AND_S09_S10_PANEL_ILLUMINATION_PENDING_NATIVE_QA'


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def key_ray_from_previous(previous):
    """Validate the old key, then return the one fixed world-space candidate."""
    length=math.sqrt(sum(float(x)**2 for x in previous))
    old=tuple(float(x)/length for x in previous)
    if old[2]>=0:raise ValueError('Mall key must point down to the ground')
    horizontal=math.cos(KEY_ELEVATION_RADIANS)
    return (-horizontal*math.cos(KEY_SOURCE_AZIMUTH_RADIANS),
            -horizontal*math.sin(KEY_SOURCE_AZIMUTH_RADIANS),-math.sin(KEY_ELEVATION_RADIANS))


def _value(value):
    if isinstance(value,(str,float,int,bool)) or value is None:return value
    try:return list(value)
    except TypeError:return str(value)


def _node_record(node):
    result={'name':node.name,'type':node.bl_idname,
        'inputs':{str(index)+':'+socket.name:_value(socket.default_value)
                  for index,socket in enumerate(node.inputs) if hasattr(socket,'default_value')}}
    for name in ('sky_type','sun_disc','sun_size','sun_intensity','sun_elevation',
                 'sun_rotation','altitude','air_density','dust_density','ozone_density',
                 'operation','blend_type','projection','vector_type'):
        if hasattr(node,name):result[name]=_value(getattr(node,name))
    if hasattr(node,'image') and node.image:
        result['image']={'name':node.image.name,'filepath':node.image.filepath,
                         'colorspace':node.image.colorspace_settings.name}
    return result


def refine_mall_lighting(shot):
    """Call after setup_lighting for S09/S10; return a JSON-safe receipt."""
    if isinstance(shot,str):shot=int(shot.rsplit('S',1)[-1])
    if shot not in {9,10}:
        return {'schema':VERSION,'applied':False,'shot':shot,
                'reason':'Only S09/S10 mall-lot lighting is authorized','scene_mutated':False}
    import bpy
    from mathutils import Vector
    scene=bpy.context.scene;world=scene.world
    if not world or not world.use_nodes or world.name!='Car reference world':
        raise RuntimeError('Expected the original mall world from common.setup_lighting')
    tree=world.node_tree;nodes,links=tree.nodes,tree.links
    # clear_scene rebuilds world nodes but can retain scene ID properties;
    # inspect this graph rather than treating an old receipt as a mutation.
    if nodes.get('Mall physical sky versus unchanged camera sky'):
        raise RuntimeError('Mall physical-light refinement was already applied to this graph')
    outputs=[n for n in nodes if n.type=='OUTPUT_WORLD']
    backgrounds=[n for n in nodes if n.type=='BACKGROUND']
    skies=[n for n in nodes if n.type=='TEX_SKY']
    environments=[n for n in nodes if n.type=='TEX_ENVIRONMENT']
    if tuple(map(len,(outputs,backgrounds,skies,environments)))!=(1,1,1,1):
        raise RuntimeError('Mall world structure differs from the reviewed R07 overcast graph')
    output,original_bg,original_sky,environment=outputs[0],backgrounds[0],skies[0],environments[0]
    if (len(output.inputs['Surface'].links)!=1 or
        output.inputs['Surface'].links[0].from_node!=original_bg or
        original_sky.sky_type!='NISHITA' or not original_sky.sun_disc or
        abs(original_bg.inputs['Strength'].default_value-BACKGROUND_STRENGTH)>1e-6):
        raise RuntimeError('Mall world does not have the expected unfixed physical sky branch')
    image=environment.image
    path=Path(bpy.path.abspath(image.filepath)) if image else None
    if path is None or not path.is_file() or _sha(path)!=HDR_SHA256:
        raise RuntimeError('Mall HDR differs from the measured licensed source')
    suns=[obj for obj in scene.objects if obj.type=='LIGHT' and obj.data.type=='SUN']
    if len(suns)!=1 or suns[0].name!='Directional sunlight':
        raise RuntimeError('Expected the single declared native SUN in the mall scene')
    sun=suns[0]
    if abs(sun.data.energy-1.4)>1e-6 or max(abs(a-b) for a,b in zip(sun.data.color,(1,.94,.8)))>1e-6:
        raise RuntimeError('Mall SUN energy/color no longer match the audited overcast mode')
    bpy.context.view_layer.update()
    previous_ray=(sun.matrix_world.to_3x3()@Vector((0,0,-1))).normalized()
    expected=Vector((.8,-.45,-math.tan(math.radians(38)))).normalized()
    if (previous_ray-expected).length>1e-5:
        raise RuntimeError('Mall SUN orientation differs from the reviewed source before refinement')
    new_ray=Vector(key_ray_from_previous(previous_ray))
    old_objects={obj:tuple(v for row in obj.matrix_world for v in row)
                 for obj in scene.objects if obj!=sun}
    sun_before={'ray_direction':list(previous_ray),'energy':float(sun.data.energy),
                'color':list(sun.data.color),'angle_radians':float(sun.data.angle)}
    camera_before=(scene.camera,tuple(v for row in scene.camera.matrix_world for v in row)) if scene.camera else None
    view_before=(scene.view_settings.exposure,scene.view_settings.view_transform,
                 scene.view_settings.look,scene.view_settings.gamma)
    original_nodes=list(nodes)
    original_records=[_node_record(n) for n in original_nodes]
    def internal_links():
        return sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier)
                      for l in links if l.from_node in original_nodes and l.to_node in original_nodes
                      and not (l.to_node==output and l.to_socket==output.inputs['Surface']))
    old_links=internal_links()

    cap=nodes.new('ShaderNodeVectorMath');cap.name='Mall physical HDR solar cap only'
    cap.operation='MINIMUM';cap.inputs[1].default_value=(HDR_CAP_LINEAR,)*3
    links.new(environment.outputs['Color'],cap.inputs[0])
    tint=nodes.new('ShaderNodeMixRGB');tint.name='Mall physical HDR original warm tint'
    tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1.
    tint.inputs[2].default_value=HDR_TINT
    links.new(cap.outputs['Vector'],tint.inputs[1])
    sky=nodes.new('ShaderNodeTexSky');sky.name='Mall physical Nishita sky without duplicate disc'
    for name in ('sky_type','sun_direction','turbidity','ground_albedo','sun_size','sun_intensity',
                 'sun_elevation','sun_rotation','altitude','air_density','dust_density','ozone_density'):
        if hasattr(original_sky,name):setattr(sky,name,getattr(original_sky,name))
    sky.sun_disc=False
    sky.sun_elevation=math.asin(-new_ray.z)
    # Blender 4.3.2 reverses the RNA rotation before evaluating geographic
    # azimuth rotation+pi/2. Thus RNA rotation=pi/2-world_azimuth.
    sky.sun_rotation=(math.pi/2-KEY_SOURCE_AZIMUTH_RADIANS)%math.tau
    ambient=nodes.new('ShaderNodeMixRGB');ambient.name='Mall physical bounded ambient sky'
    ambient.blend_type='MIX';ambient.inputs[0].default_value=1-HDR_WEIGHT
    links.new(tint.outputs['Color'],ambient.inputs[1]);links.new(sky.outputs['Color'],ambient.inputs[2])
    physical=nodes.new('ShaderNodeBackground');physical.name='Mall physical lighting without duplicated suns'
    physical.inputs['Strength'].default_value=BACKGROUND_STRENGTH
    links.new(ambient.outputs['Color'],physical.inputs['Color'])
    rays=nodes.new('ShaderNodeLightPath');rays.name='Mall original sky remains visible to camera'
    mix=nodes.new('ShaderNodeMixShader');mix.name='Mall physical sky versus unchanged camera sky'
    links.new(rays.outputs['Is Camera Ray'],mix.inputs[0])
    links.new(physical.outputs['Background'],mix.inputs[1])
    links.new(original_bg.outputs['Background'],mix.inputs[2])
    links.new(mix.outputs[0],output.inputs['Surface'])
    sun.rotation_euler=new_ray.to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    if [_node_record(n) for n in original_nodes]!=original_records or internal_links()!=old_links:
        raise RuntimeError('Mall light repair changed original camera-sky nodes or their internal links')
    for obj,matrix in old_objects.items():
        if tuple(v for row in obj.matrix_world for v in row)!=matrix:
            raise RuntimeError('Mall light repair moved another scene object')
    if camera_before and (scene.camera!=camera_before[0] or
        tuple(v for row in scene.camera.matrix_world for v in row)!=camera_before[1]):
        raise RuntimeError('Mall light repair changed the camera')
    if view_before!=(scene.view_settings.exposure,scene.view_settings.view_transform,
                     scene.view_settings.look,scene.view_settings.gamma):
        raise RuntimeError('Mall light repair changed color management or exposure')
    if (sun.data.energy!=sun_before['energy'] or list(sun.data.color)!=sun_before['color'] or
        sun.data.angle!=sun_before['angle_radians']):
        raise RuntimeError('Mall light repair altered the retained SUN power, color or softness')
    after_ray=(sun.matrix_world.to_3x3()@Vector((0,0,-1))).normalized()
    if (after_ray-new_ray).length>1e-6:raise RuntimeError('Mall key direction assignment failed')
    receipt={'schema':VERSION,'applied':True,'shot':shot,'module_sha256':_sha(__file__),
        'status':'CANDIDATE_PENDING_NATIVE_F195_F210_MATERIAL_AND_SHADOW_QA',
        'hdr_source_sha256':HDR_SHA256,'physical_hdr_channel_cap':HDR_CAP_LINEAR,
        'original_camera_world_graph_preserved':True,'original_camera_graph_nodes':len(original_nodes),
        'original_camera_graph_internal_links':len(old_links),
        'physical_background_strength':BACKGROUND_STRENGTH,'hdr_weight':HDR_WEIGHT,
        'physical_nishita_disc_enabled':False,'original_camera_nishita_disc_enabled':original_sky.sun_disc,
        'physical_nishita_elevation_degrees':math.degrees(sky.sun_elevation),
        'physical_nishita_RNA_rotation_degrees':math.degrees(sky.sun_rotation),
        'key_before':sun_before,'key_after':{'ray_direction':list(after_ray),
            'energy':float(sun.data.energy),'color':list(sun.data.color),'angle_radians':float(sun.data.angle)},
        'key_source_azimuth_degrees':math.degrees(KEY_SOURCE_AZIMUTH_RADIANS),
        'key_direction_status':KEY_DIRECTION_STATUS,'camera_and_exposure_unchanged':True,
        'car_geometry_and_materials_unchanged':True,'other_object_transform_count_preserved':len(old_objects),
        'other_modes_early_exit_without_scene_access':True,
        'limits':['Key azimuth is a source-shadow hypothesis, not recovered author lighting.',
            'The original camera sky is intentionally unchanged; its atmospheric appearance remains a separate quality item.',
            'The hood R03 candidate and dirty rim deposition are separate material changes.',
            'Native paired frames must verify shadows, deep-red paint, optics, rims and ground together.']}
    scene['mall_lighting_refinement_json']=json.dumps(receipt,sort_keys=True)
    return receipt
