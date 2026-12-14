"""Bounded source-pose, preservation and geometry preflight; no Blender/render."""
from __future__ import annotations
import copy
import difflib
import hashlib
import json
from pathlib import Path
import types
import numpy as np
from car_references.video01 import currency_motion as original
from car_references.video01 import currency_left_bright_r16 as candidate
from car_references.qa.audit_v01_currency_pair_numeric import triangle_intersections

HERE=Path(__file__).resolve().parent
MOTION=Path(original.__file__)
GATE=(-.42187498742714563,.42187498742714563,-.7499999776482589,.7499999776482589)
CHANGES=[(
"    return override_upright_tracks(result,frame)\n",
"    result=override_upright_tracks(result,frame)\n    from .currency_left_bright_r16 import override_tracks as override_left_bright_tracks\n    return override_left_bright_tracks(result,frame)\n"),(
"    unit,faces,uv=_unit_paper(pose['curl'],pose['curl_phase'],pose['twist'],pose['paper_profile'])\n",
"    if 'left_bright_native_long_arc_m' in pose:\n        from .currency_left_bright_r16 import native_metric_placement\n        scale,location=native_metric_placement(pose,gate)\n    unit,faces,uv=_unit_paper(pose['curl'],pose['curl_phase'],pose['twist'],pose['paper_profile'])\n"),(
"                 'upright_r15':next((p.get('upright_r15') for p in poses if p['id']==3),None),\n",
"                 'upright_r15':next((p.get('upright_r15') for p in poses if p['id']==3),None),\n                 'left_bright_r16':next((p.get('left_bright_r16') for p in poses if p['id']==13),None),\n")]

