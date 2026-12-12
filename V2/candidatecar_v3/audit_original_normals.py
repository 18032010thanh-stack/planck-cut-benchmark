import json,struct,numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent;f=P.parent/'assets/decoded/nissan_gtr_r35.glb';raw=f.read_bytes();pos=12;parts={}
while pos<len(raw):
 n,k=struct.unpack_from('<II',raw,pos);parts[k]=raw[pos+8:pos+8+n];pos+=8+n
j=json.loads(parts[0x4e4f534a]);b=parts[0x004e4942]
dtypes={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32};sizes={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def acc(i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];dtype=np.dtype(dtypes[a['componentType']]);c=sizes[a['type']];offset=v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',c*dtype.itemsize)
 r=np.ndarray((a['count'],c),dtype=dtype,buffer=b,offset=offset,strides=(stride,dtype.itemsize)).copy()
 if a.get('normalized'):
  info=np.iinfo(dtype);r=np.maximum(r.astype(float)/info.max,-1)
 return r
out=[]
for mesh in j['meshes']:
 if not any(k in mesh.get('name','') for k in ['r35_body_','r35_hood_','r35_trunk_','r35_roof_','r35_door_','r35_bumper_R_']):continue
 for prim in mesh['primitives']:
  mat=j['materials'][prim['material']]['name']
  if mat!='r35_paint':continue
  xyz=acc(prim['attributes']['POSITION']);norm=acc(prim['attributes']['NORMAL']);norm/=np.maximum(1e-10,np.linalg.norm(norm,axis=1)[:,None]);idx=acc(prim['indices']).reshape(-1,3).astype(int)
  tris=norm[idx];spread=np.max(np.linalg.norm(tris-tris[:,0,None,:],axis=2),axis=1)
  face=np.cross(xyz[idx[:,1]]-xyz[idx[:,0]],xyz[idx[:,2]]-xyz[idx[:,0]]);face/=np.maximum(1e-10,np.linalg.norm(face,axis=1)[:,None]);match=np.mean(np.sum(tris*face[:,None,:],axis=2),axis=1)
  unique,ncount=np.unique(xyz,axis=0,return_counts=True)
  out.append({'name':mesh['name'],'vertex_count':len(xyz),'triangles':len(idx),'source_normal_encoding':'signed normalized int8','triangle_fraction_nearly_constant_normal':float(np.mean(spread<.016)),'triangle_spread_median':float(np.median(spread)),'face_dot_stored_normal_median_in_accessor_coords':float(np.median(match)),'coincident_extra_vertices':int(len(xyz)-len(unique)),'max_coincident_group':int(ncount.max())})
(P/'ORIGINAL_R35_NORMAL_AUDIT.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
