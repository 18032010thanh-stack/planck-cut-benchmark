#!/usr/bin/env python3
"""Verify recovered native frames against one immutable GitHub plan.

This is postprocessing only. Partial recovery is explicit and never implies
visual, motion or full-film acceptance. Scene ZIP bytes need separate checks.
"""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image


def audit(root, source, run, attempt):
    plan=json.loads((root/'plan/car_render_plan.json').read_text())
    identity=dict(plan);expected=identity.pop('plan_id')
    digest=hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    if digest!=expected or plan['git_sha']!=source:raise ValueError('Plan/source identity mismatch')
    request=plan['request'];planned={j['id']:j['frames'] for j in plan['jobs']}
    rows=[];jobs=[];seen=set()
    for path in sorted(root.glob('receipts*/job_receipt.json')):
        receipt=json.loads(path.read_text())
        if (receipt['git_sha'],receipt['plan_id'],str(receipt['run_id']),str(receipt['run_attempt']))!=(source,expected,str(run),str(attempt)):
            raise ValueError(f'Mixed source/plan/run/attempt: {path}')
        if not receipt['status'].startswith('TECHNICAL_PASS') or receipt['missing_frames']:
            raise ValueError(f'Failed or incomplete receipt selected: {path}')
        if receipt['expected_frames']!=planned.get(receipt['id']):raise ValueError('Unplanned job')
        if [r['frame_zero_based'] for r in receipt['frames']]!=receipt['expected_frames']:
            raise ValueError('Receipt frame order/coverage mismatch')
        records={r['frame_zero_based']:r for r in json.loads((path.parent/'frame_records.json').read_text())}
        for row in receipt['frames']:
            frame=row['frame_zero_based']
            if frame in seen:raise ValueError('Ambiguous duplicate frame receipt')
            seen.add(frame)
            if row['file']!=f'frame_{frame:06d}.png':raise ValueError('Unexpected filename')
            image=root/'frames'/row['file'];data=image.read_bytes()
            if hashlib.sha256(data).hexdigest()!=row['sha256'] or row['sha256']!=records[frame]['sha256']:
                raise ValueError(f'PNG hash mismatch: {frame}')
            if len(data)!=row['bytes']:raise ValueError('PNG size mismatch')
            if (row['width'],row['height'],row['samples'])!=(request['width'],request['height'],request['samples']):
                raise ValueError('Mixed quality profile')
            with Image.open(image) as im:
                im.load()
                if im.size!=(request['width'],request['height']):raise ValueError('Decoded dimensions mismatch')
            rows.append({k:row[k] for k in ('frame_zero_based','file','sha256','bytes','width','height','samples','fps','render_seconds')})
        jobs.append({'id':receipt['id'],'receipt_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                     'frames':receipt['expected_frames'],'reported_scene_files':len(receipt['scene_files'])})
    if seen-set(request['frames']):raise ValueError('Unexpected extra frames')
    pending=sorted(set(request['frames'])-seen)
    return {'schema':1,'source_sha':source,'run_id':run,'run_attempt':attempt,'plan_id':expected,
        'request_id':request['request_id'],'status':'PARTIAL_TECHNICAL_PASS_ONLY' if pending else 'TECHNICAL_FRAMES_PASS_ONLY',
        'expected_frames':request['frames'],'verified_frame_count':len(rows),'verified_frames':sorted(seen),
        'pending_frames':pending,'jobs':jobs,'frames':sorted(rows,key=lambda r:r['frame_zero_based']),
        'checks':['Immutable plan hash','Explicit source/run/attempt identity','Planned successful job frames',
                  'PNG SHA256 against job receipt and frame record','PNG full decode/dimensions/quality'],
        'limitations':['Packed-scene save/reopen is receipt evidence; scene ZIP bytes not independently audited here',
                       'No visual/motion/full-film/final acceptance follows from this audit']}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True)
    p.add_argument('--source',required=True);p.add_argument('--run',type=int,required=True)
    p.add_argument('--attempt',type=int,default=1);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();result=audit(args.root,args.source,args.run,args.attempt)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('status','verified_frame_count','pending_frames','source_sha','run_id')}))
