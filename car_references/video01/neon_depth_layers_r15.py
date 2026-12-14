"""Bounded S14 depth/office-return candidate after actual AB270/273 review.

Two linked copies of the existing far storefronts bring their pale fin and
yellow arch in front of the tower shells. Every original registered group,
including both arches and all palms, remains unchanged. Copies retain their
closed 3D geometry and material data; no analytic light is duplicated.

One copied glazing material supplies a modest, height-bounded interior return
on two existing lower-office faces. Small bright window patches are untouched.
No camera, car, world shader, global car light, source raster or image is changed.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REVISION = 'V01_R15_S14_EXISTING_FACADE_DEPTH_LAYERS_R01'
REGISTERED_REVISION = 'V01_R14_S14_METRIC_CAMERA_STATIC_CONTEXT_R02'
REGISTERED_DATA_SHA256 = '341cb49f5aefe8c0a959cfb361e46885d369b65182bc5d00d572466e7970d383'

# Derived once from the retained source sign/apex observations at design
# frame273 and two explicit background building-height hypotheses. These
# matrices are fixed for the entire shot, not evaluated from the live camera.
INSTANCES = (
    {'source_group': 'shop_4', 'uniform_scale': .55,
     'matrix_world': ((.55,0.,0.,7.627347019740316),
                      (0.,.55,0.,88.06144079514628),
                      (0.,0.,.55,0.), (0.,0.,0.,1.)),
     'source_anchor_pixel1080': (584.,815.),
     'instance_shell_height_m': 4.18},
    {'source_group': 'shop_5', 'uniform_scale': .68,
     'matrix_world': ((.68,0.,0.,16.29338609098009),
                      (0.,.68,0.,79.75624133634471),
                      (0.,0.,.68,0.), (0.,0.,0.,1.)),
     'source_anchor_pixel1080': (698.,788.),
     'instance_shell_height_m': 6.936},
)
GLAZING_TARGETS = ('S14 tower visible side glazing 0',
                   'S14 tower front curtain wall 1')
OFFICE_RETURN = {
    'color_linear': (.32,.34,.32,1.),
    'maximum_strength': .25,
    'rise_world_z_m': (3.,5.),
    'fall_world_z_m': (13.,16.),
    'peak_channel_radiance': .085,
    'retained_small_window_patch_strength': 3.2,
}


def _matrix(obj):
    return tuple(float(v) for row in obj.matrix_world for v in row)


def _descendants(obj):
    result=[]
    for child in obj.children:
        result.append(child);result.extend(_descendants(child))
    return result


def _counts(bpy):
    return tuple(len(items) for items in (bpy.data.objects,bpy.data.meshes,
        bpy.data.materials,bpy.data.images,bpy.data.lights))


def _existing_state(scene):
    from .neon_registered_context_r14 import _geometry_signature
    result={}
    for obj in scene.objects:
        result[obj.name]={'world':_matrix(obj),'data':_geometry_signature(obj),
            'hidden':(obj.hide_render,obj.hide_viewport),
            'slots':tuple((slot.link,slot.material.name if slot.material else None)
                          for slot in obj.material_slots)}
    return result


def _copy_lower_office_return(scene):
    import bpy
    from .dirty_state_material_refinement import _material_proof
    targets=[];source=None
    for name in GLAZING_TARGETS:
        obj=scene.objects.get(name)
        if obj is None or obj.type!='MESH' or len(obj.material_slots)!=3:
            raise RuntimeError('S14 lower-office target changed: '+name)
        material=obj.material_slots[0].material
        if material is None or material.name!='S14 highrise unlit blue glazing':
            raise RuntimeError('S14 lower-office original glazing changed')
        if source is not None and source is not material:
            raise RuntimeError('S14 lower-office targets must share the original glass')
        source=material;targets.append(obj)
    source_proof=_material_proof(source)
    material=source.copy();material.name='S14 R15 limited lower office return'
    tree=material.node_tree;shader=tree.nodes.get('Principled BSDF')
    if (shader is None or shader.inputs['Emission Strength'].is_linked
            or shader.inputs['Emission Color'].is_linked):
        raise RuntimeError('S14 original lower glazing shader changed')
    original_strength=float(shader.inputs['Emission Strength'].default_value)
    original_color=tuple(shader.inputs['Emission Color'].default_value)
    if max(abs(c*original_strength) for c in original_color[:3])>1e-8:
        raise RuntimeError('S14 unlit glazing unexpectedly emits before R15')
    shader.inputs['Emission Color'].default_value=OFFICE_RETURN['color_linear']
    geometry=tree.nodes.new('ShaderNodeNewGeometry');geometry.name='R15 lower office fixed world position'
    xyz=tree.nodes.new('ShaderNodeSeparateXYZ');xyz.name='R15 lower office world height'
    tree.links.new(geometry.outputs['Position'],xyz.inputs[0])
    def ramp(name,interval,values):
        node=tree.nodes.new('ShaderNodeMapRange');node.name=name;node.clamp=True
        node.inputs['From Min'].default_value=interval[0]
        node.inputs['From Max'].default_value=interval[1]
        node.inputs['To Min'].default_value=values[0]
        node.inputs['To Max'].default_value=values[1]
        tree.links.new(xyz.outputs['Z'],node.inputs['Value'])
        return node.outputs['Result']
    rise=ramp('R15 lower office return rise',OFFICE_RETURN['rise_world_z_m'],(0.,1.))
    fall=ramp('R15 lower office return fall',OFFICE_RETURN['fall_world_z_m'],(1.,0.))
    mask=tree.nodes.new('ShaderNodeMath');mask.operation='MULTIPLY';mask.name='R15 bounded lower office band'
    tree.links.new(rise,mask.inputs[0]);tree.links.new(fall,mask.inputs[1])
    strength=tree.nodes.new('ShaderNodeMath');strength.operation='MULTIPLY';strength.name='R15 modest office interior return'
    tree.links.new(mask.outputs[0],strength.inputs[0]);strength.inputs[1].default_value=OFFICE_RETURN['maximum_strength']
    tree.links.new(strength.outputs[0],shader.inputs['Emission Strength'])
    material['r15_lower_office_return']=REVISION
    for obj in targets:
        obj.material_slots[0].link='OBJECT';obj.material_slots[0].material=material
    if _material_proof(source)!=source_proof:
        raise RuntimeError('S14 lower-office copy changed the shared original shader')
    return {'targets':GLAZING_TARGETS,'slot':0,'new_material':material.name,
        'source_material':source.name,'source_material_unchanged_sha256':source_proof,
        'parameters':OFFICE_RETURN,'bright_patch_slot_2_and_dim_slot_1_unchanged':True,
        'inference':'Bounded return from occupied lower offices, not recovered interior geometry or measured photometry.'}


def refine_neon_depth_layers(frame,shot):
    frame,shot=int(frame),int(shot)
    if shot!=14 or not 264<=frame<=276:
        return {'schema':REVISION,'applied':False,'reason':'Only S14'}
    import bpy
    from mathutils import Matrix
    from .neon_registered_context_r14 import profile,DATA_SHA256,_geometry_signature
    if DATA_SHA256!=REGISTERED_DATA_SHA256:
        raise RuntimeError('S14 depth layers require the frozen registered context')
    data=profile();scene=bpy.context.scene
    previous=scene.get('s14_depth_layers_r15_json')
    if previous:
        old=json.loads(previous)
        if scene.objects.get('S14 R15 instance shop_4') is None:
            del scene['s14_depth_layers_r15_json']
        elif old.get('frame_zero_based')==frame:
            return old
        else:raise RuntimeError('Rebuild the independent S14 frame before R15')
    bpy.context.view_layer.update()
    before=_existing_state(scene);counts_before=_counts(bpy)
    camera=scene.camera
    if camera is None:raise RuntimeError('Apply S14 depth layers after creating the locked camera')
    camera_before=(_matrix(camera),camera.data.lens,camera.data.shift_x,camera.data.shift_y,
        camera.data.dof.focus_distance,camera.data.dof.aperture_fstop)
    world_before=scene.world
    view_before=(scene.view_settings.view_transform,scene.view_settings.look,
                 scene.view_settings.exposure,scene.view_settings.gamma)
    created=[];instance_receipts=[];expected_world={}
    for recipe in INSTANCES:
        group=recipe['source_group'];prototype=scene.objects.get('S14 registered group '+group)
        if prototype is None or prototype.type!='EMPTY' or prototype.get('s14_registered_group')!=group:
            raise RuntimeError('S14 linked-instance prototype is missing: '+group)
        original_matrix=Matrix(data['groups'][group]['matrix_world_delta'])
        if max(abs(a-b) for ra,rb in zip(original_matrix,prototype.matrix_world) for a,b in zip(ra,rb))>2e-4:
            raise RuntimeError('S14 prototype registration changed before instancing')
        members=_descendants(prototype)
        if any(obj.type not in ('MESH','EMPTY','LIGHT') for obj in members):
            raise RuntimeError('S14 linked prototype has an unexpected object type')
        visible_geometry=[obj for obj in members if obj.type!='LIGHT']
        if not 20<=len(visible_geometry)<=40:
            raise RuntimeError('S14 bounded facade membership changed')
        controller=bpy.data.objects.new('S14 R15 instance '+group,None)
        scene.collection.objects.link(controller)
        controller.matrix_world=Matrix(recipe['matrix_world'])
        controller['s14_depth_instance_of']=group;created.append(controller)
        clones={}
        for obj in visible_geometry:
            clone=obj.copy();clone.name='S14 R15 '+group+' linked '+obj.name
            scene.collection.objects.link(clone);clones[obj]=clone;created.append(clone)
        for obj,clone in clones.items():
            if obj.parent is prototype:clone.parent=controller
            elif obj.parent in clones:clone.parent=clones[obj.parent]
            else:raise RuntimeError('S14 facade has an unsupported external parent')
            clone.matrix_parent_inverse=obj.matrix_parent_inverse.copy()
            clone.matrix_basis=obj.matrix_basis.copy()
            if clone.data is not obj.data or _geometry_signature(clone)!=before[obj.name]['data']:
                raise RuntimeError('S14 linked instance changed original geometry or material data')
            expected_world[clone]=Matrix(recipe['matrix_world'])@prototype.matrix_world.inverted()@obj.matrix_world
        instance_receipts.append(dict(recipe,original_group_unchanged=True,
            new_linked_objects=len(clones),excluded_analytic_lights=sum(obj.type=='LIGHT' for obj in members),
            expected_existing_source_anchor_uncertainty_px=12.))
    office=_copy_lower_office_return(scene)
    bpy.context.view_layer.update()
    max_error=max(max(abs(a-b) for ra,rb in zip(matrix,obj.matrix_world) for a,b in zip(ra,rb))
                  for obj,matrix in expected_world.items())
    if max_error>2e-4:raise RuntimeError('S14 linked-instance affine parity failed')
    after=_existing_state(scene)
    for obj in created:del after[obj.name]
    for name in GLAZING_TARGETS:
        actual=after[name]['slots'];expected=before[name]['slots']
        if actual[0]!=('OBJECT',office['new_material']) or actual[1:]!=expected[1:]:
            raise RuntimeError('S14 glazing changed undeclared material slots')
        after[name]['slots']=expected
    if after!=before:
        raise RuntimeError('S14 depth candidate changed an original registered group, arch, palm, car or camera')
    if _counts(bpy)!=(counts_before[0]+len(created),counts_before[1],counts_before[2]+1,counts_before[3],counts_before[4]):
        raise RuntimeError('S14 depth candidate added unexpected mesh/image/light data')
    if camera_before!=(_matrix(camera),camera.data.lens,camera.data.shift_x,camera.data.shift_y,
            camera.data.dof.focus_distance,camera.data.dof.aperture_fstop):
        raise RuntimeError('S14 camera or focus changed')
    if scene.world is not world_before or view_before!=(scene.view_settings.view_transform,
            scene.view_settings.look,scene.view_settings.exposure,scene.view_settings.gamma):
        raise RuntimeError('S14 world/exposure changed')
    receipt={'schema':REVISION,'applied':True,'frame_zero_based':frame,
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'registered_data_sha256':REGISTERED_DATA_SHA256,'evidence_run':'49315857121',
        'evidence_frames':[270,273],'instances':instance_receipts,'lower_office_return':office,
        'maximum_instance_matrix_error':max_error,'unchanged_matrix_error_limit':2e-4,
        'original_registered_groups_arches_palms_car_camera_and_global_lights_unchanged':True,
        'new_meshes_images_analytic_lights':0,'new_materials':1,'new_linked_objects_and_controllers':len(created),
        'fixed_world_all_frames':True,'source_reference_pixels_used':False,
        'inference':'Two existing closed facade modules at a nearer far-street depth. Hidden far-street curvature/foundation layout is not claimed recovered.',
        'status':'CANDIDATE_PENDING_NATIVE_270_273_276_AND_CONTINUOUS_S14',
        'visual_pass':False,'motion_pass':False}
    scene['s14_depth_layers_r15_json']=json.dumps(receipt,sort_keys=True)
    return receipt