def packed(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(packed(x)).hexdigest()
def module(source,name):
    m=types.ModuleType(name);m.__file__=str(MOTION);m.__package__='car_references.video01'
    exec(compile(source,str(MOTION),'exec'),m.__dict__);return m

def source_pair():
    text=MOTION.read_text()
    if 'override_left_bright_tracks' in text:
        new=text;old=text
        for a,b in CHANGES:
            if old.count(b)!=1:raise RuntimeError('Integrated R16 insertion drift')
            old=old.replace(b,a)
    else:
        old=text;new=text
        for a,b in CHANGES:
            if new.count(a)!=1:raise RuntimeError('R16 patch insertion is not unique')
            new=new.replace(a,b)
    return old,new

def mesh(m,pose):
    vs,fs,uv,loc,bounds,depth=m.project_paper(pose,GATE)
    xyz=np.array([m._rotate(v,pose['rotation'])for v in vs])+loc
    tris=np.array([(f[0],f[1],f[2])for f in fs]+[(f[0],f[2],f[3])for f in fs])
    xy=np.c_[((xyz[:,0]/-xyz[:,2]-GATE[0])/(GATE[1]-GATE[0]))*540,
             ((GATE[3]-xyz[:,1]/-xyz[:,2])/(GATE[3]-GATE[2]))*960]
    return {'vertices':vs,'faces':fs,'uv':uv,'cam':xyz,'triangles':tris,
            'bounds':bounds,'depth':depth,'xy':xy}

def must_reject(label,func,checks):
    try:func()
    except (ValueError,RuntimeError,TypeError,OverflowError):checks.append(label)
    else:raise AssertionError('Counterfactual accepted: '+label)

def main():
    oldtext,newtext=source_pair();old=module(oldtext,'qa_currency_r15');new=module(newtext,'qa_currency_r16')
    patch=''.join(difflib.unified_diff(oldtext.splitlines(True),newtext.splitlines(True),
        fromfile='a/car_references/video01/currency_motion.py',tofile='b/car_references/video01/currency_motion.py'))
    (HERE/'INTEGRATION.patch').write_text(patch)
    records=[];fixed=None;held={};max_arc=0.;checks=[];protected_hashes=[];early=[];support_rows=[]
    for f in range(383,401):
        before=old.evaluate_money_tracks(f);after=new.evaluate_money_tracks(f)
        assert len(after)==38 and [p['id']for p in after]==list(range(38))
        if f<393:
            assert packed(before)==packed(after)
            early.append(f);continue
        others=[p for p in before if p['id'] not in (13,32)]
        assert packed(others)==packed([p for p in after if p['id'] not in (13,32)])
        for i in range(38):
            if i in (13,32):continue
            assert packed(old.project_paper(before[i],GATE))==packed(new.project_paper(after[i],GATE))
        protected_hashes.append({'frame':f,'other36_pose_sha256':digest(others)})
        p=after[13];m=mesh(new,p)
        sb=mesh(old,before[32]);sa=mesh(new,after[32])
        assert packed(sb['faces'])==packed(sa['faces']) and packed(sb['uv'])==packed(sa['uv'])
        projection_error=float(np.abs(sb['xy']-sa['xy']).max())
        assert projection_error<2e-10
        for key in before[32]:
            if key!='distance':assert packed(before[32][key])==packed(after[32][key])
        old_hits=[];new_hits=[]
        for i in range(38):
            if i in (13,32):continue
            old_hit=triangle_intersections(sb,mesh(old,before[i]))
            new_hit=triangle_intersections(sa,mesh(new,after[i]))
            if old_hit['intersecting_edge_tests']:old_hits.append(i)
            if new_hit['intersecting_edge_tests']:new_hits.append(i)
        support_rows.append({'frame':f,'projection_max_abs_error_canvas_px':projection_error,
            'old_intersection_other_ids':old_hits,'new_intersection_other_ids':new_hits,
            'new_unrelated_intersection_ids':sorted(set(new_hits)-set(old_hits)),
            'support32_near_minus_selected13_far_m':sa['depth'][0]-m['depth'][1]})
        geometry=packed([m['vertices'],m['faces'],m['uv']])
        if fixed is None:fixed=geometry
        assert geometry==fixed
        grid=np.array(m['vertices']).reshape(25,3,3)
        long=float(np.linalg.norm(np.diff(grid[:,1,:],axis=0),axis=1).sum())
        short=float(np.linalg.norm(grid[12,2]-grid[12,0]))
        max_arc=max(max_arc,abs(long-candidate.LONG_ARC_M),abs(short-candidate.SHORT_EDGE_M))
        assert max_arc<1e-12 and m['depth'][0]>.05
        exposure=p['pose_frame'];posehash=digest(m['cam'].tolist())
        if exposure in held:assert held[exposure]==posehash
        held[exposure]=posehash
        collisions=[]
        for i in range(38):
            if i==13:continue
            hit=triangle_intersections(m,mesh(new,after[i]))
            if hit['intersecting_edge_tests']:collisions.append({'other_id':i,**hit})
        normal=np.array(new._rotate((0.,0.,1.),p['rotation']))
        front=bool(np.dot(normal,-m['cam'].mean(axis=0))>0.)
        assert front
        obs=next(r for r in candidate.DATA['source_observations']if r['frame']==exposure)
        inds=[74,72,0][:len(obs['source_corners_canvas'])]
        residual=np.linalg.norm(m['xy'][inds]-np.array(obs['source_corners_canvas']),axis=1)
        records.append({'frame':f,'pose_frame':exposure,'bounds_uv':m['bounds'],
            'camera_depth_range_m':m['depth'],'constant_mesh_sha256':hashlib.sha256(geometry).hexdigest(),
            'source_corner_max_error_canvas_px':float(max(residual)),
            'native_float32_projected_corners_canvas':m['xy'][[74,72,0,2]].tolist(),
            'reverse_front_visible':front,'other36_pose_mesh_uv_exact':True,
            'selected_intersections':collisions,'opacity':p['opacity']})
    assert old.evaluate_money_tracks(401)==new.evaluate_money_tracks(401)==[]
    assert old.evaluate_sold(397)==new.evaluate_sold(397)
    assert all(not r['selected_intersections']for r in records),records
    assert all(not r['new_unrelated_intersection_ids']for r in support_rows),support_rows
    assert min(r['support32_near_minus_selected13_far_m']for r in support_rows)>.005
    p=new.evaluate_money_tracks(397)[13]
    b=old.evaluate_money_tracks(397)
    must_reject('fractional_absolute_frame',lambda:candidate.override_tracks(b,397.5),checks)
    must_reject('boolean_absolute_frame',lambda:candidate.override_tracks(b,True),checks)
    must_reject('nonfinite_absolute_frame',lambda:candidate.override_tracks(b,float('nan')),checks)
    must_reject('deleted_roster_identity',lambda:candidate.override_tracks(b[:-1],397),checks)
    changed=copy.deepcopy(b);changed[13]['u']+=.001
    must_reject('changed_selected_input_pose',lambda:candidate.override_tracks(changed,397),checks)
    changed32=copy.deepcopy(b);changed32[32]['distance']+=.001
    must_reject('changed_support_input_pose',lambda:candidate.override_tracks(changed32,397),checks)
    must_reject('double_applied_stage',lambda:candidate.override_tracks(new.evaluate_money_tracks(397),397),checks)
    for field,value in [('id',14),('curl',.1),('twist',.001),('width',p['width']*1.001),
                        ('rotation',[0.,0.,0.]),('left_bright_native_long_arc_m',.155),
                        ('left_bright_r16_data_sha256','bad'),('left_bright_absolute_frame',392)]:
        q=copy.deepcopy(p);q[field]=value
        must_reject('tampered_'+field,lambda q=q:candidate.native_metric_placement(q,GATE),checks)
    for label,g in [('reversed',(.4,-.4,-.7,.7)),('nan',(float('nan'),.4,-.7,.7)),('collapsed',(-.4,.4,.7,.7))]:
        must_reject('gate_'+label,lambda g=g:candidate.native_metric_placement(p,g),checks)
    report={'schema':'CURRENCY_LEFT_BRIGHT_R16_PURE_PREFLIGHT_NOT_NATIVE','currency_motion_before_sha256':hashlib.sha256(oldtext.encode()).hexdigest(),
        'currency_motion_with_hook_sha256':hashlib.sha256(newtext.encode()).hexdigest(),
        'helper_sha256':hashlib.sha256(Path(candidate.__file__).read_bytes()).hexdigest(),
        'data_sha256':candidate.DATA_SHA256,'pre393_all38_exact_frames':early,
        'boundary392_original_unchanged':392 in early,
        'boundary393_inherited_camera_cut_no_world_particle_continuity_claim':True,
        'boundary400_hold_fade_and401_full_clear_preserved':True,
        'late_other36_exact':True,'protected_ids3_4_11_exact':True,
        'all_source_holds_preserved':True,'tail400_opacity_preserved':records[-1]['opacity'],
        '401_clear_and_SOLD_unchanged':True,'constant_selected_mesh_uv_topology_all8_frames':True,
        'max_metric_edge_error_m':max_arc,'selected_paper_intersection_free_all8_frames':True,
        'support32_ray_similarity_records':support_rows,
        'support32_no_new_unrelated_intersection_ids':True,
        'counterfactual_rejections':checks,'frame_records':records,'protected_records':protected_hashes,
        'no_local_blender_or_render':True,'native_visual_pass':False,'native_motion_pass':False,
        'whole_layout_pass':False,'full_video_QA_rounds':0,
        'limitations':['Three-corner geometric residual is not visual or particle-identity proof.',
            'Unchanged other36 notes can still occlude the new left note incorrectly.',
            'Remaining supports17/31/37 and front-fold layout are not fixed by this component.',
            'Actual native material, source-face visibility and continuous movement require GitHub evidence.']}
    (HERE/'PURE_PREFLIGHT.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items()if k not in ['frame_records','protected_records','counterfactual_rejections','support32_ray_similarity_records']},indent=2))
    print('counterfactual_rejections',len(checks))

if __name__=='__main__':main()
