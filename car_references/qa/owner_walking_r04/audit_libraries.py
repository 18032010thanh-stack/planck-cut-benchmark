"""Pure source coverage, path and component checks; no Blender or native pass."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from collections import Counter
from car_references.characters import owner_walking_library_r04 as library
from car_references.characters import owner_pose_library_r03 as owner
from car_references.characters.owner_walking_tracks_r04 import row_at,DATA_SHA256
from car_references.characters.native_candidate import _point
from car_references.characters.production_r03 import inspect_frame_coverage
from car_references.characters.timeline_r03 import expected_full_timeline,resolve_visible_roles
from car_references.qa.companion_buyer_r03.audit_libraries import sampled_subpaths,strict_crossings


def inside(point,polygon):
    x,y=point;result=False
    for a,b in zip(polygon,polygon[1:]):
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:result=not result
    return result


def audit():
    root=Path(__file__).resolve().parents[3];directory=root/'car_references/characters'
    raw=(directory/'OWNER_WALKING_SOURCE_TRACKS_R04.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==DATA_SHA256
    paths=set();contours=0;refs=set();heads=set();maximum_composition_error=0.;body_p95=[];head_p95=[];part_disagreement=[]
    for frame in range(36,70):
        spec=library.get_pose_spec('V01_S03',frame);assert spec and owner.get_pose_spec('V01_S03',frame)
        assert not any(spec[k] for k in ('native_visual_pass','native_motion_pass','native_contact_binding_checked'))
        row=row_at(frame);body=spec['measured_placement'];head=spec['component_source_transforms']['head_in_body_coordinates']
        assert spec['placement_evidence']['frame']==frame and spec['source_sha256']==library.SOURCE_SHA256
        assert spec['frames'][0]<=frame<=spec['frames'][1] and 'native_parent_anchor' not in spec
        for p in ((230,410),(280,450),(264,478),(248,454)):
            error=math.dist(_point(_point(p,head),body),_point(p,row['head_placement']))
            maximum_composition_error=max(maximum_composition_error,error);assert error<1e-9
        if frame==row['body_reference_frame']:
            assert body['scale']==1 and body['rotation_degrees']==0 and body['translation_canvas']==[0.,0.]
        drawings=spec['factory']();groups={r['group'] for r in drawings};assert {'head','face','body','collar','neck'}<=groups
        assert len({r['name'] for r in drawings})==len(drawings)
        skin=[]
        for item in drawings:
            assert item['color'] in spec['palette'] and item['outline_width']>=0
            sampled=sampled_subpaths(item['path'])
            if not item['stroke']:
                assert len(sampled)==1 and sampled[0][0]==sampled[0][-1]
                if item['path'] not in paths:
                    assert not strict_crossings(sampled[0]),(frame,item['name']);paths.add(item['path'])
                if item['group']=='head' and item['color'] in ('skin','skin_shade'):skin+=sampled
        for eye in spec['eye_centres_canvas'].values():assert any(inside(eye,p) for p in skin),(frame,eye)
        for landmark,group in spec['contact_groups'].items():assert group in groups and landmark in spec['contact_landmarks_canvas'] and landmark in spec['contact_layers']
        if frame<63:assert not spec['contact_groups'] and spec['contact_binding_status']=='NO_VISIBLE_SURFACE_CONTACT'
        elif frame<67:assert spec['depth_policy']=='BEHIND_REAL_PHONE_CASE_FOR_SOURCE_DOF' and 'single_visible_sole' not in spec
        else:
            assert spec['contact_binding_status']=='NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE'
            assert spec['native_plane_contacts'][0]['landmark']=='phone_finger_back'
            assert spec['ground_source_evidence']['far_sole']['contact_claimed'] is False
        assert not inspect_frame_coverage(frame,'V01_S03')['missing']
        refs.add(row['body_reference_frame']);heads.add(row['head_reference_frame']);contours+=len(drawings)
        body_p95.append(row['body_source_boundary']['edge_p95_canvas']);head_p95.append(row['head_source_boundary']['edge_p95_canvas'])
        part_disagreement.extend(v['body_component_disagreement_canvas'] for v in row['independent_late_parts'])
    assert refs=={40,47,52,56,60,66,67} and heads=={40,47,66,67}
    for frame in (35,70,50.5,True):assert library.get_pose_spec('V01_S03',frame) is None
    assert library.get_pose_spec('V01_S04',50) is None
    for frame in range(15,36):
        t=resolve_visible_roles(frame,'V01_S02');assert not t['roles'] and t['intentional_actor_absence']
        assert t['source_occlusion_evidence']['drawing_required'] is False and t['physical_driver_absence_inferred'] is False
    for frame in range(249,262):assert not inspect_frame_coverage(frame,'V01_S13')['missing']
    coverage=[inspect_frame_coverage(r['frame'],r['shot_id']) for r in expected_full_timeline()]
    missing=[r for r in coverage if r['missing']]
    result={'schema':'CAR_V01_S03_SOURCE_LIBRARY_PREFLIGHT_R04','pure_checks_passed':True,
        'source_frames':list(range(36,70)),'body_families':sorted(refs),'skull_views':sorted(heads),
        'contours_across34frames':contours,'unique_transformed_filled_paths':len(paths),'sampled_crossings':0,
        'cubic_check':'24 subdivisions per cubic; not analytic simplicity proof','eyes_inside_authored_skin':True,
        'head_transform_composition_error_max_canvas':maximum_composition_error,
        'body_source_boundary_p95_max_canvas':max(body_p95),'head_source_boundary_p95_max_canvas':max(head_p95),
        'independent_late_hand_or_sole_placement_disagreement_max_canvas':max(part_disagreement),
        'explicit_source_absence_S02_frames':list(range(15,36)),'new_source_cabin_S13_frames':list(range(249,262)),
        'native_anatomy_gaze_contact_pass':False,'native_motion_pass':False,'production_activation':False,'full_video_qa_rounds':0,
        'source_coverage_total_native_shot_components':len(coverage),'source_ready_native_shot_components':len(coverage)-len(missing),
        'missing_source_components_by_shot':dict(Counter(r['shot_id'] for r in missing)),
        'intentional_absence_components':sum(r['timeline']['intentional_actor_absence'] for r in coverage),
        'numeric_source_evidence_sha256':DATA_SHA256,'local_Blender_execution':False,'source_raster_or_generated_image_embedded':False}
    Path(__file__).with_name('SOURCE_COVERAGE.json').write_text(json.dumps({'schema':'CAR_V01_SOURCE_COVERAGE_AT_S03_R04','source_only_not_native_acceptance':True,'rows':coverage},indent=2)+'\n')
    return result


if __name__=='__main__':
    result=audit();Path(__file__).with_name('PURE_AUDIT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
