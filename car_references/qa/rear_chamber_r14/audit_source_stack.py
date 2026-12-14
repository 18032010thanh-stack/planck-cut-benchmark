#!/usr/bin/env python3
"""Pure source triangles/material and actual-camera audit; never runs Blender."""
from pathlib import Path
import struct,json,hashlib,sys,argparse
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from car_references.video01 import rear_lamp_diffusers_r13 as h
parser=argparse.ArgumentParser();parser.add_argument('--asset',type=Path,required=True);parser.add_argument('--receipts',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
raw=args.asset.read_bytes();assert hashlib.sha256(raw).hexdigest()=='8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
sz=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+sz]);binary=raw[28+sz:]
def acc(i):
 a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];width={'SCALAR':1,'VEC3':3}[a['type']];dt=np.dtype({5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]);return np.ndarray((a['count'],width),dt,binary,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',width*dt.itemsize),dt.itemsize)).copy()
parts={}
for n in doc['nodes']:
 sp=n.get('extras',{}).get('sourcePart','')
 if any(k in sp for k in ['Object_48/','Object_180/','Object_252/','Object_256/','Object_264/']):
  pr=doc['meshes'][n['mesh']]['primitives'][0];p=acc(pr['attributes']['POSITION']).astype(float)[:,[0,2,1]];p[:,1]*=-1;t=acc(pr['indices']).reshape(-1,3);t=t[np.all(p[t][:,:,1]>1.5,axis=1)];parts[n['name']]={'points':p,'faces':t,'triangles':p[t],'material':doc['materials'][pr['material']]}
red=parts['Object_256'];groups=h.connected_regions(red['faces'].tolist());inner=set()
for g in groups:
 ids={i for fi in g for i in red['faces'][fi]}
 if min(abs(red['points'][i][0]) for i in ids)<.40:inner.update(g)
new=[];labels=[]
def emit(poly,kind):
 if len(poly)<3:return
 p=np.array(poly,float);n=np.cross(p[1]-p[0],p[2]-p[0]);l=np.linalg.norm(n)
 if l<1e-10 or n[1]/l<=.075:return
 p[:,1]-=h.INSET_M
 for j in range(1,len(poly)-1):
  t=p[[0,j,j+1]]
  if np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))<1e-10:continue
  new.append(t);labels.append(kind)
for name in ['Object_48','Object_256']:
 for fi,t in enumerate(parts[name]['triangles']):
  poly=[tuple(p) for p in t]
  if name=='Object_48':emit(poly,'outer_white')
  elif fi in inner:
   emit(h.clip_height(poly,h.INNER_WHITE_BOTTOM_M,True),'inner_white');emit(h.clip_height(poly,h.INNER_WHITE_BOTTOM_M,False),'lower_red')
  else:emit(h.clip_height(poly,h.OUTER_RED_TOP_M,False),'lower_red')
assert {k:labels.count(k) for k in set(labels)}=={'outer_white':263,'inner_white':79,'lower_red':168}
tri=np.concatenate([p['triangles'] for p in parts.values()]+[np.array(new)]);names=[]
for name,p in parts.items():names += [name]*len(p['triangles'])
names += ['insert_'+k for k in labels]
e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0]
def cast(o,d):
 pv=np.cross(np.broadcast_to(d,e2.shape),e2);det=np.einsum('ij,ij->i',e1,pv);valid=abs(det)>1e-12;inv=np.divide(1,det,out=np.zeros_like(det),where=valid);tv=o-tri[:,0];u=np.einsum('ij,ij->i',tv,pv)*inv;q=np.cross(tv,e1);v=q@d*inv;dist=np.einsum('ij,ij->i',e2,q)*inv;keep=valid&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(dist>1e-7)
 ids=np.flatnonzero(keep);ids=ids[np.argsort(dist[ids])];rows=[]
 for i in ids:
  if rows and abs(dist[i]-rows[-1]['distance_m'])<1e-7 and names[i]==rows[-1]['part']:continue
  rows.append({'part':names[i],'distance_m':float(dist[i]),'hit_car_m':(o+d*dist[i]).tolist(),'triangle':int(i)})
 return rows
