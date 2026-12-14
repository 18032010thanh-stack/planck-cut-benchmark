"""Pure F309 checks. No Blender execution or native contact acceptance."""
from __future__ import annotations
import ast,hashlib,json,math,subprocess
from pathlib import Path
from car_references.characters.two_link_ik_r04 import solve_two_link
from car_references.characters.owner_seated_r03 import get_pose_spec
from car_references.characters.seated_panel_recipe_r04 import RECIPE
from car_references.characters.production_r03 import inspect_frame_coverage
from car_references.qa.companion_buyer_r03.audit_libraries import sampled_subpaths,strict_crossings

FILES=('two_link_ik_r04.py','owner_seated_r03.py','seated_panel_recipe_r04.py',
       'S16_PANEL_RECIPE_EVIDENCE_R04.json','seated_panel_articulation_r04.py',
       'native_candidate.py','production_r03.py','method_canary.py')
BASELINE='1f52d7a364de2bcef71f644408534442ede4300b'


def audit():
    root=Path(__file__).resolve().parents[3];char=root/'car_references/characters'
    for name in FILES:
        if name.endswith('.py'):ast.parse((char/name).read_text())
    identity=solve_two_link((0,0,0),(1,0,0),(1,1,0),(1,1,0))
    assert identity['reachable'] and math.dist(identity['elbow'],(1,0,0))<1e-12
    target=solve_two_link((0,0,0),(1,0,0),(1,1,0),(.8,.7,.4))
    assert target['reachable'] and target['maximum_length_error_m']<1e-12
    assert not solve_two_link((0,0,0),(1,0,0),(1,1,0),(3,0,0))['reachable']
    assert not solve_two_link((0,0,0),(2,0,0),(2,1,0),(.5,0,0))['reachable']
    for points in (((0,0,0),(0,0,0),(1,1,0),(1,0,0)),
                   ((0,0,0),(1,0,0),(1,1,0),(float('nan'),1,0)),
                   ((0,0),(1,0,0),(1,1,0),(1,0,0))):
        try:solve_two_link(*points)
        except ValueError:pass
        else:raise AssertionError('Invalid source joints accepted')
    tangent=solve_two_link((0,0,0),(1,0,0),(1,1,0),(2,0,0))
    assert tangent['maximum_length_error_m']<1e-12
    spec=get_pose_spec('V01_S16',309);rows=spec['factory']()
    assert len(rows)==24 and len({r['name'] for r in rows})==24
    fills=0
    for row in rows:
        assert row['color'] in spec['palette']
        if not row['stroke']:
            paths=sampled_subpaths(row['path'])
            assert len(paths)==1 and paths[0][0]==paths[0][-1] and not strict_crossings(paths[0])
            fills+=1
    config=spec['articulated_panel_contact']
    assert len(config['required_surface_samples_canvas'])==10
    groups={r['group'] for r in rows}
    assert {config[k] for k in ('upper_arm_group','forearm_group','hand_group')}<=groups
    assert config['surface']==spec['native_plane_contacts'][0]['surface']
    assert config['surface']['topology_counts']==[5889,8117,24351] and config['surface']['triangles_only']
    # Confirm head/neck/legs and the unchanged free-arm/collar details against
    # the actual prior native producer, independently of group-transform guards.
    baseline=subprocess.check_output(['git','show',BASELINE+':car_references/characters/owner_seated_r03.py'],cwd=root,text=True)
    ns={'__name__':'car_references.characters._s16_baseline','__package__':'car_references.characters'}
    exec(compile(baseline,'AP_native_source','exec'),ns)
    old={r['name']:r for r in ns['rear_seated_touch']()}
    protected={}
    for row in rows:
        if row['group'] in ('head','neck','far_leg','near_leg') or row['name'] in (
            'S16 seated lower body dark outline','S16 source back cloth shadow plane',
            'S16 collar upper cloth plane','S16 free arm inner fold','S16 short left lower sleeve edge'):
            assert old[row['name']]==row
            protected[row['name']]=hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()
    assert len(protected)>=10
    old_spec=ns['get_pose_spec']('V01_S16',309)
    assert spec['palette']==old_spec['palette'] and spec['measured_placement']==old_spec['measured_placement']
    for frame in range(293,333):
        frame_spec=get_pose_spec('V01_S16',frame)
        assert frame_spec['placement_evidence']['frame']==frame
        assert not frame_spec['native_visual_pass'] and not frame_spec['native_motion_pass']
        assert not inspect_frame_coverage(frame,'V01_S16')['missing']
    for frame in (292,333,309.5,True):assert get_pose_spec('V01_S16',frame) is None
    basis=RECIPE['target_basis_car_local']
    columns=list(zip(*basis))
    orth=max(abs(sum(a*b for a,b in zip(columns[i],columns[j]))-(1. if i==j else 0.)) for i in range(3) for j in range(3))
    a,b,c=basis
    determinant=a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0])
    assert orth<1e-7 and abs(determinant-1.)<1e-7
    probe=json.loads(Path(__file__).with_name('LOCKED_GEOMETRY_NUMERIC_PROBE.json').read_text())
    recovery=json.loads(Path(__file__).with_name('POST_AS_NUMERIC_RECOVERY.json').read_text());selected=recovery['selected']
    assert recovery['required_point_camera_rays_passed']==10 and not recovery['native_render_pass']
    assert selected['target_origin_car_local_m']==RECIPE['target_origin_car_local_m']
    assert len(selected['samples'])==10 and selected['curve_samples']==305
    assert all(.0005<=row['camera_backed_normal_gap_m']<=.0035 for row in selected['samples'].values())
    assert selected['curve_nearest_gap_range_m'][0]>.0002
    assert selected['curve_max_deformation_m']<RECIPE['maximum_local_hand_surface_deformation_m']
    assert probe['asset_sha256']==RECIPE['asset_sha256'] and not probe['native_render_pass']
    assert probe['curve_sample_count']==305 and len(probe['required_samples'])==10
    assert probe['curve_signed_clearance_range_m'][0]>0.
    assert max(abs(v['ratio']-1.) for v in probe['hand_axis_lengths'])<.03
    assert probe['max_hand_source_pixel_deviation_canvas']<config['maximum_required_hand_displacement_canvas']
    source_s=(.26980689467474533,1.6062412741888568,.5623029948442221)
    source_e=(.12142921965735476,1.5606521524202313,.46146330827174165)
    source_w=(-.003234692627455238,1.5223490972157379,.653572543766527)
    rerun=solve_two_link(source_s,source_e,source_w,selected['samples']['wrist']['world'])
    assert rerun['reachable'] and math.dist(rerun['elbow'],selected['ik']['elbow'])<1e-12
    from car_references.characters.method_canary import ALLOWED_FRAMES,S24_METHOD_FRAMES
    assert ALLOWED_FRAMES=={116,309,534,546,558,573,576,622}
    assert S24_METHOD_FRAMES=={534,546,558,573,576,622}
    return {'schema':'CAR_S16_PANEL_ARTICULATION_PURE_PREFLIGHT_R04','pure_checks_passed':True,
        'source_frame_scope':[293,332],'source_frame_count':40,'first_native_canary_requested_frame':309,
        'source_shapes':len(rows),'sampled_closed_fills':fills,'sampled_self_crossings':0,
        'protected_prior_native_source_shapes':protected,'source_palette_and_placement_unchanged':True,
        'required_contact_samples':list(config['required_surface_samples_canvas']),
        'inverse_kinematics_identity_reachable_tangent_and_failure_checks':8,
        'pure_locked_geometry_two_link_solution':rerun,'recipe_basis_orthonormal_error':orth,
        'recipe_basis_determinant':determinant,'source_curve_local_conformance_max_m':selected['curve_max_deformation_m'],
        'source_curve_minimum_signed_clearance_m':selected['curve_nearest_gap_range_m'][0],
        'maximum_required_source_canvas_deviation':selected['max_hand_deviation_canvas'],
        'geometry_evidence_scope':'305 pure source contour proximity samples and 10 independent required camera rays; actual native evaluated mesh/rays remain mandatory',
        'post_AS_required_camera_rays_passed':10,'post_AS_required_camera_ray_margin_canvas':.25,
        'post_AS_outer_curve_camera_ray_misses':selected['curve_ray_misses'],
        'all_source_curve_camera_backing_claimed':False,
        'native_actual_mesh_rays_or_clearance_executed':False,'native_visual_pass':False,'native_contact_pass':False,
        'native_motion_pass':False,'local_Blender_execution':False,'S24_method_scope_unchanged':True,
        'files':{name:hashlib.sha256((char/name).read_bytes()).hexdigest() for name in FILES}}


if __name__=='__main__':
    report=audit();Path(__file__).with_name('PURE_AUDIT.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('pure_checks_passed','source_shapes','sampled_closed_fills',
         'sampled_self_crossings','source_curve_local_conformance_max_m','maximum_required_source_canvas_deviation')},indent=2))
