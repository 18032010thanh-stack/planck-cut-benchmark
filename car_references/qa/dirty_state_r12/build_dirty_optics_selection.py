"""Select physical source islands for dirty-only material assignment.

No native build/render. The final runtime must verify the exact triangle
topology before assigning copied materials. Merged-material object labels
alone are deliberately insufficient to identify fog versus main headlamps.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import numpy as np
from audit_dirty_material_fields import ROOT, ASSET_SHA, read_glb, components


def selections():
    gltf,load=read_glb(); rows=[]
    for node in gltf['nodes']:
        source=node.get('extras',{}).get('sourcePart','')
        key=next((k for k in ('fog-light-bg_','fog-light-cover_','fog-light-frame_',
            'front-bumper-grill_','headlight-bg_','headlight-frame-inside_',
            'headlight-bulb-indicator_','angel-eyes-01_') if '/'+k in source),None)
        if key is None:continue
        if any(k in node for k in ('translation','rotation','scale','matrix')):
            raise ValueError('Source optic acquired a native transform')
        mesh_index=node['mesh'];v,n,t=load(mesh_index)
        roles={}; components_by_role={}
        for comp in components(v,t):
            lo,hi=comp['lo'],comp['hi']; role=None
            low_fog=hi[2]<.44 and hi[1]<-1.90 and (lo[0]>.54 or hi[0]<-.54)
            main=lo[2]>.53 and hi[1]<-1.70
            kidney=lo[0]>-.32 and hi[0]<.32 and hi[1]<-2.04 and lo[2]>.50 and hi[2]<.75
            if key=='front-bumper-grill_' and kidney:role='kidney_bars'
            elif key=='fog-light-cover_' and low_fog:role='absent_fog_cover'
            elif key=='headlight-bulb-indicator_' and low_fog:role='absent_fog_bulb'
            elif key=='fog-light-bg_':role='empty_fog_housing' if low_fog else 'aged_main_reflector' if main else None
            elif key=='fog-light-frame_':role='empty_fog_housing' if low_fog else 'aged_main_projector_frame' if main else None
            elif key=='headlight-bg_' and main:role='pale_main_backing'
            elif key=='headlight-frame-inside_' and main:role='aged_main_inner_frame'
            elif key=='angel-eyes-01_' and main:role='unlit_neutral_annuli'
            if role:
                roles.setdefault(role,[]).extend(comp['faces'])
                components_by_role[role]=components_by_role.get(role,0)+1
        if not roles:raise ValueError('Expected physical dirty-optic selector became empty: '+key)
        primitive=gltf['meshes'][mesh_index]['primitives'][0]
        selected_faces=sorted({i for ids in roles.values() for i in ids})
        row={'source_part':source,'source_node':node['name'],'mesh_index':mesh_index,
             'vertices':len(v),'triangles':len(t),'loops':t.size,
             'topology_i32_sha256':hashlib.sha256(np.asarray(t,dtype='<i4').tobytes()).hexdigest(),
             'source_positions_f32_car_axes_sha256':hashlib.sha256(np.asarray(v,dtype='<f4').tobytes()).hexdigest(),
             'source_material':gltf['materials'][primitive['material']],
             'roles':{role:{'faces':sorted(ids),'island_count':components_by_role[role],
                'vertices':len(np.unique(t[ids])),
                'bounds_car_m':[v[np.unique(t[ids])].min(0).tolist(),v[np.unique(t[ids])].max(0).tolist()]}
                for role,ids in roles.items()},
             'selected_triangles':len(selected_faces),'unselected_triangles':len(t)-len(selected_faces)}
        rows.append(row)
    if len(rows)!=8:raise ValueError('Dirty optical source roster changed')
    module_path=ROOT/'car_references/video01/dirty_source_binding.py'
    spec=importlib.util.spec_from_file_location('dirty_source_binding_numeric',module_path)
    binding=importlib.util.module_from_spec(spec);spec.loader.exec_module(binding)
    contracts=binding.source_mesh_contracts([row['source_part'] for row in rows]+[binding.BODY_SOURCE_PART])
    for row in rows:
        contract=contracts[row['source_part']]
        row['native_triangles']=contract['native_triangles']
        row['native_loops']=contract['native_triangles']*3
        row['unique_source_topology_sha256']=contract['unique_topology_sha256']
        row['source_duplicate_pairs']=contract['duplicates']
        selected={i for role in row['roles'].values() for i in role['faces']}
        if any(d['first_source_face'] in selected or d['duplicate_source_face'] in selected for d in contract['duplicates']):
            raise ValueError('A raw selected optic triangle is duplicated; role must be re-audited')
        row['native_unselected_triangles']=contract['native_triangles']-row['selected_triangles']
    body=contracts[binding.BODY_SOURCE_PART]
    if (body['vertices'],body['raw_triangles'],body['native_triangles'])!=(5889,8117,8117) or body['duplicates']:
        raise ValueError('Dirty body native import uniqueness contract changed')
    return {'schema':'V01_R12_DIRTY_OPTICS_EXACT_SOURCE_SELECTION','source_asset_sha256':ASSET_SHA,
        'status':'RAW_SOURCE_SELECTION_REQUIRES_COMPLETE_UNIQUE_NATIVE_TRIANGLE_BINDING',
        'binding_revision':'UNIQUE_SOURCE_TRIANGLE_AND_ORIENTATION_MEMBERSHIP_R02',
        'paint_body_contract':{'source_part':body['source_part'],'vertices':body['vertices'],
            'raw_triangles':body['raw_triangles'],'native_triangles':body['native_triangles'],
            'unique_source_topology_sha256':body['unique_topology_sha256'],'duplicate_pairs':body['duplicates']},
        'geometry_policy':'No mesh vertex, normal, UV, transform, topology or visibility flag is changed. Two fog cover/bulb surfaces receive an all-ray transparent copied material; remaining native fog housing becomes dull black.',
        'source_observation':'F195 has an empty dark fog recess, bright kidney bars and intact gray main lenses. F210/F217 and garage226 show pale backing around darker twin projectors; no lamp emission requested.',
        'not_implemented':['Dirty hood/bumper displacement correction','Missing physical lower-corner trim/blanking panel','Any clean or bare-metal change'],
        'objects':rows}


if __name__=='__main__':
    data=selections(); target=ROOT/'car_references/video01/dirty_state_material_data.json'
    target.write_text(json.dumps(data,indent=2)+'\n')
    for row in data['objects']:
        print(row['source_node'],{k:{'islands':v['island_count'],'vertices':v['vertices'],'faces':len(v['faces'])} for k,v in row['roles'].items()},'unchanged_faces',row['unselected_triangles'])
    print('data_sha256',hashlib.sha256(target.read_bytes()).hexdigest())
