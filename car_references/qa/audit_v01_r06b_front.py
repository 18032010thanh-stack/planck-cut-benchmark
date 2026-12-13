"""Source geometry, optical mathematics and scope audit. No Blender execution."""
import ast,hashlib,json,math,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent/'r05_vehicle_qa'));import audit_front_components as a
module=ROOT/'production/car_references/video01/vehicle.py';text=module.read_text();tree=ast.parse(text)
node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_clean_intake_position');namespace={};exec(compile(ast.Module(body=[node],type_ignores=[]),str(module),'exec'),namespace);f=namespace[node.name]
def jac(fn,p):
 h=1e-5;return np.column_stack([(np.array(fn(p+np.eye(3)[i]*h))-fn(p-np.eye(3)[i]*h))/(2*h) for i in range(3)])
def normal_audit(v,n,t,new):
 c0=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);c1=np.cross(new[t[:,1]]-new[t[:,0]],new[t[:,2]]-new[t[:,0]])
 cn=n[t].copy()
 for fi,ids in enumerate(t):
  oe=[v[ids[1]]-v[ids[0]],v[ids[2]]-v[ids[0]]];ne=[new[ids[1]]-new[ids[0]],new[ids[2]]-new[ids[0]]]
  oc,nc=np.cross(*oe),np.cross(*ne)
  if min(np.linalg.norm(oc),np.linalg.norm(nc))<1e-12:continue
  ob=np.column_stack([*oe,oc/np.linalg.norm(oc)]);nb=np.column_stack([*ne,nc/np.linalg.norm(nc)]);nm=np.linalg.inv(nb).T@ob.T
  cn[fi]=(nm@n[ids].T).T;cn[fi]/=np.linalg.norm(cn[fi],axis=1)[:,None]
 valid=(np.linalg.norm(c0,axis=1)>1e-12)&(np.linalg.norm(c1,axis=1)>1e-12)
 cosine=lambda c,nn:(c*nn.mean(1)).sum(1)/np.maximum(np.linalg.norm(c,axis=1)*np.linalg.norm(nn.mean(1),axis=1),1e-20)
 before=int(np.sum(valid&(cosine(c0,n[t])<-.25)));after=int(np.sum(valid&(cosine(c1,cn)<-.25)))
 assert after<=before
 ratios=np.linalg.norm(c1[valid],axis=1)/np.linalg.norm(c0[valid],axis=1)
 return {'opposed_before':before,'opposed_after':after,'face_area_ratio_range':[float(ratios.min()),float(ratios.max())]}
v,n,t=a.load(4);part=next(c for c in a.components(v,t) if c['vertices']==553 and c['lo'][1]<-2.15 and c['hi'][1]<-1.7);ids=part['indices'];faces=t[part['face_indices']];new=v.copy();new[ids]=np.array([f(p) for p in v[ids]])
samples=list(v[ids])+list(v[faces].mean(1))
for weights in ((.6,.2,.2),(.2,.6,.2),(.2,.2,.6)):samples+=list((v[faces]*np.array(weights)[None,:,None]).sum(1))
determinants=[np.linalg.det(jac(f,p)) for p in samples];assert min(determinants)>.1
assert np.array_equal(v[ids].min(0),new[ids].min(0)) and np.array_equal(v[ids].max(0),new[ids].max(0))
body={'vertices':len(ids),'faces':len(faces),'changed_vertices':int(np.sum(np.linalg.norm(new[ids]-v[ids],axis=1)>1e-10)),'bounds_before':[v[ids].min(0).tolist(),v[ids].max(0).tolist()],'bounds_after':[new[ids].min(0).tolist(),new[ids].max(0).tolist()],'minimum_jacobian':float(min(determinants)),'jacobian_samples':len(samples),'max_displacement_m':float(np.linalg.norm(new[ids]-v[ids],axis=1).max()),**normal_audit(v,n,faces,new)}
gv,gn,gt=a.load(8);mask=(abs(gv[:,0])<.39)&(gv[:,1]<-2.06)&(gv[:,1]>-2.16)&(gv[:,2]>.21)&(gv[:,2]<.44);face_mask=mask[gt].all(1);assert int(mask.sum())==9752 and int(face_mask.sum())==5644 and not np.any(mask[gt].any(1)&~face_mask)
def gmap(p):
 x,_,z=f((p[0],-2.22,p[2]));return x,p[1],z
