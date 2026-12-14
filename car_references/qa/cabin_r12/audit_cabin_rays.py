"""Read-only source-triangle classification for existing G/H cabin cameras.

No bpy, no Blender run, no generated render, no camera/mesh optimisation.
Reuses the licensed GLB decoder and exact pure geometry builders. This is
primary-ray geometry, not a substitute for Cycles reflection/lighting evidence.
"""
from __future__ import annotations
import argparse, hashlib, importlib.util, json
from pathlib import Path
import numpy as np
from car_references.video01 import cabin_overhead_refinement as O
from car_references.video01 import cabin_inner_trim_refinement as T

ROOT=Path(__file__).resolve().parents[3]
QA=ROOT/'car_references/qa'
LOCKED={
 'car_references/video01/cabin_overhead_refinement.py':'d05c07a87755730ee7f705457ad7fccf3e6f66bdecb707be34d76254ab503016',
 'car_references/video01/cabin_inner_trim_refinement.py':'d0145db8a8c5c757589c35faefa84a878dd3ae6b76e0db4f3b0b659f959a48d8',
 'car_references/video01/location_city.py':'9c91d86d9d7724f19fb56ecd60c36971c9ec97e0aaf595ba314c18378019d9c1',
}
PROBES={
 410:[('dark_upper_left',(100,500)),('dark_top_left',(150,100)),
      ('rounded_housing',(430,540)),('source_visible_recess_region',(410,440)),
      ('upper_right_wall_a',(900,150)),('upper_right_wall_b',(900,500)),
      ('high_windshield',(800,80)),('upper_sky_region',(400,70)),
      ('diagonal_upper_rail',(820,750)),('buyer_head_occluded_region',(450,900)),
      ('buyer_torso_occluded_region',(300,1250)),('narrow_gap_beside_buyer',(620,900)),
      ('owner_head_occluded_region',(780,500)),('wheel_top_region',(880,900)),
      ('upper_door_edge_region',(700,1030)),('shift_knob_region',(520,1845))],
 456:[('lining_left_top',(200,200)),('lining_left_low',(200,500)),
      ('housing_upper_face',(650,210)),('housing_lower_face',(700,400)),
      ('support_region',(850,200)),('windshield_high',(1000,100)),
      ('windshield_header',(1000,350)),('windshield_wall',(1000,600)),
      ('windshield_near_rail',(1000,750)),('source_visor_lower_edge',(500,650)),
      ('side_rail',(800,800)),('owner_occluded_region',(550,1000)),
      ('native_upper_door_region',(300,1260)),('source_upper_door_region',(300,1320)),
      ('upper_wheel_region',(1050,900)),('lower_wheel_region',(850,1500)),
      ('forearm_occluded_region',(700,1780))],
}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def connected_components(points,faces):
    adj=[set() for _ in points]
    for face in faces:
        for a,b in zip(face,np.roll(face,-1)):
            adj[int(a)].add(int(b));adj[int(b)].add(int(a))
    seen=set();out=[]
    for start in range(len(points)):
        if start in seen:continue
        seen.add(start);stack=[start];ids=[]
        while stack:
            i=stack.pop();ids.append(i)
            for j in adj[i]:
                if j not in seen:seen.add(j);stack.append(j)
        out.append(np.array(ids,int))
    return out

def triangulate(faces):
    return np.array([(face[0],face[i],face[i+1])for face in faces for i in range(1,len(face)-1)],int)

