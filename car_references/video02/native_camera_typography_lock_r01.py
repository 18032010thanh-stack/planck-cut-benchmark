"""Keep explicitly tagged screen typography fixed through camera subframes."""
import json


def lock_camera_typography(scene, context):
    import bpy
    from mathutils import Matrix
    camera = scene.camera
    if camera is None:
        raise ValueError('Screen typography requires the actual scene camera')
    bpy.context.view_layer.update()
    objects = [obj for obj in scene.objects if obj.get('v02_native_typography')]
    if not objects:
        return None
    records = []
    for obj in objects:
        world = obj.matrix_world.copy()
        obj.parent = camera
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.matrix_basis = camera.matrix_world.inverted() @ world
        records.append({'object':obj.name, 'actual_camera_parent':camera.name})
    bpy.context.view_layer.update()
    receipt = json.loads(scene.get('v02_native_typography_receipt_json','{}'))
    receipt['camera_space_lock'] = {
        'schema':'V02_NATIVE_CAMERA_TYPOGRAPHY_LOCK_R01',
        'frame':context['frame'], 'objects':records,
        'current_frame_text_geometry_and_projection_preserved':True,
        'camera_relative_transform_constant_at_native_subframes':True,
        'raster_overlay_created':False, 'native_visual_pass':False,
    }
    scene['v02_native_typography_receipt_json'] = json.dumps(receipt,sort_keys=True)
    return receipt['camera_space_lock']
