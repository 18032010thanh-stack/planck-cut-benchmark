"""Pure source-coordinate and native-phone audit; never executes Blender.

Run from any directory with Python, NumPy and SciPy. Source images are not
inputs to this public audit and are not distributed. The separate static
input contains measured coordinates, accepted/rejected tracks and provenance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'qa')]
from video01 import photo_return_camera_motion as candidate
from video01 import photo_return_refinement as inherited
from video01 import photo_phone_refinement as phone
from native_photo_phone_projection import native_geometry, project_world, contour_residual
from audit_v01_photo_phone_numeric import ray_surface


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def residual(rows, slope, principal=(540., 960.), hold=384.):
    out = []
    principal = np.asarray(principal)
    for row in rows:
        ratio = ((1.+slope*(min(row['frame'], hold)-343.))
                 /(1.+slope*(min(row['anchor'], hold)-343.)))
        predicted = principal+(np.asarray(row['anchor_center'])-principal)*ratio
        out.append(predicted-np.asarray(row['matched_center']))
    return np.asarray(out)


def statistics(values):
    values = np.asarray(values)
    return {'component_RMS_px1080': float(np.sqrt(np.mean(values*values))),
            'max_point_distance_px1080': float(np.linalg.norm(values, axis=1).max())}


def world_projection(points, state, frame):
    world = np.asarray(points)@np.asarray(state['rotation']).T+state['position']
    basis = candidate.camera_basis(frame)
    depth = (world-basis['origin'])@basis['forward']
    return world, candidate.project_native(world, frame), depth


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--phone', type=Path, default=ROOT/'assets/decoded/smartphone.glb')
    parser.add_argument('--output', type=Path, default=ROOT/'qa/V01_R12_RETURN_CAMERA_NUMERIC_AUDIT.json')
    args = parser.parse_args()
    input_path = ROOT/'qa/V01_R12_RETURN_CAMERA_STATIC_INPUT.json'
    source = json.loads(input_path.read_text())
    train = [r for r in source['rows'] if r['split'] == 'training']
    heldout = [r for r in source['rows'] if r['split'] == 'heldout']
    assert len(train) == 27 and len(heldout) == 51
    fit = least_squares(lambda p: residual(train, p[0]).ravel(), [-.0078],
                        bounds=([-.012], [-.003]), loss='soft_l1', f_scale=.5)
    slope = float(fit.x[0])
    assert abs(slope-candidate.RELATIVE_SCALE_PER_FRAME) < 1e-10
    free = source['free_principal_comparator']
    fixed = {'training': statistics(residual(train, slope)),
             'heldout': statistics(residual(heldout, slope)),
             'all': statistics(residual(source['rows'], slope))}
    free_stats = {'training': statistics(residual(train, free['slope'], free['principal'])),
                  'heldout': statistics(residual(heldout, free['slope'], free['principal']))}
    assert fixed['heldout']['component_RMS_px1080'] < free_stats['heldout']['component_RMS_px1080']
    camera_rows = []
    for frame in range(335, 393):
        pose = candidate.camera_pose(frame)
        basis = candidate.camera_basis(frame)
        # Points at disparate depths obey the same optical scale. This
        # distinguishes focal reconstruction from moving scenery or a dolly.
        points = []
        for depth in (.3, 8., 26., 70., 625.):
            for x, y in ((.1, -.2), (-.3, .1), (.2, .3)):
                points.append(basis['origin']+depth*(basis['forward']+x*basis['right']+y*basis['up']))
        baseline = candidate.project_native(points, 343)
        target = candidate.project_native(points, frame)
        exact = np.array((540.,960.))+(baseline-(540.,960.))*candidate.relative_scale(frame)
        assert np.max(np.abs(target-exact)) < 2e-10
        evidence = [r for r in source['rows'] if r['frame'] == frame]
        row = {'frame': frame, 'lens_mm': pose['lens'], 'scale_from_F343': pose['relative_scale'],
               'location_world_m': list(pose['location']), 'target_world_m': list(pose['target']),
               'roll_radians': pose['roll'], 'shift_x': 0., 'shift_y': 0.,
               'source_valid_track_count': len(evidence),
               'uniform_projection_depth_range_m': [.3,625.],
               'max_common_scale_projection_error_px1080': float(np.max(np.abs(target-exact)))}
        if evidence:
            row['source_residual'] = statistics(residual(evidence, slope))
        camera_rows.append(row)
    old_anchor = inherited.camera_pose(343)
    new_anchor = candidate.camera_pose(343)
    for key in ('location','target','lens','roll','shift_y'):
        assert old_anchor[key] == new_anchor[key], key
    # Runtime guard excludes adjacent contexts; no reset is inserted at387.
    rejected = []
    for frame in (334,393,True,float('nan'),float('inf')):
        try:
            candidate.camera_pose(frame)
        except ValueError:
            rejected.append(str(frame))
        else:
            raise RuntimeError('Out-of-scope camera accepted')
    assert candidate.camera_pose(386)['lens'] == candidate.camera_pose(387)['lens'] == candidate.camera_pose(392)['lens']

    native = native_geometry(args.phone)
    vertices = native['body']['vertices']
    points = np.asarray(candidate.RIGID_RETARGET_POINTS)
    source_phone = json.loads((ROOT/'qa/V01_R12_PHOTO_PHONE_FIT_INPUT.json').read_text())
    # First47 entries are the exact XZ hull points of the existing body;
    # remaining14 lie on its existing UI plane and carry no reference pixels.
    body_landmark_error = np.min(np.linalg.norm(points[:47,None,:]-vertices[None,:,:],axis=2),axis=1)
    assert body_landmark_error.max() < 1e-12
    rows = []
    poses = {}
    for frame in range(354,393):
        old = phone.phone_pose(frame)
        state = candidate.retarget_phone_pose(frame, old)
        again = candidate.retarget_phone_pose(frame, old)
        assert np.array_equal(state['rotation'], again['rotation'])
        assert np.array_equal(state['position'], again['position'])
        rotation = np.asarray(state['rotation'])
        assert np.max(abs(rotation.T@rotation-np.eye(3))) < 1e-9
        assert abs(np.linalg.det(rotation)-1.) < 1e-9
        world, pixels, depth = world_projection(vertices, state, frame)
        _, old_pixels, _ = project_world(vertices, frame, phone)
        _, ui_pixels, _ = world_projection(points[47:], state, frame)
        _, old_ui_pixels, _ = project_world(points[47:], frame, phone)
        ui_visible = ((old_ui_pixels[:,0] >= 0)&(old_ui_pixels[:,0] <=1080)
                      &(old_ui_pixels[:,1] >=0)&(old_ui_pixels[:,1] <=1920))
        row = {'frame': frame, 'visible_in_beauty': state['visible_in_beauty'],
               'source_pose_frame': state['source_pose_frame'], 'white_mix': state['white_mix'],
               'root_position_world_m': list(state['position']),
               'root_rotation_world_matrix': [list(v) for v in state['rotation']],
               'nearest_farthest_case_depth_m': [float(depth.min()),float(depth.max())],
               'case_ground_clearance_m': float(world[:,2].min()),
               'physical_case_height_m': float(np.ptp(vertices[:,2])),
               'physical_case_width_m': float(np.ptp(vertices[:,0])),
               'rotation_determinant': float(np.linalg.det(rotation)),
               'rotation_orthogonality_max_error': float(np.max(abs(rotation.T@rotation-np.eye(3)))),
               'fit': state['optical_retarget'],
               'all_body_vertex_projection_max_delta_px1080': float(np.linalg.norm(pixels-old_pixels,axis=1).max()),
               'all_vertex_delta_limit': 'Includes unseen rear/thickness and offscreen points; not a silhouette or visible-image error.',
               'UI_visible_points_count': int(ui_visible.sum())}
        if ui_visible.any():
            row['UI_projection_preservation'] = statistics((ui_pixels-old_ui_pixels)[ui_visible])
        if str(frame) in source_phone['observations']:
            observation = source_phone['observations'][str(frame)]['contour1080']
            e, hull = contour_residual(pixels, observation)
            old_e, _ = contour_residual(old_pixels, observation)
            row['source_contour_candidate'] = statistics(e)
            row['source_contour_inherited'] = statistics(old_e)
            row['projected_case_hull1080'] = hull.tolist()
        if frame == 356:
            _, predicted, _ = world_projection(source_phone['F356_UI_local_physical_m'],state,frame)
            row['source_F356_UI_residual'] = statistics(predicted-source_phone['F356_UI_observations'])
        if frame <356:
            assert pixels[:,1].min() >1920
        if state['visible_in_beauty']:
            assert depth.min() >.10
        rows.append(row); poses[frame] = state

    grip = ray_surface(vertices, native['body']['triangles'],np.array((.10,.0005,-.022))*4/3,(-1.,0.,0.))
    shutter = np.asarray(phone.ui_local((574.,1444.)))*4/3
    shutter[1] = -.10*4/3
    trigger = ray_surface(native['screen']['vertices'],native['screen']['triangles'],shutter,(0.,1.,0.))
    contacts = {'phone_hold':grip,'phone_shutter':trigger}
    for name,contact in contacts.items():
        normal = np.asarray(contact['normal'])
        tangent = np.array((0.,0.,1.) if name=='phone_hold' else (1.,0.,0.))
        tangent -= normal*(tangent@normal); tangent /= np.linalg.norm(tangent)
        contact['local_tangent'] = tangent.tolist()
        contact['native_readback_required'] = True
        contact['anatomical_actor_contact_pass'] = False
        contact['pose_samples'] = {}
        for frame in (356,358,360,370,382,386,387):
            state = poses[frame]; rotation = np.asarray(state['rotation'])
            world,pixel,depth = world_projection([contact['point_physical_local_m']],state,frame)
            contact['pose_samples'][str(frame)] = {'world_m':world[0].tolist(),'pixel1080':pixel[0].tolist(),
                'camera_depth_m':float(depth[0]),'world_normal':(rotation@normal).tolist(),
                'world_tangent':(rotation@tangent).tolist()}

    protected_files = ['video01/photo_return_refinement.py','video01/photo_phone_refinement.py',
        'video01/physical_phone.py','video01/listing_phone_motion_refinement.py',
        'video01/lookout_sky_refinement.py','video01/currency_motion.py','video01/currency_studio.py',
        'video01/photo_phone_transition_layers.py']
    output = {'schema':'V01_R12_RETURN_CAMERA_AND_RIGID_PHONE_NUMERIC_AUDIT',
        'status':'PURE_NUMERIC_CANDIDATE_NOT_NATIVE_IMAGE_OR_MOTION_PASS',
        'module_sha256':sha(ROOT/'video01/photo_return_camera_motion.py'),
        'probe_sha256':sha(__file__),'input_sha256':sha(input_path),
        'source_reference_sha256':source['source_reference_sha256'],
        'coordinate_fit':{'model':'s=1+k*(min(frame,384)-343); fixed principal(540,960)',
            'slope':slope,'training_count':len(train),'heldout_count':len(heldout),
            'fixed_principal':fixed,'free_principal_rejected':{'principal':free['principal'],
                'slope':free['slope'],'stats':free_stats},
            'selection':'Fixed principal has lower heldout error and fewer free parameters; no shift added.',
            'uncertainty':source['method']['uncertainty']},
        'F343_anchor_python_fields_exact':True,'static_world_pose':True,
        'camera_rows':camera_rows,'rejected_out_of_scope_frames':rejected,
        'no_boundary_reset_F386_387_392':True,'phone_pose_rows':rows,
        'native_phone':{'decoded_sha256':sha(args.phone),'body_vertices':len(vertices),
            'body_triangles':len(native['body']['triangles']),'body_landmarks':47,'UI_landmarks':14,
            'body_landmark_nearest_native_vertex_max_m':float(body_landmark_error.max()),
            'whole_metric_m':.20,'rigid_only_no_UI_or_case_deformation':True},
        'native_contact_triangle_bindings':contacts,
        'retained_listing_camera':phone.stored_photo_camera(),
        'retained_listing_camera_independent':True,
        'protected_source_sha256':{name:sha(ROOT/name) for name in protected_files},
        'required_coupling':'Existing currency and SOLD must retain old optics in a separate native scene-linear FX layer; main lens must not be reused.',
        'canaries':[343,354,356,358,360,370,382,386,387,392],
        'continuous_motion_gate':[335,392],'native_frame_anchor_verification_required':True,
        'limitations':['No Blender import, render, scene node evaluation or native contact proof was performed locally.',
            'Source cannot identify optical versus editorial zoom. A real focal change reconstructs the measured common scale.',
            'Hold384..386 has source support; opaque/obscured387..392 continuation is an inference.',
            'Phone is a rigid physical retarget of inherited reviewed projections, not a new anatomical actor fit.',
            'F356 retains source silhouette/UI uncertainty and requires native entry review.',
            'Per-vertex perspective differences at back/thickness surfaces must not be advertised as exact pixel preservation.',
            'All UI and native contact anchors must be built under the retargeted root before receipt capture.',
            'A separate FX helper will preserve old camera optics and Cryptomatte note coverage before display transformation.'],
        'Blender_called_locally':False,'render_performed_locally':False,
        'visual_pass':False,'motion_pass':False,'actor_contact_pass':False}
    args.output.write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps({'output':str(args.output),'fixed_fit':fixed,'camera_frames':len(camera_rows),
        'phone_frames':len(rows),'F343_exact':True,
        'visible_phone_min_depth_m':min(r['nearest_farthest_case_depth_m'][0] for r in rows if r['visible_in_beauty']),
        'native_image_or_motion_pass':False},indent=2))


if __name__=='__main__':
    main()
