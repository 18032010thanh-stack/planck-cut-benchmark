from pathlib import Path
import argparse,struct
import numpy as np,json,math
from scipy.spatial import Delaunay
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve
D=Path(__file__).resolve().parent
parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
Q=next(r for r in json.load(open(D/'annulus_loops_exact.json')) if r['rings']==8.1)
outer3=np.array(Q['loops'][0]['points']);outer=outer3[:,[0,2]]
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def inside(p,poly,eps=1e-9):
 c=False
 for a,b in zip(poly,np.roll(poly,-1,axis=0)):
  ab=b-a;ap=p-a
  if abs(cross(ab,ap))<eps and np.dot(ap,p-b)<=eps:return True
  if ((a[1]>p[1])!=(b[1]>p[1])) and p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]:c=not c
 return c
def dist_edge(p,a,b):
 d=b-a;t=np.clip(np.dot(p-a,d)/np.dot(d,d),0,1);return np.linalg.norm(p-(a+t*d))
def rounded_trapezoid(top=.383,floor=.205,half_top=.345,half_bottom=.300,r=.018,step=.010):
 corners=np.array([[-half_top,top],[-half_bottom,floor],[half_bottom,floor],[half_top,top]])
 arcs=[]
 for i,v in enumerate(corners):
  a=corners[i-1]-v;b=corners[(i+1)%4]-v;a/=np.linalg.norm(a);b/=np.linalg.norm(b);ang=math.acos(np.clip(a@b,-1,1));t=r/math.tan(ang/2);bi=(a+b)/np.linalg.norm(a+b);ctr=v+bi*r/math.sin(ang/2);st=v+a*t;en=v+b*t;aa=math.atan2(*(st-ctr)[::-1]);bb=math.atan2(*(en-ctr)[::-1]);sweep=(bb-aa)%(2*math.pi)
  if sweep>math.pi:raise RuntimeError('Corner sweep wrong')
  n=max(3,math.ceil(r*sweep/step));arc=np.array([ctr+r*np.array([math.cos(aa+sweep*k/n),math.sin(aa+sweep*k/n)])for k in range(n+1)]);arcs.append(arc)
 result=[]
 for i,arc in enumerate(arcs):
  result.extend(arc);a=arc[-1];b=arcs[(i+1)%4][0];n=math.ceil(np.linalg.norm(b-a)/step)
  result.extend(a+(b-a)*k/n for k in range(1,n))
 return np.array(result)
hole=rounded_trapezoid();outside=[p.tolist()for p in hole if not inside(p,outer)]
print('hole pts',len(hole),'outside',outside[:6],len(outside));
if outside:raise RuntimeError('Target opening crosses preserved source seam')
points=list(outer)+list(hole);outer_ids=list(range(len(outer)));hole_ids=list(range(len(outer),len(points)));boundary_count=len(points)
for x in np.arange(-.40,.40,.014):
 for z in np.arange(.20,.48,.014):
  p=np.array([x,z])
  if not inside(p,outer) or inside(p,hole):continue
  if min(dist_edge(p,a,b)for poly in (outer,hole)for a,b in zip(poly,np.roll(poly,-1,axis=0)))<.006:continue
  points.append(p)
points=np.array(points);tris=[list(t)for t in Delaunay(points).simplices]
for t in tris:
 if cross(points[t[1]]-points[t[0]],points[t[2]]-points[t[0]])<0:t[1],t[2]=t[2],t[1]
constraints=[]
for loop in (outer_ids,hole_ids):constraints.extend(tuple(sorted((a,b)))for a,b in zip(loop,loop[1:]+loop[:1]))
locked=set()
def edge_map():
 edges={}
 for fi,t in enumerate(tris):
  for a,b in zip(t,t[1:]+t[:1]):edges.setdefault(tuple(sorted((a,b))),[]).append(fi)
 return edges
def proper_cross(a,b,c,d):
 return cross(b-a,c-a)*cross(b-a,d-a)<-1e-16 and cross(d-c,a-c)*cross(d-c,b-c)<-1e-16
