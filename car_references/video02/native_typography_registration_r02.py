"""Register caption contour and fill to one editable glyph basis.

The existing white caption defines text, font, projected size and position.
Its black offset contour uses precisely the same glyph transforms; only the
small camera-depth separation differs. This avoids fitting two different
font bounding boxes independently and exposing displaced counter shapes.
"""
from __future__ import annotations


def build_typography(scene, context):
    import bpy
    from mathutils import Matrix
    from native_typography_r01 import build_typography as original
    receipt = original(scene, context)
    if context['layout']['native_typography'].get('dialogue'):
        outline = bpy.data.objects['V02 dialogue outline']
        fill = bpy.data.objects['V02 dialogue']
        camera = scene.camera
        view = camera.matrix_world.inverted()
        old = outline.matrix_world.copy()
        outline_depth = -(view @ outline.matrix_world.translation).z
        fill_depth = -(view @ fill.matrix_world.translation).z
        if not 0 < fill_depth < outline_depth:
            raise ValueError('Caption contour must remain behind its actual fill')
        outline.matrix_world = camera.matrix_world @ Matrix.Scale(outline_depth / fill_depth, 4) @ view @ fill.matrix_world
        bpy.context.view_layer.update()
        receipt['contour_registration'] = {
            'revision': 'R02', 'shared_glyph_basis': True,
            'fill_text_font_size_and_projection_unchanged': True,
            'outline_camera_depth_m': outline_depth,
            'fill_camera_depth_m': fill_depth,
            'outline_transform_before': [list(row) for row in old],
            'outline_transform_after': [list(row) for row in outline.matrix_world],
            'motion_or_shutter_changed': False,
            'native_visual_pass': False,
        }
    receipt['schema'] = 'CAR_V02_NATIVE_TYPOGRAPHY_REGISTRATION_R02'
    return receipt
