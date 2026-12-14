"""Bounded R18 preservation/rigidity audit. Pure math, no Blender or pixels."""
from __future__ import annotations

import copy
import difflib
import hashlib
import json
from pathlib import Path
import types
import numpy as np
from scipy.spatial.transform import Rotation

from car_references.video01 import currency_motion as original
from car_references.video01 import currency_bottom_phase_r18 as candidate
from car_references.video01.currency_studio import studio_response
from car_references.qa.currency_foreground_roles_r17.audit_candidate import intersection_points

HERE = Path(__file__).resolve().parent
MOTION = Path(original.__file__)
GATE = (-.42187498742714563,.42187498742714563,
        -.7499999776482589,.7499999776482589)
IDS = candidate.CHANGED_IDS
CHANGES = [(
    '    return override_foreground_roles(result,frame)\n',
    '    result=override_foreground_roles(result,frame)\n'
    '    from .currency_bottom_phase_r18 import override_tracks as override_bottom_phase\n'
    '    return override_bottom_phase(result,frame)\n'),(
    "    unit,faces,uv=_unit_paper(pose['curl'],pose['curl_phase'],pose['twist'],pose['paper_profile'])\n",
    "    if 'bottom_phase_r18_absolute_frame' in pose:\n"
    '        from .currency_bottom_phase_r18 import native_locked_placement\n'
    '        scale,location=native_locked_placement(pose,gate)\n'
    "    unit,faces,uv=_unit_paper(pose['curl'],pose['curl_phase'],pose['twist'],pose['paper_profile'])\n"),(
    "                 'foreground_roles_r17':[p['foreground_roles_r17'] for p in poses if 'foreground_roles_r17' in p],\n",
    "                 'foreground_roles_r17':[p['foreground_roles_r17'] for p in poses if 'foreground_roles_r17' in p],\n"
    "                 'bottom_phase_r18':[p['bottom_phase_r18'] for p in poses if 'bottom_phase_r18' in p],\n")]


