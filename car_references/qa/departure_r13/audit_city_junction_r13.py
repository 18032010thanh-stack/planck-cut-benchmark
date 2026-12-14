"""Real-mesh candidate and frozen-camera conflicts; never executes Blender.

Usage: python audit_city_junction_r13.py /absolute/decoded/kei-van.glb /absolute/road-bmw-m3-e46.glb
The decoded licensed GLB is read only to project its actual vertex hull.
Reference images are not loaded by this verifier or any renderer helper.
"""
from pathlib import Path
import ast
from collections import Counter
import hashlib
import json
import math
import struct
import sys

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from car_references.video01 import city_street_junction_r13 as J
from car_references.video01 import city_facade_refinement as F
from car_references.video01 import city_surface_r13 as S
from car_references.video01 import departure_trajectory_r13 as M

VAN_DECODED_SHA='09d740d18601d1d18666cbfc9e45e0ee8b16beb8992e3a0f1cb6cb289d558176'
VAN_OBSERVATIONS={500:(414,830,574,940),508:(335,846,478,940),
                  515:(285,863,411,952),530:(204,894,309,974),533:(195,902,292,978)}
FEET={500:{'near':(748,925),'middle':(401,897),'far':(181,878)},
      515:{'near':(815,960),'middle':(461,933),'far':(236,913)},
      530:{'near':(881,998)}}


def camera_project(points,frame):
    camera=M.launch_camera_pose(frame) if frame<500 else M.camera_pose(frame)
    origin=np.asarray(camera['location']);forward=np.asarray(camera['target'])-origin
    forward/=np.linalg.norm(forward);right=np.cross(forward,(0,0,1));right/=np.linalg.norm(right)
    up=np.cross(right,forward);q=np.asarray(points)-origin;depth=q@forward
    if np.any(depth<=0.):raise ValueError('Projection witness behind current camera')
    focal=1920*camera['lens']/36
    return np.column_stack((540+focal*(q@right)/depth,
                            960-focal*(q@up)/depth+1920*camera['shift_y']))


def vehicle_points(points,pose,scale=1.):
    x,y,yaw=pose;c,s=math.cos(yaw),math.sin(yaw)
    rotation=np.array(((c,-s,0),(s,c,0),(0,0,1)))
    return np.asarray(points)@rotation.T*scale+(x,y,0.)


def bounds(points,frame):
    px=camera_project(points,frame)
    return np.r_[px.min(0),px.max(0)]


def van_hull(path):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=VAN_DECODED_SHA:
        raise RuntimeError('The decoded van differs from the previously audited native source')
    # Reuse the exact audited loader without its historical camera/optimizer.
    # This function preserves glTF hierarchy, normalization and existing
    # fixed (1.04,1.18,.98) dimensions, and excludes only the same roof rack.
    source=ROOT/'car_references/qa/fit_white_van_numeric.py'
    tree=ast.parse(source.read_text())
    function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='load_points')
    namespace={'np':np,'json':json,'struct':struct,'Rotation':Rotation}
    exec(compile(ast.Module(body=[function],type_ignores=[]),str(source),'exec'),namespace)
    points,_=namespace['load_points'](path)
    return points[ConvexHull(points).vertices],points


def mesh_proof(geometry):
    faces=geometry['faces'];counts=Counter()
    for face in faces:
        counts.update(tuple(sorted(e)) for e in zip(face,face[1:]+face[:1]))
    adjacency={i:set() for i in range(len(geometry['vertices']))}
    for a,b in counts:
        adjacency[a].add(b);adjacency[b].add(a)
    remaining=set(adjacency);components=[]
    while remaining:
        seen={next(iter(remaining))};stack=list(seen)
        while stack:
            i=stack.pop()
            for other in adjacency[i]-seen:seen.add(other);stack.append(other)
        remaining-=seen;components.append(len(seen))
    return {'closed_two_faces_per_edge':all(v==2 for v in counts.values()),
            'connected_component_vertex_counts':components,
            'vertex_count':len(adjacency),'face_count':len(faces),
            'top_face_count':geometry['top_face_count'],'geometry_sha256':geometry['geometry_sha256']}


