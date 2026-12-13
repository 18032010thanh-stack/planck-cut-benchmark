"""Native procedural tabletop optics, calibrated from source grain measurements.

The scene normalizes cut fragments into a fixed working scale. Compensate that
normalization in the table's world-space grain rather than allowing fitted
macro-camera distance changes to create abrupt changes of fiber density.
No image, movie, or screen-space texture is used.
"""
import bisect
import math
from mathutils import Vector

# frame, visible grain period at the foreground calibration ray, detail weight,
# soft-grain fraction. S180 is interpolated because the blade covers the ROI.
KEYS = {
    'strawberry': [
        (2,18.0,.85,.55), (30,18.07,.85,.55), (60,20.50,.85,.60),
        (90,22.65,1.0,.60), (108,27.85,1.3,.65), (120,34.04,.90,.85),
        (135,41.46,1.2,.85), (150,41.31,1.4,.85), (162,49.90,.65,.90),
        (168,52.77,.60,.90), (174,55.41,.60,.90), (195,64.09,.60,.92),
        (210,59.61,.60,.92), (240,73.04,.60,.94), (270,117.27,.50,.97),
        (300,121.05,.50,.98), (360,124.18,.40,1.0),
        (420,167.08,.25,1.0), (480,200.0,.10,1.0), (564,240.0,.02,1.0),
    ],
    'watermelon': [
        (222,20.0,1.0,0.0), (240,20.0,1.0,.45), (300,25.12,.90,.65),
        (360,47.94,.80,.85), (420,74.44,.60,.95), (480,143.04,.45,1.0),
        (540,167.08,.30,1.0), (600,200.0,.12,1.0), (660,240.0,.02,1.0),
    ],
}

# Linear-light brown substrate gains measured on clear source/native table ROIs.
# Keep the established watermelon opening unchanged before the tissue close-up.
COLOR_KEYS = {
    'strawberry': [
        (2,1.04,.73,.48), (60,1.04,.73,.48), (108,.97,.78,.68),
        (120,.88,.84,.83), (150,.90,.82,.78), (174,.86,.65,.45),
        (195,.85,.59,.38), (240,.90,.66,.44), (360,.93,.68,.43),
        (564,.93,.68,.43),
    ],
    'watermelon': [(0,1.,1.,1.), (222,1.,1.,1.), (300,.96,.83,.65),
                   (480,.95,.72,.41), (660,.95,.72,.41)],
}


def _pchip(keys, frame):
    """Small monotone C1 interpolator; no external runtime dependency."""
    xs = [row[0] for row in keys]
    if frame <= xs[0]: return list(keys[0][1:])
    if frame >= xs[-1]: return list(keys[-1][1:])
    i = bisect.bisect_right(xs, frame)-1
    h = xs[i+1]-xs[i]
    t = (frame-xs[i])/h
    values=[]
    for col in range(1,len(keys[0])):
        def slope(j):
            if j==0:return (keys[1][col]-keys[0][col])/(xs[1]-xs[0])
            if j==len(xs)-1:return (keys[-1][col]-keys[-2][col])/(xs[-1]-xs[-2])
            a=(keys[j][col]-keys[j-1][col])/(xs[j]-xs[j-1])
            b=(keys[j+1][col]-keys[j][col])/(xs[j+1]-xs[j])
            if a*b<=0:return 0.
            left=xs[j]-xs[j-1];right=xs[j+1]-xs[j]
            w1=2*right+left;w2=right+2*left
            return (w1+w2)/(w1/a+w2/b)
        v=(2*t**3-3*t*t+1)*keys[i][col]+(t**3-2*t*t+t)*h*slope(i)
        v+=(-2*t**3+3*t*t)*keys[i+1][col]+(t**3-t*t)*h*slope(i+1)
        values.append(v)
    return values


def projected_grain_scale(camera, period_px):
    """Invert the perspective table-ray Jacobian at a measured foreground ray."""
    rotation=camera.rotation_euler.to_matrix()
    origin=camera.location
    focal=camera.data.lens/camera.data.sensor_width*1080.
    def coordinate(x,y):
        direction=rotation @ Vector(((x-540.)/focal,(960.-y)/focal,-1.))
        hit=origin+direction*((-1.08-origin.z)/direction.z)
        return hit.x-.035*hit.y
    dx=(coordinate(541.,1855.)-coordinate(539.,1855.))*.5
    dy=(coordinate(540.,1856.)-coordinate(540.,1854.))*.5
    norm=math.hypot(dx,dy)
    # Blender's bands phase is20*Scale*coordinate; one cycle spans2*pi.
    return max(.05,min(20.,math.tau/(20.*period_px*max(1e-8,norm))))


def update_wood_optics(objects,camera,film,frame):
    early_watermelon=film=='watermelon' and frame<=222
    period,detail,softness=_pchip(KEYS[film],frame)
    gain=_pchip(COLOR_KEYS[film],frame)
    scale=6.4 if early_watermelon else projected_grain_scale(camera,period)
    if early_watermelon:detail,softness=1.0,0.0
    for obj in objects:
        for material in obj.data.materials:
            if not material or not material.use_nodes:continue
            nodes=material.node_tree.nodes
            wave=nodes.get('Parallel wood fibers 7 to 9 pixels')
            if wave:wave.inputs['Scale'].default_value=scale
            soft=nodes.get('SOURCE_WOOD_SOFTNESS')
            if soft:soft.inputs[0].default_value=softness
            weight=nodes.get('SOURCE_WOOD_DETAIL_WEIGHT')
            if weight:weight.inputs[1].default_value=detail
            color=nodes.get('SOURCE_WOOD_COLOR_GAIN')
            if color:color.inputs[2].default_value=(*gain,1)
            material['source_grain_foreground_period_px']=period
            material['source_grain_world_scale']=scale
