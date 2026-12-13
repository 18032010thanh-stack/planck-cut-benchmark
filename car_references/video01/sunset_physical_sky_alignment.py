"""S08 physical Nishita direction aligned to its actual native SUN only.

Actual R12G166/181 has one explicit SUN and a hidden emissive solar mesh.
Its physical Nishita still uses elevation9deg/RNA rotation130deg, while
the actual SUN points from(-549,869,101). With pinned Blender4.3.2's RNA
azimuth convention these describe different solar hemispheres. This helper
fixes that physical inconsistency without tuning paint to compensate for it.

The active camera-sky branch is already independently authored and must stay
unchanged. Clone the physical Nishita node, keep all atmospheric parameters,
disc-disabled state and strength, and derive only its angular coordinates
from the actual SUN. No native render is permitted on the local host.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

VERSION = 'V01_S08_PHYSICAL_NISHITA_ACTUAL_SUN_ALIGNMENT_R01'
FRAME_RANGE = (144, 185)
PHYSICAL_BACKGROUND = 'Low sunset sky lighting'
ALIGNED_NODE = 'S08 physical Nishita aligned to actual SUN'
PRIMARY_SOURCES = (
    'https://github.com/blender/blender/blob/v4.3.2/intern/cycles/scene/shader_nodes.cpp',
    'https://github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/svm/sky.h',
)
SKY_PROPERTIES = ('sky_type','sun_direction','turbidity','ground_albedo',
                  'sun_disc','sun_size','sun_intensity','sun_elevation',
                  'sun_rotation','altitude','air_density','dust_density','ozone_density')


def _unit(vector):
    values=tuple(float(v) for v in vector)
    length=math.sqrt(sum(v*v for v in values))
    if len(values)!=3 or not all(math.isfinite(v) for v in values) or length<=1e-12:
        raise ValueError('Physical SUN source must be a finite nonzero3D direction')
    return tuple(v/length for v in values)


def nishita_world_source(elevation, rna_rotation):
    """Pinned4.3.2 convention: world azimuth = pi/2 - RNA rotation."""
    c=math.cos(elevation)
    return (c*math.sin(rna_rotation),c*math.cos(rna_rotation),math.sin(elevation))


def alignment_profile(source_direction):
    source=_unit(source_direction)
    elevation=math.asin(max(-1.,min(1.,source[2])))
    azimuth=math.atan2(source[1],source[0])%math.tau
    rotation=(math.pi/2-azimuth)%math.tau
    reconstructed=nishita_world_source(elevation,rotation)
    error=math.sqrt(sum((a-b)**2 for a,b in zip(source,reconstructed)))
    if error>1e-12:
        raise RuntimeError('Nishita angular parameterization failed its direction equality')
    return {'source_direction':source,'elevation_radians':elevation,
            'world_azimuth_radians':azimuth,'nishita_RNA_rotation_radians':rotation,
            'reconstructed_world_source':reconstructed,'pure_vector_error':error}


def _value(v):
    if v is None or isinstance(v,(str,int,float,bool)):return v
    try:return list(v)
    except TypeError:return str(v)


def _node_record(node):
    result={'name':node.name,'type':node.bl_idname,
            'inputs':[(i,s.name,_value(s.default_value)) for i,s in enumerate(node.inputs)
                      if hasattr(s,'default_value')]}
    for name in SKY_PROPERTIES+('operation','blend_type','vector_type','interpolation_type','clamp','data_type','mode'):
        if hasattr(node,name):result[name]=_value(getattr(node,name))
    if hasattr(node,'image') and node.image:
        result['image']=[node.image.as_pointer(),node.image.name,node.image.filepath]
    if hasattr(node,'color_ramp'):
        result['color_ramp']={'interpolation':node.color_ramp.interpolation,
            'elements':[(e.position,list(e.color)) for e in node.color_ramp.elements]}
    return result


def _camera_branch_fingerprint(background, links):
    selected=set();stack=[background]
    while stack:
        node=stack.pop()
        if node in selected:continue
        selected.add(node)
        for socket in node.inputs:
            stack.extend(link.from_node for link in socket.links)
    record={'nodes':sorted((_node_record(n) for n in selected),key=lambda r:r['name']),
            'links':sorted((l.from_node.name,l.from_socket.identifier,
                            l.to_node.name,l.to_socket.identifier) for l in links
                           if l.from_node in selected and l.to_node in selected)}
    return hashlib.sha256(json.dumps(record,sort_keys=True).encode()).hexdigest(),selected,record


def _object_snapshot(scene):
    return {o.as_pointer():(o.data.as_pointer() if o.data else None,
               tuple(v for row in o.matrix_world for v in row),
               tuple(s.material.as_pointer() if s.material else None for s in o.material_slots),
               o.hide_render,tuple(getattr(o,k,None) for k in
               ('visible_camera','visible_shadow','visible_diffuse','visible_glossy',
                'visible_transmission','visible_volume_scatter')))
            for o in scene.objects}


def refine_sunset_physical_sky(frame):
    """Call immediately after refine_sunset_sky(camera), only for shot8.

    Out-of-scope integer frames are no-ops before importing bpy. WithinS08,
    absence of the expected separated graph is an error, not a fallback.
    """
    if isinstance(frame,bool) or not math.isfinite(float(frame)) or int(frame)!=float(frame):
        raise ValueError('S08 physical-sky frame must be a finite reference integer')
    frame=int(frame)
    if not FRAME_RANGE[0]<=frame<=FRAME_RANGE[1]:
        return {'schema':VERSION,'applied':False,'frame':frame,
                'reason':'Outside S08 frames144–185','scene_mutated':False}

    import bpy
    from mathutils import Vector
    scene=bpy.context.scene;world=scene.world
    if not world or not world.use_nodes or not scene.camera:
        raise RuntimeError('S08 physical alignment requires its built world and camera')
    nodes,links=world.node_tree.nodes,world.node_tree.links
    if nodes.get(ALIGNED_NODE):
        raise RuntimeError('S08 physical sky alignment was already applied')
    physical=nodes.get(PHYSICAL_BACKGROUND)
    camera_background=nodes.get('Background')
    if not physical or physical.type!='BACKGROUND' or not camera_background:
        raise RuntimeError('Expected the separated S08 physical/camera backgrounds')
    incoming=list(physical.inputs['Color'].links)
    if len(incoming)!=1 or incoming[0].from_node.type!='TEX_SKY':
        raise RuntimeError('Physical S08 background no longer receives its direct Nishita')
    original=incoming[0].from_node
    if original.sky_type!='NISHITA' or original.sun_disc or original.inputs['Vector'].is_linked:
        raise RuntimeError('Expected S08 disc-disabled, unmapped physical Nishita')
    output=next((n for n in nodes if n.type=='OUTPUT_WORLD' and n.is_active_output),None)
    if not output or len(output.inputs['Surface'].links)!=1:
        raise RuntimeError('S08 world output changed')
    split=output.inputs['Surface'].links[0].from_node
    if (split.type!='MIX_SHADER' or len(split.inputs[1].links)!=1 or
            split.inputs[1].links[0].from_node!=physical or
            len(split.inputs[2].links)!=1 or split.inputs[2].links[0].from_node!=camera_background or
            len(split.inputs[0].links)!=1 or
            split.inputs[0].links[0].from_socket.name!='Is Camera Ray'):
        raise RuntimeError('S08 light-path split differs from the reviewed graph')
    suns=[o for o in scene.objects if o.type=='LIGHT' and o.data.type=='SUN']
    if len(suns)!=1 or suns[0].name!='Directional sunlight':
        raise RuntimeError('S08 must retain its one actual named SUN')
    sun=suns[0];bpy.context.view_layer.update()
    source=-(sun.matrix_world.to_3x3()@Vector((0,0,-1))).normalized()
    profile=alignment_profile(source)
    before_hash,camera_nodes,camera_record=_camera_branch_fingerprint(camera_background,links)
    if original in camera_nodes:
        raise RuntimeError('Camera branch still shares the physical Nishita; refine camera sky first')
    original_before=_node_record(original)
    old_direction=nishita_world_source(original.sun_elevation,original.sun_rotation)
    objects_before=_object_snapshot(scene)
    materials_before=tuple(m.as_pointer() for m in bpy.data.materials)
    images_before=tuple(i.as_pointer() for i in bpy.data.images)
    camera=scene.camera
    camera_before=(tuple(v for row in camera.matrix_world for v in row),camera.data.lens,
                   camera.data.shift_x,camera.data.shift_y,camera.data.sensor_fit,
                   camera.data.sensor_width,camera.data.sensor_height)
    sun_before=(tuple(v for row in sun.matrix_world for v in row),sun.data.energy,
                tuple(sun.data.color),sun.data.angle)
    view_before=(scene.view_settings.exposure,scene.view_settings.view_transform,
                 scene.view_settings.look,scene.view_settings.gamma)
    strength_before=physical.inputs['Strength'].default_value

    aligned=nodes.new('ShaderNodeTexSky');aligned.name=ALIGNED_NODE
    for name in SKY_PROPERTIES:
        if hasattr(original,name):setattr(aligned,name,getattr(original,name))
    aligned.inputs['Vector'].default_value=original.inputs['Vector'].default_value
    aligned.sun_elevation=profile['elevation_radians']
    aligned.sun_rotation=profile['nishita_RNA_rotation_radians']
    links.new(aligned.outputs['Color'],physical.inputs['Color'])
    native_source=nishita_world_source(aligned.sun_elevation,aligned.sun_rotation)
    native_error=math.sqrt(sum((a-b)**2 for a,b in zip(source,native_source)))
    if native_error>2e-6:
        raise RuntimeError('Native Nishita float storage fails actual-SUN alignment')
    after_hash,_,_= _camera_branch_fingerprint(camera_background,links)
    if (before_hash!=after_hash or _node_record(original)!=original_before or
            _object_snapshot(scene)!=objects_before or
            tuple(m.as_pointer() for m in bpy.data.materials)!=materials_before or
            tuple(i.as_pointer() for i in bpy.data.images)!=images_before or
            camera_before!=(tuple(v for row in camera.matrix_world for v in row),camera.data.lens,
                camera.data.shift_x,camera.data.shift_y,camera.data.sensor_fit,
                camera.data.sensor_width,camera.data.sensor_height) or
            sun_before!=(tuple(v for row in sun.matrix_world for v in row),sun.data.energy,
                         tuple(sun.data.color),sun.data.angle) or
            view_before!=(scene.view_settings.exposure,scene.view_settings.view_transform,
                         scene.view_settings.look,scene.view_settings.gamma) or
            physical.inputs['Strength'].default_value!=strength_before):
        raise RuntimeError('S08 physical-sky alignment changed a protected scene property')
    dot=max(-1.,min(1.,sum(a*b for a,b in zip(old_direction,source))))
    receipt={'schema':VERSION,'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'frame':frame,'applied':True,'source_direction_from_actual_SUN':list(source),
        'physical_sky_before_source_direction':list(old_direction),
        'before_angular_separation_degrees':math.degrees(math.acos(dot)),
        'aligned_profile':profile,'native_world_source':list(native_source),
        'native_vector_error':native_error,'physical_background_strength_unchanged':strength_before,
        'physical_solar_disc_enabled':aligned.sun_disc,
        'camera_branch_sha256_before':before_hash,'camera_branch_sha256_after':after_hash,
        'camera_branch_nodes_unchanged':len(camera_record['nodes']),
        'camera_geometry_materials_images_SUN_exposure_preserved':True,
        'new_world_nodes':1,'new_scene_objects':0,'new_materials':0,'primary_sources':list(PRIMARY_SOURCES),
        'status':'PHYSICAL_DIRECTION_CANDIDATE_PENDING_NATIVE_S08_HIGHLIGHT_AND_MOTION_QA',
        'limits':['Fixes a demonstrated direction inconsistency, not a proven complete cause of white paint.',
                  'Shared BRDF and per-scene reflection balance still need component-pass evidence.',
                  'No camera sky, material, SUN intensity/colour/softness or exposure tuning is included.']}
    scene['sunset_physical_sky_alignment_json']=json.dumps(receipt,sort_keys=True)
    return receipt
