"""Actual L290 archive/field/edge and native paint analysis, no renderer."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import shutil
import numpy as np
from PIL import Image
from car_references.qa.clean_paint_r12 import analyze_native_components as A
from car_references.video01 import campus_observed_field_r13 as FIELD


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);args=p.parse_args()
    w=args.workspace;repo=w/'planck-cut-benchmark';ev=w/'evidence/r13l_campus'
    rd=ev/'car-receipts-49240592650-1-v01-006-000290-000290'
    native_png=ev/'car-frames-49240592650-1-v01-006-000290-000290/frame_000290.png'
    old_root=w/'evidence/r13d/car-receipts-49224353182-1-v01-002-000290-000290'
    old_png=w/'evidence/r13d/car-frames-49224353182-1-v01-002-000290-000290/frame_000290.png'
    source_png=w/'evidence/r13/reference_000290.png'
    receipt=json.loads((rd/'frame_records.json').read_text())[0]
    old=json.loads((old_root/'frame_records.json').read_text())[0]
    assert receipt['frame_zero_based']==290 and receipt['source']['git_sha']=='09eb41dea3cf7898c94769bb95dac40ebeed34a1'
    assert sha(native_png)==receipt['sha256'] and native_png.stat().st_size==receipt['bytes']
    assert sha(old_png)==old['sha256']
    probe=rd/'paint_components/F000290'
    pp=json.loads((probe/'component_probe_receipt.json').read_text())
    physics=json.loads((probe/'production_scene_fingerprint_payload.json').read_text())
    analysis_path=ev/'component_analysis/NATIVE_COMPONENT_ANALYSIS.json'
    analysis=json.loads(analysis_path.read_text())
    assert analysis['frame']==290 and analysis['native_probe_sha256']==pp['module_sha256']
    assert pp['module_sha256']=='3e2c51c8762f9e9fca93014fe8280516f360f8ede025dfd8dfb97f4d4f4902f9'
    assert analysis['integrity']['production_scene_fingerprint_verified']
    assert sum(analysis['analysis']['nonfinite_values_by_pass_all_RGBA'].values())==0
    data=FIELD.load_frozen_data()
    field=receipt['builder_metadata']['campus_observed_field_r13']
    assert field['module_sha256']==sha(FIELD.__file__) and field['data_sha256']==FIELD.DATA_SHA256
    graph=physics['world']['graph'];nodes={n['name']:n for n in graph['nodes']}
    output=[n for n in nodes.values() if n['type']=='ShaderNodeOutputWorld']
    assert len(output)==1
    links=graph['links'];seen=set();pending=[output[0]['name']]
    while pending:
        name=pending.pop()
        if name in seen:continue
        seen.add(name);pending.extend(l[0] for l in links if l[2]==name)
    active_light_paths=[n for n in seen if nodes[n]['type']=='ShaderNodeLightPath']
    assert not active_light_paths and FIELD.PREFIX+'all rays background' in seen
    passes={}
    for name in A.STEMS:
        path=ev/'component_analysis/decoded_linear_gbrapf32le'/(name+'.f32')
        assert sha(path)==analysis['decode_records'][name]['decoded_sha256']
        passes[name]=np.memmap(path,dtype='<f4',mode='r',shape=(4,1280,720))
    core,_=A.validate_masks(passes)
    hood=json.loads((probe/'native_hood_normals_and_contact.json').read_text())
    hood_mask,_,membership=A.hood_membership(A.rgb(passes['position_xyz']),core,hood)
    assert membership==analysis['analysis']['hood_mask'] and hood_mask.sum()==17310
    angle,_,_=A.ray_geometry(A.rgb(passes['position_xyz']),A.rgb(passes['normal_xyz']),physics,pp)
    pics={name:np.asarray(Image.open(path).convert('RGB').resize((720,1280),Image.Resampling.LANCZOS),dtype=float)
          for name,path in [('reference',source_png),('D',old_png),('L',native_png)]}
    native=physics['camera'];matrix=np.array(native['matrix']);focal=1280*native['data']['lens']/36
    fw,right,up=-matrix[:3,2],matrix[:3,0],matrix[:3,1]
    shift=2*native['data']['shift_y']*(18/native['data']['lens'])
    edges=[]
    for x,y in [(5,100),(10,100),(20,100),(40,100),(60,100),(100,5),(100,20),(100,50),(710,100),(670,100)]:
        direction=fw+right*((x+.5-360)/focal)+up*((640-y-.5)/focal+shift)
        weight=FIELD.support_weight(direction,data)
        rgb={k:v[y-2:y+3,x-2:x+3].mean(axis=(0,1)).tolist() for k,v in pics.items()}
        edges.append({'native_pixel':[x,y],'weight':weight,'mean_5x5_display_RGB':rgb})
    luma=np.array([.2126,.7152,.0722]);thresholds={'display_Y_min':.65,'display_minRGB_over_maxRGB_min':.65,'reflected_SUN_angle_min_degrees':10.}
    pale={}
    masks={}
    for name in ('D','L'):
        rgb=pics[name]/255
        masks[name]=hood_mask & (rgb@luma>=.65) & (rgb.min(2)/np.maximum(rgb.max(2),1e-12)>=.65) & (angle>10.)
        pale[name]=A.mask_extent(masks[name])
    dmask=masks['D'];groups={n:A.rgb(passes['lightgroup_'+n]) for n in ('world','sun','other')}
    lobes=A.bsdf_radiance(lambda name:A.rgb(passes[name]))
    fixed={'pixels':int(dmask.sum()),'definition':'D actual display-pale outside10deg, measured on the same actual L native hood membership and ray geometry; camera/geometry agreement separately checked',
           'L_BSDF_marginal':A.energy_components(lobes,dmask),'L_light_origin_marginal':A.energy_components(groups,dmask),
           'display_RGB_mean':{k:v[dmask].mean(axis=0).tolist() for k,v in pics.items() if k!='reference'},
           'reference_pixel_average_not_used_because_source_camera_car_projection_differs':True}
    road_box=[440,1060,660,1240];x0,y0,x1,y1=road_box
    road={k:{'RGB_mean':v[y0:y1,x0:x1].mean(axis=(0,1)).tolist(),
             'display_Y_mean':float((v[y0:y1,x0:x1]@luma).mean())} for k,v in pics.items()}
    road['L_relative_to_D_Y']=road['L']['display_Y_mean']/road['D']['display_Y_mean']-1
    preserved={k:receipt['builder_metadata'][k]==old['builder_metadata'][k] for k in
               ['camera','campus_relative_camera_motion','day_light_refinement','campus_appearance',
                'clean_reflection_environment','clean_coat_refinement','vehicle_transform','palm_geometry']}
    old_env=old['builder_metadata']['clean_reflection_environment']
    new_env=receipt['builder_metadata']['clean_reflection_environment']
    env_diff={k:{'D':old_env.get(k),'L':new_env.get(k)} for k in set(old_env)|set(new_env)
              if old_env.get(k)!=new_env.get(k)}
    assert set(env_diff)=={'camera_branch_sha256_before','camera_branch_sha256_after'}
    before=receipt['scene_snapshot']['resources_before_save']['generated_images']['images']
    after=receipt['scene_snapshot']['resources_after_reopen']['generated_images']['images']
    bm={v['name']:v for v in before};am={v['name']:v for v in after};assert set(bm)==set(am)
    generated={n:all(bm[n][k]==am[n][k] for k in ('dimensions','decoded_float32_sha256','colorspace','alpha_mode')) for n in bm}
    assert all(generated.values())
    out={'schema':'ACTUAL_L290_SHARED_CAMPUS_FIELD_REVIEW_R01','run_id':49240592650,
         'source_commit':receipt['source']['git_sha'],'frame_zero_based':290,'timestamp_seconds':290/24,
         'artifact_integrity':[json.loads((ev/f'VERIFIED_ARTIFACT_{id}.json').read_text()) for id in (16740612942,16742285207)],
         'PNG':{'sha256':sha(native_png),'bytes':native_png.stat().st_size,'dimensions':[720,1280]},
         'reference':{'video_sha256':receipt['builder_metadata']['reference_sha256'],'PNG_sha256':sha(source_png),'exact_n_over24':True},
         'D_baseline':{'run_id':49224353182,'source_commit':old['source']['git_sha'],'PNG_sha256':sha(old_png)},
         'technical_checks':{'status':'PASS','all26_native_EXRs_verified_and_decoded':True,
            'component_analysis_sha256':sha(analysis_path),'native_capture_producer_sha256':pp['module_sha256'],
            'production_physics_fingerprint_sha256':pp['production_scene_fingerprint_sha256'],
            'active_world_LIGHT_PATH_nodes':active_light_paths,'active_all_rays_background_verified_from_captured_graph':True,
            'field_receipt':field,'retained_D_metadata':preserved,'generated_images_reopen_exact':generated,
            'D_to_L_coherent_prior_receipt_differences':env_diff,
            'D_to_L_coherent_prior_limit':'Only the two opaque camera-branch fingerprint strings differ. All other prior receipt fields and camera/palette/profile metadata agree; D has no component payload for an independent bytewise graph comparison. Interior visible-sky pixels separately agree at unit support.',
            'scene_reopen_status':receipt['scene_snapshot']['status'],'Blender_run_locally':False,'scene_archive_downloaded':False},
         'actual_edge_witnesses':edges,'edge_cause':'The3-degree inward angular feather exposes the prior inside actual visible frustum edges. Plateau interior returns to retained camera RGB. It is a support-boundary error, not a material, denoising or compositor diagnosis.',
         'actual_hood':{'membership':membership,'display_pale_thresholds':thresholds,'display_pale_outside10_counts':pale,
            'fixed_D_pale_region_in_L':fixed,'component_regions':analysis['analysis']['regions'],
            'marginal_light_and_BSDF_fractions_must_not_be_multiplied':True},
         'road_patch':{'native_box_xyxy_exclusive':road_box,'values':road,'display_values_are_not_radiance_or_similarity_scores':True,
                       'source_patch_is_semantic_foreground_diagnostic_not_a_calibrated_world_correspondence':True},
         'actual_visual_review':{'status':'REJECT','private_full_and_hood_boards_viewed':True,
            'findings':['Broad pale hood reflection is reduced versus D and central/left paint is visibly redder; this useful change is retained for the next support correction.',
                        'Compact bright right hood glint remains. Native SUN-aligned glint is overwhelmingly explicit SUN; do not change coat/IOR to remove it.',
                        'Clear rectangular pale borders are visible on top and both sides of the sky. This is the same inward-support failure already rejected in S08 K.',
                        'Road and facade illumination remain close to D. Both remain cooler/less golden than source; no exposure compensation is introduced.',
                        'Source/native windshield, car shape/pose, macro cloud distribution, building layout and title details remain separate quality gaps. Actor absence is expected in the current environment candidate.'],
            'visual_pass':False,'motion_pass':False,'similarity90percent_claimed':False},
         'next_authorized_scope':'Reuse the S08 outward plateau/apron method with exact S15 camera union and effective native shutter, same RGB/cloud/SUN/paint and one world field; new isolated helper only.',
         'private_boards':[str(ev/'PRIVATE_SOURCE_D_L_TRIPLE_F000290.jpg'),str(ev/'PRIVATE_HOOD_SOURCE_D_L_F000290.jpg')]}
    target=repo/'car_references/qa/shared_sky_r13/ACTUAL_L290_REVIEW.json';target.write_text(json.dumps(out,indent=2)+'\n')
    copied=target.with_name('L290_NATIVE_COMPONENT_ANALYSIS.json');shutil.copyfile(analysis_path,copied)
    print(json.dumps({'review':str(target),'review_sha256':sha(target),'analysis_sha256':sha(copied),
                     'road':road,'pale':pale,'edges':edges,'D_equal':preserved},indent=2))


if __name__=='__main__':main()
