"""Pure S05 source/path/transform/contact-schema audit, no Blender execution."""
from __future__ import annotations
import json,hashlib,math
from pathlib import Path
from collections import Counter
from car_references.characters import owner_photo_library_r04 as library
from car_references.characters.owner_photo_tracks_r04 import row_at,DATA_SHA256
from car_references.characters.native_candidate import _point
from car_references.characters.production_r03 import inspect_frame_coverage
from car_references.characters.timeline_r03 import expected_full_timeline
from car_references.qa.companion_buyer_r03.audit_libraries import sampled_subpaths,strict_crossings


def audit():
    root=Path(__file__).resolve().parents[3];directory=root/'car_references/characters'
    assert hashlib.sha256((directory/'OWNER_PHOTO_SOURCE_TRACKS_R04.json').read_bytes()).hexdigest()==DATA_SHA256
    paths=set();count=0;composition=0.;neck_disagreement=0.
    for frame in range(95,108):
        spec=library.get_pose_spec('V01_S05',frame);row=row_at(frame);assert spec and not inspect_frame_coverage(frame,'V01_S05')['missing']
        assert all(spec[k] is False for k in ('native_visual_pass','native_motion_pass','native_contact_binding_checked'))
        assert spec['exclude_from_phone_capture'] and not spec['eye_centres_canvas'] and 'native_parent_anchor' not in spec
        assert spec['contact_binding_status']=='NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE'
        assert spec['native_plane_contacts'][0]['mesh_name']=='V01 HANDHELD PHONE screen'
        assert spec['ground_source_evidence']['far_sole']['contact_claimed'] is False
        body=spec['measured_placement'];transforms=spec['component_source_transforms']['in_lower_body_coordinates']
        for name,field in (('head','head_from102_placement'),('torso','torso_from102_placement'),('thumb','thumb_global_placement')):
            for p in ((37,365),(45,436),(98,471),(50,580)):
                error=math.dist(_point(_point(p,transforms[name]),body),_point(p,row[field]));composition=max(composition,error);assert error<1e-9
        neck_disagreement=max(neck_disagreement,math.dist(_point([45,436],row['head_from102_placement']),_point([45,436],row['torso_from102_placement'])))
        if frame in (95,102):assert body['scale']==1 and body['rotation_degrees']==0 and body['translation_canvas']==[0.,0.]
        drawings=spec['factory']();assert len({r['name']for r in drawings})==len(drawings)
        groups={r['group']for r in drawings};assert {'head','body','near_leg','near_foot','phone_fingers_near'}<=groups
        for name,group in spec['contact_groups'].items():assert group in groups and name in spec['contact_landmarks_canvas'] and name in spec['contact_layers']
        for r in drawings:
            assert r['color'] in spec['palette'];p=sampled_subpaths(r['path'])
            if not r['stroke'] and r['path'] not in paths:
                assert len(p)==1 and p[0][0]==p[0][-1] and not strict_crossings(p[0]),r['name'];paths.add(r['path'])
        count+=len(drawings)
    for f in (94,108,95.5,True):assert library.get_pose_spec('V01_S05',f) is None
    assert library.get_pose_spec('V01_S06',102) is None
    timeline=expected_full_timeline();coverage=[inspect_frame_coverage(r['frame'],r['shot_id']) for r in timeline];missing=[r for r in coverage if r['missing']]
    result={'schema':'CAR_S05_SOURCE_LIBRARY_PREFLIGHT_R04','pure_checks_passed':True,'source_frames':list(range(95,108)),
        'lower_body_canonical_frames':[95,102],'rear_head_and_torso_reference_frame':102,'unique_transformed_filled_paths':len(paths),
        'contours_across13frames':count,'strict_sampled_fill_crossings':0,'curve_check':'24 subdivisions per cubic, not analytic proof',
        'component_composition_error_max_canvas':composition,'rear_neck_component_registration_disagreement_max_canvas':neck_disagreement,
        'native_shot_components':len(coverage),'source_ready_components':len(coverage)-len(missing),
        'missing_by_shot':dict(Counter(r['shot_id']for r in missing)),
        'single_visible_sole_and_separate_phone_binding_declared':True,'native_support_or_hand_contact_checked':False,
        'native_anatomy_visual_pass':False,'native_motion_pass':False,'production_activation':False,'local_Blender_execution':False,
        'source_raster_or_generated_image_embedded':False,'source_data_sha256':DATA_SHA256}
    return result


if __name__=='__main__':
    result=audit();Path(__file__).with_name('PURE_AUDIT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
