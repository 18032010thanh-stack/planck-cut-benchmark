"""Authored semantic block lettering for the V01 title, native curves only.

This is one title artwork, not an identified or redistributed source font.
Each named glyph has a hand-authored outline/counter and a measured layout
box. No raster contour, image mask, video file or pixel data is a runtime
input. The numerical boxes come from the user-provided reference; the shape
construction and small corner rounds are explicit design approximations.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

TEXT = 'SELLING YOUR FIRST CAR:'
SCHEMA = 'V01_AUTHORED_SEMANTIC_TITLE_LETTERFORMS_R14'

# Coordinates use a local top-left gate, in authored design units. Repeated
# letters share the same outline. Outer strokes and counters are separate
# semantic loops, never a sampled/traced source silhouette.
GLYPHS = {
    'S': {'size': (35, 50), 'outer': [(35,0),(35,12.7),(19,12.7),(16,17),(17,20),(28,21),
        (34,27),(35,34),(35,44),(30,50),(0,50),(0,37.3),(17,37.3),(18,33),(16,30),
        (9,30),(2,26),(0,20),(0,8),(6,2),(12,0)]},
    'E': {'size': (30,51), 'outer': [(30,0),(30,13),(12,13),(12,22),(27,22),
        (27,32),(12,32),(12,39),(30,39),(30,51),(0,51),(0,2)]},
    'L': {'size': (25,60), 'outer': [(0,0),(9,0),(11,41),(24,41),(25,60),(0,60)]},
    'I': {'size': (17,50), 'outer': [(1,0),(16,0),(17,50),(0,50)]},
    'N': {'size': (38,60), 'outer': [(0,10),(13,10),(24,25),(29,0),(38,0),
        (33,60),(21,60),(11,38),(11,60),(0,60)]},
    'G': {'size': (39,52), 'outer': [(39,0),(39,12),(17,12),(12.5,16),(12.5,36),
        (17,40),(25,40),(25,29),(20,29),(20,22),(39,22),(39,52),(12,52),
        (4,49),(0,41),(0,12),(4,4),(11,0)]},
    'Y': {'size': (38,56), 'outer': [(0,3),(14,3),(20,16),(29,0),(38,0),
        (25,31),(25,56),(10,56),(11,31)]},
    'O': {'size': (40,50), 'outer': [(10,0),(29,0),(37,5),(40,13),(40,38),
        (36,46),(29,50),(8,50),(1,44),(0,13),(3,4)],
        'holes': [[(16,16),(25,16),(27,18),(27,36),(25,38),(16,38),(14,36),(14,18)]]},
    'U': {'size': (38,54), 'outer': [(0,1),(12,0),(13,34),(15,38),(23,38),
        (25,35),(25,0),(38,0),(38,42),(34,49),(28,54),(8,54),(2,48),(0,41)]},
    'R': {'size': (36,52), 'outer': [(0,0),(21,0),(29,3),(34,10),(34,20),
        (31,28),(26,31),(36,52),(21,52),(11,35),(11,52),(0,52)],
        'holes': [[(12,13),(23,16),(23,20),(17,26),(12,26)]]},
    'F': {'size': (29,57), 'outer': [(0,0),(29,0),(29,14),(12,14),(12,23),
        (25,23),(25,36),(12,36),(11,57),(0,57)]},
    'T': {'size': (34,52), 'outer': [(0,0),(34,0),(34,15),(24,15),
        (24,52),(11,52),(11,15),(0,15)]},
    'C': {'size': (29,52), 'outer': [(29,1),(29,15),(16,15),(13,18),(13,36),
        (16,39),(29,39),(29,52),(10,52),(3,47),(0,38),(0,13),(4,5),(12,0)]},
    'A': {'size': (46,59), 'outer': [(0,51),(16,0),(28,0),(46,59),
        (31,59),(27,43),(13,43),(10,51)],
        'holes': [[(17,36),(25,36),(21,23)]]},
    'colon_top': {'size': (15,14), 'outer': [(0,0),(15,0),(15,14),(0,14)]},
    'colon_bottom': {'size': (14,12), 'outer': [(0,0),(14,0),(14,12),(0,12)]},
}

# Same displayed text at F32 and F571; repeated glyph placement is explicit.
# These are sparse layout measurements, not production masks or traced paths.
LAYOUT = (
    ('S',(157,302,192,352)),('E',(196,301,226,352)),
    ('L',(231,292,256,352)),('L',(260,292,285,352)),
    ('I',(289,302,306,352)),('N',(310,292,348,352)),('G',(351,300,390,352)),
    ('Y',(413,296,451,352)),('O',(452,301,492,351)),('U',(497,298,535,352)),
    ('R',(540,300,576,352)),('F',(600,300,629,357)),('I',(633,302,650,352)),
    ('R',(655,300,691,352)),('S',(694,302,729,352)),('T',(732,300,766,352)),
    ('C',(791,300,820,352)),('A',(822,301,868,360)),('R',(869,300,906,352)),
    ('colon_top',(908,314,923,328)),('colon_bottom',(909,340,923,352)),
)
CORNER_CUT_DESIGN_UNITS = .65


def signed_area(points):
    return .5*sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points,points[1:]+points[:1]))


def rounded_loop(points, hole=False):
    """Pairs of cubic controls for a small hand-authored corner round.

    Return co/left/right handles. Segment endpoints are exact arithmetic on
    the authored polygon; no media or sampled mask is read.
    """
    points=[tuple(float(v) for v in p) for p in points]
    if (signed_area(points)>0)==bool(hole):
        points.reverse()
    result=[]
    for i,point in enumerate(points):
        previous=points[(i-1)%len(points)];following=points[(i+1)%len(points)]
        a=(previous[0]-point[0],previous[1]-point[1])
        b=(following[0]-point[0],following[1]-point[1])
        la,lb=math.hypot(*a),math.hypot(*b)
        if min(la,lb)<1.e-6:
            raise ValueError('Authored title has a collapsed edge')
        cut=min(CORNER_CUT_DESIGN_UNITS,la*.25,lb*.25)
        start=(point[0]+a[0]*cut/la,point[1]+a[1]*cut/la)
        end=(point[0]+b[0]*cut/lb,point[1]+b[1]*cut/lb)
        result.append({'co':start,'left':start,
                       'right':tuple(start[k]+2/3*(point[k]-start[k]) for k in range(2))})
        result.append({'co':end,'left':tuple(end[k]+2/3*(point[k]-end[k]) for k in range(2)),
                       'right':end})
    return result


def identity():
    return {'schema':SCHEMA,'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'literal_text':TEXT,'geometry':'21 semantic glyph objects, compound counters, small cubic corner rounds',
            'layout_gate':[1080,1920],'authored_letter_shapes_not_identified_source_font':True,
            'source_raster_contours_or_pixels_used_at_runtime':False,
            'source_font_binary_used':False,'native_visual_pass':False}


def build_letterforms(scene, material, width, height):
    """Create native Blender 2D curves at the same title gate as the banner."""
    import bpy
    if abs(width/height-9/16)>1.e-8:
        raise ValueError('V01 letter artwork uses the retained portrait gate')
    objects,curves=[],[]
    for index,(glyph,box) in enumerate(LAYOUT):
        data=GLYPHS[glyph];w,h=data['size'];x0,y0,x1,y1=box
        curve=bpy.data.curves.new('V01 R14 title '+str(index)+' '+glyph,'CURVE')
        curve.dimensions='2D';curve.fill_mode='BOTH';curve.resolution_u=12
        curve.extrude=0.;curve.bevel_depth=0.;curve.materials.append(material)
        loops=[(data['outer'],False)]+[(loop,True) for loop in data.get('holes',[])]
        def world(p):
            return ((x0+p[0]/w*(x1-x0))*width/1080-width/2,
                    height/2-(y0+p[1]/h*(y1-y0))*height/1920,0.)
        for points,hole in loops:
            controls=rounded_loop(points,hole)
            spline=curve.splines.new('BEZIER');spline.bezier_points.add(len(controls)-1)
            spline.use_cyclic_u=True
            for native,row in zip(spline.bezier_points,controls):
                native.handle_left_type='FREE';native.handle_right_type='FREE'
                native.co=world(row['co']);native.handle_left=world(row['left']);native.handle_right=world(row['right'])
        obj=bpy.data.objects.new(curve.name,curve);scene.collection.objects.link(obj)
        obj.location.z=.02;obj['semantic_glyph']=glyph;obj['layout_box_px1080']=list(box)
        objects.append(obj);curves.append(curve)
    scene.view_layers[0].update()
    return objects,curves,{**identity(),'glyph_object_count':len(objects),
        'counter_loop_count':sum(len(GLYPHS[g].get('holes',[])) for g,_ in LAYOUT),
        'source_image_loaded':False,'authored_glyphs_native_constructed':True}
