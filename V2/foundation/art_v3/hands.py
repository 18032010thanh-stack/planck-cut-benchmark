"""R03 A: action-specific, authored cartoon hand contours.

The palm, thumb and grouped fingers are drawn as one closed silhouette.
These paths are geometry instructions, not a raster or a generated image.
The two palm-up views are separate drawings: near palm and foreshortened far
palm.  They are used only where that action/view is present in the film.
"""
import math
from motion import transform_path


PALM_NEAR = {
    'outline': 'M 49 93 C 35 84 25 72 19 59 L 7 27 L 7 13 L 20 10 L 25 29 L 35 48 L 36 34 L 29 18 L 39 12 L 49 25 L 57 46 L 64 57 L 66 35 L 79 32 L 82 53 C 83 65 92 76 95 89 C 85 101 64 102 49 93 Z',
    'folds': ['M 11 29 L 24 26', 'M 32 34 L 43 29',
              'M 26 48 C 30 59 36 67 43 72',
              'M 58 53 C 52 63 57 75 67 80'],
    'wrist': [72,96], 'palm': [57,71], 'thumb': [73,44],
}
PALM_FAR = {
    'outline': 'M 38 95 C 29 86 25 74 22 59 L 15 23 L 18 9 L 31 9 L 35 31 L 43 50 L 45 30 L 43 15 L 56 12 L 61 32 L 62 55 L 68 66 L 78 49 L 91 49 L 88 65 C 82 76 77 89 65 98 C 57 104 45 101 38 95 Z',
    'folds': ['M 18 28 L 33 26', 'M 46 32 L 60 30',
              'M 36 51 C 39 63 45 71 52 77',
              'M 70 64 C 63 68 61 77 63 83'],
    'wrist': [54,98], 'palm': [54,74], 'thumb': [82,55],
}
RELAXED = {
    # S08 only: one broad relaxed finger group and a short thumb web.
    # The former return contour split the palm into two thin strips.
    'outline': 'M 10 0 L 82 4 L 94 52 L 74 60 L 58 32 C 50 42 49 58 55 72 L 68 88 L 54 99 C 38 86 25 70 18 52 C 11 34 8 17 10 0 Z',
    'folds': ['M 22 40 C 25 61 37 79 53 92'],
    'wrist': [46,2], 'palm': [43,33], 'thumb': [80,46],
}


def _draw(d,label,bbox,design,color,layer,group,pivot,mirror=False,ink=3.5):
    x,y,w,h=bbox
    def xy(a,b):return x+(100-a if mirror else a)*w/100,y+b*h/100
    scale=math.sqrt(abs(w*h))/100
    d.shape(label,transform_path(design['outline'],xy),color,layer,group,pivot,outline=ink*scale)
    for i,path in enumerate(design['folds']):
        d.stroke(label+' fold '+str(i+1),transform_path(path,xy),layer+1,1.35*scale,group,pivot)
    d.root[label+' construction']=[*xy(*design['wrist']),*xy(*design['palm']),*xy(*design['thumb'])]
    return {'wrist':xy(*design['wrist']),'palm':xy(*design['palm']),'thumb':xy(*design['thumb'])}


def palm_up(d,label,bbox,*,view='near',mirror=False,color='skin',layer=12,group='body',pivot=(270,650),ink=3.5):
    """Open explanatory palm, with grouped knuckles and a separate thumb."""
    if view not in {'near','far'}:raise ValueError('Palm view must be near or far')
    return _draw(d,label,bbox,PALM_NEAR if view=='near' else PALM_FAR,color,layer,group,pivot,mirror,ink)


def relaxed_hand(d,label,bbox,*,mirror=False,color='skin',layer=12,group='body',pivot=(270,650),ink=3.5):
    """Hanging hand with a rounded finger group and visible thumb web."""
    return _draw(d,label,bbox,RELAXED,color,layer,group,pivot,mirror,ink)
