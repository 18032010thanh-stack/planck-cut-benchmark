#!/usr/bin/env python3
"""Append one dependent assembly job only to an explicit full V01 request.

The normal canary generator and both active workflows remain unchanged.
Private reference audio/video is never an input to the GitHub assembly job.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

from generate_direct_workflow import build_workflow
from assemble_github_v01 import validate_full_request
from plan import ROOT, validate_request

TEMPLATE = Path(__file__).with_name('full_v01_assembly_job.yml')


def build_full_workflow(normal_template, request_bytes):
    request = validate_request(json.loads(request_bytes))
    validate_full_request(request)
    rendered = build_workflow(normal_template, request_bytes)
    if '  assemble_v01_intermediate:' in rendered:
        raise ValueError('Full V01 assembly is already in this workflow')
    job = TEMPLATE.read_text()
    if 'needs: [render]' not in job or 'if: ${{ success() }}' not in job:
        raise ValueError('The full assembly template lost its dependency/success gate')
    return rendered.rstrip()+'\n'+job


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = build_full_workflow((ROOT/'.github/workflows/car-references.yml').read_text(), args.request.read_bytes())
    args.output.write_text(result)
    print(json.dumps({'workflow': str(args.output), 'sha256': hashlib.sha256(result.encode()).hexdigest(),
                      'full_v01_only': True, 'private_reference_inputs': False}))


if __name__ == '__main__':
    main()
