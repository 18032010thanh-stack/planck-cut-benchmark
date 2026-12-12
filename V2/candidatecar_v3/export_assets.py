import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(R/'correction_r03_final/CAR_V3.blend'))
source=(R/'hero_cars.py').read_text();sha=hashlib.sha256(source.encode()).hexdigest()
for o in list(bpy.data.objects):
 if o.name.startswith('V3_GTR') or o.name.startswith('V3_NSX') or o.parent:continue
 bpy.data.objects.remove(o,do_unlink=True)
roots=[bpy.data.objects['V3_GTR'],bpy.data.objects['V3_NSX']]
for r in roots:r.location=(0,0,0);r['module_sha256']=sha
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();report={'scope':'Provisional reusable car modules, not an accepted final film frame','module_sha256':sha,'forward_axis':'-Y','up_axis':'+Z','unit':'metre','cars':[]}
for r in roots:
 obs=[o for o in r.children_recursive if o.type in ('MESH','FONT')];points=[o.matrix_world@Vector(p)for o in obs for p in o.evaluated_get(dg).bound_box];lo=[min(p[i]for p in points)for i in range(3)];hi=[max(p[i]for p in points)for i in range(3)]
 report['cars'].append({'root':r.name,'collection':r.users_collection[0].name,'bbox_min':lo,'bbox_max':hi,'dimensions':[hi[i]-lo[i]for i in range(3)],'source_objects':len([o for o in obs if o.get('source_asset')in ('nissan_gtr_r35','honda_nsx_1990')]),'authored_correction_objects':len([o for o in obs if o.get('source_asset')=='V3_CUSTOM_CAR_CORRECTION']),'excluded_source_alternates':json.loads(r.get('source_excluded_meshes','[]'))})
for mat in list(bpy.data.materials):
 if mat.users==0:bpy.data.materials.remove(mat)
for image in list(bpy.data.images):
 if image.users==0:bpy.data.images.remove(image)
t=bpy.data.texts.new('V3_HERO_CARS_SOURCE.py');t.write(source)
t=bpy.data.texts.new('V3_CAR_PROVENANCE.json');t.write((R/'CAR_V3_PROVENANCE.json').read_text())
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(R/'CARS_V3_ASSETS.blend'))
report['packed_images']=sum(bool(i.packed_file)for i in bpy.data.images);report['images']=len(bpy.data.images);report['blend_sha256']=hashlib.sha256((R/'CARS_V3_ASSETS.blend').read_bytes()).hexdigest();report['blend_bytes']=(R/'CARS_V3_ASSETS.blend').stat().st_size
(R/'CAR_V3_REUSE_RECEIPT.json').write_text(json.dumps(report,indent=2))
