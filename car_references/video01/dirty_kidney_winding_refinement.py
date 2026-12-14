"""Dirty-only coherent reversal of ten mirrored source kidney-bar shells.

Run AFTER dirty_state_material_refinement. That material helper deliberately
checks the original source topology first. Only2418 triangles in the proven
closed -X bar shells are reversed; the other13706 native triangles keep their cycle.
Every source position, corner-normal/UV correspondence, material and transform
is retained. The implementation reuses the native-verified caliper BMesh and
(polygon, source vertex) correspondence method, with a bounded face subset.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import struct


REVISION = 'V01_R12_DIRTY_KIDNEY_COHERENT_WINDING_R01'
STATUS = 'CANDIDATE_PENDING_NATIVE_F195_F210_F226_AND_MOTION_QA'
MATERIAL_REVISION = 'V01_R12_DIRTY_MATERIALS_R02_BINDING'
SOURCE_PART = 'Object_22/front-bumper-grill_9/GLTF_SceneRootNode/root/Sketchfab_model'
ASSET_PATH = Path(__file__).resolve().parents[1]/'assets/road-bmw-m3-e46.glb'
ASSET_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
SOURCE_MATERIAL = 'Plastic_ext_gloss'
SOURCE_VERTEX_COUNT = 19984
SOURCE_FACE_COUNT = 16128
NATIVE_FACE_COUNT = 16124
SELECTED_FACE_COUNT = 2418
SELECTED_FACE_SHA256 = '8056c2c15458f29e483621df1e6947fde140bb69385a2ddba2687acabc0debd3'
SOURCE_POSITION_LIMIT_M = 1e-6
# Same native normal re-encoding budget used by the verified caliper helper.
# H36 native wheel receipts measured a maximum .007571627 vector error.
NORMAL_VECTOR_LIMIT = .008
OPPOSED_DOT_LIMIT = -.25


def _sha_points(points):
    return hashlib.sha256(b''.join(struct.pack('<3f',*p) for p in points)).hexdigest()


def _source_contract():
    """Pure exact-source parser, with no dependence on a camera or frame."""
    raw = ASSET_PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ASSET_SHA256:
        raise RuntimeError('Dirty kidney winding requires the reviewed licensed GLB')
    magic,version,total = struct.unpack_from('<4sII',raw)
    if magic != b'glTF' or version != 2 or total != len(raw):
        raise RuntimeError('Dirty kidney source container changed')
    chunks={}; offset=12
    while offset<len(raw):
        length,kind=struct.unpack_from('<II',raw,offset);offset+=8
        if kind in chunks or offset+length>len(raw):
            raise RuntimeError('Dirty kidney source GLB chunk changed')
        chunks[kind]=raw[offset:offset+length];offset+=length
    document=json.loads(chunks[0x4E4F534A]);binary=chunks[0x004E4942]
    nodes=[node for node in document['nodes'] if node.get('extras',{}).get('sourcePart')==SOURCE_PART]
    if len(nodes)!=1:
        raise RuntimeError('Dirty kidney source object missing or duplicated')
    node=nodes[0]
    if any(key in node for key in ('matrix','translation','rotation','scale')):
        raise RuntimeError('Dirty kidney source local transform changed')
    primitives=document['meshes'][node['mesh']]['primitives']
    if len(primitives)!=1:
        raise RuntimeError('Dirty kidney source primitive roster changed')
    primitive=primitives[0]
    if (primitive.get('mode',4)!=4 or set(primitive['attributes'])!={'POSITION','NORMAL'}
            or document['materials'][primitive['material']]['name']!=SOURCE_MATERIAL):
        raise RuntimeError('Dirty kidney source geometry/UV/material schema changed')
    def accessor(index):
        a=document['accessors'][index];view=document['bufferViews'][a['bufferView']]
        if a.get('sparse') or a.get('normalized') or view.get('buffer',0)!=0:
            raise RuntimeError('Dirty kidney source accessor changed')
        width={'SCALAR':1,'VEC3':3}[a['type']]
        code={5123:'H',5125:'I',5126:'f'}[a['componentType']]
        size=struct.calcsize('<'+code*width);stride=view.get('byteStride',size)
        start=view.get('byteOffset',0)+a.get('byteOffset',0)
        if stride<size or start+stride*(a['count']-1)+size>len(binary):
            raise RuntimeError('Dirty kidney source accessor exceeds its buffer')
        return tuple(struct.unpack_from('<'+code*width,binary,start+i*stride) for i in range(a['count']))
    convert=lambda p:(p[0],-p[2],p[1])
    points=tuple(convert(p) for p in accessor(primitive['attributes']['POSITION']))
    normals=tuple(convert(p) for p in accessor(primitive['attributes']['NORMAL']))
    indices=[r[0] for r in accessor(primitive['indices'])]
    faces=tuple(tuple(indices[i:i+3]) for i in range(0,len(indices),3))
    if (len(points),len(normals),len(faces))!=(SOURCE_VERTEX_COUNT,SOURCE_VERTEX_COUNT,SOURCE_FACE_COUNT):
        raise RuntimeError('Dirty kidney source counts changed')
    parent=list(range(len(points)))
    def find(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    for face in faces:
        for i in face[1:]:parent[find(i)]=find(face[0])
    groups={}
    for i in range(len(points)):groups.setdefault(find(i),[]).append(i)
    faces_by_group={}
    for i,face in enumerate(faces):faces_by_group.setdefault(find(face[0]),[]).append(i)
    bars=[]
    for group,ids in groups.items():
        lo=[min(points[i][k] for i in ids) for k in range(3)]
        hi=[max(points[i][k] for i in ids) for k in range(3)]
        if not (lo[0]>-.32 and hi[0]<.32 and hi[1]<-2.04 and lo[2]>.50 and hi[2]<.75):continue
        bars.append({'vertices':tuple(ids),'faces':tuple(faces_by_group[group]),
                     'side':'minus_x' if hi[0]<0 else 'plus_x','bounds':[lo,hi]})
    if len(bars)!=20 or sum(b['side']=='minus_x' for b in bars)!=10:
        raise RuntimeError('Dirty kidney twenty-shell source selection changed')
    selected=tuple(sorted(i for b in bars if b['side']=='minus_x' for i in b['faces']))
    selected_sha=hashlib.sha256(b''.join(struct.pack('<i',i) for i in selected)).hexdigest()
    if len(selected)!=SELECTED_FACE_COUNT or selected_sha!=SELECTED_FACE_SHA256:
        raise RuntimeError('Dirty kidney proven negative-shell face selection changed')
    return {'positions':points,'normals':normals,'faces':faces,'bars':bars,'selected_faces':selected,
            'source_position_sha256':_sha_points(points)}


def _edge_winding(faces):
    edges={}
    for face in faces:
        for a,b in zip(face,face[1:]+face[:1]):
            edges.setdefault(tuple(sorted((a,b))),[]).append(a<b)
    return {'boundary_edges':sum(len(v)==1 for v in edges.values()),
            'nonmanifold_edges':sum(len(v)>2 for v in edges.values()),
            'same_direction_edges':sum(len(v)==2 and v[0]==v[1] for v in edges.values()),
            'edge_count':len(edges)}


def _same_cycle(a,b):
    return any(a==b[i:]+b[:i] for i in range(3))


def _signed_volume(points,faces):
    # Centre locally before the sum to reduce cancellation on millimetre slats.
    ids=sorted(set(i for face in faces for i in face))
    center=tuple(sum(points[i][k] for i in ids)/len(ids) for k in range(3))
    value=0.
    for a,b,c in faces:
        x,y,z=(points[a][k]-center[k] for k in range(3))
        u,v,w=(points[b][k]-center[k] for k in range(3))
        r,s,t=(points[c][k]-center[k] for k in range(3))
        value+=x*(v*t-w*s)+y*(w*r-u*t)+z*(u*s-v*r)
    return value/6.


def _native_state(obj):
    mesh=obj.data;mesh.update()
    return {'position_sha256':_sha_points(tuple(v.co) for v in mesh.vertices),
        'positions':tuple(tuple(v.co) for v in mesh.vertices),
        'faces':tuple(tuple(p.vertices) for p in mesh.polygons),
        'normals':{(p.index,mesh.loops[li].vertex_index):tuple(mesh.corner_normals[li].vector)
                   for p in mesh.polygons for li in p.loop_indices},
        'uv':{layer.name:{(p.index,mesh.loops[li].vertex_index):tuple(layer.data[li].uv)
                          for p in mesh.polygons for li in p.loop_indices} for layer in mesh.uv_layers},
        'materials':tuple(mesh.materials),'material_indices':tuple(p.material_index for p in mesh.polygons),
        'object_material_slots':tuple((slot.link,slot.material) for slot in obj.material_slots),
        'smooth':tuple(p.use_smooth for p in mesh.polygons),'has_custom_normals':bool(mesh.has_custom_normals),
        'transform':tuple(float(v) for row in obj.matrix_world for v in row),
        'hide_flags':(obj.hide_render,obj.hide_viewport)}


def _face_normal_metrics(mesh,ids):
    from mathutils import Vector
    result=[]
    for i in ids:
        poly=mesh.polygons[i]
        mean=sum((Vector(mesh.corner_normals[li].vector) for li in poly.loop_indices),Vector())
        if mean.length<=1e-12:
            raise RuntimeError('Dirty kidney corner normals have no direction')
        result.append({'face':int(i),'dot':float(mean.normalized().dot(poly.normal)),
                       'mean_normal_length':float(mean.length/len(poly.loop_indices)),
                       'geometric_normal':tuple(float(v) for v in poly.normal),
                       'area_m2':float(poly.area)})
    return result


def _normal_summary(rows):
    opposed=[r for r in rows if r['dot']<OPPOSED_DOT_LIMIT]
    total=sum(r['area_m2'] for r in rows)
    return {'opposed_count':len(opposed),'opposed_faces':[r['face'] for r in opposed],
            'opposed_area_fraction':sum(r['area_m2'] for r in opposed)/total,
            'total_area_m2':total,'area_weighted_dot':sum(r['dot']*r['area_m2'] for r in rows)/total}


def _reverse_subset(obj,selected,before):
    """Native caliper method, selecting whole proven shells in a merged mesh."""
    import bmesh
    mesh=obj.data;bm=bmesh.new()
    try:
        bm.from_mesh(mesh);bm.faces.ensure_lookup_table()
        bmesh.ops.reverse_faces(bm,faces=[bm.faces[i] for i in selected])
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    if len(mesh.polygons)!=len(before['faces']):
        raise RuntimeError('Dirty kidney reversal changed polygon count')
    restored=[None]*len(mesh.loops)
    for poly in mesh.polygons:
        if set(poly.vertices)!=set(before['faces'][poly.index]):
            raise RuntimeError('Dirty kidney reversal changed polygon/source-vertex identity')
        for li in poly.loop_indices:
            key=(poly.index,mesh.loops[li].vertex_index)
            restored[li]=before['normals'][key]
            for layer in mesh.uv_layers:
                layer.data[li].uv=before['uv'][layer.name][key]
    mesh.normals_split_custom_set(restored)
    mesh.update()


def refine_dirty_kidney_winding(vehicle):
    """Dirty-only native receipt, separate from the preceding material receipt."""
    root=vehicle['root'];state=root.get('vehicle_state')
    if state!='dirty':
        return {'applied':False,'revision':REVISION,'state':state,'reason':'DIRTY_STATE_ONLY'}
    previous=root.get('dirty_kidney_winding_r12_json')
    if previous:
        record=json.loads(previous)
        if record.get('revision')==REVISION:return record
        raise RuntimeError('Another dirty kidney correction already exists')
    material_record=vehicle.get('diagnostics',{}).get('dirty_state_material_r12')
    if not material_record or material_record.get('revision')!=MATERIAL_REVISION or not material_record.get('applied'):
        raise RuntimeError('Dirty kidney winding must run after the frozen dirty material helper')
    if vehicle.get('source_sha256')!=ASSET_SHA256:
        raise RuntimeError('Dirty kidney vehicle source mismatch')
    source=_source_contract()
    candidates=[o for o in vehicle.get('objects',()) if o.type=='MESH' and o.get('sourcePart')==SOURCE_PART]
    if len(candidates)!=1:
        raise RuntimeError('Expected one native merged front grille for this dirty vehicle')
    obj=candidates[0];mesh=obj.data
    if mesh.users!=1:
        raise RuntimeError('Preceding dirty material helper must give face materials private mesh ownership')
    before=_native_state(obj)
    if (len(mesh.vertices),len(mesh.polygons),len(mesh.loops))!=(SOURCE_VERTEX_COUNT,NATIVE_FACE_COUNT,NATIVE_FACE_COUNT*3):
        raise RuntimeError('Dirty kidney imported source counts changed')
    if not before['has_custom_normals'] or len(before['uv']):
        raise RuntimeError('Dirty kidney imported source normal/UV contract changed')
    if not all(math.isfinite(x) for p in before['positions'] for x in p) or not all(math.isfinite(x) for n in before['normals'].values() for x in n):
        raise RuntimeError('Dirty kidney native geometry/normal contains nonfinite data')
    from .dirty_source_binding import source_mesh_contracts,bind_mesh_triangles
    binding_contract=source_mesh_contracts([SOURCE_PART])[SOURCE_PART]
    if binding_contract['faces']!=source['faces'] or binding_contract['positions']!=source['positions'] or binding_contract['native_triangles']!=NATIVE_FACE_COUNT:
        raise RuntimeError('Dirty kidney independent source/binding contracts disagree')
    raw_to_native,binding_proof=bind_mesh_triangles(mesh,binding_contract)
    bars=[{**bar,'raw_faces':bar['faces'],'faces':tuple(raw_to_native[i] for i in bar['faces'])} for bar in source['bars']]
    expected_native_selected=tuple(sorted(raw_to_native[i] for i in source['selected_faces']))
    if len(set(expected_native_selected))!=SELECTED_FACE_COUNT:
        raise RuntimeError('Dirty kidney selected source shell intersects a pruned duplicate triangle')
    from .vehicle import _dirty_attachment_position
    all_bar_faces=tuple(sorted(i for b in bars for i in b['faces']))
    # Source IDs remain exact even though the existing affine hood map moved
    # these slats. Use that shared existing function, never a camera-space fit.
    position_error=0.
    for bar in bars:
        for i in bar['vertices']:
            expected=_dirty_attachment_position(source['positions'][i],'kidney_grille')
            position_error=max(position_error,max(abs(a-b) for a,b in zip(before['positions'][i],expected)))
        for raw_i,i in zip(bar['raw_faces'],bar['faces']):
            if set(before['faces'][i])!=set(source['faces'][raw_i]):
                raise RuntimeError('Dirty kidney source face index/corner correspondence changed')
            material=obj.material_slots[before['material_indices'][i]].material
            if material is None or material.get('dirty_optic_role')!='kidney_bars' or material.get('dirty_state_material_revision')!=MATERIAL_REVISION:
                raise RuntimeError('Dirty kidney native slat no longer has its copied dirty material')
    if position_error>SOURCE_POSITION_LIMIT_M:
        raise RuntimeError('Dirty kidney current slat positions do not match the existing source attachment map')
    all_keys=[tuple(sorted(f)) for f in before['faces']]
    if len(set(all_keys))!=len(all_keys):
        raise RuntimeError('Dirty kidney merged source acquired duplicate triangles')
    # The shared binding has already proved COMPLETE unique source membership
    # and each allowed source orientation, including4 remote opposite duplicates.
    shells=[];selected=[]
    for bar in bars:
        ids=bar['faces'];faces=tuple(before['faces'][i] for i in ids)
        source_faces=tuple(source['faces'][i] for i in bar['raw_faces'])
        orientation={1 if _same_cycle(a,b) else -1 if _same_cycle(a,b[::-1]) else 0 for a,b in zip(faces,source_faces)}
        if len(orientation)!=1 or 0 in orientation:
            raise RuntimeError('Dirty kidney shell has mixed source orientation')
        orientation=next(iter(orientation));negative=bar['side']=='minus_x'
        if not negative and orientation!=1:
            raise RuntimeError('The proven positive kidney shell was unexpectedly reversed')
        edges=_edge_winding(faces)
        if edges['boundary_edges'] or edges['nonmanifold_edges'] or edges['same_direction_edges'] or len(bar['vertices'])-edges['edge_count']+len(ids)!=2:
            raise RuntimeError('Dirty kidney bar is not the proven closed coherent genus-zero shell')
        signed=_signed_volume(before['positions'],faces)
        reverse=negative and orientation==1
        if (reverse and signed>=0) or (not reverse and signed<=0):
            raise RuntimeError('Dirty kidney signed volume does not agree with the known shell orientation')
        metrics=_face_normal_metrics(mesh,ids);normal_summary=_normal_summary(metrics)
        # The native supplied normals must still agree with the structural
        # diagnosis; preserve them rather than reconstructing a smoothing field.
        if (reverse and normal_summary['area_weighted_dot']>-.90) or (not reverse and normal_summary['area_weighted_dot']<.90):
            raise RuntimeError('Dirty kidney native supplied-normal direction differs from the proven source shells')
        if reverse:selected.extend(ids)
        shells.append({'side':bar['side'],'faces':len(ids),'face_ids':tuple(ids),'vertices':len(bar['vertices']),
                       'source_orientation':orientation,'reversed':reverse,'edge_before':edges,
                       'volume_before_m3':signed,'normals_before':normal_summary})
    if len(selected) not in (0,SELECTED_FACE_COUNT):
        raise RuntimeError('Dirty kidney importer mixed corrected and uncorrected negative shells')
    baseline_metrics={row['face']:row for row in _face_normal_metrics(mesh,all_bar_faces)}
    if selected:
        if tuple(sorted(selected))!=expected_native_selected:
            raise RuntimeError('Dirty kidney selected triangles differ from the exact proven2418')
        _reverse_subset(obj,selected,before)
    after=_native_state(obj)
    protected=('position_sha256','materials','material_indices','object_material_slots','smooth','uv','has_custom_normals','transform','hide_flags')
    if any(before[k]!=after[k] for k in protected):
        raise RuntimeError('Dirty kidney winding changed a protected position/UV/material/pose attribute')
    selected=set(selected)
    for i,(old,new) in enumerate(zip(before['faces'],after['faces'])):
        expected=old[::-1] if i in selected else old
        if not _same_cycle(new,expected):
            raise RuntimeError('Dirty kidney changed an unselected cycle or failed a selected reversal')
    if set(before['normals'])!=set(after['normals']):
        raise RuntimeError('Dirty kidney normal corner identities changed')
    normal_error=max(math.dist(n,after['normals'][key]) for key,n in before['normals'].items())
    if normal_error>NORMAL_VECTOR_LIMIT:
        raise RuntimeError('Dirty kidney supplied corner-normal correspondence exceeded native re-encoding budget')
    for shell in shells:
        ids=shell.pop('face_ids');faces=tuple(after['faces'][i] for i in ids)
        edge_after=_edge_winding(faces);volume_after=_signed_volume(after['positions'],faces)
        if edge_after!=shell['edge_before']:
            raise RuntimeError('Dirty kidney reversal changed shell edge incidence/coherence')
        if volume_after<=0 or abs(abs(shell['volume_before_m3'])-volume_after)>1e-10:
            raise RuntimeError('Dirty kidney reversal did not preserve positive volume magnitude')
        shell['edge_after']=edge_after;shell['volume_after_m3']=volume_after
        shell['normals_after']=_normal_summary(_face_normal_metrics(mesh,ids))
    final_metrics=_face_normal_metrics(mesh,all_bar_faces)
    final_normals=_normal_summary(final_metrics)
    # Remaining authored corner-normal anomalies are reported, not repaired by
    # breaking a coherent shell or replacing imported normals.
    anomalies=[row for row in final_metrics if row['dot']<OPPOSED_DOT_LIMIT]
    predicted_anomalies=[];near_threshold=[];max_dot_residual=0.;max_geom_recalculation=0.
    for row in final_metrics:
        i=row['face'];old=baseline_metrics[i];sign=-1 if i in selected else 1
        predicted=sign*old['dot']
        if predicted<OPPOSED_DOT_LIMIT:predicted_anomalies.append(i)
        local_error=max(math.dist(before['normals'][(i,v)],after['normals'][(i,v)]) for v in before['faces'][i])
        geom_error=math.dist(row['geometric_normal'],tuple(sign*v for v in old['geometric_normal']))
        max_geom_recalculation=max(max_geom_recalculation,geom_error)
        denominator=old['mean_normal_length']-local_error
        if denominator<=1e-8:
            raise RuntimeError('Dirty kidney source normal mean is too degenerate for a bounded correspondence proof')
        # Triangle inequality for normalized mean normals, plus measured native
        # geometric-normal recalculation on byte-identical vertices. No changed
        # diagnostic dot threshold or arbitrary allowed anomaly count is used.
        bound=geom_error+2*local_error/denominator+2e-6
        residual=abs(row['dot']-predicted);max_dot_residual=max(max_dot_residual,residual)
        if residual>bound:
            raise RuntimeError('Dirty kidney final normal diagnostic differs beyond its native encoding bound')
        if abs(predicted-OPPOSED_DOT_LIMIT)<=bound:
            near_threshold.append({'face':i,'predicted_dot':predicted,'actual_dot':row['dot'],'bound':bound})
        elif (row['dot']<OPPOSED_DOT_LIMIT)!=(predicted<OPPOSED_DOT_LIMIT):
            raise RuntimeError('Dirty kidney acquired an unexplained opposed face')
    receipt={'applied':bool(selected),'revision':REVISION,'status':STATUS,'state':state,
        'source_asset_sha256':ASSET_SHA256,'source_part':SOURCE_PART,
        'selected_negative_face_ids_sha256':SELECTED_FACE_SHA256,'reversed_shells':sum(s['reversed'] for s in shells),
        'reversed_triangles':len(selected),'unselected_triangles_preserved':NATIVE_FACE_COUNT-len(selected),
        'source_raw_triangles':SOURCE_FACE_COUNT,'native_validated_triangles':NATIVE_FACE_COUNT,
        'complete_unique_source_triangle_binding':binding_proof,
        'selected_native_face_ids_sha256':hashlib.sha256(b''.join(struct.pack('<i',i) for i in expected_native_selected)).hexdigest(),
        'positive_shells_preserved':10,'shells':shells,
        'native_source_attachment_position_max_error_m':position_error,
        'source_attachment_position_limit_m':SOURCE_POSITION_LIMIT_M,
        'native_corner_normal_max_vector_error':normal_error,'normal_vector_limit':NORMAL_VECTOR_LIMIT,
        'position_sha256_unchanged':after['position_sha256'],'mesh_uv_layers':len(after['uv']),
        'normals_keyed_by':'original polygon index and source vertex index',
        'all_material_refs_indices_and_smooth_flags_unchanged':True,'all_transforms_and_hide_flags_unchanged':True,
        'final_bar_normal_summary':final_normals,'remaining_normal_anomalies':anomalies,
        'predicted_native_anomalies_before_reencoding':predicted_anomalies,
        'diagnostic_threshold_unchanged':OPPOSED_DOT_LIMIT,'near_threshold_native_encoding_cases':near_threshold,
        'max_final_dot_residual_from_coherent_reversal':max_dot_residual,
        'max_geometric_normal_recalculation_vector_error':max_geom_recalculation,
        'source_hypothetical_anomaly_count':9,'source_hypothetical_anomaly_area_fraction':.0005414860342132137,
        'limits':['Native re-encoding can move a nearly tangent normal across the diagnostic dot threshold; actual anomalies are listed.',
                  'Geometry, normal correspondence and construction success are not a visual acceptance score.'],
        'required_canaries':[195,210,226],'reference_pixels_used':False,'visual_pass':False}
    root['dirty_kidney_winding_r12_json']=json.dumps(receipt,sort_keys=True)
    vehicle.setdefault('diagnostics',{})['dirty_kidney_winding_r12']=receipt
    return receipt
