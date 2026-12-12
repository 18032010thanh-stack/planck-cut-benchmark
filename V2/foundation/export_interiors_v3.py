import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import interiors_v3 as I
bpy.ops.wm.read_factory_settings(use_empty=True)
allgroups=I.build_interiors();bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
sha=hashlib.sha256((HERE/'interiors_v3.py').read_bytes()).hexdigest()
report={'scope':'Reusable provisional furniture assets. Final film camera/room/light validation pending.','module_sha256':sha,'unit':'metre','front':'-Y','floor':0,'groups':[],'sources':[]}
for key,g in allgroups.items():
 r=g['root'];r['module_sha256']=sha;points=[o.matrix_world@Vector(p)for o in g['objects']if o.type in ('MESH','FONT')for p in o.evaluated_get(dg).bound_box];lo=[min(p[i]for p in points)for i in range(3)];hi=[max(p[i]for p in points)for i in range(3)]
 report['groups'].append({'name':key,'root':r.name,'collection':r.users_collection[0].name,'bbox_min':lo,'bbox_max':hi,'dimensions':[hi[i]-lo[i]for i in range(3)],'anchors':{k:v.name for k,v in g['anchors'].items()},'source_models':g['source_models'],'source_objects':sum(o.get('source_asset')in g['source_models']for o in g['objects']),'authored_objects':sum(o.get('source_asset')=='INTERIOR_V3_CUSTOM'for o in g['objects'])})
for slug in sorted({s for g in allgroups.values()for s in g['source_models']}):
 a=I.SOURCE[slug];orig=I.ASSETS/(slug+'.glb');decoded=I.ASSETS/'decoded'/(slug+'.glb');report['sources'].append({'id':slug,'license':a['license'],'source_page':a.get('source_page'),'download_url':a['url'],'original_sha256':hashlib.sha256(orig.read_bytes()).hexdigest(),'original_bytes':orig.stat().st_size,'decoded_sha256':hashlib.sha256(decoded.read_bytes()).hexdigest(),'decoded_bytes':decoded.stat().st_size})
for m in list(bpy.data.materials):
 if m.users==0:bpy.data.materials.remove(m)
for im in list(bpy.data.images):
 if im.users==0:bpy.data.images.remove(im)
t=bpy.data.texts.new('INTERIORS_V3_SOURCE.py');t.write((HERE/'interiors_v3.py').read_text());t=bpy.data.texts.new('INTERIORS_V3_SOURCE_PROVENANCE.json');t.write(json.dumps(report,indent=2));bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'INTERIORS_V3_ASSETS.blend'))
report['packed_images']=sum(bool(i.packed_file)for i in bpy.data.images);report['image_count']=len(bpy.data.images);report['blend_bytes']=(HERE/'INTERIORS_V3_ASSETS.blend').stat().st_size;report['blend_sha256']=hashlib.sha256((HERE/'INTERIORS_V3_ASSETS.blend').read_bytes()).hexdigest();(HERE/'INTERIORS_V3_REUSE_RECEIPT.json').write_text(json.dumps(report,indent=2))
