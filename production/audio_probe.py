"""Produce the exact pinned finishing mix early for independent auditory QA.

This runs on GitHub only. It uses the same remix_audio function as final join;
an audio candidate does not approve picture, voice likeness, or perceived quality.
"""
from pathlib import Path
import json
import os
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'stage')]
from production.finish import remix_audio, read, write, sha, require


def main():
    require(os.getenv('GITHUB_ACTIONS')=='true','Production audio runs on GitHub')
    source=ROOT/'production/audio_request.json'
    request=read(source)
    require(request['schema']=='dream-house.audio-probe/v1' and request['authorized'] is True,
            'Unexpected audio probe authorization/schema')
    require(request['project']=='dream-house','Wrong project')
    require(request['audio']['mode']=='mix5_stem_remix','Unexpected audio mode')
    require(set(request['audio']['stems'])=={'score','sfx','voices','foley'},'Unexpected stems')
    output=ROOT/'audio-probe-output'
    output.mkdir(parents=True,exist_ok=True)
    report=remix_audio(request,output)
    write(output/'audio_manifest.json',dict(schema='dream-house.audio-probe-result/v1',
        request_id=request['id'],request_sha256=sha(source),
        source_commit=os.environ['GITHUB_SHA'],run_id=int(os.environ['GITHUB_RUN_ID']),
        run_attempt=int(os.environ['GITHUB_RUN_ATTEMPT']),
        implementation={p:sha(ROOT/p) for p in ['production/audio_probe.py',
            'production/finish.py','production/final_checks.py','production/audio_requirements.txt']},
        audio=report,release_status='CANDIDATE_AUDITORY_REVIEW_REQUIRED'))
    print(json.dumps({'output':report['path'],'sha256':report['sha256'],
                      'samples':report['samples'],'auditory_review':'NOT_PERFORMED'}))


if __name__=='__main__':main()