gnew=gv.copy();gnew[mask]=np.array([gmap(p) for p in gv[mask]])
grille={'vertices':int(mask.sum()),'faces':int(face_mask.sum()),'minimum_sampled_jacobian':float(min(np.linalg.det(jac(gmap,p)) for p in gv[mask][::20])),'bounds_before':[gv[mask].min(0).tolist(),gv[mask].max(0).tolist()],'bounds_after':[gnew[mask].min(0).tolist(),gnew[mask].max(0).tolist()],**normal_audit(gv,gn,gt[face_mask],gnew)}
# Exact triangle intersections replicate the Blender BVH's visible-surface hit.
hv,hn,ht=a.load(7);keep=(hv[ht][:,:,2]>.53).all(1)&(hv[ht][:,:,1]<-1.70).all(1);ht=ht[keep];tri=hv[ht];e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0]
def optic_hit(p,d):
 hh=np.cross(d,e2);det=(e1*hh).sum(1);ok=np.abs(det)>1e-10;inv=np.zeros_like(det);inv[ok]=1/det[ok];s=p-tri[:,0];u=inv*(s*hh).sum(1);q=np.cross(s,e1);w=inv*(q@d);dist=inv*(e2*q).sum(1);ok&=(u>=-1e-8)&(w>=-1e-8)&(u+w<=1.0000001)&(dist>=0)&(dist<.08)
 inds=np.flatnonzero(ok);assert len(inds);i=inds[np.argmax(dist[inds])];normal=np.cross(e1[i],e2[i]);normal/=np.linalg.norm(normal)
 if normal@d<0:normal=-normal
 return p+d*dist[i]+normal*.00035,float(dist[i]),i,normal
fits=json.loads((HERE.parent/'r05_vehicle_qa/SOURCE_HALO_FITS.json').read_text());halos=[];bad=0
for fit in fits:
 c=np.array(fit['center']);d=np.array(fit['normal']);d/=np.linalg.norm(d);aa=np.cross(d,[0,0,1]);aa/=np.linalg.norm(aa);bb=np.cross(d,aa);outer=abs(c[0])>.52;radii=[(.0505 if outer else .0485,.0015)]+([(.033,.00115)] if outer else [])
 for radius,half in radii:
  pts=[];offsets=[];clearance=[]
  for rr in (radius-half,radius+half):
   for i in range(96):
    p=c+rr*(math.cos(i*math.tau/96)*aa+math.sin(i*math.tau/96)*bb)
    if outer and radius<.04:
     result,depth,index,normal=optic_hit(p,d);offsets.append(depth);clearance.append(float((result-(p+d*depth))@normal));p=result
    else:p=p+d*.0003
    pts.append(p)
  pts=np.array(pts)
  for i in range(96):
   q=pts[[i,96+i,96+(i+1)%96,(i+1)%96]];bad+=int(np.cross(q[1]-q[0],q[2]-q[0])@d<0)
  halos.append({'source_component':fit['component'],'radius':radius,'surface_samples':len(offsets),'surface_offset_range':([min(offsets),max(offsets)] if offsets else None),'clearance_range':([min(clearance),max(clearance)] if clearance else None)})
assert bad==0
# Recreate the actual-source lower profile and the new closed thin strip.
positive=[(0.,-2.189878,.188286),(.353421,-2.159875,.180929),(.553637,-2.108241,.179123),(.630119,-2.049594,.164696),(.725716,-1.973686,.163099),(.775690,-1.842306,.163593)]
targets=[(-.770880,-1.841821,.160297),(-.728865,-1.980925,.168665),(-.634457,-2.075333,.177164),(-.471678,-2.148356,.191116),(-.201019,-2.180470,.188242)]+positive;profile=[];selected_ids=[];errors=[]
for q in targets:
 i=min(ids,key=lambda k:np.linalg.norm(new[k]-q));profile.append(new[i]);selected_ids.append(i);errors.append(float(np.linalg.norm(new[i]-q)))