def geometry():
    for p,h in LOCKED.items():
        if sha(ROOT/p)!=h:raise ValueError('Audited G geometry dependency changed: '+p)
    spec=importlib.util.spec_from_file_location('licensed_e46_decoder',QA/'fit_v01_s24_debris_numeric.py')
    decoder=importlib.util.module_from_spec(spec);spec.loader.exec_module(decoder)
    raw,asset_sha=decoder.source_meshes()
    if asset_sha!=T.SOURCE_SHA256:raise ValueError('Licensed source hash differs')
    objects={name:{'v':points.copy(),'f':faces.copy(),'domain':'licensed_source_car',
                   'transparent_sheet':name=='Object_129'}for name,(points,faces)in raw.items()}
    # Match the exact native front-window island removal, retaining windshield.
    glass=objects['Object_129'];keep=np.ones(len(glass['v']),bool);removed=[]
    for ids in connected_components(glass['v'],glass['f']):
        lo=glass['v'][ids].min(0);hi=glass['v'][ids].max(0)
        if lo[0]>.45 and hi[0]<.82 and lo[1]>-.87 and hi[1]<.65 and lo[2]>.84:
            keep[ids]=False;removed.extend(ids.tolist())
    if not removed:raise ValueError('Driver window island not found')
    # Preserve original source triangle IDs after deleting the island.
    glass['source_face_ids']=np.arange(len(glass['f']))[np.all(keep[glass['f']],axis=1)]
    glass['f']=glass['f'][np.all(keep[glass['f']],axis=1)]
    body=objects['Object_12'];roof=[]
    for ids in connected_components(body['v'],body['f']):
        lo=body['v'][ids].min(0);hi=body['v'][ids].max(0)
        if len(ids)>100 and lo[0]<-.45 and hi[0]>.45 and lo[1]<-.20 and hi[1]>.90 and lo[2]>1.24 and hi[2]<1.40:roof.extend(ids.tolist())
    if len(roof)!=145:raise ValueError('Original roof island differs')
    vf=body['v'].copy();vf[:,0]*=.96;vf[:,2]-=.032
    face_mask=np.all(np.isin(body['f'],roof),axis=1)
    objects['V01_E46_DERIVED_ROOF_LINING']={'v':vf,'f':body['f'][face_mask],
        'source_face_ids':np.flatnonzero(face_mask),'domain':'source_derived_opaque_lining'}
    polys=[tuple(map(int,x))for x in body['f']]
    selection=T.select_upper_frame(body['v'].tolist(),polys)
    v,f=T.trim_geometry(body['v'].tolist(),polys,selection)
    objects['V01_E46_SOURCE_DERIVED_INNER_ROOF_RAILS']={'v':np.array(v),'f':triangulate(f),'domain':'source_derived_inner_rail_trim'}
    parts={'ROUNDED_HOUSING':O.housing_geometry(),'LOWER_RIM':O.ring_geometry(),
           'DARK_RECESS':O.recess_geometry(),'CURVED_SUPPORT':O.tube_geometry(O._smoothed_support_points(),.009,12),
           'NARROW_ROOF_EDGE_PAD':O.pad_geometry()}
    for name,(v,f)in parts.items():objects['V01_CABIN_OBSERVED_'+name]={'v':np.array(v),'f':triangulate(f),'domain':'authored_overhead_candidate'}
    return objects,{'source_asset_sha256':asset_sha,'driver_window_removed_vertices':len(removed),
        'roof_vertices':len(roof),'roof_triangles':int(face_mask.sum()),'trim_source_triangles':len(selection),
        'original_header_excluded_because_native_hide_render_true':True}

def world_boxes():
    # Exact named box arguments in the locked location_city._near_wall; no
    # arbitrary background proxy. Pi er bevel12mm is omitted, so edges are not
    # precise native witnesses. No such edge pixel is used as a fitted pin.
    start,end,top=-12.3,1.7723,4.616;cy=(start+end)/2;span=end-start
    boxes=[('Sale owner-side building shell',(6.95,cy,top/2),(3.,span,top)),
           ('Sale owner-side cream header',(5.37,cy,top-.32),(.24,span,.64)),
           ('Sale owner-side square pier/start',(5.34,start+.28,top/2),(.28,.55,top)),
           ('Sale owner-side square pier/end',(5.34,end-.12,top/2),(.28,.55,top))]
    return [(name,np.array(c)-np.array(s)/2,np.array(c)+np.array(s)/2)for name,c,s in boxes]

def camera_ray(camera,pixel):
    m=np.array(camera['matrix_world']).reshape(4,4);c=m[:3,3];right=m[:3,0];up=m[:3,1];forward=-m[:3,2]
    focal=1920*camera['lens']/36
    d=forward+(pixel[0]-540)/focal*right-(pixel[1]-960)/focal*up
    return c,d/np.linalg.norm(d)

