#!/usr/bin/env python3
"""Generate a static direct matrix from an explicit, validated request.

The normal render job is reused verbatim except for its plan acquisition,
the corresponding asset-cache output references and its workflow identity.
This removes a separate queued planning job without bypassing planning,
asset verification, native rendering, saved-scene checks or runtime receipts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from direct_plan import REQUEST, WORKFLOW, matrix_for
from plan import ROOT, validate_request


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Normal workflow template no longer has the expected unique block: ' + old[:90])
    return text.replace(old, new, 1)


def build_workflow(template, request_bytes):
    request = validate_request(json.loads(request_bytes))
    matrix = json.dumps(matrix_for(request), separators=(',', ':'))
    digest = hashlib.sha256(request_bytes).hexdigest()
    prefix, jobs = template.split('\njobs:\n', 1)
    prefix = replace_once(prefix, 'name: Car reference videos isolated production',
                          'name: Car reference direct native production')
    prefix = replace_once(prefix, 'paths: [car_references/render_request.json]',
                          'paths: [car_references/direct_render_request.json]')
    prefix = replace_once(prefix, 'group: car-references-', 'group: car-references-direct-')
    prefix += "\n  CAR_DIRECT_REQUEST_SHA256: '" + digest + "'\n  CAR_DIRECT_MATRIX_JSON: '" + matrix + "'\n"
    render = '  render:\n' + jobs.split('\n  render:\n', 1)[1]
    render = replace_once(render, '    needs: [plan]\n', '')
    if request.get('direct_runner_hosts'):
        render = replace_once(render, '    runs-on: ubuntu-22.04',
                              '    runs-on: ${{ matrix.runner_host }}')
        render = replace_once(render, "'requested_host_label': 'ubuntu-22.04'",
                              "'requested_host_label': '${{ matrix.runner_host }}'")
    render = replace_once(render, '      max-parallel: ${{ fromJSON(needs.plan.outputs.parallel) }}',
                          '      max-parallel: ' + str(request['max_parallel']))
    render = replace_once(render, '      matrix: ${{ fromJSON(needs.plan.outputs.matrix) }}',
                          "      matrix: ${{ fromJSON('" + matrix + "') }}")
    old = '''      - uses: actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093
        with:
          name: ${{ needs.plan.outputs.plan_artifact_name }}
          path: .
'''
    new = '''      - id: plan
        name: Bind the explicit request and plan in this render job
        env:
          CAR_JOB_ID: ${{ matrix.id }}
          CAR_MATRIX_TIMEOUT: ${{ matrix.timeout_minutes }}
        run: python car_references/infra/direct_plan.py
      - uses: actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02
        with:
          name: car-direct-plan-${{ github.run_id }}-${{ github.run_attempt }}-${{ matrix.id }}
          path: car_render_plan.json
          if-no-files-found: error
          retention-days: 90
'''
    render = replace_once(render, old, new)
    if request.get('direct_runner_hosts'):
        render = replace_once(render, '          CAR_MATRIX_TIMEOUT: ${{ matrix.timeout_minutes }}\n',
            '          CAR_MATRIX_TIMEOUT: ${{ matrix.timeout_minutes }}\n'
            '          CAR_MATRIX_RUNNER_HOST: ${{ matrix.runner_host }}\n')
    render = render.replace('needs.plan.outputs.has_assets', 'steps.plan.outputs.has_assets')
    render = render.replace('needs.plan.outputs.asset_cache_key', 'steps.plan.outputs.asset_cache_key')
    render = replace_once(render, "workflow = Path('.github/workflows/car-references.yml')",
                          "workflow = Path('.github/workflows/car-references-direct.yml')")
    if 'needs.plan' in render or 'download-artifact@' in render:
        raise ValueError('Direct workflow still depends on a separate planning job')
    return prefix + '\njobs:\n' + render


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--request', type=Path, default=ROOT / REQUEST)
    parser.add_argument('--output', type=Path, default=ROOT / WORKFLOW)
    args = parser.parse_args()
    result = build_workflow((ROOT / '.github/workflows/car-references.yml').read_text(),
                            args.request.read_bytes())
    args.output.write_text(result)
    print(json.dumps({'workflow': str(args.output), 'sha256': hashlib.sha256(result.encode()).hexdigest()}))


if __name__ == '__main__':
    main()
