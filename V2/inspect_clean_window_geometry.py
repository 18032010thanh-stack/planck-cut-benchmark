import bpy,ast,json
from pathlib import Path
from mathutils import Vector
R=Path('/workspace/scratch/2a63329d9da4/project/V2');s=(R/'build.py').read_text();n=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)and n.name=='mesh_components');exec(compile(ast.Module(body=[n],type_ignores=[]),'<existing island tool>','exec'))
def bounds(pts):return[[min(v[k]for v in pts)for k in range(3)],[max(v[k]for v in pts)for k in range(3)]]if pts else None
out=[]
for ob in bpy.context.scene.objects:
 if ob.type!='MESH'or not(ob.name.startswith('Clean side windows')or ob.name.split('.')[0]=='door_1_mesh'):continue
 comps=mesh_components(ob.data);parts={}
 for p in ob.data.polygons:
  if p.material_index<len(ob.data.materials)and ob.data.materials[p.material_index]and'glass'in ob.data.materials[p.material_index].name.lower():parts.setdefault(comps[p.vertices[0]],[]).append(p)
 chunks=[]
 for ci,ps in parts.items():
  pts=[ob.matrix_world@ob.data.vertices[i].co for p in ps for i in p.vertices];chunks.append({'component':ci,'faces':len(ps),'bounds':bounds(pts),'area_local':sum(p.area for p in ps)})
 chunks.sort(key=lambda p:p['bounds'][0][1]);out.append({'name':ob.name,'source':ob.get('source_asset'),'matrix_world':[list(row)for row in ob.matrix_world],'all_bounds':bounds([ob.matrix_world@v.co for v in ob.data.vertices]),'materials':[m.name if m else None for m in ob.data.materials],'glass_islands':chunks})
report={'scene':bpy.data.filepath,'read_only':True,'objects':out};(R/'CLEAN_WINDOW_SOURCE_GEOMETRY.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
