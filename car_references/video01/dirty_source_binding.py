"""Exact locked-GLB triangle identities after Blender4.3.2 Mesh.validate.

The source merged grille contains four duplicated, oppositely oriented remote
trim triangles. Native import retains one triangle per vertex identity. Bind
by the COMPLETE unique triangle set and allowed original orientation; never
assume raw GLB polygon indices survive validation. This generalizes the
already native-verified clean front-intake grille contract to dirty optics.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import struct


SOURCE_ASSET_SHA = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
ASSET_PATH = Path(__file__).resolve().parents[1]/'assets/road-bmw-m3-e46.glb'
BODY_SOURCE_PART = 'Object_12/door_4/GLTF_SceneRootNode/root/Sketchfab_model'


def face_cycle(face):
    face=tuple(int(v) for v in face)
    if len(face)!=3 or len(set(face))!=3:
        raise RuntimeError('Locked dirty source requires nondegenerate triangle identities')
    return min(face,face[1:]+face[:1],face[2:]+face[:2])


def source_mesh_contracts(source_parts):
    """Return immutable-source tuples; no native API or scene access."""
    raw=ASSET_PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_ASSET_SHA:
        raise RuntimeError('Dirty triangle binding source asset checksum mismatch')
    magic,version,total=struct.unpack_from('<4sII',raw)
    if magic!=b'glTF' or version!=2 or total!=len(raw):
        raise RuntimeError('Dirty triangle binding source container changed')
    chunks={};offset=12
    while offset<len(raw):
        length,kind=struct.unpack_from('<II',raw,offset);offset+=8
        if kind in chunks or offset+length>len(raw):
            raise RuntimeError('Dirty triangle binding source chunk changed')
        chunks[kind]=raw[offset:offset+length];offset+=length
    doc=json.loads(chunks[0x4E4F534A]);binary=chunks[0x004E4942]
    def accessor(index):
        a=doc['accessors'][index];view=doc['bufferViews'][a['bufferView']]
        if a.get('sparse') or a.get('normalized') or view.get('buffer',0)!=0:
            raise RuntimeError('Dirty triangle binding source accessor changed')
        width={'SCALAR':1,'VEC3':3}[a['type']]
        code={5123:'H',5125:'I',5126:'f'}[a['componentType']]
        size=struct.calcsize('<'+code*width);stride=view.get('byteStride',size)
        start=view.get('byteOffset',0)+a.get('byteOffset',0)
        if stride<size or start+stride*(a['count']-1)+size>len(binary):
            raise RuntimeError('Dirty triangle source accessor exceeds its buffer')
        return tuple(struct.unpack_from('<'+code*width,binary,start+i*stride) for i in range(a['count']))
    result={}
    for part in source_parts:
        matches=[node for node in doc['nodes'] if node.get('extras',{}).get('sourcePart')==part]
        if len(matches)!=1:
            raise RuntimeError('Dirty triangle source identity missing or duplicated: '+part)
        node=matches[0]
        if any(k in node for k in ('matrix','translation','rotation','scale')):
            raise RuntimeError('Dirty triangle source local transform changed')
        primitives=doc['meshes'][node['mesh']]['primitives']
        if len(primitives)!=1 or primitives[0].get('mode',4)!=4:
            raise RuntimeError('Dirty triangle source primitive layout changed')
        primitive=primitives[0]
        positions=tuple((p[0],-p[2],p[1]) for p in accessor(primitive['attributes']['POSITION']))
        indices=[v[0] for v in accessor(primitive['indices'])]
        if len(indices)%3:
            raise RuntimeError('Dirty source index list is not triangulated')
        faces=tuple(tuple(indices[i:i+3]) for i in range(0,len(indices),3))
        by_key={};orientations={};duplicates=[]
        for i,face in enumerate(faces):
            cycle=face_cycle(face);key=tuple(sorted(face))
            if min(face)<0 or max(face)>=len(positions):
                raise RuntimeError('Dirty source triangle index exceeds vertices')
            if key in by_key:
                duplicates.append({'first_source_face':by_key[key],'duplicate_source_face':i,'vertex_ids':list(key)})
            else:
                by_key[key]=i
            orientations.setdefault(key,set()).add(cycle)
        result[part]={'source_part':part,'source_node':node['name'],'mesh_index':node['mesh'],
            'positions':positions,'faces':faces,'first_raw_face_by_key':by_key,
            'orientations_by_key':orientations,'duplicates':duplicates,
            'vertices':len(positions),'raw_triangles':len(faces),'native_triangles':len(by_key),
            'raw_topology_i32_sha256':hashlib.sha256(b''.join(struct.pack('<3i',*f) for f in faces)).hexdigest(),
            'unique_topology_sha256':hashlib.sha256(json.dumps(sorted(by_key)).encode()).hexdigest()}
    return result


def bind_native_triangles(native_faces, native_vertex_count, contract):
    """Pure complete-membership and orientation proof, independent of ordering.

    Returns raw source polygon index -> actual native polygon index, including
    the known many-to-one mapping for four remote duplicate source pairs.
    A caller assigning selected roles must reject any many-to-one selection.
    """
    faces=tuple(tuple(int(v) for v in f) for f in native_faces)
    if native_vertex_count!=contract['vertices'] or len(faces)!=contract['native_triangles']:
        raise RuntimeError('Dirty native validated vertex/unique-triangle counts differ from exact source')
    by_key={}
    for index,face in enumerate(faces):
        cycle=face_cycle(face);key=tuple(sorted(face))
        if key in by_key:
            raise RuntimeError('Dirty native mesh contains a duplicate triangle after validation')
        if key not in contract['orientations_by_key'] or cycle not in contract['orientations_by_key'][key]:
            raise RuntimeError('Dirty native triangle membership/orientation differs from the locked source')
        by_key[key]=index
    if set(by_key)!=set(contract['first_raw_face_by_key']):
        raise RuntimeError('Dirty native mesh lost or added a unique original triangle')
    mapping=tuple(by_key[tuple(sorted(face))] for face in contract['faces'])
    proof={'schema':'DIRTY_COMPLETE_UNIQUE_SOURCE_TRIANGLE_BINDING_BLENDER432',
        'source_part':contract['source_part'],'source_asset_sha256':SOURCE_ASSET_SHA,
        'source_vertices':contract['vertices'],'source_raw_triangles':contract['raw_triangles'],
        'native_unique_triangles':len(faces),'native_loops':3*len(faces),
        'known_source_duplicate_pairs':contract['duplicates'],
        'complete_unique_membership_and_original_orientation':True,
        'source_unique_topology_sha256':contract['unique_topology_sha256'],
        'raw_to_native_index_mapping_sha256':hashlib.sha256(b''.join(struct.pack('<i',i) for i in mapping)).hexdigest(),
        'index_policy':'Exact source triangle vertex identity and original cyclic orientation; no raw polygon-index assumption',
        'importer_source':'https://github.com/blender/blender/blob/v4.3.2/scripts/addons_core/io_scene_gltf2/blender/imp/mesh.py',
        'validation_source':'https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/mesh_validate.cc'}
    return mapping,proof


def bind_mesh_triangles(mesh,contract):
    faces=tuple(tuple(poly.vertices) for poly in mesh.polygons)
    if len(mesh.loops)!=len(faces)*3:
        raise RuntimeError('Dirty native triangle loop count differs')
    return bind_native_triangles(faces,len(mesh.vertices),contract)
