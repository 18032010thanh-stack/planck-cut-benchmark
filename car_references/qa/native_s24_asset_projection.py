"""Pinned GLB quantized/normalized mesh and alpha support reader; no Blender.
Only the reviewed flat palm-kit / decoded plane-tree node layouts are used.
"""
from pathlib import Path
import json, struct, math, io, numpy as np
from PIL import Image
class GLB:
 def __init__(self,path):
  b=Path(path).read_bytes();n=struct.unpack_from('<I',b,12)[0];self.g=json.loads(b[20:20+n]);self.b=b[28+n:]
 def acc(self,i):
  a=self.g['accessors'][i];v=self.g['bufferViews'][a['bufferView']];d={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];dt={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1',5120:'i1',5122:'<i2'}[a['componentType']];sz=np.dtype(dt).itemsize
  out=np.ndarray((a['count'],d),dtype=dt,buffer=self.b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',d*sz),sz)).copy()
  if a.get('normalized'):out=np.maximum(-1,out.astype(float)/np.iinfo(dt).max)
  return out
 def geometry(self, prefix=None):
  out=[]
  for node in self.g['nodes']:
   if 'mesh'not in node or prefix and not node.get('name','').startswith(prefix):continue
   if any(k in node for k in ('children','matrix','rotation')):raise ValueError('Unexpected non-flat transform in scoped native source')
   for p in self.g['meshes'][node['mesh']]['primitives']:
    V=self.acc(p['attributes']['POSITION']).astype(float);V*=node.get('scale',[1]*3);V+=node.get('translation',[0]*3)
    V=V[:,[0,2,1]]*[1,-1,1];out.append((node.get('name'),V,self.acc(p['indices']).reshape(-1,3),self.acc(p['attributes']['TEXCOORD_0']),p['material']))
  return out
 def image(self,material):
  t=self.g['materials'][material]['pbrMetallicRoughness']['baseColorTexture']['index'];i=self.g['textures'][t]['source'];v=self.g['bufferViews'][self.g['images'][i]['bufferView']];return np.array(Image.open(io.BytesIO(self.b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])).convert('RGBA'))
 def meshpoints(self,prefix=None):
  chunks=self.geometry(prefix);allv=np.concatenate([v for _,v,*_ in chunks]);lo=allv.min(0);hi=allv.max(0);origin=(lo+hi)/2;origin[2]=lo[2];return {name:v-origin for name,v,*_ in chunks},hi-lo


def alpha_points(asset,prefix,part):
 """Seven barycentric samples/triangle, source alpha>=128; not a raster."""
 chunks=asset.geometry(prefix);allv=np.concatenate([v for _,v,*_ in chunks]);lo=allv.min(0);hi=allv.max(0);pivot=(lo+hi)/2;pivot[2]=lo[2]
 name,v,t,uv,material=next(c for c in chunks if c[0]==part);im=asset.image(material);h,w=im.shape[:2];out=[]
 for weights in [(1,0,0),(0,1,0),(0,0,1),(.5,.5,0),(.5,0,.5),(0,.5,.5),(1/3,1/3,1/3)]:
  points=np.sum(v[t]*np.array(weights)[None,:,None],axis=1)-pivot;coords=np.sum(uv[t]*np.array(weights)[None,:,None],axis=1);xy=np.rint((coords%1)*[w-1,h-1]).astype(int);alpha=im[xy[:,1],xy[:,0],3];out.append(points[alpha>=128])
 return np.concatenate(out),pivot,hi-lo

def world(points,root,scale=1,yaw=0):
 c=math.cos(yaw);s=math.sin(yaw);r=np.array([[c,-s,0],[s,c,0],[0,0,1]])
 return(np.asarray(points)*scale)@r.T+root

def project(points,frame,cam,legacy=False):
 basis=cam.camera_basis(frame,legacy=legacy);p=np.asarray(points)-basis['origin'];z=p@np.array(basis['forward']);fl=basis['focal_pixels']
 return np.c_[540+fl*(p@np.array(basis['right']))/z,960-fl*(p@np.array(basis['up']))/z,z]
