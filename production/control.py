"""Cancel explicitly superseded runs from this task, preserving their artifacts."""
import json
import os
from pathlib import Path
import re
import urllib.error
import urllib.request


def main():
    assert os.environ.get('GITHUB_ACTIONS') == 'true'
    request = json.loads(Path('production/control_request.json').read_text())
    assert request['authorized'] is True and request['operation'] == 'cancel-superseded-runs'
    repo = os.environ['GITHUB_REPOSITORY']
    assert request['repository'] == repo == '18032010thanh-stack/planck-cut-benchmark'
    assert request['branch'] == 'pip-dream-house-master-20261214'
    assert request['workflow_id'] == 452744139
    targets = request['runs']
    assert 1 <= len(targets) <= 4
    assert len({t['id'] for t in targets}) == len(targets)
    result = []

    def api(path, method='GET'):
        req = urllib.request.Request('https://api.github.com/repos/' + repo + path,
            method=method, data=b'' if method == 'POST' else None,
            headers={'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
                     'Accept': 'application/vnd.github+json',
                     'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'dream-house-scoped-run-control'})
        with urllib.request.urlopen(req, timeout=30) as response:
            raw = response.read()
            return response.status, json.loads(raw) if raw else None

    for target in targets:
        run_id = target['id']
        assert type(run_id) is int and run_id > 0 and str(run_id) != os.environ['GITHUB_RUN_ID']
        assert re.fullmatch(r'[0-9a-f]{40}', target['head_sha'])
        assert isinstance(target['reason'], str) and target['reason'].strip()
        _, run = api(f'/actions/runs/{run_id}')
        assert run['head_sha'] == target['head_sha'], 'Producer identity differs; refusing cancellation'
        assert run['head_branch'] == request['branch'] and run['workflow_id'] == request['workflow_id']
        assert run['event'] == 'push' and run['repository']['full_name'] == repo
        row = dict(run_id=run_id, head_sha=run['head_sha'], observed_status=run['status'],
                   reason=target['reason'], artifacts_deleted=False)
        if run['status'] == 'completed':
            row['action'] = 'already-completed-no-change'
        else:
            try:
                status, _ = api(f'/actions/runs/{run_id}/cancel', 'POST')
                assert status == 202
                row['action'] = 'cancellation-accepted'
            except urllib.error.HTTPError as exc:
                # A run may finish between the read and cancellation. Do not retry.
                if exc.code != 409:
                    raise
                _, fresh = api(f'/actions/runs/{run_id}')
                assert fresh['status'] == 'completed', 'Cancellation conflict without completion'
                row['action'] = 'completed-during-request-no-retry'
        result.append(row)
    Path('control-result.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
