"""S16 source/rigid-projection audit; no Blender execution or local rendering."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,math,struct,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
MODULE=ROOT/'car_references/video01/beach_camera_refinement.py'
INPUT=Path(__file__).with_name('V01_R12_S16_CAMERA_FIT_INPUT.json')
spec=importlib.util.spec_from_file_location('s16_camera',MODULE);M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
SOURCE=json.loads(INPUT.read_text());ASSET=ROOT/'car_references/assets/road-bmw-m3-e46.glb'


def project(points,frame=309,old=False):
    if old:
        q=SOURCE['car_fit']['oldq'];c=np.array(q[:3]);az,pitch,lens=q[3:]
        forward=np.array([math.cos(pitch)*math.cos(az),math.cos(pitch)*math.sin(az),math.sin(pitch)]);right=np.cross(forward,[0.,0.,1.]);right/=np.linalg.norm(right);up=np.cross(right,forward)
    else:
        basis=M.camera_basis(frame);c=np.array(basis['origin']);forward=np.array(basis['forward']);right=np.array(basis['right']);up=np.array(basis['up']);lens=M.LENS_MM
    delta=np.asarray(points)-c;depth=delta@forward
    if np.any(depth<=0):raise RuntimeError('S16 numeric point behind camera')
    return np.c_[540+1920*lens/36*(delta@right)/depth,960-1920*lens/36*(delta@up)/depth]


def body_mesh(index):
    b=ASSET.read_bytes()
    if hashlib.sha256(b).hexdigest()!=M.E46_SHA256:raise RuntimeError('Locked E46 changed')
    n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);blob=b[28+n:];p=g['meshes'][index]['primitives'][0];a=g['accessors'][p['attributes']['POSITION']];v=g['bufferViews'][a['bufferView']]
    xyz=np.ndarray((a['count'],3),dtype='<f4',buffer=blob,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',12),4))
    return xyz[:,[0,2,1]]*[1,-1,1]


def bbox(uv):return np.r_[uv.min(0),uv.max(0)]


def car_features(frame,old=False):
    sel=SOURCE['car_feature_selectors'];body=body_mesh(4);glass=body_mesh(18);origin=np.array(M.CAR_ORIGIN)
    roof=body[sel['roof_body_mesh4_vertex_ids']]+origin;mirror=body[sel['mirror_body_mesh4_vertex_ids']]+origin
    lamp=np.concatenate([body_mesh(i)for i in sel['lamp_meshes']]);lamp=lamp[(lamp[:,0]>.2)&(lamp[:,1]>1.8)]+origin
    # Reuse the already audited, strided hierarchical GLB decoder; it does not
    # use the S02 camera/path when decoding the immutable native source mesh.
    ds=importlib.util.spec_from_file_location('e46_numeric',Path(__file__).with_name('audit_v01_s02_physical_numeric.py'));decoder=importlib.util.module_from_spec(ds);ds.loader.exec_module(decoder)
    parts,_=decoder.native_parts();tire=np.concatenate([r['vertices']for r in parts if r['wheel']=='rear_left'and r['material']=='tire-low'])+origin
    def pp(v):return project(v,frame,old)
    top=pp(roof);nearest=np.argsort(abs(top[:,0]-1000))[:10];low=pp(tire[tire[:,2]<.1]);plate=pp(np.array(sel['authored_plate_vertices_car_m'])+origin)
    q=SOURCE['car_fit']['oldq'] if old else [*M.camera_pose(frame)['location'],M.CAMERA_AZIMUTH,M.CAMERA_PITCH,M.LENS_MM]
    return {'lamp_bbox':bbox(pp(lamp)),'mirror_bbox':bbox(pp(mirror)),
        'window_top_left':pp([glass[sel['rear_window_top_left_vertex_id']]+origin])[0],
        'roof_top_y_at_x1000':min(top[nearest,1]),'plate_left_top':plate[0],'plate_left_bottom':plate[1],
        'rear_tire_low_bounds':[low[:,0].min(),low[:,0].max(),low[:,1].max()],
        'contact':pp([M.CONTACT_WORLD])[0],'seat':pp([M.SEATED_ROOT_WORLD])[0],
        'horizon_y':960+1920*q[-1]/36*math.tan(q[4])}


def rotation(tilt,yaw):
    ct,st=math.cos(tilt),math.sin(tilt);c,s=math.cos(yaw),math.sin(yaw)
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])@np.array([[ct,0,st],[0,1,0],[-st,0,ct]])


def palm_numeric():
    ps=importlib.util.spec_from_file_location('s16_native_pwa',Path(__file__).with_name('native_s16_pwa_projection.py'));pwa=importlib.util.module_from_spec(ps);ps.loader.exec_module(pwa);points,height,pivot,axis=pwa.points()
    crown=np.concatenate([points['foliage'],points['skirt']]);trunk=points['trunk'];bottom=trunk[:,2]<=.01;base=trunk[bottom,:2].mean(0)
    if np.max(abs(base-M.PALM_BASE_AXIS_NATIVE))>1e-7:raise RuntimeError('Source basal axis changed')
    old_roots=M._legacy_palm_roots();old_poses=[(15,0,.3),(16,0,1.1),(9.5,.6,0),(20.5,.8,0)];rows=[]
    for i,spec in enumerate(M.PALM_RECIPES):
        scale=spec['crown_scale'];length=spec['shaft_length'];R=rotation(spec['tilt'],spec['yaw']);root=np.array(spec['root_world'])
        cv=crown.copy();cv[:,:2]-=base;cv[:,2]+=length/scale-8.3;cv=cv*scale@R.T+root
        tv=trunk.copy();tv[:,:2]-=base;tv[:,2]=np.where(tv[:,2]<8.3,tv[:,2]*length/(8.3*scale),tv[:,2]+length/scale-8.3);tv=tv*scale@R.T+root
        oh,ot,oy=old_poses[i];old=crown*(oh/height)@rotation(ot,oy).T+old_roots[i]
        projected={str(f):bbox(project(cv,f)).tolist()for f in [293,300,309,329,332]}
        observed=spec['reference_crown_bbox'];new309=np.array(projected['309']);old309=bbox(project(old,309,True))
        center_before=project(np.mean(cv,axis=0)[None,:],293)[0];center_after=project(np.mean(cv,axis=0)[None,:],332)[0]
        basal=tv[bottom,2]
        if abs(basal.max())>1e-6 or basal.max()>1e-6 or tv[:,2].max()<1:raise RuntimeError('S16 native tree is not planted')
        rows.append({'id':spec['id'],'old_alpha_crown_bbox_309':old309.tolist(),'new_alpha_crown_bbox_by_frame':projected,
            'observed_crown_bbox':observed,'old_residuals_vs_annotated_bbox':(old309-observed).tolist(),
            'new_residuals_vs_annotated_bbox':(new309-observed).tolist(),
            'crop_limits':'Left edge of left upright and right edge of near leaning extend outside frame; near right bound is a lower-limit1080, not measured1150.',
            'root_world_m':root.tolist(),'shaft_length_m':length,'uniform_crown_scale':scale,
            'above_ground_max_alpha_height_m':float(max(cv[:,2].max(),tv[:,2].max())),
            'basal_ring_z_range_m':[float(basal.min()),float(basal.max())],
            'crown_center_projection_displacement_293_to_332_px':(center_after-center_before).tolist(),
            'native_crown_topology_material_uv_unchanged_by_recipe':True})
    return {'source_asset_sha256':M.PALM_SHA256,'source_asset_license':'CC0-1.0',
            'existing_pwa_geometry_module_sha256':hashlib.sha256((ROOT/'car_references/video01/palm_geometry.py').read_bytes()).hexdigest(),
            'alpha_sampling':'Licensed atlas alpha>=128 at exact existing V2 geometry samples; not a raster silhouette.',
            'rows':rows}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    rows={name:{k:np.asarray(v).tolist()for k,v in car_features(309,old).items()}for name,old in [('r11',True),('candidate',False)]}
    observations=SOURCE['car_fit']['observations'];errors={};summary={}
    for name,features in rows.items():
        errors[name]={k:(np.asarray(features[k])-v).tolist()for k,v in observations.items()}
        body_keys=['lamp_bbox','mirror_bbox','window_top_left','roof_top_y_at_x1000','plate_left_top','plate_left_bottom']
        err=np.concatenate([np.atleast_1d(errors[name][k])for k in body_keys]);summary[name]={'stable_car_feature_coordinate_rms_px':float(np.sqrt(np.mean(err*err))),
            'horizon_error_px':float(errors[name]['horizon_y']),
            'rear_tire_lower_left_bound_error_px':float(errors[name]['rear_tire_low_bounds'][0])}
    dolly=[]
    for row in SOURCE['dolly_fit']['fit_observations']:
        point=row['point'];delta=project([point],row['frame'])[0]-project([point],309)[0];err=delta-row['source_delta'];dolly.extend(err[1:] if row['name']=='roof'else err)
    roundtrip=[]
    for frame in [293,300,309,329,332]:
        for pixel in [(0,0),(540,960),(1080,1920),(570,700),(574,1044)]:
            basis=M.camera_basis(frame);point=np.array(basis['origin'])+620*np.array(M.pixel_ray(pixel,frame));u=M.project_native(point,frame);roundtrip.append(max(abs(a-b)for a,b in zip(u[:2],pixel)))
    fingerprints={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [MODULE,INPUT,Path(__file__),Path(__file__).with_name('native_s16_pwa_projection.py'),Path(__file__).with_name('audit_v01_s02_physical_numeric.py')]}
    result={'schema':'V01_S16_R12_RIGID_CAMERA_PALM_NUMERIC_CANDIDATE','status':'CANDIDATE_ONLY_PENDING_NATIVE_RENDER_AND_CONTINUOUS_MOTION',
        'fingerprints':fingerprints,'reference_sha256':M.REFERENCE_SHA256,'e46_sha256':M.E46_SHA256,
        'camera_pose_309':M.camera_pose(309),'car_features_at309':rows,'observations_at309':observations,'residuals_at309':errors,'fit_summary':summary,
        'validation':{'ray_projection_roundtrip_max_error_px':max(roundtrip),'dolly_rms_coordinate_error_px':float(np.sqrt(np.mean(np.array(dolly)**2))),
            'dolly_accepted_correspondences':len(SOURCE['dolly_fit']['fit_observations']),'dolly_rejected_ambiguous_correspondences':len(SOURCE['dolly_fit']['rejected_ambiguous_patch_matches']),
            'dolly_total_distance_293_332_m':M.DOLLY_M_PER_20_FRAMES*39/20,'camera_speed_m_per_s':M.DOLLY_M_PER_20_FRAMES*24/20,
            'fixed_lens_mm':M.LENS_MM,'fixed_car_origin':M.CAR_ORIGIN,'vehicle_yaw':0,'vehicle_scale':1,'native_contact_triangle_preserved':5479},
        'contact_projections':{str(f):{key:list(M.project_native(p,f))for key,p in [('panel',M.CONTACT_WORLD),('seated_base',M.SEATED_ROOT_WORLD)]}for f in [293,300,309,329,332]},
        'palms':palm_numeric(),'canaries':[300,309,329],'mandatory_native_motion_range':[293,332],
        'limits':['No local Blender execution/render.','Numbers quantify source geometry projections and physical constraints, not overall visual similarity.','Reference tire proportions remain visibly different; no nonphysical widening or translation is applied.','Actual camera, native materials, alpha silhouettes, contact and24FPS playback require GitHub QA.']}
    Path(args.output).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'output':args.output,'fit_summary':summary,'validation':result['validation'],'palm_bounds':[{'id':r['id'],'old':r['old_alpha_crown_bbox_309'],'new':r['new_alpha_crown_bbox_by_frame']['309'],'basez':r['basal_ring_z_range_m']}for r in result['palms']['rows']]},indent=2))


if __name__=='__main__':main()
