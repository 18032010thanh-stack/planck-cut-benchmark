"""Dirty-only coherent reversal of ten mirrored source kidney-bar shells.

Run AFTER dirty_state_material_refinement. That material helper deliberately
checks the original source topology first. Only2418 triangles in the proven
closed -X bar shells are reversed; the other13706 native triangles keep their cycle.
Every source position, corner-normal/UV correspondence, material and transform
is retained. One witnessed adjacent face-record swap changes only vertex11642's
cyclic fan entry, avoiding Blender4.3.2's beta=0 encoding dead band without
changing its target normal. All attributes follow exact source-triangle identity.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import struct


REVISION = 'V01_R12_DIRTY_KIDNEY_COHERENT_WINDING_R02_FAN_ENTRY'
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
INSTRUMENTATION_REVISION = 'V01_R12_DIRTY_KIDNEY_NORMAL_FAILURE_DIAGNOSTIC_R02_IDENTITY'
FAN_ENTRY_RAW_FACES = (9243,9244)
FAN_ENTRY_SOURCE_CYCLES = ((11640,11641,11642),(11643,11642,11644))
FAN_ENTRY_PIVOT = 11642
FAN_ENTRY_INCIDENT_RAW_FACES = (9243,9244,9245,9415,10466,10475)
FAN_ENTRY_REFERENCE_EDGES = ((11642,11641),(11642,11643))


def _sha_points(points):
    return hashlib.sha256(b''.join(struct.pack('<3f',*p) for p in points)).hexdigest()


def _sha_ints(values):
    return hashlib.sha256(b''.join(struct.pack('<i',v) for v in values)).hexdigest()


def _triangle_key(face):
    if len(face)!=3 or len(set(face))!=3:
        raise RuntimeError('Dirty kidney identity requires a nondegenerate source triangle')
    return tuple(sorted(int(v) for v in face))


def _raw_mapping_from_faces(faces,source_faces):
    by_key={_triangle_key(face):i for i,face in enumerate(faces)}
    if len(by_key)!=len(faces) or set(by_key)!={_triangle_key(f) for f in source_faces}:
        raise RuntimeError('Dirty kidney full unique source-triangle membership changed')
    return tuple(by_key[_triangle_key(face)] for face in source_faces)


def _fan_entry_permutation(before,source,raw_to_native,selected):
    """Pure identity-bound plan; no native index is assumed from a raw index."""
    count=len(before['faces']);forward=list(range(count));selected=set(selected)
    swaps=[];changed_vertices=[]
    if selected:
        a,b=FAN_ENTRY_RAW_FACES
        if tuple(source['faces'][i] for i in (a,b))!=FAN_ENTRY_SOURCE_CYCLES:
            raise RuntimeError('Dirty kidney witnessed source triangles changed')
        native_a,native_b=(raw_to_native[i] for i in (a,b))
        if native_b!=native_a+1 or not {native_a,native_b}<=selected:
            raise RuntimeError('Dirty kidney witnessed adjacent selected face order changed')
        for raw,native in ((a,native_a),(b,native_b)):
            if (_triangle_key(before['faces'][native])!=_triangle_key(source['faces'][raw]) or
                    not _same_cycle(before['faces'][native],source['faces'][raw])):
                raise RuntimeError('Dirty kidney fan-entry source identity/orientation changed')
        if set(before['faces'][native_a]) & set(before['faces'][native_b])!={FAN_ENTRY_PIVOT}:
            raise RuntimeError('Dirty kidney swap has an unexpected shared vertex')
        incident=tuple(i for i,f in enumerate(source['faces']) if FAN_ENTRY_PIVOT in f)
        if incident!=FAN_ENTRY_INCIDENT_RAW_FACES:
            raise RuntimeError('Dirty kidney witnessed pivot fan membership changed')
        incident_native=tuple(raw_to_native[i] for i in incident)
        if (not set(incident_native)<=selected or
                not all(before['smooth'][i] for i in incident_native) or
                len({before['material_indices'][i] for i in incident_native})!=1 or
                any(before['edge_sharp_by_vertices'].values())):
            raise RuntimeError('Dirty kidney witnessed smooth fan/material/zero-sharp state changed')
        normals=[before['normals'][(i,FAN_ENTRY_PIVOT)] for i in incident_native]
        if any(n!=normals[0] for n in normals[1:]):
            raise RuntimeError('Dirty kidney pivot no longer has one exact supplied fan normal')
        edges=[]
        for i in (native_a,native_b):
            cycle=before['faces'][i][::-1];k=cycle.index(FAN_ENTRY_PIVOT)
            edges.append((FAN_ENTRY_PIVOT,cycle[(k+1)%3]))
        if tuple(edges)!=FAN_ENTRY_REFERENCE_EDGES:
            raise RuntimeError('Dirty kidney proposed normal-space reference edges changed')
        forward[native_a],forward[native_b]=native_b,native_a
        # First incidence is checked over the COMPLETE mesh, not only the six
        # selected corners. The two records must change only this pivot entry.
        old_first={};new_first={}
        for face in before['faces']:
            key=_triangle_key(face)
            for v in face:old_first.setdefault(v,key)
        for old in forward:  # This two-entry exchange is its own inverse.
            face=before['faces'][old];key=_triangle_key(face)
            for v in face:new_first.setdefault(v,key)
        changed_vertices=sorted(v for v in old_first if old_first[v]!=new_first[v])
        if (changed_vertices!=[FAN_ENTRY_PIVOT] or
                old_first[FAN_ENTRY_PIVOT]!=_triangle_key(source['faces'][a]) or
                new_first[FAN_ENTRY_PIVOT]!=_triangle_key(source['faces'][b])):
            raise RuntimeError('Dirty kidney record swap affects another vertex fan entry')
        swaps=[{'raw_source_face':raw,'source_cycle':source['faces'][raw],
                'source_triangle_key':_triangle_key(source['faces'][raw]),
                'native_polygon_before':native,'native_polygon_after':forward[native]}
               for raw,native in ((a,native_a),(b,native_b))]
    forward=tuple(forward)
    if sorted(forward)!=list(range(count)) or any(forward[forward[i]]!=i for i in range(count)):
        raise RuntimeError('Dirty kidney two-record permutation is not an exact involution')
    post=tuple(forward[i] for i in raw_to_native)
    return {'schema':'DIRTY_SOURCE_TRIANGLE_FAN_ENTRY_PERMUTATION_R01',
        'applied':bool(selected),'reason':'T1 witnessed beta-zero dead band; preserve original target normal',
        'pivot_source_vertex':FAN_ENTRY_PIVOT,'swapped_source_faces':swaps,
        'reference_edges_before_after':FAN_ENTRY_REFERENCE_EDGES if selected else (),
        'changed_first_incidence_source_vertices':changed_vertices,
        'before_to_after_native_index':forward,'after_to_before_is_same_involution':True,
        'before_to_after_native_index_sha256':_sha_ints(forward),
        'raw_to_native_before':tuple(raw_to_native),'raw_to_native_after':post,
        'raw_to_native_before_sha256':_sha_ints(raw_to_native),
        'raw_to_native_after_sha256':_sha_ints(post),
        'raw_source_topology_i32_sha256':_sha_ints(v for f in source['faces'] for v in f),
        'map_encoding':'little-endian signed int32, source vertex indices unchanged',
        'preceding_material_receipt_map_phase':'BEFORE_WINDING_AND_FACE_RECORD_PERMUTATION',
        'target_normals_modified':False,'new_sharp_edges':False}


def _identity_view(state,before,permutation):
    """Reindex observations, never mesh data, into the original face identity."""
    forward=permutation['before_to_after_native_index']
    if len(state['faces'])!=len(before['faces']):
        raise RuntimeError('Dirty kidney permutation changed polygon count')
    for old,new in enumerate(forward):
        if _triangle_key(state['faces'][new])!=_triangle_key(before['faces'][old]):
            raise RuntimeError('Dirty kidney actual record order differs from its source-identity permutation')
    out=dict(state)
    for name in ('faces','smooth','material_indices','geometric_normals','polygon_areas'):
        if name in state:out[name]=tuple(state[name][new] for new in forward)
    for name in ('normals','loop_indices_by_corner'):
        out[name]={(forward[face],vertex):value for (face,vertex),value in state[name].items()}
    if 'uv' in state:
        out['uv']={name:{(forward[face],vertex):value for (face,vertex),value in rows.items()}
                   for name,rows in state['uv'].items()}
    return out


def _state_fingerprint(state):
    """Public-API persistence witness; normal equality transfers the .008 proof."""
    material_name=lambda m:None if m is None else m.name_full
    normal_keys=sorted(state['normals'])
    uv={name:hashlib.sha256(b''.join(struct.pack('<2f',*rows[k]) for k in sorted(rows))).hexdigest()
        for name,rows in state['uv'].items()}
    sharp=tuple((a,b,int(flag)) for (a,b),flag in sorted(state['edge_sharp_by_vertices'].items()))
    return {'position_sha256':state['position_sha256'],
        'native_ordered_triangle_i32_sha256':_sha_ints(v for face in state['faces'] for v in face),
        'native_corner_identity_i32_sha256':_sha_ints(v for key in normal_keys for v in key),
        'native_corner_normal_float32_sha256':_sha_points(state['normals'][key] for key in normal_keys),
        'material_names':[material_name(m) for m in state['materials']],
        'material_indices_i32_sha256':_sha_ints(state['material_indices']),
        'object_material_slots':[[link,material_name(material)] for link,material in state['object_material_slots']],
        'smooth_flags_u8_sha256':hashlib.sha256(bytes(state['smooth'])).hexdigest(),
        'uv_float32_sha256':uv,'has_custom_normals':state['has_custom_normals'],
        'normal_attribute_schema':[list(row) for row in state['normal_attributes']],
        'sharp_edge_i32_sha256':_sha_ints(v for edge in sharp for v in edge),
        'sharp_edge_count':sum(state['edge_sharp_by_vertices'].values()),
        'transform':list(state['transform']),'hide_flags':list(state['hide_flags'])}


def verify_dirty_kidney_winding_persistence(vehicle):
    """Read-only check for an already built/reopened dirty vehicle; never repair."""
    root=vehicle['root'];encoded=root.get('dirty_kidney_winding_r12_json')
    if root.get('vehicle_state')!='dirty' or not encoded:
        raise RuntimeError('Dirty kidney persistence verification requires its saved dirty receipt')
    record=json.loads(encoded)
    if record.get('revision')!=REVISION or record.get('normal_vector_limit')!=NORMAL_VECTOR_LIMIT:
        raise RuntimeError('Dirty kidney saved revision/normal guard differs')
    objects=[o for o in vehicle.get('objects',()) if o.type=='MESH' and o.get('sourcePart')==SOURCE_PART]
    if len(objects)!=1:raise RuntimeError('Dirty kidney persisted source object is missing or duplicated')
    current=_native_state(objects[0]);fingerprint=_state_fingerprint(current)
    expected=record['post_native_fingerprint']
    differences=[key for key in expected if fingerprint.get(key)!=expected[key]]
    if differences:
        raise RuntimeError('Dirty kidney saved geometry/normal/attribute fingerprint changed: '+', '.join(differences))
    source=_source_contract();mapping=_raw_mapping_from_faces(current['faces'],source['faces'])
    permutation=record['face_record_permutation']
    if (list(mapping)!=permutation['raw_to_native_after'] or
            _sha_ints(mapping)!=permutation['raw_to_native_after_sha256']):
        raise RuntimeError('Dirty kidney saved source-to-native face mapping changed')
    if (not math.isfinite(record['native_corner_normal_max_vector_error']) or
            record['native_corner_normal_max_vector_error']>NORMAL_VECTOR_LIMIT):
        raise RuntimeError('Dirty kidney saved normal receipt did not pass the original bound')
    return {'verified':True,'revision':REVISION,'native_fingerprint_exact':True,
        'post_raw_to_native_mapping_sha256':_sha_ints(mapping),
        'normal_bound_transferred_by_exact_float32_corner_normals':NORMAL_VECTOR_LIMIT,
        'native_corner_normal_max_vector_error':record['native_corner_normal_max_vector_error'],
        'verification_only_no_mesh_changes':True,'visual_pass':False}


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
        'hide_flags':(obj.hide_render,obj.hide_viewport),
        # Read-only failure evidence. None of these fields changes the repair
        # algorithm or its original protected-attribute/normal thresholds.
        'loop_indices_by_corner':{(p.index,mesh.loops[li].vertex_index):int(li)
                                  for p in mesh.polygons for li in p.loop_indices},
        'geometric_normals':tuple(tuple(p.normal) for p in mesh.polygons),
        'polygon_areas':tuple(float(p.area) for p in mesh.polygons),
        'edge_sharp_by_vertices':{tuple(sorted(e.vertices)):bool(e.use_edge_sharp)
                                  for e in mesh.edges},
        'normal_attributes':tuple((a.name,a.domain,a.data_type) for a in mesh.attributes
                                  if 'normal' in a.name.lower() or 'sharp' in a.name.lower())}


def _diagnostic_error_stats(values):
    """Pure numeric summary; nonfinite values are counted, never zero-filled."""
    rows=sorted(v for v in values if math.isfinite(v))
    probabilities=(0.,.50,.90,.95,.99,.999,1.)
    def quantile(p):
        if not rows:return None
        rank=p*(len(rows)-1);lo=int(math.floor(rank));hi=int(math.ceil(rank))
        return rows[lo]+(rows[hi]-rows[lo])*(rank-lo)
    return {'count':len(values),'finite_count':len(rows),
            'nonfinite_count':len(values)-len(rows),
            'above_unchanged_limit_count':sum(v>NORMAL_VECTOR_LIMIT for v in rows),
            'quantile_probabilities':probabilities,
            'quantiles':tuple(quantile(p) for p in probabilities),
            'max':rows[-1] if rows else None}


def _normal_inspection_snapshot(mesh):
    """Read a stage that the caller has already updated; no RNA mutation."""
    return {'faces':tuple(tuple(p.vertices) for p in mesh.polygons),
        'normals':{(p.index,mesh.loops[li].vertex_index):tuple(mesh.corner_normals[li].vector)
                       for p in mesh.polygons for li in p.loop_indices},
        'loop_indices_by_corner':{(p.index,mesh.loops[li].vertex_index):int(li)
                                  for p in mesh.polygons for li in p.loop_indices},
        'geometric_normals':tuple(tuple(p.normal) for p in mesh.polygons),
        'polygon_areas':tuple(float(p.area) for p in mesh.polygons),
        'smooth':tuple(p.use_smooth for p in mesh.polygons),
        'material_indices':tuple(p.material_index for p in mesh.polygons),
        'edge_sharp_by_vertices':{tuple(sorted(e.vertices)):bool(e.use_edge_sharp) for e in mesh.edges},
        'normal_attributes':tuple((a.name,a.domain,a.data_type) for a in mesh.attributes
                                  if 'normal' in a.name.lower() or 'sharp' in a.name.lower())}


def _normal_failure_payload(before,after,selected,raw_to_native,source,normal_error,material_names,after_bmesh,permutation=None):
    """Pure correspondence evidence for a failed existing guard, not a repair."""
    forward=tuple(range(len(before['faces']))) if permutation is None else permutation['before_to_after_native_index']
    errors={key:math.dist(value,after['normals'][key]) for key,value in before['normals'].items()}
    ordered=sorted(errors,key=lambda key:(not math.isfinite(errors[key]),
                   errors[key] if math.isfinite(errors[key]) else 0.),reverse=True)
    raw_by_native={}
    for raw,native in enumerate(raw_to_native):raw_by_native.setdefault(native,[]).append(raw)
    groups={name:[] for name in ('all','selected','unselected','smooth','flat',
                                  'selected_smooth','selected_flat','unselected_smooth','unselected_flat')}
    positive={raw_to_native[f] for bar in source['bars'] if bar['side']=='plus_x' for f in bar['faces']}
    groups.update({name:[] for name in ('negative_kidney','positive_kidney','other_grille')})
    exceeded=[];nonfinite=[]
    for key,error in errors.items():
        face,vertex=key;part='selected' if face in selected else 'unselected'
        shading='smooth' if before['smooth'][face] else 'flat'
        for name in ('all',part,shading,part+'_'+shading):groups[name].append(error)
        role='negative_kidney' if face in selected else 'positive_kidney' if face in positive else 'other_grille'
        groups[role].append(error)
        if not math.isfinite(error):nonfinite.append([face,vertex])
        elif error>NORMAL_VECTOR_LIMIT:exceeded.append([face,vertex,error])
    top=[]
    for face,vertex in ordered[:20]:
        key=(face,vertex);old=before['normals'][key];new=after['normals'][key]
        edges=[]
        for a,b in zip(before['faces'][face],before['faces'][face][1:]+before['faces'][face][:1]):
            edge=tuple(sorted((a,b)))
            edges.append({'vertices':edge,'sharp_before':before['edge_sharp_by_vertices'].get(edge),
                          'sharp_after_bmesh_before_setter':after_bmesh['edge_sharp_by_vertices'].get(edge),
                          'sharp_after':after['edge_sharp_by_vertices'].get(edge)})
        old_material=before['material_indices'][face];new_material=after['material_indices'][face]
        middle=after_bmesh['normals'][key]
        incident=sorted(k for k in before['normals'] if k[1]==vertex)
        top.append({'native_polygon':face,'native_polygon_before':face,
            'native_polygon_after_bmesh':forward[face],'native_polygon_after_setter':forward[face],
            'source_triangle_key':_triangle_key(before['faces'][face]),'source_vertex':vertex,
            'source_raw_face_ids':raw_by_native.get(face,[]),'selected_for_reverse':face in selected,
            'component_role':'negative_kidney' if face in selected else 'positive_kidney' if face in positive else 'other_grille',
            'vector_error':errors[key],'before_normal':old,'after_normal':new,
            'after_bmesh_before_setter_normal':middle,
            'before_to_bmesh_vector_error':math.dist(old,middle),
            'bmesh_to_setter_vector_error':math.dist(middle,new),
            'normal_dot_before_after':sum(a*b for a,b in zip(old,new)),
            'length_before':math.sqrt(sum(v*v for v in old)),
            'length_after':math.sqrt(sum(v*v for v in new)),
            'original_source_authored_normal_local':source['normals'][vertex],
            'position_before':before['positions'][vertex],'position_after':after['positions'][vertex],
            'loop_index_before':before['loop_indices_by_corner'][key],
            'loop_index_after_bmesh_before_setter':after_bmesh['loop_indices_by_corner'][key],
            'loop_index_after':after['loop_indices_by_corner'][key],
            'face_vertices_before':before['faces'][face],'face_vertices_after':after['faces'][face],
            'geometric_normal_before':before['geometric_normals'][face],
            'geometric_normal_after_bmesh_before_setter':after_bmesh['geometric_normals'][face],
            'geometric_normal_after':after['geometric_normals'][face],
            'face_area_before_m2':before['polygon_areas'][face],
            'face_area_after_bmesh_before_setter_m2':after_bmesh['polygon_areas'][face],
            'face_area_after_m2':after['polygon_areas'][face],
            'smooth_before':before['smooth'][face],'smooth_after':after['smooth'][face],
            'smooth_after_bmesh_before_setter':after_bmesh['smooth'][face],
            'material_index_before':old_material,'material_index_after':new_material,
            'material_index_after_bmesh_before_setter':after_bmesh['material_indices'][face],
            'material_name_before':material_names[old_material],
            'material_name_after':material_names[new_material],'face_edges':edges,
            'incident_vertex_corners_not_assumed_single_smooth_fan':[
                {'native_polygon':k[0],'native_polygon_before':k[0],
                 'native_polygon_after':forward[k[0]],'source_triangle_key':_triangle_key(before['faces'][k[0]]),
                 'selected':k[0] in selected,
                 'smooth':before['smooth'][k[0]],'before_normal':before['normals'][k],
                 'after_bmesh_before_setter_normal':after_bmesh['normals'][k],
                 'after_normal':after['normals'][k]} for k in incident]})
    before_edges=before['edge_sharp_by_vertices'];after_edges=after['edge_sharp_by_vertices']
    shared_edges=before_edges.keys() & after_edges.keys()
    changed_edges=[edge for edge in sorted(shared_edges) if before_edges[edge]!=after_edges[edge]]
    middle_edges=after_bmesh['edge_sharp_by_vertices']
    def stage_delta(a,b):
        shared=a.keys() & b.keys()
        return {'same_keys':a.keys()==b.keys(),'changed_keys':[key for key in sorted(shared) if a[key]!=b[key]]}
    return {'schema':INSTRUMENTATION_REVISION,'repair_revision':REVISION,
        'status':'EXISTING_NORMAL_GUARD_FAILED_DIAGNOSTIC_ONLY',
        'source_asset_sha256':ASSET_SHA256,'source_part':SOURCE_PART,
        'normal_vector_limit_unchanged':NORMAL_VECTOR_LIMIT,'max_vector_error':normal_error,
        'corner_key_definition':'before-native face identity and original source vertex; post stages reindexed by exact source triangle, actual native indices also recorded',
        'face_record_permutation':permutation,
        'group_statistics':{name:_diagnostic_error_stats(values) for name,values in groups.items()},
        'stage_corner_identity_keys_unchanged':before['normals'].keys()==after_bmesh['normals'].keys()==after['normals'].keys(),
        'before_to_after_bmesh_error_statistics':_diagnostic_error_stats([
            math.dist(n,after_bmesh['normals'][key]) for key,n in before['normals'].items()]),
        'after_bmesh_to_after_setter_error_statistics':_diagnostic_error_stats([
            math.dist(n,after['normals'][key]) for key,n in after_bmesh['normals'].items()]),
        'above_limit_corner_keys_and_errors':exceeded,'above_limit_corner_count':len(exceeded),
        'nonfinite_corner_keys':nonfinite,'top20_largest_corner_errors':top,
        'selected_polygon_count':len(selected),'native_polygon_count':len(before['faces']),
        'corner_count_before':len(before['normals']),'corner_count_after':len(after['normals']),
        'sharp_edge_count_before':sum(before_edges.values()),'sharp_edge_count_after':sum(after_edges.values()),
        'edge_keys_unchanged':before_edges.keys()==after_edges.keys(),
        'changed_sharp_edge_count':len(changed_edges),'changed_sharp_edge_keys':changed_edges,
        'sharp_edges_before_to_after_bmesh':stage_delta(before_edges,middle_edges),
        'sharp_edges_after_bmesh_to_after_setter':stage_delta(middle_edges,after_edges),
        'normal_attributes_before':before['normal_attributes'],'normal_attributes_after':after['normal_attributes'],
        'normal_attributes_after_bmesh_before_setter':after_bmesh['normal_attributes'],
        'position_sha256_before':before['position_sha256'],'position_sha256_after':after['position_sha256'],
        'has_custom_normals_before':before['has_custom_normals'],'has_custom_normals_after':after['has_custom_normals'],
        'limits':['Original source authored normals are local source data, not an inferred post-damage shading target.',
                  'No geometry, normals, sharp flags, material, threshold or repair algorithm is modified by this instrumentation.',
                  'The existing RuntimeError must still terminate the failed construction; no visual pass.']}


def _save_normal_failure(vehicle,obj,before,after,selected,raw_to_native,source,normal_error,after_bmesh,permutation=None):
    import bpy
    names=[m.name if m is not None else None for m in before['materials']]
    record=_normal_failure_payload(before,after,selected,raw_to_native,source,normal_error,names,after_bmesh,permutation)
    frame=int(bpy.context.scene.frame_current)
    record.update(frame=frame,blender_version=list(bpy.app.version),native_object=obj.name,
                  native_mesh=obj.data.name,module_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  run_id=os.environ.get('GITHUB_RUN_ID'),run_attempt=os.environ.get('GITHUB_RUN_ATTEMPT'),
                  source_commit=os.environ.get('GITHUB_SHA'))
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('Dirty kidney native diagnostic export is GitHub Actions only')
    scene_dir=os.environ.get('CAR_NATIVE_SCENE_DIR')
    output=(Path(scene_dir).resolve().parent/'receipts' if scene_dir else
            Path(__file__).resolve().parents[2]/'car_native_audit/receipts')
    path=output/'dirty_kidney_diagnostics'/('F%06d_normal_failure.json'%frame)
    # Preserve nonfinite diagnostics explicitly if any were encountered.
    def json_safe(value):
        if isinstance(value,float) and not math.isfinite(value):return repr(value)
        if isinstance(value,dict):return {k:json_safe(v) for k,v in value.items()}
        if isinstance(value,(tuple,list)):return [json_safe(v) for v in value]
        return value
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(json_safe(record),indent=2,sort_keys=True,allow_nan=False)+'\n')
    temporary.replace(path)
    vehicle.setdefault('diagnostics',{})['dirty_kidney_normal_guard_failure']=record
    print('DIRTY_KIDNEY_NORMAL_GUARD_DIAGNOSTIC '+json.dumps({
        'frame':frame,'max_vector_error':json_safe(normal_error),'limit':NORMAL_VECTOR_LIMIT,
        'above_limit_corners':record['above_limit_corner_count'],'file':str(path),
        'sha256':hashlib.sha256(path.read_bytes()).hexdigest()},allow_nan=False),flush=True)
    return str(path)


def _face_normal_metrics(mesh,ids,native_by_identity=None):
    from mathutils import Vector
    result=[]
    for i in ids:
        native=i if native_by_identity is None else native_by_identity[i]
        poly=mesh.polygons[native]
        mean=sum((Vector(mesh.corner_normals[li].vector) for li in poly.loop_indices),Vector())
        if mean.length<=1e-12:
            raise RuntimeError('Dirty kidney corner normals have no direction')
        result.append({'face':int(i),'native_polygon':int(native),'dot':float(mean.normalized().dot(poly.normal)),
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


def _reverse_subset(obj,selected,before,permutation):
    """Whole-shell reversal, one identity-keyed record swap, exact target restore."""
    import bmesh
    mesh=obj.data;bm=bmesh.new()
    forward=permutation['before_to_after_native_index']
    rank_by_key={_triangle_key(face):forward[i] for i,face in enumerate(before['faces'])}
    target_normals={(_triangle_key(before['faces'][i]),vertex):value
                    for (i,vertex),value in before['normals'].items()}
    target_uv={name:{(_triangle_key(before['faces'][i]),vertex):value for (i,vertex),value in rows.items()}
               for name,rows in before['uv'].items()}
    try:
        bm.from_mesh(mesh);bm.faces.ensure_lookup_table()
        bmesh.ops.reverse_faces(bm,faces=[bm.faces[i] for i in selected])
        # BMFaceSeq.sort remaps element records; never retain BMFace pointers
        # across it. The key is the unique original source vertex triple.
        bm.faces.sort(key=lambda face:rank_by_key[_triangle_key(tuple(v.index for v in face.verts))])
        bm.faces.index_update();bm.faces.ensure_lookup_table()
        for i,face in enumerate(bm.faces):
            if rank_by_key[_triangle_key(tuple(v.index for v in face.verts))]!=i:
                raise RuntimeError('Dirty kidney BMesh face-record permutation did not persist')
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    if len(mesh.polygons)!=len(before['faces']):
        raise RuntimeError('Dirty kidney reversal changed polygon count')
    after_bmesh_diagnostic=_identity_view(_normal_inspection_snapshot(mesh),before,permutation)
    restored=[None]*len(mesh.loops)
    for poly in mesh.polygons:
        triangle=_triangle_key(tuple(poly.vertices))
        if rank_by_key.get(triangle)!=poly.index:
            raise RuntimeError('Dirty kidney reversal changed source-triangle/native-record identity')
        for li in poly.loop_indices:
            key=(triangle,mesh.loops[li].vertex_index)
            restored[li]=target_normals[key]
            for layer in mesh.uv_layers:
                layer.data[li].uv=target_uv[layer.name][key]
    mesh.normals_split_custom_set(restored)
    mesh.update()
    return after_bmesh_diagnostic


def refine_dirty_kidney_winding(vehicle):
    """Dirty-only native receipt, separate from the preceding material receipt."""
    root=vehicle['root'];state=root.get('vehicle_state')
    if state!='dirty':
        return {'applied':False,'revision':REVISION,'state':state,'reason':'DIRTY_STATE_ONLY'}
    previous=root.get('dirty_kidney_winding_r12_json')
    if previous:
        record=json.loads(previous)
        if record.get('revision')==REVISION:
            verify_dirty_kidney_winding_persistence(vehicle)
            return record
        raise RuntimeError('Another dirty kidney correction already exists')
    material_record=vehicle.get('diagnostics',{}).get('dirty_state_material_r12')
    if not material_record or material_record.get('optics_revision', material_record.get('revision'))!=MATERIAL_REVISION or not material_record.get('applied'):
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
    permutation=_fan_entry_permutation(before,source,raw_to_native,selected)
    forward=permutation['before_to_after_native_index']
    after_bmesh_diagnostic=before
    if selected:
        if tuple(sorted(selected))!=expected_native_selected:
            raise RuntimeError('Dirty kidney selected triangles differ from the exact proven2418')
        after_bmesh_diagnostic=_reverse_subset(obj,selected,before,permutation)
    native_after=_native_state(obj)
    actual_raw_to_native_after=_raw_mapping_from_faces(native_after['faces'],source['faces'])
    if actual_raw_to_native_after!=permutation['raw_to_native_after']:
        raise RuntimeError('Dirty kidney actual post-winding source-to-native mapping differs')
    after=_identity_view(native_after,before,permutation)
    protected=('position_sha256','materials','material_indices','object_material_slots','smooth','uv','has_custom_normals','transform','hide_flags','edge_sharp_by_vertices')
    if any(before[k]!=after[k] for k in protected):
        raise RuntimeError('Dirty kidney winding changed a protected position/UV/material/pose attribute')
    selected=set(selected)
    for i,(old,new) in enumerate(zip(before['faces'],after['faces'])):
        expected=old[::-1] if i in selected else old
        if not _same_cycle(new,expected):
            raise RuntimeError('Dirty kidney changed an unselected cycle or failed a selected reversal')
    if set(before['normals'])!=set(after['normals']):
        raise RuntimeError('Dirty kidney normal corner identities changed')
    errors=[math.dist(n,after['normals'][key]) for key,n in before['normals'].items()]
    normal_error=max(errors) if all(math.isfinite(v) for v in errors) else float('inf')
    if normal_error>NORMAL_VECTOR_LIMIT:
        try:
            diagnostic_path=_save_normal_failure(vehicle,obj,before,after,selected,raw_to_native,source,normal_error,after_bmesh_diagnostic,permutation)
        except Exception as diagnostic_error:
            raise RuntimeError('Dirty kidney supplied corner-normal correspondence exceeded native re-encoding budget; '
                               f'max={normal_error:.9g}, limit={NORMAL_VECTOR_LIMIT}; '
                               f'diagnostic export failed: {diagnostic_error}') from diagnostic_error
        raise RuntimeError('Dirty kidney supplied corner-normal correspondence exceeded native re-encoding budget; '
                           f'max={normal_error:.9g}, limit={NORMAL_VECTOR_LIMIT}; diagnostic={diagnostic_path}')
    for shell in shells:
        ids=shell.pop('face_ids');faces=tuple(after['faces'][i] for i in ids)
        edge_after=_edge_winding(faces);volume_after=_signed_volume(after['positions'],faces)
        if edge_after!=shell['edge_before']:
            raise RuntimeError('Dirty kidney reversal changed shell edge incidence/coherence')
        if volume_after<=0 or abs(abs(shell['volume_before_m3'])-volume_after)>1e-10:
            raise RuntimeError('Dirty kidney reversal did not preserve positive volume magnitude')
        shell['edge_after']=edge_after;shell['volume_after_m3']=volume_after
        shell['normals_after']=_normal_summary(_face_normal_metrics(mesh,ids,forward))
    final_metrics=_face_normal_metrics(mesh,all_bar_faces,forward)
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
        'complete_unique_source_triangle_binding':{**binding_proof,'phase':'BEFORE_WINDING_AND_FACE_RECORD_PERMUTATION'},
        'face_record_permutation':permutation,
        'post_source_triangle_binding':{'phase':'AFTER_SELECTED_REVERSAL_AND_FACE_RECORD_PERMUTATION',
            'complete_unique_source_triangle_membership':True,'selected_reversed_other_cycles_exact':True,
            'raw_to_native_index_mapping_sha256':_sha_ints(actual_raw_to_native_after)},
        'preceding_material_receipt_phase':'BEFORE_WINDING_AND_FACE_RECORD_PERMUTATION',
        'preceding_material_receipt_canonical_json_sha256':hashlib.sha256(json.dumps(material_record,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
        'selected_native_face_ids_sha256':hashlib.sha256(b''.join(struct.pack('<i',i) for i in expected_native_selected)).hexdigest(),
        'positive_shells_preserved':10,'shells':shells,
        'native_source_attachment_position_max_error_m':position_error,
        'source_attachment_position_limit_m':SOURCE_POSITION_LIMIT_M,
        'native_corner_normal_max_vector_error':normal_error,'normal_vector_limit':NORMAL_VECTOR_LIMIT,
        'position_sha256_unchanged':after['position_sha256'],'mesh_uv_layers':len(after['uv']),
        'normals_keyed_by':'exact original source triangle (sorted source vertex triple), and source vertex index',
        'diagnostic_face_index_namespace':'before-native face identity; actual after-native indices carried by face_record_permutation and native_polygon fields',
        'attribute_comparison_namespace':'exact source-triangle identity; ordered polygon arrays are explicitly permuted',
        'all_material_refs_indices_and_smooth_flags_unchanged':True,'all_transforms_and_hide_flags_unchanged':True,
        'sharp_edges_unchanged':True,'sharp_edge_count':sum(after['edge_sharp_by_vertices'].values()),
        'post_native_fingerprint':_state_fingerprint(native_after),
        'persistence_verifier':'verify_dirty_kidney_winding_persistence(vehicle); call after actual save/reopen',
        'save_reopen_verified_by_this_construction':False,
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
