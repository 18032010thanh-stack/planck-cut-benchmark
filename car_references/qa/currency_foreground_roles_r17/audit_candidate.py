"""Pure preservation, metric, depth and negative checks. No Blender or pixels."""
from __future__ import annotations
import copy
import difflib
import hashlib
import json
from pathlib import Path
import types
import numpy as np
from car_references.video01 import currency_motion as original
from car_references.video01 import currency_foreground_roles_r17 as candidate

HERE=Path(__file__).resolve().parent
MOTION=Path(original.__file__)
GATE=(-.42187498742714563,.42187498742714563,-.7499999776482589,.7499999776482589)
IDS=candidate.CHANGED_IDS
CHANGES=[(
"    return override_left_bright_tracks(result,frame)\n",
"    result=override_left_bright_tracks(result,frame)\n    from .currency_foreground_roles_r17 import override_tracks as override_foreground_roles\n    return override_foreground_roles(result,frame)\n"),(
"    if profile=='hero2_front_wave':\n        if abs(phase)>1e-12 or abs(twist)>1e-12:\n",
"    if profile=='foreground_developable_r17':\n        from .currency_foreground_roles_r17 import unit_paper\n        return unit_paper(curl,phase,twist)\n    if profile=='hero2_front_wave':\n        if abs(phase)>1e-12 or abs(twist)>1e-12:\n"),(
"    unit,faces,uv=_unit_paper(pose['curl'],pose['curl_phase'],pose['twist'],pose['paper_profile'])\n",
"    if 'foreground_roles_native_long_arc_m' in pose:\n        from .currency_foreground_roles_r17 import native_metric_placement\n        scale,location=native_metric_placement(pose,gate)\n    unit,faces,uv=_unit_paper(pose['curl'],pose['curl_phase'],pose['twist'],pose['paper_profile'])\n"),(
"            face.use_smooth=pose['paper_profile'] in {'soft_curve','hero2_front_wave'}\n",
"            face.use_smooth=pose['paper_profile'] in {'soft_curve','hero2_front_wave','foreground_developable_r17'}\n"),(
"                 'left_bright_r16':next((p.get('left_bright_r16') for p in poses if p['id']==13),None),\n",
"                 'left_bright_r16':next((p.get('left_bright_r16') for p in poses if p['id']==13),None),\n                 'foreground_roles_r17':[p['foreground_roles_r17'] for p in poses if 'foreground_roles_r17' in p],\n")]

def packed(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(value):return hashlib.sha256(packed(value)).hexdigest()
def module(source,name):
    m=types.ModuleType(name);m.__file__=str(MOTION);m.__package__='car_references.video01'
    exec(compile(source,str(MOTION),'exec'),m.__dict__);return m
def source_pair():
    text=MOTION.read_text();old=text;new=text
    if 'override_foreground_roles' in text:
        for before,after in CHANGES:
            if old.count(after)!=1:raise RuntimeError('Integrated R17 insertion changed')
            old=old.replace(after,before)
    else:
        for before,after in CHANGES:
            if new.count(before)!=1:raise RuntimeError('R17 insertion is not unique')
            new=new.replace(before,after)
    return old,new
def mesh(module,pose):
    vs,fs,uv,loc,bounds,depth=module.project_paper(pose,GATE)
    cam=np.array([module._rotate(v,pose['rotation'])for v in vs])+loc
    triangles=np.array([(f[0],f[1],f[2])for f in fs]+[(f[0],f[2],f[3])for f in fs])
    xy=np.c_[((cam[:,0]/-cam[:,2]-GATE[0])/(GATE[1]-GATE[0]))*540,
             ((GATE[3]-cam[:,1]/-cam[:,2])/(GATE[3]-GATE[2]))*960]
    return dict(vertices=vs,faces=fs,uv=uv,location=loc,bounds=bounds,depth=depth,cam=cam,triangles=triangles,xy=xy)
def intersection_points(a,b):
    ta=a['cam'][a['triangles']];tb=b['cam'][b['triangles']]
    pairs=np.argwhere(np.all(ta.max(1)[:,None]>=tb.min(1)[None]-1e-10,axis=2)&
                      np.all(tb.max(1)[None]>=ta.min(1)[:,None]-1e-10,axis=2))
    if not len(pairs):return []
    aa=ta[pairs[:,0]];bb=tb[pairs[:,1]];points=[]
    for src,tgt in ((aa,bb),(bb,aa)):
        e1=tgt[:,1]-tgt[:,0];e2=tgt[:,2]-tgt[:,0]
        for k in range(3):
            start=src[:,k];direction=src[:,(k+1)%3]-start
            h=np.cross(direction,e2);det=np.einsum('ij,ij->i',e1,h)
            valid=np.abs(det)>1e-14;inv=np.zeros(len(det));inv[valid]=1/det[valid]
            s=start-tgt[:,0];u=np.einsum('ij,ij->i',s,h)*inv;q=np.cross(s,e1)
            v=np.einsum('ij,ij->i',direction,q)*inv;t=np.einsum('ij,ij->i',e2,q)*inv
            hit=valid&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>=-1e-9)&(t<=1+1e-9)
            points.extend((start[hit]+direction[hit]*t[hit,None]).tolist())
    return points
