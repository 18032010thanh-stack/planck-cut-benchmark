import bpy,json,sys
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parent
ASSETS=ROOT.parent/'assets'
bpy.ops.wm.read_factory_settings(use_empty=True)
report={}
for slug,file in [(s,ASSETS/'decoded'/(s+'.glb'))for s in ['rumpled-single-bed', 'office-desk', 'office-chair', 'desktop-monitor', 'power-rack', 'weight-bench', 'dumbbell-rack', 'bookshelf-speaker', 'potted-houseplant', 'smartphone', 'lying-book-stack']]:
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(file))
    bpy.context.view_layer.update()
    obs=[o for o in bpy.data.objects if o not in before]
    rows=[]
    for o in obs:
        if o.type!='MESH':continue
        pts=[o.matrix_world@v.co for v in o.data.vertices]
        mn=[min(v[i] for v in pts) for i in range(3)];mx=[max(v[i] for v in pts) for i in range(3)]
        rows.append({'name':o.name,'vertices':len(o.data.vertices),'triangles':sum(len(p.vertices)-2 for p in o.data.polygons),'min':mn,'max':mx,'materials':[m.name if m else None for m in o.data.materials]})
    report[slug]={'file':str(file),'min':[min(o['min'][i] for o in rows)for i in range(3)],'max':[max(o['max'][i]for o in rows)for i in range(3)],'meshes':rows}
    for o in obs:bpy.data.objects.remove(o,do_unlink=True)
(ROOT/'INTERIOR_SOURCE_INVENTORY.json').write_text(json.dumps(report,indent=2))
print('SOURCE_BOUNDS',[(k,v['min'],v['max'],len(v['meshes']))for k,v in report.items()],flush=True)
