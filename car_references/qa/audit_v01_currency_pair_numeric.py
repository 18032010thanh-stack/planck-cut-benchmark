"""Shared native-builder mathematics and isolation proof; never a render/pass.

Run from the repository root after the root-owned _unit_paper early dispatch.
No Blender, source video texture, image synthesis or network is involved.
"""
from __future__ import annotations
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from car_references.video01 import currency_motion as C,currency_hero_wave as H

HERE=Path(__file__).resolve().parent
PAIR=HERE/'currency_pair_r12'
spec=importlib.util.spec_from_file_location('frozen_e_currency',PAIR/'currency_hero_wave_E_frozen.py')
E=importlib.util.module_from_spec(spec);spec.loader.exec_module(E)
RAW=json.loads((PAIR/'LEGACY_ALL38_RAW_POSES.json').read_text())


def packed(value):return json.dumps(value,sort_keys=True,separators=(',',':')).encode()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def gate(frame):
    t=18/(41 if frame<=392 else 24)
    return (-t*9/16,t*9/16,-t,t)


def project(pose,frame):
    g=gate(frame)
    vertices,faces,uv,loc,bounds,depth=C.project_paper(pose,g)
    cam=np.array([C._rotate(p,pose['rotation']) for p in vertices])+loc
    xy=np.column_stack(((cam[:,0]/-cam[:,2]-g[0])/(g[1]-g[0])*1080,
                        (g[3]-cam[:,1]/-cam[:,2])/(g[3]-g[2])*1920))
    triangles=np.array([(f[0],f[1],f[2]) for f in faces]+[(f[0],f[2],f[3]) for f in faces])
    return {'vertices':vertices,'faces':faces,'uv':uv,'cam':cam,'xy':xy,
            'bounds':bounds,'depth':depth,'triangles':triangles}


def feature(mesh,u,v):
    j=min(int(u*H.SECTIONS_LONG),H.SECTIONS_LONG-1)
    k=min(int(v*H.SECTIONS_SHORT),H.SECTIONS_SHORT-1)
    a=u*H.SECTIONS_LONG-j;b=v*H.SECTIONS_SHORT-k
    stride=H.SECTIONS_SHORT+1
    idx=[j*stride+k,(j+1)*stride+k,(j+1)*stride+k+1,j*stride+k+1]
    p=mesh['cam'][idx]
    cam=p[0]*(1-a)*(1-b)+p[1]*a*(1-b)+p[2]*a*b+p[3]*(1-a)*b
    g=gate(mesh['frame'])
    out=[(cam[0]/-cam[2]-g[0])/(g[1]-g[0])*1080,
         (g[3]-cam[1]/-cam[2])/(g[3]-g[2])*1920]
    n=np.cross(p[1]-p[0],p[3]-p[0]);n/=np.linalg.norm(n)
    ray=-cam/np.linalg.norm(cam)
    return {'uv':[u,v],'pixel':out,'normal_dot_incoming':float(n@ray),
            'visible_material_face':'reverse_front' if n@ray>=0 else 'obverse_back'}


def triangle_intersections(a,b):
    ta=a['cam'][a['triangles']];tb=b['cam'][b['triangles']]
    amin,amax=ta.min(axis=1),ta.max(axis=1);bmin,bmax=tb.min(axis=1),tb.max(axis=1)
    pairs=np.argwhere(np.all(amax[:,None,:]>=bmin[None,:,:]-1e-10,axis=2)&
                      np.all(bmax[None,:,:]>=amin[:,None,:]-1e-10,axis=2))
    if len(pairs)==0:return {'candidate_triangle_pairs':0,'intersecting_edge_tests':0}
    aa=ta[pairs[:,0]];bb=tb[pairs[:,1]]
    hits=0
    for source,target in ((aa,bb),(bb,aa)):
        e1=target[:,1]-target[:,0];e2=target[:,2]-target[:,0]
        for k in range(3):
            start=source[:,k];direction=source[:,(k+1)%3]-start
            h=np.cross(direction,e2);det=np.einsum('ij,ij->i',e1,h)
            valid=np.abs(det)>1e-14;inv=np.zeros(len(det));inv[valid]=1/det[valid]
            s=start-target[:,0];u=np.einsum('ij,ij->i',s,h)*inv
            q=np.cross(s,e1);v=np.einsum('ij,ij->i',direction,q)*inv
            t=np.einsum('ij,ij->i',e2,q)*inv
            hits+=int(np.count_nonzero(valid&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>=-1e-9)&(t<=1+1e-9)))
    return {'candidate_triangle_pairs':int(len(pairs)),'intersecting_edge_tests':hits}


