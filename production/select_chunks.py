"""Lock only complete, uniquely named chunk artifacts from one exact finishing run.

Duplicates are errors, never silently resolved by latest-upload order. A recovery
can supply an explicit reviewed selection through the request instead.
"""
from pathlib import Path
import argparse, json, os, re, subprocess, hashlib


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--request',required=True)
    ap.add_argument('--run-id',required=True,type=int);ap.add_argument('--output',required=True)
    ap.add_argument('--reuse-selection');ap.add_argument('--reuse-sha256')
    a=ap.parse_args();request=json.loads(Path(a.request).read_text())
    assert bool(a.reuse_selection)==bool(a.reuse_sha256), 'Reuse selection requires its exact digest'
    assert not (a.reuse_selection and request.get('join_selection')), 'Choose one explicit reuse mode'
    override=request.get('join_selection')
    if override:
        p=Path(override['path'])
        assert hashlib.sha256(p.read_bytes()).hexdigest()==override['sha256']
        result=json.loads(p.read_text())
    else:
        repo=os.environ['GITHUB_REPOSITORY'];commit=os.environ['GITHUB_SHA']
        all_artifacts=[];page=1
        while True:
            response=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/actions/runs/{a.run_id}/artifacts?per_page=100&page={page}'],text=True))
            all_artifacts.extend(response['artifacts'])
            if len(all_artifacts)>=response['total_count']:break
            page+=1
        entries=[];covered=set();ranges=set()
        if a.reuse_selection:
            p=Path(a.reuse_selection)
            assert hashlib.sha256(p.read_bytes()).hexdigest()==a.reuse_sha256, 'Reuse selection digest differs'
            entries=json.loads(p.read_text())['artifacts']
            assert len({e['artifact_id'] for e in entries})==len(entries), 'Duplicate reused artifact'
            for e in entries:
                start,end=e['start'],e['end']
                assert 1<=start<=end<=599 and not (covered & set(range(start,end+1)))
                assert (start,end) not in {tuple(pair) for pair in request.get('render_ranges',[])}
                ranges.add((start,end));covered.update(range(start,end+1))
        requested_ranges={tuple(pair) for pair in request.get('render_ranges',[])}
        rendered_ranges=set()
        for row in all_artifacts:
            m=re.fullmatch(r'dream-house-conform-(\d+)-(\d{4})-(\d{4})-(\d+)',row['name'])
            if not m:continue
            run,start,end,attempt=map(int,m.groups())
            assert not requested_ranges or (start,end) in requested_ranges, 'Unexpected current-run chunk range'
            rendered_ranges.add((start,end))
            assert run==a.run_id and row['workflow_run']['id']==run
            assert row['workflow_run']['head_sha']==commit and not row['expired']
            assert (start,end) not in ranges, 'Duplicate chunk range; provide an explicit reviewed recovery selection'
            ranges.add((start,end))
            assert 1<=start<=end<=599 and not (covered & set(range(start,end+1)))
            covered.update(range(start,end+1))
            digest=row.get('digest','')
            assert re.fullmatch(r'sha256:[0-9a-f]{64}',digest), 'Missing GitHub chunk digest'
            entries.append(dict(start=start,end=end,artifact_id=row['id'],run_id=run,run_attempt=attempt,
                                source_commit=commit,artifact_name=row['name'],zip_sha256=digest[7:]))
        assert not requested_ranges or rendered_ranges==requested_ranges, 'Missing requested repair chunk'
        assert covered==set(range(1,600)), ('Incomplete conform output',sorted(set(range(1,600))-covered))
        result={'artifacts':sorted(entries,key=lambda x:x['start'])}
    Path(a.output).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'selected_chunks':len(result['artifacts']),'selection':a.output}))

if __name__=='__main__':main()