def project(camera,point):
    m=np.array(camera['matrix_world']).reshape(4,4);v=np.array(point)-m[:3,3];depth=v@(-m[:3,2]);f=1920*camera['lens']/36
    return [float(540+f*(v@m[:3,0])/depth),float(960-f*(v@m[:3,1])/depth)]

def hits(objects,c,d):
    result=[]
    for name,obj in objects.items():
        v,f=obj['v'],obj['f'];p=v[f];e1=p[:,1]-p[:,0];e2=p[:,2]-p[:,0]
        h=np.cross(d,e2);a=np.einsum('ij,ij->i',e1,h);safe=abs(a)>1e-10;inv=np.zeros_like(a);inv[safe]=1/a[safe]
        diff=c-p[:,0];u=inv*np.einsum('ij,ij->i',diff,h);q=np.cross(diff,e1)
        w=inv*(q@d);t=inv*np.einsum('ij,ij->i',e2,q)
        ok=safe&(u>=0)&(w>=0)&(u+w<=1)&(t>.006)
        ids=np.flatnonzero(ok)
        for i in ids:
            normal=np.cross(e1[i],e2[i]);normal/=np.linalg.norm(normal)
            result.append({'distance_m':float(t[i]),'object':name,'triangle_index':int(i),
                'original_source_triangle_index':int(obj.get('source_face_ids',np.arange(len(f)))[i]),
                'domain':obj['domain'],'transparent_sheet':bool(obj.get('transparent_sheet',False)),
                'world_xyz_m':(c+t[i]*d).tolist(),'geometric_normal':normal.tolist(),
                'absolute_incidence_cosine':float(abs(d@normal))})
    for name,lo,hi in world_boxes():
        if np.any((abs(d)<1e-12)&((c<lo)|(c>hi))):continue
        t0=np.full(3,-np.inf);t1=np.full(3,np.inf);nonzero=abs(d)>=1e-12
        v0=(lo[nonzero]-c[nonzero])/d[nonzero];v1=(hi[nonzero]-c[nonzero])/d[nonzero]
        t0[nonzero]=np.minimum(v0,v1);t1[nonzero]=np.maximum(v0,v1)
        enter=max(t0);leave=min(t1)
        if leave>=enter and enter>.006:result.append({'distance_m':float(enter),'object':name,
            'domain':'existing_world_architecture_box','transparent_sheet':False,
            'world_xyz_m':(c+enter*d).tolist(),'edge_bevel_omitted_m':.012 if 'pier' in name else 0.})
    return sorted(result,key=lambda x:x['distance_m'])

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--records',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    records=json.loads(args.records.read_text());by_frame={r['frame_zero_based']:r for r in records}
    if not {410,456}<=set(by_frame):raise ValueError('Need the actual G410 and456 records')
    objects,proof=geometry();rows=[];contacts=[];recess_visibility=[];wall_extensions=[]
    for frame,cases in PROBES.items():
        r=by_frame[frame];b=r['builder_metadata'];cam=r['camera']
        if b['camera']['sensor_fit']!='VERTICAL' or b['camera']['sensor_height_mm']!=36:raise ValueError('Camera gate differs')
        for label,pixel in cases:
            c,d=camera_ray(cam,pixel);hh=hits(objects,c,d)
            opaque=next((h for h in hh if not h['transparent_sheet']),None)
            rows.append({'frame':frame,'role':label,'pixel_native_1080':pixel,'camera_origin_m':c.tolist(),'ray_direction':d.tolist(),
                'first_geometry_hit':hh[0]if hh else None,'first_traced_opaque_hit':opaque,
                'intervening_glass': [h for h in hh if h['transparent_sheet']and(opaque is None or h['distance_m']<opaque['distance_m'])],
                'nearest_five_hits':hh[:5],
                'untraced_world_limit':'Only the exact near-wall boxes are included outside the car. No hit does not prove empty world.'})
        for contact in b['interaction_registry']['cabin_native_surface_candidates']['contacts']:
            contacts.append({'frame':frame,'contact_id':contact['contact_id'],'surface_object_id':contact['surface_object_id'],
                'evaluated_loop_triangle_index':contact['evaluated_loop_triangle_index'],
                'actual_native_position_car_local_m':contact['position_car_local_m'],
                'actual_native_normal_car_local':contact['normal_car_local'],
                'projected_pixel_native_1080':project(cam,contact['position_car_local_m']),
                'status':'NATIVE_SURFACE_WITNESS_NOT_ANATOMY_OR_POSE_PASS'})
        # The original geometry QA tested roof/glass/lining occlusion, but not
        # the housing's own opaque front surface. Use all40 actual recess
        # triangle centroids, retaining the original native mesh coordinates.
        recess=objects['V01_CABIN_OBSERVED_DARK_RECESS']
        origin=np.array(cam['matrix_world']).reshape(4,4)[:3,3]
        witnesses=[]
        for index,triangle in enumerate(recess['f']):
            point=recess['v'][triangle].mean(0);direction=point-origin
            distance=np.linalg.norm(direction);direction/=distance
            first=hits(objects,origin,direction)[0]
            witnesses.append({'recess_triangle':index,'target_pixel_native_1080':project(cam,point),
                'first_object':first['object'],'first_triangle':first.get('triangle_index'),
                'occluder_ahead_of_target_m':float(distance-first['distance_m'])})
        recess_visibility.append({'frame':frame,'triangle_centroids_tested':len(witnesses),
            'visible_recess_triangle_centroids':sum(w['first_object']=='V01_CABIN_OBSERVED_DARK_RECESS'for w in witnesses),
            'witnesses':witnesses,'status':'GEOMETRIC_SELF_OCCLUSION_PROOF_NOT_NEW_RENDER'})
        if frame==456:
            for pixel in [(1000,100),(1000,350),(1000,600),(900,150),(800,150)]:
                c,d=camera_ray(cam,pixel);point=c+d*((5.45-c[0])/d[0])
                other=project(by_frame[410]['camera'],point)
                wall_extensions.append({'S21_pixel_native_1080':pixel,
                    'point_on_existing_facade_plane_X5_45_m':point.tolist(),
                    'same_point_projected_S19_native_1080':other,
                    'outside_S19_frame':not(0<=other[0]<1080 and 0<=other[1]<1920),
                    'existing_wall_top_z_m':4.616,
                    'new_world_geometry_proposed_or_created':False})
    result={'schema':'V01_R12_CABIN_READ_ONLY_RAY_CLASSIFICATION_01','status':'SOURCE_GEOMETRY_AND_ACTUAL_CAPTURE_RESEARCH_NO_CANDIDATE_EDIT',
        'processor_sha256':sha(Path(__file__)),'records_sha256':sha(args.records),'locked_dependencies':LOCKED,'source_geometry':proof,
        'native_frame_dimensions':{str(f):[by_frame[f]['width'],by_frame[f]['height']]for f in PROBES},
        'reported_pixel_space':[1080,1920],'rays':rows,'native_contact_projections':contacts,
        'recess_self_occlusion':recess_visibility,
        'S21_high_wall_region_not_observed_by_S19':wall_extensions,
        'scope_limits':['No native Cycles ray/object pass is claimed; these are source-geometry first-hit calculations.',
            'The first transmitted opaque hit does not remove genuine Fresnel reflection on an intervening windshield.',
            'Only unchanged cabin portions of the source mesh are used as witnesses; headlamp/body-front adaptations are not reconstructed.',
            'World tests include exact locked near-wall boxes only; square-pier12mm bevel is omitted.',
            'No pixel fitting, camera optimization, scene build or render is performed.'],
        'camera_or_metric_components_changed':False,'local_Blender_executed':False,'visual_pass':False,'motion_pass':False}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    for x in rows:print(x['frame'],x['role'],x['pixel_native_1080'],None if x['first_geometry_hit']is None else x['first_geometry_hit']['object'],None if x['first_traced_opaque_hit']is None else x['first_traced_opaque_hit']['object'])
if __name__=='__main__':main()
