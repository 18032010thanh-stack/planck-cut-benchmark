"""S01 source-library checks, without Blender or any artwork raster render.

Checks address real failure modes: gaps at the cuff/shoulder, contact points
outside their own artwork, compound/crossed fills, double placement and an
unintended second visible arm. They cannot certify 3D anatomy or rim contact.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from car_references.characters import owner_opening_library_r04 as library
from car_references.characters import owner_opening_tracks_r04 as tracks
from car_references.characters.owner_pose_library_r03 import (
    s01_expression_at,s01_profile_body,s01_profile_face)
from car_references.characters.native_candidate import _point,transform_path
from car_references.qa.owner_cabin_r03.audit_cabin_library import (
    _path,_inside,_cross,_crossings)


def _digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


def _overlaps(a,b):
    if any(_inside(p,b) for p in a[:-1]) or any(_inside(p,a) for p in b[:-1]):
        return True
    return any(_cross(p,q,r)*_cross(p,q,s)<-1e-8
               and _cross(r,s,p)*_cross(r,s,q)<-1e-8
               for p,q in zip(a,a[1:]) for r,s in zip(b,b[1:]))


def audit():
    evidence_path = Path(__file__).with_name('SOURCE_COMPONENT_MEASUREMENTS.json')
    evidence = json.loads(evidence_path.read_text())
    assert hashlib.sha256(evidence_path.read_bytes()).hexdigest() == tracks.SOURCE_EVIDENCE_SHA256
    assert evidence['source_video_sha256'] == library.SOURCE_SHA256 == tracks.SOURCE_SHA256
    assert evidence['source_frames_reviewed'] == list(range(15))
    assert evidence['source_view_hand_count'] == 1
    assert evidence['source_pixels_in_repo'] is False
    assert evidence['runtime_external_source_files_required'] is False
    rows_by_frame={};records=[];fill_count=stroke_count=0;face_states=set();negative=0
    retained_body=[r for r in s01_profile_body() if r['group'] not in library._REMOVED_GROUPS]
    for frame in range(15):
        spec=library.get_pose_spec('V01_S01',frame)
        assert spec and spec['frames'] == [0,14] and spec['reference_frame'] == 6
        assert spec['native_parent_anchor'] == 'V01_E46_ROOT' and spec['depth_anchor'] == 'driver_seat'
        assert spec['source_visible_hand_count'] == 1
        assert spec['wrapped_finger_fragment_count'] == (3 if frame<=8 else 0)
        assert spec['contact_binding_status'] == 'EXPLICIT_NATIVE_PLANE_CONTACTS'
        for key in ('native_arm_segment_lengths_checked','native_contact_binding_checked',
                    'contact_pass','native_visual_pass','native_motion_pass','production_activation'):
            assert spec[key] is False
        outer=spec['measured_placement'];head=spec['source_head_component_placement']
        assert outer == {'scale':1.,'rotation_degrees':0.,'translation_canvas':[0.,0.],
                         'pivot_canvas':spec['head_pivot']}
        assert spec['source_component_curves_already_in_frame_canvas'] is True
        assert head == tracks.head_placement_at(frame)
        assert head['scale']>0 and head['rotation_degrees'] == 0
        if frame == 6:
            assert head['scale'] == 1 and head['translation_canvas'] == [0.,0.]
        measured=evidence['head_tracks'][str(frame)];receipt=spec['placement_evidence']
        assert receipt['frame'] == frame and receipt['source_sha256'] == library.SOURCE_SHA256
        assert receipt['source_jpeg_sha256'] == measured['source_jpeg_sha256']
        assert receipt['outer_placement_is_identity_to_avoid_double_transform'] is True
        assert receipt['native_placement_checked'] is False
        assert measured['expression'] == s01_expression_at(frame) == receipt['expression']
        face_states.add(tuple(s01_expression_at(frame).items()))
        # These are observed registration features, not claims about the
        # extrema of an already accepted final head contour.
        assert abs(_point([294.,414.],head)[0]-measured['source_profile_nose_x'])<1e-8
        assert abs(_point([400.,414.],head)[0]-measured['source_profile_rear_x'])<1e-8
        assert abs(_point([294.,414.],head)[1]-measured['source_forehead_top_y'])<1e-8
        rows=spec['factory']();rows_by_frame[frame]=rows
        assert rows and len({r['name'] for r in rows}) == len(rows)
        assert not library._REMOVED_GROUPS & {r['group'] for r in rows}
        assert all(r['color'] in spec['palette'] for r in rows)
        assert spec['palette'] == library.S01_PALETTE
        # Only the old unaccepted arm/grip is replaced. Every retained
        # head/neck/torso/collar/face uses the explicit uniform head track.
        retained_expected=[]
        for row in retained_body+s01_profile_face(frame):
            current=dict(row)
            current['path']=transform_path(row['path'],**head)
            current['outline_width']*=head['scale']
            retained_expected.append(current)
        names={r['name'] for r in retained_expected}
        assert [r for r in rows if r['name'] in names] == retained_expected
        fills={};by_group={}
        for row in rows:
            points=_path(row['path'])
            assert math.isfinite(row['layer']) and math.isfinite(row['outline_width']) and row['outline_width']>=0
            if row['stroke']:
                stroke_count+=1
                assert row['outline_width']>0
            else:
                fill_count+=1
                assert points[0] == points[-1] and row['path'].endswith('Z')
                area=.5*sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points,points[1:]))
                assert abs(area)>1e-6 and not _crossings(points),(frame,row['name'])
                fills[row['name']]=points
                by_group.setdefault(row['group'],[]).append(points)
        head_skin=[fills[r['name']] for r in rows if not r['stroke'] and r['group']=='head' and r['color']=='skin']
        assert len(spec['eye_centres_canvas']) == 1
        for point in spec['eye_centres_canvas'].values():
            assert any(_inside(point,p) for p in head_skin)
        links=[('S01 source single-grip camera-facing palm','S01 measured black cuff opening'),
               ('S01 measured sleeve source contour','S01 measured black cuff opening'),
               ('S01 measured sleeve source contour','S01 hoodie torso behind door')]
        assert all(_overlaps(fills[a],fills[b]) for a,b in links),frame
        contacts=spec['contact_landmarks_canvas']
        assert len(contacts) == (2 if frame<=8 else 1)
        assert {c['landmark'] for c in spec['native_plane_contacts']} == set(contacts)
        for contact in spec['native_plane_contacts']:
            point=contacts[contact['landmark']];group=contact['group']
            assert group == spec['contact_groups'][contact['landmark']]
            assert any(_inside(point,p) for p in by_group[group]),(frame,contact['landmark'])
            assert contact['clearance_m'] == .0015
            assert contact['surface'] == {'owner_root':'V01_E46_ROOT','source_part_contains':'/steering-wheel-rim_'}
        joints=spec['source_arm_landmarks_canvas'];elbow=joints['elbow']
        upper=[joints['shoulder'][k]-elbow[k] for k in (0,1)]
        fore=[joints['wrist'][k]-elbow[k] for k in (0,1)]
        length_u=math.hypot(*upper);length_f=math.hypot(*fore)
        angle=math.degrees(math.acos(max(-1.,min(1.,sum(a*b for a,b in zip(upper,fore))/length_u/length_f))))
        records.append({'frame':frame,'drawing_id':spec['drawing_id'],'artwork_sha256':_digest(rows),
            'source_jpeg_sha256':receipt['source_jpeg_sha256'],'expression':s01_expression_at(frame),
            'head_uniform_similarity':head,'outer_placement':outer,
            'retained_foundation_contours':len(retained_expected),'total_contours':len(rows),
            'wrapped_fingertip_fragments':spec['wrapped_finger_fragment_count'],
            'candidate_native_rim_contacts':contacts,
            'projected_cuff_palm_sleeve_torso_overlap':True,
            'source_projected_arm_joint_annotations':joints,
            'projected_upper_arm_length_canvas':length_u,'projected_forearm_length_canvas':length_f,
            'projected_elbow_angle_degrees':angle,'projected_values_are_not_3D_anatomy_validation':True})
    assert len(face_states) == 5 and len({_digest(r) for r in rows_by_frame.values()}) == 15
    for value in (True,False,float('nan'),float('inf'),-1,15,6.5,'6',None):
        assert library.get_pose_spec('V01_S01',value) is None
        negative+=1
        for callback in (tracks.head_placement_at,tracks.wrapped_fingers_at,tracks.receipt_at,library.drawing_at):
            try:callback(value)
            except ValueError:negative+=1
            else:raise AssertionError('Unsupported S01 input accepted')
    assert library.get_pose_spec('V01_S02',6) is None
    negative+=1
    # Public return values cannot mutate the next source frame or its palette.
    first=library.get_pose_spec('V01_S01',6);first['palette']['skin']='000000'
    first['source_head_component_placement']['translation_canvas'][0]=900
    rows=first['factory']();rows[0]['path']='M 0 0 Z'
    assert library.get_pose_spec('V01_S01',6)['palette']['skin']=='D9AF9F'
    assert tracks.head_placement_at(6)['translation_canvas']==[0.,0.]
    assert library.drawing_at(6)[0]['path'] != 'M 0 0 Z'
    original_pin=tracks.FOUNDATION_DATA_SHA256
    library._retained_foundation.cache_clear();tracks.FOUNDATION_DATA_SHA256='wrong'
    try:
        try:library.drawing_at(6)
        except RuntimeError:negative+=1
        else:raise AssertionError('Changed S01 foundation accepted')
    finally:
        tracks.FOUNDATION_DATA_SHA256=original_pin
        library._retained_foundation.cache_clear()
    library.drawing_at(6)
    assert 'bpy' not in sys.modules
    modules=[Path(library.__file__),Path(tracks.__file__)]
    return {'schema':'CAR_OWNER_S01_SOURCE_COMPONENT_LIBRARY_PURE_PREFLIGHT_R04',
        'passed':True,'source_video_sha256':library.SOURCE_SHA256,
        'modules':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in modules},
        'numeric_provenance_sha256':tracks.SOURCE_EVIDENCE_SHA256,
        'foundation_data_sha256':tracks.FOUNDATION_DATA_SHA256,
        'unique_source_frames_reviewed':15,'source_ready_visible_frames':15,
        'previously_canonical_only_frame':6,'additional_visible_frames_covered':14,
        'authored_arm_grip_component_keyframes':library.AVAILABLE_CANONICAL_FRAMES,
        'retained_head_torso_canonical_frame':6,'existing_expression_states_reused':len(face_states),
        'resolved_per_frame_drawings':15,'all_source_curves_preplaced_outer_identity':True,
        'filled_paths_checked':fill_count,'stroke_paths_checked':stroke_count,
        'sampled_fill_self_crossings':0,
        'sampled_check_limit':'32 segments per cubic; catches strict sampled crossings and projected gaps, not exact topology or native 3D anatomy.',
        'projected_cuff_and_shoulder_connections_all15':True,
        'all_contact_annotations_inside_own_authored_fill':True,
        'eyes_inside_authored_profile_skin':True,'one_source_visible_hand_no_second_arm':True,
        'unsupported_or_changed_foundation_checks':negative,
        'returned_containers_isolated':True,'frame_records':records,
        'runtime_source_pixels_or_provenance_JSON_required':False,
        'native_contact_bindings_checked':False,'native_arm_segment_lengths_checked':False,
        'native_rim_whole_hand_collision_checked':False,'native_occlusion_checked':False,
        'native_frames_built_or_rendered':0,'local_Blender_execution':False,
        'local_artwork_raster_render':False,'AI_generated_images':False,
        'native_visual_pass':False,'native_motion_pass':False,'production_activation':False,
        'full_video_QA_rounds':0}


if __name__ == '__main__':
    report=audit()
    target=Path(__file__).with_name('PURE_PREFLIGHT.json')
    target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('passed','source_ready_visible_frames',
        'authored_arm_grip_component_keyframes','existing_expression_states_reused',
        'filled_paths_checked','stroke_paths_checked','unsupported_or_changed_foundation_checks',
        'native_frames_built_or_rendered')},indent=2))
