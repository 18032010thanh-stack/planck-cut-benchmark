"""Inactive S24 rigid-shell diagnostic. No SciPy and no production activation.

The source-matched anchors and improved contours justify a native geometry
check. The inferred air-to-contact bridge fails its physical wrench audit.
Every public API therefore reports diagnostic_only and rejects ordinary use.
"""
from pathlib import Path
import hashlib
import json
import math
import struct

PAYLOAD_SHA256='3d3b6c86f40fa4f55b284d516f7d890a452eb029cfc5b44cc7514eb9320a4dfe'
PAYLOAD_PATH=Path(__file__).resolve().parents[1]/'qa/debris_r13/FRONT_CONTACT_R04_CANDIDATE.json'
_CACHE=None


def payload():
    global _CACHE
    if _CACHE is None:
        raw=PAYLOAD_PATH.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=PAYLOAD_SHA256:
            raise RuntimeError('Frozen R04 diagnostic payload changed')
        _CACHE=json.loads(raw)
        if not _CACHE['diagnostic_only'] or _CACHE['physical_motion_pass']:
            raise RuntimeError('R04 failed physical candidate cannot claim production pass')
    return _CACHE


def _matmul(a,b):
    return [[sum(a[i][k]*b[k][j]for k in range(3))for j in range(3)]for i in range(3)]


def _mv(a,v):return [sum(row[k]*v[k]for k in range(3))for row in a]


def _rotation(v):
    theta=math.sqrt(sum(x*x for x in v));x,y,z=v
    K=[[0.,-z,y],[z,0.,-x],[-y,x,0.]];K2=_matmul(K,K)
    if theta<1e-7:a=1-theta*theta/6;b=.5-theta*theta/24
    else:a=math.sin(theta)/theta;b=(1-math.cos(theta))/(theta*theta)
    return [[float(i==j)+a*K[i][j]+b*K2[i][j]for j in range(3)]for i in range(3)]


def _bspline(frame,controls,knots,degree=3):
    n=len(controls)
    if frame>=knots[n]:return list(controls[-1])
    span=next(i for i in range(degree,n)if knots[i]<=frame<knots[i+1])
    d=[list(controls[j+span-degree])for j in range(degree+1)]
    for r in range(1,degree+1):
        for j in range(degree,r-1,-1):
            den=knots[j+1+span-r]-knots[j+span-degree]
            alpha=(frame-knots[j+span-degree])/den if den else 0.
            d[j]=[(1-alpha)*a+alpha*b for a,b in zip(d[j-1],d[j])]
    return d[degree]


def evaluate_pose(frame,*,diagnostic_only):
    if diagnostic_only is not True:
        raise ValueError('R04 is a native diagnostic, not accepted production motion')
    f=float(frame)
    if not math.isfinite(f)or not 587<=f<=622:
        raise ValueError('R04 only evaluates587–622; pre587 identity/history remains open')
    p=payload();t=min(f,606.);knots=p['knots_frames']
    c=_bspline(t,p['center_controls_world_m'],knots)
    rv=_bspline(t,p['rotation_chart_controls_rad'],knots)
    rotation=_matmul(p['rotation_chart_origin_matrix'],_rotation(rv))
    local_contact=[a-b for a,b in zip(p['contact_source_vertex_car_m'],p['COM_car_m'])]
    rotated=_mv(rotation,local_contact)
    if 598<t<599:
        u=t-598;c3,c4,c5=p['contact_blend_coefficients_m']
        c[2]+=c3*u**3+c4*u**4+c5*u**5
    elif t>=599:c[2]=p['contact_ground_z_m']-rotated[2]
    offset=_mv(rotation,[a-b for a,b in zip(p['original_animation_pivot_car_m'],p['COM_car_m'])])
    location=[a-o+d for a,o,d in zip(c,p['crash_origin_world_m'],offset)]
    contact=[a+b for a,b in zip(c,rotated)]
    return {'schema':p['schema'],'frame_zero_based':f,'evaluated_frame_zero_based':t,
        'COM_world_m':c,'location_local_m':location,'rotation_matrix':rotation,
        'contact_vertex_world_m':contact,'contact_gap_m':contact[2]-p['contact_ground_z_m'],
        'contact_active':t>=599,'diagnostic_only':True,'quality_pass':False,
        'physical_motion_pass':False,'camera_changed':False,'mesh_changed':False,
        'candidate_sha256':PAYLOAD_SHA256,'scope':'S24 late front shell, source587–606; static extension606–622',
        'known_physical_error':'121.64m/s² sampled airborne acceleration around598.575; declared passive-air bounds fail even8kg',
        'lower_fragment_573_identity':'OPEN_NOT_CONSTRAINED'}


