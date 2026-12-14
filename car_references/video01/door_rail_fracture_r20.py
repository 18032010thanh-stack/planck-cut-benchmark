"""Bounded S24 upper-door fracture hypothesis for native comparison.

AR571/573 exposes too much of an intact door below the mirror. The source
shows a narrow mirror-bearing strip and a simultaneous separate red leaf.
This candidate retains the original upper painted/trim surfaces above one
car-local fracture height, with the same mirror, UVs, scale, pose and camera.
The fracture height and part identity are inferred, not recovered source CAD.
"""
from pathlib import Path
import hashlib
import json
import math

REVISION = 'S24_UPPER_MIRROR_RAIL_FRACTURE_CANDIDATE_R20'
CUT_CAR_LOCAL_Z_M = .65


def _sha(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),
                                    allow_nan=False).encode()).hexdigest()


def _coordinates(mesh):
    return sorted(tuple(round(float(a),7) for a in v.co) for v in mesh.vertices)


def _area(mesh):
    mesh.calc_loop_triangles()
    return sum((mesh.vertices[t.vertices[1]].co-mesh.vertices[t.vertices[0]].co)
               .cross(mesh.vertices[t.vertices[2]].co-mesh.vertices[t.vertices[0]].co).length*.5
               for t in mesh.loop_triangles)


def prepare_canary(scene,frame):
    import bpy
    import bmesh
    from .door_fragments_r18 import data
    if type(frame) is not int or not 564 <= frame <= 622:
        raise ValueError('Rail fracture requires an explicit S24 native fragment')
    piece=scene.objects.get('V01_CRASH_door_overhead')
    late=scene.objects.get('V01_CRASH_door_panel')
    if piece is None or late is None or piece.get('rail_fracture_r20'):
        raise RuntimeError('Expected fresh, distinct early and late door fragments')
    pivot=data()['pivot_car_local'];cut=CUT_CAR_LOCAL_Z_M-pivot[2]
    matrices={o.name:[list(r) for r in o.matrix_world] for o in scene.objects}
    late_meshes={o.name:_sha(_coordinates(o.data)) for o in late.children if o.type=='MESH'}
    records=[];before_area=0.;after_area=0.
    for obj in list(piece.children):
        if obj.type!='MESH':
            continue
        if any(abs(float(obj.matrix_basis[i][j])-(1. if i==j else 0.))>1.e-6
               for i in range(4) for j in range(4)):
            raise RuntimeError('Fracture expects the original baked local mesh coordinates')
        original=obj.data;points=_coordinates(original)
        materials=[m.name if m else None for m in original.materials]
        expected={p for p in points if p[2]>cut+1.e-5}
        area0=_area(original);before_area+=area0
        # A private mesh prevents this diagnostic from editing the preserved
        # source datablock or the independent late fragment.
        obj.data=original.copy()
        bm=bmesh.new();bm.from_mesh(obj.data)
        bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],
                              dist=1.e-7,plane_co=(0.,0.,cut),
                              plane_no=(0.,0.,1.),clear_inner=True,clear_outer=False)
        loose=[v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm,geom=loose,context='VERTS')
        bm.to_mesh(obj.data);bm.free();obj.data.update()
        points1=_coordinates(obj.data)
        if not expected.issubset(set(points1)):
            raise RuntimeError('Fracture changed an original retained vertex')
        if points1 and min(p[2] for p in points1)<cut-1.e-6:
            raise RuntimeError('Fracture retained a vertex below the declared plane')
        if [m.name if m else None for m in obj.data.materials]!=materials:
            raise RuntimeError('Fracture changed licensed source material slots')
        area1=_area(obj.data);after_area+=area1
        if not math.isfinite(area1) or area1>area0+1.e-6:
            raise RuntimeError('Fracture increased the original surface area')
        record={'object':obj.name,'original_vertices':len(points),
                'retained_and_intersection_vertices':len(points1),
                'original_surface_area_m2':area0,'retained_surface_area_m2':area1,
                'original_mesh_sha256':_sha(points),'result_mesh_sha256':_sha(points1),
                'original_vertices_above_plane_preserved':True,
                'material_slots':materials,'uv_policy':'BMesh interpolates existing face UVs at the cut; no source raster or new texture'}
        obj['fracture_derivation']=REVISION
        records.append(record)
    if not 0.<after_area<before_area:
        raise RuntimeError('Rail candidate did not create a smaller physical surface')
    if late_meshes!={o.name:_sha(_coordinates(o.data)) for o in late.children if o.type=='MESH'}:
        raise RuntimeError('Early rail cut edited the distinct late fragment')
    bpy.context.view_layer.update()
    if matrices!={o.name:[list(r) for r in o.matrix_world] for o in scene.objects}:
        raise RuntimeError('Rail fracture changed a protected native world transform')
    piece['rail_fracture_r20']=True
    return {'schema':REVISION,'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'cut_car_local_z_m':CUT_CAR_LOCAL_Z_M,'cut_piece_local_z_m':cut,
            'source_frames':[571,572,573],'original_surface_area_m2':before_area,
            'retained_surface_area_m2':after_area,'meshes':records,
            'mirror_and_original_upper_vertices_preserved':True,
            'pose_camera_scale_materials_unchanged':True,'late_fragment_unchanged':True,
            'inference':'Upper rail fracture, not proof that source footage used this exact cut or mesh',
            'no_nonuniform_deformation':True,'native_visual_pass':False,'native_motion_pass':False}


def verify_record(record):
    if (not isinstance(record,dict) or record.get('schema')!=REVISION
            or record.get('module_sha256')!=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
            or record.get('cut_car_local_z_m')!=CUT_CAR_LOCAL_Z_M):
        raise RuntimeError('Saved rail fracture candidate identity changed')
    return {'schema':REVISION,'declared_cut_m':CUT_CAR_LOCAL_Z_M,
            'native_meshes_checked_by':'s24_other_debris_r19 saved mesh states',
            'native_visual_pass':False}
