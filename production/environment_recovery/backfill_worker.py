#!/usr/bin/env python3
"""Run unchanged original worker; add truthful checkout/workflow identity evidence."""
import argparse
import os
from pathlib import Path
import sys

from recover_environment import CONTRACT_SHA, SOURCE, ATTESTATION, SCENE, TIMELINE
from recover_environment import read, write, sha, require, verify_checkout


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-root',required=True);p.add_argument('--job-id',required=True)
    p.add_argument('--contract',default=str(Path(__file__).with_name('render_source_contract.json')))
    args=p.parse_args()
    require(os.environ.get('GITHUB_ACTIONS')=='true','Backfill runs on GitHub Actions only')
    root=Path(args.source_root).resolve()
    contract_path=Path(args.contract).resolve()
    contract,request=verify_checkout(root,contract_path)
    job=next((j for j in request['jobs'] if j['id']==args.job_id),None)
    require(job is not None,'Backfill ID must be explicitly in the original full request')
    require(not (root/'uphill-output').exists(),'Refuse to mix a previous worker output')
    os.environ['RENDER_JOB_ID']=args.job_id
    os.environ['UPHILL_REQUEST_PATH']='uphill/request.json'
    # Never overwrite GITHUB_SHA/RUN_ID/RUN_ATTEMPT. The original receipt stays verbatim.
    sys.path.insert(0,str(root));os.chdir(root)
    from uphill.render import main as render_original
    try:
        render_original()
    finally:
        receipt=root/'uphill-output/receipt.json'
        if receipt.exists():
            verify_checkout(root,contract_path)
            report=read(receipt);timeline=receipt.parent/TIMELINE
            proof=dict(schema='uphill.render-source-attestation/v1',render_source_commit=SOURCE,
                workflow_commit=os.environ['GITHUB_SHA'],workflow_ref=os.environ.get('GITHUB_WORKFLOW_REF'),
                run_id=int(os.environ['GITHUB_RUN_ID']),run_attempt=int(os.environ['GITHUB_RUN_ATTEMPT']),
                job_id=args.job_id,request_sha256=contract['request_sha256'],source_contract_sha256=CONTRACT_SHA,
                source_hashes=contract['source_hashes'],receipt_sha256=sha(receipt),
                receipt_source_commit=report['source_commit'],technical_status=report.get('technical_status'),
                interaction_timeline_sha256=sha(timeline) if timeline.exists() else None,
                adapter_sha256=sha(__file__),runner_label='ubuntu-24.04',
                legacy_field_semantics='Unchanged render.py records workflow GITHUB_SHA in source_commit; actual checked-out render source is render_source_commit above.')
            write(receipt.parent/ATTESTATION,proof)


if __name__=='__main__':main()
