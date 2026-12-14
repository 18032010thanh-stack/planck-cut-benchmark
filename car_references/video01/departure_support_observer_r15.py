"""Read the actual S23 tire/road/curb relationship without changing the scene.

Existing road-centre tests cannot detect a tire shoulder inside a raised curb.
This observer checks evaluated tire vertices against the highest evaluated
road, gutter, curb or walk surface at that vertex's XY.  Misses are reported;
no floor, hidden collider, transform repair or acceptance flag is manufactured.
"""
from __future__ import annotations
import hashlib
import json

SURFACE_PREFIXES = ('Sale road continuous surface','Sale near curb',
                    'Sale near concrete gutter','Sale sidewalk slab',
                    'Sale opposite curb','Sale opposite sidewalk',
                    'Sale registered cross-street walks','Sale cross street')


def observe_departure_support(scene, vehicle, frame):
    if type(frame) is not int or not 500 <= frame <= 533:
        raise ValueError('S23 support observation requires its actual frame')
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    depsgraph=bpy.context.evaluated_depsgraph_get()
    before={obj.name:tuple(v for row in obj.matrix_world for v in row) for obj in scene.objects}
    vertices, faces, owners = [], [], []
    surfaces=[obj for obj in scene.objects if obj.type=='MESH'
              and any(obj.name.startswith(prefix) for prefix in SURFACE_PREFIXES)
              and not obj.hide_render]
    if not surfaces:
        raise RuntimeError('S23 support observer found no native road surfaces')
    for obj in surfaces:
        evaluated=obj.evaluated_get(depsgraph);mesh=evaluated.to_mesh()
        try:
            offset=len(vertices)
            vertices.extend(evaluated.matrix_world @ vertex.co for vertex in mesh.vertices)
            for poly in mesh.polygons:
                faces.append(tuple(offset+i for i in poly.vertices));owners.append(obj.name)
        finally:
            evaluated.to_mesh_clear()
    tree=BVHTree.FromPolygons(vertices,faces,all_triangles=False)
    ray_top=max(v.z for v in vertices)+3.0
    ray_bottom=min(v.z for v in vertices)-3.0
    wheels={}
    for alias,assembly in vehicle['wheels'].items():
        pivot=assembly['steer']
        parts=[obj for obj in pivot.children_recursive if obj.type=='MESH']
        points=[]
        for obj in parts:
            slots={i for i,slot in enumerate(obj.material_slots) if slot.material and
                slot.material.get('v01_source_material',slot.material.name).startswith('tire-low')}
            if not slots:
                continue
            evaluated=obj.evaluated_get(depsgraph);mesh=evaluated.to_mesh()
            try:
                indices={i for poly in mesh.polygons if poly.material_index in slots for i in poly.vertices}
                points.extend((obj.name,i,evaluated.matrix_world @ mesh.vertices[i].co) for i in sorted(indices))
            finally:
                evaluated.to_mesh_clear()
        if not points:
            raise RuntimeError('S23 support observer lost the original tire region: '+alias)
        lowest=min(point.z for _,_,point in points)
        candidates=[row for row in points if row[2].z<=lowest+.17]
        gaps=[];misses=0
        for obj_name,index,point in candidates:
            hit,normal,polygon,_=tree.ray_cast(Vector((point.x,point.y,ray_top)),Vector((0,0,-1)),ray_top-ray_bottom)
            if hit is None or normal.z<.15:
                misses+=1;continue
            gaps.append({'object':obj_name,'vertex':index,'world_m':list(point),
                         'surface':owners[polygon],'surface_z_m':float(hit.z),
                         'vertical_gap_m':float(point.z-hit.z)})
        penetrations=sorted((r for r in gaps if r['vertical_gap_m']<-.002),key=lambda r:r['vertical_gap_m'])
        closest=sorted(gaps,key=lambda r:abs(r['vertical_gap_m']))
        wheels[alias]={'pivot':pivot.name,'tire_vertices':len(points),'checked_lower_cap_vertices':len(candidates),
            'native_lowest_z_m':lowest,'unsupported_samples':misses,
            'penetrating_samples_below_2mm':len(penetrations),
            'minimum_vertical_gap_m':min((r['vertical_gap_m'] for r in gaps),default=None),
            'closest_contact':closest[0] if closest else None,
            'worst_penetrations':penetrations[:8],
            'highest_surface_contact_candidate':bool(not misses and not penetrations and closest
                and abs(closest[0]['vertical_gap_m'])<.007)}
    after={obj.name:tuple(v for row in obj.matrix_world for v in row) for obj in scene.objects}
    if after!=before:
        raise RuntimeError('Read-only support observer changed scene transforms')
    return {'schema':'V01_S23_ACTUAL_HIGHEST_SURFACE_OBSERVER_R15','frame':frame,
        'evaluated_surfaces':[obj.name for obj in surfaces],'surface_vertices':len(vertices),
        'surface_geometry_sha256':hashlib.sha256(json.dumps(
            {'vertices':[list(v) for v in vertices],'faces':faces},separators=(',',':')).encode()).hexdigest(),
        'wheels':wheels,'scene_transforms_unchanged':True,
        'all_hero_tires_contact_candidate':all(row['highest_surface_contact_candidate'] for row in wheels.values()),
        'traffic_tires_included':False,'metric_motion_or_source_match_pass':False,
        'limits':'This observes the current hero only; image correspondence, traffic, tire deformation and temporal dynamics require separate evidence.'}
