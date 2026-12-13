"""Native background colors and soft lights measured from the supplied films.

All values below are colors, positions and timing, never raster footage. The
few occluded positions are interpolated between visible source observations.
The pale gray and dark teal transitions are independent of tabletop visibility.
"""
from hud import linear


def _lerp_key(keys, frame):
    if frame <= keys[0][0]:
        return keys[0][1:]
    if frame >= keys[-1][0]:
        return keys[-1][1:]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= frame <= b[0]:
            q = (frame-a[0])/(b[0]-a[0])
            return tuple((1-q)*x+q*y for x,y in zip(a[1:],b[1:]))


# Each row is frame, x_px, y_px, radius_px, red, green, blue, visibility.
# Gray-stage top and lower circles follow separate observed trajectories.
SOFT_LIGHTS = {
    'strawberry': [
        [(2,638,96,55,227,218,207,1), (480,802,101,48,186,173,156,1),
         (660,802,101,48,186,173,156,1), (900,734,108,47,186,173,156,1),
         (1020,688,108,47,176,164,142,1), (1080,649,108,44,82,69,52,1),
         (1134,610,108,44,55,44,30,0)],
        [(2,840,102,42,213,191,172,1), (480,1021,109,45,196,187,176,1),
         (660,1021,109,45,196,187,176,1), (900,947,114,43,194,188,176,1),
         (1020,900,115,43,186,177,164,1), (1080,859,113,41,95,85,68,1),
         (1134,820,113,41,55,44,30,0)],
        [(2,499,250,65,220,207,194,1), (480,660,250,65,220,207,194,1),
         (564,660,250,65,194,185,172,0)],
        [(2,599,403,58,155,142,134,1), (480,760,403,58,155,142,134,1),
         (564,760,403,58,155,142,134,0)],
        [(2,494,1810,56,194,185,172,0), (540,494,1810,56,194,185,172,0),
         (564,494,1810,56,194,185,172,1), (660,494,1810,56,194,185,172,1),
         (900,464,1812,55,194,185,172,1), (1020,440,1811,55,183,173,160,1),
         (1080,416,1811,55,85,69,51,1), (1134,400,1811,55,55,44,30,0)],
        [(2,1075,1230,45,149,122,87,0), (564,1075,1230,45,149,122,87,1),
         (660,1075,1230,45,149,122,87,1), (900,1125,1230,45,149,122,87,0)],
        [(2,-55,969,42,195,189,177,0), (660,-55,969,42,195,189,177,0),
         (900,5,969,42,195,189,177,1), (1020,-40,969,42,183,173,160,1),
         (1080,-55,969,42,85,69,51,0)],
    ],
    'watermelon': [
        [(0,638,112,61,225,213,206,1), (480,802,110,57,224,214,204,1),
         (660,800,110,47,186,172,154,1), (780,776,110,47,186,172,154,1),
         (1110,651,108,45,183,169,150,1), (1170,608,108,44,129,117,96,1),
         (1200,582,108,44,70,55,38,0)],
        [(0,840,112,54,233,224,218,1), (480,1018,114,54,233,224,218,1),
         (660,1014,114,44,194,184,174,1), (780,990,114,44,194,184,174,1),
         (1110,858,113,42,190,179,168,1), (1170,815,113,41,102,91,72,1),
         (1200,789,113,41,70,55,38,0)],
        [(0,503,269,57,220,207,194,1), (480,667,269,57,220,207,194,1),
         (660,667,269,57,194,185,172,0)],
        [(0,612,422,54,155,142,134,1), (480,776,422,54,155,142,134,1),
         (660,776,422,54,155,142,134,0)],
        [(0,484,1811,56,195,183,171,0), (636,484,1811,56,195,183,171,0),
         (660,484,1811,56,195,183,171,1), (780,484,1811,56,195,183,171,1),
         (1110,428,1811,55,190,177,163,1), (1140,416,1811,55,160,146,128,1),
         (1170,400,1811,55,100,87,70,1), (1200,388,1811,55,70,55,38,0)],
    ],
}


