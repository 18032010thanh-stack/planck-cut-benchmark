"""Reproduce the R05-to-candidate S24 door calibration without invoking Blender.

Uses only the licensed GLB vertex coordinates and the native camera equation.
This is a projection/selection proof, never a rendered quality pass.
"""
import ast
import hashlib
import json
import math
from pathlib import Path
import struct
import numpy as np

BASE=Path(__file__).resolve().parents[1]
ASSET=BASE/'assets'/'road-bmw-m3-e46.glb'
SOURCE=BASE/'video01'/'crash_debris.py'
ORIGIN=np.array([2.1,3.2,.14])
PIVOT=np.array([.735553652,-.101176113,.776070788])


def rotation(angles):
    x,y,z=np.radians(angles)
    rx=np.array([[1,0,0],[0,math.cos(x),-math.sin(x)],[0,math.sin(x),math.cos(x)]])
    ry=np.array([[math.cos(y),0,math.sin(y)],[0,1,0],[-math.sin(y),0,math.cos(y)]])
    rz=np.array([[math.cos(z),-math.sin(z),0],[math.sin(z),math.cos(z),0],[0,0,1]])
    return rz@ry@rx


def camera(frame):
    loc=np.array([2.1,-4.+.55*(frame-534)/88,1.59])
    target=np.array([2.1,-.3,1.49])
    f=target-loc;f/=np.linalg.norm(f)
    right=np.cross(f,[0,0,1]);right/=np.linalg.norm(right)
    up=np.cross(right,f)
    return loc,f,right,up


def project(points,frame):
    loc,f,right,up=camera(frame);relative=points-loc;depth=relative@f
    return np.column_stack([540+(relative@right)/depth*(1920*43/36),
                            960-(relative@up)/depth*(1920*43/36)])


