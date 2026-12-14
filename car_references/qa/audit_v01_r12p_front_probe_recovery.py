#!/usr/bin/env python3
"""Pure regression evidence for P181 seam identity and P290 File Output RNA.

No Blender import/build/render. Native retry at 181/290 remains mandatory.
"""
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
QA = ROOT/'car_references/qa'
OUTPUT = QA/'native_r12p_recovery'
BASE = '0f3496150b9dc6b2373583ce7a4549d316720b63'
FRONT = ROOT/'car_references/video01/front_intake_geometry.py'
PROBE = QA/'clean_paint_r12/native_component_probe.py'
RNA = QA/'clean_paint_r12/recovery_p_primary/rna_nodetree.cc'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path, name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def baseline(path):
    return subprocess.check_output(['git','show',BASE+':'+str(path.relative_to(ROOT))],cwd=ROOT,text=True)


def dump(node):
    return ast.dump(node,include_attributes=False)


def top_keys(source):
    result={}
    for i,node in enumerate(ast.parse(source).body):
        if isinstance(node,(ast.FunctionDef,ast.ClassDef)):
            key=node.name
        elif isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            key=node.targets[0].id
        else:
            key='statement_'+str(i)
        result[key]=dump(node)
    return result


def reject(call, exception=RuntimeError):
    try:
        call()
    except exception as error:
        return str(error)
    raise AssertionError('Expected strict rejection did not occur')


