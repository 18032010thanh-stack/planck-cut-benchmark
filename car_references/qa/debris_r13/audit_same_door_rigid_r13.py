"""Read-only exact-asset S24 mirror/door feasibility; no optimizer or renderer.

The geometric exclusion relaxes the door to a sphere enclosing every selected
red vertex, and the observed mirror to a bounding cone.  Failure of this larger
feasible set excludes every rigid orientation of the exact selected door.
It does not identify the other red fragment, or prove the reference uses the
same mirror/door proportions.  Original images and annotated projections stay
outside the repository.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import struct

import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.distance import pdist
from scipy.spatial.transform import Rotation

from car_references.video01 import reaction_context_refinement as camera

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
ASSET_SHA = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
ORIGIN = np.array((2.1, 3.2, .14))
SOURCE_OBSERVATIONS = {
    'status': 'SOURCE_ONLY_MANUAL_WITNESSES_NOT_NATIVE_FIT',
    'frame': 573,
    'image_size': [1080, 1920],
    'mirror_shell_bbox_nominal_px': [400., 55., 496., 195.],
    'mirror_shell_width_px': {'value': 96., 'plus_minus': 12.},
    'mirror_shell_height_px': {'value': 140., 'plus_minus': 25.},
    'mirror_shell_clear_boundary_px': [[402,135],[405,172],[435,188],
                                        [466,190],[484,169],[493,143]],
    'clear_boundary_uncertainty_px': [6,10],
    'mirror_shell_hazy_upper_boundary_px': [[486,81],[454,58],[423,73]],
    'hazy_boundary_uncertainty_px': [12,18],
    'mirror_shell_is_not_neck': True,
    'neck_extends_to_about_y_px': 235,
    'mirror_centres_approx_px': {'572':[915,170], '573':[450,145]},
    'mirror_centre_uncertainty_px': 20,
    'upper_pale_red_trim_samples_px': [[307,91],[484,225],[646,274]],
    'upper_trim_uncertainty_px': 10,
    'upper_trim_is_not_a_measured_full_door_corner_pair': True,
    'lower_red_tip_px': [1015,1390],
    'tip_uncertainty_px': 8,
    'lower_red_edge_samples_px': [[1079,1448],[1008,1730],[990,1919]],
    'edge_uncertainty_px': 10,
    'reader': 'v01_spec_audit; exact source-only frame review before this bound',
    'limits': ['Haze makes the upper shell arc less certain than the sides.',
               'Image-right/bottom crop clips the lower red panel.',
               'No unique semantic identity for that lower red panel is assigned.'],
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_parts(path):
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != ASSET_SHA:
        raise RuntimeError('Exact licensed E46 asset SHA changed')
    length = struct.unpack_from('<I', data, 12)[0]
    doc = json.loads(data[20:20+length])
    at = 20 + length
    binary_length, kind = struct.unpack_from('<II', data, at)
    if kind != 0x004E4942:
        raise RuntimeError('Expected GLB binary chunk')
    raw = data[at+8:at+8+binary_length]
    dtypes = {5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
    widths = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}

    def accessor(index):
        a = doc['accessors'][index]; view = doc['bufferViews'][a['bufferView']]
        dtype = np.dtype(dtypes[a['componentType']]); width = widths[a['type']]
        return np.ndarray((a['count'],width), dtype=dtype, buffer=raw,
            offset=view.get('byteOffset',0)+a.get('byteOffset',0),
            strides=(view.get('byteStride',dtype.itemsize*width),dtype.itemsize)).copy()

    parts = []

    def visit(index, parent):
        node = doc['nodes'][index]
        if 'matrix' in node:
            matrix = np.array(node['matrix']).reshape(4,4).T
        else:
            matrix = np.eye(4)
            if 'rotation' in node:
                matrix[:3,:3] = Rotation.from_quat(node['rotation']).as_matrix()
            matrix[:3,:3] = matrix[:3,:3] @ np.diag(node.get('scale',(1,1,1)))
            matrix[:3,3] = node.get('translation',(0,0,0))
        world = parent @ matrix
        if 'mesh' in node:
            for primitive_index, primitive in enumerate(doc['meshes'][node['mesh']]['primitives']):
                if primitive.get('mode',4) != 4:
                    raise RuntimeError('Non-triangle source primitive')
                vertices = accessor(primitive['attributes']['POSITION']).astype(float)
                vertices = vertices @ world[:3,:3].T + world[:3,3]
                vertices = vertices[:,[0,2,1]] * (1,-1,1)
                faces = accessor(primitive['indices']).astype(int).reshape(-1,3)
                parts.append({'node':node['name'],'source_part':node.get('extras',{}).get('sourcePart',''),
                    'mesh':node['mesh'],'primitive':primitive_index,
                    'material':doc['materials'][primitive['material']]['name'],
                    'vertices':vertices,'faces':faces})
        for child in node.get('children',[]):
            visit(child,world)

    for node in doc['scenes'][doc.get('scene',0)]['nodes']:
        visit(node,np.eye(4))
    floor = -min(float(p['vertices'][:,2].min()) for p in parts)
    for p in parts:
        p['vertices'][:,2] += floor
    return parts, floor


def components(vertices, faces):
    parent = np.arange(len(vertices))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return int(i)

    for face in faces:
        for i in face[1:]:
            parent[find(int(i))] = find(int(face[0]))
    groups = {}
    for i in range(len(vertices)):
        groups.setdefault(find(i),[]).append(i)
    for component_id, ids in enumerate(groups.values()):
        ids = np.array(ids)
        face_ids = np.where(np.isin(faces[:,0],ids))[0]
        yield component_id, ids, face_ids


def exact_door(parts):
    selected = []; summaries = []; mirror = None
    for part in parts:
        vertices, faces = part['vertices'], part['faces']
        if part['material'] == 'Car_Paint_-_All_Colors':
            for component_id, ids, face_ids in components(vertices,faces):
                points = vertices[ids]; lo = points.min(0); hi = points.max(0)
                if not (lo[0]>.50 and lo[1]>-.87 and hi[1]<.65 and lo[2]>.25 and hi[2]<1.10):
                    continue
                is_mirror = (50<len(ids)<220 and lo[0]>.75 and lo[1]>-.65
                    and hi[1]<-.43 and lo[2]>.89 and hi[2]<1.04
                    and .15<hi[0]-lo[0]<.21)
                role = 'mirror_shell' if is_mirror else 'red_door_source'
                record = {'node':part['node'],'source_part':part['source_part'],
                    'source_mesh':part['mesh'],'component_id':component_id,'role':role,
                    'vertex_count':len(ids),'face_count':len(face_ids),
                    'bounds_car_local_m':[lo.tolist(),hi.tolist()],
                    'source_vertex_indices':ids.tolist(),'source_face_indices':face_ids.tolist()}
                summaries.append(record)
                selected.append({'vertices':vertices,'faces':faces[face_ids], 'role':role})
                if is_mirror:
                    if mirror is not None:
                        raise RuntimeError('More than one exact selected mirror shell')
                    mirror = points
        elif '/door-interior_' in part['source_part']:
            points = vertices[faces]; centre = points.mean(1)
            mask = (points[:,:,0].min(1)>.60)&(centre[:,1]>-.86)&(centre[:,1]<.52)&(centre[:,2]<.95)
            selected.append({'vertices':vertices,'faces':faces[mask], 'role':'inner_trim'})
    if mirror is None:
        raise RuntimeError('Exact mirror shell absent')
    return selected, summaries, mirror


def constants():
    path = ROOT/'car_references/video01/crash_debris.py'
    tree = ast.parse(path.read_text())
    values = {}
    for statement in tree.body:
        if isinstance(statement,ast.Assign):
            for target in statement.targets:
                if isinstance(target,ast.Name) and target.id in ('POSES','DOOR_ANIMATION_PIVOT'):
                    values[target.id] = ast.literal_eval(statement.value)
    return path, values


def pose_at(keys, frame):
    for a,b in zip(keys,keys[1:]):
        if a[0] <= frame <= b[0]:
            t = (frame-a[0])/(b[0]-a[0])
            return (np.array(a[1])*(1-t)+np.array(b[1])*t,
                    np.array(a[2])*(1-t)+np.array(b[2])*t)
    raise ValueError('Audit frame outside key interval')


def project(vertices, frame):
    return np.array([camera.project_native(p,frame) for p in vertices])


def cone_bound(box, pixel, radius, reach, focal, geometry_role='red_skin'):
    """Exact cone relaxation for targets right/below the complete mirror.

    Camera coordinates are right/up/forward. The hull contains a sphere of
    radius r at m. All mirror vertices in the observed rectangle imply that
    sphere lies inside the four camera halfspaces. The closest feasible sphere
    centre to a target ray right/below that rectangle is its lower-right
    feasible corner at depth z. Its squared ray distance is a quadratic in z.
    We minimize that quadratic analytically for z >= the cone erosion depth.
    No pose, orientation or scaling is solved or sampled.
    """
    x0,y0,x1,y1 = box
    if not (pixel[0] > x1 and pixel[1] > y1):
        raise ValueError('Analytic quadrant condition is not satisfied')
    u0,u1 = (x0-540)/focal,(x1-540)/focal
    v0,v1 = (960-y1)/focal,(960-y0)/focal
    z_min_x = radius*(math.sqrt(1+u0*u0)+math.sqrt(1+u1*u1))/(u1-u0)
    z_min_y = radius*(math.sqrt(1+v0*v0)+math.sqrt(1+v1*v1))/(v1-v0)
    z_min = max(z_min_x,z_min_y)
    a = np.array((u1,v0,1.))
    b = np.array((-radius*math.sqrt(1+u1*u1),radius*math.sqrt(1+v0*v0),0.))
    ray = np.array(((pixel[0]-540)/focal,(960-pixel[1])/focal,1.))
    ray /= np.linalg.norm(ray)
    a_perp = a-ray*(a@ray); b_perp = b-ray*(b@ray)
    z = max(z_min,float(-a_perp@b_perp/(a_perp@a_perp)))
    centre = a*z+b; ray_t = float(centre@ray)
    if ray_t <= 0:
        raise RuntimeError('Closest point fell behind the camera')
    delta = centre-ray*ray_t
    # These signs prove the chosen box corner minimizes the convex quadratic
    # in X/Y; no omitted interior corner can produce a smaller distance.
    if not (delta[0] <= 0 and delta[1] >= 0):
        raise RuntimeError('Analytic active-corner proof does not apply')
    distance = float(np.linalg.norm(delta))
    # Maximum relaxed sphere silhouette y at this target x, at the minimum
    # depth. This is only an envelope of the larger sphere set, not a mesh fit.
    centre0 = a*z_min+b
    u = (pixel[0]-540)/focal
    scale = float(centre0@centre0-reach*reach)
    linear = centre0[0]*u+centre0[2]
    roots = np.roots((scale-centre0[1]**2,-2*centre0[1]*linear,
                     scale*(1+u*u)-linear*linear))
    envelope = None
    if np.all(np.abs(roots.imag) < 1e-8):
        envelope = max(float(960-focal*v.real) for v in roots)
    return {'target_pixel_closest_in_uncertainty':list(pixel),
        'minimum_forward_depth_m':z_min,'minimizing_forward_depth_m':z,
        'minimum_distance_mirror_centre_to_target_ray_m':distance,
        'geometry_role':geometry_role,'maximum_exact_geometry_reach_m':reach,
        'incompatibility_margin_m':distance-reach,
        'excluded_for_every_rigid_orientation':bool(distance>reach),
        'closest_relaxed_centre_camera_m':centre.tolist(),
        'closest_centre_projection_px':[540+focal*centre[0]/centre[2],960-focal*centre[1]/centre[2]],
        'active_corner_derivative_signs_verified':True,
        'relaxed_sphere_max_y_at_target_x_px':envelope}


def annotate(source, destination, selections, pivot, position, angles, frame):
    from PIL import Image,ImageDraw
    image = Image.open(source).convert('RGB'); draw = ImageDraw.Draw(image)
    rotation = Rotation.from_euler('xyz',angles,degrees=True)
    colours = {'mirror_shell':(255,220,20),'red_door_source':(0,230,255),'inner_trim':(240,100,240)}
    for item in selections:
        used = np.unique(item['faces'])
        points = np.full((len(item['vertices']),3),np.nan)
        points[used] = project(rotation.apply(item['vertices'][used]-pivot)+ORIGIN+position,frame)
        for triangle in item['faces']:
            p = points[triangle,:2]
            draw.line([tuple(x) for x in p]+[tuple(p[0])],fill=colours[item['role']],width=1)
    if frame==573:
        for p in [[1015,1390],[1079,1448],[1008,1730],[990,1919]]:
            draw.ellipse((p[0]-6,p[1]-6,p[0]+6,p[1]+6),outline=(255,255,0),width=3)
        draw.rectangle((394,42.5,502,207.5),outline=(0,255,0),width=2)
    draw.rectangle((0,470,1080,510),fill=(20,20,20))
    draw.text((10,480),f'PURE MESH PROJECTION, NOT NATIVE RENDER | F{frame} current exact camera/door',fill='white')
    image.save(destination)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('asset',type=Path)
    parser.add_argument('--private-dir',type=Path)
    parser.add_argument('--source572',type=Path)
    parser.add_argument('--source573',type=Path)
    args = parser.parse_args()
    parts,floor = load_parts(args.asset)
    selections,selection_records,mirror = exact_door(parts)
    red = np.concatenate([s['vertices'][np.unique(s['faces'])] for s in selections if s['role']=='red_door_source'])
    all_vertices = np.concatenate([s['vertices'][np.unique(s['faces'])] for s in selections])
    centre = (mirror.min(0)+mirror.max(0))*.5
    hull = ConvexHull(mirror)
    signed_distances = -(hull.equations[:,:3]@centre+hull.equations[:,3])
    radius = float(signed_distances.min())
    if radius <= 0 or not np.allclose(np.linalg.norm(hull.equations[:,:3],axis=1),1):
        raise RuntimeError('Invalid inscribed-sphere certificate')
    distances = np.linalg.norm(red-centre,axis=1)
    reach = float(distances.max())
    all_distances = np.linalg.norm(all_vertices-centre,axis=1)
    all_reach = float(all_distances.max())
    source_path,values = constants(); pivot = np.array(values['DOOR_ANIMATION_PIVOT'])
    frame_records = []
    if args.private_dir:
        args.private_dir.mkdir(parents=True,exist_ok=True)
    for frame in (572,573,574):
        position,angles = pose_at(values['POSES']['door_panel'],frame)
        rotation = Rotation.from_euler('xyz',angles,degrees=True)
        record = {'frame':frame,'position_origin_relative_m':position.tolist(),
            'rotation_XYZ_degrees':angles.tolist(),'camera':camera.camera_pose(frame)}
        for name,vertices in [('all_selected_geometry',all_vertices),('red_skin',red),('mirror_shell',mirror)]:
            points = project(rotation.apply(vertices-pivot)+ORIGIN+position,frame)
            record[name] = {'projected_bbox_px':np.r_[points[:,:2].min(0),points[:,:2].max(0)].tolist(),
                           'forward_depth_range_m':[float(points[:,2].min()),float(points[:,2].max())]}
        frame_records.append(record)
        source = getattr(args,f'source{frame}',None)
        if source and args.private_dir:
            annotate(source,args.private_dir/f'PRIVATE_CURRENT_DOOR_MESH_F{frame}.png',
                     selections,pivot,position,angles,frame)
    focal = camera.camera_basis(573)['focal_pixels']
    cases = []
    for label,box in [('nominal',[400,55,496,195]),
                      ('reported_size_uncertainty',[394,42.5,502,207.5]),
                      ('twice_reported_size_uncertainty',[388,30,508,220]),
                      ('extra_broad_width136_height215',[380,20,516,235])]:
        cases.append({'label':label,'full_shell_box_px':box,
            'bounds':[cone_bound(box,p,radius,reach,focal) for p in
                      [(1007,1382),(1069,1438),(998,1720),(980,1909)]],
            'all_selected_geometry_bounds':[cone_bound(box,p,radius,all_reach,focal,
                geometry_role='all_selected_geometry_including_inner_trim') for p in
                      [(1007,1382),(1069,1438),(998,1720),(980,1909)]]})
    previous = json.loads((HERE/'DOOR_CURRENT_CAMERA_READONLY_CAUSE.json').read_text())
    parity = []
    for old in previous['poses_and_camera_comparison']:
        frame = old['frame']
        current = next((row for row in frame_records if row['frame']==frame),None)
        if current is None:
            continue
        error = float(np.abs(np.array(old['mirror']['current_bbox_px'])-
                             current['mirror_shell']['projected_bbox_px']).max())
        parity.append({'frame':frame,'max_abs_mirror_bbox_difference_px':error,
                       'within_existing_3decimal_rounding':bool(error<.00051)})
    if not parity or not all(row['within_existing_3decimal_rounding'] for row in parity):
        raise RuntimeError('Exact extraction/projection disagrees with existing independent audit')
    report = {
        'schema':'V01_S24_EXACT_RIGID_DOOR_MIRROR_CONE_READONLY_01',
        'status':'CONDITIONAL_EXACT_ASSET_SAME_DOOR_EXCLUDED_NO_FRAGMENT_IDENTITY_ASSIGNED',
        'optimizer_executed':False,'native_render_executed':False,'runtime_source_modified':False,
        'asset_sha256':ASSET_SHA,'camera_sha256':sha(Path(camera.__file__)),
        'crash_debris_sha256':sha(source_path),'audit_source_sha256':sha(__file__),
        'source_images':{str(f):{'sha256':sha(p),'zero_based_timestamp_s':f/24.}
                         for f,p in [(572,args.source572),(573,args.source573)] if p},
        'observations':SOURCE_OBSERVATIONS,'exact_selection':selection_records,
        'floor_correction_m':floor,'animation_pivot_car_local_m':pivot.tolist(),
        'mirror_hull_certificate':{'centre_car_local_m':centre.tolist(),
            'radius_m':radius,'hull_plane_count':len(hull.equations),
            'all_normalized_planes_clear_sphere':bool(np.all(signed_distances>=radius-1e-12)),
            'hull_equations':hull.equations.tolist(),'mirror_max_pair_distance_m':float(pdist(mirror).max())},
        'red_mesh_reach_certificate':{'radius_about_same_centre_m':reach,
            'farthest_vertex_car_local_m':red[int(distances.argmax())].tolist(),
            'red_mesh_bounds_car_local_m':[red.min(0).tolist(),red.max(0).tolist()],
            'all_selected_geometry_radius_m':all_reach,
            'all_selected_geometry_farthest_vertex_car_local_m':all_vertices[int(all_distances.argmax())].tolist()},
        'independent_previous_projection_parity':parity,
        'current_exact_pose_projections':frame_records,'orientation_independent_relaxation':cases,
        'occlusion_and_orientation':[
            'The housing is above the title and actor; neither crops the observed shell side boundaries.',
            'Haze is explicitly represented by expanded shell bounds; an unbounded unseen shell extent is not ruled out.',
            'Lower-right tip and long edge are outside the actor silhouette; crop hides their continuation, not the measured exposed samples.',
            'The proof permits every rigid orientation, all positive translations and perspective foreshortening.',
            'The enclosing red sphere is larger than the exact mesh; edge-direction constraints can only remove possibilities.',
            'Thus actor/title occlusion cannot repair the physical failure to reach the observed exposed points.',
            'Upper trim samples are used as visual evidence only, not falsely assigned to mesh corners.',
            'Current exact triangles are projected for review; their 2D bbox is not the exclusion proof.'],
        'limits':[
            'Conditional on the selected licensed mirror/door relative proportions and visibility bounds.',
            'Does not prove the lower fragment is a hood, a second door, or any particular separate asset.',
            'Does not establish early door identity through the later actor occlusion.',
            'No door pose, source asset, current S24 camera or Q frozen file was changed.',
            'No physical trajectory or native appearance pass is claimed.'],
    }
    output = HERE/'SAME_DOOR_RIGID_FEASIBILITY_R13.json'
    output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'report':str(output),'sha256':sha(output),
        'sphere_radius_m':radius,'red_reach_m':reach,
        'current573':frame_records[1],
        'reported_uncertainty_bounds':cases[1]['bounds']},indent=2))


if __name__ == '__main__':
    main()
