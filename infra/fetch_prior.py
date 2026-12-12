"""Download only explicitly requested prior frame artifacts on an authenticated Actions runner."""
import json,os,subprocess
from pathlib import Path
r=json.loads(Path('infra/render_request.json').read_text())
repo=os.environ['GITHUB_REPOSITORY']
for run in r.get('reuse_run_ids',[]):
 assert isinstance(run,int) and run>0
 result=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/actions/runs/{run}/artifacts','--paginate','--slurp']))
 for page in result:
  for a in page['artifacts']:
   if a['expired'] or not a['name'].startswith(f'dreamhouse-frames-{run}-'):continue
   target=Path('downloaded')/f'prior-{run}'/str(a['id']);target.mkdir(parents=True,exist_ok=True)
   subprocess.run(['gh','run','download',str(run),'--repo',repo,'--name',a['name'],'--dir',str(target)],check=True)
