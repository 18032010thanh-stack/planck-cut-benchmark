"""One fixed S08 bank placement, using existing licensed palm geometry.

No Blender or scene rendering. F166 crown anchors are authoring observations,
not independent validation. F156/F181 projections expose remaining parallax.
"""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import math
import struct
import sys
import numpy as np
from scipy.spatial import ConvexHull

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from car_references.video01 import location_sunset_context as WORLD
from car_references.video01 import sunset_camera_r13 as CAMERA

ASSET_SHA = '28175de1f330404e3c1875267f4685839d467badb1ae859f569a5a89947638df'
OLD = [(-100.,250.,8.),(-116.,270.,9.),(-135.,295.,10.),(-151.,320.,9.),
       (-90.,330.,8.),(-70.,345.,8.),(-53.,370.,9.),(-30.,400.,10.)]
# Representative visible crown groups, not uniquely recovered tree identities.
ANCHORS = [(29.,898.), (97.,888.), (130.,883.), (191.,874.),
           (245.,879.), (284.,862.), (329.,868.), (348.,868.)]
ANCHOR_FOR_OLD_ROOT = [0,3,7,4,1,2,6,5]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def geometry(path):
    raw = path.read_bytes(); assert hashlib.sha256(raw).hexdigest() == ASSET_SHA
    count, _ = struct.unpack_from('<II', raw, 12)
    doc = json.loads(raw[20:20+count]); offset = 20+count
    count, kind = struct.unpack_from('<II', raw, offset); assert kind == 0x004e4942
    binary = memoryview(raw)[offset+8:offset+8+count]
    def accessor(index):
        a = doc['accessors'][index]; view = doc['bufferViews'][a['bufferView']]
        dtype = np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']])
        width = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        return np.ndarray((a['count'], width), dtype=dtype, buffer=binary,
            offset=view.get('byteOffset',0)+a.get('byteOffset',0),
            strides=(view.get('byteStride',dtype.itemsize*width), dtype.itemsize)).copy()
    result = {}
    for variety in ('PCO','PRY'):
        parts = {}
        for node in doc['nodes']:
            if not node['name'].startswith(variety):
                continue
            assert not any(key in node for key in ('translation','rotation','scale','matrix','children'))
            mesh = doc['meshes'][node['mesh']]
            p = np.concatenate([accessor(pr['attributes']['POSITION']) for pr in mesh['primitives']]).astype(float)
            # glTF Y-up to the exact Blender import's Z-up world axes.
            p = p[:,[0,2,1]]; p[:,1] *= -1.
            parts[node['name']] = p
        all_points = np.concatenate(list(parts.values())); low, high = all_points.min(0), all_points.max(0)
        pivot = np.r_[(low[:2]+high[:2])/2.,low[2]]
        result[variety] = {'height': float(high[2]-low[2]),
            'parts': {name: (p-pivot) for name,p in parts.items()},
            'source_bounds': [low.tolist(),high.tolist()]}
    return result


def project(points, frame):
    location, fw, right, up = map(np.array, CAMERA.camera_basis(frame))
    rel = points-location; depth = rel@fw
    assert np.all(depth > 0.)
    focal = 1920.*CAMERA.LENS_MM/36.
    return np.c_[540.+focal*(rel@right)/depth,960.-focal*(rel@up)/depth]