def _geometry_hash(meshes):
    return hashlib.sha256(b''.join(struct.pack('<3f',*v.co)for obj in meshes for v in obj.data.vertices)).hexdigest()


def _rna_float32(value):
    """Expected camera RNA storage value; do not widen comparison tolerance."""
    return struct.unpack('<f',struct.pack('<f',float(value)))[0]


def apply_front_shell_candidate(scene,piece,frame,*,diagnostic_only,diagnostics=None):
    """Call AFTER legacy pose/floor guard; before final debris receipts/rays.

    Root must also restrict the render request/assembler to diagnostic scope.
    This adapter intentionally cannot activate itself from a frame number.
    """
    import bpy
    from mathutils import Matrix,Vector
    from mathutils.bvhtree import BVHTree
    from .reaction_context_refinement import camera_pose
    p=payload();pose=evaluate_pose(frame,diagnostic_only=diagnostic_only)
    expected_cam=camera_pose(frame)
    if hashlib.sha256(Path(__file__).with_name('reaction_context_refinement.py').read_bytes()).hexdigest()!=p['camera_source_sha256']:
        raise RuntimeError('R04 requires the unchanged reviewed S24 camera source')
    cam=scene.camera
    expected_native_lens=_rna_float32(expected_cam['lens'])
    if cam is None or abs(cam.data.lens-expected_native_lens)>1e-6:
        raise RuntimeError('R04 camera focal length differs from its immutable projection')
    if (cam.matrix_world.translation-Vector(expected_cam['location'])).length>1e-6:
        raise RuntimeError('R04 camera position changed')
    target=(Vector(expected_cam['target'])-Vector(expected_cam['location'])).normalized()
    if ((cam.matrix_world.to_3x3()@Vector((0,0,-1))).normalized()-target).length>1e-6:
        raise RuntimeError('R04 camera orientation changed')
    right=target.cross(Vector((0,0,1))).normalized()
    if ((cam.matrix_world.to_3x3()@Vector((1,0,0))).normalized()-right).length>1e-6:
        raise RuntimeError('R04 camera roll changed')
    if cam.data.sensor_fit!='VERTICAL' or abs(cam.data.sensor_height-36.)>1e-6 or max(abs(cam.data.shift_x),abs(cam.data.shift_y))>1e-8:
        raise RuntimeError('R04 camera sensor or principal point changed')
    meshes=sorted([o for o in piece.children if o.type=='MESH'],key=lambda o:o.name)
    if (sum(len(o.data.vertices)for o in meshes),sum(len(o.data.polygons)for o in meshes))!=(3331,6105):
        raise RuntimeError('R04 requires exactly the original hood plus central kidney geometry')
    if any(o.get('asset_source_sha256')!=p['asset_sha256'] for o in meshes):
        raise RuntimeError('R04 source attribution/asset binding failed')
    old_pivot=list(piece.get('original_source_center',[]))
    if len(old_pivot)!=3 or max(abs(a-b)for a,b in zip(old_pivot,p['original_animation_pivot_car_m']))>1e-7:
        raise RuntimeError('R04 original fragment animation pivot changed')
    if max(abs(x-1.)for x in piece.scale)>1e-8:
        raise RuntimeError('R04 requires the unchanged metric fragment scale')
    if piece.parent is None or (piece.parent.matrix_world.translation-Vector(p['crash_origin_world_m'])).length>1e-6:
        raise RuntimeError('R04 needs the existing unshifted crash-world parent')
    if max(abs(piece.parent.matrix_world[i][j]-float(i==j))for i in range(3)for j in range(3))>1e-6:
        raise RuntimeError('R04 does not support a rotated or rescaled crash world')
    before=_geometry_hash(meshes)
    piece.rotation_mode='QUATERNION'
    piece.rotation_quaternion=Matrix(pose['rotation_matrix']).to_quaternion()
    piece.location=pose['location_local_m'];bpy.context.view_layer.update()
    if before!=_geometry_hash(meshes):raise RuntimeError('Rigid diagnostic changed licensed mesh coordinates')
    world=[obj.matrix_world@v.co for obj in meshes for v in obj.data.vertices]
    minimum=min(v.z for v in world)
    if minimum<.13999:raise RuntimeError('R04 fragment penetrates existing sidewalk')
    contact_target=Vector(pose['contact_vertex_world_m'])
    actual=min(world,key=lambda v:(v-contact_target).length)
    if (actual-contact_target).length>2e-6:raise RuntimeError('R04 contact is not an actual licensed mesh vertex')
    support=None
    if pose['contact_active']:
        slab=bpy.data.objects.get('Sale sidewalk slab')
        if slab is None:raise RuntimeError('R04 existing native sidewalk is missing')
        deps=bpy.context.evaluated_depsgraph_get();tree=BVHTree.FromObject(slab,deps)
        inv=slab.matrix_world.inverted();start=inv@(actual+Vector((0,0,2)))
        direction=(inv.to_3x3()@Vector((0,0,-1))).normalized()
        hit,normal,index,distance=tree.ray_cast(start,direction,4.)
        if hit is None:raise RuntimeError('R04 contact lies outside the existing native sidewalk')
        hit_world=slab.matrix_world@hit;normal_world=(slab.matrix_world.inverted().transposed().to_3x3()@normal).normalized()
        gap=(actual-hit_world).dot(normal_world)
        if abs(gap)>2e-5 or normal_world.z<.9999:raise RuntimeError('R04 actual support normal/gap disagrees with candidate')
        support={'object':slab.name,'polygon_index':index,'contact_world_m':list(actual),
            'hit_world_m':list(hit_world),'normal_world':list(normal_world),'gap_m':gap,'new_collider_created':False}
    anchor=bpy.data.objects.get('V01_CRASH_ANCHOR_front_assembly')
    if anchor is not None and anchor.parent==piece.parent:anchor.location=piece.location
    receipt=dict(pose,native_vertex_count=3331,native_triangle_count=6105,
        native_camera_lens_guard={'expected_author_float64_mm':expected_cam['lens'],
            'expected_RNA_float32_mm':expected_native_lens,'actual_native_mm':cam.data.lens,
            'unchanged_tolerance_mm':1e-6,'revision':'R04_RNA_ENCODING_AMENDMENT_01'},
        actual_mesh_geometry_sha256_before=before,actual_mesh_geometry_sha256_after=_geometry_hash(meshes),
        minimum_geometry_world_z=minimum,actual_existing_surface_contact=support,
        actual_source_asset_sha256=p['asset_sha256'],native_proof_scope='single evaluated rigid diagnostic; not accepted motion')
    piece['front_shell_contact_r04_json']=json.dumps(receipt,sort_keys=True)
    if diagnostics is not None:
        entry=diagnostics['pieces']['front_assembly'];entry.update(position=list(piece.location),
            rotation_xyz_radians=list(piece.rotation_quaternion.to_euler('XYZ')),
            minimum_geometry_world_z=minimum,front_shell_contact_r04=receipt,
            support_surface='existing Sale sidewalk slab; candidate actual vertex contact after599')
    return receipt
