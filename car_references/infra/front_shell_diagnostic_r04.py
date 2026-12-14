"""Explicit native R04 still diagnostics with actual save/reopen proof.

The candidate's inferred pre-contact dynamics fail. This bridge deliberately
cannot authorize ordinary animation or final assembly, even if its still
geometry and native support are correct.
"""
from pathlib import Path
import copy
import hashlib
import json
import math
import struct

VERSION='V01_R04_FRONT_SHELL_NATIVE_DIAGNOSTIC_BRIDGE_01'
SOURCE_SHA256='17d3c4cc80829f210e37c7e29d45fa2eda00770ff54bbeeec75a4d123ab02668'
ALLOWED_FRAMES=(592,593,596,598,606)
PROPERTY='r04_native_bridge_json'


def _source():
    from car_references.video01 import front_shell_contact_r04 as candidate
    if hashlib.sha256(Path(candidate.__file__).read_bytes()).hexdigest()!=SOURCE_SHA256:
        raise RuntimeError('R04 native helper differs from the reviewed RNA amendment')
    candidate.payload()
    return candidate


def validate_scope(frame):
    if type(frame)is not int or frame not in ALLOWED_FRAMES:
        raise ValueError('R04 native bridge only supports explicit diagnostic stills')


def _matrix(ob):return [float(v)for row in ob.matrix_world for v in row]


def _geometry(meshes):
    result={}
    for ob in meshes:
        result[ob.name]={'vertices':len(ob.data.vertices),'polygons':len(ob.data.polygons),
            'positions_sha256':hashlib.sha256(b''.join(struct.pack('<3f',*v.co)for v in ob.data.vertices)).hexdigest(),
            'topology_sha256':hashlib.sha256(b''.join(struct.pack('<I',int(v))for face in ob.data.polygons for v in face.vertices)).hexdigest(),
            'parent':ob.parent.name if ob.parent else None,'matrix_world':_matrix(ob),
            'materials':[slot.material.name if slot.material else None for slot in ob.material_slots],
            'asset_source_sha256':ob.get('asset_source_sha256'),'hide_render':bool(ob.hide_render)}
    return result


def _witness(scene,frame):
    """Read actual native geometry and the existing support, without mutation."""
    import bpy
    from mathutils import Vector,Matrix
    from mathutils.bvhtree import BVHTree
    validate_scope(frame);candidate=_source();pose=candidate.evaluate_pose(frame,diagnostic_only=True)
    piece=scene.objects.get('V01_CRASH_front_assembly')
    if piece is None or not piece.get('front_shell_contact_r04_json'):
        raise RuntimeError('R04 native candidate is missing from the actual scene')
    meshes=sorted([ob for ob in piece.children if ob.type=='MESH'],key=lambda ob:ob.name)
    receipt=json.loads(piece['front_shell_contact_r04_json'])
    if (receipt.get('candidate_sha256')!=candidate.PAYLOAD_SHA256 or receipt.get('frame_zero_based')!=float(frame)
        or receipt.get('diagnostic_only')is not True or receipt.get('physical_motion_pass')is not False):
        raise RuntimeError('Native front shell provenance or quality label changed')
    if sum(len(o.data.vertices)for o in meshes)!=3331 or sum(len(o.data.polygons)for o in meshes)!=6105:
        raise RuntimeError('R04 native source topology count changed')
    if candidate._geometry_hash(meshes)!=receipt['actual_mesh_geometry_sha256_after']:
        raise RuntimeError('R04 native source vertices changed after the rigid adapter')
    if (piece.location-Vector(pose['location_local_m'])).length>2e-6:
        raise RuntimeError('R04 actual translation differs from its rigid candidate')
    expected=Matrix(pose['rotation_matrix']);actual=piece.rotation_quaternion.to_matrix()
    if max(abs(actual[i][j]-expected[i][j])for i in range(3)for j in range(3))>2e-6:
        raise RuntimeError('R04 actual orientation differs from its rigid candidate')
    world=[ob.matrix_world@v.co for ob in meshes for v in ob.data.vertices]
    target=Vector(pose['contact_vertex_world_m']);vertex=min(world,key=lambda p:(p-target).length)
    minimum=min(p.z for p in world)
    if (vertex-target).length>2e-6 or minimum<.13999:
        raise RuntimeError('R04 actual source vertex/contact does not match the rigid candidate')
    support=None
    if pose['contact_active']:
        slab=scene.objects.get('Sale sidewalk slab')
        if slab is None:raise RuntimeError('Existing R04 support slab is missing')
        tree=BVHTree.FromObject(slab,bpy.context.evaluated_depsgraph_get());inv=slab.matrix_world.inverted()
        hit,normal,index,distance=tree.ray_cast(inv@(vertex+Vector((0,0,2))),
            (inv.to_3x3()@Vector((0,0,-1))).normalized(),4.)
        if hit is None:raise RuntimeError('R04 actual source vertex has no real sidewalk underneath')
        surface=slab.matrix_world@hit;normal=(slab.matrix_world.inverted().transposed().to_3x3()@normal).normalized()
        gap=(vertex-surface).dot(normal)
        if abs(gap)>2e-5 or normal.z<.9999:raise RuntimeError('R04 native slab gap/normal changed')
        support={'surface':slab.name,'polygon':index,'vertex_world':list(vertex),'hit_world':list(surface),'normal_world':list(normal),'gap_m':gap}
    camera=scene.camera
    return {'frame':frame,'candidate_payload_sha256':candidate.PAYLOAD_SHA256,'runtime_module_sha256':SOURCE_SHA256,
        'piece_matrix_world':_matrix(piece),'piece_scale':list(piece.scale),'native_geometry':_geometry(meshes),
        'minimum_native_world_z':minimum,'actual_contact_vertex_world':list(vertex),'support':support,
        'camera_matrix_world':_matrix(camera),'camera_lens_mm':camera.data.lens,
        'camera_sensor_shift':[camera.data.sensor_height,camera.data.shift_x,camera.data.shift_y],
        'physical_motion_pass':False,'pose_diagnostic_only':True}