assert hashlib.sha256(Path(h.__file__).read_bytes()).hexdigest()=='9e389a94d4cb3af7c417ee4f77bf81b99959ca7ee85a9f3ae5c60f4879de402c'
rec=json.loads(args.receipts.read_text())[0];assert rec['frame_zero_based']==329 and rec['source']['git_sha']=='93a4b46468901eb02efbdb79498ad7e7a9a92ae0';cam=np.array(rec['camera']['matrix_world']).reshape(4,4);origin=cam[:3,3]-np.array(rec['builder_metadata']['vehicle_transform']['location']);focal=1280*rec['camera']['lens']/36
rays=[]
for x,y in [(470,688),(568,700),(470,641),(560,670)]:
 d=cam[:3,:3]@np.array([(x+.5-360)/focal,-(y+.5-640)/focal,-1.]);d/=np.linalg.norm(d);hits=cast(origin,d)
 rays.append({'pixel720':[x,y],'ray_direction_car':d.tolist(),'hits':hits[:8]})
# Project true 18mm vertical pitch at two actual source-derived insert locations.
def proj(p):
 c=(p-origin)@cam[:3,:3];return np.array([360+focal*c[0]/-c[2],640-focal*c[1]/-c[2]])
ribs=[]
for r in rays[2:]:
 hit=next(z for z in r['hits'] if z['part'].startswith('insert_'));p=np.array(hit['hit_car_m']);delta=proj(p+np.array([0,0,.018]))-proj(p)
 ribs.append({'pixel':r['pixel720'],'point_car':p.tolist(),'projected18mm_dxy_pixels':delta.tolist(),'projected_pitch_pixels':float(np.linalg.norm(delta))})
report={'schema':'REAR_CHAMBER_R14_PURE_LOCKED_SOURCE_STACK','source_asset_sha256':hashlib.sha256(raw).hexdigest(),'native_binding':rec['source'],'method':'Pure original GLB triangles plus exact native S329 insert-construction formula, actual native camera and vehicle transform; no local Blender or beauty rendering','native_triangle_counts_matched':{k:labels.count(k) for k in set(labels)},'materials':{n:p['material'] for n,p in parts.items()},'rays':rays,'rib_projection':ribs,'old_red_backing':{'Base Color':[.28,.018,.012,1.],'Roughness':.32,'Metallic':0.},'smoked_cover_neutral_transmission_per_crossing':.45,'nominal_two_crossings_factor':.45**2,'normalized_red_diffuse_coefficient_old_backing':.28*.45**2,'normalized_red_diffuse_coefficient_source_red_frame':1.*.45**2,'coefficient_ratio':1/.28,'coefficient_limit':'Material-only normal-incidence path coefficient before Fresnel, directions, lighting, occlusion, display transform; not a pixel prediction','white_rib_parameters':{'pitch_m':.018,'height_distance_m':.00025,'bump_strength':.35,'small_slope_bound_radians':.35*.00025*2*np.pi/.018,'small_slope_bound_degrees':float(np.rad2deg(.35*.00025*2*np.pi/.018))},'visual_pass':False,'native_candidate_pass':False}
report['limitations']=['Scoped ray-order intersections contain the five original rear-lamp parts and the exact derived inserts; they do not substitute a full native lighting or visibility render.','The finite-difference 18mm projection is a sampling/scale witness, not proof that the bump shader produces source-visible ribs.','The coefficients exclude Fresnel, environment directions, occlusion and display transfer; no predicted RGB or brightness gain is claimed.']
report['source_receipts_sha256']=hashlib.sha256(args.receipts.read_bytes()).hexdigest()
args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'output':str(args.output),'sha256':hashlib.sha256(args.output.read_bytes()).hexdigest(),'source_counts_match':True}))