def update_soft_lights(film, frame, objects):
    def smooth(q):
        q=max(0.0,min(1.0,q));return q*q*(3-2*q)
    for index,(ob, keys) in enumerate(zip(objects, SOFT_LIGHTS[film])):
        x,y,r,red,green,blue,alpha = _lerp_key(keys, frame)
        edge=-.10
        ob['camera_depth']=29.0
        if film=='strawberry':
            if index==0 and frame<564:
                ob['camera_depth']=15.0
                edge=.32*(1-smooth((frame-180)/240))
                alpha*=1-smooth((frame-155)/20) if frame<180 else smooth((frame-195)/30)
            elif index==1:alpha*=smooth((frame-540)/24)
            elif index in (2,3):alpha=0.0
        else:
            if index==0:
                alpha*=1-smooth((frame-115)/15) if frame<150 else smooth((frame-160)/20)
                if 160<frame<214:edge=.32*(1-smooth((frame-180)/34))
            elif index==1:
                alpha*=1-smooth((frame-115)/15) if frame<150 else smooth((frame-636)/24)
            elif index in (2,3):alpha*=1-smooth((frame-100)/25)
        # The first two strawberry frames are the supplied molecular teaser.
        if film == 'strawberry' and frame < 2:
            alpha = 0
        ob.hide_render = alpha <= 0.000001
        ob['screen_x'],ob['screen_y'],ob['screen_radius'] = x/1080,y/1920,r/1080
        ns = ob.data.materials[0].node_tree.nodes
        if ns.get('BOKEH_LOWER_EDGE'):
            ns['BOKEH_LOWER_EDGE'].inputs['From Min'].default_value=edge
            ns['BOKEH_LOWER_EDGE'].inputs['From Max'].default_value=edge+.05
        ns['BOKEH_EMISSION'].inputs[0].default_value = tuple(linear(c/255) for c in (red,green,blue))+(1,)
        ns['BOKEH_ALPHA'].inputs[1].default_value = alpha


def transition_colors(film, frame):
    """Measured native background color anchors, including Empty Space."""
    # Exact source frames sampled in fixed unobstructed top/bottom ROIs.
    # These are sRGB color keys, not source imagery.
    if film=='strawberry' and 1843<=frame<=2026:
        keys=[(1843,0,24,55,1,0,7),(1850,0,24,55,1,0,7),
              (1880,20,22,49,0,0,4),(1915,33,11,46,0,0,2),
              (2025,33,11,46,0,0,2),(2026,31,9,42,0,0,2)]
        v=_lerp_key(keys,frame);return v[:3],v[3:]
    if film=='watermelon' and 1898<=frame<=2074:
        keys=[(1898,0,20,55,0,0,11),(1905,0,20,55,0,0,11),
              (1930,15,21,51,0,0,11),(1950,31,11,48,0,0,2),
              (1975,34,9,48,0,0,2),(1995,34,9,48,0,0,2),
              (2045,39,21,56,0,0,2),(2073,34,9,48,0,0,2),
              (2074,31,9,42,0,0,2)]
        v=_lerp_key(keys,frame);return v[:3],v[3:]
    if film == 'strawberry':
        if not 564 <= frame <= 1524:
            return None
        keys = [(564,174,183,188,123,142,156), (900,174,183,188,123,142,156),
                (1020,164,174,179,107,128,141), (1080,82,114,124,36,55,65),
                (1134,0,74,85,0,20,27), (1400,0,61,77,0,13,25),
                (1450,0,50,70,0,11,20), (1470,0,39,64,0,0,13),
                (1500,0,28,55,0,0,9), (1524,0,24,55,0,0,6)]
    else:
        if not 660 <= frame <= 1580:
            return None
        keys = [(660,173,182,188,123,141,156), (1110,173,182,188,123,141,156),
                (1140,143,159,169,77,98,119), (1170,86,116,127,39,57,70),
                (1200,17,76,89,0,24,32), (1500,0,61,77,0,11,24),
                (1520,0,51,73,0,10,20), (1540,0,39,65,0,0,15),
                (1571,0,27,56,0,0,11), (1580,0,24,55,0,0,6)]
    v = _lerp_key(keys,frame)
    return v[:3],v[3:]