def rejected(name,func,checks):
    try:func()
    except (ValueError,RuntimeError,TypeError,OverflowError):checks.append(name)
    else:raise AssertionError('Counterfactual accepted: '+name)

def main():
    oldtext,newtext=source_pair();old=module(oldtext,'qa_currency_r16');new=module(newtext,'qa_currency_r17')
    (HERE/'INTEGRATION.patch').write_text(''.join(difflib.unified_diff(oldtext.splitlines(True),newtext.splitlines(True),
        fromfile='a/car_references/video01/currency_motion.py',tofile='b/car_references/video01/currency_motion.py')))
    early=[];protected=[];records=[];fixed={};held={};checks=[];metric_error=0.;known_intersections=[]
    for f in range(383,401):
        before=old.evaluate_money_tracks(f);after=new.evaluate_money_tracks(f)
        assert [p['id']for p in after]==list(range(38))
        if f<393:
            assert packed(before)==packed(after);early.append(f);continue
        keep=[i for i in range(38)if i not in IDS]
        assert packed([before[i]for i in keep])==packed([after[i]for i in keep])
        for i in keep:assert packed(old.project_paper(before[i],GATE))==packed(new.project_paper(after[i],GATE))
        protected.append({'frame':f,'other35_pose_sha256':digest([after[i]for i in keep]),'other35_pose_mesh_UV_exact':True})
        meshes={i:mesh(new,p)for i,p in enumerate(after)}
        for i in IDS:
            p=after[i];m=meshes[i];geometry=packed([m['vertices'],m['faces'],m['uv']])
            if i not in fixed:fixed[i]=geometry
            assert fixed[i]==geometry and m['depth'][0]>.05
            hkey=(i,p['pose_frame']);world=digest(m['cam'].tolist())
            if hkey in held:assert held[hkey]==world
            held[hkey]=world
            if i==17:
                for u,v in m['uv']:
                    dx,dy=map(np.array,candidate.unit_metric_derivatives(u-.5,(v-.5)/candidate.ASPECT_RATIO))
                    metric_error=max(metric_error,abs(float(dx@dx)-1),abs(float(dy@dy)-1),abs(float(dx@dy)))
                assert len(m['vertices'])==225 and len(m['faces'])==192
            else:
                grid=np.array(m['vertices']).reshape(25,3,3)
                assert abs(float(np.linalg.norm(np.diff(grid[:,1],axis=0),axis=1).sum())-.155956)<1e-12
                assert abs(float(np.linalg.norm(grid[12,2]-grid[12,0]))-.066294)<1e-12
            for j in range(38):
                if j==i or j in IDS and j<i:continue
                points=intersection_points(m,meshes[j])
                if not points:continue
                xyz=np.array(points)
                xy=np.c_[((xyz[:,0]/-xyz[:,2]-GATE[0])/(GATE[1]-GATE[0]))*540,
                         ((GATE[3]-xyz[:,1]/-xyz[:,2])/(GATE[3]-GATE[2]))*960]
                visible=(xy[:,0]>=0)&(xy[:,0]<=540)&(xy[:,1]>=0)&(xy[:,1]<=960)
                assert not bool(visible.any()),(f,i,j,xy.tolist())
                assert f in (396,397) and (i,j)==(31,30),(f,i,j)
                known_intersections.append({'frame':f,'selected_id':i,'other_id':j,'canvas_points':xy.tolist(),
                    'actual_world_intersection':True,'all_points_outside_frame':True,'whole_mesh_collision_pass':False})
            records.append({'frame':f,'id':i,'pose_frame':p['pose_frame'],'bounds_uv':m['bounds'],'depth_range_m':m['depth'],
                'geometry_uv_sha256':hashlib.sha256(geometry).hexdigest(),'opacity':p['opacity'],
                'visible':not(m['bounds'][2]<0 or m['bounds'][0]>1 or m['bounds'][3]<0 or m['bounds'][1]>1)})
        assert not intersection_points(meshes[31],meshes[37])
        if f in (393,394):assert meshes[37]['depth'][0]-meshes[31]['depth'][1]>.0049999
    assert metric_error<2e-14
    assert all(not r['visible']for r in records if r['id']==17 and r['frame']>=399)
    assert new.evaluate_money_tracks(401)==old.evaluate_money_tracks(401)==[]
    assert all(new.evaluate_sold(f)==old.evaluate_sold(f)for f in range(383,402))
    raw=old.evaluate_money_tracks(397);p=new.evaluate_money_tracks(397)[17]
    for name,value in [('fractional_frame',397.5),('boolean_frame',True),('nonfinite_frame',float('nan'))]:
        rejected(name,lambda value=value:candidate.override_tracks(raw,value),checks)
    rejected('roster_missing',lambda:candidate.override_tracks(raw[:-1],397),checks)
    rejected('roster_reordered',lambda:candidate.override_tracks(list(reversed(raw)),397),checks)
    rejected('double_application',lambda:candidate.override_tracks(new.evaluate_money_tracks(397),397),checks)
    for i in (3,4,11,13,32,17,31,37):
        changed=copy.deepcopy(raw);changed[i]['u']+=.001
        rejected('changed_input_'+str(i),lambda changed=changed:candidate.override_tracks(changed,397),checks)
    for key,value in [('id',16),('rotation',[0.,0.,0.]),('distance',1.),('width',1.),('curl',.1),
                      ('opacity',.5),('pose_frame',395),('paper_profile','flat'),('foreground_roles_native_long_arc_m',.15),
                      ('foreground_roles_r17_data_sha256','bad'),('foreground_roles_r17_absolute_frame',392)]:
        changed=copy.deepcopy(p);changed[key]=value
        rejected('tampered_'+key,lambda changed=changed:candidate.native_metric_placement(changed,GATE),checks)
    for label,gate in [('changed',(-.42,.42,-.75,.75)),('nan',(float('nan'),.4,-.75,.75)),('reversed',(.4,-.4,-.75,.75))]:
        rejected('gate_'+label,lambda gate=gate:candidate.native_metric_placement(p,gate),checks)
    rejected('extra_intrinsic_curl',lambda:candidate.unit_paper(.1,0.,0.),checks)
    rejected('extra_intrinsic_phase',lambda:candidate.unit_paper(0.,.1,0.),checks)
    rejected('extra_intrinsic_twist',lambda:candidate.unit_paper(0.,0.,.1),checks)
    report={'schema':'R17_PURE_PREFLIGHT_NOT_NATIVE','currency_motion_before_sha256':hashlib.sha256(oldtext.encode()).hexdigest(),
        'currency_motion_with_hook_sha256':hashlib.sha256(newtext.encode()).hexdigest(),
        'helper_sha256':hashlib.sha256(Path(candidate.__file__).read_bytes()).hexdigest(),'data_sha256':candidate.DATA_SHA256,
        'pre393_all38_exact_frames':early,'other35_exact_all8_frames':True,'accepted3_4_11_13_32_exact':True,
        'constant_geometry_UV_per_role':True,'analytic_isometric_metric_max_error':metric_error,
        'held_geometry_exact':True,'tail400_original_float_opacity_exact':new.evaluate_money_tracks(400)[17]['opacity'],
        'A399_exits_bottom_without_Washington_face_reassignment':True,'401_clear_and_SOLD_exact':True,
        'selected_B_C_no_intersection_all8_frames':True,'new_intersections_inside_image':0,
        'known_outside_image_intersections':known_intersections,'whole_mesh_collision_pass':False,
        'counterfactual_rejections':checks,'frame_records':records,'protected_records':protected,
        'limitations':candidate.DATA['limitations'],'no_local_blender_or_render':True,
        'native_visual_pass':False,'native_motion_pass':False,'whole_layout_pass':False,'full_video_QA_rounds':0}
    (HERE/'PURE_PREFLIGHT.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'pre393_exact':len(early),'protected_other_count':35,'active_frames':8,
        'counterfactual_rejections':len(checks),'analytic_metric_error':metric_error,'known_offscreen_intersections':len(known_intersections),
        'new_onscreen_intersections':0,'native_visual_pass':False,'native_motion_pass':False},indent=2))

if __name__=='__main__':main()
