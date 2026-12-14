#!/usr/bin/env python3
"""Create one self-contained replay workflow; never create commits or dispatch."""
import argparse
from pathlib import Path
import re

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


class Literal(str):
    pass


class Dumper(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


Dumper.add_representer(Literal, lambda dumper, value: dumper.represent_scalar('tag:yaml.org,2002:str', value, style='|'))


def build(base, run_id, attempt, job_ids):
    canary = yaml.safe_load((ROOT / '.github/workflows/car-noble-container-canary.yml').read_text())
    baseline = canary['jobs']['native-f500']
    bootstrap = baseline['steps'][0]['run']
    checkout = {'uses': 'actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683',
                'with': {'ref': '${{ github.sha }}', 'persist-credentials': False, 'fetch-depth': 2}}
    workspace_ownership = {
        'name': 'Trust only this checked-out workspace under the container HOME',
        'run': Literal('git config --global --add safe.directory "$GITHUB_WORKSPACE"\n'
                       'test "$(git rev-parse HEAD)" = "$GITHUB_SHA"\n'),
    }
    asset_cache = next(step for step in baseline['steps'] if 'car_references/assets/**/*.glb' in str(step))
    blender_cache = next(step for step in baseline['steps'] if 'dreamhouse-blender' in str(step) and 'uses' in step)
    image = baseline['container']['image']
    upload = 'actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02'
    transport = '/usr/bin/python3 -c "$CAR_REPLAY_TRANSPORT_PY" '
    token = {'GH_TOKEN': '${{ github.token }}'}

    def artifacts(name, path):
        return {'uses': upload, 'if': 'always()', 'with': {
            'name': name, 'path': Literal(path), 'if-no-files-found': 'warn',
            'retention-days': 90, 'compression-level': 0}}

    def call(phase, name, step_id=None, condition=None, github_api=False):
        step = {'name': name, 'run': transport + phase}
        if step_id:
            step['id'] = step_id
        if condition:
            step['if'] = condition
        if github_api:
            step['env'] = token
        return step

    has_jobs = "steps.select.outputs.has_jobs == 'true'"
    eligible = "steps.scope.outputs.eligible == 'true'"
    plan_assets = {**asset_cache, 'if': has_jobs,
                   'with': {**asset_cache['with'], 'key': '${{ steps.plan.outputs.asset_cache_key }}'}}
    render_assets = {**asset_cache, 'if': eligible,
                     'with': {**asset_cache['with'], 'key': '${{ needs.plan.outputs.asset_cache_key }}'}}
    common = {'runs-on': 'ubuntu-22.04', 'container': {'image': image},
              'defaults': {'run': {'shell': 'bash'}}}
    plan_steps = [
        {'name': 'Bootstrap the same Noble runtime as the compatibility canary', 'run': Literal(bootstrap)},
        checkout,
        workspace_ownership,
        call('lineage', 'Verify one added workflow and exact original tracked tree'),
        {'id': 'plan', 'run': 'python car_references/infra/plan.py'},
        call('select', 'Select only explicit original chunks not already executed', 'select', github_api=True),
        {'uses': upload, 'with': {'name': '${{ steps.plan.outputs.plan_artifact_name }}',
                                 'path': 'car_render_plan.json', 'if-no-files-found': 'error', 'retention-days': 90}},
        plan_assets,
        {'name': 'Keep original asset dependency selection', 'if': has_jobs,
         'run': 'python car_references/infra/setup_dependencies.py --asset-preparation'},
        {'name': 'Prepare and revalidate original locked assets', 'if': has_jobs,
         'run': 'python car_references/infra/prepare_assets.py --plan car_render_plan.json --workers 4'},
        artifacts('car-replay-plan-receipts-${{ github.run_id }}-${{ github.run_attempt }}', 'car_output/receipts'),
    ]
    render_steps = [
        {'name': 'Bootstrap the same Noble runtime as the compatibility canary', 'run': Literal(bootstrap)},
        checkout,
        workspace_ownership,
        call('lineage', 'Verify exact original source tree in this render checkout'),
        {'uses': 'actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093',
         'with': {'name': '${{ needs.plan.outputs.plan_artifact_name }}', 'path': '.'}},
        call('before_setup', 'Check original chunk again before render setup', 'scope', github_api=True),
        {**blender_cache, 'if': eligible},
        {'name': 'Install unchanged frame-selected dependencies', 'if': eligible,
         'run': 'python car_references/infra/setup_dependencies.py'},
        {'name': 'Use the unchanged pinned Blender setup', 'if': eligible,
         'run': 'bash car_references/infra/setup_blender.sh'},
        render_assets,
        {'name': 'Revalidate selected locked assets', 'if': eligible,
         'run': 'python car_references/infra/prepare_assets.py --plan car_render_plan.json --workers 4'},
        call('runtime', 'Record actual Noble ABI and renderer', condition=eligible),
        call('before_blender', 'Recheck original execution immediately before Blender', 'recheck', eligible, True),
        {'id': 'native', 'name': 'Render explicit frame chunk and verify saved scene',
         'if': "steps.recheck.outputs.eligible == 'true'",
         'run': 'python car_references/infra/render_job.py --job "$CAR_JOB_ID"'},
        call('after', 'Bind original-parent provenance to actual native replay receipts',
             condition="success() && steps.native.conclusion == 'success'"),
        artifacts('car-replay-frames-${{ github.run_id }}-${{ github.run_attempt }}-${{ matrix.id }}', 'car_output/frames'),
        artifacts('car-replay-scenes-${{ github.run_id }}-${{ github.run_attempt }}-${{ matrix.id }}', 'car_output/scenes'),
        artifacts('car-replay-receipts-${{ github.run_id }}-${{ github.run_attempt }}-${{ matrix.id }}', 'car_output/receipts'),
    ]
    return {
        'name': 'Car exact-source replay on Noble container',
        'on': {'push': {'branches': ['car-replay-noble/**'], 'paths': ['.github/workflows/car-noble-replay.yml']},
               'workflow_dispatch': None},
        'permissions': {'contents': 'read', 'actions': 'read'},
        'concurrency': {'group': 'car-noble-replay-${{ github.ref }}-${{ github.sha }}', 'cancel-in-progress': False},
        'env': {
            'DEBIAN_FRONTEND': 'noninteractive', 'CAR_REPLAY_BASE_SHA': base,
            'CAR_ORIGINAL_RUN_ID': str(run_id), 'CAR_ORIGINAL_RUN_ATTEMPT': str(attempt),
            'CAR_REPLAY_JOB_IDS_JSON': __import__('json').dumps(job_ids, separators=(',', ':')),
            'CAR_EVENT_WORKFLOW_SHA': '${{ github.workflow_sha }}',
            'CAR_CONTAINER_IMAGE': image, 'CAR_OPENVDB_PYTHON': '/usr/bin/python3',
            'LIBGL_ALWAYS_SOFTWARE': '1', 'MESA_GL_VERSION_OVERRIDE': '4.5',
            'CAR_REPLAY_TRANSPORT_PY': Literal((HERE / 'noble_replay_transport.py').read_text()),
        },
        'jobs': {
            'plan': {**common, 'timeout-minutes': 20, 'outputs': {
                'matrix': '${{ steps.select.outputs.matrix }}', 'has_jobs': '${{ steps.select.outputs.has_jobs }}',
                'parallel': '${{ steps.plan.outputs.parallel }}', 'asset_cache_key': '${{ steps.plan.outputs.asset_cache_key }}',
                'plan_artifact_name': '${{ steps.plan.outputs.plan_artifact_name }}'}, 'steps': plan_steps},
            'render': {**common, 'needs': ['plan'], 'if': "needs.plan.outputs.has_jobs == 'true'",
                       'timeout-minutes': '${{ matrix.timeout_minutes }}',
                       'env': {'CAR_JOB_ID': '${{ matrix.id }}'},
                       'strategy': {'fail-fast': False, 'max-parallel': '${{ fromJSON(needs.plan.outputs.parallel) }}',
                                    'matrix': '${{ fromJSON(needs.plan.outputs.matrix) }}'}, 'steps': render_steps},
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-sha', required=True)
    parser.add_argument('--original-run', type=int, required=True)
    parser.add_argument('--original-attempt', type=int, default=1)
    parser.add_argument('--job-id', action='append', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r'[0-9a-f]{40}', args.base_sha) or args.original_run <= 0 or args.original_attempt <= 0:
        parser.error('Full original source SHA and positive run/attempt are required')
    if (any(not re.fullmatch(r'v01-\d{3}-\d{6}-\d{6}', key) for key in args.job_id)
            or len(args.job_id) != len(set(args.job_id))):
        parser.error('Unique original job IDs are required')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(yaml.dump(build(args.base_sha, args.original_run, args.original_attempt, args.job_id),
                                     Dumper=Dumper, sort_keys=False, width=110))
    print(str(args.output))


if __name__ == '__main__':
    main()
