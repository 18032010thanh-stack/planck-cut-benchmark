"""Reproduce AW's omitted print underside and audit the bounded correction.

Pure authored geometry and frozen camera math only. Actual evaluated FONT
topology, native BVH rays and save/reopen remain GitHub canary obligations.
"""
from pathlib import Path
import ast
import hashlib
import itertools
import json
import math
import subprocess
import sys
import numpy as np
from scipy.spatial.transform import Rotation

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from car_references.video01 import s24_other_debris_r19 as candidate
from car_references.video01 import s24_camera_basis_r18 as basis


def ast_function(text,name):
    return ast.dump(next(node for node in ast.parse(text).body if isinstance(node,ast.FunctionDef)and node.name==name),include_attributes=False)


def main():
    module=ROOT/'car_references/video01/s24_other_debris_r19.py'
    previous=subprocess.check_output(['git','show','1aeee7015ea5d8daa29d2a276a4ade3aea03cdf3:car_references/video01/s24_other_debris_r19.py'],cwd=ROOT,text=True)
    current=module.read_text()
    for name in ('vertical_bridge','_smooth'):
        assert ast_function(previous,name)==ast_function(current,name)
    tree=ast.parse(current);apply=next(node for node in tree.body if isinstance(node,ast.FunctionDef)and node.name=='apply_canary')
    calls={}
    for node in ast.walk(apply):
        if isinstance(node,ast.Call)and isinstance(node.func,ast.Name):calls.setdefault(node.func.id,[]).append(node.lineno)
    assert max(calls['_back_country_band'])<min(calls['required_support_translation'])
    assert "and obj.type == 'FONT'"in current
    assert '-2e-6 <= contact["minimum_gap_m"] <= .001'in current
    assert '-2e-6 <= contacts[key]["minimum_gap_m"] <= .001'in current
    assert candidate.CLEARANCE_M==.000025
    assert candidate.PIECES==('door_overhead','door_panel','plate','wheel_airborne')

    # These authored planes come directly from _make_plate and the unchanged
    # R19 back print. FONT has no extrusion/bevel; its converted face is onZ0
    # before the existing child transform puts the reverse country text at-.006.
    crash_path=ROOT/'car_references/video01/crash_debris.py';crash_text=crash_path.read_text()
    crash_tree=ast.parse(crash_text)
    poses=next(ast.literal_eval(node.value)for node in crash_tree.body if isinstance(node,ast.Assign)
               and any(isinstance(target,ast.Name)and target.id=='POSES'for target in node.targets))['plate']
    make_plate=ast_function(crash_text,'_make_plate')
    previous_crash=subprocess.check_output(['git','show','1aeee7015ea5d8daa29d2a276a4ade3aea03cdf3:car_references/video01/crash_debris.py'],cwd=ROOT,text=True)
    assert make_plate==ast_function(previous_crash,'_make_plate')
    assert ".508,.095,-.004"in crash_text and "back_label.location = (0., .038, -.006)"in current
    assert '_plate_rect(name, .508, .019, -.005'in current
    assert not any(isinstance(node,ast.Attribute)and node.attr in ('extrude','bevel_depth')for node in ast.walk(next(node for node in crash_tree.body if isinstance(node,ast.FunctionDef)and node.name=='_make_plate')))

    def pose(frame):
        if frame>=poses[-1][0]:return np.array(poses[-1][1]),np.deg2rad(poses[-1][2])
        for a,b in zip(poses,poses[1:]):
            if a[0]<=frame<=b[0]:
                t=(frame-a[0])/(b[0]-a[0])
                return (1-t)*np.array(a[1])+t*np.array(b[1]),np.deg2rad((1-t)*np.array(a[2])+t*np.array(b[2]))
        raise AssertionError('Out of audited range')
    origin=np.array((2.1,3.2,.14));slab=.14;clearance=candidate.CLEARANCE_M
    old_plane=-.004;added_band=-.005;back_glyph=-.006
    old_translation=clearance-(.150+old_plane-slab)
    prior_band_gap=.150+old_translation+added_band-slab
    prior_glyph_gap=.150+old_translation+back_glyph-slab
    assert math.isclose(prior_band_gap,-.000975,abs_tol=1e-14)
    assert math.isclose(prior_glyph_gap,-.001975,abs_tol=1e-14)
    assert prior_band_gap < -2e-6
    new_translation=candidate.required_support_translation([.150+z-slab for z in (old_plane,added_band,back_glyph)])
    assert math.isclose(new_translation,-.003975,abs_tol=1e-14)
    assert math.isclose(new_translation-old_translation,.002,abs_tol=1e-14)

    # Conservative complete plate envelope. The exact late minimum is the
    # plane of the actual backside FONT; its XY extent is inside this plate.
    corners=np.array(list(itertools.product((-.265,.265),(-.0575,.0575),(-.006,.005))))
    old_corners=np.array(list(itertools.product((-.265,.265),(-.0575,.0575),(-.004,.005))))
    rows=[]
    for frame in np.linspace(598,622,769):
        position,euler=pose(float(frame));rotation=Rotation.from_euler('xyz',euler).as_matrix()
        position[2]=max(position[2],-(old_corners@rotation.T)[:,2].min()+.006)
        world=np.array(basis.rigid_point(position+origin));world[2]+=candidate.vertical_bridge(frame,'plate',basis.rigid_matrix()[2][3])
        mapped_rotation=Rotation.from_euler('xyz',basis.rigid_rotation_xyz(euler)).as_matrix()
        points=corners@mapped_rotation.T+world
        translation=candidate.required_support_translation(points[:,2]-slab)if frame>=602 else 0.
        points[:,2]+=translation
        assert points[:,0].min()>1.25 and points[:,0].max()<5.35
        assert min(points[:,1])>-90 and max(points[:,1])<90
        if frame>=602:assert abs(min(points[:,2]-slab)-clearance)<1e-12
        rows.append({'frame':float(frame),'minimum_proxy_gap_m':float(min(points[:,2]-slab)),
                     'world_center_before_support_m':world.tolist(),'vertical_support_translation_m':translation,
                     'world_x_interval_m':[float(points[:,0].min()),float(points[:,0].max())]})
    selected=[row for row in rows if row['frame']in (598.,599.,600.,601.,602.,606.,614.,622.)]
    rejected=[]
    for name,gaps,offset in [('empty',[],clearance),('nan',[float('nan')],clearance),('inf',[float('inf')],clearance),
                             ('negative_inf',[float('-inf')],clearance),('weakened_clearance',[.006],.001),('zero_clearance',[.006],0.)]:
        try:candidate.required_support_translation(gaps,offset)
        except ValueError:rejected.append(name)
        else:raise AssertionError('Invalid support input accepted '+name)
    assert candidate.required_support_translation([-.1,.2])>.1
    assert abs(min(g+candidate.required_support_translation([-.1,.2])for g in [-.1,.2])-clearance)<1e-15
    report={'schema':'S24_COMPLETE_PRINTED_PLATE_SUPPORT_R21_PREFLIGHT','status':'PURE_GEOMETRY_AND_ORDER_PASS_NATIVE_PENDING',
            'native_failure':{'run_id':'49375647979','job_id':'151960114700','frame':606,'stage':'apply_other_debris_before_front_wheel_save_or_beauty',
                              'artifact_id':16801687298,'artifact_sha256':'5fa520ee25c10f2b1f87de25d3fff34ac7a7a8f8b9618fb6d417728d3c4d2089','actual_beauty_count':0},
            'cause':'Support measured original blank back before adding lower reverse band and FONT. Shared wheel vertex helper excludes FONT.',
            'old_incomplete_support_translation_m':old_translation,'old_add_band_predicted_gap_m':prior_band_gap,
            'old_add_glyph_predicted_gap_m':prior_glyph_gap,'complete_flat_plate_translation_m':new_translation,
            'complete_vs_old_translation_delta_m':new_translation-old_translation,'unchanged_clearance_m':clearance,
            'unchanged_native_minimum_gap_admission_m':[-2e-6,.001],
            'complete_print_constructed_before_solve':True,'converted_FONT_native_vertices_in_support_and_persistence':True,
            'original_plate_builder_AST_unchanged':True,'original_XY_rotation_metric_and_camera_unchanged':True,
            'inherited_vertical_bridge_AST_unchanged':True,'pure598_622_samples':len(rows),'selected_samples':selected,
            'support_region':'All conservative plate footprints inside actual fixed slab X1.25..5.35,Y−90..90,topZ.14; native rays remain authoritative.',
            'retained_history_limit':{'original602_contact_branch_has_Z_snap_m':abs(new_translation),
                                      'existing600_602_root_descent_speed_m_s':3.804,
                                      'source_authored_landing_is_not_force_simulation':True,
                                      'no_new_trajectory_fit_or_smoothing_claim':True},
            'negative_cases':rejected,'actual_native_full_FONT_topology_contact_pending':True,'native_save_reopen_pass':False,
            'native_visual_pass':False,'native_motion_pass':False,'force_simulation_pass':False,'local_Blender_execution':False,
            'source_hashes':{str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest()for path in (module,crash_path,Path(basis.__file__))}}
    (HERE/'PREFLIGHT.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'original_band_gap_m':prior_band_gap,'flat_complete_translation_m':new_translation,'late_delta_m':.002,'samples':len(rows),'negative_cases':len(rejected)}))


if __name__=='__main__':main()