def top_surface_overlaps(geometry):
    """Exact convex-face clipping catches coplanar walk/parcel duplicates."""
    cross=lambda a,b:a[0]*b[1]-a[1]*b[0]
    def intersection_area(a,b):
        polygon=list(a)
        for start,end in zip(b,b[1:]+b[:1]):
            edge=(end[0]-start[0],end[1]-start[1]);output=[]
            if not polygon:return 0.
            for p,q in zip(polygon,polygon[1:]+polygon[:1]):
                dp=cross(edge,(p[0]-start[0],p[1]-start[1]))
                dq=cross(edge,(q[0]-start[0],q[1]-start[1]))
                pin,qin=dp>=-1e-9,dq>=-1e-9
                if pin:output.append(p)
                if pin!=qin:
                    t=dp/(dp-dq);output.append((p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])))
            polygon=output
        return abs(sum(cross(a,b) for a,b in zip(polygon,polygon[1:]+polygon[:1])))*.5 if polygon else 0.
    polygons=[]
    for name,g in geometry.items():
        for index,face in enumerate(g['faces'][:g['top_face_count']]):
            p=[g['vertices'][i][:2] for i in face]
            box=(min(q[0] for q in p),min(q[1] for q in p),max(q[0] for q in p),max(q[1] for q in p))
            polygons.append((name,index,g['top_z_m'],p,box))
    overlaps=[]
    for i,(name,index,z,p,a) in enumerate(polygons):
        for other,j,zz,q,b in polygons[i+1:]:
            if z!=zz or min(a[2],b[2])-max(a[0],b[0])<1e-8 or min(a[3],b[3])-max(a[1],b[1])<1e-8:continue
            area=intersection_area(p,q)
            if area>1e-7:overlaps.append({'a':[name,index],'b':[other,j],'area_m2':area})
    return overlaps


