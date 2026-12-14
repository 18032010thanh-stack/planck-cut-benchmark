"""Pure checks for closed paths, source scopes and single-application motion.

This audit neither imports Blender nor awards anatomy/contact/motion passes.
"""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from car_references.characters import owner_standing_phone_r04 as library
from car_references.characters import owner_pose_library_r03 as owner
from car_references.characters.owner_standing_phone_tracks_r04 import DATA_SHA256,row_at
from car_references.characters.native_candidate import _point
from car_references.qa.companion_buyer_r03.audit_libraries import sampled_subpaths,strict_crossings


def audit():
    root=Path(__file__).resolve().parents[3];directory=root/'car_references/characters'
    raw=(directory/'OWNER_STANDING_PHONE_SOURCE_TRACKS_R04.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==DATA_SHA256
    coverage=[];paths=set();drawings=set();crossings=[];maximum_composition_error=0.;maximum_hand_disagreement=0.
    refs=set();contours=0
    for frame in range(70,95):
        spec=library.get_pose_spec('V01_S04',frame);assert spec and owner.get_pose_spec('V01_S04',frame)
        assert not spec['native_visual_pass'] and not spec['native_motion_pass'] and not spec['native_contact_binding_checked']
        assert spec['placement_evidence']['frame']==frame and spec['placement_evidence']['source_sha256']==library.SOURCE_SHA256
        assert spec['placement_evidence']['all_source_frames_directly_inspected'] and not spec['placement_evidence']['native_placement_checked']
        assert spec['source_exposure']['body'][0]<=frame<=spec['source_exposure']['body'][1]
        assert 'native_parent_anchor' not in spec
        b=spec['measured_placement'];h=spec['component_source_transforms']['head_from_base73_in_body_coordinates'];a=row_at(frame)['head_placement']
        assert all(math.isfinite(v['scale']) and v['scale']>0 for v in (a,b,h))
        for point in ((204,416),(236,395),(274,435),(245,477),(227,448),(251,443)):
            error=math.dist(_point(_point(point,h),b),_point(point,a));maximum_composition_error=max(maximum_composition_error,error)
            assert error<1e-9
        if frame==spec['reference_frame']:
            assert b['scale']==1. and b['rotation_degrees']==0. and b['translation_canvas']==[0.,0.]
        rows=spec['factory']();assert len({r['name'] for r in rows})==len(rows)
        groups={r['group'] for r in rows};assert {'head','face','phone_arm','phone_fingers_near'}<=groups
        for name,group in spec['contact_groups'].items():
            assert group in groups and name in spec['contact_landmarks_canvas'] and name in spec['contact_layers']
        assert spec['contact_binding_status']=='NATIVE_PHONE_PLANE_CANDIDATE_R02'
        assert spec['depth_policy']=='BEHIND_REAL_PHONE_CASE_FOR_SOURCE_DOF'
        for row in rows:
            assert row['color'] in spec['palette'];assert row['outline_width']>=0
            if not row['stroke'] and row['path'] not in paths:
                sampled=sampled_subpaths(row['path']);assert len(sampled)==1 and sampled[0][0]==sampled[0][-1]
                findings=strict_crossings(sampled[0]);paths.add(row['path'])
                if findings:crossings.append({'frame':frame,'name':row['name'],'segments':findings})
        contours+=len(rows);drawings.add(spec['drawing_id']);refs.add(spec['reference_frame'])
        maximum_hand_disagreement=max(maximum_hand_disagreement,spec['placement_evidence']['body_hand_registration_disagreement_canvas'])
        coverage.append(frame)
    assert not crossings
    assert refs=={73,78,84,92,93}
    for frame in (69,95,73.5,True):assert library.get_pose_spec('V01_S04',frame) is None
    assert library.get_pose_spec('V01_S05',73) is None
    for frame,state in ((71,'wide_white_grin'),(72,'narrow_toothy_grin'),(76,'narrow_toothy_grin'),(77,'wide_white_grin'),(82,'wide_white_grin'),(83,'narrow_toothy_grin'),(85,'small_speech_open'),(87,'narrow_toothy_grin'),(89,'wide_white_grin'),(91,'closed'),(93,'narrow_toothy_grin')):
        assert library.expression_at(frame)['mouth']==state
    files=['owner_standing_phone_r04.py','owner_standing_phone_components_r04.py','owner_standing_phone_tracks_r04.py','OWNER_STANDING_PHONE_SOURCE_TRACKS_R04.json','owner_pose_library_r03.py','timeline_r03.py','V01_EXPOSURE_R01.json']
    return {'schema':'CAR_V01_S04_PURE_LIBRARY_PREFLIGHT_R04','pure_checks_passed':True,'source_frames':coverage,
            'source_video_sha256':library.SOURCE_SHA256,'source_body_families':sorted(refs),
            'hand_authored_body_families':5,'retained_skull_templates':1,'eye_brow_states':4,'mouth_states':4,
            'per_frame_component_transform_records':25,'contours_across_all_frames':contours,
            'unique_transformed_filled_paths_checked':len(paths),'strict_sampled_fill_crossings':0,
            'cubic_crossing_check':'24 subdivisions per cubic; not exact-curve proof',
            'head_B_inverse_A_composition_max_error_canvas':maximum_composition_error,
            'independent_hand_fit_disagreement_max_canvas':maximum_hand_disagreement,
            'source_raster_or_generated_image_embedded':False,'runtime_source_tracks_embedded_in_versioned_python':True,
            'unsupported_frame_and_shot_rejected':True,'native_camera_and_phone_objects_modified_by_library':False,
            'native_visual_pass':False,'native_motion_pass':False,'native_anatomy_gaze_or_contact_pass':False,
            'full_video_qa_rounds':0,'local_Blender_execution':False,
            'files':{name:hashlib.sha256((directory/name).read_bytes()).hexdigest() for name in files}}


if __name__=='__main__':
    data=audit();path=Path(__file__).with_name('PURE_AUDIT.json');path.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({k:data[k] for k in ('pure_checks_passed','source_body_families','contours_across_all_frames','unique_transformed_filled_paths_checked','head_B_inverse_A_composition_max_error_canvas','independent_hand_fit_disagreement_max_canvas')},indent=2))
