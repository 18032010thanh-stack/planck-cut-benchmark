#!/usr/bin/env python3
"""Generate a separate review workflow; never mutate the active native matrix."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from assemble_environment_review import ROOT, validate_manifest

TEMPLATE=Path(__file__).with_name('environment_review_assembly_workflow.yml')


def build_workflow(integration_path):
    path=Path(integration_path).resolve()
    if not path.is_relative_to(ROOT/'car_references/qa') or path.suffix!='.json':
        raise ValueError('Approved integration must be a repository QA JSON file')
    relative=str(path.relative_to(ROOT))
    if not re.fullmatch('[A-Za-z0-9_./-]+',relative):
        raise ValueError('Integration path cannot contain shell/YAML control characters')
    validate_manifest(json.loads(path.read_text()))
    data=TEMPLATE.read_text()
    if data.count('__INTEGRATION_PATH__')!=3 or data.count('__INTEGRATION_SHA256__')!=1:
        raise ValueError('The review template has an unexpected integration binding')
    data=data.replace('__INTEGRATION_PATH__',relative).replace('__INTEGRATION_SHA256__',hashlib.sha256(path.read_bytes()).hexdigest())
    return data


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--integration',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    protected={ROOT/'.github/workflows/car-references.yml',ROOT/'.github/workflows/car-references-direct.yml'}
    if args.output.resolve()in protected:
        raise ValueError('Environment review workflow must be separate from both native render workflows')
    value=build_workflow(args.integration);args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(value)
    print(json.dumps({'review_workflow':str(args.output),'sha256':hashlib.sha256(value.encode()).hexdigest(),
                      'native_render_workflows_unchanged':True,'environment_gate_pass':False}))


if __name__=='__main__':main()