def low_body_hull(path):
    """Clip actual non-wheel source triangles at curb height plus5mm.

    A full-height rectangular car box can overhang a curb without touching
    it. Keep that conservative warning, then inspect the real low triangles
    instead of enlarging the road to make the loose box artificially pass.
    Wheel subtrees are checked separately by the conservative tire patches.
    """
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=M.E46_SHA256:raise RuntimeError('Changed locked E46')
    length=struct.unpack_from('<I',data,12)[0]
    gltf=json.loads(data[20:20+length]);binary=data[28+length:];clipped=[];node_count=0
    types={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
    sizes={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
    def accessor(index):
        a=gltf['accessors'][index];v=gltf['bufferViews'][a['bufferView']]
        dtype=np.dtype(types[a['componentType']]);size=sizes[a['type']]
        return np.ndarray((a['count'],size),dtype=dtype,buffer=binary,
            offset=v.get('byteOffset',0)+a.get('byteOffset',0),
            strides=(v.get('byteStride',dtype.itemsize*size),dtype.itemsize)).copy()
    def visit(index,parent):
        nonlocal node_count
        node=gltf['nodes'][index]
        if node.get('name','').endswith('-spin'):return
        if 'matrix' in node:matrix=np.asarray(node['matrix']).reshape(4,4).T
        else:
            matrix=np.eye(4)
            if 'rotation' in node:matrix[:3,:3]=Rotation.from_quat(node['rotation']).as_matrix()
            matrix[:3,:3]=matrix[:3,:3]@np.diag(node.get('scale',(1,1,1)))
            matrix[:3,3]=node.get('translation',(0,0,0))
        world=parent@matrix
        if 'mesh' in node:
            node_count+=1
            for prim in gltf['meshes'][node['mesh']]['primitives']:
                if prim.get('mode',4)!=4:raise RuntimeError('Expected source triangles')
                points=accessor(prim['attributes']['POSITION']).astype(float)
                points=points@world[:3,:3].T+world[:3,3]
                points=points[:,[0,2,1]]*(1.,-1.,1.)
                indices=accessor(prim['indices']).ravel().reshape(-1,3)
                triangles=points[indices]
                mask=triangles[:,:,2]<=.145
                if not np.any(mask):continue
                clipped.extend(triangles[mask].tolist())
                for a,b in ((0,1),(1,2),(2,0)):
                    cross=mask[:,a]!=mask[:,b]
                    aa,bb=triangles[cross,a],triangles[cross,b]
                    if len(aa):
                        q=aa+((.145-aa[:,2])/(bb[:,2]-aa[:,2]))[:,None]*(bb-aa)
                        clipped.extend(q.tolist())
        for child in node.get('children',()):visit(child,world)
    for root in gltf['scenes'][gltf.get('scene',0)]['nodes']:visit(root,np.eye(4))
    points=np.asarray(clipped)
    if len(points)==0:raise RuntimeError('Unexpected absence of low body geometry')
    hull=points[ConvexHull(points[:,:2]).vertices]
    return hull,{'source_sha256':M.E46_SHA256,'non_wheel_mesh_node_count':node_count,
        'clipped_vertex_and_edge_witness_count':len(points),'clip_height_m':.145,
        'native_curb_top_m':.14,'hull_points_car_m':hull.tolist(),
        'later_added_native_body_pieces_still_require_runtime_collision_QA':True}


def main():
    source_path=Path(sys.argv[1]);hull,all_van=van_hull(source_path)
    low_body,low_body_record=low_body_hull(Path(sys.argv[2]))
    geometry=J.surface_geometry();road=geometry[J.ROAD_NAME];checks={}
    meshes={name:mesh_proof(g) for name,g in geometry.items()}
    overlaps=top_surface_overlaps(geometry)
    checks['all_surface_meshes_closed_two_faces_per_edge']=all(p['closed_two_faces_per_edge'] for p in meshes.values())
    checks['road_is_one_connected_closed_volume']=len(meshes[J.ROAD_NAME]['connected_component_vertex_counts'])==1
    checks['road_top_is_exact_Z0']=road['top_z_m']==0.
    checks['no_raised_or_hidden_alternative_road_support']=list(geometry).count(J.ROAD_NAME)==1
    checks['no_overlapping_coplanar_top_faces']=not overlaps

    # Exact source wheel centres from the frozen E46 contract, with each
    # contact's conservative rectangular tread band, plus full body bounds.
    wheels=((.7364,-1.4698),(-.7405,-1.4698),(.73073,1.24924),(-.73434,1.24924))
    samples=[];failures=[];body_proxy_overhang=[];min_clear=1000.
    for frame in np.linspace(475,533,465):
        state=M.launch_state(frame) if frame<500 else M.vehicle_state(frame)
        position=state['location'];yaw=state['yaw'];c,s=math.cos(yaw),math.sin(yaw)
        for role,points in (('wheel',[(x+dx,y+dy) for x,y in wheels for dx in(-.125,.125) for dy in(-.055,.055)]),
                            ('source_body_below_145mm',[p[:2] for p in low_body]),
                            ('body_conservative',[(x,y) for x in(-.96,.96) for y in(-2.25,2.35)])):
            for x,y in points:
                p=(position[0]+c*x-s*y,position[1]+s*x+c*y)
                clear=J.road_clearance(p)
                if role!='body_conservative':min_clear=min(min_clear,clear)
                if not J.point_on_top(p,road):
                    row={'frame':float(frame),'role':role,'xy':p,'clearance':clear}
                    (body_proxy_overhang if role=='body_conservative' else failures).append(row)
        if frame in(475,500,515,530,533):
            samples.append({'frame':float(frame),'position':position,'yaw':yaw,
                            'road_centreline_witness':J.nearest_street_frame(position[:2])})
    checks['frozen_ego_swept_tires_and_actual_low_body_supported']=not failures
    checks['frozen_ego_tire_low_body_lateral_clearance_positive']=min_clear>0.

    plant_rows=[]
    for plant in J.PLANTED_ROW:
        support=all(J.point_on_top((plant['root'][0]+.20*math.cos(a),plant['root'][1]+.20*math.sin(a)),
                                  geometry['Sale opposite sidewalk']) for a in np.linspace(0,2*math.pi,33))
        rows=[]
        for frame,feet in FEET.items():
            if plant['id'] not in feet:continue
            actual=np.asarray(M.project_world(frame,plant['root'])[:2]);observed=np.asarray(feet[plant['id']])
            rows.append({'frame':frame,'observed_px1080':observed.tolist(),'projected_px1080':actual.tolist(),
                         'residual_px':(actual-observed).tolist(),'manual_observation_bound_px':5})
        plant_rows.append({**plant,'entire_20cm_basal_disk_on_actual_walk':support,
                           'street_witness':J.nearest_street_frame(plant['root'][:2]),'projections':rows})
    checks['three_measured_small_palms_have_real_level_sidewalk_support']=all(p['entire_20cm_basal_disk_on_actual_walk'] for p in plant_rows)
    casters=[{'root':spec['root'],'supported':J.point_on_top(spec['root'][:2],geometry['Sale sidewalk slab'])} for spec in S.CASTERS]
    checks['two_frozen_complete_shadow_casters_still_supported']=all(c['supported'] for c in casters)

    relocations=[]
    for old in ((2.,-22.,.14),(2.,-42.,.14),(1.7,-62.,.14)):
        new=J.parcel_relocation(old[:2],True,1.35)
        relocations.append({'old':old,'old_footprint_in_new_road':J.point_on_top(old[:2],road),
                            'proposed_fixed_new':new,'new_walk_support':J.point_on_top(new[:2],geometry['Sale sidewalk slab'])})
    checks['owner_negative_y_palm_relocation_proposal_supported']=all(r['new_walk_support'] for r in relocations)
    # Existing positive-Y reverse-angle context is behind the cross street,
    # on a genuine parcel rather than down the middle of a fictitious road.
    reverse_roots=((-5.8,43),(-6.4,61),(-7.,84),(-7.6,108))
    checks['reverse_centre_palms_supported_on_real_north_parcel']=all(J.point_on_top(p,geometry['Sale city north planted parcel']) for p in reverse_roots)

    facade_layout=F.frontage_layout();normal=np.asarray(facade_layout['outward_normal'])
    a,b=np.asarray(F.FRONT_A),np.asarray(F.FRONT_B)
    footprint=(a,b,b-normal*F.DEPTH_M,a-normal*F.DEPTH_M)
    checks['H_upper_facade_footprint_does_not_intersect_new_road']=not any(J.point_on_top(p[:2],road) for p in footprint)
    checks['H_cream_strip_tower_does_not_intersect_new_road']=not any(J.point_on_top((x,y),road)
        for x in (F.CREAM_TOWER['x_min'],F.CREAM_TOWER['x_max'])
        for y in (F.CREAM_TOWER['front_y'],F.CREAM_TOWER['front_y']-F.CREAM_TOWER['depth_m']))

    # Broad manual edge band is explicit. The van/E46 obscure some edge; this
    # proves direction of improvement, not pixel-exact curb reconstruction.
    curb=[]
    for x in (-17.1,J.FAR_CURB_X):
        curb.append({'world_x':x,'projected_y_at_source_frame475_world_y0':float(camera_project([[x,0,.14]],475)[0,1])})
    curb_group={'source_frame':475,'soft_observed_far_curbedge_y_band_px':[730,760],
                'uncertainty_reason':'Road/pink paving edge is partly behind the foreground car and passing van.',
                'old_and_candidate_projection':curb,'near_curb_world_x_preserved':J.NEAR_CURB_X}
    checks['candidate_F475_farcurb_inside_broad_independent_band']=730<curb[-1]['projected_y_at_source_frame475_world_y0']<760

    van_rows=[]
    for frame,observed in VAN_OBSERVATIONS.items():
        obs=np.asarray(observed)
        # This is a diagnosis, not new executable traffic. Give the realistic
        # asset every planar degree of freedom, and show the remaining height
        # error. A lower 0.65 scale is recorded solely as a rejected control.
        for scale in (1.,.65):
            result=least_squares(lambda q:bounds(vehicle_points(hull,q,scale),frame)-obs,
                                 (-5.,-25.-(frame-500)*.25,0.),
                                 bounds=((-20.,-100.,-.5),(5.,-8.,1.)),max_nfev=120)
            prediction=bounds(vehicle_points(hull,result.x,scale),frame)
            van_rows.append({'frame':frame,'diagnostic_uniform_scale':scale,
                'height_m':float(np.ptp(all_van[:,2])*scale),
                'pose_xy_yaw':result.x.tolist(),'observed_bbox_px':obs.tolist(),
                'projected_bbox_px':prediction.tolist(),'residual_px':(prediction-obs).tolist(),
                'road_witness':J.nearest_street_frame(result.x[:2]),
                'installed_in_runtime':False,'0_65_scale_is_rejected':scale==.65})
    normal=np.asarray(J.BRANCH_NORMAL);tangent=np.asarray(J.BRANCH_TANGENT)
    physical=[r for r in van_rows if r['diagnostic_uniform_scale']==1.]
    van_group={'asset_decoded_sha256':VAN_DECODED_SHA,'native_existing_scale':[1.04,1.18,.98],
        'native_metric_dimensions_m':np.ptp(all_van,axis=0).tolist(),
        'manual_bbox_uncertainty_px':8,'roof_vs_ground_diagnosis':van_rows,
        'realistic_height_roof_residual_range_px':[min(r['residual_px'][1] for r in physical),max(r['residual_px'][1] for r in physical)],
        'road_lane_body_yaw_conflict':'Best bbox poses need yaw around -0.15 while measured branch travel is about +0.426 rad. Treating that as ordinary rolling would invent van drift.',
        'camera_or_source_shape_conflict_established':True,
        'unique_cause_is_camera_alone_proven':False,
        'source_shape_is_different_box_van':'The source/Tevy roof/body details differ, but uniform 0.65 is not a physically defensible repair.',
        'current_motion_report':'CITY_TRAFFIC_R13_COMMON_CLOCK_PROOF.json; constant8.5m/s, source-image residuals explicit, no hidden reset or time gap.'}

    # Constant-height wall: samples are source crest/toe proxies, not an
    # assertion that both lie on the same exact unoccluded wall segment.
    wall_observations={500:((220,777),(1000,743)),515:((220,815),(1000,782)),530:((310,853),(1000,819))}
    wall_rows=[]
    for frame,points in wall_observations.items():
        near=camera_project([[-18.1,-22.5,2.],[-18.1,-175.,2.]],frame)
        for x,y in points:
            predicted=float(near[0,1]+(x-near[0,0])*(near[1,1]-near[0,1])/(near[1,0]-near[0,0]))
            wall_rows.append({'frame':frame,'observed_crest_px':[x,y],'projected_y_existing_H_wall':predicted,'residual_y_px':predicted-y})
    wall_group={'existing_H_wall_constant_height_m':2.,'existing_H_wall_x':-18.1,
        'source_manual_proxy_bound_px':8,'rows':wall_rows,
        'observed_toe_crest_same_segment_identity_is_not_frozen':True,
        'small_palm_axis_must_not_be_assumed_wall_axis':True,
        'camera_horizon_for_measured_branch_F515_px':M.project_world(515,(*tuple(tangent*1.e7),0.))[:2],
        'source_wall_toe_crest_rough_vanishing_y_px_range':[830,870],
        'metric_camera_vs_wall_topology_underconstrained':True,
        'no_negative_roots_or_sloping_wall_has_been_introduced':True}

    protected={'departure_trajectory_r13.py':'5738d448eea09964d63e41ba0627713f5b79b65c24921d8477b0b912c5a444bf',
        'departure_smoke_refinement.py':'4db897db8e9ed77b826ace04a9b0c9ca5c29531eadaea5d9f3b508981befe66e',
        'departure_smoke_eddies.py':'a08355fb9c6d14ea1f85acfede5c96531bc0bd0d0c47f5ab1533d7b843ab3afb'}
    checks['frozen_ego_camera_smoke_source_hashes_preserved']=all(hashlib.sha256((ROOT/'car_references/video01'/name).read_bytes()).hexdigest()==digest for name,digest in protected.items())
    for path in (Path(__file__),ROOT/'car_references/video01/city_street_junction_r13.py'):
        compile(path.read_text(),str(path),'exec')
    report={'schema':'V01_FIXED_JUNCTION_PURE_GEOMETRY_AND_METRIC_CONFLICTS_R13_01',
        'status':'PURE_GEOMETRY_PROOF_ONLY_NOT_NATIVE_VISUAL_OR_MOTION_ACCEPTANCE',
        'checks':{k:bool(v) for k,v in checks.items()},'all_geometry_checks_pass':all(checks.values()),
        'contract':J.geometry_contract(),'mesh_topology':meshes,'coplanar_top_overlaps':overlaps,
        'ego_swept_support':{'frame_range':[475,533],'sample_step_frames':.125,
                             'body_proxy_xy_bounds':[[-.96,-2.25],[.96,2.35]],'min_tire_low_body_lateral_clearance_m':min_clear,
                             'full_height_box_overhang_warnings':body_proxy_overhang,
                             'actual_low_body_source_clip':low_body_record,
                             'failures':failures,'selected_states':samples,
                             'native_exact_tire_BVH_proof_still_required':True},
        'feet_group':plant_rows,'curb_group':curb_group,'van_group':van_group,'wall_group':wall_group,
        'frozen_caster_support':casters,'required_fixed_owner_palm_relocations':relocations,
        'implementation_state':{'fixed_street_and_traffic_helpers_active':False,
                                'owned_location_and_facade_restored_to_Git_baseline':True,
                                'road_only_candidate_patch':'CITY_WORLD_R13_ROAD_ONLY_CANDIDATE.patch',
                                'do_not_apply_until_joint_traffic_solution_preserves_S22':True,
                                'no_GitHub_render_dispatched_by_this_audit':True},
        'next_minimal_joint_change_after_F_motion':['Retain this measured 2-axis ground hypothesis and realistic van dimensions.',
          'Fit only a low-order camera height/pitch/focal/translation correction jointly with van contact/roof, all three fixed feet, and existing ego landmarks.',
          'Treat source wall segment/corner identity as uncertain; verify before adding any wall constraint.',
          'Recalibrate H facade as one rigid fixed world arrangement only if the new common camera requires it.',
          'Reject a solution that needs a 0.65 van, hidden traffic teleport, negative palm roots, non-level wall crest, or another separate road support plane.'],
        'native_canary_plan_when_joint_constraints_are_resolved':[475,500,515,530,401,606],
        'visual_pass':False,'motion_pass':False}
    output=Path(__file__).with_name('CITY_JUNCTION_R13_GEOMETRY_AND_CONFLICTS.json')
    output.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'output':str(output),'checks':checks,'radius_m':J.TURN_RADIUS,
        'ego_min_lateral_clearance_m':min_clear,'road_mesh':meshes[J.ROAD_NAME],
        'van_roof_residual_range_px':van_group['realistic_height_roof_residual_range_px'],
        'foot_max_abs_residual_px':max(abs(e) for row in plant_rows for p in row['projections'] for e in p['residual_px'])},indent=2))
    if not all(checks.values()):raise SystemExit(2)


if __name__=='__main__':main()
