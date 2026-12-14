"""Check counter containment and self intersections before native curve fill."""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import math

ROOT = Path(__file__).resolve().parents[3]
MODULE = ROOT / 'car_references/video01/title_letterforms_r14.py'


def area(poly):
    return sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1]))/2


def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def inside(point,poly):
    hit=False
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if ((a[1]>point[1])!=(b[1]>point[1]) and
                point[0]<(b[0]-a[0])*(point[1]-a[1])/(b[1]-a[1])+a[0]):
            hit=not hit
    return hit


def simple(poly):
    edges=list(zip(poly,poly[1:]+poly[:1])); n=len(edges)
    for i,(a,b) in enumerate(edges):
        for j in range(i+1,n):
            if j==i+1 or (i==0 and j==n-1):
                continue
            c,d=edges[j]
            if cross(a,b,c)*cross(a,b,d)<-1.e-12 and cross(c,d,a)*cross(c,d,b)<-1.e-12:
                return False
    return True


def sample_cubic_loop(controls):
    output=[]
    for a,b in zip(controls,controls[1:]+controls[:1]):
        p0,p1,p2,p3=a['co'],a['right'],b['left'],b['co']
        for k in range(12):
            t=k/12
            output.append(tuple((1-t)**3*p0[z]+3*(1-t)**2*t*p1[z]+
                3*(1-t)*t*t*p2[z]+t**3*p3[z] for z in (0,1)))
    return output


def main():
    spec=importlib.util.spec_from_file_location('title_geometry',MODULE)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    rows=[]
    for glyph,data in module.GLYPHS.items():
        loops=[(data['outer'],False)]+[(x,True) for x in data.get('holes',[])]
        sampled=[]
        for polygon,hole in loops:
            assert simple(polygon) and abs(area(polygon))>1
            curve=sample_cubic_loop(module.rounded_loop(polygon,hole))
            assert simple(curve) and (area(curve)>0)!=hole
            sampled.append(curve)
        for hole in sampled[1:]:
            assert all(inside(point,sampled[0]) for point in hole)
        rows.append({'glyph':glyph,'simple_sampled_curves':True,
            'counters_inside_outer':True,'counter_count':len(sampled)-1,
            'net_design_area':abs(area(sampled[0]))-sum(abs(area(x)) for x in sampled[1:])})
    assert len(module.LAYOUT)==21
    for glyph,box in module.LAYOUT:
        assert (all(math.isfinite(v) for v in box) and
                140.4<box[0]<box[2]<940.68 and 282.24<box[1]<box[3]<372.48)
    assert sum(len(module.GLYPHS[g].get('holes',[])) for g,_ in module.LAYOUT)==5
    ast.parse(MODULE.read_text());ast.parse((MODULE.parent/'overlay.py').read_text())
    report={'schema':'TITLE_LETTERFORMS_GEOMETRY_PREFLIGHT_R14',
        'module_sha256':hashlib.sha256(MODULE.read_bytes()).hexdigest(),
        'literal_text':module.TEXT,'glyph_objects':21,'compound_counters':5,
        'geometry_checks':rows,'layout_inside_banner':True,'source_raster_used':False,
        'native_visual_pass':False,
        'limits':['Cubic self-intersection sampling is a preflight, not a native Blender fill verification.',
            'The title is authored reference-inspired artwork; source font identity is unknown.',
            'Native outline/counter fill and visual comparison remain required on GitHub.']}
    (Path(__file__).parent/'GEOMETRY_PREFLIGHT.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'all_16_glyph_shapes_simple':True,'objects':21,'counters':5,
        'native_render_pending':True}))


if __name__=='__main__':
    main()
