import bpy,json,ast
from pathlib import Path
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath='/workspace/scratch/2a63329d9da4/project/V2/assets/decoded/workshop-building.glb');bpy.context.view_layer.update()
node=next(n for n in ast.parse(Path('/workspace/scratch/2a63329d9da4/project/V2/build.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='mesh_components');exec(compile(ast.Module(body=[node],type_ignores=[]),'<components>','exec'))
for o in bpy.data.objects:
 if o.type!='MESH' or o.name not in ['body','fittings']:continue
 cs=mesh_components(o.data);groups={}
 for p in o.data.polygons:groups.setdefault(cs[p.vertices[0]],[]).append(p)
 for k,faces in groups.items():
  pts=[o.matrix_world@o.data.vertices[i].co for f in faces for i in f.vertices];lo=[min(p[i]for p in pts)for i in range(3)];hi=[max(p[i]for p in pts)for i in range(3)]
  if ('lamp' in str([o.data.materials[p.material_index].name for p in faces])) or (lo[2]>3.7 and hi[2]-lo[2]<.1 and hi[0]-lo[0]>1):print(o.name,k,len(faces),[round(v,3)for v in lo],[round(v,3)for v in hi],list(set(o.data.materials[p.material_index].name for p in faces)))
