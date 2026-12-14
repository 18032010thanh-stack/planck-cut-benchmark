"""One analytic S14 world registration under the frozen metric camera.

No camera/car optimization, Blender, render, source-raster asset or changing
world. Architectural dimensions and unobserved depth are explicit hypotheses.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
DIAG_PATH = Path(__file__).with_name('ONE_RELATIVE_CAMERA_DIAGNOSTIC.json')
BASE_SHA = 'f4cd9ab00639843755fcd485fd692b9d2f41024d909c3989705f88f774c2f067'
KIT_SHA = '28175de1f330404e3c1875267f4685839d467badb1ae859f569a5a89947638df'
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
spec = importlib.util.spec_from_file_location('s14_frozen_diagnostic', DIAG_PATH.with_name('diagnose_relative_pose_once.py'))
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
PARAMS = json.loads(DIAG_PATH.read_text())['states']['one_bounded_metric_camera_diagnostic']['parameters_x_distance_height_heading_pitch_roll_lens']


def camera(frame):
    o, fw, right, up = D.basis(PARAMS)
    o[1] -= .18 * (float(frame)-264.)/12.
    return o, fw, right, up


def project(points, frame=273):
    o, fw, right, up = camera(frame)
    delta = np.asarray(points)-o; depth = delta@fw
    assert depth.min() > .025
    f = 1920.*PARAMS[-1]/36.
    return np.c_[540.+f*(delta@right)/depth, 960.-f*(delta@up)/depth]


def ray(pixel, frame=273):
    o, fw, right, up = camera(frame); f = 1920.*PARAMS[-1]/36.
    return o, fw+(pixel[0]-540.)/f*right-(pixel[1]-960.)/f*up


def at_height(pixel, height):
    o, direction = ray(pixel); t = (height-o[2])/direction[2]
    assert t > .025
    return o+t*direction


def similarity_xy(source_anchor, target_anchor, scale=1., yaw=0.):
    c, s = math.cos(yaw), math.sin(yaw)
    a = np.array([[scale*c,-scale*s,0.],[scale*s,scale*c,0.],[0.,0.,1.]])
    m = np.eye(4); m[:3,:3] = a; m[:3,3] = np.array(target_anchor)-a@source_anchor
    return m


def apply(matrix, points):
    return np.asarray(points)@matrix[:3,:3].T+matrix[:3,3]


def palm_points(path):
    raw = path.read_bytes(); assert sha(path) == KIT_SHA
    count = struct.unpack_from('<I',raw,12)[0]; doc = json.loads(raw[20:20+count]); binary = memoryview(raw)[28+count:]
    def accessor(index):
        a = doc['accessors'][index]; v = doc['bufferViews'][a['bufferView']]
        dtype = np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']])
        width = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        return np.ndarray((a['count'],width),dtype=dtype,buffer=binary,
            offset=v.get('byteOffset',0)+a.get('byteOffset',0),
            strides=(v.get('byteStride',dtype.itemsize*width),dtype.itemsize)).copy()
    parts = {}
    for node in doc['nodes']:
        if not node['name'].startswith('PWA'): continue
        assert not any(k in node for k in ('translation','rotation','scale','matrix','children'))
        p = np.concatenate([accessor(pr['attributes']['POSITION']) for pr in doc['meshes'][node['mesh']]['primitives']]).astype(float)
        p = p[:,[0,2,1]]; p[:,1] *= -1.; parts[node['name']] = p
    allp = np.concatenate(list(parts.values())); low, high = allp.min(0),allp.max(0)
    pivot = np.r_[(low[:2]+high[:2])/2.,low[2]]
    return {k:v-pivot for k,v in parts.items()}, float(high[2]-low[2])


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--workspace',type=Path,required=True)
    parser.add_argument('--palm',type=Path,required=True);args=parser.parse_args();w=args.workspace
    assert sha(ROOT/'car_references/video01/neon_architecture.py') == BASE_SHA
    out = ROOT/'car_references/video01/data/neon_registered_context_r14.json'
    observations=[];groups={};proxies=[]
    def anchor(identity,pixel,native,height,sigma,group,scale=1.,yaw=0.,note=''):
        target=at_height(pixel,height);m=similarity_xy(np.array(native),target,scale,yaw)
        groups[group]={'matrix_world_delta':m.tolist(),'xy_scale':scale,'z_scale':1.,'yaw_delta_rad':yaw}
        observations.append({'id':identity,'group':group,'pixel1080':list(pixel),'sigma_px':sigma,
            'baseline_world_point_m':list(native),'registered_world_point_m':target.tolist(),
            'observation_semantics':note,'inferred_height_m':height})
        return m
    # Tallest tower: two visible parapet ends, retaining the authored 29m height.
    roof=[(636.,414.),(942.,422.)];target=np.array([at_height(p,29.) for p in roof]);edge=target[1]-target[0]
    scale=float(np.linalg.norm(edge[:2])/19.);yaw=math.atan2(edge[1],edge[0]);m=similarity_xy(np.array([5.,124.,29.]),target[0],scale,yaw)
    groups['tower_0']={'matrix_world_delta':m.tolist(),'xy_scale':scale,'z_scale':1.,'yaw_delta_rad':yaw}
    for i,(pixel,xyz)in enumerate(zip(roof,[(5.,124.,29.),(24.,124.,29.)])):
        observations.append({'id':'main_tower_roof_'+str(i),'group':'tower_0','pixel1080':list(pixel),'sigma_px':5.,'baseline_world_point_m':list(xyz),'registered_world_point_m':apply(m,[xyz])[0].tolist(),'inferred_height_m':29.,'observation_semantics':'Visible parapet endpoint; total height retained as metric prior.'})
    # Lower wing's two ends are less certain because palm leaves occlude the right.
    wing=[(801.,594.),(982.,600.)];target=np.array([at_height(p,18.5)for p in wing]);edge=target[1]-target[0]
    scale=float(np.linalg.norm(edge[:2])/16.5);yaw=math.atan2(edge[1],edge[0]);m=similarity_xy(np.array([2.05,110.,18.5]),target[0],scale,yaw)
    groups['tower_1']={'matrix_world_delta':m.tolist(),'xy_scale':scale,'z_scale':1.,'yaw_delta_rad':yaw}
    for i,(pixel,xyz)in enumerate(zip(wing,[(2.05,110.,18.5),(18.55,110.,18.5)])):
        observations.append({'id':'lower_tower_roof_'+str(i),'group':'tower_1','pixel1080':list(pixel),'sigma_px':9.,'baseline_world_point_m':list(xyz),'registered_world_point_m':apply(m,[xyz])[0].tolist(),'inferred_height_m':18.5,'observation_semantics':'Partially occluded lower wing parapet; wing correspondence is inferred.'})
    anchor('rear_left_tower_visible_roof',(582.,620.),(14.,136.,23.),23.,9.,'tower_2',note='Visible left step; its unseen continuation remains behind the main tower. Full original width retained.')
    shops=[(9,18,-5.5,7.,8.2),(45,18,-6.8,5.6,8.6),(66,15,-5.8,6.2,8.5),
           (89,14,-5.7,5.8,10.3),(115,18,-5.5,6.,7.6),(143,16,-5.6,6.,10.2)]
    pixels=[(137.,445.),(212.,609.),(378.,734.),(500.,694.),(584.,815.),(698.,788.)]
    shop_records=[]
    for i,((front,depth,x,width,height),pixel)in enumerate(zip(shops,pixels)):
        arch=i in(1,5)
        native=(x-width*.29,front-.39,height-.25)if arch else(x+.58,front+depth*.28,min(height+1.4,12.)-.06)
        m=anchor('shop_'+str(i)+('_arch_apex'if arch else'_sign_tip'),pixel,native,native[2],8. if i<2 else 12.,'shop_'+str(i),scale=.72 if i==1 else 1.,note='Arch apex or luminous sign tip. Same existing mesh and height; far corridor depth/curvature is inferred, not recovered author geometry.')
        low=np.array([x-width,front,0.]);high=np.array([x,front+depth,height]);corners=np.array([[xx,yy,zz]for xx in(low[0],high[0])for yy in(low[1],high[1])for zz in(low[2],high[2])])
        shop_records.append({'index':i,'baseline':shops[i],'registered_shell_bounds_m':[apply(m,corners).min(0).tolist(),apply(m,corners).max(0).tolist()]})
        proxies.append(('shop_'+str(i),apply(m,corners)))
    # Retain five closed low annex meshes as rear service wings. Source order
    # is not street adjacency: stretching them across 80-140m gaps would create
    # invented walls and put the measured tree roots inside buildings.
    for i,(start,end)in enumerate([(27,45),(63,66),(81,89),(103,115),(133,143)]):
        bounds=np.array(shop_records[i]['registered_shell_bounds_m'])
        target=np.array([bounds[0,0]-7.5/2.,bounds[0,1]+(end-start)/2.,2.1])
        m=np.eye(4);m[:3,3]=target-np.array([-9.3,(start+end)/2,2.1])
        groups['annex_'+str(i)]={'matrix_world_delta':m.tolist(),'length_m':end-start,'height_m':4.2,'unseen_service_wing_inference':True}
    # Independently visible curb top and toe. Solve wall X from the toe at
    # road Z=-.01, then height from the top rays: no camera fit or height prior.
    tops=np.array([[2,1461],[20,1442],[40,1421],[60,1399],[80,1377],[100,1355]],float)
    toes=np.array([[2,1526],[20,1503],[40,1479],[60,1455],[80,1431],[100,1407]],float)
    wall_x=float(np.mean([at_height(p,-.01)[0]for p in toes]));heights=[]
    for pixel in tops:
        origin,direction=ray(pixel);heights.append(float((origin+(wall_x-origin[0])/direction[0]*direction)[2]))
    curb_height=float(np.mean(heights));curb_center_x=wall_x-.08
    assert .08<curb_height<.18
    shift=curb_center_x-(-1.8)
    curb={'road_face_x_m':wall_x,'top_z_m':curb_height,'road_z_m':-.01,'center_x_m':curb_center_x,'wall_x_sample_std_m':float(np.std([at_height(p,-.01)[0]for p in toes])),'top_height_sample_std_m':float(np.std(heights)),'source_top_pixels':tops.tolist(),'source_toe_pixels':toes.tolist(),'source_edge_uncertainty_px':4.}
    # Sidewalk and transverse seams move with the same real top, never a card.
    # The visible near curb constrains the street edge, not the unseen width of
    # the pavement. Retain the same slab meshes as broad supported promenades;
    # the left edge is 6m wide, the right plaza extends to X34m for its palms.
    for label in ('left_walk','left_curb','left_seams','right_walk'):
        m=np.eye(4);m[0,3]=shift
        if label in ('left_walk','left_seams'):
            m[0,0]=6./3.6;m[0,3]=curb_center_x-m[0,0]*(-1.8)
        if label=='left_seams':m[2,3]=curb_height-.18
        elif label=='right_walk':
            m[0,0]=(34.-8.2)/4.2;m[0,3]=8.2-m[0,0]*8.2
        else:
            m[2,2]=(curb_height+.01)/(.18 if label=='left_walk'else .26);m[2,3]=-.01
        groups[label]={'matrix_world_delta':m.tolist()}
    # Exact licensed PWA trunk: clipped source width does not justify shrinking
    # the tree. Retain 6.2m tree and solve only its fixed root XY from two extrema.
    pp,native_height=palm_points(args.palm);oldpalms=[(-1.7,.7,6.2,.35),(-5.,45.,8.5,1.1),(-4.9,83.,10.5,2.2),(8.8,30.,13.,1.7),(8.9,64.,15.,2.8),(9.,96.,14.,.4)]
    palm_records=[];crown_pixels=[None,(286.,700.),(346.,722.),(1057.,566.),(764.,642.),(842.,768.)]
    for i,(x,y,h,yaw)in enumerate(oldpalms):
        c,s=math.cos(yaw),math.sin(yaw);rotation=np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
        local=pp['PWA_Trunk']@rotation.T*(h/native_height);zbase=curb_height if i<3 else .18
        if i==0:
            foot=local[local[:,2]<1.e-7];o,fw,right,up=camera(273);f=1920*PARAMS[-1]/36.;kx=f*right-(50.-540.)*fw;ky=-f*up-(1228.-960.)*fw
            matches=[]
            for a in foot:
                for b in foot:
                    system=np.array([kx[:2],ky[:2]]);rhs=-np.array([np.dot(kx,a+np.array([0,0,zbase])-o),np.dot(ky,b+np.array([0,0,zbase])-o)])
                    xy=np.linalg.solve(system,rhs);root=np.r_[xy,zbase];uv=project(foot+root)
                    if abs(uv[:,0].max()-50.)<1.e-6 and abs(uv[:,1].max()-1228.)<1.e-6:matches.append(root)
            assert matches and np.max(np.ptp(matches,axis=0))<1.e-7
            root=matches[0];anchor_record={'visible_foot_right_bound_px':50.,'visible_foot_bottom_px':1228.,'uncertainty_px':7.,'left_bound_is_outside_source_crop':True,'height_kept_m':h}
        else:
            top=local[local[:,2]>local[:,2].max()*.90].mean(0)
            target=at_height(crown_pixels[i],zbase+top[2]);root=target-top;root[2]=zbase
            anchor_record={'approximate_crown_stem_pixel1080':list(crown_pixels[i]),'uncertainty_px':15.,'native_top_ring_centroid_m':top.tolist(),'height_kept_m':h,'tree_identity_depth_inferred':True}
        m=np.eye(4);m[:3,3]=root-np.array([x,y,.18]);groups['palm_'+str(i)]={'matrix_world_delta':m.tolist(),'root_world_m':root.tolist(),'height_m':h,'yaw_radians':yaw,'uniform_scale_unchanged':True}
        palm_records.append({'index':i,'root_m':root.tolist(),'source_anchor':anchor_record,'native_floor_gap_m':0.,'trunk_projection_bounds':np.r_[project(local+root).min(0),project(local+root).max(0)].tolist()})
    # One visible nearest decorative lamp: 3m fixture is inferred from its
    # observed top/base ratio. Reuse the exact existing 7m object group at a
    # uniform scale, preserving its materials and emitter power. Other lamps
    # retain their prior silhouette scale through a fixed metric depth mapping.
    oldlamps=[(8.6,26.,7.),(8.6,52.,7.),(8.6,84.,7.),(-2.,95.,6.5)]
    lamps=[]
    for i,(x,y,h)in enumerate(oldlamps):
        if i==0:
            scale=3./h;target=at_height((932.,791.),(h+.10)*scale);m=np.eye(4);m[:3,:3]*=scale;m[:3,3]=target-scale*np.array([x-1.3,y,h+.10])
        else:
            scale=PARAMS[-1]/43.;m=np.eye(4)
            m[0,3]=PARAMS[0]+scale*x-x;m[1,3]=-PARAMS[1]+scale*(y+6.3)-y
        groups['lamp_'+str(i)]={'matrix_world_delta':m.tolist(),'nearest_height_inferred_m':3. if i==0 else None,'light_energy_watts_unchanged':True}
        lamps.append({'index':i,'base_pixel':project(apply(m,[[x,y,.2]]))[0].tolist(),'head_pixel':project(apply(m,[[x-1.3,y,h+.10]]))[0].tolist()})
    # Balance two real subject depth proxies, retaining physical f/2 and blades7.
    focus_points=np.array([[0.,-2.14,.68],[0.,-.016,1.05]])
    o,fw,_,_=D.basis(PARAMS);depths=(focus_points-o)@fw;focus=float(2./np.sum(1./depths))
    fmm=PARAMS[-1];coc=lambda z: abs(fmm*fmm*(z*1000-focus*1000)/(2.*z*1000*(focus*1000-fmm)))*1920/36
    focus_proof={'subject_proxy_points_car_m':focus_points.tolist(),'subject_depths_m':depths.tolist(),'focus_distance_m':focus,'aperture_fstop':2.,'aperture_blades':7,'circle_of_confusion_px1080_subject':[coc(x)for x in depths],'circle_of_confusion_px1080_at_200m':coc(200.),'basis':'Harmonic mean of hood-front and seated-eye depth proxies balances physical defocus. Points are composition/DOF proxies, not recovered source anatomy.'}
    # Independent source temporal holdouts; no registration changes from these.
    sources={273:w/'evidence/r13i/private_reference/reference_000273.png',270:w/'research/s14_camera_r14/PRIVATE_SOURCE_F000270.png',276:w/'research/s14_camera_r14/PRIVATE_SOURCE_F000276.png'}
    reference=np.asarray(Image.open(sources[273]).convert('L'),float);holdouts=[]
    for frame in (270,276):
        target=np.asarray(Image.open(sources[frame]).convert('L'),float);rows=[]
        for obs in observations:
            observed,score=D.source_track(reference,target,obs['pixel1080'],radius=20,search=12)
            predicted=project([obs['registered_world_point_m']],frame)[0]
            rows.append({'id':obs['id'],'source_tracked_pixel1080':observed,'normalized_correlation':score,'registered_prediction':predicted.tolist(),'residual_px':(predicted-observed).tolist(),'sigma_source_px':obs['sigma_px'],'source_track_extra_uncertainty_px':1.5})
        holdouts.append({'frame_zero_based':frame,'source_png_sha256':sha(sources[frame]),'rows':rows,'RMS_coordinate_px':float(np.sqrt(np.mean([np.square(r['residual_px'])for r in rows])))})
    data={'schema':'V01_R14_S14_REGISTERED_CONTEXT_R01','status':'INACTIVE_CANDIDATE_PENDING_NATIVE_270_273_276','baseline_module_sha256':BASE_SHA,'diagnostic_sha256':sha(DIAG_PATH),'reference_video_sha256':D.P.REF_SHA,'palm_asset_sha256':KIT_SHA,'camera_parameters':PARAMS,'camera_frame_range':[264,276],'camera_relative_to_unchanged_car':True,'camera_sensor_height_mm':36.,'focus':focus_proof,'groups':groups,'observations_F273':observations,'curb':curb,'palms':palm_records,'shops':shop_records,'lamps':lamps,'source_holdouts':holdouts,'source_frame_sha256':{str(k):sha(v)for k,v in sources.items()},'car_geometry_materials_global_car_lights_world_shader_unchanged':True,'registered_fixture_poses_and_object_dimensions_changed':True,'source_raster_as_asset':False,'AI_used':False,'local_Blender_or_render_used':False,'visual_pass':False,'motion_pass':False,'limits':['The 29m/18.5m/23m tower heights and shop heights are retained metric priors; scene depth is inferred.','Far corridor bending/staggering and low rear service wings are inferred through car/actor occlusion, not recovered street topology.','Slab widths beyond the visible curb are inferred to physically support the retained licensed trees; source hidden street topology remains unresolved.','Registration retains the existing facade meshes/window counts/materials; source-specific architecture and colors remain open.','PWA tree identities are inferred and crown anchor proxies do not prove visible alpha foliage agreement.','Native actor masks remain deferred; no absent-actor pixels used as an environment brightness target.','Roof and splitter residuals of the frozen camera diagnostic remain open; no further car fit was performed.']}
    out.write_text(json.dumps(data,indent=2)+'\n')
    qa=Path(__file__).with_name('REGISTERED_WORLD_PREFLIGHT.json');qa.write_text(json.dumps({'schema':'V01_R14_S14_ONE_ANALYTIC_WORLD_PREFLIGHT','data_sha256':sha(out),'camera_diagnostic_sha256':sha(DIAG_PATH),'no_new_camera_or_car_solve':True,'registration_calls':1,'group_count':len(groups),'curb':curb,'focus':focus_proof,'palm0':palm_records[0],'holdouts':holdouts,'geometry_visibility_not_rendered':True,'quality_pass':False},indent=2)+'\n')
    image=Image.open(sources[273]).convert('RGB');draw=ImageDraw.Draw(image);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
    for obs in observations:
        x,y=obs['pixel1080'];draw.ellipse((x-5,y-5,x+5,y+5),outline=(0,255,80),width=2);draw.text((x+7,y),obs['id'],font=font,fill=(0,255,80))
    for a,b in zip(tops,toes):draw.line((*a,*b),fill=(0,255,255),width=2)
    private=w/'research/s14_camera_r14/PRIVATE_REGISTERED_WORLD_SOURCE_ANCHORS.png';image.save(private)
    print(json.dumps({'data':str(out),'data_sha256':sha(out),'curb':curb,'focus':focus_proof,'holdout_RMS':{r['frame_zero_based']:r['RMS_coordinate_px']for r in holdouts},'palm0':palm_records[0],'tower_scales':[groups['tower_'+str(i)].get('xy_scale')for i in range(3)]},indent=2))


if __name__=='__main__':main()
