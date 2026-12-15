"""S08 native header follows the licensed roof edge, leaving source faces fixed.

The original rectangular interior block is replaced by a narrow physical
strip derived from the same measured roof-front vertices used elsewhere in
the native cabin. The existing roof lining, camera, and every other native part remain unchanged.
This candidate has no authority to grant environment or whole-shot QA.
"""
from __future__ import annotations
import hashlib,json,struct

ASSET_SHA256='8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
FRAME_RANGE=(142,185)
HEADER_INSET_M=.0085
HEADER_RADIUS_M=.006
LINING_UP_M=0.0
MIN_ROOF_CLEARANCE_M=.0015


def _mesh_hash(mesh):
    digest=hashlib.sha256()
    for v in mesh.vertices:digest.update(struct.pack('<3f',*v.co))
    for p in mesh.polygons:
        digest.update(struct.pack('<I',len(p.vertices)))
        digest.update(struct.pack('<'+'I'*len(p.vertices),*p.vertices))
    return digest.hexdigest()


def build_s08_source_header(frame,vehicle):
    if isinstance(frame,bool) or not isinstance(frame,int):
        raise ValueError('S08 header frame must be an integer')
    if not FRAME_RANGE[0]<=frame<=FRAME_RANGE[1]:
        return {'applied':False,'frame':frame,'scope':'S08_ONLY'}
    import bpy
    from mathutils import Vector,Matrix
    from mathutils.bvhtree import BVHTree
    from .cabin_overhead_refinement import SOURCE_ROOF_FRONT,tube_geometry
    from .body_normal_refinement import _select_source_body
    scene=bpy.context.scene;root=vehicle['root']
    if vehicle.get('source_sha256')!=ASSET_SHA256 or root.get('vehicle_state')!='clean':
        raise RuntimeError('S08 headroom requires the unchanged licensed clean E46')
    header=scene.objects.get('V01_INTERIOR_FRONT_HEADER')
    lining=scene.objects.get('V01_E46_DERIVED_ROOF_LINING')
    if header is None or lining is None or header.parent!=root or lining.parent!=root:
        raise RuntimeError('S08 lost its original derived header/lining')
    if header.get('s08_source_roof_header_r15'):
        raise RuntimeError('S08 header was fitted twice')
    if any(o.name.startswith('V01_CABIN_') for o in root.children_recursive):
        raise RuntimeError('S19/S21-only cabin geometry is not an S08 input')
    if header.hide_render or lining.hide_render:
        raise RuntimeError('S08 original header/lining visibility differs')
    if (max(abs(a-b) for a,b in zip(header.location,(0.,-.195,1.252)))>2e-6
            or max(abs(v-1.) for v in header.scale)>2e-6
            or max(abs(v) for v in lining.location)>2e-6):
        raise RuntimeError('S08 original derived interior registration differs')
    # Bind the measured edge to its original licensed-derived lining, before
    # changing either native part. No reference image is a geometric input.
    original_lining=[tuple(v.co) for v in lining.data.vertices]
    errors=[]
    for x,y,z in SOURCE_ROOF_FRONT:
        p=(x*.96,y,z-.032)
        errors.append(min(sum((a-b)**2 for a,b in zip(p,q))**.5 for q in original_lining))
    if max(errors)>2e-6:
        raise RuntimeError('S08 measured roof edge differs from the exact source lining')
    body,body_selection=_select_source_body(vehicle['objects'])
    protected={o.name:(o.matrix_world.copy(),_mesh_hash(o.data) if o.type=='MESH' else None)
               for o in root.children_recursive if o!=header}
    camera_before=scene.camera.matrix_world.copy()
    old_header_hash=_mesh_hash(header.data);lining_hash=_mesh_hash(lining.data)
    materials=list(header.data.materials)
    if len(materials)!=1:
        raise RuntimeError('S08 header original material identity differs')
    points=[(x*.96,y+.010,z-HEADER_INSET_M) for x,y,z in SOURCE_ROOF_FRONT]
    vertices,faces=tube_geometry(points,HEADER_RADIUS_M,10)
    mesh=bpy.data.meshes.new('S08 licensed roof-edge narrow header R15')
    mesh.from_pydata(vertices,[],faces);mesh.materials.append(materials[0]);mesh.update()
    for face in mesh.polygons:face.use_smooth=True
    header.data=mesh
    for modifier in list(header.modifiers):header.modifiers.remove(modifier)
    header.matrix_basis=Matrix.Identity(4);header.matrix_parent_inverse=Matrix.Identity(4)
    header['s08_source_roof_header_r15']=True
    header['derivation_r15']='Nine exact licensed roof-front points, x inset4%,10mm aft,8.5mm below; native12mm-diameter strip replaces speculative rectangular block.'
    # Existing lining remains exactly unchanged.
    bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    inverse_root=root.matrix_world.inverted();body_eval=body.evaluated_get(deps)
    body_mesh=body_eval.to_mesh()
    try:
        body_mesh.calc_loop_triangles()
        roof_vertices=[inverse_root@(body_eval.matrix_world@v.co) for v in body_mesh.vertices]
        roof=BVHTree.FromPolygons(roof_vertices,[tuple(t.vertices) for t in body_mesh.loop_triangles],all_triangles=True)
    finally:body_eval.to_mesh_clear()
    clearances=[];sample_count=0
    for part in (header,):
        ob=part.evaluated_get(deps);data=ob.to_mesh()
        try:
            for vertex in data.vertices:
                p=inverse_root@(ob.matrix_world@vertex.co)
                hit,normal,index,distance=roof.ray_cast(p+Vector((0.,0.,.5)),Vector((0.,0.,-1.)),1.)
                if hit is None or not 1.24<hit.z<1.41 or normal.z<.25:
                    raise RuntimeError('S08 derived part has no actual outer roof above its footprint: '+part.name)
                gap=hit.z-p.z
                if gap<MIN_ROOF_CLEARANCE_M:
                    raise RuntimeError('S08 derived part would escape the unchanged outer roof: '+part.name)
                clearances.append(gap);sample_count+=1
        finally:ob.to_mesh_clear()
    if _mesh_hash(lining.data)!=lining_hash:
        raise RuntimeError('S08 lining source geometry changed')
    if scene.camera.matrix_world!=camera_before:
        raise RuntimeError('S08 headroom changed the camera')
    for name,(matrix,sha) in protected.items():
        ob=scene.objects[name]
        if ob.matrix_world!=matrix or (sha is not None and _mesh_hash(ob.data)!=sha):
            raise RuntimeError('S08 headroom changed protected licensed geometry: '+name)
    return {'schema':'S08_DERIVED_SOURCE_ROOF_HEADER_ONLY_CLEARANCE_R15','frame':frame,'applied':True,
        'scope_frames':list(FRAME_RANGE),'source_asset_sha256':ASSET_SHA256,
        'header_source_front_vertex_max_error_m':max(errors),'header_source_points':len(SOURCE_ROOF_FRONT),
        'header_inset_m':HEADER_INSET_M,'header_radius_m':HEADER_RADIUS_M,
        'lining_translation_up_m':LINING_UP_M,'lining_unchanged':True,'lining_existing_inset_m':.032,
        'header_original_geometry_sha256':old_header_hash,'header_geometry_sha256':_mesh_hash(header.data),
        'lining_geometry_sha256_unchanged':lining_hash,'outer_roof_clearance_vertices_checked':sample_count,
        'minimum_actual_outer_roof_clearance_m':min(clearances),
        'camera_licensed_outer_car_wheels_and_all_other_parts_unchanged':True,
        'actor_source_projection_or_curve_paths_changed':False,'new_object_count':0,
        'source_image_or_mask_used':False,'native_visual_pass':False,'native_motion_pass':False,
        'whole_shot_actor_or_environment_acceptance':False,
        'selected_actor_canaries':[172,178,185],'environment_geometry_candidate_only':True}
