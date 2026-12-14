"""Read-only source shell audit for dirty E46 kidney bars.

No production correction and no Blender execution. Hypothetical triangle
reversals below exist only in NumPy arrays for topology/normal comparison.
The material canary is frozen independently and is not modified here.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
QA=ROOT/'car_references/qa/dirty_state_r12'
sys.path.insert(0,str(QA))
from audit_dirty_material_fields import ASSET_SHA, read_glb, components, dirty_function


def edge_report(faces):
    edges={}
    for face in faces.tolist():
        for a,b in zip(face,face[1:]+face[:1]):
            edges.setdefault(tuple(sorted((a,b))),[]).append(a<b)
    return {'edges':len(edges),'boundary_edges':sum(len(v)==1 for v in edges.values()),
        'nonmanifold_edges':sum(len(v)>2 for v in edges.values()),
        'same_direction_two_face_edges':sum(len(v)==2 and v[0]==v[1] for v in edges.values())}


def volume(points,faces):
    # Translation to a near centroid reduces cancellation for millimetre slats.
    q=points[faces]-points[np.unique(faces)].mean(0)
    return float(np.einsum('ij,ij->i',q[:,0],np.cross(q[:,1],q[:,2])).sum()/6)


def face_metrics(points,normals,faces):
    tri=points[faces]
    cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    area=np.linalg.norm(cross,axis=1)/2
    geometric=cross/np.maximum(2*area[:,None],1e-30)
    supplied=normals[faces].mean(1)
    supplied/=np.maximum(np.linalg.norm(supplied,axis=1)[:,None],1e-30)
    dot=(geometric*supplied).sum(1)
    return area,geometric,supplied,dot


def signed_solid_angle(points,faces,query):
    a,b,c=(points[faces]-query).transpose(1,0,2)
    numerator=np.einsum('ij,ij->i',a,np.cross(b,c))
    la,lb,lc=np.linalg.norm(a,axis=1),np.linalg.norm(b,axis=1),np.linalg.norm(c,axis=1)
    denominator=la*lb*lc+np.einsum('ij,ij->i',a,b)*lc+np.einsum('ij,ij->i',b,c)*la+np.einsum('ij,ij->i',c,a)*lb
    return float((2*np.arctan2(numerator,denominator)).sum())


def duplicate_coordinate_faces(points,faces):
    # Source is float32. Byte-exact point triples avoid proximity-based hiding.
    coordinate_keys=[tuple(sorted(tuple(np.asarray(points[i],dtype='<f4').tobytes()) for i in face)) for face in faces]
    return len(coordinate_keys)-len(set(coordinate_keys))


def main():
    gltf,load=read_glb();v,n,t=load(8)
    primitive=gltf['meshes'][8]['primitives'][0]
    rows=[];negative=[];selected=[]
    for component in components(v,t):
        lo,hi=component['lo'],component['hi']
        if not (lo[0]>-.32 and hi[0]<.32 and hi[1]<-2.04 and lo[2]>.50 and hi[2]<.75):continue
        ids=component['indices'];face_ids=component['faces'];faces=t[face_ids]
        area,geometric,supplied,dot=face_metrics(v,n,faces)
        center=v[ids].mean(0);sign='plus_x' if center[0]>0 else 'minus_x'
        edges=edge_report(faces);vol=volume(v,faces)
        threshold_faces=faces.copy();threshold_faces[dot<-.25]=threshold_faces[dot<-.25,::-1]
        reversed_faces=faces[:,::-1];ra,rg,rs,rdot=face_metrics(v,n,reversed_faces)
        front=supplied[:,1]<-.7;back=supplied[:,1]>.7
        largest=int(area.argmax());surface_point=v[faces[largest]].mean(0)
        outward=np.sign(vol)*geometric[largest]
        inside_query=surface_point-outward*.000005
        outside_query=surface_point+outward*.000005
        row={'side':sign,'center_car_m':center.tolist(),'bounds_car_m':[lo.tolist(),hi.tolist()],
            'vertices':len(ids),'faces':len(face_ids),'euler_V_minus_E_plus_F':len(ids)-edges['edges']+len(face_ids),
            'edge_topology':edges,'signed_volume_m3':vol,
            'center_solid_angle_div_4pi':signed_solid_angle(v,faces,center)/(4*np.pi),
            'center_note':'Vertex mean is outside these curved closed slats; it is not used as an inside/outside proof.',
            'surface_probe':{'source_face':int(face_ids[largest]),'offset_m':.000005,
                'inside_query_m':inside_query.tolist(),'outside_query_m':outside_query.tolist(),
                'inside_solid_angle_div_4pi':signed_solid_angle(v,faces,inside_query)/(4*np.pi),
                'outside_solid_angle_div_4pi':signed_solid_angle(v,faces,outside_query)/(4*np.pi)},
            'duplicate_exact_coordinate_triangles':duplicate_coordinate_faces(v,faces),
            'minimum_face_area_m2':float(area.min()),'total_area_m2':float(area.sum()),
            'supplied_normal_opposed_faces':int((dot<-.25).sum()),'supplied_normal_aligned_faces':int((dot>.25).sum()),
            'area_fraction_opposed':float(area[dot<-.25].sum()/area.sum()),
            'area_weighted_normal_alignment':float((dot*area).sum()/area.sum()),
            'front_surface':{'faces':int(front.sum()),'geometric_y_area_mean':float((geometric[front,1]*area[front]).sum()/area[front].sum()),'supplied_y_area_mean':float((supplied[front,1]*area[front]).sum()/area[front].sum())},
            'back_surface':{'faces':int(back.sum()),'geometric_y_area_mean':float((geometric[back,1]*area[back]).sum()/area[back].sum()),'supplied_y_area_mean':float((supplied[back,1]*area[back]).sum()/area[back].sum())},
            'threshold_only_reversal_edge_topology':edge_report(threshold_faces),
            'whole_shell_reversal':{'edge_topology':edge_report(reversed_faces),'signed_volume_m3':volume(v,reversed_faces),
                'opposed_faces':int((rdot<-.25).sum()),'opposed_area_fraction':float(area[rdot<-.25].sum()/area.sum()),
                'opposed_area_m2':float(area[rdot<-.25].sum()),'max_opposed_triangle_area_m2':float(area[rdot<-.25].max()) if (rdot<-.25).any() else 0.},
            'vertex_indices_sha256':hashlib.sha256(np.array(ids,dtype='<i4').tobytes()).hexdigest(),
            'face_indices':face_ids}
        if sign=='minus_x':negative.extend(face_ids)
        selected.extend(face_ids);rows.append(row)
    assert len(rows)==20
    assert all(r['euler_V_minus_E_plus_F']==2 and r['edge_topology']['boundary_edges']==0
               and r['edge_topology']['nonmanifold_edges']==0 and r['edge_topology']['same_direction_two_face_edges']==0
               and r['duplicate_exact_coordinate_triangles']==0 for r in rows)
    assert all(abs(abs(r['surface_probe']['inside_solid_angle_div_4pi'])-1)<1e-7
               and abs(r['surface_probe']['outside_solid_angle_div_4pi'])<1e-7 for r in rows)
    assert all(r['signed_volume_m3']>0 for r in rows if r['side']=='plus_x')
    assert all(r['signed_volume_m3']<0 for r in rows if r['side']=='minus_x')
    # Existing dirty kidney map is affine between the same two hood anchors.
    move=dirty_function();a=np.array([-.2785,-2.14,.62]);b=np.array([.2785,-2.14,.62])
    da=np.array(move(a,'hood'))-a;db=np.array(move(b,'hood'))-b
    jac=np.eye(3);jac[:,0]+=(db-da)/(b[0]-a[0])
    warped=v+da+(v[:,0:1]-a[0])/(b[0]-a[0])*(db-da)
    new_n=n@np.linalg.inv(jac)
    new_n/=np.linalg.norm(new_n,axis=1)[:,None]
    after=[]
    for r in rows:
        faces=t[r['face_indices']]
        area,geo,sup,dot=face_metrics(warped,new_n,faces)
        after.append({'side':r['side'],'center_x':r['center_car_m'][0],
            'signed_volume_m3':volume(warped,faces),'opposed_faces':int((dot<-.25).sum()),
            'area_fraction_opposed':float(area[dot<-.25].sum()/area.sum())})
    proposed=t.copy();proposed[negative]=proposed[negative,::-1]
    area,geo,sup,dot=face_metrics(v,n,t[selected]);fa,fg,fs,fd=face_metrics(v,n,proposed[selected])
    report={'schema':'V01_R12_KIDNEY_CLOSED_SHELL_READ_ONLY_AUDIT','status':'SOURCE_STRUCTURAL_CAUSE_ESTABLISHED_NATIVE_CORRECTION_NOT_IMPLEMENTED',
        'asset_sha256':ASSET_SHA,'source_part':'Object_22/front-bumper-grill_9/GLTF_SceneRootNode/root/Sketchfab_model',
        'source_mesh_counts':[len(v),len(t)],'source_attributes':sorted(primitive['attributes']),
        'source_glTF_material':gltf['materials'][primitive['material']],
        'rows':rows,'existing_dirty_affine_map':{'jacobian':jac.tolist(),'determinant':float(np.linalg.det(jac)),'per_shell':after},
        'hypothetical_whole_negative_shell_reversal':{'shells':10,'triangles':len(negative),
            'plus_x_shells_preserved':10,'all_other_triangles_preserved':len(t)-len(negative),
            'selected_bar_faces_opposed_before':int((dot<-.25).sum()),'selected_bar_faces_opposed_after':int((fd<-.25).sum()),
            'selected_area_fraction_opposed_before':float(area[dot<-.25].sum()/area.sum()),
            'selected_area_fraction_opposed_after':float(fa[fd<-.25].sum()/fa.sum()),
            'positions_uv_material_supplied_vertex_normals':'All unchanged in this hypothetical array operation; no native patch executed.',
            'negative_shell_face_indices_sha256':hashlib.sha256(np.asarray(sorted(negative),dtype='<i4').tobytes()).hexdigest()},
        'interpretation':'All20 bars are distinct closed genus-zero coherent shells. The ten−X shells have negative signed volume and inward geometric normals on both front and back, while supplied normals point outwards. This is not a deliberate pair of open opposite faces. The old dirty attachment map has positive determinant and cannot repair source orientation.',
        'remaining_normal_anomalies':'A few very small corner triangles have imperfect source normal agreement even after coherent reversal; retain exact source normal correspondence and report area/count rather than flipping isolated faces.',
        'native_evidence_distinction':'H195 actual reports2438 opposed faces before and after existing attachment deformation for wholeObject22; pure source float64 reports2440 wholeObject22/2400 selectedkidney. These are not identical measurements.',
        'implementation_scope_if_approved':'Separate dirty-only helper AFTER material candidate, because the frozen material candidate requires original exact topology hash. Reverse only10 proven−X coherent shells, preserving face index/corner data correspondence; leave other13710 triangles untouched.',
        'native_requirements':['accept already correctly oriented importer as no-op','verify exact source face identities modulo cyclic ordering','prove every negative shell coherent and inward before reversing','preserve every position/UV/material/smooth flag/transform and source-corner normal mapping','keep positive shells and all unselected faces unchanged','repeat195210226 material canaries only after baseline reviewed'],
        'production_files_changed':[],'no_Blender_executed':True,'visual_pass':False}
    output=Path(__file__).with_name('KIDNEY_CLOSED_SHELL_AUDIT.json');output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'negative_shell_triangles':len(negative),'summary':report['hypothetical_whole_negative_shell_reversal'],
        'old_affine_determinant':float(np.linalg.det(jac)),
        'threshold_only_new_inconsistent_edges_minus_x':sum(r['threshold_only_reversal_edge_topology']['same_direction_two_face_edges'] for r in rows if r['side']=='minus_x')},indent=2))


if __name__=='__main__':main()
