import os,subprocess,shutil,time,ast
from pathlib import Path
assert os.getenv('GITHUB_ACTIONS')
for i,frames in enumerate(ast.literal_eval(next(x[5:] for x in Path('plates.py').read_text().splitlines() if x.startswith('sets=')))):
    if all(Path('plates/%04d.png'%f).exists() for f in frames):continue
    for n in range(30):
        if subprocess.run(['gh','run','download','49128722183','-n','bg-'+str(i),'-D','plates']).returncode==0:break
        time.sleep(12)
    assert all(Path('plates/%04d.png'%f).exists() for f in frames),i