assert max(errors)<.012
inside=[];outside=[];size=len(profile)
for i,p in enumerate(profile):
 tangent=profile[min(i+1,size-1)]-profile[max(0,i-1)];normal=np.array([tangent[1],-tangent[0],0]);normal/=np.linalg.norm(normal);inner=p-normal*.025;outer=p+normal*.035;inner[2]=outer[2]=p[2]-.001;inside.append(inner);outside.append(outer)
verts=np.array(inside+outside);verts=np.concatenate([verts,verts-[0,0,.012]]);fs=[]
for i in range(size-1):fs.extend([(i,size+i,size+i+1,i+1),(2*size+i,2*size+i+1,3*size+i+1,3*size+i),(size+i,3*size+i,3*size+i+1,size+i+1),(i,i+1,2*size+i+1,2*size+i)])
fs.extend([(0,2*size,3*size,size),(size-1,2*size-1,4*size-1,3*size-1)]);edges={}
for face in fs:
 for q,w in zip(face,face[1:]+face[:1]):edges[tuple(sorted((q,w)))]=edges.get(tuple(sorted((q,w))),0)+1
assert set(edges.values())=={2}
splitter={'source_edge_ids':selected_ids,'profile_points':[p.tolist() for p in profile],'max_source_anchor_recovery_error_m':max(errors),'overhang_m':.035,'overlap_m':.025,'thickness_m':.012,'mesh_vertices':len(verts),'mesh_faces':len(fs),'nonmanifold_edges':0,'bounds':[verts.min(0).tolist(),verts.max(0).tolist()]}
def fresnel(cos,eta):
 sin2=(1-cos*cos)/(eta*eta)
 if sin2>=1:return 1.
 cost=math.sqrt(1-sin2);rs=(cos-eta*cost)/(cos+eta*cost);rp=(eta*cos-cost)/(eta*cos+cost);return (rs*rs+rp*rp)/2
optical=[]
for cosine in (1,.7142740621490551,.6251158623335915,.326271879592414,.20709819782326672,.02,.0001):
 front=fresnel(cosine,1.45);back_input=1.45+(1/1.45-1.45);back=fresnel(cosine,1/back_input);assert abs(front-back)<1e-14
 optical.append({'abs_incidence_cos':cosine,'front':front,'back':back,'uncorrected_back':fresnel(cosine,1/1.45)})
baseline=(HERE/'vehicle_before_r07_front.py').read_text();oldtree=ast.parse(baseline);old={n.name:ast.get_source_segment(baseline,n) for n in oldtree.body if isinstance(n,ast.FunctionDef)};current={n.name:ast.get_source_segment(text,n) for n in tree.body if isinstance(n,ast.FunctionDef)};changed=[k for k in old if current[k]!=old[k]];allowed={'_thin_glass','_clean_intake_position','_adapt_clean_front_intake','_clean_front_optics','_clean_splitter','build_vehicle'};assert set(changed)<=allowed
report={'status':'NUMERIC_CANDIDATE_REQUIRES_GITHUB_CANARY','source_asset_sha256':hashlib.sha256((ROOT/'production/car_references/assets/road-bmw-m3-e46.glb').read_bytes()).hexdigest(),'baseline_vehicle_sha256':hashlib.sha256(baseline.encode()).hexdigest(),'vehicle_sha256':hashlib.sha256(text.encode()).hexdigest(),'changed_existing_functions':changed,'new_functions':[k for k in current if k not in old],'body':body,'grille':grille,'halo_surface_binding':halos,'halo_opposed_quads':bad,'splitter':splitter,'thin_sheet_fresnel':optical,'preserved':'Exterior body envelope, wheels/rims/contacts, headliner, dirty weathering/damage geometry, repair state geometry, all source licensing, camera transforms. Shared glass has corrected backface behavior on every state.','actual_canary_required':[52,69,101,258,270,410,466]}
(HERE/'R06B_FRONT_AND_GLASS_NUMERIC_AUDIT.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('splitter','halo_surface_binding','thin_sheet_fresnel')},indent=2))
print('splitter bounds',splitter['bounds'],'halo bound samples',sum(q['surface_samples'] for q in halos),'fresnel front/back max error',max(abs(q['front']-q['back']) for q in optical))