def separation(a,b):
    """Minimum distance between two nonintersecting convex2D polygons."""
    separating = False
    for polygon in (a,b):
        edges = np.roll(polygon,-1,axis=0)-polygon
        for edge in edges:
            axis = np.array([-edge[1],edge[0]])/np.linalg.norm(edge)
            pa,pb=a@axis,b@axis
            if pa.max()<pb.min() or pb.max()<pa.min():separating=True
    if not separating:return 0.
    def point_edge(p,q):
        edge=np.roll(q,-1,axis=0)-q
        t=np.clip(np.sum((p[:,None,:]-q[None,:,:])*edge[None,:,:],axis=2)/np.sum(edge*edge,axis=1),0.,1.)
        hit=q[None,:,:]+t[:,:,None]*edge[None,:,:]
        return float(np.linalg.norm(p[:,None,:]-hit,axis=2).min())
    return min(point_edge(a,b),point_edge(b,a))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--asset',type=Path,required=True)
    parser.add_argument('--workspace',type=Path,required=True);args=parser.parse_args()
    geo=geometry(args.asset)
    physics_path=args.workspace/'evidence/r13k/car-receipts-49236129621-1-v01-002-000181-000181/paint_components/F000181/production_scene_fingerprint_payload.json'
    physics=json.loads(physics_path.read_text())
    root=next(o for o in physics['objects'] if o['name']=='V01 S08 fixed boulevard context')
    inverse=np.linalg.inv(np.array(root['matrix']))
    old_palms=[o for o in physics['objects'] if o['name'].startswith('V01 palm ') and o['type']=='EMPTY']
    facade=[]
    for name,left,right,height,base,depth,style,columns,rows in WORLD.FACADE_SPECS:
        if not name.startswith('left'):continue
        front=WORLD._front(left,right,height,base,depth,CAMERA)
        points=np.array([WORLD._point(front,x,base,y) for x,y in ((0,0),(front['width'],0),(front['width'],depth),(0,depth))])
        facade.append({'name':name,'footprint':points[:,:2]})
    trees=[];all_geometry=[];trunk_hulls=[];trunk_feet=[]
    for index,(x,y,height) in enumerate(OLD):
        variety='PCO' if index%2==0 else 'PRY';yaw=.41*index
        scale=height/geo[variety]['height'];c,s=math.cos(yaw),math.sin(yaw)
        rotation=np.array([[c,-s,0],[s,c,0],[0,0,1]])
        parts={name:p@rotation.T*scale for name,p in geo[variety]['parts'].items()}
        foliage=parts[variety+'_Foliage'];tip=foliage[int(np.argmax(foliage[:,2]))]
        anchor=ANCHORS[ANCHOR_FOR_OLD_ROOT[index]]
        target=np.array(CAMERA.pixel_at_height(anchor,-2.5+tip[2]))
        location=target-tip;location[2]=-2.5
        points=np.concatenate(list(parts.values()))+location
        old_location=np.array([x,y,-2.5]);expected_world=np.array(CAMERA.road_to_world(old_location))
        matches=[o for o in old_palms if np.linalg.norm(np.array(o['matrix'])[:3,3]-expected_world)<5e-5]
        assert len(matches)==1 and matches[0]['name'].startswith('V01 palm '+variety)
        native_scale=np.linalg.norm(np.array(matches[0]['matrix'])[:3,:3],axis=0)
        assert np.max(np.abs(native_scale-scale))<2e-7
        hull=points[ConvexHull(points[:,:2]).vertices,:2]
        distances={f['name']:separation(hull,f['footprint']) for f in facade}
        # Full asset's horizontal footprint, including alpha-card corners,
        # stays out of every tall facade; no need to clip leaves artificially.
        assert min(distances.values())>.5
        projections={}
        for frame in (156,166,181):
            world_points=np.array([CAMERA.road_to_world(p) for p in points])
            screen=project(world_points,frame)
            world_foliage=np.array([CAMERA.road_to_world(p+location) for p in foliage])
            canopy=project(world_foliage,frame)
            projections[str(frame)]={'all_geometry_bbox':np.r_[screen.min(0),screen.max(0)].tolist(),
                'foliage_bbox':np.r_[canopy.min(0),canopy.max(0)].tolist(),
                'anchor_proxy_pixel':project(np.array([CAMERA.road_to_world(location+tip)]),frame)[0].tolist()}
        trunk=parts[variety+'_Trunk']+location
        foot=trunk[trunk[:,2]<trunk[:,2].min()+.03]
        trunk_hulls.append(trunk[ConvexHull(trunk[:,:2]).vertices,:2])
        trunk_feet.append(foot[:,:2])
        record={'old_index':index,'variety':variety,'old_local_location':old_location.tolist(),
            'new_local_location':location.tolist(),'height_m_unchanged':height,'yaw_rad_unchanged':yaw,
            'uniform_scale_unchanged':scale,'source_native_root_name':matches[0]['name'],
            'source_anchor_index':ANCHOR_FOR_OLD_ROOT[index], 'source_F166_crown_anchor_xy':list(anchor),
            'source_anchor_uncertainty_px':10.,'source_tip_is_extent_proxy_not_vertex_identity':True,
            'actual_trunk_base_centroid_xy':foot[:,:2].mean(0).tolist(),
            'actual_trunk_bottom_z_m':float(trunk[:,2].min()),
            'maxZ_foliage_tip_local_after_yaw_scale':tip.tolist(),
            'whole_asset_footprint_facade_clearance_m':distances,'projections':projections}
        trees.append(record);all_geometry.append(points)
    roots=np.array([t['new_local_location'] for t in trees])
    pair=np.linalg.norm(roots[:,None,:2]-roots[None,:,:2],axis=2)+np.eye(8)*1e9
    assert pair.min()>1.
    trunk_separation=min(separation(a,b)for i,a in enumerate(trunk_hulls)for j,b in enumerate(trunk_hulls)if j>i)
    assert trunk_separation>1.
    # Connect all present facade/palm foundations to the existing bank. The
    # old rectangle was stranded atY250..610 after F camera recalibration.
    old_bank=np.array([[-232.,250.],[-42.,250.],[-42.,610.],[-232.,610.]])
    support=[old_bank]
    for facade_record in facade:
        for point in facade_record['footprint']:
            support.append(point+np.array([[-1,-1],[1,-1],[1,1],[-1,1]]))
    for p in roots[:,:2]:support.append(p+np.array([[-7,-7],[7,-7],[7,7],[-7,7]]))
    support=np.concatenate(support);hull=ConvexHull(support);outline=support[hull.vertices]
    foundation_points=np.concatenate([*trunk_feet,*[f['footprint']for f in facade]])
    foundation_margin=-(foundation_points@hull.equations[:,:2].T+hull.equations[:,2]).max()
    assert foundation_margin>.9
    assert outline[:,0].max()<=-42. and outline[:,1].min()>40.
    top,bottom=-2.5,-3.35;n=len(outline)
    vertices=np.r_[np.c_[outline,np.full(n,bottom)],np.c_[outline,np.full(n,top)]]
    faces=[list(range(n-1,-1,-1)),list(range(n,2*n))]+[[i,(i+1)%n,(i+1)%n+n,i+n]for i in range(n)]
    volume=0.
    for face in faces:
        for i in range(1,len(face)-1):volume+=np.dot(vertices[face[0]],np.cross(vertices[face[i]],vertices[face[i+1]]))/6.
    assert volume>0.
    edge_counts={}
    for face in faces:
        for a,b in zip(face,face[1:]+face[:1]):edge_counts[tuple(sorted((a,b)))]=edge_counts.get(tuple(sorted((a,b))),0)+1
    assert set(edge_counts.values())=={2}
    # Native existing material and old bank object are exact K witnesses.
    bank=next(o for o in physics['objects'] if o['name']=='S08 far-bank promenade')
    assert bank['materials']==['S08 far promenade pale paving']
    common_source=(REPO/'car_references/video01/common.py').read_text()
    palm_function=next(node for node in ast.parse(common_source).body if isinstance(node,ast.FunctionDef) and node.name=='palm')
    palm_function_sha=hashlib.sha256((ast.get_source_segment(common_source,palm_function)+'\n').encode()).hexdigest()
    data={'schema':'V01_R13_S08_FIXED_LEFT_BANK_CANDIDATE_DATA_R01',
        'camera_sha256':sha(CAMERA.__file__),'context_sha256':sha(WORLD.__file__),
        'common_palm_function_sha256':palm_function_sha,
        'licensed_palm_sha256':ASSET_SHA,'source_reference_sha256':'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92',
        'authoring_frame':166,'frame_range':[144,185],'observed_crown_anchors':ANCHORS,
        'anchor_semantics':'Eight representative crown groups in the source. Tree identity and exact species are inferred; retained existing count/meshes/heights/yaws.',
        'trees':trees,'bank':{'replaced_object':'S08 far-bank promenade','reused_material':'S08 far promenade pale paving',
            'vertices':vertices.tolist(),'faces':faces,'footprint':outline.tolist(),'top_z_m':top,'bottom_z_m':bottom,
            'positive_volume_m3':float(volume),'closed_two_face_edges':True,
            'inferred_geometry':'Single solid bank joins current facade and tree foundations to the original land. Old thin rectangle is hidden to avoid coincident surfaces.'},
        'existing_right_bank_trees_unchanged':True,'camera_or_sky_changes':False,
        'world_static_for_whole_shot':True,'visual_pass':False,'motion_pass':False}
    out=REPO/'car_references/video01/data/sunset_left_bank_r13.json'
    out.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    report={'schema':'V01_R13_S08_LEFT_BANK_PURE_PREFLIGHT_R01','status':'GEOMETRY_CANDIDATE_NATIVE_REVIEW_REQUIRED',
        'data_sha256':sha(out),'audit_sha256':sha(__file__),'native_physics_sha256':sha(physics_path),
        'native_run':49236129621,'native_source_commit':'947b0721642c9a1c419a65a53c230f2a27ae153a',
        'locked_asset_sha256':ASSET_SHA,'asset_native_bounds':{v:g['source_bounds'] for v,g in geo.items()},
        'trees':trees,'minimum_root_spacing_m':float(pair.min()),
        'minimum_full_trunk_horizontal_hull_separation_m':float(trunk_separation),
        'minimum_native_tree_and_facade_foundation_to_bank_edge_margin_m':float(foundation_margin),
        'one_rejected_discrete_assignment':{'old_root_to_anchor':[0,3,5,4,1,2,6,7],
            'reason':'Two inferred root assignments put actual trunk bases only0.639m apart. Swap the two retained10m trees across the same source anchors; no height, mesh, yaw or source point changes.',
            'current_old_root_to_anchor':ANCHOR_FOR_OLD_ROOT},
        'minimum_whole_asset_facade_clearance_m':min(min(t['whole_asset_footprint_facade_clearance_m'].values())for t in trees),
        'bank':data['bank'],'bridge_walkway_west_edge_road_local_x':-6.5,
        'minimum_bank_to_walkway_lateral_gap_m':float(-6.5-outline[:,0].max()),
        'source_original_raster_loaded':False,'Blender_executed':False,'render_calls':0,
        'visual_pass':False,'motion_pass':False,
        'limits':['F166 anchors are calibration observations, not independent validation.',
            'F156/F181 projections are exposed for exact-source holdout inspection; late camera/world parallax remains open.',
            'Palm crown alpha-card convex bounds include transparent pixels and are not a promised visible silhouette.',
            'The bank footprint/elevation is a grounded physical inference; original terrain was not recovered.',
            'Eight existing trees represent the observed vegetation layer, not a uniquely identified exact tree inventory.']}
    report_path=REPO/'car_references/qa/s08_bank_r13/LEFT_BANK_NUMERIC_PREFLIGHT.json'
    report_path.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    cache=args.workspace/'research/s08_bank_r13/PRIVATE_EXACT_PALM_GEOMETRY.npz'
    np.savez(cache,**{'tree_'+str(i):p for i,p in enumerate(all_geometry)})
    print(json.dumps({'data_sha256':sha(out),'minimum_tree_spacing':float(pair.min()),
        'facade_clearance':report['minimum_whole_asset_facade_clearance_m'],
        'bank_outline':outline.tolist(),'bank_volume':volume,
        'projections':[{k:t[k]for k in ('old_index','new_local_location','source_F166_crown_anchor_xy','projections')}for t in trees]},indent=2))


if __name__=='__main__':main()
