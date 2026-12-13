"""Secure transfer of upstream packed scenes via fixed-size artifacts. No changes to .blend files."""
import os,sys,subprocess,json,hashlib,concurrent.futures,shutil
from pathlib import Path
assert os.getenv('GITHUB_ACTIONS')
rows=json.load(open('MANIFEST.json'))
def load(i):
    aid=str(i)
    run=next(v['run'] for v in rows.values() if v['pack']==i)
    name=subprocess.check_output(['gh','api',f'repos/{os.environ["GITHUB_REPOSITORY"]}/actions/artifacts/{aid}','--jq','.name'],text=True).strip()
    subprocess.run(['gh','run','download',str(run),'-n',name,'-D',aid],check=True)
def check(p,h):
    assert hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()==h
with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(load,sorted(set(r['pack'] for r in rows.values()))))
Path('environments').mkdir()
for k,v in rows.items():
    file=next(Path(str(v['pack'])).rglob(v['file']))
    check(file,v['sha']);shutil.move(file,'environments/'+v['file'])
subprocess.run('set -eo pipefail; tar -cf - environments | zstd --long=30 -7 -T2 | split -b 28M -d - ENV-',check=True,shell=True,executable='/bin/bash')
print('Number of chunks',len(list(Path('.').glob('ENV-*'))))
