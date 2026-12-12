import bpy,json,sys,math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/workspace/scratch/2a63329d9da4/project/V2/assets/decoded/casual-walker.glb')
o=next(o for o in bpy.data.objects if o.type=='MESH' and len(o.data.vertices)>1000);me=o.data
parent=list(range(len(me.vertices)))
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
def union(a,b):parent[find(a)]=find(b)
seen={}
for v in me.vertices:
 k=tuple(round(x,5) for x in v.co)
 if k in seen:union(v.index,seen[k])
 seen[k]=v.index
for p in me.polygons:
 for vi in p.vertices:union(vi,p.vertices[0])
cs={}
for v in me.vertices:cs.setdefault(find(v.index),[]).append(v.index)
result=[]
for k,inds in sorted(cs.items(),key=lambda kv:-len(kv[1])):
 co=[me.vertices[i].co for i in inds];lo=[min(x[a] for x in co) for a in range(3)];hi=[max(x[a] for x in co) for a in range(3)];polys=[p.index for p in me.polygons if find(p.vertices[0])==k]
 result.append({'root':k,'vertices':len(inds),'polygons':len(polys),'lo':lo,'hi':hi,'indices':inds})
json.dump(result,open('/workspace/scratch/2a63329d9da4/project/V2/assets/character_components.json','w'))
print(json.dumps([{k:v for k,v in r.items() if k!='indices'} for r in result[:100]],indent=2))
print('Materials',[(m.name if m else None) for m in me.materials]);print('Bones',[b.name for b in next(o for o in bpy.data.objects if o.type=='ARMATURE').data.bones])
