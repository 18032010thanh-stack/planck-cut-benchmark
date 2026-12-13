"""Numeric source PWA projection helper; no Blender execution or render.

Reads the locked CC0 palm kit and evaluates existing V2 pure geometry/UV math.
Alpha support is sampled from its licensed atlas, never reference footage.
"""
from pathlib import Path
import json,struct,ast,math,io,hashlib
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
path=ROOT/'car_references/assets/nature-palm-kit.glb';b=path.read_bytes();assert hashlib.sha256(b).hexdigest()=='28175de1f330404e3c1875267f4685839d467badb1ae859f569a5a89947638df';n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);blob=b[28+n:]
def loadaccessor(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];dim={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']];dt={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']];sz=np.dtype(dt).itemsize
 return np.ndarray((a['count'],dim),dtype=dt,buffer=blob,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',dim*sz),sz)).copy()
def loadmesh(i):
 p=g['meshes'][i]['primitives'][0];return loadaccessor(p['attributes']['POSITION'])[:,[0,2,1]]*[1,-1,1],loadaccessor(p['indices']).reshape(-1,3).astype(int),loadaccessor(p['attributes']['TEXCOORD_0']),p['material']
def module():
 tree=ast.parse((ROOT/'car_references/video01/palm_geometry.py').read_text());wanted={'_add','_sub','_mul','_dot','_cross','_unit','_mean','_smooth','_rotate','_row_at','_card_geometry'}
 tree.body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in wanted];mod={'math':math};exec(compile(tree,'pwa_pure','exec'),mod);return mod

def points():
 raw=[loadmesh(i)[0]for i in [6,7,8]];allv=np.concatenate(raw);pivot=(allv.min(0)+allv.max(0))/2;pivot[2]=allv[:,2].min();nativeheight=allv[:,2].max()-pivot[2];trunk=raw[2]-pivot;axis=trunk[trunk[:,2]>=trunk[:,2].max()*.9].mean(0)[:2];mod=module();out={'trunk':trunk}
 for mi,role in [(6,'foliage'),(7,'skirt')]:
  V,T,UV,mat=loadmesh(mi);V-=pivot
  parent=list(range(len(V)))
  def find(i):
   while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
   return i
  for a,c,d in T:
   parent[find(int(c))]=find(int(a));parent[find(int(d))]=find(int(a))
  grouped={}
  for i in range(len(V)):grouped.setdefault(find(i),[]).append(i)
  groups=[np.array(ids)for ids in sorted(grouped.values(),key=lambda ids:min(ids))];islands=[]
  for ids in groups:
   rows=[]
   for v in np.unique(np.round(UV[ids,1],6)):
    row=ids[abs(UV[ids,1]-v)<1e-6];row=row[np.argsort(UV[row,0])];assert len(row)==3
    rows.append({'co':V[row].tolist(),'uv':{'UVMap':UV[row].tolist()}})
   tt=T[np.isin(T[:,0],ids)];normal=np.cross(V[tt[:,1]]-V[tt[:,0]],V[tt[:,2]]-V[tt[:,0]]).sum(0);normal/=np.linalg.norm(normal)
   islands.append({'rows':rows,'normal':normal,'material_index':0})
  spear=max(range(len(islands)),key=lambda j:max(v[2]for row in islands[j]['rows']for v in row['co']));pts=[];uvs=[]
  for j,isl in enumerate(islands):
   vertices,faces,uv=mod['_card_geometry'](isl,role,[V[:,2].min(),V[:,2].max()],axis,j,role=='foliage' and j==spear);pts.extend(vertices);uvs.extend(uv['UVMap'])
  pts=np.array(pts);uvs=np.array(uvs)
  matdata=g['materials'][mat];ti=matdata['pbrMetallicRoughness']['baseColorTexture']['index'];ii=g['textures'][ti]['source'];view=g['bufferViews'][g['images'][ii]['bufferView']];im=np.array(Image.open(io.BytesIO(blob[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']])).convert('RGBA'));h,w=im.shape[:2]
  xy=np.rint((uvs%1)*[w-1,h-1]).astype(int);alpha=im[xy[:,1],xy[:,0],3];out[role]=pts[alpha>=128];out[role+'_all']=pts
  # These are geometric/atlas support samples, not a render result.
 return out,nativeheight,pivot,axis
