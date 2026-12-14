#!/usr/bin/env python3
"""Bind existing camera measurements to a committed scoped request; never measure/render."""
import argparse
import json
from pathlib import Path
import subprocess
from camera_replacement_contract import BASELINE_SOURCE, digest, require, validate_proof


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','measurements','generator','patch','output'):
        p.add_argument('--'+name,required=True)
    p.add_argument('--contract',default=str(Path(__file__).with_name('render_source_contract.json')))
    args=p.parse_args();root=Path(args.source_root).resolve();out=Path(args.output).resolve()
    require(not out.exists(),'Use a new binding output directory')
    def git(commit,name):
        return subprocess.check_output(['git','-C',str(root),'show',commit+':'+name])
    commit=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
    old_bytes=Path(args.contract).read_bytes();old=json.loads(old_bytes)
    measured_bytes=Path(args.measurements).read_bytes();measured=json.loads(measured_bytes)
    names=set(old['bundle_files'])|{'uphill/camera_repair_request.json','uphill/camera_repair_equivalence_manifest.json'}
    files={n:(root/n).read_bytes() for n in names}
    require(all(data==git(commit,n) for n,data in files.items()),'Commit final request/source bytes before binding')
    actual={p.relative_to(root).as_posix() for p in (root/'uphill').iterdir()
            if p.suffix in {'.py','.json','.mjs','.txt'}}
    hashes={n:digest(data) for n,data in files.items() if n.startswith('uphill/')
            and Path(n).suffix in {'.py','.json','.mjs','.txt'}}
    require(set(hashes)==actual,'Unexpected source file outside the declared native package')
    parent_bytes=git(BASELINE_SOURCE,'uphill/request.json');parent=json.loads(parent_bytes)
    path='uphill/camera_repair_request.json';request=json.loads(files[path])
    proof={k:v for k,v in measured.items() if k not in {'schema','status'}}
    proof.update(schema='uphill.camera-replacement-proof/v1',status='PASS',
        revised_source_commit=commit,measurement_sha256=digest(measured_bytes),
        baseline_source_hashes=old['source_hashes'],revised_source_hashes=hashes,
        parent_request=dict(id=parent['id'],path='uphill/request.json',sha256=digest(parent_bytes)),
        replacement_request=dict(id=request['id'],path=path,sha256=digest(files[path])))
    validate_proof(proof,old_bytes,git(BASELINE_SOURCE,'uphill/native_equivalence_manifest.json'),
        parent_bytes,files[path],files,git(BASELINE_SOURCE,'uphill/scene.py'),
        git(BASELINE_SOURCE,'uphill/native_equivalence.py'),Path(args.patch).read_bytes(),
        measured_bytes,Path(args.generator).read_bytes())
    contract=dict(schema='uphill.camera-replacement-source-contract/v1',render_source_commit=commit,
        request_id=request['id'],request_sha256=digest(files[path]),source_hashes=hashes,
        bundle_files={n:digest(data) for n,data in sorted(files.items())})
    out.mkdir(parents=True)
    def write(name,value):
        (out/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
    write('CAMERA_REPLACEMENT_PROOF.json',proof)
    write('REPLACEMENT_SOURCE_CONTRACT.json',contract)
    for name,source in (('CAMERA_SCOPE_MEASUREMENTS.json',args.measurements),
                        ('MEASUREMENT_GENERATOR.py',args.generator),('CAMERA_REPLACEMENT.patch',args.patch)):
        (out/name).write_bytes(Path(source).read_bytes())
    write('camera_replacement_selection.template.json',dict(schema='uphill.camera-replacement-selection/v1',
        status='PENDING_EXACT_ARTIFACT_SELECTION',proof_sha256=digest((out/'CAMERA_REPLACEMENT_PROOF.json').read_bytes()),
        baseline_selection_sha256=None,revised_source_commit=commit,replacement_request=proof['replacement_request'],
        workers=[dict(job_id=j['id'],artifact_id=None,run_id=None,run_attempt=None,workflow_job_id=None,
                      workflow_commit=None,zip_sha256=None) for j in request['jobs']]))
    print(json.dumps(dict(status='BOUND_TECHNICAL_PROOF_VISUAL_REVIEW_PENDING',source_commit=commit,
        replacement_frames=len(proof['replacement_frames']),proof_sha256=digest((out/'CAMERA_REPLACEMENT_PROOF.json').read_bytes()))))


if __name__=='__main__':main()
