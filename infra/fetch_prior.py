"""Download only explicitly requested prior frame artifacts on an authenticated Actions runner."""
import json,os,subprocess
from pathlib import Path
plan=json.loads(Path('render_plan.json').read_text());r=plan['request']
repo=os.environ['GITHUB_REPOSITORY']
requested_runs=set(r.get('reuse_run_ids',[]))|{x['prior_run_id'] for x in plan.get('approved_reuse',[])}
for run in sorted(requested_runs):
 assert isinstance(run,int) and run>0
 result=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/actions/runs/{run}/artifacts','--paginate','--slurp']))
 for page in result:
  for a in page['artifacts']:
   frame_artifact=a['name'].startswith(f'dreamhouse-frames-{run}-')
   plan_artifact=a['name']==f'dreamhouse-plan-{run}'
   if a['expired'] or not (frame_artifact or plan_artifact):continue
   target=Path('downloaded')/f'prior-{run}'/('plan' if plan_artifact else str(a['id']));target.mkdir(parents=True,exist_ok=True)
   subprocess.run(['gh','run','download',str(run),'--repo',repo,'--name',a['name'],'--dir',str(target)],check=True)
   (target/'artifact_origin.json').write_text(json.dumps({'prior_run_id':run,'artifact_id':a['id'],'name':a['name'],'digest':a.get('digest'),'size_in_bytes':a.get('size_in_bytes')},indent=2))