def main():
    records=[];pair_geometries={};protected=[];metric_error=0.;shared_error=0.;long_chords=[];short_chords=[]
    hold_geometry={};cleared=True
    for frame in range(383,401):
        raw=RAW[str(frame)];old=E.override_tracks(raw);new=C.evaluate_money_tracks(frame)
        assert len(new)==38 and {p['id'] for p in new}==set(range(38))
        ids=[i for i in range(38) if i not in H.PAIR_IDS]
        old_other=[old[i] for i in ids];new_other=[new[i] for i in ids]
        assert packed(old_other)==packed(new_other)
        for i in ids:
            assert packed(C.project_paper(old[i],gate(frame)))==packed(C.project_paper(new[i],gate(frame)))
        protected.append({'frame':frame,'pose_sha256':hashlib.sha256(packed(new_other)).hexdigest(),
                          'other36_pose_mesh_uv_bounds_depth_visible_equivalent':True})
        meshes={}
        for idx in H.PAIR_IDS:
            pose=new[idx];native_unit=C._unit_paper(pose['curl'],pose['curl_phase'],pose['twist'],pose['paper_profile'])
            expected=H.unit_paper(pose['curl']);assert packed(native_unit)==packed(expected)
            unit=np.array(expected[0]);uv=np.array(expected[2]);m=project(pose,frame);m['frame']=frame;meshes[idx]=m
            scale=(gate(frame)[1]-gate(frame)[0])*pose['distance']*pose['width']
            shared_error=max(shared_error,float(np.abs(np.array(m['vertices'])-unit*scale).max()))
            for u,v in uv[::3]:
                dx,dy=map(np.array,H.unit_metric_derivatives(u-.5,(v-.5)/H.ASPECT_RATIO,pose['curl']))
                metric_error=max(metric_error,abs(float(dx@dx)-1),abs(float(dy@dy)-1),abs(float(dx@dy)))
            grid=unit.reshape(H.SECTIONS_LONG+1,H.SECTIONS_SHORT+1,3)
            for k in (0,H.SECTIONS_SHORT):long_chords.append(float(np.linalg.norm(np.diff(grid[:,k],axis=0),axis=1).sum()))
            for j in (0,H.SECTIONS_LONG):short_chords.append(float(np.linalg.norm(np.diff(grid[j],axis=0),axis=1).sum()))
            # Exact pose hold plus same gate gives exact native vertex positions.
            held=pose['pose_frame'];geometry_hash=hashlib.sha256(packed([m['vertices'],m['faces'],m['uv'],m['cam'].tolist()])).hexdigest()
            holdkey=(held,idx,41 if frame<=392 else 24)
            if holdkey in hold_geometry:assert hold_geometry[holdkey]==geometry_hash
            hold_geometry[holdkey]=geometry_hash
            visible=not(m['bounds'][2]<0 or m['bounds'][0]>1 or m['bounds'][3]<0 or m['bounds'][1]>1)
            if frame>=393:cleared=cleared and not visible
            feature_rows={'upper_left':feature(m,0,1),'lower_left':feature(m,0,0),
                          'upper_right':feature(m,1,1),'lower_right':feature(m,1,0),
                          'readable_eagle':feature(m,.778,.5),'readable_pyramid':feature(m,.223,.5)}
            records.append({'frame':frame,'id':idx,'pose_frame':held,'pose':pose,
                            'vertex_count':len(m['vertices']),'quad_count':len(m['faces']),
                            'bounds_uv':m['bounds'],'depth_range_m':m['depth'],
                            'visible_in_frame':visible,'features':feature_rows})
        if frame<=392:
            pair_geometries[str(frame)]=triangle_intersections(meshes[2],meshes[16])
    assert metric_error<1e-12 and shared_error<1e-12
    assert cleared,'Pair remains in frame after declared393 exit'
    assert all(v['intersecting_edge_tests']==0 for v in pair_geometries.values()),'Pair surfaces intersect'
    assert C.evaluate_money_tracks(382)==[] and C.evaluate_money_tracks(401)==[]
    output={'schema':'V01_R12_CURRENCY_PAIR_NUMERIC_NOT_A_NATIVE_ACCEPTANCE',
       'module_sha256':sha(ROOT/'car_references/video01/currency_hero_wave.py'),
       'data_sha256':H.DATA_SHA256,'currency_motion_with_root_hook_sha256':sha(ROOT/'car_references/video01/currency_motion.py'),
       'frozen_e_helper_sha256':sha(PAIR/'currency_hero_wave_E_frozen.py'),
       'camera_gate':'41mm vertical36 through392;24mm from393',
       'configured_track_count_every_active_frame':38,'protected_other_count':36,
       'other36_pose_mesh_uv_bounds_depth_visibility_exact_to_E':True,
       'native_and_numeric_shared_geometry_max_vertex_error':shared_error,
       'analytic_rectangular_metric_max_error':metric_error,
       'long_edge_exact_intrinsic_arc':1.,'short_edge_exact_intrinsic_arc':1/H.ASPECT_RATIO,
       'tessellated_long_edge_chord_range':[min(long_chords),max(long_chords)],
       'tessellated_short_edge_chord_range':[min(short_chords),max(short_chords)],
       'held_geometry_exact':True,'both_pair_notes_offscreen_from393':cleared,
       'pair_triangle_intersections':pair_geometries,'protected_frames':protected,'selected_records':records,
       'native_status':'NOT_RENDERED; canary386/387/390/392 and motion required',
       'limits':['Sparse manual borders; inferred hidden geometry/identity.',
                 'No engraving features fit; source mirrored ordering deliberately not reproduced.',
                 'Pair collision proof covers rendered tessellated pair surfaces, not all38 legacy interactions.',
                 'Preservation of36 other notes is not their visual acceptance.']}
    (HERE/'V01_R12_CURRENCY_PAIR_NUMERIC.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps({k:v for k,v in output.items() if k not in ('selected_records','protected_frames')},indent=2))


if __name__=='__main__':main()
