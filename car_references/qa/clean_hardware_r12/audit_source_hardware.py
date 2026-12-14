#!/usr/bin/env python3
"""Pure source/actual-receipt audit; never imports or executes Blender."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import subprocess

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
V01 = ROOT/'car_references/video01'
EVIDENCE = ROOT.parent/'evidence/r12h'
RECEIPTS = EVIDENCE/'car-receipts-49174104829-1-v01-002-000032-000047/frame_records.json'
NATIVE = EVIDENCE/'car-frames-49174104829-1-v01-002-000032-000047'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def orientation(positions, faces, normals):
    triangles = positions[faces]
    cross = np.cross(triangles[:,1]-triangles[:,0], triangles[:,2]-triangles[:,0])
    twice_area = np.linalg.norm(cross, axis=1)
    assert np.all(twice_area > 1e-12)
    face_normal = cross/twice_area[:,None]
    supplied = normals[faces].mean(axis=1)
    supplied /= np.linalg.norm(supplied, axis=1)[:,None]
    dot = np.sum(face_normal*supplied, axis=1)
    return dot, twice_area, float(np.sum(triangles[:,0]*np.cross(triangles[:,1], triangles[:,2]))/6)


def main():
    path = V01/'caliper_normal_refinement.py'
    spec = importlib.util.spec_from_file_location('pure_caliper_candidate', path)
    helper = importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
    contracts = helper._source_contracts()
    data = helper.ASSET_PATH.read_bytes()
    length = struct.unpack_from('<I', data, 12)[0]
    document = json.loads(data[20:20+length])
    binary_offset = 20+length
    binary = data[binary_offset+8:]

    def accessor(index):
        item = document['accessors'][index]; view = document['bufferViews'][item['bufferView']]
        width = {'SCALAR':1, 'VEC3':3}[item['type']]
        dtype = np.dtype({5123:'<u2',5125:'<u4',5126:'<f4'}[item['componentType']])
        offset = view.get('byteOffset',0)+item.get('byteOffset',0)
        return np.ndarray((item['count'],width),dtype=dtype,buffer=binary,offset=offset,
                          strides=(view.get('byteStride',width*dtype.itemsize),dtype.itemsize)).copy()

    calipers = []
    for name, item in contracts.items():
        positions = np.array(item['positions']); faces = np.array(item['faces'])
        normals = np.array(item['normals'])
        dot, area, volume = orientation(positions, faces, normals)
        opposed = np.flatnonzero(dot < helper.OPPOSED_DOT_LIMIT)
        assert len(opposed) == item['expected_source_opposed_faces']
        selected = np.arange(len(faces)) if name.endswith('right') else np.array([],dtype=int)
        fixed = faces.copy(); fixed[selected] = fixed[selected,::-1]
        new_dot, new_area, new_volume = orientation(positions, fixed, normals)
        assert not np.any(new_dot < helper.OPPOSED_DOT_LIMIT)
        assert np.array_equal(np.sort(faces,axis=1),np.sort(fixed,axis=1))
        assert np.allclose(area,new_area,rtol=0,atol=1e-18) and new_volume > 0
        assert abs(abs(volume)-new_volume) < 1e-15
        raw_edges = helper._edge_winding(tuple(map(tuple,faces)))
        fixed_edges = helper._edge_winding(tuple(map(tuple,fixed)))
        assert raw_edges == fixed_edges and not fixed_edges['same_direction_two_face_edges']
        partial=faces.copy();partial[opposed]=partial[opposed,::-1]
        rejected_edges=helper._edge_winding(tuple(map(tuple,partial)))
        if name.endswith('right'):
            assert rejected_edges['same_direction_two_face_edges'] in (24,25)
        assert helper._sha_points(positions) == item['position_sha256']
        node_index = next(i for i,node in enumerate(document['nodes'])
                          if node.get('extras',{}).get('sourcePart') == item['source_part'])
        parents = [node for node in document['nodes'] if node_index in node.get('children',[])]
        assert len(parents) == 1 and parents[0]['name'].endswith('-steer')
        siblings = [document['nodes'][i]['name'] for i in parents[0]['children'] if i != node_index]
        assert len(siblings) == 1 and siblings[0].endswith('-spin')
        calipers.append({
            'physical_side':name,'source_part':item['source_part'],
            'source_vertices':len(positions),'source_triangles':len(faces),
            'source_position_sha256':item['position_sha256'],
            'opposed_faces_before':len(opposed),'opposed_faces_after_pure_reversal':0,
            'opposed_face_indices':opposed.tolist(),
            'flipped_face_count':len(selected),
            'opposed_surface_area_fraction':float(area[opposed].sum()/area.sum()),
            'minimum_dot_margin_to_repair_threshold':float(np.min(np.abs(dot-helper.OPPOSED_DOT_LIMIT))),
            'signed_volume_m3_before':volume,'signed_volume_m3_after':new_volume,
            'bounds_mesh_local_m':[positions.min(axis=0).tolist(),positions.max(axis=0).tolist()],
            'source_normals_and_vertex_values_untouched_in_pure_reversal':True,
            'undirected_triangles_and_area_unchanged':True,
            'source_edge_winding':raw_edges,'corrected_edge_winding':fixed_edges,
            'rejected_partial_threshold_edge_winding':rejected_edges,
            'steer_parent':parents[0]['name'],'separate_spin_sibling':siblings[0],
            'caliper_spins_with_wheel':False,
        })

    current = (V01/'vehicle.py').read_text()
    previous = subprocess.check_output(['git','show','32db8c57e7504fdb5ba210d3fb77ad794262f3d9:car_references/video01/vehicle.py'],cwd=ROOT,text=True)
    def fn(text,name):
        return next(node for node in ast.walk(ast.parse(text)) if isinstance(node,ast.FunctionDef) and node.name==name)
    preserved = {}
    for name in ('_repair_wheel_winding','_adapt_reference_rim','_paint','_thin_glass',
                 '_separate_headlamp_lens','_clean_front_optics'):
        old,new=fn(previous,name),fn(current,name)
        assert ast.dump(old,include_attributes=False)==ast.dump(new,include_attributes=False)
        preserved[name]=hashlib.sha256(ast.dump(new,include_attributes=False).encode()).hexdigest()
    calls=[node for node in ast.walk(fn(current,'build_vehicle'))
           if isinstance(node,ast.Call) and ast.unparse(node.func)=='_repair_wheel_winding']
    assert len(calls)==1 and ast.unparse(calls[0].args[0])=='spin_obj'

    records = json.loads(RECEIPTS.read_text())
    chosen = {frame:next(row for row in records if row['frame_zero_based']==frame) for frame in (32,36,47)}
    evidence = []
    for frame, row in chosen.items():
        file=NATIVE/f'frame_{frame:06d}.png'
        assert sha(file)==row['sha256']
        evidence.append({'frame':frame,'native_png_sha256':sha(file),'native_width':row['width'],
                         'native_height':row['height'],'source':row['source'],
                         'source_QA_png_sha256':sha(EVIDENCE/f'preview/source_{frame:06d}.png'),
                         'actual_camera':row['camera'],'vehicle_transform':row['builder_metadata']['vehicle_transform']})
    wheel_errors = [row['source_corner_normal_max_vector_error']
                    for row in chosen[36]['builder_metadata']['vehicle_diagnostics']['wheel_winding']]
    assert max(wheel_errors) < helper.NORMAL_VECTOR_LIMIT
    camera=np.array(chosen[36]['camera']['matrix_world']).reshape(4,4)
    assert camera[0,3]<0 and chosen[36]['builder_metadata']['vehicle_transform']['yaw_radians']==0
    right = contracts['front_right']
    node=next(node for node in document['nodes'] if node['name']=='front-left-steer')
    t=node['translation']; translation=np.array((t[0],-t[2],t[1]))
    positions=np.array(right['positions'])+translation
    view=np.c_[positions,np.ones(len(positions))] @ np.linalg.inv(camera).T
    width,height=chosen[36]['width'],chosen[36]['height']
    focal=height*chosen[36]['camera']['lens']/36
    xy=np.c_[width/2+focal*view[:,0]/-view[:,2],
             height/2+height*chosen[36]['camera']['shift_y']-focal*view[:,1]/-view[:,2]]
    projection={'native_frame':36,'wheel':'physical_front_right_negative_X',
                'camera_gate_mm':36,'caliper_projected_bbox_native_px':[xy.min(axis=0).tolist(),xy.max(axis=0).tolist()],
                'includes_occlusion':False,'projection_only_not_visibility_pass':True}

    # Headlamp raw normals and existing thin-sheet Fresnel: reject a guessed
    # reversed-cover-normal diagnosis before any material adjustment.
    node=next(node for node in document['nodes'] if '/glass-side-front_' in node.get('extras',{}).get('sourcePart',''))
    primitive=document['meshes'][node['mesh']]['primitives'][0]
    points=accessor(primitive['attributes']['POSITION']).astype(float)[:,[0,2,1]];points[:,1]*=-1
    normals=accessor(primitive['attributes']['NORMAL']).astype(float)[:,[0,2,1]];normals[:,1]*=-1
    faces=accessor(primitive['indices']).astype(int).reshape(-1,3)
    dot,area,_=orientation(points,faces,normals)
    centers=points[faces].mean(axis=1)
    selected=(centers[:,2]<.8)&(centers[:,1]<-1.75)
    assert selected.sum()==chosen[36]['builder_metadata']['vehicle_diagnostics']['headlamp_cover_faces']==331
    av=normals[faces].mean(axis=1);av/=np.linalg.norm(av,axis=1)[:,None]
    ray=camera[:3,3]-centers;ray/=np.linalg.norm(ray,axis=1)[:,None]
    cosine=np.abs(np.sum(av*ray,axis=1));ct=np.sqrt(1-(1-cosine*cosine)/1.45**2)
    fresnel=.5*(((cosine-1.45*ct)/(cosine+1.45*ct))**2+((1.45*cosine-ct)/(1.45*cosine+ct))**2)
    near=selected&(centers[:,0]<0)
    optical={'source_material_island':node['extras']['sourcePart'],
             'native_source_cover_face_selection_matches':331,
             'selected_cover_opposed_faces':int(np.sum((dot<-.25)&selected)),
             'F36_near_cover_source_triangle_Fresnel_5_50_95_percentiles':np.percentile(fresnel[near],[5,50,95]).tolist(),
             'Fresnel_basis':'Unweighted triangle-centre normals, n=1.45, actual native camera; no visibility/illumination/raster weighting',
             'white_reflection_cause_not_resolved_by_this_geometry_check':True}
    assert optical['selected_cover_opposed_faces']==0

    material_names=('Car_Paint_-_All_Colors_-_Calipers.001','Brake_Disc','Brake_Hub',
                    'Metal_-_Chrome_-_Rough_0.003','Glass_ext-red','Glass_-_Red_-_Bump',
                    'Glass_-_Red_-_Rough_0.4')
    materials={material['name']:material for material in document['materials'] if material['name'] in material_names}
    material_report={name:{'source':material,
        'effective_GLTF_defaults':{'metallicFactor':material.get('pbrMetallicRoughness',{}).get('metallicFactor',1),
                                   'roughnessFactor':material.get('pbrMetallicRoughness',{}).get('roughnessFactor',1)}}
                     for name,material in materials.items()}
    report={
        'schema':'V01_CLEAN_HARDWARE_SOURCE_AUDIT_R12_01',
        'status':'READ_ONLY_MATERIAL_RESEARCH_AND_CALIPER_SOURCE_PROOF_NATIVE_CANDIDATE_PENDING',
        'source_GLTF_sha256':helper.ASSET_SHA256,
        'source_reference_video_sha256':'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92',
        'helper_sha256':sha(path),'vehicle_py_sha256':sha(V01/'vehicle.py'),
        'audit_script_sha256':sha(Path(__file__)),
        'evidence_receipt_sha256':sha(RECEIPTS),'actual_evidence':evidence,
        'calipers':calipers,'caliper_projection':projection,
        'existing_wheel_repair_currently_called_on_spin_only':True,
        'H36_native_wheel_normal_reencoding_max_errors':wheel_errors,
        'candidate_normal_limit':helper.NORMAL_VECTOR_LIMIT,
        'existing_material_and_wheel_functions_identical_to_actual_H':preserved,
        'headlamp_geometry_and_optics':optical,
        'source_materials':material_report,
        'current_clean_caliper_base_metal_rough':[[.63,.34,.008,1],.45,.30],
        'current_clean_rim_base_metal_rough_coat':[[.035,.039,.045,1],.72,.34,.10],
        'rear_cover_source_alpha':.75,'rear_cover_is_transmission_extension':False,
        'rear_materials_have_no_clean_state_override':True,
        'primary_material_defaults_reference':'https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#reference-material-pbrmetallicroughness',
        'rejected_methods':['Increase caliper emission or yellow saturation to hide inward winding',
                            'Change world exposure to fix only taillight color',
                            'Claim grazing headlamp Fresnel itself is an invalid TIR bug',
                            'Claim caliper topology repair alone proves rim material/shape similarity'],
        'local_Blender_executed':False,'native_caliper_import_readback_pending':True,
        'visual_pass':False,'motion_pass':False,
        'proposed_native_gate':[36,47,32],
    }
    output=HERE/'SOURCE_CALIPER_AND_MATERIAL_AUDIT.json'
    output.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'status':report['status'],'helper_sha256':sha(path),
                      'opposed_counts':{r['physical_side']:r['opposed_faces_before'] for r in calipers},
                      'output':str(output)},indent=2))


if __name__=='__main__':
    main()
