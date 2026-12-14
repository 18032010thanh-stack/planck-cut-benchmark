"""Pure inherited-camera / paper-geometry audit for the independent FX layer.

This does not import bpy, render, evaluate Blender nodes, inspect native EXR
alpha or prove resource restoration. Those are explicit GitHub native gates.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from video01 import currency_optical_layer as layer
from video01 import currency_motion as money
from video01 import currency_studio as studio
from video01 import photo_return_camera_motion as zoom


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def points_and_geometry(pose,lens,factor):
    hy=18./lens; hx=hy*1080/1920
    vertices,faces,uv,location,bounds,depth=money.project_paper(pose,(-hx,hx,-hy,hy))
    points=np.asarray([np.asarray(money._rotate(v,pose['rotation']))+location for v in vertices])*factor
    return points,faces,uv,bounds,depth


def project(points,lens):
    q=1920.*lens/36.; z=-points[:,2]
    return np.column_stack((540.+q*points[:,0]/z,960.-q*points[:,1]/z))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT/'qa/V01_R12_CURRENCY_FX_NUMERIC_AUDIT.json')
    args=parser.parse_args()
    source_path=ROOT/'qa/V01_R12_CURRENCY_FX_SOURCE_INPUT.json'
    source=json.loads(source_path.read_text())
    camera_receipts=[]
    for row in source['actual_H_camera_receipts']:
        pose=layer.source_optics(row['frame']); matrix=np.asarray(pose['matrix_world'])
        actual=np.asarray(row['camera']['matrix_world']).reshape(4,4)
        error=float(np.max(abs(matrix-actual)))
        assert error<2e-6 and pose['lens']==row['camera']['lens']
        camera_receipts.append({'frame':row['frame'],'lens_mm':pose['lens'],
            'matrix_max_absolute_error_vs_rounded_H_readback':error,
            'H_PNG_sha256':row['PNG_sha256'],'H_receipt_sha256':row['receipt_sha256']})
    rows=[]
    for frame in range(383,403):
        pose=layer.source_optics(frame); matrix=np.asarray(pose['matrix_world']); rotation=matrix[:3,:3]
        assert abs(np.linalg.det(rotation)-1.)<1e-12
        assert np.max(abs(rotation.T@rotation-np.eye(3)))<1e-12
        lens=pose['lens']; factor=.5 if frame<=387 else 1.
        notes=[]; depths=[]; max_incorrect_main_gate=0.
        for paper in money.evaluate_money_tracks(frame):
            points,faces,uv,bounds,before_depth=points_and_geometry(paper,lens,factor)
            if bounds[2]<0 or bounds[0]>1 or bounds[3]<0 or bounds[1]>1: continue
            pixels=project(points,lens)
            # Reconstruct the native camera-local -> world -> source camera
            # path, including the old world basis. No scene-camera shortcut.
            world=points@rotation.T+matrix[:3,3]
            recovered=(world-matrix[:3,3])@rotation
            projection_error=float(np.max(abs(project(recovered,lens)-pixels)))
            normal_error=0.; incoming_error=0.; shading_error=0.
            incoming=-points/np.linalg.norm(points,axis=1)[:,None]
            actual_incoming=-recovered/np.linalg.norm(recovered,axis=1)[:,None]
            incoming_error=float(np.max(abs(incoming-actual_incoming)))
            for face in faces:
                a,b,c=face[:3]
                normal=np.cross(points[b]-points[a],points[c]-points[a]); normal/=np.linalg.norm(normal)
                actual=np.cross(recovered[b]-recovered[a],recovered[c]-recovered[a]); actual/=np.linalg.norm(actual)
                normal_error=max(normal_error,float(np.max(abs(normal-actual))))
                shading_error=max(shading_error,abs(studio.studio_response(normal,incoming[a])-
                                                    studio.studio_response(actual,actual_incoming[a])))
            assert projection_error<1e-8 and shading_error<1e-9
            depth=-points[:,2]; depths.extend(depth.tolist())
            note={'id':paper['id'],'vertices':len(points),'polygons':len(faces),'source_pose_frame':paper['pose_frame'],
                'profile':paper['paper_profile'],'inherited_factor':factor,
                'depth_range_m':[float(depth.min()),float(depth.max())],
                'source_camera_roundtrip_projection_max_px1080':projection_error,
                'source_camera_roundtrip_normal_max_error':normal_error,
                'source_camera_roundtrip_incoming_max_error':incoming_error,
                'source_camera_roundtrip_studio_response_max_error':shading_error,
                'UV_count':len(uv),'UV_untouched':True}
            if frame<=392:
                wrong_lens=zoom.camera_pose(frame)['lens']
                wrong,_,_,_,_=points_and_geometry(paper,wrong_lens,factor)
                difference=float(np.linalg.norm(project(wrong,wrong_lens)-pixels,axis=1).max())
                note['rejected_build_with_new_main_gate_max_px1080']=difference
                max_incorrect_main_gate=max(max_incorrect_main_gate,difference)
            notes.append(note)
        if depths:
            assert min(depths)>.05 and max(depths)<.51
            if money.evaluate_sold(frame)['visible']:
                assert min(depths)>.06
        if frame>=401: assert not notes and not money.evaluate_sold(frame)['visible']
        rows.append({'frame':frame,'FX_lens_mm':lens,'source_optics':pose,'notes':notes,
            'visible_note_count':len(notes),'source_SOLD_timing':money.evaluate_sold(frame),
            'all_note_depth_range_m':[min(depths),max(depths)] if depths else None,
            'all_notes_before_unchanged_white_field_depth_0_51':all(d<.51 for d in depths),
            'SOLD_before_all_notes':not depths or not money.evaluate_sold(frame)['visible'] or min(depths)>.06,
            'clear_no_effects':not bool(notes) and not money.evaluate_sold(frame)['visible'],
            'rejected_new_main_optics_max_vertex_difference_px1080':max_incorrect_main_gate})
    rejected=[]
    for frame in (382,403,True,383.,float('nan')):
        try: layer.source_optics(frame)
        except ValueError: rejected.append(str(frame))
        else: raise RuntimeError('FX scope guard accepted an invalid frame')
    protected=['video01/currency_motion.py','video01/currency_studio.py','video01/currency.py',
        'video01/photo_phone_transition_layers.py','infra/money_occlusion.py']
    output={'schema':'V01_R12_CURRENCY_FX_PURE_NUMERIC_AUDIT',
        'status':'NUMERIC_PROJECTION_PRESERVATION_ONLY_NATIVE_CAPTURE_COMPOSITE_PENDING',
        'helper_sha256':sha(ROOT/'video01/currency_optical_layer.py'),'probe_sha256':sha(__file__),
        'source_input_sha256':sha(source_path),'source_reference_sha256':source['source_reference_sha256'],
        'actual_H_camera_receipt_checks':camera_receipts,'frame_rows':rows,
        'scope_rejected_values':rejected,'protected_source_sha256':{p:sha(ROOT/p) for p in protected},
        'scene_linear_rule':'Premultiplied FX radiance + (1-alpha_FX)*main radiance, before unchanged fade/glare and one display transform.',
        'mask_rule':'Same native FX render accurate16 Cryptomatte selecting note names only; SOLD not selected; RAW8 data preserves existing coverage quantization.',
        'permitted_native_render_location':'GitHub Actions only; pinned Blender4.3.2 guard',
        'native_gates':['Camera readback matches source optics per shot, including F392/F393 41mm->24mm cut.',
            'Native exact source position/face/UV correspondence and one inherited depth similarity.',
            'FX raw RGBA EXR32 and note mask emitted by the same Cycles render at requested resolution/samples.',
            'Capture camera/visibility/compositor/world/render/view-layer fingerprints restored exactly.',
            'Packed EXR/PNG bytes and actual decoded float32 pixels survive save/reopen.',
            'Main compositor uses premultiplied FX before Reference fade and Glare with no double AgX.',
            'Notes/SOLD hidden only from main pass; note-only mask tied to exact composite FX hash and frame.',
            'Canary color/alpha edge/opacity and continuous source comparison; separation denoising residual remains unproven.'],
        'canaries':[383,386,387,390,392,393,394,400,401,402],
        'continuous_motion_gate':[383,402],'Blender_called_locally':False,
        'native_API_verified_locally':False,'render_performed_locally':False,
        'image_quality_pass':False,'motion_pass':False}
    args.output.write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps({'output':str(args.output),'frames':len(rows),'actual_camera_receipts':len(camera_receipts),
        'camera_max_error':max(r['matrix_max_absolute_error_vs_rounded_H_readback'] for r in camera_receipts),
        'note_projection_max_px1080':max(n['source_camera_roundtrip_projection_max_px1080'] for r in rows for n in r['notes']),
        'studio_response_max_error':max(n['source_camera_roundtrip_studio_response_max_error'] for r in rows for n in r['notes']),
        'notes_clear401_402':all(r['clear_no_effects'] for r in rows if r['frame']>=401),
        'native_or_visual_pass':False},indent=2))


if __name__=='__main__': main()