def apply_diagnostic(scene,result,frame):
    import bpy
    from car_references.video01.crash_debris import _front_plate_ray_evidence
    from car_references.video01.interaction_registry import build_interaction_registry
    validate_scope(frame);candidate=_source()
    if result.get('shot_id')!='V01_S24' or result.get('frame')!=frame or result.get('pose_diagnostic_only'):
        raise RuntimeError('R04 requires an ordinary fresh S24 base scene, then an explicit diagnostic')
    piece=scene.objects.get('V01_CRASH_front_assembly');root=scene.objects.get('V01_CRASH_DEBRIS_ROOT')
    if piece is None or root is None or piece.get(PROPERTY):raise RuntimeError('R04 source assembly ownership changed')
    diagnostics=result.get('crash_debris')
    if not isinstance(diagnostics,dict) or diagnostics.get('frame')!=frame:raise RuntimeError('R04 lacks current debris metadata')
    anchor=scene.objects.get('V01_CRASH_ANCHOR_front_assembly')
    bpy.context.view_layer.update();owned={piece,*piece.children_recursive,anchor}
    protected={ob.name:_matrix(ob)for ob in scene.objects if ob not in owned}
    prior=copy.deepcopy(diagnostics['pieces']['front_assembly'])
    applied=candidate.apply_front_shell_candidate(scene,piece,frame,diagnostic_only=True,diagnostics=diagnostics)
    plate=scene.objects.get('V01_CRASH_plate')
    if frame>=598:
        if plate is None:raise RuntimeError('R04 front/plate occlusion audit lost the existing plate')
        diagnostics['front_plate_occlusion']=_front_plate_ray_evidence(piece,plate,scene.camera)
    root['debris_diagnostics_json']=json.dumps(diagnostics,sort_keys=True)
    bpy.context.view_layer.update()
    if any(scene.objects.get(name)is None or _matrix(scene.objects[name])!=matrix for name,matrix in protected.items()):
        raise RuntimeError('R04 diagnostic altered unowned world/fragment/camera transforms')
    for row in result.get('interactions',[]):
        if row.get('object_id')==getattr(anchor,'name',None):
            row['matrix_world']=[list(v)for v in anchor.matrix_world];row['matrix_local']=[list(v)for v in anchor.matrix_local]
            row['world_position']=list(anchor.matrix_world.translation);row['status']='R04_DIAGNOSTIC_CONTACT_NOT_ACCEPTED_MOTION'
    result['pose_diagnostic_only']=True;result['quality_pass']=False
    result['status']='R04_FRONT_SHELL_DIAGNOSTIC_PHYSICS_UNACCEPTED'
    result['interaction_registry']=build_interaction_registry(result,scene)
    result['interaction_registry']['pose_diagnostic_only']=True
    scene['interaction_manifest']=json.dumps(result['interactions']);scene['interaction_registry_manifest']=json.dumps(result['interaction_registry'])
    scene['pose_diagnostic_only']=True
    witness=_witness(scene,frame)
    proof={'schema':VERSION,'prior_front':prior,'applied_candidate':applied,'native_witness':witness,
        'unowned_transforms_preserved':len(protected),'ordinary_and_final_assembly_allowed':False,
        'pose_diagnostic_only':True,'physical_motion_pass':False,'visual_pass':False,'motion_pass':False}
    piece[PROPERTY]=json.dumps(proof,sort_keys=True);result['s24_front_shell_native_diagnostic']=proof
    return proof


def verify_reopened(scene,frame):
    validate_scope(frame)
    piece=scene.objects.get('V01_CRASH_front_assembly')
    if piece is None or not piece.get(PROPERTY) or scene.get('pose_diagnostic_only')is not True:
        raise RuntimeError('R04 native diagnostic witness was not preserved')
    proof=json.loads(piece[PROPERTY])
    if proof.get('schema')!=VERSION or proof.get('ordinary_and_final_assembly_allowed')is not False:
        raise RuntimeError('R04 native quality/scope label changed after reopen')
    now=_witness(scene,frame)
    if now!=proof['native_witness']:
        raise RuntimeError('R04 geometry/contact/camera witness changed after actual save/reopen')
    return {'schema':VERSION,'frame':frame,'actual_native_save_reopen':True,
        'rigid_geometry_camera_support_witness_equal':True,
        'actual_support_measured':now['support']is not None,
        'pose_diagnostic_only':True,'physical_motion_pass':False,'visual_pass':False,'motion_pass':False,
        'ordinary_and_final_assembly_allowed':False}
