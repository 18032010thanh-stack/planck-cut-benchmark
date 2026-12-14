"""Bounded native 2D exposure smear for measured Dream House turns.

Only the already-rendered own-frame foreground is sampled. The analytic field
is not a picture or an actor replacement. Blender samples premultiplied RGBA;
RGB and alpha receive identical normalized weights. No background is sampled.
All actual compositing is gated by the caller to GitHub Actions.
"""
from __future__ import annotations
import math

VERSION = 's05-turn-smear-v1'
# Source 540x960 coordinate system. A continuous source-guided upper-body
# motion field, tapering to an exact held lower torso at71 and7.5px at79.
PROFILES = {
    71: dict(sharp_weight=.28, knots=[
        [0, 0, 0], [520, 0, 0], [565, 28, 1.5], [655, 35, 3.5],
        [705, 36, 3.5], [765, 27, 2.5], [810, 18, 1.5],
        [855, 0, 0], [960, 0, 0]]),
    79: dict(sharp_weight=.22, knots=[
        [0, 0, 0], [520, 0, 0], [565, 6, .5], [645, 9, 1.],
        [700, 54, 3.8], [755, 42, 4.], [805, 35, 3.],
        [855, 13, 1.], [885, 7.5, .5], [960, 7.5, .5]]),
}
SAMPLES = 33


def validate_row(row):
    if 'foreground_smear' not in row:
        return
    assert row['foreground_smear'] == VERSION, 'Unknown native foreground smear'
    assert row.get('recipe') == 'layers' and row['frame'] in PROFILES
    assert row['foreground']['scene'] == row['background']['scene'] == 'S05'
    assert row['foreground']['frame'] == row['background']['frame'] == row['frame']
    assert row['foreground']['pass'] == 'foreground'
    assert row['background']['pass'] == 'background'


def field_arrays(frame, width=1080, height=1920):
    """Numeric displacement data only, Blender's bottom-up pixel convention."""
    import numpy as np
    p = PROFILES[frame]
    # Use pixel centers, source coordinates from the image top.
    y = (height - np.arange(height, dtype=np.float64) - .5) * 960 / height
    k = np.asarray(p['knots'], dtype=np.float64)
    right = np.searchsorted(k[:, 0], y, side='right').clip(1, len(k)-1)
    left = right-1
    u = ((y-k[left,0])/(k[right,0]-k[left,0])).clip(0,1)
    u = u*u*(3-2*u)
    dx = k[left,1]*(1-u)+k[right,1]*u
    dy = k[left,2]*(1-u)+k[right,2]*u
    pixels = np.zeros((height,width,4),dtype=np.float32)
    pixels[:,:,0] = (dx * width/540)[:,None]
    # Source downward direction becomes negative Blender Y.
    pixels[:,:,1] = (-dy * height/960)[:,None]
    pixels[:,:,3] = 1.
    return pixels


def compose(tree, foreground_socket, frame, width=1080, height=1920):
    """Return a premultiplied color socket; creating nodes does not render."""
    import bpy
    if frame not in PROFILES:
        return foreground_socket
    prefix = f'MasterS05SmearF{frame:04d}'
    previous = bpy.data.images.get(prefix+'Field')
    if previous is not None:
        bpy.data.images.remove(previous)
    field = bpy.data.images.new(prefix+'Field', width=width, height=height,
                                alpha=True, float_buffer=True)
    field.colorspace_settings.name = 'Non-Color'
    field.alpha_mode = 'CHANNEL_PACKED'
    field.pixels.foreach_set(field_arrays(frame,width,height).ravel())
    field.update()
    def node(kind):
        n=tree.nodes.new('CompositorNode'+kind);n.label=prefix;return n
    def link(value, n, slot):
        if hasattr(value,'node'):
            tree.links.new(value,n.inputs[slot])
        else:
            n.inputs[slot].default_value=value
    def math_node(op,a,b):
        n=node('Math');n.operation=op;link(a,n,0);link(b,n,1);return n.outputs[0]
    field_node=node('Image');field_node.image=field
    total = [None]*4
    sharp = PROFILES[frame]['sharp_weight']
    weights = [sharp]+[(1-sharp)/(SAMPLES-1)]*(SAMPLES-1)
    for i,w in enumerate(weights):
        sample=foreground_socket
        if i:
            d=node('Displace');link(foreground_socket,d,0);link(field_node.outputs[0],d,1)
            d.inputs[2].default_value=i/(SAMPLES-1)
            d.inputs[3].default_value=i/(SAMPLES-1)
            sample=d.outputs[0]
        split=node('SeparateColor');split.mode='RGB';link(sample,split,0)
        for c in range(4):
            contribution=math_node('MULTIPLY',split.outputs[c],w)
            total[c]=contribution if total[c] is None else math_node('ADD',total[c],contribution)
    combined=node('CombineColor');combined.mode='RGB'
    for c in range(4):link(total[c],combined,c)
    return combined.outputs[0]


def evidence():
    return dict(version=VERSION,frames=sorted(PROFILES),samples=SAMPLES,
        profiles=PROFILES,alpha='PREMULTIPLIED_RGBA_IDENTICAL_NORMALIZED_WEIGHTS',
        coordinate_contract='Continuous analytic source540x960 height field; no source image input',
        source_measurement='S05_RED_EDGE_SPREAD; nonuniform upperbody smear71/79',
        inference='Field interpolation/kernel weights are bounded20percent inference; native canary required',
        unchanged_other_frames=True,visual_gate='NATIVE_GITHUB_OPTICAL_PENDING')
