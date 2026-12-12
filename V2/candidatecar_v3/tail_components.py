import bpy,json,sys
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="/workspace/scratch/2a63329d9da4/project/V2/candidatecar_v3/base_import/CAR_V3.blend")
out={}
for o in bpy.data.objects:
 if o.type!="MESH" or ("taillight"not in o.name and "wheel_05"not in o.name):continue
 parents=list(range(len(o.data.vertices)))
 def find(a):
  while parents[a]!=a:parents[a]=parents[parents[a]];a=parents[a]
  return a
 for e in o.data.edges:
  a,b=map(find,e.vertices);parents[a]=b
 groups={}
 for v in o.data.vertices:groups.setdefault(find(v.index),[]).append(v.co.copy())
 arr=[]
 for ps in groups.values():
  if len(ps)<20:continue
  lo=[min(p[i]for p in ps)for i in range(3)];hi=[max(p[i]for p in ps)for i in range(3)]
  arr.append({"n":len(ps),"lo":lo,"hi":hi})
 out[o.name]=sorted(arr,key=lambda a:-a["n"])[:25]
open("/workspace/scratch/2a63329d9da4/project/V2/candidatecar_v3/TAIL_WHEEL_COMPONENTS.json","w").write(json.dumps(out,indent=2))
