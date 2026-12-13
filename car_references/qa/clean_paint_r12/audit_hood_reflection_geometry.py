"""Pure-data hood-normal and reflection-direction audit; never runs Blender.

Uses the pinned source GLB, the exact base-build 35-degree angle-weighted
normal construction, and actual native receipt camera/root transforms. This
is a geometry diagnosis, not a renderer or radiance/visibility simulation.
The native normal encoding, evaluated modifiers and light transport still
need native AOV evidence. No source video pixels enter production resources.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import struct

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
ASSET = ROOT / 'car_references/assets/road-bmw-m3-e46.glb'
ASSET_SHA = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'


def unit(a):
    a = np.asarray(a, dtype=float)
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-30)


def angle_degrees(a, b):
    return np.degrees(np.arccos(np.clip(np.sum(unit(a)*unit(b), axis=-1), -1, 1)))


def percentile(values):
    return dict(zip(('min', 'p10', 'p50', 'p90', 'max'),
                    (float(v) for v in np.percentile(values, [0,10,50,90,100]))))


def source_mesh():
    data = ASSET.read_bytes()
    if hashlib.sha256(data).hexdigest() != ASSET_SHA:
        raise RuntimeError('Pinned E46 source changed')
    size = struct.unpack_from('<I', data, 12)[0]
    doc = json.loads(data[20:20+size]); binary = data[28+size:]
    primitive = doc['meshes'][4]['primitives'][0]
    if doc['materials'][primitive['material']]['name'] != 'Car_Paint_-_All_Colors':
        raise RuntimeError('Source mesh selection changed')
    def accessor(index):
        a = doc['accessors'][index]; v = doc['bufferViews'][a['bufferView']]
        width = {'SCALAR':1,'VEC3':3}[a['type']]
        dtype = {5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        scalar = np.dtype(dtype).itemsize
        return np.ndarray((a['count'],width),dtype=dtype,buffer=binary,
            offset=v.get('byteOffset',0)+a.get('byteOffset',0),
            strides=(v.get('byteStride',width*scalar),scalar)).copy()
    positions = accessor(primitive['attributes']['POSITION'])[:,[0,2,1]] * [1,-1,1]
    normals = accessor(primitive['attributes']['NORMAL'])[:,[0,2,1]] * [1,-1,1]
    faces = accessor(primitive['indices']).reshape(-1,3).astype(int)
    if positions.shape!=(5889,3) or faces.shape!=(8117,3):
        raise RuntimeError('Source body topology changed')
    return positions, normals, faces


def hood_normals(positions, normals, faces):
    adjacency=[set() for _ in positions]
    for tri in faces:
        for a,b in zip(tri, np.roll(tri,-1)):
            adjacency[a].add(b);adjacency[b].add(a)
    seen=set(); hood=None
    for start in range(len(positions)):
        if start in seen:continue
        seen.add(start); stack=[start]; ids=[]
        while stack:
            vi=stack.pop();ids.append(vi)
            for other in adjacency[vi]:
                if other not in seen:seen.add(other);stack.append(other)
        p=positions[ids];lo=p.min(0);hi=p.max(0)
        if (len(ids)>=200 and lo[0]<-.6 and hi[0]>.6 and lo[1]<-2.1
                and -1<hi[1]<-.7 and lo[2]>.49 and hi[2]<1.03):
            if hood is not None:raise RuntimeError('Ambiguous hood')
            hood=set(ids)
    if hood is None or len(hood)!=531:raise RuntimeError('Locked hood not found')
    ids=np.array([i for i,tri in enumerate(faces) if all(v in hood for v in tri)])
    pts=positions[faces[ids]]
    fn=unit(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]))
    raw=normals[faces[ids]]
    repaired=raw.copy(); groups={}; weights=np.zeros((len(ids),3))
    for ti,tri in enumerate(pts):
        for k,p in enumerate(tri):
            a,b=tri[k-1]-p,tri[(k+1)%3]-p
            denom=np.linalg.norm(a)*np.linalg.norm(b)
            weights[ti,k]=math.acos(float(np.clip(a@b/denom,-1,1))) if denom>1e-16 else 0
            groups.setdefault(tuple(np.round(p,6)),[]).append((ti,k))
    cosine=math.cos(math.radians(35))
    for group in groups.values():
        ns=np.array([fn[ti] for ti,k in group]); ws=np.array([weights[ti,k] for ti,k in group])
        for ti,k in group:
            valid=ns@fn[ti]>=cosine
            direction=np.sum(ns[valid]*ws[valid,None],axis=0)
            repaired[ti,k]=unit(direction) if np.linalg.norm(direction)>1e-12 else fn[ti]
    up=fn[:,2]>.65
    numeric={'hood_vertices':len(hood),'hood_triangles':len(ids),
        'hood_bounds_car_m':[positions[list(hood)].min(0).tolist(),positions[list(hood)].max(0).tolist()],
        'raw_import_normal_vs_face_degrees_all_corners':percentile(angle_degrees(raw,fn[:,None,:])),
        'repaired_normal_vs_face_degrees_all_corners':percentile(angle_degrees(repaired,fn[:,None,:])),
        'raw_import_normal_vs_face_degrees_upward_faces':percentile(angle_degrees(raw[up],fn[up,None,:])),
        'repaired_normal_vs_face_degrees_upward_faces':percentile(angle_degrees(repaired[up],fn[up,None,:])),
        'scope':'Hood source component only; 35-degree method reproduced from vehicle._repair_visible_panel_normals',
        'native_custom_normal_quantization_reproduced':False}
    return pts,fn,repaired,ids,numeric


def frame_analysis(rec, pts, face_n, shade_corners, source_faces):
    cam=rec['camera']; metadata=rec['builder_metadata']; pose=metadata['vehicle_transform']
    yaw=pose['yaw_radians']; c,s=math.cos(yaw),math.sin(yaw)
    rotation=np.array([[c,-s,0],[s,c,0],[0,0,1.]])
    world_pts=pts@rotation.T+pose['location']
    world_centres=world_pts.mean(1)
    world_face=face_n@rotation.T
    # Barycentric centroid, equivalent interpolant direction before native normal encoding.
    world_shade=unit(shade_corners.mean(1))@rotation.T
    matrix=np.array(cam['matrix_world']).reshape(4,4)
    eye=matrix[:3,3]; view=unit(eye-world_centres)
    camera=(world_centres-eye)@matrix[:3,:3]
    f=rec['height']*cam['lens']/36
    pixels=np.column_stack((rec['width']/2 + f*camera[:,0]/(-camera[:,2]) - rec['height']*cam['shift_x'],
                            rec['height']/2 - f*camera[:,1]/(-camera[:,2]) + rec['height']*cam['shift_y']))
    if rec['shot']=='V01_S08':
        source=unit([-549,869,101])
        oldsky=np.array([math.cos(math.radians(9))*math.sin(math.radians(130)),
                         math.cos(math.radians(9))*math.cos(math.radians(130)),
                         math.sin(math.radians(9))])
    else:
        source=np.array(metadata['day_light_refinement']['profile']['source_direction']);oldsky=source
    facing=np.sum(world_face*view,axis=1)>0
    visible_candidate=facing & (world_face[:,2]>.65) & (camera[:,2]<0)
    reflection=unit(2*np.sum(world_shade*view,axis=1)[:,None]*world_shade-view)
    ray_error=angle_degrees(reflection,source)
    half=unit(view+source)
    half_error=angle_degrees(world_shade,half)
    candidates=np.flatnonzero(visible_candidate)
    nearest=sorted(candidates,key=lambda i:float(ray_error[i]))[:8]
    def sample(i):
        return {'source_face':int(source_faces[i]),'projected_native_pixel':pixels[i].tolist(),
                'point_world_m':world_centres[i].tolist(),'shade_normal_world':world_shade[i].tolist(),
                'geometric_normal_world':world_face[i].tolist(),
                'reflected_view_direction':reflection[i].tolist(),
                'SUN_reflection_direction_error_deg':float(ray_error[i]),
                'SUN_half_vector_normal_error_deg':float(half_error[i]),
                'view_normal_angle_deg':float(angle_degrees(view[i],world_shade[i]))}
    return {'frame':rec['frame_zero_based'],'shot':rec['shot'],'actual_native_sha256':rec['sha256'],
        'camera':cam,'root_pose':pose,'actual_SUN_source_world':source.tolist(),
        'old_physical_Nishita_source_world':oldsky.tolist(),
        'old_physical_sky_vs_SUN_angle_deg':float(angle_degrees(source,oldsky)),
        'upward_facing_hood_centroid_count':len(candidates),
        'nearest_SUN_reflection_centroid_samples':list(map(sample,nearest)),
        'all_upward_facing_hood_SUN_half_vector_error_deg':percentile(half_error[candidates]),
        'all_upward_facing_hood_reflection_sky_elevation_deg':percentile(np.degrees(np.arcsin(reflection[candidates,2]))),
        'all_upward_facing_hood_shading_vs_geometric_normal_deg':percentile(angle_degrees(world_shade[candidates],world_face[candidates])),
        'warnings':['Centroid probes do not solve continuous GGX highlights or physical occlusion.',
                    '32-sample native denoising, source camera mismatch and native normal encoding remain outside this pure audit.',
                    'A direction match supports a potential SUN glint; it does not measure its radiance or prove the broad sheen cause.']}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--evidence',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    p,n,t=source_mesh();pts,face_n,shade,ids,normal_report=hood_normals(p,n,t)
    rows=[]
    for rev,frames in [('r12g',{166,181}),('r12f',{279,285,290})]:
        for path in sorted((args.evidence/rev).glob('car-receipts-*/frame_records.json')):
            for rec in json.loads(path.read_text()):
                if rec['frame_zero_based'] in frames:
                    rows.append(frame_analysis(rec,pts,face_n,shade,ids))
    if {r['frame'] for r in rows}!={166,181,279,285,290}:raise RuntimeError('Missing native receipt')
    result={'schema':'V01_R12_CLEAN_HOOD_PURE_NORMAL_REFLECTION_AUDIT_R01',
        'source_asset_sha256':ASSET_SHA,'source_mesh_counts':[5889,8117,24351],
        'source_module_vehicle_sha256_at_audit':hashlib.sha256((ROOT/'car_references/video01/vehicle.py').read_bytes()).hexdigest(),
        'no_Blender_execution':True,'rendering_performed':False,'normal_audit':normal_report,'frames':rows,
        'status':'DIRECTIONAL_DIAGNOSTIC_ONLY_NATIVE_COMPONENT_PROBE_REQUIRED'}
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'output':str(args.output),'normal_audit':normal_report,
        'nearest_candidates':[{'frame':r['frame'],'nearest':r['nearest_SUN_reflection_centroid_samples'][0]} for r in rows]},indent=2))


if __name__=='__main__':main()