def source_meshes():
    raw=ASSET.read_bytes();n=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+n]);blob=raw[28+n:]
    types={5126:np.float32,5125:np.uint32,5123:np.uint16,5121:np.uint8}
    sizes={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
    def accessor(i):
        a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
        dtype=types[a['componentType']];count=sizes[a['type']];item=np.dtype(dtype).itemsize
        return np.ndarray((a['count'],count),dtype,buffer=blob,
            offset=v.get('byteOffset',0)+a.get('byteOffset',0),
            strides=(v.get('byteStride',item*count),item)).copy()
    meshes={}
    def visit(i,parent):
        node=doc['nodes'][i];m=np.eye(4)
        if 'matrix' in node:m=np.array(node['matrix']).reshape(4,4).T
        else:
            x,y,z,w=node.get('rotation',[0,0,0,1])
            m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                               [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                               [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
            m[:3,:3]=m[:3,:3]@np.diag(node.get('scale',[1,1,1]));m[:3,3]=node.get('translation',[0,0,0])
        world=parent@m
        if 'mesh' in node:
            all_points=[];all_faces=[];offset=0
            for prim in doc['meshes'][node['mesh']]['primitives']:
                points=accessor(prim['attributes']['POSITION'])
                points=points@world[:3,:3].T+world[:3,3]
                points=np.column_stack([points[:,0],-points[:,2],points[:,1]])
                all_points.append(points);all_faces.append(accessor(prim['indices']).reshape(-1,3)+offset)
                offset+=len(points)
            meshes[node['name']]=(np.concatenate(all_points),np.concatenate(all_faces))
        for child in node.get('children',[]):visit(child,world)
    for i in doc['scenes'][doc.get('scene',0)]['nodes']:visit(i,np.eye(4))
    floor=-min(p[:,2].min() for p,f in meshes.values())
    for points,faces in meshes.values():points[:,2]+=floor
    return meshes,hashlib.sha256(raw).hexdigest()


def door_vertices(meshes,height_limit):
    points,faces=meshes['Object_12'];adj=[set() for p in points]
    for f in faces:
        for a,b in zip(f,np.roll(f,1)):adj[a].add(int(b));adj[b].add(int(a))
    seen=set();selected=set();components=[]
    for start in range(len(points)):
        if start in seen:continue
        stack=[start];seen.add(start);ids=[]
        while stack:
            i=stack.pop();ids.append(i)
            for other in adj[i]:
                if other not in seen:seen.add(other);stack.append(other)
        p=points[ids];lo=p.min(0);hi=p.max(0)
        if lo[0]>.50 and lo[1]>-.87 and hi[1]<.65 and lo[2]>.25 and hi[2]<height_limit:
            selected.update(ids);components.append(p)
    chosen=np.array([all(i in selected for i in f) for f in faces]);paint=points[np.unique(faces[chosen].ravel())]
    inner,inside_faces=meshes['Object_200'];p=inner[inside_faces];c=p.mean(1)
    inside=(p[:,:,0].min(1)>.60)&(c[:,1]>-.86)&(c[:,1]<.52)&(c[:,2]<.95)
    inner=inner[np.unique(inside_faces[inside].ravel())]
    return np.concatenate([paint,inner]),components,int(chosen.sum()+inside.sum())


def projected_bounds(points,position,angles,frame):
    world=(points-PIVOT)@rotation(angles).T+ORIGIN+position
    pp=project(world,frame)
    return np.r_[pp.min(0),pp.max(0)].round(3).tolist()


def main():
    meshes,digest=source_meshes()
    before,old_parts,before_faces=door_vertices(meshes,1.33)
    after,parts,after_faces=door_vertices(meshes,1.10)
    assert len(before)==596 and len(after)==593
    assert before_faces==808 and after_faces==807
    assert all(any(np.array_equal(p,q) for q in before) for p in after)
    skin=next(p for p in parts if len(p)==161)
    mirror=next(p for p in parts if len(p)==130)
    # Rig pivot is identical before/after; every retained point has zero
    # geometric displacement under any fixed rigid pose.
    r=rotation([30,40,-45]);old_pivot=(before.min(0)+before.max(0))*.5
    assert np.max(np.abs(old_pivot-PIVOT))<1e-7
    retained_before=np.array([next(q for q in before if np.array_equal(p,q)) for p in after])
    displacement=float(np.max(np.abs((after-PIVOT)@r.T-(retained_before-old_pivot)@r.T)))
    module=ast.parse(SOURCE.read_text())
    poses=next(ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign)
               and any(isinstance(t,ast.Name) and t.id=='POSES' for t in n.targets))
    keys={f:(np.array(p),a) for f,p,a in poses['door_panel']}
    records={}
    for f in [571,572,574,586,594,598,606]:
        p,a=keys[f]
        records[str(f)]={'position_local':p.tolist(),'rotation_xyz_degrees':a,
            'painted_skin_native_bbox':projected_bounds(skin,p,a,f),
            'mirror_native_bbox':projected_bounds(mirror,p,a,f)}
    old572=projected_bounds(mirror,np.array([1,-2,2.6]),[30,40,-45],572)
    old606=projected_bounds(skin,np.array([1.3,1.6,.75]),[8,-9,-77],606)
    plate_keys={f:(np.array(p),a) for f,p,a in poses['plate']}
    plate_points=np.array([[-.265,-.0575,.002],[.265,-.0575,.002],
                           [.265,.0575,.002],[-.265,.0575,.002]])
    plate_records={}
    for frame in [596,598,600,602,604,606]:
        pos,angles=plate_keys[frame];rot=rotation(angles)
        world=plate_points@rot.T+ORIGIN+pos;pp=project(world,frame)
        cam_loc,_,_,_=camera(frame);toward=cam_loc-(ORIGIN+pos);toward/=np.linalg.norm(toward)
        plate_records[str(frame)]={'position_local':pos.tolist(),'rotation_xyz_degrees':angles,
            'projected_corners':pp.round(3).tolist(),
            'projected_bbox':np.r_[pp.min(0),pp.max(0)].round(3).tolist(),
            'printed_normal_toward_camera_dot':round(float(np.dot(rot@np.array([0,0,1]),toward)),6)}
        if frame>=602:plate_records[str(frame)]['minimum_blank_back_world_z']=round(float(.14+pos[2]-.004),6)
    reference_plate606=np.array([[961,1367],[855,1347],[831,1360],[937,1380]])
    candidate_plate606=np.array(plate_records['606']['projected_corners'])
    plate_residual=(candidate_plate606-reference_plate606).round(3)
    def tower_column_at_y520(xy):
        loc,f,right,up=camera(606);k=(960-520)/(1920*43/36)
        z=loc[2]-np.dot(up[:2]-k*f[:2],np.array(xy)-loc[:2])/(up[2]-k*f[2])
        point=np.array([xy[0],xy[1],z]);return {'world':point.tolist(),'pixel':project([point],606)[0].tolist()}
    proof={
        'status':'NUMERIC_PROJECTION_AND_SELECTION_ONLY; NOT_VISUAL_OR_MOTION_PASS',
        'reference_video_sha256':'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92',
        'source_asset_sha256':digest,
        'baseline_files':{'crash_debris.py':'20b292ee32c5363a257238fb1a927db531b22746a87661ab339c9be22e418e1e',
                          'location_city.py':'c78d83ec5f1ef1b68e92ad282635f5e51b30097ad70e8f27c266968b4ea871fe'},
        'roof_chip_correction':{'before_vertices':len(before),'after_vertices':len(after),
            'before_faces':before_faces,'after_faces':after_faces,
            'removed_component':'isolated original painted roof triangle at Z1.2751..1.2835',
            'retained_source_vertex_positions_unchanged':True,'fixed_animation_pivot':PIVOT.tolist(),
            'retained_vertices_world_displacement_at_unchanged_pose_m':displacement},
        'reference_observations':{
            'F571':'Pale edge enters near (911,75), continuing down/right outside crop; mirror outside right boundary.',
            'F572':'Mirror envelope approximately (863,104)..(965,238); red panel and pale diagonal edge; not evidence of entirely beige inner trim.',
            'F574':'Hazy foreshortened panel approximately (150,380)..(455,520); bounds lower-confidence because title and dust occlude edges.',
            'F606':'Shallow elevated red strip extends from behind actor to hedge near x965; exact hidden left boundary is not measured.'},
        'native_R05_projection_before':{'F572_mirror_bbox':old572,'F606_skin_bbox':old606},
        'candidate_native_projection':records,
        'support_inference':{'hedge_front_world_x':3.53,'support_locator':[3.53,4.8,.89],
            'description':'Right end enters foliage envelope; hidden inner trim is occluded by hedge. This is authored contact, not rigid-body proof.'},
        'tower':{'unchanged_S24_camera':True,'shape':'native closed vertical white slab and one narrow seam',
            'target_edge_at_y520':[228,520],'target_seam_at_y520':[106,520],
            'world_front_right_corner':[-13.264688481115247,110,.14],
            'world_center':[-31.049794689874844,114.65725210216719,40.14],
            'world_seam_center':[-19.119437101551,109.17750829892596,40.14],
            'dimensions':[34,14,80],'yaw':.13449522494792854,
            'projected_right_edge':tower_column_at_y520([-13.264688481115247,110]),
            'projected_seam':tower_column_at_y520([-19.119437101551,109.17750829892596]),
            'inferred':'depth and unseen extents; no footage texture or arbitrary floor stack'},
        'plate':{'status':'CANDIDATE_PENDING_NATIVE_QA','dimensions_unchanged_m':[.53,.115],
            'reference_final_corner_pixels_approximate':reference_plate606.tolist(),
            'candidate_frames':plate_records,'final_corner_residual_xy_pixels':plate_residual.tolist(),
            'max_final_corner_component_residual_pixels':float(np.max(np.abs(plate_residual))),
            'ground_plane_world_z':.14,'minimum_blank_back_world_z':.146,
            'ground_fit_method':'XY and yaw only at F606; plate remains horizontal, no elevation fit',
            'rebound_positions_596_598_600_preserved':True,
            'side_fix':'Rx300/290/340 replaces420/430/380 so printed face points toward camera',
            'remaining_uncertainty':'Approximate source corners and source camera/plate-aspect differences leave about11px corner residual.'},
        'pending':['Native F572/F598/F606 image QA','Actual-speed F568..586 and F590..610 motion/contact QA',
                   'Printed plate and source corner residual verification','Full final actor occlusion integration']}
    out=BASE/'qa'/'V01_S24_DOOR_TOWER_R05_DIAGNOSIS.json'
    out.write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps({'proof':str(out),'vertices_after':len(after),'faces_after':after_faces,
                      'F572_mirror':records['572']['mirror_native_bbox'],
                      'F606_skin':records['606']['painted_skin_native_bbox']}))

if __name__=='__main__':main()
