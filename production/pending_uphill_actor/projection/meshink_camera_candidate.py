"""Scoped calibration for Uphill's existing 540x960 meshink drawing convention.

No camera, drawing object, material or shared API changes. Enter after evaluating
one frame; finish its cels before leaving. Do not call meshink.camera() again
inside the scope: that original function would reset its old sensor-height unit.
"""
from contextlib import contextmanager
import math


@contextmanager
def calibrated_meshink(meshink, scene):
    """Yield calibration metadata while existing screen/cast/Cel use the right unit.

    Deliberately bounded to centered perspective, square pixels and a 9:16 full
    raster. Shifted, orthographic, panoramic, cropped and stereo views fail rather
    than silently adapting the renderer. The environment camera is read-only.
    """
    cam = scene.camera
    if cam is None or cam.data.type != 'PERSP':
        raise ValueError('Uphill meshink requires an active perspective camera')
    render = scene.render
    if abs(render.pixel_aspect_x-render.pixel_aspect_y) > 1e-8:
        raise ValueError('Uphill meshink requires square pixels')
    if abs(cam.data.shift_x) > 1e-8 or abs(cam.data.shift_y) > 1e-8:
        raise ValueError('Uphill meshink requires zero camera shift')
    if render.use_border or render.use_multiview:
        raise ValueError('Uphill meshink requires an uncropped, non-stereo raster')
    frame = cam.data.view_frame(scene=scene)
    if any(v.z >= -1e-12 for v in frame):
        raise ValueError('Invalid perspective view frame')
    xs = [v.x/-v.z for v in frame]
    ys = [v.y/-v.z for v in frame]
    left, right, bottom, top = min(xs), max(xs), min(ys), max(ys)
    unit_x, unit_y = (right-left)/540., (top-bottom)/960.
    if not all(math.isfinite(v) and v > 0 for v in (unit_x, unit_y)):
        raise ValueError('Invalid view-frame scale')
    scale = max(unit_x, unit_y)
    if abs(unit_x-unit_y) > scale*1e-6:
        raise ValueError('Camera aspect is incompatible with meshink 540x960')
    if max(abs(left+right), abs(bottom+top)) > scale*1e-5:
        raise ValueError('View frame is not centered on the meshink origin')
    keys = ('scene', 'C', 'M', 'T', 'eye', 'unit')
    missing = object()
    previous = {key:getattr(meshink, key, missing) for key in keys}
    try:
        meshink.camera(scene)
        original_unit = meshink.unit
        meshink.unit = (unit_x+unit_y)*.5
        yield {'drawing_size':[540,960], 'unit':meshink.unit,
               'unit_x':unit_x, 'unit_y':unit_y,
               'original_unit':original_unit,
               'correction_ratio':meshink.unit/original_unit,
               'sensor_fit':cam.data.sensor_fit,
               'camera':cam.name, 'frame':scene.frame_current}
    finally:
        for key, value in previous.items():
            if value is missing:
                if hasattr(meshink, key):
                    delattr(meshink, key)
            else:
                setattr(meshink, key, value)
