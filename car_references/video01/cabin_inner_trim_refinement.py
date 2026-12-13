"""Source-derived interior roof-rail trim for the two close cabin views.

R12A F410/F456 exposes red outer-body paint across the inside window arch.
Reference frames show dark padded interior trim there. Actual camera rays
through 356 red native pixels bind the defect to the original body-shell
island, rather than the roof lining, mirror housing, glass or a light.

The new trim copies only the original upper side-frame surface and sits
10--14mm inside it. Exterior source geometry, contact triangles, seat/rim,
camera and lighting are unchanged. This is a physical native mesh derivative
of the licensed E46, never a projected paint mask or a reference image.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

SCHEMA = 'V01_CABIN_NATIVE_UPPER_FRAME_TRIM_R12G'
SOURCE_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
SHELL_BOUNDS = ((-.88820540905,-1.08869934082,.26843848825),
                (.88870620728,2.19093441963,1.34488987923))


def select_upper_frame(points, polygons):
    adjacency=[set() for _ in points]
    for face in polygons:
        for a,b in zip(face,face[1:]+face[:1]):
            adjacency[a].add(b);adjacency[b].add(a)
    seen=set();matches=[]
    for start in range(len(points)):
        if start in seen:continue
        stack=[start];seen.add(start);component=[]
        while stack:
            vertex=stack.pop();component.append(vertex)
            for other in adjacency[vertex]:
                if other not in seen:seen.add(other);stack.append(other)
        if len(component)!=694:continue
        bounds=[[min(points[i][k] for i in component) for k in range(3)],
                [max(points[i][k] for i in component) for k in range(3)]]
        if max(abs(a-b) for aa,bb in zip(bounds,SHELL_BOUNDS) for a,b in zip(aa,bb))<1e-4:
            matches.append(set(component))
    if len(matches)!=1:raise RuntimeError('Cannot isolate the original E46 main upper body shell')
    selected=[]
    for index,face in enumerate(polygons):
        if not set(face)<=matches[0]:continue
        values=[points[i] for i in face]
        y=sum(p[1] for p in values)/len(values)
        if (min(p[2] for p in values)>.96 and
                min(abs(p[0]) for p in values)>.46 and -.90<y<.90):
            selected.append(index)
    if len(selected)!=150:raise RuntimeError('Interior trim scope must remain 150 original triangles')
    return selected


def trim_geometry(points, polygons, selected):
    """Closed thin trim on the inside of the genuine frame, in car metres."""
    # glTF repeats vertices at hard-normal/UV seams. Weld coincident positions
    # only in the new derivative so the new thin edge walls close once.
    vertices=[];lookup={};patch=[]
    for index in selected:
        face=[]
        for source_id in polygons[index]:
            point=tuple(float(v) for v in points[source_id]);key=tuple(round(v,6) for v in point)
            if key not in lookup:lookup[key]=len(vertices);vertices.append(point)
            face.append(lookup[key])
        if len(set(face))!=3:raise RuntimeError('Interior trim welding collapsed a source triangle')
        patch.append(tuple(face))
    counts={}
    for face in patch:
        for a,b in zip(face,face[1:]+face[:1]):
            key=tuple(sorted((a,b)));counts.setdefault(key,[]).append((a,b))
    if any(len(v)>2 for v in counts.values()):raise RuntimeError('Interior trim source patch is nonmanifold')
    count=len(vertices)
    def inset(point,depth,lower):
        return (point[0]-math.copysign(depth,point[0]),point[1],point[2]-lower)
    outer=[inset(v,.010,.002) for v in vertices]
    inner=[inset(v,.014,.004) for v in vertices]
    faces=list(patch)+[tuple(i+count for i in reversed(face)) for face in patch]
    for directed in counts.values():
        if len(directed)==1:
            a,b=directed[0];faces.extend(((b,a,a+count),(b,a+count,b+count)))
    return outer+inner,faces


def refine_cabin_inner_trim(frame,vehicle):
    if not(393<=int(frame)<=422 or 456<=int(frame)<=474):
        return {'schema':SCHEMA,'applied':False,'frame':int(frame)}
    import bpy
    from . import common
    from .vehicle import SOURCE_URL,AUTHOR,_connected_crease_corner_normals
    from .body_normal_refinement import _select_source_body,_mesh_fingerprints
    root=vehicle['root']
    if vehicle.get('source_sha256')!=SOURCE_SHA256 or root.get('vehicle_state')!='clean':
        raise RuntimeError('Interior trim requires the locked clean E46')
    if bpy.data.objects.get('V01_E46_SOURCE_DERIVED_INNER_ROOF_RAILS'):
        raise RuntimeError('Interior trim was already built')
    source,selection=_select_source_body(vehicle['objects']);mesh=source.data
    before=_mesh_fingerprints(mesh);matrix=root.matrix_world.inverted()@source.matrix_world
    points=[tuple(matrix@v.co) for v in mesh.vertices]
    polygons=[tuple(poly.vertices) for poly in mesh.polygons]
    selected=select_upper_frame(points,polygons)
    vertices,faces=trim_geometry(points,polygons,selected)
    derived=bpy.data.meshes.new('E46 genuine upper-frame inward trim mesh')
    derived.from_pydata(vertices,[],faces);derived.update()
    material=common.mat('E46 dark charcoal interior roof-rail trim',(.021,.019,.016),.78,0.)
    shader=material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Specular IOR Level'].default_value=.22
    shader.inputs['Coat Weight'].default_value=0.
    derived.materials.append(material)
    # Planar end faces remain crisp; native frame sheets are mildly rounded.
    for polygon in derived.polygons:polygon.use_smooth=True
    corner_normals,normal_proof=_connected_crease_corner_normals(vertices,faces,crease_degrees=35.)
    derived.normals_split_custom_set([normal for face in corner_normals for normal in face])
    derived.update()
    obj=bpy.data.objects.new('V01_E46_SOURCE_DERIVED_INNER_ROOF_RAILS',derived)
    bpy.context.scene.collection.objects.link(obj);obj.parent=root
    obj.matrix_parent_inverse.identity();obj.matrix_basis.identity()
    obj['asset_source']=SOURCE_URL
    obj['asset_author']=AUTHOR
    obj['asset_license']='CC-BY-4.0'
    obj['source_sha256']=SOURCE_SHA256
    obj['derivation']='Original150 upper side-frame triangles; closed native trim10–14mm inward; no outer-body mutation'
    if before!=_mesh_fingerprints(mesh):raise RuntimeError('Interior trim changed original vehicle geometry or data')
    proof={'schema':SCHEMA,'frame':int(frame),'applied':True,
           'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           'source_sha256':SOURCE_SHA256,'source_selection':selection,
           'source_triangle_ids':selected,'source_triangles':len(selected),
           'native_object':obj.name,'vertices':len(vertices),'faces':len(faces),
           'connected_crease_normals':normal_proof,
           'source_fingerprints_preserved':before,'inset_range_m':[.010,.014],
           'lower_offset_range_m':[.002,.004],
           'camera_lights_existing_materials_contacts_unchanged':True,
           'reference_pixels_or_ai_used':False,
           'status':'CANDIDATE_PENDING_NATIVE_F410_F456_AND_CONNECTED_MOTION',
           'visual_pass':False,'motion_pass':False}
    bpy.context.scene['cabin_inner_trim_refinement_json']=json.dumps(proof,sort_keys=True)
    return proof
