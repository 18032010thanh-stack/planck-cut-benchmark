"""Reference-bound placement of existing, licensed workshop pipe assets.

The source meshes/materials are reused from the verified environment scene.
No original-video pixel, traced texture, or invented image plane is introduced.
"""
import bpy
from mathutils import Matrix, Vector

VERSION = 'rear-pipe-contact-03-candidate'


def _visible_range(obj, first=263, last=326):
    for frame, hidden in ((first-1,True),(first,False),(last,False),(last+1,True)):
        obj.hide_render=hidden;obj.keyframe_insert('hide_render',frame=frame)
    if obj.animation_data and obj.animation_data.action:
        for curve in obj.animation_data.action.fcurves:
            for key in curve.keyframe_points:key.interpolation='CONSTANT'


def _clone_group(scene, source, name, transform, first=263, last=326):
    parent=bpy.data.objects.new(name,None);scene.collection.objects.link(parent)
    parent['environment_asset_source']=source.name
    parent['environment_revision']=VERSION
    result=[]
    for original in [source,*source.children_recursive]:
        if original.type!='MESH':continue
        mesh=original.copy();mesh.animation_data_clear();mesh.parent=None
        mesh.name=name+'.'+original.name
        mesh.matrix_world=transform@original.matrix_world
        scene.collection.objects.link(mesh)
        world=mesh.matrix_world.copy();mesh.parent=parent;mesh.matrix_world=world
        mesh.hide_viewport=False;mesh.hide_set(False);mesh.visible_camera=True
        mesh['environment_asset_source']=original.name
        _visible_range(mesh,first,last);result.append(mesh)
    assert result, ('No source meshes for environment contact',source.name)
    return parent,result


def _hide_source(source):
    for obj in [source,*source.children_recursive]:
        if obj.animation_data and obj.animation_data.action:
            obj.animation_data.action=obj.animation_data.action.copy()
            for curve in list(obj.animation_data.action.fcurves):
                if curve.data_path=='hide_render':obj.animation_data.action.fcurves.remove(curve)
        obj.hide_render=True


def prepare_rear_pipe_contacts(scene):
    if scene.get('rear_pipe_contact_revision')==VERSION:return
    frame=scene.frame_current;scene.frame_set(306);bpy.context.view_layer.update()
    source=scene.objects['V4 observed cleanup pipe_riser']
    segment=scene.objects['V4 pipe_riser sourced steam_pipe_run_body.002']
    corners=[segment.matrix_world@Vector(c) for c in segment.bound_box]
    anchor=Vector(tuple((min(p[i] for p in corners)+max(p[i] for p in corners))*.5 for i in range(3)))
    # This imported GLB has geometry offset from its object origin. Bind the
    # actual mesh bounds, while preserving the sourced floor height and length.
    target=Vector((-1.69,12.80,anchor.z))
    transform=Matrix.Translation(target)@Matrix.Diagonal((1.8,1.8,1.,1.))@Matrix.Translation(-anchor)
    main,parts=_clone_group(scene,source,'EnvironmentMaster.PipeRiser',transform)
    secondary,_=_clone_group(scene,source,'EnvironmentMaster.SecondPipeRiser',Matrix.Translation((.32,0,0))@transform)
    _hide_source(source)
    bank_source=scene.objects['V4 observed cleanup pipe_bank']
    bank_mesh=scene.objects['V4 pipe_bank sourced steam_pipe_run_body']
    bank_anchor=bank_mesh.matrix_world.translation.copy()
    bank_target=Vector((-1.10,12.80,bank_anchor.z))
    bank_transform=Matrix.Translation(bank_target)@Matrix.Diagonal((.85,1.,1.45,1.))@Matrix.Translation(-bank_anchor)
    _clone_group(scene,bank_source,'EnvironmentMaster.LowPipeBank',bank_transform)
    _hide_source(bank_source)
    scene['rear_pipe_contact_revision']=VERSION
    scene.frame_set(frame);bpy.context.view_layer.update()