def packed(value):
    return json.dumps(value,sort_keys=True,separators=(',', ':'),allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(packed(value)).hexdigest()


def module(source, name):
    result = types.ModuleType(name)
    result.__file__ = str(MOTION)
    result.__package__ = 'car_references.video01'
    exec(compile(source,str(MOTION),'exec'),result.__dict__)
    return result


def source_pair():
    text = MOTION.read_text()
    old = new = text
    if 'override_bottom_phase' in text:
        for before, after in CHANGES:
            if old.count(after) != 1:
                raise RuntimeError('Integrated R18 insertion changed')
            old = old.replace(after,before)
    else:
        for before, after in CHANGES:
            if new.count(before) != 1:
                raise RuntimeError('R18 insertion is not unique')
            new = new.replace(before,after)
    return old,new


def mesh(code, pose):
    vertices,faces,uv,location,bounds,depth = code.project_paper(pose,GATE)
    cam = np.array([code._rotate(v,pose['rotation']) for v in vertices])+location
    triangles = np.array([(f[0],f[1],f[2]) for f in faces]
                         +[(f[0],f[2],f[3]) for f in faces])
    xy = project(cam)
    return dict(vertices=vertices,faces=faces,uv=uv,location=location,bounds=bounds,
                depth=depth,cam=cam,triangles=triangles,xy=xy)


def project(cam):
    return np.c_[((cam[:,0]/-cam[:,2]-GATE[0])/(GATE[1]-GATE[0]))*540,
                 ((GATE[3]-cam[:,1]/-cam[:,2])/(GATE[3]-GATE[2]))*960]


def rejected(name, callback, checks):
    try:
        callback()
    except (ValueError,RuntimeError,TypeError,OverflowError):
        checks.append(name)
    else:
        raise AssertionError('Counterfactual accepted: '+name)


def main():
    oldtext,newtext = source_pair()
    old,new = module(oldtext,'qa_currency_r17'),module(newtext,'qa_currency_bottom_r18')
    (HERE/'INTEGRATION.patch').write_text(''.join(difflib.unified_diff(
        oldtext.splitlines(True),newtext.splitlines(True),
        fromfile='a/car_references/video01/currency_motion.py',
        tofile='b/car_references/video01/currency_motion.py')))
    canonical = {i:mesh(old,old.evaluate_money_tracks(393)[i]) for i in IDS}
    early=[];protected=[];records=[];held={};offscreen=[];checks=[]
    for frame in range(383,402):
        before,after = old.evaluate_money_tracks(frame),new.evaluate_money_tracks(frame)
        assert old.evaluate_sold(frame) == new.evaluate_sold(frame)
        if not 395 <= frame <= 400:
            assert packed(before) == packed(after)
            for a,b in zip(before,after):
                assert packed(old.project_paper(a,GATE)) == packed(new.project_paper(b,GATE))
            early.append(frame)
            continue
        assert [p['id'] for p in after] == list(range(38))
        keep=[i for i in range(38) if i not in IDS]
        assert packed([before[i] for i in keep]) == packed([after[i] for i in keep])
        for i in keep:
            assert packed(old.project_paper(before[i],GATE)) == packed(new.project_paper(after[i],GATE))
        protected.append({'frame':frame,'other35_pose_sha256':digest([after[i] for i in keep]),
                          'other35_pose_mesh_UV_exact':True})
        meshes={i:mesh(new,p) for i,p in enumerate(after)}
        for i in IDS:
            pose=after[i];m=meshes[i]
            geometry=[m['vertices'],m['faces'],m['uv']]
            assert packed(geometry) == packed([canonical[i][k] for k in ('vertices','faces','uv')])
            assert len(m['vertices']) == 75 and len(m['faces']) == 48 and m['depth'][0] > .05
            rotation=Rotation.from_euler('xyz',pose['rotation']).as_matrix()
            assert np.max(np.abs(rotation.T@rotation-np.eye(3))) < 1e-14
            assert abs(np.linalg.det(rotation)-1) < 1e-14
            hold=(i,pose['pose_frame']);world=digest(m['cam'].tolist())
            if hold in held:
                assert held[hold] == world
            held[hold] = world
            for j in range(38):
                if j == i or j in IDS and j < i:
                    continue
                points=intersection_points(m,meshes[j])
                if not points:
                    continue
                xy=project(np.array(points));visible=(xy[:,0]>=0)&(xy[:,0]<=540)&(xy[:,1]>=0)&(xy[:,1]<=960)
                assert not visible.any(),(frame,i,j,xy.tolist())
                offscreen.append({'frame':frame,'id':i,'other_id':j,'canvas_points':xy.tolist(),
                                  'outside_visible_image':True,'whole_mesh_collision_pass':False})
            normal=rotation@np.array([0.,0.,1.]);incoming=-np.array(m['location'])
            records.append({'frame':frame,'id':i,'pose_frame':pose['pose_frame'],
                'bounds_canvas':[b*s for b,s in zip(m['bounds'],(540,960,540,960))],
                'depth_range_m':m['depth'],'native393_geometry_UV_sha256':digest(geometry),
                'opacity':pose['opacity'],'center_expected_studio_response':studio_response(normal,incoming),
                'visible_center_side':'reverse' if normal@incoming>=0 else 'obverse'})
    assert new.evaluate_money_tracks(401) == []
    raw=old.evaluate_money_tracks(399);pose=new.evaluate_money_tracks(399)[23]
    for name,value in [('fractional',399.5),('boolean',True),('nonfinite',float('nan'))]:
        rejected(name,lambda value=value:candidate.override_tracks(raw,value),checks)
    rejected('missing_roster',lambda:candidate.override_tracks(raw[:-1],399),checks)
    rejected('reordered_roster',lambda:candidate.override_tracks(list(reversed(raw)),399),checks)
    rejected('double_application',lambda:candidate.override_tracks(new.evaluate_money_tracks(399),399),checks)
    for i in (3,4,11,13,17,23,25,31,32,34,37):
        changed=copy.deepcopy(raw);changed[i]['u']+=.001
        rejected('changed_producer_'+str(i),lambda changed=changed:candidate.override_tracks(changed,399),checks)
    for key,value in [('id',17),('name','wrong'),('parent_track','wrong'),('rotation',[0.,0.,0.]),
                      ('distance',1.),('width',1.),('curl',.1),('curl_phase',0.),('twist',0.),
                      ('opacity',.5),('pose_frame',398),('paper_profile','flat'),
                      ('bottom_phase_r18_data_sha256','wrong'),('bottom_phase_r18_absolute_frame',394)]:
        changed=copy.deepcopy(pose);changed[key]=value
        rejected('tampered_'+key,lambda changed=changed:candidate.native_locked_placement(changed,GATE),checks)
    for label,gate in [('changed',(-.42,.42,-.75,.75)),('nan',(float('nan'),.4,-.75,.75)),('reversed',(.4,-.4,-.75,.75))]:
        rejected('gate_'+label,lambda gate=gate:candidate.native_locked_placement(pose,gate),checks)
    assert candidate.override_tracks(raw,394) is raw
    report={'schema':'R18_BOTTOM_PHASE_PURE_PREFLIGHT_NOT_NATIVE',
        'currency_motion_before_sha256':hashlib.sha256(oldtext.encode()).hexdigest(),
        'currency_motion_with_hook_sha256':hashlib.sha256(newtext.encode()).hexdigest(),
        'helper_sha256':hashlib.sha256(Path(candidate.__file__).read_bytes()).hexdigest(),
        'data_sha256':candidate.DATA_SHA256,'all38_exact_frames':early,
        '393_entry_and394_hold_pose_mesh_UV_exact':True,
        'changed_ids':list(IDS),'active_frames':list(range(395,401)),
        'other35_pose_mesh_UV_exact_all6_frames':True,
        'R17_A_B_C_and_accepted3_4_11_13_32_exact':True,
        'selected_native393_geometry_UV_bit_exact_all6_frames':True,
        'proper_rigid_rotations_no_nonuniform_scale':True,
        'held_geometry_exact':True,
        '400_same399_pose_original_opacity':new.evaluate_money_tracks(400)[23]['opacity'],
        '401_clear_and_SOLD_exact':True,'new_intersections_inside_image':0,
        'known_offscreen_intersections':offscreen,'whole_mesh_collision_pass':False,
        'frame_records':records,'protected_records':protected,
        'counterfactual_rejections':checks,'limitations':candidate.DATA['limitations'],
        'no_local_Blender_or_candidate_raster_render':True,
        'next_native_scope':'ALL18_CONTIGUOUS383..400_WITH_SOURCE_COMPARISON',
        'native_visual_pass':False,'native_motion_pass':False,'whole_layout_pass':False,
        'force_simulation_pass':False,'full_video_QA_rounds':0}
    (HERE/'PURE_PREFLIGHT.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'all38_exact_frames':early,'changed_ids':list(IDS),
        'all18_frames_evaluated':True,'negative_checks':len(checks),
        'native393_geometry_UV_exact':True,'onscreen_intersections':0,
        'offscreen_intersections':len(offscreen),'native_pass':False},indent=2))


if __name__ == '__main__':
    main()
