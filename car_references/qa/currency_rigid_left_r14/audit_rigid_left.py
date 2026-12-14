"""Pure integration/metric/ordering QA; never imports Blender or renders."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import struct
import sys

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from car_references.video01 import currency_hero_wave as HERO
from car_references.video01 import currency_rigid_left_r14 as RIGID
from car_references.video01.currency_optical_layer import source_optics
from car_references.video01.currency_studio import studio_response
QA = Path(__file__).resolve().parent
GATES = {
    41: [-.24695123100053884, .24695123100053884,
         -.4390244106676246, .4390244106676246],
    24: [-.42187498742714563, .42187498742714563,
         -.7499999776482589, .7499999776482589],
}


def packed(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def sha(value):
    return hashlib.sha256(packed(value)).hexdigest()


def sequential_sum(values, start=0):
    # Exact native Blender Python3.11 accumulator, independent of the QA
    # host's Python3.12+ compensated built-in sum. No production modification.
    for value in values:
        start += value
    return start


def f32(values):
    return b''.join(struct.pack('<f', float(x)) for x in values)


def projection_hash(module, pose, gate):
    vertices, faces, uv, location, _, _ = module.project_paper(pose, gate)
    payload = {
        'positions_f32_sha256': hashlib.sha256(f32(x for p in vertices for x in p)).hexdigest(),
        'faces_sha256': sha(faces),
        'uv_f32_sha256': hashlib.sha256(f32(x for p in uv for x in p)).hexdigest(),
        'location_f32_sha256': hashlib.sha256(f32(location)).hexdigest(),
        'rotation_f32_sha256': hashlib.sha256(f32(pose['rotation'])).hexdigest(),
    }
    return sha(payload)


def _clip(poly, axis, limit, above):
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        ia = a[axis] >= limit if above else a[axis] <= limit
        ib = b[axis] >= limit if above else b[axis] <= limit
        if ia:
            out.append(a)
        if ia != ib:
            t = (limit-a[axis])/(b[axis]-a[axis])
            out.append(tuple(x+(y-x)*t for x,y in zip(a,b)))
    return out


def paper_roi_area(module, pose, gate, roi):
    vertices, faces, _, location, _, _ = module.project_paper(pose, gate)
    points = []
    for v in vertices:
        p = tuple(a+b for a,b in zip(module._rotate(v, pose['rotation']), location))
        points.append(((p[0]/-p[2]-gate[0])/(gate[1]-gate[0])*1080,
                       (gate[3]-p[1]/-p[2])/(gate[3]-gate[2])*1920))
    area = 0.
    for face in faces:
        for j in range(1, len(face)-1):
            poly = [points[i] for i in (face[0], face[j], face[j+1])]
            for axis, limit, above in ((0,roi[0],True),(0,roi[2],False),
                                       (1,roi[1],True),(1,roi[3],False)):
                if not poly:
                    break
                poly = _clip(poly, axis, limit, above)
            if poly:
                area += abs(sum(a[0]*b[1]-a[1]*b[0]
                                for a,b in zip(poly,poly[1:]+poly[:1])))*.5
    return area


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--candidate-source', type=Path,
                        default=REPO/'car_references/video01/currency_motion.py')
    args = parser.parse_args()
    contract = json.loads((QA/'INTEGRATION_SOURCE_CONTRACT.json').read_text())
    source = args.candidate_source.read_bytes()
    if hashlib.sha256(source).hexdigest() != contract['integrated_sha256']:
        raise RuntimeError('Numeric QA requires the exact reviewed integrated motion source')
    spec = importlib.util.spec_from_file_location('car_references.video01._rigid_left_numeric_candidate', args.candidate_source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.sum = sequential_sum
    HERO.sum = sequential_sum
    base = json.loads((QA/'BASELINE_PROTECTED36_PROOF.json').read_text())
    report = {
        'schema':'R14_RIGID_LEFT_NUMERIC_INTEGRATION_AUDIT',
        'candidate_motion_sha256':contract['integrated_sha256'],
        'candidate_helper_sha256':hashlib.sha256(Path(RIGID.__file__).read_bytes()).hexdigest(),
        'candidate_data_sha256':RIGID.DATA_SHA256,
        'baseline_motion_sha256':contract['base_sha256'],
        'gate_provenance':'Actual verified J run49232568446 native gate contracts, exact41/24mm portrait gates',
        'native_sum_replay':'Blender Python3.11 sequential accumulator; no production edit',
        'no_local_blender_or_render':True, 'native_pass':False,
        'visual_pass':False, 'motion_pass':False, 'frames':{}, 'held_pairs':{},
    }
    shapes = {4:set(), 11:set()}
    effective = {}
    for frame in range(383, 403):
        poses = module.evaluate_money_tracks(frame)
        if frame >= 401:
            assert poses == []
            report['frames'][str(frame)] = {'currency_clear':True}
            continue
        assert len(poses) == 38 and sorted(p['id'] for p in poses) == list(range(38))
        gate = GATES[int(source_optics(frame)['lens'])]
        before = base['frames'][str(frame)]
        other = [p for p in poses if p['id'] not in RIGID.SELECTED_IDS]
        assert sha(other) == before['other36_pose_sha256']
        assert {str(p['id']):projection_hash(module,p,gate) for p in other} == before['other36_projection_sha256']
        assert module.evaluate_sold(frame) == before['SOLD']
        assert [p['opacity'] for p in poses] == before['opacity']
        factor = .5 if frame <= 387 else 1.
        rows = {}
        visible = []
        for pose in poses:
            vertices, faces, uv, location, bounds, depths = module.project_paper(pose, gate)
            if not (bounds[2]<0 or bounds[0]>1 or bounds[3]<0 or bounds[1]>1):
                visible.append(pose['id'])
                assert depths[0]*factor > .05
            if pose['id'] not in RIGID.SELECTED_IDS:
                continue
            native_vertices = [tuple(struct.unpack('<f',struct.pack('<f',v))[0] for v in p) for p in vertices]
            evaluated_shape = [tuple(v*factor for v in p) for p in native_vertices]
            shape_hash = hashlib.sha256(f32(v for p in evaluated_shape for v in p)).hexdigest()
            shapes[pose['id']].add(shape_hash)
            rows[str(pose['id'])] = {
                'centre_depth_before_similarity_m':-location[2],
                'centre_depth_after_similarity_m':-location[2]*factor,
                'evaluated_depth_range_m':[depths[0]*factor,depths[1]*factor],
                'bounds_uv':bounds, 'evaluated_intrinsic_f32_sha256':shape_hash,
                'nominal_evaluated_long_arc_m':RIGID.LONG_ARC_M,
                'geometry_profile':pose['paper_profile'],
                'native_RNA_location_rounding_exact':all(struct.unpack('<f',struct.pack('<f',v))[0]==v for v in location),
                'mid_normal_studio_response':studio_response(module._rotate((0,0,1),pose['rotation'])),
            }
            effective[frame, pose['id']] = [tuple(a+factor*b for a,b in zip(module._rotate(v,pose['rotation']),location))
                                           for v in evaluated_shape]
        report['frames'][str(frame)] = {'protected36_pose_and_projection_exact':True,
            'SOLD_and_opacity_exact':True, 'configured_count':38, 'candidate_visible_ids':visible,
            'selected':rows}
    assert all(len(values)==1 for values in shapes.values())
    report['selected_evaluated_geometry_fixed_all18_frames'] = True
    for frame, held in RIGID.HOLDS.items():
        errors = {str(i):max(abs(a-b) for p,q in zip(effective[frame,i],effective[held,i])
                                      for a,b in zip(p,q)) for i in RIGID.SELECTED_IDS}
        assert max(errors.values()) == 0
        report['held_pairs'][f'{held}->{frame}'] = {'evaluated_camera_local_vertex_error_m':errors,
            'opacity400_only_remains_independent':frame==400}
    poses = module.evaluate_money_tracks(393)
    gate = GATES[24];roi = [30,1140,490,1360]
    target = next(p for p in poses if p['id']==11)
    area = paper_roi_area(module,target,gate,roi)
    others = []
    for p in poses:
        if p['id']==11:continue
        bounds = module.project_paper(p,gate)[4]
        if not (bounds[2]*1080<roi[0] or bounds[0]*1080>roi[2]
                or bounds[3]*1920<roi[1] or bounds[1]*1920>roi[3]):others.append(p['id'])
    assert area > 20000 and not others
    report['F393_lower_left_gap_prediction'] = {'source1080_ROI':roi,
        'actual_J_prior_note_mask_zero':True,'candidate_G_projected_triangle_area_px2':area,
        'other_note_projected_bounds_overlapping_ROI':others,
        'this_is_numeric_support_not_a_native_mask_pass':True}
    rejected = []
    for label, mutation in [('wrong_optical_factor',lambda p:p.update(rigid_optical_similarity_factor=.5)),
                            ('changed_intrinsic_phase',lambda p:p.update(curl_phase=p['curl_phase']+.1))]:
        p=dict(target);mutation(p)
        try:RIGID.native_metric_placement(p,gate)
        except RuntimeError:rejected.append(label)
        else:raise AssertionError('Counterexample passed: '+label)
    try:RIGID.override_tracks(poses,393)
    except RuntimeError:rejected.append('duplicate_application')
    else:raise AssertionError('Duplicate application passed')
    report['meaningful_guard_counterexamples_rejected']=rejected
    report['status']='PURE_ISOLATION_FIXED_GEOMETRY_NEAR_GUARD_AND_HOLD_CHECKS_PASS_NATIVE_PENDING'
    (QA/'NUMERIC_INTEGRATION_AUDIT.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'fixed_geometry':True,
                      'F393_G_support_px2':area,'native_pass':False},indent=2))


if __name__ == '__main__':
    main()