flips=0
for seg in constraints:
 for it in range(4000):
  edges=edge_map()
  if seg in edges:locked.add(seg);break
  sa,sb=points[list(seg)];candidates=[(e,fs)for e,fs in edges.items()if len(fs)==2 and e not in locked and proper_cross(sa,sb,*points[list(e)])]
  success=False
  for (a,b),(f1,f2)in candidates:
   c=next(i for i in tris[f1]if i not in (a,b));d=next(i for i in tris[f2]if i not in (a,b))
   if not proper_cross(points[a],points[b],points[c],points[d]):continue
   new=[[c,d,a],[d,c,b]]
   for t in new:
    if cross(points[t[1]]-points[t[0]],points[t[2]]-points[t[0]])<0:t[1],t[2]=t[2],t[1]
   tris[f1],tris[f2]=new;flips+=1;success=True;break
  if not success:raise RuntimeError(('Cannot insert constrained seam edge',seg,it,len(candidates)))
 else:raise RuntimeError('Constraint insertion did not terminate')
tris=np.array([t for t in tris if inside(points[t].mean(0),outer) and not inside(points[t].mean(0),hole)],int)
edges={}
for fi,t in enumerate(tris):
 for a,b in zip(t,np.roll(t,-1)):edges.setdefault(tuple(sorted((int(a),int(b)))),[]).append(fi)
assert set(e for e,fs in edges.items()if len(fs)==1)==set(constraints)
# Smooth front panel as a single-valued Y(X,Z) graph. Dirichlet boundaries are exact outer seam and authored rim.
y=np.zeros(len(points));y[:len(outer)]=outer3[:,1]
for i in hole_ids:
 x,z=points[i];height=np.clip((z-.205)/(.383-.205),0,1);y[i]=-2.224-(.018*height)+.235*x*x
adj=[set()for p in points]
for a,b in edges:adj[a].add(b);adj[b].add(a)
free=list(range(boundary_count,len(points)));A=lil_matrix((len(free),len(free)));rhs=np.zeros(len(free));index={i:j for j,i in enumerate(free)}
for i in free:
 r=index[i]
 for j in adj[i]:
  w=1/np.linalg.norm(points[i]-points[j]);A[r,r]+=w
  if j in index:A[r,index[j]]-=w
  else:rhs[r]+=w*y[j]
y[free]=spsolve(A.tocsr(),rhs)
# Retain the measured source tangent collar at the physical seam; blend to
# the new Dirichlet surface away from it. This samples the existing surface,
# not a nonlinear map of its original coarse triangles.
raw=np.load(D/'bumper_welded.npz');raw_p,raw_t,raw_ids=raw['vertices'],raw['triangles'],raw['source_faces']
source_tris = raw_p[raw_t[np.isin(raw_ids, Q['faces'])]]
def source_front_y(p):
 values=[]
 for tri in source_tris:
  a,b,c=tri[:,[0,2]];den=cross(b-a,c-a)
  if abs(den)<1e-10:continue
  u=cross(p-a,c-a)/den;v=cross(b-a,p-a)/den
  if min(u,v,1-u-v)>=-1e-7:values.append((1-u-v)*tri[0,1]+u*tri[1,1]+v*tri[2,1])
 return min(values) if values else None
collar_samples=0
for i in free:
 distance=min(dist_edge(points[i],a,b) for a,b in zip(outer,np.roll(outer,-1,axis=0)))
 if distance>=.032:continue
 old=source_front_y(points[i])
 if old is None:continue
 t=np.clip((distance-.004)/.028,0,1);w=1-(t*t*t*(10+t*(-15+6*t)))

 y[i]=old*w+y[i]*(1-w);collar_samples+=1
# Fair only authored interior samples. Exact source seam and opening boundary
# are Dirichlet constraints; a 4 mm source tangent collar remains unmodified.
y_before_fair=y.copy()
for iteration in range(5):
 updated=y.copy()
 for i in free:
  distance=min(dist_edge(points[i],a,b) for a,b in zip(outer,np.roll(outer,-1,axis=0)))
  amount=.4*np.clip((distance-.004)/.014,0,1)
  neighbours=list(adj[i]);weights=np.array([1/np.linalg.norm(points[i]-points[j])for j in neighbours])
  target=float(np.dot(weights,y[neighbours])/weights.sum())
  updated[i]=y[i]*(1-amount)+target*amount
 y=updated