def main():
    OUTPUT.mkdir(exist_ok=True)
    front=load(FRONT,'front_identity_recovery')
    probe=load(PROBE,'file_slot_recovery')
    data=front.load_design();bindings=front.source_seam_corner_bindings(data)
    assert len(bindings)==27 and sum(map(len,bindings.values()))==83
    old_front_source=baseline(FRONT)
    old_namespace={'__file__':str(FRONT),'__name__':'front_baseline_p'}
    exec(compile(old_front_source,str(FRONT),'exec'),old_namespace)
    old_data=subprocess.check_output(['git','show',BASE+':'+str(front.DATA_PATH.relative_to(ROOT))],cwd=ROOT)
    assert old_data==front.DATA_PATH.read_bytes()
    a,b=top_keys(old_front_source),top_keys(FRONT.read_text())
    changed_front=[k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)]
    assert set(changed_front)=={'source_seam_corner_bindings','_new_part'}
    a,b=top_keys(baseline(PROBE)),top_keys(PROBE.read_text())
    changed_probe=[k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)]
    assert set(changed_probe)=={'_output_file_slot','prepare_clean_paint_component_probe','PRIMARY_SOURCES'}
    assert front.SOURCE_COORDINATE_TOLERANCE_M==old_namespace['SOURCE_COORDINATE_TOLERANCE_M']==.000025
    assert front.NORMAL_ENCODING_TOLERANCE==old_namespace['NORMAL_ENCODING_TOLERANCE']==.001
    assert front.PROTECTED_SOURCE_TRIANGLES==old_namespace['PROTECTED_SOURCE_TRIANGLES']==(5479,)
    old_parts,_=old_namespace['geometry_components'](data)
    parts,_=front.geometry_components(data)
    geometry=[]
    assert parts.keys()==old_parts.keys()
    for name,(vertices,faces,material) in parts.items():
        old_v,old_f,old_material=old_parts[name]
        assert material==old_material and np.array_equal(vertices,old_v) and np.array_equal(faces,old_f)
        geometry.append({'name':name,'vertices':len(vertices),'triangles':len(faces),'material_key':material,
                         'vertices_sha256':hashlib.sha256(vertices.tobytes()).hexdigest(),
                         'faces_sha256':hashlib.sha256(faces.tobytes()).hexdigest()})

    # Read the actual licensed source triangle IDs, independently of design data.
    asset=ROOT/'car_references/assets/road-bmw-m3-e46.glb';raw=asset.read_bytes()
    assert sha(asset)==front.SOURCE_SHA256
    size=struct.unpack_from('<I',raw,12)[0];gltf=json.loads(raw[20:20+size]);binary=raw[28+size:]
    primitive=gltf['meshes'][4]['primitives'][0]
    def accessor(index):
        record=gltf['accessors'][index];view=gltf['bufferViews'][record['bufferView']]
        dtype=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4'}[record['componentType']])
        count={'SCALAR':1,'VEC3':3}[record['type']]
        return np.ndarray((record['count'],count),dtype=dtype,buffer=binary,
            offset=view.get('byteOffset',0)+record.get('byteOffset',0),
            strides=(view.get('byteStride',dtype.itemsize*count),dtype.itemsize)).copy()
    vertices=accessor(primitive['attributes']['POSITION'])[:,[0,2,1]]*[1,-1,1]
    faces=accessor(primitive['indices']).reshape(-1,3)
    assert vertices.shape==(5889,3) and faces.shape==(8117,3)
    old_options={}
    for row in data['removed_source_faces']:
        assert faces[row['face']].tolist()==row['vertices']
        assert np.array_equal(vertices[row['vertices']],row['positions_car_m'])
        for corner,(vertex,position) in enumerate(zip(row['vertices'],row['positions_car_m'])):
            key=tuple(round(float(value),6) for value in position)
            old_options.setdefault(key,[]).append((row['face'],vertex,corner))
    for patch_vertex,corners in bindings.items():
        point=data['front_vertices'][patch_vertex]
        assert list(corners)==old_options[tuple(round(float(value),6) for value in point)]
        for source_face,source_vertex,source_corner in corners:
            assert int(faces[source_face,source_corner])==source_vertex
            assert np.array_equal(vertices[source_vertex],point)
    assert not set(data['removed_source_face_ids']) & set(front.PROTECTED_SOURCE_TRIANGLES)
    binding_sha=hashlib.sha256(json.dumps(bindings,sort_keys=True).encode()).hexdigest()

    # Bounded numerical counterexample, NOT a claim of exact Blender matrix
    # arithmetic reproduction. One float32 ULP at the actual ~9 m F181 car
    # translation is below the unchanged source guard but defeats round6 keys.
    poses=json.loads((QA/'front_intake_r12/native_camera_receipt_extracts.json').read_text())
    actual181=next(row for row in poses if row['frame']==181)
    ulp=float(abs(np.spacing(np.float32(actual181['vehicle_transform']['location'][1]))))
    perturbation=np.array([0.,ulp,0.]);assert np.linalg.norm(perturbation)<front.SOURCE_COORDINATE_TOLERANCE_M
    perturbed_keys={tuple(round(float(value),6) for value in np.asarray(position)+perturbation)
                    for row in data['removed_source_faces'] for position in row['positions_car_m']}
    lost=[index for index in bindings if tuple(round(float(value),6) for value in data['front_vertices'][index])
          not in perturbed_keys]
    assert lost and front.source_seam_corner_bindings(data)==bindings
    bad=copy.deepcopy(data);bad['front_vertices'][0][0]=np.nextafter(bad['front_vertices'][0][0],np.inf).item()
    boundary_rejection=reject(lambda:front.source_seam_corner_bindings(bad))
    bad=copy.deepcopy(data);bad['removed_source_faces'][0]['face']+=1
    face_rejection=reject(lambda:front.source_seam_corner_bindings(bad))

    # Pinned primary RNA source proves collection item versus new() return.
    assert sha(RNA)=='d229ada23d43fda094dfe123aa315f6ec25203f82a968baaddc6fedb9f52bee9'
    rna=RNA.read_text()
    assert 'static bNodeSocket *rna_NodeOutputFile_slots_new(' in rna
    assert 'RNA_def_pointer(func, "socket", "NodeSocket", "", "New socket")' in rna
    assert '&RNA_NodeOutputFileSlotFile, sock->storage' in rna
    assert 'RNA_def_property_struct_type(prop, "NodeOutputFileSlotFile")' in rna
    assert 'RNA_def_property(srna, "path", PROP_STRING, PROP_NONE)' in rna

    class Socket:
        __slots__=('name','type')
        def __init__(self,name):self.name=name;self.type='RGBA'
    class Slot:
        __slots__=('path','use_node_format','save_as_render','bl_rna')
        def __init__(self):
            self.path='Image';self.use_node_format=False;self.save_as_render=True
            self.bl_rna=SimpleNamespace(identifier='NodeOutputFileSlotFile')
    class Slots:
        def __init__(self,sink):self.sink=sink;self.items=[Slot()]
        def __len__(self):return len(self.items)
        def __getitem__(self,index):return self.items[index]
        def new(self,name):
            socket=Socket(name);self.sink.inputs.append(socket);self.items.append(Slot());return socket
    class Sink:
        def __init__(self):self.inputs=[Socket('Image')];self.file_slots=Slots(self)
    wrong=Sink();returned=wrong.file_slots.new('second')
    original_error=reject(lambda:setattr(returned,'path','second_'),AttributeError)
    sink=Sink();stems=[row[0] for row in probe.PASS_SPECS]+['glare_input','glare_output','paint_coverage']
    slots=[]
    for index,stem in enumerate(stems):
        slot=probe._output_file_slot(sink,index,stem)
        assert slot is sink.file_slots[index] and slot.path==stem+'_'
        assert slot.use_node_format and not slot.save_as_render
        slots.append({'index':index,'path':slot.path,'slot_type':slot.bl_rna.identifier,
                      'socket_type':sink.inputs[index].type})
    assert len(slots)==26 and len({row['path'] for row in slots})==26
    wrong=Sink();wrong.inputs.append(Socket('unexpected'))
    count_rejection=reject(lambda:probe._output_file_slot(wrong,0,'x'))
    wrong=Sink();wrong.file_slots[0].bl_rna.identifier='NodeSocketColor'
    rna_rejection=reject(lambda:probe._output_file_slot(wrong,0,'x'))
    assert probe.prepare_clean_paint_component_probe(180,None)['applied'] is False

    evidence=ROOT.parent/'evidence/r12p/car-native-audit-49181784361-1/car_native_audit/receipts/native_audit_summary.json'
    native=json.loads(evidence.read_text());assert native['git_sha']==BASE
    errors={row['frame']:row.get('error') for row in native['frames']}
    assert errors[181]=='Retopology seam has no exact native source-normal correspondence'
    assert errors[290]=="'NodeSocketColor' object has no attribute 'path'"
    report={
        'schema':'V01_R12P_FRONT_SEAM_AND_PROBE_SLOT_RECOVERY_01',
        'status':'PURE_SOURCE_AND_API_REGRESSION_PROOF_PASS_NATIVE_RETRY_PENDING',
        'baseline_commit':BASE,'source_asset_sha256':sha(asset),
        'front_module_sha256':sha(FRONT),'probe_module_sha256':sha(PROBE),'design_data_sha256':sha(front.DATA_PATH),
        'audit_script_sha256':sha(Path(__file__)),
        'allowed_AST_changes_front':sorted(changed_front),'allowed_AST_changes_probe':sorted(changed_probe),
        'geometry_components_byte_identical':geometry,
        'all_original_source_mesh_data_untouched':True,'source_face5479_preserved':True,
        'source_coordinate_limit_m_unchanged':front.SOURCE_COORDINATE_TOLERANCE_M,
        'native_normal_encoding_limit_unchanged':front.NORMAL_ENCODING_TOLERANCE,
        'seam_boundary_vertices':27,'exact_native_source_corner_candidates':83,
        'bindings_sha256':binding_sha,'binding_identities':bindings,
        'F52_identity_pose_candidate_order_matches_previous_method_exactly':True,
        'no_nearest_point_or_fuzzy_coordinate_fallback':True,
        'round6_sensitivity_counterexample':{'basis':'One float32 ULP at prior actual F181 translation magnitude; not exact native matrix reproduction',
                'car_translation_m':actual181['vehicle_transform']['location'],'ulp_m':ulp,
                'perturbation_m':perturbation.tolist(),'below_unchanged_source_guard':True,
                'legacy_boundary_keys_lost':lost,'new_identity_bindings_unchanged':True},
        'strict_design_mutations_rejected':[boundary_rejection,face_rejection],
        'pinned_Blender_RNA_source_sha256':sha(RNA),
        'primary_url':'https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_nodetree.cc',
        'old_return_type_bug_reproduced_in_primary_contract_fixture':original_error,
        'slot_socket_mapping_fixture':slots,'malformed_slot_contract_rejections':[count_rejection,rna_rejection],
        'native_evidence':{'run_id':native['run_id'],'summary_sha256':sha(evidence),'plan_id':native['plan_id']},
        'local_Blender_executed':False,'render_calls':0,'actual_native_node_execution':False,
        'native_retry_frames':[181,290],'visual_pass':False,'motion_pass':False,
    }
    target=OUTPUT/'FRONT_SEAM_AND_PROBE_SLOT_PURE_PROOF.json'
    target.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'status':report['status'],'front_sha256':sha(FRONT),'probe_sha256':sha(PROBE),
                      'bindings':len(bindings),'source_corners':83,'slots':len(slots),
                      'legacy_counterexample_lost_keys':len(lost),'output':str(target)},indent=2))


if __name__=='__main__':main()
