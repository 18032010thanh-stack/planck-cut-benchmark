"""Compile own Blender-projected geometry into compact finishing coverage.

This rasterizes a nonvisible mask only. It never creates/replaces character or
background artwork and reads no reference or rendered picture.
"""
import argparse,base64,hashlib,json,zlib
from pathlib import Path
from PIL import Image,ImageDraw

p=argparse.ArgumentParser();p.add_argument('--geometry',required=True);p.add_argument('--output',required=True)
a=p.parse_args();source=Path(a.geometry);raw=source.read_bytes();data=json.loads(raw)
assert data['kind']=='PROJECTED_OWN_BLENDER_CURVE_GEOMETRY_NOT_REFERENCE_PIXELS'
rows=[]
for row in data['frames']:
    polygons_raw=zlib.decompress(base64.b64decode(row['polygons_zlib_base64']))
    assert hashlib.sha256(polygons_raw).hexdigest()==row['geometry_sha256']
    polygons=json.loads(polygons_raw);mask=Image.new('L',tuple(data['size']),0);draw=ImageDraw.Draw(mask)
    for polygon in polygons:draw.polygon([tuple(p)for p in polygon],fill=255)
    coverage=mask.tobytes()
    rows.append({'frame':row['frame'],'curve_count':row['curve_count'],'polygon_count':row['polygon_count'],
                 'projected_geometry_sha256':row['geometry_sha256'],
                 'coverage_sha256':hashlib.sha256(coverage).hexdigest(),'coverage_bytes':len(coverage),
                 'coverage_zlib_base64':base64.b64encode(zlib.compress(coverage,9)).decode()})
result={k:v for k,v in data.items()if k not in {'kind','frames','method'}}
result.update(kind='PROJECTED_OWN_BLENDER_CURVE_COVERAGE_NOT_REFERENCE_PIXELS',frames=rows,
              geometry_export_sha256=hashlib.sha256(raw).hexdigest(),
              coverage_compilation='Pillow ImageDraw polygon union of own Blender-projected evaluated curve meshes; binary control mask only, no artwork image replacement',
              coverage_is_not_a_rendered_picture=True)
target=Path(a.output);target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(result,indent=2)+'\n')
for row in rows:assert hashlib.sha256(zlib.decompress(base64.b64decode(row['coverage_zlib_base64']))).hexdigest()==row['coverage_sha256']
print(json.dumps({'output':str(target),'bytes':target.stat().st_size,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'frames':len(rows)}))