fairing_max=float(np.max(abs(y-y_before_fair)))
verts=np.c_[points[:,0],y,points[:,1]]
# Front surface triangles always face -Y and cannot fold in XZ because this is a constrained 2D triangulation.
n=np.cross(verts[tris[:,1]]-verts[tris[:,0]],verts[tris[:,2]]-verts[tris[:,0]]);areas=np.linalg.norm(n,axis=1)/2;assert n[:,1].max()<0
r={'schema':'V01_CLEAN_FRONT_NATIVE_RETOPO_DATA_R01','source_asset_sha256':'8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e','removed_source_face_ids':Q['faces'],'outer_source_welded_ids':Q['loops'][0]['vertices'],'source_boundary_positions':outer3.tolist(),'front_vertices':verts.tolist(),'front_triangles':tris.tolist(),'front_hole_indices':hole_ids,'front_outer_indices':outer_ids,'shape':{'upper_z':.383,'floor_z':.205,'upper_half_width':.345,'lower_half_width':.300,'corner_radius':.018,'front_y_upper_center':-2.242,'front_y_floor_center':-2.224,'front_bulge_x_squared':.235},'numeric':{'source_tangent_collar_samples':collar_samples,'authored_interior_fairing_iterations':5,'authored_interior_fairing_max_m':fairing_max,'vertices':len(verts),'triangles':len(tris),'constraints':len(constraints),'constrained_edge_flips':flips,'minimum_area_m2':float(areas.min()),'all_front_face_y_components_negative':bool(np.all(n[:,1]<0)),'boundary_loops':2,'nonmanifold_edges':int(sum(len(fs)>2 for fs in edges.values()))}}
# Reproduce source provenance and exact triangle/vertex guards as well as the patch.
ROOT=D.parents[2]
blob=(ROOT/'car_references/assets/road-bmw-m3-e46.glb').read_bytes()
import hashlib
assert hashlib.sha256(blob).hexdigest()==r['source_asset_sha256']
size=struct.unpack_from('<I',blob,12)[0];gltf=json.loads(blob[20:20+size]);binary=blob[28+size:]
def accessor(index):
 a=gltf['accessors'][index];view=gltf['bufferViews'][a['bufferView']]
 dtype={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']];width=np.dtype(dtype).itemsize;count={'VEC3':3,'SCALAR':1}[a['type']]
 return np.ndarray((a['count'],count),dtype=dtype,buffer=binary,offset=view.get('byteOffset',0)+a.get('byteOffset',0),strides=(view.get('byteStride',width*count),width)).copy()
primitive=gltf['meshes'][4]['primitives'][0];source=accessor(primitive['attributes']['POSITION'])[:,[0,2,1]]*[1,-1,1];source_faces=accessor(primitive['indices']).reshape(-1,3)
r['removed_source_faces']=[{'face':int(i),'vertices':source_faces[i].tolist(),'positions_car_m':source[source_faces[i]].tolist()}for i in r['removed_source_face_ids']]
r['apron_source_boundary']=[{'source_vertex':i,'position':source[i].tolist()}for i in [854,848,849,850,852,851,855,574,565,566,568,567,564,570,572]]
r['splitter_source_profile']=[{'source_vertex':i,'position':source[i].tolist()}for i in [853,658,687,719,708,388,407,404,381,356,357]]
r['derivation']={'source_title':'BMW M3 E46','source_author':'Márcio Meireles / MMC Works','source_license':'CC-BY-4.0','method':'Static source-bound native retopology; source tangent collar; no reference pixels','source_url':'https://sketchfab.com/3d-models/bmw-m3-e46-f1b00ff37d504629b10031da32bc7497','modified_components':'182 lower-intake annulus faces replaced in evaluated geometry only; separate attached lower apron, intake grille and splitter','not_acceptance':'Native multi-angle rendering and real-speed verification remain pending'}
Path(args.output).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r['numeric'])
